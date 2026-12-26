#!/usr/bin/env python3
"""Pins for the shipped lineup in models.toml (no pytest required).

The rows no longer route a task: they translate a tier word for the surfaces that still take
one. The shipped model per tier is pinned here and changed only together with this test. The
factory table of the model-choice command names the same models, so the two are held equal
while both exist. A row's note says what is not measured of its model.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import tomllib

SKILL = Path(__file__).resolve().parent.parent
MODELS = SKILL / 'models.toml'
FACTORY = SKILL / 'factory-routes.json'
NOTE = SKILL / 'references' / '2026-12-25-calibration-history.md'

EXPECTED = {
    'weak': ('claude-haiku-5-5', 'Haiku 5.5'),
    'mid': ('claude-sonnet-5-6', 'Sonnet 5.6'),
    'strong': ('claude-opus-5-6', 'Opus 5.6'),
    'frontier': ('claude-fable-5-2', 'Fable 5.2'),
}

# What each tier's row is in the factory table: the class its grant admits, and whether
# the route is kept to the main session.
FACTORY_ROLE = {
    'weak': ('enumerated', False),
    'mid': ('bounded', False),
    'strong': ('open', False),
    'frontier': ('open', True),
}


def _data() -> dict:
    with MODELS.open('rb') as fh:
        return tomllib.load(fh)


def _row(tier: str) -> dict:
    return next(m for m in _data()['models'] if m['tier'] == tier)


def test_shipped_lineup_per_tier():
    for tier, (api, display) in EXPECTED.items():
        row = _row(tier)
        assert row['api_string'] == api, f'{tier}: {row["api_string"]} != {api}'
        assert row['display'] == display, f'{tier}: {row["display"]} != {display}'


def test_rows_equal_the_factory_table():
    routes = json.loads(FACTORY.read_text(encoding='utf-8'))['routes']
    shipped = {
        (
            route['model'],
            route['launch_model'],
            route['grants'][0]['class'],
            route['main_session_only'],
        )
        for route in routes
    }
    rows = {
        (row['api_string'], row['harness_alias'], *FACTORY_ROLE[row['tier']])
        for row in _data()['models']
    }
    assert rows == shipped, f'models.toml {sorted(rows)} != factory table {sorted(shipped)}'


def test_new_rows_mark_unmeasured_what_is_unmeasured():
    for tier in EXPECTED:
        notes = _row(tier)['notes']
        assert 'supersedes' in notes, f'{tier} note does not name the superseded model'
    for tier in ('weak', 'mid'):
        assert 'unmeasured' in _row(tier)['notes'], f'{tier} note does not mark what is unmeasured'
    weak = _row('weak')['notes']
    assert 'measured 2026-10-08' in weak, 'weak note lacks the alias measurement'
    assert 'legacy' in weak, 'weak note does not name the superseded model as legacy'
    assert '200K' not in weak, 'Haiku 4.5 context window carried over'


def test_rows_new_on_2026_12_25_claim_no_alias_measurement():
    for tier in ('mid', 'strong', 'frontier'):
        notes = _row(tier)['notes']
        assert 'read 2026-12-25' in notes, f'{tier} note does not date its reading'
        assert 'which id the harness alias resolves to is not measured' in notes, tier


def test_the_dated_note_records_the_change_of_2026_12_25():
    lines = NOTE.read_text(encoding='utf-8').splitlines()
    rows = [line for line in lines if line.startswith('| 2026-12-25 |')]
    assert len(rows) == 1, f'{len(rows)} rows for the change of 2026-12-25'
    for api in ('claude-sonnet-5-6', 'claude-opus-5-6', 'claude-fable-5-2'):
        assert api in rows[0], f'{api} is not in the row'
    said = '`last_reviewed` moves with the release that carries these rows'
    assert said in rows[0], rows[0]


def test_review_stamp():
    meta = _data()['meta']
    assert meta['last_reviewed'] == '2026-10-08', meta['last_reviewed']
    assert meta['review_by'] == '2027-01-08', meta['review_by']


def main() -> int:
    test_shipped_lineup_per_tier()
    test_rows_equal_the_factory_table()
    test_rows_new_on_2026_12_25_claim_no_alias_measurement()
    test_new_rows_mark_unmeasured_what_is_unmeasured()
    test_the_dated_note_records_the_change_of_2026_12_25()
    test_review_stamp()
    print('ok: shipped_lineup')
    return 0


if __name__ == '__main__':
    sys.exit(main())
