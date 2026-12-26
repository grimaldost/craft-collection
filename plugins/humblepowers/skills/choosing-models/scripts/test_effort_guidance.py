#!/usr/bin/env python3
"""Pins for the effort guidance in measure.md and emission-and-effort.md (no pytest required).

The measure asks for an intent and the route turns it into a level, so neither file gives a
table of levels per kind of work. Agreement work is never `economy`. The Agent tool takes
effort since Claude Code 2.1.292; an omitted one is counted as inherited. The weak row's
response to effort is unmeasured, and what was measured on its predecessor survives only in
the dated note.
"""

from __future__ import annotations

import sys
from pathlib import Path

import tomllib

SKILL = Path(__file__).resolve().parent.parent
MODELS = SKILL / 'models.toml'
MEASURE = SKILL / 'references' / 'measure.md'
EMISSION = SKILL / 'references' / 'emission-and-effort.md'
NOTE = SKILL / 'references' / '2026-12-25-calibration-history.md'


def _text(path: Path) -> str:
    return ' '.join(path.read_text(encoding='utf-8').split())


def test_weak_tier_note_marks_effort_unmeasured():
    with MODELS.open('rb') as fh:
        rows = tomllib.load(fh)['models']
    notes = next(row for row in rows if row['tier'] == 'weak')['notes']
    assert 'accepted and ignored' not in notes, 'Haiku 4.5 behaviour carried over to Haiku 5.5'
    assert 'effort behaviour' in notes and 'unmeasured' in notes, notes


def test_the_haiku_4_5_reading_is_history_only():
    assert 'Haiku 4.5 accepted the effort setting and ignored it (measured 2026-09-13)' in _text(
        NOTE
    )
    assert 'Haiku 4.5' not in _text(EMISSION)


def test_effort_is_an_intent_with_no_table_of_levels():
    assert 'The effort is an intent.' in _text(MEASURE)
    for path in (MEASURE, EMISSION):
        said = _text(path)
        assert '`xhigh`' not in said and '`max`' not in said, f'{path.name} names a level'


def test_agreement_work_is_never_economy():
    said = _text(MEASURE)
    assert 'agreement between two statements of one rule' in said
    assert 'is never `economy`, however small the diff' in said


def test_spawn_model_precedence_replaces_the_no_cap_claim():
    """The harness orders a spawn's model: call, definition, variable, session; the
    FORCE variable is an engine-level cap. Two sessions measured it."""
    said = _text(EMISSION)
    assert (
        "the call's `model`; the agent definition's `model` field (`inherit` selects the "
        'session model); the `CLAUDE_CODE_SUBAGENT_MODEL` environment variable; '
        'the session model' in said
    )
    assert '`CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`' in said
    assert 'is the engine-level cap' in said
    assert 'every launch still carries an explicit `model`' in said


def test_agent_tool_takes_effort_and_an_omitted_one_is_inherited():
    said = _text(EMISSION)
    assert 'Claude Code 2.1.292 (2026-10-06)' in said
    assert '| Agent-tool spawn | `model` + `effort` |' in said
    assert 'inherited, not chosen' in said


def test_each_surface_keeps_its_tier_words():
    """`emit_lineup.py` still writes tiers, so their vocabulary per surface stays."""
    said = _text(EMISSION)
    assert '`weak/mid/strong/frontier`' in said
    assert '`haiku/sonnet/opus/fable`' in said
    assert "family names: translate, don't assume" in said


def main() -> int:
    test_weak_tier_note_marks_effort_unmeasured()
    test_the_haiku_4_5_reading_is_history_only()
    test_effort_is_an_intent_with_no_table_of_levels()
    test_agreement_work_is_never_economy()
    test_spawn_model_precedence_replaces_the_no_cap_claim()
    test_agent_tool_takes_effort_and_an_omitted_one_is_inherited()
    test_each_surface_keeps_its_tier_words()
    print('ok: effort_guidance')
    return 0


if __name__ == '__main__':
    sys.exit(main())
