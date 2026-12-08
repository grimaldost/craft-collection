"""The call a hook payload asks for: its kind, the shell dialects to read its command in, the
command, and the file paths it changes.

    from tool_call import read_call
    call = read_call(payload)  # None, or Call(kind, dialects, command, paths)

Why. `series_guard` and `owner_acts_gate` read a call by Claude Code's tool names, and choose
the shell dialect from the name. On another harness, an adapter that runs these hooks as
published gives the call's native tool name (`shell`, `write`) and a `tool_profile`, the
portable view of the call that the Agent Plugins draft defines, and names the program that will
read the command in its extension object, `toolframe.shell`. This module is the one reading of
both shapes that the two gates share.

How. Claude Code's names keep the reading the gates had:

- `Bash`: a `shell` call read in bash, the command from `tool_input.command`; `PowerShell`: the
  same, read in PowerShell;
- `Edit`, `Write` and `MultiEdit`: a `file` call on `tool_input.file_path`; `NotebookEdit`: on
  `tool_input.notebook_path`.

Any other name is read by its `tool_profile` alone, as the draft says a handler must:

- profile `shell` with a string `input.command`: a `shell` call, read in bash when
  `toolframe.shell` names a program whose file name, without its extension and case-folded, is
  `bash` or `sh`; in PowerShell for `pwsh` or `powershell`; and in both, bash first, for any
  other value, for `unknown` and when it is absent. The file name is the part after the last
  `/` or backslash, so a value reads the same on every system;
- profile `file.modify`: a `file` call on every `path`, `from` and `to` of its operations.

Anything else, a `tool_input` or `tool_profile` that is not an object included, is no call, and
the gates allow it. Standard library only; it reads the payload and nothing else, and never
raises on a payload's shape.
"""

from __future__ import annotations

import re
from typing import NamedTuple

BOTH = ('bash', 'powershell')
NAMED_SHELLS = {'Bash': ('bash',), 'PowerShell': ('powershell',)}
NAMED_FILES = {
    'Edit': 'file_path',
    'Write': 'file_path',
    'MultiEdit': 'file_path',
    'NotebookEdit': 'notebook_path',
}
PROGRAMS = {'bash': ('bash',), 'sh': ('bash',), 'pwsh': ('powershell',)}
PROGRAMS['powershell'] = ('powershell',)
OPERATION_PATHS = ('path', 'from', 'to')
_SEPARATOR = re.compile(r'[\\/]')


class Call(NamedTuple):
    """One call: `kind` is `shell` or `file`; a shell call has its `dialects` (`bash`,
    `powershell`) and its `command`, a file call its `paths`."""

    kind: str
    dialects: tuple[str, ...]
    command: str | None
    paths: tuple[str, ...]


def dialects(shell: object) -> tuple[str, ...]:
    """The dialects to read a command in when `shell` names the program that reads it."""
    if not isinstance(shell, str):
        return BOTH
    name = _SEPARATOR.split(shell)[-1]
    stem, dot, _ = name.rpartition('.')
    if dot and stem:
        name = stem
    return PROGRAMS.get(name.casefold(), BOTH)


def read_call(payload: object) -> Call | None:
    """The call `payload` asks for, or None when it asks for no call the gates read."""
    if not isinstance(payload, dict):
        return None
    tool_name = payload.get('tool_name')
    if isinstance(tool_name, str) and (tool_name in NAMED_SHELLS or tool_name in NAMED_FILES):
        return _by_name(tool_name, payload.get('tool_input'))
    return _by_profile(payload.get('tool_profile'), payload.get('toolframe'))


def _by_name(tool_name: str, tool_input: object) -> Call | None:
    if not isinstance(tool_input, dict):
        return None
    if tool_name in NAMED_SHELLS:
        command = tool_input.get('command')
        if not isinstance(command, str):
            return None
        return Call('shell', NAMED_SHELLS[tool_name], command, ())
    path = tool_input.get(NAMED_FILES[tool_name])
    return Call('file', (), None, (path,)) if isinstance(path, str) else None


def _by_profile(profile: object, extension: object) -> Call | None:
    if not isinstance(profile, dict) or not isinstance(profile.get('input'), dict):
        return None
    name, data = profile.get('name'), profile['input']
    if name == 'shell':
        command = data.get('command')
        if not isinstance(command, str):
            return None
        shell = extension.get('shell') if isinstance(extension, dict) else None
        return Call('shell', dialects(shell), command, ())
    if name == 'file.modify':
        operations = data.get('operations')
        if not isinstance(operations, list):
            return None
        paths = tuple(
            operation[key]
            for operation in operations
            if isinstance(operation, dict)
            for key in OPERATION_PATHS
            if isinstance(operation.get(key), str)
        )
        return Call('file', (), None, paths)
    return None
