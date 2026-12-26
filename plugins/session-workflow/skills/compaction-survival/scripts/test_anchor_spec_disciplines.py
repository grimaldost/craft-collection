"""The anchor spec carries the disciplines in force (spec 2026-10-25, section 2).

A compaction drops the skill bodies a run had loaded along with the rest of its
context, and the anchor named only where the run was, not how it was working. The
reference spec therefore asks the Invariants section for a "Disciplines in force"
line (each governing skill and the phase it governs) and the Resume steps for the
instruction to load each of them before the first action.

The spec 2026-12-25, section 2, adds three rules to the reference: the Cursor states a
fact with its time and source and, in a run with several tracks, holds one line per
track; a claim about a peer lives in Parallel tracks; and In-flight work holds one
fixed line per item. The changed bullets and the `--step` paragraph of the /anchor
command teach the same shapes, with the reference as the source.

Stdlib-runnable: `python test_anchor_spec_disciplines.py` runs every test and prints `ok:`.
"""

import re
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SPEC = SKILL_DIR / 'references' / 'anchor-spec.md'
COMMAND = SKILL_DIR.parent.parent / 'commands' / 'anchor.md'


def _section(name: str) -> str:
    """The text of one `### <name>` section of the spec, whitespace collapsed."""
    text = SPEC.read_text(encoding='utf-8')
    m = re.search(rf'^### {re.escape(name)}\n(.*?)(?=^#{{2,3}} |\Z)', text, re.M | re.S)
    assert m, f'anchor-spec.md has no ### {name} section'
    return re.sub(r'\s+', ' ', m.group(1))


def _bullet(name: str) -> str:
    """The text of one bold-led snapshot bullet of /anchor, whitespace collapsed."""
    text = COMMAND.read_text(encoding='utf-8')
    m = re.search(
        rf'^ +- \*\*{re.escape(name)}\*\*(.*?)(?=^ +- |^\S|^ +Keep the HEAD)', text, re.M | re.S
    )
    assert m, f'anchor.md has no {name} bullet'
    return re.sub(r'\s+', ' ', m.group(1))


def _step_paragraph() -> str:
    """The paragraph of /anchor on `--step`, whitespace collapsed."""
    text = COMMAND.read_text(encoding='utf-8')
    start = text.index('Between snapshots')
    return re.sub(r'\s+', ' ', text[start:])


def _assert_has(body: str, *phrases: str) -> None:
    missing = [p for p in phrases if p not in body]
    assert not missing, f'missing {missing} in: {body}'


def test_invariants_ask_for_a_disciplines_in_force_line_naming_skill_and_phase():
    body = _section('Invariants')
    assert 'Disciplines in force' in body, body
    assert 'each skill that governs the work and the phase it governs' in body, body


def test_resume_steps_load_each_discipline_before_the_first_action():
    body = _section('Resume steps')
    assert 'Disciplines in force' in body, body
    assert 'before the first action' in body, body


def test_cursor_states_a_fact_with_its_time_and_source():
    _assert_has(
        _section('Cursor'),
        'A time comes from the clock and is written in ISO form.',
        "A fact about external state, another session's included, carries the time and the "
        'source it was read from, and is read again before an ask or an act rests on it.',
    )


def test_cursor_holds_one_line_per_track_in_a_run_with_several_tracks():
    _assert_has(
        _section('Cursor'),
        'With several, the Cursor holds one line per track, '
        '`- [<track>] <state> | <next action> | <who acts>`',
        'the story of each goes to the TAIL',
        'A number is history that can be folded, a one-word track name is not.',
        'the next to act first, since the pointer printed for another session shows that line only',
    )


def test_cursor_scopes_the_numbered_entries_and_step_to_one_track():
    _assert_has(
        _section('Cursor'),
        'newest two steps** in a run with one track. Older ones fold into the TAIL',
        'With one track, entries are numbered, newest first: `- [N] <text>`.',
        '`anchor_inject.py --step <anchor> "<text>"`, for a run with one track, puts',
    )


def test_parallel_tracks_holds_every_claim_about_a_peer():
    _assert_has(
        _section('Parallel tracks'),
        'A claim about a peer lives here and never in the Invariants',
        "with the peer's anchor path, which is the first source to read again",
    )


def test_parallel_tracks_keeps_its_surface_and_disclosure_rules():
    _assert_has(
        _section('Parallel tracks'),
        "this track's never-touch surface",
        'Disclose on every commit that touches shared surface',
        'route a cross-track lesson into both anchors',
    )


def test_in_flight_work_is_one_fixed_line_per_item():
    _assert_has(
        _section('In-flight work'),
        'One fixed line per item',
        'what it is (a subagent, a shell task, a session, a terminal card, an action another '
        'party owes)',
        'where its output lands',
        'the command that proves its state',
        'what happens next',
        'Keep a "do not relaunch over the same output" guard.',
    )


def test_in_flight_work_trusts_only_what_was_read():
    _assert_has(
        _section('In-flight work'),
        '"Running" is unverified until that command shows a result',
        'after a restart every proof is run again',
        'A verdict is quoted from its file, with the path and the commit it judged.',
    )


def test_command_cursor_bullet_follows_the_reference():
    _assert_has(
        _bullet('Cursor'),
        'With one track, number the entries `- [N] <text>`, newest first. With several, one '
        'line each, `- [<track>] <state> | <next action> | <who acts>`, next to act first.',
        'Times are ISO, from the clock; external facts carry time and source.',
        'references/anchor-spec.md',
    )


def test_command_parallel_tracks_bullet_follows_the_reference():
    _assert_has(
        _bullet('Parallel tracks'),
        'A claim about a peer lives here and never in the Invariants.',
    )


def test_command_in_flight_bullet_follows_the_reference():
    _assert_has(
        _bullet('In-flight work'),
        'one line per item (id, log path, the command that proves its state; "running" is '
        'unverified until it shows a result)',
        'do-not-relaunch guard',
    )


def test_command_step_paragraph_applies_to_a_run_with_one_track():
    _assert_has(
        _step_paragraph(),
        '`--step` applies to a run with one track. The frontmatter holds no step counter.',
    )


if __name__ == '__main__':
    for name, test in list(globals().items()):
        if name.startswith('test_'):
            test()
    print(
        'ok: the anchor spec and /anchor state the disciplines, the facts, the tracks and the items'
    )
