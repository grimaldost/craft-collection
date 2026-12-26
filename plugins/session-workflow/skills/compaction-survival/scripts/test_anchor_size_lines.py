"""Tests of what the size output of `anchor_inject.py` says (T432a).

`--head-fit` and the warning after a write print one line per HEAD section with its size,
and the Cursor's line names its longest entry by id with its size. The warning repeats the
text of an entry only when the head is over the budget; near it, entries are named by id.

Every case runs the script as a subprocess on an anchor in a temporary folder.
`python test_anchor_size_lines.py` runs every test and prints `ok:`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'anchor_inject.py'
MARKER = '<!-- anchor:tail -->'
BUDGET = 8_000


def _run(args: list[str], root: Path, stdin: str = '') -> str:
    env = {k: v for k, v in os.environ.items() if k != 'SESSION_WORKFLOW_ANCHOR_HOOKS'}
    env.update(PYTHONIOENCODING='cp1252', CLAUDE_PLUGIN_DATA=str(root / 'data'))
    proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, '-B', str(SCRIPT), *args],
        input=stdin,
        capture_output=True,
        encoding='utf-8',
        env=env,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _anchor(root: Path, head: str) -> Path:
    anchor = root / '.claude' / 'anchors' / 'run.md'
    anchor.parent.mkdir(parents=True, exist_ok=True)
    anchor.write_bytes(f'{head}\n{MARKER}\n## Decisions log\n- [90] of the tail\n'.encode())
    return anchor


def head_fit(head: str) -> list[str]:
    with tempfile.TemporaryDirectory() as d:
        return _run(['--head-fit', str(_anchor(Path(d), head))], Path(d)).splitlines()


def warning(head: str) -> str:
    """The text of the warning after a write, '' when the write is silent."""
    with tempfile.TemporaryDirectory() as d:
        payload = {
            'hook_event_name': 'PostToolUse',
            'tool_name': 'Edit',
            'tool_input': {'file_path': str(_anchor(Path(d), head))},
            'session_id': 's',
        }
        out = _run(['--post-write'], Path(d), json.dumps(payload))
    return json.loads(out)['hookSpecificOutput']['additionalContext'] if out else ''


# ------------------------------------------------------------------ real-sized heads

FRONT = '---\nformat: anchor/v1\ntask: port the loader\n---\n'
SECTIONS = {  # characters of each section but the Cursor, in the order the reference gives
    'Mission': 900,
    'Resume steps': 700,
    'Invariants': 1_300,
    'In-flight work': 600,
    'Last-known-good': 700,
    'Plan pointer': 200,
}
# An older anchor: long headings, and a Cursor of bullets with no id.
LONG = {
    'Mission of the port, with the instructions that constrain it': 1_100,
    'Resume steps for a cold reader, in absolute paths': 900,
    'Invariants: decisions that no later turn may reopen': 1_600,
    'In-flight work and the command that proves each item': 700,
    'Last-known-good: branches, commits and pull requests': 900,
}


def _text(words: str, size: int) -> str:
    return (words + ' ' + 'detail of the work ' * (size // 19 + 1))[:size].rstrip() + '.'


def _head(cursor: str, size: int, sections: dict[str, int] = SECTIONS) -> str:
    """A HEAD of exactly `size` characters with this Cursor after the first section; the
    last section takes the difference."""
    blocks = [f'## {name}\n{_text("work", n)}\n' for name, n in sections.items()]
    blocks.insert(1, f'## Cursor\n\n{cursor}')
    pad = size - len(FRONT + '\n'.join(blocks))
    assert pad >= 0, pad
    head = FRONT + '\n'.join(blocks)[:-1] + 'x' * pad + '\n'
    assert len(head) == size
    return head


ONE_TRACK = f'- [31] {_text("gate green", 900)}\n- [30] {_text("loader ported", 700)}\n'
MANY_STEPS = ''.join(f'- [{n}] {_text(f"phase {n} closed", 260)}\n' for n in range(9, 0, -1))
TRACKS = ''.join(
    f'- [{name}] {_text("in review", 300)} | merge after the yes | owner\n'
    for name in ('parser', 'docs', 'loader', 'release', 'gate')
)
NO_IDS = ''.join(f'- {x}: {_text("the port", 400)}\n' for x in ('Done', 'In progress', 'Next'))

# ------------------------------------------------------------------------- the tests


def test_head_fit_prints_each_section_with_its_size_in_document_order():
    head = (
        FRONT
        + '# Mission\nship it\n\n## Cursor\n- [1] go\n\n## Invariants\n```\n# not a heading\n```\n'
    )
    out = head_fit(head)
    at = out.index('Mission: 18')
    assert out[at + 1].startswith('Cursor: 19'), out
    assert out[at + 2] == f'Invariants: {len(head[head.index("## Invariants") :]) - 1}', out
    assert not any('not a heading' in line for line in out), out


def test_text_above_the_first_heading_has_a_line_unless_it_is_the_frontmatter_alone():
    rest = '# Mission\nm\n# Cursor\n- [1] go\n'
    assert not any('(preamble)' in line for line in head_fit(FRONT + rest))
    assert f'(preamble): {len(FRONT) + 5}' in head_fit(FRONT + 'prose\n' + rest)
    assert '(preamble): 5' in head_fit('prose\n' + rest)
    assert '(preamble): 10' in head_fit('only prose')
    assert '(preamble): 15' in head_fit('---\nnever: shut'), 'a block left open hides nothing'


def test_a_blank_first_line_costs_neither_the_warning_nor_a_line():
    for blank in ('\n', '\f\n', '  \n\n'):
        head = blank + _head(ONE_TRACK, 7_600)[len(FRONT) :] + 'x' * 100
        lines = head_fit(head)
        assert lines[1] == 'Mission: 913', (blank, lines[:3])
        assert 'Mission: 913' in warning(head), blank


def test_the_largest_sections_are_named_and_the_rest_counted():
    # 16: the most that a real HEAD of under 30,000 characters had.
    def head(sections: int) -> str:
        blocks = [f'## S{n}\n{"y" * (100 + n)}' for n in range(sections - 1, 0, -1)]
        blocks.insert(3, '## Cursor\n- [1] go')
        return '\n'.join(blocks)

    lines = head_fit(head(16))
    assert lines[16].startswith('S1: ') and not any(x.startswith('and ') for x in lines), lines
    lines = head_fit(head(21))
    names = [x.split(':')[0] for x in lines[1:17]]
    want = ['S20', 'S19', 'S18', 'Cursor'] + [f'S{n}' for n in range(17, 5, -1)]
    assert names == want, 'the largest and the Cursor, in document order: ' + str(names)
    assert lines[17] == 'and 5 more', lines


def test_the_longest_entry_of_the_cursor_is_named_by_id_with_its_size():
    entry = '- [7] short bullet\n  and a long line of the same entry, indented under it'
    for cursor, named in (
        (f'- [8] the newest entry, one line\n{entry}\n\n- [6] old\n', f'[7]: {len(entry)}'),
        ('- [parser] in review | merge\n- [docs] idle\n', '[parser]: 28'),
        ('- Step 12: the older label\n- Step 11: x\n', '[12]: 26'),
    ):
        lines = head_fit(f'# Mission\nm\n# Cursor\n{cursor}\n# Plan\n- [99] {"x" * 200}\n')
        line = next(x for x in lines if x.startswith('Cursor: '))
        assert line.endswith(f' (longest {named})'), line


def test_a_cursor_with_no_entry_id_names_no_entry():
    for cursor in ('phase 2, wiring the gate\n', '- Done: a\n- Next: b\n', ''):
        lines = head_fit(f'# Cursor\n{cursor}# Plan\n- [9] not of the Cursor\n')
        line = next(x for x in lines if x.startswith('Cursor: '))
        assert 'longest' not in line, line


def test_a_cursor_that_set_cursor_would_refuse_is_still_measured():
    # Fences: a bullet inside a closed one is no entry, and an odd or open one stops nothing.
    long = 'x' * 200
    for cursor in (
        f'- [2] real entry\n```\n- [99] {long}\n```\n- [1] old\n',
        '- [2] real entry\n~~~\nlog\n~~~\n',
        '- [2] real entry\n  ```\n',
    ):
        head = f'# Mission\n{"m" * 7_300}\n# Cursor\n{cursor}'
        text = warning(head)
        assert '(longest [2]: ' in text and '[99]' not in text, text


def test_a_long_heading_is_cut_in_the_size_lines():
    lines = head_fit(f'# Mission {"y" * 300}\nm\n# Cursor\n- [1] go\n')
    line = next(x for x in lines if x.startswith('Mission y'))
    assert line == 'Mission yyyyyyy...: 312', line


def test_the_warning_prints_the_same_section_lines_as_head_fit():
    for size in (7_600, 9_000):
        head = _head(ONE_TRACK, size)
        sections = head_fit(head)[1 : len(SECTIONS) + 2]  # and the Cursor
        assert [x.split(':')[0] for x in sections][:3] == ['Mission', 'Cursor', 'Resume steps']
        text = warning(head).splitlines()
        assert text[2 : len(sections) + 2] == sections, text
        assert sections[1].endswith('(longest [31]: 908)'), sections


def test_near_the_budget_the_warning_names_entries_and_repeats_none_of_their_text():
    text = warning(_head(MANY_STEPS, 7_600))
    assert 'closed' not in text and 'detail of the work' not in text, text
    assert '[1], [2], [3], [4], [5]' in text, 'oldest first, by id: ' + text
    assert '[9]' not in text.split('Fold candidates')[1], 'the newest is never offered'


def test_with_nothing_to_rank_the_warning_still_says_where_to_move_text():
    where = 'entries to rank; move finished text below `<!-- anchor:tail -->`.'
    for cursor, opening in (
        (TRACKS, 'No `- [N]` '),
        (NO_IDS, 'No `- [N]` '),
        ('phase 2\n', 'No `- [N]` '),
        ('- [4] the only one\n', 'No older `- [N]` '),
    ):
        text = warning(_head(cursor, 7_600))
        assert opening + where in text.splitlines(), text


def test_over_the_budget_the_warning_repeats_the_text_of_the_fold_candidates():
    text = warning(_head(MANY_STEPS, 9_000))
    assert text.index('- [1] phase 1 closed') < text.index('- [5] phase 5 closed'), text
    assert 'phase 9 closed' not in text, text


def test_a_head_that_fills_the_budget_exactly_is_not_over_it():
    assert 'phase 1 closed' not in warning(_head(MANY_STEPS, BUDGET))
    assert 'phase 1 closed' in warning(_head(MANY_STEPS, BUDGET + 1))


def test_a_long_entry_alone_warns_of_nothing():
    # No threshold per entry: nothing measured one.
    entry = f'- [1] {"x" * 5_000}\n'
    assert warning(f'# Mission\nm\n# Cursor\n{entry}') == ''


def test_near_the_budget_the_warning_is_shorter_than_it_was():
    # The length of the warning that the version before this change printed for the same
    # anchor, measured by running it. A Cursor of several tracks is not here: that warning
    # repeated no text, so the section lines make it longer (319 characters, now 353).
    for name, before, cursor, sections in (
        ('one track', 401, ONE_TRACK, SECTIONS),
        ('many steps', 817, MANY_STEPS, SECTIONS),
        ('long headings, no ids', 346, NO_IDS, LONG),
    ):
        now = len(warning(_head(cursor, 7_600, sections)))
        assert now < before, f'{name}: {now} characters, {before} before'


if __name__ == '__main__':
    for name, test in list(globals().items()):
        if name.startswith('test_'):
            test()
    print('ok: the size output names the sections and the longest entry, and stays short')
