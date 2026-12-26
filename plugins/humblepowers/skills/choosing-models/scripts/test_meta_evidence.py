#!/usr/bin/env python3
"""Pins for what `models.toml` keeps and for the dated calibration note (no pytest required).

`models.toml` holds the model rows and two dates, nothing that routes a task. What was
measured under the retired score is in one dated note under references/: each cell it states
with an interval is recomputed here from its counts, the note says that nothing in it routes a
task, and no other file of the skill sends a reader to the retired rubric.
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import tomllib

SKILL = Path(__file__).resolve().parent.parent
MODELS = SKILL / 'models.toml'
NOTE = SKILL / 'references' / '2026-12-25-calibration-history.md'
Z95 = 1.959964


def _models() -> dict:
    with MODELS.open('rb') as fh:
        return tomllib.load(fh)


def _note() -> str:
    return ' '.join(NOTE.read_text(encoding='utf-8').split())


def _wilson(k: int, n: int) -> tuple[float, float]:
    p = k / n
    den = 1 + Z95 * Z95 / n
    centre = (p + Z95 * Z95 / (2 * n)) / den
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95 * Z95 / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def test_models_toml_keeps_the_rows_and_two_dates():
    data = _models()
    assert set(data) == {'meta', 'models'}, sorted(data)
    assert set(data['meta']) == {'last_reviewed', 'review_by'}, sorted(data['meta'])


def test_stated_intervals_follow_from_their_counts():
    note = _note()
    for k, n in ((10, 10), (16, 16), (2, 16)):
        lo, hi = _wilson(k, n)
        stated = rf'\b{k}/{n}\b[^|]{{0,40}}?\[{lo:.2f}, {hi:.2f}\]'
        assert re.search(stated, note), f'{k}/{n} without [{lo:.2f}, {hi:.2f}]'


def test_the_note_is_history():
    note = _note()
    assert 'Dated 2026-12-25 and not maintained' in note
    assert 'Nothing here routes a task today' in note


def test_the_note_cites_no_path_of_another_repository():
    for fragment in ('.jsonl', 'ledger/', 'docs/reports/', 'docs/specs/'):
        assert fragment not in _note(), f'path fragment {fragment!r}'


def test_nothing_points_at_the_retired_rubric():
    for path in (SKILL / 'SKILL.md', MODELS, *(SKILL / 'references').glob('*.md')):
        if path != NOTE:
            said = path.read_text(encoding='utf-8')
            hit = re.search(r'scoring-rubric|\[thresholds\]|score=|\brubric\b', said)
            assert not hit, f'{path.name} still points at the retired score: {hit.group(0)}'


def main() -> int:
    test_models_toml_keeps_the_rows_and_two_dates()
    test_stated_intervals_follow_from_their_counts()
    test_the_note_is_history()
    test_the_note_cites_no_path_of_another_repository()
    test_nothing_points_at_the_retired_rubric()
    print('ok: meta_evidence')
    return 0


if __name__ == '__main__':
    sys.exit(main())
