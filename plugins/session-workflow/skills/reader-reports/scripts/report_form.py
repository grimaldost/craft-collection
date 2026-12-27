"""The settings of the reader reports, and the fields of a closing message.

A library for the hook and the panel: nothing runs on import, and nothing here writes.

    load_settings(folder)              the settings merged over DEFAULTS, and the problems found
    read_fields(text, settings)        (label, body) of each field, in the order found
    has_form(text, settings)           whether the message is a report in the four fields
    faults(text, settings)             (kind, label) of what such a message gets wrong
    numbered_decisions(text, settings) the titles of the new decisions of the second field
"""

from __future__ import annotations

import copy
import json
import os
import re
from collections.abc import Iterator
from pathlib import Path

CHECK_ENV = 'SESSION_WORKFLOW_REPORT_FORM'
STYLE_NAMES = ('step-digest', 'session-workflow:step-digest')
# The labels of the three exact lines of the pending-asks gate, in English and Portuguese.
LINE_LABELS = ('Still open', 'Em aberto', 'Answered', 'Respondida', 'Withdrawn', 'Retirada')
_EXACT = re.compile(rf'(?:{"|".join(LINE_LABELS)})\s*\(.*?\)\s*:')
_ITEM = re.compile(r'( *)(?:#{1,6}[ \t]+)?(?:\*\*|__)?\d{1,2}[.)](?:\*\*|__)?(?:\s+|$)')
_BLOCK = re.compile(r'\s*(?:[-*+]|#{1,6})\s')
# A question mark that ends something: not the one inside `?page=`.
_QUESTION = re.compile(r'\?(?=$|[\s"\')\]\u201d])')
_SENTENCE_END = re.compile(r'(?<=[.!])\s+|\n')
_FENCE = re.compile(r'\s*(`{3,}|~{3,})')
_DASH = '[-\u2013\u2014]'  # ascii-ok
# What follows a label written as a plain word: a colon, or a dash with a space before it.
_SEPARATOR = rf'(?:[ \t]*:|[ \t]+{_DASH}(?=\s|$))'


def _panel_root() -> str:
    data = os.environ.get('XDG_DATA_HOME') or '~/.local/share'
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
    },
    'full_decisions': 3,
    'away_hours': 24,
    'closing_report': 'series',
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


# What each key accepts, nested as DEFAULTS is.
_RULES = {
    'fields': _labels,
    'limits': dict.fromkeys(DEFAULTS['limits'], _count),
    'full_decisions': lambda value: type(value) is int and value >= 0,
    'away_hours': lambda value: type(value) in (int, float) and value > 0,
    'closing_report': lambda value: value in ('series', 'asked'),
    'check': lambda value: value in ('on', 'observe', 'off'),
    'panel': {
        'root': lambda value: isinstance(value, str) and value.strip() != '',
        'link': lambda value: isinstance(value, bool),
    },
}


def _config_dir() -> Path:
    return Path(os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude'))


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
        elif isinstance(rule, dict) or not rule(value):
            problems.append(f'{path}: {name} has a value it cannot take, so the default stays.')
        else:
            into[key] = value


def _style_selected(folder: str | os.PathLike | None) -> bool:
    project = Path(os.environ.get('CLAUDE_PROJECT_DIR') or folder or os.curdir) / '.claude'
    files = (project / 'settings.local.json', project / 'settings.json')
    for path in (*files, _config_dir() / 'settings.json'):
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
    path = Path(os.path.expanduser(named)) if named else _config_dir() / 'reader-reports.json'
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


def _shown(lines: list[str]) -> Iterator[str]:
    """Each line, emptied when it is fenced code or a quotation."""
    fence = ''
    for line in lines:
        mark = _FENCE.match(line)
        if fence:
            if mark and mark[1].startswith(fence) and not line[mark.end() :].strip():
                fence = ''
            yield ''
        elif mark and not (mark[1][0] == '`' and '`' in line[mark.end() :]):
            fence = mark[1]
            yield ''
        else:
            yield '' if line.lstrip().startswith('>') else line


def _field_line(settings: dict) -> re.Pattern:
    labels = '|'.join(map(re.escape, settings['fields']))
    # The label is followed by the end of its bold, by a separator, or by the end of its heading.
    closed = rf'(?(bold)[ \t]*(?::|{_DASH})?[ \t]*(?P=bold){_SEPARATOR}?|(?!))'
    heading = rf'(?(head)[ \t]*{_DASH}?[ \t]*$|(?!))'
    return re.compile(
        rf'^ {{0,3}}(?P<head>#{{1,6}}[ \t]+)?(?P<bold>\*\*|__)?(?P<label>{labels})'
        rf'(?:{closed}|{_SEPARATOR}|{heading})'
    )


def _sections(text: str, settings: dict) -> list[tuple[str, list[str]]]:
    """Each field of `text` as (label, lines), the first line being what follows the label."""
    pattern = _field_line(settings)
    lines = text.splitlines()
    sections: list[tuple[str, list[str]]] = []
    for line, shown in zip(lines, _shown(lines), strict=True):
        match = pattern.match(shown)
        if match:
            rest = line[match.end() :]
            # `**Next: run it**` closes its bold after the text, not after the label.
            if match['bold'] and match['bold'] not in line[match.end('label') : match.end()]:
                rest = rest.replace(match['bold'], '', 1)
            sections.append((match['label'], [rest]))
        elif sections:
            sections[-1][1].append(line)
    return sections


def read_fields(text: str, settings: dict) -> list[tuple[str, str]]:
    """The fields of a message as (label, body), in the order found."""
    return [(label, '\n'.join(lines).strip()) for label, lines in _sections(text, settings)]


def has_form(text: str, settings: dict) -> bool:
    """True with three different labels, or two when the style is selected: two alone are
    ordinary prose, such as the Decisions and Next of meeting notes."""
    found = {label for label, _ in _sections(text, settings)}
    return len(found) >= (2 if settings.get('style_selected') else 3)


def faults(text: str, settings: dict) -> list[tuple[str, str]]:
    """(kind, label) for what a message that has the form gets wrong: `missing`, `repeated`
    or `order`. A repeated label is left out of the order."""
    if not has_form(text, settings):
        return []
    order = settings['fields']
    found = [label for label, _ in _sections(text, settings)]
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


def _items(lines: list[str]) -> Iterator[str]:
    """The text of each top-level numbered item of a field. A number indented under another
    is one of its options, not an item."""
    lines = list(_shown(lines))
    starts = {n: match for n, line in enumerate(lines) if (match := _ITEM.match(line))}
    if not starts:
        return
    base = min(len(match[1]) for match in starts.values())
    item: list[str] | None = None
    blank = False
    for number, line in enumerate(lines):
        start = starts.get(number)
        if start and len(start[1]) <= base + 1:
            if item:
                yield '\n'.join(item)
            item = [line[start.end() :]]
        elif not line.strip():
            blank = True
            continue
        elif item:
            # The item ends where the list does: at an unindented paragraph, bullet or
            # heading, and at one of the exact lines, which stands by itself.
            unindented = len(line) - len(line.lstrip()) <= base
            if _EXACT.match(_bare(line)) or (unindented and (blank or _BLOCK.match(line))):
                yield '\n'.join(item)
                item = None
            else:
                item.append(line.strip())
        blank = False
    if item:
        yield '\n'.join(item)


def _bare(text: str) -> str:
    return text.replace('**', '').strip()


def numbered_decisions(text: str, settings: dict) -> list[str]:
    """The titles of the numbered items of the second field that are new decisions: up to the
    first question mark, or the first sentence when there is none."""
    titles = []
    for label, lines in _sections(text, settings):
        if label != settings['fields'][1]:
            continue
        for item in map(_bare, _items(lines)):
            if not item or _EXACT.match(item):
                continue
            question = _QUESTION.search(item)
            title = item[: question.end()] if question else _SENTENCE_END.split(item, maxsplit=1)[0]
            titles.append(' '.join(title.split()))
    return titles
