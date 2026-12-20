"""The seams the toolframe parity replay patches exist, with the signature it patches.

toolframe's parity replay runs a number of this repository's own test modules and replaces
one function, method or module attribute of each by a recorder, so that every call the
module's tests make to a hook is also sent through the opencode adapter. The replay holds
no copy of those modules: when a seam is renamed, removed or given another signature, the
recorder records nothing, or a different call, and the replay passes without having compared
anything. This test is the other half of that contract: it imports each module the replay
drives and fails when a listed seam is missing, has another signature, or is no longer
called by the module's tests.

`SEAMS` is the one table; the replay's drivers name the same rows. A row is the test
module's path from the repository root, the seam's dotted name as the module's namespace
resolves it, the signature the replay patches, and the kind: `call` (called by the module's
tests), `new` (a class the module's tests construct; the signature is its constructor's) or
`value` (an attribute read, not called). The entries with no row are the written losses of
the replay: the feedback nudge's two entries, which read Claude Code's own plugin cache and
transcript.

The scratch-copy test copies the folders holding the modules, renames each seam's definition
in the copy, one at a time, and expects the check to name that seam.

Stdlib-runnable: `python scripts/test_parity_seams.py` prints `ok:`; the same no-argument
functions are collected under pytest.
"""

from __future__ import annotations

import ast
import contextlib
import importlib.util
import inspect
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

ED_HOOKS = 'plugins/engineering-discipline/hooks'
SW_HOOKS = 'plugins/session-workflow/hooks'
SW_ANCHOR = 'plugins/session-workflow/skills/compaction-survival/scripts'
HP_SCRIPTS = 'plugins/humblepowers/skills/choosing-tools/scripts'

# (module path, seam, signature, kind)
SEAMS: tuple[tuple[str, str, str, str], ...] = (
    # engineering-discipline: uv_enforce-pre (the replay collects every command the tests pass to
    # `verdict`) and ruff_format-post-tool-batch (the payloads the tests give `main`)
    (f'{ED_HOOKS}/test_uv_enforce.py', 'verdict', '(command, cwd_has_uv, allow_env)', 'call'),
    (
        f'{ED_HOOKS}/test_uv_enforce.py',
        'uv_enforce.verdict',
        '(command, cwd_has_uv, allow_env)',
        'call',
    ),
    (f'{ED_HOOKS}/test_uv_enforce.py', 'uv_enforce.main', '()', 'call'),
    (f'{ED_HOOKS}/test_ruff_format.py', 'ruff_format.main', '(stop_at=None)', 'call'),
    (
        f'{ED_HOOKS}/test_ruff_format.py',
        '_run_main_capturing',
        '(payload, stop_at=None, state_dir=None)',
        'call',
    ),
    (
        f'{ED_HOOKS}/test_ruff_format.py',
        '_run_main_capturing_unlogged',
        '(payload, stop_at=None)',
        'call',
    ),
    (
        f'{ED_HOOKS}/test_ruff_format.py',
        '_run_main_with_payload',
        '(payload, stop_at=None)',
        'call',
    ),
    (f'{ED_HOOKS}/test_ruff_format.py', '_batch', '(*paths)', 'call'),
    # session-workflow: series_guard-pre and -post
    (f'{SW_HOOKS}/test_series_guard.py', 'Box', '(self, root)', 'new'),
    (
        f'{SW_HOOKS}/test_series_guard.py',
        'Box.run',
        '(self, flag, payload, mode=None, raw=None)',
        'call',
    ),
    (f'{SW_HOOKS}/test_series_guard.py', 'Box.env', '(self, mode=None)', 'call'),
    # session-workflow: owner_acts_gate-pre and -prompt
    (
        f'{SW_HOOKS}/test_owner_acts_gate.py',
        'Sandbox',
        '(self, root, mode=None, override=False, inproc=False)',
        'new',
    ),
    (f'{SW_HOOKS}/test_owner_acts_gate.py', 'Sandbox.run', '(self, payload, flag)', 'call'),
    (f'{SW_HOOKS}/test_owner_acts_gate.py', 'Sandbox.env', '(self)', 'call'),
    # session-workflow: governance_notice-session-start and -prompt
    (
        f'{SW_HOOKS}/test_governance_notice.py',
        'Rig',
        "(self, root, home_name='governed', gate=None)",
        'new',
    ),
    (
        f'{SW_HOOKS}/test_governance_notice.py',
        'Rig.run',
        '(self, flag, payload, script=...)',
        'call',
    ),
    (f'{SW_HOOKS}/test_governance_notice.py', 'Rig.env', 'dict', 'value'),
    # session-workflow: final_block_gate-stop and -prompt
    (f'{SW_HOOKS}/test_final_block_gate.py', '_hook', '(flag, payload, env)', 'call'),
    (f'{SW_HOOKS}/test_final_block_gate.py', '_child_env', '(state_dir, mode)', 'call'),
    (
        f'{SW_HOOKS}/test_final_block_gate.py',
        'final_block_gate.handle_stop',
        '(payload, emit=None)',
        'call',
    ),
    (
        f'{SW_HOOKS}/test_final_block_gate.py',
        'final_block_gate.handle_prompt_submit',
        '(payload)',
        'call',
    ),
    (f'{SW_HOOKS}/test_final_block_gate.py', 'final_block_gate.main', '(argv=None)', 'call'),
    # session-workflow: anchor_inject-session-start and -post, driven by three test modules
    (
        f'{SW_ANCHOR}/test_anchor_inject.py',
        'run_hook',
        "(cwd, env_on=True, source='compact', extra_env=None, transcript=None)",
        'call',
    ),
    (
        f'{SW_ANCHOR}/test_anchor_inject.py',
        '_post_write',
        '(payload, env_off=False, raw=None)',
        'call',
    ),
    (f'{SW_ANCHOR}/test_anchor_inject.py', '_base_env', '()', 'call'),
    (f'{SW_ANCHOR}/test_anchor_inject.py', 'anchor_inject.main', '()', 'call'),
    (
        f'{SW_ANCHOR}/test_anchor_hook_records.py',
        '_run',
        '(script, stdin, data, args=(), extra=None)',
        'call',
    ),
    (f'{SW_ANCHOR}/test_anchor_hook_records.py', '_env', '(data, extra=None)', 'call'),
    (
        f'{SW_ANCHOR}/test_anchor_hook_records.py',
        '_case',
        '(base, stdin, cwd, args=(), extra=None)',
        'call',
    ),
    (f'{SW_ANCHOR}/test_anchor_ownership.py', '_run', '(args, stdin, script=...)', 'call'),
    (f'{SW_ANCHOR}/test_anchor_ownership.py', '_env', '(extra=None)', 'call'),
    (
        f'{SW_ANCHOR}/test_anchor_ownership.py',
        '_session_start',
        "(cwd, session, source='compact', transcript=None)",
        'call',
    ),
    (
        f'{SW_ANCHOR}/test_anchor_ownership.py',
        '_post_write',
        "(path, session, tool='Write')",
        'call',
    ),
    # humblepowers: inject_dispatch-prompt
    (f'{HP_SCRIPTS}/test_inject_dispatch.py', '_submit', "(prompt, session='s1')", 'call'),
    (f'{HP_SCRIPTS}/test_inject_dispatch.py', '_run', "(args, stdin_text='')", 'call'),
    (f'{HP_SCRIPTS}/test_inject_dispatch.py', 'inject_dispatch.main', '(argv=None)', 'call'),
)

_CONSTANTS = (type(None), bool, int, float, str, bytes)


def _form(signature: inspect.Signature) -> str:
    """A signature as the table writes it: names, `=default` for a constant, `=...` otherwise."""
    parts: list[str] = []
    star_done = False
    for p in signature.parameters.values():
        if p.kind is p.VAR_POSITIONAL:
            parts.append(f'*{p.name}')
            star_done = True
            continue
        if p.kind is p.VAR_KEYWORD:
            parts.append(f'**{p.name}')
            continue
        if p.kind is p.KEYWORD_ONLY and not star_done:
            parts.append('*')
            star_done = True
        if p.default is p.empty:
            parts.append(p.name)
        elif isinstance(p.default, _CONSTANTS) or p.default == ():
            parts.append(f'{p.name}={p.default!r}')
        else:
            parts.append(f'{p.name}=...')
    return '(' + ', '.join(parts) + ')'


@contextlib.contextmanager
def _importing(folder: Path):
    """Put `folder` on the path for an import and leave the interpreter as it was found."""
    path, modules, bytecode = list(sys.path), set(sys.modules), sys.dont_write_bytecode
    sys.path.insert(0, str(folder))
    sys.dont_write_bytecode = True
    try:
        yield
    finally:
        sys.path[:] = path
        sys.dont_write_bytecode = bytecode
        for name in set(sys.modules) - modules:
            del sys.modules[name]


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(f'_parity_seams_{path.stem}', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # a dataclass reads its module's namespace while it is built
    spec.loader.exec_module(module)
    return module


def _calls_in(path: Path, leaf: str) -> bool:
    """Whether the module's source calls something named `leaf` (a name or an attribute)."""
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
        if isinstance(node, ast.Call):
            func = node.func
            if (isinstance(func, ast.Name) and func.id == leaf) or (
                isinstance(func, ast.Attribute) and func.attr == leaf
            ):
                return True
    return False


def _resolve(module, dotted: str):
    """The seam as the test module's namespace names it; a script of the folder the module does
    not bind by that name (its tests import it under another name, or inside a function) is
    loaded from beside the module."""
    head, _, rest = dotted.partition('.')
    script = Path(module.__file__).parent / f'{head}.py'
    if rest and not hasattr(module, head) and script.is_file():
        obj, parts = _load(script), rest.split('.')
    else:
        obj, parts = module, dotted.split('.')
    for part in parts:
        obj = getattr(obj, part)
    return obj


def _check_row(root: Path, row: tuple[str, str, str, str], module) -> list[str]:
    relpath, name, expected, kind = row
    label = f'{relpath}: {name}'
    if kind == 'value':
        return _check_value(name, expected, module, label)
    try:
        obj = _resolve(module, name)
    except AttributeError:
        return [f'{label} is missing']
    try:
        found = _form(inspect.signature(obj.__init__ if kind == 'new' else obj))
    except (TypeError, ValueError) as error:
        return [f'{label} has no readable signature: {error}']
    problems = []
    if found != expected:
        problems.append(f'{label} has the signature {found}, the replay patches {expected}')
    leaf = name.split('.')[-1]
    if kind == 'new':
        leaf = name
    if not _calls_in(root / relpath, leaf):
        problems.append(f'{label} is no longer called by the tests of the module')
    return problems


def _check_value(name, expected, module, label) -> list[str]:
    """An instance attribute: construct the fixture class and read it."""
    cls_name, _, attr = name.rpartition('.')
    try:
        cls = _resolve(module, cls_name)
    except AttributeError:
        return [f'{label} is missing: no class {cls_name}']
    with tempfile.TemporaryDirectory() as tmp:
        try:
            value = getattr(cls(Path(tmp) / 'seam'), attr)
        except Exception as error:
            return [f'{label} cannot be read from a new {cls_name}: {error!r}']
    if type(value).__name__ != expected:
        return [f'{label} is a {type(value).__name__}, the replay reads a {expected}']
    return []


def check_seams(root: Path, only: tuple[str, str, str, str] | None = None) -> list[str]:
    """The problems of the table's rows (or of `only`) in the tree at `root`."""
    problems: list[str] = []
    rows = [only] if only else list(SEAMS)
    for relpath in dict.fromkeys(row[0] for row in rows):
        path = root / relpath
        mine = [row for row in rows if row[0] == relpath]
        if not path.is_file():
            problems.append(f'{relpath} is missing')
            continue
        with _importing(path.parent):
            try:
                module = _load(path)
            except Exception as error:
                problems.extend(
                    f'{relpath}: {r[1]} cannot be reached, the module fails to import: {error!r}'
                    for r in mine
                )
                continue
            for row in mine:
                problems.extend(_check_row(root, row, module))
    return problems


# ---------------------------------------------------------------------------- tests


def test_the_table_has_no_duplicate_and_names_files_that_exist():
    keys = [(row[0], row[1]) for row in SEAMS]
    assert len(keys) == len(set(keys)), 'a seam is listed twice'
    missing = sorted({row[0] for row in SEAMS if not (REPO / row[0]).is_file()})
    assert not missing, f'listed modules that do not exist: {missing}'
    assert all(row[3] in ('call', 'new', 'value') for row in SEAMS)


def test_every_listed_seam_exists_with_the_signature_the_replay_patches():
    problems = check_seams(REPO)
    assert not problems, '\n'.join(problems)


def test_every_module_the_replay_drives_is_in_the_table():
    modules = {row[0] for row in SEAMS}
    for needed in (
        'test_uv_enforce.py',
        'test_ruff_format.py',
        'test_series_guard.py',
        'test_owner_acts_gate.py',
        'test_governance_notice.py',
        'test_final_block_gate.py',
        'test_anchor_inject.py',
        'test_inject_dispatch.py',
    ):
        assert any(m.endswith('/' + needed) for m in modules), f'{needed} has no seam listed'


def test_a_seam_renamed_in_a_scratch_copy_turns_the_check_red():
    folders = sorted({str(Path(row[0]).parent) for row in SEAMS})
    # `value` rows have no definition to rename: a missing attribute is what they catch.
    resolved = []
    for row in SEAMS:
        if row[3] == 'value':
            continue
        with _importing((REPO / row[0]).parent):
            obj = _resolve(_load(REPO / row[0]), row[1])
            obj = obj.__init__ if row[3] == 'new' else obj
            resolved.append(
                (row, (inspect.getsourcefile(obj), obj.__code__.co_firstlineno, obj.__name__))
            )
    with tempfile.TemporaryDirectory() as tmp:
        copy_root = Path(tmp)
        for folder in folders:
            (copy_root / folder).mkdir(parents=True)
            for item in (REPO / folder).iterdir():
                if item.suffix in ('.py', '.json') and item.is_file():
                    shutil.copy2(item, copy_root / folder / item.name)
        assert check_seams(copy_root) == [], 'the unmodified copy must pass'
        renamed = 0
        for row, (source, line, name) in resolved:
            try:
                rel = Path(source).resolve().relative_to(REPO)
            except ValueError:
                continue  # defined in the standard library: no copy to change
            target = copy_root / rel
            original = target.read_text(encoding='utf-8')
            lines = original.splitlines(keepends=True)
            assert f'def {name}(' in lines[line - 1], (row, rel, lines[line - 1])
            lines[line - 1] = lines[line - 1].replace(f'def {name}(', f'def {name}_renamed(', 1)
            target.write_text(''.join(lines), encoding='utf-8')
            try:
                problems = check_seams(copy_root, only=row)
            finally:
                target.write_text(original, encoding='utf-8')
            assert problems, f'renaming {row[0]}: {row[1]} left the check green'
            renamed += 1
        assert renamed >= 25, renamed
        # A `value` seam: the fixture stops giving the attribute.
        rig = copy_root / SW_HOOKS / 'test_governance_notice.py'
        text = rig.read_text(encoding='utf-8')
        assert 'self.env = ' in text
        rig.write_text(text.replace('self.env = ', 'self.environment = ', 1), encoding='utf-8')
        assert check_seams(copy_root), 'a fixture that stops giving `env` must turn the check red'


def test_a_changed_signature_turns_the_check_red():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / SW_HOOKS
        folder.mkdir(parents=True)
        for item in (REPO / SW_HOOKS).iterdir():
            if item.suffix in ('.py', '.json') and item.is_file():
                shutil.copy2(item, folder / item.name)
        target = folder / 'test_series_guard.py'
        text = target.read_text(encoding='utf-8')
        old = 'def run(self, flag: str, payload: object, mode: str | None = None, raw: bytes | None = None):'
        assert old in text
        target.write_text(
            text.replace(old, 'def run(self, flag: str, payload: object):'), encoding='utf-8'
        )
        only = next(r for r in SEAMS if r[1] == 'Box.run')
        problems = check_seams(Path(tmp), only=only)
        assert problems and 'signature' in problems[0], problems


if __name__ == '__main__':
    test_the_table_has_no_duplicate_and_names_files_that_exist()
    test_every_listed_seam_exists_with_the_signature_the_replay_patches()
    test_every_module_the_replay_drives_is_in_the_table()
    test_a_seam_renamed_in_a_scratch_copy_turns_the_check_red()
    test_a_changed_signature_turns_the_check_red()
    print(f'ok: the {len(SEAMS)} seams the parity replay patches exist with their signatures')
