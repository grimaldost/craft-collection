"""The seams the toolframe parity replay patches exist, with the signature it patches.

toolframe's parity replay runs a number of this repository's own test modules and replaces
one function, method or module attribute of each by a recorder, so that every call the
module's tests make to a hook is also sent through the opencode adapter. The replay holds
no copy of those modules: when a seam is renamed, removed or given another signature, the
recorder records nothing, or a different call, and the replay passes without having compared
anything. This test is the other half of that contract: it imports each module the replay
drives and fails when a listed seam is missing, has another signature, or is no longer
called by the module's tests.

A signature is compared by parameter names, kinds and constant defaults; a default that is not a
constant (a path, a module-level name) shows as `=...` and its value is not compared.

"Called by the module's tests" is read from the module's source with the receiver matched, not
only the name: a `Class.method` seam is called through a name bound from `Class(...)`, from a
function of the module that builds a `Class`, or from a parameter annotated `Class`, or through
`self` in another method of the class; a `script.func` seam is called as `script.func(` (the
script under its own name or the alias the module imports it as) or as a bare `func` imported
from that script; a bare function seam is called by its name. A call inside the seam's own
definition is not a use, and neither is `subprocess.run(` for `Class.run`.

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
import re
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


def _under(module, *folders: Path) -> bool:
    """Whether the module was loaded from a file inside one of the folders."""
    name = getattr(module, '__file__', None)
    if not name:
        return False
    path = Path(name).resolve()
    return any(folder.resolve() in path.parents for folder in folders)


@contextlib.contextmanager
def _importing(folder: Path):
    """Put `folder` on the path for an import and leave the interpreter as it was found.

    A test module imports its hook by plain name, so a module of that name that an earlier test
    left in `sys.modules` would be taken instead of the one beside it (a scratch copy would
    never be loaded). The repository's plugin modules and those named like a file of `folder`
    are set aside for the import and put back after it. The modules the import added from the
    folder or the repository, and the ones this file loads under its own names, are dropped; a
    standard-library module stays."""
    path, bytecode = list(sys.path), sys.dont_write_bytecode
    stems = {item.stem for item in folder.glob('*.py')}
    aside = {
        name: module
        for name, module in list(sys.modules.items())
        if name != '__main__' and (name in stems or _under(module, REPO / 'plugins'))
    }
    for name in aside:
        del sys.modules[name]
    modules = set(sys.modules)
    sys.path.insert(0, str(folder))
    sys.dont_write_bytecode = True
    try:
        yield
    finally:
        sys.path[:] = path
        sys.dont_write_bytecode = bytecode
        for name in set(sys.modules) - modules:
            if name.startswith('_parity_seams_') or _under(sys.modules[name], folder, REPO):
                del sys.modules[name]
        sys.modules.update(aside)


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(f'_parity_seams_{path.stem}', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # a dataclass reads its module's namespace while it is built
    spec.loader.exec_module(module)
    return module


def _calls(
    tree: ast.AST,
) -> list[tuple[ast.AST, tuple[str, ...], tuple[tuple[str | None, str], ...]]]:
    """Every node of `tree` with the classes and the (class, function) pairs that enclose it."""
    found = []

    def visit(node, classes, funcs):
        if isinstance(node, ast.ClassDef):
            classes = (*classes, node.name)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs = (*funcs, (classes[-1] if classes else None, node.name))
        found.append((node, classes, funcs))
        for child in ast.iter_child_nodes(node):
            visit(child, classes, funcs)

    visit(tree, (), ())
    return found


def _targets(node: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def _receivers(tree: ast.Module, cls: str) -> set[str]:
    """The names of the module bound to an instance of `cls`: from `cls(...)`, from a function
    of the module that builds one, or a parameter annotated `cls`."""
    builders = {cls}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(
            isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == cls
            for n in ast.walk(node)
        ):
            builders.add(node.name)

    def builds(value) -> bool:
        return (
            isinstance(value, ast.Call)
            and isinstance(value.func, ast.Name)
            and value.func.id in builders
        )

    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and builds(node.value):
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                names |= _targets(target)
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                if builds(item.context_expr) and item.optional_vars is not None:
                    names |= _targets(item.optional_vars)
        elif isinstance(node, ast.arg) and node.annotation is not None:
            note = node.annotation
            if (isinstance(note, ast.Name) and note.id == cls) or (
                isinstance(note, ast.Constant) and note.value == cls
            ):
                names.add(node.arg)
    return names


def _used(path: Path, name: str, kind: str) -> bool:
    """Whether the tests in the module use the seam, by receiver and name (see the docstring)."""
    tree = ast.parse(path.read_text(encoding='utf-8'))
    head, _, leaf = name.rpartition('.')
    classes = {n.name for n in tree.body if isinstance(n, ast.ClassDef)}
    nodes = _calls(tree)
    if head in classes:
        cls, receivers = head, _receivers(tree, head)
        # A value is read outside the constructor that sets it; a method is called outside itself.
        own = (cls, '__init__') if kind == 'value' else (cls, leaf)
        for node, enclosing, funcs in nodes:
            if own in funcs or not isinstance(node, ast.Attribute if kind == 'value' else ast.Call):
                continue
            access = node if kind == 'value' else node.func
            if not (isinstance(access, ast.Attribute) and access.attr == leaf):
                continue
            if kind == 'value' and not isinstance(node.ctx, ast.Load):
                continue
            base = access.value
            if isinstance(base, ast.Name) and (
                base.id in receivers or (base.id == 'self' and cls in enclosing)
            ):
                return True
        return False
    if head:
        aliases, bare = {head}, set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                aliases |= {a.asname for a in node.names if a.name == head and a.asname}
            elif isinstance(node, ast.ImportFrom) and node.module == head:
                bare |= {a.asname or a.name for a in node.names if a.name == leaf}
    else:
        aliases, bare = set(), {leaf}
    for node, _, funcs in nodes:
        if not isinstance(node, ast.Call) or (None, leaf) in funcs:
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id in bare:
            return True
        if (
            isinstance(func, ast.Attribute)
            and func.attr == leaf
            and isinstance(func.value, ast.Name)
            and func.value.id in aliases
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
        return _check_value(root, relpath, name, expected, module, label)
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
    if not _used(root / relpath, name, kind):
        problems.append(f'{label} is no longer called by the tests of the module')
    return problems


def _check_value(root, relpath, name, expected, module, label) -> list[str]:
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
    if not _used(root / relpath, name, 'value'):
        return [f'{label} is no longer read by the fixture or the tests of the module']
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
    # Written out, not read from the table: a module whose last row is deleted must fail here.
    driven = {
        f'{ED_HOOKS}/test_uv_enforce.py',
        f'{ED_HOOKS}/test_ruff_format.py',
        f'{SW_HOOKS}/test_series_guard.py',
        f'{SW_HOOKS}/test_owner_acts_gate.py',
        f'{SW_HOOKS}/test_governance_notice.py',
        f'{SW_HOOKS}/test_final_block_gate.py',
        f'{SW_ANCHOR}/test_anchor_inject.py',
        f'{SW_ANCHOR}/test_anchor_hook_records.py',
        f'{SW_ANCHOR}/test_anchor_ownership.py',
        f'{HP_SCRIPTS}/test_inject_dispatch.py',
    }
    listed = {row[0] for row in SEAMS}
    assert listed == driven, f'no seam listed: {driven - listed}; not named here: {listed - driven}'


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
            rel = Path(source).resolve().relative_to(REPO)  # a seam outside the repository fails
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
        assert renamed == len(resolved), (renamed, len(resolved))
        # A `value` seam: the fixture stops giving the attribute.
        rig = copy_root / SW_HOOKS / 'test_governance_notice.py'
        text = rig.read_text(encoding='utf-8')
        assert 'self.env = ' in text
        rig.write_text(text.replace('self.env = ', 'self.environment = ', 1), encoding='utf-8')
        assert check_seams(copy_root), 'a fixture that stops giving `env` must turn the check red'


def _scratch_copy(tmp: str, *folders: str) -> Path:
    root = Path(tmp)
    for folder in folders:
        (root / folder).mkdir(parents=True)
        for item in (REPO / folder).iterdir():
            if item.suffix in ('.py', '.json') and item.is_file():
                shutil.copy2(item, root / folder / item.name)
    return root


def _only(name: str, module: str) -> tuple[str, str, str, str]:
    return next(r for r in SEAMS if r[1] == name and r[0].endswith('/' + module))


def _calls_removed(
    pattern: str, replacement: object, module: str, folder: str, name: str, why: str
):
    """Rewrite the calls the pattern matches in a scratch copy; the seam must be reported unused."""
    with tempfile.TemporaryDirectory() as tmp:
        root = _scratch_copy(tmp, folder)
        target = root / folder / module
        text = target.read_text(encoding='utf-8')
        changed, count = re.subn(pattern, replacement, text)
        assert count, f'{module}: no call matches {pattern}'
        target.write_text(changed, encoding='utf-8')
        problems = check_seams(root, only=_only(name, module))
        assert any('no longer' in p for p in problems), (why, problems)


def test_a_seam_with_no_call_of_its_own_is_unused_whatever_else_has_its_name():
    # Every call of the fixture's method is rewritten, the `subprocess.run(` inside its
    # definition stays: the check must not take that call, or any other `.run(`, for a use.
    _calls_removed(
        r'\b(?:b|box|self)\.run\(',
        'self.go(',
        'test_series_guard.py',
        SW_HOOKS,
        'Box.run',
        'Box.run called only by subprocess.run',
    )
    _calls_removed(
        r'\b(?:box|self)\.env\(',
        'self.go(',
        'test_owner_acts_gate.py',
        SW_HOOKS,
        'Sandbox.env',
        'Sandbox.env called only by other receivers',
    )
    _calls_removed(
        r'\b(?:rig|self)\.run\(',
        'self.go(',
        'test_governance_notice.py',
        SW_HOOKS,
        'Rig.run',
        'Rig.run called only by subprocess.run',
    )
    # A script's `main` called through another module's `main`.
    _calls_removed(
        r'\bruff_format\.main\(',
        'tempfile.main(',
        'test_ruff_format.py',
        ED_HOOKS,
        'ruff_format.main',
        'ruff_format.main called only by an unrelated .main(',
    )
    _calls_removed(
        r'\buv_enforce\.main\(',
        'tempfile.main(',
        'test_uv_enforce.py',
        ED_HOOKS,
        'uv_enforce.main',
        'uv_enforce.main called only by an unrelated .main(',
    )
    _calls_removed(
        r'\bgate\.main\(',
        'tempfile.main(',
        'test_final_block_gate.py',
        SW_HOOKS,
        'final_block_gate.main',
        'final_block_gate.main called only by an unrelated .main(',
    )
    # The value seam: every read of `env` goes, its writes in the constructor stay.
    _calls_removed(
        r'env=self\.env\b|\b(?:rig|first|second)\.env\b',
        lambda m: re.sub(r'\.env\b', '.environ', m.group(0)),
        'test_governance_notice.py',
        SW_HOOKS,
        'Rig.env',
        'Rig.env never read',
    )


def test_the_copy_is_loaded_when_its_hook_is_already_imported():
    # What an earlier test leaves behind under pytest: the repository's hook under its own name.
    before = sys.modules.get('uv_enforce')
    with _importing(REPO / ED_HOOKS):
        cached = _load(REPO / ED_HOOKS / 'uv_enforce.py')
    sys.modules['uv_enforce'] = cached
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = _scratch_copy(tmp, ED_HOOKS)
            target = root / ED_HOOKS / 'uv_enforce.py'
            text = target.read_text(encoding='utf-8')
            assert 'def verdict(' in text
            target.write_text(text.replace('def verdict(', 'def judged(', 1), encoding='utf-8')
            problems = check_seams(root, only=_only('verdict', 'test_uv_enforce.py'))
            assert problems, 'the cached hook was checked instead of the copy'
        assert sys.modules['uv_enforce'] is cached, 'the cached hook was not put back'
    finally:
        if before is None:
            del sys.modules['uv_enforce']
        else:
            sys.modules['uv_enforce'] = before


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
    test_a_seam_with_no_call_of_its_own_is_unused_whatever_else_has_its_name()
    test_the_copy_is_loaded_when_its_hook_is_already_imported()
    test_a_changed_signature_turns_the_check_red()
    print(f'ok: the {len(SEAMS)} seams the parity replay patches exist with their signatures')
