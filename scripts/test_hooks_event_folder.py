"""Which folder a hook takes for the session's, when the event names one and when it does not.

Contract under test. The event's `cwd` is the session's folder, and it wins over everything. An
event without one leaves `CLAUDE_PROJECT_DIR`, and only without both is it the folder the script
runs in, which as a plugin's hook is the plugin's own. The rule is the same in every hook that
reads a folder.

Each case has three folders: what the hook looks for stands in one of them alone, and the two
others say nothing. Of the three ways to name a folder, the one under test names the folder that
holds it.

The scripts are started directly, in a folder that is neither the plugin's nor the one under
test. Stdlib-runnable: `python scripts/test_hooks_event_folder.py` prints `ok:`.
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

from test_hooks_folder_python import WORKERS, bytecode_folder

PLUGINS = Path(__file__).resolve().parent.parent / 'plugins'
SESSION = PLUGINS / 'session-workflow'
ANCHORS = SESSION / 'skills' / 'compaction-survival' / 'scripts' / 'anchor_inject.py'
PANEL = SESSION / 'skills' / 'reader-reports' / 'scripts' / 'panel.py'
FINAL_BLOCK = SESSION / 'hooks' / 'final_block_gate.py'
OWNER_ACTS = SESSION / 'hooks' / 'owner_acts_gate.py'
UV_ENFORCE = PLUGINS / 'engineering-discipline' / 'hooks' / 'uv_enforce.py'
DISPATCH = PLUGINS / 'humblepowers/skills/choosing-tools/scripts/inject_dispatch.py'
TIMEOUT = 60

ANCHOR = '---\nformat: anchor/v1\n---\n\n# The move\n\n## Cursor\n\n- [3] the second table\n'
SWITCHES = (
    'PYTHON',
    'CLAUDE',
    'SESSION_WORKFLOW',
    'ENGINEERING_DISCIPLINE',
    'HUMBLEPOWERS',
    'READER_',
)


class Folders:
    """The folder that holds what the hook looks for, and two that do not."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.right = root / 'orders-backfill'  # a name one of the hooks looks for
        self.wrong = root / 'one'
        self.other = root / 'two'
        self.home = root / 'home'
        self.data = root / 'data'
        for folder in (self.right, self.wrong, self.other, self.home, self.data):
            folder.mkdir()
        self.env = {
            **{k: v for k, v in os.environ.items() if not k.upper().startswith(SWITCHES)},
            'HOME': str(self.home),
            'USERPROFILE': str(self.home),
            'CLAUDE_CONFIG_DIR': str(self.home / '.claude'),
            'CLAUDE_PLUGIN_DATA': str(self.data),
            'XDG_DATA_HOME': str(self.home / 'share'),
            'TMPDIR': str(self.data),
            'TEMP': str(self.data),
            'TMP': str(self.data),
            'PYTHONPYCACHEPREFIX': bytecode_folder(),
        }

    def start(
        self, script: Path, *args: str, event: dict | None = None, folder: Path | None = None
    ) -> subprocess.CompletedProcess:
        return subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, str(script), *args],
            input=json.dumps(event or {}).encode('utf-8'),
            capture_output=True,
            cwd=folder or self.other,
            env=self.env,
            timeout=TIMEOUT,
        )


@contextlib.contextmanager
def folders() -> Iterator[Folders]:
    with tempfile.TemporaryDirectory(prefix='hooks-', ignore_cleanup_errors=True) as name:
        yield Folders(Path(name).resolve())


# ------------------------------------------------------------------ the hooks


class Reader(NamedTuple):
    """A hook that reads the session's folder: what stands in the right one, the event, and
    whether the hook found it."""

    script: Path
    args: tuple[str, ...]
    given: Callable[[Folders], dict]
    found: Callable[[Folders, subprocess.CompletedProcess], bool]


def _context(done: subprocess.CompletedProcess) -> str:
    return done.stdout.decode('utf-8', errors='replace')


def _write_anchor(folder: Path) -> None:
    anchors = folder / '.claude' / 'anchors'
    anchors.mkdir(parents=True)
    (anchors / 'move.md').write_text(ANCHOR, encoding='utf-8')


def an_anchor(f: Folders) -> dict:
    _write_anchor(f.right)
    return {'hook_event_name': 'SessionStart', 'source': 'startup'}


def an_anchor_named_from_the_folder(f: Folders) -> dict:
    _write_anchor(f.right / 'app')
    given = {'file_path': 'app/.claude/anchors/move.md'}
    return {'hook_event_name': 'PostToolUse', 'tool_name': 'Write', 'tool_input': given}


def a_uv_project(f: Folders) -> dict:
    (f.right / 'uv.lock').write_bytes(b'')
    command = {'command': 'pip install requests'}
    return {'hook_event_name': 'PreToolUse', 'tool_name': 'Bash', 'tool_input': command}


def a_governed_file(tool: str, **given: str) -> Callable[[Folders], dict]:
    def setup(f: Folders) -> dict:
        (f.right / 'CLAUDE.md').write_text('# rules\n', encoding='utf-8')
        f.env['CLAUDE_CONFIG_DIR'] = str(f.right)
        return {'hook_event_name': 'PreToolUse', 'tool_name': tool, 'tool_input': given}

    return setup


def a_panel(f: Folders) -> dict:
    opened = ('open', 'pilot', '--title', 'The pilot', '--folder', str(f.right))
    done = f.start(PANEL, *opened)
    assert done.returncode == 0, done
    asked = 'Do you want me to delete the old index today?'
    return {'hook_event_name': 'Stop', 'last_assistant_message': asked}


def the_ask_is_kept(f: Folders, done: subprocess.CompletedProcess) -> bool:
    """The check keeps the asks of a session only when a panel covers its folder."""
    state = json.loads((f.data / 'report-form' / 's1.json').read_text(encoding='utf-8'))
    return [ask['text'] for ask in state['asks']] != []


def the_name_of_the_folder(f: Folders) -> dict:
    asked = 'open orders-backfill and fix the readme title'
    return {'hook_event_name': 'UserPromptSubmit', 'prompt': asked}


def the_name_is_no_word(f: Folders, done: subprocess.CompletedProcess) -> bool:
    log = f.data / 'humblepowers-dispatch' / 'dispatch-log.ndjson'
    return json.loads(log.read_text(encoding='utf-8'))['router_hits'] == []


def the_write_is_logged(f: Folders, done: subprocess.CompletedProcess) -> bool:
    """A shell write is logged and let through."""
    log = f.data / 'owner-acts-gate' / 'log.ndjson'
    return log.is_file() and 'shell-write' in log.read_text(encoding='utf-8')


def the_owner_is_recorded(f: Folders, done: subprocess.CompletedProcess) -> bool:
    return (f.right / 'app' / '.claude' / 'anchors' / '.owners.json').is_file()


READERS = {
    'anchor_inject.py': Reader(
        ANCHORS, (), an_anchor, lambda f, done: 'the second table' in _context(done)
    ),
    'anchor_inject.py --post-write, a relative path': Reader(
        ANCHORS, ('--post-write',), an_anchor_named_from_the_folder, the_owner_is_recorded
    ),
    'uv_enforce.py': Reader(UV_ENFORCE, (), a_uv_project, lambda f, done: done.returncode == 2),
    'owner_acts_gate.py, a relative path': Reader(
        OWNER_ACTS,
        ('--pre-tool-use',),
        a_governed_file('Write', file_path='CLAUDE.md', content='none'),
        lambda f, done: '"deny"' in _context(done),
    ),
    'owner_acts_gate.py, a shell write': Reader(
        OWNER_ACTS,
        ('--pre-tool-use',),
        a_governed_file('Bash', command='echo none > CLAUDE.md'),
        the_write_is_logged,
    ),
    'final_block_gate.py': Reader(FINAL_BLOCK, ('--stop',), a_panel, the_ask_is_kept),
    'router.py': Reader(
        DISPATCH, ('--prompt-submit',), the_name_of_the_folder, the_name_is_no_word
    ),
}


def _answers(event_folder: str | None, project: str | None, script_folder: str) -> dict[str, bool]:
    """Whether each hook found what it looks for, with the folders named as given."""

    def found(reader: Reader) -> bool:
        with folders() as f:
            event = {'session_id': 's1', **reader.given(f)}
            if event_folder is not None:
                event['cwd'] = str(getattr(f, event_folder))
            if project is not None:
                f.env['CLAUDE_PROJECT_DIR'] = str(getattr(f, project))
            folder = getattr(f, script_folder)
            done = f.start(reader.script, *reader.args, event=event, folder=folder)
            try:
                return reader.found(f, done)
            except (OSError, ValueError, LookupError):
                return False

    with ThreadPoolExecutor(WORKERS) as pool:
        return dict(zip(READERS, pool.map(found, READERS.values()), strict=True))


def _missed(answers: dict[str, bool], wanted: bool = True) -> list[str]:
    return [name for name, found in answers.items() if found is not wanted]


# ------------------------------------------------------------------------ cases


def test_the_folder_of_the_event_wins():
    missed = _missed(_answers('right', 'wrong', 'other'))
    assert not missed, missed


def test_the_folder_of_the_event_wins_when_the_others_hold_it():
    found = _missed(_answers('wrong', 'right', 'right'), wanted=False)
    assert not found, found


def test_without_it_the_project_is_the_folder():
    missed = _missed(_answers(None, 'right', 'other'))
    assert not missed, missed


def test_without_it_the_folder_of_the_script_does_not_count_beside_the_project():
    found = _missed(_answers(None, 'wrong', 'right'), wanted=False)
    assert not found, found


def test_without_both_it_is_the_folder_of_the_script():
    missed = _missed(_answers(None, None, 'right'))
    assert not missed, missed


def main() -> int:
    cases = [case for name, case in globals().items() if name.startswith('test_')]
    failed = 0
    for case in cases:
        try:
            case()
        except AssertionError as exc:
            failed += 1
            print(f'FAIL {case.__name__}: {exc}')
    if failed:
        print(f'{failed} of {len(cases)} cases failed')
        return 1
    print("ok: the event's folder, then the project, then the script's")
    return 0


if __name__ == '__main__':
    sys.exit(main())
