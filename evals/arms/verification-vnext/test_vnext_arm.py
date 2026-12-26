"""Gates on the verification-before-completion vNext candidate arm.

Runnable with pytest or `python test_vnext_arm.py`.

The candidate lives under `evals/`, which means the repository's own validators
do not see it: `word_budget.py` globs `plugins/*/skills/*/SKILL.md`,
`validate_plugins.py` resolves references only under the same glob, and
`lint_register.py` scans `plugins/` by default. A candidate body nobody checks
would arrive at its measurement already broken, so this module points those same
three checks at the arm, and adds the two properties that make it a usable
experimental arm rather than merely a valid file: it may not grow the body it is
being compared against, and its description must be byte-identical to the
shipped one, because the contrast under test is the body diff alone.

It also checks whether the arm is stale. A shipped body that is no longer the one
the arm was built from does not fail the suite, since the plugin is free to move;
a README that does not say so does. While the arm is stale its size is not compared
with the shipped body, because that is no longer the body it displaces words from;
the recorded budget still binds it.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ARM = Path(__file__).resolve().parent
REPO = ARM.parents[2]
sys.path.insert(0, str(REPO / 'scripts'))

import lint_register  # noqa: E402
from word_budget import body_word_count  # noqa: E402

CANDIDATE = ARM / 'verification-before-completion' / 'SKILL.md'
SHIPPED = (
    REPO / 'plugins' / 'humblepowers' / 'skills' / 'verification-before-completion' / 'SKILL.md'
)
SHIPPED_KEY = 'plugins/humblepowers/skills/verification-before-completion/SKILL.md'

# Each displaced procedure leaves its bright line in the body and takes only the
# mechanics with it. The pairs are (what must still be IN the body, what must
# have LEFT it for the reference) — a displacement that dropped the bright line
# is a cut, and a displacement that left the mechanics behind is a duplication.
DISPLACEMENTS = [
    ('exit code after a pipe', '$?'),
    ('by the inverse edit', 'byte-precise'),
    ('zero net regression', 'base commit'),
    ('count\nthe files, rows, or cases it saw', 'exits 0'),
]

# The three rows whose obligations (D2 / P1 / N1 + H6) this arm exists to discharge.
CANDIDATE_ROWS = (
    '| A check ran |',
    '| Data output correct |',
    '| Doc/report claim accurate |',
)

# The rows the shipped table gained or widened with no false-positive reading taken. A
# row leaves this list only once it has been measured; rebuilding the arm from the shipped
# body, which puts all of them in the candidate, does not pay the debt. The README's debt
# paragraph holds the same names, so taking a row off takes an edit in both.
ROWS_WITHOUT_A_READING = (
    'Delegated work done',
    'Claim handed on or recorded',
    'Operation applied',
    'Requirements met',
    'Artifact ships right',
)

# Digest of the shipped body this arm was built from (commit 3601096). It moves only
# when the arm is rebuilt from the shipped body.
BUILT_FROM_SHA256 = '6f07a57f1c87bf967a5c5a628c1924783e64a39737eede14a28a70917bbaa68e'
STALE_MARK = '**Stale: rebuild before running.**'


def _text(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def _description(path: Path) -> str:
    return _text(path).split('---', 2)[1]


def _rows(path: Path) -> list[str]:
    """The rows of the claims table, without its header."""
    table = _text(path).split('## What claims require', 1)[1].split('\n## ', 1)[0]
    return [line for line in table.splitlines() if line.startswith('| ')][1:]


def _unnamed(shipped: list[str], built_from: list[str], readme: str) -> list[str]:
    """The claims that owe a reading and that the README does not name in quotes: the
    declared ones, whatever the candidate carries, and any shipped row it does not carry."""
    moved = [r.split('|')[1].split('(')[0].strip() for r in shipped if r not in built_from]
    owed = dict.fromkeys((*ROWS_WITHOUT_A_READING, *moved))
    flat = ' '.join(readme.split())
    return [c for c in owed if f'"{c}"' not in flat]


def _debt_paragraph_rows(readme: str) -> set[str]:
    """The names quoted in the README's paragraph on shipped rows that owe a reading; empty
    when there is no such paragraph."""
    found = re.search(r'(?ms)^- \*\*\w+ rows? already shipped\*\*.*?(?=^- |^\s*$|\Z)', readme)
    return set(re.findall(r'"([^"]+)"', ' '.join(found[0].split()))) if found else set()


def _is_stale() -> bool:
    """The shipped body is no longer the one the arm was built from."""
    body = _text(SHIPPED).split('---', 2)[2]
    return hashlib.sha256(body.encode('utf-8')).hexdigest() != BUILT_FROM_SHA256


def _growth(candidate: int, shipped: int, budget: int, stale: bool) -> list[str]:
    """What the candidate outgrows. The shipped body counts only while the arm is
    built from it; the recorded budget always does."""
    problems = []
    if not stale and candidate > shipped:
        problems.append(f'candidate body {candidate} > shipped {shipped}')
    if candidate > budget:
        problems.append(f'candidate body {candidate} > recorded budget {budget}')
    return problems


def test_candidate_does_not_grow_the_body_it_is_compared_against():
    """Displace, never append. Three rows arrive and the body still shrinks; the
    recorded baseline is not bumped, so the size question never has to be argued. A
    stale arm is held to the recorded baseline alone."""
    candidate = body_word_count(_text(CANDIDATE))
    shipped = body_word_count(_text(SHIPPED))
    baseline = json.loads((REPO / 'scripts' / 'word_budget.json').read_text(encoding='utf-8'))
    problems = _growth(candidate, shipped, baseline[SHIPPED_KEY], _is_stale())
    assert not problems, problems


def test_a_shorter_shipped_body_fails_only_an_arm_built_from_it():
    assert _growth(787, 780, 800, stale=False), 'a current arm may not outgrow the body'
    assert not _growth(787, 780, 800, stale=True), 'a stale arm blocks a shorter body'
    assert _growth(801, 900, 800, stale=True), 'the recorded budget binds a stale arm'


def test_description_is_byte_identical_to_the_shipped_surface():
    """The arm measures a body diff. A description that also moved would make any
    difference in the result unattributable between two changes at once."""
    assert _description(CANDIDATE) == _description(SHIPPED)


def test_every_reference_resolves():
    text = _text(CANDIDATE)
    named = set(re.findall(r'references/([A-Za-z0-9_\-/]+\.md)', text))
    assert named, 'the displacement is the point — a candidate naming no reference is not it'
    missing = [r for r in named if not (CANDIDATE.parent / 'references' / r).is_file()]
    assert not missing, f'dangling reference(s): {missing}'


def test_register_lint_is_clean():
    findings = lint_register.lint_paths([ARM])
    assert not findings, findings


def test_each_displaced_procedure_left_its_bright_line_behind():
    body = _text(CANDIDATE).split('---', 2)[2]
    reference = _text(CANDIDATE.parent / 'references' / 'non-vacuity.md')
    problems = []
    for kept, moved in DISPLACEMENTS:
        if kept.replace('\n', ' ') not in ' '.join(body.split()):
            problems.append(f'bright line dropped from the body: {kept!r}')
        if moved not in reference:
            problems.append(f'procedure never arrived in the reference: {moved!r}')
        if moved in body:
            problems.append(f'procedure still in the body as well as the reference: {moved!r}')
    assert not problems, problems


def test_the_candidate_rows_are_present():
    body = _text(CANDIDATE)
    missing = [r for r in CANDIDATE_ROWS if r not in body]
    assert not missing, f'arm does not carry the rows it exists to test: {missing}'


def test_nothing_leaked_into_the_shipped_skill():
    """V3-V7 ship only once their obligations discharge. This looks for the three
    candidate rows by label; a row the plugin gained on its own is the business of
    test_the_readme_names_each_row_shipped_without_a_reading."""
    shipped = _text(SHIPPED)
    leaked = [r for r in CANDIDATE_ROWS if r in shipped]
    assert not leaked, f'candidate rows are in the shipped body without their proof: {leaked}'
    assert 'references/non-vacuity.md' not in shipped, (
        'the displacement landed in the shipped body before X1 discharged'
    )


def test_the_readme_says_whether_the_arm_is_stale():
    """The contrast is the body diff only while the shipped body is the one the arm
    was built from. The mark is in the README exactly when that has stopped holding."""
    stale = _is_stale()
    marked = STALE_MARK in _text(ARM / 'README.md')
    assert marked == stale, f'arm stale: {stale}; README marks it stale: {marked}'


def test_the_readme_names_each_row_shipped_without_a_reading():
    """A row on a rigid skill owes a false-positive reading, whether it is new or asks
    for more than before. The README names each declared one. The candidate keeps the rows
    it was built from word for word, so a shipped row it does not carry has moved too, and
    the README names it even when nobody declared it."""
    shipped, built_from = _rows(SHIPPED), _rows(CANDIDATE)
    assert set(shipped) & set(built_from), 'the two tables share no row: read wrong?'
    unnamed = _unnamed(shipped, built_from, _text(ARM / 'README.md'))
    assert not unnamed, f'shipped rows the README does not name: {unnamed}'


def test_the_declared_debt_and_the_readme_paragraph_agree():
    """Both ways, so a row leaves the debt only by an edit in each place. An emptied list
    would otherwise pass every test once the arm is rebuilt."""
    declared, written = set(ROWS_WITHOUT_A_READING), _debt_paragraph_rows(_text(ARM / 'README.md'))
    assert declared == written, (
        f'only in the list: {sorted(declared - written)}; '
        f'only in the README paragraph: {sorted(written - declared)}'
    )


def test_a_rebuilt_candidate_still_owes_the_declared_readings():
    """Rebuilt from the shipped body, the candidate carries every shipped row and the
    comparison finds nothing. The declared rows are owed all the same."""
    rebuilt = _rows(SHIPPED)
    assert _unnamed(rebuilt, rebuilt, '') == list(ROWS_WITHOUT_A_READING)


def test_a_new_row_nobody_declared_is_owed_too():
    built_from = _rows(SHIPPED)
    shipped = [*built_from, '| Undeclared claim (an example) | Evidence | Recall |']
    assert 'Undeclared claim' in _unnamed(shipped, built_from, '')


if __name__ == '__main__':
    failures = 0
    for _name, _fn in sorted(globals().items()):
        if _name.startswith('test_') and callable(_fn):
            try:
                _fn()
            except AssertionError as exc:
                failures += 1
                print(f'FAIL {_name}: {exc}')
    if failures:
        sys.exit(1)
    if _is_stale():
        print('note: the arm is stale, so its size was not compared with the shipped body')
    print('ok: vnext candidate arm gates passed')
