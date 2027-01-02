#!/usr/bin/env python3
"""PreToolUse hook: steer Bash toward uv inside uv-managed projects.

Blocks `pip install`, `poetry add/install`, `virtualenv`, and `python -m venv`
when the cwd is a uv project (uv.lock, or [tool.uv]/uv_build in pyproject.toml),
unless CLAUDE_ALLOW_PIP=1. Exits 2 (blocking, stderr fed to Claude, naming the
matched words) on a block; otherwise 0. Never fires outside a uv project. Quoted
spans and comments are data, not commands, and are not scanned; so is a heredoc
body written by one simple command into cat or tee that cannot run code (see
`_heredocs`), unless a later command of the call runs the file it was written to
(see `_bodies_run`). Stdlib-only.
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import shlex
import sys
from dataclasses import dataclass, field
from itertools import dropwhile
from pathlib import Path

import hook_log

# Commands redirected to uv when inside a uv project. Word boundaries keep
# `pip`/`conda`/`pipenv` from matching as substrings of unrelated words. Each
# alternative is anchored at a *command position* (start of string, or right
# after a shell separator — see `_CMD_POS`) so a mere mention of "pip install"
# inside an argument (`grep "pip install"`) is not a match. The `pip` arm carries
# a negative lookbehind for `uv ` so uv's own `uv pip install` interface is left
# alone (only bare `pip`/`pip3 install` is redirected). `python -m pip install`
# is the same act in module form and needs its own arm: there the *interpreter*
# sits at the command position, so the bare-pip arm cannot see it. The Windows
# py-launcher (`py`, optionally `-3` or `-3.N`) is the same interpreter-form
# again under a different name and needs its own arms too; because it is
# anchored at the command position the same way, a longer word merely ending in
# "py" (numpy, happy) at that position is not "py" and does not match.
_CMD_POS = r'(?:^|(?<=[\n;|&])|(?<=\|\|)|(?<=&&)|(?<=\$\())\s*'
_PY_LAUNCHER_VERSION = r'(?:\s+-3(?:\.\d+)?)?'
_BLOCKED = re.compile(
    _CMD_POS + r'(?:'
    r'(?<!uv )pip3?\s+install'
    r'|python3?\s+-m\s+pip\s+install'
    r'|poetry\s+(?:add|install|update)'
    r'|pipenv\b'
    r'|conda\s+install'
    r'|virtualenv\b'
    r'|python3?\s+-m\s+venv'
    r'|py' + _PY_LAUNCHER_VERSION + r'\s+-m\s+pip\s+install'
    r'|py' + _PY_LAUNCHER_VERSION + r'\s+-m\s+venv'
    r')\b(?!\+?=)'  # `virtualenv=.venv` names a variable
)

# Strip quoted regions (their contents are data, not a command) and trailing
# `#`-comments before scanning, so a documented or logged "pip install" mention
# cannot trip the matcher. This is a deliberately coarse shell approximation:
# it neutralizes the false-positive surface without pretending to be a real
# parser. A quoted span becomes a single space so it can still act as a
# separator (`echo "x" && pip install` keeps the `&&`). A `#` starts a comment
# only at the start of a word (input start or after whitespace), matching bash:
# `url#frag` is literal data, and what follows it must stay scannable.
_QUOTED_OR_COMMENT = re.compile(
    r""""[^"]*"|'[^']*'|(?:^|(?<=\s))\#[^\n]*""",
)

# Heredoc bodies are data when nothing can run them: a markdown table written
# with `cat > b.md <<EOF` put `| virtualenv |` at a command position after the
# row's leading pipe. The rule is narrow and the walk is fail-closed. Each
# command line is read with quotes, backslash escapes and a `#`-comment masked,
# and the walk stops, leaving the rest of the command to the 0.6.0 scan, at the
# first line it cannot follow exactly: a quote left open or a trailing
# backslash; a parenthesis, brace or backtick outside `${...}`, or a compound or
# command-redefining keyword (`do`, `then`, `case`, `function`, `exec`, ...),
# found among the words of the line split at whitespace, `;`, `&` and `|` (so
# `true;alias cat=bash` is seen), any of which can send a later `cat` somewhere
# else; a `<<` it cannot parse; or a heredoc operator on a line holding more
# than one command. On a plain line, the heredocs are read in order up to their
# terminators. A body is skipped only when the line's program is `cat` or `tee`
# and the body cannot run code: a quoted delimiter, or no `$(` or backtick in
# it. Every other body is passed to the scan whole and not read for heredocs of
# its own, and an unquoted body line ending in a backslash stops the walk.
#
# A carriage return is read as the bash of the system reads it (measured on bash 5.3
# on Linux and 5.2 in Git Bash): Git Bash drops every one, so `EOF\r` ends a body;
# elsewhere it is a character like any other, so `EOF\r` ends only a body opened by
# `<<EOF\r`, which is what a call with CRLF line endings holds. That a Python of
# cygwin or msys runs beside a bash that drops it too is assumed, not measured.
_DATA_SINKS = frozenset({'cat', 'tee'})
_CR_DROPPED_ON = frozenset({'win32', 'cygwin', 'msys'})
_STOP_WORDS = frozenset(
    {
        'if',
        'then',
        'else',
        'elif',
        'fi',
        'for',
        'while',
        'until',
        'do',
        'done',
        'case',
        'esac',
        'select',
        'function',
        'coproc',
        'exec',
        'alias',
        'hash',
        'enable',
    }
)
_HEREDOC_OP = re.compile(
    r"""(?<![<\\])<<(?!<)(-?)[ \t]*"""
    r"""(?:'([^'\n]+)'|"([^"\n]+)"|(\\?)([A-Za-z_][\w.-]*))"""
    r"""(\r*)(?=[ \t\n;&|()<>]|$)"""
)
_ANY_HEREDOC_OP = re.compile(r'(?<!<)<<(?!<)')
_PARAM_EXPANSION = re.compile(r'\$\{[^{}()`]*\}')
_WORD_SPLIT = re.compile(r'[\s;&|]+')
_OPENERS = re.compile(r'[(){}`]')
_MULTI = re.compile(r'[;&|]')
_ASSIGNMENT = re.compile(r'[A-Za-z_]\w*=')
_BARE_REDIRECT = re.compile(r'\d*(?:>>|>\||<>|>|<)')
_ATTACHED_REDIRECT = re.compile(r'\d*(?:>>|>\||<>|>|<)\S')


@dataclass
class _Heredoc:
    word: str
    dash: bool  # `<<-`: leading tabs are stripped before the terminator check
    literal: bool  # a quoted or backslashed delimiter: no expansion in the body
    data: bool  # opened by one simple command into a data sink


def _mask(line: str) -> tuple[str, bool]:
    """`line` with quoted spans and escaped characters blanked, cut at a comment.

    Positions match `line` up to the cut. The flag is true when the line leaves
    a quote open or ends in a backslash, so the next line continues it.
    """
    out: list[str] = []
    quote = ''
    word_start = True
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            step = 2 if quote == '"' and ch == '\\' and i + 1 < len(line) else 1
            out.append(' ' * step)
            if step == 1 and ch == quote:
                quote = ''
            word_start = False
            i += step
            continue
        if ch == '\\':
            if i + 1 == len(line):
                return ''.join(out), True
            out.append('  ')
            word_start = False
            i += 2
            continue
        if ch == '#' and word_start:
            break
        if ch in '\'"':
            quote = ch
        out.append(' ' if ch in '\'"' else ch)
        word_start = ch in ' \t;&|()<>'
        i += 1
    return ''.join(out), bool(quote)


def _program(words: list[str]) -> str | None:
    """The command word of a simple command, past assignments and redirections."""
    skip_next = False
    for word in words:
        if skip_next:
            skip_next = False
        elif _BARE_REDIRECT.fullmatch(word):
            skip_next = True
        elif not (_ASSIGNMENT.match(word) or _ATTACHED_REDIRECT.match(word)):
            return word.rsplit('/', 1)[-1]
    return None


def _heredocs(line: str) -> list[_Heredoc] | None:
    """The heredocs opened on `line`, in order, each marked data or not.

    None when the walk has to stop at this line (see the comment above).
    """
    masked, continues = _mask(line)
    if continues:
        return None
    plain = _PARAM_EXPANSION.sub(lambda m: ' ' * len(m.group(0)), masked)
    if _OPENERS.search(plain) or _STOP_WORDS.intersection(_WORD_SPLIT.split(plain)):
        return None
    ops = [m for m in _HEREDOC_OP.finditer(line) if masked[m.start() : m.start() + 2] == '<<']
    if len(ops) != len(_ANY_HEREDOC_OP.findall(masked)):
        return None
    if not ops:
        return []
    command = line[: len(masked)]
    for m in reversed(ops):
        command = command[: m.start()] + ' ' + command[m.end() :]
    if _MULTI.search(_mask(command)[0]):
        return None
    try:
        program = _program(shlex.split(command))
    except ValueError:
        return None
    return [
        _Heredoc(
            word=(m.group(2) or m.group(3) or m.group(5)) + m.group(6),
            dash=m.group(1) == '-',
            literal=not m.group(5) or bool(m.group(4)),
            data=program in _DATA_SINKS,
        )
        for m in ops
    ]


def _strip_heredoc_bodies(command: str) -> str:
    """Blank the body and terminator lines of each data heredoc, keeping all else.

    A line walk; the bodies of several heredocs on one line follow in order, as
    bash reads them. A terminator is the exact word on its own line (leading tabs
    ignored after `<<-`); an unterminated body runs to the end of input.
    """
    lines = command.split('\n')
    out: list[str] = []
    i = 0
    while i < len(lines):
        docs = _heredocs(lines[i])
        if docs is None:
            return '\n'.join(out + lines[i:])
        out.append(lines[i])
        i += 1
        for doc in docs:
            body: list[str] = []
            ended = False
            while i < len(lines) and not ended:
                probe = lines[i]
                if not doc.literal and probe.endswith('\\'):
                    # bash joins a backslash-newline in an unquoted body before it
                    # expands it or looks for the terminator; the walk does not.
                    return '\n'.join(out + body + lines[i:])
                ended = (probe.lstrip('\t') if doc.dash else probe) == doc.word
                body.append(lines[i])
                i += 1
            runs_code = not doc.literal and any('$(' in b or '`' in b for b in body)
            out.extend([''] * len(body) if doc.data and not runs_code else body)
    return '\n'.join(out)


def _strip_noncommand(command: str) -> str:
    """Blank out data heredoc bodies, quoted spans and `#`-comments, leaving command text."""
    text = _QUOTED_OR_COMMENT.sub(' ', _strip_heredoc_bodies(command))
    # `_BLOCKED` tries every line and skips the blank ones after it: N in a row cost N * N.
    return re.sub(r'\n\s*\n', '\n', text)


# A body written to a file is not only stored when a later command of the call runs
# that file. `_commands` reads a shell text into simple commands for that question
# alone: it adds bodies to what is scanned and never takes one away. It stops at the
# first character it cannot place (a parenthesis or backtick outside a one-line
# `$(...)`, a quote left open). In the call, what follows is then judged by the walk
# above only; in a script that is run, nothing judges it, for the walk blanked the body.
_SUBST = r"""\$\((?:[^()'"\\`\n]|'[^'()\n]*'|"[^"()\\`\n]*")*\)"""
_STRING = (
    r"""\$'(?:[^'\\]|\\.)*'|'[^']*'"""
    r"""|"(?:[^"\\`$]|\\.|""" + _SUBST + r"""|\$(?!\())*\""""
)
_TOKEN = re.compile(
    r"""(?P<blank>(?:[ \t]|\\\n)+|\#[^\n]*)"""
    r"""|(?P<redirect>\d*(?:<<<|<<-?|<&|>&|<>|>>|>\||<|>))"""
    r"""|(?P<end>\n|[;&|]+)"""
    r"""|(?P<word>(?:""" + _STRING + '|' + _SUBST + r"""|\\.|[^ \t\n;&|<>()`'"\\])+)""",
    re.DOTALL,
)
_BEFORE_A_COMMAND = frozenset(['if', 'then', 'elif', 'else', 'while', 'until', 'do', '!', '{'])
_QUOTING = re.compile(r"""\\(.)|'([^']*)'|"((?:[^"\\]|\\.)*)\"""", re.DOTALL)


@dataclass
class _Command:
    words: list[str] = field(default_factory=list)
    writes: list[tuple[str, bool]] = field(default_factory=list)  # path, and whether it appends
    bodies: list[str] = field(default_factory=list)


def _commands(text: str) -> list[_Command]:
    """The simple commands of a shell text, in order, up to what cannot be followed."""
    done: list[_Command] = []
    command, redirect, pos = _Command(), '', 0
    piped = 0  # how many commands of `done` a `|` joins to this one
    pending: list[tuple[_Command, str, bool]] = []
    while m := _TOKEN.match(text, pos):
        pos, part = m.end(), m.group()
        if m.lastgroup == 'redirect':
            redirect = part.removeprefix('1')  # `1>` is `>`
        elif m.lastgroup == 'word':
            word = _QUOTING.sub(lambda q: q[1] or q[2] or q[3] or '', part)
            if not redirect:
                command.words.append(word)
            elif redirect.lstrip('0123456789') in ('<<', '<<-'):
                pending.append((command, word, redirect.endswith('-')))
            elif redirect in ('>', '>|', '>>'):
                command.writes.append((word, '>>' in redirect))
            redirect = ''
        elif m.lastgroup == 'end':
            done.append(command)
            piped = piped + 1 if part == '|' else 0
            command, redirect = _Command(), ''
            if part != '\n':
                continue
            for opener, word, dash in pending:
                last = re.compile(('^\t*' if dash else '^') + re.escape(word) + '$', re.MULTILINE)
                end = last.search(text, pos)
                opener.bodies.append(text[pos : end.start() if end else len(text)])
                pos = end.end() + 1 if end else len(text)
            pending = []
    if pos >= len(text):
        return [*done, command]
    # What a `)` ends is a `case` pattern, `a|b)`: words, not commands.
    return done[: len(done) - piped] if text[pos] == ')' else done


def _script(words: list[str]) -> str | None:
    """The file a simple command runs as shell text: `sh file`, `. file` or its path."""
    program, *args = words or ['']
    if program in ('.', 'source'):
        return args[0] if args else None
    if program.rsplit('/', 1)[-1] not in ('sh', 'bash'):
        return program if '/' in program else None
    while args and args[0].startswith(('-', '+')):
        option = args.pop(0)
        if option.startswith('--'):
            continue
        if set(option) & set('cns'):  # a string, a syntax check, the standard input
            return None
        if option[-1] in 'oO':
            args = args[1:]
    return args[0] if args else None


def _bodies_run(command: str) -> list[str]:
    """The heredoc bodies that `command` writes to a file and then runs."""
    files: dict[str, list[str]] = {}
    ran: list[str] = []
    here = ''  # where `cd` went, as written in the call
    for cmd in _commands(command):
        script = _script(cmd.words)
        if script:
            ran += files.get(posixpath.normpath(posixpath.join(here, script)), [])
        program, *args = cmd.words or ['']
        appends = any(a in ('-a', '--append') for a in args)
        tee = [(a, appends) for a in args if a[:1] != '-'] if program == 'tee' else []
        for path, append in cmd.writes + tee:
            path = posixpath.normpath(posixpath.join(here, path))
            files[path] = (files.get(path, []) if append else []) + cmd.bodies
        if program == 'cd' and args:
            here = posixpath.join(here, args[0])
    return list(dict.fromkeys(ran))


def _blocked_in_script(body: str) -> re.Match[str] | None:
    """The first blocked words that start a command of a script, its quoted text aside."""
    for cmd in _commands(body):
        words = dropwhile(_BEFORE_A_COMMAND.__contains__, cmd.words)
        plain = ('_' if re.search(r'[ \t\n;&|]', w) else w for w in words)
        if m := _BLOCKED.match(' '.join(plain)):
            return m
    return None


def cwd_is_uv_project(cwd: str | None) -> bool:
    d = Path(cwd or os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd())
    if (d / 'uv.lock').is_file():
        return True
    pyproject = d / 'pyproject.toml'
    if pyproject.is_file():
        text = pyproject.read_text(encoding='utf-8', errors='ignore')
        return '[tool.uv]' in text or 'uv_build' in text
    return False


def blocked_match(command: str, platform: str | None = None) -> str | None:
    """The blocked words found at a command position (`pip install`), or None.

    Whitespace inside the match is collapsed to one space. Ignores the cwd and
    the override; `verdict` applies those. `platform` is a `sys.platform` value,
    by default this system's: it decides how a carriage return is read.
    """
    command = command or ''
    if (platform or sys.platform) in _CR_DROPPED_ON:
        command = command.replace('\r', '')
    m = _BLOCKED.search(_strip_noncommand(command))
    if not m and '<<' in command:
        m = next(filter(None, map(_blocked_in_script, _bodies_run(command))), None)
    return ' '.join(m.group(0).split()) if m else None


def verdict(command: str, cwd_has_uv: bool, allow_env: bool) -> str:
    """Return 'block' or 'allow' for a Bash command."""
    if allow_env or not cwd_has_uv:
        return 'allow'
    return 'block' if blocked_match(command) else 'allow'


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    command = (payload.get('tool_input') or {}).get('command', '')
    allow = os.environ.get('CLAUDE_ALLOW_PIP') == '1'
    if verdict(command, cwd_is_uv_project(payload.get('cwd')), allow) == 'block':
        matched = blocked_match(command)
        session = payload.get('session_id')
        hook_log.append(
            {
                'hook': 'uv_enforce',
                'verdict': 'block',
                'matched': matched,
                'session': session if isinstance(session, str) else None,
            }
        )
        print(
            f'Blocked `{matched}`. '
            'This is a uv-managed project. Use `uv add <pkg>` for dependencies '
            'or `uv venv` / `uv sync` for environments, instead of '
            'pip/poetry/virtualenv. Set CLAUDE_ALLOW_PIP=1 to override.',
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
