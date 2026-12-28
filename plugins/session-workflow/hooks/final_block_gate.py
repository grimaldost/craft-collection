"""Two checks around a message: the open asks, and the four fields of a report.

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
  reader chose the style and the message has its form, each numbered new decision of the
  second field is one ask too, whatever its words, with the lines that explain it; and a
  sentence of the last field that only puts one of them again, by `Decision N` or its words,
  is none. Every other line is read as said above.
- How it leaves. By an `Answered` or `Withdrawn` line, when a longer text of the same ask
  takes its place, or, the oldest first, past the cap of 40. A line that fits two asks
  equally, or none, closes nothing. The quotation is not checked: that would mean storing
  the prompts.
- What a panel says. An ask that a panel of the session's folder also holds, in the same
  words, is open or closed as the panel says: closed there, it leaves the list if it was
  recorded before, and is not listed again in the same round; open there, no line takes it
  off; opened again, it returns. A panel closed since still says what it closed. A question
  withdrawn from a panel that now shows a register is not closed: it lives in that file. A
  question that fits two asks equally says nothing of either.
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
A report that leaves out the panel's page, after an earlier message gave it, is a fault too. At
the next prompt, whoever wrote it, it tells once: each ask of this session that a panel closed,
with the reader's words or the reason, or that moved to a register; and, for a reader who chose
the style, the faults, and that they are back after `away_hours`. It also records the length of
each message, for a later measurement. The setting `check` rules it, on by default, and
`SESSION_WORKFLOW_REPORT_FORM` wins over the setting: `observe` silences the faults, `0`
everything. Its state is in `report-form/`, beside the ledgers.

There is no channel for the desktop app's next-step box: a question shown only there is not
seen, and the style keeps it in the message. Output is UTF-8 whatever the console codepage.
Every path exits 0: a hook must not break a session.
"""

from __future__ import annotations

import contextlib
import functools
import json
import os
import re
import sys
import tempfile
import time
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
# The marks a line starts with: `#`, a list marker, an item number. Bold is taken out first.
_LEAD = re.compile(r'^\s*(?:(?:#+|[-*+\u2022]|\(?\d{1,2}[.)])\s+)*')
# A sentence that names a numbered decision, and what follows when the name is all it was for.
_NAMED = re.compile('Decis(?:ion|[a\u00e3]o) (\\d{1,2}|[A-Z])\\b', re.I)  # ascii-ok
_ITS_QUESTION = re.compile('\\s*(?:[-:.?(\u2013\u2014]|$)')  # ascii-ok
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


def _first_ask(session_id: object) -> float | None:
    """When this session first put an ask that it still has on record."""
    try:
        asks = [*_load_check(session_id)['asks'], *load_ledger(session_id)['asks']]
        return min(filter(None, (_instant(ask.get('ts')) for ask in asks)), default=None)
    except Exception:
        return None


def _reports(payload: dict) -> tuple[dict | None, list[dict]]:
    """The settings, and the panels that cover the session's folder: the open ones, and those
    closed since this session first asked. No settings means a partial install: the gate then
    reads a message as it did before the fields."""
    if report_form is None:
        return None, []
    try:
        folder = payload.get('cwd') or os.getcwd()
        settings, _ = report_form.load_settings(folder)
        if not os.path.isdir(settings['panel']['root']):
            return settings, []
        # Imported here and not above: it costs half as much as the whole of this script.
        from panel import covering

        return settings, covering(folder, settings, _first_ask(payload.get('session_id')))
    except Exception:
        return None, []


# -------------------------------------------------------------------- ledger


def _empty_ledger(session_id: object) -> dict:
    """`owner_at`: when the owner last typed. `gap`: `away_hours` have passed since, and the
    asks of that moment were owed again. `left`: what is no longer on the list, kept apart from
    the events, whose cap a long session passes."""
    return {
        'session_id': str(session_id or ''),
        'turn': 0,
        'owner_at': None,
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


def _stamp() -> str:
    now = datetime.now(timezone.utc)
    return now.isoformat(timespec='milliseconds').replace('+00:00', 'Z')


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
        self.questions: list[str] = []  # other questions
        self.statements: list[str] = []  # sentences that ask nothing
        self.open_lines: list[str] = []  # the ask each `Still open` line names
        self.closings: list[tuple[str, str]] = []  # (kind, parenthesis)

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


def _repeats(said: str, decisions: list) -> bool:
    """Whether a sentence of the last field only puts one of the message's `decisions` again.
    One that names a decision holds another ask when a part of it asks something in words the
    item lacks: any word, or, after `Decision N:`, no word of the item and two or more."""
    name = _NAMED.match(said)
    if name is None:
        return any(_fit(said, decision.title) for decision in decisions)
    item = [f'{d.title} {d.said}' for d in decisions if d.number == name[1].upper()]
    said = said[name.end() :]
    its_question = _ITS_QUESTION.match(said)
    known = {word[:4] for word in _words(' '.join(item))}
    for part in re.split(r'[,;:]|\b(?:and|e)\b', said):
        words = {word[:4] for word in _words(part)}
        other = len(words) > 1 and not words & known if its_question else words - known
        if other and _is_ask(part.strip(' .?!') + '?'):
            return False
    return bool(item)


def read_message(text: str, settings: dict | None = None) -> Message:
    """Sort the lines and sentences of `text`, leaving out code, quoted lines and tables.

    With the `settings` of a reader who chose the style, and in a message that has its form, the
    numbered new decisions are asks, and what explains one is not read for others.

    Waits on subagents, CI or documents ("aguardo o PR13") are not asks: only a wait
    addressed to the reader ("aguardo o seu sim") counts. A pending-list marker is an ask
    only when it stands for one: not above its items, not when it says none, and not as the
    one word "Decisions".
    """
    message = Message()
    text, decisions = text or '', []
    form = settings and settings['style_selected'] and report_form.has_form(text, settings)
    if form:
        decisions = report_form.new_decisions(text, settings)
        text = '\n'.join(text.splitlines())  # the lines that a decision counts
    lines = _strip_code(text)
    message.asks = list(dict.fromkeys(decision.title for decision in decisions))
    for decision in decisions:
        for sentence in filter(None, map(_plain, _SENTENCE.split(decision.said))):
            message.add(sentence)
        for at in decision.lines:
            lines[at] = ''
        lines[decision.lines[0]] = '1. '  # the heading above it still has an item
    lines = [line for line in lines if line.strip()]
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
                continue
            # What follows the quotation is read like any text; an apostrophe does not close it.
            mark, line = line.strip()[0], line.strip()[1:]
            line = ''.join(re.split(_CLOSING[mark] + r'(?!\w)', line, maxsplit=1)[1:])
        sentences = [_plain(part) for part in _SENTENCE.split(line)]
        opened = report_form.read_fields(raw, settings) if form else []
        if opened:
            label, body = opened[0]
            if body:  # an ask is named without the label before it
                sentences = [_plain(part) for part in _SENTENCE.split(body)]
        if label and label == settings['fields'][-1]:
            others = [s for s in sentences if not _repeats(s, decisions)]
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
        message.asks += [a for a in asks if a not in message.asks]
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


@functools.cache  # a panel's questions are each compared with every ask
def _words(text: str, least: int = 3) -> set[str]:
    """The words that name an ask: what holds a digit, and content words of `least` letters."""
    found = _TOKEN.findall((text or '').lower())
    return {w for w in found if _has_digit(w) or (len(w) >= least and w not in _STOPWORDS)}


def _stems(text: str) -> set[str]:
    """`_words` cut to four letters, so "merging" meets "merge"; what holds a digit stays
    whole. A text without such words is named by all it has."""
    words = _words(text) or _TOKEN.findall((text or '').lower())
    return {w if _has_digit(w) else w[:4] for w in words}


@functools.cache
def _key(text: str) -> str:
    return ' '.join(_plain(text).lower().split()).strip(' .,:;!?"\'')


def _same_ask(a: str, b: str) -> bool:
    """One holds every word of the other, and that is three words or more."""
    few, many = sorted((_words(a), _words(b)), key=len)
    return len(few) >= 3 and few <= many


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


def _fit(ask: str, name: str) -> int:
    """2 for the same text, 1 for the same words when they are three or more, 0 for no. A
    question that only holds the words of an ask may be a wider or a narrower one."""
    if _key(ask) == _key(name):
        return 2
    return int(len(_words(ask)) >= 3 and _words(ask) == _words(name))


def _named_by(asks: list[dict], name: str) -> dict | None:
    """The ask a closing line names: the one with exactly the words of `name`, else the only
    one that holds them all. The number of an item in a list names none."""
    stems = _stems(name)
    if not re.search(r'\w{3}', name):
        return None
    fits = [a for a in asks if stems <= _stems(a['text'])]
    best = [a for a in fits if stems == _stems(a['text'])] or fits
    return best[0] if len(best) == 1 else None


def _line_ask(asks: list[dict], line: str) -> dict | None:
    """The one ask a `Still open` line carries: the one with the most words in common, then one
    still owed, then the oldest."""
    stems = _stems(line)
    ranks = [(len(stems & _stems(a['text'])), not a['restated']) for a in asks]
    best = max(ranks, default=(0, False))
    return asks[ranks.index(best)] if best[0] else None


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
    withdrawn from a panel that shows a register is `moved`: the register says if it is open."""
    found = []
    for panel in panels:
        for entry in panel['questions']:
            state, said = entry['state'], entry['answer'] or entry['reason']
            if state == 'withdrawn' and panel['source'] is not None:
                state, said = 'moved', panel['source']
            question = {
                'text': entry['question']['name'],
                'number': f'{panel["name"]} {entry["n"]}',
                'state': state,
                'said': said,
                'closed': None if state == 'open' else _instant(entry['closed_at']) or 0,
                'page': panel['link'] or _page(panel),
            }
            found.append(question)
    return found


def _on_panel(asks: list[dict], questions: list[dict]) -> list[tuple[dict, list[dict]]]:
    """Each ask that a panel also holds, with its questions: more than one when the same
    question was recorded again. A closing before the ask was put is not of this ask. A
    question that fits two asks, or an ask that fits two questions, is left out when none of
    the two fits better: in a doubt the panel says nothing."""
    fits = []
    for ask in asks:
        put = _instant(ask.get('ts')) or float('inf')
        for question in questions:
            fit = _fit(ask['text'], question['text'])
            if fit and (question['closed'] is None or put < question['closed']):
                fits.append((fit, ask, question))
    pairs = []
    for ask in asks:
        best = max((fit for fit, each, _ in fits if each is ask), default=0)
        found = [question for fit, each, question in fits if each is ask and fit == best]
        rivals = {
            _key(each['text'])
            for fit, each, question in fits
            if fit >= best and any(question is one for one in found)
        }
        if len(rivals) == 1 and len({_key(question['text']) for question in found}) == 1:
            pairs.append((ask, found))
    return pairs


def _follow_panels(ledger: dict, panels: list[dict]) -> None:
    """Let the panels say which asks are open: take off those they closed, put back those they
    opened again, and mark as `held` those they hold open."""
    questions = _questions(panels)
    still_open = {question['number'] for question in questions if question['closed'] is None}
    for gone in [entry for entry in ledger['left'] if entry.get('panel') in still_open]:
        ledger['left'].remove(gone)
        if all(_key(ask['text']) != _key(gone['text']) for ask in ledger['asks']):
            ask = {'text': gone['text'], 'ts': gone['asked'], 'kept': True}
            ledger['asks'].append({**ask, 'advised': False, 'restated': False})
    for ask in ledger['asks']:
        ask.pop('held', None)
    # What left the list still claims its question, which would otherwise pass to the ask most
    # like it. A `joined` text stands in the longer one, which is listed.
    gone = [
        {'text': entry['text'], 'ts': entry.get('asked', entry['ts'])}
        for entry in ledger['left']
        if entry['kind'] != 'joined'
    ]
    for ask, found in _on_panel([*ledger['asks'], *gone], questions):
        if any(ask is entry for entry in gone):
            continue
        held = next((question for question in found if question['closed'] is None), None)
        if held:
            ask['held'] = held['number']
            continue
        closed = [question for question in found if question['state'] != 'moved']
        if not closed:
            continue
        last = max(closed, key=lambda question: question['closed'])
        ledger['asks'].remove(ask)
        kind = f'{last["state"]} on the panel'
        _log_left(ledger, kind, ask['text'], panel=last['number'], asked=ask['ts'])


def _close(ledger: dict, closings: list[tuple[str, str]]) -> None:
    """Take off the asks the closing lines name, each read against the list as the message
    found it. An ask the panel closed before the line came still takes its line, which would
    otherwise fall on the ask most like it."""
    found = list(ledger['asks'])
    named = [_stems(ask['text']) for ask in found]
    found += [
        gone for gone in ledger['left'] if gone.get('panel') and _stems(gone['text']) not in named
    ]
    for kind, name in closings:
        ask = _named_by(found, name)
        if ask in ledger['asks']:
            if ask.get('held'):
                event = {'ts': _stamp(), 'kind': 'held by the panel', 'line': kind}
                ledger['events'].append({**event, 'asks': [ask['text']], 'panel': ask['held']})
                continue
            ledger['asks'].remove(ask)
            _log_left(ledger, kind, ask['text'])


def _join(ledger: dict, sentences: list[str]) -> list[str]:
    """Mark the listed asks that `sentences` put again, under the longer text of the two, and
    return the other sentences. An ask takes one sentence, the one with its text first, so two
    asks of one message stay two."""
    free = list(ledger['asks'])
    for same in (lambda a, b: _key(a) == _key(b), _same_ask):
        others = []
        for sentence in sentences:
            ask = next((a for a in free if same(a['text'], sentence)), None)
            if ask is None:
                others.append(sentence)
                continue
            free.remove(ask)
            ask['restated'] = True
            if _key(ask['text']) != _key(sentence):
                longer = max(ask['text'], sentence, key=lambda text: len(_words(text)))
                shorter = sentence if longer == ask['text'] else ask['text']
                _log_left(ledger, 'joined', shorter)
                ask['text'] = longer
        sentences = others
    return sentences


def _carry(ledger: dict, message: Message) -> list[str]:
    """Mark the listed asks that the message carries, and return its new asks."""
    others = _join(ledger, message.asks + message.questions)
    text = '\n'.join(message.statements)
    for ask in ledger['asks']:
        same_round = not (ask.get('kept') or ledger['gap'])
        if same_round and restated(ask['text'], text):
            ask['restated'] = True
    for line in message.open_lines:
        ask = _line_ask(ledger['asks'], line)
        if ask is not None:
            ask['restated'] = True
    return [sentence for sentence in others if sentence in message.asks]


def _closed_this_round(ledger: dict, sentence: str) -> bool:
    """Whether `sentence` puts again an ask that the panel took off since the owner's last
    prompt: the session was told, or closed it itself."""
    return any(
        entry.get('panel')
        and (_instant(entry['ts']) or 0) >= (ledger['owner_at'] or 0)
        and _fit(sentence, entry['text'])
        for entry in ledger['left']
    )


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
    """`asks`: what this session has asked, each at its first time. `told`: the closings it
    heard of. `shown`: the panels its messages have given to the reader."""
    data = _read_json(_check_path(session_id))
    empty = {
        'owner_at': None,
        'faults': [],
        'asks': [],
        'told': [],
        'shown': [],
        'messages': [],
    }
    return {**empty, **data} if isinstance(data, dict) else empty


def _page(panel: dict) -> str:
    return os.path.join(panel['dir'], 'index.html')


def _shows(text: str, panel: dict) -> bool:
    """Whether `text` gives the panel's link or the path of its page: on Windows with either
    slash, and as Git Bash writes it, `/c/...`."""
    if panel['link'] and panel['link'] in text:
        return True
    text, page = os.path.normcase(text), os.path.normcase(_page(panel))
    drive, rest = os.path.splitdrive(page)
    return page in text or (drive[1:] == ':' and f'{os.sep}{drive[0]}{rest}' in text)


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
    panels = [panel for panel in panels if not panel['closed']]
    shown = [panel['name'] for panel in panels if _shows(text, panel)]
    owed = [panel for panel in panels if panel['name'] in state['shown']]
    if form and owed and not shown:
        faults.append(['panel', owed[0]['link'] or _page(owed[0])])
    for ask in message.asks:
        if not any(_fit(ask, put['text']) for put in state['asks']):
            state['asks'].append({'text': ask, 'ts': _stamp()})
    record = {'ts': _stamp(), 'chars': len(text), 'without_decisions': len(text) - decisions}
    state['messages'].append({**record, 'form': form, 'faults': faults})
    state.update(
        faults=faults,
        shown=sorted({*state['shown'], *shown}),
        asks=state['asks'][-MAX_EVENTS:],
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
    *always, last = settings['fields']
    return (
        f'Your last report was not whole: {said}. The reader already has that message: do not '
        f'send it again. Write the next one in the full form: {", ".join(always)}, in this '
        f'order, and {last} when a decision is open, unless the reader asked for another form.'
    )


def _closing_text(question: dict, limit: int) -> str:
    """One line for one closing, whatever lines the question and the words were given in."""
    text, said = (' '.join(question[key].split()) for key in ('text', 'said'))
    asked = f'"{_cut(text, limit)}" ({question["number"]})'
    if question['state'] == 'moved':
        return f'The question {asked} now lives in {said}, which the panel shows: follow it there.'
    if len(said) > ANSWER_LIMIT:
        said = f'{_cut(said, ANSWER_LIMIT)} (the rest is in {question["page"]})'
    if question['state'] == 'answered':
        return (
            f'The panel closed {asked}, with the reader\'s words: "{said}". Do not ask it again, '
            'and act on them if this has not been done yet.'
        )
    return f'The panel withdrew {asked}. Do not ask it again. The reason: {said}'


def _tell_at_prompt(payload: dict, settings: dict, panels: list[dict]) -> None:
    """Say once what this session has to hear. It is forgotten first: a state that cannot be
    replaced would have the same said at every prompt."""
    state = _load_check(payload['session_id'])
    parts = []
    if state['faults'] and settings['style_selected'] and settings['check'] == 'on':
        parts.append(_fault_text(state['faults'], settings))
    closed = {
        f'{question["number"]} {question["closed"]}': question
        for _, found in _on_panel(state['asks'], _questions(panels))
        for question in found
        if question['closed'] is not None
    }
    news = [mark for mark in closed if mark not in state['told']]
    limit = settings['limits']['open_decision']
    parts += [_closing_text(closed[mark], limit) for mark in news]
    now = time.time()
    typed = is_owner_typed_payload(payload)
    if typed and state['owner_at'] is not None and settings['style_selected']:
        away = (now - state['owner_at']) / 3600
        if away > settings['away_hours']:
            parts.append(
                f'The reader is back after {away:.0f} hours: the next message is the program state.'
            )
    state.update(faults=[], told=[*state['told'], *news])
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
    the ledger as it is. The field check speaks here, whoever wrote the prompt."""
    settings, panels = _reports(payload)
    _run_check(_tell_at_prompt, payload, settings, panels)
    if mode() == 'off':
        return 0
    session_id = payload.get('session_id')
    if not session_id or not is_owner_typed_payload(payload):
        return 0
    ledger = load_ledger(session_id)
    _follow_panels(ledger, panels)
    for ask in ledger['asks']:
        ask.update(advised=False, restated=False, kept=True)
    ledger.update(turn=int(ledger['turn']) + 1, owner_at=time.time(), gap=False)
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
    ledger = load_ledger(session_id)
    _open_gap(ledger, settings['away_hours'] if settings else AWAY_HOURS)
    _follow_panels(ledger, panels)
    _close(ledger, message.closings)
    new = [ask for ask in _carry(ledger, message) if not _closed_this_round(ledger, ask)]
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
    ledger['asks'] += [
        {'text': sentence, 'ts': _stamp(), 'advised': False, 'restated': False} for sentence in new
    ]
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
