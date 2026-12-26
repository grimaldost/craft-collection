"""Agent-launch check: a subagent launch names its model and its effort.

    python check_agent_launch.py   # PreToolUse on Agent: the hook payload on stdin

Why. A launch that names no model runs on whatever the machine falls back to: the agent
definition's model, then `CLAUDE_CODE_SUBAGENT_MODEL`, then the session's, which is often the
costliest. Nobody chose it for the task. The trigger is an absent field of the call, never a
reading of the launch's text.

How. A launch whose `model` and `effort` are both non-blank strings passes. Otherwise the
policy key `hook.mode` decides:

- `off`: nothing happens;
- `observe`, the default: one line goes to the log and the launch runs;
- `deny`: the launch is refused, with a reason that names the missing fields, and logged.

An agent type listed in `hook.exempt_agent_types` (default: `fork`, which inherits the
session's model and ignores an override) passes in every mode and is not logged. A type whose
own definition pins a model is listed there by the owner of the machine: this hook reads no
agent definition.

Policy. Each key comes from the machine-local policy file (`MODEL_ROUTES_POLICY`, else
`model-routes/policy.toml` under `$XDG_CONFIG_HOME` or `~/.config`), else from the `policy`
block of the routes file (`MODEL_ROUTES_FILE`, else `routes.json` beside it), else from the
default. The hook has to import on Python 3.8, which has no `tomllib`, so it reads the
`[hook]` table line by line and accepts the two keys in their plain form, each on one line:

    [hook]
    mode = "deny"
    exempt_agent_types = ["fork", "x"]

A value it cannot read, in either file, makes the decision `observe` and is noted in the log:
the hook never refuses a launch on a policy it misread. A variable that names a file which
does not exist counts as a file with both keys unreadable, so an absent routes file matters
only for a key the policy file leaves out. The path is used as written, `~` included. The
reader judges the `[hook]` table alone, so a file that is broken elsewhere can still say
`deny`.

Log. `launch-hook.jsonl` under `MODEL_ROUTES_STATE`, else `model-routes/` under
`$XDG_STATE_HOME` or `~/.local/state`; it holds no text of the launch's prompt and has no size
cap. Launches made at once take turns through a lock on a sibling `.lock` file.

Limits. This script exits 0 on every path, so a crash lets the launch run. The command in
`hooks.json` starts it through a wrapper that does the same when the script itself is missing,
because Claude Code reads exit 2 of a PreToolUse command as a refusal. An error of uv before
it starts Python still ends in exit 2; the plugin README gives the measured cases.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
import time
from pathlib import Path

DEFAULTS = {'mode': 'observe', 'exempt_agent_types': ['fork']}
MODES = ('off', 'observe', 'deny')
FIELDS = ('model', 'effort')
LOCK_WAIT = 2.0  # seconds a launch waits for its turn at the log

# One TOML string on one line, without escapes, and the plain forms of the `[hook]` table.
_STRING = r"""(?:"[^"\\]*"|'[^']*')"""
_END = r'[ \t]*(?:#.*)?'
_HOOK_TABLE = re.compile(r'\[[ \t]*hook[ \t]*\]' + _END)
_MODE = re.compile(r'mode[ \t]*=[ \t]*(' + _STRING + r')' + _END)
_EXEMPT = re.compile(
    r'exempt_agent_types[ \t]*=[ \t]*\[[ \t]*'
    r'((?:' + _STRING + r'(?:[ \t]*,[ \t]*' + _STRING + r')*[ \t]*,?)?)'
    r'[ \t]*\]' + _END
)
# Other spellings of the table: `["hook"]`, `[[hook]]`, `hook.mode = ...`, `hook = {...}`.
_HOOK_HEADER = re.compile(r"""\[\[?[ \t]*["']?hook["']?(?![\w-])""")
_HOOK_KEY = re.compile(r"""["']?hook["']?[ \t]*[.=]""")


# ------------------------------------------------------------------- the paths


def _folder(variable: str, *fallback: str) -> Path:
    base = os.environ.get(variable)
    return (Path(base) if base else Path.home().joinpath(*fallback)) / 'model-routes'


def _config_file(variable: str, name: str) -> Path:
    named = os.environ.get(variable)
    return Path(named) if named else _folder('XDG_CONFIG_HOME', '.config') / name


def log_path() -> Path:
    named = os.environ.get('MODEL_ROUTES_STATE')
    folder = Path(named) if named else _folder('XDG_STATE_HOME', '.local', 'state')
    return folder / 'launch-hook.jsonl'


# ------------------------------------------------------------------ the policy


def _read_text(path: Path) -> str | None:
    """The file's text, or None when there is no such file; raises when it cannot be read."""
    try:
        return path.read_bytes().decode('utf-8-sig')
    except (FileNotFoundError, NotADirectoryError):
        return None


def _checked(key: str, value: object) -> object:
    """The value when the key accepts it, else None, which stands for an unreadable value."""
    if key == 'mode':
        return value if isinstance(value, str) and value in MODES else None
    is_list = isinstance(value, list) and all(isinstance(item, str) for item in value)
    return value if is_list else None


def _escaped_name(line: str, top_level: bool) -> bool:
    """A table header or a top-level key with an escape in it: it may spell `hook`."""
    if line.startswith('['):
        return '\\' in line.split('#')[0]
    return top_level and '=' in line and '\\' in line.split('=')[0]


def policy_table(text: str) -> dict:
    """The keys the `[hook]` table sets; None for each when a line of it is not understood."""
    unreadable = dict.fromkeys(DEFAULTS)
    if '"""' in text or "'''" in text:
        return unreadable  # the lines of a multi-line string are text, whatever they look like
    found = {}
    table = None  # None before the first header, then whether the current table is [hook]
    seen = False
    for raw in text.split('\n'):
        line = raw.strip(' \t\r')
        if not line or line.startswith('#'):
            continue
        if _escaped_name(line, table is None):
            return unreadable
        if _HOOK_TABLE.fullmatch(line):
            if seen:
                return unreadable
            table = seen = True
            continue
        if not table:
            if _HOOK_HEADER.match(line) or (table is None and _HOOK_KEY.match(line)):
                return unreadable
            if line.startswith('['):
                table = False
            continue
        if line.startswith('['):
            if _HOOK_HEADER.match(line):
                return unreadable
            table = False
            continue
        mode, exempt = _MODE.fullmatch(line), _EXEMPT.fullmatch(line)
        if mode:
            key, value = 'mode', mode.group(1)[1:-1]
        elif exempt:
            key = 'exempt_agent_types'
            value = [item[1:-1] for item in re.findall(_STRING, exempt.group(1))]
        else:
            return unreadable
        if key in found:
            return unreadable
        found[key] = _checked(key, value)
    return found


def routes_policy(text: str) -> dict:
    """The keys the routes file's `policy.hook` block sets; None for one it cannot accept."""
    table = json.loads(text)
    for name in ('policy', 'hook'):
        table = table.get(name, {})
        if not isinstance(table, dict):
            raise ValueError(f'{name} is not an object')
    return {key: _checked(key, table[key]) for key in DEFAULTS if key in table}


def _layer(variable: str, name: str, parse) -> dict:
    """What one file sets. A file that cannot be read or parsed sets every key to None, and so
    does a variable that names no file: what that file would set is unknown, a mode or an
    exemption, and no launch is refused on a guess."""
    try:
        text = _read_text(_config_file(variable, name))
        if text is not None:
            return parse(text)
        if not os.environ.get(variable):
            return {}
    except Exception:  # noqa: S110 - unreadable, as below
        pass
    return dict.fromkeys(DEFAULTS)


def read_policy() -> tuple:
    """(mode, exempt agent types, note or None): the machine-local file first, key by key."""
    layers = (
        ('policy file', _layer('MODEL_ROUTES_POLICY', 'policy.toml', policy_table)),
        ('routes file', _layer('MODEL_ROUTES_FILE', 'routes.json', routes_policy)),
    )
    values = dict(DEFAULTS)
    notes = []
    for key in DEFAULTS:
        for source, found in layers:
            if key in found:
                if found[key] is None:
                    notes.append(f'{source}: hook.{key} could not be read')
                else:
                    values[key] = found[key]
                break
    if notes:
        return 'observe', values['exempt_agent_types'], '; '.join(notes)
    return values['mode'], values['exempt_agent_types'], None


# ------------------------------------------------------------------ the launch


def _given(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _shown(agent_type: str) -> str:
    """The agent type as the reason and the log show it: one short line of plain characters."""
    return re.sub(r'[^\w:.@/ -]', '_', agent_type)[:80]


def deny_reason(agent_type: str, missing: list) -> str:
    names = ' and '.join(f'`{name}`' for name in missing)
    return (
        f'This launch of agent type "{agent_type}" does not name its {names}. Call the '
        f'Agent tool again with the same input plus {names}, set to a value the tool accepts; '
        'the choosing-models skill of humblepowers says which fit the task. The owner of this '
        'machine sets this check, and exempts an agent type whose own definition pins its '
        'model, in the [hook] table of the model-routes policy file.'
    )


def _try_lock(handle) -> None:
    """Take the operating system's lock on the open file, or raise OSError at once."""
    try:
        import msvcrt
    except ImportError:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    else:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)


def _lock(handle) -> bool:
    """Wait for the lock, at most LOCK_WAIT seconds; closing the file releases it."""
    deadline = time.monotonic() + LOCK_WAIT
    while True:
        try:
            _try_lock(handle)
            return True
        except (BlockingIOError, PermissionError):  # another launch holds it
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.01)
        except OSError:  # this file system has no locks
            return False


def _append(path: Path, line: bytes) -> None:
    with path.open('ab') as handle:
        handle.write(line)


def _write_log(entry: dict) -> None:
    """Append one line. Without the lock it is appended anyway: at worst a line is lost."""
    line = (json.dumps(entry, sort_keys=True, separators=(',', ':')) + '\n').encode('ascii')
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        lock = path.with_name(path.name + '.lock').open('ab')
    except OSError:
        _append(path, line)
        return
    with lock:
        _lock(lock)
        _append(path, line)


def check(payload: object) -> None:
    """Decide on one payload: print the refusal, if any, and append the log line."""
    if not isinstance(payload, dict) or payload.get('tool_name') != 'Agent':
        return
    launch = payload.get('tool_input')
    if not isinstance(launch, dict):
        return
    missing = [name for name in FIELDS if not _given(launch.get(name))]
    if not missing:
        return
    agent_type = launch.get('subagent_type')
    if not _given(agent_type):
        agent_type = 'general-purpose'
    mode, exempt, note = read_policy()
    if mode == 'off' or agent_type in exempt:
        return
    agent_type = _shown(agent_type)
    if mode == 'deny':
        answer = {
            'hookEventName': 'PreToolUse',
            'permissionDecision': 'deny',
            'permissionDecisionReason': deny_reason(agent_type, missing),
        }
        sys.stdout.write(json.dumps({'hookSpecificOutput': answer}) + '\n')
        sys.stdout.flush()
    session_id = payload.get('session_id')
    now = datetime.datetime.now(tz=datetime.timezone.utc)
    entry = {
        'at': now.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'mode': mode,
        'decision': 'denied' if mode == 'deny' else 'observed',
        'missing': missing,
        'agent_type': agent_type,
        'session_id': session_id if isinstance(session_id, str) else None,
    }
    if note:
        entry['note'] = note
    _write_log(entry)


def main() -> int:
    try:
        check(json.loads(sys.stdin.buffer.read().decode('utf-8-sig')))
    except Exception as error:  # fail open: the launch runs, or a refusal already printed stands
        print(f'check_agent_launch: {type(error).__name__}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
