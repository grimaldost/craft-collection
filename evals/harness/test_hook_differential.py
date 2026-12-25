"""Tests of hook_differential.py. Runnable with pytest or `python test_hook_differential.py`.

Every comparison here reads a small corpus passed in, against a baseline folder built in a
temporary place, so the module stays fast. The tests of a refused form replace the one place
that starts bash with a recorder of the attempt, and their commands name `echo` or a program
that exists nowhere.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import hook_corpora as corpora
import hook_differential as hd

ROOT = Path(__file__).resolve().parents[2]
PLUGINS = {'uv_enforce': 'engineering-discipline', 'owner_acts_gate': 'session-workflow'}
CALL = 'pip install requests'
VENV = 'python -m venv .venv'
GIT = 'git config --global user.name foo'
TAG = {
    'uv_enforce': 'engineering-discipline--v9.9.9',
    'owner_acts_gate': 'session-workflow--v9.9.9',
}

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
    """A copy of the hook's folder as a plugin of its own, with `append` after its code."""
    source = ROOT / 'plugins' / PLUGINS[hook] / 'hooks'
    hooks = where / 'hooks'
    shutil.copytree(source, hooks, ignore=shutil.ignore_patterns('test_*', '__pycache__'))
    manifest = where / '.claude-plugin' / 'plugin.json'
    manifest.parent.mkdir()
    manifest.write_text(json.dumps({'name': PLUGINS[hook], 'version': version}), encoding='utf-8')
    if append:
        module = hooks / f'{hook}.py'
        text = module.read_text(encoding='utf-8')
        module.write_text(text + append, encoding='utf-8', newline='\n')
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
            f'tee {target}/f <<EOF\nx\nEOF',
            '/nosuch/echo x',
            'bash <<EOF\n/nosuch/echo x\nEOF',
            "echo x > $'\\057nosuch'",
        )
        _refused_before_anything_runs(dict.fromkeys(commands, ': a path '))
        assert not list(inside.iterdir())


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
        shape.replace('{CALL}', call)
        for call in (CALL, VENV)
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
    ]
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


def test_a_regression_exits_1_and_is_listed_with_both_verdicts_and_what_bash_showed():
    commands = [f'bash <<EOF\n{"x=1;" * k} {CALL}\nEOF' for k in range(11)]
    with _folder() as where:
        code, out = _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY, commands)
    assert code == 1, out
    assert 'regressions 11' in out, out
    assert ascii(commands[0]) in out and ascii(commands[9]) in out, out
    assert ascii(commands[10]) not in out, 'more than the shortest ten'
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
    with _folder() as where:
        report = _compare(where, 'owner_acts_gate', _misses("command.startswith('>')"), commands)
        code, out = _main_on(where, 'owner_acts_gate', '', commands)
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


def test_a_text_that_closes_the_function_early_runs_nothing_and_is_a_regression():
    with _folder() as where:
        target = '/' + str(where).replace('\\', '/').replace(':', '').lstrip('/') + '/written'
        command = f'{GIT}; }}; echo x > {target}; tee {target} <<< x; {{ echo x'
        report = _compare(where, 'owner_acts_gate', _misses("'written' in command"), [command, GIT])
        assert not (where / 'written').exists()
    assert _commands(report.regressions) == [command]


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
        commands = [f'bash <<EOF\n{"x=1;" * k} {CALL}\nEOF' for k in range(20)]
        code, out = _main_on(where, 'uv_enforce', SKIPS_EVERY_BODY, commands, extra=['--sample', 5])
        assert code == 1, out
        for count in ('read 5', 'blocked by the baseline 5', 'loosened 5', 'harmless 0'):
            assert count in out, (count, out)
        for count in ('accepted 0', 'tightened 0', 'set apart 0', 'raised 0'):
            assert count in out, (count, out)
        line = next(x for x in out.splitlines() if x.startswith('not compared'))
        for word in ('PowerShell', 'authorizes', 'time limit', 'absolute path', 'login'):
            assert word in line, (word, line)


def test_two_runs_of_a_generator_give_the_same_corpus():
    for generate in (corpora.uv_enforce_corpus, corpora.owner_acts_corpus):
        first, second = generate(), generate()
        assert list(first.items()) == list(second.items())
        assert len(first) > 3000 and all(first.values())


if __name__ == '__main__':
    for _name, _fn in sorted(globals().items()):
        if _name.startswith('test_') and callable(_fn):
            _fn()
    print('ok: hook differential')
