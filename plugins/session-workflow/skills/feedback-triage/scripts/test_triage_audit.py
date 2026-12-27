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
- open-rows reads a row id of any prefix, and keys it by id alone only where
  the folder and prefix say the id is unique (T410a);
- `open-rows --table` prints the same rows as a Markdown table that restates no
  row when pasted into a triage doc (T376a);
- `coverage --emit --untriaged` lists the findings of the reports no triage
  doc covers (T376e);
- in id-keyed mode a `superseded` restatement naming no successor id leaves an
  open row open (T309b).

The red proof is `test_an_undispositioned_finding_reddens_coverage`: it seeds the
observed defect -- a report named under Inputs whose findings the doc never
mentions -- and watches the check exit 1.

Stdlib-runnable: `python test_triage_audit.py`.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_feedback_index as bfi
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


# T410a: a keel-shaped doc keys its rows `SW26`, `E3`, ...; they are read as rows.
KEEL_SHAPED_DOC = """# Triage - keel-shaped

| # | proposed promotion | fix shape | home | status |
|---|---|---|---|---|
| SW26 | a row under another prefix | prose | here | proposed |
| E3 | another one | prose | here | watch |
| T5a | the one open T row | prose | here | proposed |
"""


def test_rows_of_any_prefix_are_listed_and_no_unread_note_is_printed():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / '2026-01-01-triage-keel-shaped.md').write_text(KEEL_SHAPED_DOC, encoding='utf-8')
        proc = run_cli('open-rows', str(root))
        assert proc.returncode == 0, proc.stderr
        assert [ln.split()[0] for ln in proc.stdout.splitlines()[:-1]] == ['E3', 'SW26', 'T5a']
        assert proc.stdout.splitlines()[-1] == '3 open row(s)'
        assert proc.stderr == ''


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


def _folder(root: Path, name: str, **docs: str) -> Path:
    """A feedback folder called `name` holding one triage doc per keyword, in keyword order."""
    corpus = root / name
    corpus.mkdir()
    for month, (stem, body) in enumerate(docs.items(), start=1):
        (corpus / f'2026-{month:02d}-01-triage-{stem}.md').write_text(
            f'# Triage - {stem}\n\n{body}', encoding='utf-8'
        )
    return corpus


def _rows(*lines: str, header: str = '| id | promotion | home | status |') -> str:
    rule = '|---' * (header.count('|') - 1) + '|'
    return '\n'.join([header, rule, *lines]) + '\n'


def _table_lines(corpus: Path) -> list[list[str]]:
    """The cells of each row line `open-rows --table` prints, after checking the frame."""
    proc = run_cli('open-rows', '--table', str(corpus))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    lines = proc.stdout.splitlines()
    assert lines[0] == '| id | promotion | home | status | set by |', proc.stdout
    assert lines[1] == '|---|---|---|---|---|', proc.stdout
    assert lines[-2] == '', 'a blank line ends the table, or the count reads as a row'
    body = lines[2:-2]
    assert lines[-1] == f'{len(body)} open row(s)', proc.stdout
    return [[c.strip() for c in re.split(r'(?<!\\)\|', line)[1:-1]] for line in body]


def _keel_prefix_corpus(root: Path, name: str) -> Path:
    ids = ('E1', 'Q2a', 'SW3', 'W4')
    return _folder(
        root,
        name,
        a=_rows(*(f'| {i} | the first wording of {i} | here | proposed |' for i in ids)),
        b=_rows(*(f'| {i} | {i}, reworded | here | watch |' for i in ids)),
    )


def test_a_reworded_keel_row_of_each_unique_prefix_is_one_row():
    with tempfile.TemporaryDirectory() as d:
        corpus = _keel_prefix_corpus(Path(d), 'keel')
        assert ta.open_rows(corpus) == [
            (i, 'watch', '2026-02-01-triage-b') for i in ('E1', 'Q2a', 'SW3', 'W4')
        ]


def test_a_reworded_row_in_an_unlisted_folder_stays_two_rows():
    with tempfile.TemporaryDirectory() as d:
        corpus = _keel_prefix_corpus(Path(d), 'other-tool')
        assert [r[:2] for r in ta.open_rows(corpus)] == [
            (i, status) for i in ('E1', 'Q2a', 'SW3', 'W4') for status in ('proposed', 'watch')
        ]


def test_a_convoy_b_row_stays_open_under_a_note():
    # The newer table ends in a note after the status; keyed by id, the note
    # would replace the status and the row would vanish.
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'convoy',
            a=_rows(
                '| B7 | substance | 1 | proposed |', header='| id | substance | band | status |'
            ),
            b=_rows(
                '| B7 | substance | 1 | proposed | second wave added nothing |',
                header='| id | substance | band | status | note |',
            ),
        )
        assert ta.open_rows(corpus) == [('B7', 'proposed', '2026-01-01-triage-a')]


def test_superseded_by_an_id_keyed_prefix_closes_and_by_a_decision_id_does_not():
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'keel',
            a=_rows('| E3b | one | here | proposed |', '| E4 | two | here | proposed |'),
            b=_rows(
                '| E3b | one | here | superseded by SW57a |',
                '| E4 | two | here | superseded (see decision D8) |',
            ),
        )
        assert ta.open_rows(corpus) == [('E4', 'proposed', '2026-01-01-triage-a')]


def test_a_waiting_row_is_open():
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'keel',
            a=_rows('| T9 | one | here | proposed |'),
            b=_rows('| T9 | one | here | waiting - owner decision |'),
        )
        assert ('T9', 'waiting - owner decision', '2026-02-01-triage-b') in ta.open_rows(corpus)


def test_rows_sort_by_prefix_then_number_then_letter():
    ids = ('W1', 'SW10', 'E10', 'SW2b', 'E2', 'SW2a', 'Q1', 'T1')
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d), 'keel', a=_rows(*(f'| {i} | row {i} | here | proposed |' for i in ids))
        )
        want = ['E2', 'E10', 'Q1', 'SW2a', 'SW2b', 'SW10', 'T1', 'W1']
        assert [r[0] for r in ta.open_rows(corpus)] == want
        proc = run_cli('open-rows', str(corpus))
        assert [ln.split()[0] for ln in proc.stdout.splitlines()[:-1]] == want


def test_a_routed_status_row_of_any_prefix_is_a_routed_row():
    for row in ('| SW3 | the change | keel | routed out to keel |', '| E2 | x | keel | routed |'):
        assert ta.routed_rows(row + '\n') == [row], row


def test_a_status_cell_with_an_escaped_pipe_is_read_whole():
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'other-tool', a=_rows('| T1 | x | here | watch - a \\| b |'))
        assert ta.open_rows(corpus) == [('T1', 'watch - a \\| b', '2026-01-01-triage-a')]


def test_the_table_prints_the_rows_of_plain_open_rows():
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'keel',
            a=_rows(
                '| SW2 | second | here | proposed |',
                '| E1 | first | there | watch - one report |',
                '| E9 | gone | here | shipped(0.1.0) |',
            ),
        )
        table = _table_lines(corpus)
        assert table == [
            ['`E1`', 'first', 'there', 'watch - one report', '2026-01-01-triage-a'],
            ['`SW2`', 'second', 'here', 'proposed', '2026-01-01-triage-a'],
        ]
        plain = run_cli('open-rows', str(corpus)).stdout.splitlines()[:-1]
        assert [ln.split()[0] for ln in plain] == [c[0].strip('`') for c in table]


def test_the_table_resolves_the_home_of_each_row():
    first = _rows(
        '| SW1 | p | `a.py` | proposed |',
        '| SW2 | p | same | proposed |',
        '| SW3 | p | same file, "Re-review mode" | proposed |',
        '| SW4 | p | b.md | proposed |',
        '| SW5 | p |  | proposed |',
        '| SW6 | p | unchanged | proposed |',
        '| SW9 | p | same | proposed |',
        header='| id | promotion | Home | status |',
    )
    # A second table: nothing above its first row, so `same` finds no home there.
    second = _rows('| SW10 | p | same | proposed |')
    no_home = _rows(
        '| SW4 | p | watch |', '| SW7 | p | proposed |', header='| id | promotion | status |'
    )
    later = _rows(
        '| SW1 | p | unchanged | watch |',
        '| SW3 | p |  | watch |',
        '| SW8 | p | same | proposed |',
        '| SW2 | p | same | watch |',
    )
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'keel', a=f'{first}\n{second}', b=f'{no_home}\n{later}')
        homes = {c[0].strip('`'): c[2] for c in _table_lines(corpus)}
        assert homes == {
            'SW1': '`a.py`',  # unchanged: the earlier statement
            'SW2': '`a.py`',  # same, nothing above in this table: the earlier statement
            'SW3': '`a.py` (same file, "Re-review mode")',  # empty: the earlier statement
            'SW4': 'b.md',  # no home column: the earlier statement
            'SW5': '-',
            'SW6': '-',
            'SW7': '-',
            'SW8': '-',
            'SW9': 'b.md',  # same: the nearest row above that states one
            'SW10': '-',
        }


def test_the_table_cuts_long_cells_at_160_characters():
    words = ' '.join(['abcd'] * 40)
    cut_words = ' '.join(['abcd'] * 31)  # 154 characters; one more word passes 156
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'keel',
            a=_rows(
                f'| SW1 | {words} | here | watch - see `{words}` end |',
                f'| SW2 | {"x" * 160} | here | proposed |',
                f'| SW3 | {"y" * 161} | here | proposed |',
            ),
        )
        table = _table_lines(corpus)
        assert table[0][1] == f'{cut_words} ...'
        status = table[0][3]
        assert status.startswith('watch - see `abcd') and status.endswith('abcd ...`'), status
        assert len(status) <= 160, len(status)
        assert status.count('`') == 2
        assert table[1][1] == 'x' * 160, 'a cell of 160 characters is not cut'
        assert table[2][1] == 'y' * 156 + ' ...'


def test_a_cut_cell_is_at_most_160_characters_with_its_balancing_backtick():
    # A word ends at character 156 inside a code span: the mark and the closing
    # backtick after it would make 161.
    cell = '`' + ' '.join(['ab'] * 60)
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'keel', a=_rows(f'| SW1 | {cell} | here | proposed |'))
        printed = _table_lines(corpus)[0][1]
        assert len(printed) <= 160, len(printed)
        assert printed == '`' + ' '.join(['ab'] * 51) + ' ...`'


def test_a_row_one_cell_short_does_not_state_its_status_as_its_home():
    rows = _rows(
        '| SW1 | p | a.py | proposed |',
        '| SW2 | p | proposed |',
        '| SW3 | p | same | proposed |',
    )
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'keel', a=rows)
        homes = {c[0].strip('`'): c[2] for c in _table_lines(corpus)}
        assert homes == {'SW1': 'a.py', 'SW2': '-', 'SW3': 'a.py'}


def test_the_newest_earlier_statement_gives_the_home():
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'keel',
            a=_rows('| SW1 | p | a.py | proposed |'),
            b=_rows('| SW1 | p | b.py | proposed |'),
            c=_rows('| SW1 | p | unchanged | watch |'),
        )
        assert [c[2] for c in _table_lines(corpus)] == ['b.py']


def test_a_reworded_t_row_in_a_keel_folder_stays_two_rows():
    # keel's unique ids are E, Q, SW and W; its T ids are not among them.
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'keel',
            a=_rows('| T70a | the first wording | here | proposed |'),
            b=_rows('| T70a | reworded | here | watch |'),
        )
        assert [r[:2] for r in ta.open_rows(corpus)] == [('T70a', 'proposed'), ('T70a', 'watch')]


def test_the_table_keeps_an_escaped_pipe():
    row = '| SW1 | run `grep a \\| sort` | x \\| y | watch - a \\| b |'
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'keel', a=_rows(row))
        assert _table_lines(corpus) == [
            ['`SW1`', 'run `grep a \\| sort`', 'x \\| y', 'watch - a \\| b', '2026-01-01-triage-a']
        ]


def test_a_pasted_table_restates_no_row():
    for name in ('keel', 'other-tool'):
        with tempfile.TemporaryDirectory() as d:
            corpus = _folder(
                Path(d),
                name,
                a=_rows('| SW1 | one | here | proposed |', '| T2 | two | same | watch |'),
            )
            before = ta.open_rows(corpus)
            assert len(before) == 2
            proc = run_cli('open-rows', '--table', str(corpus))
            assert proc.returncode == 0, proc.stderr
            (corpus / '2026-02-01-triage-pasted.md').write_text(
                f'# Triage - pasted\n\n{proc.stdout}', encoding='utf-8'
            )
            assert ta.open_rows(corpus) == before


_BACKLOG = '| id | promotion | home | status | set by |'


def test_the_status_is_read_under_its_header():
    # keyed by id, a note after the status would replace it and the row would vanish
    later = _rows(
        '| SW26 | passed | watch | two reports |', header='| id | check | Status | note |'
    )
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'keel', a=_rows('| SW26 | the gate | here | proposed |'), b=later)
        assert ta.open_rows(corpus) == [('SW26', 'watch', '2026-02-01-triage-b')]


def test_a_table_that_names_no_status_column_declares_no_row():
    first = _rows('| SW26 | the gate | here | proposed |')
    decisions = _rows('| D8 | use x | accepted |', header='| id | decision | outcome |')
    evidence = _rows('| SW26 | passed | two reports |', header='| id | check | evidence |')
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'keel', a=f'{first}\n{decisions}', b=evidence)
        assert ta.open_rows(corpus) == [('SW26', 'proposed', '2026-01-01-triage-a')]
        # `accepted` is an open status: the row is not listed, and not lost in silence.
        proc = run_cli('open-rows', str(corpus))
        assert proc.stderr.startswith('2026-01-01-triage-a: 1 table row(s)'), proc.stderr
        assert len(proc.stderr.splitlines()) == 1, proc.stderr


def test_a_table_with_no_header_or_a_qualified_status_header_reads_its_last_cell():
    # `new status` over verbatim rows: an unescaped pipe in a cell makes the row
    # longer than its header, and the last cell is still the status.
    verbatim = _rows(
        '| T1 | run a | b | here | watch |', header='| id | row as written | new status |'
    )
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d), 'other-tool', a=f'| T2 | bare | proposed |\n\n{verbatim}', b='nothing\n'
        )
        assert [r[:2] for r in ta.open_rows(corpus)] == [('T1', 'watch'), ('T2', 'proposed')]


def test_an_edited_row_of_a_pasted_table_changes_its_row_only():
    long = 'a long promotion | with a pipe '.replace('|', '\\|') * 8
    for name in ('keel', 'other-tool'):
        with tempfile.TemporaryDirectory() as d:
            corpus = _folder(
                Path(d),
                name,
                a=_rows(
                    f'| SW1 | {long} | here | proposed |',
                    '| SW2 | two | here | **proposed** |',
                    '| T3 | three | here | watch |',
                ),
                b=_rows('| T3 | another row, same id | there | watch |'),
            )
            before = ta.open_rows(corpus)
            assert len(before) == 4, before
            pasted = run_cli('open-rows', '--table', str(corpus)).stdout.splitlines()
            edited = []
            for line in pasted:
                if line.startswith('| `SW1`'):
                    line = line.replace('| proposed |', '| shipped(0.34.0) |')
                elif 'another row' in line:  # the author names this pass as the setter
                    line = line.replace('| watch | 2026-02-01-triage-b', '| proposed | 2026-03-01')
                edited.append(line)
            assert edited != pasted
            (corpus / '2026-03-01-triage-c.md').write_text(
                '# Triage - c\n\n' + '\n'.join(edited) + '\n', encoding='utf-8'
            )
            assert ta.open_rows(corpus) == [
                ('SW2', 'proposed', '2026-01-01-triage-a'),
                ('T3', 'proposed', '2026-03-01-triage-c'),
                ('T3', 'watch', '2026-01-01-triage-a'),
            ], name


def test_a_pasted_row_with_one_status_changed_is_seen_by_the_next_reading():
    for name in ('keel', 'other-tool'):
        for ticked in (True, False):
            with tempfile.TemporaryDirectory() as d:
                corpus = _folder(Path(d), name, a=_rows('| E1 | p | here | proposed |'))
                line = '| `E1` | p | here | proposed | 2026-01-01-triage-a |'
                printed = run_cli('open-rows', '--table', str(corpus)).stdout
                assert line in printed.splitlines(), printed
                for status in ('watch', 'shipped(0.34.0)'):
                    edited = line.replace('proposed', status)
                    edited = edited if ticked else edited.replace('`', '')
                    (corpus / '2026-02-01-triage-b.md').write_text(
                        '# Triage - b\n\n' + printed.replace(line, edited), encoding='utf-8'
                    )
                    want = [('E1', 'watch', '2026-02-01-triage-b')] if status == 'watch' else []
                    assert ta.open_rows(corpus) == want, (name, ticked, status)


def test_an_unedited_pasted_row_does_not_undo_the_table_beside_it():
    for name in ('keel', 'other-tool'):
        with tempfile.TemporaryDirectory() as d:
            corpus = _folder(Path(d), name, a=_rows('| E1 | p | here | proposed |'))
            pasted = run_cli('open-rows', '--table', str(corpus)).stdout
            moved = _rows('| E1 | p | here | shipped(0.34.0) |')
            for body in (f'{pasted}\n{moved}', f'{moved}\n{pasted}'):
                (corpus / '2026-02-01-triage-b.md').write_text(
                    f'# Triage - b\n\n{body}', encoding='utf-8'
                )
                assert ta.open_rows(corpus) == [], (name, body)


def test_a_backlog_table_without_promotions_restates_by_id_and_setter():
    header = '| id | status | home | set by |'
    later = _rows(
        '| `T1` | declined | here | 01-01-triage-a |',
        '| `T2` | carried - watch | here | 01-01-triage-a |',
        '| `T4` | proposed | here | this pass |',
        header=header,
    )
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'other-tool',
            a=_rows('| T1 | one | here | proposed |', '| T2 | two | here | watch |'),
            b=later,
        )
        assert ta.open_rows(corpus) == [
            ('T2', 'watch', '2026-01-01-triage-a'),
            ('T4', 'proposed', '2026-02-01-triage-b'),
        ]


def test_a_backlog_row_that_could_be_two_rows_is_counted_and_closes_neither():
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'other-tool',
            a=_rows('| T1 | one | here | proposed |', '| T1 | other | here | proposed |'),
            b=_rows('| `T1` | declined | elsewhere |', header='| id | status | set by |'),
        )
        assert len(ta.open_rows(corpus)) == 2
        proc = run_cli('open-rows', str(corpus))
        assert proc.stderr.startswith('2026-02-01-triage-b: 1 table row(s)'), proc.stderr


def _counted(corpus: Path) -> dict[str, int]:
    """What `open-rows` counts on stderr, by doc."""
    lines = run_cli('open-rows', str(corpus)).stderr.splitlines()
    return {ln.split(': ')[0]: int(ln.split(': ')[1].split()[0]) for ln in lines}


def test_a_backlog_line_with_the_promotion_of_no_known_row_moves_none_and_is_counted():
    header = '| id | promotion | home | status | note |'
    for status in ('shipped(0.2)', 'proposed'):
        with tempfile.TemporaryDirectory() as d:
            corpus = _folder(
                Path(d),
                'other-tool',
                a=_rows('| T1a | one | here | proposed |'),
                b=_rows(f'| T1a | unrelated | there | {status} | see #12 |', header=header),
            )
            assert ta.open_rows(corpus) == [('T1a', 'proposed', '2026-01-01-triage-a')], status
            assert _counted(corpus) == {'2026-02-01-triage-b': 1}, status


def test_a_status_with_no_known_word_leaves_an_open_row_open_and_is_counted():
    note = '| id | promotion | home | status | note |'
    for name in ('keel', 'other-tool'):
        for status in ('passed', 'partially shipped (0.14.0)', 'test half shipped; the rest held'):
            for line, header in (
                (f'| E1 | p | here | {status} |', '| id | promotion | home | status |'),
                (f'| E1 | p | here | {status} | the rest is open |', note),
            ):
                with tempfile.TemporaryDirectory() as d:
                    corpus = _folder(
                        Path(d),
                        name,
                        a=_rows('| E1 | p | here | watch |'),
                        b=_rows(line, header=header),
                    )
                    case = (name, line)
                    assert ta.open_rows(corpus) == [('E1', 'watch', '2026-01-01-triage-a')], case
                    assert _counted(corpus) == {'2026-02-01-triage-b': 1}, case


def test_a_line_above_a_new_row_of_a_known_id_does_not_move_the_older_row():
    # Ids can repeat here: the line speaks of the row its own doc states below it.
    minted = _rows('| T1a | unrelated | there | proposed |')
    old, new = (
        ('T1a', 'proposed', '2026-01-01-triage-a'),
        ('T1a', 'proposed', '2026-02-01-triage-b'),
    )
    for line, header, want, note in (
        ('| T1a | shipped(0.2) |', '| id | status |', [old, new], {'2026-02-01-triage-b': 1}),
        ('| T1a | shipped(0.2) | 2026-01-01-triage-a |', '| id | status | set by |', [new], {}),
    ):
        with tempfile.TemporaryDirectory() as d:
            corpus = _folder(
                Path(d),
                'other-tool',
                a=_rows('| T1a | one | here | proposed |'),
                b=f'{_rows(line, header=header)}\n{minted}',
            )
            assert ta.open_rows(corpus) == want, line
            assert _counted(corpus) == note, line


def test_a_line_tied_to_its_row_does_not_wait_past_an_addendum():
    # A new row of the same id further down is no reason to hold a pasted line back.
    addendum = _rows('| T1a | one | here | proposed - reverted |', '| T1a | new | there | watch |')
    line = '| `T1a` | one | here | shipped(0.2) | 2026-01-01-triage-a |'
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'other-tool',
            a=_rows('| T1a | one | here | proposed |'),
            b=f'{_rows(line, header=_BACKLOG)}\n{addendum}',
        )
        assert [r[1] for r in ta.open_rows(corpus)] == ['proposed - reverted', 'watch']


def test_the_note_names_the_ids_no_later_statement_reads():
    first = _rows(
        '| T1 | x | here | 2026 |',  # read below, in this doc
        '| T2 | x | here | 2026 |',  # read by the next doc
        '| T3 | x | here | 2026 |',
        '| T4, T5 | x | here | watch |',  # T4 is read by the next doc, T5 by none
        '| T1 | x | here | watch |',
    )
    later = _rows(
        '| T2 | x | here | proposed |',
        '| T4 | x | here | shipped(0.1) |',
        '| T3 | x | here | 2027 |',
    )
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'other-tool', a=first, b=later)
        assert run_cli('open-rows', str(corpus)).stderr.splitlines() == [
            '2026-01-01-triage-a: 2 table row(s) not read; ids: T3, T5',
            '2026-02-01-triage-b: 1 table row(s) not read; ids: T3',
        ]


def test_the_note_prints_every_id_and_each_one_once():
    lines = [f'| T{n} | x | here | 2026 |' for n in range(1, 13)]
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'other-tool', a=_rows(*lines, *lines[:2]))
        ids = ', '.join(f'T{n}' for n in range(1, 13))
        want = f'2026-01-01-triage-a: 14 table row(s) not read; ids: {ids}\n'
        assert run_cli('open-rows', str(corpus)).stderr == want


def test_the_note_expands_lists_and_ranges_of_ids():
    for cell, ids in (
        ('T7a/b', 'T7a, T7b'),
        ('`T24a`/b/c', 'T24a, T24b, T24c'),
        ('T1a,b and more', 'T1a, T1b'),
        ('T1b, a wider change', 'T1b'),
        ('T1a-c', 'T1a, T1b, T1c'),
        ('**T1a**\u2013c, T4', 'T1a, T1b, T1c, T4'),
        ('T1a \u2014 T1c', 'T1a, T1b, T1c'),
        ('B8\u2013B11', 'B8, B9, B10, B11'),
        ('T1a \u2014 a named cause', 'T1a'),
        ('T1a \u2014 T60 extends it', 'T1a'),
        ('E1a \u2014 A12 asserts it', 'E1a'),
    ):
        with tempfile.TemporaryDirectory() as d:
            corpus = _folder(Path(d), 'other-tool', a=_rows(f'| {cell} | x | here | 2026 |'))
            want = f'2026-01-01-triage-a: 1 table row(s) not read; ids: {ids}\n'
            assert run_cli('open-rows', str(corpus)).stderr == want, cell


def test_an_id_of_a_list_stays_in_the_note_when_only_another_one_is_read():
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'other-tool',
            a=_rows('| T7a/b | x | here | watch |'),
            b=_rows('| T7a | x | here | shipped(0.1) |'),
        )
        want = '2026-01-01-triage-a: 1 table row(s) not read; ids: T7b\n'
        assert run_cli('open-rows', str(corpus)).stderr == want


def test_a_closed_row_stated_with_an_unknown_status_stays_closed_and_is_counted():
    marked = '| id | promotion | home | mark, status |'
    for name in ('keel', 'other-tool'):
        for status in ('certain - proposed', 'done'):
            with tempfile.TemporaryDirectory() as d:
                corpus = _folder(
                    Path(d),
                    name,
                    a=_rows('| SW26 | p | here | shipped(0.1) |'),
                    b=_rows(f'| SW26 | p | here | {status} |', header=marked),
                )
                assert ta.open_rows(corpus) == [], (name, status)
                assert _counted(corpus) == {'2026-02-01-triage-b': 1}, (name, status)


def test_a_first_statement_with_an_unknown_status_is_counted_until_one_is_read():
    marked = _rows(
        '| SW85 | p | here | certain - proposed |',
        header='| id | promotion | home | mark, status |',
    )
    for name in ('keel', 'other-tool'):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            corpus = _folder(root, name, a=marked, b=marked)
            assert ta.open_rows(corpus) == [], name
            assert _counted(corpus) == {'2026-01-01-triage-a': 1, '2026-02-01-triage-b': 1}, name
            settled = _rows('| SW85 | p | here | proposed |')
            (corpus / '2026-03-01-triage-c.md').write_text(
                f'# Triage - c\n\n{settled}', encoding='utf-8'
            )
            assert ta.open_rows(corpus) == [('SW85', 'proposed', '2026-03-01-triage-c')], name
            assert _counted(corpus) == {}, name


def test_closed_closes_an_open_row_and_promoted_does_not():
    # `promoted` can also mean a watch row raised to a proposal.
    for name in ('keel', 'other-tool'):
        with tempfile.TemporaryDirectory() as d:
            corpus = _folder(
                Path(d),
                name,
                a=_rows('| E1 | p | here | proposed |', '| E2 | q | here | watch |'),
                b=_rows('| E1 | p | here | closed with E9 |', '| E2 | q | here | promoted |'),
            )
            assert ta.open_rows(corpus) == [('E2', 'watch', '2026-01-01-triage-a')], name
            assert _counted(corpus) == {'2026-02-01-triage-b': 1}, name


def test_an_addendum_below_a_backlog_table_has_the_last_word():
    for name in ('keel', 'other-tool'):
        with tempfile.TemporaryDirectory() as d:
            corpus = _folder(Path(d), name, a=_rows('| SW1 | p | h | proposed |'))
            pasted = run_cli('open-rows', '--table', str(corpus)).stdout
            edited = pasted.replace('| proposed |', '| shipped(0.34.0) |')
            assert edited != pasted
            addendum = _rows('| SW1 | p | h | proposed - reverted |')
            (corpus / '2026-02-01-triage-b.md').write_text(
                f'# Triage - b\n\n{edited}\n{addendum}', encoding='utf-8'
            )
            want = [('SW1', 'proposed - reverted', '2026-02-01-triage-b')]
            assert ta.open_rows(corpus) == want, name


def test_a_backlog_line_above_the_first_statement_of_its_row_waits_for_it():
    # An outcome table on top of the doc that mints the rows; the addendum at the
    # end still has the last word over it.
    outcome = _rows('| E1 | accepted |', '| E2 | accepted |', header='| id | status |')
    minted = _rows('| E1 | one | here | proposed |', '| E2 | two | here | proposed |')
    addendum = _rows('| E2 | two | here | declined |')
    for name in ('keel', 'other-tool'):
        with tempfile.TemporaryDirectory() as d:
            corpus = _folder(Path(d), name, a=f'{outcome}\n{minted}\n{addendum}')
            assert ta.open_rows(corpus) == [('E1', 'accepted', '2026-01-01-triage-a')], name
            assert _counted(corpus) == {}, name


def _refused(corpus: Path) -> str:
    """The one line `open-rows` prints on stderr, about the second doc's table."""
    lines = run_cli('open-rows', str(corpus)).stderr.splitlines()
    assert len(lines) == 1, lines
    assert lines[0].startswith('2026-02-01-triage-b: '), lines
    return lines[0]


def test_a_table_with_its_status_before_the_promotion_is_refused_aloud():
    # The status would be read and the promotion not: a line of another row closed the
    # open row of its id, or was taken for a repetition of it and left out.
    header = '| id | status | promotion | home |'
    for name in ('keel', 'other-tool'):
        for status in ('shipped(0.2)', 'proposed'):
            with tempfile.TemporaryDirectory() as d:
                corpus = _folder(
                    Path(d),
                    name,
                    a=_rows('| E1a | one | here | proposed |'),
                    b=_rows(f'| E1a | {status} | another change | there |', header=header),
                )
                case = (name, status)
                assert ta.open_rows(corpus) == [('E1a', 'proposed', '2026-01-01-triage-a')], case
                assert 'the promotion comes before the status' in _refused(corpus), case


def test_a_table_with_a_status_and_a_new_status_is_refused_aloud():
    # The older column was read: the change in the new one was lost in silence.
    header = '| id | promotion | status | new status |'
    for name in ('keel', 'other-tool'):
        with tempfile.TemporaryDirectory() as d:
            corpus = _folder(
                Path(d),
                name,
                a=_rows('| E1a | one | here | proposed |'),
                b=_rows('| E1a | one | proposed | shipped(0.2) |', header=header),
            )
            assert ta.open_rows(corpus) == [('E1a', 'proposed', '2026-01-01-triage-a')], name
            assert 'one column states the status' in _refused(corpus), name


def test_an_addendum_reopens_a_known_row_that_an_outcome_line_above_it_closed():
    # The line waits only for a row its doc states first, not for one stated again.
    outcome = _rows('| T1a | declined |', header='| id | status |')
    addendum = _rows('| T1a | one | here | proposed - reopened |')
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'convoy',
            a=_rows('| T1a | one | here | proposed |'),
            b=f'{outcome}\n## Addendum\n\n{addendum}',
        )
        assert ta.open_rows(corpus) == [('T1a', 'proposed - reopened', '2026-02-01-triage-b')]


def test_a_line_of_one_pipe_is_passed_over():
    diagram = '```text\n  start\n    |\n    v\n  end\n```\n'
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'convoy', a=diagram + _rows('| T1a | one | here | proposed |'))
        proc = run_cli('open-rows', str(corpus))
        assert proc.returncode == 0, proc.stderr
        assert '1 open row(s)' in proc.stdout and proc.stderr == '', proc.stderr


def test_a_word_or_an_id_of_another_folder_is_no_successor():
    for status in ('superseded, wording only; the E2E row stands', 'superseded (T2T), see Q3'):
        with tempfile.TemporaryDirectory() as d:
            corpus = _ck_corpus(Path(d), status)
            assert [r[:2] for r in ta.open_rows(corpus)] == [('T80a', 'proposed')], status


def test_a_promotion_that_opens_with_route_out_is_not_a_routed_row():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        registry, _ = _registry(root)
        for words in ('Route out by template', 'Routed out rows carry a path'):
            for header, row in (
                ('| id | promotion | home | status |', f'| T3a | {words} | here | proposed |'),
                (_BACKLOG, f'| T3a | {words} | here | proposed | 2026-01-01 |'),
            ):
                doc, _ = _corpus(root, f'{COVERED}\n{_rows(row, header=header)}')
                proc = _coverage(doc, root, registry)
                assert proc.returncode == 0, (row, proc.stdout, proc.stderr)


def test_a_count_after_the_status_ties_a_line_to_no_doc():
    header = '| id | promotion | home | status | reports |'
    for count in ('2', '2026'):
        for status in ('proposed', 'shipped(0.2)'):
            with tempfile.TemporaryDirectory() as d:
                corpus = _folder(
                    Path(d),
                    'convoy',
                    a=_rows('| T1a | one | here | proposed |'),
                    b=_rows(f'| T1a | another | there | {status} | {count} |', header=header),
                )
                case = (count, status)
                assert ta.open_rows(corpus) == [('T1a', 'proposed', '2026-01-01-triage-a')], case
                assert _counted(corpus) == {'2026-02-01-triage-b': 1}, case


def test_an_open_status_in_any_cell_under_no_status_header_is_counted():
    row = '| T1a | p | proposed | 2026-01-01 |'
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d), 'other-tool', a=_rows(row, header='| id | promotion | disposition | set by |')
        )
        assert ta.open_rows(corpus) == []
        assert _counted(corpus) == {'2026-01-01-triage-a': 1}


def test_ids_and_statuses_are_read_through_bold_and_backticks():
    rows = _rows(
        '| **SW1** | x | here | **proposed** (was `watch`) |',
        '| **`SW2`** | x | here | `watch` |',
        '| `SW3` | x | here | **shipped(0.1.0)** |',
    )
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'keel', a=rows)
        assert [r[:2] for r in ta.open_rows(corpus)] == [
            ('SW1', 'proposed (was `watch`)'),
            ('SW2', 'watch'),
        ]


def test_a_row_that_opens_with_an_id_and_cannot_be_read_is_counted():
    rows = _rows(
        '| SW1 | x | here | proposed |',
        '| SW2 | x | here | 2026-01-01 |',
        '| `SW3`, `SW4` | x | here | watch |',
        '| SW5a-c | x | here | |',
        '| prose | x | here | watch |',
    )
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(Path(d), 'keel', a=rows, b='nothing\n')
        for table in ([], ['--table']):
            proc = run_cli('open-rows', *table, str(corpus))
            assert proc.returncode == 0, proc.stderr
            assert proc.stdout.splitlines()[-1] == '1 open row(s)', proc.stdout
            assert proc.stderr.startswith('2026-01-01-triage-a: 3 table row(s)'), proc.stderr
            assert len(proc.stderr.splitlines()) == 1, proc.stderr


def test_an_unchanged_status_keeps_the_one_it_repeats():
    with tempfile.TemporaryDirectory() as d:
        corpus = _folder(
            Path(d),
            'keel',
            a=_rows('| SW1 | x | here | watch |', '| SW2 | x | here | proposed |'),
            b=_rows(
                '| SW1 | x | here | unchanged since the last pass |',
                '| SW2 | x | here | carried, `watch` - absent |',
            ),
        )
        assert ta.open_rows(corpus) == [
            ('SW1', 'watch', '2026-01-01-triage-a'),
            ('SW2', 'watch - absent', '2026-02-01-triage-b'),
        ]


def test_a_routed_status_is_read_under_its_header_and_through_bold():
    header = '| id | change | status | set by |'
    for row in ('| `T3` | x | routed out to keel | a |', '| T3 | x | **routed out** to keel | a |'):
        assert ta.routed_rows(_rows(row, header=header)) == [row], row
    row = '| T3 | routed out to keel | here | a |'
    assert ta.routed_rows(_rows(row, header='| id | status | home | set by |')) == [row]
    # A last cell that says so still counts, whatever its header is called.
    row = '| T3 | x | routed out to keel |'
    assert ta.routed_rows(_rows(row, header='| id | change | disposition |')) == [row]


def _untriaged_corpus(root: Path) -> None:
    bare = '# demo feedback\n\n## What worked\n\n- it ran.\n'
    for stem, body in (('r-one', REPORT), ('r-two', REPORT), ('r-late', REPORT), ('r-bare', bare)):
        (root / f'{stem}.md').write_text(body, encoding='utf-8')
    (root / '2026-01-01-triage-demo.md').write_text(
        '# Triage - demo\n\n## Inputs\n\n- `r-one`\n\n## Addendum 2026-01-02\n\n- `r-late`\n',
        encoding='utf-8',
    )
    # A stale index that would credit everything, were it read.
    (root / 'INDEX.md').write_text(
        '# Feedback index\n\n## Triage coverage\n\n- covers: `r-two`\n', encoding='utf-8'
    )


def test_untriaged_lists_exactly_the_uncovered_reports():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        _untriaged_corpus(root)
        proc = run_cli('coverage', '--emit', '--untriaged', str(root))
        assert proc.returncode == 0, proc.stdout + proc.stderr
        lines = proc.stdout.splitlines()
        assert lines == [
            '- `r-bare` declares no finding -> ',
            '- `r-two#1` -> ',
            '- `r-two#2` -> ',
            '- `r-two \u00a7Friction` -> ',
        ]
        named = {re.match(r'- `([\w-]+)', ln).group(1) for ln in lines}
        section = bfi.build_index(root).partition('\n### Untriaged')[2]
        assert named == set(re.findall(r'^- `([^`]+)`', section, re.MULTILINE))


def test_untriaged_with_every_report_covered_prints_one_sentence():
    with tempfile.TemporaryDirectory() as d:
        _, root = _corpus(Path(d), COVERED)
        proc = run_cli('coverage', '--emit', '--untriaged', str(root))
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert proc.stdout == 'No untriaged report: every report is covered by a triage doc.\n'


def test_the_new_options_outside_their_mode_are_usage_errors():
    with tempfile.TemporaryDirectory() as d:
        doc, root = _corpus(Path(d), COVERED)
        for args in (
            ('coverage', '--untriaged', str(root)),
            ('open-rows', '--emit', '--untriaged', str(root)),
            ('coverage', '--emit', '--untriaged'),
            ('coverage', '--table', str(doc)),
            ('coverage', '--emit', '--table', str(doc)),
        ):
            proc = run_cli(*args)
            assert proc.returncode == 2, (args, proc.stdout, proc.stderr)
            assert proc.stderr.startswith('usage: triage_audit.py'), (args, proc.stderr)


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
    test_rows_of_any_prefix_are_listed_and_no_unread_note_is_printed()
    test_a_reworded_keel_row_of_each_unique_prefix_is_one_row()
    test_a_reworded_row_in_an_unlisted_folder_stays_two_rows()
    test_a_convoy_b_row_stays_open_under_a_note()
    test_superseded_by_an_id_keyed_prefix_closes_and_by_a_decision_id_does_not()
    test_a_waiting_row_is_open()
    test_rows_sort_by_prefix_then_number_then_letter()
    test_a_routed_status_row_of_any_prefix_is_a_routed_row()
    test_a_status_cell_with_an_escaped_pipe_is_read_whole()
    test_the_table_prints_the_rows_of_plain_open_rows()
    test_the_table_resolves_the_home_of_each_row()
    test_the_table_cuts_long_cells_at_160_characters()
    test_a_cut_cell_is_at_most_160_characters_with_its_balancing_backtick()
    test_a_row_one_cell_short_does_not_state_its_status_as_its_home()
    test_the_newest_earlier_statement_gives_the_home()
    test_a_reworded_t_row_in_a_keel_folder_stays_two_rows()
    test_the_table_keeps_an_escaped_pipe()
    test_a_pasted_table_restates_no_row()
    test_the_status_is_read_under_its_header()
    test_a_table_that_names_no_status_column_declares_no_row()
    test_a_table_with_no_header_or_a_qualified_status_header_reads_its_last_cell()
    test_an_edited_row_of_a_pasted_table_changes_its_row_only()
    test_a_pasted_row_with_one_status_changed_is_seen_by_the_next_reading()
    test_an_unedited_pasted_row_does_not_undo_the_table_beside_it()
    test_a_backlog_table_without_promotions_restates_by_id_and_setter()
    test_a_backlog_row_that_could_be_two_rows_is_counted_and_closes_neither()
    test_a_backlog_line_with_the_promotion_of_no_known_row_moves_none_and_is_counted()
    test_a_status_with_no_known_word_leaves_an_open_row_open_and_is_counted()
    test_a_line_above_a_new_row_of_a_known_id_does_not_move_the_older_row()
    test_a_line_tied_to_its_row_does_not_wait_past_an_addendum()
    test_the_note_names_the_ids_no_later_statement_reads()
    test_the_note_prints_every_id_and_each_one_once()
    test_the_note_expands_lists_and_ranges_of_ids()
    test_an_id_of_a_list_stays_in_the_note_when_only_another_one_is_read()
    test_a_closed_row_stated_with_an_unknown_status_stays_closed_and_is_counted()
    test_a_first_statement_with_an_unknown_status_is_counted_until_one_is_read()
    test_closed_closes_an_open_row_and_promoted_does_not()
    test_an_addendum_below_a_backlog_table_has_the_last_word()
    test_a_backlog_line_above_the_first_statement_of_its_row_waits_for_it()
    test_a_table_with_its_status_before_the_promotion_is_refused_aloud()
    test_a_table_with_a_status_and_a_new_status_is_refused_aloud()
    test_an_addendum_reopens_a_known_row_that_an_outcome_line_above_it_closed()
    test_a_line_of_one_pipe_is_passed_over()
    test_a_word_or_an_id_of_another_folder_is_no_successor()
    test_a_promotion_that_opens_with_route_out_is_not_a_routed_row()
    test_a_count_after_the_status_ties_a_line_to_no_doc()
    test_an_open_status_in_any_cell_under_no_status_header_is_counted()
    test_ids_and_statuses_are_read_through_bold_and_backticks()
    test_a_row_that_opens_with_an_id_and_cannot_be_read_is_counted()
    test_an_unchanged_status_keeps_the_one_it_repeats()
    test_a_routed_status_is_read_under_its_header_and_through_bold()
    test_untriaged_lists_exactly_the_uncovered_reports()
    test_untriaged_with_every_report_covered_prints_one_sentence()
    test_the_new_options_outside_their_mode_are_usage_errors()
    test_a_successorless_superseded_restatement_does_not_close_an_open_row()
    test_a_superseded_status_naming_a_successor_still_closes_the_row()
    test_description_keyed_mode_keeps_a_successorless_superseded_closing_its_row()
    test_an_undelivered_route_out_reddens_coverage()
    test_a_delivered_route_out_passes()
    test_a_route_out_cluster_or_status_row_needs_its_delivered_path()
    test_a_heading_that_mentions_a_route_out_in_prose_is_not_a_routed_row()
    test_a_hostile_heading_is_read_in_linear_time()
    print('ok: all triage_audit tests passed')
