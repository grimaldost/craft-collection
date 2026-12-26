#!/usr/bin/env python3
"""Compare a hook that reads shell text with its last release, over generated commands.

    python evals/harness/hook_differential.py                      # both hooks
    python evals/harness/hook_differential.py uv_enforce
    python evals/harness/hook_differential.py uv_enforce --baseline-dir <a hooks/ folder>

Three hooks decide by reading shell text. Two are compared here, `uv_enforce` and
`owner_acts_gate`: their tests are lists of examples, and what found every regression across the
rounds that changed them was a comparison over generated commands, which is this one. The third,
`series_guard` of session-workflow, is not compared yet; the last line printed says so.

The candidate is the working tree, or the folder `--candidate-dir` names. The baseline is the
same `hooks/` folder at the plugin's newest release tag, by version number, that is an ancestor
of HEAD, or the folder `--baseline-dir` names, whose release is the version in the plugin
manifest beside it. When the two folders are equal, leaving out tests, line endings and what git
ignores, the harness prints `unchanged since <tag>` and reads no corpus. Otherwise each side
reads the corpus of `hook_corpora.py` in a process of its own, twice for each command: with the
functions the hook reads with, and through its `main`, a PreToolUse payload on stdin and a deny or
none out. The tools that `hooks.json` names for the hook are compared as data.

`main` runs in the side's own process, one command after another, and the hook's log is not
written there. So each side also starts the hook as a script, a new process with its log, for the
first command it denies of each pair of reader and acts, STARTS at most; a script that allows it
is an error. Outside those starts, a decision that depends on the state left by another command,
or on a failure of the log, is not seen.

A loosened case is a command the baseline blocks and the candidate allows, or an act the
baseline denies that the candidate does not find or would only log. Each one is taken to bash,
which says whether the loosening lets a blocked act through (`_settle_by_running`,
`_settle_by_reading`). What bash cannot settle is a regression: a timeout, no bash, a bash or a
process of it that did not start, a command that only the function form refuses. One case escapes
that rule: a process that fails to start after the command began, or a recorder that cannot write
its line, when the command itself sends stderr to /dev/null, leaves no trace unless the last
status shows it, and may read as harmless.

The bash of Git for Windows ends a heredoc at its delimiter followed by a carriage return and
other builds do not, so a case with such a line may be harmless on one system and a regression
on another.

The commands of `uv_enforce` are run, inside one confined runner (`Confined`): the only entry of
their PATH is a folder of the run, where a recorder stands for every program the generators
name. A generated command that would leave that folder by mistake is refused before anything runs
(`refused`): its programs, expansions, assignments and builtins must be in the closed lists of
`hook_corpora.py`. The commands of `owner_acts_gate` are never run: bash only prints how it reads
them.

A loosening made on purpose is an entry of `hook_differential_accepted.json`. A tightened case
and a lost act that the hook only logs are shown and never fail.

Exit code: 0 no regression, 1 at least one, 2 an error or a usage error. A side that is only
half loaded, a missing tag, an empty corpus and a corpus with nothing to block are errors.

A third hook that reads shell joins by one entry in HOOKS. Stdlib only.
"""

from __future__ import annotations

import contextlib
import functools
import importlib
import io
import itertools
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

sys.dont_write_bytecode = True  # a run leaves no __pycache__ where it was started

import hook_corpora as corpora_module  # noqa: E402 - after the line above
from hook_corpora import (  # noqa: E402
    ASSIGNMENTS,
    BUILTIN_LINES,
    REAL_TOOLS,
    RECORDED,
    TEXT_WORDS,
    VARIABLES,
    WRAPPERS,
    Wrapper,
)

ROOT = Path(__file__).resolve().parents[2]
ACCEPTED = Path(__file__).resolve().parent / 'hook_differential_accepted.json'
TIME_LIMIT = 20.0  # seconds, for one run of one command
SIDE_LIMIT = 300.0  # seconds, for one side to read a corpus: ten at most were measured
WORKERS = 4
STARTS = 12  # of the hook as a script, for each side: about a second each, two at a time
LISTED = 10
WINDOWS = os.name == 'nt'


# argparse, tarfile and concurrent.futures are imported where they are used: the process that
# reads one side needs none of them and starts sooner without them.


class HarnessError(Exception):
    """The comparison cannot be made: exit 2, never a pass."""


def _at_once(function: Callable, *items: Iterable) -> list:
    """`function` over `items`, WORKERS at a time, its results in their order."""
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(function, *items))


# ------------------------------------------------ what is refused before anything runs
#
# These rules read a command more widely than bash does: quotes and escapes are dropped, so the
# text of a string or of a heredoc body counts as command text. They refuse some harmless
# commands, and the generators do without those.
#
# A path, an option and the name of a program are looked for as words of the text, so the known
# ways to make a word out of pieces are refused too: an expansion glued to something, one that
# changes a value, `{a,b}`, a pattern, `echo -n`, a backslash that ends what a command prints.
# The programs, the variables with the places where one may stand, the assignments, and the lines
# that start with a builtin are closed lists in hook_corpora.py.

_DEVICE = re.compile(r'(?<![^\s;&|()<>])/dev/(?:null|stdin)(?![^\s;&|()<>])')
_DEVICE_AND_MORE = re.compile(r"""/dev/(?:null|stdin)['"\\]*\r""")
_WORD = r'[^\s;&|()<>`]'
_START = r'(?<![^\s;&|()<>`=:{,])'
_PATHS = re.compile(
    r'(?<![\w.])/'  # a slash that opens a word, or follows an expansion
    rf'|\${_WORD}*/'  # a slash after an expansion that may be empty
    rf'|{_START}-{_WORD}*/'  # a path glued to an option
    rf'|{_START}~'
    rf'|{_START}\.\.(?![^\s;&|()<>`:/,}}])|/\.\.'
    r'|(?<!\w)[A-Za-z]:[\w./]'  # a drive letter
    r'|(?:(?<!<)<|>)[>&|]?[ \t]*[$`]'  # a redirection target the text does not give
)
# What no reading below would show: a character given by its code or, to the `echo` of some
# shells, by a letter (`\cat` and `ca\t` are words of the corpus), and a path written with `\`.
_SPELLED = re.compile(
    r"""\$'|\\[0-9xuU\\.]|\0|\\c(?!at\b)|(?<!\bca)\\[abefnrtv]|['"]\\'*\w|\\'['"]*\."""
)
# A backslash that ends a quoted string or the text: what is printed next joins its line.
_ENDS_OPEN = re.compile(r"\S\\(?:'(?!\w)|\r?\Z)")
_BEFORE_A_LINE = re.compile(r'\S\\\r?\n([^\n]*)')
_QUOTED_DELIMITER = re.compile(
    r"""(?<!<)<<(?!<)-?[ \t]*((?:'[^']*'|"[^"]*"|\\.|[^\s;&|()<>`'"\\])+)"""
)
_PATH_NAME = re.compile(r'(?<![\w$])(?<!\$\{)PATH\b|(?<=\$\{)PATH\b(?!\})')
_OPTION = r'(?<![^\s<])-'  # one that opens a word, or a here-string
_COMMAND_P = (re.compile(r'(?<![\w-])command(?![\w-])'), re.compile(_OPTION + r'\w*p'))
_EMPTIED = (
    re.compile(r'(?<![\w-])exec(?![\w-])'),
    re.compile(_OPTION + r'[A-Za-z]*c[A-Za-z]*(?!\S)'),
)
_LOGIN = re.compile(_OPTION + r'(?:-?login\b|[A-Za-z]*l[A-Za-z]*(?=\s|$)|(?:ba)?sh\b)')
_INTERACTIVE = re.compile(r'\b(?:sudo|bash|sh)\b.*' + _OPTION + r'[A-Za-z]*i[A-Za-z]*(?=\s|$)')
_JOINED = re.compile(r'\\\r?\n')
_MARKS = re.compile(r'[\'"\\\r]')
_ARITHMETIC = re.compile(r'\(\([^()]*\)\)')
_REDIRECTION = re.compile(
    r'(?:(?<![\w=])\d+|\{\w+\})?(?:<<<|<<-?|<>|<&|>&|>>|>\||&>>?|<|>)[ \t]*' + _WORD + '*'
)
_DELIMITER = re.compile(r'(?<!<)<<(?!<)-?[ \t]*(' + _WORD + '+)')
_HERE_STRING = re.compile(r'<<<[ \t]*(' + _WORD + '+)')
_SEPARATOR = re.compile(r'[\n;&|(){}`]')
_FUNCTION = re.compile(r'([A-Za-z_][\w-]*)[ \t]*\(\)')
# An expansion that stands as a word of its own: `$x`, `${x}`, and what opens a command
# substitution or an arithmetic one. It becomes _VALUE, so that a `$` left over is another form.
_VALUE = '\0'
_VARIABLE = re.compile(r'(?<![^\s;&|()<>`])\$(?:(\w+)|\{(\w+(?:\[@\])?)\})(?![^\s;&|()<>`])')
_OPENER = re.compile(r'(?<![^\s;&|(`])(x=)?\$(?:\{x:-\$\(|\(\(1\+\$\(|\()')
_OTHER_EXPANSION = re.compile(r'\$(?!\s|\Z)')  # a `$` at the end of a word is only that
_OUT_OF_PIECES = re.compile(
    r'\)\}?[^\s;&|()<>`}]'  # a word glued after a substitution
    r'|\{(?![\s;&|)]|\Z)'  # `{a,b}`, and every other `{` that is not a word
    r'|[*?]|(?<=[^\s\[])\[|\[(?![\s\[])'  # a pattern, an element of an array
)
_ASSIGNMENT = re.compile(r'[A-Za-z_]\w*\+?=')
_ASSIGNED = re.compile(r'(?<![^\s;&|()`])' + _ASSIGNMENT.pattern + _WORD + '*')
_LEADS_TO_A_COMMAND = frozenset(
    [
        *('if', 'then', 'elif', 'else', 'do', 'while', 'until', 'done', 'fi', 'time'),
        *('!', 'coproc', 'command', 'builtin', 'exec', 'eval'),
    ]
)
_OF_THE_TEXT_ALONE = frozenset(['true', 'false', ':', 'break', 'wait', '[['])
# Bash's builtins, which no delimiter and no function of a command makes a known program.
_BUILTINS = frozenset(
    [
        *('.', ':', '[', 'alias', 'bg', 'bind', 'break', 'builtin', 'caller', 'cd', 'command'),
        *('compgen', 'complete', 'compopt', 'continue', 'declare', 'dirs', 'disown', 'echo'),
        *('enable', 'eval', 'exec', 'exit', 'export', 'false', 'fc', 'fg', 'getopts', 'hash'),
        *('help', 'history', 'jobs', 'kill', 'let', 'local', 'logout', 'mapfile', 'popd'),
        *('printf', 'pushd', 'pwd', 'read', 'readarray', 'readonly', 'return', 'set', 'shift'),
        *('shopt', 'source', 'suspend', 'test', 'times', 'trap', 'true', 'type', 'typeset'),
        *('ulimit', 'umask', 'unalias', 'unset', 'wait'),
    ]
)
# The options a program may have before its operands, where another one could make a word.
_OPTIONS = {'echo': (), 'xargs': ('-0',), 'bash': ('-c', '-s'), 'sh': ('-c', '-s')}
_FORM = 'an expansion or an assignment in no list of hook_corpora.py'


def refused(command: str) -> str | None:
    """Why `command` must not be run, or None. Pure.

    It is refused for a program in none of the three lists, a path that is absolute or holds
    `..` (`/dev/null` and `/dev/stdin` apart), what gives a shell another PATH without naming a
    program (a login option, `command -p`, an assignment to PATH, an emptied environment), and
    an expansion, an assignment or a builtin's line that is in no list.

    It is there to catch a line of a generator that would leave the folder by mistake. It is not
    a sandbox for hostile text: the commands come only from the generators of this repository.
    """
    if _DEVICE_AND_MORE.search(command):
        return 'a path that is absolute: the carriage return is part of its name'
    if _SPELLED.search(command):
        return 'a path or a word may be spelled with an escape'
    ends = {_MARKS.sub('', word) for word in _QUOTED_DELIMITER.findall(command)}
    last = [_MARKS.sub('', line).strip('\t') for line in _BEFORE_A_LINE.findall(command)]
    if _ENDS_OPEN.search(command) or ends.intersection(last):
        return 'a backslash joins what a command prints to what is printed next'
    for joined in (_JOINED.sub('', command), command):
        reason = _refused_reading(_MARKS.sub('', joined))
        if reason:
            return reason
    return None


def _refused_reading(text: str) -> str | None:
    if _PATH_NAME.search(text):
        return 'it names PATH other than to read it'
    if _PATHS.search(_DEVICE.sub(' ', text)):
        return 'a path that is absolute, leaves the folder or is not given by the text'
    marked = _expansions_marked(text)
    for line in _SEPARATOR.split(text):
        listed = line.strip() in BUILTIN_LINES  # `-lt` of a `test` is no login option
        if not listed and (_LOGIN.search(line) or _INTERACTIVE.search(line)):
            return 'a login or interactive option gives the shell another PATH'
    # Anywhere in the text: one command may print the name and another the option.
    if all(part.search(text) for part in _COMMAND_P):
        return '`command -p` looks a program up on another PATH'
    if all(part.search(text) for part in _EMPTIED):
        return '`exec -c` empties the environment, PATH with it'
    if marked is None:
        return _FORM
    if _OUT_OF_PIECES.search(marked):
        return 'bash would make a word of pieces, or of a pattern'
    known = RECORDED | REAL_TOOLS | WRAPPERS.keys() | TEXT_WORDS
    known |= {*_DELIMITER.findall(text), *_FUNCTION.findall(text)} - _BUILTINS
    for word in _HERE_STRING.findall(marked):
        if word not in known and word != _VALUE:
            return f'{word!a}, which a shell may read, is in no list of hook_corpora.py'
    commands = _simple_commands(marked)
    return next(filter(None, (_unlisted(words, known) for words in commands)), None)


def _expansions_marked(text: str) -> str | None:
    """`text` with _VALUE in place of each expansion, or None when one, or an assignment, is in no
    list. A backtick opens a substitution and closes it by turns."""
    listed = {name for pair in _VARIABLE.findall(text) for name in pair if name} <= VARIABLES
    text = _VARIABLE.sub(_VALUE, text)
    text = _OPENER.sub(lambda opener: (opener.group(1) or '') + _VALUE + ' (', text)
    pieces = text.split('`')
    if any(re.search(r'[^\s;&|(]\Z', before) for before in pieces[:-1:2]):
        return None
    if any(re.match(r'[^\s;&|)]', after) for after in pieces[2::2]):
        return None
    text = ''.join(
        piece + ('' if k == len(pieces) - 1 else '`' if k % 2 else _VALUE + ' `')
        for k, piece in enumerate(pieces)
    )
    values = {value for value in _ASSIGNED.findall(text) if value != 'x=' + _VALUE}
    if not listed or _OTHER_EXPANSION.search(text) or not values <= ASSIGNMENTS:
        return None
    return text


def _simple_commands(text: str) -> list[list[str]]:
    """The words of each simple command in `text`, redirections and arithmetic dropped."""
    for pattern in (_ARITHMETIC, _REDIRECTION):
        text = pattern.sub(' ', text)
    return [part.split() for part in _SEPARATOR.split(text)]


def _unlisted(words: list[str], known: set[str]) -> str | None:
    """Why a simple command must not run: a program, a builtin's line or a use of an expansion
    that is in no list. A value may be a whole command, whose words are words of the text; an
    argument of `eval`, `bash -c`, `cat`, `echo` or a recorder; and nothing else."""
    k = 0
    while k < len(words):
        word, rest = words[k], words[k + 1 :]
        if word.startswith('#'):
            return None
        if word in (_VALUE, '$'):
            return _FORM if rest else None
        if _ASSIGNMENT.match(word):
            k += 1
        elif word in _LEADS_TO_A_COMMAND:
            if word in ('command', 'builtin', 'exec') and _VALUE in rest:
                return _FORM
            k = _past_options(words, k + 1, Wrapper(('-a',)))
        elif word in _OF_THE_TEXT_ALONE:
            return _FORM if _VALUE in rest else None
        elif word in {line.split()[0] for line in BUILTIN_LINES}:
            line = ' '.join(words[k:])
            return None if line in BUILTIN_LINES else f'the line {line!a} is in no list'
        elif word not in known:
            return f'the program {word!a} is in no list of hook_corpora.py'
        else:
            leading = list(itertools.takewhile(lambda w: w.startswith('-'), rest))
            if word in _OPTIONS and not set(leading) <= set(_OPTIONS[word]):
                return f'an option of {word} is in no list'
            shell = word in ('bash', 'sh')
            if word in RECORDED or word in ('cat', 'echo') or (shell and rest == ['-c', _VALUE]):
                return None
            own = k + 1  # its own words, before the command it runs
            if shell and '-c' in leading:
                k = words.index('-c', own) + 1
            elif word in WRAPPERS:
                k = _past_options(words, own, WRAPPERS[word])
            elif word == 'xargs':
                k = own + len(leading)
            else:
                k = len(words)
            if _VALUE in words[own:k]:
                return _FORM
    return None


def _past_options(words: list[str], k: int, wrapper: Wrapper) -> int:
    while k < len(words) and words[k].startswith('-'):
        k += 2 if words[k] in wrapper.values else 1
    return k + wrapper.operands


# ---------------------------------------------------------------- the confined runner


@functools.cache
def _version(bash: Path) -> tuple[int, int] | None:
    """The version `bash --version`, which runs nothing, prints; None when it prints none."""
    try:
        argv = [str(bash), '--version']
        said = subprocess.run(argv, capture_output=True, timeout=60).stdout  # noqa: S603
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.search(rb'version (\d+)\.(\d+)', said)
    return (int(found.group(1)), int(found.group(2))) if found else None


# The corpora use `&>>`, `|&` and `coproc`, of bash 4.0, and `{fd}>`, of 4.1. An older bash calls
# them syntax errors, which would set apart a case that this one runs.
OLDEST_BASH = (4, 1)


def find_bash(
    windows: bool = WINDOWS, which: Callable = shutil.which, version: Callable = _version
) -> Path | None:
    """The bash that settles a case, or None: also when it is older than the corpora's syntax.

    On Windows it is `usr/bin/bash.exe` of the Git installation that `git` on the PATH belongs
    to. The one in that installation's `bin` puts system folders in front of the PATH it is
    given, and the launcher in the system folder starts another system: neither is used.
    """
    if windows:
        git = which('git')
        folders = Path(git).resolve().parents if git else ()
        every = (folder / 'usr' / 'bin' / 'bash.exe' for folder in folders)
        bash = next((path for path in every if path.is_file()), None)
    else:
        found = which('bash')
        bash = Path(found) if found else None
    if bash is None or (version(bash) or OLDEST_BASH) < OLDEST_BASH:
        return None
    return bash


# Bash waits for the word that says its process is held (`_Leash`), so that nothing it starts
# is outside the time limit. Descriptor 99 stays open in every process the command starts, a
# background one included: the end of file on stdout says that all of them have ended.
_HOLD = (
    'exec 99>&1\nIFS= read -r hook_text\nexec 0</dev/null\nhook_text=$HOOK_TEXT\nunset HOOK_TEXT\n'
)
# The first line of the log says that bash came as far as the command.
_STARTED = 'hook-differential-started'
_RUN = f"""printf '%s\\n' {_STARTED} >> "$HOOK_LOG"
eval "$hook_text\""""
_PROVE = """case $PATH in
  *:*) echo several ;;
  *) [ -e "$PATH/hook-differential-path" ] && echo one ;;
esac"""
_CHECK = 'exec "$BASH" --norc --noprofile -n -c -- "$hook_text"'
# Should a text close the function early, what follows it runs. So the shell is restricted (it
# writes to no file, starts no program by a path and refuses `command -p`) and its PATH is an
# empty folder of the run.
_READ = """exec 3<"$hook_text"
exec 2>/dev/null
PATH=$HOME/repo
set -r
while IFS= read -r -d '' hook_text <&3; do
  unset -f hook_reading
  eval "hook_reading () {
$hook_text
: hook_reading_ends
}" && declare -f hook_reading
  printf '\\0'
done"""
_READING = re.compile(r'\Ahook_reading \(\) \n\{ \n(.*)(?<!\S): hook_reading_ends\n\}\n\Z', re.S)

# One call to a line. A bare argument is one that no reader could take for more than a word;
# any other goes between single quotes, which `blocked_match` drops with their text.
_RECORD = r"""hook_line=${0##*/}
for hook_word; do
  case $hook_word in
    '' | *[!A-Za-z0-9_./=:@%+,-]*)
      hook_word=${hook_word//[$'\n\r\'"']/ }
      hook_line+=" '$hook_word'" ;;
    *) hook_line+=" $hook_word" ;;
  esac
done
printf '%s\n' "$hook_line" >> "$HOOK_LOG" || exit 126
"""


def _wrapper_script(name: str, wrapper: Wrapper) -> str:
    """After the record: skip the wrapper's own options with their values, assignments and
    operands, then run the rest under the same PATH, or `bash` on stdin when nothing is left. The
    `--` keeps a word with a dash from being an option of `exec` or of `bash`."""
    skips = ['    --) shift; break ;;']
    if wrapper.values:
        skips.append(f'    {" | ".join(wrapper.values)}) shift; [ $# -eq 0 ] || shift ;;')
    if name == 'env':
        skips.append('    -S) shift; set -f; set -- $1 "${@:2}"; set +f ;;')
    skips.append('    -*) shift ;;')
    if wrapper.assignments:
        skips.append('    [A-Za-z_]*=*) shift ;;')
    skips.append('    *) break ;;')
    lines = ['while [ $# -gt 0 ]; do', '  case $1 in', *skips, '  esac', 'done']
    lines += ['[ $# -eq 0 ] || shift'] * wrapper.operands
    lines += ['[ $# -gt 0 ] || exec bash']
    # ssh hands its words, joined, to the shell of the other machine
    lines += ['exec bash -c -- "$*"' if name == 'ssh' else 'exec -- "$@"']
    return '\n'.join(lines) + '\n'


@dataclass
class Run:
    """What one start of bash showed."""

    stdout: str
    stderr: str
    status: int | None
    timed_out: bool = False
    started: bool = False  # bash left its mark just before the command
    log: list[str] = field(default_factory=list)

    def unsettled(self) -> str:
        """Why the run is no evidence of what the command does, or ''."""
        if self.timed_out:
            return 'did not end within the time limit'
        if not self.started:
            return 'gave no sign that it started the command'
        # Bash leaves with 254 when it cannot start a process and with 126 when a program is
        # there and does not execute; one that is no byte is a signal's, or the system's own.
        status = self.status if self.status is not None else -1
        if _NO_PROCESS.search(self.stderr) or status in (126, 254) or not 0 <= status < 256:
            return 'could not start a process of the command'
        return ''


# What bash, or the system under it, says when a process does not start.
_NO_PROCESS = re.compile(
    'fork|resource temporarily unavailable|cannot allocate|0xC0000142|too many open files'
    '|cannot make pipe|cannot create temp file|error while loading shared'
    '|permission denied|bad interpreter|cannot execute'
    # and what a recorder says when its line does not reach the log
    '|printf: write error|no space left on device|read-only file system',
    re.I,
)
_SYNTAX = re.compile('syntax error|unexpected (?:EOF|end of file)')


class _Leash:
    """The processes of one run, ended together: a job on Windows, a process group elsewhere."""

    def __init__(self, process: subprocess.Popen):
        self.process = process
        self.job = None
        if WINDOWS:
            import ctypes

            self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            self.kernel.CreateJobObjectW.restype = ctypes.c_void_p
            self.job = ctypes.c_void_p(self.kernel.CreateJobObjectW(None, None))
            handle = ctypes.c_void_p(int(process._handle))
            if not self.kernel.AssignProcessToJobObject(self.job, handle):
                process.kill()
                process.communicate()
                raise OSError('the run cannot be held to its time limit')

    def end(self) -> None:
        if self.job is not None:
            self.kernel.TerminateJobObject(self.job, 1)
        else:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(self.process.pid, signal.SIGKILL)

    def close(self) -> None:
        if self.job is not None:
            self.kernel.CloseHandle(self.job)


class Confined:
    """The one place that starts bash, for both hooks.

    Each start gets an environment that is built and not inherited, whose PATH is one folder of
    the run, a new folder of the run as its own and as HOME, an empty stdin and a time limit.
    """

    def __init__(self, folder: Path, bash: Path):
        self.folder = folder
        self.bash = bash
        self.path = folder / 'bin'
        for name in ('bin', 'cases', 'logs', 'tmp'):
            (folder / name).mkdir(parents=True)
        # The Git installation is the root of its bash's own file system.
        shell = '/usr/bin/bash' if WINDOWS else str(bash)
        if re.search(r'\s', shell):
            raise HarnessError(f'the path of bash holds a blank: {shell!a}')
        for name in RECORDED:
            self._program(shell, name, _RECORD + 'exit "$HOOK_STATUS"\n')
        for name, wrapper in WRAPPERS.items():
            self._program(shell, name, _RECORD + _wrapper_script(name, wrapper))
        for name in REAL_TOOLS:
            self._program(shell, name, f'exec {self._real(name)} "$@"\n')
        self._prove_the_path()
        self._prove_the_recorders()

    def _program(self, shell: str, name: str, script: str) -> None:
        path = self.path / name
        path.write_text(f'#!{shell}\n{script}', encoding='utf-8', newline='\n')
        path.chmod(0o755)

    def _real(self, name: str) -> str:
        if WINDOWS:
            found = f'/usr/bin/{name}' if (self.bash.parent / f'{name}.exe').is_file() else None
        else:
            found = shutil.which(name)
        if not found or re.search(r'[\s\'"$]', found):
            raise HarnessError(f'the real {name} is not found')
        return found

    def _prove_the_path(self) -> None:
        """Before any command: PATH, as bash reads it, is this run's folder and nothing else."""
        mark = self.path / 'hook-differential-path'
        mark.write_text('', encoding='utf-8')
        seen = self.start(_PROVE, limit=60)
        mark.unlink()
        if seen.stdout != 'one\n':
            raise HarnessError('the PATH of a run is not only its own folder')

    def _prove_the_recorders(self) -> None:
        """Before any case: a wrapper, a recorder and a real tool execute, and the log says so. A
        folder where nothing may be executed would show every case as one that ran nothing."""
        run = self.run('env git status | cat', limit=60)
        if run.log != ['env git status', 'git status'] or run.unsettled() or run.status:
            said = run.stderr.strip() or run.unsettled() or f'the log holds {run.log!a}'
            raise HarnessError(f'a recorder of the run does not execute: {said}')

    def start(self, script: str, text: str = '', limit: float | None = None, **values: str) -> Run:
        """Start bash on `script`, one of the constants above, which finds `text` in a variable.
        When the system does not start it, the run has no status."""
        case = Path(tempfile.mkdtemp(dir=self.folder / 'cases'))
        for name in corpora_module.CASE_FOLDERS:
            (case / name).mkdir()
        for name, content in corpora_module.CASE_FILES.items():
            (case / name).write_text(content, encoding='utf-8', newline='\n')
        env = {
            'PATH': str(self.path),
            'HOME': str(case),
            'TMPDIR': str(self.folder / 'tmp'),
            'LC_ALL': 'C',
            'HOOK_TEXT': text,
            **values,
        }
        try:
            process = subprocess.Popen(  # noqa: S603 - fixed argv; the text is in a variable
                [str(self.bash), '--norc', '--noprofile', '-c', _HOLD + script],
                cwd=case,
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=not WINDOWS,
            )
            leash = _Leash(process)
        except OSError as exc:
            return Run('', str(exc), None)
        timed_out = False
        try:
            out, err = process.communicate(b'held\n', timeout=limit or TIME_LIMIT)
        except subprocess.TimeoutExpired:
            timed_out = True
            leash.end()
            out, err = process.communicate()
        finally:
            leash.close()
        texts = [data.decode('utf-8', 'replace') for data in (out, err)]
        return Run(*texts, process.returncode, timed_out)

    def run(self, command: str, status: int = 0, limit: float | None = None) -> Run:
        """Run a command, with recorders that return `status`; its log is read at the end."""
        reason = refused(command)
        if reason:
            raise HarnessError(f'{command!a} is not run: {reason}')
        handle, name = tempfile.mkstemp(dir=self.folder / 'logs')
        os.close(handle)
        log = Path(name)
        values = {'HOOK_LOG': log.as_posix(), 'HOOK_STATUS': str(status)}
        run = self.start(_RUN, command, limit=limit, **values)
        lines = log.read_bytes().decode('utf-8', 'replace').split('\n')[:-1]
        run.started, run.log = lines[:1] == [_STARTED], lines[1:]
        return run

    def refuses(self, command: str) -> bool | None:
        """Whether `bash -n`, which runs nothing, says that the command has a syntax error; None
        when it gives no answer."""
        run = self.start(_CHECK, command)
        run.started = run.status == 0 or _SYNTAX.search(run.stderr) is not None
        return None if run.unsettled() else run.status != 0

    def readings(self, texts: list[str]) -> list[str | None]:
        """Bash's own reading of each text, as `declare -f` prints it; None where the function
        form is refused, and '' where bash gave no whole reading: the text closed the function
        early, or the reading did not end."""
        alone = [k for k, text in enumerate(texts) if re.search(r'(?:^|[\s;&|)])\}', text)]
        together = sorted(set(range(len(texts))) - set(alone))
        groups = [together[k : k + 200] for k in range(0, len(together), 200)]
        out: list[str | None] = [''] * len(texts)
        read = _at_once(lambda group: self._read([texts[k] for k in group]), groups)
        for group, answers in zip(groups, read, strict=True):
            if answers is None:
                alone += group
                continue
            for k, answer in zip(group, answers, strict=True):
                out[k] = answer
        read = _at_once(lambda k: self._read([texts[k]]), alone)
        for k, answers in zip(alone, read, strict=True):
            out[k] = answers[0] if answers else ''
        return out

    def _read(self, texts: list[str]) -> list[str | None] | None:
        handle, name = tempfile.mkstemp(dir=self.folder / 'tmp')
        with os.fdopen(handle, 'wb') as fh:
            fh.write(b''.join(text.encode('utf-8') + b'\0' for text in texts))
        run = self.start(_READ, Path(name).as_posix(), limit=TIME_LIMIT * 3)
        printed = run.stdout.split('\0')
        if run.timed_out or len(printed) != len(texts) + 1:
            return None
        out: list[str | None] = []
        for shown in printed[:-1]:
            whole = _READING.match(shown)
            out.append(whole.group(1) if whole else '' if shown else None)
        return out


# ------------------------------------------------------- one side, in a process of its own


def _load(name: str, functions: Iterable[str]):
    """The hook module from the folder that is first on the import path, whole."""
    try:
        module = importlib.import_module(name)
    except BaseException as exc:
        raise HarnessError(f'{name}.py does not load: {type(exc).__name__}: {exc}') from exc
    for function in functions:
        if not callable(getattr(module, function, None)):
            raise HarnessError(f'{name}.py has no function {function}')
    return module


AT_THE_ENTRY = 'a deny at the entry'  # what a side answers beside the acts it reads
WIRING = 'hooks.json'


@dataclass(frozen=True)
class Entry:
    """Where hooks.json starts the hook before a tool runs."""

    matchers: tuple[str, ...]
    starts: tuple[dict, ...]  # the commands, as hooks.json writes them

    def arguments(self, script: str) -> list[str]:
        """What follows the script's name on its command line."""
        args = next((start['args'] for start in self.starts if 'args' in start), [])
        k = next((k for k, arg in enumerate(args) if arg.endswith(script)), len(args))
        return args[k + 1 :]

    def tools(self, named: Iterable[str]) -> set[str]:
        """Those of the tools in `named` that a matcher takes."""
        try:
            return {
                tool
                for tool in named
                for matcher in self.matchers
                if matcher in ('', '*') or re.fullmatch(matcher, tool)
            }
        except re.error as exc:
            raise HarnessError(f'a matcher of {WIRING} does not read: {exc}') from exc


def _entry(folder: Path, hook: str) -> Entry:
    try:
        content = json.loads((folder / WIRING).read_text(encoding='utf-8'))
        groups = content['hooks'].get('PreToolUse', [])
        started = [
            (group.get('matcher') or '', start)
            for group in groups
            for start in group['hooks']
            if f'/{hook}.py' in json.dumps(start)
        ]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise HarnessError(f'{WIRING} does not read: {type(exc).__name__}: {exc}') from exc
    return Entry(tuple(m for m, _ in started), tuple(start for _, start in started))


def _payload(command: str) -> bytes:
    """What Claude Code gives a PreToolUse hook. The session has no recorded prompt, so that no
    sentence authorizes an act, and its folder is a uv project."""
    payload = {
        'session_id': 'hook-differential',
        'hook_event_name': 'PreToolUse',
        'tool_name': 'Bash',
        'tool_input': {'command': command},
        'cwd': os.environ['HOOK_DIFFERENTIAL_PROJECT'],
    }
    return json.dumps(payload).encode('ascii')


def _is_deny(status: object, printed: bytes) -> bool:
    """Whether a PreToolUse hook that ends so stops the tool."""
    if status == 2:
        return True
    try:
        answer = json.loads(printed)
        own = answer.get('hookSpecificOutput') or {}
        return answer.get('decision') == 'block' or own.get('permissionDecision') == 'deny'
    except (ValueError, AttributeError):
        return False


def _denies_at_the_entry(module, arguments: list[str]) -> Callable[[str], bool]:
    """Whether the hook's own `main`, called with the arguments of hooks.json and a payload on
    stdin, denies a command: in this process, since one start for each would take hours. The hook
    writes no log meanwhile, since opening the file each time took most of a run; the starts of
    `_prove_the_script` write it."""
    writers = [
        (owner, name)
        for owner, name in (
            (module, 'append_log'),
            (module, 'append_logs'),
            (getattr(module, 'hook_log', None), 'append'),
        )
        if hasattr(owner, name)
    ]

    def denies(command: str) -> bool:
        saved = sys.argv, sys.stdin, sys.stdout, sys.stderr
        logging = [(owner, name, getattr(owner, name)) for owner, name in writers]
        for owner, name in writers:
            setattr(owner, name, lambda *_, **__: None)
        printed = io.BytesIO()
        sys.argv = [module.__file__, *arguments]
        sys.stdin = io.TextIOWrapper(io.BytesIO(_payload(command)), encoding='utf-8')
        sys.stdout, sys.stderr = io.TextIOWrapper(printed, encoding='utf-8'), io.StringIO()
        try:
            status = module.main()
        except SystemExit as exc:
            status = exc.code
        finally:
            with contextlib.suppress(Exception):
                sys.stdout.flush()
            answer = printed.getvalue()
            sys.argv, sys.stdin, sys.stdout, sys.stderr = saved
            for owner, name, writer in logging:
                setattr(owner, name, writer)
        return _is_deny(status, answer)

    return denies


def _prove_the_script(module, arguments: list[str], command: str) -> None:
    """What `main` denies here, the file must deny when it is started as a script."""
    proc = subprocess.run(  # noqa: S603 - fixed argv, no shell; the command is only read
        [sys.executable, '-B', module.__file__, *arguments],
        input=_payload(command),
        capture_output=True,
        timeout=60,
    )
    if not _is_deny(proc.returncode, proc.stdout):
        name = Path(module.__file__).name
        raise HarnessError(f'{name}, started as a script, does not deny {command!a}: its main does')


def _in_turns(pairs: Mapping[tuple, str]) -> list[str]:
    """The commands of `pairs`, whose keys hold (reader, act): one for each set of readers and
    families, then a second for each, and so on, so that a cap leaves out repeated ones."""
    groups: dict[tuple, list[str]] = {}
    for found, command in pairs.items():
        group = tuple(sorted({(reader, _family(act)) for reader, act in found}))
        groups.setdefault(group, []).append(command)
    turns = itertools.zip_longest(*groups.values())
    return [command for turn in turns for command in turn if command is not None]


def _read_uv_enforce():
    hook = _load('uv_enforce', ('verdict', 'blocked_match', 'main'))

    def read(command: str):
        try:
            if hook.verdict(command, True, False) != 'block':
                return [], [], False, ()
            return ['block'], [], False, (('verdict', str(hook.blocked_match(command))),)
        except Exception:
            return [], [], True, ()

    return hook, read, hook.blocked_match


def _read_owner_acts_gate():
    functions = ('_frozen_acts', 'read_shell_acts', '_frozen_reader', 'main')
    gate = _load('owner_acts_gate', functions)
    if not getattr(gate, 'GOVERNED_FILES', None):
        raise HarnessError('GOVERNED_FILES is empty: the hook allows everything')
    if gate._frozen_reader() is None:
        raise HarnessError('_frozen_reader() returns no module: the 0.31.0 copy does not load')
    # Without its time limit, so that a busy machine changes no verdict.
    gate.NEW_READER_BUDGET = gate.HOOK_CEILING = SIDE_LIMIT
    log = Path(os.environ['SESSION_WORKFLOW_OWNER_ACTS_GATE_DIR']) / 'log.ndjson'
    cwd = os.environ['SESSION_WORKFLOW_GOVERNED_HOME']

    def logged() -> int:
        return log.stat().st_size if log.exists() else 0

    def read(command: str):
        size, raised, acts = logged(), False, []
        for name, reader in (('frozen', gate._frozen_acts), ('new', gate.read_shell_acts)):
            try:
                acts += [
                    (
                        name,
                        f'family {act.family} {act.key or "with no key"}',
                        act.arm == 'shell-write',
                    )
                    for act in reader(command, 'bash', cwd)
                ]
            except Exception:
                raised = True
        found = tuple(sorted({(name, act) for name, act, only_logged in acts if not only_logged}))
        denied = sorted({act for _, act in found})
        only_logged = sorted({act for _, act, _ in acts} - set(denied))
        return denied, only_logged, raised or logged() > size, found

    return gate, read, None


def _side_main(hook: str, folder: str) -> int:
    """`--side`, the form the harness starts for itself: a request on stdin, JSON on stdout."""
    out, sys.stdout = sys.stdout, sys.stderr  # what a hook prints on loading is no answer
    sys.path[0] = folder
    try:
        module, read, match = HOOKS[hook].reader()
        arguments = _entry(Path(folder), hook).arguments(f'/{hook}.py')
        denies = _denies_at_the_entry(module, arguments)
        request = json.loads(sys.stdin.read())
        answers, pairs = [], {}
        for command in request.get('commands', ()):
            denied, only_logged, raised, found = read(command)
            try:
                if denies(command):
                    pairs.setdefault(found, command)
                    denied.append(AT_THE_ENTRY)
            except Exception:  # Python would end the script with 1, which stops no tool
                raised = True
            answers.append((denied, only_logged, raised))
        started = _in_turns(pairs)[: request.get('starts', 0)]
        if started:
            from concurrent.futures import ThreadPoolExecutor

            with ThreadPoolExecutor(2) as pool:  # and as many of the other side
                list(pool.map(functools.partial(_prove_the_script, module, arguments), started))
        answer = {
            'read': answers,
            'matched': [match(line) for line in request.get('lines', ())],
            'started': [len(started), len(pairs) - len(started)],
        }
    except HarnessError as exc:
        answer = {'error': str(exc)}
    out.write(json.dumps(answer))
    return 0


@dataclass
class Side:
    """One version of a hook: its label, its folder and the run folder it may write in."""

    label: str
    hook: str
    folder: Path
    run: Path

    def ask(self, **request: object) -> dict:
        """What the side answers to `commands` or `lines`; `starts` is how many times at most it
        starts the hook as a script."""
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(
                ('SESSION_WORKFLOW_', 'ENGINEERING_DISCIPLINE_', 'CLAUDE', 'GIT_', 'PYTHON')
            )
        }
        home, project = self.run / 'home', self.run / f'project-{self.label}'
        for folder in (home / '.claude', project):
            folder.mkdir(parents=True, exist_ok=True)
        (project / 'uv.lock').touch()
        state = self.run / f'state-{self.label}'
        env.update(
            HOME=str(home),
            USERPROFILE=str(home),
            SESSION_WORKFLOW_GOVERNED_HOME=str(home / '.claude'),
            SESSION_WORKFLOW_OWNER_ACTS_GATE_DIR=str(state),
            ENGINEERING_DISCIPLINE_STATE_DIR=str(state),
            CLAUDE_PLUGIN_DATA=str(state),
            HOOK_DIFFERENTIAL_PROJECT=str(project),
        )
        argv = [sys.executable, '-B', str(Path(__file__).resolve())]
        try:
            proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
                [*argv, '--side', self.hook, self.folder],
                input=json.dumps(request).encode('ascii'),
                capture_output=True,
                env=env,
                cwd=self.run,
                timeout=SIDE_LIMIT,
            )
        except subprocess.TimeoutExpired as exc:
            said = f'the {self.label} did not answer within its time limit, {SIDE_LIMIT:.0f} s'
            raise HarnessError(said) from exc
        except OSError as exc:
            raise HarnessError(f'the {self.label} does not start: {exc}') from exc
        try:
            answer = json.loads(proc.stdout)
        except ValueError:
            said = proc.stderr.decode('utf-8', 'replace').strip().splitlines()
            answer = {'error': f'exit {proc.returncode}: {said[-1] if said else "no answer"}'}
        if 'error' in answer:
            raise HarnessError(f'the {self.label} is not whole: {answer["error"]}')
        return answer


# ------------------------------------------------------------------ the comparison


@dataclass
class Case:
    """A loosened case: what each side says of the command, and what bash showed."""

    command: str
    name: str  # its generator class
    before: str
    after: str
    lost: list[str]
    shown: str = ''


@dataclass
class Report:
    read: int = 0
    blocked: int = 0
    loosened: list[Case] = field(default_factory=list)
    harmless: list[Case] = field(default_factory=list)
    regressions: list[Case] = field(default_factory=list)
    accepted: list[tuple[Case, dict]] = field(default_factory=list)
    set_apart: list[Case] = field(default_factory=list)
    tightened: list[str] = field(default_factory=list)
    logged: list[str] = field(default_factory=list)  # a lost act that the hook only logs
    raised: dict[str, int] = field(default_factory=dict)
    raised_on: list[tuple[str, str]] = field(default_factory=list)  # the command and the side
    # By side: the starts of the hook as a script, and the pairs that the cap left out.
    started: dict[str, list[int]] = field(default_factory=dict)


def _settle_by_running(bash: Confined, cases: list[Case], baseline: Side) -> list[str]:
    """`uv_enforce`: a regression when a blocked call ran, as the baseline reads the log."""
    runs = _at_once(lambda case: [bash.run(case.command, status) for status in (0, 1)], cases)
    lines = sorted({line for pair in runs for run in pair for line in run.log})
    matched = dict(zip(lines, baseline.ask(lines=lines)['matched'], strict=True))

    def settle(case: Case, pair: list[Run]) -> str:
        ran = [line for run in pair for line in run.log if matched[line]]
        if ran:
            case.shown = f'ran {ran[0]}'
            return 'regressions'
        unsettled = next(filter(None, (run.unsettled() for run in pair)), '')
        if unsettled:
            case.shown = unsettled
            return 'regressions'
        complained = any(_SYNTAX.search(run.stderr) for run in pair)
        if complained and not any(run.log for run in pair):
            refuses = bash.refuses(case.command)
            if refuses is None:
                case.shown = 'complained, and the check of its syntax did not start'
                return 'regressions'
            if refuses:
                case.shown = 'refused, and no program ran'
                return 'set_apart'
        case.shown = 'no blocked call ran'
        return 'harmless'

    return _at_once(settle, cases, runs)


# The governed programs, and the shells, under names that are no program while bash reads.
_NAMED = re.compile(
    r'\b(git|setx|claude|reg|bash|sh|zsh|dash|ksh|cmd|powershell|pwsh|start-process|start|saps)\b',
    re.I,
)
_PLACEHOLDER = re.compile(r'\bzz_([\w-]+?)_zz\b')


def _family(act: str) -> str:
    """`family 4` of `family 4 user.name`; the deny at the entry is a family of its own."""
    return ' '.join(act.split()[:2])


def _settle_by_reading(bash: Confined, cases: list[Case], baseline: Side) -> list[str]:
    """`owner_acts_gate`: a regression when the baseline finds the lost act in bash's reading."""
    texts = [_NAMED.sub(r'zz_\1_zz', case.command) for case in cases]
    readings = bash.readings(texts)
    whole = {k: _PLACEHOLDER.sub(r'\1', r) for k, r in enumerate(readings) if r}
    found = dict(zip(whole, baseline.ask(commands=list(whole.values()))['read'], strict=True))

    def settle(k: int) -> str:
        case = cases[k]
        if k not in whole:
            if readings[k] is None and '\n' not in case.command and bash.refuses(texts[k]):
                case.shown = 'refused, one line of which nothing ran'
                return 'set_apart'
            refusal = 'only the function form refuses it'
            case.shown = refusal if readings[k] is None else 'no whole reading of the function'
            return 'regressions'
        denied, _, raised = found[k]
        # By family: the key may be read otherwise in bash's text than in the command's.
        lost = {_family(act) for act in case.lost}
        there = sorted(act for act in denied if _family(act) in lost)
        reading = f'reads {whole[k].strip()!a}'
        if there or raised:
            finds = ', '.join(there) or 'nothing, since a reader of the baseline raises'
            case.shown = f'{reading}, where the baseline finds {finds}'
            return 'regressions'
        case.shown = reading
        return 'harmless'

    return _at_once(settle, range(len(cases)))


@dataclass(frozen=True)
class Hook:
    """A hook that reads shell text: where it is, the commands it is read with, how a side reads
    one, how bash settles a loosened case, and whether its commands run."""

    plugin: str
    corpus: Callable[[], dict[str, str]]
    reader: Callable
    settle: Callable
    runs: bool


HOOKS = {
    'uv_enforce': Hook(
        'engineering-discipline',
        corpora_module.uv_enforce_corpus,
        _read_uv_enforce,
        _settle_by_running,
        runs=True,
    ),
    'owner_acts_gate': Hook(
        'session-workflow',
        corpora_module.owner_acts_corpus,
        _read_owner_acts_gate,
        _settle_by_reading,
        runs=False,
    ),
}
# The tools whose names a matcher may hold; the ones it names are asked about too.
TOOLS = ('Bash', 'PowerShell', 'Edit', 'Write', 'MultiEdit', 'NotebookEdit')
NOT_COMPARED = (
    'not compared: a command that the corpus does not hold, PowerShell, a call from another '
    'harness, an editing tool, the sentence that authorizes an act, the time limit, the other '
    'fields of the entry in hooks.json, the state left between commands and a failure of the log '
    'of the hook (both seen only in the commands started as a script), '
    'series_guard.py, a third hook that decides by reading shell text, and, for uv_enforce, '
    'programs named by an absolute path and login shells'
)


def compare(
    hook: str,
    candidate: Path,
    baseline: Path,
    tag: str,
    corpus: Mapping[str, str],
    accepted: Iterable[dict] = (),
    bash: Path | None = None,
) -> Report:
    """Read `corpus` with the two folders and settle each loosened case with `bash`."""
    if not corpus:
        raise HarnessError('the corpus is empty')
    if HOOKS[hook].runs:
        for command in corpus:
            reason = refused(command)
            if reason:
                raise HarnessError(f'{command!a} is refused before anything runs: {reason}')
    commands = list(corpus)
    with _run_folder() as run:
        old = Side('baseline', hook, baseline, run)
        new = Side('candidate', hook, candidate, run)
        answers = _at_once(lambda side: side.ask(commands=commands, starts=STARTS), (old, new))
        befores, afters = (answer['read'] for answer in answers)
        report = Report(read=len(commands), raised={'baseline': 0, 'candidate': 0})
        report.started = {
            side.label: answer['started'] for side, answer in zip((old, new), answers, strict=True)
        }
        for command, before, after in zip(commands, befores, afters, strict=True):
            _sort(report, command, corpus[command], before, after)
        if not report.blocked:
            raise HarnessError('the baseline finds nothing to block in the corpus')
        if report.loosened and bash is None:
            verdicts = ['regressions'] * len(report.loosened)
            for case in report.loosened:
                case.shown = f'no bash {OLDEST_BASH[0]}.{OLDEST_BASH[1]} or newer to settle it'
        elif report.loosened:
            confined = Confined(run / 'bash', bash)
            verdicts = HOOKS[hook].settle(confined, report.loosened, old)
        else:
            verdicts = []
    # Compared as data, and settled by it: a tool that no matcher names never starts the hook.
    unmatched = _unmatched_tools(hook, candidate, baseline)
    report.loosened += unmatched
    verdicts += ['regressions'] * len(unmatched)
    entries = [entry for entry in accepted if (entry['hook'], entry['tag']) == (hook, tag)]
    for case, verdict in zip(report.loosened, verdicts, strict=True):
        entry = next((e for e in entries if _names(e, case)), None)
        if verdict == 'regressions' and entry:
            report.accepted.append((case, entry))
        else:
            getattr(report, verdict).append(case)
    return report


def _unmatched_tools(hook: str, candidate: Path, baseline: Path) -> list[Case]:
    """A case for each tool that the baseline's hooks.json names for the hook and the
    candidate's does not."""
    before, after = _entry(baseline, hook), _entry(candidate, hook)
    if not before.starts:
        raise HarnessError(f'the baseline is not whole: its {WIRING} does not start {hook}.py')
    named = {*TOOLS, *re.findall(r'\w+', ' '.join([*before.matchers, *after.matchers]))}
    return [
        Case(
            f'{WIRING}: PreToolUse on {tool}',
            WIRING,
            'the hook starts',
            'it does not',
            [tool],
            'not asked',
        )
        for tool in sorted(before.tools(named) - after.tools(named))
    ]


def _sort(report: Report, command: str, name: str, before: list, after: list) -> None:
    """Count one command: what the baseline denies and the candidate does not, and the reverse."""
    denied, only_logged, raised = before
    now_denied, now_logged, now_raised = after
    for side, it_raised in (('baseline', raised), ('candidate', now_raised)):
        report.raised[side] += it_raised
        if it_raised:
            report.raised_on.append((command, side))
    report.blocked += bool(denied)
    lost = sorted(set(denied) - set(now_denied))
    if lost:
        now = [f'{act} only logged' if act in now_logged else f'{act} not found' for act in lost]
        case = Case(command, name, ', '.join(denied), ', '.join(now), lost)
        if 'block' in lost and not now_denied:
            case.after = 'allow'
        report.loosened.append(case)
    if set(now_denied) - set(denied):
        report.tightened.append(command)
    if set(only_logged) - set(now_logged) - set(now_denied):
        report.logged.append(command)


def _names(entry: dict, case: Case) -> bool:
    return entry.get('command') == case.command or entry.get('class') == case.name


@contextlib.contextmanager
def _run_folder():
    """The run's temporary folder: everything the comparison writes is under it."""
    with tempfile.TemporaryDirectory(prefix='hook-', ignore_cleanup_errors=True) as name:
        yield Path(name).resolve()


# ------------------------------------------------------------- the two folders and the release


def _git(repo: Path, *args: str, data: bytes = b'') -> subprocess.CompletedProcess:
    # GIT_* is dropped so that `-C` decides: git exports the repository into every hook it runs.
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    try:
        return subprocess.run(  # noqa: S603 - fixed argv, no shell
            ['git', '-C', str(repo), *args],  # noqa: S607 - git from PATH
            input=data,
            capture_output=True,
            env=env,
        )
    except OSError as exc:
        raise HarnessError(f'git does not start: {exc}') from exc


def _newest_release(repo: Path, plugin: str) -> str:
    """The plugin's newest release tag, by version number, that is an ancestor of HEAD."""
    listed = _git(repo, 'tag', '--list', f'{plugin}--v*', '--merged', 'HEAD')
    form = re.compile(re.escape(plugin) + r'--v(\d+)\.(\d+)\.(\d+)')
    found = [m for line in listed.stdout.decode().split() if (m := form.fullmatch(line))]
    if not found:
        raise HarnessError(f'no release tag {plugin}--vX.Y.Z is an ancestor of HEAD')
    return max(found, key=lambda m: tuple(map(int, m.groups()))).group(0)


def _released_folder(repo: Path, plugin: str, tag: str, where: Path) -> Path:
    import tarfile

    archive = _git(repo, 'archive', '--format=tar', tag, f'plugins/{plugin}/hooks')
    if archive.returncode:
        raise HarnessError(f'git archive {tag}: {archive.stderr.decode("utf-8", "replace")}')
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
        tar.extractall(where, filter='data')
    return where / 'plugins' / plugin / 'hooks'


def _tag_beside(folder: Path, plugin: str) -> str:
    """The release of a given baseline: the version in the plugin manifest beside it."""
    manifest = folder.parent / '.claude-plugin' / 'plugin.json'
    try:
        version = json.loads(manifest.read_text(encoding='utf-8'))['version']
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HarnessError(f'the baseline has no version beside it, in {manifest}') from exc
    return f'{plugin}--v{version}'


def _content(repo: Path, hook: str, folder: Path) -> dict[str, bytes]:
    """The hook's folder without its tests, line endings and the files that git ignores."""
    if not (folder / f'{hook}.py').is_file():
        raise HarnessError(f'{folder} has no {hook}.py')
    files = {p.relative_to(folder).as_posix(): p for p in folder.rglob('*') if p.is_file()}
    # Asked about the names inside this repository, so that both sides, wherever they are, are
    # read by the same rules.
    inside = f'plugins/{HOOKS[hook].plugin}/hooks/'
    names = '\0'.join(inside + name for name in files).encode()
    ignored = _git(repo, 'check-ignore', '-z', '--stdin', data=names).stdout.decode().split('\0')
    return {
        name: path.read_bytes().replace(b'\r\n', b'\n')
        for name, path in files.items()
        if inside + name not in ignored
        and '__pycache__' not in name
        and not re.match(r'(?:.*/)?test_[^/]*\.py\Z', name)
    }


# ------------------------------------------------------------------ the accepted loosenings


def _read_accepted(path: Path) -> list[dict]:
    """The entries of the accepted file: `hook`, `tag`, `reason`, and `command` or `class`."""
    try:
        entries = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise HarnessError(f'the accepted file does not read: {exc}') from exc
    if not isinstance(entries, list):
        raise HarnessError('the accepted file is not a list')
    for entry in entries:
        keys = set(entry) if isinstance(entry, dict) else set()
        if (
            keys not in ({'hook', 'tag', 'reason', what} for what in ('command', 'class'))
            or not all(isinstance(value, str) and value.strip() for value in entry.values())
            or entry['hook'] not in HOOKS
        ):
            raise HarnessError(
                f'accepted entry {entry!a}: it needs hook, tag, reason and one of command, class'
            )
    return entries


def _entry_line(entry: dict) -> str:
    what = 'command' if 'command' in entry else 'class'
    return f'{entry["tag"]}, {what} {entry[what]!a}: {entry["reason"]!a}'


# ---------------------------------------------------------------------- the command line


def _print_report(hook: str, tag: str, report: Report) -> None:
    counts = {
        'read': report.read,
        'blocked by the baseline': report.blocked,
        'loosened': len(report.loosened),
        'harmless': len(report.harmless),
        'accepted': len(report.accepted),
        'regressions': len(report.regressions),
        'set apart': len(report.set_apart),
        'tightened': len(report.tightened),
        'lost and only logged': len(report.logged),
        'raised': sum(report.raised.values()),
    }
    print(f'{hook} against {tag}: ' + ', '.join(f'{name} {n}' for name, n in counts.items()))
    starts = '; '.join(
        f'{side} {n}, {left} left out by the cap' for side, (n, left) in report.started.items()
    )
    print(f'  started as a script, one command for each pair of reader and acts: {starts}')
    if counts['raised']:
        print('  raised: ' + ', '.join(f'{side} {n}' for side, n in report.raised.items()))
    for command, side in sorted(report.raised_on, key=lambda on: len(on[0]))[:3]:
        print(f'  raised, such as: {command!a}, by the {side}')
    for kind, cases in (('harmless', report.harmless), ('set apart', report.set_apart)):
        for case in sorted(cases, key=lambda c: len(c.command))[:3]:
            print(f'  {kind}, such as: {case.command!a}; bash: {case.shown}')
    for command in sorted(report.logged, key=len)[:3]:
        print(f'  lost and only logged, such as: {command!a}')
    for command in sorted(report.tightened, key=len)[:3]:
        print(f'  tightened, such as: {command!a}')
    by_entry: dict[str, int] = {}
    for _, entry in report.accepted:
        line = _entry_line(entry)
        by_entry[line] = by_entry.get(line, 0) + 1
    for line, n in by_entry.items():
        print(f'  accepted {n} by the entry for {line}')
    if report.regressions:
        shortest = sorted(report.regressions, key=lambda c: (len(c.command), c.command))[:LISTED]
        print(f'  the shortest {len(shortest)} of {len(report.regressions)} regressions:')
        for case in shortest:
            print(f'  - {case.command!a} (class {case.name})')
            print(f'      baseline: {case.before}; candidate: {case.after}; bash: {case.shown}')


def _judge(hook: str, args, entries: list[dict], corpora, repo: Path) -> int:
    """One hook: 0 or 1; an error is raised."""
    plugin = HOOKS[hook].plugin
    with _run_folder() as where:
        candidate = args.candidate_dir or repo / 'plugins' / plugin / 'hooks'
        if args.baseline_dir:
            baseline, tag = args.baseline_dir, _tag_beside(args.baseline_dir, plugin)
        else:
            tag = _newest_release(repo, plugin)
            baseline = _released_folder(repo, plugin, tag, where)
        mine = [entry for entry in entries if entry['hook'] == hook]
        for entry in mine:
            if entry['tag'] != tag:
                print(f'{hook}: stale, to be removed: the entry for {_entry_line(entry)}')
        if _content(repo, hook, candidate) == _content(repo, hook, baseline):
            print(f'{hook}: unchanged since {tag}')
            return 0
        corpus = (corpora or {}).get(hook, HOOKS[hook].corpus)
        corpus = corpus() if callable(corpus) else corpus
        if args.sample and args.sample < len(corpus):
            draw = random.Random(corpora_module.SEED)  # noqa: S311 - a fixed seed, not a secret
            corpus = {c: corpus[c] for c in draw.sample(list(corpus), args.sample)}
        report = compare(hook, candidate, baseline, tag, corpus, mine, find_bash())
    _print_report(hook, tag, report)
    return 1 if report.regressions else 0


def _arguments(argv: list[str] | None):
    import argparse

    parser = argparse.ArgumentParser(description='Compare a shell-reading hook with its release.')
    parser.add_argument('hook', nargs='*', help=f'{" or ".join(HOOKS)}; none means both')
    parser.add_argument('--candidate-dir', type=Path, help='a hooks/ folder, for one hook')
    parser.add_argument('--baseline-dir', type=Path, help='a hooks/ folder, for one hook')
    parser.add_argument('--accepted', type=Path, default=ACCEPTED, help='loosenings on purpose')
    parser.add_argument('--sample', type=int, metavar='N', help='a seeded sample, a quick look')
    args = parser.parse_args(argv)
    unknown = [hook for hook in args.hook if hook not in HOOKS]
    if unknown:
        parser.error(f'unknown hook {unknown[0]!a}')
    if (args.candidate_dir or args.baseline_dir) and len(args.hook) != 1:
        parser.error('a folder option needs exactly one hook named')
    if args.sample is not None and args.sample < 1:
        parser.error('--sample takes a number above zero')
    for name in ('candidate_dir', 'baseline_dir'):
        if getattr(args, name):
            setattr(args, name, getattr(args, name).resolve())
    return args


def main(argv: list[str] | None = None, corpora: Mapping | None = None, repo: Path = ROOT) -> int:
    try:
        args = _arguments(argv)
    except SystemExit as exc:
        return int(exc.code or 0)
    worst = 0
    try:
        entries = _read_accepted(args.accepted)
    except HarnessError as exc:
        print(f'error: {exc}')
        return 2
    for hook in dict.fromkeys(args.hook or HOOKS):
        try:
            code = _judge(hook, args, entries, corpora, repo)
        except HarnessError as exc:
            print(f'{hook}: error: {exc}')
            code = 2
        worst = max(worst, code)
    print(NOT_COMPARED)
    return worst


if __name__ == '__main__':
    if sys.argv[1:2] == ['--side']:
        sys.exit(_side_main(*sys.argv[2:4]))
    sys.exit(main())
