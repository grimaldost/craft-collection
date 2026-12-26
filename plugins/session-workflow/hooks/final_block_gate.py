"""Pending-asks gate: every open ask reaches the closing message until a line closes it.

    python final_block_gate.py --prompt-submit   # UserPromptSubmit: an owner-typed prompt opens a round
    python final_block_gate.py --stop            # Stop: read this message against the open asks
    python final_block_gate.py --health          # print the ledgers' counts and what left them

Why. Measured on 2026-10-25 over 499 turns of long autonomous sessions: in a
third of the turns that asked the operator for a decision, the ask was first
raised in a message the agent then continued past (a stop that a subagent result
or a notification woke again), and 36% of those asks were absent from the turn's
final block, the only text the operator reads. The loss rose from 2% with no such
stop to 35% with five or more. Prose rules about it were in context the whole
time; this hook is the mechanism. The list outlives the turn since the step-digest
style gives an open decision one line in every later message.

How. A per-session ledger under the plugin's data directory keeps the asks each
stop's `last_assistant_message` carried (the field the harness fills at Stop, so
nothing here reads the transcript, which may lag). Three exact lines are read, in
English or Portuguese, and are never asks themselves:

    Still open (since <date>): <the ask>? <recommendation>     Em aberto (...)
    Answered (<the ask>): "<the reader's words>"               Respondida (...)
    Withdrawn (<the ask>): <reason>                            Retirada (...)

- `Answered` and `Withdrawn` are the only way an ask leaves the ledger, but for a list
  heading, a courtesy ("let me know if ...") and a statement that opens with a negation
  and requests nothing after it, which leave at the next owner-typed prompt. In a doubt the
  sentence stays: a false ask costs a line, a lost request costs a decision. A closing line
  that fits two asks, or none, closes nothing and is named in the advice. The quotation is not checked: that would mean
  storing the prompts.
- An ask is carried by the same ask put again, by a `Still open` line, or, in the turn
  that raised it, by two of its words in the rest of the text. At a stop with nothing in
  flight (`background_tasks` empty or absent), the asks nothing carried are named through
  `hookSpecificOutput.additionalContext`, once each until the next owner-typed prompt. An
  ask is marked advised only after the advice was written to stdout, so an advice that
  fails to print is given again at the next stop.
- An owner-typed prompt (`prompt_kind.py`) keeps the list and starts a new round: each ask
  is owed a line again. A task notification, a subagent hand-back, a peer message, or a
  prompt that an adapter on another harness marks as its own (`toolframe.prompt_origin`
  `adapter`) starts none and is not the owner's last prompt.
- More than a day after the owner's last prompt, each ask is owed in full, once, and a line
  does not carry it.
- A statement that reads like an answer to an ask left out is logged as `maybe answered`.
  It changes nothing.

There is no channel for the desktop app's next-step box: the collection hooks none of the
desktop app's own `mcp__ccd_*` tools, so a question shown only in the box is not seen, and
the style keeps it in the message.

Asks are found lexically (question-mark sentences with a second-person or
permission marker, explicit requests, pending-list markers; Portuguese and
English), which the measurement put at 82% recall. Every match is a comparison of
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
MAX_ASKS_PER_MESSAGE = 10  # new ones
GAP_SECONDS = 24 * 3600
TIME_FORMAT = '%Y-%m-%dT%H:%M:%S'
HINT = 'maybe answered'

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
    r'(\bme (diga|avise|confirme|responda|mande|passe|d[eê])\b|'  # ascii-ok
    r'\baguardo (o seu|seu|sua|voc[eê]|a sua)\b|\baguardando (o seu|seu|sua|voc[eê])|'
    r'preciso (do|de) (seu|sua|um) (ok|sim|aval|decisão|decisao|resposta)|'
    r'(diga|responda) (sim|não|nao)\b|\b(com|sem) (o )?seu (sim|ok|aval)\b|'
    r'quando voc[eê] (disser|der) (sim|ok|o sinal)|(esperando|esperam|aguardam) (por )?voc[eê]|'
    r'fica (com voc[eê]|a seu crit[eé]rio|na sua mão)|'
    r'se (voc[eê]|o senhor|a senhora) (quiser|concordar|preferir|aprovar|autorizar|disser|topar)|'
    r'let me know|your call|please confirm|awaiting your|waiting (for|on) your|'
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
# Bold is taken out of a line before these are read.
_LEAD = re.compile(r'^\s*(?:(?:#+|[-*+\u2022]|\(?\d{1,2}[.)])\s+)*')
_LABELS = {
    'Still open': 'open',
    'Em aberto': 'open',
    'Answered': 'answered',
    'Respondida': 'answered',
    'Withdrawn': 'withdrawn',
    'Retirada': 'withdrawn',
}
_LABEL = re.compile(rf'(?P<label>{"|".join(_LABELS)})\s*\((?P<body>.*)$')
_PARENTHESIS_END = re.compile(r'\)\s*:')
_QUOTATION = re.compile(
    r'\s*(?:["\u201c\u201e\u00ab]\s*[^\s"\u201c\u201d\u00bb][^"\u201c\u201d\u00bb]*["\u201c\u201d\u00bb]'
    r"|['\u2018](?=\S).*?\S['\u2019](?!\w))"  # an apostrophe inside a word does not end it
)
_REASON = re.compile(r'.*\w')
_DECISIONS = re.compile(
    r'(decisions?|decis(ão|ao|ões|oes))\W*(none|nenhuma)?\W*$',  # ascii-ok
    re.I,
)
_RECORDED = re.compile(
    r'(decisions?|decis(ão|ao|ões|oes)) (recorded|registradas?)\b',  # ascii-ok
    re.I,
)
# What follows a label: after its colon, or after a dash between spaces.
_SEPARATOR = re.compile(r':(?!\d)|\s[-\u2013\u2014](?:\s|$)')
_NONE_OR_COUNT = re.compile(r'\W*(?:(?:none|nothing|nenhuma?|nada)\b|\d+\W*$)', re.I)
# The words a list label is made of, beside the stop words.
_LABEL_WORD = re.compile(
    r'decisions?|decis(ão|ao|ões|oes)|pending|open|questions?|approvals?|needed|call|'  # ascii-ok
    r'pend[eê]ncias?|perguntas?|aprova(ç|c)(ão|ao|ões|oes)|escolhas?|sua|pendentes?|'
    r'abert[ao]s?|esperando|aguardando|destravam|seguem|ficam|est(ão|ao)|continuam?|\d{1,2}'
)
_NEGATION = re.compile(r'(nothing|no|none|nada|nenhuma?|n[aã]o)\b', re.I)  # ascii-ok
_CLAUSE = re.compile(r'[,;:]|\s(?:[-\u2013\u2014]|mas|but|e|and)\s', re.I)
_CONDITION = re.compile(
    r'\b(sem (o |a )?(seu|sua)|at[eé] (voc[eê]|o seu|a sua)|(without|until|unless) you(r)?)\b',  # ascii-ok
    re.I,
)
_WITH_YOUR_YES = re.compile(r'(com (o )?seu (sim|ok|aval)|with your (yes|ok|approval))\b', re.I)
_LONE_NUMBER = re.compile(r'\W*\d{1,2}\W*$')
_COURTESY = re.compile(
    r'\b(let me know if|if you want|me avise se|se voc[eê] quiser)\b',  # ascii-ok
    re.I,
)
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
    the asks of that moment were marked `full`. `failed`: the closing lines of this round
    that closed nothing. `left`: what is no longer on the list, never cut."""
    return {
        'session_id': str(session_id or ''),
        'turn': 0,
        'owner_at': None,
        'gap': False,
        'failed': [],
        'asks': [],
        'left': [],
        'events': [],
    }


def _read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def _oldest_ask_time(asks: list[dict]) -> float | None:
    """When the first ask was recorded, as an epoch time. The gate that wrote a ledger with
    no `owner_at` emptied it at each owner's prompt, so that prompt came before this ask."""
    try:
        return time.mktime(time.strptime(asks[0]['ts'], TIME_FORMAT))
    except (IndexError, KeyError, TypeError, ValueError, OverflowError):
        return None


def load_ledger(session_id: object) -> dict:
    data = _read_json(ledger_path(session_id))
    if isinstance(data, dict) and isinstance(data.get('asks'), list):
        data.pop('box_asks', None)  # a 0.28.0 ledger; the box channel is gone
        data.setdefault('owner_at', _oldest_ask_time(data['asks']))
        return {**_empty_ledger(session_id), **data}
    return _empty_ledger(session_id)


def save_ledger(session_id: object, ledger: dict) -> None:
    """Whole-file replace through a temp file, so a crash leaves the old ledger, not a half one."""
    path = ledger_path(session_id)
    ledger['events'] = ledger['events'][-MAX_EVENTS:]
    with contextlib.suppress(Exception):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f'.{os.getpid()}.tmp')
        tmp.write_text(json.dumps(ledger, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, path)


def _stamp() -> str:
    return time.strftime(TIME_FORMAT)


def _log_left(ledger: dict, kind: str, text: str) -> None:
    """Record that `text` left the list, or never entered it. The same one again adds to its count."""
    for entry in ledger['left']:
        if entry['kind'] == kind and entry['text'] == text:
            entry['n'] += 1
            return
    ledger['left'].append({'ts': _stamp(), 'kind': kind, 'text': text, 'n': 1})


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
        row = line.lstrip().startswith('|') and line.count('|') >= 2
        if fence or row or line.lstrip().startswith('>'):
            continue
        out.append(line)
    return '\n'.join(out)


def _plain(line: str) -> str:
    """`line` without bold and without the list marker, item number or `#` it starts with."""
    return _LEAD.sub('', line.replace('**', '')).strip()


def _exact_line(line: str) -> tuple[str, str, str] | None:
    """(kind, parenthesis, rest) when a plain `line` is one of the three exact lines. The
    rest is what follows the colon or, in an `Answered` line, the quotation.

    An `Answered` without a quotation or a `Withdrawn` without a reason is not one."""
    match = _LABEL.match(line)
    if match is None:
        return None
    body = match['body']
    ends = list(_PARENTHESIS_END.finditer(body))
    whole = [e for e in ends if body.count('(', 0, e.start()) == body.count(')', 0, e.start())]
    for end in (whole or ends)[:1]:
        kind, name, rest = _LABELS[match['label']], _plain(body[: end.start()]), body[end.end() :]
        if kind == 'answered':
            quotation = _QUOTATION.match(rest)
            if name and quotation:
                return kind, name, rest[quotation.end() :]
        elif name and (kind == 'open' or _REASON.match(rest)):
            return kind, name, rest
    return None


def _is_ask(sentence: str) -> bool:
    if len(sentence.split()) < 3:
        return False
    asks_reader = _PT_MARK.search(sentence) or _EN_MARK.search(sentence)
    return bool((sentence.endswith('?') and asks_reader) or _IMPERATIVE.search(sentence))


def _after_label(line: str) -> str | None:
    """What follows the first colon or spaced dash of `line`; None when it has neither."""
    parts = _SEPARATOR.split(line, maxsplit=1)
    return parts[1] if len(parts) == 2 else None


def _owes_nothing(line: str) -> bool:
    """A Decisions heading alone, or a list label followed by "none" or only by a number,
    with no request after it."""
    if _DECISIONS.match(line):
        return True
    rest = _after_label(line) if _LIST_MARKER.search(line) and '?' not in line else None
    if rest is None or _IMPERATIVE.search(rest):
        return False
    return bool(_NONE_OR_COUNT.match(rest))


def _is_bare_label(line: str) -> bool:
    """A list label with nothing after its colon or dash or, without one, with no other word."""
    if not _LIST_MARKER.search(line):
        return False
    rest = _after_label(line)
    if rest is not None:
        return not re.search(r'\w', rest)
    if line.endswith('.') or _is_ask(line):
        return False
    return all(_LABEL_WORD.fullmatch(word) for word in _words(line))


def _only_denies(line: str) -> bool:
    """A statement that opens with a negation, with no request in a later clause and no act
    that waits for the reader ("not without your ok")."""
    if not _NEGATION.match(line) or _CONDITION.search(line):
        return False
    return not any(_IMPERATIVE.search(clause) for clause in _CLAUSE.split(line)[1:])


def _leaves_at_prompt(text: str) -> str | None:
    """'heading', 'negation' or 'courtesy' when a listed ask holds no decision of its own."""
    line = _plain(text)
    if _owes_nothing(line) or _is_bare_label(line):
        return 'heading'
    if '?' in line:
        return None
    if _only_denies(line):
        return 'negation'
    return 'courtesy' if _COURTESY.search(line) else None


def read_message(text: str) -> Message:
    """Sort the lines and sentences of `text`, leaving out code, quoted lines and tables.

    Waits on subagents, CI or documents ("aguardo o PR13") are not asks: only a wait
    addressed to the reader ("aguardo o seu sim") counts.
    """
    message = Message()
    for raw in _strip_code(text or '').split('\n'):
        line = _plain(raw)
        exact = _exact_line(line)
        if exact:
            kind, name, rest = exact
            if kind == 'open':
                message.open_lines.append(_plain(rest.split('?', 1)[0]))
            else:
                message.closings.append((kind, name))
            if kind == 'answered':  # a question after the quotation is one more ask
                for part in _SENTENCE.split(rest):
                    question = part.strip(' ,;.-')
                    if question.endswith('?'):
                        group = message.asks if _is_ask(question) else message.questions
                        group.append(question)
            continue
        if not line or _owes_nothing(line):
            continue
        if len(line) < 140 and _LIST_MARKER.search(line) and not _RECORDED.match(line):
            message.asks.append(line)
        for part in _SENTENCE.split(line):
            sentence = _plain(part)
            if _is_ask(sentence):
                message.asks.append(sentence)
            elif sentence.endswith('?'):
                message.questions.append(sentence)
            elif sentence and sentence not in message.asks:
                message.statements.append(sentence)
    message.asks = list(dict.fromkeys(message.asks))
    return message


def ask_sentences(text: str) -> list[str]:
    """Sentences of `text` that ask the operator for a decision, approval, answer or action."""
    return read_message(text).asks


# ------------------------------------------------------------ comparing words


def _has_digit(word: str) -> bool:
    return any(c.isdigit() for c in word)


def _words(text: str) -> list[str]:
    """The words that name an ask, in order: numbers, and content words of three letters or more."""
    found = _TOKEN.findall((text or '').lower())
    return list(
        dict.fromkeys(w for w in found if _has_digit(w) or (len(w) > 2 and w not in _STOPWORDS))
    )


def _stems(text: str) -> list[str]:
    """`_words` cut to four letters, so "merging" meets "merge"; what holds a digit stays whole."""
    return list(dict.fromkeys(w if _has_digit(w) else w[:4] for w in _words(text)))


def _key(text: str) -> str:
    return ' '.join(_plain(text).lower().split()).strip(' .,:;!?"\'')


def _same_ask(a: str, b: str) -> bool:
    """The same text, or one holds every word of the other and that is three words or more."""
    if _key(a) == _key(b):
        return True
    few, many = sorted((set(_words(a)), set(_words(b))), key=len)
    return len(few) >= 3 and few <= many


def restated(ask: str, text: str) -> bool:
    """True when `text` carries the ask's words again: two of its content words (one
    when it has only one), or half of them by Jaccard. A lexical floor, not a judgment. Only
    here a word needs four letters: plain prose meets shorter ones by chance."""

    def long_words(of: str) -> set[str]:
        return {w for w in _words(of) if _has_digit(w) or len(w) > 3}

    ask_words = long_words(ask)
    if not ask_words:
        return ask.strip().lower() in (text or '').lower()
    text_words = long_words(text)
    shared = len(ask_words & text_words)
    if shared >= min(2, len(ask_words)):
        return True
    return shared / len(ask_words | text_words) >= 0.5


def _reports(sentence: str, ask: str) -> bool:
    """`sentence` tells what was done with the yes to `ask` ("With your yes, I merged 214"). One
    with a number that the ask does not hold is about something else."""
    if not _WITH_YOUR_YES.match(sentence) or '?' in sentence:
        return False
    numbers = {w for w in _words(sentence) if _has_digit(w)}
    return numbers <= set(_words(ask)) and restated(ask, sentence)


def _named_by(asks: list[dict], name: str) -> list[dict]:
    """The asks a closing line's parenthesis fits: the one with that text, else all that hold
    each of its words. The number of an item in a list names none."""
    if _LONE_NUMBER.match(name):
        return []
    by_text = [a for a in asks if _key(a['text']) == _key(name)]
    stems = set(_stems(name))
    return by_text[:1] or [a for a in asks if stems and stems <= set(_stems(a['text']))]


def _line_ask(asks: list[dict], line: str) -> dict | None:
    """The one ask a `Still open` line carries: the one with that text, else the most words in
    common, then one still owed, then the oldest. A number in the line keeps it to the asks
    with that number."""
    for ask in asks:
        if _key(ask['text']) == _key(line):
            return ask
    words, stems = set(_words(line)), set(_stems(line))
    numbers = {w for w in words if _has_digit(w)}
    pool = (
        [a for a in asks if numbers and numbers <= set(_words(a['text']))]
        or [a for a in asks if numbers & set(_words(a['text']))]
        or asks
    )
    best, best_rank = None, (0, 0, False)
    for ask in pool:
        shared = len(stems & set(_stems(ask['text'])))
        rank = (len(words & set(_words(ask['text']))), shared, not ask['restated'])
        if shared and rank > best_rank:
            best, best_rank = ask, rank
    return best


def _maybe_answers(ask: str, sentence: str) -> bool:
    """`sentence` has the ask's first word, two thirds of its words and all its numbers."""
    stems, said = _stems(ask), set(_stems(sentence))
    if not stems or stems[0] not in said:
        return False
    numbers = {s for s in stems if _has_digit(s)}
    return numbers <= said and 3 * len(said.intersection(stems)) >= 2 * len(stems)


# ---------------------------------------------------- the message and the list


def _in(asks: list[dict], ask: dict) -> bool:
    return any(a is ask for a in asks)


def _open_gap(ledger: dict) -> None:
    """More than a day after the owner's last prompt, once: every ask is owed again, in full."""
    owner_at = ledger['owner_at']
    if ledger['gap'] or owner_at is None or time.time() - owner_at <= GAP_SECONDS:
        return
    ledger['gap'] = True
    for ask in ledger['asks']:
        ask.update(advised=False, restated=False, full=True)


def _close(ledger: dict, closings: list[tuple[str, str]]) -> tuple[list[dict], list[dict]]:
    """Take off the asks the closing lines name. Returns (those asks, the ones still listed
    that a line could not tell apart).

    Every line is read against the list as the message found it. A line that fits several
    asks is kept in `failed` once a round, and so are the lines that fit none, whatever their
    wording, until the first advice on them: a model that tries again is not advised without
    end. One that repeats an earlier closing is no failure."""
    found = list(ledger['asks'])
    gone = [e for e in ledger['left'] if e['kind'] in ('answered', 'withdrawn')]
    closed: list[dict] = []
    unclear: list[dict] = []
    for kind, name in closings:
        named = _named_by(found, name)
        if len(named) == 1:
            if not _in(closed, named[0]):
                closed += named
                _log_left(ledger, kind, named[0]['text'])
            continue
        if any(_key(f['name']) == _key(name) for f in ledger['failed']):
            continue
        told = any(f['told'] and not f['fits'] for f in ledger['failed'])
        if named or (found and not told and not _named_by(gone, name)):
            ledger['failed'].append({'name': name, 'fits': len(named), 'told': False})
            unclear += named
    ledger['asks'] = [a for a in found if not _in(closed, a)]
    return closed, [a for a in ledger['asks'] if _in(unclear, a)]


def _join(ledger: dict, sentence: str) -> dict | None:
    """The listed ask that `sentence` puts again, under the longer text of the two, or None."""
    same = [a for a in ledger['asks'] if _same_ask(sentence, a['text'])]
    if not same:
        return None

    def size(text: str) -> tuple[int, int]:
        return len(_words(text)), len(text)

    for ask in same:
        if _key(ask['text']) == _key(sentence):
            return ask
    longer = [a for a in same if size(a['text']) >= size(sentence)]
    if longer:
        _log_left(ledger, 'joined', sentence)
        return min(longer, key=lambda a: a['restated'])
    for ask in same:
        _log_left(ledger, 'joined', ask['text'])
    ledger['asks'] = [a for a in ledger['asks'] if a is same[0] or not _in(same, a)]
    same[0]['text'] = sentence
    return same[0]


def _record(
    ledger: dict, sentences: list[str], closed: list[dict]
) -> tuple[list[dict], list[dict]]:
    """Put the message's asks on the list. Returns (the new ones, the listed ones put again).

    A sentence that reports what was done with the yes to an ask this message has `closed` is
    not a new one."""
    new: list[dict] = []
    again: list[dict] = []
    for sentence in sentences:
        ask = _join(ledger, sentence)
        if ask is not None:
            if not _in(new, ask):
                again.append(ask)
        elif any(_reports(sentence, c['text']) for c in closed):
            _log_left(ledger, 'about a closed ask', sentence)
        elif len(new) < MAX_ASKS_PER_MESSAGE:
            new.append({'text': sentence, 'ts': _stamp(), 'advised': False, 'restated': False})
            ledger['asks'].append(new[-1])
        else:
            _log_left(ledger, 'past the tenth', sentence)
    return new, again


def _carry(ledger: dict, message: Message, again: list[dict], old: list[dict]) -> list[dict]:
    """Mark the `old` asks that the message carries, and return them."""
    carried = list(again)
    for question in message.questions:
        same = [a for a in old if _same_ask(question, a['text']) and not _in(carried, a)]
        carried += same[:1]
    for ask in carried:
        ask.update(restated=True, full=False)
    for line in message.open_lines:
        ask = _line_ask(old, line)
        if ask is not None and not ask.get('full'):
            ask['restated'] = True
            carried.append(ask)
    text = '\n'.join(message.statements)
    for ask in old:
        same_turn = not (ask.get('kept') or ask.get('full') or ledger['gap'])
        if same_turn and restated(ask['text'], text):
            ask['restated'] = True
            carried.append(ask)
    return carried


def _hint(ledger: dict, statements: list[str], left_out: list[dict]) -> None:
    """Log the statements that read like the answer to an ask the message left out."""
    seen = {(e['asks'][0], e['sentence']) for e in ledger['events'] if e.get('kind') == HINT}
    for ask in left_out:
        said = next((s for s in statements if _maybe_answers(ask['text'], s)), None)
        if said is not None and (ask['text'], said) not in seen:
            ledger['events'].append(
                {'ts': _stamp(), 'kind': HINT, 'n': 1, 'asks': [ask['text']], 'sentence': said}
            )


def advice(asks: list[dict], failed: list[dict]) -> str:
    """What the model is told: each ask left out, the closing lines that closed nothing, and
    the lines that would carry or close an ask."""

    def listed(group: list[dict]) -> str:
        return '\n'.join(f'- {a["text"]}' for a in group)

    line, full = [a for a in asks if not a.get('full')], [a for a in asks if a.get('full')]
    parts = []
    if line:
        parts.append(
            'You asked the operator for these, and your last message does not carry them:\n'
            f'{listed(line)}\n'
            'End the closing message with one line for each that is still open: '
            '`Still open (since <date>): <the ask>? <your recommendation>`.'
        )
    if full:
        parts.append(
            'The operator had not written for more than a day. Put each of these again in full, '
            'once, as a question to the operator, with its options and your recommendation:\n'
            f'{listed(full)}'
        )
    for reason, note, lines in (
        ('more than one ask', '', [f for f in failed if f['fits']]),
        (
            'no open ask',
            ' Ignore this for an ask that was never on the list.',
            [f for f in failed if not f['fits']],
        ),
    ):
        if lines:
            names = ', '.join(f'({f["name"]})' for f in lines)
            parts.append(f'These closing lines fit {reason} and closed none: {names}.{note}')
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
    asks = []
    for ask in ledger['asks']:
        kind = _leaves_at_prompt(ask['text'])
        if kind:
            _log_left(ledger, kind, ask['text'])
            continue
        full = bool(ledger['gap'] and ask.get('full'))
        ask.update(advised=False, restated=False, kept=True, full=full)
        asks.append(ask)
    ledger.update(
        turn=int(ledger['turn']) + 1, owner_at=time.time(), gap=False, failed=[], asks=asks
    )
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
    closed, unclear = _close(ledger, message.closings)
    new, again = _record(ledger, message.asks, closed)
    old = [a for a in ledger['asks'] if not _in(new, a)]
    carried = _carry(ledger, message, again, old)
    for ask in unclear:
        ask.update(advised=False, restated=False)
    _hint(ledger, message.statements, [a for a in old if not _in(carried, a)])
    missing = [a for a in old if not a['advised'] and not a['restated']]
    tasks = payload.get('background_tasks')
    busy = isinstance(tasks, list) and len(tasks) > 0
    output = None
    failed = [
        f
        for f in ledger['failed']
        if not f['told'] and (len(_named_by(missing, f['name'])) > 1 if f['fits'] else old)
    ]
    if text.strip() and (missing or failed) and not busy:
        delivered = True
        if current_mode == 'on':
            output = {
                'hookSpecificOutput': {
                    'hookEventName': 'Stop',
                    'additionalContext': advice(missing, failed),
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
            for line in failed:
                line['told'] = True
            kind = 'advised' if current_mode == 'on' else 'observed'
            ledger['events'].append(
                {
                    'ts': _stamp(),
                    'kind': kind,
                    'n': len(missing),
                    'asks': [a['text'] for a in missing],
                    'failed': [f['name'] for f in failed],
                }
            )
    while len(ledger['asks']) > MAX_ASKS:
        _log_left(ledger, 'cut by the cap', ledger['asks'].pop(0)['text'])
    save_ledger(session_id, ledger)
    return output


def health() -> str:
    """Per ledger: turns, asks open, advised and observed, then each ask that left the list
    or was never on it, with its reason, and each `maybe answered` hint."""
    lines = []
    for path in sorted(_state_dir().glob('*.json')):
        data = _read_json(path)
        if not isinstance(data, dict):
            continue
        events, left = data.get('events', []), data.get('left', [])
        counts = {
            kind: sum(int(e.get('n', 0)) for e in events if e.get('kind') == kind)
            for kind in ('advised', 'observed', HINT)
        }
        for entry in left:
            counts[entry['kind']] = counts.get(entry['kind'], 0) + entry['n']
        numbers = ', '.join(f'{kind} {n}' for kind, n in counts.items())
        lines.append(
            f'{path.stem}: turn {data.get("turn", 0)}, asks {len(data.get("asks", []))}, {numbers}'
        )
        lines += [f'  {e["kind"]}: {e["text"]}' for e in left]
        lines += [
            f'  {HINT}: {e["asks"][0]} <- {e["sentence"]}' for e in events if e.get('kind') == HINT
        ]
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
