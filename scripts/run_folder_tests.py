#!/usr/bin/env python3
"""Run every `test_*.py` that sits directly in the folders given, each under plain `python`.

    python scripts/run_folder_tests.py plugins/humblepowers/hooks

`run_tests.py` searches only `plugins`, `evals` and `scripts` below the root it is given,
so it finds nothing when pointed at a folder that holds its tests directly. This runs such
a folder by the same rule: a module fails on a non-zero exit, and also on an exit 0 with no
line starting `ok:` or `skip:`, because it then ran no test. A folder with no test module
fails too. It is Python and not a shell loop so that the CI job that calls it does the same
on Linux and on Windows. Exits 1 if anything failed, 0 otherwise.
"""

from __future__ import annotations

import argparse
import locale
import subprocess
import sys
from pathlib import Path


def run_module(test: Path) -> bool:
    """Run one test module from its own folder and print its verdict."""
    # The decode is the one run_tests.py explains: the codec a piped Python child writes in,
    # with any byte it cannot decode turned into an ASCII escape.
    proc = subprocess.run(  # noqa: S603 - fixed argv, the path comes from a glob
        [sys.executable, test.name],
        cwd=test.parent,
        capture_output=True,
        text=True,
        encoding=locale.getpreferredencoding(False),
        errors='backslashreplace',
    )
    sentinel = any(line.startswith(('ok:', 'skip:')) for line in proc.stdout.splitlines())
    ok = proc.returncode == 0 and sentinel
    print(f'{"PASS" if ok else "FAIL"} {test.name}')
    if proc.returncode == 0 and not sentinel:
        print('  exit 0, but it printed no ok: or skip: line, so it ran no test')
    if not ok:
        print(proc.stdout, end='', flush=True)
        print(proc.stderr, end='', file=sys.stderr, flush=True)
    return ok


def run_folder(folder: Path) -> bool:
    """Run the test modules directly in `folder`; False when one fails or there is none."""
    tests = sorted(folder.glob('test_*.py'))
    if not tests:
        print(f'FAIL no test_*.py directly in {folder.as_posix()}')
        return False
    passed = sum([run_module(test) for test in tests])
    print(f'{passed}/{len(tests)} passed in {folder.as_posix()}')
    return passed == len(tests)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Run the test_*.py files directly in folders.')
    parser.add_argument('folders', nargs='+', type=Path, metavar='FOLDER')
    results = [run_folder(folder.resolve()) for folder in parser.parse_args(argv).folders]
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
