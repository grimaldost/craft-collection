"""Pins the closing report's template, which no other check reads.

`plugins/session-workflow/skills/reader-reports/references/closing-report.md`:

- six sections, in order, each a heading or a numbered line, and no other heading
  or numbered line that uses their words;
- no number in a heading, since a section may be left out;
- for each section, what goes there and what does not;
- who the report is for, when a section is left out and what counts as a series;
- the two places a report may live, and what the message that gives it holds;
- the skill's body names the template and stays within its 700 words.

Stdlib-runnable: `python scripts/test_closing_report_text.py` prints `ok:`.
"""

from __future__ import annotations

import re
from pathlib import Path

from word_budget import body_word_count

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / 'plugins' / 'session-workflow' / 'skills' / 'reader-reports' / 'SKILL.md'
POINTER = 'references/closing-report.md'
TEMPLATE = SKILL.parent / POINTER

SECTIONS = ['promised', 'went wrong', 'checked', 'left out', 'without the reader', 'glossary']
MARKED = re.compile(r'^(#{1,6} |\s*\d+\. )')


def _template() -> str:
    assert TEMPLATE.is_file(), f'missing {TEMPLATE.relative_to(ROOT)}'
    return TEMPLATE.read_text(encoding='utf-8')


def _flat() -> str:
    return ' '.join(_template().split())


def test_the_six_sections_are_there_in_order():
    marked = [line.lower() for line in _template().splitlines() if MARKED.match(line)]
    found: list[int] = []
    for word in SECTIONS:
        at = [i for i, line in enumerate(marked) if word in line]
        assert len(at) == 1, f'{word!r} is in {len(at)} headings or numbered lines'
        found.append(at[0])
    assert found == sorted(set(found)), f'sections out of order: {found}'


def test_a_section_left_out_leaves_no_gap():
    assert not re.search(r'^#+ \d', _template(), flags=re.M), 'a heading has a number'


def test_each_section_says_what_goes_there_and_what_does_not():
    blocks = re.split(r'^## ', _template(), flags=re.M)[1:]
    for word in SECTIONS:
        block = next((b for b in blocks if word in b.split('\n', 1)[0].lower()), None)
        assert block is not None, f'no section for {word!r}'
        bullets = re.findall(r'^- ([A-Za-z ]+):', block, flags=re.M)
        assert bullets == ['Goes', 'Does not'], f'{word!r} has the bullets {bullets}'


def test_the_report_is_for_a_reader_who_was_not_there():
    text = _flat()
    for phrase in (
        'four fields',
        'a reader who saw nothing of the work',
        'left out, heading and all, when it is empty',
        'two or more pull requests planned together',
        'an example',
        '`closing_report`',
    ):
        assert phrase in text, f'the template lacks {phrase!r}'


def test_the_two_places_a_report_may_live():
    text = _flat()
    for phrase in (
        'Where the harness has a tool that makes private documents and `panel.link` is true, '
        'the report is a document there',
        "otherwise it is a Markdown file, `<date>-<slug>.md`, in the panel's `reports/` folder, "
        'or in `<panel.root>/reports/` when there is no panel',
        'A panel lists it',
        'the message gives its link or path',
        'That message is a turn reply like any other',
    ):
        assert phrase in text, f'the template lacks {phrase!r}'


def test_the_skill_names_the_template_within_its_budget():
    text = SKILL.read_text(encoding='utf-8')
    assert f']({POINTER})' in text, 'reader-reports/SKILL.md does not name the template'
    assert body_word_count(text) <= 700, body_word_count(text)


if __name__ == '__main__':
    test_the_six_sections_are_there_in_order()
    test_each_section_says_what_goes_there_and_what_does_not()
    test_the_report_is_for_a_reader_who_was_not_there()
    test_the_two_places_a_report_may_live()
    test_the_skill_names_the_template_within_its_budget()
    print('ok: the closing report keeps its six sections and its two places')
