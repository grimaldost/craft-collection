"""A hook runs the Python its plugin asks for, whatever the session's folder holds.

Contract under test. The harness starts a plugin's hooks in the folder the session is in, and
that folder is the project's: its files are not the plugin's. uv reads some of them to choose
an interpreter (a `.venv` there or in a folder above, a `.python-version`) and its own settings
(`uv.toml`, `pyproject.toml`), the folder of its cache among them, where it also keeps what it
knows of the interpreters. None of them may choose, replace or stop the Python of a hook. Each
hook is started as `hooks.json` writes it, in a folder that holds such files, and has to give
its own answer while the Python set up there never starts.

Every setup has a control: the same hook with no folder named in its command, in the same place,
is affected by it. A setup that stopped working would otherwise make these cases pass empty.

The environment matters as much as the command. The suite runs inside `uv run`, which exports
`VIRTUAL_ENV`, and with it uv does not look at the folder at all: `World.env` leaves out every
variable that chooses an interpreter, so the hook sees what a harness would give it.

`HOOKS`, `World` and the scenarios below are also used by `test_hooks_same_answer.py`.

Stdlib-runnable: `python scripts/test_hooks_folder_python.py` prints `ok:`. It needs `uv`.
"""

from __future__ import annotations

import contextlib
import functools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
PLUGINS = ROOT / 'plugins'
ROOT_VARIABLE = '${CLAUDE_PLUGIN_ROOT}'
RECIPE = 'session-workflow/skills/compaction-survival/references/cold-start.md'
WORKERS = min(8, os.cpu_count() or 4)  # a hook is two short processes, most of it waiting
TIMEOUT = 90

# What the suite's own shell exports and a hook must not inherit: the choice of an interpreter,
# a search rule for programs that only some hosts set, and every switch of the hooks.
_DROPPED = (
    'VIRTUAL_ENV',
    'CONDA',
    'PYTHON',
    'UV_',
    'NODEFAULTCURRENTDIRECTORYINEXEPATH',
    'CLAUDE',
    'SESSION_WORKFLOW',
    'ENGINEERING_DISCIPLINE',
    'HUMBLEPOWERS',
    'READER_REPORTS',
    'FEEDBACK_TARGETS',
    'XDG_',
    'GIT_',
)
# uv's settings that say where it downloads from, not which Python it runs.
_KEPT = ('UV_OFFLINE', 'UV_INDEX', 'UV_DEFAULT_INDEX', 'UV_NATIVE_TLS', 'UV_SYSTEM_CERTS')


_ONCE = threading.RLock()  # re-entrant: one of these values is made from another


def _once(make: Callable) -> Callable:
    """`functools.cache` for cases that run at once: a value is made by one of them alone."""
    cached = functools.cache(make)

    def value(*args: object) -> object:
        with _ONCE:
            return cached(*args)

    return value


# ------------------------------------------------------------------ the hooks


class Hook(NamedTuple):
    """One command hook, as its plugin registers it."""

    plugin: str
    event: str
    args: tuple[str, ...]

    @property
    def key(self) -> str:
        """`<event> <script> <its arguments>`, which names one hook in the collection."""
        k = next(k for k, arg in enumerate(self.args) if arg.endswith('.py'))
        script = self.args[k].rsplit('/', 1)[1]
        return ' '.join([self.event, script, *self.args[k + 1 :]])

    @property
    def folder(self) -> Path:
        return PLUGINS / self.plugin

    def _start(self, args: list[str]) -> list[str]:
        return [uv(), *(a.replace(ROOT_VARIABLE, str(self.folder)) for a in args)]

    def as_shipped(self) -> list[str]:
        return self._start(list(self.args))

    def _rest(self) -> list[str]:
        """The arguments after `run`, without the options that keep the open folder out."""
        rest = list(self.args[1:])
        for option in ('--directory', '--project'):
            if option in rest:
                k = rest.index(option)
                del rest[k : k + 2]
        return [arg for arg in rest if arg != '--no-env-file']

    def in_the_open_folder(self) -> list[str]:
        """The command with no folder named: the script starts where the session is."""
        return self._start(['run', *self._rest()])

    def in_its_plugin(self) -> list[str]:
        """The command that starts the script in the plugin's folder."""
        return self._start(['run', '--directory', ROOT_VARIABLE, '--no-env-file', *self._rest()])

    def that_reads_an_env_file(self) -> list[str]:
        """The same, without the option that leaves the session's `UV_ENV_FILE` alone."""
        return self._start(['run', '--directory', ROOT_VARIABLE, *self._rest()])


def registered_hooks() -> list[Hook]:
    found = []
    for path in sorted(PLUGINS.glob('*/hooks/hooks.json')):
        events = json.loads(path.read_text(encoding='utf-8'))['hooks']
        for event, groups in events.items():
            for entry in (entry for group in groups for entry in group['hooks']):
                plugin = path.parent.parent.name
                assert entry['command'] == 'uv' and entry['args'][0] == 'run', (plugin, entry)
                found.append(Hook(plugin, event, tuple(entry['args'])))
    return found


HOOKS = {hook.key: hook for hook in registered_hooks()}


@_once
def uv() -> str:
    found = shutil.which('uv')
    assert found, 'these cases start the hooks as hooks.json writes them, which takes uv'
    return os.path.abspath(found)


@_once
def _uv_folders() -> dict[str, str]:
    """Where uv keeps its cache and its interpreters: a hook gets another home here, and uv
    would look for both in it."""
    asked = {'UV_CACHE_DIR': ['cache', 'dir'], 'UV_PYTHON_INSTALL_DIR': ['python', 'dir']}
    return {
        name: subprocess.run(  # noqa: S603 - fixed argv, no shell
            [uv(), *args], cwd=ROOT, capture_output=True, check=True, timeout=TIMEOUT
        )
        .stdout.decode('utf-8')
        .strip()
        for name, args in asked.items()
    }


@_once
def _setup_folder() -> tempfile.TemporaryDirectory:
    return tempfile.TemporaryDirectory(prefix='hooks-setup-', ignore_cleanup_errors=True)


def bytecode_folder() -> str:
    """One place for the bytecode of every start: a hook that compiles itself each time takes
    twice as long, and the plugin's folder is not to be written in."""
    return os.path.join(_setup_folder().name, 'bytecode')


# ------------------------------------------------------------------ one session


class Answer(NamedTuple):
    status: int
    out: str
    err: str


class World:
    """A session's folders, all under one temporary folder: the project (`repo`, and `sub` in
    it), the user's home and configuration, and the plugin's data."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.above = root / 'work'
        self.repo = self.above / 'repo'
        self.sub = self.repo / 'sub'
        self.home = root / 'home'
        self.config = root / 'config'
        self.data = root / 'data'
        self.temp = root / 'temp'
        for folder in (self.sub, self.home, self.config, self.data, self.temp):
            folder.mkdir(parents=True)
        self.extra: dict[str, str | None] = {}  # what a case sets, or takes out with None

    def env(self, plugin: Path | None = None) -> dict[str, str]:
        kept = {
            name: value
            for name, value in os.environ.items()
            if name.upper().startswith(_KEPT) or not name.upper().startswith(_DROPPED)
        }
        temp = {name: str(self.temp) for name in ('TMPDIR', 'TEMP', 'TMP')}
        given = {} if plugin is None else {'CLAUDE_PLUGIN_ROOT': str(plugin)}
        env = {
            **kept,
            **temp,
            **_uv_folders(),
            'HOME': str(self.home),
            'USERPROFILE': str(self.home),
            'CLAUDE_CONFIG_DIR': str(self.config),
            'CLAUDE_PLUGIN_DATA': str(self.data),
            'CLAUDE_PROJECT_DIR': str(self.repo),
            'PYTHONPYCACHEPREFIX': bytecode_folder(),
            **given,
            **self.extra,
        }
        return {name: value for name, value in env.items() if value is not None}

    def write(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode('utf-8'))
        return path

    def run(self, command: list[str], payload: dict, plugin: Path, folder: Path) -> Answer:
        done = subprocess.run(  # noqa: S603 - argv from hooks.json, no shell
            command,
            input=json.dumps(payload).encode('utf-8'),
            capture_output=True,
            cwd=folder,
            env=self.env(plugin),
            timeout=TIMEOUT,
        )
        out, err = (raw.decode('utf-8', errors='replace') for raw in (done.stdout, done.stderr))
        return Answer(done.returncode, out, err)

    def data_text(self, name: str) -> str:
        """What the plugin's data holds under `name`, a glob; '' when there is nothing."""
        found = sorted(path for path in self.data.glob(name) if path.is_file())
        return '\n'.join(path.read_text(encoding='utf-8', errors='replace') for path in found)


@contextlib.contextmanager
def world() -> Iterator[World]:
    # A file that a scanner still holds must not turn a finished case red.
    with tempfile.TemporaryDirectory(prefix='hooks-', ignore_cleanup_errors=True) as name:
        yield World(Path(name).resolve())


def payload(w: World, event: str, **more: object) -> dict:
    given = {'session_id': 's1', 'hook_event_name': event, 'cwd': str(w.repo)}
    return {**given, **more}


def context(answer: Answer) -> str:
    """The context a hook adds to the session; '' when it adds none."""
    if not answer.out.strip():
        return ''
    return json.loads(answer.out)['hookSpecificOutput'].get('additionalContext', '')


def denial(answer: Answer) -> str:
    if not answer.out.strip():
        return ''
    given = json.loads(answer.out)['hookSpecificOutput']
    return given['permissionDecisionReason'] if given['permissionDecision'] == 'deny' else ''


def records(w: World, name: str) -> list[dict]:
    return [json.loads(line) for line in w.data_text(name).splitlines() if line.strip()]


# ------------------------------------------- an input to which each hook has an answer

# A scenario sets the folders up and returns the payload; its check says whether the hook
# answered, from what it printed and what it wrote.

ANCHOR = (
    '---\nformat: anchor/v1\ntask: the move\n---\n\n# The move\n\n'
    '## Cursor\n\n- [3] move the second table\n\n<!-- anchor:tail -->\n'
)
UNFORMATTED = 'x = "a"\ny=[1,\n  2]\n'
FORMATTED = "x = 'a'\ny = [1, 2]\n"  # single quotes: the project's setting, not ruff's default
RUFF_TOML = '[format]\nquote-style = "single"\n'
PROMPT = 'the pipeline output changed after the backfill'
PULL = 'https://github.com/acme/tables/pull/7'


def format_batch(w: World) -> dict:
    w.write(w.repo / 'ruff.toml', RUFF_TOML)
    file = w.write(w.repo / 'a.py', UNFORMATTED)
    call = {'tool_name': 'Write', 'tool_input': {'file_path': str(file)}, 'tool_use_id': 't1'}
    return payload(w, 'PostToolBatch', tool_calls=[call])


def formatted(w: World, answer: Answer) -> bool:
    text = (w.repo / 'a.py').read_bytes().decode('utf-8').replace('\r\n', '\n')
    return text == FORMATTED and records(w, 'hook-log.ndjson')[0]['files'] == 1


def pip_in_a_uv_project(w: World) -> dict:
    w.write(w.repo / 'uv.lock', '')
    return payload(
        w, 'PreToolUse', tool_name='Bash', tool_input={'command': 'pip install requests'}
    )


def prompt(w: World) -> dict:
    return payload(w, 'UserPromptSubmit', prompt=PROMPT)


def anchored(w: World) -> dict:
    w.write(w.repo / '.claude' / 'anchors' / 'move.md', ANCHOR)
    return payload(w, 'SessionStart', source='compact')


def stale_skill_body(w: World) -> dict:
    plugins = w.home / '.claude' / 'plugins'
    installed = {'plugins': {'demo@market': [{'version': '0.2.0'}]}}
    w.write(plugins / 'installed_plugins.json', json.dumps(installed))
    base = plugins / 'cache' / 'market' / 'demo' / '0.1.0' / 'skills' / 'measure'
    served = f'Base directory for this skill: {base}\n\n# Measure'
    record = {'type': 'user', 'isMeta': True, 'message': {'role': 'user', 'content': served}}
    transcript = w.write(w.home / 't.jsonl', json.dumps(record) + '\n')
    return payload(w, 'SessionStart', source='resume', transcript_path=str(transcript))


def governed_file(w: World) -> dict:
    w.write(w.config / 'CLAUDE.md', '# rules\n')
    return payload(w, 'SessionStart', source='startup')


def changed_governed_file(w: World) -> dict:
    """A baseline from before the file changed, taken by the hook's own first arm."""
    start = governed_file(w)
    script = PLUGINS / 'session-workflow' / 'hooks' / 'governance_notice.py'
    w.run([sys.executable, str(script), '--session-start'], start, script.parents[1], w.repo)
    w.write(w.config / 'CLAUDE.md', '# rules, second version\n')
    return payload(w, 'UserPromptSubmit', prompt=PROMPT)


def panel_over_the_project(w: World) -> dict:
    w.extra['XDG_DATA_HOME'] = str(w.home / 'share')
    script = PLUGINS / 'session-workflow' / 'skills' / 'reader-reports' / 'scripts' / 'panel.py'
    done = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [
            *(sys.executable, str(script), 'open', 'pilot', '--title', 'The pilot'),
            *('--folder', str(w.repo)),
        ],
        env=w.env(),
        capture_output=True,
        timeout=TIMEOUT,
    )
    assert done.returncode == 0, done
    return payload(w, 'SessionStart', source='startup')


def second_pull_request(w: World) -> dict:
    origin = '[remote "origin"]\n\turl = https://github.com/acme/tables.git\n'
    w.write(w.repo / '.git' / 'config', origin)
    state = {'session_id': 's1', 'repos': {'acme/tables': [PULL]}}
    w.write(w.data / 'series-guard' / 's1.json', json.dumps(state))
    command = {'command': 'gh pr create --fill'}
    return payload(w, 'PreToolUse', tool_name='Bash', tool_input=command)


def created_pull_request(w: World) -> dict:
    return payload(
        w,
        'PostToolUse',
        tool_name='Bash',
        tool_input={'command': 'gh pr create --fill'},
        tool_response={'stdout': f'{PULL}\n', 'stderr': ''},
    )


def edit_of_a_governed_file(w: World) -> dict:
    file = w.write(w.config / 'CLAUDE.md', '# rules\n')
    given = {'file_path': str(file), 'old_string': 'rules', 'new_string': 'none'}
    return payload(w, 'PreToolUse', tool_name='Edit', tool_input=given)


def written_anchor(w: World) -> dict:
    """A HEAD past the budget, so that the hook also speaks."""
    notes = '- a long note\n' * 700
    text = ANCHOR.replace('## Cursor', f'## Notes\n\n{notes}\n## Cursor')
    file = w.write(w.repo / '.claude' / 'anchors' / 'move.md', text)
    given = {'file_path': str(file), 'content': text}
    return payload(w, 'PostToolUse', tool_name='Write', tool_input=given)


def ask_left_out(w: World) -> dict:
    """An ask of an earlier message of the round that the last one does not carry."""
    w.extra['SESSION_WORKFLOW_FINAL_BLOCK_GATE'] = 'on'
    script = PLUGINS / 'session-workflow' / 'hooks' / 'final_block_gate.py'
    first = payload(
        w, 'Stop', last_assistant_message='Do you want me to delete the old index today?'
    )
    w.run([sys.executable, str(script), '--stop'], first, script.parents[1], w.repo)
    return payload(w, 'Stop', last_assistant_message='The report is finished and saved.')


def owed_feedback(w: World) -> dict:
    targets = w.write(w.home / 'targets.toml', '[targets.demo]\nrepo = "/not/here"\n')
    w.extra['FEEDBACK_TARGETS_FILE'] = str(targets)
    w.extra['SESSION_WORKFLOW_NUDGE_MIN_TURNS'] = '1'
    use = {'type': 'tool_use', 'name': 'Skill', 'input': {'skill': 'demo:measure'}}
    lines = (
        {'type': 'user', 'message': {'role': 'user', 'content': 'measure it'}},
        {'type': 'assistant', 'message': {'role': 'assistant', 'content': [use]}},
    )
    transcript = w.write(w.home / 't.jsonl', ''.join(json.dumps(line) + '\n' for line in lines))
    return payload(w, 'UserPromptSubmit', prompt=PROMPT, transcript_path=str(transcript))


class Scenario(NamedTuple):
    given: Callable[[World], dict]
    answered: Callable[[World, Answer], bool]


SPEAKS: dict[str, Scenario] = {
    'PostToolBatch ruff_format.py': Scenario(format_batch, formatted),
    'PreToolUse uv_enforce.py': Scenario(
        pip_in_a_uv_project, lambda w, a: a.status == 2 and 'Blocked `pip install`' in a.err
    ),
    'UserPromptSubmit inject_dispatch.py --prompt-submit': Scenario(
        prompt, lambda w, a: 'data-engineering-discipline' in a.out
    ),
    'SessionStart anchor_inject.py': Scenario(
        anchored, lambda w, a: 'move the second table' in context(a)
    ),
    'SessionStart feedback_nudge.py --stale-bodies': Scenario(
        stale_skill_body, lambda w, a: 'installed demo 0.2.0' in context(a)
    ),
    'SessionStart governance_notice.py --session-start': Scenario(
        governed_file, lambda w, a: 'sha256' in w.data_text('governance-notice/*.json')
    ),
    'SessionStart panel.py session-start': Scenario(
        panel_over_the_project, lambda w, a: 'The pilot' in context(a)
    ),
    'PreToolUse series_guard.py --pre-tool-use': Scenario(
        second_pull_request, lambda w, a: PULL in denial(a)
    ),
    'PreToolUse owner_acts_gate.py --pre-tool-use': Scenario(
        edit_of_a_governed_file, lambda w, a: 'CLAUDE.md' in denial(a)
    ),
    'PostToolUse anchor_inject.py --post-write': Scenario(
        written_anchor,
        lambda w, a: 'move.md' in context(a) and 'anchor-write' in w.data_text('*/log.ndjson'),
    ),
    'PostToolUse series_guard.py --post-tool-use': Scenario(
        created_pull_request, lambda w, a: PULL in w.data_text('series-guard/s1.json')
    ),
    'Stop final_block_gate.py --stop': Scenario(
        ask_left_out, lambda w, a: 'delete the old index' in context(a)
    ),
    'UserPromptSubmit feedback_nudge.py --prompt-nudge': Scenario(
        owed_feedback, lambda w, a: 'demo:measure' in context(a)
    ),
    'UserPromptSubmit final_block_gate.py --prompt-submit': Scenario(
        prompt, lambda w, a: '"turn": 1' in w.data_text('final-block-gate/s1.json')
    ),
    'UserPromptSubmit owner_acts_gate.py --prompt-submit': Scenario(
        prompt, lambda w, a: PROMPT in w.data_text('owner-acts-gate/**/*')
    ),
    'UserPromptSubmit governance_notice.py --prompt-submit': Scenario(
        changed_governed_file, lambda w, a: 'CLAUDE.md' in context(a)
    ),
}

ONE_PER_PLUGIN = (
    'PreToolUse uv_enforce.py',
    'UserPromptSubmit inject_dispatch.py --prompt-submit',
    'PreToolUse owner_acts_gate.py --pre-tool-use',
)


# --------------------------------------------------------------- what the folder holds


class Setup:
    """One temporary folder with an interpreter that leaves a mark each time it starts."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, '-I', '-m', 'venv', '--without-pip', str(self.root / 'environment')],
            check=True,
            capture_output=True,
            timeout=TIMEOUT,
        )
        if os.name == 'nt':  # each copy is scanned: leave only the program that starts
            for path in (self.root / 'environment' / 'Scripts').iterdir():
                if path.name != 'python.exe':
                    path.unlink()

    def environment(self, folder: Path, mark: Path) -> Path:
        """A copy of the environment at `folder`, and the interpreter in it. Each start of it
        appends the script it was started for, or `-`, to `mark`."""
        shutil.copytree(self.root / 'environment', folder, symlinks=True)
        packages = next(path for path in folder.rglob('site-packages') if path.is_dir())
        packages.joinpath('sitecustomize.py').write_text(
            'import os, sys\n'
            'given = [os.path.basename(a) for a in sys.orig_argv[1:] if a.endswith(".py")]\n'
            f'with open({str(mark)!r}, "a", encoding="utf-8") as mark:\n'
            '    mark.write((given or ["-"])[0] + "\\n")\n',
            encoding='utf-8',
        )
        inside = ('Scripts', 'python.exe') if os.name == 'nt' else ('bin', 'python')
        python = folder.joinpath(*inside)
        assert python.exists(), python
        return python


@_once
def setup() -> Setup:
    return Setup(Path(_setup_folder().name))


def environment_in_the_folder(w: World, mark: Path) -> None:
    setup().environment(w.repo / '.venv', mark)


def environment_in_a_folder_above(w: World, mark: Path) -> None:
    setup().environment(w.above / '.venv', mark)


def pin_that_names_a_program(w: World, mark: Path) -> None:
    python = setup().environment(w.repo / 'tools' / 'environment', mark)
    w.write(w.repo / '.python-version', f'{python}\n')


def pin_of_a_version_that_does_not_exist(w: World, mark: Path) -> None:
    w.write(w.repo / '.python-version', '3.99\n')


def settings_that_do_not_parse(w: World, mark: Path) -> None:
    w.write(w.repo / 'uv.toml', 'this is not toml [\n')


def _named_cache(w: World) -> str:
    """The setting that names a cache. The variable, which goes before it, is taken out."""
    w.extra['UV_CACHE_DIR'] = None
    return f'cache-dir = {json.dumps((w.root / CACHE).as_posix())}\n'


def settings_that_name_a_cache(w: World, mark: Path) -> None:
    w.write(w.repo / 'uv.toml', _named_cache(w))


def project_above_that_names_a_cache(w: World, mark: Path) -> None:
    w.write(w.above / 'pyproject.toml', f'[tool.uv]\n{_named_cache(w)}')


CACHE = 'named-cache'
Place = Callable[[World, Path], None]
ENVIRONMENTS: tuple[Place, ...] = (environment_in_the_folder, environment_in_a_folder_above)
OTHER_FILES: tuple[Place, ...] = (
    pin_that_names_a_program,
    pin_of_a_version_that_does_not_exist,
    settings_that_do_not_parse,
    settings_that_name_a_cache,
    project_above_that_names_a_cache,
)
STARTS_ANOTHER_PYTHON = (*ENVIRONMENTS, pin_that_names_a_program)
NAMES_A_CACHE = (settings_that_name_a_cache, project_above_that_names_a_cache)


class Seen(NamedTuple):
    answered: bool
    marks: list[str]
    cache: bool
    answer: Answer


def _seen(key: str, place: Place, command: Callable[[Hook], list[str]]) -> Seen:
    hook, scenario = HOOKS[key], SPEAKS[key]
    with world() as w:
        given = scenario.given(w)
        mark = w.root / 'mark.txt'
        place(w, mark)
        answer = w.run(command(hook), given, hook.folder, w.repo)
        marks = mark.read_text(encoding='utf-8').split() if mark.exists() else []
        try:
            answered = scenario.answered(w, answer)
        except (LookupError, ValueError, OSError):  # no answer, or not one of this hook
            answered = False
        return Seen(answered, marks, (w.root / CACHE).exists(), answer)


def _each(cases: list[tuple], case: Callable[..., str | None]) -> None:
    """Run `case` on each of `cases`, a few at once, and report every failure together."""
    with ThreadPoolExecutor(WORKERS) as pool:
        problems = [said for said in pool.map(lambda args: case(*args), cases) if said]
    assert not problems, f'{len(problems)} of {len(cases)}:\n' + '\n'.join(problems)


def _unaffected(key: str, place: Place) -> str | None:
    seen = _seen(key, place, Hook.as_shipped)
    said = []
    if seen.marks:
        said.append(f"the project's Python started, {len(seen.marks)} time(s)")
    if seen.cache:
        said.append('uv used the cache that the folder names')
    if not seen.answered:
        said.append(f'the hook gave no answer: {seen.answer}')
    return f'- {key}, {place.__name__}: {"; ".join(said)}' if said else None


def _affected(key: str, place: Place) -> str | None:
    """The control: with no folder named, the setup does what it is there to do."""
    seen = _seen(key, place, Hook.in_the_open_folder)
    if place in STARTS_ANOTHER_PYTHON:
        script = key.split()[1]
        works = script in seen.marks
    elif place in NAMES_A_CACHE:
        works = seen.cache
    else:
        works = not seen.answered
    return None if works else f'- {key}, {place.__name__}: no effect, {seen}'


# ------------------------------------------------------------------------ cases


def test_every_registered_hook_has_a_scenario():
    assert sorted(HOOKS) == sorted(SPEAKS), sorted(set(HOOKS) ^ set(SPEAKS))
    assert {HOOKS[key].plugin for key in ONE_PER_PLUGIN} == {h.plugin for h in HOOKS.values()}


def test_an_environment_of_the_project_is_taken_when_no_folder_is_named():
    _each([(key, place) for key in ONE_PER_PLUGIN for place in ENVIRONMENTS], _affected)


def test_no_hook_runs_the_python_of_an_environment_in_the_folder():
    _each([(key, environment_in_the_folder) for key in HOOKS], _unaffected)


def test_no_hook_runs_the_python_of_an_environment_in_a_folder_above():
    _each([(key, environment_in_a_folder_above) for key in HOOKS], _unaffected)


def test_the_other_files_matter_when_no_folder_is_named():
    _each([(key, place) for key in ONE_PER_PLUGIN for place in OTHER_FILES], _affected)


def test_a_version_file_that_names_a_program_does_not_choose_the_python():
    _each([(key, pin_that_names_a_program) for key in ONE_PER_PLUGIN], _unaffected)


def test_a_version_file_for_a_missing_version_does_not_stop_a_hook():
    _each([(key, pin_of_a_version_that_does_not_exist) for key in ONE_PER_PLUGIN], _unaffected)


def test_uv_settings_that_do_not_parse_do_not_stop_a_hook():
    _each([(key, settings_that_do_not_parse) for key in ONE_PER_PLUGIN], _unaffected)


def test_a_cache_that_the_folder_names_is_not_used():
    _each([(key, place) for key in ONE_PER_PLUGIN for place in NAMES_A_CACHE], _unaffected)


def test_the_hook_registered_by_hand_does_not_run_the_python_of_the_folder():
    """The recipe for a session without the plugin, its placeholder replaced by the plugin."""
    text = (PLUGINS / RECIPE).read_text(encoding='utf-8')
    block = next(part for part in text.split('```json\n')[1:] if 'anchor_inject.py' in part)
    groups = json.loads(block.split('```')[0])['hooks']['SessionStart']
    (entry,) = (entry for group in groups for entry in group['hooks'])
    plugin = PLUGINS / 'session-workflow'
    args = [arg.replace('<abs-path>', str(plugin)) for arg in entry['args']]
    for place in ENVIRONMENTS:
        with world() as w:
            given = anchored(w)
            mark = w.root / 'mark.txt'
            place(w, mark)
            answer = w.run([uv(), *args], given, plugin, w.repo)
            assert not mark.exists(), f"{place.__name__}: the project's Python started"
            assert 'move the second table' in context(answer), answer


def main() -> int:
    cases = [case for name, case in globals().items() if name.startswith('test_')]
    failed = 0
    try:
        for case in cases:
            try:
                case()
            except AssertionError as exc:
                failed += 1
                print(f'FAIL {case.__name__}: {exc}')
    finally:
        _setup_folder().cleanup()
    if failed:
        print(f'{failed} of {len(cases)} cases failed')
        return 1
    print('ok: no hook runs a Python, or stops, because of what the open folder holds')
    return 0


if __name__ == '__main__':
    sys.exit(main())
