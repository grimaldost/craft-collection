"""Self-contained checks for scripts/run_folder_tests.py, the runner of one folder's tests.

The `model-routes` CI job runs a plugin's hooks tests with it on Linux and on Windows, so
each case here is a way that step has to go red: a module that exits non-zero, a module
that exits 0 having printed no `ok:` or `skip:` line, a folder with no test in it.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

RUNNER = Path(__file__).resolve().parent / 'run_folder_tests.py'


def _run(*folders: Path) -> subprocess.CompletedProcess:
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(RUNNER), *map(str, folders)],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='backslashreplace',
        timeout=120,
    )


def _write(folder: Path, name: str, body: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(body, encoding='utf-8', newline='\n')


def test_ok_and_skip_modules_pass():
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td) / 'a folder'
        _write(folder, 'test_good.py', "print('ok: good')\n")
        _write(folder, 'test_skipped.py', "print('skip: no dependency')\n")
        proc = _run(folder)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert '2/2 passed' in proc.stdout, proc.stdout


def test_a_module_without_a_sentinel_fails():
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        _write(folder, 'test_good.py', "print('ok: good')\n")
        _write(folder, 'test_silent.py', "print('all of it is ok: really')\n")
        proc = _run(folder)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert 'FAIL test_silent.py' in proc.stdout, proc.stdout
    assert 'printed no ok: or skip: line' in proc.stdout, proc.stdout
    assert '1/2 passed' in proc.stdout, proc.stdout


def test_a_non_zero_exit_fails_whatever_was_printed():
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        _write(folder, 'test_boom.py', "print('ok: early')\nraise AssertionError('boom')\n")
        _write(folder, 'test_good.py', "print('ok: good')\n")
        proc = _run(folder)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert 'FAIL test_boom.py' in proc.stdout, proc.stdout
    assert 'PASS test_good.py' in proc.stdout, 'the run stopped at the first failure'
    assert 'boom' in proc.stderr, 'the failing module lost its traceback'


def test_a_folder_with_no_test_fails():
    with tempfile.TemporaryDirectory() as td:
        empty, full = Path(td) / 'empty', Path(td) / 'full'
        _write(empty / 'nested', 'test_below.py', "print('ok: below')\n")
        _write(full, 'test_good.py', "print('ok: good')\n")
        proc = _run(full, empty)
        missing = _run(Path(td) / 'missing')
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert 'no test_*.py directly in' in proc.stdout, proc.stdout
    assert missing.returncode == 1, missing.stdout + missing.stderr


def test_each_module_runs_from_its_own_folder():
    body = "from pathlib import Path\nassert Path('beside.txt').is_file()\nprint('ok: cwd')\n"
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        _write(folder, 'test_cwd.py', body)
        _write(folder, 'beside.txt', 'x\n')
        proc = _run(folder)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def main() -> int:
    test_ok_and_skip_modules_pass()
    test_a_module_without_a_sentinel_fails()
    test_a_non_zero_exit_fails_whatever_was_printed()
    test_a_folder_with_no_test_fails()
    test_each_module_runs_from_its_own_folder()
    print('ok: run_folder_tests')
    return 0


if __name__ == '__main__':
    sys.exit(main())
