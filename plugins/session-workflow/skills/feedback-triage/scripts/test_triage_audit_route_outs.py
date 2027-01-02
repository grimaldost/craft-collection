"""Route-out cases for `triage_audit.py coverage`, run through its command line.

Contract under test: a doc passes when each finding it routes to another tool names a
report that exists in that tool's feedback dir, and fails when one does not, whatever
way the doc writes it -- above all in the shape the skill's own template shows:

- the template's plain `T2 -> keel, ...` line, and a list with any Markdown marker;
- a `###` subheading inside `## Routed out` does not end the section;
- indented sub-bullets are part of the bullet above them;
- a `(ROUTE OUT; n)` cluster heading is delivered by its own entry under `## Routed out`:
  one that opens with its id or with the id of one of its rows, or that cites it as
  `(cluster T4)`; the bare id somewhere in the text delivers nothing;
- a table row whose status says `routed out` is delivered by the entry of its id, or by
  the entry of its cluster; where the rows of one cluster went to several tools, the
  cluster's entry delivers the rows of the tool it goes to and no other.

Prose around the entries, and a section that routes nothing, are not route-outs. With no
list marker, only a line in the template's form (an id first, and an arrow) is an entry.

Stdlib-runnable: `python test_triage_audit_route_outs.py`.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'triage_audit.py'
ARROW = '\u2192'  # the template's own arrow
DASH = '\u2014'

REPORT = """# demo feedback

## Proposed promotions / changes

1. **[MED]** first proposal.
2. **[LOW]** second proposal.
"""
HEAD = """# Triage - demo

## Inputs

- `r-one`

## Clusters

`r-one#1` and `r-one#2` are dispositioned here.
"""
DONE = '2026-01-02-from-demo.md'  # exists in keel's feedback dir
ALSO_DONE = '2026-01-03-from-demo.md'  # so does this one
IN_CONVOY = '2026-01-04-to-convoy.md'  # exists in convoy's feedback dir alone
NEVER = '2026-01-09-never-written.md'


def coverage(doc_text: str) -> tuple[int, str]:
    """(exit code, output) of `coverage` for a doc, with `keel` and `convoy` registered."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        registry = []
        for tool in ('keel', 'convoy'):
            folder = root / f'{tool}-feedback'
            folder.mkdir()
            registry.append(f'[targets.{tool}]\nfeedback_dir = "{folder.as_posix()}"\n')
        for name in (DONE, ALSO_DONE):
            (root / 'keel-feedback' / name).write_text('# keel feedback\n', encoding='utf-8')
        (root / 'convoy-feedback' / IN_CONVOY).write_text('# convoy feedback\n', encoding='utf-8')
        (root / 'targets.toml').write_text('\n'.join(registry), encoding='utf-8')
        corpus = root / 'demo'
        corpus.mkdir()
        (corpus / 'r-one.md').write_text(REPORT, encoding='utf-8')
        doc = corpus / '2026-01-05-triage-demo.md'
        doc.write_text(doc_text, encoding='utf-8')
        proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, str(SCRIPT), 'coverage', str(doc), str(corpus)],
            capture_output=True,
            encoding='utf-8',
            env=dict(os.environ, FEEDBACK_TARGETS_FILE=str(root / 'targets.toml')),
            timeout=60,
        )
        return proc.returncode, proc.stdout + proc.stderr


def routed(section: str, clusters: str = '') -> tuple[int, str]:
    return coverage(f'{HEAD}\n{clusters}\n## Routed out\n\n{section}\n## Declined\n\nNone.\n')


def passes(*sections: str, clusters: str = '') -> None:
    """Every section, each in its own doc, is accepted."""
    wrong = []
    for section in sections:
        code, out = routed(section, clusters)
        if code != 0:
            wrong.append(f'refused, though every route-out was delivered:\n{section}\n{out}')
    assert not wrong, '\n'.join(wrong)


def fails_on(row_id: str, *sections: str, clusters: str = '') -> None:
    """Every section, each in its own doc, is refused, and the output names `row_id`."""
    wrong = []
    for section in sections:
        code, out = routed(section, clusters)
        if code != 1 or row_id not in out:
            wrong.append(f'{row_id} was not delivered, and is not refused:\n{section}\n{out}')
    assert not wrong, '\n'.join(wrong)


# ------------------------------------------------------- the template's own plain line


def test_a_template_line_with_no_report_fails():
    fails_on(
        'T2',
        f'T2 {ARROW} keel, the missing gate\n',
        'T2 -> keel, the missing gate\n',
        'T2 cause -> keel, the missing gate\n',
        f'T2 {ARROW} keel, the missing gate, `{NEVER}`\n',
    )


def test_a_template_line_with_its_report_passes():
    passes(
        f'T2 {ARROW} keel, the missing gate, `{DONE}`\n',
        f'T2 cause -> keel, the missing gate, {DONE}\n',
        f'T2 {ARROW} keel, the missing gate, which the spec left\nout, delivered as `{DONE}`\n',
    )


def test_each_template_line_is_judged_alone():
    fails_on(
        'T3',
        f'T2 {ARROW} keel, the missing gate, `{DONE}`\nT3 {ARROW} convoy, the late stop\n',
        f'T3 {ARROW} convoy, the late stop\n\nT2 {ARROW} keel, the missing gate, `{DONE}`\n',
    )


MARKERS = ('*', '+', '1.', '2)')


def test_a_list_with_another_marker_is_checked():
    fails_on('T2', *(f'{m} T2 -> keel: the missing gate; recorded only.\n' for m in MARKERS))


def test_a_list_with_another_marker_passes_once_delivered():
    passes(*(f'{m} T2 -> keel: the missing gate. Delivered: `{DONE}`\n' for m in MARKERS))


def test_a_section_that_routes_nothing_passes():
    passes(
        '',
        'None.\n',
        'Nothing.\n',
        'None this pass. Every finding lands in this tool.\n',
        '- None.\n',
        '* None.\n',
        '- Nothing routed this pass.\n',
    )


def test_prose_around_delivered_entries_is_no_route_out():
    passes(
        'Two findings belong to another tool, and their reports were written before\n'
        'this pass:\n\n'
        f'- T2 -> keel: the missing gate. Delivered: `{DONE}`\n\n'
        'Every other finding stays with this tool.\n'
    )


def test_a_plain_line_outside_the_template_form_is_prose():
    passes(
        'T2 belongs to keel; its gate is the one that failed.\n',
        'The missing gate -> keel, as in the last pass.\n',
    )


# ------------------------------------------------------- subheadings inside the section


def test_an_undelivered_entry_below_a_subheading_fails():
    fails_on(
        'T2',
        '### keel\n\n- T2: the gate belongs to keel; recorded only.\n',
        '### keel\n\n| T2 | the gate | recorded only |\n',
        f'### convoy\n\n- T3: the late stop. `{DONE}`\n\n### keel\n\n- T2: recorded only.\n',
    )


def test_a_delivered_entry_below_a_subheading_passes():
    passes(f'### keel\n\n- T2: the missing gate. Delivered: `{DONE}`\n')


def test_a_cluster_heading_inside_the_section_keeps_its_bullets():
    passes(f'{cluster("T4")}- Evidence: `r-one#2`\n- Delivered: `{DONE}`\n')


def test_the_section_ends_at_the_next_section():
    code, out = coverage(
        f'{HEAD}\n## Routed out\n\n### keel\n\n- T2: the gate. Delivered: `{DONE}`\n\n'
        '## Declined\n\n- T5: out of charter.\n\n### Later\n\n- T6: no second report yet.\n'
    )
    assert code == 0, out


# ------------------------------------------------------- sub-bullets


def test_sub_bullets_are_part_of_their_bullet():
    passes(
        '- **T2 -> keel.** The gate belongs to keel.\n'
        '  - Evidence: `r-one#2`\n'
        f'  - Delivered: `{DONE}`\n',
        f'- **T2 -> keel.** The gate.\n    * Delivered: `{DONE}`\n    * Evidence: `r-one#2`\n',
        f'- **T2 -> keel.** The gate.\n\t- Delivered: `{DONE}`\n\t- Evidence: `r-one#2`\n',
        f'- **T2 -> keel.** The gate.\n\n  - Evidence: `r-one#2`\n\n  - Delivered: `{DONE}`\n',
    )


def test_a_bullet_whose_sub_bullets_name_no_report_fails():
    fails_on(
        'T2',
        '- **T2 -> keel.** The gate belongs to keel.\n'
        '  - Evidence: `r-one#2`\n'
        f'  - Delivered: `{NEVER}`\n',
    )


def test_a_report_in_a_sub_bullet_delivers_only_its_own_bullet():
    fails_on(
        'T3',
        f'- **T2 -> keel.** The gate.\n  - Delivered: `{DONE}`\n'
        '- **T3 -> keel.** The late stop.\n  - Evidence: `r-one#2`\n',
    )


def test_entries_grouped_below_their_target_pass_when_all_are_delivered():
    passes(f'- keel:\n  - T2: the gate. `{DONE}`\n  - T3: the late stop. `{ALSO_DONE}`\n')


def test_an_undelivered_entry_of_a_group_is_not_hidden_by_its_sibling():
    fails_on('T3', f'- keel:\n  - T2: the gate. `{DONE}`\n  - T3: the late stop; recorded only.\n')


# ------------------------------------------------------- the cluster heading


def cluster(row_id: str) -> str:
    return f'### {row_id} - the cause (ROUTE OUT -> keel; 2 reports)\n\nEvidence: `r-one#2`.\n\n'


def test_a_cluster_is_delivered_by_its_entry_under_routed_out():
    passes(
        f'- T4 -> keel: the missing gate. Delivered: `{DONE}`\n',
        f'- **T4 {ARROW} keel.** The missing gate.\n  Delivered: `{DONE}`\n',
        f'T4 {ARROW} keel, the missing gate, `{DONE}`\n',
        f'| cluster | target | report |\n|---|---|---|\n| T4 | keel | `{DONE}` |\n',
        clusters=cluster('T4'),
    )


def test_one_entry_can_deliver_the_clusters_it_opens_with():
    passes(
        f'- T4, T7 -> keel: one gate for both. `{DONE}`\n',
        clusters=cluster('T4') + cluster('T7'),
    )


def test_an_entry_that_cites_the_cluster_or_opens_with_its_row_delivers_it():
    passes(
        f'- **keel**: the missing gate (cluster T4). Delivered: `{DONE}`\n',
        f'- **keel**: the missing gate (two reports; cluster T4). Delivered: `{DONE}`\n',
        f'- T4a -> keel: the missing gate. Delivered: `{DONE}`\n',
        clusters=cluster('T4'),
    )


def test_an_entry_that_cites_the_cluster_or_opens_with_its_row_needs_its_report():
    fails_on(
        'T4',
        f'- **keel**: the missing gate (cluster T4). Delivered: `{NEVER}`\n',
        f'- T4a -> keel: the missing gate. Delivered: `{NEVER}`\n',
        f'- **keel**: the late stop (cluster T40). Delivered: `{DONE}`\n',
        f'- T40a -> keel: the late stop. Delivered: `{DONE}`\n',
        f'- **keel**: the late stop (found beside T4). Delivered: `{DONE}`\n',
        clusters=cluster('T4'),
    )


def test_a_cluster_with_no_delivered_entry_of_its_own_fails():
    fails_on(
        'T4',
        'None.\n',
        f'- T4 -> keel: the missing gate. Delivered: `{NEVER}`\n',
        f'- T5 -> keel: the late stop. Delivered: `{DONE}`\n',
        f'- T40 -> keel: the late stop. Delivered: `{DONE}`\n',
        f'- T5 -> keel: the late stop, found beside T4. Delivered: `{DONE}`\n',
        clusters=cluster('T4'),
    )


# ------------------------------------------------------- the row with a routed status


def routed_row(*row_ids: str, status: str = 'routed out to keel') -> str:
    rows = ''.join(f'| {row_id} | the gate | keel | {status} |\n' for row_id in row_ids)
    return (
        '### T4 - the cause (ATTACK; 2 reports)\n\n'
        f'| # | proposed promotion | home | status |\n|---|---|---|---|\n{rows}\n'
    )


def test_a_routed_row_is_delivered_by_its_entry_under_routed_out():
    for status in ('routed out to keel', '**routed**'):
        passes(
            f'- T4a -> keel: the missing gate. Delivered: `{DONE}`\n',
            f'T4a {ARROW} keel, the missing gate, `{DONE}`\n',
            f'| cluster | target | report |\n|---|---|---|\n| T4a | keel | `{DONE}` |\n',
            clusters=routed_row('T4a', status=status),
        )


def test_a_routed_row_that_names_its_own_report_passes():
    passes('None.\n', clusters=routed_row('T4a', status=f'routed out to keel, `{DONE}`'))


def test_a_routed_row_with_no_delivered_entry_of_its_own_fails():
    fails_on(
        'T4a',
        'None.\n',
        f'- T4a -> keel: the missing gate. Delivered: `{NEVER}`\n',
        f'- T4b -> keel: the late stop. Delivered: `{DONE}`\n',
        f'- T40a -> keel: the late stop. Delivered: `{DONE}`\n',
        f'- T5 -> keel: the late stop, found beside T4a. Delivered: `{DONE}`\n',
        clusters=routed_row('T4a'),
    )


def test_the_entry_of_one_routed_row_does_not_deliver_the_next():
    fails_on(
        'T4b',
        f'- T4a -> keel: the missing gate. Delivered: `{DONE}`\n',
        clusters=routed_row('T4a', 'T4b'),
    )


def test_the_entry_of_a_cluster_delivers_its_routed_rows():
    for rows in (('T4a',), ('T4a', 'T4b')):
        passes(
            f'- T4 -> keel: the missing gate. Delivered: `{DONE}`\n',
            f'T4 {ARROW} keel, the missing gate, `{DONE}`\n',
            f'| cluster | target | report |\n|---|---|---|\n| T4 | keel | `{DONE}` |\n',
            clusters=routed_row(*rows),
        )


def test_a_routed_row_needs_the_entry_of_its_own_cluster_and_its_report():
    fails_on(
        'T4a',
        f'- T4 -> keel: the missing gate. Delivered: `{NEVER}`\n',
        f'- T40 -> keel: the late stop. Delivered: `{DONE}`\n',
        f'- T5 -> keel: the late stop, found beside T4. Delivered: `{DONE}`\n',
        clusters=routed_row('T4a'),
    )


TWO_TOOLS = (
    '### T4 - the cause (ATTACK; 2 reports)\n\n'
    '| # | proposed promotion | home | status |\n|---|---|---|---|\n'
    '| T4a | the gate | keel | routed out to keel |\n'
    '| T4b | the late stop | convoy | routed out to convoy |\n\n'
)


def test_the_entry_of_a_cluster_does_not_deliver_the_row_of_another_tool():
    fails_on(
        'T4b',
        f'- T4 -> keel: the missing gate. Delivered: `{DONE}`\n',
        f'T4 {ARROW} keel, the missing gate, `{DONE}`\n',
        f'- T4 -> keel: the gate that convoy trips over too. Delivered: `{DONE}`\n',
        clusters=TWO_TOOLS,
    )
    fails_on(
        'T4a',
        f'- T4 -> convoy: the late stop. Delivered: `{IN_CONVOY}`\n',
        clusters=TWO_TOOLS,
    )


def test_the_entry_of_a_cluster_does_not_deliver_its_only_row_to_another_tool():
    fails_on(
        'T4a',
        f'- T4 -> keel: the missing gate. Delivered: `{DONE}`\n',
        clusters=routed_row('T4a', status='routed out to convoy').replace('| keel |', '| convoy |'),
    )


def test_the_entry_of_a_cluster_delivers_the_rows_of_its_own_tool():
    _, out = routed(f'- T4 -> keel: the missing gate. Delivered: `{DONE}`\n', TWO_TOOLS)
    assert 'T4a' not in out, out
    _, out = routed(f'- T4 -> convoy: the late stop. Delivered: `{IN_CONVOY}`\n', TWO_TOOLS)
    assert 'T4b' not in out, out


def test_a_cluster_routed_to_two_tools_passes_with_an_entry_for_each():
    passes(
        f'- T4 -> keel: the gate. `{DONE}`\n- T4 -> convoy: the late stop. `{IN_CONVOY}`\n',
        f'- T4 -> keel: the gate. `{DONE}`\n- T4b -> convoy: the late stop. `{IN_CONVOY}`\n',
        clusters=TWO_TOOLS,
    )


# ------------------------------------------------------- a whole doc in the template's form

TEMPLATE_DOC = f"""# Triage {DASH} demo feedback backlog (1 reports, 2026-01-01)

## Already shipped {DASH} NOT re-proposed
None.

## Inputs
r-one

## Headline
One finding is a gate of another tool.

## Clusters
### T1 {DASH} the unclear message (ATTACK; 1)
`r-one#1`

| # | proposed promotion | fix shape | home | status |
|---|--------------------|-----------|------|--------|
| T1a | say which file | restructure | skill | proposed |

### T2 {DASH} the missing gate (ROUTE OUT; 1)
`r-one#2`

## Routed out
T2 {ARROW} keel, the missing gate, REPORT_PATH

## Declined
None.

## Promotion-gate ledger
T1 cleared on reinforcement. Every Inputs finding is dispositioned.
"""


def test_a_doc_in_the_template_form_passes_when_its_route_out_was_delivered():
    code, out = coverage(TEMPLATE_DOC.replace('REPORT_PATH', DONE))
    assert code == 0, out


def test_a_doc_in_the_template_form_fails_when_its_route_out_was_not_delivered():
    code, out = coverage(TEMPLATE_DOC.replace('REPORT_PATH', NEVER))
    assert code == 1, out
    assert 'T2' in out, out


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
    print(f'ok: {len(cases)} route-out cases')
