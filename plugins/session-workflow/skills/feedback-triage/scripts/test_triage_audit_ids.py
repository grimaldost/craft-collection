"""Whole-id cases for triage_audit.py, run through its command line.

Contract under test:
- `coverage` credits a finding only when its whole id is in the doc: `r#10` names finding
  10 and says nothing of finding 1;
- an id counts whatever punctuation stands after it;
- `open-rows` keeps an open row when a later doc uses the same id for another row, even
  when that other row is shipped.

Stdlib-runnable: `python test_triage_audit_ids.py`.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'triage_audit.py'


def run_cli(*args: str) -> tuple[int, str]:
    proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        encoding='utf-8',
        timeout=60,
    )
    return proc.returncode, proc.stdout + proc.stderr


def report(proposals: int) -> str:
    items = ''.join(f'{n}. **[LOW]** proposal {n}.\n' for n in range(1, proposals + 1))
    return f'# demo feedback\n\n## Proposed promotions / changes\n\n{items}'


def coverage(body: str, reports: dict[str, int], inputs: str) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for stem, proposals in reports.items():
            (root / f'{stem}.md').write_text(report(proposals), encoding='utf-8')
        doc = root / '2026-01-05-triage-demo.md'
        doc.write_text(
            f'# Triage - demo\n\n## Inputs\n\n- `{inputs}`\n\n## Clusters\n\n{body}',
            encoding='utf-8',
        )
        return run_cli('coverage', str(doc), str(root))


def named(stem: str, numbers) -> str:
    return ''.join(f'- `{stem}#{n}` -> T1\n' for n in numbers)


def reported(out: str, ref: str) -> bool:
    return bool(re.search(rf'{re.escape(ref)}(?!\d)', out))


def test_a_finding_is_not_covered_by_a_longer_number():
    code, out = coverage(named('r-long', range(2, 11)), {'r-long': 10}, 'r-long')
    assert code == 1, f'finding 1 is named nowhere, and the doc passed:\n{out}'
    assert reported(out, 'r-long#1'), out
    assert not any(reported(out, f'r-long#{n}') for n in range(2, 11)), out


def test_only_the_named_number_is_covered():
    numbers = [n for n in range(1, 21) if n not in (1, 2)]
    code, out = coverage(named('r-long', numbers), {'r-long': 20}, 'r-long')
    assert code == 1, out
    assert reported(out, 'r-long#1'), out
    assert reported(out, 'r-long#2'), out
    assert not any(reported(out, f'r-long#{n}') for n in numbers), out


def test_a_doc_that_names_every_number_passes():
    code, out = coverage(named('r-long', range(1, 21)), {'r-long': 20}, 'r-long')
    assert code == 0, out


def test_an_id_counts_whatever_stands_after_it():
    for shape in (
        '`{}` -> T1',
        '{}: T1',
        'declined ({})',
        '{}, T1',
        '{}.',
        '{}; T1',
        '**{}** T1',
        '{}/T1',
        "{}'s cause",
        '{}-T1',
        'T1 {}',  # the last character of the file
    ):
        code, out = coverage(shape.format('r-one#1'), {'r-one': 1}, 'r-one')
        assert code == 0, f'{shape}\n{out}'


def test_a_stem_that_ends_in_another_stem_refuses_no_doc():
    body = named('second-wave', (1, 2))
    code, out = coverage(body, {'wave': 2, 'second-wave': 2}, 'second-wave')
    assert code == 0, out


def test_an_open_row_outlives_a_shipped_row_that_reuses_its_id():
    def doc(row: str) -> str:
        return (
            '# Triage - demo\n\n| # | proposed promotion | fix shape | home | status |\n'
            f'|---|---|---|---|---|\n{row}\n'
        )

    for folder in ('craft-collection', 'demo'):
        with tempfile.TemporaryDirectory() as td:
            corpus = Path(td) / folder
            corpus.mkdir()
            (corpus / '2026-01-01-triage-a.md').write_text(
                doc('| T2a | keep the resume slot | prose | skill | proposed |'), encoding='utf-8'
            )
            (corpus / '2026-02-01-triage-b.md').write_text(
                doc('| T2a | state the Inputs contract | prose | skill | shipped(0.20.0) |'),
                encoding='utf-8',
            )
            code, out = run_cli('open-rows', str(corpus))
            assert code == 0, out
            rows = [line for line in out.splitlines() if 'T2a' in line]
            assert len(rows) == 1, out
            assert '2026-01-01-triage-a' in rows[0], out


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
    print(f'ok: {len(cases)} whole-id cases')
