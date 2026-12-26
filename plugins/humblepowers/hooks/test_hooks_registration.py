#!/usr/bin/env python3
"""Pins for what humblepowers registers in hooks.json (no pytest required).

The set is closed: the UserPromptSubmit dispatch router and the PreToolUse agent-launch
check, which watches `Agent` alone. 0.18.0 removed the SubagentStop verification gate and
a PreToolUse hint that read the text of `Agent` and `Workflow` calls; neither comes back.
Every script a hook names has to exist in the plugin.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
HOOKS = PLUGIN / 'hooks' / 'hooks.json'
ROOT_VARIABLE = '${CLAUDE_PLUGIN_ROOT}/'
# (event, matcher, script) of every registered hook.
REGISTERED = [
    ('PreToolUse', 'Agent', 'hooks/check_agent_launch.py'),
    ('UserPromptSubmit', None, 'skills/choosing-tools/scripts/inject_dispatch.py'),
]


def _entries() -> list:
    hooks = json.loads(HOOKS.read_text(encoding='utf-8'))['hooks']
    return [
        (event, group.get('matcher'), hook)
        for event, groups in hooks.items()
        for group in groups
        for hook in group['hooks']
    ]


def _script(hook: dict) -> str:
    (script,) = [arg for arg in hook['args'] if arg.endswith('.py')]
    assert script.startswith(ROOT_VARIABLE), script
    return script[len(ROOT_VARIABLE) :]


def test_the_registered_set_is_the_router_and_the_launch_check():
    found = sorted((event, matcher, _script(hook)) for event, matcher, hook in _entries())
    assert found == REGISTERED, found


def test_the_router_command():
    (hook,) = [hook for event, _, hook in _entries() if event == 'UserPromptSubmit']
    script = ROOT_VARIABLE + REGISTERED[1][2]
    args = ['run', '--no-project', '--', 'python', script, '--prompt-submit']
    assert hook == {'type': 'command', 'command': 'uv', 'args': args, 'timeout': 10}, hook


def test_the_launch_check_command_ignores_the_project_and_wraps_the_script():
    # Exit 2 blocks the launch. uv exits 2 on a project's configuration or interpreter pin and
    # Python does when the script is gone: test_check_agent_launch.py runs this command there.
    (hook,) = [hook for event, _, hook in _entries() if event == 'PreToolUse']
    assert (hook['type'], hook['command'], hook['timeout']) == ('command', 'uv', 10), hook
    uv = ['run', '--no-config', '--no-env-file', '--no-project', '--python', '>=3.8']
    uv += ['--', 'python', '-c']
    assert hook['args'][:-2] == uv, hook['args']
    wrapper, script = hook['args'][-2:]
    assert script == ROOT_VARIABLE + REGISTERED[0][2], script
    assert "runpy.run_path(sys.argv[1], run_name='__main__')" in wrapper, wrapper
    assert wrapper.endswith('finally:\n    sys.exit(0)\n'), wrapper


def test_every_named_script_exists():
    for _, _, hook in _entries():
        assert (PLUGIN / _script(hook)).is_file(), _script(hook)


def main() -> int:
    test_the_registered_set_is_the_router_and_the_launch_check()
    test_the_router_command()
    test_the_launch_check_command_ignores_the_project_and_wraps_the_script()
    test_every_named_script_exists()
    print('ok: hooks_registration')
    return 0


if __name__ == '__main__':
    sys.exit(main())
