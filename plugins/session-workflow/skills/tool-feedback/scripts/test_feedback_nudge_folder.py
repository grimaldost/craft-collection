"""feedback_nudge reads a relative path from the session's folder, wherever its script starts.

Contract under test. A hook starts in the folder of its plugin. `transcript_path`, when relative,
is read from the event's `cwd`, else from `CLAUDE_PROJECT_DIR`, else from the folder of the
process, by the nudge and by the stale-body check. A relative `FEEDBACK_TARGETS_FILE` is read
from `CLAUDE_PROJECT_DIR`, else from the event's `cwd`. An absolute path is taken as it is.

Stdlib-runnable: `python test_feedback_nudge_folder.py` prints `ok:`.
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

SCRIPT = Path(__file__).resolve().parent / 'feedback_nudge.py'
SWITCHES = ('CLAUDE', 'SESSION_WORKFLOW', 'FEEDBACK_TARGETS')


class Folders(NamedTuple):
    """`session` holds the files a hook looks for; `other` holds none of them."""

    root: Path
    session: Path
    other: Path


@contextlib.contextmanager
def folders() -> Iterator[Folders]:
    with tempfile.TemporaryDirectory() as name:
        root = Path(name).resolve()
        found = Folders(root, root / 'session', root / 'other')
        for folder in (found.session, found.other, root / 'home'):
            folder.mkdir()
        _owed_feedback(found.session)
        _stale_body(found.session, root / 'home')
        yield found


def _lines(path: Path, *records: dict) -> None:
    path.write_text(''.join(json.dumps(record) + '\n' for record in records), encoding='utf-8')


def _owed_feedback(folder: Path) -> None:
    targets = '[targets.demo]\nrepo = "/not/here"\n'
    (folder / 'targets.toml').write_text(targets, encoding='utf-8')
    use = {'type': 'tool_use', 'name': 'Skill', 'input': {'skill': 'demo:measure'}}
    _lines(
        folder / 'owed.jsonl',
        {'type': 'user', 'message': {'role': 'user', 'content': 'measure it'}},
        {'type': 'assistant', 'message': {'role': 'assistant', 'content': [use]}},
    )


def _stale_body(folder: Path, home: Path) -> None:
    plugins = home / '.claude' / 'plugins'
    plugins.mkdir(parents=True)
    installed = {'plugins': {'demo@market': [{'version': '0.2.0'}]}}
    (plugins / 'installed_plugins.json').write_text(json.dumps(installed), encoding='utf-8')
    base = plugins / 'cache' / 'market' / 'demo' / '0.1.0' / 'skills' / 'measure'
    served = f'Base directory for this skill: {base}\n\n# Measure'
    message = {'role': 'user', 'content': served}
    _lines(folder / 'stale.jsonl', {'type': 'user', 'isMeta': True, 'message': message})


def _context(f: Folders, arm: str, event: dict, folder: Path, **variables: object) -> str:
    """The context the arm adds, '' for none, when its script starts in `folder`."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(SWITCHES)}
    home = str(f.root / 'home')
    env.update(
        HOME=home,
        USERPROFILE=home,
        CLAUDE_PLUGIN_DATA=str(f.root / 'data'),
        SESSION_WORKFLOW_NUDGE_MIN_TURNS='1',
        FEEDBACK_TARGETS_FILE=str(f.session / 'targets.toml'),
    )
    env.update({name: str(value) for name, value in variables.items()})
    event = {'session_id': 's1', 'prompt': 'what changed in the tables?', **event}
    done = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(SCRIPT), arm],
        input=json.dumps(event).encode('utf-8'),
        capture_output=True,
        cwd=folder,
        env=env,
        timeout=60,
    )
    assert (done.returncode, done.stderr) == (0, b''), done
    if not done.stdout.strip():
        return ''
    return json.loads(done.stdout)['hookSpecificOutput']['additionalContext']


# Each arm, its transcript, and what it says when it finds it.
ARMS = (
    ('--prompt-nudge', 'owed.jsonl', 'demo:measure'),
    ('--stale-bodies', 'stale.jsonl', 'installed demo 0.2.0'),
)


def test_a_relative_transcript_is_read_from_the_folder_of_the_event():
    for arm, name, said in ARMS:
        with folders() as f:
            event = {'transcript_path': name, 'cwd': str(f.session)}
            given = _context(f, arm, event, f.other, CLAUDE_PROJECT_DIR=f.other)
            assert said in given, (arm, given)


def test_without_a_folder_in_the_event_it_is_read_from_the_project():
    for arm, name, said in ARMS:
        with folders() as f:
            event = {'transcript_path': name}
            given = _context(f, arm, event, f.other, CLAUDE_PROJECT_DIR=f.session)
            assert said in given, (arm, given)


def test_without_both_it_is_read_from_the_folder_of_the_process():
    for arm, name, said in ARMS:
        with folders() as f:
            given = _context(f, arm, {'transcript_path': name}, f.session)
            assert said in given, (arm, given)


def test_an_absolute_transcript_is_taken_as_it_is():
    for arm, name, said in ARMS:
        with folders() as f:
            event = {'transcript_path': str(f.session / name), 'cwd': str(f.other)}
            given = _context(f, arm, event, f.other, CLAUDE_PROJECT_DIR=f.other)
            assert said in given, (arm, given)


def test_a_relative_targets_file_is_read_from_the_project():
    with folders() as f:
        event = {'transcript_path': str(f.session / 'owed.jsonl'), 'cwd': str(f.other)}
        named = {'FEEDBACK_TARGETS_FILE': 'targets.toml'}
        given = _context(f, '--prompt-nudge', event, f.other, CLAUDE_PROJECT_DIR=f.session, **named)
        assert 'demo:measure' in given, given


def test_without_a_project_the_targets_file_is_read_from_the_folder_of_the_event():
    with folders() as f:
        event = {'transcript_path': 'owed.jsonl', 'cwd': str(f.session)}
        given = _context(f, '--prompt-nudge', event, f.other, FEEDBACK_TARGETS_FILE='targets.toml')
        assert 'demo:measure' in given, given


if __name__ == '__main__':
    test_a_relative_transcript_is_read_from_the_folder_of_the_event()
    test_without_a_folder_in_the_event_it_is_read_from_the_project()
    test_without_both_it_is_read_from_the_folder_of_the_process()
    test_an_absolute_transcript_is_taken_as_it_is()
    test_a_relative_targets_file_is_read_from_the_project()
    test_without_a_project_the_targets_file_is_read_from_the_folder_of_the_event()
    print("ok: feedback_nudge reads a relative path from the session's folder")
