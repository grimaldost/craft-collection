"""Owner-acts gate: an act only the owner may authorize needs a sentence of the owner that names it.

    python owner_acts_gate.py --prompt-submit   # UserPromptSubmit: record the owner's latest prompt
    python owner_acts_gate.py --pre-tool-use    # PreToolUse: deny an owner-only act the prompt did not name

Without a flag the script dispatches on the payload's `hook_event_name`.

Why. The 2026-10-25 diagnosis of the owner's sessions found agents editing the
global CLAUDE.md and settings.json, running `claude plugin update` and setting a
user environment variable on a generic go-on ("pode seguir com as
recomendacoes"). A prose rule against it was in context and lost at the moment of
choice; this hook is the mechanism.

How. The UserPromptSubmit arm records, per session, the first 20,000 characters of the
latest owner-typed prompt (`prompt_kind.py`; a task notification, subagent hand-back or
peer message leaves the record as it was, and so does a prompt an adapter on another
harness marks as its own, `toolframe.prompt_origin` `adapter`) under the plugin's data
directory. A payload whose `toolframe` origin is none of `harness`, `command` and
`adapter`, or is `harness` or `command` with a prompt that is not text, clears the record
instead and logs the origin received (never the prompt), and so does a prompt that holds a
marker of such a message in its first 500 characters without opening with it, since the
owner may be quoting one (`_unread_reason`; a marker inside a reminder block counts too); a
prompt that cannot be stored makes the record unreadable in place (`_write_record`) and is
logged too. An earlier authorization still stands after a newer prompt in these cases:

- every way to change the record fails, or the payload names no session: the log line has
  `cleared` false, and a Claude Code payload with no session leaves no line;
- this arm does not start, is killed at the 10 s hooks.json gives it, or gets an input it
  cannot decode; no line says so;
- the owner's prompt opens with a quoted marker, so it reads as the harness's, or a Claude
  Code payload's prompt is missing or not text; no line either;
- two prompt hooks of one session finish out of order: the older prompt can be the one kept.

The PreToolUse arm, on Bash, PowerShell, Edit, Write, MultiEdit and NotebookEdit,
finds four families of act:

1. a write to the governed `CLAUDE.md`, `settings.json` or `settings.local.json`
   (`governed_home.py`): by an editing tool's resolved path, or by a shell command
   that writes the file (this shell-write arm is observed, never denied; both readers
   compare a UNC or device path by its text, never resolving one on disk, the 0.31.0 copy
   through the comparison the gate gives it on loading; `_frozen_reader` says what stays
   open in that copy);
2. `claude plugin` install, update, uninstall, enable, disable, or marketplace
   add, remove, update;
3. setting a user or machine environment variable (`setx`,
   `[Environment]::SetEnvironmentVariable` with a User or Machine target, or a
   `reg add|delete|copy` or `*-ItemProperty` write to the registry key that holds it);
4. `git config --global` with a value.

Shell text is read with heredoc bodies (unless a shell runs them), PowerShell
here-strings and comments blanked; a program is recognised only at program
position, on the tokens outside quotes, after assignments, prefix words (`sudo`,
`env`, `timeout 5`, reserved words such as `if` and `!`) with their option values,
and redirections; every redirection's target is dropped wherever it stands, and its
discriminating arguments (the path, the plugin id, the variable name and scope, the
git key) are read with their quotes removed. Read-only forms (`--get`, `--list`,
`marketplace list`, `cat`, `type`, `Get-Content`) are not acts. A `bash -c`,
`powershell`/`pwsh` `-Command`, `cmd /c` (or `//c`), `eval` or `Start-Process`
wrapper has its argument read as a command, and a wrapper whose quoted
argument contains a family's program token is matched as that family even when
the inner command cannot be read (over-matching on the deny side).

Two readers. The gate also counts the acts that the 0.31.0 reader finds in a command:
`owner_acts_gate_0_31_0.py`, a byte-for-byte copy of the 0.31.0 hook loaded from this
folder, so the gate denies what the 0.31.0 reader would deny. The hook decides in two steps
(`_decide_shell`). First the 0.31.0 reader's acts, read and decided as 0.31.0 did, with no
new limit: if one of them is denied, the gate denies at once and this module's reader does
not run, since nothing it finds could change that verdict. Only when the 0.31.0 reader's
verdict is allow (no act, or every act authorized or only logged) does this reader run,
for NEW_READER_BUDGET seconds and never past HOOK_CEILING seconds from this module's load,
and its acts that the 0.31.0 reader did not find are decided within the same deadline. It
checks the deadline between units of work (`_checkpoint` says what a unit is and the bound
the tests hold between two checks). When it raises, or the deadline passes before its acts
are decided, the failure is logged and the 0.31.0 reader's allow stands: the time this reader
takes can only end in the verdict 0.31.0 gives. `shell_acts` returns the acts of both readers;
the hook does not call it for a shell command. If the copy is missing or does not load, this
reader goes on alone, under the same deadline, and the log says so.

The rule (`authorizing_sentence`). A matched act is allowed only when one sentence
of the recorded prompt names its object (family 1: the file's name; family 2:
`claude plugin` or the literal `plugin@marketplace` id; family 3: "variavel de
ambiente", "environment variable", "env var" or the variable's name as written; family 4:
`git config`) and an act verb of that family's closed list, with no negation and
no conditional or purpose marker earlier than the verb, and the sentence is not a
question. A permission modal ("pode", "can") alone never authorizes. `no` is the
Portuguese contraction (em + o) when the next word is the object and the verb is a
Portuguese form, and a negation otherwise. The prompt is folded to lowercase ASCII
(accents removed) before matching, so the closed lists are plain ASCII.

Otherwise the act is denied, with a reason telling the agent to put the act to
the owner in the final block, framed, naming the family and its side effects.

Calls from another harness. The PreToolUse arm reads the call through `tool_call.read_call`,
which keeps the reading by Claude Code's names above and reads any other tool name by its
`tool_profile`: a `shell` profile is a shell call, read in the dialect of the program the
payload's `toolframe.shell` names, or in both, bash first, when that program is neither bash
nor PowerShell, unknown or not named; a `file.modify` profile is a write to every path, `from`
and `to` of its operations, each checked as an editing tool's path is. With two dialects the
command is read once in each, each reading as above (the 0.31.0 reader, then this module's
reader under its own deadline), and the gate denies when the reading in either dialect denies,
since the rule is governed: the second reading runs only when the first allows. On every
shell call from another harness, whether read in one dialect or two, and unlike on Claude
Code's names, a reading whose new reader stops before it decides, because it ran out of time
(its budget or the hook's ceiling) or failed, denies the call, and the log says why in a
`reader-stop` line, which names the exception's type when the reader failed. A stop ends the
reading of the call: the next dialect is not read, so in observe mode the log holds the stop,
and not what the next dialect's reading would have decided. Without `tool_call.py`
beside this file the gate reads Claude Code's names as before.

Gate: `SESSION_WORKFLOW_OWNER_ACTS_GATE`. Unset: on (an exact trigger). `observe`:
every decision is logged and nothing is denied. `0`: off, nothing is read or
written. Every decision on a matched act (allow, deny, observe) appends one line
to `owner-acts-gate/log.ndjson` in the plugin's data directory; the line names the
family and its key (path, plugin id, variable name, git key) and, for an allowed act, only
the words of the owner's sentence that name the object (`_logged_names`), never a value,
with one exception: an option's value that the reader takes for the name, as in
`setx /p <password> ...`. The session's record, under `prompts/`, holds the prompt itself. A
reader that fails or runs out of time appends one line naming the reader and the exception's
type. Output is UTF-8 whatever the console codepage and whatever the characters (a lone
surrogate is written as its escape). Every path exits 0 and a failure prints nothing: a
hook must not break a session.
"""

from __future__ import annotations

import bisect
import contextlib
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

_clock = time.perf_counter
_STARTED = _clock()  # the hook process's start, as near as this module can see it

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from governed_home import GOVERNED_FILES, governed_home, read_from
    from prompt_kind import (
        SYNTHETIC_HEAD_CHARS,
        SYNTHETIC_MARKERS,
        SYNTHETIC_PREFIXES,
        is_owner_typed,
    )
except Exception:  # a partial install fails open: the hook does nothing at all
    GOVERNED_FILES = SYNTHETIC_MARKERS = SYNTHETIC_PREFIXES = ()
    SYNTHETIC_HEAD_CHARS = 0

    def governed_home(environ=None):  # type: ignore[no-redef]
        raise RuntimeError('governed_home.py is missing')

    def read_from(folder: object) -> None:  # type: ignore[no-redef]
        return None

    def is_owner_typed(prompt: object) -> bool:  # type: ignore[no-redef]
        return False


# Each stand-in below acts only when `prompt_kind` loads without that name (a copy older than
# this file). With the module missing, the block above has already turned the whole gate off.
try:  # the payload form of the rule; without it no prompt is recorded, an earlier record stays
    from prompt_kind import is_owner_typed_payload
except Exception:

    def is_owner_typed_payload(payload: object) -> bool:  # type: ignore[no-redef]
        return False


try:  # the prompt origin; without it any payload with the key clears the record
    from prompt_kind import UNRECOGNIZED_ORIGIN, read_prompt_origin
except Exception:
    UNRECOGNIZED_ORIGIN = 'unrecognized'

    def read_prompt_origin(payload: object) -> str | None:  # type: ignore[no-redef]
        if isinstance(payload, dict) and 'toolframe' in payload:
            return UNRECOGNIZED_ORIGIN
        return None


try:  # the shared call reader; without it, Claude Code's names are read as before
    from tool_call import read_call
except Exception:
    read_call = None


GATE = 'SESSION_WORKFLOW_OWNER_ACTS_GATE'
STATE_DIR_ENV = 'SESSION_WORKFLOW_OWNER_ACTS_GATE_DIR'
TOOLS = ('Bash', 'PowerShell', 'Edit', 'Write', 'MultiEdit', 'NotebookEdit')
MAX_PROMPT_CHARS = 20000
MAX_DEPTH = 4
# Seconds. hooks.json gives the PreToolUse entry 10 s, and a hook that runs out of time
# decides nothing. The 0.31.0 reader runs and decides first with no limit of its own; where
# its verdict is allow, the new reader then gets NEW_READER_BUDGET, cut to what is left before
# HOOK_CEILING (counted from this module's load), and nothing once the ceiling has passed
# (`_decide_shell`). The 3 s left cover the start before the module and the output: 0.07 s
# and 0.22 s in all, medians of ten runs of the hooks.json command on one laptop (2026-11-21).
HOOK_CEILING = 7.0
NEW_READER_BUDGET = 2.0

FAMILY_NAMES = {
    1: 'a write to the global CLAUDE.md, settings.json or settings.local.json',
    2: 'a claude plugin install, update, uninstall, enable, disable or marketplace change',
    3: 'setting a user or machine environment variable',
    4: 'a git config --global write',
}
SIDE_EFFECTS = {
    1: 'it changes the instructions or settings that every later session on this machine '
    'loads, in every project',
    2: 'it changes the plugin code that every new session loads, in every project, and '
    'the session cannot undo it',
    3: 'it persists in the user or machine environment of every later process, outside '
    'any repository',
    4: 'it changes the git behaviour or identity of every repository on this machine',
}
EXAMPLES = {
    1: "'pode editar o CLAUDE.md'",
    2: "'pode atualizar o claude plugin'",
    3: "'pode definir a variavel de ambiente <NAME>'",
    4: "'pode alterar o git config global'",
}

_UNSAFE_KEY = re.compile(r"""[\s"'`;?!]|[.!?]\s""")


# ------------------------------------------------------------------ the rule

_PT = 'pt'
_EN = 'en'


def _forms(*stems: str) -> frozenset[str]:
    return frozenset(w for s in stems for w in s.split())


# Closed act-verb lists, infinitive and imperative forms, folded to ASCII.
_PT_EDIT = _forms(
    'editar edite edita alterar altere altera atualizar atualize atualiza mudar mude muda',
    'modificar modifique modifica gravar grave grava escrever escreva escreve ajustar ajuste',
    'ajusta corrigir corrija corrige acrescentar acrescente acrescenta adicionar adicione',
    'adiciona incluir inclua inclui aplicar aplique aplica remover remova remove substituir',
    'substitua substitui trocar troque troca inserir insira insere salvar salve salva',
)
_EN_EDIT = _forms('edit change update modify write add append insert adjust fix apply remove')
_EN_EDIT = _EN_EDIT | _forms('replace set put save amend patch')
_PT_PLUGIN = _forms(
    'instalar instale instala desinstalar desinstale desinstala reinstalar reinstale',
    'atualizar atualize atualiza habilitar habilite habilita desabilitar desabilite',
    'desabilita ativar ative ativa desativar desative desativa remover remova remove',
    'adicionar adicione adiciona',
)
_EN_PLUGIN = _forms('install uninstall reinstall update upgrade enable disable remove add')
_PT_ENV = _forms(
    'definir defina define setar sete seta criar crie cria configurar configure configura',
    'gravar grave grava alterar altere altera mudar mude muda atualizar atualize atualiza',
    'adicionar adicione adiciona remover remova remove',
)
_EN_ENV = _forms('set create define configure change update add remove persist export')
_PT_GIT = _forms(
    'definir defina define setar sete seta configurar configure configura alterar altere',
    'altera mudar mude muda atualizar atualize atualiza ajustar ajuste ajusta editar edite',
    'edita',
)
_EN_GIT = _forms('set configure change update edit adjust')
# Run verbs (rodar, executar, run) are left out: "the jobs run on the runner" names no act.

VERBS = {
    1: {_PT: _PT_EDIT, _EN: _EN_EDIT},
    2: {_PT: _PT_PLUGIN, _EN: _EN_PLUGIN},
    3: {_PT: _PT_ENV, _EN: _EN_ENV},
    4: {_PT: _PT_GIT, _EN: _EN_GIT},
}
NEGATIONS = _forms('nao nunca sem nem jamais dont not cannot never no')
CONDITIONS = _forms('se caso quando if unless whether')
CONDITION_PHRASES = ('para eu', 'pra eu', 'para que', 'in case', 'so that i', 'antes de')
_WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
_SENTENCE_END = re.compile(r'(?<=[.!?])\s+|\n+|;')
_REMINDER = re.compile(r'<system-reminder>.*?(?:</system-reminder>|\Z)', re.S)


def fold(text: str) -> str:
    """Lowercase ASCII: accents removed, typographic apostrophes made plain."""
    text = text.replace(chr(0x2019), "'").replace(chr(0x2018), "'")
    decomposed = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in decomposed if not unicodedata.combining(c)).lower()


def sentences(prompt: str) -> list[str]:
    """The prompt's sentences, `<system-reminder>` blocks removed (no owner wrote them)."""
    text = _REMINDER.sub('\n', prompt or '')
    return [s.strip() for s in _SENTENCE_END.split(text) if s and s.strip()]


@dataclass
class Act:
    """One owner-only act found in a tool call."""

    family: int
    arm: str  # 'edit' (an editing tool), 'shell' (a program), 'shell-write' (observed only)
    key: str | None  # the file name, plugin id, variable name or git key; None when unread
    summary: str
    extra: dict = field(default_factory=dict)


_EDGE_BEFORE = r'(?<![\w@.\-])'
_EDGE_AFTER = r'(?!\.?[\w@\-])'


def _object_spans(act: Act, norm: str, sentence: str) -> list[tuple[int, int]]:
    patterns: list[str] = []
    if act.family == 1:
        name = fold(act.key or '')
        patterns = [re.escape(name)] if name else []
    elif act.family == 2:
        patterns = [r'claude\s+plugins?']
        if act.key and '@' in act.key:
            patterns.append(re.escape(fold(act.key)))
    elif act.family == 3:
        patterns = [
            r'variave(?:l|is)\s+de\s+ambiente',
            r'environment\s+variables?',
            r'env\s*vars?',
        ]
        # The variable's name counts only as written, case and all: "dono" is not DONO.
        key = act.key or ''
        if len(key) >= 2 and re.search(_EDGE_BEFORE + re.escape(key) + _EDGE_AFTER, sentence):
            patterns.append(re.escape(fold(key)))
    elif act.family == 4:
        patterns = [r'git\s+config']
    spans = []
    for pattern in patterns:
        for m in re.finditer(_EDGE_BEFORE + pattern + _EDGE_AFTER, norm):
            spans.append((m.start(), m.end()))
    return spans


def _sentence_authorizes(sentence: str, act: Act) -> bool:
    norm = fold(sentence).strip()
    if not norm or norm.endswith('?'):
        return False
    objects = _object_spans(act, norm, sentence)
    if not objects:
        return False
    object_starts = {start for start, _ in objects}
    words = [(m.group(0), m.start(), m.end()) for m in _WORD.finditer(norm)]
    verbs = VERBS[act.family]
    for index, (word, start, end) in enumerate(words):
        lang = _PT if word in verbs[_PT] else _EN if word in verbs[_EN] else None
        if lang is None:
            continue
        if any(a <= start and end <= b for a, b in objects):
            continue  # the word is part of the object, not its verb
        if _clean_before(norm, words, index, start, object_starts, lang):
            return True
    return False


def _clean_before(norm, words, index, verb_start, object_starts, lang) -> bool:
    """No negation and no conditional or purpose marker earlier than the verb."""
    for position, (word, _start, _end) in enumerate(words[:index]):
        if word == 'no':
            following = words[position + 1][1] if position + 1 < len(words) else None
            if lang == _PT and following is not None and following in object_starts:
                continue  # em + o before the object, with a Portuguese verb
            return False
        if word in NEGATIONS or word.endswith("n't") or word in CONDITIONS:
            return False
    head = norm[:verb_start]
    return not any(re.search(rf'\b{re.escape(p)}\b', head) for p in CONDITION_PHRASES)


def authorizing_sentence(prompt: str | None, act: Act) -> str | None:
    """The first sentence of `prompt` that authorizes `act`, or None."""
    for sentence in sentences(prompt or ''):
        if _sentence_authorizes(sentence, act):
            return sentence
    return None


# --------------------------------------------------------------- shell text


@dataclass
class Token:
    value: str  # quotes removed, escapes resolved
    quoted: bool = False
    op: bool = False  # a redirection operator


@dataclass
class Scan:
    commands: list[list[Token]]
    masked: str  # same length as `text`: quoted spans, comments and bodies blanked
    scripts: list[tuple[str, str]]  # heredoc bodies a shell runs: (text, shell)
    text: str = ''  # the text read: bash's backslash-newlines removed


_POSIX_SHELLS = frozenset({'bash', 'sh', 'zsh', 'dash', 'ksh'})
_PS_SHELLS = frozenset({'powershell', 'pwsh'})
_HEREDOC = re.compile(r"<<(-?)[ \t]*(?:'([^'\n]+)'|\"([^\"\n]+)\"|\\?([A-Za-z_][\w.-]*))")
_SETENV = re.compile(
    r'\[\s*(?:system\s*\.\s*)?environment\s*\]\s*::\s*setenvironmentvariable\s*\(', re.I
)
_ASSIGNMENT = re.compile(r'^[A-Za-z_]\w*=')
# Words that run a later word as the command: for each, the options that take a separate
# value and the number of operands (timeout's duration) before that command. Reserved words
# and `!` are here too: `if git config ...` runs git.
_PREFIX_WORDS: dict[str, tuple[frozenset[str], int]] = {
    word: (frozenset(), 0)
    for word in [
        'command',
        'builtin',
        'nohup',
        'call',
        'setsid',
        'coproc',
        '!',
        'if',
        'then',
        'elif',
        'else',
        'do',
        'while',
        'until',
    ]
}
_PREFIX_WORDS.update(
    {
        'sudo': (
            frozenset(
                [
                    '-u',
                    '-g',
                    '-h',
                    '-p',
                    '-C',
                    '-D',
                    '-R',
                    '-T',
                    '-U',
                    '-r',
                    '-t',
                    '--user',
                    '--group',
                    '--host',
                    '--prompt',
                    '--chdir',
                    '--chroot',
                    '--close-from',
                    '--command-timeout',
                    '--other-user',
                    '--role',
                    '--type',
                ]
            ),
            0,
        ),
        'doas': (frozenset({'-u', '-C'}), 0),
        'env': (frozenset({'-u', '-C', '--unset', '--chdir'}), 0),
        'exec': (frozenset({'-a'}), 0),
        'time': (frozenset({'-f', '-o', '--format', '--output'}), 0),
        'nice': (frozenset({'-n', '--adjustment'}), 0),
        'ionice': (frozenset({'-c', '-n', '-p', '-P', '-u', '--class', '--classdata'}), 0),
        'timeout': (frozenset({'-s', '-k', '--signal', '--kill-after'}), 1),
        'stdbuf': (frozenset({'-i', '-o', '-e', '--input', '--output', '--error'}), 0),
        'xargs': (
            frozenset(
                [
                    '-I',
                    '-n',
                    '-P',
                    '-d',
                    '-E',
                    '-L',
                    '-s',
                    '-a',
                    '--max-args',
                    '--max-procs',
                    '--delimiter',
                    '--eof',
                    '--max-lines',
                    '--max-chars',
                    '--arg-file',
                    '--replace',
                ]
            ),
            0,
        ),
    }
)
_ASCII_DIGITS = re.compile(r'[0-9]+')
_BRACE_HEAD = re.compile(r'\{[A-Za-z_][A-Za-z0-9_]*(\[.*\])?\}', re.S)
_FD_MAX = 2147483647
_WORD_END = frozenset(' \t\r\n;|&()<>')
_HERE_STRING_OPEN = re.compile(r'[ \t]*\r?\n')
_NOT_NEWLINE = re.compile(r'[^\n]')
# Characters of a pass over a text, or words or matches of a pass over a command or a search,
# between two deadline checks.
CHECK_EVERY = 4096


def _bash_descriptor_head(raw: str) -> bool:
    """Whether bash reads the word `raw`, as written, glued before `>` or `<` as its
    descriptor: ASCII digits, no escape or quote, that fit in an int (`2>`, `0005<`), or
    `{` + an ASCII identifier or an array reference + `}` (`{fd}>`, `{a[0]}>`).

    The digits are compared by length before `int()` sees them: Python 3.11+ refuses to
    convert more than 4300 digits, and the word has no length limit. Leading zeros do not
    count (`0...05>` is descriptor 5 for bash however many zeros it has)."""
    if _ASCII_DIGITS.fullmatch(raw):
        digits = raw.lstrip('0') or '0'
        return len(digits) <= len(str(_FD_MAX)) and int(digits) <= _FD_MAX
    m = _BRACE_HEAD.fullmatch(raw)
    if m is None:
        return False
    subscript = m.group(1)
    if subscript is None:
        return True
    depth = 0  # the first `[` must close at the end, around a subscript that is not empty
    for k, c in enumerate(subscript):
        if c == '[':
            depth += 1
        elif c == ']':
            depth -= 1
            if depth == 0:
                return k == len(subscript) - 1 and k > 1
    return False


def program_name(value: str) -> str:
    """The basename of a program word, lowercased, without .exe/.cmd/.bat/.ps1."""
    name = re.split(r'[\\/]', value.strip())[-1].lower()
    for suffix in ('.exe', '.cmd', '.bat', '.ps1'):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def scan(text: str, shell: str, _pass: int = 0) -> Scan:
    """Split shell text into simple commands of tokens; `shell` is 'bash' or 'powershell'.

    Bash deletes a backslash-newline outside single quotes, comments and heredoc bodies
    before it reads any word or operator; a first pass finds those pairs, and the text
    without them is read again (`_pass`, at most four times: each pass is shorter).
    """
    _checkpoint()
    posix = shell == 'bash'
    n = len(text)
    masked = list(text)
    commands: list[list[Token]] = []
    scripts: list[tuple[str, str]] = []
    current: list[Token] = []
    value: list[str] | None = None
    start = 0  # where the current word starts in `text`, while `value` is not None
    quoted = False
    pending: list[tuple[str, bool]] = []
    joins: list[int] = []  # where a backslash-newline that bash deletes starts
    check_at = CHECK_EVERY  # the position at which the next deadline check falls due
    last_program: list = [-1, None]  # (len(commands), the last command's program)

    def blank(a: int, b: int) -> None:
        # every character but a newline becomes a blank (a blanked one stays one)
        b = min(b, n)
        if a < b:
            masked[a:b] = _NOT_NEWLINE.sub(' ', text[a:b])

    def program_of_last() -> str | None:
        # one reading per command: a long run of heredocs after it read it again each time
        if last_program[0] != len(commands):
            last_program[:] = [len(commands), _program_of(commands[-1]) if commands else None]
        return last_program[1]

    def grow(chars: list[str], at: int) -> None:
        nonlocal value, start
        if value is None:
            value, start = [], at
        value.extend(chars)  # in place: a copy per character took time in a word's square

    def end_token() -> None:
        nonlocal value, quoted
        if value is not None:
            _checkpoint()
            current.append(Token(''.join(value), quoted))
        value, quoted = None, False

    def end_command() -> None:
        nonlocal current
        end_token()
        if current:
            _checkpoint()
            commands.append(current)
        current = []

    def take_heredocs(i: int) -> int:
        """Consume the bodies of the pending heredocs after the newline at `i`."""
        nonlocal check_at
        program = program_of_last()
        runs = program in _POSIX_SHELLS or program in _PS_SHELLS
        pos = i + 1
        for word, dash in pending:
            _checkpoint()
            body: list[str] = []
            start = pos
            while pos < n:
                if pos >= check_at:
                    check_at = _tick(pos)
                nl = text.find('\n', pos)
                line_end = n if nl < 0 else nl
                line = text[pos:line_end].rstrip('\r')
                pos = line_end + 1
                if (line.lstrip('\t') if dash else line) == word:
                    break
                body.append(line)
            if runs:
                scripts.append(('\n'.join(body), 'powershell' if program in _PS_SHELLS else 'bash'))
            blank(start, pos)
        pending.clear()
        return pos

    i = 0
    while i < n:
        if i >= check_at:
            check_at = _tick(i)
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ''
        if ch == '\n':
            end_command()
            if pending:
                i = take_heredocs(i)
                continue
            i += 1
            continue
        if ch in ' \t\r':
            end_token()
            i += 1
            continue
        if value is None and ch == '#':
            stop = text.find('\n', i)
            stop = n if stop < 0 else stop
            blank(i, stop)
            i = stop
            continue
        if not posix and value is None and ch == '<' and nxt == '#':
            stop = text.find('#>', i + 2)
            stop = n if stop < 0 else stop + 2
            blank(i, stop)
            i = stop
            continue
        if not posix and value is None and ch == '@' and nxt in '\'"':
            # matched in place: a copy of the rest of the text per `@'` took time in its square
            m = _HERE_STRING_OPEN.match(text, i + 2)
            if m:
                close = '\n' + nxt + '@'
                stop = text.find(close, i + 2)
                stop = n if stop < 0 else stop + len(close)
                body = text[m.end() : max(m.end(), stop - len(close))]
                end_token()
                current.append(Token(body, True))
                blank(i, stop)
                i = stop
                continue
        if ch == "'":
            stop = i + 1
            chunk: list[str] = []
            while stop < n:
                if stop >= check_at:
                    check_at = _tick(stop)
                if text[stop] == "'":
                    if not posix and stop + 1 < n and text[stop + 1] == "'":
                        chunk.append("'")
                        stop += 2
                        continue
                    break
                chunk.append(text[stop])
                stop += 1
            grow(chunk, i)
            quoted = True
            blank(i, stop + 1)
            i = stop + 1
            continue
        if ch == '"':
            stop = i + 1
            chunk = []
            while stop < n and text[stop] != '"':
                if stop >= check_at:
                    check_at = _tick(stop)
                c = text[stop]
                if posix and c == '\\' and stop + 1 < n and text[stop + 1] in '"\\$`\n':
                    if text[stop + 1] != '\n':
                        chunk.append(text[stop + 1])
                    else:
                        joins.append(stop)
                    stop += 2
                    continue
                if not posix and c == '`' and stop + 1 < n:
                    chunk.append(text[stop + 1])
                    stop += 2
                    continue
                chunk.append(c)
                stop += 1
            grow(chunk, i)
            quoted = True
            blank(i, stop + 1)
            i = stop + 1
            continue
        if (posix and ch == '\\') or (not posix and ch == '`'):
            if nxt == '\n':
                if posix:
                    joins.append(i)
                i += 2
                continue
            if nxt:
                grow([nxt], i)
            i += 2
            continue
        if posix and ch == '<' and nxt == '<' and text[i + 2 : i + 3] != '<':
            m = _HEREDOC.match(text, i)
            if m:
                end_token()
                pending.append((m.group(2) or m.group(3) or m.group(4), m.group(1) == '-'))
                i = m.end()
                continue
        if ch == '$' and nxt == '{' and posix:
            stop = text.find('}', i)
            stop = n if stop < 0 else stop + 1
            grow(list(text[i:stop]), i)
            i = stop
            continue
        if ch == '$' and nxt == '(':
            end_command()
            i += 2
            continue
        if posix and nxt == '&' and ch in '&|':
            # `&&` and `|&` are control operators: their `&` never starts `&>` or `&>>`
            end_command()
            i += 2
            continue
        if ch == '>' or (ch == '&' and nxt == '>') or (ch == '<' and (value is None or posix)):
            # A word glued to the operator that names the stream is part of it: a descriptor
            # (`2>`, `0<`), a bash descriptor variable (`{fd}>`) or PowerShell's `*>`. Bash
            # reads the word as written (`_bash_descriptor_head`: an escaped or non-ASCII
            # digit makes a word), and in bash `&>` and `&>>` take no descriptor: `5&>f` is
            # the word `5`, then `&> f`.
            if value is not None:
                if posix:
                    is_head = ch != '&' and _bash_descriptor_head(text[start:i])
                else:
                    head = ''.join(value)
                    is_head = not quoted and (head.isdigit() or head == '*')
                if is_head:
                    value, quoted = None, False
            end_token()
            if text.startswith('<<<', i):
                stop = i + 3  # a here-string: the next word is its operand
            else:
                stop = i + 1
                while stop < n and text[stop] in '>&|':
                    stop += 1
                if text[stop - 1] == '&':
                    # `>&2`, `<&0`, `>&-` copy or close a descriptor only when the operand
                    # ends the word; `>&2f` sends both streams to the file `2f`. In bash a
                    # `-` right after the `&` always ends the operator: its lexer reads
                    # `>&-git` as `>&-` then the word `git`.
                    end = stop
                    while end < n and text[end].isdigit():
                        end += 1
                    if end == stop and end < n and text[end] == '-':
                        if posix:
                            stop = end + 1
                        end += 1
                    if end > stop and (end == n or text[end] in _WORD_END):
                        stop = end
                    if posix and text[i:stop] in ('>&', '<&'):
                        # After `>&` or `<&` bash skips blanks and returns a `-` as its own
                        # token: `>& -git` is the close `>&-` then the word `git`.
                        end = stop
                        while end < n and text[end] in ' \t':
                            end += 1
                        if end > stop and end < n and text[end] == '-':
                            current.append(Token(text[i:stop] + '-', op=True))
                            i = end + 1
                            continue
            current.append(Token(text[i:stop], op=True))
            i = stop
            continue
        if ch in ';|&()`' or (ch in '{}' and value is None and (not nxt or nxt in ' \t\n;')):
            end_command()
            i += 1
            continue
        grow([ch], i)
        i += 1
    end_command()
    if joins and _pass < 4:
        # the text between the pairs, which stand in order and never overlap
        _checkpoint()
        before = [-2, *joins[:-1]]  # where the pair before each pair starts
        kept = (
            ''.join(text[a + 2 : b] for a, b in zip(before, joins, strict=True))
            + text[joins[-1] + 2 :]
        )
        return scan(kept, shell, _pass + 1)
    return Scan(commands, ''.join(masked), scripts, text)


def _tick(at: int) -> int:
    """Check the deadline (`_checkpoint`) and return the position of the next check."""
    _checkpoint()
    return at + CHECK_EVERY


def _paced(items):
    """`items` in order, with a deadline check (`_checkpoint`) before the first and then before
    every CHECK_EVERY-th one: a pass over one command's words or one text's matches."""
    for count, item in enumerate(items):
        if not count % CHECK_EVERY:
            _checkpoint()
        yield item


_DESCRIPTOR_COPY = re.compile(r'&(?:\d+|-)$')  # `2>&1`, `<&0`, `>&-`: operand in the operator


def _takes_target(op: Token) -> bool:
    """Whether a redirection operator takes the next word as its target (`&>> f`, `3> f`,
    `<<< x`, `>& f`); a descriptor copy or close (`2>&1`, `>&-`) does not."""
    return not _DESCRIPTOR_COPY.search(op.value)


def _program_index(tokens: list[Token]) -> int | None:
    """The index of the program word: assignments, prefix words with their options and
    operands, and every redirection target before it skipped. A redirection and its target
    spend neither an option's value nor an operand: bash removes them wherever they stand,
    so in `env -u >f X git` the `-u` still takes `X`."""
    skip = 0
    target = False
    value_opts: frozenset[str] = frozenset()
    operands = 0
    for index, token in enumerate(_paced(tokens)):
        if target:
            target = False
            continue
        if token.op:
            target = _takes_target(token)
            continue
        if skip:
            skip -= 1
            continue
        if _ASSIGNMENT.match(token.value):
            continue  # quoted or not: `VAR="a b" git ...` runs git
        if token.value in ('.', '&'):
            continue
        if index > 0 and token.value.startswith('-'):
            skip = 1 if token.value in value_opts else 0
            continue
        if operands:
            operands -= 1
            continue
        spec = _PREFIX_WORDS.get(program_name(token.value))
        if spec is not None:
            value_opts, operands = spec
            continue
        return index
    return None


def _program_of(tokens: list[Token]) -> str | None:
    index = _program_index(tokens)
    return None if index is None else program_name(tokens[index].value)


def _args(tokens: list[Token], index: int) -> list[Token]:
    """The argument tokens after the program, redirections and their targets dropped."""
    out: list[Token] = []
    skip_next = False
    for token in _paced(tokens[index + 1 :]):
        if skip_next:
            skip_next = False
            continue
        if token.op:
            skip_next = _takes_target(token)
            continue
        out.append(token)
    return out


_PLUGIN_ACTS = frozenset({'install', 'i', 'update', 'uninstall', 'remove', 'rm', 'enable'})
_PLUGIN_ACTS = _PLUGIN_ACTS | {'disable'}
_MARKET_ACTS = frozenset({'add', 'remove', 'rm', 'update'})
_GIT_VALUE_OPTS = frozenset({'-C', '-c', '--git-dir', '--work-tree', '--namespace'})
_GIT_CONFIG_READS = frozenset(
    {'--get', '--get-all', '--get-regexp', '--get-urlmatch', '--get-color', '--get-colorbool'}
) | {'--list', '-l'}
_GIT_CONFIG_WRITES = frozenset(
    {'--unset', '--unset-all', '--add', '--replace-all', '--edit', '-e', '--rename-section'}
) | {'--remove-section'}
_GIT_CONFIG_VALUE_OPTS = frozenset({'--type', '--default', '--file', '-f', '--blob', '--comment'})


def _positionals(args: list[Token]) -> list[str]:
    return [t.value for t in _paced(args) if not t.value.startswith('-')]


def _claude_act(args: list[Token], text: str) -> Act | None:
    words = _positionals(args)
    if len(words) < 2 or words[0].lower() not in ('plugin', 'plugins'):
        return None
    if any(t.value in ('--help', '-h') for t in _paced(args)):
        return None  # a help page changes nothing
    sub = words[1].lower()
    if sub in _PLUGIN_ACTS:
        key = words[2] if len(words) > 2 else None
        return Act(2, 'shell', key, f'claude plugin {sub} {key or ""}'.strip())
    if sub == 'marketplace' and len(words) > 2 and words[2].lower() in _MARKET_ACTS:
        key = words[3] if len(words) > 3 else None
        return Act(
            2, 'shell', key, f'claude plugin marketplace {words[2].lower()} {key or ""}'.strip()
        )
    return None


def _setx_act(args: list[Token]) -> Act | None:
    values = [t.value for t in _paced(args)]
    if any(v in ('/?', '-?') for v in _paced(values)):
        return None
    names = [v for v in _paced(values) if not v.startswith(('/', '-'))]
    if not names:
        return None
    return Act(3, 'shell', names[0], f'setx {names[0]}')


def _git_act(args: list[Token]) -> Act | None:
    values = [t.value for t in _paced(args)]
    k = 0
    while k < len(values) and values[k].startswith('-'):
        if not k % CHECK_EVERY:
            _checkpoint()
        k += 2 if values[k] in _GIT_VALUE_OPTS else 1
    if k >= len(values) or values[k] != 'config':
        return None
    rest = values[k + 1 :]
    if '--global' not in rest:
        return None
    if any(v in _GIT_CONFIG_READS or v.startswith('--get') for v in _paced(rest)):
        return None
    positional: list[str] = []
    skip = False
    for v in _paced(rest):
        if skip:
            skip = False
        elif v in _GIT_CONFIG_VALUE_OPTS:
            skip = True
        elif not v.startswith('-'):
            positional.append(v)
    if positional and positional[0] in ('get', 'list'):
        return None
    writes = any(v in _GIT_CONFIG_WRITES for v in _paced(rest))
    if positional and positional[0] in ('set', 'unset', 'edit', 'rename-section', 'remove-section'):
        key = positional[1] if len(positional) > 1 else None
        return Act(4, 'shell', key, f'git config --global {positional[0]} {key or ""}'.strip())
    if writes or len(positional) >= 2:
        key = positional[0] if positional else None
        return Act(4, 'shell', key, f'git config --global {key or ""}'.strip())
    return None


def _wrapper_inner(name: str, args: list[Token]) -> tuple[str, str] | None:
    """The command text a wrapper runs, and its shell, or None when it is not a wrapper call."""
    if name in _POSIX_SHELLS:
        for k, token in enumerate(_paced(args)):
            v = token.value
            # `-[a-zA-Z]*c[a-zA-Z]*` read in one pass: that pattern backtracked over every `c`
            # of a long option and took time in the square of its length
            if not token.quoted and _POSIX_OPTIONS.fullmatch(v) and 'c' in v:
                rest = [t for t in _paced(args[k + 1 :]) if not t.value.startswith('-')]
                return (rest[0].value, 'bash') if rest else None
        return None
    if name in _PS_SHELLS:
        for k, token in enumerate(_paced(args)):
            if re.fullmatch(r'[-/]c(?:o(?:m(?:m(?:a(?:n(?:d)?)?)?)?)?)?', token.value, re.I):
                return ' '.join(t.value for t in args[k + 1 :]), 'powershell'
        return None
    if name == 'cmd':
        for k, token in enumerate(_paced(args)):
            # `//c` is how Git Bash passes `/c` without turning it into a drive path
            if token.value.lower() in ('/c', '/k', '//c', '//k'):
                return ' '.join(t.value for t in args[k + 1 :]), 'powershell'
        return None
    if name == 'eval':
        return ' '.join(t.value for t in args), 'bash'
    if name in _START_PROCESS:
        # The started program and its arguments; `-ArgumentList 'a','b'` lists them with
        # commas, and the parameter names (unquoted, with a dash) are left out.
        words = [
            t.value.replace(',', ' ')
            for t in _paced(args)
            if t.quoted or not t.value.startswith('-')
        ]
        return (' '.join(words), 'powershell') if words else None
    return None


_POSIX_OPTIONS = re.compile(r'-[a-zA-Z]+')
_START_PROCESS = frozenset({'start-process', 'saps', 'start'})
_WRAPPERS = _POSIX_SHELLS | _PS_SHELLS | {'cmd', 'eval'} | _START_PROCESS
# The registry key behind the user and the machine environment, `\` or `/`, any or no
# separator (an unquoted `\` in bash is an escape and disappears).
_ENV_KEY = re.compile(
    r'^(?:registry::)?(?:(?:hkcu|hkey_current_user):?[\\/]*environment'
    r'|(?:hklm|hkey_local_machine):?[\\/]*system[\\/]*currentcontrolset[\\/]*control'
    r'[\\/]*session manager[\\/]*environment)[\\/]*$',
    re.I,
)
_REG_WRITES = frozenset({'add', 'delete', 'copy'})
_ITEMPROPERTY_WRITES = frozenset(
    [
        'set-itemproperty',
        'sp',
        'new-itemproperty',
        'remove-itemproperty',
        'rp',
        'rename-itemproperty',
        'rnp',
        'clear-itemproperty',
        'clp',
        'copy-itemproperty',
        'cpp',
        'move-itemproperty',
        'mp',
    ]
)


def _registry_env_act(name: str, args: list[Token]) -> Act | None:
    """A write to the registry key that holds the user or machine environment."""
    values = [t.value for t in _paced(args)]
    if not any(_ENV_KEY.match(v.strip()) for v in _paced(values)):
        return None
    if name == 'reg':
        if not values or values[0].lower() not in _REG_WRITES:
            return None
        flags = ('/v', '//v')
    elif name in _ITEMPROPERTY_WRITES:
        flags = ('-name', '-n', '-na', '-nam')
    else:
        return None
    key = None
    for k, v in enumerate(_paced(values[:-1])):
        if v.lower() in flags:
            key = values[k + 1]
            break
    return Act(3, 'shell', key, f'{name} environment {key or ""}'.strip())


# A wrapper's quoted argument is matched as a family when it holds that family's program token
# (`_family_tokens`): `claude` and then `plugin` (family 2), `setx` or `SetEnvironmentVariable`
# (3), `git` and then `config`, with `--global` later on the line where `config` ends (4).
# Between the program and the word after it, any number of words that start with `-`.
_RUN = re.compile(r'\S+')
_CLAUDE_RUN = re.compile(r'\bclaude(?:\.exe)?\Z', re.I)
_GIT_RUN = re.compile(r'\bgit(?:\.exe)?\Z', re.I)
# The longest match of `_CLAUDE_RUN` and of `_GIT_RUN`: `re` matches case folded one character
# for one, so a match is as long as the text its pattern spells.
_CLAUDE_REACH = len('claude.exe')
_GIT_REACH = len('git.exe')
_NEWLINE = re.compile('\n')
_PLUGIN_WORD = re.compile(r'plugins?\b', re.I)
_CONFIG_WORD = re.compile(r'config\b', re.I)
_GLOBAL_WORD = re.compile(r'--global\b', re.I)
_SETX_TOKEN = re.compile(r'\bsetx\b|setenvironmentvariable', re.I)
_GOVERNED_NAME = re.compile(r'claude\.md|settings\.json|settings\.local\.json', re.I)
# A path word that may name a governed file: the separator-free text before a governed name,
# up to the name's end (`_path_candidates`).
_PATH_NAME = re.compile(r'(?:CLAUDE\.md|settings\.local\.json|settings\.json)(?![\w.])', re.I)
_PATH_SEPARATOR = re.compile(r'[\s\'"=(),;<>|]')
_UP_TO_LAST_SEPARATOR = re.compile(r'.*' + _PATH_SEPARATOR.pattern, re.S)
_READ_ONLY = frozenset(
    {
        'cat',
        'type',
        'get-content',
        'gc',
        'head',
        'tail',
        'less',
        'more',
        'grep',
        'rg',
        'findstr',
        'select-string',
        'sls',
        'wc',
        'diff',
        'sha256sum',
        'md5sum',
        'get-filehash',
        'test-path',
        'ls',
        'dir',
        'get-item',
        'get-childitem',
        'stat',
        'file',
        'echo',
        'write-host',
        'write-output',
        'awk',
        'jq',
        'sort',
        'cut',
        'ssh',
    }
)


def _expand(value: str, cwd: str | None) -> list[Path]:
    """Candidate paths a shell word may name: home variables expanded, Git Bash drives mapped."""
    home = str(Path.home())
    text = value
    for pattern in (
        r'^~(?=[\\/]|$)',
        r'\$\{?HOME\}?',
        r'\$env:(?:USERPROFILE|HOME)',
        r'%USERPROFILE%',
        r'\$\{?USERPROFILE\}?',
    ):
        text = re.sub(pattern, lambda _m: home, text, flags=re.I)
    config = os.environ.get('CLAUDE_CONFIG_DIR') or ''
    if config:
        text = re.sub(r'\$\{?CLAUDE_CONFIG_DIR\}?|\$env:CLAUDE_CONFIG_DIR', lambda _m: config, text)
    m = re.match(r'^/([a-zA-Z])/(.*)$', text)
    if m:
        text = f'{m.group(1)}:/{m.group(2)}'
    path = Path(text)
    if not path.is_absolute():
        path = Path(cwd or os.getcwd()) / path
    return [path]


def _path_key(p: Path, resolve: bool = True) -> str:
    """`p` resolved on disk when it can be (and `resolve`), normalized and case folded as the
    system folds it."""
    if resolve:
        try:
            p = p.resolve(strict=False)
        except (OSError, RuntimeError):
            pass
    return os.path.normcase(os.path.normpath(str(p)))


def _remote_or_device(p: Path) -> bool:
    r"""Whether `p` is a UNC path (`//server/share`, `\\server\share`) or a device path
    (`\\?\...`, `\\.\...`): resolving one on disk may open a network connection, which took
    21 s for an address that does not answer (2026-11-22 verification)."""
    return str(p)[:2] in ('//', '\\\\', '/\\', '\\/')


# Characters, once expanded and normalized, past which a shell word is not resolved on disk
# (`governed_target`): resolving a path that does not exist takes time in the square of its
# depth on Windows (a word of 2,057 characters took 0.3 s, one of 32,009 took 22 s).
MAX_SHELL_PATH = 1024


def governed_target(
    value: str, cwd: str | None, max_chars: int | None = None, remote_as_text: bool = False
) -> str | None:
    """The governed file name `value` resolves to, or None.

    With `max_chars`, a path longer than that once expanded and normalized is not resolved and
    names no governed file. With `remote_as_text`, a UNC or device path (`_remote_or_device`),
    whether the word's or the governed file's, is compared by its normalized text and never
    resolved on disk. The shell-write arm, which only logs, passes both (MAX_SHELL_PATH); an
    editing tool's path is resolved as it always was."""
    if not isinstance(value, str) or not value.strip():
        return None
    home = governed_home()
    keys = []
    for candidate in _expand(value.strip(), cwd):
        if max_chars is not None and len(os.path.normpath(str(candidate))) > max_chars:
            continue
        resolve = not (remote_as_text and _remote_or_device(candidate))
        keys.append(_path_key(candidate, resolve))  # once, not once per governed file
    if not keys:
        return None
    for name in GOVERNED_FILES:
        target = home / name
        if _path_key(target, not (remote_as_text and _remote_or_device(target))) in keys:
            return name
    return None


def _path_candidates(value: str) -> list[str]:
    """The path words in `value` that end in a governed name, in linear time.

    They are the matches of the lazy pattern the reader used until 0.31.2,
    `[^<separators>]*?(?:CLAUDE\\.md|settings\\.local\\.json|settings\\.json)(?![\\w.])` (case
    folded), whose prefix tried every start of a word: a long word without a governed name
    took time in its square. Each governed name, found once, is extended back to the last
    separator before it, or to the end of the previous candidate when no separator stands
    between them (as `finditer` resumed there). The names cannot overlap, so finding them
    left to right finds them all; `test_owner_acts_gate.py` holds the two forms equal.
    """
    found: list[str] = []
    resume = 0
    for name in _PATH_NAME.finditer(value):
        _checkpoint()
        last = _UP_TO_LAST_SEPARATOR.match(value, resume, name.start())
        begin = last.end() if last else resume
        found.append(value[begin : name.end()])
        resume = name.end()
    return found


def _shell_write(tokens: list[Token], index: int | None, cwd: str | None) -> Act | None:
    """A shell command that names a governed file and is not a read-only form."""
    program = None if index is None else program_name(tokens[index].value)
    if program == 'sed' and not any(t.value.startswith(('-i', '--in-place')) for t in tokens):
        program = 'cat'  # sed without -i only prints
    after_redirect = False
    for token in tokens:
        if token.op:
            after_redirect = token.value.startswith(('>', '&>')) or '>' in token.value
            continue
        _checkpoint()
        for candidate in _path_candidates(token.value):
            _checkpoint()  # each candidate is resolved on disk: a fraction of a millisecond
            name = governed_target(candidate, cwd, MAX_SHELL_PATH, remote_as_text=True)
            if name and (after_redirect or program not in _READ_ONLY):
                return Act(1, 'shell-write', name, f'shell write to {name}')
        after_redirect = False
    return None


def _setenv_acts(text: str, masked: str) -> list[Act]:
    """The `[Environment]::SetEnvironmentVariable(` calls in `masked` (outside quotes) with a
    scope other than the process, read from `text`.

    A call's arguments are read up to the next such call at most (`_call_args`): until 0.31.2
    they were read to the end of the text when no `)` closed the call, in time that grew with
    the square of the text (1,400 unclosed calls, 61.6 KB, took about 5 s with no deadline
    check). A call that a `)` closes before the
    next one, or the last call, gives the act it gave before; a call that runs into the next
    one, which only a call nested in another's arguments or an unclosed call does, is an act
    keyed by its first argument, whatever its scope (over-matching on the deny side).
    """
    acts = []
    matches = list(_SETENV.finditer(masked))
    for index, m in enumerate(matches):
        _checkpoint()
        stop = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        args, closed = _call_args(text, m.end(), stop)
        name = args[0].strip().strip('\'"')
        if closed or stop == len(text):
            if len(args) < 3:
                continue  # the process scope: gone when the process ends
            scope = re.sub(r'\s+', '', args[2]).lower().strip('\'"')
            if scope == 'process' or scope.endswith('::process'):
                continue
        acts.append(Act(3, 'shell', name or None, f'SetEnvironmentVariable {name}'))
    return acts


def _call_args(text: str, start: int, stop: int) -> tuple[list[str], bool]:
    """The comma-separated arguments of a call whose `(` ends just before `start`, read up to
    `stop` at most, and whether a `)` closed the call before `stop`."""
    args: list[str] = []
    buf: list[str] = []
    depth, quote, k = 0, '', start
    while k < stop:
        if not (k - start + 1) % CHECK_EVERY:
            _checkpoint()
        c = text[k]
        if quote:
            buf.append(c)
            if c == quote:
                quote = ''
        elif c in '\'"':
            quote = c
            buf.append(c)
        elif c in '([{':
            depth += 1
            buf.append(c)
        elif c in ')]}':
            if depth == 0 and c == ')':
                args.append(''.join(buf).strip())
                return args, True
            depth -= 1
            buf.append(c)
        elif c == ',' and depth == 0:
            args.append(''.join(buf).strip())
            buf = []
        else:
            buf.append(c)
        k += 1
    args.append(''.join(buf).strip())
    return args, False


def shell_acts(
    command: str, shell: str, cwd: str | None, depth: int = 0, ceiling: float | None = None
) -> list[Act]:
    """Every owner-only act a Bash ('bash') or PowerShell ('powershell') command performs.

    At the top level two readers run, one after the other: the 0.31.0 reader
    (`_frozen_acts`), with no limit of its own, then this module's reader under its deadline
    (`_read_in_time`): NEW_READER_BUDGET seconds, cut to what is left before `ceiling` (a
    `_clock()` time), and not at all once `ceiling` has passed. The acts are this reader's,
    then those of the 0.31.0 reader's that are not among them (by family and key). When this
    reader raises or runs out of time, the failure is logged and the 0.31.0 reader's acts
    stand alone. When the frozen copy is missing or does not load, this reader goes on alone
    and the log says so (`_frozen_reader`). `tool_acts` calls this for a shell call, and the
    tests call it directly; the hook calls `tool_acts` only for a file call. For a shell
    command it decides in two steps with the same two readers (`_decide_shell`), running this
    reader only where the 0.31.0 reader's verdict is allow.
    """
    if depth != 0 or not isinstance(command, str):
        return read_shell_acts(command, shell, cwd, depth)
    frozen = _frozen_acts(command, shell, cwd)
    try:
        acts = _read_in_time(command, shell, cwd, ceiling)
    except Exception as exc:
        _log_reader_failure('new', exc)
        acts = []
    seen = {(a.family, a.key) for a in acts}
    for act in frozen:
        if (act.family, act.key) not in seen:
            seen.add((act.family, act.key))
            acts.append(act)
    return acts


class ReaderTimeoutError(Exception):
    """The new reader reached its deadline before it finished (`_checkpoint`)."""


_deadline: float | None = None  # while the new reader runs at the top level: when it stops


def _checkpoint() -> None:
    """Raise ReaderTimeoutError once the deadline has passed; with no deadline set (outside
    `_new_reader_deadline`, as while the 0.31.0 reader's acts are decided) it does nothing.

    The new reader calls this between its units of work, so it stops within one unit of the
    deadline. A unit is one of: CHECK_EVERY characters of a pass over the text, a quoted
    string, a heredoc body or a `SetEnvironmentVariable(` call's arguments (`_tick`);
    CHECK_EVERY words of a pass over one command's words (finding the program, its arguments,
    an act, a wrapper) or matches of a search (`_paced`); SEARCH_WINDOW characters of a
    regular-expression search over a wrapper's quoted argument (`_search_in_windows`); a word,
    a command, a heredoc, a call, a read of a text with its backslash-newlines removed; one
    path word, resolved on disk only up to MAX_SHELL_PATH characters and never when it is a
    UNC or device path; one other regular-expression pass over the text or a word, in C;
    deciding one of the new reader's own acts. A unit's time grows with the input and, for
    a word that expands the home path many times, with that path's length; the intervals
    measured on one laptop are in the 0.31.2 entry of the CHANGELOG.

    What `test_owner_acts_gate.py` holds between two checks is an amount of work, on the inputs
    it builds, and one CPU time for what a loop count does not see:

    - at most 8 * CHECK_EVERY loop iterations of Python code (`_WORK_PER_CHECK`), leaving out
      three walks that count as one unit (`_ONE_UNIT_PASSES`): on one input per pass, of 256 KB
      (16 KB for a deep path; the read of `path names` may stop at its deadline before the
      input ends), in `test_every_pass_of_the_new_reader_checks_its_deadline_often`; on 131,072
      items (one run of 8 MB), in
      `test_the_longest_passes_check_the_deadline_within_a_bounded_amount_of_work`; and on a
      wrapper's argument of up to 220 KB, in
      `test_a_wrapped_word_with_git_config_repeated_is_searched_in_linear_time`;
    - at most SEARCH_WINDOW characters and the reach past them in one windowed search, with a
      check before each, in `test_the_windowed_searches_check_the_deadline_once_per_window`;
    - at most 0.5 s of this thread's CPU time (`_GAP_LIMIT`), in the first and the third test
      named above: a call into C goes round no Python loop.
    """
    if _deadline is not None and _clock() >= _deadline:
        raise ReaderTimeoutError


@contextlib.contextmanager
def _new_reader_deadline(ceiling: float | None):
    """The new reader's deadline for the block: NEW_READER_BUDGET from now, or `ceiling` (a
    `_clock()` time) if earlier; `_checkpoint` raises once it has passed."""
    global _deadline
    deadline = _clock() + NEW_READER_BUDGET
    if ceiling is not None:
        deadline = min(deadline, ceiling)
    saved, _deadline = _deadline, deadline
    try:
        yield
    finally:
        _deadline = saved


def _read_in_time(command: str, shell: str, cwd: str | None, ceiling: float | None) -> list[Act]:
    """`read_shell_acts` under `_new_reader_deadline(ceiling)`. A deadline already passed
    raises ReaderTimeoutError before any reading."""
    with _new_reader_deadline(ceiling):
        _checkpoint()
        return read_shell_acts(command, shell, cwd)


_FROZEN_NAME = 'owner_acts_gate_0_31_0'
_FROZEN_FILE = Path(__file__).resolve().parent / f'{_FROZEN_NAME}.py'
_FROZEN_MODULE = '_session_workflow_' + _FROZEN_NAME
_frozen_cache: list = []  # the loaded module, or None when it could not be loaded


def _frozen_reader():
    """The 0.31.0 gate, a frozen copy loaded once from the file beside this one, or None.

    It is loaded by its path, never through `sys.path`, so the copy that runs is this
    folder's, wherever this module is imported from. A copy that is missing or does not load
    is logged once per process, and the gate goes on with the new reader alone.

    Once loaded, the copy's `_same_path` is replaced (`_text_same_path`): a pair in which
    either path is a UNC or device path (`_remote_or_device`) is compared by its normalized
    text and never resolved on disk, since resolving `//192.0.2.1/x/CLAUDE.md` opens a network
    connection, which kept the hook past its 10 s (2026-11-22 verification); every other pair
    goes to the copy's own `_same_path`. That function is the only place the copy's shell
    path resolves a path on disk, and its shell-write arm only logs, so no verdict changes.
    The file's bytes do not change (`test_owner_acts_gate.py` pins its sha256).

    What stays open in the copy: it still takes time in the square of a long word's length
    (the 0.31.2 entry of the CHANGELOG), of which a 1 MB double-quoted string after a
    governed act, which it does not finish, is the measured case; by inference it also takes
    time in the square of a deep path's depth, since it resolves every candidate that is not
    a UNC or device path, with no length limit (the comment at MAX_SHELL_PATH records that
    cost as measured for this module's reader; for the copy it is inferred, not measured);
    and a path not in UNC or device form whose resolution still reaches a network, such as a
    mapped drive letter, is still resolved (inferred, not measured).
    """
    if not _frozen_cache:
        module = None
        try:
            spec = importlib.util.spec_from_file_location(_FROZEN_MODULE, _FROZEN_FILE)
            module = importlib.util.module_from_spec(spec)
            sys.modules[_FROZEN_MODULE] = module  # dataclasses look their module up there
            spec.loader.exec_module(module)
            module._same_path = _text_same_path(module._same_path)
        except Exception as exc:
            sys.modules.pop(_FROZEN_MODULE, None)
            module = None
            _log_reader_failure('0.31.0', exc)
        _frozen_cache.append(module)
    return _frozen_cache[0]


def _text_same_path(same_path):
    """The 0.31.0 copy's `same_path(a, b)`, except that a pair in which either path is a UNC
    or device path (`_remote_or_device`) is compared by its normalized text, unresolved."""

    def compare(a: Path, b: Path) -> bool:
        if _remote_or_device(a) or _remote_or_device(b):
            return _path_key(a, resolve=False) == _path_key(b, resolve=False)
        return same_path(a, b)

    return compare


def _frozen_acts(command: str, shell: str, cwd: str | None) -> list[Act]:
    """The acts the 0.31.0 reader finds, as this module's `Act`; none when it fails."""
    try:
        reader = _frozen_reader()
        if reader is None:
            return []
        return [
            Act(a.family, a.arm, a.key, a.summary, dict(a.extra))
            for a in reader.shell_acts(command, shell, cwd)
        ]
    except Exception as exc:
        _log_reader_failure('0.31.0', exc)
        return []


def _log_reader_failure(reader: str, exc: BaseException) -> None:
    """One log line saying a reader did not finish: `reader-timeout` when it ran out of time
    (ReaderTimeoutError), `reader-failed` otherwise; its name and the exception's type only,
    never the message, which may quote the command."""
    append_log(
        {
            'ts': time.strftime('%Y-%m-%dT%H:%M:%S'),
            'event': 'reader-timeout' if isinstance(exc, ReaderTimeoutError) else 'reader-failed',
            'reader': reader,
            'error': type(exc).__name__,
        }
    )


def read_shell_acts(command: str, shell: str, cwd: str | None, depth: int = 0) -> list[Act]:
    """The acts this module's reader finds in a command, without the 0.31.0 reader's."""
    if depth > MAX_DEPTH or not isinstance(command, str):
        return []
    result = scan(command, shell)
    acts: list[Act] = list(_setenv_acts(result.text, result.masked))
    # A deadline check before each pass over one command's words: each pass is linear in them.
    for tokens in result.commands:
        _checkpoint()
        index = _program_index(tokens)
        if index is not None:
            name = program_name(tokens[index].value)
            _checkpoint()
            args = _args(tokens, index)
            _checkpoint()
            act = None
            if name == 'claude':
                act = _claude_act(args, command)
            elif name == 'setx':
                act = _setx_act(args)
            elif name == 'git':
                act = _git_act(args)
            else:
                act = _registry_env_act(name, args)
            if act is not None:
                acts.append(act)
            _checkpoint()
            inner = _wrapper_inner(name, args)
            if inner is not None or name in _WRAPPERS:
                acts.extend(_wrapper_acts(inner, args, cwd, depth))
                continue
        _checkpoint()
        write = _shell_write(tokens, index, cwd)
        if write is not None:
            acts.append(write)
    for script, script_shell in result.scripts:
        acts.extend(read_shell_acts(script, script_shell, cwd, depth + 1))
    return _dedupe(acts)


def _wrapper_acts(inner, args, cwd, depth) -> list[Act]:
    found = read_shell_acts(inner[0], inner[1], cwd, depth + 1) if inner else []
    families = {a.family for a in found}
    for token in args:
        _checkpoint()
        if not token.quoted:
            continue
        hits = _family_tokens(token.value) if not {2, 3, 4} <= families else set()
        for family in (2, 3, 4):
            if family not in families and family in hits:
                found.append(Act(family, 'shell', None, 'wrapped ' + FAMILY_NAMES[family]))
                families.add(family)
        governed = None if 1 in families else _search_in_windows(_GOVERNED_NAME, token.value)
        if governed is not None:
            name = governed.group(0)
            found.append(Act(1, 'shell-write', name, f'wrapped shell write naming {name}'))
            families.add(1)
    return found


# Characters one regular-expression search reads between two deadline checks
# (`_search_in_windows`): about 0.04 s for the slowest pattern searched that way, on one laptop.
SEARCH_WINDOW = 1 << 20


def _search_in_windows(pattern: re.Pattern, value: str, reach: int = 64) -> re.Match | None:
    """`pattern.search(value)`, read SEARCH_WINDOW characters at a time with a deadline check
    before each window, for a pattern whose match and what its lookarounds read span fewer
    than `reach` characters.

    Each window reaches `reach` characters past its end, and a match is taken only when it
    starts inside the window proper: such a match lies whole inside what was searched, and a
    word boundary at the window's start reads the character before it (Python's `re` reads the
    real text before `pos`), so it is the match a search of the whole text finds first. One that
    starts later is found again in the next window, where its true end is in view."""
    n = len(value)
    pos = 0
    while True:
        _checkpoint()
        end = min(n, pos + SEARCH_WINDOW + reach)
        m = pattern.search(value, pos, end)
        if m is not None and (m.start() < pos + SEARCH_WINDOW or end == n):
            return m
        if end == n:
            return None
        pos += SEARCH_WINDOW


def _family_tokens(value: str) -> set[int]:
    """The families whose program token `value` holds (`_RUN` and the patterns after it), in
    time linear in its length.

    Until 0.31.2 three patterns, case folded, decided it:
    `\\bclaude(?:\\.exe)?\\s+(?:-\\S+\\s+)*plugins?\\b` (family 2),
    `\\bsetx\\b|setenvironmentvariable` (3) and
    `\\bgit(?:\\.exe)?\\s+(?:-\\S+\\s+)*config\\b[^\\n]*--global\\b` (4). From each `git` or
    `claude` they tried every run of options and the rest of the line, in time that grew with
    the square of the word (0.84 s for 55 KB of `git config ` repeated). Here the word is cut
    once into runs of non-blanks, read from the last: a run that ends in `claude` or `git` at
    a word boundary counts when the runs after it are options (`-` and more) up to one that starts
    with `plugin` or `config` at a word boundary; for family 4, a `--global` must then start at
    or after the end of that `config`, with no newline between. `test_owner_acts_gate.py`
    holds the two forms equal.
    """
    found: set[int] = set()
    if _search_in_windows(_SETX_TOKEN, value) is not None:
        found.add(3)
    runs = [m.span() for m in _paced(_RUN.finditer(value))]
    starts = [m.start() for m in _paced(_GLOBAL_WORD.finditer(value))]
    newlines = [m.start() for m in _paced(_NEWLINE.finditer(value))]

    def global_after(end: int) -> bool:
        k = bisect.bisect_left(starts, end)
        if k == len(starts):
            return False
        line = bisect.bisect_left(newlines, end)
        return line == len(newlines) or newlines[line] >= starts[k]

    plugin_end: int | None = None  # where the plugin word that the runs after this one reach ends
    config_end: int | None = None
    for k in range(len(runs) - 1, -1, -1):
        if not k % CHECK_EVERY:
            _checkpoint()
        a, b = runs[k]
        # a match ends the run and is as long as its pattern: the run's tail is searched alone
        if plugin_end is not None and _CLAUDE_RUN.search(value, max(a, b - _CLAUDE_REACH), b):
            found.add(2)
        if (
            4 not in found
            and config_end is not None
            and _GIT_RUN.search(value, max(a, b - _GIT_REACH), b)
            and global_after(config_end)
        ):
            found.add(4)
        if value[a] != '-' or b - a < 2:  # an option (`-` and more) passes the word after it on
            m = _PLUGIN_WORD.match(value, a, b)
            plugin_end = m.end() if m else None
            m = _CONFIG_WORD.match(value, a, b)
            config_end = m.end() if m else None
    return found


def _dedupe(acts: list[Act]) -> list[Act]:
    seen, out = set(), []
    for act in acts:
        key = (act.family, act.arm, act.key)
        if key not in seen:
            seen.add(key)
            out.append(act)
    return out


class _NamedCall(NamedTuple):
    """A call read by Claude Code's name, when `tool_call.py` is not beside this file."""

    kind: str
    dialects: tuple[str, ...]
    command: str | None
    paths: tuple[str, ...]


def _read_by_name(payload: dict) -> _NamedCall | None:
    """The reading by Claude Code's names this gate had before the shared reader."""
    tool_name = payload.get('tool_name')
    tool_input = payload.get('tool_input')
    if tool_name not in TOOLS or not isinstance(tool_input, dict):
        return None
    if tool_name in ('Bash', 'PowerShell'):
        command = tool_input.get('command')
        if not isinstance(command, str):
            return None
        return _NamedCall('shell', ('bash' if tool_name == 'Bash' else 'powershell',), command, ())
    path = tool_input.get('notebook_path' if tool_name == 'NotebookEdit' else 'file_path')
    return _NamedCall('file', (), None, (path,)) if isinstance(path, str) else None


def _read(payload: dict):
    """The call `payload` asks for (`tool_call.read_call`), or None."""
    return read_call(payload) if read_call is not None else _read_by_name(payload)


def tool_acts(
    tool_name: str,
    tool_input: dict,
    cwd: str | None,
    ceiling: float | None = None,
    call=None,
) -> list[Act]:
    """The owner-only acts one tool call performs (`ceiling`: see `shell_acts`). `call` is the
    call as `tool_call.read_call` reads it; without it the call is read from `tool_name` and
    `tool_input` alone."""
    if call is None:
        call = _read({'tool_name': tool_name, 'tool_input': tool_input})
    if call is None:
        return []
    if call.kind == 'shell':
        if len(call.dialects) == 1:
            return shell_acts(call.command, call.dialects[0], cwd, ceiling=ceiling)
        return _dedupe(
            [
                a
                for shell in call.dialects
                for a in shell_acts(call.command, shell, cwd, ceiling=ceiling)
            ]
        )
    acts = []
    for path in call.paths:
        name = governed_target(path, cwd)
        if name:
            acts.append(Act(1, 'edit', name, f'{tool_name} {name}'))
    return _dedupe(acts)


# ------------------------------------------------------------------ state


def mode() -> str:
    """on | observe | off. Unset is on: `== '0'` turns it off, `== 'observe'` logs only."""
    value = os.environ.get(GATE, 'on').strip().lower()
    if value == '0':
        return 'off'
    if value == 'observe':
        return 'observe'
    return 'on'


def _state_dir() -> Path:
    override = os.environ.get(STATE_DIR_ENV)
    if override:
        return Path(override)
    base = os.environ.get('CLAUDE_PLUGIN_DATA') or tempfile.gettempdir()
    return Path(base) / 'owner-acts-gate'


def _safe_session(session_id: object) -> str:
    """The session's file name: the id itself when it can be one (every Claude Code id is a
    UUID), otherwise the id altered and cut, `~` and a short hash of the whole id, so that two
    ids do not share a record. No unaltered id holds a `~`. Two unaltered ids that differ only
    in case still share a file where the file system ignores case; `_read_record` takes only
    the session's own."""
    text = str(session_id or 'unknown')
    safe = re.sub(r'[^A-Za-z0-9._-]', '_', text)[:80]
    if safe == text:
        return safe
    digest = hashlib.sha256(text.encode('utf-8', 'surrogatepass')).hexdigest()
    return f'{safe}~{digest[:16]}'


def prompt_path(session_id: object) -> Path:
    return _state_dir() / 'prompts' / f'{_safe_session(session_id)}.json'


REPLACE_ATTEMPTS = 3
REPLACE_RETRY_S = 0.05


class _Written(NamedTuple):
    error: str | None  # the type of the exception that kept the record from being replaced
    cleared: bool  # no earlier authorization is left on record


def _write_record(session_id: object, prompt: str | None, why: str | None = None) -> _Written:
    """Replace the session's record with `prompt`, or, when that fails, leave no prompt on record.

    A record left in place keeps an authorization the owner may have just withdrawn. On Windows
    a process that holds it open makes the replace fail, whatever sharing it opened it with, so
    the replace is tried `REPLACE_ATTEMPTS` times and then the record is voided in place
    (`_void_record`). `why` says why a prompt was discarded (`discarded`), for the refusal.
    """
    path = prompt_path(session_id)
    tmp = path.with_suffix(f'.{os.getpid()}.tmp')
    empty = {
        'session_id': str(session_id),
        'ts': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'prompt': None,
    }
    if why is not None:
        empty['discarded'] = why
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(_json_text({**empty, 'prompt': prompt}), encoding='utf-8')
        _replace(tmp, path)
        return _Written(None, True)
    except Exception as exc:  # whatever stopped it, the earlier record must not stand
        with contextlib.suppress(OSError):
            tmp.unlink()
        return _Written(type(exc).__name__, _void_record(path, _json_text(empty)))


def _replace(tmp: Path, path: Path) -> None:
    for attempt in range(REPLACE_ATTEMPTS):
        try:
            os.replace(tmp, path)
            return
        except OSError:
            if attempt + 1 == REPLACE_ATTEMPTS:
                raise
            time.sleep(REPLACE_RETRY_S)


def _void_record(path: Path, empty: str) -> bool:
    """Make the record at `path` hold no prompt without replacing the file: write `empty` over
    it, else truncate it, else delete it. False when all three fail and the record stands.

    Measured on Windows (2026-12-26): a reader that opened the record with Python's `open`,
    which shares writes and not deletion, makes the replace and the delete fail and lets the
    write and the truncation through; one that shares deletion and not writes lets only the
    delete through; one that shares neither stops all of them."""
    for change in (
        lambda: path.write_text(empty, encoding='utf-8'),
        lambda: os.truncate(path, 0),
        path.unlink,
    ):
        try:
            change()
            return True
        except (FileNotFoundError, NotADirectoryError):
            return True  # there is no record
        except OSError:
            continue
    return False


def record_prompt(session_id: object, prompt: str) -> _Written:
    """Store the owner's latest prompt as the session's record."""
    return _write_record(session_id, prompt[:MAX_PROMPT_CHARS])


def clear_prompt(session_id: object, why: str | None = None) -> bool:
    """Leave no prompt on the session's record, so nothing stays authorized until the next
    recognized prompt. False when the earlier record could not be changed and still stands."""
    return _write_record(session_id, None, why).cleared


def _read_record(session_id: object) -> dict | None:
    try:
        data = json.loads(prompt_path(session_id).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    own = isinstance(data, dict) and data.get('session_id') == str(session_id)
    return data if own else None


def recorded_prompt(session_id: object) -> str | None:
    data = _read_record(session_id)
    prompt = data.get('prompt') if data is not None else None
    return prompt if isinstance(prompt, str) else None


def discarded(session_id: object) -> str | None:
    """What was wrong with the prompt that cleared the session's record: its origin, as
    `origin_shown` writes it, or `QUOTED`. None when the record holds a prompt or says nothing."""
    data = _read_record(session_id)
    if data is None or data.get('prompt') is not None:
        return None
    why = data.get('discarded')
    return why if isinstance(why, str) else None


MAX_ORIGIN_CHARS = 60


def origin_shown(payload: dict) -> str:
    """The prompt origin a payload carries, as one short line for the log and the refusal:
    the value as JSON text, `(missing)`, `(toolframe is <type>)`, or `(no toolframe)` for a
    Claude Code payload; never the prompt."""
    if 'toolframe' not in payload:
        return '(no toolframe)'
    extension = payload['toolframe']
    if not isinstance(extension, dict):
        return f'(toolframe is {type(extension).__name__})'
    if 'prompt_origin' not in extension:
        return '(missing)'
    value = extension['prompt_origin']
    try:
        text = json.dumps(value)  # ASCII: every control and line separator is escaped
    except (TypeError, ValueError, RecursionError):
        text = f'({type(value).__name__})'
    return text[:MAX_ORIGIN_CHARS]


_SURROGATE = re.compile(r'[\ud800-\udfff]')


def _json_text(value: object) -> str:
    """`value` as JSON text that always encodes as UTF-8.

    A payload's JSON may carry a lone surrogate (`\\ud800`), which reaches a key and the
    deny reason as a code point that UTF-8 cannot encode: the write raised, main()
    swallowed it, and the act ran. A surrogate can only stand inside a JSON string, so it
    is written back as its `\\uXXXX` escape. A JSON reader reads a lone one back as the same
    code point, but a high surrogate written just before a low one comes back as the single
    character the pair encodes (`\\ud83d` then `\\ude00` is read as U+1F600), so the text read
    back is not always the string written.
    """
    text = json.dumps(value, ensure_ascii=False)
    return _SURROGATE.sub(lambda m: f'\\u{ord(m.group(0)):04x}', text)


def append_log(entry: dict) -> None:
    append_logs([entry])


def append_logs(entries: list[dict]) -> None:
    """Append one line per entry to the log, in one write: opening the file once per act took
    about half of 0.5 ms per act, 18,000 acts and more in one command (2026-11-22)."""
    if not entries:
        return
    with contextlib.suppress(Exception):
        path = _state_dir() / 'log.ndjson'
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('a', encoding='utf-8') as fh:
            fh.write(''.join(_json_text(entry) + '\n' for entry in entries))


# ------------------------------------------------------------------ handlers


def handle_prompt_submit(payload: dict) -> None:
    """Record the owner's latest prompt. A prompt the gate cannot read clears the record
    instead, since it may be the owner withdrawing an authorization, and one that cannot be
    stored leaves no earlier one on record (`_write_record`); each leaves one log line."""
    current = mode()
    if current == 'off':
        return
    session_id = payload.get('session_id')
    origin = read_prompt_origin(payload)
    prompt = payload.get('prompt')
    unread = _unread_reason(origin, prompt)
    if not session_id:
        # No record to write or clear: from another harness, a prompt that would have done
        # either leaves its line.
        if origin is not None and (unread or is_owner_typed_payload(payload)):
            why = unread or 'no session_id'
            _log_prompt(
                '', 'prompt-discarded', current, False, origin=origin_shown(payload), why=why
            )
        return
    if unread:
        shown = origin_shown(payload)
        # The refusal names the origin only when the origin is what was wrong.
        why = shown if origin == UNRECOGNIZED_ORIGIN else unread if unread == QUOTED else None
        cleared = clear_prompt(session_id, why)
        _log_prompt(session_id, 'prompt-discarded', current, cleared, origin=shown, why=unread)
        return
    if isinstance(prompt, str) and is_owner_typed_payload(payload):
        written = record_prompt(session_id, prompt)
        if written.error is not None:
            _log_prompt(
                session_id, 'prompt-not-stored', current, written.cleared, error=written.error
            )


# What a prompt from Claude Code itself opens with, after its reminder blocks. The last one is a
# heading that Claude Code put before the `Background` marker of two spawned sessions; the one
# before it stands ahead of a peer message in the cases of `test_prompt_kind.py`.
_HARNESS_OPENINGS = (
    *SYNTHETIC_PREFIXES,
    *SYNTHETIC_MARKERS,
    'A message from a peer session follows.',
    'Task (from the session that started this one)',
)
QUOTED = 'a marker does not open the prompt'


def _unread_reason(origin: str | None, prompt: object) -> str | None:
    """Why the gate cannot tell whether a prompt is the owner's, or None when it can. A marker
    or a prefix of `prompt_kind` near the start that does not open the prompt may be the owner
    quoting a message (`is_owner_typed` looks for a prefix only at the start)."""
    if origin == UNRECOGNIZED_ORIGIN:
        return 'origin not recognized'
    if origin in ('harness', 'command') and not isinstance(prompt, str):
        return 'prompt is not text'
    if origin != 'adapter' and isinstance(prompt, str):
        body = _REMINDER.sub('', prompt).strip()
        head = body[:SYNTHETIC_HEAD_CHARS]
        marked = not is_owner_typed(prompt) or any(p in head for p in SYNTHETIC_PREFIXES)
        if marked and body and not body.startswith(_HARNESS_OPENINGS):
            return QUOTED
    return None


def _log_prompt(session_id: object, event: str, current: str, cleared: bool, **extra: str) -> None:
    """One log line on a prompt that was not recorded; never the prompt. `cleared` false means
    an earlier authorization may still stand."""
    append_log(
        {
            'ts': time.strftime('%Y-%m-%dT%H:%M:%S'),
            'session_id': str(session_id),
            'event': event,
            **extra,
            'cleared': cleared,
            'mode': current,
        }
    )


def _safe_key(key: str | None) -> bool:
    """A key that can stand as one word inside an example sentence."""
    return isinstance(key, str) and bool(key) and not _UNSAFE_KEY.search(key)


def example_for(act: Act) -> str:
    """The sentence that would authorize `act`, built from the denied object.

    Never raises: main() swallows any exception and exits 0, which would turn a deny
    into an allow. An unreadable or awkward key falls back to the family's fixed example.
    """
    try:
        key = act.key
        if act.family == 1 and _safe_key(key):
            return f"'pode editar o {key}'"
        if act.family == 2 and isinstance(key, str) and '@' in key:
            return f"'pode atualizar o plugin {key}'"
        if act.family == 3 and _safe_key(key):
            return f"'pode definir a variavel de ambiente {key}'"
    except Exception:  # noqa: S110 - fail open to the fixed example, never raise
        pass
    return EXAMPLES[act.family]


def deny_reason(denied: list[Act], why_discarded: str | None = None) -> str:
    """The refusal's text. `why_discarded` says what was wrong with a prompt that cleared the
    record (`discarded`): the text then says the owner's latest prompt was not read, instead of
    saying it names no act, and whether typing the sentence again helps."""
    families = sorted({a.family for a in denied})
    acts = '; '.join(a.summary for a in denied)
    if why_discarded is None:
        why = (
            ", an act only the owner authorizes, and no sentence of the owner's latest "
            'prompt names it with an act verb. A general go-ahead does not cover it.'
        )
    elif why_discarded == QUOTED:
        why = (
            ', an act only the owner authorizes, and no owner prompt is on record: the latest '
            'prompt held a message of another session or a notice, so the gate did not read it '
            'and dropped any earlier authorization. The owner should repeat the authorization '
            'in a prompt without it.'
        )
    else:
        why = (
            ', an act only the owner authorizes, and no owner prompt is on record: the latest '
            f'prompt came with the prompt origin {why_discarded}, and only a prompt whose origin is '
            "exactly `harness` or `command` is read as the owner's, so it was set aside and "
            'any earlier authorization dropped. Retyping the sentence does not help while the '
            'adapter sends that origin; tell the owner.'
        )
    lines = [
        f'Owner-acts gate: denied ({acts}). This is '
        + ' and '.join(FAMILY_NAMES[f] for f in families)
        + why,
        'Do not retry it or route around it (another tool, a wrapper, a script). Put it to '
        'the owner in your final block, framed: what the act is and why, the exact command '
        'or edit, and its side effects: ' + '; '.join(SIDE_EFFECTS[f] for f in families) + '.',
        'The owner authorizes it with a sentence naming the object and the act, for example '
        + ' or '.join(dict.fromkeys(example_for(a) for a in sorted(denied, key=lambda a: a.family)))
        + '.',
    ]
    return ' '.join(lines)


# Where a name itself holds a value: a URL's user and password, and `=` with what follows it.
_VALUE_IN_NAME = re.compile(r'(?<=://)[^/]*@|=.*', re.S)


def _logged_names(act: Act, sentence: str | None) -> dict[str, str | None]:
    """The log line's `key`, and as its `sentence` only the words that name the act's object:
    what stands before or after them may be a value the owner typed."""
    names = {'key': act.key, 'sentence': None}
    if sentence:
        norm = fold(sentence).strip()
        start, end = _object_spans(act, norm, sentence)[0]
        names['sentence'] = norm[start:end]
    return {k: v and _VALUE_IN_NAME.sub('', v) for k, v in names.items()}


class _Decisions:
    """Decides acts against the recorded prompt, read once and only when an act needs it, and
    gathers one log line per act for `flush` to append in one write."""

    def __init__(self, payload: dict, tool_name: str, current: str):
        self.session_id = payload.get('session_id')
        self.tool_name = tool_name
        self.mode = current
        self.lines: list[dict] = []
        self._prompt: list = []

    def prompt(self) -> str | None:
        if not self._prompt:
            sid = self.session_id
            self._prompt.append(recorded_prompt(sid) if sid else None)
        return self._prompt[0]

    def decide(self, acts: list[Act]) -> list[Act]:
        """The acts denied; a deadline check (`_checkpoint`) before each act, which counts only
        while the new reader's deadline is set."""
        denied: list[Act] = []
        now = time.strftime('%Y-%m-%dT%H:%M:%S')
        for act in acts:
            _checkpoint()
            prompt = self.prompt()
            sentence = authorizing_sentence(prompt, act)
            would = 'allow' if sentence else 'deny'
            if would == 'allow':
                decision = 'allow'
            elif act.arm == 'shell-write' or self.mode == 'observe':
                decision = 'observe'
            else:
                decision = 'deny'
                denied.append(act)
            self.lines.append(
                {
                    'ts': now,
                    'session_id': str(self.session_id or ''),
                    'tool': self.tool_name,
                    'family': act.family,
                    'arm': act.arm,
                    **_logged_names(act, sentence),
                    'decision': decision,
                    'would': would,
                    'mode': self.mode,
                    'recorded_prompt': prompt is not None,
                }
            )
        return denied

    def flush(self) -> None:
        append_logs(self.lines)
        self.lines = []


def _decide_shell(
    decisions: _Decisions, command: str, shell: str, cwd: str | None, ceiling: float | None
) -> list[Act]:
    """The acts of a Bash or PowerShell command that the gate denies, decided in two steps.

    First the 0.31.0 reader's acts (`_frozen_acts`), read and decided as 0.31.0 did, with no
    new limit. If one of them is denied, the verdict is deny whatever else the command holds,
    so the gate denies at once and the new reader does not run: in a case 0.31.0 denies, the
    gate does 0.31.0's work plus loading the copy. Otherwise (no act, or every act authorized
    or only logged) the new reader runs under its deadline (`_new_reader_deadline`), and its
    acts that the 0.31.0 reader did not find (by family and key) are decided under the same
    deadline. When the deadline passes or the new reader raises, before or while those acts are
    decided, the failure is logged, their decisions are dropped, and the 0.31.0 reader's
    verdict, allow, stands. Where both steps run to the end, the acts decided are those
    `shell_acts` returns (the same families and keys), in another order.
    """
    return _decide_reading(decisions, command, shell, cwd, ceiling)[0]


def _decide_reading(
    decisions: _Decisions, command: str, shell: str, cwd: str | None, ceiling: float | None
) -> tuple[list[Act], Exception | None]:
    """`_decide_shell`'s two steps on one reading of `command` in the dialect `shell`: the acts
    denied, and the exception that stopped the new reader before it decided (ReaderTimeoutError
    when it ran out of time, another when it failed), or None."""
    frozen = _frozen_acts(command, shell, cwd)
    denied = decisions.decide(frozen)
    decisions.flush()
    if denied:
        return denied, None
    try:
        with _new_reader_deadline(ceiling):
            _checkpoint()
            known = {(a.family, a.key) for a in frozen}
            acts = read_shell_acts(command, shell, cwd)
            denied = decisions.decide([a for a in acts if (a.family, a.key) not in known])
    except Exception as exc:
        decisions.lines = []
        _log_reader_failure('new', exc)
        return [], exc
    decisions.flush()
    return denied, None


def _decide_typed_shell(
    decisions: _Decisions,
    command: str,
    dialects: tuple[str, ...],
    cwd: str | None,
    ceiling: float | None,
) -> tuple[list[Act], tuple[str, Exception] | None]:
    """A shell call another harness types, read in each of its dialects in turn, each reading
    as `_decide_shell`'s; the next reading runs only when this one allows. Returns the acts
    denied, and, when a reading's new reader stopped before it decided, which denies the call
    and ends the reading, that dialect and the exception that stopped it (or None)."""
    for shell in dialects:
        denied, stop = _decide_reading(decisions, command, shell, cwd, ceiling)
        if denied:
            return denied, None
        if stop is not None:
            return [], (shell, stop)
    return [], None


def _stop_reason(shell: str) -> str:
    return (
        f'Owner-acts gate: denied. The {shell} reading of this command did not finish (its '
        'reader ran out of time or failed), and a shell call from another harness whose reading '
        'did not finish is denied, since the act it may hold was not decided. Do not retry it or '
        'route around it; run the work as shorter commands, or put it to the owner in your '
        'final block.'
    )


def _deny(reason: str) -> dict:
    return {
        'hookSpecificOutput': {
            'hookEventName': 'PreToolUse',
            'permissionDecision': 'deny',
            'permissionDecisionReason': reason,
        }
    }


def handle_pre_tool_use(payload: dict, ceiling: float | None = None) -> dict | None:
    """The PreToolUse decision: a deny payload, or None to allow. `ceiling` is the `_clock()`
    time past which the new reader does not read (`_decide_shell`)."""
    current = mode()
    if current == 'off':
        return None
    call = _read(payload)
    if call is None:
        return None
    tool_name = payload.get('tool_name')
    cwd = payload.get('cwd') if isinstance(payload.get('cwd'), str) else None
    # Here, before the two readers: the frozen one would go straight to the folder of
    # the process, which is the plugin's.
    read_from(cwd)
    cwd = cwd or os.environ.get('CLAUDE_PROJECT_DIR') or None
    decisions = _Decisions(payload, tool_name, current)
    if call.kind == 'shell' and tool_name in TOOLS:
        denied = _decide_shell(decisions, call.command, call.dialects[0], cwd, ceiling)
    elif call.kind == 'shell':
        denied, stop = _decide_typed_shell(decisions, call.command, call.dialects, cwd, ceiling)
        if stop is not None:
            shell, exc = stop
            entry = {
                'ts': time.strftime('%Y-%m-%dT%H:%M:%S'),
                'session_id': str(decisions.session_id or ''),
                'tool': tool_name,
                'event': 'reader-stop',
                'dialect': shell,
                'decision': 'deny' if current == 'on' else 'observe',
                'mode': current,
            }
            if not isinstance(exc, ReaderTimeoutError):  # a failure: its type, never its message
                entry['error'] = type(exc).__name__
            append_log(entry)
            return _deny(_stop_reason(shell)) if current == 'on' else None
    else:
        denied = decisions.decide(tool_acts(tool_name, payload.get('tool_input'), cwd, call=call))
        decisions.flush()
    if not denied:
        return None
    return {
        'hookSpecificOutput': {
            'hookEventName': 'PreToolUse',
            'permissionDecision': 'deny',
            'permissionDecisionReason': deny_reason(
                denied, discarded(decisions.session_id) if decisions.session_id else None
            ),
        }
    }


def emit_json(output: dict) -> None:
    """Write `output` to stdout as UTF-8 JSON, whatever the console codepage and whatever
    the characters (`_json_text`)."""
    stream = sys.stdout
    reconfigure = getattr(stream, 'reconfigure', None)
    if reconfigure is not None:
        reconfigure(encoding='utf-8')
    stream.write(_json_text(output) + '\n')
    stream.flush()


def _load_stdin_json() -> dict | None:
    try:
        raw = sys.stdin.buffer.read().decode('utf-8-sig')
        data = json.loads(raw) if raw.strip() else None
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def main(argv: list[str] | None = None, started: float | None = None) -> int:
    """The hook. `started` is the `_clock()` time the hook's ceiling counts from: the
    script passes the time this module was loaded, and a caller in process gets now."""
    started = _clock() if started is None else started
    argv = sys.argv[1:] if argv is None else argv
    try:
        payload = _load_stdin_json()
        if payload is None or not GOVERNED_FILES:
            return 0
        event = payload.get('hook_event_name')
        if '--prompt-submit' in argv or (not argv and event == 'UserPromptSubmit'):
            handle_prompt_submit(payload)
            return 0
        if '--pre-tool-use' in argv or (not argv and event == 'PreToolUse'):
            output = handle_pre_tool_use(payload, started + HOOK_CEILING)
            if output is not None:
                emit_json(output)
        return 0
    except Exception:
        return 0


if __name__ == '__main__':
    sys.exit(main(started=_STARTED))
