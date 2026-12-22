"""Tests for tool_call.py, the shared call reader, and for the two gates' branches on it.

`read_call` reads a hook payload as a call: Claude Code's tool names keep the reading the
gates had (`Bash`, `PowerShell`, `Edit`, `Write`, `MultiEdit`, `NotebookEdit`), and any other
name is read by its `tool_profile` alone, in the Agent Plugins draft's shape, with the shell
dialects taken from the program the payload's `toolframe.shell` names. The cases below cover
every row of that reading, then run `series_guard.py` and `owner_acts_gate.py` as the harness
does, a subprocess fed a JSON payload, on payloads whose `tool_name` is `shell` and whose
profile is `shell`:

- for each `toolframe.shell` value (a Git Bash path, a PowerShell 7 path, `unknown`, absent),
  a deny case and an allow case of each gate;
- the divergences harness-kit's series and owner-acts pack tests list (their `LISTED_ROWS`,
  read from those files when the tests run), each in the direction listed there:
  `series_guard` denies only when the reading in each dialect denies, and `owner_acts_gate`
  denies when the reading in either dialect denies;
- the PowerShell `KEEL_SERIES` declaration, a `file.modify` write to a governed file, the
  owner-acts reading stopped by its budget or by the hook's time ceiling, a `shell` call with
  no profile, each gate run from a copy of its folder without `tool_call.py`, and
  `series_guard` run with `PYTHONSAFEPATH=1`.

Stdlib-runnable: `python plugins/session-workflow/hooks/test_tool_call.py` prints `ok:`.
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import owner_acts_gate as gate
import series_guard as guard
import tool_call

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SERIES = HERE / 'series_guard.py'
OWNER = HERE / 'owner_acts_gate.py'
SERIES_PACK_TEST = ROOT / 'harness-kit' / 'packs' / 'series' / 'test_series_rule.py'
OWNER_PACK_TEST = ROOT / 'harness-kit' / 'packs' / 'owner-acts' / 'test_owner_acts_rule.py'
SESSION = 'tool-call-test-0001'

GIT_BASH = 'C:\\Program Files\\Git\\bin\\bash.exe'
PWSH = 'C:\\Program Files\\PowerShell\\7\\pwsh.EXE'
SHELL_VALUES = (GIT_BASH, PWSH, 'unknown', None)  # None: no `shell` in `toolframe`
NATIVE = {'bash': 'Bash', 'powershell': 'PowerShell'}

GO_ON = 'pode seguir com as recomendacoes'
PLUGIN_OK = 'pode atualizar o claude plugin.'
CLAUDE_MD_OK = 'pode editar o CLAUDE.md'
PLUGIN_ACT = 'claude plugin update a@b'
URL_OR = 'https://github.com/o/r/pull/1'
CREATE = 'gh pr create -R o/r --title t --body b'

_CLEARED = (
    'PYTHONUTF8',
    'PYTHONSAFEPATH',
    'PYTHONPATH',
    'KEEL_SERIES',
    'CLAUDE_CONFIG_DIR',
    'SESSION_WORKFLOW_GOVERNED_HOME',
    'SESSION_WORKFLOW_SERIES_GUARD',
    gate.GATE,
    gate.STATE_DIR_ENV,
)


# ------------------------------------------------------------------ fixtures


def listed_rows(pack_test: Path) -> tuple[tuple[str, str, str], ...]:
    """The `LISTED_ROWS` literal of a harness-kit pack test, read from its source without
    importing it (importing builds the pack's policy)."""
    tree = ast.parse(pack_test.read_text(encoding='utf-8'), filename=str(pack_test))
    for node in tree.body:
        target = node.target if isinstance(node, ast.AnnAssign) else None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
        if isinstance(target, ast.Name) and target.id == 'LISTED_ROWS' and node.value:
            rows = ast.literal_eval(node.value)
            assert rows, f'{pack_test} lists no row'
            return rows
    raise AssertionError(f'{pack_test} has no LISTED_ROWS')


def typed(event: str, command: str, cwd: Path, shell: str | None = None, **extra) -> dict:
    """A payload as a harness adapter builds it for a `shell` call: the native tool name and
    input, a `shell` profile, and the shell in the extension object (`None`: no `shell` key)."""
    toolframe: dict = {'harness': 'opencode'}
    if shell is not None:
        toolframe['shell'] = shell
    payload = {
        'session_id': extra.pop('session', SESSION),
        'hook_event_name': event,
        'cwd': str(cwd),
        'tool_name': 'shell',
        'tool_input': {'command': command},
        'tool_profile': {'name': 'shell', 'input': {'command': command}},
        'toolframe': toolframe,
    }
    response = extra.pop('response', None)
    if response is not None:
        payload['tool_response'] = {'stdout': response}
        payload['tool_profile']['result'] = {'output': response, 'exit_code': 0}
    payload.update(extra)
    return payload


def native(event: str, tool: str, tool_input: dict, cwd: Path, **extra) -> dict:
    payload = {
        'session_id': SESSION,
        'hook_event_name': event,
        'cwd': str(cwd),
        'tool_name': tool,
        'tool_input': tool_input,
    }
    payload.update(extra)
    return payload


class World:
    """A temporary world: a plugin data folder, a home, a governed home, repositories."""

    def __init__(self, root: Path):
        self.root = root
        self.data = root / 'plugin-data'
        self.home = root / 'home'
        self.governed = root / 'claude-home'
        self.work = root / 'work'
        for d in (self.data, self.home, self.governed, self.work):
            d.mkdir()

    def repo(self, name: str, origin: str) -> Path:
        path = self.root / name
        (path / '.git').mkdir(parents=True)
        config = f'[core]\n\trepositoryformatversion = 0\n[remote "origin"]\n\turl = {origin}\n'
        (path / '.git' / 'config').write_text(config, encoding='utf-8')
        return path

    def env(self, extra: dict | None = None) -> dict:
        env = {k: v for k, v in os.environ.items() if k not in _CLEARED}
        env['PYTHONIOENCODING'] = 'cp1252'
        env['CLAUDE_PLUGIN_DATA'] = str(self.data)
        env['HOME'] = str(self.home)
        env['USERPROFILE'] = str(self.home)
        env['CLAUDE_CONFIG_DIR'] = str(self.governed)
        env.update(extra or {})
        return env

    def run(self, script: Path, flag: str, payload: dict, env: dict | None = None):
        return subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, str(script), flag],
            input=json.dumps(payload).encode('utf-8'),
            capture_output=True,
            env=self.env(env),
            timeout=60,
        )

    def owner_log(self) -> list[dict]:
        return self._log('owner-acts-gate')

    def series_log(self) -> list[dict]:
        return self._log('series-guard')

    def _log(self, folder: str) -> list[dict]:
        path = self.data / folder / 'log.ndjson'
        if not path.is_file():
            return []
        return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


@contextlib.contextmanager
def world():
    with tempfile.TemporaryDirectory() as tmp:
        yield World(Path(tmp))


def decision(proc) -> str:
    """'deny' for a PreToolUse deny payload, 'allow' for exit 0 with no output."""
    assert proc.returncode == 0, (proc.returncode, proc.stderr)
    out = proc.stdout.decode('utf-8')
    if not out.strip():
        return 'allow'
    spec = json.loads(out)['hookSpecificOutput']
    assert spec['hookEventName'] == 'PreToolUse', spec
    return spec['permissionDecision']


def silent(proc) -> None:
    assert proc.returncode == 0, proc
    assert proc.stdout == b'', proc.stdout
    assert proc.stderr == b'', proc.stderr


def prompt(w: World, text: str, script: Path = OWNER) -> None:
    payload = {
        'session_id': SESSION,
        'hook_event_name': 'UserPromptSubmit',
        'cwd': str(w.work),
        'prompt': text,
    }
    silent(w.run(script, '--prompt-submit', payload))


def record_create(w: World, cwd: Path, shell: str | None = 'unknown', env=None, script=SERIES):
    """A created pull request, recorded by the series guard's PostToolUse half on a typed call."""
    payload = typed('PostToolUse', CREATE, cwd, shell, response=URL_OR)
    silent(w.run(script, '--post-tool-use', payload, env))


def record_native_create(w: World, cwd: Path, tool: str = 'Bash', script: Path = SERIES):
    response = {'stdout': URL_OR, 'stderr': '', 'interrupted': False}
    payload = native('PostToolUse', tool, {'command': CREATE}, cwd, tool_response=response)
    silent(w.run(script, '--post-tool-use', payload))


def series_pre(w: World, command: str, cwd: Path, shell=None, env=None, script=SERIES) -> str:
    return decision(w.run(script, '--pre-tool-use', typed('PreToolUse', command, cwd, shell), env))


def owner_pre(w: World, command: str, shell=None, script: Path = OWNER) -> str:
    payload = typed('PreToolUse', command, w.work, shell)
    return decision(w.run(script, '--pre-tool-use', payload))


def native_pre(w: World, script: Path, tool: str, tool_input: dict, cwd: Path) -> str:
    payload = native('PreToolUse', tool, tool_input, cwd)
    return decision(w.run(script, '--pre-tool-use', payload))


def copy_without_reader(w: World) -> Path:
    """A copy of this folder without tool_call.py (and without tests or caches)."""
    target = w.root / 'hooks-copy'
    shutil.copytree(
        HERE, target, ignore=shutil.ignore_patterns('tool_call.py', 'test_*', '__pycache__')
    )
    assert not (target / 'tool_call.py').exists()
    return target


def read(payload: object) -> tuple | None:
    call = tool_call.read_call(payload)
    return None if call is None else (call.kind, call.dialects, call.command, call.paths)


# ---------------------------------------------------------- the reader's rows


def test_bash_is_a_shell_call_read_in_bash():
    payload = {'tool_name': 'Bash', 'tool_input': {'command': 'ls -la'}}
    assert read(payload) == ('shell', ('bash',), 'ls -la', ())


def test_powershell_is_a_shell_call_read_in_powershell():
    payload = {'tool_name': 'PowerShell', 'tool_input': {'command': 'Get-ChildItem'}}
    assert read(payload) == ('shell', ('powershell',), 'Get-ChildItem', ())


def test_edit_write_and_multiedit_are_file_calls_on_file_path():
    for tool in ('Edit', 'Write', 'MultiEdit'):
        payload = {'tool_name': tool, 'tool_input': {'file_path': '/w/a.md', 'content': 'x'}}
        assert read(payload) == ('file', (), None, ('/w/a.md',)), tool


def test_notebookedit_is_a_file_call_on_notebook_path():
    payload = {'tool_name': 'NotebookEdit', 'tool_input': {'notebook_path': '/w/n.ipynb'}}
    assert read(payload) == ('file', (), None, ('/w/n.ipynb',))
    payload = {'tool_name': 'NotebookEdit', 'tool_input': {'file_path': '/w/n.ipynb'}}
    assert read(payload) is None


def test_claude_code_names_are_read_by_name_whatever_the_profile():
    profile = {'name': 'file.modify', 'input': {'operations': [{'kind': 'write', 'path': '/x'}]}}
    payload = {
        'tool_name': 'Bash',
        'tool_input': {'command': 'echo hi'},
        'tool_profile': profile,
        'toolframe': {'shell': PWSH},
    }
    assert read(payload) == ('shell', ('bash',), 'echo hi', ())
    payload = {
        'tool_name': 'Write',
        'tool_input': {'file_path': '/w/a.md'},
        'tool_profile': {'name': 'shell', 'input': {'command': 'rm -rf x'}},
    }
    assert read(payload) == ('file', (), None, ('/w/a.md',))


def test_a_shell_profile_with_a_bash_or_sh_program_is_read_in_bash():
    for shell in (GIT_BASH, '/usr/bin/bash', 'bash', 'BASH.EXE', '/bin/sh', 'C:/tools/sh.exe'):
        payload = typed('PreToolUse', 'echo hi', Path('/w'), shell)
        assert read(payload) == ('shell', ('bash',), 'echo hi', ()), shell


def test_a_shell_profile_with_a_pwsh_or_powershell_program_is_read_in_powershell():
    programs = (PWSH, '/usr/bin/pwsh', 'pwsh', 'powershell.exe', 'C:/WINDOWS/PowerShell.EXE')
    for shell in programs:
        payload = typed('PreToolUse', 'echo hi', Path('/w'), shell)
        assert read(payload) == ('shell', ('powershell',), 'echo hi', ()), shell


def test_a_shell_profile_with_another_unknown_or_absent_shell_is_read_in_both():
    both = ('shell', ('bash', 'powershell'), 'echo hi', ())
    for shell in ('unknown', 'cmd.exe', '/bin/zsh', 'C:\\Windows\\System32\\cmd.exe', '', None):
        assert read(typed('PreToolUse', 'echo hi', Path('/w'), shell)) == both, shell
    base = typed('PreToolUse', 'echo hi', Path('/w'))
    for extension in (None, 'bash', ['bash'], {'shell': 7}, {'shell': None}):
        payload = dict(base)
        if extension is None:
            del payload['toolframe']
        else:
            payload['toolframe'] = extension
        assert read(payload) == both, extension


def test_the_program_name_is_read_after_either_separator_on_every_system():
    for shell in ('C:\\Git\\bin/bash.exe', 'C:/Program Files/PowerShell/7\\pwsh.exe'):
        call = tool_call.read_call(typed('PreToolUse', 'x', Path('/w'), shell))
        assert len(call.dialects) == 1, shell
    assert tool_call.read_call(typed('PreToolUse', 'x', Path('/w'), 'bash\\')).dialects == (
        'bash',
        'powershell',
    )


def test_the_program_name_is_taken_without_splitting_the_whole_value():
    """The name is the part after the last separator, found without building one string per
    separator: a value of a million separators is read in both dialects with no list of a
    million parts (a list's pointers alone would take about 8 MB)."""
    shell = '/' * 1_000_000 + '\\' * 1_000_000
    tracemalloc.start()
    try:
        assert tool_call.dialects(shell) == ('bash', 'powershell')
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < 1_000_000, peak
    assert tool_call.dialects('/' * 1_000_000 + 'pwsh.exe') == ('powershell',)


def test_a_file_modify_profile_is_a_file_call_on_every_path_from_and_to():
    operations = [
        {'kind': 'write', 'path': '/w/new.ts'},
        {'kind': 'edit', 'path': '/w/old.ts'},
        {'kind': 'move', 'from': '/w/old.ts', 'to': '/w/renamed.ts'},
        {'kind': 'delete', 'path': '/w/unused.ts'},
    ]
    payload = {
        'tool_name': 'apply_patch',
        'tool_input': {'patch': '...'},
        'tool_profile': {'name': 'file.modify', 'input': {'operations': operations}},
    }
    paths = ('/w/new.ts', '/w/old.ts', '/w/old.ts', '/w/renamed.ts', '/w/unused.ts')
    assert read(payload) == ('file', (), None, paths)


def test_anything_else_is_no_call():
    shell_profile = {'name': 'shell', 'input': {'command': 'ls'}}
    for payload in (
        None,
        'Bash',
        [1, 2],
        {},
        {'tool_name': 'Bash', 'tool_input': 'ls'},
        {'tool_name': 'Bash', 'tool_input': {'command': ['ls']}},
        {'tool_name': 'PowerShell', 'tool_input': {}},
        {'tool_name': 'Edit', 'tool_input': {'file_path': 3}},
        {'tool_name': 'Edit', 'tool_input': None},
        {'tool_name': 'Read', 'tool_input': {'file_path': '/w/a.md'}},
        {'tool_name': 'shell', 'tool_input': {'command': 'ls'}},
        {'tool_name': 'shell', 'tool_input': {'command': 'ls'}, 'tool_profile': 'shell'},
        {'tool_name': 'shell', 'tool_input': {}, 'tool_profile': {'name': 'shell'}},
        {'tool_name': 'shell', 'tool_profile': {'name': 'shell', 'input': 'ls'}},
        {'tool_name': 'shell', 'tool_profile': {'name': 'shell', 'input': {'command': 3}}},
        {'tool_name': 'shell', 'tool_profile': {'name': 'shell', 'input': {}}},
        {'tool_name': 'read', 'tool_profile': {'name': 'file.read', 'input': {'path': '/a'}}},
        {'tool_name': 'x', 'tool_profile': {'name': 'mcp', 'input': {'command': 'ls'}}},
        {'tool_name': 'x', 'tool_profile': {'name': 'file.modify', 'input': {'operations': 'x'}}},
        {'tool_name': ['Bash'], 'tool_input': {'command': 'ls'}},
        {'tool_name': None, 'tool_profile': None},
    ):
        assert tool_call.read_call(payload) is None, payload
    assert tool_call.read_call({'tool_name': 'shell', 'tool_profile': shell_profile})


# ------------------------------------------- both gates on each shell value


def test_series_guard_on_a_shell_profile_decides_for_each_shell_value():
    for shell in SHELL_VALUES:
        with world() as w:
            cwd = w.repo('or', 'https://github.com/o/r.git')
            assert series_pre(w, CREATE, cwd, shell) == 'allow', shell
            record_create(w, cwd, shell)
            assert series_pre(w, CREATE, cwd, shell) == 'deny', shell
            other = w.repo('other', 'https://github.com/o/other.git')
            assert series_pre(w, 'gh pr create --fill', other, shell) == 'allow', shell


def test_owner_acts_gate_on_a_shell_profile_decides_for_each_shell_value():
    for shell in SHELL_VALUES:
        with world() as w:
            prompt(w, GO_ON)
            assert owner_pre(w, PLUGIN_ACT, shell) == 'deny', shell
            prompt(w, PLUGIN_OK)
            assert owner_pre(w, PLUGIN_ACT, shell) == 'allow', shell


# ---------------------------------------------- the pack tests' listed rows


def test_series_guard_allows_the_listed_rows_under_two_dialects():
    """The series pack lists commands the core denies and the two-dialect reading lets pass:
    `series_guard` denies a typed call only when the reading in each dialect denies."""
    rows = listed_rows(SERIES_PACK_TEST)
    for command, dialect, _reason in rows:
        for shell in ('unknown', None):
            with world() as w:
                other = w.repo('stack', 'https://github.com/me/stack.git')
                target = w.repo('or', 'https://github.com/o/r.git')
                record_native_create(w, target)
                tool = NATIVE[dialect]
                assert native_pre(w, SERIES, tool, {'command': command}, other) == 'deny', command
                assert series_pre(w, command, other, shell) == 'allow', (command, shell)


def test_owner_acts_gate_denies_the_listed_rows_under_two_dialects():
    """The owner-acts pack lists commands the core allows and the second dialect's reading
    denies: `owner_acts_gate` denies a typed call when the reading in either dialect denies."""
    rows = listed_rows(OWNER_PACK_TEST)
    for command, dialect, _reason in rows:
        other = 'bash' if dialect == 'powershell' else 'powershell'
        with world() as w:
            prompt(w, GO_ON)
            tool = NATIVE[other]
            assert native_pre(w, OWNER, tool, {'command': command}, w.work) == 'allow', command
            for shell in ('unknown', None):
                assert owner_pre(w, command, shell) == 'deny', (command, shell)
            one = GIT_BASH if other == 'bash' else PWSH
            assert owner_pre(w, command, one) == 'allow', command


# ----------------------------------------------------------- named cases


def test_series_guard_allows_a_powershell_keel_series_declaration_after_a_recorded_create():
    command = "$env:KEEL_SERIES='none:x'; gh pr create"
    with world() as w:
        cwd = w.repo('or', 'https://github.com/o/r.git')
        record_create(w, cwd)
        assert native_pre(w, SERIES, 'Bash', {'command': command}, cwd) == 'deny'
        for shell in ('unknown', None, PWSH):
            assert series_pre(w, command, cwd, shell) == 'allow', shell
        assert series_pre(w, command, cwd, GIT_BASH) == 'deny'


def test_owner_acts_gate_denies_a_file_modify_write_to_a_governed_file_without_a_naming_sentence():
    with world() as w:
        prompt(w, GO_ON)
        governed = str(w.governed / 'CLAUDE.md')
        for operations in (
            [{'kind': 'write', 'path': governed}],
            [{'kind': 'edit', 'path': str(w.work / 'a.md')}, {'kind': 'edit', 'path': governed}],
            [{'kind': 'move', 'from': str(w.work / 'b.md'), 'to': governed}],
        ):
            payload = native(
                'PreToolUse',
                'write',
                {'filePath': governed, 'content': 'x'},
                w.work,
                tool_profile={'name': 'file.modify', 'input': {'operations': operations}},
            )
            proc = w.run(OWNER, '--pre-tool-use', payload)
            assert decision(proc) == 'deny', operations
            assert 'CLAUDE.md' in proc.stdout.decode('utf-8')
        plain = [{'kind': 'write', 'path': str(w.work / 'a.md')}]
        payload = native(
            'PreToolUse',
            'write',
            {'filePath': plain[0]['path']},
            w.work,
            tool_profile={'name': 'file.modify', 'input': {'operations': plain}},
        )
        assert decision(w.run(OWNER, '--pre-tool-use', payload)) == 'allow'
        prompt(w, CLAUDE_MD_OK)
        payload['tool_profile']['input']['operations'] = [{'kind': 'write', 'path': governed}]
        assert decision(w.run(OWNER, '--pre-tool-use', payload)) == 'allow'


class _ManualClock:
    """A clock for the gate that moves only when a test moves it (`advance`), so a deadline
    passes at a point the test sets, however loaded the machine is."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@contextlib.contextmanager
def _timing(budget: float, ceiling: float, clock: _ManualClock):
    saved = gate.NEW_READER_BUDGET, gate.HOOK_CEILING, gate._clock
    gate.NEW_READER_BUDGET, gate.HOOK_CEILING, gate._clock = budget, ceiling, clock
    try:
        yield
    finally:
        gate.NEW_READER_BUDGET, gate.HOOK_CEILING, gate._clock = saved


_UNIT = 0.005  # seconds of the gate's clock one unit of `_WorkingReader`'s work takes


class _WorkingReader:
    """A new reader with the given seconds of work per call on `clock` (one value per call,
    the last one repeated), in units of `_UNIT`, passing the gate's checkpoint before each
    unit as the real reader does; it finds nothing. `runs` holds (dialect, seconds worked,
    stopped) per call: stopped is True when the checkpoint ended the work before it was
    done."""

    def __init__(self, clock: _ManualClock, *caps: float):
        self.clock, self.caps, self.runs = clock, caps, []

    def __call__(self, command, shell, cwd, depth=0):
        cap = self.caps[min(len(self.runs), len(self.caps) - 1)]
        units, done, stopped = round(cap / _UNIT), 0, True
        try:
            while done < units:
                gate._checkpoint()
                self.clock.advance(_UNIT)
                done += 1
            stopped = False
        finally:
            self.runs.append((shell, done * _UNIT, stopped))
        return []


@contextlib.contextmanager
def _new_reader(reader):
    real = gate.read_shell_acts
    gate.read_shell_acts = reader
    try:
        yield
    finally:
        gate.read_shell_acts = real


def _inproc(w: World, payload: dict, flag: str, module=gate):
    """A gate's `main` in this process, with the environment and streams a hook run has."""
    saved, out = dict(os.environ), io.BytesIO()
    stdout = io.TextIOWrapper(out, encoding='cp1252')
    stdin = io.TextIOWrapper(io.BytesIO(json.dumps(payload).encode('utf-8')), encoding='utf-8')
    streams = sys.stdin, sys.stdout
    try:
        os.environ.clear()
        os.environ.update(w.env())
        sys.stdin, sys.stdout = stdin, stdout
        code = module.main([flag])
        stdout.flush()
    finally:
        sys.stdin, sys.stdout = streams
        os.environ.clear()
        os.environ.update(saved)
    return subprocess.CompletedProcess([flag], code, out.getvalue(), b'')


class _FailingReader:
    """A new reader that raises on every call; `runs` holds the dialect of each call."""

    def __init__(self):
        self.runs = []

    def __call__(self, command, shell, cwd, depth=0):
        self.runs.append(shell)
        raise RuntimeError('a defect of the new reader')


def _stops(log: list[dict]) -> list[tuple[str, str]]:
    return [(e['reader'], e['error']) for e in log if e.get('event') == 'reader-timeout']


def _reader_stops(log: list[dict]) -> list[tuple[str, str, str | None]]:
    """The `reader-stop` lines: dialect, decision, and the exception type of a failure."""
    return [
        (e['dialect'], e['decision'], e.get('error'))
        for e in log
        if e.get('event') == 'reader-stop'
    ]


def _reason(proc) -> str:
    return json.loads(proc.stdout.decode('utf-8'))['hookSpecificOutput']['permissionDecisionReason']


# The stops below are shown by the reading's recorded state (which reading ran, whether it
# stopped before its reader's work was done, and how much of the gate's clock it used), on a
# clock only the stand-in reader moves; no verdict depends on elapsed time.


def _ran(reader: _WorkingReader, expected: list[tuple[str, float, bool]]) -> None:
    """`reader.runs` is `expected`: the same dialects and stops, each reading's seconds worked
    within one unit of the expected seconds of the gate's clock."""
    runs = reader.runs
    assert [(shell, stopped) for shell, _, stopped in runs] == [
        (shell, stopped) for shell, _, stopped in expected
    ], runs
    for (_, worked, _), (_, seconds, _) in zip(runs, expected, strict=True):
        assert abs(worked - seconds) <= _UNIT + 1e-9, (runs, expected)


def test_owner_acts_gate_denies_a_typed_call_whose_first_reading_its_budget_stops():
    """The reader works 3 s, the budget is 0.3 s and the ceiling 6 s: a first reading that
    stops before its 3 s of work is stopped by the budget."""
    assert gate._frozen_reader() is not None  # the 0.31.0 copy loaded before the timed run
    clock = _ManualClock()
    reader = _WorkingReader(clock, 3.0)
    with world() as w, _timing(budget=0.3, ceiling=6.0, clock=clock), _new_reader(reader):
        _inproc(w, native('UserPromptSubmit', 'x', {}, w.work, prompt=GO_ON), '--prompt-submit')
        proc = _inproc(w, typed('PreToolUse', 'echo ok', w.work, 'unknown'), '--pre-tool-use')
        assert decision(proc) == 'deny'
        # stopped at its 0.3 s budget, with most of its 3 s of work and of the ceiling left
        _ran(reader, [('bash', 0.3, True)])
        assert _stops(w.owner_log()) == [('new', 'ReaderTimeoutError')], w.owner_log()
        assert _reader_stops(w.owner_log()) == [('bash', 'deny', None)], w.owner_log()
        assert 'ran out of time or failed' in _reason(proc)
        # the Claude Code path keeps its rule: a stopped new reader leaves the 0.31.0 allow
        proc = _inproc(
            w, native('PreToolUse', 'Bash', {'command': 'echo ok'}, w.work), '--pre-tool-use'
        )
        assert decision(proc) == 'allow'


def test_owner_acts_gate_denies_a_typed_call_whose_second_reading_the_ceiling_stops():
    """The first reading works 0.3 s and the second 30 s, under a 60 s budget and a 3 s
    ceiling: a second reading that stops before its 30 s of work is stopped by the ceiling."""
    assert gate._frozen_reader() is not None  # the 0.31.0 copy loaded before the timed run
    clock = _ManualClock()
    reader = _WorkingReader(clock, 0.3, 30.0)
    with world() as w, _timing(budget=60.0, ceiling=3.0, clock=clock), _new_reader(reader):
        _inproc(w, native('UserPromptSubmit', 'x', {}, w.work, prompt=GO_ON), '--prompt-submit')
        proc = _inproc(w, typed('PreToolUse', 'echo ok', w.work), '--pre-tool-use')
        assert decision(proc) == 'deny'
        # the second reading stopped where the 3 s ceiling fell, with its 60 s budget left
        _ran(reader, [('bash', 0.3, False), ('powershell', 2.7, True)])
        assert _stops(w.owner_log()) == [('new', 'ReaderTimeoutError')], w.owner_log()
        assert _reader_stops(w.owner_log()) == [('powershell', 'deny', None)], w.owner_log()


def test_owner_acts_gate_denies_a_typed_call_whose_new_reader_fails_and_says_so():
    """A new reader that raises denies a typed call, as one that runs out of time does; the
    reason covers both causes, and the `reader-stop` line names the exception's type."""
    reader = _FailingReader()
    with world() as w, _new_reader(reader):
        proc = _inproc(w, typed('PreToolUse', 'echo ok', w.work, 'unknown'), '--pre-tool-use')
        assert decision(proc) == 'deny'
        assert reader.runs == ['bash'], reader.runs
        assert 'ran out of time or failed' in _reason(proc)
        assert _reader_stops(w.owner_log()) == [('bash', 'deny', 'RuntimeError')], w.owner_log()
        # the Claude Code path keeps its rule: a failed new reader leaves the 0.31.0 allow
        proc = _inproc(
            w, native('PreToolUse', 'Bash', {'command': 'echo ok'}, w.work), '--pre-tool-use'
        )
        assert decision(proc) == 'allow'


def test_series_guard_keeps_the_lines_of_creates_read_before_an_error_on_a_claude_code_call():
    """A Claude Code call is read in one dialect, and its log lines are written as they are
    produced: when a later create raises (`main` swallows it and allows), the lines of the
    creates read before it stay in the log, as before the shared reader."""
    command = 'gh pr create -R o/r --title t && gh pr create -R o/other --title t'
    real, calls = guard.key_for, []

    def key_for(create):
        calls.append(create)
        if len(calls) > 1:
            raise RuntimeError('an error on the second create')
        return real(create)

    with world() as w:
        guard.key_for = key_for
        try:
            payload = native('PreToolUse', 'Bash', {'command': command}, w.work)
            proc = _inproc(w, payload, '--pre-tool-use', guard)
        finally:
            guard.key_for = real
        assert proc.returncode == 0 and proc.stdout == b'', proc
        assert len(calls) == 2, calls
        lines = [(e['tool'], e['repo'], e['decision']) for e in w.series_log()]
        assert lines == [('Bash', 'o/r', 'allow')], w.series_log()


def test_a_shell_tool_with_no_profile_is_allowed_with_no_output():
    with world() as w:
        cwd = w.repo('or', 'https://github.com/o/r.git')
        record_create(w, cwd)
        prompt(w, GO_ON)
        for script, command in ((SERIES, CREATE), (OWNER, PLUGIN_ACT)):
            payload = typed('PreToolUse', command, cwd, 'unknown')
            del payload['tool_profile']
            silent(w.run(script, '--pre-tool-use', payload))


def test_series_guard_without_tool_call_decides_claude_code_payloads_as_today():
    with world() as w:
        script = copy_without_reader(w) / 'series_guard.py'
        cwd = w.repo('or', 'https://github.com/o/r.git')
        for tool in ('Bash', 'PowerShell'):
            assert native_pre(w, script, tool, {'command': CREATE}, cwd) == 'allow', tool
        record_native_create(w, cwd, script=script)
        for tool in ('Bash', 'PowerShell'):
            assert native_pre(w, script, tool, {'command': CREATE}, cwd) == 'deny', tool
        # with no reader, a typed call is not a call the guard reads
        assert series_pre(w, CREATE, cwd, 'unknown', script=script) == 'allow'
        assert series_pre(w, CREATE, cwd, 'unknown') == 'deny'


def test_owner_acts_gate_without_tool_call_decides_claude_code_payloads_as_today():
    with world() as w:
        script = copy_without_reader(w) / 'owner_acts_gate.py'
        prompt(w, GO_ON, script)
        claude_md = {'file_path': str(w.governed / 'CLAUDE.md'), 'content': 'x'}
        assert native_pre(w, script, 'Bash', {'command': PLUGIN_ACT}, w.work) == 'deny'
        assert native_pre(w, script, 'PowerShell', {'command': PLUGIN_ACT}, w.work) == 'deny'
        assert native_pre(w, script, 'Write', claude_md, w.work) == 'deny'
        assert native_pre(w, script, 'Bash', {'command': 'echo ok'}, w.work) == 'allow'
        assert owner_pre(w, PLUGIN_ACT, 'unknown', script) == 'allow'
        assert owner_pre(w, PLUGIN_ACT, 'unknown') == 'deny'
        prompt(w, PLUGIN_OK, script)
        assert native_pre(w, script, 'Bash', {'command': PLUGIN_ACT}, w.work) == 'allow'


def test_series_guard_with_pythonsafepath_denies_a_typed_second_create():
    safe = {'PYTHONSAFEPATH': '1'}
    with world() as w:
        cwd = w.repo('or', 'https://github.com/o/r.git')
        record_create(w, cwd, 'unknown', env=safe)
        assert series_pre(w, CREATE, cwd, 'unknown', env=safe) == 'deny'


if __name__ == '__main__':
    for _name, _fn in sorted(globals().items()):
        if _name.startswith('test_') and callable(_fn):
            _fn()
    print('ok: tool_call reads Claude Code names as before and typed calls by their profile')
