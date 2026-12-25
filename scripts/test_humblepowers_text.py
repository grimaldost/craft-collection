"""Pins rules of two humblepowers bodies that an edit could lose without any
other check failing: the word budget counts words and the validator resolves
references, and neither reads what a rule says.

- brainstorming, step 1 (T296a): a design reads the source of everything it
  asserts or asks about, not only the area's decision records.
- verification-before-completion, the claims table: a report by any channel
  (T395a), a claim handed on or recorded, an operation applied (T331a) and
  emitted output (T109a) each say what they require.
- the section on wording lives in the evidence reference, with the command
  behind a delegated proof (T95a) and the pipe into `tail` (T71b).
- the three procedures that `evals/arms/verification-vnext/` displaces stay in
  the body with their mechanics while that arm is unmeasured.

Stdlib-runnable: `python scripts/test_humblepowers_text.py` prints `ok:`.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / 'plugins' / 'humblepowers' / 'skills'
BRAINSTORMING = SKILLS / 'brainstorming' / 'SKILL.md'
VERIFICATION = SKILLS / 'verification-before-completion' / 'SKILL.md'
POINTER = 'references/evidence-fabrication.md'
EVIDENCE = VERIFICATION.parent / POINTER

WORDING_HEADING = '## Wording that signals an unverified claim'
WORDING_RULE = (
    '"Should work", "probably passes", "seems fixed", and satisfaction expressed before the '
    'verification ran - each marks a claim outrunning its evidence: run the proving command or '
    "say plainly that verification hasn't happened."
)
PROOF_RULE = (
    'A delegation that expects a proof asks for the exact command that produced it, with its '
    'flags and working directory, so checking it again is running it again.'
)
TAIL_RULE = (
    "A pipe into `tail` returns `tail`'s exit code, not the command's, and drops the part that "
    'names the failure: save the whole output to a file and search it, and for a count run the '
    'counting form (for instance `grep -c`).'
)

STEP_ONE_SENTENCE = (
    'Read the source of everything the design asserts or asks about: ADRs and invariants, '
    'the code of each repository it will change, the current text of any rule it says exists; '
    'a conflict with an Accepted invariant is raised, never softened.'
)


def _flat(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()


def _body(path: Path) -> str:
    return path.read_text(encoding='utf-8').split('---', 2)[2]


def _section(path: Path, heading: str) -> str:
    """The text of one `## ` section, flattened; empty when the heading is absent."""
    parts = re.split(r'(?m)^(?=## )', path.read_text(encoding='utf-8'))
    return next((_flat(p) for p in parts if p.startswith(heading)), '')


def _row(claim: str) -> tuple[str, str]:
    """(claim, requires) and not-sufficient of the one table row that opens with `claim`."""
    rows = [line for line in _body(VERIFICATION).splitlines() if line.startswith(f'| {claim}')]
    assert len(rows) == 1, f'{len(rows)} rows open with {claim!r}'
    cells = [c.strip() for c in rows[0].strip('|').split('|')]
    assert len(cells) == 3, f'row {claim!r} has {len(cells)} cells'
    return f'{cells[0]} | {cells[1]}', cells[2]


def _lacks(text: str, phrases: tuple[str, ...]) -> list[str]:
    return [p for p in phrases if p not in text]


CHANNELS = ('any channel', 'a subagent', 'a peer session', "a workflow's summary")


def test_delegated_work_covers_a_report_by_any_channel():
    row = ' '.join(_row('Delegated work done'))
    assert not _lacks(row, ("Another actor's report", *CHANNELS)), row
    section = _section(VERIFICATION, '## Delegated work')
    wanted = ("another actor's report", 'any channel', 'a peer session', "a workflow's summary")
    assert not _lacks(section, wanted), section
    check = 'Inspect the diff, run the verification yourself'
    assert check in section, f'Delegated work lacks {check!r}'


def test_a_claim_handed_on_or_recorded_has_a_row():
    required, _ = _row('Claim handed on or recorded')
    wanted = (
        'a command someone will run',
        'a figure',
        'a fact in a document',
        'The reading that shows it',
        'with the condition it was measured in',
        "a recommendation about existing work cites that work's record",
    )
    assert not _lacks(required, wanted), f'row lacks {_lacks(required, wanted)}'


def test_an_operation_applied_has_a_row():
    required, insufficient = _row('Operation applied')
    assert 'a rebase, merge, upgrade, deploy or data move' in required, required
    assert 'end state read back on each target the request named' in required, required
    assert not _lacks(insufficient, ('success line', 'exit 0')), insufficient


def test_requirements_met_is_checked_against_the_request():
    required, _ = _row('Requirements met')
    assert "against the request in the user's words and the plan" in required, required


def test_a_shipped_artifact_includes_emitted_output():
    required, insufficient = _row('Artifact ships right')
    wanted = ('emitted output', 'SQL, a generated script or plan', 'run once on its real target')
    assert not _lacks(required, wanted), required
    assert 'green suite over a double' in insufficient, insufficient


def test_the_wording_section_moved_to_the_reference():
    body = _flat(_body(VERIFICATION))
    assert 'Wording that signals an unverified claim' not in body, 'section still in the body'
    assert 'Should work' not in body, 'the phrases are still in the body'
    assert POINTER in body, 'the body does not name the reference'
    assert 'wording that signals an unverified claim' in body, 'the pointer does not say so'
    moved = _section(EVIDENCE, WORDING_HEADING)
    assert WORDING_RULE in moved, f'the reference lacks the moved rule: {moved!r}'


def test_the_reference_asks_for_the_command_behind_a_delegated_proof():
    text = _flat(EVIDENCE.read_text(encoding='utf-8'))
    assert PROOF_RULE in text, 'the reference lacks the delegated-proof line'


def test_the_reference_reads_a_tail_pipe_from_a_saved_file():
    text = _flat(EVIDENCE.read_text(encoding='utf-8'))
    assert TAIL_RULE in text, 'the reference lacks the tail-pipe line'


def test_the_bug_fix_rule_is_stated_once():
    boundaries = _section(VERIFICATION, '## Boundaries')
    assert boundaries, 'no Boundaries section'
    assert 'red-green regression test' not in boundaries, 'Boundaries repeats the bug-fix rule'
    rule = _section(VERIFICATION, '## Regression tests are red-green verified')
    wanted = (
        'A bug fix is not done until that test exists',
        'even a one-line fix',
        'test-driven-development cycle not worth loading',
        'agreed with the user, not self-granted',
        'an unverified durability claim, not a smaller scope',
    )
    assert not _lacks(rule, wanted), f'the bug-fix rule lacks {_lacks(rule, wanted)}'


def test_the_displaced_procedures_stay_in_the_body():
    body = _flat(_body(VERIFICATION))
    wanted = (
        "(`$?` is the LAST command's exit code",
        'right after the bare command, never after a pipe; capture output to a file instead',
        'remove the plant **by the inverse edit**',
        'only a byte-precise restore is verifiable',
        '"zero net regression" against a baseline',
        "diff this run's failure set against the baseline's",
        'require an empty difference',
        'by stashing the change and running the suite, or by running it at the base commit',
    )
    assert not _lacks(body, wanted), f'the body lacks {_lacks(body, wanted)}'


def test_brainstorming_step_one_reads_the_source_of_what_the_design_asserts():
    steps = re.split(r'(?m)^(?=\d\. )', _body(BRAINSTORMING))
    first = [s for s in steps if s.startswith('1. ')]
    assert len(first) == 1, f'brainstorming has {len(first)} step 1'
    assert STEP_ONE_SENTENCE in _flat(first[0]), 'step 1 lacks the T296a sentence'


if __name__ == '__main__':
    failures = 0
    for _name, _fn in list(globals().items()):
        if _name.startswith('test_') and callable(_fn):
            try:
                _fn()
            except AssertionError as exc:
                failures += 1
                print(f'FAIL {_name}: {exc}')
    if failures:
        sys.exit(1)
    print('ok: the humblepowers bodies carry their pinned rules')
