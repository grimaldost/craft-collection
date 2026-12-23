"""Tests for `prompt_kind.is_owner_typed_payload`: the owner-typed rule read from a whole payload.

On a harness other than Claude Code, an adapter that runs these hooks may send a prompt of its
own (a continuation, a plugin's message) through the same UserPromptSubmit entry as a prompt the
person typed, and says so in its extension object: `toolframe.prompt_origin` is `adapter` for
such a prompt, `command` for a command the person ran, and `harness` for a prompt the harness
delivered. The payload form is false for `adapter` and otherwise the string rule of the prompt,
so a Claude Code payload, which has no `toolframe` object, is read exactly as before.

Stdlib-runnable: `python plugins/session-workflow/hooks/test_prompt_kind_payload.py` prints `ok:`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prompt_kind as pk

OWNER_TEXT = 'pode seguir com as recomendações'
COMMAND_TEXT = '/anchor close'
HAND_BACK = (
    'Another Claude session sent a message:\n<agent-message from="a1">\n'
    '[Subagent hand-back] The text below is the final report of a subagent.\n</agent-message>'
)


def _payload(prompt: object, origin: object = None, *, extension: object = None) -> dict:
    payload: dict = {'hook_event_name': 'UserPromptSubmit', 'session_id': 's1', 'prompt': prompt}
    if extension is not None:
        payload['toolframe'] = extension
    elif origin is not None:
        payload['toolframe'] = {'harness': 'opencode', 'prompt_origin': origin}
    return payload


def test_a_claude_code_payload_reads_as_the_string_rule():
    for prompt in (OWNER_TEXT, COMMAND_TEXT, HAND_BACK, '', None, 7):
        assert pk.is_owner_typed_payload(_payload(prompt)) == pk.is_owner_typed(prompt), prompt


def test_an_adapter_prompt_is_never_owner_typed():
    for prompt in (OWNER_TEXT, COMMAND_TEXT, 'pode editar o CLAUDE.md'):
        assert pk.is_owner_typed(prompt)
        assert not pk.is_owner_typed_payload(_payload(prompt, 'adapter')), prompt


def test_harness_and_command_prompts_follow_the_string_rule():
    for origin in ('harness', 'command'):
        assert pk.is_owner_typed_payload(_payload(OWNER_TEXT, origin))
        assert pk.is_owner_typed_payload(_payload(COMMAND_TEXT, origin))
        assert not pk.is_owner_typed_payload(_payload(HAND_BACK, origin))
        assert not pk.is_owner_typed_payload(_payload(None, origin))


def test_an_unknown_origin_or_an_odd_extension_follows_the_string_rule():
    for extension in ({'prompt_origin': 'other'}, {'prompt_origin': None}, {}, 'adapter', [1]):
        assert pk.is_owner_typed_payload(_payload(OWNER_TEXT, extension=extension)), extension
        assert not pk.is_owner_typed_payload(_payload(HAND_BACK, extension=extension)), extension


def test_a_payload_that_is_not_an_object_is_not_owner_typed():
    for value in (None, OWNER_TEXT, ['prompt'], 3):
        assert not pk.is_owner_typed_payload(value), value


def test_the_string_rule_keeps_its_name_and_meaning():
    assert pk.is_owner_typed(OWNER_TEXT)
    assert not pk.is_owner_typed(HAND_BACK)
    assert pk.is_synthetic(HAND_BACK)


if __name__ == '__main__':
    test_a_claude_code_payload_reads_as_the_string_rule()
    test_an_adapter_prompt_is_never_owner_typed()
    test_harness_and_command_prompts_follow_the_string_rule()
    test_an_unknown_origin_or_an_odd_extension_follows_the_string_rule()
    test_a_payload_that_is_not_an_object_is_not_owner_typed()
    test_the_string_rule_keeps_its_name_and_meaning()
    print('ok: prompt_kind reads a payload whose prompt the adapter sent as not owner-typed')
