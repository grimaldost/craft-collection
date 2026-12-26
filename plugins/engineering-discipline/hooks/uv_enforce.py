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
    r')\b'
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
# it, and no later command of the call runs the file it went to; a body that is run
# is walked as a command text of its own. Every other body is passed to the scan
# whole and not read for heredocs of its own, and an unquoted body line ending in a
# backslash stops the walk.
#
# A carriage return is read as the bash of the system reads it (measured on bash 5.3
# on Linux and 5.2 in Git Bash): Git Bash drops every one, so `EOF\r` ends a body;
# elsewhere it is a character like any other, so `EOF\r` ends only a body opened by
# `<<EOF\r`, which is what a call with CRLF line endings holds.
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


# Which bodies a later command of the same call runs. `_Reader` splits a whole
# command text into its simple commands; it is best-effort and only ever adds a
# body to what is scanned, so where it loses the thread the walk above decides alone.
_SHELLS = frozenset({'sh', 'bash', 'dash', 'ksh', 'zsh'})
_PREFIX_WORDS = frozenset({'if', 'then', 'else', 'elif', 'while', 'until', 'do', '!', '{'})
# Programs that run the command given to them, with their options that take a value.
_WRAPPERS = {
    'sudo': {'-u', '-g', '-h', '-p', '-C', '-T', '-D', '-R'},
    'env': {'-u', '-C'},
    'nice': {'-n'},
    'nohup': set(),
    'time': {'-f', '-o'},
    'timeout': {'-k', '-s'},
    'command': set(),
    'exec': {'-a'},
}
_REDIRECT = re.compile(r'&>>?|<<<|<<-?|<&|>&|<>|>>|>\||<|>')
_SEPARATOR = re.compile(r'[;&|]+')
_PLAIN = re.compile(r"""[^\\'"$`()#\s<>;&|]+""")
_PLAIN_QUOTED = re.compile(r'[^"\\$`]+')
_PIPES = ('|', '|&')
_BRACED_NAME = re.compile(r'\$\{(\w+)\}')
_WORKING_DIR = re.compile(r'\$(?:PWD|\(pwd\))/')
_ROOTED = re.compile(r'[/~$]|[A-Za-z]:')
_SHELL_SHEBANG = re.compile(r'\b(?:ba|da|k|z)?sh\b')

_Body = tuple[int, str]  # the line of the call it starts on, and its text


@dataclass
class _Command:
    depth: int  # how many subshells and substitutions it is inside
    words: list[str] = field(default_factory=list)
    writes: list[tuple[str, bool]] = field(default_factory=list)  # path, and whether it appends
    reads: list[str] = field(default_factory=list)
    bodies: list[_Body] = field(default_factory=list)
    end: str = ''  # the operator that ends it


@dataclass
class _Frame:
    """A text being read: the whole call, or a subshell or substitution inside it."""

    command: _Command
    closer: str = ''
    start: int = 0
    array_at: int | None = None  # for `name=(...)`: the commands to drop, whose words are data
    word: str | None = None
    redirect: str = ''
    quoted: bool = False  # inside double quotes


class _Reader:
    """The simple commands of a shell text, in order, an inner command before its outer one."""

    def __init__(self, text: str, line: int = 0) -> None:
        self.text = text
        self.pos = 0
        self.line = line
        self.counted = 0  # the position `line` was counted up to
        self.commands: list[_Command] = []
        self.pending: list[tuple[_Command, str, bool]] = []
        self.frames = [_Frame(_Command(0))]

    def read(self) -> list[_Command]:
        while self.pos < len(self.text):
            if self.frames[-1].quoted:
                self._read_quoted()
            else:
                self._read_plain()
        while self.frames:
            self._end_command('')
            self.frames.pop()
        return self.commands

    def _add(self, text: str, width: int) -> None:
        frame = self.frames[-1]
        frame.word = (frame.word or '') + text
        self.pos += width

    def _open(self, closer: str, width: int, array_at: int | None = None) -> None:
        inner = _Command(len(self.frames))
        self.frames.append(_Frame(inner, closer, self.pos, array_at))
        self.pos += width

    def _close(self) -> None:
        self._end_command('')
        frame = self.frames.pop()
        if frame.array_at is not None:
            del self.commands[frame.array_at :]
        self._add(self.text[frame.start : self.pos + 1], 1)

    def _end_word(self) -> None:
        frame = self.frames[-1]
        word, op = frame.word, frame.redirect
        if word is None:
            return
        frame.word, frame.redirect = None, ''
        if not op:
            frame.command.words.append(word)
        elif op in ('<<', '<<-'):
            self.pending.append((frame.command, word, op == '<<-'))
        elif op == '<':
            frame.command.reads.append(word)
        elif op in ('>', '>|', '&>', '>>', '&>>'):
            frame.command.writes.append((word, op.endswith('>>')))

    def _end_command(self, end: str) -> None:
        self._end_word()
        frame = self.frames[-1]
        frame.command.end = end
        self.commands.append(frame.command)
        frame.command, frame.redirect = _Command(len(self.frames) - 1), ''

    def _expansion(self) -> bool:
        """Read `$((...))`, or open `$(` or a backtick; False when there is none here."""
        if self.text.startswith('$((', self.pos):
            end = self.text.find('))', self.pos)
            width = (end + 2 if end >= 0 else len(self.text)) - self.pos
            self._add(self.text[self.pos : self.pos + width], width)
        elif self.text.startswith('$(', self.pos):
            self._open(')', 2)
        elif self.text[self.pos] == '`':
            if self.frames[-1].closer == '`':
                self._close()
            else:
                self._open('`', 1)
        else:
            return False
        return True

    def _read_quoted(self) -> None:
        ch, after = self.text[self.pos], self.text[self.pos + 1 : self.pos + 2]
        if ch == '"':
            self.frames[-1].quoted = False
            self.pos += 1
        elif ch == '\\':
            self._add({'\n': ''}.get(after, after if after in '"\\$`' else ch + after), 2)
        elif not self._expansion():
            m = _PLAIN_QUOTED.match(self.text, self.pos)
            text = m.group(0) if m else ch
            self._add(text, len(text))

    def _read_plain(self) -> None:
        text, ch, frame = self.text, self.text[self.pos], self.frames[-1]
        if m := _PLAIN.match(text, self.pos):
            self._add(m.group(0), len(m.group(0)))
        elif ch == '\\':
            if text.startswith('\n', self.pos + 1):
                self.pos += 2
            else:
                self._add(text[self.pos + 1 : self.pos + 2], 2)
        elif ch == "'":
            end = text.find("'", self.pos + 1)
            end = end if end >= 0 else len(text)
            self._add(text[self.pos + 1 : end], end + 1 - self.pos)
        elif ch == '"':
            frame.quoted = True
            self._add('', 1)
        elif ch in ' \t':
            self._end_word()
            self.pos += 1
        elif ch == '\n':
            self._end_command(ch)
            self.pos += 1
            self._take_bodies()
        elif ch == '#' and frame.word is None:
            end = text.find('\n', self.pos)
            self.pos = end if end >= 0 else len(text)
        elif ch == '(' or text.startswith(('<(', '>('), self.pos):
            array = ch == '(' and (frame.word or '').endswith('=')
            self._open(')', 1 if ch == '(' else 2, len(self.commands) if array else None)
        elif ch == ')':
            if frame.closer == ch:
                self._close()
            else:  # the end of a `case` pattern, which is not a command
                frame.word = None
                frame.command.words.clear()
                self.pos += 1
        elif m := _REDIRECT.match(text, self.pos):
            fd = frame.word if (frame.word or '').isdecimal() else ''
            if fd:
                frame.word = None
            self._end_word()
            standard = fd in ('', '0' if ch == '<' else '1')
            frame.redirect = m.group(0) if standard else 'other'
            self.pos = m.end()
        elif m := _SEPARATOR.match(text, self.pos):
            self._end_command(m.group(0))
            self.pos = m.end()
        elif not self._expansion():
            self._add(ch, 1)

    def _take_bodies(self) -> None:
        for command, word, dash in self.pending:
            self.line += self.text.count('\n', self.counted, self.pos)
            self.counted = self.pos
            body: list[str] = []
            while self.pos < len(self.text):
                end = self.text.find('\n', self.pos)
                end = end if end >= 0 else len(self.text)
                line = self.text[self.pos : end]
                self.pos = end + 1
                line = line.lstrip('\t') if dash else line
                if line == word:
                    break
                body.append(line)
            command.bodies.append((self.line, '\n'.join(body)))
        self.pending = []


def _unwrap(words: list[str]) -> list[str]:
    """`words` from the program that runs: past keywords, assignments and wrappers."""
    i = 0
    while i < len(words):
        name = words[i].rsplit('/', 1)[-1]
        if words[i] in _PREFIX_WORDS or _ASSIGNMENT.match(words[i]):
            i += 1
        elif name in _WRAPPERS:
            i += 1
            while i < len(words) and words[i].startswith('-'):
                if name == 'command' and words[i] in ('-v', '-V'):
                    return []  # it only says where the program is
                i += 2 if words[i] in _WRAPPERS[name] else 1
            i += name == 'timeout'  # its duration
        else:
            break
    return words[i:]


def _script(words: list[str]) -> tuple[str, str | None]:
    """How a simple command runs a file as shell text, and the file.

    ('shell', file) for `sh file` and `. file`, ('path', file) for the path
    itself, ('stdin', None) for a shell that reads its standard input, and
    ('', None) for any other command.
    """
    if not words:
        return '', None
    name = words[0].rsplit('/', 1)[-1].removesuffix('.exe')
    if words[0] in ('.', 'source'):
        return 'shell', words[1] if len(words) > 1 else None
    if name not in _SHELLS:
        return ('path', words[0]) if '/' in words[0] else ('', None)
    i = 1
    while i < len(words) and words[i][:1] in ('-', '+') and words[i] not in ('-', '--'):
        flags = '' if words[i].startswith('--') else words[i]
        if flags.startswith('-') and ('c' in flags or 'n' in flags):
            return '', None  # `-c` runs a string, `-n` only checks the syntax
        if flags.startswith('-') and 's' in flags:
            return 'stdin', None
        i += 2 if flags[-1:] in ('o', 'O') or words[i] in ('--rcfile', '--init-file') else 1
    if i < len(words) and words[i] in ('-', '--'):
        i += 1
    return ('shell', words[i]) if i < len(words) else ('stdin', None)


def _resolve(here: str, path: str) -> str:
    """`path` seen from the directory `here`, both as written in the call."""
    path = _WORKING_DIR.sub('', _BRACED_NAME.sub(r'$\1', path), count=1)
    return posixpath.normpath(path if _ROOTED.match(path) else posixpath.join(here, path))


def _bodies_run(command: str) -> set[int]:
    """The first line of each heredoc body that `command` writes to a file and then runs."""
    ran: set[int] = set()
    files: dict[str, list[_Body]] = {}

    def run(bodies: list[_Body], here: str) -> None:
        for line, text in bodies:
            if line not in ran:
                ran.add(line)
                follow(_Reader(text, line).read(), here)

    def follow(commands: list[_Command], start: str) -> None:
        dirs = [(start, start)]  # per depth: the working directory and the one before it
        piped: list[str] = []  # the files `cat` sends down the pipe
        before = ''  # the operator that ended the previous command
        for cmd in commands:
            dirs += [dirs[-1]] * (cmd.depth + 1 - len(dirs))
            del dirs[cmd.depth + 1 :]
            here, previous = dirs[-1]
            words = _unwrap(cmd.words)
            how, script = _script(words)
            if how == 'stdin':
                run(cmd.bodies[-1:], here)
                for path in cmd.reads[-1:] or piped:
                    run(files.get(_resolve(here, path), []), here)
            elif script:
                bodies = files.get(_resolve(here, script), [])
                shebang = bodies[0][1].split('\n', 1)[0] if how == 'path' and bodies else ''
                if not shebang.startswith('#!') or _SHELL_SHEBANG.search(shebang):
                    run(bodies, here)
            name = words[0].rsplit('/', 1)[-1] if words else ''
            operands = [w for w in words[1:] if not w.startswith('-') or w == '-']
            writes = cmd.writes
            if name == 'tee':
                writes = writes + [(w, '-a' in words) for w in operands]
            for path, append in writes:
                target = _resolve(here, path)
                kept = files.get(target, []) if append else []
                files[target] = kept + (cmd.bodies if name in _DATA_SINKS else [])
            if name == 'cd' and operands and before not in _PIPES and cmd.end not in _PIPES:
                there = previous if operands[0] == '-' else _resolve(here, operands[0])
                dirs[-1] = (there, here)
            piped = operands if name == 'cat' and cmd.end in _PIPES else []
            before = cmd.end

    follow(_Reader(command).read(), '')
    return ran


def _strip_heredoc_bodies(command: str, first: int, ran: set[int]) -> str:
    """Blank the body and terminator lines of each data heredoc, keeping all else.

    A line walk; the bodies of several heredocs on one line follow in order, as
    bash reads them. A terminator is the exact word on its own line (leading tabs
    ignored after `<<-`); an unterminated body runs to the end of input. `ran` holds
    the first line of each body the call runs, and `first` is the line `command`
    starts on: such a body is walked in turn, not blanked.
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
            start = first + i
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
            if not doc.data or runs_code:
                out.extend(body)
            elif start in ran:
                text = '\n'.join(
                    b.lstrip('\t') if doc.dash else b for b in body[: len(body) - ended]
                )
                out.extend([_strip_heredoc_bodies(text, start, ran), ''])
            else:
                out.extend([''] * len(body))
    return '\n'.join(out)


def _strip_noncommand(command: str) -> str:
    """Blank out data heredoc bodies, quoted spans and `#`-comments, leaving command text."""
    if '<<' in command:
        command = _strip_heredoc_bodies(command, 0, _bodies_run(command))
    return _QUOTED_OR_COMMENT.sub(' ', command)


def cwd_is_uv_project(cwd: str | None) -> bool:
    d = Path(cwd) if cwd else Path.cwd()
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
