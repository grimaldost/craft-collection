"""`plugin_version.py --tree` cases, run through its command line.

Contract under test: the checkout-currency line answers a question about git, so it is
printed for any `--tree`, also when the tree holds no manifest for the plugin. The version
still cannot be attributed there: the run exits 1 and prints no Tool/version line that
would read as agreement.

Stdlib-runnable: `python test_plugin_version_tree.py`.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'plugin_version.py'
CURRENCY = 'checkout currency'


def run(tree: Path, manifests: dict[str, dict]) -> tuple[int, str, str]:
    """(exit code, stdout, stderr) for the installed plugin `demo` 1.2.3 and a tree that
    holds `manifests`, by folder."""
    for folder, data in manifests.items():
        target = tree / folder / '.claude-plugin'
        target.mkdir(parents=True)
        (target / 'plugin.json').write_text(json.dumps(data), encoding='utf-8')
    registry = tree.parent / 'installed_plugins.json'
    record = {'scope': 'user', 'installPath': '/cache/market/demo/1.2.3', 'version': '1.2.3'}
    registry.write_text(json.dumps({'plugins': {'demo@market': [record]}}), encoding='utf-8')
    proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(SCRIPT), 'demo', '--registry', str(registry), '--tree', str(tree)],
        capture_output=True,
        encoding='utf-8',
        timeout=60,
    )
    return proc.returncode, proc.stdout, proc.stderr


def trees(*cases: dict[str, dict]):
    for manifests in cases:
        with tempfile.TemporaryDirectory() as td:
            tree = Path(td) / 'repo'
            tree.mkdir()
            yield manifests, *run(tree, manifests)


UNRESOLVED = (
    {},
    {'.': {'name': 'other', 'version': '1.2.3'}},
    {'packages/demo': {'name': 'demo', 'version': '1.2.3'}},
)


def test_a_tree_with_no_manifest_still_gets_its_currency_line():
    without = [m for m, _, out, err in trees(*UNRESOLVED) if CURRENCY not in out + err]
    assert not without, f'no currency line for the trees that hold {without}'


def test_a_tree_with_no_manifest_attributes_no_version():
    for manifests, code, out, err in trees(*UNRESOLVED):
        assert code == 1, f'{manifests}\n{out}{err}'
        assert 'Tool/version' not in out, f'{manifests}\n{out}'
        assert 'plugin.json' in err, f'{manifests}\n{err}'


def test_a_tree_with_its_manifest_gets_both_lines():
    demo = {'name': 'demo', 'version': '1.2.3'}
    for manifests, code, out, err in trees({'.': demo}, {'plugins/demo': demo}):
        assert code == 0, f'{manifests}\n{out}{err}'
        assert 'Tool/version' in out, f'{manifests}\n{out}'
        assert CURRENCY in out, f'{manifests}\n{out}'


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
    print(f'ok: {len(cases)} --tree cases')
