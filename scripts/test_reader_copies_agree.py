"""The two copies of the shared call reader are byte-identical.

Plugins cannot import each other, so engineering-discipline ships its own copy of
session-workflow's `hooks/tool_call.py`. The hooks of both plugins must read one payload
the same way, and nothing else would notice a change made to one copy alone.

Stdlib-runnable: `python scripts/test_reader_copies_agree.py` prints `ok:`.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL = 'plugins/session-workflow/hooks/tool_call.py'
COPY = 'plugins/engineering-discipline/hooks/tool_call.py'


def test_the_two_reader_copies_are_byte_identical():
    assert (ROOT / COPY).read_bytes() == (ROOT / ORIGINAL).read_bytes(), (
        f'{COPY} differs from {ORIGINAL}: change the two together'
    )


if __name__ == '__main__':
    test_the_two_reader_copies_are_byte_identical()
    print('ok: the two copies of the call reader agree')
