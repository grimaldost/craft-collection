"""Pins the project report's template and what names it, which no other check reads.

`plugins/session-workflow/skills/reader-reports/references/project-report.md`:

- the eleven parts, in order, each with its limit, what goes there and what does not, and no
  number in a heading;
- what a decision brings and its one place, the table of all the phases, the one real case and
  the study that ends there;
- when a report is due, and when it brings a panel;
- that the four fields of a message are not in it;
- the five steps before it reaches the reader, the first with its nine questions;
- the two places it may live, and that the session never shares a document;
- the skill's two rules on what leaves: a question only with the reader's words or the reason,
  a page only to a private link while `panel.link` is true, never shared;
- the skill's body says when it is due and names the template, within its 700 words, and the
  description names the report within 640 characters;
- no text of the plugin still names a closing report as current.

The two lines of `phase-briefs.md` are pinned by `test_phase_briefs_text.py`.

Stdlib-runnable: `python scripts/test_project_report_text.py` prints `ok:`.
"""

from __future__ import annotations

import re
from pathlib import Path

from word_budget import body_word_count

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / 'plugins' / 'session-workflow'
SKILL = PLUGIN / 'skills' / 'reader-reports' / 'SKILL.md'
POINTER = 'references/project-report.md'
TEMPLATE = SKILL.parent / POINTER

PARTS = [
    'Header: three lines, no heading of its own',
    'In short: up to 100 words',
    'The project: up to 200 words',
    'Where the project stands: up to 300 words',
    'How it works: up to 350 words, 600 in the first report on a new design',
    'This cycle of work: up to 250 words',
    'What you need to decide: up to 180 words for each decision',
    'Risks and what is not known: up to 150 words',
    'What comes next: up to 100 words',
    'Terms and names: up to 15 lines',
    'Annexes: other pages, or the end',
]


def _template() -> str:
    assert TEMPLATE.is_file(), f'missing {TEMPLATE.relative_to(ROOT)}'
    return TEMPLATE.read_text(encoding='utf-8')


def _flat(text: str) -> str:
    return ' '.join(text.split())


def _section(title: str) -> str:
    blocks = re.split(r'^## ', _template(), flags=re.M)[1:]
    found = [b for b in blocks if b.split('\n', 1)[0] == title]
    assert len(found) == 1, f'{len(found)} sections named {title!r}'
    return _flat(found[0])


def _part(title: str) -> str:
    blocks = re.split(r'^### ', _template(), flags=re.M)[1:]
    found = [b for b in blocks if b.split('\n', 1)[0] == title]
    assert len(found) == 1, f'{len(found)} parts named {title!r}'
    return _flat(found[0].split('\n## ', 1)[0])


def _holds(text: str, *phrases: str) -> None:
    for phrase in phrases:
        assert phrase in text, f'missing {phrase!r}'


def test_the_parts_are_there_in_order_with_their_limits():
    assert re.findall(r'^### (.+)$', _template(), flags=re.M) == PARTS
    assert not re.search(r'^#+ \d', _template(), flags=re.M), 'a heading has a number'
    _holds(
        _section('The parts'),
        'In this order',
        'takes up to 1,800 words (`limits.project_report_words`), and 200 more in the first '
        'report on a new design',
    )
    settings = (SKILL.parent / 'references' / 'settings.md').read_text(encoding='utf-8')
    _holds(_flat(settings), 'counts words and says so in its name')


def test_each_part_says_what_goes_there_and_what_does_not():
    blocks = re.split(r'^### ', _template(), flags=re.M)[2:]  # the header part is a list of lines
    assert len(blocks) == len(PARTS) - 1
    for block in blocks:
        block = block.split('\n## ', 1)[0]
        bullets = re.findall(r'^- ([A-Za-z ]+)[:,]', block, flags=re.M)
        assert bullets == ['Goes', 'Does not'], (block.split('\n', 1)[0], bullets)


def test_a_decision_brings_its_options_and_waits_in_one_place():
    _holds(
        _part(PARTS[6]),
        'the options, with what each brings and costs',
        'the recommendation, with its reason',
        'what happens if it waits',
        'Each decision waits in one place, with the same question',
        # Only the session that put a question is told its answer.
        'Move there only a question that this session put',
        'One that another session put stays where it is',
        'A panel that shows a register refuses `withdraw`',
    )


def test_all_the_phases_and_one_whole_case():
    _holds(_part(PARTS[3]), 'A table of all the phases, in order')
    _holds(_part(PARTS[4]), 'one real case, from beginning to end')


def test_a_study_that_ends_there_is_read_for_its_answer():
    _holds(
        _section('The parts'),
        'A study that is delivered and ends there has neither phases nor a cycle, and is read '
        'for its answer',
        'in place of the phases',
        'Leave out This cycle of work, and questions 3, 4 and 6 of the first reading',
        'Its decisions wait in the message that gives its link',
        'shorten the other parts, never a decision',
    )


def test_when_a_report_is_due_and_when_it_brings_a_panel():
    _holds(
        _section('When it is due'),
        'A series ends: two or more pull requests planned together',
        'A study is delivered.',
        'A line of work stops or changes direction.',
        'The reader asks for a report or a document on the project.',
        'Asked how things stand, give the program state, in a message.',
        'With `project_report` set to `"asked"`, only the last one counts.',
        'Smaller news is a message.',
        'open one first if it has none, whatever the style',
        '(`open --also`)',
        'A study that is delivered and ends there opens none',
    )


def test_the_four_fields_are_not_in_it():
    text = _template()
    _holds(
        _flat(text),
        'The four fields of a message are never in the document. They stay in the message that '
        'gives its link or path',
    )
    assert not re.search(r'\*\*(Outcome|Decisions|Next|Ask)\*\*', text), 'it shows a field'


def test_the_five_steps_before_it_reaches_the_reader():
    section = _template().split('\n## Before it reaches the reader\n')[1].split('\n## ')[0]
    steps = [_flat(s) for s in re.split(r'^\d\. ', section, flags=re.M)[1:]]
    assert len(steps) == 5, steps
    assert re.findall(r'^   (\d)\. ', section, flags=re.M) == list('123456789')
    for step, phrase in zip(
        steps,
        (
            'a fresh agent the text of the report and nothing else',
            'have another fresh agent answer',
            "a second agent the report and the reader's own words",
            'a third the report and the original sources',
            'The session that coordinates the work, if there is one, reads it before',
        ),
        strict=True,
    ):
        assert phrase in step, f'missing {phrase!r} in {step[:60]!r}'
    _holds(
        _flat(section),
        'It answers these nine questions',
        'Another report is not evidence of a number.',
        'Where the harness has no agents, do the three readings yourself',
        'say in the annex on how it was checked that nobody else read it',
    )


def test_the_two_places_a_report_may_live():
    _holds(
        _section('Where it lives'),
        'Where the harness has a tool that makes private documents and `panel.link` is true, the '
        'report is a document there',
        'Without the tool or the setting, it is a Markdown file, `<date>-<slug>.md`, in the '
        "panel's `reports/` folder, "
        'or in `<panel.root>/reports/` when there is no panel',
        "It never goes in the project's repository",
        'A panel lists it',
        "one that only the reader's account opens. The session never shares it.",
    )


def test_the_skill_says_when_a_report_is_due_and_names_the_template():
    text = SKILL.read_text(encoding='utf-8')
    assert f']({POINTER})' in text, 'reader-reports/SKILL.md does not name the template'
    assert body_word_count(text) <= 700, body_word_count(text)
    _, front, body = text.split('---', 2)
    description = re.search(r'^description: (.+)$', front, flags=re.M)[1]
    assert len(description) <= 640, len(description)
    _holds(
        description,
        'project report',
        '"write me a report on this project"',
        "Not for a pane in the harness's own interface",
    )
    assert re.search(r'^# Reader reports$', body, flags=re.M), 'the title'
    body = _flat(body)
    _holds(
        body,
        'has no panel of its own, whatever the style',
        'use it, only for work on its program',
        "if a wider program's panel covers the folder, add `--also`",
        'Not for a study delivered once.',
        '## The project report',
        'a series ends, a study is delivered, work stops or changes direction, or the reader '
        'asks for one',
        'A document without the four fields',
        'A fresh agent reads it before the reader does.',
    )


def test_the_skill_says_what_may_leave():
    body = _flat(SKILL.read_text(encoding='utf-8'))
    _holds(
        body,
        "a question leaves the panel only with the reader's words or the reason it is no longer "
        'asked',
        'With `panel.link` true (off by default) and a tool for private links',
        'Never share it: only the reader may.',
        # `--moved` closes every open question of the panel: one the register lacks would be nowhere.
        '`source FILE --moved` once it has each open one',
    )


def test_the_skill_keeps_every_open_question_on_the_panel():
    body = _flat(SKILL.read_text(encoding='utf-8'))
    _holds(
        body,
        'Each new decision goes in by `ask` before its message',
        'at opening, so does each that this session has open',
        "is told the answer: never move another's",
        'Asked what waits for them: each open question that `show NAME` lists',
        'with no panel, the program state',
    )


def test_no_text_of_the_plugin_names_a_closing_report():
    # The CHANGELOG keeps the history, and a test may hold any words as its data.
    paths = [
        path
        for path in PLUGIN.rglob('*')
        if path.suffix in {'.md', '.py', '.json'}
        and path.name != 'CHANGELOG.md'
        and not path.name.startswith('test_')
    ]
    assert TEMPLATE in paths
    found = [
        path.relative_to(ROOT).as_posix()
        for path in paths
        if re.search(r'closing[ _-]report', _flat(path.read_text(encoding='utf-8')), re.I)
    ]
    assert not found, found


if __name__ == '__main__':
    for _name, _fn in list(globals().items()):
        if _name.startswith('test_') and callable(_fn):
            _fn()
    print('ok: the project report keeps its parts, its readings and its places')
