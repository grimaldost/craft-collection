#!/usr/bin/env python3
"""Run `python -m harness_kit ARGS` with the checker clock stopped, for tests of real packs.

A pack test builds a policy, records a note and judges an act through the kit
in a child process, and its checker (a real core, compiled from source) must
load and answer. Under load that can take longer than the pack's `budget_ms`,
and the kit would then refuse for a reason the test is not about. This
launcher patches `harness_kit.checkers` before the kit runs:

- `_run` waits up to `HANG_S` (60 s) whatever wait the kit asks for; past
  that it returns the same `running` state as before, so the kit refuses and
  the test fails. It limits only a real hang and never makes a test pass;
- the module's clock does not move, so the total budget a judgement or a note
  subtracts per call is never used up by slow calls.

A checker that does not execute, or defines no `check`, still makes the kit
refuse: that is state, not time. The time refusal itself is tested in
process by `test_checkers.py`.

Usage: `python stopped_clock_kit.py ARGS...` in place of
`python -m harness_kit ARGS...`, with `harness_kit` importable. A test that
loads a pack's checker in its own process does it inside `stopped_clock()`,
which applies the same two patches for the length of a block.
"""

from __future__ import annotations

import os
import runpy
import sys
import time
import types
from collections.abc import Iterator
from contextlib import contextmanager

HANG_S = 60.0


class _StoppedClock(types.ModuleType):
    """The `time` module with `monotonic` and `perf_counter` held at their first reading."""

    def __init__(self) -> None:
        super().__init__('time')
        self._mono = time.monotonic()
        self._perf = time.perf_counter()

    def monotonic(self) -> float:
        return self._mono

    def perf_counter(self) -> float:
        return self._perf

    def __getattr__(self, name: str):
        return getattr(time, name)


def _patch():
    """Apply the two patches to `harness_kit.checkers`; return what they replaced."""
    from harness_kit import checkers

    saved = (checkers._run, checkers.time)
    real_run = checkers._run

    def run_until_hang(target, wait_s: float):
        return real_run(target, HANG_S)

    checkers._run = run_until_hang
    checkers.time = _StoppedClock()
    return saved


@contextmanager
def stopped_clock() -> Iterator[None]:
    """The checker clock stopped and `_run` waiting up to `HANG_S`, for one block."""
    from harness_kit import checkers

    saved = _patch()
    try:
        yield
    finally:
        checkers._run, checkers.time = saved


def main() -> None:
    # As `python -m` does, the working folder is first on the path, not this one.
    sys.path[0] = os.getcwd()
    _patch()
    sys.argv = ['harness_kit', *sys.argv[1:]]
    runpy.run_module('harness_kit', run_name='__main__', alter_sys=True)


if __name__ == '__main__':
    main()
