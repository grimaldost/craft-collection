"""validate_plugins.py reads every place a plugin declares a hook or a server in, and every form
in which one runs a module.

Contract under test, beside `test_validate_uv_folder.py`, which holds the rule itself:

- a server that runs code without a script, `python -c`, or a module through uv, `uv run -m`,
  looks for modules in the folder it starts in, as `python -m` does, and is refused;
- `uvx` has no option that names the plugin's folder, so a server that starts it is refused;
- hooks and servers are also read where the manifest holds them itself, as an object or in a
  list, and in each file that the manifest names.

Stdlib-runnable: `python evals/harness/test_validate_plugin_starts.py` prints `ok:`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))

from test_validate_uv_folder import (  # noqa: E402 - beside this file
    FOLDER,
    SCRIPT,
    SERVER,
    _args,
    _errors,
    _hooks,
)

MANIFEST = '.claude-plugin/plugin.json'
CODE = 'import tables'
REST = ('--no-project', '--', 'python', SCRIPT)
GOOD_HOOK = _args('run', '--directory', FOLDER, '--no-env-file', *REST)
BAD_HOOK = _args('run', *REST)
GOOD_SERVER = _args('run', '--project', FOLDER, 'python', SERVER)
BAD_SERVER = _args('run', 'python', SERVER)


def _served(server: dict) -> list[str]:
    return _errors(files={'.mcp.json': {'mcpServers': {'tables': server}}})


def _judged(cases: dict[str, dict], option: str) -> dict[str, bool]:
    """Whether the validator refuses each server for the lack of `option`."""
    return {
        name: any('.mcp.json' in error and option in error for error in _served(server))
        for name, server in cases.items()
    }


# ------------------------------------------------------------ what a server runs


def test_a_server_that_runs_code_without_a_script_needs_the_safe_path():
    refused = {
        'code': _args('-c', CODE, command='python'),
        'code, by uv': _args('run', '--project', FOLDER, 'python', '-c', CODE),
        'after another option': _args('-u', '-X', 'utf8', '-c', CODE, command='python'),
        'in one word': _args('-uc', CODE, command='python3.exe'),
        'a module, in one word': _args('-um', 'tables', command='python'),
    }
    assert all(_judged(refused, '-P').values()), _judged(refused, '-P')
    passed = {
        'safe path': _args('-P', '-c', CODE, command='python'),
        'isolated, in one word': _args('-Ic', CODE, command='python'),
        'the value of an option': _args('-W', '-c', SERVER, command='python'),
        "the script's": _args(SERVER, '-c', CODE, command='python'),
    }
    errors = {name: _served(server) for name, server in passed.items()}
    assert not any(errors.values()), errors


def test_a_server_that_runs_a_module_through_uv_is_refused():
    refused = {
        'short': _args('run', '--project', FOLDER, '-m', 'tables'),
        'long': _args('run', '--project', FOLDER, '--frozen', '--module', 'tables'),
        'in the folder of the plugin': _args('run', '--directory', FOLDER, '-m', 'tables'),
    }
    assert all(_judged(refused, '-P').values()), _judged(refused, '-P')
    passed = {
        "the script's": _args('run', '--project', FOLDER, SERVER, '-m', 'tables'),
        'after the end of the options': _args('run', '--project', FOLDER, '--', 'tables', '-m'),
    }
    errors = {name: _served(server) for name, server in passed.items()}
    assert not any(errors.values()), errors


def test_a_server_that_starts_uvx_is_refused():
    refused = {
        'by its name': _args('tables-server', command='uvx'),
        'with the option of uv run': _args('run', '--directory', FOLDER, 'tables', command='uvx'),
        'by its path': _args('tables-server', command='/usr/local/bin/uvx'),
    }
    assert all(_judged(refused, '--directory').values()), _judged(refused, '--directory')


# ------------------------------------------------------- where a plugin declares


def _in_the_manifest(field: str, value: object, files: dict[str, object]) -> list[str]:
    return _errors(files={MANIFEST: {field: value}, **files})


def _places(field: str, declared: object) -> dict[str, tuple[str, list[str]]]:
    """Each way the manifest declares something: the file to be named, and the errors."""
    file = {'servers/more.json': declared}
    return {
        'an object': ('plugin.json', _in_the_manifest(field, declared, {})),
        'an object in a list': ('plugin.json', _in_the_manifest(field, [declared], {})),
        'a file': ('more.json', _in_the_manifest(field, './servers/more.json', file)),
        'a file in a list': ('more.json', _in_the_manifest(field, ['./servers/more.json'], file)),
    }


def _misjudged(field: str, good: object, bad: object) -> list[str]:
    wrong = []
    for place, (file, errors) in _places(field, bad).items():
        if not any(file in error and '--directory' in error for error in errors):
            wrong.append(f'{place}: not refused, {errors}')
    wrong += [
        f'{place}: refused, {errors}'
        for place, (_, errors) in _places(field, good).items()
        if errors
    ]
    return wrong


def test_hooks_are_read_wherever_the_manifest_declares_them():
    good, bad = (json.loads(_hooks(hook)) for hook in (GOOD_HOOK, BAD_HOOK))
    wrong = _misjudged('hooks', good, bad)
    assert not wrong, wrong


def test_servers_are_read_wherever_the_manifest_declares_them():
    wrong = _misjudged('mcpServers', {'tables': GOOD_SERVER}, {'tables': BAD_SERVER})
    assert not wrong, wrong


def test_a_declared_file_that_is_absent_or_does_not_parse_is_an_error():
    for field in ('hooks', 'mcpServers'):
        errors = _in_the_manifest(field, './servers/gone.json', {})
        assert any('gone.json' in error for error in errors), (field, errors)
        # A file that exists and is no JSON: the script the fixture writes.
        errors = _in_the_manifest(field, './servers/uv_server.py', {})
        assert any('uv_server.py: invalid JSON' in error for error in errors), (field, errors)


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
    print('ok: every declared hook and server is read, in every form that runs a module')
    return 0


if __name__ == '__main__':
    sys.exit(main())
