"""Outside Windows, a PATH entry with no root does not lead ruff_format to the open folder.

Contract under test. The script may run with a project as its current folder (started by hand, or
from a registration of the user's own). An empty, a `.` or a relative entry of the PATH is read
from the folder in which a program is started, so the hook starts `uvx` in its own folder: a file
of the project named `uvx` never runs, and the one of a later entry does.

On Windows the hook leaves such an entry out, which `test_ruff_format_programs.py` covers.

Runnable with pytest or `python test_ruff_format_path_entry.py`. It needs no uv: both programs
named `uvx` here only leave a mark.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'ruff_format.py'
ENTRIES = ('', '.', 'tools')


def _put_uvx(folder: Path, mark: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'uvx').write_text(f'#!/bin/sh\n: > "{mark}"\n', encoding='utf-8')
    (folder / 'uvx').chmod(0o755)


def _started(entry: str) -> tuple[list[str], list[str]]:
    """Which `uvx` starts with `entry` before the user's own in the PATH: by its name alone in the
    project, as a plain script does (the control), and by the hook."""
    with tempfile.TemporaryDirectory() as name:
        root = Path(name).resolve()
        project, tools = root / 'project', root / 'tools'
        _put_uvx(project / entry, root / 'of the project')
        _put_uvx(tools, root / 'of the user')
        (project / 'ruff.toml').write_text('', encoding='utf-8')
        file = project / 'a.py'
        file.write_text('x = 1\n', encoding='utf-8')
        env = {
            **os.environ,
            'PATH': f'{entry}:{tools}:/usr/bin:/bin',
            'ENGINEERING_DISCIPLINE_STATE_DIR': name,
        }
        edit = {'tool_name': 'Edit', 'tool_input': {'file_path': str(file)}}
        event = json.dumps({'cwd': str(project), 'tool_calls': [edit]}).encode('utf-8')
        plain = [sys.executable, '-c', "import subprocess; subprocess.run(['uvx'])"]
        seen = []
        for argv in (plain, [sys.executable, str(SCRIPT)]):
            done = subprocess.run(  # noqa: S603 - fixed argv, no shell
                argv, input=event, cwd=project, env=env, capture_output=True, timeout=60
            )
            assert (done.returncode, done.stderr) == (0, b''), done
            marks = sorted(root.glob('of the *'))
            seen.append([mark.name for mark in marks])
            for mark in marks:
                mark.unlink()
        return seen[0], seen[1]


def test_an_entry_with_no_root_does_not_lead_to_the_project():
    if os.name == 'nt':
        return
    seen = {entry: _started(entry) for entry in ENTRIES}
    assert all(seen[entry] == (['of the project'], ['of the user']) for entry in ENTRIES), seen


if __name__ == '__main__':
    test_an_entry_with_no_root_does_not_lead_to_the_project()
    print('ok: an entry of the PATH with no root does not lead to the open folder')
