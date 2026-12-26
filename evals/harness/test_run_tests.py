"""Self-contained checks for scripts/run_tests.py — the pre-push/CI runner.

The gate under test: a module that exits 0 without printing an `ok:` (or an
explicit `skip:`) sentinel ran zero tests and must FAIL the suite. This is the
vacuous-gate class — a pytest-fixture-only module under bare python collects
nothing, prints nothing, exits 0, and a green suite hides a disconnected
safety net (test_anchor_inject shipped that way for three releases).
"""

from __future__ import annotations

import locale
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

RUNNER = Path(__file__).resolve().parents[2] / 'scripts' / 'run_tests.py'


# What the runner puts before every line it echoes from a failing module.
_ECHO = '    '


def _suite_env(**extra: str) -> dict[str, str]:
    """This environment with color off, whatever the caller's shell asks for: a colored
    traceback carries escape codes even through a pipe, and no line would match."""
    env = {k: v for k, v in os.environ.items() if k not in ('FORCE_COLOR', 'PYTHON_COLORS')}
    return {**env, 'NO_COLOR': '1', **extra}


def _run_suite(root: Path, **extra_env: str) -> subprocess.CompletedProcess:
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(RUNNER), str(root)],
        capture_output=True,
        text=True,
        timeout=120,
        env=_suite_env(**extra_env),
    )


def _fixture(root: Path, name: str, body: str) -> None:
    d = root / 'plugins' / 'x'
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(body, encoding='utf-8')


def test_silent_exit0_module_fails_the_suite():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # exits 0 with a line on each stream and no sentinel
        body = "import sys\nprint('note on stdout')\nprint('note on stderr', file=sys.stderr)\n"
        _fixture(root, 'test_silent.py', body)
        proc = _run_suite(root)
    assert proc.returncode == 1, proc.stdout
    assert 'FAIL' in proc.stdout and 'test_silent.py' in proc.stdout
    assert 'sentinel' in proc.stdout  # the reason is named, not just a bare FAIL
    lines = proc.stdout.splitlines()
    fail = next(i for i, ln in enumerate(lines) if ln.startswith('FAIL '))
    assert 'sentinel' in lines[fail + 1], proc.stdout  # the reason stays right under the verdict
    assert f'{_ECHO}note on stdout' in lines, proc.stdout + proc.stderr
    assert f'{_ECHO}note on stderr' in lines, proc.stdout + proc.stderr


def test_ok_and_skip_sentinels_pass():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _fixture(root, 'test_good.py', "print('ok: good')\n")
        _fixture(root, 'test_skipped.py', "print('skip: optional dependency not installed')\n")
        proc = _run_suite(root)
    assert proc.returncode == 0, proc.stdout
    assert proc.stdout.count('PASS') == 2


def test_raising_module_still_fails():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _fixture(root, 'test_boom.py', "print('ok: lies')\nraise AssertionError('boom')\n")
        proc = _run_suite(root)
    assert proc.returncode == 1
    assert 'FAIL' in proc.stdout  # a sentinel never outweighs a non-zero exit


def test_an_undecodable_byte_in_module_output_does_not_crash_the_runner():
    """The runner decodes each module's output with the codec a piped Python child
    writes in. One byte that codec cannot decode used to raise inside the runner and
    lose the rest of the report; it now arrives as a backslash escape, which also
    keeps the echo of a failing module writable to a cp1252 console. 0x81 is
    undefined in cp1252 and invalid alone in UTF-8, so this reproduces on a Windows
    console and on a UTF-8 CI runner alike."""
    codec = locale.getpreferredencoding(False)
    try:
        b'\x81'.decode(codec)
        reproduces = False
    except UnicodeDecodeError:
        reproduces = True
    emit = "import sys\nsys.stdout.buffer.write(b'\\x81\\n')\nsys.stdout.buffer.flush()\n"
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _fixture(root, 'test_bytes_pass.py', emit + "print('ok: survived')\n")
        _fixture(root, 'test_bytes_fail.py', emit + "raise AssertionError('boom')\n")
        proc = _run_suite(root)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert '1/2 passed' in proc.stdout, proc.stdout + proc.stderr
    lines = proc.stdout.splitlines()
    assert any(ln.startswith('PASS ') and 'test_bytes_pass.py' in ln for ln in lines), lines
    assert any(ln.startswith('FAIL ') and 'test_bytes_fail.py' in ln for ln in lines), lines
    if reproduces:
        assert '\\x81' in proc.stdout, proc.stdout


def _git(cwd: Path, *args: str) -> None:
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env['GIT_CONFIG_GLOBAL'] = os.devnull
    env['GIT_CONFIG_SYSTEM'] = os.devnull
    subprocess.run(  # noqa: S603 - fixed argv, no shell
        ['git', '-C', str(cwd), *args],  # noqa: S607 - git resolved from PATH
        check=True,
        capture_output=True,
        timeout=60,
        env=env,
    )


def test_a_test_that_dirties_the_repo_fails_the_suite():
    """The cheaper, stronger invariant beside the per-script GIT_* isolation
    tests: a full run leaves the working tree byte-identical. A module that
    writes into the repo instead of a temp dir passes on its own and is caught
    only here -- and it is made to fail on purpose, since a clean-tree assertion
    that has never gone red proves nothing."""
    if not shutil.which('git'):
        return
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _git(root, 'init', '-q')
        body = (
            'import pathlib\n'
            "pathlib.Path(__file__).parent.joinpath('residue.txt').write_text('x')\n"
            "print('ok: but it left something behind')\n"
        )
        _fixture(root, 'test_writes.py', body)
        _git(root, 'add', '-A')
        _git(root, '-c', 'user.email=t@t', '-c', 'user.name=t', 'commit', '-qm', 'fixture')
        proc = _run_suite(root)
    assert proc.returncode == 1, proc.stdout
    assert 'WORKING TREE CHANGED' in proc.stdout, proc.stdout
    assert 'residue.txt' in proc.stdout, proc.stdout


# The second module of the flush tests. It passes only if the marker appears while
# it is still running: the wait is where it gives up, not what proves the flush.
_WAITS_FOR_MARKER = (
    'import pathlib, time\n'
    "marker = pathlib.Path(__file__).with_name('read.marker')\n"
    'for _ in range(600):\n'
    '    if marker.exists():\n'
    '        break\n'
    '    time.sleep(0.05)\n'
    "assert marker.exists(), 'gave up waiting for the reader'\n"
    "print('ok: the reader answered while this module ran')\n"
)


def _read_while_the_next_module_runs(first_body: str, awaited: str) -> None:
    """Run a suite of `first_body` and a module that waits for the reader; create the
    marker only once a line starting with `awaited` has come through the pipe."""
    # PYTHONUNBUFFERED would flush on the runner's behalf and hide a missing flush.
    env = {k: v for k, v in _suite_env().items() if k != 'PYTHONUNBUFFERED'}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _fixture(root, 'test_a_first.py', first_body)
        _fixture(root, 'test_b_waits.py', _WAITS_FOR_MARKER)
        with subprocess.Popen(  # noqa: S603 - fixed argv, no shell
            [sys.executable, str(RUNNER), str(root)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        ) as proc:
            seen = []
            while line := proc.stdout.readline():
                seen.append(line)
                if line.startswith(awaited):
                    break
            (root / 'plugins' / 'x' / 'read.marker').touch()
            out = ''.join(seen) + proc.stdout.read()
    lines = out.splitlines()
    assert any(ln.startswith('PASS ') and 'test_b_waits.py' in ln for ln in lines), out


def test_a_verdict_is_readable_while_the_next_module_runs():
    _read_while_the_next_module_runs("print('ok: first')\n", 'PASS ')


def test_a_failure_reason_is_readable_while_the_next_module_runs():
    body = "raise AssertionError('early reason')\n"
    _read_while_the_next_module_runs(body, f'{_ECHO}AssertionError: ')


def test_a_failing_module_reason_is_on_stdout_under_its_own_fail_line():
    body = "print('said on stdout')\nraise AssertionError('the reason it failed')\n"
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _fixture(root, 'test_a_boom.py', body)
        _fixture(root, 'test_b_good.py', "print('ok: good')\n")
        proc = _run_suite(root)
    lines = proc.stdout.splitlines()
    fail = next(i for i, ln in enumerate(lines) if ln.startswith('FAIL '))
    verdict = next(i for i, ln in enumerate(lines) if ln.startswith('PASS '))
    block = lines[fail + 1 : verdict]
    said, reason = f'{_ECHO}said on stdout', f'{_ECHO}AssertionError: the reason it failed'
    assert said in block, proc.stdout + proc.stderr
    assert reason in block, proc.stdout + proc.stderr
    assert block.index(said) < block.index(reason)  # stdout first, then stderr


def test_the_callers_color_settings_do_not_reach_the_suite_under_test():
    with mock.patch.dict(os.environ, {'FORCE_COLOR': '1', 'PYTHON_COLORS': '1'}):
        test_a_failing_module_reason_is_on_stdout_under_its_own_fail_line()


def test_echoed_output_cannot_be_read_as_a_verdict_of_the_runner():
    """A failing module may print another suite's report, as this one's own asserts do. The
    form feed starts a new line for `str.splitlines`, so what follows it is indented too."""
    report = 'PASS plugins/x/test_ghost.py\nFAIL plugins/x/test_ghost.py\n---\n7/9 passed\n'
    report += 'cut\x0cPASS plugins/x/test_ghost.py\n'
    body = f'import sys\nsys.stdout.write({report!r})\nsys.stderr.write({report!r})\nsys.exit(1)\n'
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _fixture(root, 'test_a_nested.py', body)
        _fixture(root, 'test_b_good.py', "print('ok: good')\n")
        proc = _run_suite(root)
    lines = proc.stdout.splitlines()
    assert sum('test_ghost.py' in ln for ln in lines) == 6, proc.stdout + proc.stderr
    flush_left = [ln for ln in lines if ln and not ln.startswith(_ECHO)]
    assert len(flush_left) == 4, flush_left
    fail, verdict, rule, total = flush_left
    assert fail.startswith('FAIL ') and 'test_a_nested.py' in fail, flush_left
    assert verdict.startswith('PASS ') and 'test_b_good.py' in verdict, flush_left
    assert (rule, total) == ('---', '1/2 passed'), flush_left


def test_output_cut_mid_line_does_not_swallow_the_next_line():
    body = (
        'import sys\n'
        "sys.stdout.write('half a line out')\n"
        "sys.stderr.write('half a line err')\n"
        'sys.exit(3)\n'
    )
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _fixture(root, 'test_a_cut.py', body)
        _fixture(root, 'test_b_good.py', "print('ok: good')\n")
        proc = _run_suite(root)
    lines = proc.stdout.splitlines()
    assert f'{_ECHO}half a line out' in lines, proc.stdout + proc.stderr
    assert f'{_ECHO}half a line err' in lines, proc.stdout + proc.stderr
    assert any(ln.startswith('PASS ') and 'test_b_good.py' in ln for ln in lines), lines


def test_a_character_stdout_cannot_encode_does_not_lose_the_later_verdicts():
    """A module's stderr is echoed to the runner's stdout, which is strict unless told
    otherwise: a letter outside its codec raised there and ended the report. The module
    writes bytes, since its own stderr would escape the letter before the runner saw it."""
    body = (
        'import locale, sys\n'
        "sys.stderr.buffer.write('\\u00e9\\n'.encode(locale.getpreferredencoding(False)))\n"
        'sys.exit(1)\n'
    )
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _fixture(root, 'test_a_accent.py', body)
        _fixture(root, 'test_b_good.py', "print('ok: good')\n")
        proc = _run_suite(root, PYTHONIOENCODING='ascii')
    assert '1/2 passed' in proc.stdout, proc.stdout + proc.stderr
    lines = proc.stdout.splitlines()
    assert any(ln.startswith('PASS ') and 'test_b_good.py' in ln for ln in lines), lines
    assert f'{_ECHO}\\xe9' in lines, lines


if __name__ == '__main__':
    test_silent_exit0_module_fails_the_suite()
    test_ok_and_skip_sentinels_pass()
    test_raising_module_still_fails()
    test_an_undecodable_byte_in_module_output_does_not_crash_the_runner()
    test_a_test_that_dirties_the_repo_fails_the_suite()
    test_a_verdict_is_readable_while_the_next_module_runs()
    test_a_failure_reason_is_readable_while_the_next_module_runs()
    test_a_failing_module_reason_is_on_stdout_under_its_own_fail_line()
    test_the_callers_color_settings_do_not_reach_the_suite_under_test()
    test_echoed_output_cannot_be_read_as_a_verdict_of_the_runner()
    test_output_cut_mid_line_does_not_swallow_the_next_line()
    test_a_character_stdout_cannot_encode_does_not_lose_the_later_verdicts()
    print('ok: run_tests gate checks passed')
