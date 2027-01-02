"""Tests of the settings of the reader reports and of the fields of a message.

Every case that loads settings does it in a temporary home, with each variable the loader
reads taken out of the environment first, so no file of the machine is read.

Stdlib-runnable:
`python plugins/session-workflow/skills/reader-reports/scripts/test_report_form.py` prints `ok:`.
"""

from __future__ import annotations

import contextlib
import copy
import json
import os
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_form as rf

VARIABLES = (
    'READER_REPORTS_FILE',
    'CLAUDE_CONFIG_DIR',
    'CLAUDE_PROJECT_DIR',
    'XDG_DATA_HOME',
    'SESSION_WORKFLOW_REPORT_FORM',
)

OUTCOME = '**Outcome:** The fix is in and tested.'
DECISIONS = '**Decisions:** None'
NEXT = '**Next:** The docs.'
ASK = '**Ask:** Decision 1: merge it?'
NEW = '**Decisions**\n\n1. **Should the old index go?** Nothing reads it.'
OLD = '**Decisions**\n\n1. Still open (since 23 December): delete the old index? I recommend it.'


@contextlib.contextmanager
def home(**variables: str):
    """A temporary home, with `project` in it for the session's folder."""
    saved = dict(os.environ)
    with tempfile.TemporaryDirectory() as tmp:
        for name in VARIABLES:
            os.environ.pop(name, None)
        os.environ.update(HOME=tmp, USERPROFILE=tmp, **variables)
        (Path(tmp) / 'project').mkdir()
        try:
            yield Path(tmp)
        finally:
            os.environ.clear()
            os.environ.update(saved)


def write(path: Path, content: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content if isinstance(content, str) else json.dumps(content), encoding='utf-8')
    return path


def load(root: Path) -> tuple[dict, list[str]]:
    return rf.load_settings(root / 'project')


def settings(style: bool = False, **over: object) -> dict:
    return {**copy.deepcopy(rf.DEFAULTS), 'style_selected': style, **over}


def message(*blocks: str) -> str:
    return '\n\n'.join(blocks)


def faults(text: str, style: bool = False) -> list[tuple[str, str]]:
    return rf.faults(text, settings(style))


def titles(text: str) -> list[str]:
    return rf.numbered_decisions(text, settings())


# ---------------------------------------------------------------- settings


def test_the_defaults_hold_without_a_settings_file():
    with home() as root:
        found, problems = load(root)
        assert problems == []
        assert found['fields'] == ['Outcome', 'Decisions', 'Next', 'Ask']
        assert found['limits'] == {
            'turn': 900,
            'notice': 400,
            'explanation': 2000,
            'program_state': 1200,
            'new_decision': 700,
            'open_decision': 200,
            'project_report_words': 1800,
        }
        assert (found['full_decisions'], found['away_hours']) == (3, 24)
        assert (found['project_report'], found['check']) == ('due', 'on')
        assert found['panel']['link'] is False
        assert Path(found['panel']['root']) == root / '.local/share/session-workflow/panels'
        assert found['style_selected'] is False
        assert set(found) == set(rf.DEFAULTS) | {'style_selected'}


def test_xdg_data_home_moves_the_default_panel_root():
    with home() as root:
        os.environ['XDG_DATA_HOME'] = str(root / 'data')
        assert Path(load(root)[0]['panel']['root']) == root / 'data/session-workflow/panels'


def test_a_relative_xdg_data_home_is_not_read():
    with home() as root:
        for value in ('data', './data', '../data'):
            os.environ['XDG_DATA_HOME'] = value
            found, problems = load(root)
            assert problems == [], problems
            assert Path(found['panel']['root']) == root / '.local/share/session-workflow/panels'


def test_a_relative_panel_root_is_a_problem_and_the_default_holds():
    with home() as root:
        for value in ('panels', './panels', '../panels', '~nobody-has-this-name/panels', ' ~/x'):
            path = write(root / '.claude/reader-reports.json', {'panel': {'root': value}})
            found, problems = load(root)
            assert Path(found['panel']['root']) == root / '.local/share/session-workflow/panels'
            assert len(problems) == 1 and ' panel.root ' in problems[0], (value, problems)
            assert str(path) in problems[0], problems
        for value, expected in (('~/boards', root / 'boards'), (str(root / 'b'), root / 'b')):
            write(root / '.claude/reader-reports.json', {'panel': {'root': value}})
            found, problems = load(root)
            assert (Path(found['panel']['root']), problems) == (expected, []), value


def test_a_settings_file_overrides_key_by_key():
    with home() as root:
        write(
            root / '.claude/reader-reports.json',
            {
                'fields': ['Result', 'Choices', 'Then', 'Question'],
                'limits': {'turn': 500, 'project_report_words': 2500},
                'full_decisions': 0,
                'away_hours': 1.5,
                'project_report': 'asked',
                'check': 'off',
                'panel': {'root': '~/boards', 'link': True},
            },
        )
        found, problems = load(root)
        assert problems == []
        assert found['fields'] == ['Result', 'Choices', 'Then', 'Question']
        changed = {'turn': 500, 'project_report_words': 2500}
        assert found['limits'] == {**rf.DEFAULTS['limits'], **changed}
        assert (found['full_decisions'], found['away_hours']) == (0, 1.5)
        assert (found['project_report'], found['check']) == ('asked', 'off')
        assert Path(found['panel']['root']) == root / 'boards'
        assert found['panel']['link'] is True
        assert rf.DEFAULTS['limits']['turn'] == 900


def test_the_file_is_looked_for_in_the_variable_then_the_config_folder():
    with home() as root:
        write(root / '.claude/reader-reports.json', {'full_decisions': 1})
        write(root / 'config/reader-reports.json', {'full_decisions': 2})
        write(root / 'own.json', {'full_decisions': 4})
        assert load(root)[0]['full_decisions'] == 1
        os.environ['CLAUDE_CONFIG_DIR'] = str(root / 'config')
        assert load(root)[0]['full_decisions'] == 2
        os.environ['READER_REPORTS_FILE'] = str(root / 'own.json')
        assert load(root)[0]['full_decisions'] == 4


def test_a_relative_name_in_a_variable_is_read_from_the_project():
    with home() as root:
        write(root / 'project/own.json', {'full_decisions': 4})
        write(root / 'project/config/reader-reports.json', {'full_decisions': 2})
        os.environ['CLAUDE_PROJECT_DIR'] = str(root / 'project')
        os.environ['CLAUDE_CONFIG_DIR'] = 'config'
        assert load(root)[0]['full_decisions'] == 2
        os.environ['READER_REPORTS_FILE'] = 'own.json'
        assert load(root)[0]['full_decisions'] == 4
        del os.environ['CLAUDE_PROJECT_DIR']  # then from the folder of the session
        assert load(root)[0]['full_decisions'] == 4
        del os.environ['READER_REPORTS_FILE']
        assert load(root)[0]['full_decisions'] == 2


def test_a_file_the_variable_names_and_that_is_absent_is_a_problem():
    with home() as root:
        assert load(root)[1] == []
        path = root / 'gone.json'
        os.environ['READER_REPORTS_FILE'] = str(path)
        found, problems = load(root)
        assert found['fields'] == rf.DEFAULTS['fields']
        assert len(problems) == 1 and str(path) in problems[0], problems


def test_a_file_with_a_byte_order_mark_is_read():
    with home() as root:
        path = write(root / '.claude/reader-reports.json', '')
        path.write_bytes(b'\xef\xbb\xbf{"full_decisions": 1}')
        found, problems = load(root)
        assert (found['full_decisions'], problems) == (1, [])


def test_a_broken_file_gives_the_defaults_and_a_problem_that_names_it():
    with home() as root:
        path = root / '.claude/reader-reports.json'
        defaults = load(root)[0]
        for content in ('{"fields": [', '[1, 2]', '[' * 100_000):
            write(path, content)
            found, problems = load(root)
            assert found == defaults, content[:20]
            assert len(problems) == 1 and str(path) in problems[0], problems
        path.write_bytes(b'\xff\xfe\x00')
        assert len(load(root)[1]) == 1
        path.unlink()
        path.mkdir()
        found, problems = load(root)
        assert found == defaults
        assert len(problems) == 1 and str(path) in problems[0], problems


def test_a_half_wrong_file_keeps_the_keys_that_are_right():
    with home() as root:
        path = write(
            root / '.claude/reader-reports.json',
            {
                'fields': ['Result', 'Choices', 'Then'],
                'limits': {'turn': '900', 'notice': 300, 'colour': 1},
                'full_decisions': True,
                'away_hours': 12,
                'project_report': 'never',
                'check': 'observe',
                'panel': {'root': 5, 'link': True},
                'speed': 1,
            },
        )
        found, problems = load(root)
        assert found['limits'] == {**rf.DEFAULTS['limits'], 'notice': 300}
        assert found['fields'] == rf.DEFAULTS['fields']
        assert (found['full_decisions'], found['away_hours']) == (3, 12)
        assert (found['project_report'], found['check']) == ('due', 'observe')
        assert found['panel']['link'] is True
        assert found['panel']['root'] == rf.load_settings(root / 'none')[0]['panel']['root']
        keys = ('fields', 'limits.turn', 'limits.colour', 'full_decisions')
        keys += ('project_report', 'panel.root', 'speed')
        assert len(problems) == len(keys), problems
        for key in keys:
            assert any(f' {key} ' in problem and str(path) in problem for problem in problems), key
        write(path, {'limits': 3, 'check': 'off'})
        found, problems = load(root)
        assert found['check'] == 'off' and found['limits'] == rf.DEFAULTS['limits']
        assert len(problems) == 1 and ' limits ' in problems[0], problems


def test_the_environment_wins_over_the_check_of_the_file():
    with home() as root:
        write(root / '.claude/reader-reports.json', {'check': 'off'})
        for value, expected in (('on', 'on'), ('observe', 'observe'), ('0', 'off'), ('', 'off')):
            os.environ['SESSION_WORKFLOW_REPORT_FORM'] = value
            found, problems = load(root)
            assert (found['check'], problems) == (expected, []), value
        os.environ['SESSION_WORKFLOW_REPORT_FORM'] = 'loud'
        found, problems = load(root)
        assert (found['check'], problems) == ('off', [])


def test_the_style_is_read_from_the_first_harness_file_with_the_key():
    with home() as root:
        claude = root / 'project/.claude'
        user = write(root / '.claude/settings.json', {'outputStyle': 'step-digest'})
        assert load(root)[0]['style_selected'] is True
        write(claude / 'settings.json', {'model': 'x'})
        assert load(root)[0]['style_selected'] is True
        write(claude / 'settings.json', {'outputStyle': 'Explanatory'})
        assert load(root)[0]['style_selected'] is False
        write(claude / 'settings.local.json', {'outputStyle': 'session-workflow:step-digest'})
        assert load(root)[0]['style_selected'] is True
        write(claude / 'settings.local.json', '{"outputStyle": ')
        assert load(root)[0]['style_selected'] is False
        (claude / 'settings.json').unlink()
        write(user, {'outputStyle': 'default'})
        assert load(root)[0]['style_selected'] is False


def test_the_project_and_config_variables_move_the_harness_files():
    with home() as root:
        write(root / 'repo/.claude/settings.json', {'outputStyle': 'step-digest'})
        assert load(root)[0]['style_selected'] is False
        os.environ['CLAUDE_PROJECT_DIR'] = str(root / 'repo')
        assert load(root)[0]['style_selected'] is True
        os.environ['CLAUDE_PROJECT_DIR'] = str(root / 'project')
        write(root / 'config/settings.json', {'outputStyle': 'step-digest'})
        os.environ['CLAUDE_CONFIG_DIR'] = str(root / 'config')
        assert load(root)[0]['style_selected'] is True


# ---------------------------------------------------------------- fields


def test_each_way_of_writing_a_label_opens_a_field():
    dash = '\u2014'
    for line in (
        '**Next** run it',
        '**Next:** run it',
        '**Next**: run it',
        f'**Next {dash}** run it',
        f'**Next** {dash} run it',
        '**Next** - run it',
        '__Next__ run it',
        'Next: run it',
        'Next - run it',
        f'Next {dash} run it',
        '**Next: run it**',
        '## Next: run it',
        '## **Next:** run it',
    ):
        assert rf.read_fields(line, settings()) == [('Next', 'run it')], line
    for line in ('## Next', '### Next:', f'# Next {dash}', '## **Next**', '**Next**', 'Next:'):
        assert rf.read_fields(line, settings()) == [('Next', '')], line


def test_a_label_may_be_followed_by_a_period():
    for line in ('**Next.** run it', '__Next.__ run it', '**Next**. run it', '## **Next.** run it'):
        assert rf.read_fields(line, settings()) == [('Next', 'run it')], line
    for line in ('## Next.', '**Next.**', '## **Next.**'):
        assert rf.read_fields(line, settings()) == [('Next', '')], line
    for text in (
        'Next. We run it.',
        '**Next. We run it.**',
        '## Next. We run it',
        '**Next.js** 15',
    ):
        assert rf.read_fields(text, settings()) == [], text


def test_a_body_runs_to_the_next_field_and_is_stripped():
    text = 'Intro.\n\n## Outcome\n\nDone.\nTested.\n\n## Next\r\n- run it\r\n'
    assert rf.read_fields(text, settings()) == [('Outcome', 'Done.\nTested.'), ('Next', '- run it')]
    text = 'Next: a\n\n```\nOutcome: code\n```\n> Ask: quoted'
    assert rf.read_fields(text, settings()) == [
        ('Next', 'a\n\n```\nOutcome: code\n```\n> Ask: quoted')
    ]


def test_a_label_in_a_quotation_opens_no_field():
    for text in ('> **Outcome:** old', '  > Next: old', '>## Decisions', '"Next: run it"'):
        assert rf.read_fields(text, settings()) == [], text


def test_a_label_in_code_opens_no_field():
    for text in (
        '```\nOutcome: x\n```',
        '~~~text\n## Next\n~~~',
        '````\n```\nNext: x\n```\n````',
        '  ```\n  Next: x\n  ```',
        '```\nNext: never closed',
        '    Next: indented code',
    ):
        assert rf.read_fields(text, settings()) == [], text
    text = '```uv run``` passed.\nNext: the docs'
    assert rf.read_fields(text, settings()) == [('Next', 'the docs')]


def test_a_longer_heading_or_other_prose_opens_no_field():
    for text in (
        '## Next steps',
        '**Decisions made**',
        '**Decisions made:** two',
        'Next-step box',
        'Next steps: run it',
        'next: lower case',
        'OUTCOME: capitals',
        'Outcome is good.',
        'Next',
        '- Next: a list item',
        '1. Ask: a numbered item',
        'The Next: in the middle',
    ):
        assert rf.read_fields(text, settings()) == [], text


# ---------------------------------------------------------------- the form and its faults


def test_a_full_message_has_the_form_and_no_fault():
    text = message(OUTCOME, DECISIONS, NEXT)
    assert rf.has_form(text, settings())
    assert faults(text) == []
    assert faults(message(OUTCOME, NEW, NEXT, ASK)) == []


def test_a_message_without_fields_has_no_form_and_no_fault():
    for text in ('', 'The fix is in. Next we test it.', message(NEXT)):
        assert not rf.has_form(text, settings(True)), text
        assert faults(text, True) == [], text


def test_two_labels_are_the_form_only_with_the_style_selected():
    notes = '## Decisions\n- ship on Friday\n\n## Next\n- write the notes'
    assert not rf.has_form(notes, settings(False))
    assert faults(notes, False) == []
    assert rf.has_form(notes, settings(True))
    assert faults(notes, True) == [('missing', 'Outcome')]
    twice = message(NEXT, NEXT, DECISIONS)
    assert not rf.has_form(twice, settings(False))


def test_two_labels_are_the_form_only_when_one_is_in_bold_or_a_heading():
    chosen = settings(True)
    assert not rf.has_form('Decisions: we ship on Friday.\nNext: the notes.', chosen)
    assert faults('Decisions: we ship on Friday.\nNext: the notes.', True) == []
    for text in (
        '**Decisions**: we ship.\nNext: the notes.',
        'Decisions: we ship.\n## Next\nThe notes.',
        '**Outcome: done**\nNext: the notes.',
    ):
        assert rf.has_form(text, chosen), text
    for style in (True, False):
        assert rf.has_form('Outcome: a\nDecisions: b\nNext: c', settings(style)), style


def test_a_long_message_without_the_form_has_one_fault_with_the_style():
    limit = rf.DEFAULTS['limits']['turn']
    missing = [('missing', 'form')]
    at, past = 'x' * limit, 'x' * (limit + 1)
    assert (faults(at, True), faults(f'\n{at}\n', True)) == ([], [])
    assert faults(past, True) == missing
    assert faults(past, False) == []
    assert faults(f'**Outcome:** {past}', True) == missing
    assert faults(f'Outcome: a\nNext: {past}', True) == missing, 'two labels without bold'
    assert faults(message(OUTCOME, DECISIONS, NEXT, past), True) == []
    code = 'uv run it\n' * limit
    assert faults(f'Run this:\n\n```sh\n{code}```\n\nIt is quick.', True) == []
    assert faults(f'Run this:\n\n~~~\n{code}~~~\n{past}', True) == missing
    short = settings(True, limits={**rf.DEFAULTS['limits'], 'turn': 10})
    assert rf.faults('Twelve chars', short) == missing


def test_each_of_the_first_three_labels_is_a_fault_when_missing():
    full = [OUTCOME, DECISIONS, NEXT, ASK]
    for number, label in enumerate(('Outcome', 'Decisions', 'Next')):
        rest = full[:number] + full[number + 1 :]
        assert faults(message(*rest)) == [('missing', label)], label
    assert faults(message(OUTCOME, ASK), True) == [('missing', 'Decisions'), ('missing', 'Next')]


def test_the_last_label_is_missing_only_while_a_new_decision_is_open():
    assert faults(message(OUTCOME, NEW, NEXT)) == [('missing', 'Ask')]
    assert faults(message(OUTCOME, OLD, NEXT)) == []


def test_a_repeated_label_is_one_fault():
    assert faults(message(OUTCOME, DECISIONS, NEXT, NEXT, NEXT)) == [('repeated', 'Next')]
    assert faults(message(OUTCOME, DECISIONS, NEXT, DECISIONS)) == [('repeated', 'Decisions')]
    assert faults(message(DECISIONS, OUTCOME, DECISIONS, NEXT)) == [('repeated', 'Decisions')]


def test_labels_out_of_order_are_one_fault_at_the_first_out_of_place():
    assert faults(message(DECISIONS, OUTCOME, NEXT)) == [('order', 'Decisions')]
    assert faults(message(OUTCOME, NEXT, DECISIONS)) == [('order', 'Next')]
    assert faults(message(ASK, NEXT, DECISIONS, OUTCOME)) == [('order', 'Ask')]
    assert faults(message(NEXT, OUTCOME)) == []
    assert faults(message(NEXT, OUTCOME), True) == [('missing', 'Decisions'), ('order', 'Next')]


def test_renamed_fields_are_read_and_the_old_names_are_not():
    named = settings(fields=['Resultado', 'Escolhas (suas)', 'Depois', 'Pergunta'])
    text = message('**Resultado:** pronto', '## Escolhas (suas)\n1. Apago?', 'Next: old name')
    assert [label for label, _ in rf.read_fields(text, named)] == ['Resultado', 'Escolhas (suas)']
    assert rf.numbered_decisions(text, named) == ['Apago?']
    full = message('Resultado: a', 'Escolhas (suas): None', 'Depois: b')
    assert rf.has_form(full, named) and rf.faults(full, named) == []
    assert rf.faults(message('Resultado: a', 'Depois: b', 'Pergunta: c?'), named) == [
        ('missing', 'Escolhas (suas)')
    ]
    assert not rf.has_form(message(OUTCOME, DECISIONS, NEXT), named)


# ---------------------------------------------------------------- numbered decisions


def test_a_title_has_no_item_number_and_no_bold():
    text = '**Decisions**\n\n1. **Delete the old index?** It is unused.\n2) Rename **it** now? Yes.'
    assert titles(text) == ['Delete the old index?', 'Rename it now?']
    assert titles('## Decisions\n\n**1. Merge it today?**\n\n**2.** Tag it?') == [
        'Merge it today?',
        'Tag it?',
    ]
    assert titles('**Decisions:** 1. Merge it today? I recommend yes.') == ['Merge it today?']
    assert titles('## Decisions\n### 1. Merge it today?') == ['Merge it today?']
    assert titles('Decisions:\n  1. First?\n  2. Second?') == ['First?', 'Second?']


def test_a_title_runs_to_the_first_question_mark_of_the_item():
    text = (
        '**Decisions**\n1. **The index is stale**\n   Nothing reads `?page=` in it. Delete\n'
        '   it? I recommend yes.\n\n   Is that clear?\n2. Tag it?'
    )
    assert titles(text) == [
        'The index is stale Nothing reads `?page=` in it. Delete it?',
        'Tag it?',
    ]


def test_an_item_without_a_question_mark_is_named_by_its_first_sentence():
    text = (
        '**Decisions**\n1. **Approve release 0.35.0.** It publishes a tag.\n'
        '2. Run the installer on your machine\n   It needs your password.'
    )
    assert titles(text) == ['Approve release 0.35.0.', 'Run the installer on your machine']


def test_an_item_that_is_one_of_the_exact_lines_is_not_a_new_decision():
    for line in (
        'Still open (since 23 December): delete it? Yes.',
        'Em aberto (desde 23/12): apagar? Sim.',
        'Answered (delete the (old) index): "yes"',
        'Respondida (apagar): "sim"',
        'Withdrawn (delete it): it is gone',
        'Retirada (apagar): já foi',
        '**Still open** (since Monday): delete it?',
    ):
        assert titles(f'**Decisions**\n1. {line}') == [], line
        assert titles(f'**Decisions**\n1. {line}\n2. Tag it?') == ['Tag it?'], line
    assert titles('**Decisions**\n1. Answered questions: archive them?') == [
        'Answered questions: archive them?'
    ]


def test_an_item_that_says_there_is_none_is_no_decision():
    for item in (
        'None',
        'None.',
        '**None**',
        '**None.** The tag is out.',
        'Nothing is open today.',
        'nothing',
        'Nenhuma',
        'Nenhuma por enquanto: sigo na terceira.',
        '**Nada** para decidir.\n   O resto segue.',
    ):
        assert titles(f'**Decisions**\n1. {item}') == [], item
        assert titles(f'**Decisions**\n1. {item}\n2. Tag it?') == ['Tag it?'], item
        assert faults(f'{OUTCOME}\n**Decisions**\n1. {item}\n{NEXT}') == [], item
    for item, title in (
        ('None of the stores fits: which one?', 'None of the stores fits: which one?'),
        ('Nothing reads the index. Delete it?', 'Nothing reads the index. Delete it?'),
        ('Nothing reads the index.\n   1. delete it now?', 'Nothing reads the index.'),
        ('Nonessential jobs: stop them.', 'Nonessential jobs: stop them.'),
    ):
        assert titles(f'**Decisions**\n1. {item}') == [title], item


def test_an_open_item_gives_its_number_and_its_ask():
    text = (
        '**Decisions**\n1. Merge it?\n'
        '2. Still open (since 23 December): delete the old index? I recommend it.\n'
        '3. **Em aberto** (desde 23/12): **Decis\u00e3o 2: apagar o\n   \u00edndice?** Sim.\n'
        '4. Still open (since Monday): the name of the branch. I recommend `main`.\n'
        '   - Still open (since May): the tag?\n'
        '5. Answered (tag it): "yes"\n6. Still open (since May):\n\n'
        'Still open (since June): no number?\n\n'
        '**Next**\n1. Still open (since May): not here?'
    )
    assert rf.open_items(text, settings()) == [
        ('2', 'delete the old index?'),
        ('3', 'apagar o \u00edndice?'),
        ('4', 'the name of the branch.'),
    ]
    assert titles(text) == ['Merge it?']
    assert rf.open_items('1. Still open (since May): delete it?', settings()) == []
    assert rf.open_items('', settings()) == []


def test_a_title_drops_the_number_of_its_decision():
    assert titles('**Decisions**\n1. **Decision 1: merge it?** It is safe.') == ['merge it?']


def test_numbers_under_an_item_are_its_options():
    text = '**Decisions**\n1. Which store?\n   1. sqlite\n   2. a file\n2. Which name?\n   1. a'
    assert titles(text) == ['Which store?', 'Which name?']


def test_what_follows_the_list_is_no_part_of_its_last_item():
    for after in (
        '\n\nWhat do you think?',
        '\nStill open (since Monday): delete it?',
        '\n- And the docs?',
        '\n```\n1. code?\n```\n\nIs it?',
        '\n> 2. quoted?',
    ):
        assert titles('**Decisions**\n1. Approve the release' + after) == ['Approve the release'], (
            after
        )


def test_only_the_second_field_holds_decisions():
    text = message('**Outcome**\n1. Fixed?', '**Decisions:** None', '**Next**\n1. Test?')
    assert titles(text) == []
    assert titles('1. Delete it?') == []
    assert titles('**Decisions**\n1. A?\n\nNext: b\n\n**Decisions**\n1. C?') == ['A?', 'C?']


def test_a_fence_opened_on_a_list_marker_line_closes_where_it_should():
    for opener in ('- ```sh', '1. ```sh', '  * ~~~', '(1) ```'):
        fence = opener.split()[1].rstrip('sh')
        text = f'Outcome: a\n{opener}\n  Next: in code\n  {fence}\nNext: b'
        assert [label for label, _ in rf.read_fields(text, settings())] == ['Outcome', 'Next'], (
            opener
        )
    text = '**Decisions**\n1. ```sh\n   rm -r build\n   ```\n   Run it?\n2. Tag it?'
    assert titles(text) == ['Run it?', 'Tag it?']


def test_a_label_opens_a_field_only_at_the_start_of_a_line():
    for text in ('   Next: the tag.', ' **Next** run', '  ## Next', '\tNext: the tag.'):
        assert rf.read_fields(text, settings()) == [], text
    text = '**Decisions**\n1. Tag it?\n   Next: the tag.\n2. Push it?'
    assert titles(text) == ['Tag it?', 'Push it?']


def test_options_under_a_heading_or_bold_item_are_not_decisions():
    for first, second in (
        ('### 1. Which store?', '### 2. Which name?'),
        ('**1. Which store?**', '**2. Which name?**'),
        ('**1.** Which store?', '**2.** Which name?'),
    ):
        text = f'**Decisions**\n{first}\n\n1. sqlite\n2. a file\n\n{second}\n1. a\n2. b'
        assert titles(text) == ['Which store?', 'Which name?'], first


def test_a_plain_number_after_a_bold_one_goes_on_with_the_list():
    text = '**Decisions**\n**1. Merge it?**\n2. Tag it?\n3. Push it?'
    assert titles(text) == ['Merge it?', 'Tag it?', 'Push it?']
    text = '**Decisions**\n**1. Which store**\n1. sqlite\n2. a file?\n\n**2. Which name?**'
    assert titles(text) == ['Which store', 'Which name?']


def test_a_decision_may_be_named_by_a_word():
    for one, two in (
        ('### Decision 1: Which store?', '### Decision 2: Which name?'),
        ('**Decision 1: Which store?**', '**Decision 2: Which name?**'),
        ('**Decision A.** Which store?', '**Decision B.** Which name?'),
        ('**Decision 1**: Which store?', '**Decision 2**: Which name?'),
        ('Decision 1: Which store?', 'Decision 2: Which name?'),
        ('### Decis\u00e3o 1 \u2014 Which store?', '### Decis\u00e3o 2 \u2014 Which name?'),
        ('### Decision 1\nWhich store?', '### Decision 2\nWhich name?'),
    ):
        text = f'**Decisions**\n{one}\n1. sqlite\n2. a file\n\n{two}\n1. a\n2. b'
        assert titles(text) == ['Which store?', 'Which name?'], one
    for prose in ('Decision 1 waits for you.', 'Decision to merge: yes.', 'Decisions 1: none'):
        assert titles(f'**Decisions**\n{prose}') == [], prose


def test_a_number_needs_no_space_before_a_word():
    assert titles('**Decisions**\n1.Merge it?\n2) Tag it?\n3)Push it?') == [
        'Merge it?',
        'Tag it?',
        'Push it?',
    ]
    for prose in ('1.5 times slower', '2.x is gone', '3.14 is pinned'):
        assert titles(f'**Decisions**\n{prose}') == [], prose


def test_a_decision_says_its_number_and_its_lines():
    text = (
        'Outcome: a\n**Decisions:** 1. Merge it? Safe.\n   - now\nI would wait.\n   - or not\n\n'
        '2. The old index\n   is stale. Delete it?\n\n   It is big.\n\nNext words\n'
        '3. Answered (tag it): "yes"\n4. Push it\n   1. now?\n'
    )
    found = [(d.number, d.title, d.said, list(d.lines)) for d in rf.new_decisions(text, settings())]
    assert found == [
        ('1', 'Merge it?', 'Safe.\n- now', [1, 2]),
        ('2', 'The old index is stale. Delete it?', 'It is big.', [6, 7, 8, 9]),
        ('4', 'Push it', '1. now?', [13, 14]),
    ], found


def test_emphasis_is_no_part_of_a_title():
    for item in (
        '*Merge it?* It is safe.',
        '__Merge it?__ It is safe.',
        '***Merge it?*** It is safe.',
        '**_Merge_ it?**',
    ):
        expected = '_Merge_ it?' if '_Merge_' in item else 'Merge it?'
        assert titles(f'**Decisions**\n1. {item}') == [expected], item
    assert titles('**Decisions**\n__1. Merge it?__') == ['Merge it?']
    for kept in (
        'Delete `**/*.py` and snake__case__ names after 2 * 3 * 4 runs?',
        'Keep *.py or *.md files?',
    ):
        assert titles(f'**Decisions**\n1. {kept}') == [kept], kept


def test_where_a_title_ends():
    for item, title in (
        ('Change `a? b` now? Yes.', 'Change `a? b` now?'),
        ('Drop `x. y` today. It is old.', 'Drop `x. y` today.'),
        ('Merge it?\u2014I recommend yes.', 'Merge it?'),
        ('Merge it?\u2013I recommend yes.', 'Merge it?'),
        ('The reader asked "merge it?" and I say yes.', 'The reader asked "merge it?'),
    ):
        assert titles(f'**Decisions**\n1. {item}') == [title], item


def test_what_counts_as_a_number_and_where_the_list_starts():
    assert titles('**Decisions**\n(1) Merge it?\n(2) Tag it?') == ['Merge it?', 'Tag it?']
    assert titles('**Decisions**\n\t1. Merge it?\n\t2. Tag it?\n\t\t1. now') == [
        'Merge it?',
        'Tag it?',
    ]
    text = '**Decisions**\n  1. First?\n  2. Second?\n\nSteps after:\n\n1. x'
    assert titles(text) == ['First?', 'Second?']
    assert titles('**Decisions:** 1. A?\n  1. option') == ['A?']
    for numbers in (' 9. A?\n10. B?', '9. A?\n 10. B?'):
        assert titles(f'**Decisions**\n{numbers}') == ['A?', 'B?'], numbers


def test_a_long_run_of_spaces_or_of_marks_is_read_in_linear_time():
    start = time.perf_counter()
    for head in ('## Next', '**Next', '## Next -', '**Next:', 'Next'):
        rf.read_fields(head + ' ' * 40_000 + 'x', settings())
    titles('**Decisions**\n1. ' + '*a ' * 20_000)
    for symbol in '"\'(*[_\u201c\u2014':
        rf.questions_missing(symbol * 40_000 + '1', [symbol * 40_000 + ' Which index stays?'])
    assert time.perf_counter() - start < 5


def test_the_symbols_that_may_stand_before_the_first_word():
    def before(text: str) -> int:
        return rf._BEFORE.match(text).end()

    # A symbol that is not in the list, such as `>`, `$` or `#`, is part of what is compared.
    for symbol in map(chr, range(128)):
        if not symbol.isspace():
            assert before(symbol + 'a') == (symbol in '"\'(*[_'), repr(symbol)
    for symbol in '\u00bf\u00ab\u2013\u2014\u201c\u2026\u2192\U0001f600':
        assert before(symbol + 'a') == 1, ascii(symbol)
    for word in '\u00e9\u00df\u4e2d':
        assert before(word + 'a') == 0, ascii(word)
    assert before('*"(a') == 3 and before('"1') == 0


def test_an_endless_number_is_not_a_setting():
    with home() as root:
        path = write(root / '.claude/reader-reports.json', '{"away_hours": Infinity}')
        found, problems = load(root)
        assert found['away_hours'] == 24
        assert len(problems) == 1 and ' away_hours ' in problems[0] and str(path) in problems[0]


def test_an_exact_line_in_italics_is_still_an_exact_line():
    for line in (
        '*Still open* (since Monday): delete it?',
        '__Answered__ (delete it): "yes"',
        '*Retirada (apagar): já foi*',
    ):
        assert titles(f'**Decisions**\n1. {line}\n2. Tag it?') == ['Tag it?'], line
        assert titles(f'**Decisions**\n1. Tag it\n{line}') == ['Tag it'], line


def test_a_question_is_read_without_the_number_of_its_decision():
    same = 'Should the old index go?'
    for text in (
        same,
        f'Decision 1: {same}',
        f'**Decision 12:** {same}',
        f'**Decision 1: {same}**',
        f'Decis\u00e3o 3 - {same}',
        f'decisao 3: {same}',
        f'1. Decision 2: {same}',
    ):
        assert rf.unnumbered(text) == same, (text, rf.unnumbered(text))
    for text in ('Decision 1', 'Decision 1 or 2?', 'Which decision: 1 or 2?', ''):
        assert rf.unnumbered(text) == text, (text, rf.unnumbered(text))


ASKED = 'Posso apagar a pasta cache-antigo da decis\u00e3o de mar\u00e7o hoje?'


def _with(there: str, text: str = ASKED) -> str:
    """`text` with one of its words written as `there`."""
    return text.replace('cache-antigo', there)


def test_one_question_in_every_spelling():
    for text in (
        ASKED,
        _with('`cache-antigo`'),
        _with('``cache-antigo``'),
        _with('***cache-antigo***'),
        _with('cache\u2011antigo'),
        _with('cache\\-antigo'),
        _with('[cache-antigo](https://a.example/x_y_z)'),
        _with('[cache-antigo](https://a.example/x "a title")'),
        _with('[cache-antigo](<C:/a b/c>)'),
        _with('[cache-antigo](C:/a b/c.md)'),
        _with('[cache-antigo][1]'),
        _with('[`cache-antigo`](a.md)'),
        *(f'{mark}{ASKED}{mark}' for mark in ('**', '*', '_', '__', '`')),
        f'**_{ASKED}_**',
        f'[{ASKED}](https://a.example/x)',
        f'[{ASKED[:-1]}](https://a.example/x)?',
        f'\u201c{ASKED}\u201d',
        f'({ASKED})',
        unicodedata.normalize('NFD', ASKED),
        'Posso apagar a pasta cache-antigo da decisao de marco hoje?',
        ASKED.upper(),
        ASKED.replace(' ', '  '),
        ASKED.replace(' ', '\u00a0', 1),
        ASKED.replace('?', ' ?'),
        f'{ASKED}!',
        f'{ASKED[:-1]}.',
        f'{ASKED[:-1]}\u2026?',
        ASKED.replace(' hoje', ', hoje'),
        *(
            f'{sign}{ASKED}'
            for sign in ('\u2753 ', '\u2753', '\u26a0\ufe0f ', '\u2192 ', '\u2014 ')
        ),
        f'Decis\u00e3o 2: {ASKED}',
        f'\u2753 **Decision 1:** {ASKED}',
        f'1. {ASKED}',
        # What is left of a mark that closes after the question.
        *(f'{mark}{ASKED}' for mark in ('_', '\u201c', '[', '(')),
    ):
        assert rf.same_question(text, ASKED) and rf.same_question(ASKED, text), text
    assert rf.same_question('Should I merge PR #12?', 'should I merge PR 12')


def test_two_questions_that_look_alike():
    link = 'Should I merge [the change](https://a.example/{})?'
    for one, other in (
        ('Use C++ here?', 'Use C# here?'),
        ('Use C++ here?', 'Use C here?'),
        ('Use C# here?', 'Use C here?'),
        ('Is it C++?', 'Is it C?'),
        ('Delete what is > 5 days old?', 'Delete what is < 5 days old?'),
        ('Delete old_cache?', 'Delete oldcache?'),
        ('Ship v1.2?', 'Ship v12?'),
        ('Wait 1.5 days?', 'Wait 15 days?'),
        ('Merge PR A?', 'Merge PR B?'),
        ('Merge PR #12?', 'Merge PR #13?'),
        ('Move the index to the bucket?', 'Move the bucket to the index?'),
        ('Delete the *.log files?', 'Delete the log files?'),
        ('*.log files: delete?', 'log files: delete?'),
        ('Delete the old index?', 'Delete the old index backup?'),
        (link.format(12), link.format(13)),
        ('Set limits[0][1]?', 'Set limits[0][2]?'),
    ):
        assert not rf.same_question(one, other) and not rf.same_question(other, one), (one, other)
    plain, both = 'Should I merge the change?', f'{link.format(12)} See [it](b.md).'
    for number in (12, 13):
        assert rf.same_question(plain, link.format(number)), number
    assert rf.same_question(both, 'Should I merge [the change](b.md)? See it.')
    assert not rf.same_question(both, 'Should I merge [the change](c.md)? See it.')


def test_the_questions_a_text_lacks_when_one_is_inside_another():
    one = 'Delete the index?'
    two = 'Should we delete the index?'
    three = 'Before the release, should we delete the index?'
    for text, questions, missing in (
        (three, [one, three, two], [one, two]),
        (three, [two, one, three], [two, one]),
        (f'- {three}\n- {three}\n', [one, three], [one]),
        (f'- {three}\n- {two}\n', [one, two, three], [one]),
        (f'- {one}\n- {three}\n', [one, two, three], [two]),
        (f'- {one}\n- {two}\n- {three}\n', [one, two, three], []),
        (f'- {three}\n- {two}\n- {one}\n', [one, two, three], []),
        (three, [one], []),
        (one, [three, one], [three]),
        (one, [one, one.upper()], []),  # the same words are not a longer question
        ('Nothing.', [three, one], [three, one]),
        (three, [], []),
    ):
        assert rf.questions_missing(text, questions) == missing, (text, questions)


def test_many_questions_cost_about_what_one_does():
    questions = [f'Should part {number} go to the new bucket?' for number in range(40)]
    lines = [f'- Line {number}: the nightly job of the old index is slow.' for number in range(960)]

    def best(asked: list[str]) -> float:
        times = []
        for _ in range(3):
            # A line that changes, so that no run finds its answer kept by the one before.
            text = '\n\n'.join([*lines, *questions, f'- Run {time.perf_counter_ns()}'])
            start = time.perf_counter()
            assert rf.questions_missing(text, asked) == []
            times.append(time.perf_counter() - start)
        return min(times)

    many, one = best(questions), best(questions[:1])
    assert many < 10 * one, f'{many / one:.1f} times'


def test_a_title_that_a_mark_opens_before_and_closes_after():
    for item, title in (
        (f'*{ASKED}*', ASKED),
        (f'_{ASKED}_', f'_{ASKED}_'),
        (f'\u201c{ASKED}\u201d', f'\u201c{ASKED}'),
        (f'\u00ab{ASKED}\u00bb', f'\u00ab{ASKED}'),
        (f'[{ASKED}](https://a.example/x)', f'[{ASKED}](https://a.example/x)'),
        (f'**[{ASKED}](a b.md)**', f'[{ASKED}](a b.md)'),
        (f'[{ASKED}][1]', f'[{ASKED}][1]'),
        (f'[{ASKED[:-1]}](a.md)?', f'[{ASKED[:-1]}](a.md)?'),
    ):
        for rest in ('', ' Recomendo sim.'):
            assert titles(f'**Decisions**\n1. {item}{rest}') == [title], item
        assert rf.same_question(title, ASKED), title


def test_an_open_item_in_the_words_a_reader_would_use():
    q = 'delete the old index?'
    for label in (
        'Still open (since 23 December):',
        'Open since 23 December:',
        'Still open since 2026-12-23 14:30:',
        'Open (since 23 December):',
        'Aberta desde 23/12:',
        'Em aberto desde 23/12:',
        'Ainda em aberto desde 23/12:',
        'Aberta (desde 23/12):',
        'Ainda em aberto (desde 23/12):',
        '**Aberta desde 23/12.**',
        '**Aberta desde 23/12:**',
        '**Still open** since 23 December:',
    ):
        text = f'**Decisions**\n1. {label} {q} I recommend it.\n2. Tag it?'
        assert rf.open_items(text, settings()) == [('1', q)], label
        assert titles(text) == ['Tag it?'], label
    for asked in (
        'Open the beta to everyone today?',
        'Open since when?',
        'Aberta a turma, posso avisar?',
        'Em aberto: qual nome?',
        'Open: the beta or the pilot?',
    ):
        text = f'**Decisions**\n1. {asked}'
        assert titles(text) == [asked] and rf.open_items(text, settings()) == [], asked


def test_each_problem_says_what_the_key_takes():
    for given, said in (
        ({'panel': {'link': 'yes'}}, 'panel.link takes true or false'),
        ({'panel': {'root': 'here'}}, 'panel.root takes an absolute path'),
        ({'panel': 3}, 'panel takes an object'),
        ({'check': True}, 'check takes "on", "observe" or "off"'),
        ({'away_hours': 0}, 'away_hours takes a number above 0'),
        ({'fields': ['A', 'A', 'B', 'C']}, 'fields takes four different labels'),
        ({'project_report': 'series'}, 'project_report takes "due" or "asked"'),
        ({'closing_report': 'asked'}, 'closing_report is not a setting'),
        (
            {'limits': {'project_report_words': '1800'}},
            'limits.project_report_words takes a whole number above 0',
        ),
        ({'limits': {'turn': '900'}}, 'limits.turn takes a whole number above 0'),
        ({'full_decisions': -1}, 'full_decisions takes a whole number, 0 or more'),
    ):
        with home() as root:
            write(root / '.claude/reader-reports.json', given)
            (problem,) = load(root)[1]
            assert f' {said}' in problem and problem.endswith('.'), problem


if __name__ == '__main__':
    for _name, _fn in list(globals().items()):
        if _name.startswith('test_') and callable(_fn):
            _fn()
    print('ok: report form')
