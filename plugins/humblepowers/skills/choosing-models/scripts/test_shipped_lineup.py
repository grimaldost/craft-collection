#!/usr/bin/env python3
"""Pins for the shipped lineup in models.toml (no pytest required).

The tier rows are what a direct-API or series-file author reads, so the shipped
model per tier is pinned here and changed only together with this test. The factory
table of the model-choice command names the same models, so the two are held equal
while both exist. The calibration note has to say that the three earlier runs predate
the 5.5 lineup and record the 2026-10-25 run on it: no threshold moves, the cut verdict
is inconclusive, the floor verdict is LIFT, and the task bank is saturated. The cost
rows no longer call the 5.5 tiers unmeasured.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import tomllib

SKILL = Path(__file__).resolve().parent.parent
MODELS = SKILL / 'models.toml'
FACTORY = SKILL / 'factory-routes.json'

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


def test_calibration_note_records_the_5_5_run():
    data = _data()
    calibration = data['meta']['calibration']
    assert '\n' not in calibration
    assert 'predate the 5.5 lineup' in calibration, 'calibration note missing'
    for needle in (
        'run of 2026-10-25',
        '450 scored trials',
        'moves no threshold',
        'Cut verdict inconclusive',
        'LIFT: Haiku 5.5 read A',
        'effort high only',
        'gated PR implementers, gate runners and exploration agents are unmeasured',
        'verifier and challenger roles stay strong',
        "the rubric's cross-shape and role floors are unaffected",
        'CLAUDE_CODE_SUBAGENT_MODEL=sonnet',
        'saturated',
        'one-sided Fisher p = 1.0',
    ):
        assert needle in calibration, needle
    assert data['thresholds']['weak'] == '0-25', 'LIFT moves no threshold'
    for tier in ('weak', 'mid', 'strong'):
        assert 'unmeasured' not in data['typical_cost'][tier], f'{tier} cost still unmeasured'
        assert '2026-10-25' in data['typical_cost'][tier], f'{tier} cost not dated'


def test_calibration_floor_verdict_names_the_variable_by_its_mechanism():
    calibration = _data()['meta']['calibration']
    assert '\n' not in calibration
    assert 'default model of unrouted spawns' in calibration
    assert 'Sonnet floor on subagents' not in calibration
    assert 'session-wide Sonnet floor' not in calibration
    assert calibration.count('CLAUDE_CODE_SUBAGENT_MODEL') == 1
    assert (
        'Floor verdict (whether setting the default model of unrouted spawns, '
        'CLAUDE_CODE_SUBAGENT_MODEL=sonnet, is needed for these implementers) LIFT:'
    ) in calibration


def test_the_reconciliation_note_records_the_change_of_2026_12_25():
    note = _data()['meta']['lineup_reconciled']
    assert '\n' not in note
    assert '2026-12-25: ' in note, 'the change of 2026-12-25 is not recorded'
    entry = note.split('2026-12-25: ', 1)[1]
    for api in ('claude-sonnet-5-6', 'claude-opus-5-6', 'claude-fable-5-2'):
        assert api in entry, f'{api} is not in the entry'
    assert 'last_reviewed moves with the release that carries these rows' in entry, entry


def test_review_stamp():
    meta = _data()['meta']
    assert meta['last_reviewed'] == '2026-10-08', meta['last_reviewed']
    assert meta['review_by'] == '2027-01-08', meta['review_by']
    assert '2026-10-08' in meta['lineup_reconciled']


def main() -> int:
    test_shipped_lineup_per_tier()
    test_rows_equal_the_factory_table()
    test_rows_new_on_2026_12_25_claim_no_alias_measurement()
    test_new_rows_mark_unmeasured_what_is_unmeasured()
    test_calibration_note_records_the_5_5_run()
    test_calibration_floor_verdict_names_the_variable_by_its_mechanism()
    test_the_reconciliation_note_records_the_change_of_2026_12_25()
    test_review_stamp()
    print('ok: shipped_lineup')
    return 0


if __name__ == '__main__':
    sys.exit(main())
