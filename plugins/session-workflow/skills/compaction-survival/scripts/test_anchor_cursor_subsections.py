"""Which text of an anchor is its cursor: subheadings, and a title that says "cursor".

Contract under test: an over-budget HEAD loses other sections before any part of its
cursor. The subsections of the Cursor section are the cursor too, so the next action
reaches the new context and the drop line does not count it among what was lost. What is
not below the Cursor heading keeps its place in the drop order. A cursor that alone
overruns the budget loses its largest subsections first, by name.

A title or another section that has the word "cursor" in its name is not the cursor when the
anchor has a Cursor section: that one is kept, and `--step` writes in it, numbered one past
the highest entry of the cursor, its subsections included. An old anchor's
pointer and `--list-dormant` show the next action of the cursor, also when it stands below a
subheading.

The hook runs as a session start runs it, on a folder each case makes and removes.

Stdlib-runnable: `python test_anchor_cursor_subsections.py`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'anchor_inject.py'
BUDGET = 8_000
WRAPPER = 1_500  # room for the lines the hook puts around the HEAD
TAIL = '<!-- anchor:tail -->\nold decisions\n'


def _run(anchor_text: str, *args: str, age_h: int = 0) -> str:
    """The script's output for one anchor of that age: as the session-start hook when
    `args` is empty, else as that arm on the anchor (`--list-dormant`: on its folder)."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        anchors = root / '.claude' / 'anchors'
        anchors.mkdir(parents=True)
        anchor = anchors / 'run.md'
        anchor.write_text(anchor_text, encoding='utf-8')
        when = time.time() - age_h * 3600
        os.utime(anchor, (when, when))
        target = anchors if args == ('--list-dormant',) else anchor
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=str(root / 'data'))
        env.pop('SESSION_WORKFLOW_ANCHOR_HOOKS', None)
        payload = {
            'hook_event_name': 'SessionStart',
            'source': 'compact',
            'session_id': 'test-session',
            'cwd': str(root),
        }
        proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, str(SCRIPT), *args, *([str(target)] if args else [])],
            input=json.dumps(payload),
            capture_output=True,
            encoding='utf-8',
            env=env,
            timeout=60,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        return proc.stdout


def injected(head: str, age_h: int = 0) -> str:
    out = _run(head + TAIL, age_h=age_h)
    return json.loads(out)['hookSpecificOutput']['additionalContext']


def drop_line(context: str) -> str:
    return next((line for line in context.splitlines() if line.startswith('[dropped')), '')


def filler(size: int) -> str:
    return ('standing text ' * (size // 14 + 1))[:size] + '\n'


def cursor(level: int = 2, size: int = 200) -> str:
    mark, sub = '#' * level, '#' * (level + 1)
    return (
        f'{mark} Cursor\n\n'
        f'{sub} Done\n\nthe schema was moved\n{filler(size)}\n'
        f'{sub} In progress\n\nthe second table\n\n'
        f'{sub} Next action\n\nrun the parity check on table two\n\n'
    )


PARTS = ('the schema was moved', 'the second table', 'run the parity check on table two')


def _assert_cursor_whole(context: str) -> None:
    for part in PARTS:
        assert part in context, f'lost from the cursor: {part}\n{drop_line(context)}'
    for name in ('Done', 'In progress', 'Next action'):
        assert name not in drop_line(context), drop_line(context)
    places = [context.index(part) for part in ('## Mission', *PARTS)]
    assert places == sorted(places), 'the cursor moved from its place in the file'
    assert len(context) <= BUDGET + WRAPPER, len(context)


def test_a_cursor_written_in_subsections_survives_a_cut():
    context = injected(
        f'## Mission\n\nmove two tables\n\n## Standing directives\n\n{filler(9_000)}\n{cursor()}'
    )
    _assert_cursor_whole(context)
    assert 'Standing directives' in drop_line(context), drop_line(context)


def test_a_section_that_fits_only_without_the_subsections_is_the_one_dropped():
    # The directives fit beside a bare `## Cursor` line, not beside the whole cursor.
    context = injected(
        '## Mission\n\nmove two tables\n\n'
        f'## Standing directives\n\n{filler(6_500)}\n{cursor(size=1_500)}'
    )
    _assert_cursor_whole(context)
    assert 'Standing directives' in drop_line(context), drop_line(context)


def test_the_cursor_may_be_a_heading_of_any_level():
    for level in (1, 3):
        mark = '#' * level
        context = injected(
            f'{mark} Mission\n\nmove two tables\n\n'
            f'{mark} Standing directives\n\n{filler(9_000)}\n{cursor(level)}'
        )
        # The order check reads `## Mission`; give it the text it looks for at any level.
        _assert_cursor_whole(context.replace(f'{mark} Mission', '## Mission'))


def test_a_deeper_heading_inside_a_subsection_is_the_cursor_too():
    context = injected(
        '## Mission\n\nmove two tables\n\n'
        f'## Standing directives\n\n{filler(9_000)}\n{cursor()}'
        '#### If it fails\n\nrestore the copy first\n\n'
    )
    _assert_cursor_whole(context)
    assert 'restore the copy first' in context, drop_line(context)


def test_the_size_report_says_the_same_as_the_injection():
    out = _run(
        f'## Mission\n\nmove two tables\n\n## Standing directives\n\n{filler(9_000)}\n'
        f'{cursor()}{TAIL}',
        '--head-fit',
    )
    dropped = next(line for line in out.splitlines() if line.startswith('would drop'))
    assert 'Standing directives' in dropped, out
    assert 'Next action' not in dropped, out


def test_the_section_after_the_cursor_is_not_part_of_it():
    context = injected(
        f'## Mission\n\nmove two tables\n\n## Standing directives\n\n{filler(9_000)}\n{cursor()}'
        f'## Invariants\n\nkeep the old table\n{filler(3_000)}\n### Why\n\na reader uses it\n\n'
    )
    assert 'keep the old table' not in context
    assert 'a reader uses it' not in context
    assert 'Invariants' in drop_line(context), drop_line(context)


def test_the_subsections_of_another_section_are_not_reserved():
    context = injected(
        f'## Mission\n\nmove two tables\n\n## Cursor\n\n- [3] run the parity check\n\n'
        f'## Standing directives\n\n{filler(9_000)}\n### Next meeting\n\nask for the key\n\n'
    )
    assert 'run the parity check' in context
    assert 'ask for the key' not in context
    assert 'Next meeting' in drop_line(context), drop_line(context)


def test_a_title_that_says_cursor_does_not_take_the_whole_anchor():
    # Everything is below such a title. The cut stays between sections, as for any title.
    context = injected(
        '# Anchor for the cursor rewrite\n\n## Mission\n\nmove two tables\n\n'
        f'## Standing directives\n\n{filler(9_000)}\n## Cursor\n\n- [3] run the parity check\n\n'
    )
    assert 'move two tables' in context
    assert 'standing text standing text' not in context, 'a section was cut inside'
    assert 'Standing directives' in drop_line(context), drop_line(context)


def test_a_cursor_that_overruns_loses_its_largest_subsection_and_says_so():
    context = injected(f'## Mission\n\nmove two tables\n\n{cursor(size=9_000)}')
    for kept in ('move two tables', '## Cursor', *PARTS[1:]):
        assert kept in context, f'{kept}\n{drop_line(context)}'
    assert 'the schema was moved' not in context
    assert 'Done' in drop_line(context), drop_line(context)
    assert len(context) <= BUDGET + WRAPPER, len(context)


def test_an_overrunning_cursor_without_subsections_is_cut_as_before():
    context = injected(
        f'## Mission\n\nmove two tables\n\n## Cursor\n\n- [3] the parity check\n{filler(9_000)}\n'
    )
    assert 'the parity check' in context
    assert len(context) <= BUDGET + WRAPPER, len(context)
    assert 'truncated' in context, context[-400:]


# ------------------------------------------------------- a title that says "cursor"

TITLES = ('# Anchor for the cursor rewrite', '# Cursor rewrite: control anchor')


def test_the_cursor_section_is_kept_below_a_title_that_says_cursor():
    for title in TITLES:
        for body in ('- [3] run the parity check on table two\n\n', None):
            section = f'## Cursor\n\n{body}' if body else cursor()
            head = (
                f'{title}\n\n## Mission\n\nmove two tables\n\n'
                f'## Standing directives\n\n{filler(9_000)}\n{section}'
            )
            context = injected(head)
            assert 'run the parity check on table two' in context, f'{title}\n{drop_line(context)}'
            assert 'move two tables' in context, title
            assert 'truncated' not in context, title
            assert 'Standing directives' in drop_line(context), title
            out = _run(head + TAIL, '--head-fit')
            dropped = next(line for line in out.splitlines() if line.startswith('would drop'))
            assert 'Cursor' not in dropped, out


def test_a_title_that_says_cursor_with_no_cursor_below_it_cuts_between_sections():
    for title in TITLES:
        context = injected(
            f'{title}\n\n## Mission\n\nmove two tables\n\n'
            f'## Standing directives\n\n{filler(9_000)}\n'
        )
        assert 'move two tables' in context, title
        assert 'standing text standing text' not in context, title
        assert 'Standing directives' in drop_line(context), title


def test_the_cursor_section_is_kept_below_a_section_that_mentions_it():
    for section in ('## Cursor\n\n- [3] run the parity check on table two\n\n', cursor()):
        context = injected(
            '## Mission - rewrite the cursor reserve\n\nmove two tables\n\n'
            f'## Standing directives\n\n{filler(9_000)}\n{section}'
        )
        assert 'run the parity check on table two' in context, drop_line(context)
        assert 'move two tables' in context
        assert 'truncated' not in context
        assert 'Standing directives' in drop_line(context), drop_line(context)


def test_a_cursor_section_with_a_longer_name_is_still_the_cursor():
    for name in ('Live cursor', 'Cursor (track B)'):
        context = injected(
            f'## Mission\n\nmove two tables\n\n## Standing directives\n\n{filler(9_000)}\n'
            f'## {name}\n\n- [3] run the parity check on table two\n\n'
        )
        assert 'run the parity check on table two' in context, f'{name}\n{drop_line(context)}'


# ------------------------------------------------------- --step


def _stepped(head: str) -> str:
    """The anchor's text after `--step` adds the entry `the new entry` to it."""
    with tempfile.TemporaryDirectory() as td:
        anchor = Path(td) / 'run.md'
        anchor.write_text(f'{FENCED}{head}{TAIL}', encoding='utf-8', newline='\n')
        proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, str(SCRIPT), '--step', str(anchor), 'the new entry'],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding='utf-8',
            env=dict(os.environ, CLAUDE_PLUGIN_DATA=str(Path(td) / 'data')),
            timeout=60,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        return anchor.read_text(encoding='utf-8')


FENCED = '---\nformat: anchor/v1\n---\n'
OPEN = '## Mission\n\nmove two tables\n\n## Cursor\n\n'
REST = '- [3] the second table\n- [2] the first table\n\n## Invariants\n\nkeep the old table\n\n'


def test_step_writes_in_the_cursor_section_below_a_title_that_says_cursor():
    for title in TITLES:
        for intro in ('', 'started in spring\n\n'):
            head = f'{title}\n\n{intro}{OPEN}'
            text = _stepped(head + REST)
            assert text == f'{FENCED}{head}- [4] the new entry\n{REST}{TAIL}', text


def test_step_writes_first_in_the_cursor_section_as_before():
    for title in ('', '# Anchor for the table move\n\n'):
        text = _stepped(f'{title}{OPEN}{REST}')
        assert text == f'{FENCED}{title}{OPEN}- [4] the new entry\n{REST}{TAIL}', text


def _assert_new_entry(head: str, number: int) -> str:
    """`--step` adds one line, `- [number] ...`, inside the Cursor section, and no other."""
    text = _stepped(head)
    entry = f'- [{number}] the new entry'
    assert entry in text.splitlines(), text
    section = text.split('\n## Cursor\n', 1)[1].split('\n## ', 1)[0].split(TAIL, 1)[0]
    assert entry in section.splitlines(), text
    before = [line for line in f'{FENCED}{head}{TAIL}'.splitlines() if line]
    assert [line for line in text.splitlines() if line and line != entry] == before, text
    return text


ENTRIES_BELOW = (
    '## Mission\n\nmove two tables\n\n## Cursor\n\n'
    '### Done\n\n- [3] the first table\n- [2] the schema\n\n'
    '### In progress\n\n- [5] the second table\n- [4] its index\n\n'
)


def test_step_counts_the_entries_below_the_subheadings_of_the_cursor():
    _assert_new_entry(ENTRIES_BELOW, 6)
    _assert_new_entry(ENTRIES_BELOW.replace('## Cursor\n\n', '## Cursor\n\n- [1] start\n\n'), 6)
    _assert_new_entry(f'{ENTRIES_BELOW}#### Its copies\n\n- [8] the third copy\n\n', 9)


def test_step_numbers_a_cursor_without_subheadings_as_before():
    _assert_new_entry(f'{OPEN}{REST}', 4)
    _assert_new_entry(f'{OPEN}- [2] the first table\n- [7] the second table\n\n', 8)
    _assert_new_entry(f'{OPEN}the work starts here\n\n', 1)


def test_step_starts_at_one_when_no_entry_stands_below_the_subheadings():
    _assert_new_entry(f'## Mission\n\nmove two tables\n\n{cursor()}', 1)


def test_step_does_not_count_the_entries_of_another_section():
    _assert_new_entry(f'{OPEN}{REST}## History\n\n- [40] an old run\n\n### May\n\n- [41] x\n\n', 4)


# ------------------------------------------------------- the pointer and --list-dormant

OLD = 100  # hours: past the pointer's limit and the dormant sweep's


def shown(head: str) -> tuple[str, str]:
    """(the pointer of an old anchor, its `--list-dormant` line)."""
    pointer = injected(head, age_h=OLD)
    assert '## Mission' not in pointer, 'not a pointer: the HEAD was injected'
    dormant = _run(head + TAIL, '--list-dormant', age_h=OLD)
    assert 'run.md' in dormant, dormant
    return pointer, dormant


def test_the_next_action_below_a_subheading_is_shown():
    for name in ('Next action', 'Next action on resume', 'Next'):
        head = f'## Mission\n\nmove two tables\n\n{cursor()}'.replace(
            '### Next action', f'### {name}'
        )
        for text in shown(head):
            assert 'run the parity check on table two' in text, f'{name}\n{text}'
            assert 'the schema was moved' not in text, f'{name}\n{text}'


def test_the_newest_entry_below_subheadings_is_shown():
    head = (
        '## Mission\n\nmove two tables\n\n## Cursor\n\n'
        '### Table one\n\n- [1] copied\n- [2] checked\n\n'
        '### Table two\n\n- [4] copied, the check is next\n- [3] mapped\n\n'
    )
    for text in shown(head):
        assert 'copied, the check is next' in text, text


def test_the_entry_that_step_wrote_is_shown():
    for head in (ENTRIES_BELOW, f'{OPEN}{REST}'):
        for text in shown(_stepped(head).removesuffix(TAIL)):
            assert 'the new entry' in text, text


def test_a_step_is_shown_before_an_older_next_action():
    # As it always was: what `--step` wrote is newer than the text it did not touch.
    head = f'{ENTRIES_BELOW}### Next action\n\nrun the parity check on table two\n\n'
    for text in shown(head):
        assert 'run the parity check on table two' in text, text
    for text in shown(_stepped(head).removesuffix(TAIL)):
        assert 'the new entry' in text, text


def test_a_cursor_with_its_entries_first_is_shown_as_before():
    head = (
        '## Mission\n\nmove two tables\n\n## Cursor\n\n- [3] mapped\n- [4] run the check\n\n'
        '### Notes\n\na reader uses it\n\n'
    )
    for text in shown(head):
        assert 'run the check' in text, text


def test_the_section_after_an_empty_cursor_is_not_shown_as_the_cursor():
    head = '## Mission\n\nmove two tables\n\n## Cursor\n\n## Next meeting\n\nask for the key\n\n'
    for text in shown(head):
        assert 'ask for the key' not in text, text


def test_the_cursor_shown_is_not_the_text_below_a_heading_that_mentions_it():
    for title in (*TITLES, '## Aim of the cursor rewrite'):
        head = f'{title}\n\nstarted in spring\n\n## Mission\n\nmove two tables\n\n{cursor()}'
        for text in shown(head):
            assert 'run the parity check on table two' in text, f'{title}\n{text}'


if __name__ == '__main__':
    cases = {name: value for name, value in list(globals().items()) if name.startswith('test_')}
    failed = []
    for name, case in cases.items():
        try:
            case()
        except AssertionError as error:
            failed.append(name)
            print(f'FAIL {name}\n  {error}')
        else:
            print(f'pass {name}')
    if failed:
        sys.exit(f'{len(failed)} of {len(cases)} cases failed')
    print(f'ok: {len(cases)} cursor subsection cases')
