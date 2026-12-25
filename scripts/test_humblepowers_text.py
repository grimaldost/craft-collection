"""Pins rules of two humblepowers bodies that an edit could lose without any
other check failing: the word budget counts words and the validator resolves
references, and neither reads what a rule says.

- brainstorming, step 1 (T296a): a design reads the source of everything it
  asserts or asks about, not only the area's decision records.

Stdlib-runnable: `python scripts/test_humblepowers_text.py` prints `ok:`.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / 'plugins' / 'humblepowers' / 'skills'
BRAINSTORMING = SKILLS / 'brainstorming' / 'SKILL.md'

STEP_ONE_SENTENCE = (
    'Read the source of everything the design asserts or asks about: ADRs and invariants, '
    'the code of each repository it will change, the current text of any rule it says exists; '
    'a conflict with an Accepted invariant is raised, never softened.'
)


def _flat(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()


def _body(path: Path) -> str:
    return path.read_text(encoding='utf-8').split('---', 2)[2]


def test_brainstorming_step_one_reads_the_source_of_what_the_design_asserts():
    steps = re.split(r'(?m)^(?=\d\. )', _body(BRAINSTORMING))
    first = [s for s in steps if s.startswith('1. ')]
    assert len(first) == 1, f'brainstorming has {len(first)} step 1'
    assert STEP_ONE_SENTENCE in _flat(first[0]), 'step 1 lacks the T296a sentence'


if __name__ == '__main__':
    failures = 0
    for _name, _fn in list(globals().items()):
        if _name.startswith('test_') and callable(_fn):
            try:
                _fn()
            except AssertionError as exc:
                failures += 1
                print(f'FAIL {_name}: {exc}')
    if failures:
        sys.exit(1)
    print('ok: the humblepowers bodies carry their pinned rules')
