"""validate_plugins.py refuses a hook or a server that lets uv read the open folder.

Contract under test. A harness starts a plugin's hooks and servers in the session's folder, and
uv looks there for the Python to run. So each one that starts uv names the plugin's folder:

- a hook, in any file the plugin registers hooks in, has `--directory "${CLAUDE_PLUGIN_ROOT}"`
  right after `run`. `--project` is not enough for it: a hook has no project, and with
  `--no-project` uv still takes the environment of the open folder. It also has `--no-env-file`:
  a session may name an env file for its own commands, and uv stops when the plugin has none;
- a server, in `mcpServers` of plugin.json or in `.mcp.json`, has that folder, or
  `--project "${CLAUDE_PLUGIN_ROOT}"` without `--no-project`, which runs the plugin's own
  environment. That takes a `pyproject.toml` in the plugin: without one there is no such
  environment, and uv takes the one of the open folder;
- no other option of uv undoes it: a second folder, another project, Python, settings or env file;
- one that runs a module, `python -m`, has `-P` or `-I`: without them Python looks for the module
  in the folder it starts in first. A script opened by its path needs neither.

A hook is written in two ways, a program with `args` or one shell line in `command`, and both are
read. A hook or a server that starts no uv is left alone. The refusal names the file and the
option that is missing.

The repository's own hooks follow the rule, and so does the recipe that registers one by hand.

Stdlib-runnable: `python evals/harness/test_validate_uv_folder.py` prints `ok:`.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))

import validate_plugins  # noqa: E402 - sys.path set up first
from test_validate_plugins import _make_plugin, _run  # noqa: E402 - beside this file

FOLDER = '${CLAUDE_PLUGIN_ROOT}'
SCRIPT = f'{FOLDER}/hooks/uv_enforce.py'  # a script's name may hold the program's
OPEN = '${CLAUDE_PROJECT_DIR}'
PROGRAM = ['--no-project', '--', 'python', SCRIPT]
REST = ['--no-env-file', *PROGRAM]
QUOTED = f'"{FOLDER}"'
TAIL = f'--no-env-file --no-project -- python "{SCRIPT}"'
RECIPE = 'plugins/session-workflow/skills/compaction-survival/references/cold-start.md'


def _args(*args: str, command: str = 'uv') -> dict:
    return {'type': 'command', 'command': command, 'args': list(args)}


def _line(command: str) -> dict:
    return {'type': 'command', 'command': command}


def _hooks(*hooks: dict) -> str:
    return json.dumps({'hooks': {'PreToolUse': [{'matcher': 'Bash', 'hooks': list(hooks)}]}})


def _errors(
    hooks_json: str | None = None,
    files: dict[str, object] | None = None,
    project: bool = True,
) -> list[str]:
    """The validator's errors on a plugin with these hooks, and `files` (path to content) in it.
    The content of `.claude-plugin/plugin.json` is added to the manifest. The plugin has a
    `pyproject.toml`, unless `project` is false."""
    with tempfile.TemporaryDirectory() as name:
        base = Path(name)
        plugin = _make_plugin(base, hooks_json=hooks_json)
        for folder in ('hooks', 'servers'):
            (plugin / folder).mkdir(exist_ok=True)
        (plugin / 'hooks' / 'uv_enforce.py').write_text('x = 1\n', encoding='utf-8')
        (plugin / 'servers' / 'uv_server.py').write_text('x = 1\n', encoding='utf-8')
        if project:
            metadata = '[project]\nname = "tables"\nversion = "0.1.0"\n'
            (plugin / 'pyproject.toml').write_text(metadata, encoding='utf-8')
        for path, content in (files or {}).items():
            target = plugin / path
            if path == '.claude-plugin/plugin.json':
                content = {**json.loads(target.read_text(encoding='utf-8')), **content}
            target.write_text(json.dumps(content), encoding='utf-8')
        return _run(base)


def _wrongly_judged(
    cases: dict[str, list[str]], file: str, refused: bool, option: str = '--directory'
) -> list[str]:
    """The cases, a name and its errors each, that the validator did not judge as it has to. A
    refusal names the `file` and the `option` that is missing or is one too many."""
    wrong = []
    for name, errors in cases.items():
        named = [e for e in errors if file in e and option in e]
        if bool(named) != refused or (not refused and errors):
            wrong.append(f'{name}: {errors}')
    return wrong


# ------------------------------------------------------------------------- hooks

GOOD_HOOKS = {
    'args': _args('run', '--directory', FOLDER, *REST),
    'one line': _line(f'uv run --directory {QUOTED} {TAIL}'),
    'args, without the settings': _args('run', '--directory', FOLDER, '--no-config', *REST),
    'another program': _args(SCRIPT, command='python3'),
    'another program, one line': _line(f'python3 "{SCRIPT}" --no-uv'),
    'a prompt that names uv': {'type': 'prompt', 'prompt': 'Was uv run without a folder?'},
}

BAD_HOOKS = {
    'no folder': _args('run', *REST),
    'the option with no value': _args('run', '--directory'),
    'the project alone': _args('run', '--project', FOLDER, '--', 'python', SCRIPT),
    'the project, and none': _args('run', '--project', FOLDER, *REST),
    'isolated': _args('run', '--isolated', *REST),
    'another folder': _args('run', '--directory', '${CLAUDE_PROJECT_DIR}', *REST),
    'the folder it starts in': _args('run', '--directory', '.', *REST),
    "the option is the script's": _args('run', *REST, '--directory', FOLDER),
    'not right after run': _args('run', '--no-env-file', '--directory', FOLDER, *PROGRAM),
    'uvx': _args('ruff', 'format', '.', command='uvx'),
    'uv tool run': _args('tool', 'run', 'ruff', 'format', '.'),
    'an option before run': _args('--quiet', 'run', *REST),
    'the program with its extension': _args('run', *REST, command='uv.exe'),
    'the program by its path': _args('run', *REST, command='/usr/local/bin/uv'),
    'one line, no folder': _line(f'uv run {TAIL}'),
    'one line, another folder': _line(f'uv run --directory "$CLAUDE_PROJECT_DIR" {TAIL}'),
    'one line, the project': _line(f'uv run --project {QUOTED} {TAIL}'),
    'one line, uvx': _line('uvx ruff format .'),
    'one line, a variable first': _line(f'UV_OFFLINE=1 uv run {TAIL}'),
    'one line, after another command': _line(f'cd "$HOME" && uv run {TAIL}'),
    'one line, the second of two': _line(f'uv run --directory {QUOTED} {TAIL}; uv run {TAIL}'),
    'one line, quoted program': _line(f'"uv" run {TAIL}'),
}


# One thing wrong in each, and the option that the refusal names.
UNDONE_HOOKS = {
    'no --no-env-file': (_args('run', '--directory', FOLDER, *PROGRAM), '--no-env-file'),
    "--no-env-file is the script's": (
        _args('run', '--directory', FOLDER, *PROGRAM, '--no-env-file'),
        '--no-env-file',
    ),
    'one line, no --no-env-file': (
        _line(f'uv run --directory {QUOTED} --no-project -- python "{SCRIPT}"'),
        '--no-env-file',
    ),
    'another project': (
        _args('run', '--directory', FOLDER, '--no-env-file', '--project', OPEN, *PROGRAM[1:]),
        '--project',
    ),
    'another Python': (
        _args('run', '--directory', FOLDER, '--python', f'{OPEN}/.venv', *REST),
        '--python',
    ),
    'another Python, in one word': (
        _args('run', '--directory', FOLDER, f'--python={OPEN}/.venv', *REST),
        '--python',
    ),
    'another Python, the short option': (
        _args('run', '--directory', FOLDER, '-p', f'{OPEN}/.venv', *REST),
        '-p',
    ),
    'other settings': (
        _args('run', '--directory', FOLDER, '--config-file', f'{OPEN}/uv.toml', *REST),
        '--config-file',
    ),
    'an env file': (
        _args('run', '--directory', FOLDER, '--env-file', f'{OPEN}/.env', *REST),
        '--env-file',
    ),
    'a second folder': (
        _args('run', '--directory', FOLDER, '--directory', OPEN, *REST),
        '--directory',
    ),
    'one line, another Python': (
        _line(f'uv run --directory {QUOTED} --python "$CLAUDE_PROJECT_DIR/.venv" {TAIL}'),
        '--python',
    ),
}

HOOKS_THAT_RUN_A_MODULE = {
    'python': (_args('-m', 'tables', command='python'), True),
    'python, by uv': (
        _args('run', '--directory', FOLDER, *REST[:3], 'python', '-m', 'tables'),
        True,
    ),
    'one line': (_line('python3 -m tables'), True),
    'safe path': (_args('-P', '-m', 'tables', command='python'), False),
    'isolated, by uv': (
        _args('run', '--directory', FOLDER, *REST[:3], 'python', '-I', '-m', 'tables'),
        False,
    ),
    "the option is the script's": (_args(SCRIPT, '-m', 'tables', command='python'), False),
}


def test_an_option_that_undoes_the_folder_of_a_hook_is_refused():
    wrong = []
    for name, (hook, option) in UNDONE_HOOKS.items():
        wrong += _wrongly_judged({name: _errors(_hooks(hook))}, 'hooks.json', True, option)
    assert not wrong, f'{len(wrong)} of {len(UNDONE_HOOKS)}: {wrong}'


def test_a_hook_that_runs_a_module_does_not_look_for_it_where_it_starts():
    wrong = []
    for name, (hook, refused) in HOOKS_THAT_RUN_A_MODULE.items():
        wrong += _wrongly_judged({name: _errors(_hooks(hook))}, 'hooks.json', refused, '-P')
    assert not wrong, f'{len(wrong)} of {len(HOOKS_THAT_RUN_A_MODULE)}: {wrong}'


def test_a_hook_that_names_the_folder_of_its_plugin_passes():
    wrong = _wrongly_judged(
        {name: _errors(_hooks(hook)) for name, hook in GOOD_HOOKS.items()}, 'hooks.json', False
    )
    assert not wrong, wrong


def test_a_hook_that_does_not_is_refused():
    wrong = _wrongly_judged(
        {name: _errors(_hooks(hook)) for name, hook in BAD_HOOKS.items()}, 'hooks.json', True
    )
    assert not wrong, f'{len(wrong)} of {len(BAD_HOOKS)}: {wrong}'


def test_every_hook_of_a_file_is_read():
    good, bad = GOOD_HOOKS['args'], BAD_HOOKS['no folder']
    assert _wrongly_judged({'last': _errors(_hooks(good, bad))}, 'hooks.json', True) == []
    groups = json.loads(_hooks(good))['hooks']
    both = {'hooks': {**groups, 'Stop': [{'hooks': [good]}, {'hooks': [bad]}]}}
    assert _wrongly_judged({'event': _errors(json.dumps(both))}, 'hooks.json', True) == []


def test_a_hooks_file_that_the_manifest_names_is_read():
    for name, refused in (('no folder', True), ('args', False)):
        hook = {**GOOD_HOOKS, **BAD_HOOKS}[name]
        files = {
            '.claude-plugin/plugin.json': {'hooks': './hooks/more.json'},
            'hooks/more.json': json.loads(_hooks(hook)),
        }
        wrong = _wrongly_judged({name: _errors(files=files)}, 'more.json', refused)
        assert not wrong, wrong


# ----------------------------------------------------------------------- servers

SERVER = f'{FOLDER}/servers/uv_server.py'
GOOD_SERVERS = {
    'the folder': _args('run', '--directory', FOLDER, '--no-project', 'python', SERVER),
    "the plugin's own environment": _args('run', '--project', FOLDER, 'python', SERVER),
    'a Python of the plugin': _args(
        *('run', '--directory', FOLDER, '--python', f'{FOLDER}/.venv', '--no-project'),
        *('python', SERVER),
    ),
    'a version of Python': _args('run', '--project', FOLDER, '--python', '3.13', 'python', SERVER),
    'settings of the plugin': _args(
        *('run', '--project', FOLDER, '--config-file', f'{FOLDER}/uv.toml', 'python', SERVER)
    ),
    'another program': {'command': 'node', 'args': [f'{FOLDER}/servers/uv_server.py']},
    'an address': {'type': 'http', 'url': 'https://example.com/uv/run'},
}
BAD_SERVERS = {
    'no folder': _args('run', 'python', SERVER),
    'no project': _args('run', '--no-project', 'python', SERVER),
    'the project, and none': _args('run', '--project', FOLDER, '--no-project', 'python', SERVER),
    'none, and the project': _args('run', '--no-project', '--project', FOLDER, 'python', SERVER),
    'another folder': _args('run', '--directory', '${CLAUDE_PROJECT_DIR}', 'python', SERVER),
    'another project': _args('run', '--project', '.', 'python', SERVER),
    "the option is the script's": _args('run', 'python', SERVER, '--directory', FOLDER),
}


# One thing wrong in each, and the option that the refusal names.
UNDONE_SERVERS = {
    "the plugin's environment, and another folder": (
        _args('run', '--project', FOLDER, '--directory', OPEN, 'python', SERVER),
        '--directory',
    ),
    "another folder, and the plugin's environment": (
        _args('run', '--directory', OPEN, '--project', FOLDER, 'python', SERVER),
        '--directory',
    ),
    "the plugin's environment, and another Python": (
        _args('run', '--project', FOLDER, '--python', f'{OPEN}/.venv', 'python', SERVER),
        '--python',
    ),
    "the plugin's folder, and another Python": (
        _args('run', '--directory', FOLDER, '--python', f'{OPEN}/.venv', 'python', SERVER),
        '--python',
    ),
    'a Python of the folder it starts in': (
        _args('run', '--project', FOLDER, '-p', '.venv', 'python', SERVER),
        '-p',
    ),
    'other settings': (
        _args('run', '--project', FOLDER, '--config-file', f'{OPEN}/uv.toml', 'python', SERVER),
        '--config-file',
    ),
}


def _declared(server: dict) -> dict[str, tuple[str, dict[str, object]]]:
    """Each place a plugin declares `server` in: the file the refusal names, and the files."""
    servers = {'tables': {key: v for key, v in server.items() if (key, v) != ('type', 'command')}}
    return {
        'plugin.json': ('plugin.json', {'.claude-plugin/plugin.json': {'mcpServers': servers}}),
        '.mcp.json': ('.mcp.json', {'.mcp.json': {'mcpServers': servers}}),
        '.mcp.json, servers alone': ('.mcp.json', {'.mcp.json': servers}),
    }


RUNS_A_MODULE = {
    'python': (_args('-m', 'tables', command='python'), True),
    'python, by uv': (_args('run', '--project', FOLDER, 'python', '-m', 'tables'), True),
    'safe path': (_args('run', '--project', FOLDER, 'python', '-P', '-m', 'tables'), False),
    'isolated': (_args('-I', '-m', 'tables', command='python3'), False),
    'a script by its path': (_args(SERVER, command='python'), False),
    "the option is the script's": (_args(SERVER, '-m', 'tables', command='python'), False),
}


def _servers_wrongly_judged(cases: dict[str, dict], refused: bool) -> list[str]:
    wrong = []
    for name, server in cases.items():
        for place, (file, files) in _declared(server).items():
            judged = {f'{name}, in {place}': _errors(files=files)}
            wrong += _wrongly_judged(judged, file, refused)
    return wrong


def test_a_server_that_names_the_folder_of_its_plugin_passes():
    wrong = _servers_wrongly_judged(GOOD_SERVERS, refused=False)
    assert not wrong, wrong


def test_a_server_that_does_not_is_refused():
    wrong = _servers_wrongly_judged(BAD_SERVERS, refused=True)
    assert not wrong, f'{len(wrong)}: {wrong}'


def test_an_option_that_undoes_the_folder_of_a_server_is_refused():
    wrong = []
    for name, (server, option) in UNDONE_SERVERS.items():
        file, files = _declared(server)['.mcp.json']
        wrong += _wrongly_judged({name: _errors(files=files)}, file, True, option)
    assert not wrong, f'{len(wrong)} of {len(UNDONE_SERVERS)}: {wrong}'


def test_the_environment_of_a_plugin_takes_its_pyproject():
    """Without one, the server names the plugin's folder instead."""
    for name, refused in (("the plugin's own environment", True), ('the folder', False)):
        for place, (file, files) in _declared(GOOD_SERVERS[name]).items():
            judged = {f'{name}, in {place}': _errors(files=files, project=False)}
            wrong = _wrongly_judged(judged, file, refused, 'pyproject.toml')
            assert not wrong, wrong


def test_a_server_that_runs_a_module_does_not_look_for_it_in_the_open_folder():
    wrong = []
    for name, (server, refused) in RUNS_A_MODULE.items():
        for place, (file, files) in _declared(server).items():
            errors = _errors(files=files)
            named = [e for e in errors if file in e and '-P' in e]
            if bool(named) != refused or (not refused and errors):
                wrong.append(f'{name}, in {place}: {errors}')
    assert not wrong, f'{len(wrong)}: {wrong}'


# --------------------------------------------------------------- this repository


def test_every_hook_of_this_repository_names_its_plugin():
    without = []
    for path in sorted(ROOT.glob('plugins/*/hooks/hooks.json')):
        events = json.loads(path.read_text(encoding='utf-8'))['hooks']
        for event, groups in events.items():
            for hook in (hook for group in groups for hook in group['hooks']):
                if hook['args'][:4] != ['run', '--directory', FOLDER, '--no-env-file']:
                    script = next(arg for arg in hook['args'] if arg.endswith('.py'))
                    without.append(f'{event} {script.rsplit("/", 1)[1]}')
    assert not without, f'{len(without)} without the folder or --no-env-file: {without}'


def test_this_repository_passes():
    errors = validate_plugins.validate()
    assert not errors, errors


def test_the_hook_registered_by_hand_names_its_folder():
    """Outside a plugin the variable does not resolve, so the recipe has an absolute path."""
    text = (ROOT / RECIPE).read_text(encoding='utf-8')
    block = next(part for part in text.split('```json\n')[1:] if 'anchor_inject.py' in part)
    groups = json.loads(block.split('```')[0])['hooks']['SessionStart']
    for args in (hook['args'] for group in groups for hook in group['hooks']):
        script = next(arg for arg in args if arg.endswith('.py'))
        assert args[:2] == ['run', '--directory'], args
        assert args[2].startswith('<abs-path>') and script.startswith(args[2]), args
        assert args[3] == '--no-env-file', args


def main() -> int:
    cases = [case for name, case in globals().items() if name.startswith('test_')]
    failed = 0
    for case in cases:
        try:
            case()
        except AssertionError as exc:
            failed += 1
            print(f'FAIL {case.__name__}: {exc}')
    if failed:
        print(f'{failed} of {len(cases)} cases failed')
        return 1
    print('ok: a hook or a server that starts uv names the folder of its plugin')
    return 0


if __name__ == '__main__':
    sys.exit(main())
