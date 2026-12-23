"""Tests for triage_audit.py.

Contract under test:
- coverage FAILS when a report named under `## Inputs` has a finding the doc
  never mentions -- the over-coverage direction, which is how a report gets
  closed without being dispositioned;
- coverage PASSES when every finding id appears, in any surrounding prose;
- a stem named in Inputs but absent from the doc's body still fails, because
  naming a report there is what closes it - including a stem abbreviated with
  an ellipsis, which the index credits when it names one report;
- a doc with no `# Triage` H1 is not a triage doc;
- `--emit` prints one line per finding, so the claim is read rather than typed;
- open-rows reports the newest status per row and names the doc that set it;
- a row later restated as shipped/declined leaves the open set;
- from T67 on, in the craft-collection namespace only, a row is keyed by its id
  alone: a reworded restatement or a same-doc repeat is one row (T94c);
- open-rows says on stderr how many non-T table rows it did not read (T309a);
- in id-keyed mode a `superseded` restatement naming no successor id leaves an
  open row open (T309b).

The red proof is `test_an_undispositioned_finding_reddens_coverage`: it seeds the
observed defect -- a report named under Inputs whose findings the doc never
mentions -- and watches the check exit 1.

Stdlib-runnable: `python test_triage_audit.py`.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import triage_audit as ta

SCRIPT = Path(__file__).resolve().parent / 'triage_audit.py'

REPORT = """# demo feedback

## Friction

- **[LOW]** something rubbed.

## Proposed promotions / changes

1. **[MED]** first proposal.
2. **[LOW]** second proposal.
"""


def _corpus(root: Path, doc_body: str) -> tuple[Path, Path]:
    (root / 'r-one.md').write_text(REPORT, encoding='utf-8')
    doc = root / '2026-01-01-triage-demo.md'
    doc.write_text(doc_body, encoding='utf-8')
    return doc, root


def run_cli(*args: str):
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        encoding='utf-8',
        timeout=60,
    )


COVERED = """# Triage - demo

## Inputs

- `r-one`

## Clusters

`r-one#1` -> T1a, `r-one#2` -> declined, `r-one §Friction` -> T1b.
"""

UNCOVERED = """# Triage - demo

## Inputs

- `r-one`

## Clusters

Nothing here disposes of anything.
"""


def test_covered_doc_passes():
    with tempfile.TemporaryDirectory() as d:
        doc, root = _corpus(Path(d), COVERED)
        proc = run_cli('coverage', str(doc), str(root))
        assert proc.returncode == 0, proc.stdout + proc.stderr


def test_an_undispositioned_finding_reddens_coverage():
    # THE RED PROOF. A report named under `## Inputs` is credited as covered by
    # the index builder; if the doc never dispositions its findings they leave
    # the loop by omission. Two consecutive passes shipped this defect.
    with tempfile.TemporaryDirectory() as d:
        doc, root = _corpus(Path(d), UNCOVERED)
        proc = run_cli('coverage', str(doc), str(root))
        assert proc.returncode == 1
        assert 'r-one#1' in proc.stdout
        assert 'r-one#2' in proc.stdout
        assert 'Friction' in proc.stdout


def test_a_partially_dispositioned_report_still_fails():
    with tempfile.TemporaryDirectory() as d:
        body = COVERED.replace('`r-one#2` -> declined, ', '')
        doc, root = _corpus(Path(d), body)
        proc = run_cli('coverage', str(doc), str(root))
        assert proc.returncode == 1
        assert 'r-one#2' in proc.stdout
        assert 'r-one#1' not in proc.stdout, 'a dispositioned finding must not be reported'


def test_a_report_closed_by_an_abbreviated_stem_is_still_audited():
    # The index credits `...one` (date elided, one report matches) as covered, so
    # the audit must see the same claim: a report closed by abbreviation whose
    # findings the doc never dispositions has to redden, not slip past.
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / '2026-01-01-r-one.md').write_text(REPORT, encoding='utf-8')
        doc = root / '2026-01-02-triage-demo.md'
        doc.write_text(
            f'# Triage - demo\n\n## Inputs\n\n- `{chr(0x2026)}r-one`\n\n## Clusters\n\nnothing.\n',
            encoding='utf-8',
        )
        proc = run_cli('coverage', str(doc), str(root))
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert '2026-01-01-r-one#1' in proc.stdout


def test_a_doc_without_a_triage_h1_is_refused():
    with tempfile.TemporaryDirectory() as d:
        doc, root = _corpus(Path(d), COVERED.replace('# Triage - demo', '# demo feedback'))
        proc = run_cli('coverage', str(doc), str(root))
        assert proc.returncode == 1
        assert 'Triage' in proc.stderr


def test_emit_lists_every_finding_once():
    with tempfile.TemporaryDirectory() as d:
        doc, root = _corpus(Path(d), UNCOVERED)
        proc = run_cli('coverage', '--emit', str(doc), str(root))
        assert proc.returncode == 0
        lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        assert len(lines) == 3
        assert all(ln.startswith('- `r-one') for ln in lines)


OLD_DOC = """# Triage - old

| # | proposed promotion | fix shape | home | status |
|---|---|---|---|---|
| T1a | a thing | prose | somewhere | proposed |
| T1b | another | mechanize | elsewhere | watch |
| T2a | done one | prose | here | proposed |
"""

NEW_DOC = """# Triage - new

| # | proposed promotion | fix shape | home | status |
|---|---|---|---|---|
| T2a | done one | prose | here | shipped(0.3.0) |
| T3a | fresh | prose | here | proposed |
"""


def test_open_rows_takes_the_newest_status_and_names_its_doc():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / '2026-01-01-triage-old.md').write_text(OLD_DOC, encoding='utf-8')
        (root / '2026-02-01-triage-new.md').write_text(NEW_DOC, encoding='utf-8')
        rows = {r[0]: (r[1], r[2]) for r in ta.open_rows(root)}
        assert rows['T1a'] == ('proposed', '2026-01-01-triage-old')
        assert rows['T1b'] == ('watch', '2026-01-01-triage-old')
        assert rows['T3a'] == ('proposed', '2026-02-01-triage-new')
        assert 'T2a' not in rows, 'a row restated as shipped leaves the open set'


def test_open_rows_cli_reports_the_count():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / '2026-01-01-triage-old.md').write_text(OLD_DOC, encoding='utf-8')
        proc = run_cli('open-rows', str(root))
        assert proc.returncode == 0
        assert '3 open row(s)' in proc.stdout
        assert 'T1a' in proc.stdout


COLLISION_DOC_A = """# Triage - collision-a

| # | proposed promotion | fix shape | home | status |
|---|---|---|---|---|
| T1a | verify a subagent's completion claim | prose | here | proposed |
"""

COLLISION_DOC_B = """# Triage - collision-b

| # | proposed promotion | fix shape | home | status |
|---|---|---|---|---|
| T1a | a fabricated telemetry failure mode | prose | here | proposed |
"""


def test_a_bare_id_reused_by_an_unrelated_doc_does_not_mask_the_earlier_row():
    # THE RED PROOF for T94b. Before ids became globally unique (T67), each
    # triage pass re-minted its own local `T1a`, `T2a`, ... for unrelated rows.
    # Keying `open_rows` by the bare id alone let a later doc's unrelated `T1a`
    # silently replace an earlier doc's still-open `T1a` -- exactly the failure
    # measured against the real corpus (2026-06-09 and 2026-06-13's T1a rows,
    # both `proposed`, hidden behind 2026-07-23's T1a). Both rows are genuinely
    # open and distinct (different description text under the same id), so both
    # must surface, each naming the doc that set it.
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / '2026-06-09-triage-craft-collection.md').write_text(
            COLLISION_DOC_A, encoding='utf-8'
        )
        (root / '2026-06-13-triage-craft-collection.md').write_text(
            COLLISION_DOC_B, encoding='utf-8'
        )
        rows = ta.open_rows(root)
        t1a_rows = [r for r in rows if r[0] == 'T1a']
        sources = {r[2] for r in t1a_rows}
        assert sources == {
            '2026-06-09-triage-craft-collection',
            '2026-06-13-triage-craft-collection',
        }, 'a bare id reused by an unrelated doc must not mask the earlier row'
        assert len(t1a_rows) == 2, 'both unrelated T1a rows must surface, not just the newest'


def _doc(rows: str) -> str:
    return (
        '# Triage - demo\n\n'
        '| # | proposed promotion | fix shape | home | status |\n'
        '|---|---|---|---|---|\n' + rows
    )


# A post-T67 row proposed under a long wording, then restated by a later doc under
# shorter text with a closed status -- the shape the real corpus has 22 times.
LONG_WORDING = '| T70a | `plugin_version.py` globs the parent and reports every copy | mechanize | x | proposed |\n'
SHORT_WORDING = '| T70a | `plugin_version.py` names every copy | mechanize | x | shipped(0.1.0) |\n'


def _namespace_corpus(root: Path, name: str, first: str, second: str) -> Path:
    corpus = root / name
    corpus.mkdir()
    (corpus / '2026-09-13-triage-a.md').write_text(_doc(first), encoding='utf-8')
    (corpus / '2026-09-19-triage-b.md').write_text(_doc(second), encoding='utf-8')
    return corpus


def test_a_post_t67_row_reworded_by_a_later_doc_leaves_the_open_set():
    # THE RED PROOF for T94c. From T67 on, craft-collection row ids are globally
    # unique, so the same id is the same row however a later doc words it. Keyed
    # by (id, description), the long proposed wording and the short shipped one
    # read as two rows and the long one stayed open for good -- the reader
    # listed 426 lineages for a corpus with far fewer open rows.
    with tempfile.TemporaryDirectory() as d:
        corpus = _namespace_corpus(Path(d), 'craft-collection', LONG_WORDING, SHORT_WORDING)
        assert [r for r in ta.open_rows(corpus) if r[0] == 'T70a'] == []


def test_a_post_t67_row_stated_twice_in_one_doc_counts_once():
    # Same defect, same-doc form: two wordings of one id in one doc were two
    # lineages. One id is one row; the later statement sets the status.
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        corpus = root / 'craft-collection'
        corpus.mkdir()
        (corpus / '2026-09-13-triage-a.md').write_text(
            _doc(LONG_WORDING + LONG_WORDING.replace('globs the parent', 'scans the parent')),
            encoding='utf-8',
        )
        assert len([r for r in ta.open_rows(corpus) if r[0] == 'T70a']) == 1


def test_the_t67_cut_leaves_earlier_ids_keyed_by_description():
    # Below T67 ids were re-minted per doc, so a reworded id is not provably the
    # same row; the (id, description) keying of T94b stays in force there.
    with tempfile.TemporaryDirectory() as d:
        corpus = _namespace_corpus(
            Path(d),
            'craft-collection',
            LONG_WORDING.replace('T70a', 'T66a'),
            SHORT_WORDING.replace('T70a', 'T66a'),
        )
        assert [r[0] for r in ta.open_rows(corpus)] == ['T66a']


def test_the_t67_cut_is_scoped_to_the_craft_collection_namespace():
    # Another tool's feedback dir has its own id numbering, re-minted per doc;
    # a number past 66 there is not evidence of uniqueness. The same corpus
    # under a different directory name keeps the (id, description) keying.
    with tempfile.TemporaryDirectory() as d:
        corpus = _namespace_corpus(Path(d), 'other-tool', LONG_WORDING, SHORT_WORDING)
        assert [r[0] for r in ta.open_rows(corpus)] == ['T70a']


def test_open_rows_on_a_corpus_with_no_triage_docs():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / 'r-one.md').write_text(REPORT, encoding='utf-8')
        proc = run_cli('open-rows', str(root))
        assert proc.returncode == 0
        assert 'no open rows' in proc.stdout


def test_usage_error_without_a_mode():
    proc = run_cli()
    assert proc.returncode == 2
    assert 'usage' in proc.stderr


QUALIFIED_DOC = """# Triage - qualified

| # | proposed promotion | fix shape | home | status |
|---|---|---|---|---|
| T9a | plain | prose | here | watch |
| T9b | qualified with an em dash | prose | here | watch — pending a second measurement |
| T9c | qualified with a hyphen | prose | here | proposed - blocked on the keel row |
| T9d | shipped, qualified | prose | here | shipped(0.23.0) — landed in #127 |
"""


def test_a_qualified_status_is_still_an_open_row():
    # The skill's own `watch` rule asks a single-wave row to NAME the replication
    # it waits for, so the status cell routinely reads "watch - pending X". A
    # status pattern that only accepted bare words dropped exactly those rows --
    # the ones most likely to be forgotten -- and reported them as nothing.
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / '2026-01-01-triage-q.md').write_text(QUALIFIED_DOC, encoding='utf-8')
        rows = {r[0]: r[1] for r in ta.open_rows(root)}
        assert 'T9a' in rows
        assert 'T9b' in rows, 'an em-dash-qualified watch must not vanish'
        assert 'T9c' in rows, 'a hyphen-qualified proposed must not vanish'
        assert rows['T9b'].startswith('watch')
        assert 'T9d' not in rows, 'a qualified shipped status is still closed'


# T309a: a keel-shaped doc keys its rows `SW26`, `E3`, ... and `_ROW` reads T ids
# only, so open-rows printed a T-only count as if it were the whole open set.
KEEL_SHAPED_DOC = """# Triage - keel-shaped

| # | proposed promotion | fix shape | home | status |
|---|---|---|---|---|
| SW26 | a row under another prefix | prose | here | proposed |
| E3 | another one | prose | here | watch |
| T5a | the one open T row | prose | here | proposed |
"""


def test_non_t_table_rows_are_counted_on_stderr_not_silently_dropped():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / '2026-01-01-triage-keel-shaped.md').write_text(KEEL_SHAPED_DOC, encoding='utf-8')
        proc = run_cli('open-rows', str(root))
        assert proc.returncode == 0
        assert (
            '2026-01-01-triage-keel-shaped: 2 table row(s) with non-T ids not read '
            '(open-rows reads T ids only)'
        ) in proc.stderr
        assert '1 open row(s)' in proc.stdout
        assert 'T5a' in proc.stdout
        assert 'SW26' not in proc.stdout


def test_a_doc_with_only_t_rows_prints_no_unread_note():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / '2026-01-01-triage-old.md').write_text(OLD_DOC, encoding='utf-8')
        proc = run_cli('open-rows', str(root))
        assert 'not read' not in proc.stderr


def test_the_unread_note_is_printed_when_no_t_row_is_open():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        only_other = KEEL_SHAPED_DOC.replace(
            '| T5a | the one open T row | prose | here | proposed |\n', ''
        )
        (root / '2026-01-01-triage-keel-shaped.md').write_text(only_other, encoding='utf-8')
        proc = run_cli('open-rows', str(root))
        assert 'no open rows' in proc.stdout
        assert '2 table row(s) with non-T ids not read' in proc.stderr


# T309b: in id-keyed mode a later row restating an id as `superseded` with no
# successor (superseded only for an old wording) must not close the open row.
def _ck_corpus(root: Path, later_status: str) -> Path:
    return _namespace_corpus(
        root,
        'craft-collection',
        '| T80a | the original wording | mechanize | x | proposed |\n',
        f'| T80a | a reworded restatement | mechanize | x | {later_status} |\n',
    )


def test_a_successorless_superseded_restatement_does_not_close_an_open_row():
    with tempfile.TemporaryDirectory() as d:
        corpus = _ck_corpus(Path(d), 'superseded (old wording)')
        assert [r for r in ta.open_rows(corpus) if r[0] == 'T80a'] == [
            ('T80a', 'proposed', '2026-09-13-triage-a')
        ]


def test_a_superseded_status_naming_a_successor_still_closes_the_row():
    with tempfile.TemporaryDirectory() as d:
        corpus = _ck_corpus(Path(d), 'superseded by T263a')
        assert [r for r in ta.open_rows(corpus) if r[0] == 'T80a'] == []


def test_description_keyed_mode_keeps_a_successorless_superseded_closing_its_row():
    # Below the cut or outside the namespace the same text is a distinct row, so
    # the superseded row simply is not open; the rule is id-keyed mode only.
    with tempfile.TemporaryDirectory() as d:
        corpus = _namespace_corpus(
            Path(d),
            'other-tool',
            '| T80a | same wording | mechanize | x | proposed |\n',
            '| T80a | same wording | mechanize | x | superseded (old wording) |\n',
        )
        assert [r for r in ta.open_rows(corpus) if r[0] == 'T80a'] == []


def _coverage(doc: Path, root: Path, registry: Path) -> subprocess.CompletedProcess:
    import os

    env = dict(os.environ, FEEDBACK_TARGETS_FILE=str(registry))
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(SCRIPT), 'coverage', str(doc), str(root)],
        capture_output=True,
        encoding='utf-8',
        env=env,
        timeout=60,
    )


def _registry(root: Path) -> tuple[Path, Path]:
    """A feedback-targets file registering `keel` with its own feedback dir."""
    keel_dir = root / 'keel-feedback'
    keel_dir.mkdir()
    registry = root / 'targets.toml'
    registry.write_text(
        f'[targets.keel]\nrepo = "{root.as_posix()}"\nfeedback_dir = "{keel_dir.as_posix()}"\n',
        encoding='utf-8',
    )
    return registry, keel_dir


def _routed(section: str) -> str:
    return COVERED + '\n## Routed out\n\n' + section


def test_an_undelivered_route_out_reddens_coverage():
    """The red proof of the route-out check: a ROUTE OUT row whose report was never
    written to the target's feedback dir fails coverage, though every finding is named."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        registry, _ = _registry(root)
        for row in (
            f'- **T2 -> keel.** Delivered: `{(root / "keel-feedback" / "missing.md").as_posix()}`\n',
            '- **T2 -> keel.** The gate belongs to keel; recorded for its dir.\n',
            '- **T2 -> keel.** Delivered: `2026-01-02-from-demo.md`\n',
        ):
            doc, _ = _corpus(root, _routed(row))
            proc = _coverage(doc, root, registry)
            assert proc.returncode == 1, (row, proc.stdout, proc.stderr)
            assert 'undelivered route-out' in proc.stdout, proc.stdout
            assert 'T2 -> keel' in proc.stdout, proc.stdout


def test_a_delivered_route_out_passes():
    """Absolute, or relative to the registered feedback_dir of the target the row names."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        registry, keel_dir = _registry(root)
        delivered = keel_dir / '2026-01-02-from-demo.md'
        delivered.write_text('# keel feedback - routed from demo\n', encoding='utf-8')
        for row in (
            f'- **T2 -> keel.** Delivered: `{delivered.as_posix()}`\n',
            '- **T2 -> keel.** Delivered: `2026-01-02-from-demo.md`\n  (a short report).\n',
            '- Nothing routed this pass.\n',
        ):
            doc, _ = _corpus(root, _routed(row))
            proc = _coverage(doc, root, registry)
            assert proc.returncode == 0, (row, proc.stdout, proc.stderr)


def test_a_route_out_cluster_or_status_row_needs_its_delivered_path():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        registry, keel_dir = _registry(root)
        (keel_dir / 'routed.md').write_text('# keel feedback - routed\n', encoding='utf-8')
        cluster = COVERED + '\n### T4 - the cause (ROUTE OUT -> keel; 1 report)\n\nEvidence.\n'
        row = COVERED + '\n| T3a | the change | gate | keel | routed out to keel |\n'
        for body, want in (
            (cluster, 1),
            (cluster + 'Delivered: `routed.md`\n', 0),
            (row, 1),
            (row.replace('to keel |', 'to keel, `routed.md` |'), 0),
        ):
            doc, _ = _corpus(root, body)
            proc = _coverage(doc, root, registry)
            assert proc.returncode == want, (body, proc.stdout, proc.stderr)


def test_a_heading_that_mentions_a_route_out_in_prose_is_not_a_routed_row():
    """T411b: a cluster is a routed row when ROUTE OUT is an item of its heading's
    parenthesis (alone, first, or after `+`, `;`, `,` or `&`); a cause or a section
    title that says "routed out" in prose is not."""
    prose = '#### SW61 - the router half was routed out to craft earlier (ATTACK; 1)\n'
    for heading in (
        prose,
        '#### T412 - A run triages a destination before the route-outs others will deliver'
        ' to it (ATTACK; watch; 1 report)\n',
        '### T13 - Routed out & declined\n',
        '#### Routed out & declined\n',
        '### T6 - x (ATTACK; the half that was routed out stays; 1)\n',
    ):
        assert ta.routed_rows(heading + '\nEvidence.\n') == [], heading
    for disposition in (
        '### T5 - x (ROUTE OUT; 2)\n',
        '### T4 - y (route out -> keel; 1)\n',
        '### T54 - x (ATTACK + ROUTE OUT; 3 reports)\n',
        '### N9 - x (keel-as-a-repo) *(ATTACK keel + ROUTE OUT the scaffold half; NET-NEW)*\n',
        '### D7 - x (ATTACK + a route-out; 1 report, 68 findings)\n',
        '### T7 - x (**ROUTE OUT** -> keel; 1)\n',
        '### T8 - x (ATTACK + **ROUTE OUT**; 1)\n',
        '#### T9 - x (HIGH; ROUTE OUT -> convoy; 2)\n',
        '#### T10 - x (ROUTED OUT -> keel; 1)\n',
    ):
        assert len(ta.routed_rows(disposition)) == 1, disposition
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        registry, _ = _registry(root)
        doc, _ = _corpus(root, COVERED + '\n' + prose + '\n## Routed out\n\n- None.\n')
        proc = _coverage(doc, root, registry)
        assert proc.returncode == 0, (proc.stdout, proc.stderr)
        combined = COVERED + '\n### T54 - x (ATTACK + ROUTE OUT; 3 reports)\n\nEvidence.\n'
        doc, _ = _corpus(root, combined)
        proc = _coverage(doc, root, registry)
        assert proc.returncode == 1, (proc.stdout, proc.stderr)


_HOSTILE_TIMING = """
import sys, time
sys.path.insert(0, sys.argv[1])
import triage_audit as ta
for heading in (
    '### T1 (' + '*' * 5000 + 'x',
    '### T1 (' + 'a ' * 5000 + 'x',
    '### ' + '(' * 3000 + 'x',
    '### T1 (' + 'ATTACK + HIGH; ' * 2000 + 'x)',
    '### T1 (' + ('+' + '*' * 20) * 200 + 'x',
):
    start = time.thread_time()
    ta.routed_rows(heading + '\\n')
    print(f'{heading[:12]!r} {time.thread_time() - start:.4f}', flush=True)
"""


def test_a_hostile_heading_is_read_in_linear_time():
    """CodeQL py/redos: a heading of many `*`, articles, parentheses or separators
    must not backtrack. Each is read in a child process so a hang is a red, not a
    stalled suite."""
    try:
        proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, '-c', _HOSTILE_TIMING, str(SCRIPT.parent)],
            capture_output=True,
            encoding='utf-8',
            timeout=60,  # a hang guard only; the verdict is each heading's CPU time
        )
    except subprocess.TimeoutExpired as exc:
        raise AssertionError(f'hostile headings did not finish in 60 s: {exc.stdout!r}') from exc
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.splitlines()
    assert len(lines) == 5, proc.stdout
    for line in lines:
        assert float(line.rsplit(' ', 1)[1]) < 0.5, line


if __name__ == '__main__':
    test_covered_doc_passes()
    test_an_undispositioned_finding_reddens_coverage()
    test_a_partially_dispositioned_report_still_fails()
    test_a_report_closed_by_an_abbreviated_stem_is_still_audited()
    test_a_doc_without_a_triage_h1_is_refused()
    test_emit_lists_every_finding_once()
    test_open_rows_takes_the_newest_status_and_names_its_doc()
    test_a_bare_id_reused_by_an_unrelated_doc_does_not_mask_the_earlier_row()
    test_open_rows_cli_reports_the_count()
    test_a_post_t67_row_reworded_by_a_later_doc_leaves_the_open_set()
    test_a_post_t67_row_stated_twice_in_one_doc_counts_once()
    test_the_t67_cut_leaves_earlier_ids_keyed_by_description()
    test_the_t67_cut_is_scoped_to_the_craft_collection_namespace()
    test_open_rows_on_a_corpus_with_no_triage_docs()
    test_usage_error_without_a_mode()
    test_a_qualified_status_is_still_an_open_row()
    test_non_t_table_rows_are_counted_on_stderr_not_silently_dropped()
    test_a_doc_with_only_t_rows_prints_no_unread_note()
    test_the_unread_note_is_printed_when_no_t_row_is_open()
    test_a_successorless_superseded_restatement_does_not_close_an_open_row()
    test_a_superseded_status_naming_a_successor_still_closes_the_row()
    test_description_keyed_mode_keeps_a_successorless_superseded_closing_its_row()
    test_an_undelivered_route_out_reddens_coverage()
    test_a_delivered_route_out_passes()
    test_a_route_out_cluster_or_status_row_needs_its_delivered_path()
    test_a_heading_that_mentions_a_route_out_in_prose_is_not_a_routed_row()
    test_a_hostile_heading_is_read_in_linear_time()
    print('ok: all triage_audit tests passed')
