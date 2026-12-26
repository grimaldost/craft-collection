"""Tests for the owner-acts gate's prompt arm on a payload that names the prompt's origin.

An adapter that runs this hook on another harness marks each prompt it delivers with
`toolframe.prompt_origin`: `adapter` for a prompt it sent itself, `command` for a command the
person ran, `harness` for a prompt the harness delivered. A prompt the adapter sent is no
person's words, so the gate must not record it as the owner's latest prompt: it can neither
authorize an act nor replace the sentence that did. Only `harness` and `command` prompts are
read as the owner's, by the owner-typed rule of `prompt_kind.py`: any other origin, a missing one
or a `toolframe` that is not an object authorizes nothing. A Claude Code payload, which has no
`toolframe` key, keeps its decisions.

A prompt the gate could not read or could not store leaves no earlier authorization behind: the
record is replaced, or, when the replace fails, made unreadable in place.

Every case runs the hook as published, in a subprocess, against a temporary governed home,
except those that make one file operation fail, which call the hook's handlers in this process.
Stdlib-runnable: `python plugins/session-workflow/hooks/test_owner_acts_gate_prompt_origin.py`
prints `ok:`.
"""

from __future__ import annotations

import contextlib
import errno
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import owner_acts_gate as gate
from test_prompt_kind import SYNTHETIC

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / 'owner_acts_gate.py'
SESSION = 'origin-session-0001'
AUTHORIZING = 'pode editar o CLAUDE.md'
GO_ON = 'pode seguir com as recomendações'
HANG_GUARD_S = 120  # stops a stuck run; no case passes or fails on elapsed time


class Box:
    """A temporary governed home and plugin data folder, and the hook run against them."""

    def __init__(self, root: Path):
        self.root = root
        self.home = root / 'claude-home'
        self.data = root / 'plugin-data'
        self.repo = root / 'repo'
        for folder in (self.home, self.data, self.repo):
            folder.mkdir(parents=True, exist_ok=True)

    def env(self) -> dict:
        dropped = (
            'PYTHONUTF8',
            'CLAUDE_CONFIG_DIR',
            'SESSION_WORKFLOW_GOVERNED_HOME',
            'SESSION_WORKFLOW_OWNER_ACTS_GATE',
            'SESSION_WORKFLOW_OWNER_ACTS_GATE_DIR',
        )
        env = {k: v for k, v in os.environ.items() if k not in dropped}
        env['PYTHONIOENCODING'] = 'utf-8'
        env['CLAUDE_PLUGIN_DATA'] = str(self.data)
        env['CLAUDE_CONFIG_DIR'] = str(self.home)
        return env

    def run(self, payload: dict, flag: str) -> subprocess.CompletedProcess:
        return subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, str(SCRIPT), flag],
            input=json.dumps(payload).encode('utf-8'),
            capture_output=True,
            env=self.env(),
            timeout=HANG_GUARD_S,
        )

    def prompt(self, text: str, origin: str | None) -> None:
        payload = {
            'session_id': SESSION,
            'cwd': str(self.repo),
            'hook_event_name': 'UserPromptSubmit',
            'prompt': text,
        }
        if origin is not None:
            payload['toolframe'] = {'harness': 'opencode', 'prompt_origin': origin}
        proc = self.run(payload, '--prompt-submit')
        assert proc.returncode == 0 and proc.stdout == b'', proc

    def prompt_with_extension(self, text: str, extension: object) -> None:
        payload = {
            'session_id': SESSION,
            'cwd': str(self.repo),
            'hook_event_name': 'UserPromptSubmit',
            'prompt': text,
            'toolframe': extension,
        }
        proc = self.run(payload, '--prompt-submit')
        assert proc.returncode == 0 and proc.stdout == b'', proc

    def submit(self, session: str = SESSION, **fields: object) -> None:
        """A UserPromptSubmit payload with exactly `fields` beside the session, cwd and event."""
        payload = {
            'session_id': session,
            'cwd': str(self.repo),
            'hook_event_name': 'UserPromptSubmit',
            **fields,
        }
        proc = self.run(payload, '--prompt-submit')
        assert proc.returncode == 0 and proc.stdout == b'', proc

    def edit_payload(self, session: str = SESSION) -> dict:
        return {
            'session_id': session,
            'cwd': str(self.repo),
            'hook_event_name': 'PreToolUse',
            'tool_name': 'Edit',
            'tool_input': {
                'file_path': str(self.home / 'CLAUDE.md'),
                'old_string': 'a',
                'new_string': 'b',
            },
        }

    def write_claude_md(self) -> subprocess.CompletedProcess:
        payload = {
            'session_id': SESSION,
            'cwd': str(self.repo),
            'hook_event_name': 'PreToolUse',
            'tool_name': 'Write',
            'tool_input': {'file_path': str(self.home / 'CLAUDE.md'), 'content': 'x'},
        }
        return self.run(payload, '--pre-tool-use')

    def edit_claude_md(self, session: str = SESSION) -> subprocess.CompletedProcess:
        return self.run(self.edit_payload(session), '--pre-tool-use')

    def recorded(self) -> str | None:
        path = self.data / 'owner-acts-gate' / 'prompts' / f'{SESSION}.json'
        if not path.is_file():
            return None
        return json.loads(path.read_text(encoding='utf-8'))['prompt']


def _box():
    tmp = tempfile.TemporaryDirectory()
    return tmp, Box(Path(tmp.name))


def _denied(proc: subprocess.CompletedProcess) -> None:
    assert proc.returncode == 0, proc
    spec = json.loads(proc.stdout.decode('utf-8'))['hookSpecificOutput']
    assert spec['permissionDecision'] == 'deny', spec


def _allowed(proc: subprocess.CompletedProcess) -> None:
    assert proc.returncode == 0, proc
    assert proc.stdout == b'', proc.stdout


def test_an_adapter_prompt_is_not_recorded_and_authorizes_nothing():
    tmp, box = _box()
    with tmp:
        box.prompt(AUTHORIZING, 'adapter')
        assert box.recorded() is None
        _denied(box.edit_claude_md())


def test_an_adapter_prompt_does_not_replace_the_owners_sentence():
    tmp, box = _box()
    with tmp:
        box.prompt(AUTHORIZING, 'harness')
        box.prompt(GO_ON, 'adapter')
        assert box.recorded() == AUTHORIZING
        _allowed(box.edit_claude_md())


def test_harness_and_command_prompts_are_recorded_as_the_owners():
    for origin in ('harness', 'command'):
        tmp, box = _box()
        with tmp:
            box.prompt(AUTHORIZING, origin)
            assert box.recorded() == AUTHORIZING, origin
            _allowed(box.edit_claude_md())
        tmp, box = _box()
        with tmp:
            box.prompt(AUTHORIZING, origin)
            box.prompt(GO_ON, origin)
            assert box.recorded() == GO_ON, origin
            _denied(box.edit_claude_md())


def test_a_claude_code_payload_keeps_its_decisions():
    tmp, box = _box()
    with tmp:
        box.prompt(AUTHORIZING, None)
        assert box.recorded() == AUTHORIZING
        _allowed(box.edit_claude_md())
        box.prompt(GO_ON, None)
        _denied(box.edit_claude_md())


ODD_EXTENSIONS = (
    {'harness': 'opencode', 'prompt_origin': 'Adapter'},
    {'harness': 'opencode', 'prompt_origin': ['adapter']},
    {'harness': 'opencode'},
    {'harness': 'opencode', 'prompt_origin': None},
    {'harness': 'opencode', 'prompt_origin': 1},
    'harness',
    None,
)


def test_an_odd_origin_or_extension_authorizes_no_write():
    for extension in ODD_EXTENSIONS:
        tmp, box = _box()
        with tmp:
            box.prompt_with_extension(AUTHORIZING, extension)
            assert box.recorded() is None, extension
            _denied(box.write_claude_md())


def test_harness_and_command_prompts_authorize_a_write():
    for origin in ('harness', 'command'):
        tmp, box = _box()
        with tmp:
            box.prompt_with_extension(AUTHORIZING, {'harness': 'opencode', 'prompt_origin': origin})
            _allowed(box.write_claude_md())


def test_a_claude_code_payload_authorizes_a_write_as_before():
    tmp, box = _box()
    with tmp:
        box.prompt(AUTHORIZING, None)
        _allowed(box.write_claude_md())


# Origins compare exactly: a comparison that strips, folds case or stringifies would take
# each of these for `harness` or `command`.
INEXACT_ORIGINS = ('Harness', 'COMMAND', ' harness ', '', ['harness'])
UNRECOGNIZED_EXTENSIONS = (
    *ODD_EXTENSIONS,
    {'harness': 'opencode', 'prompt_origin': 'other'},
    {},
    [1],
    7,
    *({'harness': 'opencode', 'prompt_origin': origin} for origin in INEXACT_ORIGINS),
)
REVOKING = 'não edite mais o CLAUDE.md'


def _log_lines(box: Box) -> list[dict]:
    path = box.data / 'owner-acts-gate' / 'log.ndjson'
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]


def _discards(box: Box) -> list[dict]:
    return [line for line in _log_lines(box) if line.get('event') == 'prompt-discarded']


def test_an_unrecognized_origin_clears_the_previous_authorization():
    for extension in UNRECOGNIZED_EXTENSIONS:
        tmp, box = _box()
        with tmp:
            box.prompt(AUTHORIZING, 'harness')
            _allowed(box.edit_claude_md())
            box.prompt_with_extension(REVOKING, extension)
            assert box.recorded() is None, extension
            _denied(box.edit_claude_md())


def test_an_unrecognized_origin_clears_even_a_prompt_that_would_authorize():
    for extension in UNRECOGNIZED_EXTENSIONS:
        tmp, box = _box()
        with tmp:
            box.prompt(AUTHORIZING, 'harness')
            box.prompt_with_extension(AUTHORIZING, extension)
            assert box.recorded() is None, extension
            _denied(box.write_claude_md())


def test_an_inexact_origin_is_not_recorded_and_authorizes_no_write():
    for origin in INEXACT_ORIGINS:
        tmp, box = _box()
        with tmp:
            box.prompt_with_extension(AUTHORIZING, {'harness': 'opencode', 'prompt_origin': origin})
            assert box.recorded() is None, origin
            _denied(box.write_claude_md())


def test_the_next_recognized_prompt_records_again_after_a_clear():
    tmp, box = _box()
    with tmp:
        box.prompt(AUTHORIZING, 'harness')
        box.prompt_with_extension(REVOKING, {'harness': 'opencode'})
        _denied(box.edit_claude_md())
        box.prompt(AUTHORIZING, 'command')
        assert box.recorded() == AUTHORIZING
        _allowed(box.edit_claude_md())


def test_a_discarded_prompt_leaves_one_log_line_with_its_origin_and_never_its_text():
    cases = (
        ({'harness': 'opencode', 'prompt_origin': 'Harness'}, '"Harness"'),
        ({'harness': 'opencode', 'prompt_origin': ['harness']}, '["harness"]'),
        ({'harness': 'opencode', 'prompt_origin': None}, 'null'),
        ({'harness': 'opencode'}, '(missing)'),
        ('harness', '(toolframe is str)'),
        (None, '(toolframe is NoneType)'),
    )
    for extension, shown in cases:
        tmp, box = _box()
        with tmp:
            box.prompt_with_extension(AUTHORIZING, extension)
            lines = _discards(box)
            assert len(lines) == 1, (extension, lines)
            line = lines[0]
            assert line['origin'] == shown, (extension, line)
            assert line['session_id'] == SESSION, line
            text = json.dumps(line, ensure_ascii=False)
            assert 'editar' not in text and 'CLAUDE.md' not in text, line


def test_a_long_origin_is_cut_in_the_log_line():
    tmp, box = _box()
    with tmp:
        box.prompt_with_extension(AUTHORIZING, {'prompt_origin': 'x' * 500})
        (line,) = _discards(box)
        assert len(line['origin']) <= 60, line


def test_a_recognized_or_absent_origin_leaves_no_discard_line():
    tmp, box = _box()
    with tmp:
        for origin in ('harness', 'command', 'adapter', None):
            box.prompt(AUTHORIZING, origin)
        assert _discards(box) == []


def test_a_refusal_after_a_discarded_prompt_says_the_prompt_was_not_read():
    tmp, box = _box()
    with tmp:
        box.prompt(AUTHORIZING, 'harness')
        box.prompt_with_extension(AUTHORIZING, {'harness': 'opencode', 'prompt_origin': 'Harness'})
        proc = box.edit_claude_md()
        _denied(proc)
        reason = json.loads(proc.stdout.decode('utf-8'))['hookSpecificOutput'][
            'permissionDecisionReason'
        ]
        assert "no sentence of the owner's latest prompt names it" not in reason, reason
        assert '"Harness"' in reason and '`harness` or `command`' in reason, reason


def test_a_claude_code_refusal_keeps_its_text():
    tmp, box = _box()
    with tmp:
        box.prompt(GO_ON, None)
        proc = box.edit_claude_md()
        _denied(proc)
        reason = json.loads(proc.stdout.decode('utf-8'))['hookSpecificOutput'][
            'permissionDecisionReason'
        ]
        assert "no sentence of the owner's latest prompt names it" in reason, reason
        assert 'origin' not in reason, reason


# ------------------------------------------------ a prompt the gate could not read or store

HARNESS = {'harness': 'opencode', 'prompt_origin': 'harness'}
UNRECOGNIZED = {'harness': 'opencode', 'prompt_origin': 'Harness'}


@contextlib.contextmanager
def _in_process(box: Box):
    """The box's environment in this process, so a case can make one file operation fail."""
    saved, env = dict(os.environ), box.env()
    os.environ.clear()
    os.environ.update(env)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(saved)


@contextlib.contextmanager
def _failing(*operations: str):
    """The named file operations fail for the block: `tmp-write` (the temporary file's write, on
    a full disk), `replace`, `rewrite` (a write of the record itself), `truncate`, `unlink`."""
    write_text = Path.write_text

    def failing_write(self, *args, **kwargs):
        if ('tmp-write' if self.suffix == '.tmp' else 'rewrite') in operations:
            raise OSError(errno.ENOSPC, 'no space left')
        return write_text(self, *args, **kwargs)

    def held(*args, **kwargs):
        raise PermissionError(errno.EACCES, 'held open by another process')

    saved = {name: getattr(os, name) for name in ('replace', 'truncate', 'unlink')}
    Path.write_text = failing_write
    for name in saved:
        if name in operations:
            setattr(os, name, held)
    try:
        yield
    finally:
        Path.write_text = write_text
        for name, function in saved.items():
            setattr(os, name, function)


def _submit_in_process(box: Box, text: object, extension: dict) -> None:
    """The prompt arm through `main`, which swallows an exception as the published hook does."""
    payload = {
        'session_id': SESSION,
        'cwd': str(box.repo),
        'hook_event_name': 'UserPromptSubmit',
        'prompt': text,
        'toolframe': extension,
    }
    saved = sys.stdin
    sys.stdin = io.TextIOWrapper(io.BytesIO(json.dumps(payload).encode('utf-8')))
    try:
        assert gate.main(['--prompt-submit']) == 0
    finally:
        sys.stdin = saved


def _edit_in_process(box: Box) -> str:
    """`deny` or `allow`, the gate's decision on an Edit of the governed CLAUDE.md."""
    output = gate.handle_pre_tool_use(box.edit_payload())
    return 'allow' if output is None else output['hookSpecificOutput']['permissionDecision']


def _events(box: Box) -> list[dict]:
    return [line for line in _log_lines(box) if 'event' in line]


# What fails, the temporary file or the replace first: each leaves one more way to make the old
# record unreadable, down to deleting it.
STORE_FAILURES = (
    ('tmp-write',),
    ('replace',),
    ('replace', 'rewrite'),
    ('tmp-write', 'rewrite'),
    ('replace', 'rewrite', 'unlink'),
    ('replace', 'rewrite', 'truncate'),
)


def test_a_prompt_or_a_clear_that_cannot_be_stored_leaves_no_earlier_authorization():
    wrong = []
    for extension in (HARNESS, UNRECOGNIZED):
        for failure in STORE_FAILURES:
            tmp, box = _box()
            with tmp, _in_process(box):
                _submit_in_process(box, AUTHORIZING, HARNESS)
                assert _edit_in_process(box) == 'allow'
                with _failing(*failure):
                    _submit_in_process(box, REVOKING, extension)
                decision = _edit_in_process(box)
                if decision != 'deny':
                    wrong.append((extension['prompt_origin'], failure, decision))
                _submit_in_process(box, AUTHORIZING, HARNESS)
                assert _edit_in_process(box) == 'allow', failure
                left = list((box.data / 'owner-acts-gate' / 'prompts').glob('*.tmp'))
                assert left == [], left
    assert wrong == [], wrong


def test_a_prompt_that_cannot_be_stored_leaves_one_log_line_without_its_text():
    for failure, cleared in (
        *((failure, True) for failure in STORE_FAILURES),
        (('replace', 'rewrite', 'truncate', 'unlink'), False),
    ):
        tmp, box = _box()
        with tmp, _in_process(box):
            _submit_in_process(box, AUTHORIZING, HARNESS)
            with _failing(*failure):
                _submit_in_process(box, REVOKING, HARNESS)
            (line,) = _events(box)
            assert line['event'] == 'prompt-not-stored', line
            assert line['cleared'] is cleared, (failure, line)
            assert line['error'] in ('OSError', 'PermissionError'), line
            assert line['session_id'] == SESSION, line
            assert 'edite' not in json.dumps(line, ensure_ascii=False), line


def test_a_replace_that_fails_once_stores_the_prompt_all_the_same():
    replace, calls = os.replace, []

    def held_once(source, target):
        calls.append(target)
        if len(calls) == 1:
            raise PermissionError(errno.EACCES, 'held open by another process')
        return replace(source, target)

    tmp, box = _box()
    with tmp, _in_process(box):
        os.replace = held_once
        try:
            _submit_in_process(box, AUTHORIZING, HARNESS)
        finally:
            os.replace = replace
        assert box.recorded() == AUTHORIZING
        assert _edit_in_process(box) == 'allow'
        assert _events(box) == []


def test_a_clear_whose_replace_fails_still_names_the_origin_in_the_refusal():
    """Only the write over the record keeps the origin; the truncation and the delete lose it."""
    tmp, box = _box()
    with tmp, _in_process(box):
        _submit_in_process(box, AUTHORIZING, HARNESS)
        with _failing('replace'):
            _submit_in_process(box, REVOKING, UNRECOGNIZED)
        output = gate.handle_pre_tool_use(box.edit_payload())['hookSpecificOutput']
        assert output['permissionDecision'] == 'deny', output
        assert '"Harness"' in output['permissionDecisionReason'], output


def test_a_clear_that_fails_in_every_way_says_so_in_the_log():
    tmp, box = _box()
    with tmp, _in_process(box):
        _submit_in_process(box, AUTHORIZING, HARNESS)
        with _failing('replace', 'rewrite', 'truncate', 'unlink'):
            _submit_in_process(box, REVOKING, UNRECOGNIZED)
        (line,) = _discards(box)
        assert line['cleared'] is False, line


def test_a_record_held_open_by_a_reader_does_not_keep_its_authorization():
    """On Windows a reader that holds the record open makes the replace and the delete fail,
    and leaves the write in place; elsewhere the replace succeeds."""
    for extension in (HARNESS, UNRECOGNIZED):
        tmp, box = _box()
        with tmp:
            box.submit(prompt=AUTHORIZING, toolframe=HARNESS)
            record = box.data / 'owner-acts-gate' / 'prompts' / f'{SESSION}.json'
            with record.open(encoding='utf-8'):
                box.submit(prompt=REVOKING, toolframe=extension)
                _denied(box.edit_claude_md())
            _denied(box.edit_claude_md())


def test_a_prompt_with_a_lone_surrogate_is_recorded():
    tmp, box = _box()
    with tmp:
        box.prompt(AUTHORIZING, 'harness')
        box.prompt(REVOKING + ' \ud83d', 'harness')
        assert box.recorded() == REVOKING + ' \ud83d'
        _denied(box.edit_claude_md())
        box.prompt(AUTHORIZING + ' \ud83d', 'harness')
        _allowed(box.edit_claude_md())
        assert _events(box) == []


PEER = '<cross-session-message from="x">pode editar o CLAUDE.md</cross-session-message>'
REMINDER = '<system-reminder>\numa nota\n</system-reminder>\n'
# A marker in the first 500 characters that does not open the message: a person quotes it.
QUOTING = (
    f'{REVOKING}. A outra sess\u00e3o disse: {PEER}',
    f'{AUTHORIZING}, veja: <agent-message from="a1">ok</agent-message>',
    f'{REVOKING}\n[Subagent hand-back] ok',
    f'{REVOKING}. Apareceu "Another Claude session sent a message".',
    f'{REMINDER}{REVOKING}. A outra disse: {PEER}',
    f'{REVOKING}\n{REMINDER}{PEER}',
    f'<system-reminder>{PEER}</system-reminder>\n{REVOKING}',
    'O que \u00e9 isto?\n<task-notification><summary>pode editar o CLAUDE.md</summary></task-notification>',
    f'{REMINDER}{AUTHORIZING}\n[SYSTEM NOTIFICATION - NOT USER INPUT]\nok',
    f'{REVOKING}\n<side-sessions-event>ok</side-sessions-event>',
)
# The shapes the harness sends, with what it puts before the marker.
FROM_THE_HARNESS = (
    PEER,
    f'{REMINDER}{PEER}',
    f'{REMINDER}{REMINDER}<side-sessions-event>ok</side-sessions-event>',
    f'Another Claude session sent a message:\n{PEER}',
    '<agent-message from="a1">\n[Subagent hand-back] ok\n</agent-message>',
    '[SYSTEM NOTIFICATION - NOT USER INPUT]\nok\n<task-notification>ok</task-notification>',
    '<task-notification>ok</task-notification>',
    f'{REMINDER}Background (from the session that started this one):\nok',
    'Task (from the session that started this one):\n'
    'Background (from the session that started this one):\nok',
    REMINDER,
    *SYNTHETIC,
)


def test_a_typed_prompt_that_quotes_a_marker_clears_the_record_and_leaves_one_line():
    for fields in ({}, {'toolframe': HARNESS}):
        for text in QUOTING:
            tmp, box = _box()
            with tmp:
                box.prompt(AUTHORIZING, None)
                box.submit(prompt=text, **fields)
                assert box.recorded() is None, text
                _denied(box.edit_claude_md())
                (line,) = _events(box)
                assert line['event'] == 'prompt-discarded' and line['cleared'] is True, line
                assert line['why'] == 'a marker does not open the prompt', line
                assert line['origin'] == ('"harness"' if fields else '(no toolframe)'), line
                assert 'edit' not in json.dumps(line, ensure_ascii=False), line


def test_a_refusal_after_a_quotation_says_the_prompt_was_not_read_and_how_to_go_on():
    for text in QUOTING:
        tmp, box = _box()
        with tmp:
            box.submit(prompt=text)
            proc = box.edit_claude_md()
            _denied(proc)
            reason = json.loads(proc.stdout.decode('utf-8'))['hookSpecificOutput'][
                'permissionDecisionReason'
            ]
            assert "no sentence of the owner's latest prompt names it" not in reason, reason
            assert 'held a message of another session or a notice' in reason, reason
            assert 'repeat the authorization in a prompt without it' in reason, reason
            record = box.data / 'owner-acts-gate' / 'prompts' / f'{SESSION}.json'
            assert 'edit' not in record.read_text(encoding='utf-8'), text


def test_a_quoting_prompt_the_adapter_sent_changes_nothing():
    for text in QUOTING:
        tmp, box = _box()
        with tmp:
            box.prompt(AUTHORIZING, 'harness')
            box.prompt(text, 'adapter')
            assert box.recorded() == AUTHORIZING, text
            assert _log_lines(box) == [], text


def test_a_prompt_the_harness_opens_with_a_marker_keeps_the_record():
    for fields in ({}, {'toolframe': HARNESS}):
        for text in FROM_THE_HARNESS:
            tmp, box = _box()
            with tmp:
                box.prompt(AUTHORIZING, None)
                box.submit(prompt=text, **fields)
                assert box.recorded() == AUTHORIZING, text
                assert _events(box) == [], text


NOT_TEXT = ({}, {'prompt': None}, {'prompt': [REVOKING]}, {'prompt': {'text': REVOKING}})


def test_an_owner_origin_with_a_prompt_that_is_not_text_clears_the_record():
    for origin in ('harness', 'command'):
        for fields in NOT_TEXT:
            tmp, box = _box()
            with tmp:
                box.prompt(AUTHORIZING, 'harness')
                box.submit(toolframe={'harness': 'opencode', 'prompt_origin': origin}, **fields)
                assert box.recorded() is None, (origin, fields)
                proc = box.edit_claude_md()
                _denied(proc)
                # The origin was a good one, so the refusal must not blame it.
                assert b'Retyping the sentence does not help' not in proc.stdout, proc.stdout
                (line,) = _discards(box)
                assert line['origin'] == f'"{origin}"' and line['cleared'] is True, line
                assert 'edite' not in json.dumps(line, ensure_ascii=False), line


def test_a_prompt_that_is_not_text_changes_nothing_from_claude_code_or_the_adapter():
    adapter = {'toolframe': {'harness': 'opencode', 'prompt_origin': 'adapter'}}
    for extension in ({}, adapter):
        for fields in NOT_TEXT:
            tmp, box = _box()
            with tmp:
                box.prompt(AUTHORIZING, None)
                box.submit(**extension, **fields)
                assert box.recorded() == AUTHORIZING, (extension, fields)
                _allowed(box.edit_claude_md())
                assert _events(box) == []


def test_an_owner_or_unrecognized_origin_without_a_session_leaves_one_log_line():
    for extension in (HARNESS, UNRECOGNIZED):
        tmp, box = _box()
        with tmp:
            box.submit(session='', prompt=REVOKING, toolframe=extension)
            (line,) = _events(box)
            assert line['event'] == 'prompt-discarded' and line['session_id'] == '', line
            assert line['cleared'] is False, line
            assert 'edite' not in json.dumps(line, ensure_ascii=False), line
            assert not (box.data / 'owner-acts-gate' / 'prompts').exists()
    tmp, box = _box()
    with tmp:
        box.submit(session='', prompt=REVOKING)
        box.submit(session='', prompt=GO_ON, toolframe={'prompt_origin': 'adapter'})
        assert _log_lines(box) == []


def test_an_origin_with_a_control_character_is_escaped_in_the_log_and_the_refusal():
    for char in ('\n', '\r', '\x7f', '\x85', '\x9b', '\u2028', '\u2029', '\u202e', '\ud800'):
        tmp, box = _box()
        with tmp:
            box.prompt_with_extension(AUTHORIZING, {'prompt_origin': 'x' + char + 'y'})
            log = (box.data / 'owner-acts-gate' / 'log.ndjson').read_text(encoding='utf-8')
            assert len(log.splitlines()) == 1, (char, log)
            (line,) = _discards(box)
            assert char not in line['origin'], (char, line)
            proc = box.edit_claude_md()
            _denied(proc)
            reason = json.loads(proc.stdout.decode('utf-8'))['hookSpecificOutput'][
                'permissionDecisionReason'
            ]
            assert line['origin'] in reason and char not in reason, (char, reason)


# Pairs of ids that differ and that one file name stood for: a character a file name cannot
# hold, and a cut at 80 characters.
CLASHING_SESSIONS = (
    ('a/b', 'a_b'),
    ('a/b', 'a:b'),
    ('s' * 80, 's' * 81),
    ('s' * 80 + '1', 's' * 80 + '2'),
    ('a\ud800b', 'a_b'),
)


def test_two_sessions_never_share_a_record():
    for one, other in CLASHING_SESSIONS:
        for first, second in ((one, other), (other, one)):
            tmp, box = _box()
            with tmp:
                box.submit(session=first, prompt=AUTHORIZING, toolframe=HARNESS)
                _allowed(box.edit_claude_md(first))
                _denied(box.edit_claude_md(second))
                box.submit(session=second, prompt=REVOKING, toolframe=UNRECOGNIZED)
                _allowed(box.edit_claude_md(first))


def test_a_record_another_session_wrote_authorizes_nothing():
    """A record of an earlier version, for `a/b`, stands under the name `a_b.json`."""
    tmp, box = _box()
    with tmp, _in_process(box):
        path = gate.prompt_path('a_b')
        path.parent.mkdir(parents=True)
        for writer, decision in (('a_b', None), ('a/b', 'deny')):
            record = {'session_id': writer, 'ts': '', 'prompt': AUTHORIZING}
            path.write_text(json.dumps(record), encoding='utf-8')
            output = gate.handle_pre_tool_use(box.edit_payload('a_b'))
            got = output and output['hookSpecificOutput']['permissionDecision']
            assert got == decision, (writer, got)


def test_a_session_id_that_needs_no_change_keeps_its_file_name():
    for session in ('0b9d1c1e-52a5-4c0e-9d0a-6a2f7f3f5f10', 'ses_4F.a-b', 's' * 80):
        assert gate.prompt_path(session).name == f'{session}.json'
    names = {gate.prompt_path(session).name for session in ('a/b', 'a:b', 's' * 81)}
    assert len(names) == 3 and all(len(name) <= 110 for name in names), names


if __name__ == '__main__':
    test_an_adapter_prompt_is_not_recorded_and_authorizes_nothing()
    test_an_adapter_prompt_does_not_replace_the_owners_sentence()
    test_harness_and_command_prompts_are_recorded_as_the_owners()
    test_a_claude_code_payload_keeps_its_decisions()
    test_an_odd_origin_or_extension_authorizes_no_write()
    test_harness_and_command_prompts_authorize_a_write()
    test_a_claude_code_payload_authorizes_a_write_as_before()
    test_an_unrecognized_origin_clears_the_previous_authorization()
    test_an_unrecognized_origin_clears_even_a_prompt_that_would_authorize()
    test_an_inexact_origin_is_not_recorded_and_authorizes_no_write()
    test_the_next_recognized_prompt_records_again_after_a_clear()
    test_a_discarded_prompt_leaves_one_log_line_with_its_origin_and_never_its_text()
    test_a_long_origin_is_cut_in_the_log_line()
    test_a_recognized_or_absent_origin_leaves_no_discard_line()
    test_a_refusal_after_a_discarded_prompt_says_the_prompt_was_not_read()
    test_a_claude_code_refusal_keeps_its_text()
    test_a_prompt_or_a_clear_that_cannot_be_stored_leaves_no_earlier_authorization()
    test_a_prompt_that_cannot_be_stored_leaves_one_log_line_without_its_text()
    test_a_replace_that_fails_once_stores_the_prompt_all_the_same()
    test_a_clear_whose_replace_fails_still_names_the_origin_in_the_refusal()
    test_a_clear_that_fails_in_every_way_says_so_in_the_log()
    test_a_record_held_open_by_a_reader_does_not_keep_its_authorization()
    test_a_prompt_with_a_lone_surrogate_is_recorded()
    test_a_typed_prompt_that_quotes_a_marker_clears_the_record_and_leaves_one_line()
    test_a_refusal_after_a_quotation_says_the_prompt_was_not_read_and_how_to_go_on()
    test_a_quoting_prompt_the_adapter_sent_changes_nothing()
    test_a_prompt_the_harness_opens_with_a_marker_keeps_the_record()
    test_an_owner_origin_with_a_prompt_that_is_not_text_clears_the_record()
    test_a_prompt_that_is_not_text_changes_nothing_from_claude_code_or_the_adapter()
    test_an_owner_or_unrecognized_origin_without_a_session_leaves_one_log_line()
    test_an_origin_with_a_control_character_is_escaped_in_the_log_and_the_refusal()
    test_two_sessions_never_share_a_record()
    test_a_record_another_session_wrote_authorizes_nothing()
    test_a_session_id_that_needs_no_change_keeps_its_file_name()
    print('ok: the owner-acts gate records no prompt the adapter sent')
