"""The settings of the reader reports, and the fields of a closing message.

A library for the hook and the panel: nothing runs on import, and nothing here writes.

    load_settings(folder)              the settings merged over DEFAULTS, and the problems found
    read_fields(text, settings)        (label, body) of each field, in the order found
    has_form(text, settings)           whether the message is in the four fields
    faults(text, settings)             (kind, label) of what a message gets wrong
    new_decisions(text, settings)      the numbered items of the second field that ask for one
    numbered_decisions(text, settings) their titles
    open_decisions(text, settings)     its numbered items that open with `Still open`
    open_items(text, settings)         their numbers and asks
    unnumbered(text)                   a question without its `Decision N:`
    as_read(text)                      a text as the reader sees it
    same_question(a, b)                whether two texts put one question, word for word
    has_question(text, question)       whether a text has the words of a question
    questions_missing(text, questions) those of a list that a text lacks
"""

from __future__ import annotations

import copy
import functools
import json
import math
import os
import re
import unicodedata
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

CHECK_ENV = 'SESSION_WORKFLOW_REPORT_FORM'
STYLE_NAMES = ('step-digest', 'session-workflow:step-digest')
# The labels of the three exact lines of the pending-asks gate, in English and Portuguese.
OPEN_LABELS = ('Still open', 'Em aberto')
LINE_LABELS = (*OPEN_LABELS, 'Answered', 'Respondida', 'Withdrawn', 'Retirada')
_EXACT = re.compile(rf'(?:{"|".join(LINE_LABELS)})\s*\(.*?\)\s*:\s*')
# An open item, by its exact line or in the words a reader would use: a date closes the label.
_OPEN = re.compile(
    rf'(?:{"|".join(OPEN_LABELS)})\s*\(.*?\)\s*:\s*|'
    r'(?i:(?:still )?open|(?:ainda )?(?:em aberto|aberta)),?\s*'
    r'(?:\((?:since|desde)\s[^()\n]+\)\s*|(?i:since|desde)\s(?:[^\n()?!:.]|[:.](?=\d)){1,30})[:.]\s+'
)
_NONE = re.compile(r'(?:none|nothing|nenhuma|nada)\b', re.I)
# Indent, heading marks, opening bold, the number, closing bold. The number may be written as
# `Decision 1:` or `Decision A.`; without a space it is one only before a word: `1.Merge`.
_ITEM = re.compile(
    r'(?P<indent> *)(?P<head>#{1,6}[ \t]+)?(?P<bold>\*\*|__)?'
    r'(?:\(?(?P<number>\d{1,2})[.)]|Decis(?:ion|\u00e3o) (?P<name>\d{1,2}|[A-Z])'
    r'(?:[ \t]*[-.:)\u2013\u2014]|(?=\*\*|__|$)))'
    r'(?P<closed>\*\*|__)?:?(?:\s+|$|(?=[^\W\d_]{2}))'
)
# The marks a line starts with: a heading's, a bullet, a number.
_LEAD = re.compile(r'\s*(?:(?:#{1,6}|[-*+]|\(?\d{1,2}[.)])\s+)*')
# What a question opens with when it is written as one of the decisions of a message.
_NUMBERED = re.compile(
    r'[ \t]*(?:\(?\d{1,2}[.)][ \t]+)?(\*\*|__)?Decis(?:ion|[a\u00e3]o) (?:\d{1,2}|[A-Z])'
    r'[ \t]*[-.:)\u2013\u2014](\*\*|__)?[ \t]*(?=\S)',
    re.I,
)
_BLOCK = re.compile(r'\s*(?:[-*+]|#{1,6})\s')
_CODE = re.compile(r'(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)', re.DOTALL)
_MARK = re.compile(r'\*\*|__|\*')
# To compare words: a title keeps the emphasis of one underscore, as it always did.
_ANY_MARK = re.compile(r'\*\*|__|\*|_')
# What closes a link: its address, with spaces or a title in it, or the name of one.
_ADDRESS = r'(\((?:[^()\n]|\([^()\n]*\))+\)|\[[^\[\]\n]*\])'
_LINK = re.compile(rf'\[([^\[\]]+)\]{_ADDRESS}')
_QUOTES = dict.fromkeys(map(ord, '"\u201c\u201d\u201e\u00ab\u00bb\u2018\u2019'), "'")  # ascii-ok
# A question mark that ends something, not the one of `page?id=2`, with the end of the link or of
# the italics that it closes.
_QUESTION = re.compile(
    rf'\?(?:["\')*_\u201d]*\]{_ADDRESS}|_*(?=$|[\s"\')\]\u2013\u2014\u2019\u201d\u00bb]))'
)
# What does not count when two questions are compared: accents and characters without a width,
_UNSEEN = re.compile('[\0\u0300-\u036f\u200b-\u200d\u2060\ufe0f]')  # ascii-ok
# a symbol before the first word, but not one that compares, as in `> 5 days`,
_BEFORE = re.compile(
    # with no space after it: `"`, `'`, `(`, `*`, `[`, `_` or one outside ASCII,
    r'(?:(?:[^\w<>=\u2264\u2265]|_)*\s)?(?:(?:[^\w\x00-!#-&)+-Z\\-\x7f]|_)+(?=[^\W\d_]))?'
)
# a backslash that Markdown takes out, the `#` of `#12`, and the punctuation around a word.
_UNREAD = re.compile(r'\\(?=[!-/:-@\[-`{-~])|(?<![^\s(\[])#(?=\d)')
_DASHES = {**dict.fromkeys(range(0x2010, 0x2014), '-'), 0x2014: ' ', 0x2015: ' '}
_OPENS, _ENDS = '\'"([{\u00a1\u00bf', '.,:;!?\'")]}\u2026'  # ascii-ok
_SENTENCE_END = re.compile(r'(?<=[.!])\s+|\n')
_FENCE = re.compile(r'\s*(`{3,}|~{3,})')
# A fence may open on the line of a list marker.
_OPENER = re.compile(r'\s*(?:(?:[-*+]|\d{1,2}[.)]|\(\d{1,2}\))\s+)*(`{3,}|~{3,})')
_DASH = '[-\u2013\u2014]'  # ascii-ok
# What follows a label written as a plain word: a colon, or a dash with a space before it.
_SEPARATOR = rf'(?:[ \t]*:|[ \t]+{_DASH}(?=\s|$))'


def _absolute(path: str) -> bool:
    """Whether `path` names one folder wherever it is read from; `~` does."""
    return os.path.isabs(os.path.expanduser(path))


def _panel_root() -> str:
    data = os.environ.get('XDG_DATA_HOME') or ''
    if not _absolute(data):  # the specification of the variable says to leave a relative one out
        data = '~/.local/share'
    return os.path.normpath(os.path.expanduser(f'{data}/session-workflow/panels'))


DEFAULTS = {
    'fields': ['Outcome', 'Decisions', 'Next', 'Ask'],
    'limits': {
        'turn': 900,
        'notice': 400,
        'explanation': 2000,
        'program_state': 1200,
        'new_decision': 700,
        'open_decision': 200,
        'project_report_words': 1800,
    },
    'full_decisions': 3,
    'away_hours': 24,
    'project_report': 'due',
    'check': 'on',
    'panel': {'root': _panel_root(), 'link': False},
}


def _count(value: object) -> bool:
    return type(value) is int and value > 0


def _labels(value: object) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 4
        and all(isinstance(x, str) and x and x == x.strip() and x.isprintable() for x in value)
        and len(set(value)) == 4
    )


# What each key takes, as a test and in words, nested as DEFAULTS is.
_RULES = {
    'fields': (_labels, 'four different labels'),
    'limits': dict.fromkeys(DEFAULTS['limits'], (_count, 'a whole number above 0')),
    'full_decisions': (
        lambda value: type(value) is int and value >= 0,
        'a whole number, 0 or more',
    ),
    'away_hours': (
        lambda value: type(value) in (int, float) and 0 < value < math.inf,
        'a number above 0',
    ),
    'project_report': (lambda value: value in ('due', 'asked'), '"due" or "asked"'),
    'check': (lambda value: value in ('on', 'observe', 'off'), '"on", "observe" or "off"'),
    'panel': {
        'root': (
            lambda value: isinstance(value, str) and _absolute(value),
            'an absolute path',
        ),
        'link': (lambda value: isinstance(value, bool), 'true or false'),
    },
}


def _named(path: str, folder: str | os.PathLike | None) -> Path:
    """A path a variable names. A relative one is read from the project, else from the
    session's `folder`: a hook starts in the folder of its plugin."""
    base = os.environ.get('CLAUDE_PROJECT_DIR') or folder or ''
    return Path(base, os.path.expanduser(path))


def _config_dir(folder: str | os.PathLike | None) -> Path:
    return _named(os.environ.get('CLAUDE_CONFIG_DIR') or '~/.claude', folder)


def _read_object(path: Path) -> tuple[dict | None, str]:
    """The JSON object in `path`, or why there is none. An absent file has neither."""
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except (FileNotFoundError, NotADirectoryError):
        return None, ''
    except OSError:
        return None, 'cannot be read'
    except (ValueError, RecursionError):
        return None, 'is not JSON'
    return (data, '') if isinstance(data, dict) else (None, 'is not a JSON object')


def _merge(into: dict, given: dict, rules: dict, prefix: str, path: Path, problems: list) -> None:
    for key, value in given.items():
        name, rule = prefix + key, rules.get(key)
        if rule is None:
            problems.append(f'{path}: {name} is not a setting.')
        elif isinstance(rule, dict) and isinstance(value, dict):
            _merge(into[key], value, rule, f'{name}.', path, problems)
        elif isinstance(rule, dict) or not rule[0](value):
            takes = 'an object with its keys' if isinstance(rule, dict) else rule[1]
            problems.append(f'{path}: {name} takes {takes}, so the default stays.')
        else:
            into[key] = value


def _style_selected(folder: str | os.PathLike | None) -> bool:
    project = Path(os.environ.get('CLAUDE_PROJECT_DIR') or folder or os.curdir) / '.claude'
    files = (project / 'settings.local.json', project / 'settings.json')
    for path in (*files, _config_dir(folder) / 'settings.json'):
        data, _ = _read_object(path)
        if data is not None and 'outputStyle' in data:
            return data['outputStyle'] in STYLE_NAMES
    return False


def load_settings(folder: str | os.PathLike | None = None) -> tuple[dict, list[str]]:
    """The settings for the session in `folder`, and one sentence for each problem found."""
    settings = copy.deepcopy(DEFAULTS)
    settings['panel']['root'] = _panel_root()
    problems: list[str] = []
    named = os.environ.get('READER_REPORTS_FILE')
    path = _named(named, folder) if named else _config_dir(folder) / 'reader-reports.json'
    given, why = _read_object(path)
    if named and given is None and not why:
        why = 'does not exist'
    if why:
        problems.append(f'{path} {why}, so the defaults hold.')
    _merge(settings, given or {}, _RULES, '', path, problems)
    settings['panel']['root'] = os.path.normpath(os.path.expanduser(settings['panel']['root']))
    check = os.environ.get(CHECK_ENV)
    if check in ('on', 'observe', '0'):
        settings['check'] = 'off' if check == '0' else check
    settings['style_selected'] = _style_selected(folder)
    return settings, problems


def fence_lines(lines: list[str]) -> Iterator[str | None]:
    """For each line, None outside a fenced block. In one, its two fences included, what
    stays of the line: a list marker before the opening fence, else nothing."""
    fence = ''
    for line in lines:
        if fence:
            mark = _FENCE.match(line)
            if mark and mark[1].startswith(fence) and not line[mark.end() :].strip():
                fence = ''
            yield ''
            continue
        mark = _OPENER.match(line)
        if mark and not (mark[1][0] == '`' and '`' in line[mark.end() :]):
            fence = mark[1]
            yield line[: mark.start(1)]  # the marker stays: the line may be an item
        else:
            yield None


def _shown(lines: list[str]) -> Iterator[str]:
    """Each line, emptied when it is fenced code or a quotation."""
    for line, kept in zip(lines, fence_lines(lines), strict=True):
        if kept is not None:
            yield kept
        else:
            yield '' if line.lstrip().startswith('>') else line


def _field_line(settings: dict) -> re.Pattern:
    labels = '|'.join(map(re.escape, settings['fields']))
    # The label is followed by the end of its bold, by a separator, or by the end of its heading.
    closed = (
        rf'(?(bold)[ \t]*(?:(?:[:.]|{_DASH})[ \t]*)?(?P=bold)(?:{_SEPARATOR}|\.(?=\s|$))?|(?!))'
    )
    heading = rf'(?(head)[ \t]*(?:(?:\.|{_DASH})[ \t]*)?$|(?!))'
    return re.compile(
        rf'^(?P<head>#{{1,6}}[ \t]+)?(?P<bold>\*\*|__)?(?P<label>{labels})'
        rf'(?:{closed}|{_SEPARATOR}|{heading})'
    )


class _Section(NamedTuple):
    label: str
    at: int  # the number of its first line
    marked: bool  # the label is in bold or in a heading
    lines: list[str]  # the first is what follows the label


def _sections(text: str, settings: dict) -> list[_Section]:
    """Each field of `text`."""
    pattern = _field_line(settings)
    lines = text.splitlines()
    sections: list[_Section] = []
    for at, (line, shown) in enumerate(zip(lines, _shown(lines), strict=True)):
        match = pattern.match(shown)
        if match:
            rest = line[match.end() :]
            # `**Next: run it**` closes its bold after the text, not after the label.
            if match['bold'] and match['bold'] not in line[match.end('label') : match.end()]:
                rest = rest.replace(match['bold'], '', 1)
            marked = bool(match['bold'] or match['head'])
            sections.append(_Section(match['label'], at, marked, [rest]))
        elif sections:
            sections[-1].lines.append(line)
    return sections


def read_fields(text: str, settings: dict) -> list[tuple[str, str]]:
    """The fields of a message as (label, body), in the order found."""
    return [(each.label, '\n'.join(each.lines).strip()) for each in _sections(text, settings)]


def has_form(text: str, settings: dict) -> bool:
    """True with three different labels, or two when the style is selected and one of them is in
    bold or a heading: two alone are ordinary prose, such as those of meeting notes."""
    sections = _sections(text, settings)
    found = len({section.label for section in sections})
    chosen = settings.get('style_selected') and any(section.marked for section in sections)
    return found >= (2 if chosen else 3)


def _length(text: str) -> int:
    """The characters of `text`, fenced code apart."""
    lines = text.splitlines()
    kept = (line for line, code in zip(lines, fence_lines(lines), strict=True) if code is None)
    return len('\n'.join(kept).strip())


def faults(text: str, settings: dict) -> list[tuple[str, str]]:
    """(kind, label) for what a message that has the form gets wrong: `missing`, `repeated`
    or `order`. A repeated label is left out of the order. A long message without the form has
    one fault when the style is selected, ('missing', 'form')."""
    if not has_form(text, settings):
        long = settings.get('style_selected') and _length(text) > settings['limits']['turn']
        return [('missing', 'form')] if long else []
    order = settings['fields']
    found = [section.label for section in _sections(text, settings)]
    missing = [label for label in order[:-1] if label not in found]
    if order[-1] not in found and numbered_decisions(text, settings):
        missing.append(order[-1])
    repeated = [label for label in order if found.count(label) > 1]
    once = [label for label in found if label not in repeated]
    pairs = zip(once, sorted(once, key=order.index), strict=True)
    out_of_place = next((label for label, expected in pairs if label != expected), None)
    return (
        [('missing', label) for label in missing]
        + [('repeated', label) for label in repeated]
        + ([('order', out_of_place)] if out_of_place else [])
    )


def _plain(text: str, marks: re.Pattern = _MARK) -> tuple[str, str]:
    """`text` without its emphasis `marks`, and the same with its inline code blanked out. A mark
    with no partner, inside a word or inside code is text, and stays."""
    masked = _CODE.sub(lambda code: '\0' * len(code[0]), text)
    opened: dict[str, list] = {'*': [], '**': [], '_': [], '__': []}
    drop: set[int] = set()
    for mark in marks.finditer(masked):
        start, end = mark.span()
        before, after = masked[start - 1 : start], masked[end : end + 1]
        if opened[mark[0]] and before.strip() and not after.isalnum():
            drop.update(range(*opened[mark[0]].pop()), range(start, end))
        elif after.strip() and not before.isalnum():
            opened[mark[0]].append((start, end))
    kept = [n for n in range(len(text)) if n not in drop]
    return ''.join(text[n] for n in kept).strip(), ''.join(masked[n] for n in kept).strip()


class Decision(NamedTuple):
    number: str
    title: str
    said: str  # what `lines` say after the title
    lines: range  # its place in `text.splitlines()`


class _Item:
    """A numbered item. It holds each line that may be of it, and counts those that are for
    sure: up to the first that is not indented under it. Its title ends before `nested`, the
    first line that is an option."""

    def __init__(self, start: re.Match, at: int, line: str) -> None:
        self.number = start['number'] or start['name']
        self.at = [at]
        # A bold that opens before the number and closes after the text is the title's.
        self.lines = [('' if start['closed'] else start['bold'] or '') + line[start.end() :]]
        self.nested: int | None = None
        self.sure: int | None = None


def _style(item: re.Match) -> str:
    """How an item's number is written: in a heading, in bold, by a word, or plain."""
    return 'head' if item['head'] else 'bold' if item['bold'] else 'name' if item['name'] else ''


def _items(lines: list[str]) -> Iterator[_Item]:
    """Each top-level numbered item of a field. The first one sets the indent, and, when its
    number is more than a plain one, the way the others are written: any other number is one
    of an item's options or another list, unless it is the next of this one."""
    lines = [line.expandtabs(4) for line in _shown(lines)]
    lines[0] = lines[0].lstrip()  # what follows the label on its own line
    starts = {n: match for n, line in enumerate(lines) if (match := _ITEM.match(line))}
    if not starts:
        return
    first = starts[min(starts)]
    base, style = len(first['indent']), _style(first)
    item: _Item | None = None
    blank = options = False
    for number, line in enumerate(lines):
        start = starts.get(number)
        top = start and abs(len(start['indent']) - base) <= 1
        follows = item and not options and item.number.isdigit()
        if top and (
            style in ('', _style(start))
            or (follows and start['number'] == str(int(item.number) + 1))
        ):
            if item:
                yield item
            item, options = _Item(start, number, line), False
        elif not line.strip():
            blank = True
            continue
        elif item:
            # The item ends where the list does: at an unindented paragraph, bullet or
            # heading, and at one of the exact lines, nested or not, which stands by itself.
            indent = len(line) - len(line.lstrip())
            exact = _EXACT.match(_plain(_LEAD.sub('', line, count=1))[0])
            if exact or (indent <= base and (blank or _BLOCK.match(line))):
                yield item
                item = None
            else:
                if start and item.nested is None:
                    item.nested = len(item.lines)
                if indent <= base + 1 and item.sure is None:
                    item.sure = len(item.lines)
                options = options or bool(top)
                item.at.append(number)
                item.lines.append(line.strip())
        blank = False
    if item:
        yield item


def _decisions(text: str, settings: dict, still_open: bool) -> list[Decision]:
    """The numbered items of the second field that are new decisions, or those that say they are
    still open. A title runs to the first question mark, or is the first sentence when there
    is none. Of the other lines only those indented under the item are its own: a line that may
    be of it or not is left out."""
    found = []
    for section in _sections(text, settings):
        if section.label != settings['fields'][1]:
            continue
        for item in _items(section.lines):
            whole, masked = _plain('\n'.join(item.lines[: item.nested]))
            opened = _OPEN.match(whole)
            start = opened.end() if opened else 0
            if bool(opened) != still_open or start == len(whole):
                continue
            if not opened and _EXACT.match(whole):
                continue
            if _NONE.match(whole) and not _QUESTION.search(_plain('\n'.join(item.lines))[1]):
                continue
            question = _QUESTION.search(masked, start)
            stop = None if question else _SENTENCE_END.search(masked, start)
            end = question.end() if question else stop.start() if stop else len(whole)
            of_title = len(item.lines[: item.nested]) - whole[end:].count('\n')
            count = max(of_title, len(item.lines) if item.sure is None else item.sure)
            rest = whole[end:].split('\n')[: count - of_title + 1]
            said = '\n'.join([*rest, *item.lines[:count][item.nested or count :]])
            first = section.at + item.at[0]
            lines_of = range(first, section.at + item.at[count - 1] + 1)
            title = unnumbered(' '.join(whole[start:end].split()))
            found.append(Decision(item.number, title, said.strip(), lines_of))
    return found


def new_decisions(text: str, settings: dict) -> list[Decision]:
    """The numbered items of the second field that are new decisions. One of the three exact
    lines is none, and neither is an item that only says there is none."""
    return _decisions(text, settings, still_open=False)


def open_decisions(text: str, settings: dict) -> list[Decision]:
    """The numbered items of the second field that open with `Still open`, or as `Open since`."""
    return _decisions(text, settings, still_open=True)


def unnumbered(text: str) -> str:
    """`text` without the `Decision N:` it opens with, whose number is of one message only."""
    match = _NUMBERED.match(text)
    if match is None:
        return text
    rest = text[match.end() :]
    # `**Decision 1: go on?**` closes its bold after the text.
    return rest.replace(match[1], '', 1) if match[1] and not match[2] else rest


def as_read(text: str) -> str:
    """`text` as the reader sees it: without emphasis, the marks of inline code and the address of
    a link, and with one form of quotation mark."""
    plain, _ = _plain(_LINK.sub(r'\1', text), _ANY_MARK)
    return _CODE.sub(lambda code: code[0].strip('`'), plain).translate(_QUOTES)


class _Word(NamedTuple):
    text: str
    links: frozenset[str]  # the addresses it leads to
    asks: bool  # a question mark follows


@functools.cache  # the questions of a panel are each compared with every ask
def _words(text: str) -> tuple[_Word, ...]:
    """The words of `text` as two questions are compared."""
    links: list[str] = []

    def mark(link: re.Match) -> str:
        links.append(re.sub(r'\s+(?:"[^"]*"|\'[^\']*\')$', '', link[2][1:-1].strip()).strip('<>'))
        return f'{link[1]}\0{len(links) - 1}\0'

    text = as_read(_LINK.sub(mark, _UNSEEN.sub('', unicodedata.normalize('NFD', text))))
    for _ in range(2):  # around the `Decision N:` too
        text = unnumbered(_BEFORE.sub('', _LEAD.sub('', text, count=1), count=1))
    found: list[_Word] = []
    for each in _UNREAD.sub('', text).translate(_DASHES).casefold().split():
        to = frozenset(links[int(number)] for number in re.findall(r'\0(\d+)\0', each))
        whole = re.sub(r'\0\d+\0', '', each)
        word = whole.rstrip(_ENDS)
        asks = '?' in whole[len(word) :]
        word = word.lstrip(_OPENS)
        if word and word != '-':
            found.append(_Word(word, to, asks))
        elif found:  # a mark by itself is of the word before
            last = found.pop()
            found.append(_Word(last.text, last.links | to, last.asks or asks))
    return tuple(found)


def _one_question(a: tuple[_Word, ...], b: tuple[_Word, ...]) -> bool:
    if len(a) != len(b) or any(one.text != other.text for one, other in zip(a, b, strict=True)):
        return False
    to, there = (frozenset().union(*(word.links for word in each)) for each in (a, b))
    return to <= there or there <= to


def same_question(a: str, b: str) -> bool:
    """Whether two texts put one question: every word, in the same order, as the reader sees them.
    Case, accents, Markdown and the punctuation of a sentence do not count, and any other sign
    does. With links to different addresses they are two, and a question without a link is the
    same as with one, so that it may be the same as two that differ."""
    return _one_question(_words(a), _words(b))


def has_question(text: str, question: str) -> bool:
    """Whether `text` has the words of `question`, all and in order, whatever the lines. Its
    question mark counts: a longer question is another."""
    return bool(_places(text, question))


def questions_missing(text: str, questions: list[str]) -> list[str]:
    """Those of `questions` that `text` lacks. Words that are part of a longer one of them do
    not count for a shorter one."""
    taken: list[range] = []
    missing = set()
    for question in sorted(set(questions), key=lambda each: len(_words(each)), reverse=True):
        places = _places(text, question)
        if all(any(_inside(at, other) for other in taken) for at in places):
            missing.add(question)
        taken += places
    return [question for question in questions if question in missing]


def _inside(a: range, b: range) -> bool:
    return len(a) < len(b) and b.start <= a.start and a.stop <= b.stop


@functools.lru_cache(maxsize=1)  # one register is read for all the questions of a panel
def _said(text: str) -> tuple[tuple[_Word, ...], dict[str, list[int]]]:
    """The words of `text`, and where each one is."""
    said = tuple(word for part in re.split(r'\n\s*\n', text) for word in _words(part))
    where: dict[str, list[int]] = {}
    for at, word in enumerate(said):
        where.setdefault(word.text, []).append(at)
    return said, where


def _places(text: str, question: str) -> list[range]:
    """Where `text` has the words of `question`, by their number in it."""
    asked = _words(question)
    if not asked:
        return []
    said, where = _said(text)
    return [
        range(at, at + len(asked))
        for at in where.get(asked[0].text, ())
        for found in [said[at : at + len(asked)]]
        if _one_question(asked, found) and found[-1].asks >= asked[-1].asks
    ]


def numbered_decisions(text: str, settings: dict) -> list[str]:
    """The titles of the new decisions."""
    return [decision.title for decision in new_decisions(text, settings)]


def open_items(text: str, settings: dict) -> list[tuple[str, str]]:
    """The number of each open item, and the ask it names."""
    return [(item.number, item.title) for item in open_decisions(text, settings)]
