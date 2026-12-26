#!/usr/bin/env python3
"""Self-contained checks for scripts/gen_agents_md.py (no pytest required)."""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))

import gen_agents_md  # noqa: E402

_BLOCK = re.compile(
    r'^<!-- keel:vocabulary begin digest=[0-9a-f]{12} -->\n'
    r'(?:(?!<!-- keel:vocabulary).*\n)+?'
    r'<!-- keel:vocabulary end -->$',
    re.MULTILINE,
)


def test_vocabulary_block() -> None:
    """The index carries keel's vocabulary block once, at the end of the preamble, under a line
    that keeps it to this repository: other projects are pointed at this index too.
    """
    committed = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
    for label, text in (('rendered', gen_agents_md.render()), ('committed', committed)):
        found = _BLOCK.findall(text)
        assert len(found) == 1, f'{label} index: expected one vocabulary block, found {len(found)}'
        assert text.count('<!-- keel:vocabulary') == 2, f'{label} index: stray vocabulary marker'
        preamble = text.split('\n## ', 1)[0]
        assert preamble.rstrip().endswith(found[0]), (
            f'{label} index: the preamble does not end with the block'
        )
        above = preamble.rstrip().removesuffix(found[0]).rstrip().splitlines()[-1]
        assert 'work in this repository only' in above, (
            f'{label} index: the line above the block does not say where it holds: {above!r}'
        )


def test_vocabulary_block_text_matches_its_digest() -> None:
    """A block edited by hand fails here, without keel installed.

    keel's rule (`compute_digest` and `render_block` in its `vocabulary.py`): the digest is the
    sha256 of the compact, key-sorted JSON of the noun names and the rule, and the marker holds
    its first 12 digits. The last line is outside the digest, so it is compared as written.
    Not caught: a block that is whole but older than what `keel vocabulary` prints today.
    """
    begin, nouns, *rule, pointer, _end = _BLOCK.findall(gen_agents_md.PREAMBLE)[0].split('\n')
    names = re.fullmatch(r'Work-unit nouns: (.+)\.', nouns)
    assert names, f'the noun line does not read as keel writes it: {nouns!r}'
    payload = json.dumps(
        {'nouns': names[1].split(', '), 'rule': '\n'.join(rule)},
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=False,
    )
    digest = hashlib.sha256(payload.encode('utf-8')).hexdigest()[:12]
    assert f'digest={digest} ' in begin, f'block text hashes to {digest}, its marker says: {begin}'
    assert pointer == 'Senses, allowed terms and sources: run `keel vocabulary`.', pointer


def main() -> int:
    text = gen_agents_md.render()

    # Determinism: two renders are byte-identical.
    assert text == gen_agents_md.render(), 'render is not deterministic'

    # Banner names the generator and forbids hand edits.
    first = text.splitlines()[0]
    assert 'GENERATED' in first and 'gen_agents_md.py' in first, 'banner missing/incomplete'

    # Population: every SKILL.md, command, and output style is listed with its path.
    skills = sorted(ROOT.glob('plugins/*/skills/*/SKILL.md'))
    assert len(skills) == 24, f'expected 24 skills in the tree, found {len(skills)}'
    for md in (
        skills
        + sorted(ROOT.glob('plugins/*/commands/*.md'))
        + sorted(ROOT.glob('plugins/*/output-styles/*.md'))
    ):
        rel = md.relative_to(ROOT).as_posix()
        assert f'(`{rel}`)' in text, f'{rel} missing from the index'

    # Every entry line carries a non-empty description (no bare "— (" collapse).
    for line in text.splitlines():
        if line.startswith('- **'):
            assert '— (' not in line, f'entry with empty description: {line[:60]}'

    # Byte hygiene: no trailing whitespace; exactly one trailing newline.
    assert all(line == line.rstrip() for line in text.splitlines()), 'trailing whitespace'
    assert text.endswith('\n') and not text.endswith('\n\n'), 'must end with exactly one newline'

    # --check agrees with the committed file (freshness gate contract).
    committed = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
    assert committed == text, 'committed AGENTS.md is stale — regenerate'

    # The GATE half, made to fail on purpose. Everything above asserts the
    # generator renders correctly; nothing asserted that `--check` REJECTS a
    # stale file, so the one branch that blocks a commit had no red proof and
    # could have returned 0 unconditionally without a test noticing.
    real_output = gen_agents_md.OUTPUT
    with tempfile.TemporaryDirectory() as d:
        stale = Path(d) / 'AGENTS.md'
        stale.write_text('# AGENTS\n\nnot the generated index\n', encoding='utf-8')
        gen_agents_md.OUTPUT = stale
        try:
            assert gen_agents_md.main(['--check']) == 1, '--check passed over a stale AGENTS.md'
            # a missing file is stale too, not an empty pass
            stale.unlink()
            assert gen_agents_md.main(['--check']) == 1, '--check passed with no AGENTS.md at all'
        finally:
            gen_agents_md.OUTPUT = real_output
    assert gen_agents_md.main(['--check']) == 0, '--check rejected the real, fresh AGENTS.md'

    print('ok: gen_agents_md determinism, population, hygiene, freshness, stale-rejection')
    return 0


if __name__ == '__main__':
    test_vocabulary_block()
    test_vocabulary_block_text_matches_its_digest()
    sys.exit(main())
