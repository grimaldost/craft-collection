"""One panel per program: a long piece of work, in one repository or several.

    panel.py open NAME --title T --folder DIR ... [--lang en|pt] [--source FILE] [--also]
    panel.py ask NAME --from FILE --by WHO
    panel.py answer NAME N --from FILE --by WHO
    panel.py withdraw NAME N --reason R --by WHO
    panel.py reopen NAME [N] --reason R --by WHO   without N, a panel that closed
    panel.py folder NAME add|remove DIR [--also]
    panel.py show [NAME]
    panel.py page NAME                after an edit of panel.md
    panel.py sent NAME IDENTIFIER LINK
    panel.py source NAME FILE|none [--reason R --by WHO | --moved --by WHO]
    panel.py close NAME
    panel.py session-start            the SessionStart hook: its payload on stdin

A panel is a folder `<panel.root>/<name>/`: panel.json (written only here, under a lock),
panel.md (the sections, edited by the sessions), index.html (the page) and reports/.

open, ask, answer, withdraw, reopen, source and close render the page too and print what
`page` prints: its path and identifier, whether to send it, and the sections still empty.
When only that fails the change is recorded, the exit is 0 and the line says why; open
alone fails with it and leaves no panel.

A folder has to exist, and one that another open panel covers needs --also. ask refuses a
question with the words of an open one. `source NAME FILE --moved` closes the open questions
of the panel as moved to that register, and is refused while it lacks one; without --moved
they stop it. A register with a question that waits is not left, for none or for a file that
does not have the question; --reason and --by, together, leave it all the same. Each register
left is kept in the record. One in a linked worktree is recorded by its place in the main
checkout, when it is there too.

Exit 0 when done, 1 when the state refuses it, 2 on a wrong call, a bad input file, or a
file that cannot be read, parsed, locked or written. For the hooks, `covering` and
`unreadable` only read.
"""

from __future__ import annotations

import argparse
import contextlib
import errno
import hashlib
import html
import json
import os
import re
import shutil
import sys
import time
import uuid
from collections import defaultdict
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_form

WAIT_S = 5.0
_NAME = re.compile(r'[a-z0-9-]{1,40}')
_NOT_A_NAME = 'reports'  # <panel.root>/reports/ holds the reports that have no panel
_REQUIRED = ('name', 'context', 'recommendation', 'if_it_waits')
_OPTIONAL = ('deadline', 'risk', 'blocks', 'where')
# `moved` is the register a question went to, or None; the question is then `withdrawn`.
_CLOSING = ('state', 'answer', 'reason', 'moved', 'closed_by', 'closed_session', 'closed_at')
_ENTRY = {'n', 'by', 'session', 'at', 'question', 'history', *_CLOSING}
_PANEL = {
    'title',
    'lang',
    'folders',
    'source',
    'link',
    'closed',  # when, or None while it is open
    'history',  # what was undone of the panel itself, and the registers it left
    'questions',
    'sent',
}
_STATES = ('open', 'answered', 'withdrawn')
SESSION_ENV = 'CLAUDE_CODE_SESSION_ID'  # what the harness gives a command; `session_id` of a hook


class PanelError(Exception):
    code = 2  # a wrong call, a bad input file, or a file that cannot be used


class RefusedError(PanelError):
    code = 1  # the state says no


# ---------------------------------------------------------------- folders


def _first_line(path: Path) -> str:
    return path.read_text(encoding='utf-8').partition('\n')[0].strip()


def _main_checkout(folder: str) -> str:
    """`folder`, or its place in the main checkout when it lies in a linked git worktree.
    This is the reading of `anchor_inject.linked_folder`, repeated here: importing that
    script costs 60 to 90 ms when no bytecode is cached, at every run of a hook."""
    try:
        here = Path(folder)
        root = next((p for p in (here, *here.parents) if os.path.lexists(p / '.git')), None)
        if root is None or not (root / '.git').is_file():
            return folder
        key, _, gitdir = _first_line(root / '.git').partition(':')
        if key != 'gitdir' or not gitdir.strip():
            return folder
        admin = root / gitdir.strip()
        back = _first_line(admin / 'commondir')
        common = Path(os.path.normpath(admin / back))
        if not back or common.name != '.git' or not common.is_dir():
            return folder
        return str(common.parent / here.relative_to(root))
    except (OSError, ValueError):
        return folder


def _key(folder: str | os.PathLike) -> str:
    """What two paths of one folder have in common."""
    real = os.path.realpath(_main_checkout(os.path.realpath(folder)))
    return os.path.normcase(real).casefold() if sys.platform == 'darwin' else os.path.normcase(real)


def _root(settings: dict) -> Path:
    return Path(os.path.abspath(settings['panel']['root']))


# ---------------------------------------------------------------- reading


def _read_text(path: Path, deadline: float | None = None) -> str:
    # Windows refuses an open for the instant in which the file is being replaced.
    deadline = deadline or time.monotonic() + 1
    while True:
        try:
            return path.read_text(encoding='utf-8-sig')
        except PermissionError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.01)


def _input(path: str | Path) -> str:
    try:
        return _read_text(Path(path))
    except (OSError, ValueError) as error:
        raise PanelError(f'{path} cannot be read: {error}') from None


def _expect(good: bool, key: str) -> None:
    if not good:
        raise PanelError(f'{key} is not as expected')


def _has(value: object, keys: set, what: str, at: str = '') -> None:
    if not isinstance(value, dict):
        raise PanelError(f'{what} is not a JSON object')
    for key in sorted(keys - set(value)):
        raise PanelError(f'{at}{key} is missing')


def _check_strings(value: dict, keys: tuple, at: str = '', none: bool = False) -> None:
    for key in keys:
        found = value.get(key)
        _expect(isinstance(found, str) or (none and found is None), at + key)


def _said(entry: dict) -> str:
    """The key that holds what closed a question."""
    return 'answer' if entry['state'] == 'answered' else 'reason'


def _check_entry(entry: object, what: str) -> None:
    at = f'{what}.'
    _has(entry, _ENTRY, what, at)
    _expect(entry['state'] in _STATES, f'{at}state')
    _expect(type(entry['n']) is int, f'{at}n')
    _check_strings(entry, ('at',), at)
    _check_strings(entry, ('session', 'closed_session', 'moved'), at, none=True)
    _expect(entry['moved'] is None or entry['state'] == 'withdrawn', f'{at}moved')
    if entry['state'] != 'open':
        _check_strings(entry, ('closed_at', _said(entry)), at)
    _expect(isinstance(entry['history'], list), f'{at}history')
    for n, undone in enumerate(entry['history']):
        inside = f'{at}history[{n}]'
        _has(undone, {'state'}, inside, f'{inside}.')
        _expect(undone['state'] in _STATES[1:], f'{inside}.state')
        read = ('closed_at', _said(undone), 'reopened_at', 'reopen_reason')
        _check_strings(undone, read, f'{inside}.')
    _check_question(entry['question'], f'{at}question')


def _check_panel(data: object) -> None:
    """Refuse a panel.json with a value that the commands or the page could not read."""
    _has(data, {'version', *_PANEL}, 'the file')
    _expect(data['version'] == 1, 'version')
    _check_strings(data, ('title', 'lang'))
    _check_strings(data, ('source', 'link', 'closed'), none=True)
    for key in ('folders', 'history', 'questions'):
        _expect(isinstance(data[key], list), key)
    for n, folder in enumerate(data['folders']):
        _expect(isinstance(folder, str) and '\0' not in folder, f'folders[{n}]')
    if data['sent'] is not None:
        _has(data['sent'], {'id'}, 'sent', 'sent.')
        _check_strings(data['sent'], ('id',), 'sent.')
    seen = set()
    for n, entry in enumerate(data['questions']):
        _check_entry(entry, f'questions[{n}]')
        _expect(entry['n'] not in seen, f'questions[{n}].n, the number of another question,')
        seen.add(entry['n'])


def _is_closed(folder: Path) -> bool:
    """Whether the folder of a panel is closed to us, and not only one file held in it."""
    try:
        os.close(os.open(folder / 'panel.lock', os.O_RDWR))
    except PermissionError:
        return True
    except OSError:
        return False
    return False


def _load(folder: Path, deadline: float | None = None) -> dict:
    path = folder / 'panel.json'
    try:
        data = json.loads(_read_text(path, deadline))
        json.dumps(data, ensure_ascii=False).encode('utf-8')  # no lone surrogate to show
        _check_panel(data)
    except OSError as error:
        if isinstance(error, PermissionError) and _is_closed(folder):
            raise _cannot_write(path, error) from None
        raise PanelError(
            f'{path} cannot be read ({error}); if another program holds it, run the command again'
        ) from None
    except (ValueError, RecursionError, PanelError) as error:
        wrong = 'a lone surrogate in a text' if isinstance(error, UnicodeEncodeError) else error
        raise PanelError(
            f'{path} cannot be read as a panel: {wrong}; no command writes it while it is so: '
            'repair it, or restore an older copy'
        ) from None
    return data


def _lost(folder: Path) -> str:
    return f'{folder / "panel.json"} is lost; restore it, no empty one is created'


def _born(folder: Path) -> tuple[int, str]:
    # The lock file is made with the panel and never written, so its time is the panel's age.
    try:
        return (folder / 'panel.lock').stat().st_mtime_ns, folder.name
    except OSError:
        return 0, folder.name


def _scan(settings: dict) -> tuple[list[tuple[Path, dict]], list[tuple[str, str]]]:
    """Every panel that can be read, oldest first, and of each that cannot its panel.json and
    what is wrong with it."""
    root = _root(settings)
    try:
        folders = sorted(root.iterdir())
    except (FileNotFoundError, NotADirectoryError):
        return [], []
    except OSError as error:
        return [], [(str(root), f'{root} cannot be read: {error}')]
    found, lost = [], []
    deadline = time.monotonic() + 1  # one wait for all, so a hook is never held long
    for folder in folders:
        if not _NAME.fullmatch(folder.name) or folder.name == _NOT_A_NAME:
            continue
        path = folder / 'panel.json'
        if not os.path.lexists(path):
            if os.path.lexists(folder / 'panel.md'):
                lost.append((str(path), _lost(folder)))
            continue
        try:
            found.append((folder, _load(folder, deadline)))
        except PanelError as error:
            lost.append((str(path), str(error)))
    return sorted(found, key=lambda each: _born(each[0])), lost


def covering(
    cwd: str | os.PathLike,
    settings: dict,
    since: float | None = None,
    session: str | None = None,
) -> list[dict]:
    """The open panels that cover `cwd`, oldest first: panel.json plus `name` and `dir`. With
    `since`, an instant, also the closed ones written after it. With `session`, also those of
    other folders that hold a question of it, marked `elsewhere`."""
    try:
        here = _key(cwd)
        found = []
        for folder, panel in _scan(settings)[0]:
            if panel['closed'] and (since is None or _written(folder) < since):
                continue
            covers = any(
                here == key or here.startswith(os.path.join(key, ''))
                for key in map(_key, panel['folders'])
            )
            each = {**panel, 'name': folder.name, 'dir': str(folder)}
            if covers:
                found.append(each)
            elif session and any(q['session'] == session for q in panel['questions']):
                found.append({**each, 'elsewhere': True})
        return found
    except Exception:  # a hook asks: no answer is better than a traceback
        return []


def _written(folder: Path) -> float:
    return (folder / 'panel.json').stat().st_mtime


def unreadable(settings: dict) -> list[str]:
    """The panel.json of each panel that is lost or cannot be read."""
    try:
        return [path for path, _ in _scan(settings)[1]]
    except Exception:
        return []


def _find(settings: dict, name: str) -> Path:
    _check_name(name)
    folder = _root(settings) / name
    if os.path.lexists(folder / 'panel.json'):
        return folder
    if os.path.lexists(folder / 'panel.md'):
        raise PanelError(_lost(folder))
    raise PanelError(f'there is no panel {name} in {folder.parent}')


def _check_name(name: str) -> None:
    if not _NAME.fullmatch(name) or name == _NOT_A_NAME:
        raise PanelError(
            f'{name!r} is not a panel name: 1 to 40 of a-z, 0-9 and "-", and not "{_NOT_A_NAME}"'
        )


# ---------------------------------------------------------------- writing


AGAIN = 'run the command again'
_CLOSED = 'the panel is closed; `reopen NAME`, without a number, opens it again'


def _read_only(path: Path) -> bool:
    """Whether Windows refuses to replace or open `path` for the mark on it. Elsewhere the mode
    of a file does not keep it from being replaced."""
    return os.name == 'nt' and path.exists() and not os.access(path, os.W_OK)


def _cannot_write(
    path: Path, error: Exception, again: str = AGAIN, replacing: bool = False
) -> PanelError:
    """Why `path` was not written, and what to do. Windows answers "access denied" for a file
    in use and for a folder that is closed to us, so the step that failed tells them apart: a
    file could be made in the folder, and only the old one could not be replaced."""
    text = f'{path} cannot be written ({error}): '
    if getattr(error, 'errno', None) in (errno.ENOSPC, getattr(errno, 'EDQUOT', None)):
        text += f'the disk is full; free space, then {again}'
    elif isinstance(error, PermissionError) and _read_only(path):
        text += f'the file is marked read-only; take the mark off, then {again}'
    elif replacing and isinstance(error, PermissionError):
        text += f'another program holds it open; {again}'
    elif isinstance(error, OSError) and not replacing:
        text += (
            f'the folder {path.parent} does not let itself be written; the setting panel.root '
            'names another for new panels, and the panels that exist stay where they are'
        )
    else:
        text += again
    return PanelError(text)


def _lock(descriptor: int, take: bool) -> None:
    if os.name == 'nt':
        import msvcrt

        msvcrt.locking(descriptor, msvcrt.LK_NBLCK if take else msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB if take else fcntl.LOCK_UN)


@contextlib.contextmanager
def _locked(folder: Path, name: str = 'panel.lock') -> Iterator[float]:
    """The operating system's lock on `folder / name`, which it releases when the process
    dies. Yields the time by which the whole write has to be over."""
    path, deadline = folder / name, time.monotonic() + WAIT_S
    try:
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT)
    except OSError as error:
        raise _cannot_write(path, error) from None
    try:
        while True:
            try:
                _lock(descriptor, True)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise PanelError(f'{path} is still held by another command; {AGAIN}') from None
                time.sleep(0.02)
        try:
            yield deadline
        finally:
            _lock(descriptor, False)
    finally:
        os.close(descriptor)


def _replace(source: Path, target: Path, deadline: float) -> None:
    # Windows does not replace a file that a reader holds open.
    while True:
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if time.monotonic() >= deadline or _read_only(target):
                raise
            time.sleep(0.02)


def _save(path: Path, text: str) -> None:
    """Write `text` and wait until the disk has it."""
    with open(path, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())


def _write(path: Path, text: str, deadline: float, again: str = AGAIN) -> None:
    temp = path.with_name(f'{path.name}.{uuid.uuid4().hex}.tmp')
    replacing = False
    try:
        _save(temp, text)
        replacing = True
        _replace(temp, path, deadline)
    except (OSError, ValueError) as error:
        raise _cannot_write(path, error, again, replacing) from None
    finally:
        with contextlib.suppress(OSError):
            temp.unlink()


def _dump(panel: dict) -> str:
    return json.dumps(panel, ensure_ascii=False, indent=2) + '\n'


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


@contextlib.contextmanager
def _changing(folder: Path, settings: dict | None = None) -> Iterator[tuple[dict, list[str]]]:
    """The panel to change, written back when the block ends without a refusal. With `settings`
    the page follows under the same lock, and the list holds what to print of it."""
    lines: list[str] = []
    with _locked(folder) as deadline:
        panel = _load(folder)
        yield panel, lines
        _write(folder / 'panel.json', _dump(panel), deadline)
        if settings is None:
            return
        try:
            lines += _render(folder, panel, settings, deadline)
        except Exception as error:
            # The change is on the disk: whatever fails now, the command did what it was for,
            # and a failure would have it run again.
            why = str(error) if isinstance(error, PanelError) else repr(error)
            line = f'page {folder.name}: not rendered: {why}. The change itself is recorded'
            lines.append(line if 'run: ' in why else f'{line}; then run: page {folder.name}')


# ---------------------------------------------------------------- questions


def _text(value: object) -> bool:
    return isinstance(value, str) and value.strip() != ''


def _given(value: str, what: str) -> str:
    if not _text(value):
        raise PanelError(f'{what} may not be blank')
    return value.strip()


def _keys(value: object, required: tuple, optional: tuple, what: str) -> None:
    if not isinstance(value, dict):
        raise PanelError(f'{what} is not a JSON object')
    for key in value:
        if key not in required and key not in optional:
            raise PanelError(f'{what} has the unknown key {key!r}')
    for key in required:
        if key not in value:
            raise PanelError(f'{what} has no {key}')


def _texts(value: dict, keys: tuple, what: str) -> None:
    for key in keys:
        if key in value and not _text(value[key]):
            raise PanelError(f'{what}: {key} has to be a string that is not blank')


def _check_question(question: object, what: str) -> None:
    _keys(question, _REQUIRED, ('options', *_OPTIONAL), what)
    _texts(question, ('name', 'context', 'if_it_waits', *_OPTIONAL), what)
    if len(question['name']) > 160:
        raise PanelError(f'{what}: name is longer than 160 characters')
    labels = []
    if 'options' in question:
        options = question['options']
        if not isinstance(options, list) or len(options) < 2:
            raise PanelError(f'{what}: options has to be a list of two or more')
        for option in options:
            _keys(option, ('label', 'text'), (), f'{what}: an option')
            _texts(option, ('label', 'text'), f'{what}: an option')
            labels.append(option['label'])
        if 'none' in labels:
            raise PanelError(f'{what}: "none" is what a recommendation says, not a label')
        if len(set(labels)) != len(labels):
            raise PanelError(f'{what}: two options have one label')
    recommendation = question['recommendation']
    _keys(recommendation, ('option', 'reason'), (), f'{what}: recommendation')
    _texts(recommendation, ('option', 'reason'), f'{what}: recommendation')
    if recommendation['option'] not in (*labels, 'none'):
        raise PanelError(f'{what}: recommendation.option is neither a label nor "none"')


def _read_question(path: str) -> dict:
    try:
        question = json.loads(_input(path))
        # A lone surrogate is valid JSON and cannot be written.
        json.dumps(question, ensure_ascii=False).encode('utf-8')
    except (ValueError, RecursionError) as error:
        raise PanelError(f'{path} is not a question: {error}') from None
    if isinstance(question, dict) and isinstance(question.get('name'), str):
        # The number is of the message that puts it: another message has another.
        question['name'] = report_form.unnumbered(question['name'])
    _check_question(question, path)
    return question


def _keeps_questions(panel: dict) -> None:
    if panel['source'] is not None:
        raise PanelError(f'this panel keeps no questions of its own: they are in {panel["source"]}')
    if panel['closed']:
        raise RefusedError(_CLOSED)


def _entry(panel: dict, number: int, is_open: bool) -> dict:
    entry = next((q for q in panel['questions'] if q['n'] == number), None)
    if entry is None:
        raise RefusedError(f'question {number} does not exist')
    if (entry['state'] == 'open') != is_open:
        raise RefusedError(f'question {number} is already {entry["state"]}')
    return entry


def _session() -> str | None:
    """The session that runs this command, so that an answer goes to the one that asked."""
    return os.environ.get(SESSION_ENV) or None


def _name_of(entry: dict) -> str:
    return ' '.join(entry['question']['name'].split())


def _open_questions(panel: dict) -> list[dict]:
    return [q for q in panel['questions'] if q['state'] == 'open']


# ---------------------------------------------------------------- page

# Level-2 headings of panel.md as `open` writes them, and the fixed strings of the page.
_PAGE_TEXT = {
    'en': {
        'sections': (
            'What it is',
            'Under way',
            'What changed',
            'Reports and documents',
            'Glossary',
        ),
        'day': '%Y-%m-%d',
        'moment': '%Y-%m-%d %H:%M',
        'closed': 'Closed on',
        'rendered': 'Rendered',
        'hours': '{n} hours old, it may be behind',
        'days': '{n} days old, it may be behind',
        'waiting': 'Waiting for you',
        'nothing': 'Nothing is waiting for you.',
        'decided': 'What you already decided',
        'withdrawn': 'Withdrawn, no need of you',
        'empty': 'Nothing is written yet.',
        'missing': 'Missing from this page: {}. Neither the register nor the panel has them.',
        'answered': 'Answered before',
        'taken_off': 'Withdrawn before',
        'reopened': 'Opened again',
        'since': 'Open since',
        'options': 'Options',
        'recommendation': 'Recommendation',
        'none': 'No recommendation',
        'if_it_waits': 'If it waits',
        'deadline': 'Deadline',
        'risk': 'Risk',
        'blocks': 'Blocks',
        'where': 'Where to answer',
        'reason': 'Reason',
        'moved': 'moved to {}',
    },
    'pt': {
        'sections': (
            'O que \u00e9',  # ascii-ok
            'Em andamento',
            'O que mudou',
            'Relat\u00f3rios e documentos',  # ascii-ok
            'Gloss\u00e1rio',  # ascii-ok
        ),
        'day': '%d/%m/%Y',
        'moment': '%d/%m/%Y, %H:%M',
        'closed': 'Encerrado em',
        'rendered': 'Gerada em',
        'hours': 'feita h\u00e1 {n} horas, pode estar atrasada',  # ascii-ok
        'days': 'feita h\u00e1 {n} dias, pode estar atrasada',  # ascii-ok
        'waiting': 'Esperam por voc\u00ea',  # ascii-ok
        'nothing': 'Nada espera por voc\u00ea.',  # ascii-ok
        'decided': 'O que voc\u00ea j\u00e1 decidiu',  # ascii-ok
        'withdrawn': 'Retiradas, sem precisar de voc\u00ea',  # ascii-ok
        'empty': 'Nada escrito ainda.',
        'missing': (
            'Faltam nesta p\u00e1gina: {}. '  # ascii-ok
            'Nem o registro nem o painel t\u00eam essas partes.'  # ascii-ok
        ),
        'answered': 'Respondida antes',
        'taken_off': 'Retirada antes',
        'reopened': 'Aberta de novo',
        'since': 'Aberta em',
        'options': 'Op\u00e7\u00f5es',  # ascii-ok
        'recommendation': 'Recomenda\u00e7\u00e3o',  # ascii-ok
        'none': 'Sem recomenda\u00e7\u00e3o',  # ascii-ok
        'if_it_waits': 'Se esperar',
        'deadline': 'Prazo',
        'risk': 'Risco',
        'blocks': 'Bloqueia',
        'where': 'Onde responder',
        'reason': 'Motivo',
        'moved': 'passou para {}',
    },
}

_CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#10191e);--ink:light-dark(#121212,#e8eef1);
--mute:light-dark(#55636b,#9fb0b9);--line:light-dark(#d5dde1,#2b3a42);--card:light-dark(#f1f5f7,#18242b)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,"Segoe UI",sans-serif;
overflow-x:clip;overflow-wrap:anywhere}
main{max-width:980px;margin:auto;padding:24px 16px 64px}h1{font-size:30px;line-height:1.1;margin:0 0 4px}
.when,.mute{color:var(--mute)}.when{margin:0 0 16px}
nav{display:flex;flex-wrap:wrap;gap:4px 16px;border-block:1px solid var(--line);padding:8px 0}
nav{margin-bottom:16px}nav a{padding:6px 0}ul+h3{margin-top:20px}h2{font-size:22px;margin:36px 0 10px}h3{font-size:17px;margin:0 0 6px}
a{color:inherit;text-underline-offset:3px}
section.ask{background:var(--card);border-radius:8px;padding:14px 16px;margin:12px 0}
section.ask p{margin:0 0 8px}ul{margin:0;padding-left:20px}.text{white-space:pre-wrap}
table{border-collapse:collapse;width:100%}
th,td{text-align:start;vertical-align:top;padding:9px 12px 9px 0;border-bottom:1px solid var(--line)}
th{color:var(--mute);font-weight:500}td:first-child{font-weight:600}
@media(max-width:640px){thead{display:none}tr{display:block;padding:10px 0;border-bottom:1px solid var(--line)}
td{display:block;border:0;padding:2px 0}td:not(:first-child)::before{content:attr(data-l) ": ";color:var(--mute)}
.two td::before{content:none!important}}"""

# Says beside the date how old the page is, once that passes a day.
_SCRIPT = """(function(){var t=document.getElementById('rendered');
var h=(Date.now()-Date.parse(t.getAttribute('datetime')))/36e5;
if(h>24){var s=h<48?t.dataset.hours:t.dataset.days;
t.insertAdjacentText('afterend',' ('+s.replace('{n}',Math.floor(h<48?h:h/24))+')')}})()"""

_INLINE = re.compile(
    r'`([^`]+)`|\[([^\[\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)|\*\*(?=\S)(.+?)(?<=\S)\*\*'
)
_HEADING = re.compile(r'(#{2,3})[ \t]+(.+)')
_BULLET = re.compile(r'[-*+][ \t]+(.*)')
_AS_TEXT = re.compile(r'\s|>|#|\d+[.)]\s|\|')  # what starts a block that is shown as it is
_CELL_EDGE = re.compile(r'(?<!\\)\|')
_INNER = re.compile(r'([ \t]+)[-*+][ \t]+(.*)')
# A list item that opens with a question's number or code and a colon, and then its text.
_NAMED = re.compile(
    r'(?:\*\*|__|`)?([^\W_](?:[\w.-]*[^\W_])?)(?:\*\*|__|`)?[ \t]*:(?:\*\*|__|`)?(?=\s|$)[ \t]*(.*)'
)
_WRAP = r'[*_`\[]*'
_DATE = r'(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?:/\d{2,4})?)(?:[ T]\d{1,2}:\d{2})?'
# What may stand before the code that an item or a heading opens with.
_DATED = rf'{_WRAP}(?:{_DATE}[*_`\])]*\s*(?:[-\u2013\u2014:,|\u00b7]\s*)?{_WRAP})?'
# A code, as `PARSE-D5`, or `Q7` when it ends the line or a mark follows it.
_CODED = re.compile(
    rf'{_DATED}(?:[A-Z][A-Z0-9]*(?:-[A-Z]*\d+)+(?!\w)|'
    rf'[A-Z]{{1,4}}\d+(?=[*_`\])]*\s*(?:[-\u2013\u2014:.|]|$)))'
)
_MARKER = re.compile(r'\s*(?:[-*+]|\d+[.)])\s')
# What a register puts before a heading to say which part of the page it opens.
_SECTION_MARK = re.compile(r'<!--\s*[\w-]+:section\s+([\w-]+)\s*-->')


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _https(link: str) -> bool:
    try:
        parts = urlsplit(link)
    except ValueError:
        return False
    return parts.scheme == 'https' and bool(parts.netloc) and not re.search(r'\s', link)


def _linkable(url: str) -> bool:
    if _https(url):
        return True
    path = url.removeprefix('./')
    # A browser reads %2e as a dot and a backslash as a slash.
    return (
        path.startswith('reports/')
        and '\\' not in path
        and '..' not in path.lower().replace('%2e', '.').split('/')
    )


def _inline(text: str) -> str:
    out, end = [], 0
    for match in _INLINE.finditer(text):
        out.append(_esc(text[end : match.start()]))
        code, label, url, bold = match.groups()
        if code is not None:
            out.append(f'<code>{_esc(code)}</code>')
        elif bold is not None:
            out.append(f'<strong>{_inline(bold)}</strong>')
        elif _linkable(url):
            out.append(f'<a href="{_esc(url)}">{_inline(label)}</a>')
        else:
            out.append(_esc(match[0]))
        end = match.end()
    return ''.join(out) + _esc(text[end:])


def _fenced(lines: list[str]) -> list[bool]:
    """For each line, whether it belongs to a fenced block, as a message is read."""
    return [kept is not None for kept in report_form.fence_lines(lines)]


def _is_table(lines: list[str], at: int) -> bool:
    if not lines[at].startswith('|') or at + 1 >= len(lines):
        return False
    rule = lines[at + 1].strip()
    return rule.startswith('|') and '-' in rule and set(rule) <= set('|-: ')


def _cells(row: str) -> list[str]:
    cells = _CELL_EDGE.split(row.strip())[1:]
    if cells and not cells[-1]:
        cells.pop()
    return [cell.strip().replace('\\|', '|') for cell in cells]


def _table(rows: list[str]) -> str:
    head = _cells(rows[0])
    labels = [_esc(cell.replace('**', '').replace('`', '')) for cell in head]
    body = ''.join(
        '<tr>'
        + ''.join(
            f'<td data-l="{labels[n] if n < len(labels) else ""}">{_inline(cell)}</td>'
            for n, cell in enumerate(_cells(row))
        )
        + '</tr>'
        for row in rows[2:]
    )
    heads = ''.join(f'<th>{_inline(cell)}</th>' for cell in head)
    two = ' class="two"' if len(head) == 2 else ''
    return f'<table{two}><thead><tr>{heads}</tr></thead><tbody>{body}</tbody></table>'


def _list(lines: list[str], fenced: list[bool], at: int, inside: dict) -> tuple[str, int]:
    """The list that starts at `at`, with one level of items inside an item, and where it
    ends. `inside` has, by the line of an item, the notes that go after what it holds."""
    items: list[list] = []
    depth = 0  # the indent of the items inside the current item
    while at < len(lines) and not fenced[at]:
        line = lines[at]
        if not line.strip():
            ahead = next((n for n in range(at, len(lines)) if lines[n].strip()), None)
            if ahead is None or not _INNER.match(lines[ahead]):
                break
            at = ahead
            continue
        inner = _INNER.match(line)
        if bullet := _BULLET.match(line):
            items.append([bullet[1], [], at])
            depth = 0
        elif inner and len(inner[1]) <= (depth or len(inner[1])) + 1:
            depth = depth or len(inner[1])
            items[-1][1].append(inner[2])
        elif line[0].isspace() and not _MARKER.match(line):
            under = items[-1][1]
            if under:
                under[-1] += f' {line.strip()}'
            else:
                items[-1][0] += f' {line.strip()}'
        else:
            break
        at += 1
    out = []
    for text, under, start in items:
        below = ''.join(f'<li>{_inline(each)}</li>' for each in under) + inside.get(start, '')
        out.append(f'<li>{_inline(text)}{f"<ul>{below}</ul>" if below else ""}</li>')
    return f'<ul>{"".join(out)}</ul>', at


def _markdown(lines: list[str], inside: dict | None = None, ahead: dict | None = None) -> str:
    """Headings of level 2 and 3, paragraphs, lists and pipe tables; bold, inline code and
    links inside them. Anything else is shown as the text it is. `inside` goes to the lists;
    `ahead` has, by line, the notes to show before what starts there."""
    inside, ahead = inside or {}, ahead or {}
    out: list[str] = []
    fenced = list(_fenced(lines))

    def starts_block(at: int) -> bool:
        line = lines[at]
        return (
            not line.strip()
            or fenced[at]
            or bool(_HEADING.match(line) or _BULLET.match(line))
            or _is_table(lines, at)
        )

    at = 0
    while at < len(lines):
        if at in ahead:
            out.append(f'<ul>{ahead[at]}</ul>')
        line, start = lines[at], at
        at += 1
        if fenced[start]:
            while at < len(lines) and fenced[at]:
                at += 1
            out.append(f'<p class="text">{_esc(chr(10).join(lines[start:at]))}</p>')
        elif not line.strip():
            continue
        elif heading := _HEADING.match(line):
            level = len(heading[1])
            out.append(f'<h{level}>{_inline(heading[2].strip())}</h{level}>')
        elif _is_table(lines, start):
            while at < len(lines) and lines[at].startswith('|'):
                at += 1
            out.append(_table(lines[start:at]))
        elif _BULLET.match(line):
            listed, at = _list(lines, fenced, start, inside)
            out.append(listed)
        elif _AS_TEXT.match(line):
            while at < len(lines) and not starts_block(at):
                at += 1
            out.append(f'<p class="text">{_inline(chr(10).join(lines[start:at]))}</p>')
        else:
            while at < len(lines) and not starts_block(at) and not _AS_TEXT.match(lines[at]):
                at += 1
            out.append(f'<p>{_inline(" ".join(each.strip() for each in lines[start:at]))}</p>')
    if len(lines) in ahead:
        out.append(f'<ul>{ahead[len(lines)]}</ul>')
    return '\n'.join(out)


def _split_sections(lines: list[str]) -> tuple[list[str], list[tuple[str, list[str], str | None]]]:
    """The lines before the first level-2 heading, and each section as (heading, lines,
    mark): the part a register's comment before the heading says it opens. Those comments
    are left out of what is shown."""
    before: list[str] = []
    sections: list[tuple[str, list[str], str | None]] = []
    mark = None
    for line, fenced in zip(lines, _fenced(lines), strict=True):
        if not fenced and (comment := _SECTION_MARK.fullmatch(line.strip())):
            mark = comment[1]
            continue
        heading = None if fenced else _HEADING.match(line)
        if heading and len(heading[1]) == 2:
            sections.append((heading[2].strip(), [], mark))
        else:
            (sections[-1][1] if sections else before).append(line)
        if line.strip():
            mark = None
    return before, sections


def _after_title(text: str) -> list[str]:
    lines = text.splitlines()
    first = next(
        (
            n
            for n, line in enumerate(lines)
            if line.strip() and not _SECTION_MARK.fullmatch(line.strip())
        ),
        None,
    )
    if first is not None and lines[first].startswith('# '):
        return lines[first + 1 :]
    return lines


def _part_names(words: dict) -> dict[str, str]:
    """The parts a source is looked through for, by the word of a mark, in page order. What
    waits for the reader is the source's to show."""
    what, now, changed, reports, legend = words['sections']
    return {
        'what': what,
        'now': now,
        'decided': words['decided'],
        'changed': changed,
        'reports': reports,
        'legend': legend,
    }


def _parts_of(heading: str, mark: str | None) -> set[str]:
    """The mark alone says it, when there is one; else the title, in either language."""
    if mark is not None:
        return {mark}
    title = heading.lstrip('*_ ').casefold()
    names = [
        (part, name)
        for words in _PAGE_TEXT.values()
        for part, name in (('waiting', words['waiting']), *_part_names(words).items())
    ]
    return {
        part
        for part, name in (*names, ('now', 'Now'), ('now', 'Agora'))
        if re.match(rf'{re.escape(name.casefold())}(?!\w)', title)
    }


def _missing_in(source: str, panel: dict) -> list[str]:
    """The questions of the panel, whatever their state, that the text `source` lacks."""
    return report_form.questions_missing(
        source, [q['question']['name'] for q in panel['questions']]
    )


def _on_page(panel: dict, source: str | None) -> list[dict]:
    """The questions of the panel without those that moved and are in the text `source` of the
    register it shows: the one they moved to, whatever their words are there now, or another
    that has them."""
    if source is None:
        return panel['questions']
    lacks = _missing_in(source, panel)
    shown = _key(panel['source'])
    return [
        q
        for q in panel['questions']
        if q['moved'] is None or (q['question']['name'] in lacks and _key(q['moved']) != shown)
    ]


def _missing(panel: dict, content: tuple[str, str | None]) -> list[str]:
    """The parts that neither the source, panel.md nor panel.json has."""
    text, source = content
    if source is None:
        return []
    written = [s for s in _split_sections(text.splitlines())[1] if any(map(str.strip, s[1]))]
    found = {'decided'} if any(q['state'] != 'open' for q in _on_page(panel, source)) else set()
    for heading, _, mark in (*written, *_split_sections(_after_title(source))[1]):
        found |= _parts_of(heading, mark)
    words = _PAGE_TEXT.get(panel['lang'], _PAGE_TEXT['en'])
    return [name for part, name in _part_names(words).items() if part not in found]


def _not_shown(panel: dict, content: tuple[str, str | None]) -> list[str]:
    missing = _missing(panel, content)
    return [f'not shown: {", ".join(missing)}'] if missing else []


def _empty(panel: dict, content: tuple[str, str | None]) -> list[str]:
    """The line that names the sections of panel.md without a text. With a source `not shown`
    says it, since the source may hold the part; and what panel.json holds is never empty."""
    text, source = content
    if source is not None:
        return []
    names = [
        heading
        for heading, lines, mark in _split_sections(text.splitlines())[1]
        if not any(map(str.strip, lines)) and _part_of(heading, mark) not in ('waiting', 'decided')
    ]
    return [f'empty: {", ".join(names)}'] if names else []


def _part_of(heading: str, mark: str | None) -> str | None:
    known = {'waiting', *_part_names(_PAGE_TEXT['en'])}
    return next(iter(_parts_of(heading, mark) & known), None)


def _listed(lines: list[str]) -> Iterator[tuple[bool, str]]:
    """The first-level list items, the table rows and the paragraphs in `lines`, each by its
    first line, with whether it is a paragraph."""
    fenced = _fenced(lines)
    depth: int | None = None  # the indent of a first-level item, once there is one
    blank, text = False, False  # `text`: the line before is of a paragraph
    rows = range(0)
    for at, line in enumerate(lines):
        indent = len(line) - len(line.lstrip())
        marker = None if fenced[at] else _MARKER.match(line)
        if not line.strip():
            blank = True
            continue
        if not fenced[at] and at >= rows.stop and _is_table(lines, at):
            end = next((n for n in range(at, len(lines)) if lines[n][:1] != '|'), len(lines))
            rows = range(at + 2, end)
        if at in rows:
            yield False, ' | '.join(_cells(line))
        elif at < rows.stop:
            pass  # the head of a table
        elif marker and (depth is None or indent <= depth):
            depth, text = indent, False
            yield False, line[marker.end() :] or line
        elif depth is not None and (indent > depth or not (blank or text)):
            pass  # it belongs to the item above
        elif (blank or not text) and re.search(r'\w', line):
            text = True
            yield True, line
        blank = False


def _is_nothing(line: str) -> bool:
    nothing = (words['nothing'] for words in _PAGE_TEXT.values())
    return any(report_form.same_question(line, each) for each in nothing)


def _ends_asking(line: str) -> bool:
    return re.search(r'\?[\W_]*$', report_form.as_read(line)) is not None


def _asked_in(lines: list[str]) -> list[str]:
    """The questions in the part of a register that waits, by name: its level-3 headings, what
    comes before the first of them, and each paragraph that ends its first line asking. A
    heading with no code and no question mark, over items that have one, only groups them, and
    they are the questions. In a doubt it is a question: one that is named for nothing costs a
    look, one that is not named is lost with the register."""
    fenced = _fenced(lines)
    heads = {
        at: found[2]
        for at, line in enumerate(lines)
        if not fenced[at] and (found := _HEADING.match(line))
    }
    names = []
    for start, end in zip([-1, *heads], [*heads, len(lines)], strict=True):
        head = heads.get(start)
        found = [each for each in _listed(lines[start + 1 : end]) if not _is_nothing(each[1])]
        texts = [line for is_text, line in found if is_text]
        items = [line for is_text, line in found if not is_text]
        asking = [line for line in texts if _ends_asking(line)]
        sure = [line for line in items if _CODED.match(line) or _ends_asking(line)]
        if head is None:
            # Under a question of the text the other items are its details.
            asked = [*(asking or texts[:1]), *(sure if asking else items)]
            names += [line for _, line in found if line in asked]
        elif _CODED.match(head) or '?' in head:
            names += [head, *asking]
        else:
            likely = [line for line in items if line in sure or '?' in line]
            names += [*([] if sure else [head]), *likely, *asking]
    return [report_form._plain(name)[0] for name in names if not _is_nothing(name)]


def _opens(text: str, code: str) -> bool:
    """Whether an item or a heading of a register opens with `code`, whole, after a date or
    not."""
    whole = r'(?![^\W_]|-\w|\.\w|/\d|_[^\W_])'
    return re.match(rf'{_DATED}{re.escape(code)}{whole}', text) is not None


def _chunks(lines: list[str]) -> Iterator[tuple[str | None, list[str], list[str]]]:
    """`lines` in pieces: each list item that names a question as (code, its lines, its
    note), and every other line as (None, the line, nothing)."""
    fenced = _fenced(lines)
    at = 0
    while at < len(lines):
        bullet = None if fenced[at] else _BULLET.match(lines[at])
        named = bullet and _NAMED.match(bullet[1])
        end = at + 1
        if not named:
            yield None, lines[at:end], []
        else:
            while end < len(lines) and (not lines[end].strip() or lines[end][0].isspace()):
                end += 1
            while not lines[end - 1].strip():
                end -= 1
            yield named[1], lines[at:end], [named[2], *lines[at + 1 : end]]
        at = end


def _note(lines: list[str]) -> str:
    """The list item of a note: its text, and its own items one level in."""
    text, under = lines[0], []
    for line in lines[1:]:
        if inner := _INNER.match(line):
            under.append(inner[2])
        elif line.strip() and under:
            under[-1] += f' {line.strip()}'
        elif line.strip():
            text += f' {line.strip()}'
    below = ''.join(f'<li>{_inline(each)}</li>' for each in under)
    return f'<li>{_inline(text.strip())}{f"<ul>{below}</ul>" if below else ""}</li>'


def _put_in_source(code: str, note: str, sections: list, inside: dict, ahead: dict) -> bool:
    """Put `note` in the item, or after the block under the heading, that opens with `code`
    in one of `sections`, each as (its number, its lines)."""
    for number, lines in sections:
        fenced = _fenced(lines)
        heads = [None if fenced[at] else _HEADING.match(line) for at, line in enumerate(lines)]
        for at, line in enumerate(lines):
            bullet = None if fenced[at] else _BULLET.match(line)
            if bullet and _opens(bullet[1], code):
                inside[number][at] += note
                return True
            if heads[at] and _opens(heads[at][2], code):
                end = next((n for n in range(at + 1, len(lines)) if heads[n]), len(lines))
                ahead[number][end] += note
                return True
    return False


def _place(
    lines: list[str], part: str, theirs: list, entries: list, inside: dict, ahead: dict, rows: dict
) -> list[str]:
    """What panel.md says of the part `part` without the items that name a question of that
    part, which are put with their question: in the source, or in its card or row."""
    sections = [(number, each) for number, (_, each, its) in enumerate(theirs) if its == part]
    waiting = part == 'waiting'
    numbers = {str(q['n']): q['n'] for q in entries if (q['state'] == 'open') == waiting}
    kept: list[str] = []
    for code, chunk, said in _chunks(lines):
        if code is None:
            kept += chunk
            continue
        note = _note(said)
        # A number alone is of a question the panel recorded, whatever a line of the source opens with.
        if not code.isdigit() and _put_in_source(code, note, sections, inside, ahead):
            continue
        if code in numbers:
            rows[numbers[code]] += note
        else:
            kept += chunk
    return kept


def _item(label: str, value: str) -> str:
    return f'<li><strong>{label}:</strong> {value}</li>'


def _local(stamp: str, form: str) -> str:
    """A UTC stamp of panel.json in the machine's own time zone, which is the reader's."""
    try:
        return datetime.fromisoformat(stamp.replace('Z', '+00:00')).astimezone().strftime(form)
    except (ValueError, OverflowError, OSError):
        return stamp[:10]


def _undone(entry: dict, words: dict) -> list[str]:
    """What `reopen` undid: the answer, or why it had been withdrawn, and why it is back."""
    items = []
    for each in entry['history']:
        was = words['answered' if each['state'] == 'answered' else 'taken_off']
        for label, stamp, said in (
            (was, each['closed_at'], each[_said(each)]),
            (words['reopened'], each['reopened_at'], each['reopen_reason']),
        ):
            day = _esc(_local(stamp, words['day']))
            items.append(_item(f'{label} ({day})', f'<span class="text">{_esc(said)}</span>'))
    return items


# The page gives no question a number: that of a decision is of one message only.
def _card(entry: dict, words: dict, notes: str) -> str:
    question = entry['question']
    parts = _undone(entry, words)
    if 'options' in question:
        options = ''.join(
            f'<li><strong>{_esc(o["label"])}</strong>: {_esc(o["text"])}</li>'
            for o in question['options']
        )
        parts.append(_item(words['options'], f'<ul>{options}</ul>'))
    recommendation = question['recommendation']
    chosen = recommendation['option']
    chosen = words['none'] if chosen == 'none' else _esc(chosen)
    parts.append(_item(words['recommendation'], f'{chosen}. {_esc(recommendation["reason"])}'))
    for key in ('if_it_waits', *_OPTIONAL):
        if key in question:
            value = _esc(question[key])
            if key == 'where' and _https(question[key]):
                value = f'<a href="{value}">{value}</a>'
            parts.append(_item(words[key], value))
    return (
        f'<section class="ask"><h3>{_esc(question["name"])}</h3>\n'
        f'<p><span class="mute">{words["since"]} {_esc(_local(entry["at"], words["day"]))}.</span> '
        f'{_esc(question["context"])}</p>\n<ul>{"".join(parts)}{notes}</ul></section>'
    )


def _closed_list(entries: list[dict], state: str, words: dict, rows: dict) -> str:
    """The answered or the withdrawn questions, newest first."""
    found = sorted(
        (q for q in entries if q['state'] == state),
        key=lambda q: (q['closed_at'], q['n']),
        reverse=True,
    )
    items = []
    for entry in found:
        said = entry['answer'] if state == 'answered' else f'{words["reason"]}: {entry["reason"]}'
        notes = rows.get(entry['n'])
        items.append(
            f'<li><strong>{_esc(entry["question"]["name"])}</strong> '
            f'({_esc(_local(entry["closed_at"], words["day"]))})'
            f'<div class="text">{_esc(said)}</div>{f"<ul>{notes}</ul>" if notes else ""}</li>'
        )
    return f'<ul>{"".join(items)}</ul>' if items else ''


def _decided(entries: list[dict], words: dict, rows: dict) -> str:
    """The answers, then the questions withdrawn without one."""
    withdrawn = _closed_list(entries, 'withdrawn', words, rows)
    if withdrawn:
        withdrawn = f'<h3>{words["withdrawn"]}</h3>{withdrawn}'
    return _closed_list(entries, 'answered', words, rows) + withdrawn


def _register(name: str, panel: dict) -> str:
    """The register that the panel `name` shows."""
    try:
        return _input(panel['source'])
    except PanelError as error:
        raise PanelError(
            f'the register {error}; when it is elsewhere, run: source {name} FILE'
        ) from None


def _content(folder: Path, panel: dict) -> tuple[str, str | None]:
    """What the page is made of beside panel.json: panel.md, and the source if any."""
    path = folder / 'panel.md'
    if not os.path.lexists(path):
        raise PanelError(
            f'{path} is lost; restore it, or write it again, even empty, '
            f'then run: page {folder.name}'
        )
    text = _input(path)
    return text, None if panel['source'] is None else _register(folder.name, panel)


def _page(panel: dict, content: tuple[str, str | None], rendered: str) -> str:
    """The page of a panel. With `rendered` empty it is what the identifier is made of."""
    words = _PAGE_TEXT.get(panel['lang'], _PAGE_TEXT['en'])
    text, source = content
    before, sections = _split_sections(text.splitlines())
    before = [
        line
        for line, fenced in zip(before, _fenced(before), strict=True)
        if fenced or not line.startswith('# ')
    ]
    menu: list[str] = []
    body: list[str] = []

    def add(heading: str, content: str) -> None:
        anchor = f's{len(menu) + 1}'
        label = re.sub(r'</?a\b[^>]*>', '', _inline(heading))  # no link inside a link
        menu.append(f'<a href="#{anchor}">{label}</a>')
        body.append(f'<h2 id="{anchor}">{_inline(heading)}</h2>\n{content}')

    empty = f'<p class="mute">{words["empty"]}</p>'
    mine: dict[str, tuple[str, list[str]]] = {}  # panel.md on what waits and what was decided
    slots = []  # its other sections, in its order
    for heading, lines, mark in sections:
        part = _part_of(heading, mark)
        if part in ('waiting', 'decided'):
            mine.setdefault(part, (heading, []))[1].extend(['', *lines])
        else:
            slots.append((heading, lines, part))
    preamble, found = ([], []) if source is None else _split_sections(_after_title(source))
    theirs = [(heading, lines, _part_of(heading, mark)) for heading, lines, mark in found]
    held = {part for _, _, part in theirs if part}
    entries = _on_page(panel, source)
    inside, ahead = defaultdict(lambda: defaultdict(str)), defaultdict(lambda: defaultdict(str))
    rows: dict[int, str] = defaultdict(str)
    said = {
        part: _markdown(_place(lines, part, theirs, entries, inside, ahead, rows))
        for part, (_, lines) in mine.items()
    }

    def joined(*shown: str | None) -> str:
        return '\n'.join(filter(None, shown))

    def added(part: str) -> list[str]:
        """What panel.json and panel.md say of a part that the source has."""
        if part == 'decided':
            return [_decided(entries, words, rows), said.get(part, '')]
        if part == 'waiting':
            return [said.get(part, '')]
        return [_markdown(lines) for _, lines, its in slots if its == part]

    def written(part: list) -> None:
        # With a source an empty section is left out: the source may well hold that part.
        for heading, lines, its in part:
            shown = _markdown(lines)
            if its not in held and (shown or source is None):
                add(heading, shown or empty)

    body.append(_markdown(before))
    written(slots[:1])
    if source is None:
        first = sorted(
            _open_questions(panel),
            key=lambda q: (
                'blocks' not in q['question'],
                'risk' not in q['question'],
                q['at'],
                q['n'],
            ),
        )
        cards = '\n'.join(_card(entry, words, rows.get(entry['n'], '')) for entry in first)
        nothing = f'<p>{words["nothing"]}</p>'
        add(words['waiting'], joined(cards, said.get('waiting')) or nothing)
    elif 'waiting' not in held and said.get('waiting'):
        add(mine['waiting'][0], said['waiting'])
    body.append(_markdown(preamble))
    merged: set[str] = set()
    for number, (heading, lines, part) in enumerate(theirs):
        shown = [_markdown(lines, inside[number], ahead[number])]
        if part and part not in merged:  # the first heading of a part takes the rest
            merged.add(part)
            shown += added(part)
        add(heading, joined(*shown))
    written(slots[1:2])
    if 'decided' not in held:
        listed = _decided(entries, words, rows)
        decided = joined(listed, said.get('decided'))
        if decided or source is None:
            title = words['decided'] if listed or source is None else mine['decided'][0]
            add(title, decided or empty)
    written(slots[2:])
    missing = _missing(panel, content)
    if missing:
        body.append(f'<p class="mute">{words["missing"].format(_esc("; ".join(missing)))}</p>')
    title = _esc(panel['title'])
    closed = panel['closed'] and (
        f'<p><strong>{words["closed"]} {_esc(_local(panel["closed"], words["day"]))}.</strong></p>'
    )
    when = (
        f'<p class="when">{words["rendered"]} <time id="rendered" datetime="{rendered}" '
        f'data-hours="{words["hours"]}" data-days="{words["days"]}">'
        f'{_local(rendered, words["moment"]) if rendered else ""}</time></p>'
    )
    return '\n'.join(
        [
            f'<!DOCTYPE html><html lang="{_esc(panel["lang"])}"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title}</title><style>{_CSS}</style></head><body><main>',
            f'<h1>{title}</h1>',
            *filter(None, (closed, when, f'<nav>{"".join(menu)}</nav>', *body)),
            f'</main><script>{_SCRIPT}</script></body></html>\n',
        ]
    )


def _identifier(panel: dict, content: tuple[str, str | None]) -> str:
    return hashlib.sha256(_page(panel, content, '').encode('utf-8')).hexdigest()[:12]


def _rendered(
    folder: Path, panel: dict, content: tuple[str, str | None], settings: dict
) -> tuple[str, list[str]]:
    """The page of the panel in `folder`, and the lines that a command prints of it."""
    name, identifier = folder.name, _identifier(panel, content)
    line = f'page {name}: {folder / "index.html"} id {identifier}'
    if settings['panel']['link']:
        link = panel['link'] or 'a new private link'
        line += f' - panel.link is true: send it to {link}, then run: sent {name} {identifier}'
        line += ' <link>'
    lines = [line, *_not_shown(panel, content), *_empty(panel, content)]
    return _page(panel, content, _now()), lines


def _render(folder: Path, panel: dict, settings: dict, deadline: float) -> list[str]:
    page, lines = _rendered(folder, panel, _content(folder, panel), settings)
    _write(folder / 'index.html', page, deadline, f'run: page {folder.name}')
    return lines


# ---------------------------------------------------------------- commands


def _absolute(folder: str) -> str:
    """The absolute path of a folder as it was given."""
    return os.path.abspath(os.path.expanduser(folder))


def _check_there(folder: str) -> None:
    if not os.path.isdir(folder):
        raise PanelError(f'{folder} is not a folder that exists; a panel covers only those')


def _refuse_covered(folders: list[str], settings: dict, but: str = '') -> None:
    """Refuse a folder that an open panel, other than `but`, covers already."""
    for folder in folders:
        for other in covering(folder, settings):
            if other['name'] != but:
                raise RefusedError(
                    f'{folder} is covered by the panel {other["name"]} ({other["dir"]}); '
                    '--also covers it here too'
                )


def _open(args: argparse.Namespace, settings: dict) -> str:
    _check_name(args.name)
    title = ' '.join(_given(args.title, '--title').split())
    if not all(map(_text, args.folder)):
        raise PanelError('--folder may not be blank')
    source, place = (None, '') if args.source is None else _register_place(args.source)
    root = _root(settings)
    folders = [_absolute(folder) for folder in args.folder]
    if not os.path.lexists(root / args.name):  # a name in use is said first, below
        for folder in folders:
            _check_there(folder)
    folders = [_main_checkout(folder) for folder in folders]
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise _cannot_write(root / args.name, error) from None
    target = root / args.name
    words = _PAGE_TEXT[args.lang]
    panel = {
        'version': 1,
        'title': title,
        'lang': args.lang,
        'folders': folders,
        'source': source,
        'link': None,
        'closed': None,
        'history': [],
        'questions': [],
        'sent': None,
    }
    with _locked(root, 'open.lock') as deadline:
        if os.path.lexists(target):
            if os.path.lexists(target / 'panel.md') and not os.path.lexists(target / 'panel.json'):
                _find(settings, args.name)  # names the loss
            raise RefusedError(f'the name {args.name} is in use: {target}')
        for _, wrong in _scan(settings)[1]:
            print(f'panel.py: {wrong}; it may cover this folder', file=sys.stderr)
        if not args.also:
            _refuse_covered(folders, settings)
        # Made aside and renamed into place, so a failure leaves no half of a panel.
        temp = root / f'.new-{uuid.uuid4().hex}'
        replacing = False
        try:
            (temp / 'reports').mkdir(parents=True)
            sections = '\n'.join(f'## {heading}\n' for heading in words['sections'])
            _save(temp / 'panel.md', sections)
            _save(temp / 'panel.json', _dump(panel))
            page, lines = _rendered(target, panel, _content(temp, panel), settings)
            _save(temp / 'index.html', page)
            (temp / 'panel.lock').touch()
            replacing = True
            _replace(temp, target, deadline)
        except (OSError, ValueError) as error:
            raise _cannot_write(target, error, replacing=replacing) from None
        finally:
            shutil.rmtree(temp, ignore_errors=True)
    line = f'open {args.name}: {target}' + (f', which shows {place}' if source else '')
    return '\n'.join([line, *lines])


def _folder(args: argparse.Namespace, settings: dict) -> str:
    folder = _find(settings, args.name)
    given = _absolute(_given(args.dir, 'DIR'))
    place = _main_checkout(given)
    # The lock of `open` too, so that no other panel takes the folder in between.
    with _locked(_root(settings), 'open.lock'), _changing(folder) as (panel, _):
        if panel['closed']:
            raise RefusedError(_CLOSED)
        others = [each for each in panel['folders'] if _key(each) != _key(place)]
        listed = len(others) < len(panel['folders'])
        if args.action == 'add':
            _check_there(given)
            if listed:
                raise RefusedError(f'{args.name} already covers {place}')
            if not args.also:
                _refuse_covered([place], settings, but=args.name)
            panel['folders'].append(place)
        elif not listed:
            raise RefusedError(
                f'{place} is not a folder of {args.name}, which has: {", ".join(panel["folders"])}'
            )
        elif not others:
            raise RefusedError(f'{place} is the last folder of {args.name}; add another first')
        else:
            panel['folders'] = others
    return f'folder {args.name}: covers {", ".join(panel["folders"])}'


def _ask(args: argparse.Namespace, settings: dict) -> str:
    folder = _find(settings, args.name)
    by = _given(args.by, '--by')
    _keeps_questions(_load(folder))
    question = _read_question(args.file)
    with _changing(folder, settings) as (panel, page):
        _keeps_questions(panel)
        for other in _open_questions(panel):
            if report_form.same_question(other['question']['name'], question['name']):
                raise RefusedError(
                    f'question {other["n"]}, put by {other["by"]}, is open with the same words: '
                    f'{_name_of(other)}'
                )
        number = max((q['n'] for q in panel['questions']), default=0) + 1
        entry = {'n': number, 'by': by, 'session': _session(), 'at': _now(), 'state': 'open'}
        entry.update(dict.fromkeys(_CLOSING[1:]), question=question, history=[])
        panel['questions'].append(entry)
    line = f'ask {args.name}: recorded question {number} in {folder / "panel.json"}'
    return '\n'.join([line, *page])


def _close_question(args: argparse.Namespace, settings: dict, state: str, **closing: str) -> str:
    folder = _find(settings, args.name)
    by = _given(args.by, '--by')
    with _changing(folder, settings) as (panel, page):
        _keeps_questions(panel)
        entry = _entry(panel, args.number, is_open=True)
        entry.update(closing, state=state, closed_by=by, closed_session=_session())
        entry['closed_at'] = _now()
    if state == 'withdrawn' and entry['session'] not in (None, entry['closed_session']):
        print(
            f'panel.py: another session, {entry["by"]}, put question {args.number}. It is told not to '
            'ask it again, and an answer given anywhere else does not reach it. If the question '
            f'still waits for the reader: reopen {args.name} {args.number} --reason R --by WHO',
            file=sys.stderr,
        )
    line = f'{args.command} {args.name}: question {args.number} is {state}: {_name_of(entry)}'
    return '\n'.join([line, *page])


def _answer(args: argparse.Namespace, settings: dict) -> str:
    _keeps_questions(_load(_find(settings, args.name)))
    words = _given(_input(args.file), f'the answer in {args.file}')
    return _close_question(args, settings, 'answered', answer=words)


def _withdraw(args: argparse.Namespace, settings: dict) -> str:
    _keeps_questions(_load(_find(settings, args.name)))
    reason = _given(args.reason, '--reason')
    return _close_question(args, settings, 'withdrawn', reason=reason)


def _reopen(args: argparse.Namespace, settings: dict) -> str:
    folder = _find(settings, args.name)
    whole = args.number is None
    if not whole:
        _keeps_questions(_load(folder))
    by, reason = _given(args.by, '--by'), _given(args.reason, '--reason')
    with _changing(folder, settings) as (panel, page):
        record = {'reopened_by': by, 'reopened_at': _now(), 'reopen_reason': reason}
        if whole:
            if not panel['closed']:
                raise RefusedError('the panel is open; a question takes its number')
            panel['history'].append({'closed': panel['closed'], **record})
            panel['closed'] = None
            line = f'reopen {args.name}: {folder} is open again'
        else:
            _keeps_questions(panel)
            entry = _entry(panel, args.number, is_open=False)
            record['reopened_session'] = _session()  # which is not told of it
            entry['history'].append({**{key: entry[key] for key in _CLOSING}, **record})
            entry.update(dict.fromkeys(_CLOSING), state='open')
            line = f'reopen {args.name}: question {args.number} is open: {_name_of(entry)}'
    return '\n'.join([line, *page])


def _show(args: argparse.Namespace, settings: dict) -> str:
    if args.name is None:
        panels, lost = _scan(settings)
        lines = []
        for folder, panel in panels:
            if not panel['closed']:
                held = (
                    f'questions in {panel["source"]}'
                    if panel['source']
                    else f'{len(_open_questions(panel))} open'
                )
                lines.append(f'{folder.name}: {panel["title"]} ({held})')
        if lost:
            for line in lines:
                print(line)
            raise PanelError('\n'.join(wrong for _, wrong in lost))
        return '\n'.join(lines) or f'no open panel in {_root(settings)}'
    folder = _find(settings, args.name)
    panel = _load(folder)
    lines = [str(folder / 'index.html'), str(folder / 'panel.md'), panel['link'] or 'no link']
    if panel['closed']:
        lines.append('closed')
    lines += [f'covers {each}' for each in panel['folders']]
    if panel['source']:
        lines.append(panel['source'])
    else:
        lines += [f'{q["n"]}. {q["question"]["name"]}' for q in _open_questions(panel)]
    try:
        content = _content(folder, panel)
    except PanelError:
        print('\n'.join(lines))  # what is known without the page: above all, the questions
        raise
    lines += _not_shown(panel, content) + _empty(panel, content)
    if not panel['sent']:
        lines.append('never sent')
    elif panel['sent']['id'] == _identifier(panel, content):
        lines.append('up to date')
    else:
        lines.append('behind')
    return '\n'.join(lines)


def _page_again(args: argparse.Namespace, settings: dict) -> str:
    folder = _find(settings, args.name)
    with _locked(folder) as deadline:
        return '\n'.join(_render(folder, _load(folder), settings, deadline))


def _register_place(given: str) -> tuple[str, str]:
    """The path to record for a register, and the same as said to who runs the command. A
    linked worktree goes when its work is done, so the main checkout's file is preferred."""
    _input(given)
    path = os.path.abspath(given)
    main = _main_checkout(path)
    if main == path:
        return path, path
    if os.path.isfile(main):
        _input(main)
        return main, f'{main} (its place in the main checkout, not in the worktree)'
    print(
        f'panel.py: {path} is only in a linked worktree: the panel stops when the worktree '
        'goes; record the register again once the main checkout has it',
        file=sys.stderr,
    )
    return path, path


def _check_left(name: str, panel: dict, source: str | None) -> None:
    """Refuse to leave a register, for `source` or for none, with a question in the part that
    waits for the reader, unless `source` has it too."""
    leave = f'source {name} {"FILE" if source else "none"} --reason R --by WHO'
    try:
        text = _register(name, panel)
    except PanelError as error:
        if source:  # so does a panel follow a register that moved
            return
        raise PanelError(f'{error}, or leave it: {leave}') from None
    after = _after_title(text)
    sections = _split_sections(after)[1]
    parts = [(heading, lines, _part_of(heading, mark)) for heading, lines, mark in sections]
    waiting = [lines for _, lines, part in parts if part == 'waiting']
    asked = [each for lines in waiting for each in _asked_in(lines)]
    if source and asked:
        there = _input(source)
        asked = report_form.questions_missing(there, asked)
    if asked:
        raise RefusedError(
            f'{panel["source"]} still has what waits for the reader:\n'
            + ''.join(f'- {each}\n' for each in asked)
            + f'close each there first, {"write it in the new file too, " if source else ""}'
            f'or leave them there: {leave}'
        )
    if not waiting and any(map(str.strip, after)):
        unknown = ', '.join(heading for heading, _, part in parts if part is None)
        print(
            f'panel.py: no part of {panel["source"]} is known to wait for the reader; a question '
            f'in it{f", such as under {unknown}," if unknown else ""} is no longer on the page',
            file=sys.stderr,
        )


def _move(name: str, panel: dict, source: str, place: str, by: str) -> None:
    """Close every open question as moved to the register `source`, which has to have each."""
    text = _input(source)
    waiting = _open_questions(panel)
    names = _missing_in(text, panel)
    lacks = [q for q in waiting if q['question']['name'] in names]
    if lacks:
        raise RefusedError(
            f'{place} does not have these questions in their words:\n'
            + ''.join(f'- {q["n"]}. {_name_of(q)}\n' for q in lacks)
            + 'write each there first; one that is no longer asked: '
            f'withdraw {name} N --reason R --by WHO'
        )
    reason = _PAGE_TEXT.get(panel['lang'], _PAGE_TEXT['en'])['moved'].format(source)
    for entry in waiting:
        entry.update(state='withdrawn', reason=reason, moved=source)
        entry.update(closed_by=by, closed_session=_session(), closed_at=_now())


def _source(args: argparse.Namespace, settings: dict) -> str:
    folder = _find(settings, args.name)
    leaving = args.file == 'none'
    reason = by = None
    if args.moved:
        if leaving or args.reason is not None:
            raise PanelError('--moved goes with a file and --by, not with none or --reason')
        by = _given(args.by, '--by')
    elif args.reason is not None or args.by is not None:
        reason, by = _given(args.reason, '--reason'), _given(args.by, '--by')
    source, place = (None, '') if leaving else _register_place(args.file)
    with _changing(folder, settings) as (panel, page):
        old = panel['source']
        if panel['closed'] and (leaving or old is None or _can_read(old)):
            raise RefusedError(_CLOSED)
        waiting = _open_questions(panel)
        if args.moved:
            if not waiting:
                raise RefusedError(f'{args.name} has no open question to move')
            _move(args.name, panel, source, place, by)
        elif waiting:
            raise RefusedError(
                f'{args.name} has open questions:\n'
                + ''.join(f'- {q["n"]}. {_name_of(q)}\n' for q in waiting)
                + f'write each in the register, then run: source {args.name} FILE --moved --by WHO'
            )
        if old is not None and (leaving or _key(source) != _key(old)):
            if reason is None:
                _check_left(args.name, panel, source)
            panel['history'].append({'source': old, 'reason': reason, 'by': by, 'at': _now()})
        elif reason is not None:
            raise PanelError('--reason says why a register is left, and this leaves no register')
        panel['source'] = source
    shows = f'shows {place}' if source else 'keeps its own questions again'
    return '\n'.join([f'source {args.name}: the panel {shows}', *page])


def _can_read(path: str) -> bool:
    try:
        _input(path)
    except PanelError:
        return False
    return True


def _sent(args: argparse.Namespace, settings: dict) -> str:
    folder = _find(settings, args.name)
    if not re.fullmatch(r'[0-9a-f]{12}', args.identifier):
        raise PanelError(f'{args.identifier!r} is not an identifier that `page` printed')
    if not _https(args.link):
        raise PanelError(f'{args.link!r} is not an https link')
    with _changing(folder) as (panel, _):
        panel['link'] = args.link
        panel['sent'] = {'id': args.identifier, 'link': args.link, 'at': _now()}
    return f'sent {args.name}: recorded page {args.identifier} at {args.link}'


def _close(args: argparse.Namespace, settings: dict) -> str:
    folder = _find(settings, args.name)
    with _changing(folder, settings) as (panel, page):
        if panel['closed']:
            raise RefusedError('the panel is already closed')
        waiting = [str(q['n']) for q in _open_questions(panel)]
        if panel['source'] is None and waiting:
            raise RefusedError(f'{args.name} has open questions: {", ".join(waiting)}')
        panel['closed'] = _now()
    return '\n'.join([f'close {args.name}: {folder} is closed', *page])


# ---------------------------------------------------------------- session start

START_LIMIT = 600  # characters of what a session start adds to the context
CHECK_ENV = 'SESSION_WORKFLOW_REPORT_FORM'


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 3].rstrip() + '...'


def _changed(settings: dict, defaults: dict, prefix: str = '') -> Iterator[tuple[str, str]]:
    """Each setting that is not at its default, in the order of DEFAULTS: the labels first."""
    for key, default in defaults.items():
        value = settings[key]
        if isinstance(default, dict):
            yield from _changed(value, default, f'{prefix}{key}.')
        elif value != default:
            shown = ', '.join(value) if isinstance(value, list) else value
            yield prefix + key, shown if isinstance(shown, str) else json.dumps(shown)


def _start_lines(cwd: str) -> list[tuple[str, str]]:
    """(name, line) of each thing a session in `cwd` is told, the most important first."""
    settings, problems = report_form.load_settings(cwd)
    defaults = {**report_form.DEFAULTS}
    # The default root follows the environment, which DEFAULTS read when it was imported.
    defaults['panel'] = {**defaults['panel'], 'root': report_form._panel_root()}
    if problems:
        problems[0] = f'Tell the reader what is wrong in this file: {problems[0]}'
    lines = [('a problem in the settings', _cut(problem, 400)) for problem in problems]
    for name, value in _changed(settings, defaults):
        lines.append((name, _cut(f'Reader reports setting {name}: {value}', 250)))
    for path in unreadable(settings):
        name = Path(path).parent.name
        line = f'{path} is lost or cannot be read: if this session works on it, tell the reader.'
        lines.append((f'panel {name}', line))
    for panel in covering(cwd, settings):
        waiting = len(_open_questions(panel))
        held = f'{waiting} open question{"" if waiting == 1 else "s"}'
        if panel['source'] is not None:
            held = f'its questions are in {panel["source"]}'
        page = Path(panel['dir']) / 'index.html'
        line = f'Panel {panel["name"]}, "{_cut(panel["title"], 80)}": {held}; page {page}; '
        line += f'{panel["link"] or "no link"} (use it, and give its link, only if this session '
        lines.append((f'panel {panel["name"]}', f'{line}works on that program)'))
    return lines


def _start_text(lines: list[tuple[str, str]]) -> str:
    """As many whole lines as fit, and the names of the others."""
    text = '\n'.join(line for _, line in lines)
    count = len(lines)
    while len(text) > START_LIMIT:
        count -= 1
        left = ', '.join(name for name, _ in lines[count:])
        if len(left) > 200:
            left = f'{len(lines) - count} more lines'
        tail = f'Left out: {left}. `panel.py show` lists the panels.'
        text = '\n'.join([*(line for _, line in lines[:count]), tail])
    return text


def _session_start() -> int:
    """The SessionStart hook. It prints nothing when there is nothing to say, and nothing when
    something fails: a hook must not break a session."""
    try:
        if os.environ.get(CHECK_ENV) == '0':
            return 0
        payload = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
        text = _start_text(_start_lines(payload['cwd']))
        if text:
            given = {'hookEventName': 'SessionStart', 'additionalContext': text}
            print(json.dumps({'hookSpecificOutput': given}, ensure_ascii=False))
    except Exception:
        return 0
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='panel.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest='command', required=True)

    def command(name: str, run, help: str, *positional: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=help)
        sub.set_defaults(run=run)
        for each in positional:
            sub.add_argument(each.lower(), metavar=each, type=int if each == 'NUMBER' else str)
        return sub

    sub = command('open', _open, 'create a panel and its page', 'NAME')
    sub.add_argument('--title', required=True)
    sub.add_argument('--folder', required=True, nargs='+', action='extend', metavar='DIR')
    sub.add_argument('--lang', choices=('en', 'pt'), default='en')
    sub.add_argument('--source', metavar='FILE', help='a page of questions kept elsewhere')
    sub.add_argument('--also', action='store_true', help='even over a covered folder')
    for name, run, help, positional in (
        ('ask', _ask, 'record a question', ('NAME',)),
        ('answer', _answer, "close a question with the reader's words", ('NAME', 'NUMBER')),
    ):
        sub = command(name, run, help, *positional)
        sub.add_argument('--from', dest='file', required=True, metavar='FILE')
        sub.add_argument('--by', required=True, metavar='WHO')
    sub = command('folder', _folder, 'cover one more folder, or one less', 'NAME')
    sub.add_argument('action', choices=('add', 'remove'))
    sub.add_argument('dir', metavar='DIR')
    sub.add_argument('--also', action='store_true', help='even a covered folder')
    for name, run, help, count in (
        ('withdraw', _withdraw, 'close a question that is no longer asked', None),
        ('reopen', _reopen, 'undo a wrong closing of a question or, with no number, a panel', '?'),
    ):
        sub = command(name, run, help, 'NAME')
        sub.add_argument('number', metavar='NUMBER', type=int, nargs=count)
        sub.add_argument('--reason', required=True)
        sub.add_argument('--by', required=True, metavar='WHO')
    command('show', _show, 'list the open panels, or one').add_argument('name', nargs='?')
    command('page', _page_again, 'render index.html after an edit of panel.md', 'NAME')
    command('sent', _sent, 'record which page was sent', 'NAME', 'IDENTIFIER', 'LINK')
    sub = command('source', _source, "show a register's page, or none", 'NAME', 'FILE')
    sub.add_argument('--moved', action='store_true', help='the open questions are in FILE now')
    sub.add_argument('--reason', help='leave a register with a question in it')
    sub.add_argument('--by', metavar='WHO', help='with --moved or --reason')
    command('close', _close, 'end a panel', 'NAME')
    command('session-start', None, 'the SessionStart hook: its payload on stdin')
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    args = _parser().parse_args(argv)
    if args.command == 'session-start':
        return _session_start()
    settings, problems = report_form.load_settings()
    for problem in problems:
        print(f'panel.py: {problem}', file=sys.stderr)
    try:
        print(args.run(args, settings))
    except PanelError as error:
        print(f'panel.py: {error}', file=sys.stderr)
        return error.code
    return 0


if __name__ == '__main__':
    sys.exit(main())
