"""A hook gives one answer to one event, whichever folder its script starts in.

Contract under test. `hooks.json` starts each script in the plugin's folder, so the folder of
the session reaches it only through the event. Started in the session's folder instead, as the
command does when it names none, the script has to print the same text, end with the same code
and leave the same files. What the event says relative to the session's folder (a file path, the
name of a series) is read from there, and nothing is written in the plugin's folder.

The session's environment does not stop a hook either. A session may set `UV_ENV_FILE=.env` for
its own commands: the file is the project's, or is not there, and the plugin has none. And a
session with an activated virtual environment gets the answers it got without one; which Python
runs the hook then is not part of the contract.

A hook with nothing to say to an event stays silent; that is asked of the shipped command alone.
Every other case gives one event to two starts of one hook, on folders set up twice at the same
path, and says itself what the answer is: two starts that both fail would otherwise agree. Times
are left out of the comparison.

Stdlib-runnable: `python scripts/test_hooks_same_answer.py` prints `ok:`. It needs `uv`.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from test_hooks_folder_python import (
    ANCHOR,
    FORMATTED,
    HOOKS,
    ONE_PER_PLUGIN,
    PLUGINS,
    PROMPT,
    RUFF_TOML,
    SPEAKS,
    UNFORMATTED,
    Answer,
    Hook,
    World,
    _each,
    _seen,
    context,
    denial,
    governed_file,
    panel_over_the_project,
    payload,
    pip_in_a_uv_project,
    second_pull_request,
    setup,
    stale_skill_body,
    world,
    written_anchor,
)


class Case(NamedTuple):
    """An event for the hook `key`, the folder the session is in, and what the answer is."""

    name: str
    key: str
    given: Callable[[World], dict]
    answered: Callable[[World, Answer], bool]
    folder: Callable[[World], Path] = lambda w: w.repo


class Start(NamedTuple):
    """One way to start a hook: its command, and what the session has set before it."""

    name: str
    command: Callable[[Hook], list[str]]
    session: Callable[[World], None] = lambda w: None


def quiet(w: World, answer: Answer) -> bool:
    return answer == Answer(0, '', '')


# ------------------------------------------------------- events a hook has nothing to say to


def _tool(event: str, name: str, **given: object) -> Callable[[World], dict]:
    return lambda w: payload(w, event, tool_name=name, tool_input=given, tool_response={})


def text_file_in_a_batch(w: World) -> dict:
    w.write(w.repo / 'ruff.toml', RUFF_TOML)
    file = w.write(w.repo / 'a.txt', UNFORMATTED)
    call = {'tool_name': 'Write', 'tool_input': {'file_path': str(file)}, 'tool_use_id': 't1'}
    return payload(w, 'PostToolBatch', tool_calls=[call])


def uv_in_a_uv_project(w: World) -> dict:
    return {**pip_in_a_uv_project(w), 'tool_input': {'command': 'uv add requests'}}


def without_a_session(event: str) -> Callable[[World], dict]:
    return lambda w: {**payload(w, event, prompt=PROMPT, source='startup'), 'session_id': None}


def no_transcript(w: World) -> dict:
    return {**stale_skill_body(w), 'transcript_path': str(w.home / 'absent.jsonl')}


def file_of_the_project(event: str) -> Callable[[World], dict]:
    def given(w: World) -> dict:
        file = w.write(w.repo / 'notes.md', 'x\n')
        return payload(
            w, event, tool_name='Write', tool_input={'file_path': str(file), 'content': 'x\n'}
        )

    return given


def notification(w: World) -> dict:
    return payload(w, 'UserPromptSubmit', prompt='<task-notification>done</task-notification>')


QUIET: dict[str, Callable[[World], dict]] = {
    'PostToolBatch ruff_format.py': text_file_in_a_batch,
    'PreToolUse uv_enforce.py': uv_in_a_uv_project,
    'UserPromptSubmit inject_dispatch.py --prompt-submit': notification,
    'SessionStart anchor_inject.py': lambda w: payload(w, 'SessionStart', source='startup'),
    'SessionStart feedback_nudge.py --stale-bodies': no_transcript,
    'SessionStart governance_notice.py --session-start': without_a_session('SessionStart'),
    'SessionStart panel.py session-start': lambda w: payload(w, 'SessionStart', source='clear'),
    'PreToolUse series_guard.py --pre-tool-use': _tool('PreToolUse', 'Bash', command='ls'),
    'PreToolUse owner_acts_gate.py --pre-tool-use': file_of_the_project('PreToolUse'),
    'PostToolUse anchor_inject.py --post-write': file_of_the_project('PostToolUse'),
    'PostToolUse series_guard.py --post-tool-use': _tool('PostToolUse', 'Bash', command='ls'),
    'Stop final_block_gate.py --stop': lambda w: payload(
        w, 'Stop', last_assistant_message='The report is finished and saved.'
    ),
    'UserPromptSubmit feedback_nudge.py --prompt-nudge': notification,
    'UserPromptSubmit final_block_gate.py --prompt-submit': without_a_session('UserPromptSubmit'),
    'UserPromptSubmit owner_acts_gate.py --prompt-submit': notification,
    'UserPromptSubmit governance_notice.py --prompt-submit': lambda w: {
        **governed_file(w),
        'hook_event_name': 'UserPromptSubmit',
    },
}


# ------------------------------------------------ paths relative to the session's folder


def _in(folder: Path, given: dict, **more: object) -> dict:
    return {**given, 'cwd': str(folder), **more}


def relative_files_in_a_batch(w: World) -> dict:
    w.write(w.repo / 'ruff.toml', RUFF_TOML)
    w.write(w.repo / 'a.py', UNFORMATTED)
    w.write(w.sub / 'b.py', UNFORMATTED)
    calls = [
        {'tool_name': 'Edit', 'tool_input': {'file_path': path}, 'tool_use_id': path}
        for path in ('b.py', '../a.py')
    ]
    return _in(w.sub, payload(w, 'PostToolBatch', tool_calls=calls))


def both_formatted(w: World, answer: Answer) -> bool:
    texts = [path.read_text(encoding='utf-8') for path in (w.repo / 'a.py', w.sub / 'b.py')]
    return texts == [FORMATTED, FORMATTED] and '"files": 2' in w.data_text('hook-log.ndjson')


def relative_governed_file(w: World) -> dict:
    w.write(w.config / 'CLAUDE.md', '# rules\n')
    (w.config / 'skills').mkdir()
    given = {'file_path': '../CLAUDE.md', 'content': 'none'}
    event = payload(w, 'PreToolUse', tool_name='Write', tool_input=given)
    return _in(w.config / 'skills', event)


def relative_anchor(w: World) -> dict:
    event = written_anchor(w)
    path = '../.claude/anchors/move.md'
    return _in(w.sub, event, tool_input={**event['tool_input'], 'file_path': path})


def owner_recorded(w: World, answer: Answer) -> bool:
    owners = w.repo / '.claude' / 'anchors' / '.owners.json'
    recorded = json.loads(owners.read_text(encoding='utf-8'))
    return 'move.md' in context(answer) and recorded == {'move.md': 's1'}


def relative_series_file(w: World) -> dict:
    event = second_pull_request(w)
    w.write(w.sub / 'series.toml', '')
    command = 'KEEL_SERIES=series.toml gh pr create --fill'
    return _in(w.sub, event, tool_input={'command': command})


def series_accepted(w: World, answer: Answer) -> bool:
    return quiet(w, answer) and '"decision": "allow"' in w.data_text('series-guard/log.ndjson')


# ---------------------------------------------------- a session in a folder of the project


def _sub(w: World) -> Path:
    return w.sub


def anchor_of_the_start_folder(w: World) -> dict:
    """The session started in the project and is now below it: the anchor is found by the start."""
    w.write(w.repo / '.claude' / 'anchors' / 'move.md', ANCHOR)
    line = json.dumps({'type': 'user', 'cwd': str(w.repo)})
    transcript = w.write(w.home / 't.jsonl', f'{line}\n')
    event = payload(w, 'SessionStart', source='compact', transcript_path=str(transcript))
    return _in(w.sub, event)


def pip_below_a_uv_project(w: World) -> dict:
    return _in(w.sub, pip_in_a_uv_project(w))


def pip_in_a_uv_project_below(w: World) -> dict:
    event = pip_below_a_uv_project(w)
    (w.repo / 'uv.lock').unlink()
    w.write(w.sub / 'uv.lock', '')
    return event


def panel_seen_from_below(w: World) -> dict:
    return _in(w.sub, panel_over_the_project(w))


def pull_request_from_below(w: World) -> dict:
    return _in(w.sub, second_pull_request(w))


def _named_folder(w: World) -> Path:
    return w.repo / 'orders-backfill'


def prompt_with_the_name_of_the_folder(w: World) -> dict:
    """The folder's own name in a prompt is no word of the prompt."""
    _named_folder(w).mkdir()
    asked = 'open orders-backfill and fix the readme title'
    return _in(_named_folder(w), payload(w, 'UserPromptSubmit', prompt=asked))


def no_hint(w: World, answer: Answer) -> bool:
    return quiet(w, answer) and '"router_hits": []' in w.data_text('*/dispatch-log.ndjson')


SPEAKING = [Case('speaks', key, *scenario) for key, scenario in SPEAKS.items()]
SILENT = [Case('is silent', key, given, quiet) for key, given in QUIET.items()]
FROM_THE_FOLDER = [
    Case(
        'relative file paths',
        'PostToolBatch ruff_format.py',
        relative_files_in_a_batch,
        both_formatted,
        _sub,
    ),
    Case(
        'a relative path to a governed file',
        'PreToolUse owner_acts_gate.py --pre-tool-use',
        relative_governed_file,
        lambda w, a: 'CLAUDE.md' in denial(a),
        lambda w: w.config / 'skills',
    ),
    Case(
        'a relative path to an anchor',
        'PostToolUse anchor_inject.py --post-write',
        relative_anchor,
        owner_recorded,
        _sub,
    ),
    Case(
        'a relative path to a series file',
        'PreToolUse series_guard.py --pre-tool-use',
        relative_series_file,
        series_accepted,
        _sub,
    ),
    Case(
        'below the project',
        'SessionStart anchor_inject.py',
        anchor_of_the_start_folder,
        lambda w, a: 'move the second table' in context(a),
        _sub,
    ),
    Case(
        'below a uv project',
        'PreToolUse uv_enforce.py',
        pip_below_a_uv_project,
        quiet,
        _sub,
    ),
    Case(
        'in a uv project below',
        'PreToolUse uv_enforce.py',
        pip_in_a_uv_project_below,
        lambda w, a: a.status == 2 and 'Blocked' in a.err,
        _sub,
    ),
    Case(
        'below the folder of a panel',
        'SessionStart panel.py session-start',
        panel_seen_from_below,
        lambda w, a: 'The pilot' in context(a),
        _sub,
    ),
    Case(
        'below the repository',
        'PreToolUse series_guard.py --pre-tool-use',
        pull_request_from_below,
        lambda w, a: 'acme/tables' in denial(a),
        _sub,
    ),
    Case(
        'the name of the folder in the prompt',
        'UserPromptSubmit inject_dispatch.py --prompt-submit',
        prompt_with_the_name_of_the_folder,
        no_hint,
        _named_folder,
    ),
]


# -------------------------------------------------------------------- the comparison

_TIMES = re.compile(
    r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:Z|[+-]\d\d:\d\d)?'  # as text
    r'|\b1\d{9}(?:\.\d+)?\b'  # seconds since 1970
    r'|(?<="anchor_age_s": )\d+'
)


def _untimed(text: str) -> str:
    return _TIMES.sub('<time>', text)


def _left(root: Path) -> dict[str, str]:
    """Each file under `root`, by its relative path, with no time in its text. Of ruff's own
    cache, which is binary, only the place is kept, and a session's `.env` is no file of a hook."""
    files = {}
    for path in sorted(root.rglob('*')):
        name = path.relative_to(root).as_posix()
        if path.name == '.ruff_cache':
            files[name] = ''
        elif path.is_file() and '/.ruff_cache/' not in name and path.name != '.env':
            files[name] = _untimed(path.read_bytes().decode('utf-8', errors='replace'))
    return files


def _make_way(root: Path, name: str) -> None:
    """Rename the first session's folders, so that the second has the same paths."""
    for wait in (0.1, 0.5, 2, None):
        try:
            root.rename(root.with_name(name))
            return
        except PermissionError:  # Windows, while another program still holds a file
            if wait is None:
                raise
            time.sleep(wait)


BOTH_FOLDERS = (
    Start('in the open folder', Hook.in_the_open_folder),
    Start('in its plugin', Hook.in_its_plugin),
)


def _told_apart(case: Case, starts: tuple[Start, Start]) -> str | None:
    hook = HOOKS[case.key]
    seen = []
    with tempfile.TemporaryDirectory(prefix='hooks-', ignore_cleanup_errors=True) as name:
        root = Path(name).resolve() / 'session'
        for start in starts:
            w = World(root)
            given = case.given(w)
            start.session(w)
            answer = w.run(start.command(hook), given, hook.folder, case.folder(w))
            left = _left(root)
            try:
                right = case.answered(w, answer)
            except (LookupError, ValueError, OSError):
                right = False
            shown = Answer(answer.status, _untimed(answer.out), _untimed(answer.err))
            seen.append((start.name, right, shown, left))
            _make_way(root, start.name.replace(' ', '-'))
    said = [f'{start}: not the answer, {shown}' for start, right, shown, _ in seen if not right]
    (_, _, one, files), (_, _, other, other_files) = seen
    if one != other:
        said.append(f'answers differ: {one} and {other}')
    said += [
        f'{name}: {files.get(name)!r} and {other_files.get(name)!r}'
        for name in sorted({*files, *other_files})
        if files.get(name) != other_files.get(name)
    ]
    return f'- {case.key}, {case.name}: {"; ".join(said)}' if said else None


def _not_silent(case: Case) -> str | None:
    with world() as w:
        given = case.given(w)
        hook = HOOKS[case.key]
        answer = w.run(hook.as_shipped(), given, hook.folder, case.folder(w))
    return None if quiet(w, answer) else f'- {case.key}: {answer}'


def _plugin_files() -> dict[str, int]:
    return {
        str(path): path.stat().st_mtime_ns
        for path in PLUGINS.rglob('*')
        if path.is_file() and '__pycache__' not in path.parts
    }


# ------------------------------------------------------------------------ cases


def _judge(cases: list[tuple], case: Callable[..., str | None]) -> None:
    before = _plugin_files()
    _each(cases, case)
    after = _plugin_files()
    changed = sorted(p for p in {*before, *after} if before.get(p) != after.get(p))
    assert not changed, f'a hook wrote in the plugins: {changed}'


def _compare(cases: list[Case], starts: tuple[Start, Start] = BOTH_FOLDERS) -> None:
    _judge([(case, starts) for case in cases], _told_apart)


def test_every_registered_hook_has_a_silent_event():
    assert sorted(HOOKS) == sorted(QUIET), sorted(set(HOOKS) ^ set(QUIET))


def test_a_hook_that_answers_gives_the_same_answer():
    _compare(SPEAKING)


def test_a_hook_with_nothing_to_say_stays_silent():
    _judge([(case,) for case in SILENT], _not_silent)


def test_the_folder_of_the_event_is_the_one_read():
    _compare(FROM_THE_FOLDER)


def _names_an_env_file(w: World) -> None:
    w.extra['UV_ENV_FILE'] = '.env'


def _has_an_env_file(w: World) -> None:
    w.write(w.repo / '.env', 'TABLES=2\n')
    _names_an_env_file(w)


def _has_an_activated_environment(w: World) -> None:
    w.extra['VIRTUAL_ENV'] = str(setup().root / 'environment')


def _stopped_by_the_env_file(key: str) -> str | None:
    """The control: without the option, uv looks for the file in the plugin and gives up."""
    seen = _seen(key, lambda w, mark: _has_an_env_file(w), Hook.that_reads_an_env_file)
    stopped = seen.answer.status == 2 and '.env' in seen.answer.err and not seen.answered
    return None if stopped else f'- {key}: no effect, {seen}'


def test_the_env_file_of_the_session_stops_a_command_that_reads_it():
    _each([(key,) for key in ONE_PER_PLUGIN], _stopped_by_the_env_file)


def test_the_env_file_of_the_session_does_not_reach_a_hook():
    _compare(
        SPEAKING,
        (
            Start('with an env file', Hook.as_shipped, _has_an_env_file),
            Start('with the name of an absent env file', Hook.as_shipped, _names_an_env_file),
        ),
    )


def test_an_activated_environment_does_not_change_an_answer():
    _compare(
        [case for case in SPEAKING if case.key in ONE_PER_PLUGIN],
        (
            Start('with no environment', Hook.as_shipped),
            Start('with an activated environment', Hook.as_shipped, _has_an_activated_environment),
        ),
    )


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
    print('ok: each hook gives one answer to one event, whatever the session has set')
    return 0


if __name__ == '__main__':
    sys.exit(main())
