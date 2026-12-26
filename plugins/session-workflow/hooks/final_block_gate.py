"""Pending-asks gate: an open ask is owed a line in each round until a line closes it.

    python final_block_gate.py --prompt-submit   # UserPromptSubmit: an owner-typed prompt opens a round
    python final_block_gate.py --stop            # Stop: read this message against the open asks
    python final_block_gate.py --health          # print the ledgers' counts and the asks that left

Why. Measured on 2026-10-25 over 499 turns of long autonomous sessions: in a
third of the turns that asked the operator for a decision, the ask was first
raised in a message the agent then continued past (a stop that a subagent result
or a notification woke again), and 36% of those asks were absent from the turn's
final block, the only text the operator reads. The loss rose from 2% with no such
stop to 35% with five or more. Prose rules about it were in context the whole
time; this hook is the mechanism. The list outlives the turn since the step-digest
style gives an open decision one line in every later message; the gate checks for
that line once a round, not at every message.

How. A per-session ledger under the plugin's data directory keeps the asks each
stop's `last_assistant_message` carried (the field the harness fills at Stop, so
nothing here reads the transcript, which may lag). Three exact lines are read, in
English or Portuguese, and are never asks themselves:

    Still open (since <date>): <the ask>? <recommendation>     Em aberto (...)
    Answered (<the ask>): "<the reader's words>"               Respondida (...)
    Withdrawn (<the ask>): <reason>                            Retirada (...)

- An ask leaves the ledger by an `Answered` or a `Withdrawn` line, when a longer text of
  the same ask takes its place, or, the oldest first, past the cap of 40. A line that fits
  two asks equally, or none, closes nothing, and the ask is owed again in the next round.
  The quotation is not checked: that would mean storing the prompts.
- An ask is carried by the same question put again, by a `Still open` line, or, in the
  round that raised it, by two of its words in the rest of the text. At a stop with nothing
  in flight (`background_tasks` empty or absent), the asks nothing carried are named through
  `hookSpecificOutput.additionalContext`, once each until the next owner-typed prompt. An
  ask is marked advised only after the advice was written to stdout, so an advice that
  fails to print is given again at the next stop.
- An owner-typed prompt (`prompt_kind.py`) keeps the list and starts a new round. A task
  notification, a subagent hand-back, a peer message, or a prompt that an adapter on
  another harness marks as its own (`toolframe.prompt_origin` `adapter`) starts none and is
  not the owner's last prompt.
- More than a day after the owner's last prompt, each ask is owed in full, once, and a line
  does not carry it.

There is no channel for the desktop app's next-step box: the collection hooks none of the
desktop app's own `mcp__ccd_*` tools, so a question shown only in the box is not seen, and
the style keeps it in the message.

Asks are found lexically (question-mark sentences with a second-person or
permission marker, explicit requests, pending-list markers; Portuguese and
English), which the measurement put at 82% recall. In a doubt a sentence is an ask: a
false one costs a line, a lost one costs a decision. Every match is a comparison of
words, not a judgment: the model does the judging when it reads the advice.

Gate: `SESSION_WORKFLOW_FINAL_BLOCK_GATE`. Unset, `observe` or any other value:
observe, the default: the ledger records what it would have advised (the asks, in
an `observed` event) and the hook prints nothing. `on`: the advice is printed.
`0`: off, nothing is read or written. Observe is the default because the ask
detector is a heuristic (the owner's rule: a heuristic trigger ships in observe
mode). Output is UTF-8 whatever the console codepage. Every path exits 0: a hook
must not break a session.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import sys
import tempfile
import time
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


GATE = 'SESSION_WORKFLOW_FINAL_BLOCK_GATE'
STATE_DIR_ENV = 'SESSION_WORKFLOW_FINAL_BLOCK_GATE_DIR'
MAX_ASKS = 40
MAX_EVENTS = 200
GAP_SECONDS = 24 * 3600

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


def _state_dir() -> Path:
    override = os.environ.get(STATE_DIR_ENV)
    if override:
        return Path(override)
    base = os.environ.get('CLAUDE_PLUGIN_DATA') or tempfile.gettempdir()
    return Path(base) / 'final-block-gate'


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


# -------------------------------------------------------------------- ledger


def _empty_ledger(session_id: object) -> dict:
    """`owner_at`: when the owner last typed. `gap`: more than a day has passed since, and
    the asks of that moment were marked `full`. `left`: what is no longer on the list, kept
    apart from the events, whose cap a long session passes."""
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
    return time.strftime('%Y-%m-%dT%H:%M:%S')


def save_ledger(session_id: object, ledger: dict) -> None:
    """Whole-file replace through a temp file, so a crash leaves the old ledger, not a half one."""
    path = ledger_path(session_id)
    ledger['events'] = ledger['events'][-MAX_EVENTS:]
    with contextlib.suppress(Exception):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f'.{os.getpid()}.tmp')
        tmp.write_text(json.dumps(ledger, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, path)


def _log_left(ledger: dict, kind: str, text: str) -> None:
    ledger['left'].append({'ts': _stamp(), 'kind': kind, 'text': text})


# ---------------------------------------------------------- reading a message


class Message:
    """One closing message, taken apart. Each sentence goes to one list."""

    def __init__(self) -> None:
        self.asks: list[str] = []  # what the ask detector sees
        self.questions: list[str] = []  # other questions
        self.statements: list[str] = []  # sentences that ask nothing
        self.open_lines: list[str] = []  # the ask each `Still open` line names
        self.closings: list[tuple[str, str]] = []  # (kind, parenthesis)


def _strip_code(text: str) -> str:
    out, fence = [], False
    for line in text.split('\n'):
        if line.strip().startswith('```'):
            fence = not fence
            continue
        if fence or line.lstrip().startswith('>') or line.count('|') >= 2:
            continue
        out.append(line)
    return '\n'.join(out)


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


def read_message(text: str) -> Message:
    """Sort the lines and sentences of `text`, leaving out code, quoted lines and tables.

    Waits on subagents, CI or documents ("aguardo o PR13") are not asks: only a wait
    addressed to the reader ("aguardo o seu sim") counts. A pending-list marker is an ask
    only when it stands for one: not above its items, not when it says none, and not as the
    one word "Decisions".
    """
    message = Message()
    lines = [line for line in _strip_code(text or '').split('\n') if line.strip()]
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
                group = message.questions if sentence.endswith('?') else message.statements
                group.append(sentence)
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


def _stems(text: str) -> set[str]:
    """`_words` cut to four letters, so "merging" meets "merge"; what holds a digit stays
    whole. A text without such words is named by all it has."""
    words = _words(text) or _TOKEN.findall((text or '').lower())
    return {w if _has_digit(w) else w[:4] for w in words}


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


def _open_gap(ledger: dict) -> None:
    """More than a day after the owner's last prompt, once: every ask is owed again, in full."""
    owner_at = ledger['owner_at']
    if ledger['gap'] or owner_at is None or time.time() - owner_at <= GAP_SECONDS:
        return
    ledger['gap'] = True
    for ask in ledger['asks']:
        ask.update(advised=False, restated=False, full=True)


def _close(ledger: dict, closings: list[tuple[str, str]]) -> None:
    """Take off the asks the closing lines name, each read against the list as the message
    found it."""
    found = list(ledger['asks'])
    for kind, name in closings:
        ask = _named_by(found, name)
        if ask in ledger['asks']:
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
            ask.update(restated=True, full=False)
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
        same_round = not (ask.get('kept') or ask.get('full') or ledger['gap'])
        if same_round and restated(ask['text'], text):
            ask['restated'] = True
    for line in message.open_lines:
        ask = _line_ask(ledger['asks'], line)
        if ask is not None and not ask.get('full'):
            ask['restated'] = True
    return [sentence for sentence in others if sentence in message.asks]


def advice(asks: list[dict]) -> str:
    """What the model is told: each ask left out, and the lines that would carry or close it."""
    line = '\n'.join(f'- {a["text"]}' for a in asks if not a.get('full'))
    full = '\n'.join(f'- {a["text"]}' for a in asks if a.get('full'))
    parts = []
    if line:
        parts.append(
            'You asked the operator for these, and your last message does not carry them:\n'
            f'{line}\n'
            'End the closing message with one line for each that is still open: '
            '`Still open (since <date>): <the ask>? <your recommendation>`.'
        )
    if full:
        parts.append(
            'The operator had not written for more than a day. Put each of these again in full, '
            'once: the same question, with its options and your recommendation:\n'
            f'{full}'
        )
    parts.append(
        'To close one, write, in the words of the ask and not by its number, '
        '`Answered (<the ask>): "<the operator\'s words>"` or `Withdrawn (<the ask>): <reason>`.'
    )
    return '\n'.join(parts)


# ------------------------------------------------------------------ handlers


def handle_prompt_submit(payload: dict) -> int:
    """An owner-typed prompt starts a new round: the list stays, and each ask is owed again.

    A synthetic prompt (a task notification, a subagent hand-back, a peer message), or
    one an adapter marks as its own, wakes the session inside the same turn and leaves
    the ledger as it is."""
    if mode() == 'off':
        return 0
    session_id = payload.get('session_id')
    if not session_id or not is_owner_typed_payload(payload):
        return 0
    ledger = load_ledger(session_id)
    _open_gap(ledger)
    for ask in ledger['asks']:
        full = bool(ledger['gap'] and ask.get('full'))
        ask.update(advised=False, restated=False, kept=True, full=full)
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
    receives the advice and the asks count as advised."""
    current_mode = mode()
    if current_mode == 'off':
        return None
    session_id = payload.get('session_id')
    if not session_id:
        return None
    text = payload.get('last_assistant_message')
    text = text if isinstance(text, str) else ''
    ledger = load_ledger(session_id)
    _open_gap(ledger)
    message = read_message(text)
    _close(ledger, message.closings)
    new = _carry(ledger, message)
    missing = [a for a in ledger['asks'] if not a['advised'] and not a['restated']]
    tasks = payload.get('background_tasks')
    busy = isinstance(tasks, list) and len(tasks) > 0
    output = None
    if text.strip() and missing and not busy:
        delivered = True
        if current_mode == 'on':
            output = {
                'hookSpecificOutput': {
                    'hookEventName': 'Stop',
                    'additionalContext': advice(missing),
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
