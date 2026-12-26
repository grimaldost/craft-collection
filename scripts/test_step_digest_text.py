"""Pins the parts of the step-digest output style that an edit could lose
without any other check failing.

The style is the specification of the closing message, the text a reader who
skipped the whole turn can act on. Its first form, a block of four fields, came
from a measurement of 499 turns of the operator's own sessions on 2026-10-25;
the five forms of 2026-12-25 replace the block. What is pinned is the shape, not
the prose around it, and the forms themselves are pinned beside the gate that
reads them (`plugins/session-workflow/hooks/test_final_block_gate_report_forms.py`):

- the frontmatter keeps Claude Code's coding instructions, so the style only
  changes how the agent reports;
- a decision request carries its four parts: what to decide, between what, the
  recommendation and why, what waiting costs. The options and the recommendation
  are the two items a fresh reader most often could not recover from the final
  blocks that were measured;
- text between tool calls is named as narration, not a channel;
- in a host that draws a next-step box (the Claude desktop app), the box
  carries the question, and the message still holds each new decision in full,
  question included, because the pending-asks gate reads only the message. No
  sentence puts the same question in both places as a second final one
  (diagnosis of 2026-10-25, spec section 4).

Stdlib-runnable: `python scripts/test_step_digest_text.py` prints `ok:`.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STYLE = ROOT / 'plugins' / 'session-workflow' / 'output-styles' / 'step-digest.md'

FOUR_PARTS_OF_A_DECISION = (
    'what to decide, between what, the recommendation and why, what waiting costs'
)
NOT_A_CHANNEL = 'not a channel'
BOX_CARRIES_THE_QUESTION = 'the box carries the question'
NEW_DECISION_BESIDE_A_BOX = (
    'The message still holds each new decision in full, question included, '
    'and no second final question'
)
# A sentence that names the box and the Ask (or the question) and says "also",
# "both" or "too" places the same question in the box and in the closing message.
BOX = re.compile(r'\bbox\b', re.I)
ASK_OR_QUESTION = re.compile(r'\b(Ask|question)\b')
DOUBLING_WORD = re.compile(r'\b(also|both|too)\b', re.I)


def _parts() -> tuple[str, str]:
    text = STYLE.read_text(encoding='utf-8')
    _, front, body = text.split('---', 2)
    return front, body


def _flat() -> str:
    _, body = _parts()
    return re.sub(r'\s+', ' ', body)


def test_frontmatter_keeps_the_coding_instructions():
    front, _ = _parts()
    assert re.search(r'^keep-coding-instructions:\s*true\s*$', front, re.M), (
        "step-digest must keep Claude Code's coding instructions"
    )
    assert re.search(r'^name:\s*step-digest\s*$', front, re.M)


def test_a_decision_request_carries_its_four_parts():
    assert FOUR_PARTS_OF_A_DECISION in _flat()


def test_interim_text_is_named_as_narration():
    assert NOT_A_CHANNEL in _flat()


def test_a_next_step_box_carries_the_question_and_the_message_keeps_the_decision():
    flat = _flat()
    assert BOX_CARRIES_THE_QUESTION in flat, 'the box rule does not give the question to the box'
    assert NEW_DECISION_BESIDE_A_BOX in flat, 'the message no longer holds a decision beside a box'


def test_no_sentence_places_the_question_in_both_the_box_and_the_message():
    doubled = [
        s
        for s in re.split(r'(?<=[.!?])\s+', _flat())
        if BOX.search(s) and ASK_OR_QUESTION.search(s) and DOUBLING_WORD.search(s)
    ]
    assert not doubled, (
        f'the style puts the same question in the box and the closing message: {doubled}'
    )


if __name__ == '__main__':
    test_frontmatter_keeps_the_coding_instructions()
    test_a_decision_request_carries_its_four_parts()
    test_interim_text_is_named_as_narration()
    test_a_next_step_box_carries_the_question_and_the_message_keeps_the_decision()
    test_no_sentence_places_the_question_in_both_the_box_and_the_message()
    print('ok: step-digest keeps the four parts of a decision request and one question under a box')
