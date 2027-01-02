"""Which heading is the cursor, which line of it is shown, and what an overrun costs.

Contract under test. The section named exactly `Cursor` is the cursor, wherever it stands.
With none, the first heading that mentions one is, as it always was, and a document title
comes last. The sections below a title are not part of a cursor.

A pointer shows what stands directly below the cursor's heading. Only when nothing does is
it read from the subheadings: the first line of the next action, else the highest numbered
entry, else nothing. A finished item is never shown as where the work stands.

A cursor that overruns the budget loses its largest subsections, by name. What stands
directly below its heading and the next action are kept, and the other sections are not lost
to a long list of finished work.

Stdlib-runnable: `python test_anchor_cursor_choice.py`.
"""

from __future__ import annotations

import sys
import time

from anchor_inject import is_anchor_shaped
from test_anchor_cursor_subsections import (
    TAIL,
    _run,
    _stepped,
    drop_line,
    filler,
    injected,
    shown,
)

MISSION = '## Mission\n\nmove two tables\n\n'
DIRECTIVES = f'## Standing directives\n\n{filler(9_000)}\n'


def _assert_shown(head: str, wanted: str, *unwanted: str) -> None:
    for text in shown(head):
        assert wanted in text, f'{head[:200]}\n{text}'
        for other in unwanted:
            assert other not in text, f'{head[:200]}\n{text}'


# ------------------------------------------------------- which heading

LIVE_AND_OTHER = (
    ('Cursor now', 'Cursor (old)'),
    ('3. Cursor - live state', '5. Why one cursor'),
    ('Where we are (cursor)', 'Cursor history'),
    ('State / cursor of today', 'Rules of the cursor'),
    ('Live cursor (track A) - now', 'Cursor rules'),
)


def test_the_first_heading_that_mentions_a_cursor_is_it_when_none_is_named_so():
    for live, other in LIVE_AND_OTHER:
        sections = f'## {live}\n\n- [9] the live step\n\n## {other}\n\n- [2] the old step\n\n'
        context = injected(f'{MISSION}{DIRECTIVES}{sections}')
        assert 'the live step' in context, f'{live}\n{drop_line(context)}'
        _assert_shown(f'{MISSION}{sections}', 'the live step', 'the old step')
        text = _stepped(f'{MISSION}{sections}')
        written = text.split(f'## {live}\n', 1)[1].split('\n## ', 1)[0]
        assert 'the new entry' in written, text


def test_the_section_named_cursor_is_it_also_below_others_that_mention_one():
    for other in ('Why one cursor', 'Cursor history', 'Live cursor'):
        head = f'{MISSION}## {other}\n\n- [9] the old step\n\n## Cursor\n\n- [3] the live step\n\n'
        _assert_shown(head, 'the live step', 'the old step')


def test_a_title_that_is_the_only_one_to_name_a_cursor_is_still_it():
    title = '# Cursor: project X\n\n'
    body = '## Done\n\nthe first table\n\n## Next\n\nthe second table\n\n'
    lines = _stepped(f'{title}{body}').splitlines()
    assert '- [1] the new entry' in lines, lines
    assert lines.index('- [1] the new entry') < lines.index('## Done'), lines
    assert is_anchor_shaped(f'{title}{body}')


def test_what_stands_below_a_title_named_cursor_is_not_the_cursor():
    head = '# Cursor\n\n- [3] the live step\n\n## Decisions\n\n- [40] the old step\n\n'
    _assert_shown(head, 'the live step', 'the old step')
    assert '- [4] the new entry' in _stepped(head).splitlines()


def test_a_title_named_cursor_gives_way_to_the_section():
    for title in ('# Cursor (project X)', '# Cursor'):
        context = injected(f'{title}\n\n{MISSION}{DIRECTIVES}## Cursor\n\n- [3] the live step\n\n')
        assert 'the live step' in context, f'{title}\n{drop_line(context)}'
        assert 'move two tables' in context, title


def test_an_empty_cursor_section_does_not_hide_the_one_of_another_track():
    head = f'{MISSION}## Cursor\n\n## Cursor (track B)\n\n- [8] the live step\n\n'
    _assert_shown(head, 'the live step')
    assert '- [9] the new entry' in _stepped(head).splitlines()


def test_a_heading_full_of_parentheses_is_read_at_once():
    # Quadratic work would take minutes here, and `_run` gives up after one.
    begun = time.monotonic()
    _run(f'{MISSION}## Cursor {"(" * 200_000}\n\n- [3] the live step\n\n{TAIL}', '--head-fit')
    assert time.monotonic() - begun < 50


# ------------------------------------------------------- which line


def test_what_stands_directly_below_the_heading_is_shown_first():
    for sub in ('Nextcloud', 'Next', 'Next action', 'Notes', 'Done'):
        head = f'{MISSION}## Cursor\n\n- [5] the live step\n\n### {sub}\n\n- [2] another text\n\n'
        _assert_shown(head, 'the live step', 'another text')


def test_the_next_action_is_found_in_either_language():
    for name in (
        'Next',
        'Next step',
        '**Next action**',
        'Próxima ação',
        'Próximos passos',
        'Próximo',
        'Proxima acao',
    ):
        head = (
            f'{MISSION}## Cursor\n\n### Done\n\nthe first table\n\n'
            f'### {name}\n\nthe second table\n\n'
        )
        _assert_shown(head, 'the second table', 'the first table')


def test_a_name_that_only_begins_like_it_is_not_the_next_action():
    for name in ('Nextcloud', 'Next.js upgrade (done)', 'Nexted'):
        head = (
            f'{MISSION}## Cursor\n\n### {name}\n\nthe first table\n\n'
            '### Next\n\nthe second table\n\n'
        )
        _assert_shown(head, 'the second table', 'the first table')


def test_the_first_of_the_next_steps_is_the_one_shown():
    head = f'{MISSION}## Cursor\n\n### Next\n\n- [5] the second table\n- [6] the third table\n\n'
    _assert_shown(head, 'the second table', 'the third table')


def test_finished_work_is_not_shown_as_where_it_stands():
    for head in (
        '### Done\n\nthe first table\n\n### In progress\n\nthe second table\n\n',
        '### Done\n\n- [1] the first table\n\n### Next\n\n#### 1. The second table\n\n',
    ):
        for text in shown(f'{MISSION}## Cursor\n\n{head}'):
            assert 'the first table' not in text, text


# ------------------------------------------------------- an overrun

NEXT = '### Next action\n\nrun the parity check\n\n'


def _sizes(head: str) -> str:
    out = _run(head + TAIL, '--head-fit')
    return next(line for line in out.splitlines() if line.startswith('would drop'))


def test_a_long_list_of_finished_work_does_not_cost_the_rest():
    progress = '### In progress\n\nthe second table\n\n'
    for order in ('before', 'after'):
        done = f'### Done\n\n{filler(8_200)}\n'
        below = done + progress + NEXT if order == 'before' else NEXT + progress + done
        head = (
            f'## Mission\n\nmove two tables\n{filler(900)}\n## Cursor\n\n{below}'
            f'## Invariants\n\nkeep the old table\n{filler(900)}\n'
        )
        context = injected(head)
        for kept in ('move two tables', 'the second table', 'run the parity', 'keep the old'):
            assert kept in context, f'{order}: {kept}\n{drop_line(context)}'
        assert 'standing text ' * 100 not in context, order
        assert 'Done' in drop_line(context), drop_line(context)
        assert 'truncated' not in context, context[-400:]
        assert 'Done' in _sizes(head)


def test_what_stands_directly_below_the_heading_survives_a_long_subsection():
    head = (
        f'{MISSION}## Cursor\n\n- [7] the live step\n\n### History\n\n{filler(9_000)}\n'
        '## Invariants\n\nkeep the old table\n\n'
    )
    context = injected(head)
    for kept in ('move two tables', 'the live step', 'keep the old table'):
        assert kept in context, f'{kept}\n{drop_line(context)}'
    assert 'History' in drop_line(context), drop_line(context)


def test_a_next_action_that_overruns_alone_is_cut_and_what_is_lost_is_named():
    head = (
        f'{MISSION}## Cursor\n\n### Done\n\nthe first table\n\n'
        f'### Next action\n\nrun the parity check\n{filler(9_000)}\n'
    )
    context = injected(head)
    assert 'run the parity check' in context
    assert 'truncated' in context, context[-400:]
    for name in ('Mission', 'Done'):
        assert name in drop_line(context), drop_line(context)


if __name__ == '__main__':
    cases = {name: value for name, value in list(globals().items()) if name.startswith('test_')}
    failed = []
    for name, case in cases.items():
        try:
            case()
        except AssertionError as error:
            failed.append(name)
            print(f'FAIL {name}\n  {str(error)[:600]}')
        else:
            print(f'pass {name}')
    if failed:
        sys.exit(f'{len(failed)} of {len(cases)} cases failed')
    print(f'ok: {len(cases)} cursor choice cases')
