"""ruff_format runs the `uvx` of the user's PATH, on the project's files, by the project's rules.

Contract under test. The hook opens `uvx` by its name. Windows looks for a program in the current
folder before the PATH unless `NoDefaultCurrentDirectoryInExePath` is set, and an empty, a `.` or
a relative entry of the PATH leads there too. The script may run with the project as its current
folder (started by hand, or from a registration of the user's own), so it does not rely on its
caller to set the variable: a file of the project named `uvx` never runs. The other entries of the
PATH stay as they are, those without a drive, in quotes or on a network included.

The files named by the event are still formatted: a relative path is read from the folder of the
event, else from `CLAUDE_PROJECT_DIR`, else from the script's own, and the settings are the ones
of the project that holds the file.

Stdlib-runnable: `python scripts/test_ruff_format_programs.py` prints `ok:`. It needs `uvx` and
ruff, which uvx downloads when its cache has none.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from test_hooks_folder_python import (
    FORMATTED,
    PLUGINS,
    RUFF_TOML,
    TIMEOUT,
    UNFORMATTED,
    World,
    setup,
    world,
)

PLUGIN = PLUGINS / 'engineering-discipline'
SCRIPT = PLUGIN / 'hooks' / 'ruff_format.py'
WINDOWS = os.name == 'nt'
SEARCH_RULE = 'NoDefaultCurrentDirectoryInExePath'
LEADS_TO_THE_CURRENT_FOLDER = ('', '.', 'tools')


def _batch(*paths: str) -> dict:
    calls = [{'tool_name': 'Edit', 'tool_input': {'file_path': path}} for path in paths]
    return {'hook_event_name': 'PostToolBatch', 'session_id': 's1', 'tool_calls': calls}


def _project(w: World) -> Path:
    w.write(w.repo / 'ruff.toml', RUFF_TOML)
    return w.write(w.repo / 'a.py', UNFORMATTED)


def _by_hand(w: World, payload: dict, folder: Path) -> None:
    answer = w.run([sys.executable, str(SCRIPT)], payload, PLUGIN, folder)
    assert (answer.status, answer.out, answer.err) == (0, '', ''), answer


def _is_formatted(file: Path) -> bool:
    return file.read_bytes().decode('utf-8').replace('\r\n', '\n') == FORMATTED


def _put_uvx(folder: Path, mark: Path) -> None:
    """A `uvx` in `folder` that only writes the PATH it was given to `mark`."""
    folder.mkdir(parents=True, exist_ok=True)
    if not WINDOWS:
        (folder / 'uvx').write_text(f'#!/bin/sh\nprintf %s "$PATH" > "{mark}"\n', encoding='utf-8')
        (folder / 'uvx').chmod(0o755)
        return
    # An interpreter under that name, in an environment of its own, that ends at its start.
    shutil.copy(setup().root / 'environment' / 'Scripts' / 'python.exe', folder / 'uvx.exe')
    shutil.copy(setup().root / 'environment' / 'pyvenv.cfg', folder / 'pyvenv.cfg')
    packages = folder / 'Lib' / 'site-packages'
    packages.mkdir(parents=True)
    packages.joinpath('sitecustomize.py').write_text(
        'import os\n'
        f'with open({str(mark)!r}, "w", encoding="utf-8") as mark:\n'
        '    mark.write(os.environ.get("PATH", ""))\n'
        'os._exit(0)\n',
        encoding='utf-8',
    )
    # A search that follows PATHEXT also takes a batch file.
    (folder / 'uvx.cmd').write_text(f'@echo cmd> "{mark}"\n', encoding='utf-8')


def _opened_by_name(w: World, folder: Path) -> None:
    """Open `uvx` by its name alone from a process in `folder`, as a plain script does."""
    code = "import subprocess; subprocess.run(['uvx', 'ruff', '--version'], capture_output=True)"
    done = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, '-c', code],
        cwd=folder,
        env=w.env(),
        capture_output=True,
        timeout=TIMEOUT,
    )
    assert done.returncode == 0, done


# ------------------------------------------------------------------ the program


def test_a_uvx_in_the_current_folder_does_not_run():
    with world() as w:
        file, mark = _project(w), w.root / 'mark.txt'
        _put_uvx(w.repo, mark)
        if WINDOWS:  # elsewhere the current folder is not searched
            _opened_by_name(w, w.repo)
            assert mark.exists(), 'the control: a plain script would have run it'
            mark.unlink()
        assert SEARCH_RULE.upper() not in {name.upper() for name in w.env()}
        _by_hand(w, _batch(str(file)), w.repo)
        assert not mark.exists(), "the project's uvx ran"
        assert _is_formatted(file), file.read_bytes()


def test_an_entry_of_the_path_that_leads_to_the_current_folder_is_not_searched():
    if not WINDOWS:
        return
    path, ran, unformatted = os.environ['PATH'], [], []
    for entry in LEADS_TO_THE_CURRENT_FOLDER:
        with world() as w:
            file, mark = _project(w), w.root / 'mark.txt'
            _put_uvx(w.repo / entry, mark)
            w.extra = {'PATH': f'{entry};{path}', SEARCH_RULE: '1'}
            _opened_by_name(w, w.repo)
            assert mark.exists(), f'the control: {entry!r} leads to the current folder'
            mark.unlink()
            _by_hand(w, _batch(str(file)), w.repo)
            if mark.exists():
                ran.append(entry)
            elif not _is_formatted(file):
                unformatted.append(entry)
    assert not ran, f"the project's uvx ran, by the entries {ran}"
    assert not unformatted, f'the files were not formatted, with the entries {unformatted}'


def test_the_other_entries_of_the_path_stay():
    """`uvx` is found in an entry with a root and no drive, and is given every other entry."""
    if not WINDOWS:
        return
    with world() as w:
        file, mark = _project(w), w.root / 'mark.txt'
        tools = w.root / 'tools'
        _put_uvx(tools, mark)
        rooted = os.path.splitdrive(tools)[1]
        assert rooted.startswith('\\'), rooted
        # The network entry comes after the one that has uvx, so that no search reaches it.
        others = [r'\Git\cmd', rf'"{w.home}"', r'\\host\share']
        w.extra = {'PATH': ';'.join([rooted, *others])}
        _by_hand(w, _batch(str(file)), w.repo)
        assert mark.exists(), f'no uvx was found in {rooted}'
        given = mark.read_text(encoding='utf-8').split(';')
        lost = [entry for entry in (rooted, *others) if entry not in given]
        assert not lost, f'{lost} not in {given}'


# -------------------------------------------------------------------- the files


def test_a_relative_path_is_read_from_the_folder_of_the_event():
    relative = {
        'a batch': _batch('a.py'),
        'one edit': {'tool_name': 'Edit', 'tool_input': {'file_path': 'a.py'}},
        'a call of another harness': {
            'tool_calls': [
                {
                    'tool_name': 'write',
                    'tool_profile': {
                        'name': 'file.modify',
                        'input': {'operations': [{'kind': 'write', 'path': 'a.py'}]},
                    },
                }
            ]
        },
    }
    missed = []
    for name, payload in relative.items():
        with world() as w:
            file = _project(w)
            w.extra = {'CLAUDE_PROJECT_DIR': str(w.home)}
            _by_hand(w, {**payload, 'cwd': str(w.repo)}, PLUGIN)
            if not _is_formatted(file):
                missed.append(name)
    assert not missed, f'not formatted: {missed}'


def test_without_a_folder_in_the_event_it_is_read_from_the_project():
    with world() as w:
        file = _project(w)
        _by_hand(w, _batch('a.py'), PLUGIN)
        assert _is_formatted(file), file.read_bytes()


def test_without_both_it_is_read_from_the_current_folder():
    with world() as w:
        file = _project(w)
        w.extra = {'CLAUDE_PROJECT_DIR': ''}
        _by_hand(w, _batch('a.py'), w.repo)
        assert _is_formatted(file), file.read_bytes()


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
    print("ok: ruff_format runs the user's uvx on the files of the event")
    return 0


if __name__ == '__main__':
    sys.exit(main())
