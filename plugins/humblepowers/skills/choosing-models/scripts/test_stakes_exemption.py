#!/usr/bin/env python3
"""Docs-truth checks for the stakes exemption in SKILL.md (no pytest required).

"Where the decision is taken" says batches are scored, and the context modifiers
say review and design judgment route by stakes, not by implementation score. An
agent in such a role, or one whose tier a declared default pins, has no score to
give, so the section carries one bullet saying it is not scored and records role,
tier and reason instead. The rule is per agent: in a mixed batch the implementers
are still scored. Every file read here sits under this skill's directory.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / 'SKILL.md'
SECTION = '## Where the decision is taken'
ROLE = re.compile(r'\b(review|verif|refut|design judg)', re.IGNORECASE)


def section(path: Path = SKILL) -> str:
    text = path.read_text(encoding='utf-8')
    assert SECTION in text, f'no {SECTION!r} section'
    return text.split(SECTION, 1)[1].split('\n## ', 1)[0]


def bullets(text: str) -> list[str]:
    """Each top-level bullet of the section, its wrapped lines joined by one space."""
    return [' '.join(b.split()) for b in re.split(r'^- ', text, flags=re.M)[1:]]


def exempt_bullet(found: list[str]) -> str:
    hits = [b for b in found if 'not scored' in b.lower()]
    assert len(hits) == 1, f'expected one bullet saying "not scored", found {len(hits)}'
    return hits[0]


def test_one_bullet_exempts_agents_routed_by_stakes():
    found = bullets(section())
    bullet = exempt_bullet(found).lower()
    assert 'per agent' in bullet, 'the exemption does not say it is per agent'
    assert 'per batch' not in bullet, 'the exemption is worded per batch'
    assert ROLE.search(bullet), 'no review, verify, refute or design-judgment role'
    assert 'declared default' in bullet, 'no agent whose tier a declared default pins'
    for word in ('role', 'tier', 'reason'):
        assert re.search(rf'\b{word}\b', bullet), f'the record does not name {word!r}'


def test_the_exemption_follows_the_batch_rule():
    found = bullets(section())
    batch = next(i for i, b in enumerate(found) if b.startswith('**Score batches'))
    assert found.index(exempt_bullet(found)) == batch + 1, 'exemption not after Score batches'


def test_no_blanket_exemption():
    flat = ' '.join(section().split()).lower()
    assert 'every agent' not in flat, 'the section says "every agent"'


def main() -> int:
    test_one_bullet_exempts_agents_routed_by_stakes()
    test_the_exemption_follows_the_batch_rule()
    test_no_blanket_exemption()
    print('ok: stakes_exemption')
    return 0


if __name__ == '__main__':
    sys.exit(main())
