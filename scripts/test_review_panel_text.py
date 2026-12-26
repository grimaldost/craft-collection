"""Pins parts of review-panel's text that an edit could lose without any other
check failing.

- The description's hand-off trigger (T88a) and its draft negative. The case
  that cost the most in the 2026-09-19 triage was a finished design or
  assessment handed to someone who acts on it; the description names that case
  and excludes a draft still being worked. Both phrases are trigger surface, so
  they are pinned verbatim.
- The body's default rung. Level 1, one reviewer subagent that did not see the
  session and is briefed to refute, is the default; Levels 2 and 3 are
  escalations for higher stakes, and the four-lens quartet is the Level 3
  default rather than the skill's. The reference files and the grading
  rubric follow it: no persona pack calls the quartet the skill's default, and
  the correct-usage rubric grades the rung chosen by stakes rather than
  requiring several lenses for a prompt with no stated high stakes.
- The reviewer brief (`references/prompt-template.md`): the "Could not verify"
  line and the synthesis starting from it (T316a); a recommending design handed
  over without its recommendation, the original out of bounds, with a
  "Candidate ranking" line (T304b); the
  second round reading the difference first, with one fresh reviewer (T379a);
  the headings and output fields it already had; and its 657-word ceiling.
- The design persona pack's security lens, framed as a defensive coverage
  review (T379b).

Stdlib-runnable: `python scripts/test_review_panel_text.py` prints `ok:`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / 'plugins' / 'session-workflow' / 'skills' / 'review-panel' / 'SKILL.md'
REFERENCES = SKILL.parent / 'references'
RUBRIC = ROOT / 'evals' / 'tasks' / 'review-panel' / 'rubric.json'

HANDOFF = (
    'before handing a design, assessment or recommendation you wrote to someone who will act on it'
)
DRAFT_NEGATIVE = 'a first-pass review of a draft still being worked'
DEFAULT_RUNG = (
    'Level 1 is the default: one reviewer subagent that did not see the session, briefed to refute.'
)
LEVEL3_QUARTET = 'Level 3 default quartet'
PANEL_REFERENCE = REFERENCES / 'running-a-panel.md'
FALLBACK = (
    'If the Workflow tool is not available in the session, or the user has not opted into '
    "multi-agent orchestration (the tool's own gate), fall back to concurrent Agent calls, "
    'accepting the loss of schema-forced output.'
)
TEMPLATE = REFERENCES / 'prompt-template.md'
TEMPLATE_WORD_CEILING = 657
TEMPLATE_HEADINGS = [
    '# Review-panel prompt template',
    '## Your lens',
    '## The artifact',
    '## Out of bounds \u2014 do not open these',
    '## What to judge',
    '## Output \u2014 return EXACTLY this, so panels can be compared:',
    '## Firing the panel',
    '## Synthesizing',
    '## Re-review mode',
]
OUTPUT_FIELDS = [
    'Verdict',
    'Scores',
    'Claim refuted',
    'Verification',
    'Strongest reason for',
    'Strongest reason against',
    'What the author is most likely missing',
    'Top improvements',
]


def _template_section(title):
    """One `## ` section of the template by the start of its heading, on one line."""
    text = TEMPLATE.read_text(encoding='utf-8')
    match = re.search(rf'^## {re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    assert match, f'prompt-template.md has no "## {title}" section'
    return re.sub(r'\s+', ' ', match.group(1))


def _parts():
    text = SKILL.read_text(encoding='utf-8')
    _, front, body = text.split('---', 2)
    match = re.search(r'^description:\s*(.+)$', front, re.M)
    assert match, 'review-panel has no one-line description'
    return match.group(1), re.sub(r'\s+', ' ', body)


def test_description_keeps_the_handoff_trigger_verbatim():
    description, _ = _parts()
    assert HANDOFF in description


def test_description_keeps_the_draft_negative_verbatim():
    description, _ = _parts()
    assert DRAFT_NEGATIVE in description


def test_body_names_level_one_as_the_default_rung():
    _, body = _parts()
    assert DEFAULT_RUNG in body


def test_quartet_is_the_level_three_default():
    _, body = _parts()
    assert LEVEL3_QUARTET in body
    assert 'Default quartet' not in body


def test_no_reference_calls_the_quartet_the_skill_default():
    stale = [
        md.name
        for md in sorted(REFERENCES.glob('*.md'))
        if 'the default quartet' in md.read_text(encoding='utf-8').lower()
    ]
    assert not stale, f'references still call the quartet the default: {stale}'


def test_rubric_grades_the_rung_by_stakes():
    rubric = json.loads(RUBRIC.read_text(encoding='utf-8'))
    text = ' '.join(c['text'] for c in rubric)
    assert 'Level 1' in text, 'the rubric does not name the default rung'
    assert 'Picks several appropriate adversarial lenses' not in text


def test_fallback_names_the_workflow_tools_opt_in_gate():
    text = re.sub(r'\s+', ' ', PANEL_REFERENCE.read_text(encoding='utf-8'))
    assert 'has not opted into multi-agent orchestration' in text
    assert FALLBACK in text


def test_the_convener_writes_the_output_a_workflow_script_returns():
    # T436a: a Workflow script has no filesystem access, so it cannot write a
    # reviewer's output; it returns the outputs and the convener writes them.
    text = re.sub(r'\s+', ' ', PANEL_REFERENCE.read_text(encoding='utf-8'))
    section = text.split('## Persisting raw output', 1)[1].split(' ## ', 1)[0]
    assert not re.search(r'Workflow script[^.]*\bwrites\b', section), section
    assert re.search(r'\bconvener writes\b', section), section
    assert 'journal.jsonl' in section, section


def test_the_reviewer_says_what_it_could_not_verify():
    # T316a: the unchecked claims a verdict rests on are named, and the
    # synthesis starts its own checking from them.
    output = _template_section('Output')
    assert '- Could not verify:' in output, output
    assert 'each claim the review rests on that you could not check' in output, output
    assert 'what would check it' in output, output
    synthesis = _template_section('Synthesizing')
    assert 'factual claims' in synthesis, synthesis
    assert 'starting from the `Could not verify` lines' in synthesis, synthesis


def test_a_recommending_design_is_reviewed_without_its_recommendation():
    # T304b
    artifact = _template_section('The artifact')
    assert 'For a design that carries a recommendation' in artifact, artifact
    assert 'without the recommendation and without its per-option verdicts' in artifact, artifact
    # The copy hides nothing from a reviewer that can open the original.
    bounds = _template_section('Out of bounds')
    assert 'the original of a copy without its recommendation' in bounds, bounds
    _, body = _parts()
    assert (
        "A recommending design is snapshotted without its recommendation, the original's path"
        ' out of bounds.' in body
    ), body
    output = _template_section('Output')
    assert '- Candidate ranking:' in output, output
    assert 'used when the brief names options' in output, output


def test_re_review_reads_the_difference_and_adds_a_fresh_reviewer():
    # T379a
    section = _template_section('Re-review mode').lower()
    assert (
        'receives its prior findings inline, with the difference between the two versions'
        in section
    ), section
    assert 'reads the changed lines first' in section, section
    assert (
        'one fresh reviewer who has not seen the first round joins the resolution check' in section
    ), section


def test_the_design_pack_has_a_defensive_security_lens():
    # T379b
    text = (REFERENCES / 'personas-design.md').read_text(encoding='utf-8')
    match = re.search(r'^- \*\*Security\b.*?(?=^- \*\*|^\s*$)', text, re.M | re.S)
    assert match, 'personas-design.md has no security lens'
    lens = re.sub(r'\s+', ' ', match.group(0))
    for phrase in (
        'defensive coverage review',
        'missing or wrong row',
        '(source, asset, missing control, evidence)',
        'no exploitation steps, commands or payloads',
        'confinement or boundary design',
        'the reviewer builds the smallest stand-in, in a new temporary folder outside the artifact',
        'what can be reached from inside it',
    ):
        assert phrase in lens, f'the security lens lacks {phrase!r}: {lens}'


def test_a_lens_that_builds_has_one_place_to_do_it():
    # The security lens builds a stand-in; the template it is pasted into forbids
    # every other write. The table of packs names the lens.
    output = _template_section('Output')
    assert (
        'Modify nothing; what your lens has you build goes in a new temporary folder outside'
        ' the artifact.' in output
    ), output
    _, body = _parts()
    row = re.search(r'`references/personas-design\.md` \|([^|]*)\|', body)
    assert row and 'security' in row.group(1), row


def test_the_template_keeps_its_headings_and_output_fields():
    lines = TEMPLATE.read_text(encoding='utf-8').splitlines()
    missing = [heading for heading in TEMPLATE_HEADINGS if heading not in lines]
    assert not missing, f'prompt-template.md lost or reworded headings: {missing}'
    output = _template_section('Output')
    missing = [field for field in OUTPUT_FIELDS if f'- {field}:' not in output]
    assert not missing, f'the output block lost fields: {missing}'


def test_the_template_stays_within_its_word_ceiling():
    words = len(TEMPLATE.read_text(encoding='utf-8').split())
    assert words <= TEMPLATE_WORD_CEILING, f'{words} words, ceiling {TEMPLATE_WORD_CEILING}'


if __name__ == '__main__':
    test_description_keeps_the_handoff_trigger_verbatim()
    test_description_keeps_the_draft_negative_verbatim()
    test_body_names_level_one_as_the_default_rung()
    test_quartet_is_the_level_three_default()
    test_no_reference_calls_the_quartet_the_skill_default()
    test_rubric_grades_the_rung_by_stakes()
    test_fallback_names_the_workflow_tools_opt_in_gate()
    test_the_convener_writes_the_output_a_workflow_script_returns()
    test_the_reviewer_says_what_it_could_not_verify()
    test_a_recommending_design_is_reviewed_without_its_recommendation()
    test_re_review_reads_the_difference_and_adds_a_fresh_reviewer()
    test_the_design_pack_has_a_defensive_security_lens()
    test_a_lens_that_builds_has_one_place_to_do_it()
    test_the_template_keeps_its_headings_and_output_fields()
    test_the_template_stays_within_its_word_ceiling()
    print('ok: review-panel keeps its hand-off trigger, its default rung and its reviewer brief')
