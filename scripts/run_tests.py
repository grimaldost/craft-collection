#!/usr/bin/env python3
"""Discover and run every `test_*.py` under plugins/, evals/, and scripts/.

Each test module is self-contained (no pytest required): it prints an `ok:`
line on success (or an explicit `skip: <reason>` when a dependency is
missing) and raises on failure. The sentinel is enforced, not just convention:
a module that exits 0 without printing one ran zero tests (the vacuous-gate
class — e.g. a pytest-fixture-only file that bare python collects nothing
from) and FAILS the suite. Run from the repo root:

    python scripts/run_tests.py [root]

`root` (optional) points the discovery at another tree — used by the runner's
own tests. Exits non-zero if any module fails. Used by CI and the pre-push hook.

Discovery walks the working tree (`rglob`), not the git index, so untracked or
gitignored test files run locally and do not run in CI — the local module count
can legitimately exceed CI's.
"""

from __future__ import annotations

import locale
import os
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEARCH_DIRS = ('plugins', 'evals', 'scripts')


def discover(root: Path = ROOT) -> list[Path]:
    # A virtual environment holds other packages' own tests; they are not ours to run.
    return sorted(
        t
        for d in SEARCH_DIRS
        for t in (root / d).rglob('test_*.py')
        if '.venv' not in t.relative_to(root).parts
    )


def working_tree_state(root: Path) -> str | None:
    """`git status --porcelain` for `root`, or None when it cannot be read.

    GIT_* is scrubbed so `-C` is authoritative: git exports the repository
    location into every hook it runs, and an ambient GIT_DIR would answer about
    the OUTER repository instead -- the same trap the repo scripts scrub for.
    """
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    try:
        proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
            ['git', '-C', str(root), 'status', '--porcelain'],  # noqa: S607 - PATH git
            capture_output=True,
            text=True,
            encoding='utf-8',  # git emits UTF-8; the locale codec would misread it
            errors='replace',
            timeout=60,
            env=env,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None


def main(argv: list[str] | None = None) -> int:
    # A module's output can hold a character this stdout cannot encode. Escape it:
    # the echo would otherwise raise, and the later verdicts would never print.
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0]).resolve() if argv else ROOT
    tests = discover(root)
    if not tests:
        print('no test_*.py files found')
        return 1
    # The cheaper, stronger invariant beside the per-script isolation tests: a
    # full suite run must leave the working tree byte-identical. A test that
    # writes into the repo instead of a temp dir -- or a script that resolves git
    # against the wrong tree and mutates it -- shows up here even when every
    # module passes, which is exactly the shape those failures take.
    before = working_tree_state(root)
    failed: list[str] = []
    for t in tests:
        rel = t.relative_to(root)
        # Each test imports its siblings by module name, so run it from its own dir.
        # Decode with the codec a piped Python child writes in (cp1252 on Windows),
        # which is the decode the runner always had. Not UTF-8, and no
        # PYTHONIOENCODING for the child: several suites reproduce a cp1252 console
        # on purpose, and a forced UTF-8 child would hide the bugs they exist to
        # catch. backslashreplace turns a byte the codec cannot decode into ASCII,
        # so it neither crashes the decode nor the echo of a failing module below.
        proc = subprocess.run(  # noqa: S603 - test paths come from rglob, not user input
            [sys.executable, t.name],
            cwd=t.parent,
            capture_output=True,
            text=True,
            encoding=locale.getpreferredencoding(False),
            errors='backslashreplace',
        )
        has_sentinel = any(line.startswith(('ok:', 'skip:')) for line in proc.stdout.splitlines())
        ok = proc.returncode == 0 and has_sentinel
        # Flushed: a piped stdout is buffered, and a long run would show nothing until it ends.
        print(f'{"PASS" if ok else "FAIL"} {rel}', flush=True)
        if not ok:
            if proc.returncode == 0:
                print(
                    "  exit 0 without an 'ok:'/'skip:' sentinel on stdout — "
                    'the module ran zero tests (vacuous pass)'
                )
            # Both on stdout, so the reason stays under its own FAIL line. Indented: a module
            # may print another suite's report, and only this runner's verdicts start at
            # column zero. A block that ends mid-line is closed, so it cannot swallow the
            # line that follows.
            for block in (proc.stdout, proc.stderr):
                if block:
                    echo = textwrap.indent(block, '    ')
                    sys.stdout.write(echo if echo.endswith('\n') else f'{echo}\n')
            sys.stdout.flush()
            failed.append(str(rel))
    print('---')
    print(f'{len(tests) - len(failed)}/{len(tests)} passed')
    after = working_tree_state(root)
    if before is not None and after is not None and before != after:
        print('WORKING TREE CHANGED during the suite run (tests must not write into the repo):')
        before_lines = set(before.splitlines())
        for line in after.splitlines():
            if line not in before_lines:
                print(f'  + {line}')
        after_lines = set(after.splitlines())
        for line in before.splitlines():
            if line not in after_lines:
                print(f'  - {line}')
        return 1
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
