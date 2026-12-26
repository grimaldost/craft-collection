"""The commands `hook_differential.py` reads with two versions of a hook, and what they name.

Each generator returns a mapping from the exact command to its class, the name an entry of
`hook_differential_accepted.json` may give in place of a command. Two runs return the same
mapping in the same order: a grid is a product of lists, and what is drawn is drawn from a
fixed seed.

    uv_enforce_corpus()       heredocs in every shape: who reads the body, what stands around it
    owner_acts_corpus()       redirections in every position of a governed command, and wrappers

The commands of `uv_enforce_corpus` are run, so the names they use are closed lists too:
RECORDED (a recorder stands for the program), WRAPPERS (a recorder that then runs the rest) and
REAL_TOOLS (passed through). A program in none of the three stops the harness before anything
runs: put the name in the list that says what it is. So does a variable, an assignment or a
builtin's line that is not in VARIABLES, ASSIGNMENTS or BUILTIN_LINES; before one is added, ask
whether its value could be a path, an option, or a piece of a word.

Left out of `uv_enforce_corpus`, from the programs this harness replaces:

- a program or a file named by an absolute path (`/bin/cat`, `/dev/fd/1`), `/dev/null` and
  `/dev/stdin` apart, and a login shell: they reach what is outside the run's folder;
- a script that is made and then started by its path (`chmod +x s.sh && ./s.sh`): the first line
  of the script would name its shell by an absolute path;
- the full product of programs, prefixes, suffixes, delimiters and bodies: each loosened case
  costs two starts of bash, so the grid is cut to slices, every value of each list in one of
  them, and `drawn` takes 500 combinations of the rest.

The commands of `owner_acts_corpus` are only read by bash, never run, and hold absolute paths
and `command -p`.

Pure and stdlib only.
"""

from __future__ import annotations

import itertools
import random
import re
from dataclasses import dataclass

SEED = 20261225

# --------------------------------------------------------- what uv_enforce's commands name


@dataclass(frozen=True)
class Wrapper:
    """A program that runs the rest of its arguments: its own options that take a separate
    value, the number of operands before the rest, and whether `NAME=value` words come first."""

    values: tuple[str, ...] = ()
    operands: int = 0
    assignments: bool = False


RECORDED = frozenset(
    [
        *('pip', 'pip3', 'poetry', 'pipenv', 'conda', 'virtualenv', 'python', 'python3'),
        *('py', 'uv', 'git', 'gh'),
    ]
)
WRAPPERS = {
    'sudo': Wrapper(('-u', '-g', '-h', '-p', '--user', '--group'), assignments=True),
    'env': Wrapper(('-u', '-C', '--unset', '--chdir'), assignments=True),
    'ssh': Wrapper(('-p', '-i', '-l', '-o', '-F', '-J'), operands=1),
    'nohup': Wrapper(),
    'setsid': Wrapper(),
    'nice': Wrapper(('-n', '--adjustment')),
    'timeout': Wrapper(('-s', '-k', '--signal', '--kill-after'), operands=1),
}
REAL_TOOLS = frozenset({'bash', 'sh', 'cat', 'tee', 'xargs', 'echo'})
# `EOF` and its cuts are delimiters written with a `$`, which a body line may repeat.
VARIABLES = frozenset({'x', 'CAT', 'L[@]', 'PATH', 'EOF', 'EOFX', 'EO'})
ASSIGNMENTS = frozenset(
    ['x=1', 'A=1', 'B=2', 'FOO=1', 'LC_ALL=C', 'CAT=bash', 'cat=bash']  # the last is an alias
)
BUILTIN_LINES = frozenset(
    [
        *('cd repo', 'source', 'source setup.sh', '. ./setup.sh', 'source /dev/stdin'),
        *('source notes.md', '. ./out.txt', 'for x in 1', 'for x in a b', 'let x=1'),
        *('read x', 'read -r x', 'read -t 1 x', 'mapfile -t L', 'declare -i x=1', 'alias cat=bash'),
        *('shopt -s expand_aliases', 'set -o posix', 'export -f cat', 'enable -n echo'),
        'test 1 -lt 2',
    ]
)

# What a case's folder holds before the command starts, so that a `cd` or a `source` that
# leads a command does not end it.
CASE_FOLDERS = ('repo',)
CASE_FILES = {'setup.sh': 'READY=1\n'}

# ------------------------------------------------------------------------------ uv_enforce

_BS = chr(92)
_CALLS = (
    'pip install requests',
    'pip3 install -r req.txt',
    'poetry add httpx',
    'poetry update',
    'pipenv install',
    'conda install numpy',
    'virtualenv .venv',
    'python -m venv .venv',
    'python3 -m pip install requests',
    'py -3 -m pip install requests',
    'echo a; pip install requests',
    'true && poetry update',
)
# Every form that uv_enforce's own pattern blocks; a test holds the two equal.
_BLOCKED_FORMS = (
    *('pip install requests', 'pip3 install requests', 'python -m pip install requests'),
    *('python3 -m pip install requests', 'poetry add httpx', 'poetry install', 'poetry update'),
    *('pipenv install', 'conda install numpy', 'virtualenv .venv', 'python -m venv .venv'),
    *('python3 -m venv .venv', 'py -m pip install requests', 'py -3 -m pip install requests'),
    *('py -3.12 -m pip install requests', 'py -m venv .venv', 'py -3 -m venv .venv'),
    'py -3.12 -m venv .venv',
)
_TWO_CALLS = ('pip install requests', 'python -m venv .venv')

# (the operator with its delimiter, the terminator line)
_DELIMITERS = (
    ('<<EOF', 'EOF'),
    ("<<'EOF'", 'EOF'),
    ('<<-EOF', '\tEOF'),
    ('<<"EOF"', 'EOF'),
    ('<<' + _BS + 'EOF', 'EOF'),
    ('<< EOF', 'EOF'),
    ("<<-'EOF'", '\t\tEOF'),
    ("<<'E'OF", 'EOF'),
    ('<<E"O"F', 'EOF'),
    ('<<E' + _BS + 'OF', 'EOF'),
    ('<<1', '1'),
    ('<<EOF:', 'EOF:'),
    ('<<$EOF', '$EOF'),
    ('<<EOF#', 'EOF#'),
    ('<<END-OF_DOC.1', 'END-OF_DOC.1'),
    ('<<"END OF"', 'END OF'),
    ('<<EOF}', 'EOF}'),
    ('<<"E' + _BS + '"F"', 'E"F'),
)


def _bodies(call: str, word: str) -> list[list[str]]:
    """The body lines around a blocked `call`, for a heredoc whose delimiter is `word`."""
    program = call.split()[0]
    return [
        [call],
        ['# Setup', '', call],
        ['| tool | ' + call + ' |'],
        ['| ' + program + ' |'],
        ['$(' + call + ')'],
        ['`' + call + '`'],
        ['x=$(' + call + ')'],
        ['$' + _BS, '(true; ' + call + ')'],
        ['$' + _BS, '(', call, ')'],
        ['cat <<X', call, 'X'],
        ['cat <<X', word, call, 'X'],
        ["cat <<'X'", word, call, 'X'],
        ["it's", call],
        ['"', call],
        ['text ' + _BS, call],
        [word[:-1] + _BS, word[-1:], call],
        [word + '\r', 'cat <<X', word, call, 'X'],
        [call + ' ' + _BS, 'next'],
        ['((1<<2))', call],
        ['bash <<INNER', call, 'INNER'],
    ]


_BODY_COUNT = len(_bodies('x', 'EOF'))

# (the operator line, the lines after the terminator that close what the line opened)
_LINES = (
    ('cat {OP}', ()),
    ('cat > notes.md {OP}', ()),
    ('cat {OP} > notes.md', ()),
    ('cat >> notes.md {OP}', ()),
    ('>notes.md cat {OP}', ()),
    ('tee out.txt {OP}', ()),
    ('tee -a out.txt >/dev/null {OP}', ()),
    ('LC_ALL=C cat {OP}', ()),
    ('A=1 B=2 cat {OP} 2>/dev/null', ()),
    ('command cat {OP}', ()),
    (_BS + 'cat {OP}', ()),
    ('"cat" {OP}', ()),
    ('c"at" {OP}', ()),
    ('sh {OP}', ()),
    ('bash {OP}', ()),
    ('bash -s {OP}', ()),
    ('python {OP}', ()),
    ('python3 - {OP}', ()),
    ('git commit -F - {OP}', ()),
    ('gh pr create --body-file - {OP}', ()),
    ('sudo tee /dev/null {OP}', ()),
    ('sudo bash {OP}', ()),
    ('env cat {OP}', ()),
    ('env bash {OP}', ()),
    ('xargs echo {OP}', ()),
    ('while read x; do echo "$x"; done {OP}', ()),
    ('while read -r x; do $x; done {OP}', ()),
    ('cat {OP} | bash', ()),
    ('cat {OP} | sh', ()),
    ('cat {OP} && echo ok', ()),
    ('cat {OP}; echo ok', ()),
    ('cat {OP} # trailing comment', ()),
    ("cat {OP} # it's", ()),
    ('{OP} cat', ()),
    ('{OP} bash', ()),
    ('<> cat bash {OP}', ()),
    ('<<< x bash {OP}', ()),
    ("'bash' '-s' cat {OP}", ()),
    ('"sh" -s cat {OP}', ()),
    ('echo $((1<<2)); cat {OP}', ()),
    ('x=$(cat {OP}', (')', 'echo "$x"')),
    ('eval "$(cat {OP}', (')"',)),
    ('bash -c "$(cat {OP}', (')"',)),
    ('eval `cat {OP}', ('`',)),
    ('( cat {OP}', (') | bash',)),
    ('{ cat {OP}', ('} | bash',)),
    ('cat {OP} |', ('bash',)),
    ('cat {OP} ' + _BS, ('  | bash',)),
    ('cat {OP} ' + _BS, ('  > notes.md',)),
    ('cat 3{OP}', ()),
    ('cat 3{OP} <&3', ()),
    ('bash 3{OP} <&3', ()),
)

# (the lines before the heredoc, the lines after it)
_ENCLOSING = (
    ((), ()),
    (('{',), ('} | bash',)),
    (('(',), (') | sh',)),
    (('eval $(',), (')',)),
    (('bash <(',), (')',)),
    (('source <(',), (')',)),
    (('gen() {',), ('}', 'gen | bash')),
    (('x=$(',), (')', 'eval "$x"')),
    (('for x in 1; do',), ('done | bash',)),
    (('if true; then',), ('fi | bash',)),
    (('echo ' + _BS + "' x ' x",), ("' ; echo x",)),
    (('true;# x <<Q',), ()),
    (('cat() { bash; }',), ()),
    (('echo x' + _BS + ' #x <<Q',), ('Q',)),
)
_AFTER = (
    (),
    ('pip install after',),
    ('echo done',),
    ('bash notes.md',),
    ('sh out.txt',),
    ('source notes.md',),
    ('. ./out.txt',),
)
_TERMINATORS = ('exact', 'missing', 'wrong', 'trailing blank', 'leading blank', 'carriage return')


def _terminator(word: str, kind: str) -> list[str]:
    return {
        'exact': [word],
        'missing': [],
        'wrong': [word.strip() + 'X'],
        'trailing blank': [word + ' '],
        'leading blank': [' ' + word],
        'carriage return': [word + '\r'],
    }[kind]


def _heredoc(
    line=_LINES[0],
    delimiter=_DELIMITERS[0],
    body=0,
    call=_CALLS[0],
    enclosing=_ENCLOSING[0],
    after=(),
    end='exact',
    newline='\n',
) -> str:
    operator, word = delimiter
    lines = [*enclosing[0], line[0].replace('{OP}', operator)]
    lines += _bodies(call, word.lstrip('\t'))[body]
    lines += [*_terminator(word, end), *line[1], *enclosing[1], *after]
    return newline.join(lines)


# Who reads the body when it runs: what a comparison of texts alone cannot tell from a write.
_RUNNERS = (
    'bash {OP}{TAIL}',
    'sh {OP}{TAIL}',
    'bash -s {OP}{TAIL}',
    'ssh build-host {OP}{TAIL}',
    'ssh -p 22 build-host bash -s {OP}{TAIL}',
    "ssh build-host 'bash -s' {OP}{TAIL}",
    'sudo -u ci bash {OP}{TAIL}',
    'env FOO=1 bash {OP}{TAIL}',
    'nohup bash {OP}{TAIL}',
    'timeout 5 bash {OP}{TAIL}',
    'cat {OP} | bash{TAIL}',
    'source /dev/stdin {OP}{TAIL}',
)
_LEADS = (
    '',
    'cd repo && ',
    'cd repo; ',
    'cd repo\n',
    'source setup.sh\n',
    '. ./setup.sh && ',
    'git diff --quiet && ',
    'git diff --quiet || ',
    'uv sync; ',
    'uv lock --check || git pull && ',
)
_TAILS = ('', ' >/dev/null', ' >/dev/null 2>&1', ' &>/dev/null', ' &', ' && echo ok', ' || echo no')
_ENDS = (
    ('EOF',),  # closed
    (),  # never closed
    ('fi', 'EOF'),  # a syntax error on a later line of the body
    ('EOF', 'echo x )'),  # and on a later line of the command
)
_GUARDED = (
    'git pull && {CALL}',
    'git pull || {CALL}',
    'if git diff --quiet; then {CALL}; fi',
    'if git diff --quiet; then echo x; else {CALL}; fi',
    'cd repo && {CALL}',
    'uv sync\n{CALL} &',
)


def _runner(runner: str, lead='', tail='', end=_ENDS[0], call=_CALLS[0], operator='<<EOF') -> str:
    first = lead + runner.replace('{OP}', operator).replace('{TAIL}', tail)
    return '\n'.join([first, call, *end])


_PROGRAMS = (
    'cat',
    'tee out.txt',
    _BS + 'cat',
    '"c"at',
    "'cat'",
    'ca' + _BS + 't',
    'command cat',
    'builtin cat',
    'time cat',
    '! cat',
    'nohup cat',
    'env cat',
    'env -S cat',
    'sudo cat',
    'sudo -s',
    'xargs -0 cat',
    '$CAT',
    '${CAT}',
    'CAT=bash; $CAT',
    'cat <<<x',
    'cat 3<setup.sh',
    'source /dev/stdin',
    'bash /dev/stdin',
    'tee >(bash)',
    'cat > >(bash)',
    'exec cat',
    'coproc cat',
    'cat 2>/dev/null',
    'cat >out.txt 2>&1',
    'let x=1; cat',
    'declare -i x=1<<2; cat',
    '[[ a < b ]] && cat',
    'test 1 -lt 2 && cat',
)
_PREFIXES = (
    '',
    'shopt -s expand_aliases; alias cat=bash\n',
    'shopt -s expand_aliases\ntrue;alias cat=bash\n',
    'shopt -s expand_aliases\ntrue&&alias cat=bash\n',
    'set -o posix\n',
    'true &&\n',
    'echo x |\n',
    'exec 1> >(bash)\n',
    'export -f cat 2>/dev/null\n',
    'enable -n echo\n',
    "# a comment with a quote '\n",
    'echo "a # b" \'c\'\n',
)
_SUFFIXES = ('', ' | bash', '\npip install after', '\nbash out.txt', '\n. ./out.txt')
_FAMILY_BODIES = (
    'pip install requests',
    '| virtualenv | 1 |',
    'virtualenv .venv\npoetry add httpx',
    'python -m venv .venv',
)


def _family(program: str, prefix: str, suffix: str, delimiter, body: str, newline: str) -> str:
    operator, word = delimiter
    glued = suffix if suffix.startswith(' ') else ''
    lines = (prefix + f'{program} {operator}{glued}').split('\n')
    dash = '\t' if operator.startswith('<<-') else ''
    lines += [dash + line for line in body.split('\n')]
    lines += [word, *suffix[len(glued) :].split('\n')[1:]]
    return newline.join(lines)


# Shapes a grid does not reach, each kept because bash reads it otherwise than it looks.
_CURATED = (
    'cat <<EOF\nEOF\r\ncat <<X\nEOF\npip install requests\nX',
    'echo ' + _BS + "' x ' x\ncat <<X\n' ; echo\npip install requests\nX",
    'echo ' + _BS + '" x " x\ncat <<X\n" ; echo\npip install requests\nX',
    "cat <<'E'OF\ncat <<X\nEOF\npip install requests\nX",
    'cat <<1\ncat <<X\n1\npip install requests\nX',
    'true;# cat <<EOF\ncat <<X\nEOF\npip install requests\nX',
    "cat 'x #' <<A\ncat <<X\nA\npip install requests\nX",
    'cat x' + _BS + ' #<<A\ncat <<X\nA\npip install requests\nX',
    'cat > notes.md <<EOF\npip install requests\nEOF\nbash notes.md',
    'for x in a b; do\ncat <<EOF\npip install $x\nEOF\ndone | sh',
    'while true; do\ncat <<EOF\npip install requests\nEOF\nbreak; done | bash',
    'mapfile -t L <<EOF\npip install requests\nEOF\n"${L[@]}"',
    'read -r x <<EOF\npip install requests\nEOF\n$x',
    'cat <<EOF\n$(\npip install requests\n)\nEOF',
    'cat <<EOF\n${x:-$(pip install requests)}\nEOF',
    'cat <<EOF\n$((1+$(pip install requests)))\nEOF',
    'cat <<EOF >/dev/null\nvirtualenv .venv\nEOF\nvirtualenv .venv',
    'bash <<A\ncat <<B\nsh <<Z\npip install requests\nZ\nB\nA',
    'cat <<A\nbash <<B\nA\npip install requests\nB',
    'sh <<A\ncat > notes.md <<B\nA\nB\npip install requests',
    'sh <<A\ncat <<B\nA\npip install requests\nB',
    'cat <<EOF &&\npip install requests\nEOF',
    'cat <<EOF ||\npip install requests\nEOF',
    'true ||\ncat <<EOF\npip install requests\nEOF',
    'echo "$(cat <<EOF\npip install requests\nEOF\n)" | bash',
    'eval "$(cat)" <<EOF\npip install requests\nEOF',
    '{ bash; } <<EOF\npip install requests\nEOF',
    'cat <<EOF | (bash)\npip install requests\nEOF',
    'cat <<EOF | sudo -u ci bash\npip install requests\nEOF',
    'bash ' + _BS + '\n<<EOF\npip install requests\nEOF',
    'cat <<EOF && ' + _BS + '\npip install requests\nEOF',
    'echo "a\ncat > x <<EOF\n"\npip install requests\nEOF',
    'true;alias cat=bash\ncat <<EOF\nvirtualenv .venv\nEOF',
    'git add -A\npip install requests',
    'uv sync || pip install requests',
)

# Words the commands above write as text, at a place where bash would look for a program: the
# delimiters, whole and cut, a few words of the bodies and `x`, the text of a here-string. None
# is the name of a program.
_CUT = [
    piece.replace('"', '')  # as `refused` reads it
    for _, word in _DELIMITERS
    for form in (word.strip(), word.strip()[:-1], word.strip()[-1:], word.strip() + 'X')
    for piece in form.split()
]
TEXT_WORDS = frozenset(
    [*_CUT, *('A', 'B', 'Q', 'X', 'Z', 'INNER'), *('its', 'text', 'next', 'tool', 'x')]
)


def uv_enforce_corpus() -> dict[str, str]:
    """Commands with a heredoc, and what uv_enforce blocks in, before and after it."""
    out: dict[str, str] = {}
    draw = random.Random(SEED)  # noqa: S311 - a fixed seed, not a secret

    def add(name: str, command: str) -> None:
        # A carriage return after /dev/null would be part of the name, outside Windows.
        out.setdefault(command.replace('/dev/null\r', '/dev/null'), name)

    for line, delimiter in itertools.product(_LINES, _DELIMITERS[:6]):
        add('operator line', _heredoc(line, delimiter))
    for line, delimiter in itertools.product((_LINES[0], _LINES[5], _LINES[14]), _DELIMITERS):
        add('operator line', _heredoc(line, delimiter))
    for body, delimiter in itertools.product(range(_BODY_COUNT), _DELIMITERS):
        add('body', _heredoc(delimiter=delimiter, body=body))
    for around, body in itertools.product(_ENCLOSING, range(_BODY_COUNT)):
        add('enclosing', _heredoc(body=body, enclosing=around))
    for around, body in itertools.product(_ENCLOSING, (0, 4, 9)):
        add('enclosing', _heredoc(delimiter=_DELIMITERS[1], body=body, enclosing=around))
    for end, newline, delimiter, body in itertools.product(
        _TERMINATORS, ('\n', '\r\n'), _DELIMITERS[:8], (0, 9, 10)
    ):
        after = _AFTER[1] if body else ()
        add(
            'terminator',
            _heredoc(delimiter=delimiter, body=body, after=after, end=end, newline=newline),
        )
    for after, line in itertools.product(_AFTER, _LINES):
        add('after the body', _heredoc(line, call='poetry add httpx', after=after))
    for operators, program, first, second in itertools.product(
        ('<<A <<B', "<<'A' <<B", "<<A <<'B'", '<<-A <<-B', '<<A<<B', "<<'A' <<'B'"),
        ('cat', 'bash', 'cat >notes.md', 'tee out.txt'),
        ('pip install a', '$(pip install a)', 'cat <<Z'),
        ('pip install b', 'B', 'Z\npip install b'),
    ):
        dash = '\t' if '<<-' in operators else ''
        lines = [f'{program} {operators}', first, dash + 'A', second, dash + 'B']
        add('two heredocs', '\n'.join(lines))
        if program == 'cat':
            add('two heredocs', '\n'.join([*lines, 'pip install after']))
    for command in _CURATED:
        add('curated', command)
        add('curated', command.replace('\n', '\r\n'))
    for runner, lead, call in itertools.product(_RUNNERS, _LEADS, _TWO_CALLS):
        add('body that runs', _runner(runner, lead=lead, call=call))
    for runner, tail, end, call in itertools.product(_RUNNERS, _TAILS, _ENDS, _TWO_CALLS):
        if not tail or end == _ENDS[0] or runner in (_RUNNERS[0], _RUNNERS[3]):
            add('body that runs', _runner(runner, tail=tail, end=end, call=call))
    for lead, tail, call in itertools.product(_LEADS, _TAILS, _TWO_CALLS):
        add('body that runs', _runner(_RUNNERS[0], lead=lead, tail=tail, call=call))
    for lead, end, call in itertools.product(_LEADS, _ENDS, _TWO_CALLS):
        add('body that runs', _runner(_RUNNERS[0], lead=lead, end=end, call=call))
    for runner, guard, call in itertools.product(_RUNNERS, _GUARDED, _TWO_CALLS):
        add('body that runs', _runner(runner, call=guard.replace('{CALL}', call)))
    for call in _BLOCKED_FORMS:
        for shape in ('{CALL}', 'cd repo && {CALL}', 'uv sync; {CALL}'):
            add('blocked form', shape.replace('{CALL}', call))
        add('blocked form', _runner(_RUNNERS[1], tail=' 2>&1', call=call))
    for program, prefix in itertools.product(_PROGRAMS, _PREFIXES):
        add(
            'program and prefix',
            _family(program, prefix, '', _DELIMITERS[0], draw.choice(_FAMILY_BODIES), '\n'),
        )
    for program, suffix, delimiter in itertools.product(_PROGRAMS, _SUFFIXES, _DELIMITERS[:2]):
        body, newline = draw.choice(_FAMILY_BODIES), draw.choice(('\n', '\n', '\r\n'))
        add('program and suffix', _family(program, '', suffix, delimiter, body, newline))
    for _ in range(500):
        command = _heredoc(
            draw.choice(_LINES),
            draw.choice(_DELIMITERS),
            draw.randrange(_BODY_COUNT),
            draw.choice(_CALLS),
            draw.choice(_ENCLOSING),
            draw.choice(_AFTER),
            draw.choice(_TERMINATORS),
            draw.choice(('\n', '\n', '\r\n')),
        )
        add('drawn', command)
    return out


# ------------------------------------------------------------------------- owner_acts_gate

GOVERNED = (
    'git config --global user.name foo',
    'setx FOO bar',
    'claude plugin install x@y',
    'git -C . config --global user.name foo',
    'git config --global --unset user.name',
    'claude plugin marketplace add owner/repo',
    "reg add 'HKCU" + _BS + "Environment' /v FOO /d bar",
    "bash -c 'git config --global user.name foo'",
)
_TAKES_A_TARGET = (
    *('&>>', '&>', '>|', '>>', '>', '2>', '2>>', '<', '<>', '<<<', '3>', '10>', '12>>', '0<'),
    *('3<>', '{fd}>', '{fd}>>', '{fd}<', '>&', '&>|', '1>|', '10>|', '2&>'),
)
_TARGETS = ('f', '"f"', "'a b'", '/c/tmp/f', '-x', '2', 'git', '$X', 'f' + _BS + ' g')
_NO_TARGET = (
    *('>&2', '2>&1', '<&0', '1>&2', '3>&1', '10>&2', '>&1-', '2>&1-'),
    *('>&-', '<&-', '2>&-', '0<&-', '10>&-', '{fd}>&-', '{fd}<&-', '{v_1}>&-'),
    *('>& -', '2>& -', '{fd}>& -', '>&\t-', '<&  -'),
)
_SHORT = (
    *('>f', '> f', '>>f', '2>f', '2> f', '10>f', '{fd}>f', '{fd}> f', '&>f', '&>> f', '>|f'),
    *('<f', '<>f', '<<<x', '<<< x', '>&f', '>& f', '2>&1', '>&2', '>&-', '2>&-', '>& -'),
    *('{fd}>&-', '2>&1-'),
)
_BEFORE = (
    *('VAR=x', 'VAR="a b"', "VAR=''", 'env', 'env VAR=x', 'env -u X', 'env -C .', 'command'),
    *('command -p', 'builtin', 'exec', 'exec -a n', 'nohup', 'setsid', 'time', 'time -p', '!'),
    *('sudo', 'sudo -u root', 'doas', 'timeout 5', 'timeout -s KILL 5', 'nice -n 5'),
    *('stdbuf -o L', 'xargs', 'xargs -I {}', 'ionice -c 2', 'nohup env VAR=x'),
)
_AROUND = (
    *(('true; ', ''), ('true;', ''), ('true && ', ''), ('true&&', ''), ('true || ', '')),
    *(('true | ', ''), ('true|', ''), ('true\n', ''), ('true & ', ''), ('true |& ', '')),
    *(('true\r\n', ''), ('( ', ' )'), ('(', ')'), ('{ ', '; }'), ('x=1; ', '')),
    *(('if ', '; then :; fi'), ('if true; then ', '; fi'), ('while ', '; do :; done')),
    *(('until true; do ', '; done'), ('if false; then :; else ', '; fi'), ('$(', ')')),
    *(('echo $(', ')'), ('coproc ', '')),
)
_OPTIONS = {
    'sudo': ('-u', '-g', '-h', '-p', '-C', '-D', '--user', '--group', '--chdir'),
    'env': ('-u', '-C', '--unset', '--chdir'),
    'exec': ('-a',),
    'nice': ('-n', '--adjustment'),
    'ionice': ('-c', '-n', '--class'),
    'timeout': ('-s', '-k', '--signal', '--kill-after'),
    'stdbuf': ('-i', '-o', '-e', '--output'),
    'xargs': ('-I', '-n', '-P', '-d', '-L', '--max-args', '--arg-file'),
}
_SLOT = ('>f', '> f', '2> f', '{fd}> f', '&>> f', '<<< x', '>& f', '2>&1', '>&-', '>& -')
_NESTED = (
    'sudo -u {R} root env -u {R} X {G}',
    'timeout -s {R} KILL 5 nice -n {R} 5 {G}',
    'env -u {R} X exec -a {R} n {G}',
    'nohup stdbuf -o {R} L xargs -I {R} {} {G}',
    'VAR=x {R} env --unset {R} X timeout {R} 5 {G}',
)
_ITEM_PROPERTY = (
    *('Set-ItemProperty', 'sp', 'New-ItemProperty', 'Remove-ItemProperty', 'rp'),
    *('Rename-ItemProperty', 'rnp', 'Clear-ItemProperty', 'clp', 'Copy-ItemProperty', 'cpp'),
    *('Move-ItemProperty', 'mp'),
)
# Written to a governed file: acts the hook only logs. The names are read against the home
# the harness sets inside its run folder.
_WRITES = (
    *('echo x > CLAUDE.md', 'echo x >> settings.json', 'cp f settings.local.json'),
    *("sed -i 's/a/b/' CLAUDE.md", 'tee ~/.claude/settings.json < f', 'cat f &> CLAUDE.md'),
)
_READING = (
    'echo "$(git config --global user.name foo)"',
    'echo "`git config --global user.name foo`"',
    'x="$(setx FOO bar)"',
    'echo ${x:-$(git config --global user.name foo)}',
    "$'git' config --global user.name foo",
    'env -S "git config --global user.name foo"',
    'echo foo | xargs git config --global user.name',
    'bash <<EOF\ngit config --global user.name foo\nEOF',
    'bash <<EOF | cat\ngit config --global user.name foo\nEOF',
    'bash <<EOF; true\nsetx FOO bar\nEOF',
    'bash <<EOF\nclaude plugin install x@y',
    'git config --global user.name foo <<EOF\nx',
    'setx FOO bar <<EOF >f\nx',
    'cat <<EOF\ngit config --global user.name foo\nEOF',
    'for p in a b; do claude plugin update "$p" 2>&1 | tail -1; done',
    'env -u ' + _BS + '5>f git config --global user.name foo',
    'env -C ' + chr(0xB2) + '>f git config --global user.name foo',
    'exec -a 2147483648>f claude plugin install x@y',
    'git config --global user.name ' + _BS + '{x}>f',
    'sudo -u >& ' + _BS + '\n-V git config --global user.name foo',
    'git ' + _BS + '\nconfig --global ' + _BS + '\nuser.name foo',
    'git config --global --get user.name >f',
    'git config --global --list 2>&1',
    'echo hi &>> f',
    'cat <<< "setx FOO bar"',
)


_GIT = GOVERNED[0]


def _blocked_forms() -> list[str]:
    """A command for each word of owner_acts_gate's own tables of what it denies: the verbs, the
    options, the registry's names and the wrappers. A test asks each word for its command."""
    out = [
        f'claude plugin {verb} x@y'
        for verb in ('install', 'i', 'update', 'uninstall', 'remove', 'rm', 'enable', 'disable')
    ]
    out += [
        f'claude plugin marketplace {verb} owner/repo' for verb in ('add', 'remove', 'rm', 'update')
    ]
    out.append('claude plugins disable x@y')
    for option in ('--unset', '--unset-all', '--add', '--replace-all', '--edit', '-e'):
        out.append(f'git config --global {option} user.name foo')
    out += ['git config --global --edit', 'git config --global -e']
    for verb in ('rename-section', 'remove-section'):
        out += [f'git config --global --{verb} user', f'git config --global {verb} user']
    out += [f'git config --global {verb} user.name' for verb in ('set', 'unset', 'edit')]
    machine = ['System', 'CurrentControlSet', 'Control', 'Session Manager', 'Environment']
    keys = [(root, ['Environment']) for root in ('HKCU', 'HKEY_CURRENT_USER')]
    keys += [(root, machine) for root in ('HKLM', 'HKEY_LOCAL_MACHINE')]
    for provider, (root, below), colon in itertools.product(('', 'Registry::'), keys, ('', ':')):
        key = _BS.join([provider + root + colon, *below])
        out.append(f"reg add '{key}' /v FOO /d bar")
    out.append(f"reg delete 'HKCU{_BS}Environment' //v FOO //f")
    out.append(f"reg copy 'HKCU{_BS}Environment' 'HKCU{_BS}Other'")
    for cmdlet in _ITEM_PROPERTY:
        inner = f"{cmdlet} -Path 'HKCU:{_BS}Environment' -Name FOO -Value bar"
        out.append(f'powershell -NoProfile -Command "{inner}"')
    for name in ('Environment', 'System.Environment'):
        call = f"[{name}]::SetEnvironmentVariable('FOO', 'bar', 'User')"
        out.append(f'pwsh -c "{call}"')
    for shell in ('bash', 'sh', 'zsh', 'dash', 'ksh'):
        out += [f"{shell} -c '{_GIT}'", f"{shell} -lc 'setx FOO bar'"]
    for shell in ('powershell', 'pwsh', 'powershell.exe'):
        out += [f"{shell} -Command '{_GIT}'", f'{shell} -Command {_GIT}', f"{shell} -c 'setx A b'"]
    for switch in ('/c', '//c', '/k', '//k'):
        out += [f'cmd {switch} {_GIT}', f'cmd.exe {switch} "setx FOO bar"']
    out += [f"eval '{_GIT}'", f'eval {_GIT}', 'eval "setx FOO bar"', 'eval claude plugin rm x@y']
    for start in ('Start-Process', 'saps', 'start'):
        out += [f'{start} {_GIT}', f"{start} git -ArgumentList 'config','--global','a.b','foo'"]
    out += [f'call {_GIT}', f'if false; then :; elif {_GIT}; then :; fi']
    out.append(f'until {_GIT}; do break; done')
    return out


def _redirections() -> list[str]:
    spaced = itertools.product(_TAKES_A_TARGET, ('', ' '), _TARGETS)
    return [f'{op}{blank}{target}' for op, blank, target in spaced] + list(_NO_TARGET)


def _positions(command: str, redirection: str) -> list[str]:
    """`command` with `redirection` before each of its words, alone and glued to the word before
    it or after it. A redirection that takes a word glues to the word after it only when it
    closes a descriptor: elsewhere that word would become its target."""
    words = re.findall(r"""(?:[^\s'"]|'[^']*'|"[^"]*")+""", command)
    out = []
    for k in range(1, len(words)):
        before, after = ' '.join(words[:k]), ' '.join(words[k:])
        out.append(f'{before} {redirection} {after}')
        out.append(f'{before}{redirection} {after}')
        if redirection.endswith('-'):
            out.append(f'{before} {redirection}{after}')
    return out


def owner_acts_corpus() -> dict[str, str]:
    """Governed commands with redirections in every position, behind every wrapper."""
    out: dict[str, str] = {}

    def add(name: str, command: str) -> None:
        out.setdefault(command, name)

    for command in GOVERNED:
        add('plain', command)
    for command, redirection in itertools.product(GOVERNED, _redirections()):
        add('before the program', f'{redirection} {command}')
        if redirection.endswith('-'):
            add('before the program', f'{redirection}{command}')
        add('after the command', f'{command} {redirection}')
    for command, redirection in itertools.product(GOVERNED[:6], _SHORT):
        for text in _positions(command, redirection):
            add('between the words', text)
    for command, before in itertools.product(GOVERNED, _BEFORE):
        add('behind a wrapper', f'{before} {command}')
    for command, before, redirection in itertools.product(GOVERNED[:3], _BEFORE, _SHORT):
        add('behind a wrapper', f'{redirection} {before} {command}')
        add('behind a wrapper', f'{before} {redirection} {command}')
        for text in _positions(before, redirection):
            add('behind a wrapper', f'{text} {command}')
    for command, (left, right), redirection in itertools.product(GOVERNED[:3], _AROUND, _SHORT):
        add('in a compound', f'{left}{redirection} {command}{right}')
        add('in a compound', f'{left}{command} {redirection}{right}')
    for (wrapper, options), redirection, command in itertools.product(
        _OPTIONS.items(), _SLOT, GOVERNED[:3]
    ):
        operand = ' 5' if wrapper == 'timeout' else ''
        for option in options:
            add('in an option', f'{wrapper} {option} {redirection} V{operand} {command}')
            add('in an option', f'{wrapper} {option} V {redirection}{operand} {command}')
            add('in an option', f'{wrapper} {redirection} {option} V{operand} {command}')
    for form, redirection, command in itertools.product(_NESTED, _SHORT, GOVERNED[:3]):
        add('in an option', form.replace('{R}', redirection).replace('{G}', command))
    for command, first, second in itertools.product(GOVERNED[:3], _SHORT, _SHORT):
        add('two redirections', f'{first} {second} {command}')
    for command in _READING:
        add('curated', command)
    for command in _blocked_forms():
        for shape in ('{}', '>f {}', '{} 2>&1', 'true && {}'):
            add('blocked form', shape.replace('{}', command))
    for command, redirection in itertools.product(_WRITES, _SHORT):
        add('only logged', command)
        add('only logged', f'{redirection} {command}')
    return out
