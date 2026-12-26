"""Tests for the owner-acts gate's prompt arm on a payload that names the prompt's origin.

An adapter that runs this hook on another harness marks each prompt it delivers with
`toolframe.prompt_origin`: `adapter` for a prompt it sent itself, `command` for a command the
person ran, `harness` for a prompt the harness delivered. A prompt the adapter sent is no
person's words, so the gate must not record it as the owner's latest prompt: it can neither
authorize an act nor replace the sentence that did. Only `harness` and `command` prompts are
read as the owner's, by the owner-typed rule of `prompt_kind.py`: any other origin, a missing one
or a `toolframe` that is not an object authorizes nothing. A Claude Code payload, which has no
`toolframe` key, keeps its decisions.

Every case runs the hook as published, in a subprocess, against a temporary governed home.
Stdlib-runnable: `python plugins/session-workflow/hooks/test_owner_acts_gate_prompt_origin.py`
prints `ok:`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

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

    def write_claude_md(self) -> subprocess.CompletedProcess:
        payload = {
            'session_id': SESSION,
            'cwd': str(self.repo),
            'hook_event_name': 'PreToolUse',
            'tool_name': 'Write',
            'tool_input': {'file_path': str(self.home / 'CLAUDE.md'), 'content': 'x'},
        }
        return self.run(payload, '--pre-tool-use')

    def edit_claude_md(self) -> subprocess.CompletedProcess:
        payload = {
            'session_id': SESSION,
            'cwd': str(self.repo),
            'hook_event_name': 'PreToolUse',
            'tool_name': 'Edit',
            'tool_input': {
                'file_path': str(self.home / 'CLAUDE.md'),
                'old_string': 'a',
                'new_string': 'b',
            },
        }
        return self.run(payload, '--pre-tool-use')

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
    print('ok: the owner-acts gate records no prompt the adapter sent')
