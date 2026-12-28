"""Pins the parts of the step-digest output style that an edit could lose
without any other check failing.

The style is the specification of the closing message, the text a reader who
skipped the whole turn can act on. Its four fields came from a measurement of 499
turns of the operator's own sessions on 2026-10-25; the forms without labels of
2026-12-25 replaced them for one release, and they are back. What is pinned is the
shape, not the prose around it, and the forms themselves are pinned beside the gate
that reads them (`plugins/session-workflow/hooks/test_final_block_gate_report_forms.py`):

- the frontmatter keeps Claude Code's coding instructions, so the style only
  changes how the agent reports;
- a new decision carries its four parts: the question, the options, the
  recommendation with its reason, what waiting costs. The options and the
  recommendation are the two items a fresh reader most often could not recover
  from the final blocks that were measured;
- text between tool calls is named as narration, not a channel;
- in a host that draws a next-step box (the Claude desktop app), the Ask field
  still puts the question, because a reader of the message, and the gate that reads
  only the message, do not see the box.

Stdlib-runnable: `python scripts/test_step_digest_text.py` prints `ok:`.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STYLE = ROOT / 'plugins' / 'session-workflow' / 'output-styles' / 'step-digest.md'

PARTS_OF_A_DECISION = ('question in bold', 'options', 'recommendation with its reason', 'waits')
NOT_A_CHANNEL = 'not a channel'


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


def _sentences() -> list[str]:
    return re.split(r'(?<=[.!?])\s+', _flat())


def test_a_new_decision_carries_its_four_parts():
    found = [s for s in _sentences() if all(part in s for part in PARTS_OF_A_DECISION)]
    assert len(found) == 1, found


def test_interim_text_is_named_as_narration():
    assert NOT_A_CHANNEL in _flat()


def test_ask_puts_the_question_beside_a_next_step_box():
    _, body = _parts()
    ask = re.search(r'^- \*\*Ask\*\*: (.*?)(?=^- |^\S|\Z)', body, re.M | re.S)
    assert ask, 'the style no longer says what Ask holds'
    text = re.sub(r'\s+', ' ', ask[1])
    assert text.startswith('whenever a numbered decision is open, and only then'), text
    assert 'even when a next-step box shows it' in text, text


def test_every_new_decision_goes_to_the_panel():
    # With one or two decisions, a panel that takes only what the message cuts says that nothing
    # waits for the reader.
    assert 'With a panel, every new one goes there first' in _flat()


def test_only_a_direct_answer_goes_without_the_fields():
    text = _flat()
    assert 'Every message has the four fields, except a direct answer or question' in text
    notice = next(line for line in _parts()[1].splitlines() if line.startswith('| notice |'))
    assert 'the four fields' in notice, notice


def test_what_is_asked_for_tells_the_state_from_the_report():
    rows = {line.split('|')[1].strip(): line for line in _parts()[1].splitlines() if '|' in line}
    assert 'asked how things stand' in rows['program state'], rows['program state']
    assert 'a report or document asked for' in rows['project report'], rows['project report']


if __name__ == '__main__':
    test_frontmatter_keeps_the_coding_instructions()
    test_a_new_decision_carries_its_four_parts()
    test_interim_text_is_named_as_narration()
    test_ask_puts_the_question_beside_a_next_step_box()
    test_every_new_decision_goes_to_the_panel()
    test_only_a_direct_answer_goes_without_the_fields()
    test_what_is_asked_for_tells_the_state_from_the_report()
    print('ok: step-digest keeps the four parts of a new decision and the Ask beside a box')
