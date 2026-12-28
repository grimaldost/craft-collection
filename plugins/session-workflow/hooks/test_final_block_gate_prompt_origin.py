"""Tests for the pending-asks gate's prompt arm on a payload that names the prompt's origin.

An adapter that runs this hook on another harness marks each prompt it delivers with
`toolframe.prompt_origin`: `adapter` for a prompt it sent itself (a continuation, a plugin's
message), `command` for a command the person ran, `harness` for a prompt the harness delivered.
A prompt the adapter sent wakes the session inside the same turn, as a task notification does,
so an ask named before it is not named again. `harness` and `command` prompts open a new turn,
in which each open ask is owed a line again, when the owner-typed rule of `prompt_kind.py` says
the owner wrote them, and a Claude Code payload, which has no `toolframe` object, is read by
that rule alone.

Stdlib-runnable: `python plugins/session-workflow/hooks/test_final_block_gate_prompt_origin.py`
prints `ok:`.
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import final_block_gate as gate

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / 'final_block_gate.py'
SESSION = 'origin-session-0002'
ASK = 'Posso apagar os seis itens da tabela agora? Libera cerca de 2,4 GB.'
ASK_HEAD = 'Posso apagar os seis itens da tabela agora?'
NO_ASK = 'Lote 7 despachado. A bateria passou em 19 de 19 e o commit a7cb5539 esta no branch.'
OWNER_TEXT = 'segue com o proximo lote'
HANG_GUARD_S = 120  # stops a stuck run; no case passes or fails on elapsed time


@contextlib.contextmanager
def _state(mode: str = 'on'):
    names = (gate.STATE_DIR_ENV, gate.GATE, 'CLAUDE_PLUGIN_DATA', 'READER_REPORTS_FILE')
    names += ('SESSION_WORKFLOW_REPORT_FORM', 'CLAUDE_CONFIG_DIR', 'XDG_DATA_HOME')
    saved = {name: os.environ.get(name) for name in names}
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.environ[gate.STATE_DIR_ENV] = tmp
            os.environ[gate.GATE] = mode
            os.environ.pop('CLAUDE_PLUGIN_DATA', None)
            # The field check off, with no settings and no panels of the machine.
            os.environ.pop('READER_REPORTS_FILE', None)
            os.environ.update(CLAUDE_CONFIG_DIR=tmp, XDG_DATA_HOME=tmp)
            os.environ['SESSION_WORKFLOW_REPORT_FORM'] = '0'
            yield Path(tmp)
        finally:
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value


def _prompt(text: str, origin: str | None) -> dict:
    payload = {'session_id': SESSION, 'hook_event_name': 'UserPromptSubmit', 'prompt': text}
    if origin is not None:
        payload['toolframe'] = {'harness': 'opencode', 'prompt_origin': origin}
    return payload


def _stop(message: str) -> dict:
    return {
        'session_id': SESSION,
        'hook_event_name': 'Stop',
        'stop_hook_active': False,
        'last_assistant_message': message,
        'background_tasks': [],
    }


def _advice_after(origin: str | None, text: str = OWNER_TEXT) -> dict | None:
    """The advice of the stop after: a stop that asks, a prompt, a stop without the ask."""
    assert gate.handle_stop(_stop(ASK)) is None
    gate.handle_prompt_submit(_prompt(text, origin))
    return gate.handle_stop(_stop(NO_ASK))


def _named_again_after(origin: str | None, text: str = OWNER_TEXT) -> bool:
    """Whether an ask already named in this turn is named again after the prompt."""
    gate.handle_stop(_stop(ASK))
    assert gate.handle_stop(_stop(NO_ASK)) is not None
    gate.handle_prompt_submit(_prompt(text, origin))
    return gate.handle_stop(_stop(NO_ASK)) is not None


def test_an_adapter_prompt_keeps_the_ledger():
    with _state():
        advice = _advice_after('adapter')
        assert advice is not None
        assert ASK_HEAD in advice['hookSpecificOutput']['additionalContext']


def test_harness_and_command_prompts_open_a_new_turn():
    for origin, text in (('harness', OWNER_TEXT), ('command', '/anchor close')):
        with _state():
            assert _named_again_after(origin, text), origin
    with _state():
        assert not _named_again_after('adapter')


def test_a_synthetic_harness_prompt_keeps_the_ledger():
    hand_back = (
        'Another Claude session sent a message:\n<agent-message from="a1">\n'
        '[Subagent hand-back] The final report of a subagent.\n</agent-message>'
    )
    with _state():
        assert _advice_after('harness', hand_back) is not None


def test_a_claude_code_payload_opens_a_new_turn():
    with _state():
        assert _named_again_after(None)


MALFORMED_EXTENSIONS = (
    {'harness': 'opencode', 'prompt_origin': 'Harness'},
    {'harness': 'opencode', 'prompt_origin': 'COMMAND'},
    {'harness': 'opencode', 'prompt_origin': ' harness '},
    {'harness': 'opencode', 'prompt_origin': ''},
    {'harness': 'opencode', 'prompt_origin': ['harness']},
    {'harness': 'opencode'},
    None,
)


def test_a_malformed_origin_keeps_the_ledger():
    for extension in MALFORMED_EXTENSIONS:
        with _state():
            assert gate.handle_stop(_stop(ASK)) is None
            payload = _prompt(OWNER_TEXT, None)
            payload['toolframe'] = extension
            gate.handle_prompt_submit(payload)
            advice = gate.handle_stop(_stop(NO_ASK))
            assert advice is not None, extension
            assert ASK_HEAD in advice['hookSpecificOutput']['additionalContext'], extension
            gate.handle_prompt_submit(payload)  # still the same turn: not named twice
            assert gate.handle_stop(_stop(NO_ASK)) is None, extension


def test_subprocess_an_adapter_prompt_keeps_the_turn_open():
    with _state() as state:
        env = dict(os.environ)
        env['PYTHONIOENCODING'] = 'utf-8'

        def run(payload: dict, flag: str) -> subprocess.CompletedProcess:
            return subprocess.run(  # noqa: S603 - fixed argv, no shell
                [sys.executable, str(SCRIPT), flag],
                input=json.dumps(payload).encode('utf-8'),
                capture_output=True,
                env=env,
                timeout=HANG_GUARD_S,
            )

        first = run(_stop(ASK), '--stop')
        assert first.returncode == 0 and first.stdout == b'', first
        woke = run(_prompt(OWNER_TEXT, 'adapter'), '--prompt-submit')
        assert woke.returncode == 0 and woke.stdout == b'', woke
        later = run(_stop(NO_ASK), '--stop')
        assert later.returncode == 0, later
        out = json.loads(later.stdout.decode('utf-8'))
        assert ASK_HEAD in out['hookSpecificOutput']['additionalContext'], out
        assert any(state.iterdir())


if __name__ == '__main__':
    test_an_adapter_prompt_keeps_the_ledger()
    test_harness_and_command_prompts_open_a_new_turn()
    test_a_synthetic_harness_prompt_keeps_the_ledger()
    test_a_claude_code_payload_opens_a_new_turn()
    test_a_malformed_origin_keeps_the_ledger()
    test_subprocess_an_adapter_prompt_keeps_the_turn_open()
    print('ok: the pending-asks gate keeps its ledger across a prompt the adapter sent')
