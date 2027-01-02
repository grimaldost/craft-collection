"""Two checks around a message: the open asks, and the four fields of a closing message.

    python final_block_gate.py --prompt-submit   # UserPromptSubmit
    python final_block_gate.py --stop            # Stop
    python final_block_gate.py --health          # print the ledgers' counts and the asks that left

Both read `last_assistant_message` (never the transcript, which may lag) and the settings of
`skills/reader-reports/scripts/report_form.py`. When that script or `panel.py` beside it cannot
be imported, a message is read without its fields or a panel, and the field check is quiet.

The pending-asks gate. An open ask is owed a line in each round until a line closes it.
Measured on 2026-10-25 over 499 turns: a third of the turns that asked for a decision raised it
first in a message the agent continued past, and 36% of those asks were absent from the final
block, the only text the operator reads. Prose rules were in context the whole time.

A per-session ledger under the plugin's data directory keeps the asks. Three exact lines are
read, in English or Portuguese, and are never asks themselves:

    Still open (since <date>): <the ask>? <recommendation>     Em aberto (...)
    Answered (<the ask>): "<the reader's words>"               Respondida (...)
    Withdrawn (<the ask>): <reason>                            Retirada (...)

- What an ask is. Asks are found lexically (question marks with a second-person or
  permission marker, explicit requests, pending-list markers), at a measured 82% recall. In a
  doubt a sentence is an ask: a false one costs a line, a lost one costs a decision. When the
  reader chose the style, an ask is kept without the `Decision N:` before it, whose number is of
  one message only. When the message also has the form, each numbered new decision of the second
  field is one ask too, whatever its words, with the lines that explain it; a sentence of the
  last field that only puts a numbered item again, new or still open, by `Decision N`, word
  for word or by asking for a yes, with the choice in a few words or without, is none; and an
  open item that names no ask on the list puts its own there. Beside a numbered item, or when
  the field opens by saying that there is none, its lines without a number put no ask: they are
  of other sessions. Every other line is read as said above.
- How it leaves. By an `Answered` or `Withdrawn` line, when a longer text of the same ask
  takes its place, or, the oldest first, past the cap of 40. A line that fits two asks
  equally, or none, closes nothing, and one that fits an ask closed before, or a question of
  this session that only a panel has, is of that one. A longer text takes no place when it is
  a numbered decision, when the panel holds either, or when the message carries the ask beside
  it. The quotation is not checked: that would mean storing the prompts.
- What a panel says. A question is of this session when a panel, of its folder or of another,
  recorded it from this session. An ask that is one, by `same_question`, is open or closed as the
  panel says: closed there, it leaves the list if it was put before, or in a message written while
  another session closed it, but one that this session closed and puts again is a new ask, and what
  fits two asks closes neither; open there, no line takes it off and its text stays; opened again,
  it returns, listed before or not. A panel closed since still says what it closed. A question that
  moved to a register is not closed: it lives in that file. The question of another session, with
  the same words or not, changes nothing on the list.
- When it is owed. An ask is carried by the same question put again, by a `Still open` line,
  or, in the round that raised it, by two of its words in the rest of the text. At a stop
  with nothing in flight (`background_tasks` empty or absent), the asks nothing carried are
  named through `additionalContext`, once each a round, and marked advised only after the
  advice was written. An owner-typed prompt (`prompt_kind.py`) starts a new round, and so
  does the passing of `away_hours` without one; a notification, a hand-back, a peer message
  or a prompt an adapter marks as its own does not.

`SESSION_WORKFLOW_FINAL_BLOCK_GATE`: unset, `observe` or any other value records what it would
have advised and prints nothing, since the ask detector is a heuristic; `on` prints the advice;
`0` turns this gate off.

The field check. At Stop it stores what the message got wrong, in place of what the one before
did, and prints nothing, because what a Stop hook says makes the model write a second message.
A long message without the form is a fault, and so is a message that leaves out the panel's page
after an earlier message gave it. At the next prompt, whoever wrote it, it tells once: each
question of this session that a panel closed, with the reader's words or the reason, or that
moved to a register, unless this session closed it, or said the same of it, word for word, in
its first closing line of it, written after, and it was put once and never opened again; that
another session opened again one whose closing it knew; that a question of another session with
the words of an ask of this one was closed, without the reader's words, since a yes to one session
is not one for another (the hook cannot tell a question that was only repeated from another in the
same words, so it says what to do in each case); and, for a reader who chose the style, the
faults, and that they are back after `away_hours`. It also records the length of each message,
for a later measurement; the asks it keeps only for the style or a panel over the folder. The
setting `check` rules it, on by default, and
`SESSION_WORKFLOW_REPORT_FORM` wins over the setting: `observe` silences the faults, `0`
everything. Its state is in `report-form/`, beside the ledgers.

There is no channel for the desktop app's next-step box: a question shown only there is not
seen, and the style keeps it in the message. Output is UTF-8 whatever the console codepage.
Every path exits 0: a hook must not break a session.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import sys
import tempfile
import time
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from prompt_kind import is_owner_typed
except Exception:  # a partial install must not break the session: every prompt opens a turn

    def is_owner_typed(prompt: object) -> bool:
        return isinstance(prompt, str)


try:  # the payload form of the rule; a partial install falls back to the string form above
    from prompt_kind import is_owner_typed_payload
except Exception:

    def is_owner_typed_payload(payload: object) -> bool:
        return isinstance(payload, dict) and is_owner_typed(payload.get('prompt'))


try:  # the settings and the fields; see `_reports` for a partial install
    _REPORTS = Path(__file__).resolve().parent.parent / 'skills' / 'reader-reports' / 'scripts'
    if not (_REPORTS / 'panel.py').is_file():
        raise ImportError('a partial install')
    sys.path.insert(0, str(_REPORTS))
    import report_form
except Exception:
    report_form = None

GATE = 'SESSION_WORKFLOW_FINAL_BLOCK_GATE'
STATE_DIR_ENV = 'SESSION_WORKFLOW_FINAL_BLOCK_GATE_DIR'
CHECK_DIR_ENV = 'SESSION_WORKFLOW_REPORT_FORM_DIR'
MAX_ASKS = 40
MAX_EVENTS = 200
AWAY_HOURS = 24  # without the settings
TITLE_LIMIT = 200  # the same
ANSWER_LIMIT = 400  # characters of the reader's words that are told

_PT_MARK = re.compile(
    r'(voc[eê]|\bseu\b|\bsua\b|\bquer\b|prefere|\bposso\b|\bdevo\b|podemos|confirma|autoriza|'  # ascii-ok
    r'aprova|\bsigo\b|prossigo|seguimos|avan[cç]o|\bqual\b|\bquais\b|\bok\b|t[aá] bom|'
    r'concorda|libera|\btopa\b|\bo senhor\b|\ba senhora\b)',
    re.I,
)
_EN_MARK = re.compile(
    r'(\byou\b|\byour\b|should i\b|shall i\b|\bwhich\b|\bok\b|\bproceed\b|\bconfirm\b|go ahead|'
    r'want me|would you|do you|can i\b|may i\b)',
    re.I,
)
_IMPERATIVE = re.compile(
    r'(\bme avise(?! se (voc[eê] )?(quiser|houver|tiver|precisar|preferir|surgir|algo)\b)|'  # ascii-ok
    r'\bme (diga|confirme|responda|mande|passe|d[eê])\b|'  # ascii-ok
    r'\baguardo (o seu|seu|sua|voc[eê]|a sua)\b|\baguardando (o seu|seu|sua|voc[eê])|'
    r'preciso (do|de) (seu|sua|um) (ok|sim|aval|decisão|decisao|resposta)|'
    r'(diga|responda) (sim|não|nao)\b|\b(com|sem) (o )?seu (sim|ok|aval)\b|'
    r'quando voc[eê] (disser|der) (sim|ok|o sinal)|(esperando|esperam|aguardam) (por )?voc[eê]|'
    r'fica (com voc[eê]|a seu crit[eé]rio|na sua mão)|'
    r'se (voc[eê]|o senhor|a senhora) (concordar|preferir|aprovar|autorizar|disser|topar)|'
    r'let me know(?! if (you (want|would like|need|have|prefer)|you.d like|anything|something|there)\b)|'
    r'your call|please confirm|awaiting your|waiting (for|on) your|'
    r'need your (ok|decision|answer|approval|go-ahead)|tell me (which|whether|if)|pick one|'
    r'choose (one|between)|say (yes|no|go)\b)',
    re.I,
)
_LIST_MARKER = re.compile(
    r'^\W*((decis(ão|ao|ões|oes)|pend[eê]ncias?|perguntas?|aprova(ç|c)(ão|ao|ões|oes)|'  # ascii-ok
    r'escolhas?)\b[^.\n]{0,60}(\bsuas?\b|pendentes?|em aberto|abertas?|para voc[eê]|esperando|'
    r'aguardando|que destravam)[^.\n]{0,50}:?\W*$'
    r'|(seguem|ficam|estão|estao|continuam?) (esperando|aguardando|pendentes?|abertos?|em aberto|'
    r'com voc[eê])[^.\n]{0,40}:?\W*$'
    r'|(decisions?|pending decisions?|open questions?|approvals? needed|your call|questions? for you|'
    r'decisions? for you)\b[^.\n]{0,60}:?\W*$)',
    re.I,
)
_SENTENCE = re.compile(r'(?<=[.!?])\s+|\n+')
_NONE = re.compile(
    r'(?:\w+\s|[^:\u2013\u2014-]*[:\u2013\u2014-])\W*(none|nothing|nenhuma?|nada)\b', re.I
)
# How a second field says that no decision waits. `none` and `nenhuma` say it by themselves.
# `no` and `nothing` (or `nada`) need more than the word: Portuguese `No` means "in the", as in
# `No convoy o CI passou`, and `Nothing changed since Friday` is news before a question. So they
# count alone, before punctuation or the end of the line, or before a word that keeps them about
# decisions. And a first sentence that asks says no such thing: `Nothing blocks it: may I
# publish?`. It ends at a period before a space or the end, so not inside `v0.35.0`.
_ALONE = r'[ \t]*(?:[.,;:!(\u2013\u2014]|-[ \t]|$)'
_ABOUT_DECIDING = (
    r'[ \t]+(?:here|new|now|open|pending|from|for|to decide|'
    r'aqui|novo|agora|desta|deste|nesta|neste|por|para|a decidir)\b'
)
_OF_DECISIONS = (
    r'(?:[ \t]+(?:new|open|pending|other|further|more))*'
    r'[ \t]+(?:decision|question|ask|approval)s?\b'
)
_ASKING_SENTENCE = r'(?:[^.?\n]|\.(?!\s|$))*\?'
_NO_DECISION = re.compile(
    rf'(?:(?:none|nenhuma)\b'
    rf'|(?:nothing|nada)\b(?={_ALONE}|{_ABOUT_DECIDING})'
    rf'|no\b(?={_ALONE}|{_OF_DECISIONS}))'
    rf'(?!{_ASKING_SENTENCE})',
    re.I | re.M,
)
# The parts of that first sentence, and one that says again that there is none.
_PART = re.compile(r'[,;:(\u2013\u2014]|\s-\s|\b(?:and|but|e|mas)\b', re.I)
_NOTHING = re.compile(r'\s*(?:none|nothing|no|nenhuma?|nada)\b', re.I)
# The marks a line starts with: `#`, a list marker, an item number. Bold is taken out first.
_LEAD = re.compile(r'^\s*(?:(?:#+|[-*+\u2022]|\(?\d{1,2}[.)])\s+)*')
# A sentence that names numbered decisions, one or several, as `Decisions 1, 2 and 3`.
_NUMBER = r'(?:\d{1,2}|[A-HJ-Z])\b'
_NAMED = re.compile(
    r'\b(?i:Decis(?:ions?|[a\u00e3]o|[o\u00f5]es)) '  # ascii-ok
    rf'({_NUMBER}(?:(?:\s*,\s*(?:(?i:and|e)\s+)?|\s+(?i:and|e|or|ou)\s+|\s*[-\u2013/]\s*(?=\d))'
    rf'(?:(?i:Decis\w+) )?{_NUMBER})*)'
)
_AND = re.compile(r'\b(?:and|e|also|tamb[e\u00e9]m)\b', re.I)  # ascii-ok
_OR = re.compile(r'\b(?:or|ou)\b', re.I)
# Where another question starts inside a sentence: after a semicolon, or a comma and its verb.
_QUESTION_START = re.compile(
    r';|,\s*(?=(?:do|should|shall|may|can|posso|devo|quer|voc[e\u00ea])\b)',  # ascii-ok
    re.I,
)
# Each label of the three exact lines, its kind, and what has to follow its colon.
_CLOSING = {  # the mark that closes each quotation mark
    '"': '"',
    "'": "'",
    '\u201c': '\u201d',  # ascii-ok
    '\u201e': '\u201c',  # ascii-ok
    '\u00ab': '\u00bb',  # ascii-ok
    '\u2018': '\u2019',  # ascii-ok
}
_QUOTED = rf'\s*[{"".join(_CLOSING)}]\s*[^\s{"".join(_CLOSING.values())}]'
_LABELS = {
    'Still open': ('open', ''),
    'Em aberto': ('open', ''),
    'Answered': ('answered', _QUOTED),
    'Respondida': ('answered', _QUOTED),
    'Withdrawn': ('withdrawn', r'.*\w'),
    'Retirada': ('withdrawn', r'.*\w'),
}
_LINE = re.compile(rf'({"|".join(_LABELS)})\s*\((.*?)\)\s*:(.*)$')
_TOKEN = re.compile(r'[a-zà-ü0-9]+')  # ascii-ok
# Words that ask for a decision and name no matter.
_OF_ANY = frozenset(
    _TOKEN.findall(
        'shall approve agree confirm prefer proceed ahead yes both all option options '  # ascii-ok
        'recommendation recommend recommended please say call choice '
        'aprova concorda confirma prefere seguir sim fazer dois duas ambos ambas todos todas '
        'qual quais diga favor escolha recomendo recomendado '
        'op\u00e7\u00e3o op\u00e7\u00f5es opcao opcoes'
    )
)
_STOPWORDS = frozenset(
    [
        'para',
        'voce',
        'você',  # ascii-ok
        'seus',
        'suas',
        'isso',
        'este',
        'esta',
        'essa',
        'esse',
        'aqui',
        'agora',
        'posso',
        'devo',
        'quer',
        'pode',
        'deve',
        'depois',
        'antes',
        'ainda',
        'mesmo',
        'como',
        'quando',
        'onde',
        'porque',
        'tambem',
        'também',  # ascii-ok
        'sobre',
        'entre',
        'pelo',
        'pela',
        'this',
        'that',
        'with',
        'your',
        'yours',
        'should',
        'could',
        'would',
        'want',
        'have',
        'from',
        'into',
        'there',
        'here',
        'then',
        'than',
        'about',
        'which',
        'while',
        'still',
        'just',
        'also',
        'been',
        'were',
        'will',
        'they',
        'them',
        'some',
        'what',
        'when',
        'where',
        'the',
        'and',
        'for',
        'not',
        'now',
        'you',
        'can',
        'may',
        'que',
        'com',
        'por',
        'uma',
        'dos',
        'das',
    ]
)


# ---------------------------------------------------------------- environment


def mode() -> str:
    """off | observe | on. Unset is observe: `== '0'` turns it off, `== 'on'` turns the advice on."""
    value = os.environ.get(GATE, 'observe')
    if value == '0':
        return 'off'
    if value == 'on':
        return 'on'
    return 'observe'


def _folder(override: str | None, name: str) -> Path:
    base = os.environ.get('CLAUDE_PLUGIN_DATA') or tempfile.gettempdir()
    return Path(override) if override else Path(base) / name


def _state_dir() -> Path:
    return _folder(os.environ.get(STATE_DIR_ENV), 'final-block-gate')


def _safe_session(session_id: object) -> str:
    text = str(session_id or 'unknown')
    return re.sub(r'[^A-Za-z0-9._-]', '_', text)[:80]


def ledger_path(session_id: object) -> Path:
    return _state_dir() / f'{_safe_session(session_id)}.json'


def _load_stdin_json() -> dict:
    try:
        raw = sys.stdin.buffer.read().decode('utf-8-sig', errors='replace')
        data = json.loads(raw) if raw.strip() else {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _reports(payload: dict) -> tuple[dict | None, list[dict]]:
    """The settings, and the panels that cover the session's folder or hold a question of the
    session, the closed ones too, for what they closed. No settings means a partial install:
    the gate then reads a message without its fields."""
    if report_form is None:
        return None, []
    try:
        folder = payload.get('cwd') or os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd()
        settings, _ = report_form.load_settings(folder)
        if not os.path.isdir(settings['panel']['root']):
            return settings, []
        # Imported here and not above: it costs half as much as the whole of this script.
        from panel import covering

        return settings, covering(folder, settings, since=0, session=payload.get('session_id'))
    except Exception:
        return None, []


# -------------------------------------------------------------------- ledger


def _empty_ledger(session_id: object) -> dict:
    """`owner_at`: when the owner last typed. `prompt_at`: the last prompt, whoever wrote it.
    `gap`: `away_hours` have passed since the owner typed, and the asks of that moment were owed
    again. `left`: what is no longer on the list, kept apart from the events, whose cap a long
    session passes."""
    return {
        'session_id': str(session_id or ''),
        'turn': 0,
        'owner_at': None,
        'prompt_at': 0,
        'gap': False,
        'asks': [],
        'left': [],
        'events': [],
    }


def _read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def load_ledger(session_id: object) -> dict:
    data = _read_json(ledger_path(session_id))
    if isinstance(data, dict) and isinstance(data.get('asks'), list):
        data.pop('box_asks', None)  # a 0.28.0 ledger; the box channel is gone
        if 'left' not in data:  # a ledger of 0.33.0 or before also listed what asks nothing
            data['asks'] = [
                a
                for a in data['asks']
                if ask_sentences(a['text'])
                and (_is_ask(a['text']) or not _plain(a['text']).endswith(':'))
            ]
        return {**_empty_ledger(session_id), **data}
    return _empty_ledger(session_id)


def _stamp(at: float | None = None) -> str:
    """The time `at`, or now, as text."""
    moment = datetime.fromtimestamp(time.time() if at is None else at, timezone.utc)
    return moment.isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def _instant(stamp: object) -> float | None:
    """The instant of a time as text. One without a zone, as 0.34.0 wrote it, is local."""
    try:
        return datetime.fromisoformat(str(stamp).replace('Z', '+00:00')).timestamp()
    except (ValueError, OverflowError, OSError):
        return None


def _write_json(path: Path, data: dict) -> bool:
    """Whole-file replace through a temp file, so a crash leaves the old file, not a half one.
    Says whether `path` now holds `data`."""
    tmp = path.with_suffix(f'.{os.getpid()}.tmp')
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, path)
        return True
    except Exception:
        with contextlib.suppress(OSError):
            tmp.unlink()
        return False


def save_ledger(session_id: object, ledger: dict) -> None:
    ledger['events'] = ledger['events'][-MAX_EVENTS:]
    _write_json(ledger_path(session_id), ledger)


def _log_left(ledger: dict, kind: str, text: str, **more: object) -> None:
    ledger['left'].append({'ts': _stamp(), 'kind': kind, 'text': text, **more})


# ---------------------------------------------------------- reading a message


class Message:
    """One closing message, taken apart. Each sentence goes to one list."""

    def __init__(self) -> None:
        self.asks: list[str] = []  # what the ask detector sees
        self.decisions: list[str] = []  # those that are numbered new decisions
        self.questions: list[str] = []  # other questions
        self.statements: list[str] = []  # sentences that ask nothing
        self.open_lines: list[str] = []  # the ask each `Still open` line names
        self.open_items: list[str] = []  # the asks of the numbered items that open so
        self.closings: list[tuple[str, str]] = []  # (kind, parenthesis)
        self.quoted: list[str] = []  # the reader's words or the reason in each closing

    def add(self, sentence: str) -> None:
        """A sentence that is no ask."""
        (self.questions if sentence.endswith('?') else self.statements).append(sentence)


def _strip_code(text: str) -> list[str]:
    """The lines of `text`, with those of code, quotations and tables emptied."""
    out, fence = [], False
    for line in text.split('\n'):
        mark = line.strip().startswith('```')
        if mark:
            fence = not fence
        out.append(
            '' if mark or fence or line.lstrip().startswith('>') or line.count('|') >= 2 else line
        )
    return out


def _plain(line: str) -> str:
    """`line` without bold and without the list marker, item number or `#` it starts with."""
    return _LEAD.sub('', line.replace('**', '')).strip()


def _exact_line(line: str) -> tuple[str, str, str] | None:
    """(kind, parenthesis, rest) when a plain `line` is one of the three exact lines.

    An `Answered` without a quotation or a `Withdrawn` without a reason is not one."""
    match = _LINE.match(line)
    if match is None:
        return None
    label, name, rest = match.groups()
    kind, proof = _LABELS[label]
    return (kind, _plain(name), rest) if re.match(proof, rest) else None


def _is_ask(sentence: str) -> bool:
    if len(sentence.split()) < 3:
        return False
    asks_reader = _PT_MARK.search(sentence) or _EN_MARK.search(sentence)
    return bool((sentence.endswith('?') and asks_reader) or _IMPERATIVE.search(sentence))


def _says_none(body: str) -> bool:
    """Whether a second field opens by saying that no decision waits, and asks nothing there:
    `None from CI, one from me: tell me which` asks, and `None waiting for your ok` does not."""
    parts = _PART.split(_SENTENCE.split(body, maxsplit=1)[0])
    asks = any(_IMPERATIVE.search(part) for part in parts if not _NOTHING.match(part))
    return bool(_NO_DECISION.match(body)) and not asks


def _unnumbered(text: str) -> str:
    """An ask without its `Decision N:`, unless the number is all that names it, as in
    `Decision 2: do you agree?`."""
    rest = report_form.unnumbered(text) if report_form else text
    return rest if _words(rest) - _OF_ANY else text


def _repeats(said: str, decisions: list) -> bool:
    """Whether a sentence of the last field only puts the message's `decisions` again, one or
    several: by number, word for word, or by asking for a yes. In a doubt it holds another ask."""
    if not decisions:
        return False
    named = {
        number for each in _NAMED.findall(said) for number in re.findall(rf'\b{_NUMBER}', each)
    }
    if not named:
        same = _among(said, [decision.title for decision in decisions])
        return same or not _words(said) - _OF_ANY
    if not named <= {decision.number for decision in decisions}:
        return False
    items = [f'{d.title} {d.said}' for d in decisions if d.number in named]
    known = _words(' '.join(items))
    rest = _NAMED.sub(' ', said).lstrip(' ,;:.-')
    return not any(_adds(part, known) for part in _QUESTION_START.split(rest))


def _adds(part: str, known: set[str]) -> bool:
    """Whether a question on a decision asks for more: a word that is not `known` follows an
    "and", or two stand elsewhere and no "or" makes them the choice."""
    first, *others = (
        [word for word in _words(piece) - _OF_ANY if not any(_one_word(word, k) for k in known)]
        for piece in _AND.split(part)
    )
    return any(others) or (len(first) > 1 and not _OR.search(part))


def read_message(text: str, settings: dict | None = None) -> Message:
    """Sort the lines and sentences of `text`, leaving out code, quoted lines and tables.

    With the `settings` of a reader who chose the style, asks lose their `Decision N:`; and in a
    message that has its form the numbered new decisions are asks, what explains one is not read
    for others, and the open items are kept with their asks.

    Waits on subagents, CI or documents ("aguardo o PR13") are not asks: only a wait
    addressed to the reader ("aguardo o seu sim") counts. A pending-list marker is an ask
    only when it stands for one: not above its items, not when it says none, and not as the
    one word "Decisions".
    """
    message = Message()
    text, decisions, items = text or '', [], []
    chosen = settings and settings['style_selected']
    form = chosen and report_form.has_form(text, settings)
    if form:
        decisions = report_form.new_decisions(text, settings)
        still_open = report_form.open_decisions(text, settings)
        message.open_items = [item.title for item in still_open]
        items = [*decisions, *still_open]
        text = '\n'.join(text.splitlines())  # the lines that a decision counts
    lines = _strip_code(text)
    message.asks = list(dict.fromkeys(decision.title for decision in decisions))
    message.decisions = list(message.asks)
    for decision in decisions:
        for sentence in filter(None, map(_plain, _SENTENCE.split(decision.said))):
            message.add(sentence)
        for at in decision.lines:
            lines[at] = ''
        lines[decision.lines[0]] = '1. '  # the heading above it still has an item
    for item in items[len(decisions) :]:  # one in other words is read as its exact line
        if not any(_exact_line(_plain(lines[at])) for at in item.lines):
            lines[item.lines[0]] = f'1. Still open (): {item.title}'
    lines = [line for line in lines if line.strip()]
    # With an item, or with the word that there is none, the rest of the second field asks nothing.
    settled = items or (
        form
        and any(
            name == settings['fields'][1] and _says_none(_plain(body))
            for name, body in report_form.read_fields(text, settings)
        )
    )
    label = None
    for number, raw in enumerate(lines, 1):
        line = _plain(raw)
        exact = _exact_line(line)
        if exact:
            kind, name, line = exact
            if kind == 'open':
                message.open_lines.append(line.split('?', 1)[0])
                continue
            message.closings.append((kind, name))
            if kind == 'withdrawn':
                message.quoted.append(line)
                continue
            # What follows the quotation is read like any text; an apostrophe does not close it.
            mark, line = line.strip()[0], line.strip()[1:]
            words, *rest = re.split(_CLOSING[mark] + r'(?!\w)', line, maxsplit=1)
            message.quoted.append(words)
            line = ''.join(rest)
        sentences = [_plain(part) for part in _SENTENCE.split(line)]
        opened = report_form.read_fields(raw, settings) if form else []
        if opened:
            label, body = opened[0]
            if body:  # an ask is named without the label before it
                sentences = [_plain(part) for part in _SENTENCE.split(body)]
        if label and label == settings['fields'][-1]:
            others = []
            for said, after in zip(sentences, [*sentences[1:], ''], strict=True):
                # `Can I delete it? (Decision 1)` names its decision after the mark.
                whole = f'{said} {after}' if after.startswith('(') else said
                if not _repeats(said, items) and not _repeats(whole, items):
                    others.append(said)
            if others != sentences:
                sentences, line = others, ' '.join(others)
        asks = [s for s in sentences if _is_ask(s)]
        below = ''.join(lines[number : number + 1]).replace('**', '')
        item = _plain(below)
        has_items = _LEAD.match(below)[0].replace('#', '').strip() or (
            line.endswith(':') and (_exact_line(item) or any(map(_is_ask, _SENTENCE.split(item))))
        )
        marker = len(line) < 140 and _LIST_MARKER.search(line) and not _NONE.match(line)
        if marker and len(re.findall(r'\w+', line)) > 1 and not asks and not has_items:
            asks = [line]
        a_number = re.search(r'\d', _LEAD.match(raw.replace('**', ''))[0])
        if settled and label == settings['fields'][1] and not a_number:
            asks = []
        for ask in map(_unnumbered, asks) if chosen else asks:
            if not (_among(ask, message.asks) if chosen else ask in message.asks):
                message.asks.append(ask)
        for sentence in sentences:
            if sentence and sentence not in asks:
                message.add(sentence)
    return message


def ask_sentences(text: str) -> list[str]:
    """Sentences of `text` that ask the operator for a decision, approval, answer or action."""
    return read_message(text).asks


# ------------------------------------------------------------ comparing words


def _has_digit(word: str) -> bool:
    return any(c.isdigit() for c in word)


def _words(text: str, least: int = 3) -> set[str]:
    """The words that name an ask: what holds a digit, and content words of `least` letters."""
    found = _TOKEN.findall((text or '').lower())
    return {w for w in found if _has_digit(w) or (len(w) >= least and w not in _STOPWORDS)}


def _one_word(a: str, b: str) -> bool:
    """Whether `a` and `b` are forms of one word: "merged" and "merging", not "backup" and
    "backlog"."""
    shared = len(os.path.commonprefix([a, b]))
    return a == b or (not _has_digit(a + b) and shared >= max(4, min(len(a), len(b)) - 1))


def _stems(text: str) -> set[str]:
    """`_words` cut to four letters, so "merging" meets "merge"; what holds a digit stays
    whole. A text without such words is named by all it has."""
    words = _words(text) or _TOKEN.findall((text or '').lower())
    return {w if _has_digit(w) else w[:4] for w in words}


def _as_read(text: str) -> str:
    return report_form.as_read(text) if report_form else text


def _bare(text: str) -> str:
    return ' '.join(text.lower().split()).strip(' .,:;!?"\'')


def _same(a: str, b: str) -> bool:
    """Whether two texts put one question, word for word. One that only its number names, such as
    `Decision 2: do you agree?`, is not that of another number."""
    if report_form is None:
        return _bare(a) == _bare(b)
    if not report_form.same_question(a, b):
        return False
    return _NAMED.findall(_unnumbered(a).lower()) == _NAMED.findall(_unnumbered(b).lower())


def _among(text: str, texts: Iterable[str]) -> bool:
    return any(_same(text, each) for each in texts)


def _distinct(texts: list[str]) -> list[str]:
    """`texts` without those that put again the question of one before."""
    kept: list[str] = []
    for text in texts:
        if not _among(text, kept):
            kept.append(text)
    return kept


def _same_ask(a: str, b: str) -> bool:
    """One holds every word of the other, and that is three words or more."""
    few, many = sorted((_words(a), _words(b)), key=len)
    return len(few) >= 3 and few <= many


def _names(ask: str, item: str) -> bool:
    """Whether an open `item` is this `ask` in fewer words, or in other forms of them. In a doubt
    it is not: one word that the ask lacks, such as `US` or `not`, may make it another."""
    known = _TOKEN.findall(ask.lower())
    said = _words(item) | set(re.findall(r'\b(?:not|antes|depois)\b', item.lower()))
    said |= set(map(str.lower, re.findall(r'\b[A-Z]{2}\b', item)))
    return bool(said) and all(any(_one_word(word, k) for k in known) for word in said)


def restated(ask: str, text: str) -> bool:
    """True when `text` carries the ask's words again: two of its content words (one
    when it has only one), or half of them by Jaccard. A lexical floor, not a judgment. Only
    here a word needs four letters: plain prose meets shorter ones by chance."""
    ask_words, text_words = _words(ask, 4), _words(text, 4)
    if not ask_words:
        return ask.strip().lower() in (text or '').lower()
    shared = len(ask_words & text_words)
    if shared >= min(2, len(ask_words)):
        return True
    return shared / len(ask_words | text_words) >= 0.5


def _put_by(text: str, asks: list[dict]) -> list[dict]:
    """The asks that `text` puts word for word. None when it fits two that are not one, as a
    question without a link does with two addresses."""
    found = [ask for ask in asks if _same(ask['text'], text)]
    return found if all(_same(found[0]['text'], ask['text']) for ask in found) else []


def _named_by(asks: list[dict], name: str, others: list[dict]) -> dict | None:
    """The ask a closing line names: the one that is `name` word for word, else the one with
    exactly its words, else the only one that holds them all. A line that names one of `others`
    so, or the number of an item in a list, names no ask."""
    stems = _stems(name)
    if not re.search(r'\w{3}', name):
        return None
    known = [*asks, *(each for each in others if not _put_by(each['text'], asks))]
    if _among(name, [each['text'] for each in known]):
        return next(iter(_put_by(name, asks)), None)
    fits = [each for each in known if stems <= _stems(each['text'])]
    best = [each for each in fits if stems == _stems(each['text'])] or fits
    return best[0] if len(best) == 1 and best[0] in asks else None


def _line_ask(asks: list[dict], line: str) -> dict | None:
    """The one ask a `Still open` line carries: the one it is word for word, then the one with
    the most words in common, then one still owed, then the oldest."""
    stems = _stems(line)
    ranks = [
        (_same(a['text'], line), len(stems & _stems(a['text'])), not a['restated']) for a in asks
    ]
    best = max(ranks, default=(False, 0, False))
    return asks[ranks.index(best)] if best[1] else None


# ---------------------------------------------------- the message and the list


def _open_gap(ledger: dict, hours: float) -> None:
    """More than `hours` after the owner's last prompt, once: every ask is owed again."""
    owner_at = ledger['owner_at']
    if ledger['gap'] or owner_at is None or time.time() - owner_at <= hours * 3600:
        return
    ledger['gap'] = True
    for ask in ledger['asks']:
        ask.update(advised=False, restated=False)


def _questions(panels: list[dict]) -> list[dict]:
    """The questions of `panels`. `closed` is the instant of the closing, None while open. One
    that `moved` to a register is not closed: that file says if it is open."""
    found = []
    for panel in panels:
        for entry in panel['questions']:
            state, said = entry['state'], entry['answer'] or entry['reason']
            if entry['moved'] is not None:
                state, said = 'moved', entry['moved']
            question = {
                'text': entry['question']['name'],
                'number': f'{panel["name"]} {entry["n"]}',
                'history': entry['history'],
                'session': entry['session'],
                'closed_session': entry['closed_session'],
                'by': entry['by'],
                'title': panel['title'],
                'state': state,
                'said': said,
                'closed': None if state == 'open' else _instant(entry['closed_at']) or 0,
                'page': panel['link'] or _page(panel),
            }
            found.append(question)
    return found


def _own(questions: list[dict], session_id: object) -> list[dict]:
    """The questions that a panel recorded from this session, whose answers are for it."""
    return [question for question in questions if question['session'] == session_id]


def _on_panel(ask: dict, questions: list[dict]) -> list[dict]:
    """The questions with the words of `ask`, more than one when it was recorded again. A
    closing before the ask was put is not of this ask."""
    put = _instant(ask.get('ts'))
    return [
        question
        for question in questions
        if _same(question['text'], ask['text'])
        and (question['closed'] is None or (put is not None and put < question['closed']))
    ]


def _follow_panels(ledger: dict, questions: list[dict]) -> None:
    """Let the session's own `questions` say which asks are open: take off those the panel
    closed, put back those it opened again, and mark as `held` those it holds open."""
    still_open = {question['number'] for question in questions if question['closed'] is None}
    for gone in [entry for entry in ledger['left'] if entry.get('panel') in still_open]:
        ledger['left'].remove(gone)
        if not _among(gone['text'], [ask['text'] for ask in ledger['asks']]):
            ask = {'text': gone['text'], 'ts': gone['asked'], 'kept': True}
            ledger['asks'].append({**ask, 'advised': False, 'restated': False})
    known = ledger['asks'] + ledger['left']
    questions = [each for each in questions if _put_by(each['text'], known)]
    for ask in list(ledger['asks']):
        ask.pop('held', None)
        found = _on_panel(ask, questions)
        held = next((question for question in found if question['closed'] is None), None)
        if held:
            ask['held'] = held['number']
            continue
        last = max(found, key=lambda question: question['closed'], default=None)
        if last is None or last['state'] == 'moved':
            continue
        ledger['asks'].remove(ask)
        kind = f'{last["state"]} on the panel'
        _log_left(ledger, kind, ask['text'], panel=last['number'], asked=ask['ts'])


def _close(ledger: dict, closings: list[tuple[str, str]], own: list[dict]) -> None:
    """Take off the asks the closing lines name, each read against the list as the message
    found it. An ask that was closed before, or one of the session's `own` questions on a panel,
    still takes its line, which would otherwise fall on the ask most like it."""
    closed = [gone for gone in ledger['left'] if gone['kind'].startswith(('answered', 'withdrawn'))]
    asks = list(ledger['asks'])
    for kind, name in closings:
        ask = _named_by(asks, name, [*closed, *own])
        if ask in ledger['asks']:
            if ask.get('held'):
                event = {'ts': _stamp(), 'kind': 'held by the panel', 'line': kind}
                ledger['events'].append({**event, 'asks': [ask['text']], 'panel': ask['held']})
                continue
            ledger['asks'].remove(ask)
            _log_left(ledger, kind, ask['text'])


def _join(ledger: dict, message: Message, own: list[dict]) -> list[str]:
    """Mark the listed asks that the message puts again, under the longer text of the two, and
    return its other questions. An ask takes one sentence, the one with its text first, so two
    asks of one message stay two. A numbered decision, a question that a panel holds and an ask
    that a `Still open` line names are met only word for word."""
    held = [question['text'] for question in own if question['closed'] is None]
    exact = [*message.decisions, *held]

    def alike(ask: str, sentence: str) -> bool:
        named = any(_names(ask, each) for each in message.open_lines + message.open_items)
        return _same_ask(ask, sentence) and not (
            named or _among(ask, exact) or _among(sentence, exact)
        )

    # One question written in two ways is one; an ask comes before a question with its words.
    free, sentences = list(ledger['asks']), _distinct(message.asks + message.questions)
    for same in (_same, alike):
        others = []
        for sentence in sentences:
            ask = next((a for a in free if same(a['text'], sentence)), None)
            if ask is None:
                others.append(sentence)
                continue
            free.remove(ask)
            ask['restated'] = True
            if not _same(ask['text'], sentence):
                longer = max(ask['text'], sentence, key=lambda text: len(_words(text)))
                shorter = sentence if longer == ask['text'] else ask['text']
                _log_left(ledger, 'joined', shorter)
                ask['text'] = longer
        sentences = others
    return sentences


def _carry(ledger: dict, message: Message, own: list[dict], again: list[str]) -> list[str]:
    """Mark the listed asks that the message carries, and return its new asks. `own` are the
    questions of this session on the panels, and `again` those of `_put_again`."""
    others = _join(ledger, message, own)
    text = '\n'.join(message.statements)
    for ask in ledger['asks']:
        same_round = not (ask.get('kept') or ledger['gap'])
        if same_round and restated(ask['text'], text):
            ask['restated'] = True
    for line in message.open_lines:
        ask = _line_ask(ledger['asks'], line)
        if ask is not None:
            ask['restated'] = True
    new = [sentence for sentence in others if sentence in message.asks]
    # An open item is of a question closed since with all its words: one less may be another.
    closed = [*again, *_closed_since(own, ledger['prompt_at'])]
    items = [
        next((text for text in closed if _names(text, item) and _names(item, text)), item)
        for item in message.open_items
    ]
    items = [item for item in items if not _among(item, new)]
    listed = [ask['text'] for ask in ledger['asks']]
    new += _unlisted(items, listed)
    return new + [text for text in again if not _among(text, new + listed)]


def _closed_since(own: list[dict], prompt_at: float, by_it: bool = False) -> list[str]:
    """The questions of this session that a panel closed since its last prompt, by another session
    or, with `by_it`, by this one."""
    return [
        each['text']
        for each in own
        if (each['closed'] or 0) > prompt_at
        and (each['closed_session'] == each['session']) == by_it
    ]


def _put_again(kept: dict, message: Message, own: list[dict]) -> list[str]:
    """The questions this session closed itself since the prompt and puts in its message: each is
    a new ask, with the time of now, in what is `kept` of the session too."""
    opened = [*message.open_items, *message.open_lines]
    said = [*message.asks, *message.questions, *opened]
    again = [
        text
        for text in _closed_since(own, kept['prompt_at'], by_it=True)
        if _among(text, said) or any(_names(text, each) and _names(each, text) for each in opened)
    ]
    for ask in kept['asks']:
        if _among(ask['text'], again):
            ask['ts'] = _stamp()
    return again


def _unlisted(items: list[str], texts: list[str]) -> list[str]:
    """The open `items` that name none of `texts`. A text is named by one item, the one with
    its words first."""
    free, items = list(texts), _distinct(items)
    for same in (_same, _names):
        others = []
        for item in items:
            text = next((text for text in free if same(text, item)), None)
            if text is None:
                others.append(item)
            else:
                free.remove(text)
        items = others
    return items


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: max(limit - 3, 0)].rstrip() + '...'


def advice(asks: list[dict], limit: int = TITLE_LIMIT) -> str:
    """What the model is told: each ask left out, and what would carry or close it."""
    held = [ask for ask in asks if ask.get('held')]
    parts = [
        'You asked the operator for these, and your last message does not carry them:',
        *(f'- {_cut(ask["text"], limit)}' for ask in asks),
        'End the closing message with one line for each that is still open: '
        '`Still open (since <date>): <the ask>? <your recommendation>`.',
    ]
    if len(held) < len(asks):
        parts.append(
            'To close one, write, in the words of the ask and not by its number, '
            '`Answered (<the ask>): "<the operator\'s words>"` or `Withdrawn (<the ask>): <reason>`.'
        )
    parts += [
        f'The panel holds "{_cut(ask["text"], limit)}": only `panel.py answer {ask["held"]}` or '
        f'`panel.py withdraw {ask["held"]}` closes it.'
        for ask in held
    ]
    return '\n'.join(parts)


# ---------------------------------------------------------------- the field check


def _check_path(session_id: object) -> Path:
    folder = _folder(os.environ.get(CHECK_DIR_ENV), 'report-form')
    return folder / f'{_safe_session(session_id)}.json'


def _load_check(session_id: object) -> dict:
    """`asks`: what this session has asked and no line of its own closed, each at its first
    time. `told`: the closings it heard of or said itself, and the times one was undone. `lines`:
    the questions that its closing lines named. `shown`: the panels its messages have given to the
    reader."""
    data = _read_json(_check_path(session_id))
    empty = {
        'owner_at': None,
        'prompt_at': 0,
        'faults': [],
        'asks': [],
        'told': [],
        'lines': [],
        'shown': [],
        'messages': [],
    }
    return {**empty, **data} if isinstance(data, dict) else empty


def _page(panel: dict) -> str:
    return os.path.join(panel['dir'], 'index.html')


def _shows(text: str, panel: dict) -> bool:
    """Whether `text` gives the panel's link or the path of its page: from `~` too, as a `file:`
    address or with its spaces as `%20`, and on Windows with either slash and as Git Bash
    writes it, `/c/...`."""
    if panel['link'] and panel['link'] in text:
        return True
    texts = [os.path.normcase(text)]
    if '%' in text:
        from urllib.parse import unquote  # here, since few messages need it

        texts.append(os.path.normcase(unquote(text)))
    page, home = (os.path.normcase(p) for p in (_page(panel), os.path.expanduser('~')))
    forms = [page]
    if page.startswith(os.path.join(home, '')):
        forms.append(f'~{page[len(home) :]}')
    drive, rest = os.path.splitdrive(page)
    if drive[1:] == ':':
        forms.append(f'{os.sep}{drive[0]}{rest}')
    return any(form in each for form in forms for each in texts)


def _read_closings(state: dict, own: list[dict], message: Message) -> None:
    """Forget the asks that the message's closing lines name, and count as told each closing of
    the panel that a line says whole: the question word for word, closed in the same way, with
    the same words. Beside the question still open, when it was put again, or when an earlier
    message had a line for it, it may be an old line, and says nothing."""
    still_open = [*message.asks, *message.open_items, *message.open_lines]
    before = list(state['lines'])
    for (kind, name), words in zip(message.closings, message.quoted, strict=True):
        named = _named_by(state['asks'], name, own)
        state['asks'] = [ask for ask in state['asks'] if ask is not named]
        state['lines'] = _distinct([*state['lines'], named['text'] if named else name])
        same = [question for question in own if _same(question['text'], name)]
        if len(same) != 1 or same[0]['history'] or _among(name, [*still_open, *before]):
            continue
        if same[0]['closed'] is None:  # open on the panel: no answer to count as told
            continue
        said, closed = _bare(_as_read(same[0]['said'])), _mark(same[0])
        if (same[0]['state'], said) == (kind, _bare(_as_read(words))):
            state['told'] = [*(mark for mark in state['told'] if mark != closed), closed]


def _check_message(payload: dict, settings: dict, panels: list[dict], message: Message) -> None:
    """Store what this message got wrong, in place of what the one before did."""
    text = payload.get('last_assistant_message')
    if not isinstance(text, str) or not text.strip():
        return
    state = _load_check(payload['session_id'])
    fields = report_form.read_fields(text, settings)
    decisions = sum(len(body) for label, body in fields if label == settings['fields'][1])
    form = report_form.has_form(text, settings)
    faults = [list(fault) for fault in report_form.faults(text, settings)]
    own = _own(_questions(panels), payload['session_id'])
    again = _put_again(state, message, own)
    _read_closings(state, own, message)
    panels = [panel for panel in panels if not panel['closed']]
    shown = [panel['name'] for panel in panels if _shows(text, panel)]
    owed = [panel for panel in panels if panel['name'] in state['shown']]
    if form and owed and not shown:
        faults.append(['panel', owed[0]['link'] or _page(owed[0])])
    if settings['style_selected'] or not all(panel.get('elsewhere') for panel in panels):
        put = _closed_since(own, state['prompt_at']) + [ask['text'] for ask in state['asks']]
        new = [ask for ask in _distinct(message.asks + again) if not _among(ask, put)]
        state['asks'] += [{'text': ask, 'ts': _stamp()} for ask in new]
    record = {'ts': _stamp(), 'chars': len(text), 'without_decisions': len(text) - decisions}
    state['messages'].append({**record, 'form': form, 'faults': faults})
    state.update(
        faults=faults,
        shown=sorted({*state['shown'], *shown}),
        asks=state['asks'][-MAX_EVENTS:],
        lines=state['lines'][-MAX_EVENTS:],
        messages=state['messages'][-MAX_EVENTS:],
    )
    _write_json(_check_path(payload['session_id']), state)


_FAULTS = {
    'missing': '{} is missing',
    'repeated': '{} appears more than once',
    'order': '{} is out of order',
    'panel': 'the page of the panel, {}, is missing',
}


def _fault_text(faults: list, settings: dict) -> str:
    said = '; '.join(_FAULTS[kind].format(label) for kind, label in faults)
    wrong = f'was not whole: {said}'
    if ['missing', 'form'] in faults and 'form' not in settings['fields']:
        wrong = 'was long and had none of the form'
    *always, last = settings['fields']
    return (
        f'Your last closing message {wrong}. The reader already has it: do not send it again. '
        f'Write the next one in the full form: {", ".join(always)}, in this order, and {last} '
        'when a decision is open, the labels as they are in any language, unless the reader '
        'asked for another form.'
    )


def _closing_text(question: dict, limit: int) -> str:
    """One line for one closing, whatever lines the question and the words were given in."""
    text, said = (' '.join(question[key].split()) for key in ('text', 'said'))
    asked = f'"{_cut(text, limit)}" ({question["number"]})'
    if question['state'] == 'moved':
        return f'The question {asked} now lives in {said}: follow it there.'
    if len(said) > ANSWER_LIMIT:
        said = f'{_cut(said, ANSWER_LIMIT)} (the rest is in {question["page"]})'
    if question['state'] == 'answered':
        return (
            f'The panel closed {asked}, with the reader\'s words: "{said}". Do not ask it again, '
            'and act on them if this has not been done yet.'
        )
    return f'The panel withdrew {asked}. Do not ask it again. The reason: {said}'


def _others_text(question: dict, limit: int) -> str:
    """One line for the closing of a question of another session, with the words of an ask of
    this one. The reader's words are left out: they are for the session that asked."""
    text, by, title = (
        _cut(' '.join(question[key].split()), limit) for key in ('text', 'by', 'title')
    )
    return (
        f'The question "{text}", put by {by} on the panel "{title}" ({question["number"]}), was '
        f'{question["state"]}. You put the same words. If your message only repeated that '
        'question, leave its line out from now on; if you asked about some other thing in the '
        'same words, your question is still open, and only the reader closes it.'
    )


def _again_text(question: dict, limit: int) -> str:
    """One line for a question of this session whose closing it knew, and that is open again."""
    undone = question['history'][-1]
    text, by, reason = (
        ' '.join(str(each).split())
        for each in (question['text'], undone.get('reopened_by'), undone['reopen_reason'])
    )
    return (
        f'The question "{_cut(text, limit)}" ({question["number"]}) was opened again by '
        f'{_cut(by, limit)}. Do not act on what closed it before: it waits for the reader again. '
        f'The reason: {_cut(reason, ANSWER_LIMIT)}'
    )


def _undone(question: dict, told: list[str], session_id: object) -> bool:
    """Whether this session heard of a closing of the open `question`, or made it, and does not
    know that it was undone."""
    heard = False
    for each in question['history']:
        closed, opened = _instant(each['closed_at']) or 0, _instant(each['reopened_at']) or 0
        by_it = each.get('closed_session') == session_id
        heard = heard or by_it or f'{question["number"]} {closed}' in told
        if each.get('reopened_session') == session_id or f'{question["number"]} {opened}' in told:
            heard = False
    return heard


def _news(state: dict, questions: list[dict], session_id: object) -> list[tuple[dict, Callable]]:
    """The closings this session has not heard of and did not make, and those of its own that were
    undone, each with the line that says it. Of another's question it hears while its own ask, with
    the same words, is open."""
    own = _own(questions, session_id)
    news = []
    for question in questions:
        mine = question in own
        if question['closed'] is None:
            if mine and _undone(question, state['told'], session_id):
                news.append((question, _again_text))
        elif question['closed_session'] == session_id or _mark(question) in state['told']:
            continue
        elif mine or (
            question['state'] != 'moved'
            and any(
                _on_panel(ask, [question])
                and not any(each['closed'] for each in _on_panel(ask, own))
                for ask in state['asks']
            )
        ):
            news.append((question, _closing_text if mine else _others_text))
    return news


def _mark(question: dict) -> str:
    """The last closing of a question, or the last time it was opened again."""
    at = question['closed']
    if at is None:
        at = _instant(question['history'][-1]['reopened_at']) or 0
    return f'{question["number"]} {at}'


def _tell_at_prompt(payload: dict, settings: dict, panels: list[dict]) -> None:
    """Say once what this session has to hear. It is forgotten first: a state that cannot be
    replaced would have the same said at every prompt."""
    state = _load_check(payload['session_id'])
    parts = []
    if state['faults'] and settings['style_selected'] and settings['check'] == 'on':
        parts.append(_fault_text(state['faults'], settings))
    news = _news(state, _questions(panels), payload['session_id'])
    limit = settings['limits']['open_decision']
    parts += [say(each, limit) for each, say in news]
    now = time.time()
    typed = is_owner_typed_payload(payload)
    if typed and state['owner_at'] is not None and settings['style_selected']:
        away = (now - state['owner_at']) / 3600
        if away > settings['away_hours']:
            parts.append(
                f'The reader is back after {away:.0f} hours: answer first what they just wrote '
                'and then give the program state, or only answer when no work is under way and '
                'no decision is open.'
            )
    told = [*state['told'], *(_mark(each) for each, _ in news)]
    state.update(faults=[], told=told, prompt_at=now)
    if typed:
        state['owner_at'] = now
    if _write_json(_check_path(payload['session_id']), state) and parts:
        given = {'hookEventName': 'UserPromptSubmit', 'additionalContext': '\n'.join(parts)}
        emit_json({'hookSpecificOutput': given})


def _run_check(arm, payload: dict, settings: dict | None, *more: object) -> None:
    """One arm of the field check. An error in it leaves the pending-asks gate as it is."""
    if settings is None or settings['check'] == 'off' or not payload.get('session_id'):
        return
    with contextlib.suppress(Exception):
        arm(payload, settings, *more)


# ------------------------------------------------------------------ handlers


def handle_prompt_submit(payload: dict) -> int:
    """An owner-typed prompt starts a new round: the list stays, and each ask is owed again.

    A synthetic prompt (a task notification, a subagent hand-back, a peer message), or
    one an adapter marks as its own, wakes the session inside the same turn and leaves
    the list as it is. The field check speaks here, whoever wrote the prompt."""
    settings, panels = _reports(payload)
    _run_check(_tell_at_prompt, payload, settings, panels)
    if mode() == 'off':
        return 0
    session_id = payload.get('session_id')
    if not session_id:
        return 0
    ledger = load_ledger(session_id)
    ledger['prompt_at'] = time.time()
    if is_owner_typed_payload(payload):
        _follow_panels(ledger, _own(_questions(panels), session_id))
        for ask in ledger['asks']:
            ask.update(advised=False, restated=False, kept=True)
        ledger.update(turn=int(ledger['turn']) + 1, owner_at=ledger['prompt_at'], gap=False)
    save_ledger(session_id, ledger)
    return 0


def emit_json(output: dict) -> None:
    """Write `output` to stdout as UTF-8 JSON, whatever the console codepage."""
    stream = sys.stdout
    reconfigure = getattr(stream, 'reconfigure', None)
    if reconfigure is not None:
        reconfigure(encoding='utf-8')
    stream.write(json.dumps(output, ensure_ascii=False) + '\n')
    stream.flush()


def handle_stop(payload: dict, emit=None) -> dict | None:
    """Read the message against the list; advise, once a round, on the asks it left out.

    With `emit` (the CLI passes `emit_json`), the advice is written first and the
    asks are marked advised only when the write succeeded; a failed write leaves
    them pending for the next stop and returns None. Without it, the caller
    receives the advice and the asks count as advised. The field check says nothing here."""
    settings, panels = _reports(payload)
    text = payload.get('last_assistant_message')
    text = text if isinstance(text, str) else ''
    message = read_message(text, settings)
    _run_check(_check_message, payload, settings, panels, message)
    current_mode = mode()
    if current_mode == 'off':
        return None
    session_id = payload.get('session_id')
    if not session_id:
        return None
    ledger, own = load_ledger(session_id), _own(_questions(panels), session_id)
    _open_gap(ledger, settings['away_hours'] if settings else AWAY_HOURS)
    again = _put_again(ledger, message, own)
    _follow_panels(ledger, own)
    _close(ledger, message.closings, own)
    new = _carry(ledger, message, own, again)
    missing = [a for a in ledger['asks'] if not a['advised'] and not a['restated']]
    tasks = payload.get('background_tasks')
    busy = isinstance(tasks, list) and len(tasks) > 0
    output = None
    if text.strip() and missing and not busy:
        delivered = True
        if current_mode == 'on':
            limit = settings['limits']['open_decision'] if settings else TITLE_LIMIT
            output = {
                'hookSpecificOutput': {
                    'hookEventName': 'Stop',
                    'additionalContext': advice(missing, limit),
                }
            }
            if emit is not None:
                try:
                    emit(output)
                except Exception:
                    delivered, output = False, None
        if delivered:
            for ask in missing:
                ask['advised'] = True
            kind = 'advised' if current_mode == 'on' else 'observed'
            texts = [a['text'] for a in missing]
            ledger['events'].append({'ts': _stamp(), 'kind': kind, 'n': len(texts), 'asks': texts})
    # Put when the turn began: what another session closed since then closes these too.
    for sentence in new:
        at = None if _among(sentence, again) else ledger['prompt_at']
        put = {'ts': _stamp(at), 'advised': False, 'restated': False}
        ledger['asks'].append({'text': sentence, **put})
    _follow_panels(ledger, own)
    while len(ledger['asks']) > MAX_ASKS:
        _log_left(ledger, 'cut by the cap', ledger['asks'].pop(0)['text'])
    save_ledger(session_id, ledger)
    return output


def health() -> str:
    """Per ledger: turns, asks open, advised and observed, then each ask that left the list, with
    its reason."""
    lines = []
    for path in sorted(_state_dir().glob('*.json')):
        data = _read_json(path)
        if not isinstance(data, dict):
            continue
        events = data.get('events', [])
        advised = sum(int(e.get('n', 0)) for e in events if e.get('kind') == 'advised')
        observed = sum(int(e.get('n', 0)) for e in events if e.get('kind') == 'observed')
        lines.append(
            f'{path.stem}: turn {data.get("turn", 0)}, asks {len(data.get("asks", []))}, '
            f'advised {advised}, observed {observed}'
        )
        lines += [f'  {e["kind"]}: {e["text"]}' for e in data.get('left', [])]
    return '\n'.join(lines) if lines else f'no ledgers under {_state_dir()}'


def _print_health() -> None:
    """A character the console cannot encode is escaped, so the report never fails on one."""
    reconfigure = getattr(sys.stdout, 'reconfigure', None)
    if reconfigure is not None:
        reconfigure(errors='backslashreplace')
    print(health())


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        if '--health' in argv:
            _print_health()
            return 0
        payload = _load_stdin_json()
        if '--prompt-submit' in argv:
            return handle_prompt_submit(payload)
        if '--stop' in argv:
            handle_stop(payload, emit=emit_json)
            return 0
        print('usage: final_block_gate.py --prompt-submit | --stop | --health', file=sys.stderr)
        return 0
    except Exception:
        return 0


if __name__ == '__main__':
    sys.exit(main())
