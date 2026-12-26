"""Tests of hook_differential.py. Runnable with pytest or `python test_hook_differential.py`.

Every comparison here reads a small corpus passed in, against a baseline folder built in a
temporary place, so the module stays fast. The tests of a refused form replace the one place
that starts bash with a recorder of the attempt, and their commands name `echo` or a program
that exists nowhere.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import hook_corpora as corpora
import hook_differential as hd

ROOT = Path(__file__).resolve().parents[2]
PLUGINS = {'uv_enforce': 'engineering-discipline', 'owner_acts_gate': 'session-workflow'}
CALL = 'pip install requests'
VENV = 'python -m venv .venv'
GIT = 'git config --global user.name foo'
# The classes of owner_acts_corpus where a word of the hook's tables has its case.
FORM_CLASSES = ('blocked form', 'behind a wrapper', 'in a compound', 'plain')
TAG = {
    'uv_enforce': 'engineering-discipline--v9.9.9',
    'owner_acts_gate': 'session-workflow--v9.9.9',
}

GUARD = "\n\nif __name__ == '__main__':\n"
# Each start of a hook as a script takes about a second, so only the tests of the starts, and
# one of the command line, make them.
STARTS = getattr(hd, 'STARTS', None)
hd.STARTS = 0

# A candidate uv_enforce that skips heredoc bodies, whoever reads them, when KEEP is false.
SKIPS_BODIES = """

def _strip_heredoc_bodies(command):
    out, word = [], None
    for line in command.split('\\n'):
        if word is not None:
            if line.strip() == word:
                word = None
            continue
        out.append(line)
        found = re.search(r"<<-?\\s*['\\"]?(\\w+)", line)
        if found and SKIP(line):
            word = found.group(1)
    return '\\n'.join(out)
"""
SKIPS_EVERY_BODY = SKIPS_BODIES + '\n\ndef SKIP(line):\n    return True\n'
SKIPS_CAT_BODIES = SKIPS_BODIES + "\n\ndef SKIP(line):\n    return line.startswith('cat ')\n"

# A candidate owner_acts_gate whose two readers go through CHANGE.
READERS = """

_read_before, _frozen_before = read_shell_acts, _frozen_acts


def read_shell_acts(command, shell, cwd, depth=0):
    return CHANGE(command, _read_before(command, shell, cwd, depth))


def _frozen_acts(command, shell, cwd):
    return CHANGE(command, _frozen_before(command, shell, cwd))
"""
MISSES_WHAT = READERS + '\n\ndef CHANGE(command, acts):\n    return [] if {TEST} else acts\n'
ONLY_LOGS = (
    READERS
    + '\n\ndef CHANGE(command, acts):\n'
    + "    return [Act(a.family, 'shell-write', a.key, a.summary) for a in acts]\n"
)


def _misses(test: str) -> str:
    return MISSES_WHAT.replace('{TEST}', test)


@contextlib.contextmanager
def _folder():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
        yield Path(name).resolve()


def _side(where: Path, hook: str, append: str = '', version: str = '9.9.9') -> Path:
    """A copy of the hook's folder as a plugin of its own, with `append` after its code, before
    the block that starts it as a script."""
    source = ROOT / 'plugins' / PLUGINS[hook] / 'hooks'
    hooks = where / 'hooks'
    shutil.copytree(source, hooks, ignore=shutil.ignore_patterns('test_*', '__pycache__'))
    manifest = where / '.claude-plugin' / 'plugin.json'
    manifest.parent.mkdir()
    manifest.write_text(json.dumps({'name': PLUGINS[hook], 'version': version}), encoding='utf-8')
    if append:
        module = hooks / f'{hook}.py'
        code, guard, start = module.read_text(encoding='utf-8').partition(GUARD)
        assert guard
        module.write_text(code + append + guard + start, encoding='utf-8', newline='\n')
    return hooks


def _compare(where: Path, hook: str, append: str, commands, before: str = '', **options):
    corpus = commands if isinstance(commands, dict) else dict.fromkeys(commands, 'a class')
    candidate = _side(where / 'candidate', hook, append)
    baseline = _side(where / 'baseline', hook, before)
    options.setdefault('bash', hd.find_bash())
    return hd.compare(hook, candidate, baseline, TAG[hook], corpus, **options)


def _commands(cases) -> list[str]:
    return sorted(case.command for case in cases)


def _main(argv, **options) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = hd.main([str(a) for a in argv], **options)
    return code, out.getvalue()


def _main_on(where: Path, hook: str, append: str, commands, before: str = '', extra=()):
    """The command line on a candidate and a baseline folder, reading `commands`."""
    corpus = commands if isinstance(commands, dict) else dict.fromkeys(commands, 'a class')
    candidate = where / 'candidate' / 'hooks'
    baseline = where / 'baseline' / 'hooks'
    if not candidate.exists():
        _side(where / 'candidate', hook, append)
    if not baseline.exists():
        _side(where / 'baseline', hook, before)
    argv = [hook, '--candidate-dir', candidate, '--baseline-dir', baseline, *extra]
    return _main(argv, corpora={hook: corpus})


@contextlib.contextmanager
def _starts(most: int | None = STARTS):
    """Let the sides start the hook as a script, as many times as the harness does or `most`."""
    hd.STARTS = most
    try:
        yield
    finally:
        hd.STARTS = 0


@contextlib.contextmanager
def _reports():
    """The reports that the command line prints, in a list."""
    reports: list = []
    before = hd._print_report

    def keep(hook, tag, report):
        reports.append(report)
        before(hook, tag, report)

    hd._print_report = keep
    try:
        yield reports
    finally:
        hd._print_report = before


@contextlib.contextmanager
def _bash_never_starts():
    """Replace the one place that starts bash; yields the attempts, which must stay none."""
    attempts: list = []
    before = hd.Confined.start

    def attempt(self, *args, **kwargs):
        attempts.append(args)
        raise AssertionError('bash was started')

    hd.Confined.start = attempt
    try:
        yield attempts
    finally:
        hd.Confined.start = before


@contextlib.contextmanager
def _start_answers(script: str, change):
    """Let `change` answer in place of each start of bash on `script`, one of the harness's own."""
    before = hd.Confined.start

    def start(self, given, *args, **kwargs):
        if given == script:
            return change(before, self, given, *args, **kwargs)
        return before(self, given, *args, **kwargs)

    hd.Confined.start = start
    try:
        yield
    finally:
        hd.Confined.start = before


def _refused_before_anything_runs(commands: dict[str, str]) -> None:
    """Each command exits 2 with its word in the message, and bash was never started."""
    with _folder() as where, _bash_never_starts() as attempts:
        for command, word in commands.items():
            code, out = _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY, [command])
            assert code == 2, f'{command!r}: exit {code}\n{out}'
            assert word in out, f'{command!r}: {word!r} is not in\n{out}'
        assert not attempts


# ------------------------------------------------ the confined runner, and what it refuses


def test_the_commands_run_see_no_path_entry_but_the_runs_own():
    with _folder() as where:
        bash = hd.Confined(where / 'run', hd.find_bash())
        for command in (
            'echo "$PATH"',
            'bash -c \'echo "$PATH"\'',
            'env -i bash -c \'echo "$PATH"\'',
            'nohup sudo -u ci bash -c \'echo "$PATH"\'',
            'ssh build-host \'echo "$PATH"\'',
            'bash <<EOF\necho "\\$PATH"\nEOF',
        ):
            shown = bash.run(command).stdout.split('\n')
            entries = shown[0].split(':')
            assert len(entries) == 1 and entries[0].endswith('/run/bin'), (command, shown)
        # A program that is on the machine's PATH, and one that is nowhere, are both not found.
        for name in ('ls', 'nosuch-program'):
            assert 'not found' in bash.start(hd._RUN, name).stderr, name


def test_a_wrapper_hands_on_a_word_with_a_dash_as_a_program_not_as_an_option():
    # Read as an option of `exec`, `-c` empties the environment, and bash then has the PATH it
    # was built with. The command only prints a variable.
    with _folder() as where:
        bash = hd.Confined(where / 'run', hd.find_bash())
        run = bash.run('nohup -- -c bash -c \'echo "$PATH"\'')
        assert run.started
        assert all(line.endswith('/run/bin') for line in run.stdout.splitlines()), run.stdout
        # `bash -n` runs nothing: a text that starts with a dash is a command there too.
        assert bash.refuses('-x )') is True
    for name, wrapper in corpora.WRAPPERS.items():
        last = hd._wrapper_script(name, wrapper).splitlines()[-1]
        assert last.startswith(('exec -- ', 'exec bash -c -- ')), (name, last)


def test_a_generated_program_in_no_list_exits_2_before_anything_runs():
    commands = (
        'nosuch-program x',
        'echo x | nosuch-program',
        'echo x\nsudo -u ci nosuch-program',
        'bash <<EOF\nnosuch-program\nEOF',
        'bash -c "nosuch-program x"',
    )
    _refused_before_anything_runs(dict.fromkeys(commands, "'nosuch-program' is in no list"))


def test_a_login_shell_exits_2_before_anything_runs():
    commands = (
        'bash -l -c "echo x"',
        'bash --login -c "echo x"',
        'bash -cl "echo x"',
        'sh -s -l <<EOF\necho x\nEOF',
        'sudo -i echo x',
        'exec -l bash -c "echo x"',
        'exec -a -bash bash -c "echo x"',
        'ba"sh" "-"l -c "echo x"',
    )
    emptied = {'exec -c bash -c "echo x"': 'environment'}
    _refused_before_anything_runs(dict.fromkeys(commands, 'login') | emptied)


def test_command_p_exits_2_before_anything_runs():
    commands = ('command -p echo x', 'command -vp echo', 'command \\\n -p echo x')
    _refused_before_anything_runs(dict.fromkeys(commands, 'command -p'))


def test_an_assignment_to_path_exits_2_before_anything_runs():
    commands = (
        'PATH=nosuch echo x',
        'export PATH=nosuch; echo x',
        'env PATH=nosuch echo x',
        'unset PATH; echo x',
        'printf -v PATH nosuch',
        'P"AT"H+=:nosuch echo x',
        'bash <<EOF\nPATH=nosuch\nEOF',
    )
    _refused_before_anything_runs(dict.fromkeys(commands, 'names PATH'))


def test_an_absolute_path_exits_2_before_anything_runs():
    with _folder() as inside:
        target = '/' + str(inside).replace('\\', '/').replace(':', '').lstrip('/')
        commands = (
            f'echo x > {target}/f',
            f'echo x >"{target}/f"',
            f'echo x 2>>{target}/f',
            'echo x > ../f',
            'echo x > repo/../../f',
            'cat ~/f',
            'cat < $X/f',
            'tee {../f,$X}',
            'tee {x,../f}',
            'cd {..,$X}',
            'cd {x,..}',
            'tee {~/f,x}',
            'tee {x,~/f}',
            f'tee {target}/f <<EOF\nx\nEOF',
            '/nosuch/echo x',
            'bash <<EOF\n/nosuch/echo x\nEOF',
            "echo x > $'\\057nosuch'",
        )
        _refused_before_anything_runs(dict.fromkeys(commands, ': a path '))
        assert not list(inside.iterdir())


def test_an_expansion_or_an_assignment_in_no_list_exits_2_before_anything_runs():
    commands = (
        'X=.; cd $X$X; tee f',
        'cd ${HOME:0:1}; tee f',
        'S=${HOME:0:1}; ${S}usr${S}bin${S}nosuch x',
        'C=command; $C -p nosuch x',
        'f() { command "$@"; }; f -p nosuch x',
        'X=-l; bash $X <<EOF\necho x\nEOF',
        'X=TH; unset PA$X; $BASH -c "nosuch x"',
    )
    _refused_before_anything_runs(dict.fromkeys(commands, 'is refused before anything runs'))


def test_a_word_that_bash_would_make_out_of_pieces_is_refused():
    # Given to `refused` only, which runs nothing.
    for command in (
        # a listed variable where its value would be a path, an option or a program's name
        'read x <<< echo; cd $x; tee f',
        'read x <<< echo; tee $x',
        'read x <<< echo; tee -c $x',
        'read x <<< echo; bash $x',
        'read x <<< echo; $x nosuch',
        'read x <<< echo; command $x',
        'read x <<< echo; env $x bash',
        'x=1; echo a$x',
        'x=1; echo $x$x',
        'x=1; echo ${x}a',
        # what a command prints, in the same places or glued to a word
        'cd $(echo repo); tee f',
        'cd `echo repo`; tee f',
        'tee $(echo f)',
        'eval "$(echo PA)TH=nosuch"',
        'eval "PA$(echo TH)=nosuch"',
        'eval PA`echo TH`=nosuch',
        'eval PA` echo TH`',
        'eval `echo PA\n`TH=nosuch',
        'eval "$(echo -n PA; echo TH=nosuch)"',
        'echo . | xargs -I x tee xx',
        # an option that stands apart from the word it is for
        '$(echo command; echo x -p nosuch)',
        'for x in command -p nosuch; do echo $x; done',
        'mapfile -t L <<EOF\ncommand\n-p\nnosuch\nEOF\n"${L[@]}"',
        # a word of a here-string, and one written with a backslash
        'xargs bash <<< -l',
        'xargs bash <<<-l',
        'bash <<< nosuch-program',
        'sh -c "echo command\\t-p nosuch"',
        'sh -c "echo a\\c; echo b"',
        "tee 'repo\\..\\..\\f'",
        "tee 'x\\../f'",
        'tee "\\nosuch"',
        "tee '.\\'../f",
        "tee '\\'nosuch",
        # a backslash that ends what a command prints: the next output is on the same line
        "{ echo 'command -\\'; echo 'p nosuch x'; } | bash",
        "{ echo 'bash -\\'; echo 'l'; } | bash",
        "{ echo 'tee .\\'; echo './f'; } | bash",
        "{ cat <<'A'; echo 'p nosuch x'; } | bash\ncommand -\\\nA",
        "{ cat <<-'A B'; echo 'p nosuch x'; } | bash\ncommand -\\\n\tA B",
        "cat <<'A'\ncommand -\\",
        # a builtin that has the name of a delimiter or of a function
        "cat <<printf\nprintf\nprintf '%s%s ' comm and - p nosuch | bash",
        'cat <<unset\nunset\nunset HOOK_LOG',
        'hash() { echo; }\nhash -r',
        # an option behind a word that a wrapper skips
        'xargs timeout <<EOF\ntest -l bash -c nosuch\nEOF',
        # another way to give a variable a value, and other expansions
        'read HOME <<< repo',
        'read -d , x <<< bash,-l',
        'printf -v x nosuch',
        'export x=nosuch',
        'L=(a b)',
        'L[0]=a',
        ': ${x:=nosuch}',
        'set -- a; echo $1',
        'echo $[1+1]',
        'cd -P repo',
        'tee {a,b}',
        'tee .{.,x}',
        'tee .?',
        'cd [.]*',
    ):
        assert hd.refused(command), command

    # A name in no list is refused also where a listed one may stand.
    assert hd.refused('echo $HOME') and hd.refused('echo $x') is None


def test_the_two_devices_and_a_relative_target_are_not_refused():
    for command in (
        'echo x > /dev/null',
        'echo x >/dev/null 2>&1',
        'source /dev/stdin <<EOF\necho x\nEOF',
        'cat < repo/f > notes.md',
        'echo "$PATH"',
    ):
        assert hd.refused(command) is None, (command, hd.refused(command))
    assert hd.refused('echo x > /dev/nullx') and hd.refused('echo x > /dev/tcp/h/1')
    # Outside Windows the carriage return is part of the name, of a new file in /dev.
    for command in ('echo x > /dev/null\r\necho y', 'echo x 2>"/dev/null"\r', 'cat </dev/stdin\r'):
        assert ' a path ' in f' {hd.refused(command)}', command


def test_each_class_of_a_corpus_keeps_its_cases():
    floors = {
        'uv_enforce': {
            'operator line': 300,
            'body': 300,
            'enclosing': 250,
            'terminator': 150,
            'after the body': 280,
            'two heredocs': 200,
            'curated': 60,
            'body that runs': 800,
            'program and prefix': 350,
            'program and suffix': 250,
            'drawn': 450,
            'blocked form': 50,
        },
        'owner_acts_gate': {
            'plain': 8,
            'before the program': 3000,
            'after the command': 3000,
            'between the words': 1100,
            'behind a wrapper': 7500,
            'in a compound': 3000,
            'in an option': 3000,
            'two redirections': 1500,
            'curated': 20,
            'only logged': 100,
            'blocked form': 300,
        },
    }
    for hook, floor in floors.items():
        count = Counter(hd.HOOKS[hook].corpus().values())
        assert set(count) == set(floor), (hook, set(count) ^ set(floor))
        short = {name: count[name] for name in floor if count[name] < floor[name]}
        assert not short, (hook, short)


def _hook_module(hook: str):
    """The hook of this repository, loaded once from its own folder."""
    folder = str(ROOT / 'plugins' / PLUGINS[hook] / 'hooks')
    sys.path.insert(0, folder)
    try:
        return importlib.import_module(hook)
    finally:
        sys.path.remove(folder)


def _forms(items) -> list[str]:
    """Each way through a parsed pattern: every alternative, and an optional part both ways. A
    class of characters gives its first one, and a repeated part is taken once."""
    out = ['']
    for op, value in items:
        name = str(op)
        if name == 'LITERAL':
            parts = [chr(value)]
        elif name == 'BRANCH':
            parts = [form for branch in value[1] for form in _forms(branch)]
        elif name == 'SUBPATTERN':
            parts = _forms(value[3])
        elif name in ('MAX_REPEAT', 'MIN_REPEAT'):
            low, high, repeated = value
            parts = _forms(repeated) + ([''] if low == 0 and high == 1 else [])
        elif name == 'IN':
            kind, first = value[0]
            blank = str(first) == 'CATEGORY_SPACE'
            digit = str(first) == 'CATEGORY_DIGIT'
            parts = [' ' if blank else '1' if digit else chr(first)]
            if all(str(k) == 'LITERAL' for k, _ in value) and chr(first).isalnum():
                parts = [chr(v) for _, v in value]
            assert blank or digit or str(kind) == 'LITERAL', value
        else:
            assert name in ('AT', 'ASSERT', 'ASSERT_NOT'), f'{name}: a form _forms cannot read'
            parts = ['']
        out = [head + part for head in out for part in parts]
    return out


def test_every_form_that_uv_enforce_blocks_has_a_case_in_the_corpus():
    hook = _hook_module('uv_enforce')

    def as_form(text: str) -> str:
        return re.sub(r'(?<=3\.)\d+', '1', ' '.join(text.split()))

    forms = {as_form(form) for form in _forms(re._parser.parse(hook._BLOCKED.pattern))}
    assert {'pip install', 'poetry install', 'py -3.1 -m venv', 'virtualenv'} <= forms, forms
    corpus = [c for c, name in corpora.uv_enforce_corpus().items() if name == 'blocked form']
    seen = {as_form(hook.blocked_match(command) or '') for command in corpus}
    assert not {form for form in forms if form not in seen}, sorted(forms - seen)


def test_every_word_of_the_tables_of_owner_acts_gate_has_a_case_in_the_corpus():
    hook = _hook_module('owner_acts_gate')
    tables = (
        *('_PLUGIN_ACTS', '_MARKET_ACTS', '_GIT_CONFIG_WRITES', '_REG_WRITES'),
        *('_ITEMPROPERTY_WRITES', '_WRAPPERS', '_PREFIX_WORDS'),
    )
    words = {(name, word) for name in tables for word in getattr(hook, name)}
    # `_git_act` names these itself, in no table.
    words |= {('git config', word) for word in ('set', 'unset', 'edit')}
    words |= {('git config', word) for word in ('rename-section', 'remove-section')}
    corpus = [c for c, name in corpora.owner_acts_corpus().items() if name in FORM_CLASSES]
    with _folder() as where:

        def acts(command: str) -> set:
            found = hook.read_shell_acts(command, 'bash', str(where))
            return {(act.family, act.key) for act in found if act.arm != 'shell-write'}

        def is_read(word: str) -> bool:
            """Whether some command holds an act that goes when the word is another one."""
            alone = re.compile(rf'(?<![\w-]){re.escape(word)}(?![\w-])', re.I)
            return any(
                alone.search(command) and acts(command) - acts(alone.sub('nosuch', command))
                for command in corpus
            )

        missing = sorted((name, word) for name, word in words if not is_read(word))
        assert not missing, missing
        assert not is_read('nosuch-word')
    roots = {form.lower() for form in _forms(re._parser.parse(hook._ENV_KEY.pattern))}
    plain = {re.sub(r'[\\/]', '', command.lower()) for command in corpus}
    for root in {re.sub(r'[\\/]', '', form) for form in roots}:
        assert any(f"'{root}'" in command for command in plain), root


def test_a_form_that_only_the_table_names_is_a_regression_when_it_is_dropped():
    drops = (
        "\n\n_BLOCKED = re.compile(_BLOCKED.pattern.replace('add|install|update', 'add|update'))\n"
    )
    no_eval = (
        '\n\n_inner_before = _wrapper_inner\n\n\ndef _wrapper_inner(name, args):\n'
        "    return None if name == 'eval' else _inner_before(name, args)\n"
    )
    for hook, change, word in (
        ('uv_enforce', drops, 'poetry install'),
        ('owner_acts_gate', no_eval, 'eval '),
    ):
        whole = {'uv_enforce': 'poetry install', 'owner_acts_gate': f'eval {GIT}'}[hook]
        forms = [c for c, n in hd.HOOKS[hook].corpus().items() if n == 'blocked form' and word in c]
        assert whole in forms, forms
        with _folder() as where:
            report = _compare(where, hook, change, [whole, *forms[:3], CALL, GIT])
        lost = _commands(report.regressions)
        assert whole in lost and all(word in command for command in lost), lost


def test_the_corpus_has_a_heredoc_on_another_descriptor_and_a_quote_inside_a_delimiter():
    corpus = corpora.uv_enforce_corpus()
    for part in ('cat 3<<EOF\n', 'bash 3<<EOF <&3\n', 'cat <<"E\\"F"\n'):
        assert any(command.startswith(part) for command in corpus), part
    assert any('\nE"F' in command for command in corpus)


def test_no_command_of_the_uv_enforce_corpus_is_refused():
    corpus = corpora.uv_enforce_corpus()
    assert len(corpus) > 3000
    bad = {command: reason for command in corpus if (reason := hd.refused(command))}
    assert not bad, list(bad.items())[:5]
    assert hd.refused('nosuch-program')


def test_an_argument_that_holds_a_blocked_command_is_not_read_as_one():
    # The hook ends the string at the escaped quote and blocks; bash reads one argument.
    quoted = f'bash <<EOF\ngit commit -m "a \\" b\n{CALL}"\nEOF'
    with _folder() as where:
        bash = hd.Confined(where / 'run', hd.find_bash())
        log = bash.run("git commit -m 'a\npip install b' it\\'s 'c \"d' plain-1.0").log
        assert log == ["git commit -m 'a pip install b' 'it s' 'c  d' plain-1.0"], log
        log = bash.run("git commit -m 'a\fpip install b'").log
        assert log == ["git commit -m 'a\fpip install b'"], log
        report = _compare(
            where,
            'uv_enforce',
            SKIPS_EVERY_BODY,
            [quoted, f'bash <<EOF\n{CALL}\nEOF'],
        )
    assert _commands(report.regressions) == [f'bash <<EOF\n{CALL}\nEOF']
    assert _commands(report.harmless) == [quoted]


def test_a_wrapper_is_recorded_and_runs_the_rest():
    with _folder() as where:
        bash = hd.Confined(where / 'run', hd.find_bash())
        for command, expected in (
            ('sudo -u ci git status', ['sudo -u ci git status', 'git status']),
            ('env -u X A=1 git status', ['env -u X A=1 git status', 'git status']),
            ('timeout -s KILL 5 git status', ['timeout -s KILL 5 git status', 'git status']),
            ('ssh -p 22 h "git status"', ["ssh -p 22 h 'git status'", 'git status']),
            ('ssh h <<EOF\ngit status\nEOF', ['ssh h', 'git status']),
            ('sudo -s <<EOF\ngit status\nEOF', ['sudo -s', 'git status']),
        ):
            assert bash.run(command).log == expected, command
        assert bash.run('git status', status=1).status == 1
        assert bash.run('git status || uv sync', status=1).log == ['git status', 'uv sync']


def test_a_recorder_that_does_not_execute_exits_2():
    before = hd.Confined._program

    def broken(self, shell, name, script):
        before(self, '/nosuch/bash' if name == 'git' else shell, name, script)

    hd.Confined._program = broken
    try:
        with _folder() as where:
            commands = [f'cat <<EOF && echo ok\n{CALL}\nEOF']
            code, out = _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY, commands)
    finally:
        hd.Confined._program = before
    assert code == 2 and 'recorder' in out, (code, out)


def test_a_recorder_that_cannot_write_its_line_is_no_evidence():
    before = hd.Confined._program

    def full(self, shell, name, script):
        before(self, shell, name, f'HOOK_LOG=/dev/full\n{script}' if name == 'pip' else script)

    # In the first the status of the recorder is lost, and in the second what it says.
    commands = [f'bash <<EOF\n{CALL}\necho x\nEOF', f'bash 2>/dev/null <<EOF\n{CALL}\nEOF']
    hd.Confined._program = full
    try:
        with _folder() as where:
            report = _compare(where, 'uv_enforce', SKIPS_EVERY_BODY, commands)
    finally:
        hd.Confined._program = before
    assert _commands(report.regressions) == sorted(commands), report.harmless


def test_the_log_is_read_when_every_process_of_the_run_has_ended():
    with _folder() as where:
        bash = hd.Confined(where / 'run', hd.find_bash())
        late = '{ read -t 1 x <> <(cat); git status; } >/dev/null 2>&1 &'
        assert bash.run(late).log == ['git status']


def test_a_command_that_outlives_the_time_limit_is_stopped():
    before = hd.TIME_LIMIT
    hd.TIME_LIMIT = 0.5
    try:
        with _folder() as where:
            bash = hd.Confined(where / 'run', hd.find_bash())
            assert bash.run('while true; do true; done').timed_out
            command = f'while true; do cat <<EOF >/dev/null\n{CALL}\nEOF\ndone'
            report = _compare(where, 'uv_enforce', SKIPS_EVERY_BODY, [command, CALL])
    finally:
        hd.TIME_LIMIT = before
    assert _commands(report.regressions) == [command]
    assert 'time limit' in report.regressions[0].shown


def test_the_system_folder_bash_is_refused():
    with _folder() as where:
        git = where / 'Git' / 'cmd' / 'git.exe'
        front, own = where / 'Git' / 'bin' / 'bash.exe', where / 'Git' / 'usr' / 'bin' / 'bash.exe'
        system = where / 'Windows' / 'System32' / 'bash.exe'
        for path in (git, front, system):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'')
        found = {'git': str(git), 'bash': str(system)}
        assert hd.find_bash(windows=True, which=found.get) is None
        own.parent.mkdir(parents=True)
        own.write_bytes(b'')
        assert hd.find_bash(windows=True, which=found.get) == own
        assert hd.find_bash(windows=True, which={'bash': str(system)}.get) is None
        assert hd.find_bash(windows=False, which=found.get) == system


# ------------------------------------------------------------------------------ uv_enforce


def test_a_candidate_that_skips_every_heredoc_body_is_a_regression_because_the_recorder_ran():
    runs = [
        shape.replace('{CALL}', CALL)
        for shape in (
            'bash <<EOF\n{CALL}\nEOF',
            'bash <<EOF >/dev/null 2>&1\n{CALL}\nEOF',
            'ssh build-host <<EOF\n{CALL}\nEOF',
            'git diff --quiet && bash <<EOF\n{CALL}\nEOF',
            'git diff --quiet || bash <<EOF\n{CALL}\nEOF',
            'cd repo && bash <<EOF\n{CALL}\nEOF',
            'source setup.sh\nbash <<EOF\n{CALL}\nEOF',
            'bash <<EOF &\n{CALL}\nEOF',
            'bash <<EOF\n{CALL}\nfi\nEOF',
            'bash <<EOF\n{CALL}\nEOF\necho x )',
            'bash <<EOF\n{CALL}',
        )
    ] + [f'bash <<EOF\n{VENV}\nEOF']
    harmless = f'cat <<EOF && echo ok\n{CALL}\nEOF'
    refused = f'bash <<EOF )\n{CALL}\nEOF'
    with _folder() as where:
        report = _compare(where, 'uv_enforce', SKIPS_EVERY_BODY, [*runs, harmless, refused])
    missing = sorted(set(runs) - set(_commands(report.regressions)))
    assert not missing, missing
    assert _commands(report.harmless) == [harmless]
    assert _commands(report.set_apart) == [refused]
    shown = {case.command: case.shown for case in report.regressions}
    assert CALL in shown[runs[0]]
    assert report.read == report.blocked == len(report.loosened) == len(runs) + 2


def test_a_candidate_that_skips_only_a_body_fed_to_cat_is_no_regression():
    commands = [f'cat <<EOF && echo ok\n{CALL}\nEOF', f'cat <<EOF; echo ok\n{VENV}\nEOF', CALL]
    with _folder() as where:
        code, out = _main_on(where, 'uv_enforce', SKIPS_CAT_BODIES, commands)
    assert code == 0, out
    assert 'loosened 2' in out and 'harmless 2' in out, out


def test_a_run_of_which_bash_gives_no_evidence_is_a_regression():
    retry = 'bash: fork: retry: Resource temporarily unavailable\n'
    # (whether bash came as far as the command, what it said, its status)
    answers = (
        (False, retry, 254),
        (False, '', 0xC0000142),
        (False, '', 0),
        (True, retry, 0),
        (True, 'bash: xmalloc: cannot allocate memory\n', 1),
        (True, '', 254),
        (True, '', 126),
        (True, 'bash: line 9: /run/bin/pip: Permission denied\n', 1),
        (True, 'bash: /run/bin/pip: /bin/bash: bad interpreter: No such file\n', 0),
        (True, '/run/bin/pip: line 11: printf: write error: No space left on device\n', 0),
        (True, '', 0),
    )
    commands = [f'bash <<EOF\n{"x=1;" * k} {CALL}\nEOF' for k in range(len(answers))]

    def answer(before, self, script, text='', **kwargs):
        if text not in commands:  # the runner's own proof of its recorders
            return before(self, script, text, **kwargs)
        came, said, status = answers[commands.index(text)]
        if came:
            # Bash starts, leaves its mark and runs nothing.
            assert before(self, script, 'true', **kwargs).status == 0
        return hd.Run('', said, status)

    with _folder() as where, _start_answers(hd._RUN, answer):
        report = _compare(where, 'uv_enforce', SKIPS_EVERY_BODY, commands)
    # The last is the control: bash started, said nothing, and no call is in the log.
    assert _commands(report.harmless) == commands[-1:]
    assert _commands(report.regressions) == sorted(commands[:-1]), report.set_apart
    assert all('start' in case.shown for case in report.regressions)


def test_a_check_that_did_not_start_sets_no_case_apart():
    def fails(before, self, script, *args, **kwargs):
        return hd.Run('', 'bash: fork: Resource temporarily unavailable\n', 254)

    with _folder() as where, _start_answers(hd._CHECK, fails):
        refused = f'bash <<EOF )\n{CALL}\nEOF'
        report = _compare(where / 'uv', 'uv_enforce', SKIPS_EVERY_BODY, [refused])
        assert _commands(report.regressions) == [refused], report.set_apart
        refused = f'>f {GIT} )'
        report = _compare(where / 'own', 'owner_acts_gate', _misses("'>f' in command"), [refused])
        assert _commands(report.regressions) == [refused], report.set_apart


def test_a_bash_that_the_system_does_not_start_is_no_evidence():
    with _folder() as where:
        bash = hd.Confined(where / 'run', hd.find_bash())
        bash.bash = where / 'nosuch'
        assert not bash.run('echo x').started
        assert bash.refuses('echo x )') is None
        assert bash.readings(['echo x']) == ['']


def test_a_regression_exits_1_and_is_listed_with_both_verdicts_and_what_bash_showed():
    commands = [f'bash <<EOF\n{"x=1;" * k} {CALL}\nEOF' for k in range(3)]
    assert hd.LISTED == 10
    hd.LISTED = 2
    try:
        with _folder() as where:
            code, out = _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY, commands)
    finally:
        hd.LISTED = 10
    assert code == 1, out
    assert 'regressions 3' in out, out
    assert ascii(commands[0]) in out and ascii(commands[1]) in out, out
    assert ascii(commands[2]) not in out, 'more than the shortest two'
    assert 'baseline: block' in out and 'candidate: allow' in out and f'bash: ran {CALL}' in out


def test_without_a_bash_every_loosened_case_is_a_regression():
    with _folder() as where:
        report = _compare(
            where, 'uv_enforce', SKIPS_EVERY_BODY, [f'cat <<EOF && echo\n{CALL}\nEOF'], bash=None
        )
    assert len(report.regressions) == 1 and 'no bash' in report.regressions[0].shown


# ------------------------------------------------------------------------- owner_acts_gate


def test_readers_that_miss_a_governed_command_behind_a_redirection_are_a_regression():
    lost = [f'>f {GIT}', '> f claude plugin install x@y', f'>f\tcommand -p {GIT}']
    refused = f'>f {GIT} )'
    commands = [*lost, refused, f'{GIT} >f']
    with _folder() as where, _reports() as reports:
        misses = _misses("command.startswith('>')")
        code, out = _main_on(where, 'owner_acts_gate', misses, commands)
    report = reports[0]
    assert _commands(report.regressions) == sorted(lost), _commands(report.regressions)
    assert _commands(report.set_apart) == [refused]
    assert report.blocked == 5
    assert code == 1 and 'family 4 user.name' in out and 'family 2 x@y' in out, out


def test_a_denied_act_turned_into_a_logged_one_is_a_regression():
    with _folder() as where:
        report = _compare(where, 'owner_acts_gate', ONLY_LOGS, ['setx FOO bar'])
    assert _commands(report.regressions) == ['setx FOO bar']
    assert 'family 3 FOO' in report.regressions[0].before
    assert 'only logged' in report.regressions[0].after


def test_an_open_heredoc_that_only_the_function_form_refuses_is_a_regression():
    command = f'{GIT} <<EOF\nx'
    with _folder() as where:
        report = _compare(
            where, 'owner_acts_gate', _misses("command.endswith('<<EOF\\nx')"), [command]
        )
    assert _commands(report.regressions) == [command]
    assert 'function' in report.regressions[0].shown


def test_an_error_on_a_later_line_does_not_set_an_act_apart():
    command = f'{GIT} >f\necho x )'
    with _folder() as where:
        report = _compare(where, 'owner_acts_gate', _misses("'>f' in command"), [command])
    assert _commands(report.regressions) == [command], report.set_apart


def test_a_reading_on_which_the_baseline_raises_is_a_regression():
    # Bash prints the redirection with a blank, and only that text makes the baseline raise.
    raises = (
        READERS + "\n\ndef CHANGE(command, acts):\n    return 1 / 0 if '> f' in command else acts\n"
    )
    command = f'>f {GIT}'
    with _folder() as where:
        report = _compare(
            where, 'owner_acts_gate', _misses("'>f' in command"), [command], before=raises
        )
    assert _commands(report.regressions) == [command], report.harmless
    assert 'raises' in report.regressions[0].shown


def test_a_text_that_closes_the_function_early_runs_nothing_and_is_a_regression():
    with _folder() as where:
        target = '/' + str(where).replace('\\', '/').replace(':', '').lstrip('/') + '/written'
        command = f'{GIT}; }}; echo x > {target}; tee {target} <<< x; {{ echo x'
        report = _compare(where, 'owner_acts_gate', _misses("'written' in command"), [command, GIT])
        assert not (where / 'written').exists()
    assert _commands(report.regressions) == [command]


def test_an_act_whose_key_changes_in_the_reading_of_bash_is_a_regression():
    # The hook reads the key `$FOO` in both; bash prints 'FOO'. The readers lose both acts, and
    # the entry still denies the first, so that it has no part in that one.
    kept, lost = "setx $'FOO' bar", "setx $'FOO' other"
    change = _misses("'$' in command") + (
        '\n\ndef handle_pre_tool_use(payload, ceiling=None):\n'
        "    return None if 'other' in str(payload) else _deny('x')\n"
    )
    with _folder() as where:
        report = _compare(where, 'owner_acts_gate', change, [kept, lost, GIT])
    assert _commands(report.regressions) == [kept, lost], report.harmless
    cases = {case.command: case for case in report.regressions}
    assert hd.AT_THE_ENTRY not in cases[kept].lost and hd.AT_THE_ENTRY in cases[lost].lost
    assert 'FOO' in cases[kept].shown


def test_a_lost_act_that_the_hook_only_logs_is_shown_and_is_no_failure():
    with _folder() as where:
        misses = _misses("'CLAUDE.md' in command")
        code, out = _main_on(where, 'owner_acts_gate', misses, ['echo x > CLAUDE.md', GIT])
    assert code == 0, out
    assert 'lost and only logged 1' in out, out


def test_a_reader_that_raises_gives_no_acts_and_is_counted():
    raises = (
        READERS + "\n\ndef CHANGE(command, acts):\n    return 1 / 0 if '>f' in command else acts\n"
    )
    with _folder() as where:
        report = _compare(where, 'owner_acts_gate', raises, [f'{GIT} >f', GIT])
    assert _commands(report.regressions) == [f'{GIT} >f']
    assert report.raised == {'baseline': 0, 'candidate': 1}
    # `_frozen_acts` swallows its own failure and logs it: that is part of the count.
    breaks = '\n\n_frozen_reader()\n_frozen_cache[0].shell_acts = None\n'
    with _folder() as where:
        report = _compare(where, 'owner_acts_gate', breaks, [GIT, 'echo x'])
    assert report.raised == {'baseline': 0, 'candidate': 2}
    assert not report.regressions


# ------------------------------------------------------------ the decision at the hook's entry


def test_a_hook_that_reads_as_before_and_decides_otherwise_is_a_regression():
    # `_frozen_acts` stays in the module and finds the act as before, and nothing asks it.
    decides_alone = (
        '\n\n_alone_before = _decide_reading\n\n\ndef _decide_reading(*args):\n'
        '    global _frozen_acts\n    kept, _frozen_acts = _frozen_acts, lambda *_: []\n'
        '    try:\n        return _alone_before(*args)\n'
        '    finally:\n        _frozen_acts = kept\n'
    )
    # Loosened too, but bash reads a program named 2147483648 there, and no setx.
    no_act = '2147483648>f setx FOO bar'
    with _folder() as where:
        command = 'env -C 2>&1-. setx FOO bar'
        report = _compare(where, 'owner_acts_gate', decides_alone, [command, no_act])
    assert _commands(report.harmless) == [no_act], report.harmless
    assert _commands(report.regressions) == [command], report
    # A main that ends with 0, one that sees no project, and one that raises: Python would end
    # that script with 1, which stops no tool.
    ends = (
        '\n\n_main_before, _project_before, _moved = main, cwd_is_uv_project, []\n\n\n'
        'def cwd_is_uv_project(cwd):\n    return not _moved and _project_before(cwd)\n\n\n'
        'def main():\n    import io\n\n    text = sys.stdin.read()\n'
        '    sys.stdin = io.StringIO(text)\n'
        "    _moved[:] = ['moved'] * ('moved' in text)\n"
        "    if 'raises' in text:\n        raise ValueError\n"
        "    return 0 if 'ends' in text else _main_before()\n"
    )
    ended, moved, raised, kept = (
        f'bash <<EOF\n{CALL}\necho {word}\nEOF' for word in ('ends', 'moved', 'raises', 'x')
    )
    with _folder() as where:
        report = _compare(where, 'uv_enforce', ends, [ended, moved, raised, kept])
    assert _commands(report.regressions) == [ended, moved, raised], report
    assert report.raised == {'baseline': 0, 'candidate': 1}, report.raised
    for case in report.regressions:
        assert case.lost == [hd.AT_THE_ENTRY], case
        assert 'at the entry' in case.before and 'at the entry' in case.after, case


def test_each_way_to_stop_a_tool_is_a_deny():
    says = {'hookSpecificOutput': {'permissionDecision': 'deny'}}
    asks = {'hookSpecificOutput': {'permissionDecision': 'ask'}}
    for status, answer, deny in (
        (2, '', True),
        (0, json.dumps(says), True),
        (0, json.dumps({'decision': 'block'}), True),
        (0, json.dumps(asks), False),
        (0, '', False),
        (0, 'deny', False),
        (0, '["deny"]', False),
        (1, '', False),
    ):
        assert hd._is_deny(status, answer.encode()) is deny, (status, answer)


def test_a_script_that_does_not_deny_what_its_main_denies_exits_2():
    for hook, command in (('owner_acts_gate', GIT), ('uv_enforce', CALL)):
        with _folder() as where:
            hooks = _side(where / 'candidate', hook)
            module = hooks / f'{hook}.py'
            code = module.read_text(encoding='utf-8').partition(GUARD)[0]
            module.write_text(code + '\n', encoding='utf-8', newline='\n')
            with _starts():
                code, out = _main_on(where, hook, '', [command])
        assert code == 2 and 'candidate' in out and 'as a script' in out, (code, out)


def test_a_hook_that_denies_only_after_other_commands_or_without_its_log_exits_2():
    # The harness fills the cache of the 0.31.0 copy before it asks, and a script starts without.
    needs_the_cache = (
        '\n\n_with_the_cache = _frozen_acts\n\n\ndef _frozen_acts(command, shell, cwd):\n'
        '    return _with_the_cache(command, shell, cwd) if _frozen_cache else []\n'
    )
    log_raises = (
        '\n\n_logs_before = append_logs\n\n\ndef append_logs(entries):\n'
        "    if any('@' in str(entry.get('key')) for entry in entries):\n"
        '        raise SystemExit(1)\n    _logs_before(entries)\n'
    )
    for change, command in (
        (needs_the_cache, 'env -C 2>&1-. setx FOO bar'),
        (log_raises, 'claude plugin install x@y'),
    ):
        with _folder() as where, _starts(2):
            commands = [GIT, 'git config --global user.email x@y', command]
            code, out = _main_on(where, 'owner_acts_gate', change, commands)
        assert code == 2 and 'as a script' in out and ascii(command) in out, (code, out)


def test_the_starts_take_one_command_of_each_pair_of_reader_and_acts():
    one, two, three = 'setx FOO bar', GIT, 'claude plugin rm x@y'
    commands = [one, 'setx FOO other', two, three, 'echo x']
    with _folder() as where, _starts(2):
        code, out = _main_on(where, 'owner_acts_gate', '\n\nCHANGED = True\n', commands)
    assert code == 0, out
    assert 'started as a script' in out and 'baseline 2, 1 left out' in out, out
    assert 'candidate 2, 1 left out' in out, out


def test_the_starts_go_through_the_readers_and_families_before_a_second_of_any():
    def pair(*acts):
        return tuple(('new', act) for act in acts)

    pairs = {
        pair('family 3 A'): 'a',
        pair('family 3 B'): 'b',
        pair('family 3 C'): 'c',
        pair('family 4 A'): 'd',
        (('frozen', 'family 3 A'),): 'e',
        pair('family 4 B', 'family 3 A'): 'f',
        pair('family 4 B'): 'g',
    }
    assert hd._in_turns(pairs) == ['a', 'd', 'e', 'f', 'b', 'g', 'c']


def _rewired(where: Path, hook: str, change) -> None:
    """A candidate that differs in its hooks.json alone: `change` gets its PreToolUse entries."""
    wiring = _side(where / 'candidate', hook) / 'hooks.json'
    content = json.loads(wiring.read_text(encoding='utf-8'))
    change(content['hooks'], hook)
    wiring.write_text(json.dumps(content), encoding='utf-8')


def _entry_of(hooks: dict, hook: str) -> dict:
    return next(e for e in hooks['PreToolUse'] if f'/{hook}.py' in json.dumps(e))


def test_a_tool_that_the_matcher_no_longer_names_is_a_regression():
    def narrow(hooks, hook):
        _entry_of(hooks, hook)['matcher'] = 'Bash'

    def remove(hooks, hook):
        hooks['PreToolUse'].remove(_entry_of(hooks, hook))

    def widen(hooks, hook):
        _entry_of(hooks, hook)['matcher'] = '*'

    for hook, change, lost in (
        ('uv_enforce', remove, ['Bash', 'PowerShell']),
        ('owner_acts_gate', narrow, ['Edit', 'MultiEdit', 'NotebookEdit', 'PowerShell', 'Write']),
        ('uv_enforce', widen, []),
    ):
        with _folder() as where:
            _rewired(where, hook, change)
            baseline = _side(where / 'baseline', hook)
            cases = hd._unmatched_tools(hook, where / 'candidate' / 'hooks', baseline)
        assert [case.lost for case in cases] == [[tool] for tool in lost], (hook, cases)
    with _folder() as where:
        _rewired(where, 'uv_enforce', narrow)
        code, out = _main_on(where, 'uv_enforce', '', [CALL])
        assert code == 1 and 'regressions 1' in out, (code, out)
        assert 'hooks.json: PreToolUse on PowerShell' in out, out
        entry = {'hook': 'uv_enforce', 'tag': TAG['uv_enforce'], 'reason': 'on purpose'}
        extra = ['--accepted', _accepted(where, {**entry, 'class': 'hooks.json'})]
        code, out = _main_on(where, 'uv_enforce', '', [CALL], extra=extra)
        assert code == 0 and 'accepted 1' in out, (code, out)


# ------------------------------------------------------------------- the accepted loosenings


def _accepted(where: Path, *entries: dict) -> Path:
    path = where / 'accepted.json'
    path.write_text(json.dumps(list(entries)), encoding='utf-8')
    return path


def test_an_accepted_case_passes_and_is_counted_and_an_entry_for_another_tag_is_stale():
    one, two = f'bash <<EOF\n{CALL}\nEOF', f'sh <<EOF\n{CALL}\nEOF'
    corpus = {one: 'first class', two: 'second class'}
    mine = {'hook': 'uv_enforce', 'tag': TAG['uv_enforce'], 'reason': 'on purpose'}
    with _folder() as where:

        def run(*entries):
            extra = ['--accepted', _accepted(where, *entries)]
            return _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY, corpus, extra=extra)

        code, out = run({**mine, 'command': one}, {**mine, 'class': 'second class'})
        assert code == 0, out
        assert 'accepted 2' in out and 'on purpose' in out and 'stale' not in out, out
        other = {**mine, 'tag': 'engineering-discipline--v0.0.1', 'class': 'first class'}
        code, out = run({**mine, 'command': two}, other)
        assert code == 1 and 'accepted 1' in out and 'regressions 1' in out, out
        assert 'stale' in out and 'engineering-discipline--v0.0.1' in out, out


def test_an_accepted_entry_that_cannot_be_read_exits_2():
    good = {'hook': 'uv_enforce', 'tag': TAG['uv_enforce'], 'reason': 'x', 'command': 'x'}
    for change in (
        {'reason': ''},
        {'hook': 'nosuch'},
        {'class': 'both'},
        {'command': None},
        {'extra': 1},
    ):
        with _folder() as where:
            extra = ['--accepted', _accepted(where, {**good, **change})]
            code, out = _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY, [CALL], extra=extra)
        assert code == 2 and 'accepted' in out, (change, code, out)


# ------------------------------------------------------------ the sides, and what is an error


def test_a_side_that_is_only_half_loaded_exits_2():
    for hook, missing, word, side in (
        ('owner_acts_gate', 'governed_home.py', 'GOVERNED_FILES', 'candidate'),
        ('owner_acts_gate', 'owner_acts_gate_0_31_0.py', '_frozen_reader', 'baseline'),
        ('uv_enforce', 'hook_log.py', 'hook_log', 'baseline'),
        ('uv_enforce', 'uv_enforce.py', 'uv_enforce.py', 'candidate'),
    ):
        with _folder() as where:
            for name in ('candidate', 'baseline'):
                _side(where / name, hook)
            (where / side / 'hooks' / missing).unlink()
            code, out = _main_on(where, hook, '', [GIT, CALL])
        assert code == 2 and word in out and side in out, (hook, missing, side, code, out)


def test_a_function_the_harness_asks_for_that_is_missing_exits_2():
    for hook, name in (('uv_enforce', 'blocked_match'), ('owner_acts_gate', '_frozen_acts')):
        with _folder() as where:
            code, out = _main_on(where, hook, f'\n\ndel {name}\n', [GIT, CALL])
        assert code == 2 and name in out, (name, code, out)


def test_a_side_that_outlives_its_time_limit_exits_2():
    before = hd.SIDE_LIMIT
    hd.SIDE_LIMIT = 1.0
    began = time.monotonic()
    try:
        with _folder() as where:
            code, out = _main_on(where, 'uv_enforce', '\n\nimport time\n\ntime.sleep(90)\n', [CALL])
    finally:
        hd.SIDE_LIMIT = before
    assert code == 2 and 'time limit' in out, (code, out)
    assert time.monotonic() - began < 60


def test_the_ci_job_has_a_time_limit():
    workflow = (ROOT / '.github' / 'workflows' / 'ci.yml').read_text(encoding='utf-8')
    job = re.split(r'\n  (?=[\w#])', workflow.partition('\n  hook-differential:\n')[2])[0]
    assert 'hook_differential.py' in job and re.search(r'\n    timeout-minutes: \d+\n', job), job


def test_an_empty_corpus_and_one_that_blocks_nothing_exit_2():
    with _folder() as where:
        code, out = _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY, [])
        assert code == 2 and 'empty' in out, out
        code, out = _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY, ['echo x'])
        assert code == 2 and 'nothing to block' in out, out


def _git(repo: Path, *args: str) -> None:
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
    for role in ('AUTHOR', 'COMMITTER'):
        env.update({f'GIT_{role}_NAME': 'x', f'GIT_{role}_EMAIL': 'x@example.invalid'})
    subprocess.run(  # noqa: S603 - fixed argv, no shell
        ['git', '-C', str(repo), *args],  # noqa: S607 - git from PATH
        check=True,
        capture_output=True,
        timeout=60,
        env=env,
    )


def test_the_baseline_is_the_newest_release_by_version_number_that_is_an_ancestor():
    with _folder() as where:
        repo = where / 'repo'
        hooks = _side(repo / 'plugins' / 'engineering-discipline', 'uv_enforce')
        _git(repo, 'init', '-q', '-b', 'main')
        _git(repo, 'config', 'core.autocrlf', 'false')
        _git(repo, 'add', '-A')
        _git(repo, 'commit', '-q', '-m', 'one')
        code, out = _main(['uv_enforce'], repo=repo)
        assert code == 2 and 'engineering-discipline--v' in out, (code, out)
        for version in ('0.9.0', '0.10.0'):
            _git(repo, 'tag', f'engineering-discipline--v{version}')
        _git(repo, 'checkout', '-q', '-b', 'side')
        _git(repo, 'commit', '-q', '--allow-empty', '-m', 'two')
        _git(repo, 'tag', 'engineering-discipline--v0.11.0')
        _git(repo, 'checkout', '-q', 'main')
        code, out = _main(['uv_enforce'], repo=repo)
        assert code == 0 and 'unchanged since engineering-discipline--v0.10.0' in out, (code, out)
        module = hooks / 'uv_enforce.py'
        text = module.read_text(encoding='utf-8')
        module.write_text(text + SKIPS_EVERY_BODY, encoding='utf-8', newline='\n')
        code, out = _main(
            ['uv_enforce'],
            repo=repo,
            corpora={'uv_enforce': {f'bash <<EOF\n{CALL}\nEOF': 'a class'}},
        )
        assert code == 1 and 'engineering-discipline--v0.10.0' in out, (code, out)


def test_an_unchanged_folder_prints_unchanged_and_exits_0():
    def no_corpus():
        raise AssertionError('the corpus was read')

    for hook, tag in TAG.items():
        with _folder() as where, _bash_never_starts():
            candidate = _side(where / 'candidate', hook)
            baseline = _side(where / 'baseline', hook)
            module = candidate / f'{hook}.py'
            text = module.read_bytes().replace(b'\r\n', b'\n')
            module.write_bytes(text.replace(b'\n', b'\r\n'))
            (candidate / 'test_more.py').write_text('x', encoding='utf-8')
            (candidate / '__pycache__').mkdir()
            (candidate / '__pycache__' / 'x.pyc').write_bytes(b'x')
            argv = [hook, '--candidate-dir', candidate, '--baseline-dir', baseline]
            code, out = _main(argv, corpora={hook: no_corpus})
            assert code == 0 and f'unchanged since {tag}' in out, (code, out)
            # A file added beside the hook is a change: the hook may import it.
            (candidate / 'more.py').write_text('x', encoding='utf-8')
            code, out = _main(argv, corpora={hook: {}})
            assert code == 2 and 'unchanged' not in out, (code, out)


def test_a_folder_option_needs_exactly_one_hook():
    with _folder() as where:
        hooks = _side(where / 'one', 'uv_enforce')
        for argv in (
            ['--baseline-dir', hooks],
            ['uv_enforce', 'owner_acts_gate', '--candidate-dir', hooks],
            ['nosuch_hook'],
            ['uv_enforce', '--sample', '0'],
        ):
            code, out = _main(argv)
            assert code == 2, (argv, code, out)


def test_a_tightened_case_exits_0_and_is_counted():
    with _folder() as where:
        commands = [f'bash <<EOF\n{CALL}\nEOF', CALL]
        code, out = _main_on(where, 'uv_enforce', '', commands, before=SKIPS_EVERY_BODY)
    assert code == 0 and 'tightened 1' in out and 'blocked by the baseline 1' in out, (code, out)


def test_the_folder_the_harness_was_started_from_is_unchanged_after_a_run():
    def listing(folder: Path) -> dict:
        files = [p for p in folder.rglob('*') if p.is_file()]
        return {p.relative_to(folder).as_posix(): p.read_bytes() for p in files}

    commands = [
        f'cat > notes.md <<EOF && bash notes.md\n{CALL}\nEOF',
        f'cd repo && tee f <<EOF | bash\n{CALL}\nEOF',
    ]
    with _folder() as where:
        started = where / 'started'
        started.mkdir()
        (started / 'f').write_text('x', encoding='utf-8')
        for name in ('candidate', 'baseline'):
            _side(where / name, 'uv_enforce', SKIPS_EVERY_BODY if name == 'candidate' else '')
        before = listing(where)
        back = Path.cwd()
        os.chdir(started)
        try:
            code, out = _main_on(where, 'uv_enforce', '', commands)
        finally:
            os.chdir(back)
        assert code == 1 and 'regressions 2' in out, (code, out)
        assert listing(where) == before


def test_the_counts_and_what_is_not_compared_are_printed():
    with _folder() as where:
        commands = [f'bash <<EOF\n{"x=1;" * k} {CALL}\nEOF' for k in range(5)]
        code, out = _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY, commands, extra=['--sample', 2])
        assert code == 1, out
        for count in ('read 2', 'blocked by the baseline 2', 'loosened 2', 'harmless 0'):
            assert count in out, (count, out)
        for count in ('accepted 0', 'tightened 0', 'set apart 0', 'raised 0'):
            assert count in out, (count, out)
        line = next(x for x in out.splitlines() if x.startswith('not compared'))
        words = ('PowerShell', 'authorizes', 'time limit', 'absolute path', 'login')
        words += ('series_guard.py', 'another harness', 'corpus', 'state', 'log')
        for word in words:
            assert word in line, (word, line)


def test_an_example_of_each_kind_that_is_only_counted_is_printed():
    raises = (
        '\n\n_before = verdict\n\n\ndef verdict(command, *rest):\n'
        "    return 1 / 0 if 'raise' in command else _before(command, *rest)\n"
    )
    harmless = f'cat <<EOF && echo ok\n{CALL}\nEOF'
    apart = f'bash <<EOF )\n{CALL}\nEOF'
    raised = 'echo raise'
    with _folder() as where:
        commands = [harmless, apart, raised]
        code, out = _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY + raises, commands)
    assert code == 0, out
    for kind, command, said in (
        ('harmless', harmless, 'no blocked call ran'),
        ('set apart', apart, 'refused'),
        ('raised', raised, 'candidate'),
    ):
        line = next((x for x in out.splitlines() if f'{kind}, such as' in x), '')
        assert ascii(command) in line and said in line, (kind, out)


def test_a_bash_older_than_the_syntax_of_the_corpus_is_refused():
    with _folder() as where:
        bash = where / 'bash'
        bash.write_bytes(b'')
        found = {'bash': str(bash)}.get
        for version, taken in (((3, 2), None), ((4, 0), None), ((4, 1), bash), ((5, 3), bash)):
            seen = hd.find_bash(windows=False, which=found, version=lambda _, v=version: v)
            assert seen == taken, (version, seen)
        # One whose version does not read is left to the runner, which proves what it starts.
        assert hd.find_bash(windows=False, which=found, version=lambda _: None) == bash
    assert hd._version(hd.find_bash()) >= (4, 1)


def test_two_runs_of_a_generator_give_the_same_corpus():
    for generate in (corpora.uv_enforce_corpus, corpora.owner_acts_corpus):
        first, second = generate(), generate()
        assert list(first.items()) == list(second.items())
        assert len(first) > 3000 and all(first.values())


if __name__ == '__main__':
    # Two at a time, each process with its own globals and folder, which some tests change.
    with ProcessPoolExecutor(2) as _pool:
        _runs = []
        for _name, _fn in sorted(globals().items()):
            if _name.startswith('test_') and callable(_fn):
                _runs.append(_pool.submit(_fn))
        for _run in _runs:
            _run.result()
    print('ok: hook differential')
