#!/usr/bin/env python3
"""Structural validator for the craft-collection marketplace.

Checks marketplace.json, each plugin.json, each SKILL.md (frontmatter,
description budget, line budget, reference resolution), any hooks.json, and how
each hook and server starts uv and Python (`start_errors`).
A fallback for `claude plugin validate` that needs no Claude Code CLI.

PyYAML is optional: without it the frontmatter YAML checks are skipped (with a
note) while everything else — hook events, hooks.json shape, reference
resolution, word budgets — still runs. That keeps the stdlib-only pre-push
suite able to exercise the validator instead of skipping it whole (the gap
that hid two real gate issues, 2026-07-23).

Run locally (full):
    uv run --no-project --with pyyaml -- python scripts/validate_plugins.py
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path

try:
    import yaml
except ImportError:  # frontmatter checks degrade; everything else still runs
    yaml = None

from word_budget import (
    check_budgets,
    check_reference_budgets,
    current_counts,
    current_reference_counts,
    load_baselines,
)

ROOT = Path(__file__).resolve().parent.parent
DESC_CAP = 1536
SKILL_LINE_CAP = 500
KNOWN_HOOK_EVENTS = {
    'PreToolUse',
    'PostToolUse',
    'Notification',
    'UserPromptSubmit',
    'Stop',
    'SubagentStop',
    'SessionStart',
    'SessionEnd',
    'PreCompact',
    # Verified real by the 2026-07-23 headless probes (docs/research/
    # 2026-07-22-claude-code-hook-events.md, "Empirically verified" section).
    'PostToolBatch',
    'PostToolUseFailure',
    'MessageDisplay',
}
PLUGIN_FOLDER = '${CLAUDE_PLUGIN_ROOT}'
_PYTHON = re.compile(r'(?:py|pythonw?|pypy)[\d.]*')
# A version that `--python` asks for, and not the path of an interpreter.
_VERSION = re.compile(r'[=~!]*(?:(?:c?python|pypy)@?)?[=~!]*\d[\w.+*,=-]*')
# The options of `uv run` that name a folder, a Python or a file of settings.
CHOOSES = ('--directory', '--project', '--python', '--config-file', '--env-file')


def _commands(node: object) -> Iterator[dict]:
    """Every object under `node` that starts a program: a hook, or a server."""
    if isinstance(node, dict):
        if isinstance(node.get('command'), str):
            yield node
        node = list(node.values())
    if isinstance(node, list):
        for item in node:
            yield from _commands(item)


def _program(word: str) -> str:
    return re.split(r'[\\/]', word)[-1].lower().removesuffix('.exe')


def _module_from_open_folder(options: list[str]) -> bool:
    """Whether a Python started with these words looks for modules in the folder it starts
    in before any other: `-m`, or `-c`, without `-P` or `-I` before it."""
    words = iter(options)
    for word in words:
        if not re.match(r'-[^-]', word):
            return False  # the script, whose own options follow
        for k, letter in enumerate(word[1:], 2):
            if letter in 'PI':
                return False
            if letter in 'mc':
                return True
            if letter in 'WX':  # takes a value: the rest of the word, or the next one
                if not word[k:]:
                    next(words, None)
                break
    return False


def _uv_options(words: list[str]) -> Iterator[tuple[str, str]]:
    """The options of `uv run` itself, each with its value: those before the Python or the script
    that it opens. A word that is the value of another option comes out as an option, harmless."""
    left = iter(words)
    for word in left:
        if word == '--' or word.endswith('.py') or _PYTHON.fullmatch(_program(word)):
            return
        name, given, value = word.partition('=')
        if short := re.match(r'-\w*?p(.*)', word):  # -p 3.13, -p3.13, -qp 3.13
            name, given, value = '--python', short[1], short[1]
        elif re.match(r'-\w*m', word):
            name = '--module'
        if name in CHOOSES and not given:
            value = next(left, '')
        yield name, value


def _in_the_plugin(value: str) -> bool:
    return value == PLUGIN_FOLDER or (
        value.startswith(f'{PLUGIN_FOLDER}/') and '..' not in value.split('/')
    )


def _uv_faults(words: list[str], server: bool, own_project: bool) -> list[str]:
    """What is wrong with the words that follow `uv`, one phrase for each fault."""
    folders = ('--directory', '--project') if server else ('--directory',)
    if words[:1] != ['run'] or words[1:2] not in ([f] for f in folders):
        return ['does not name the folder of the plugin right after `run`']
    if words[2:3] != [PLUGIN_FOLDER]:
        return [f'gives {words[1]} another folder']
    options = list(_uv_options(words[3:]))
    names = [name for name, _ in options]
    if not server:
        lacks = [] if '--no-env-file' in names else ['lacks --no-env-file']
        return lacks + [f'has {name}' for name in CHOOSES if name in names]
    faults = []
    if words[1] == '--project' and '--no-project' in names:
        faults.append('has --no-project beside --project')
    if words[1] == '--project' and not own_project:
        faults.append('has --project, and the plugin has no pyproject.toml')
    for name, value in options:
        outside = name in CHOOSES and name != '--env-file' and not _in_the_plugin(value)
        if outside and not (name == '--python' and _VERSION.fullmatch(value)):
            faults.append(f'has {name} {value}, out of the plugin')
    return faults


def start_errors(where: Path, node: object, server: bool, plugin_dir: Path) -> list[str]:
    """What is wrong with how the hooks, or the servers, under `node` start uv and Python.

    Both start in the folder the session has open, and no file of that folder is to choose the
    Python. The two rules differ, and should not be made alike. A hook learns the session's
    folder from its event, so it starts in its plugin's, `--directory`, and reads no environment
    file: a `UV_ENV_FILE` of the session names one that is not there, and uv would stop. A server
    may need the folder it was called from, to find data or read the `.env` of the user:
    `--directory` would change it, and `--project` keeps it and runs the plugin's own
    environment, when the plugin is a project and `--no-project` is not there too.

    Without `-P` or `-I`, a Python that runs a module looks for it in the current folder first."""
    wanted = f'`uv run --directory "{PLUGIN_FOLDER}" --no-env-file ...`'
    if server:
        wanted = f'`uv run --directory "{PLUGIN_FOLDER}" ...`, or --project in its place'
    own_project = (plugin_dir / 'pyproject.toml').is_file()
    errors: list[str] = []
    for entry in _commands(node):
        args = entry.get('args')
        given = [entry['command'], *(args if isinstance(args, list) else [])]
        text = ' '.join(str(arg) for arg in given)
        words = re.findall(r'[^\s"\'`;&|()<>]+', text)
        for k, word in enumerate(words):
            program, rest = _program(word), words[k + 1 :]
            if program in ('uv', 'uvw'):
                faults = _uv_faults(rest, server, own_project)
                module = '--module' in [name for name, _ in _uv_options(rest)]
            elif program == 'uvx':
                faults, module = ['starts uvx, which has no option for it'], False
            else:
                faults = []
                module = bool(_PYTHON.fullmatch(program)) and _module_from_open_folder(rest)
            errors += [f'{where}: "{text}" {fault}; write {wanted}' for fault in faults]
            if module:
                errors.append(
                    f'{where}: "{text}" runs a module without -P: use `python -P -m`, or the '
                    'path of a script'
                )
    return errors


def _declared(plugin_dir: Path, value: object) -> Iterator[tuple[Path | None, object]]:
    """What a manifest field declares: each file it names, or the object written in it."""
    for item in value if isinstance(value, list) else [value]:
        if isinstance(item, str):
            yield plugin_dir / item, None
        elif item is not None:
            yield None, item


def validate() -> list[str]:
    errors: list[str] = []

    mkt = ROOT / '.claude-plugin' / 'marketplace.json'
    try:
        mdata = json.loads(mkt.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as e:
        return [f'marketplace.json: {e}']
    root_prefix = (mdata.get('metadata') or {}).get('pluginRoot', '.')
    for p in mdata.get('plugins', []):
        src_dir = ROOT / root_prefix / p['source']
        if not src_dir.is_dir():
            errors.append(f'marketplace: plugin source not found: {p.get("source")}')
            continue
        # The same fact stated in two surfaces drifts silently: each marketplace
        # entry's description must equal its plugin.json description — the twin
        # of the bundled-scripts sync gate, for prose surfaces.
        try:
            pdata = json.loads(
                (src_dir / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8')
            )
        except (OSError, json.JSONDecodeError):
            continue  # a missing/broken manifest is reported by the manifest loop below
        if p.get('description') != pdata.get('description'):
            errors.append(
                f'marketplace: "{p.get("name")}" description differs from its '
                'plugin.json — sync the two surfaces'
            )

    for manifest in ROOT.glob('plugins/*/.claude-plugin/plugin.json'):
        plugin_dir = manifest.parent.parent
        try:
            pdata = json.loads(manifest.read_text(encoding='utf-8'))
        except json.JSONDecodeError as e:
            errors.append(f'{manifest}: invalid JSON: {e}')
            continue
        for field in ('name', 'version', 'description'):
            if field not in pdata:
                errors.append(f'{manifest}: missing "{field}"')
        declared = [
            *((False, *each) for each in _declared(plugin_dir, pdata.get('hooks'))),
            *((True, *each) for each in _declared(plugin_dir, pdata.get('mcpServers'))),
        ]
        if (plugin_dir / '.mcp.json').is_file():
            declared.append((True, plugin_dir / '.mcp.json', None))
        for server, file, node in declared:
            if file is None:
                errors += start_errors(manifest, node, server, plugin_dir)
            elif not file.is_file():
                kind = 'servers' if server else 'hooks'
                errors.append(f'{manifest}: {kind} file missing: {file.name}')
            elif file.resolve() != (plugin_dir / 'hooks' / 'hooks.json').resolve():
                try:
                    node = json.loads(file.read_text(encoding='utf-8'))
                except json.JSONDecodeError as e:
                    errors.append(f'{file}: invalid JSON: {e}')
                else:
                    errors += start_errors(file, node, server, plugin_dir)

    # Validate every hooks.json Claude Code auto-discovers (plugins/<name>/hooks/hooks.json),
    # not just manifest-declared ones — no plugin.json declares a `hooks` field, so the
    # block above never fires and a broken hooks.json would otherwise ship silently.
    for hooks_file in sorted(ROOT.glob('plugins/*/hooks/hooks.json')):
        try:
            hdata = json.loads(hooks_file.read_text(encoding='utf-8'))
        except json.JSONDecodeError as e:
            errors.append(f'{hooks_file}: invalid JSON: {e}')
            continue
        plugin_root = hooks_file.parent.parent
        errors += start_errors(hooks_file, hdata, False, plugin_root)
        # The only shape Claude Code reads is {"hooks": {<Event>: [...]}}. A
        # top-level array, or events sitting at the top level without the
        # "hooks" wrapper, used to coerce to {} here — the file skipped every
        # check below and shipped broken. Wrong shape is itself the error.
        events = hdata.get('hooks') if isinstance(hdata, dict) else None
        if not isinstance(events, dict):
            errors.append(
                f'{hooks_file}: top-level shape must be an object with a "hooks" '
                'mapping (events nest under "hooks")'
            )
            continue
        for event, groups in events.items():
            if event not in KNOWN_HOOK_EVENTS:
                errors.append(f'{hooks_file}: unknown hook event "{event}"')
            for group in groups or []:
                for hook in (group or {}).get('hooks') or []:
                    tokens = [hook.get('command') or ''] + [
                        a for a in (hook.get('args') or []) if isinstance(a, str)
                    ]
                    for tok in tokens:
                        ref = re.search(r'\$\{CLAUDE_PLUGIN_ROOT\}/([^\s"\']+)', tok)
                        if ref and not (plugin_root / ref.group(1)).is_file():
                            errors.append(
                                f'{hooks_file}: referenced script missing: {ref.group(1)}'
                            )

    for skill_md in ROOT.glob('plugins/*/skills/*/SKILL.md'):
        text = skill_md.read_text(encoding='utf-8')
        if not text.startswith('---'):
            errors.append(f'{skill_md}: no frontmatter')
            continue
        if yaml is not None:
            try:
                fm = yaml.safe_load(text.split('---', 2)[1]) or {}
            except yaml.YAMLError as e:
                errors.append(f'{skill_md}: bad frontmatter YAML: {e}')
                continue
            if not fm.get('name'):
                errors.append(f'{skill_md}: missing name')
            desc = (fm.get('description') or '') + (fm.get('when_to_use') or '')
            if not desc:
                errors.append(f'{skill_md}: missing description')
            elif len(desc) > DESC_CAP:
                errors.append(f'{skill_md}: description {len(desc)} > {DESC_CAP}')
        n_lines = text.count('\n') + 1
        if n_lines > SKILL_LINE_CAP:
            errors.append(f'{skill_md}: {n_lines} lines > {SKILL_LINE_CAP}')
        # references/<name>.md, including nested references/sub/deep.md (the old regex
        # allowed no '/', so a dangling nested reference passed silently).
        for ref in re.findall(r'references/([A-Za-z0-9_\-]+(?:/[A-Za-z0-9_\-]+)*\.md)', text):
            if not (skill_md.parent / 'references' / ref).is_file():
                errors.append(f'{skill_md}: missing reference references/{ref}')
        # ${CLAUDE_PLUGIN_ROOT}/<path> resolves against the plugin root — a skill that
        # points Claude at a renamed/moved script (e.g. a scan_toolkit.py) is caught here.
        plugin_root = skill_md.parents[2]
        for ref in re.findall(r'\$\{CLAUDE_PLUGIN_ROOT\}/([A-Za-z0-9_\-./]+\.[A-Za-z0-9]+)', text):
            if not (plugin_root / ref).is_file():
                errors.append(f'{skill_md}: missing ${{CLAUDE_PLUGIN_ROOT}} reference {ref}')

    # Word-budget ratchet (issue #54): a skill body may not grow past its recorded
    # baseline without a reviewed baseline bump that names what the growth displaces.
    # Follows the module ROOT so fixture trees are self-contained (the T3b leak bit
    # twice: defaults scanned the REAL repo under a patched ROOT, failing fixture
    # tests whenever the working tree was transiently over budget). No
    # scripts/word_budget.json under ROOT -> no budget check; the real repo's file
    # is tracked, so its absence would be a visible diff, not a silent skip.
    budget_file = ROOT / 'scripts' / 'word_budget.json'
    if budget_file.is_file():
        errors += check_budgets(current_counts(ROOT), load_baselines(budget_file))

    # The same ratchet for a skill's references/ directory, under the same
    # follows-ROOT contract. A file that yields no ceilings is an error, not a skip.
    reference_file = ROOT / 'scripts' / 'reference_budget.json'
    if reference_file.is_file():
        ceilings = load_baselines(reference_file)
        if not ceilings:
            errors.append(f'{reference_file}: no reference ceilings could be read')
        errors += check_reference_budgets(current_reference_counts(ceilings, ROOT), ceilings)

    return errors


def main() -> int:
    errors = validate()
    if errors:
        print('VALIDATION FAILED:')
        for e in errors:
            print(f'  - {e}')
        return 1
    note = ' (frontmatter YAML checks skipped: PyYAML not installed)' if yaml is None else ''
    print(f'All plugins valid.{note}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
