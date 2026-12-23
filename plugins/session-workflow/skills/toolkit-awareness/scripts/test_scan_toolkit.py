"""Tests for scan_toolkit.

Runnable with pytest OR directly: `python test_scan_toolkit.py` (no pytest
dependency required, so the script ships self-verifiable).
"""

from __future__ import annotations

import contextlib
import os
import shutil
import tempfile
from collections.abc import Callable, Iterator
from pathlib import Path

from scan_toolkit import (
    _enumerate_plugin_components,
    _merge_skew,
    _plugins_from_json,
    _read_frontmatter,
    _source_manifest_version,
)
from scan_toolkit import scan as _scan


@contextlib.contextmanager
def _no_claude_cli() -> Iterator[str]:
    """PATH holds only an empty folder for the block, so the scan's `claude plugin ...` calls
    find no CLI and take their CLI-absent branch, as on a CI runner: no test starts the
    real `claude`, and none depends on what the person running the suite has installed.
    Yields the folder."""
    with tempfile.TemporaryDirectory() as empty:
        prior = os.environ.get('PATH')
        os.environ['PATH'] = empty
        try:
            assert shutil.which('claude') is None, shutil.which('claude')
            yield empty
        finally:
            if prior is None:
                os.environ.pop('PATH', None)
            else:
                os.environ['PATH'] = prior


def scan(roots: list[Path]) -> dict[str, list[dict]]:
    """`scan_toolkit.scan` with no `claude` CLI on PATH (`_no_claude_cli`)."""
    with _no_claude_cli():
        return _scan(roots)


def _make_tree(root: Path) -> None:
    (root / '.claude/skills/foo').mkdir(parents=True)
    (root / '.claude/skills/foo/SKILL.md').write_text(
        '---\nname: foo\ndescription: Does the foo thing for tests.\n---\nbody\n',
        encoding='utf-8',
    )
    (root / '.claude/commands').mkdir(parents=True)
    (root / '.claude/commands/bar.md').write_text('# bar\n', encoding='utf-8')
    (root / '.claude/agents').mkdir(parents=True)
    (root / '.claude/agents/baz.md').write_text('---\nname: baz\n---\n', encoding='utf-8')
    (root / '.claude/hooks').mkdir(parents=True)
    (root / '.claude/hooks/hook.py').write_text('# hook\n', encoding='utf-8')


def test_scan_enumerates_components():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        _make_tree(root)
        out = scan([root])
        assert 'foo' in {s['name'] for s in out['skills']}
        assert any('foo thing' in s['description'] for s in out['skills'])
        assert 'bar' in {c['name'] for c in out['commands']}
        assert 'baz' in {a['name'] for a in out['agents']}
        assert 'hook.py' in {h['name'] for h in out['hooks']}


SAME_TREE = 'two roots are the same config tree (for example, cwd is the home directory); it was scanned once'


def _own(out: dict, kind: str) -> list[str]:
    return sorted(i['name'] for i in out[kind] if 'plugin' not in i)


def test_scan_counts_a_repeated_root_once():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        _make_tree(root)
        out = scan([root, root])
        for kind, name in (
            ('skills', 'foo'),
            ('commands', 'bar'),
            ('agents', 'baz'),
            ('hooks', 'hook.py'),
        ):
            assert _own(out, kind) == [name], (kind, _own(out, kind))
        assert SAME_TREE in out['_caveats'], out['_caveats']
        # A different spelling of the same directory is the same tree.
        out2 = scan([root, root / '.' / '..' / root.name])
        assert _own(out2, 'skills') == ['foo'], _own(out2, 'skills')
        assert SAME_TREE in out2['_caveats'], out2['_caveats']


def test_scan_single_and_distinct_roots_are_unchanged():
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        ra, rb = Path(a), Path(b)
        _make_tree(ra)
        _make_tree(rb)
        one = scan([ra])
        assert _own(one, 'skills') == ['foo']
        assert SAME_TREE not in one['_caveats'], one['_caveats']
        two = scan([ra, rb])
        assert _own(two, 'skills') == ['foo', 'foo'], _own(two, 'skills')
        assert SAME_TREE not in two['_caveats'], two['_caveats']


def test_frontmatter_quotes_stripped():
    # A YAML-quoted name/description must not render with literal quotes in the
    # inventory. A matched surrounding pair is stripped and \" unescaped; the
    # single-quoted style unescapes '' to '.
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        sk = root / '.claude/skills/q'
        sk.mkdir(parents=True)
        (sk / 'SKILL.md').write_text(
            '---\nname: "q"\ndescription: "Says \\"hi\\" politely."\n---\nbody\n',
            encoding='utf-8',
        )
        sk2 = root / '.claude/skills/r'
        sk2.mkdir(parents=True)
        (sk2 / 'SKILL.md').write_text(
            "---\nname: 'r'\ndescription: 'It''s quoted.'\n---\nbody\n",
            encoding='utf-8',
        )
        out = scan([root])
    skills = {s['name']: s for s in out['skills'] if 'plugin' not in s}
    assert 'q' in skills and 'r' in skills, sorted(skills)
    assert skills['q']['description'] == 'Says "hi" politely.'
    assert skills['r']['description'] == "It's quoted."


def test_missing_dirs_do_not_raise():
    with tempfile.TemporaryDirectory() as d:
        out = scan([Path(d)])  # no .claude at all
        # The .claude-dir scan contributes nothing (those items are untagged); any items
        # present come from installed plugins (tagged with a `plugin` key), which are
        # CLI-sourced and environment-dependent, so we don't assert on their count.
        for kind in ('skills', 'commands', 'agents', 'hooks'):
            assert [it for it in out[kind] if 'plugin' not in it] == []
        assert 'plugins' in out  # CLI-sourced, environment-dependent — just present


def test_plugins_from_json_uses_id_and_hides_enabled():
    # `claude plugin list --json` returns id-keyed objects with no name; derive the
    # name from id and never leak the raw `enabled` bool into the label.
    rows = _plugins_from_json(
        [
            {
                'id': 'engineering-discipline@craft-collection',
                'version': '0.1.0',
                'enabled': True,
            },
            {
                'id': 'example-tool@example-marketplace',
                'version': '0.3.0',
                'enabled': False,
            },
        ]
    )
    assert rows[0]['name'] == 'engineering-discipline (0.1.0)'  # not '? (0.1.0, True)'
    assert rows[1]['name'] == 'example-tool (0.3.0, disabled)'
    assert all('?' not in r['name'] and 'True' not in r['name'] for r in rows)


def _make_plugin(install_path: Path) -> None:
    """A fake installed plugin's on-disk layout under its installPath: a skill, a
    command, an agent, and a hooks.json — the components `claude plugin list` points
    at via installPath but never enumerates itself."""
    (install_path / 'skills/foo').mkdir(parents=True)
    (install_path / 'skills/foo/SKILL.md').write_text(
        '---\nname: foo\ndescription: The plugin foo skill.\n---\nbody\n',
        encoding='utf-8',
    )
    (install_path / 'commands').mkdir(parents=True)
    (install_path / 'commands/pcmd.md').write_text('# pcmd\n', encoding='utf-8')
    (install_path / 'agents').mkdir(parents=True)
    (install_path / 'agents/pagent.md').write_text('---\nname: pagent\n---\n', encoding='utf-8')
    (install_path / 'hooks').mkdir(parents=True)
    (install_path / 'hooks/hooks.json').write_text(
        '{"hooks": {"SessionStart": [{"hooks": [{"type": "command"}]}]}}',
        encoding='utf-8',
    )


def test_enumerate_plugin_components_walks_install_path():
    # The core regression: a plugin's installPath must be walked so its skills,
    # commands, agents, and hooks are surfaced (not the blind SKILLS(2)/HOOKS(0)).
    with tempfile.TemporaryDirectory() as d:
        ip = Path(d) / 'plug'
        _make_plugin(ip)
        comps = _enumerate_plugin_components('myplugin', str(ip))
        assert 'foo' in {s['name'] for s in comps['skills']}
        assert all(s['plugin'] == 'myplugin' for s in comps['skills'])
        assert 'pcmd' in {c['name'] for c in comps['commands']}
        assert 'pagent' in {a['name'] for a in comps['agents']}
        # hooks.json events are enumerated (SessionStart), not left at 0
        assert any('SessionStart' in h['name'] for h in comps['hooks'])
        assert all(h['plugin'] == 'myplugin' for h in comps['hooks'])


def test_enumerate_plugin_components_missing_path_is_empty():
    # An installPath that does not resolve yields empty lists, never raises.
    comps = _enumerate_plugin_components('gone', str(Path('does') / 'not' / 'exist'))
    assert comps == {'skills': [], 'commands': [], 'agents': [], 'hooks': []}
    assert _enumerate_plugin_components('none', None) == {
        'skills': [],
        'commands': [],
        'agents': [],
        'hooks': [],
    }


def _make_marketplace(root: Path, plugin: str, version: str) -> Path:
    """A fake marketplace source tree: `.claude-plugin/marketplace.json` declaring
    one plugin whose manifest carries `version` — the shape `claude plugin
    marketplace list` points at via installLocation."""
    import json

    mp = root / 'market'
    (mp / '.claude-plugin').mkdir(parents=True)
    (mp / '.claude-plugin' / 'marketplace.json').write_text(
        json.dumps(
            {'name': 'market', 'plugins': [{'name': plugin, 'source': f'./plugins/{plugin}'}]}
        ),
        encoding='utf-8',
    )
    man = mp / 'plugins' / plugin / '.claude-plugin'
    man.mkdir(parents=True)
    (man / 'plugin.json').write_text(
        json.dumps({'name': plugin, 'version': version}), encoding='utf-8'
    )
    return mp


def test_plugins_from_json_exposes_version_and_marketplace():
    # The skew check needs the raw version and the marketplace half of the id as
    # structured fields, not just baked into the display name.
    rows = _plugins_from_json([{'id': 'plug@market', 'version': '0.1.0', 'enabled': True}])
    assert rows[0]['version'] == '0.1.0'
    assert rows[0]['marketplace'] == 'market'


def test_source_manifest_version_via_marketplace_json():
    with tempfile.TemporaryDirectory() as d:
        mp = _make_marketplace(Path(d), 'plug', '0.2.0')
        assert _source_manifest_version(mp, 'plug') == '0.2.0'


def test_source_manifest_version_fallback_layout():
    # Without a marketplace.json, the conventional plugins/<name>/ layout still resolves.
    with tempfile.TemporaryDirectory() as d:
        mp = _make_marketplace(Path(d), 'plug', '0.3.0')
        (mp / '.claude-plugin' / 'marketplace.json').unlink()
        assert _source_manifest_version(mp, 'plug') == '0.3.0'


def test_source_manifest_version_missing_is_none():
    with tempfile.TemporaryDirectory() as d:
        assert _source_manifest_version(Path(d) / 'nope', 'plug') is None


def test_merge_skew_annotates_stale_install():
    # Installed 0.1.0 vs marketplace source 0.2.0: the row gains a structured
    # source_version, a visible name suffix, and the scan a caveat line — the
    # invisible-skew footgun (a stale install once hid an entire skill).
    rows = _plugins_from_json([{'id': 'plug@market', 'version': '0.1.0', 'enabled': True}])
    with tempfile.TemporaryDirectory() as d:
        mp = _make_marketplace(Path(d), 'plug', '0.2.0')
        caveats = _merge_skew(rows, {'market': str(mp)})
    assert rows[0]['source_version'] == '0.2.0'
    assert 'source 0.2.0' in rows[0]['name']
    assert caveats and 'plug' in caveats[0] and '0.2.0' in caveats[0]


def test_merge_skew_equal_or_unknown_is_silent():
    # A matching version or an unresolvable marketplace produces no annotation and
    # no caveat — absence of evidence is not skew.
    rows = _plugins_from_json(
        [
            {'id': 'same@market', 'version': '0.2.0', 'enabled': True},
            {'id': 'ghost@nowhere', 'version': '0.1.0', 'enabled': True},
        ]
    )
    with tempfile.TemporaryDirectory() as d:
        mp = _make_marketplace(Path(d), 'same', '0.2.0')
        caveats = _merge_skew(rows, {'market': str(mp)})
    assert caveats == []
    assert all('source_version' not in r for r in rows)
    assert 'source' not in rows[0]['name']


def test_multiple_installed_copies_are_named_in_the_ordinary_scan():
    # Nine reports: several versions of one plugin coexist in the cache and the
    # oldest can be the one serving. The version skew this scan already reports is
    # installed-vs-SOURCE, which reads clean while two installed copies sit side by
    # side. The inventory is what a session reads at the start; an on-demand
    # command is not.
    from scan_toolkit import _multi_copy_caveats

    with tempfile.TemporaryDirectory() as d:
        base = Path(d) / 'cache' / 'craft-collection' / 'session-workflow'
        for v in ('0.21.0', '0.23.1', '0.23.2'):
            (base / v).mkdir(parents=True)
        rows = [
            {
                'plugin': 'session-workflow',
                'version': '0.23.2',
                'installPath': str(base / '0.23.2'),
            }
        ]
        caveats = _multi_copy_caveats(rows)
    assert len(caveats) == 1
    assert 'session-workflow' in caveats[0]
    assert '0.21.0' in caveats[0]
    assert caveats[0].isascii()


def test_a_single_copy_or_an_unresolvable_path_produces_no_caveat():
    # Absence of evidence is not skew, the same reading the installed-vs-source
    # caveat already takes: a lone copy and a checkout install both say nothing.
    from scan_toolkit import _multi_copy_caveats

    with tempfile.TemporaryDirectory() as d:
        base = Path(d) / 'cache' / 'craft-collection' / 'humblepowers'
        (base / '0.14.0').mkdir(parents=True)
        (Path(d) / 'checkout' / 'plugins' / 'humblepowers').mkdir(parents=True)
        (Path(d) / 'checkout' / 'plugins' / 'session-workflow').mkdir(parents=True)
        assert (
            _multi_copy_caveats(
                [
                    {
                        'plugin': 'humblepowers',
                        'version': '0.14.0',
                        'installPath': str(base / '0.14.0'),
                    }
                ]
            )
            == []
        )
        # a --plugin-dir checkout: the parent holds sibling PLUGINS, not versions
        assert (
            _multi_copy_caveats(
                [
                    {
                        'plugin': 'humblepowers',
                        'version': '0.14.0',
                        'installPath': str(Path(d) / 'checkout' / 'plugins' / 'humblepowers'),
                    }
                ]
            )
            == []
        )
        assert _multi_copy_caveats([{'plugin': 'x', 'version': '1.0.0'}]) == []


def test_read_frontmatter_handles_folded_scalar():
    # A `description: >` folded block must be captured in full, not truncated to ">".
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'SKILL.md'
        p.write_text(
            '---\nname: folded\ndescription: >\n  First line of the\n'
            '  folded description.\nuser-invocable: true\n---\nbody\n',
            encoding='utf-8',
        )
        fm = _read_frontmatter(p)
        assert fm['name'] == 'folded'
        assert fm['description'] == 'First line of the folded description.'
        assert fm['user-invocable'] == 'true'


def test_utf8_stdout_survives_cp1252_pipe():
    # Piped Windows stdout defaults to cp1252: an em-dash used to come out as a
    # cp1252 byte (mojibake in UTF-8 terminals) and a '→' crashed the script
    # outright (uncaught UnicodeEncodeError, exit 1). The script must emit UTF-8
    # regardless of the platform default; PYTHONIOENCODING reproduces the
    # cp1252 pipe on any platform.
    import os
    import subprocess
    import sys

    script = Path(__file__).resolve().parent / 'scan_toolkit.py'
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        sk = root / '.claude' / 'skills' / 'uni'
        sk.mkdir(parents=True)
        (sk / 'SKILL.md').write_text(
            '---\nname: uni\ndescription: setas — e → aqui.\n---\nbody\n',
            encoding='utf-8',
        )
        # No `claude` on the child's PATH: the UTF-8 text comes from the skill file above, and
        # the CLI's absence is a branch the script already takes, so the real CLI is never
        # started and the output does not depend on the plugins installed here.
        with _no_claude_cli():
            env = dict(os.environ)
            env['PYTHONIOENCODING'] = 'cp1252'
            proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
                [sys.executable, str(script), '--root', str(root)],
                capture_output=True,
                env=env,
                cwd=root,
                timeout=120,
            )
    assert proc.returncode == 0, proc.stderr.decode('utf-8', 'replace')
    assert '→'.encode() in proc.stdout
    assert '—'.encode() in proc.stdout


def _git(*args: str, cwd: Path, config: Path) -> None:
    """A git child kept from the person's own git configuration: `config` (an empty scratch
    file) is its global configuration, the system one is not read, and it never prompts
    or asks a credential manager. A global `commit.gpgsign` or credential helper would
    otherwise sign these commits or query a keyring."""
    import subprocess

    from scan_toolkit import _git_env

    env = _git_env()  # a hook's GIT_DIR would aim these at the outer repo
    env.update(
        GIT_CONFIG_GLOBAL=str(config),
        GIT_CONFIG_NOSYSTEM='1',
        GIT_TERMINAL_PROMPT='0',
        GCM_INTERACTIVE='never',
    )
    subprocess.run(  # noqa: S603 - fixed argv, no shell
        ['git', *args],  # noqa: S607 - git resolved from PATH
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        encoding='utf-8',
        timeout=60,  # a hang guard only
        env=env,
    )


@contextlib.contextmanager
def _git_world(base: Path) -> Iterator[Callable[..., None]]:
    """A `_git` bound to an empty scratch global configuration under `base`, for the block;
    and, for the git children the scanner itself starts (`_source_behind_upstream`, whose
    `_git_env` drops every GIT_* variable), a home folder that holds no git configuration
    (HOME, USERPROFILE, XDG_CONFIG_HOME) and GCM_INTERACTIVE=never."""
    home = base / 'home'
    home.mkdir()
    config = home / '.gitconfig'
    config.write_text('', encoding='utf-8')
    names = ('HOME', 'USERPROFILE', 'XDG_CONFIG_HOME', 'GCM_INTERACTIVE')
    prior = {name: os.environ.get(name) for name in names}
    os.environ.update(HOME=str(home), USERPROFILE=str(home), XDG_CONFIG_HOME=str(home / '.config'))
    os.environ['GCM_INTERACTIVE'] = 'never'
    try:

        def git(*args: str, cwd: Path) -> None:
            _git(*args, cwd=cwd, config=config)

        yield git
    finally:
        for name, value in prior.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def test_source_behind_upstream_counts_fetched_not_merged():
    # The skew below _merge_skew's reach: installed == source reads "no skew"
    # while BOTH trail the remote (a 13-commits-behind main once nearly re-ran a
    # whole audit). Build origin + clone, advance origin, fetch in the clone
    # without merging — the checkout is measurably behind its fetched upstream.
    import shutil

    from scan_toolkit import _source_behind_upstream, _stale_checkout_caveats

    if not shutil.which('git'):
        print('skip: git unavailable, behind-upstream test not run')
        return
    with tempfile.TemporaryDirectory() as d, _git_world(Path(d)) as git:
        base = Path(d)
        origin, work, src = base / 'origin.git', base / 'work', base / 'src'
        ident = ('-c', 'user.email=t@t', '-c', 'user.name=t')
        git('init', '--bare', '-b', 'main', str(origin), cwd=base)
        git('init', '-b', 'main', str(work), cwd=base)
        git(*ident, 'commit', '--allow-empty', '-m', 'c1', cwd=work)
        git('remote', 'add', 'origin', str(origin), cwd=work)
        git('push', '-q', 'origin', 'main', cwd=work)
        git('clone', '-q', str(origin), str(src), cwd=base)
        assert _source_behind_upstream(src) == 0  # freshly cloned: up to date
        git(*ident, 'commit', '--allow-empty', '-m', 'c2', cwd=work)
        git(*ident, 'commit', '--allow-empty', '-m', 'c3', cwd=work)
        git('push', '-q', 'origin', 'main', cwd=work)
        git('fetch', '-q', cwd=src)
        assert _source_behind_upstream(src) == 2
        caveats = _stale_checkout_caveats({'market': str(src)})
        assert len(caveats) == 1
        assert '2 commit(s) behind' in caveats[0]
        assert 'market' in caveats[0]


def test_source_behind_upstream_ignores_inherited_git_dir():
    # Regression: under a git hook (pre-push runs the suite) git exports GIT_DIR,
    # which takes precedence over `-C` -- every child git then answers about the
    # OUTER repo. The whole suite failed only inside `git push`, and the staleness
    # check silently read the wrong checkout. Fails without _git_env().
    import os
    import shutil

    from scan_toolkit import _source_behind_upstream

    if not shutil.which('git'):
        print('skip: git unavailable, inherited-GIT_DIR test not run')
        return
    with tempfile.TemporaryDirectory() as d, _git_world(Path(d)) as git:
        base = Path(d)
        origin, work, src = base / 'origin.git', base / 'work', base / 'src'
        ident = ('-c', 'user.email=t@t', '-c', 'user.name=t')
        git('init', '--bare', '-b', 'main', str(origin), cwd=base)
        git('init', '-b', 'main', str(work), cwd=base)
        git(*ident, 'commit', '--allow-empty', '-m', 'c1', cwd=work)
        git('remote', 'add', 'origin', str(origin), cwd=work)
        git('push', '-q', 'origin', 'main', cwd=work)
        git('clone', '-q', str(origin), str(src), cwd=base)
        git(*ident, 'commit', '--allow-empty', '-m', 'c2', cwd=work)
        git('push', '-q', 'origin', 'main', cwd=work)
        git('fetch', '-q', cwd=src)

        prior = os.environ.get('GIT_DIR')
        os.environ['GIT_DIR'] = str(work / '.git')  # what a hook leaks in
        try:
            assert _source_behind_upstream(src) == 1
        finally:
            if prior is None:
                os.environ.pop('GIT_DIR', None)
            else:
                os.environ['GIT_DIR'] = prior


def test_source_behind_upstream_none_without_repo_or_upstream():
    # A non-repo location (or one with no upstream) yields None and no caveat —
    # absence of evidence is not staleness.
    from scan_toolkit import _source_behind_upstream, _stale_checkout_caveats

    with tempfile.TemporaryDirectory() as d:
        assert _source_behind_upstream(Path(d)) is None
        assert _stale_checkout_caveats({'m': d}) == []


# --- (a) skill-list skew: source has a skill the install lacks -----------------


def _make_skill_source(base: Path, plugin: str, skills: tuple[str, ...]) -> Path:
    """A marketplace source tree whose plugin dir carries the named skill subdirs
    (each with a SKILL.md) — the shape the skill-list diff compares against."""
    import json

    mp = base / 'market'
    (mp / '.claude-plugin').mkdir(parents=True)
    (mp / '.claude-plugin' / 'marketplace.json').write_text(
        json.dumps(
            {'name': 'market', 'plugins': [{'name': plugin, 'source': f'./plugins/{plugin}'}]}
        ),
        encoding='utf-8',
    )
    src = mp / 'plugins' / plugin
    (src / '.claude-plugin').mkdir(parents=True)
    (src / '.claude-plugin' / 'plugin.json').write_text(
        json.dumps({'name': plugin, 'version': '0.1.0'}), encoding='utf-8'
    )
    for sk in skills:
        (src / 'skills' / sk).mkdir(parents=True)
        (src / 'skills' / sk / 'SKILL.md').write_text(f'---\nname: {sk}\n---\n', encoding='utf-8')
    return mp


def _make_install(base: Path, skills: tuple[str, ...]) -> Path:
    install = base / 'install'
    for sk in skills:
        (install / 'skills' / sk).mkdir(parents=True)
        (install / 'skills' / sk / 'SKILL.md').write_text(
            f'---\nname: {sk}\n---\n', encoding='utf-8'
        )
    return install


def test_skill_list_skew_flags_missing_skill():
    # Source has alpha+beta, the installed copy only alpha: one caveat naming the
    # plugin and the missing skill(s). Extra-in-installed is never flagged.
    from scan_toolkit import _skill_list_skew

    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        mp = _make_skill_source(base, 'plug', ('alpha', 'beta'))
        install = _make_install(base, ('alpha',))
        rows = [
            {
                'plugin': 'plug',
                'marketplace': 'market',
                'installPath': str(install),
                'version': '0.1.0',
                'name': 'plug (0.1.0)',
            }
        ]
        caveats = _skill_list_skew(rows, {'market': str(mp)})
    assert len(caveats) == 1
    assert 'installed copy lags repo' in caveats[0]
    assert 'plug' in caveats[0]
    assert 'missing skills: beta' in caveats[0]
    assert 'claude plugin update plug' in caveats[0]


def test_skill_list_skew_silent_when_complete_or_unresolvable():
    # Install has every source skill -> no caveat; a row whose marketplace does
    # not resolve is compared against nothing -> no false skew.
    from scan_toolkit import _skill_list_skew

    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        mp = _make_skill_source(base, 'plug', ('alpha',))
        install = _make_install(base, ('alpha',))
        complete_row = {
            'plugin': 'plug',
            'marketplace': 'market',
            'installPath': str(install),
            'version': '0.1.0',
            'name': 'plug (0.1.0)',
        }
        unresolvable_row = {
            'plugin': 'ghost',
            'marketplace': 'nowhere',
            'installPath': str(install),
            'version': '0.1.0',
            'name': 'ghost (0.1.0)',
        }
        caveats = _skill_list_skew([complete_row, unresolvable_row], {'market': str(mp)})
    assert caveats == []


# --- (c) serving-snapshot check: transcript diff vs installed hooks.json --------


def _make_plugin_hooks(install_path: Path, command: str, args: list[str]) -> None:
    import json

    (install_path / 'hooks').mkdir(parents=True)
    (install_path / 'hooks' / 'hooks.json').write_text(
        json.dumps(
            {
                'hooks': {
                    'SessionStart': [
                        {'hooks': [{'type': 'command', 'command': command, 'args': args}]}
                    ]
                }
            }
        ),
        encoding='utf-8',
    )


_UV_ARGS = ['run', '--no-project', '--', 'python', '${CLAUDE_PLUGIN_ROOT}/x.py', '--session-start']
_UV_JOINED = 'uv ' + ' '.join(_UV_ARGS)
_BARE_JOINED = 'python ${CLAUDE_PLUGIN_ROOT}/x.py --session-start'


def test_serving_snapshot_matched_is_silent():
    from scan_toolkit import _serving_snapshot_caveats

    with tempfile.TemporaryDirectory() as d:
        ip = Path(d) / 'plug'
        _make_plugin_hooks(ip, 'uv', _UV_ARGS)
        caveats = _serving_snapshot_caveats([_UV_JOINED], [str(ip)])
    assert caveats == []


def test_serving_snapshot_frozen_bare_python_flags_caveat():
    # The desktop-app freeze signature: the transcript records a bare-python hook
    # command that no installed (uv-style) hooks.json produces -> one caveat.
    from scan_toolkit import _serving_snapshot_caveats

    with tempfile.TemporaryDirectory() as d:
        ip = Path(d) / 'plug'
        _make_plugin_hooks(ip, 'uv', _UV_ARGS)
        caveats = _serving_snapshot_caveats([_BARE_JOINED], [str(ip)])
    assert len(caveats) == 1
    assert 'frozen plugin snapshot' in caveats[0]
    assert 'claude -p' in caveats[0]


def test_serving_snapshot_caps_at_two_lines():
    from scan_toolkit import _serving_snapshot_caveats

    recorded = [
        '${CLAUDE_PLUGIN_ROOT}/one --a',
        '${CLAUDE_PLUGIN_ROOT}/two --b',
        '${CLAUDE_PLUGIN_ROOT}/three --c',
        '${CLAUDE_PLUGIN_ROOT}/one --a',  # duplicate, deduped
    ]
    caveats = _serving_snapshot_caveats(recorded, [])
    assert len(caveats) == 2


def test_transcript_hook_commands_parsing_and_filtering():
    # Only attachment.command strings containing ${CLAUDE_PLUGIN_ROOT} are kept;
    # malformed lines, non-attachment records, and settings-level (no-ROOT) hook
    # commands are skipped without raising.
    import json

    from scan_toolkit import _transcript_hook_commands

    with tempfile.TemporaryDirectory() as d:
        tp = Path(d) / 't.ndjson'
        lines = [
            json.dumps(
                {
                    'attachment': {
                        'type': 'hook_success',
                        'command': 'python ${CLAUDE_PLUGIN_ROOT}/a.py --session-start',
                    },
                    'type': 'attachment',
                }
            ),
            'this is not json at all',
            json.dumps(
                {'attachment': {'command': 'settings-hook --no-root'}, 'type': 'attachment'}
            ),
            json.dumps({'type': 'user', 'message': 'hi'}),
            json.dumps({'attachment': 'not-a-dict'}),
        ]
        tp.write_text('\n'.join(lines), encoding='utf-8')
        cmds = _transcript_hook_commands(str(tp))
    assert cmds == ['python ${CLAUDE_PLUGIN_ROOT}/a.py --session-start']


def test_transcript_missing_is_silent():
    from scan_toolkit import _transcript_hook_commands

    cmds = _transcript_hook_commands(str(Path('does') / 'not' / 'exist.ndjson'))
    assert cmds == []


def test_check_serving_cli_mode_reports_frozen():
    import contextlib
    import io
    import json

    import scan_toolkit as st

    with tempfile.TemporaryDirectory() as d:
        ip = Path(d) / 'plug'
        _make_plugin_hooks(ip, 'uv', _UV_ARGS)
        tp = Path(d) / 't.ndjson'
        tp.write_text(
            json.dumps({'attachment': {'command': _BARE_JOINED}, 'type': 'attachment'}),
            encoding='utf-8',
        )
        orig = st.scan
        st.scan = lambda r: {'plugins': [{'installPath': str(ip)}], '_caveats': []}
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = st.main(['--check-serving', str(tp)])
        finally:
            st.scan = orig
    assert rc == 0
    assert 'frozen plugin snapshot' in buf.getvalue()


def test_check_serving_cli_mode_reports_match():
    import contextlib
    import io
    import json

    import scan_toolkit as st

    with tempfile.TemporaryDirectory() as d:
        ip = Path(d) / 'plug'
        _make_plugin_hooks(ip, 'uv', _UV_ARGS)
        tp = Path(d) / 't.ndjson'
        tp.write_text(
            json.dumps({'attachment': {'command': _UV_JOINED}, 'type': 'attachment'}),
            encoding='utf-8',
        )
        orig = st.scan
        st.scan = lambda r: {'plugins': [{'installPath': str(ip)}], '_caveats': []}
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = st.main(['--check-serving', str(tp)])
        finally:
            st.scan = orig
    assert rc == 0
    assert 'serving snapshot matches installed hooks' in buf.getvalue()


if __name__ == '__main__':
    test_scan_enumerates_components()
    test_scan_counts_a_repeated_root_once()
    test_scan_single_and_distinct_roots_are_unchanged()
    test_frontmatter_quotes_stripped()
    test_missing_dirs_do_not_raise()
    test_plugins_from_json_uses_id_and_hides_enabled()
    test_plugins_from_json_exposes_version_and_marketplace()
    test_source_manifest_version_via_marketplace_json()
    test_source_manifest_version_fallback_layout()
    test_source_manifest_version_missing_is_none()
    test_merge_skew_annotates_stale_install()
    test_merge_skew_equal_or_unknown_is_silent()
    test_multiple_installed_copies_are_named_in_the_ordinary_scan()
    test_a_single_copy_or_an_unresolvable_path_produces_no_caveat()
    test_enumerate_plugin_components_walks_install_path()
    test_enumerate_plugin_components_missing_path_is_empty()
    test_read_frontmatter_handles_folded_scalar()
    test_utf8_stdout_survives_cp1252_pipe()
    test_source_behind_upstream_counts_fetched_not_merged()
    test_source_behind_upstream_ignores_inherited_git_dir()
    test_source_behind_upstream_none_without_repo_or_upstream()
    test_skill_list_skew_flags_missing_skill()
    test_skill_list_skew_silent_when_complete_or_unresolvable()
    test_serving_snapshot_matched_is_silent()
    test_serving_snapshot_frozen_bare_python_flags_caveat()
    test_serving_snapshot_caps_at_two_lines()
    test_transcript_hook_commands_parsing_and_filtering()
    test_transcript_missing_is_silent()
    test_check_serving_cli_mode_reports_frozen()
    test_check_serving_cli_mode_reports_match()
    print('ok: all scan_toolkit tests passed')
