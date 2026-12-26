"""Tests for `prompt_kind.is_owner_typed_payload`: the owner-typed rule read from a whole payload.

On a harness other than Claude Code, an adapter that runs these hooks may send a prompt of its
own (a continuation, a plugin's message) through the same UserPromptSubmit entry as a prompt the
person typed, and says so in its extension object: `toolframe.prompt_origin` is `adapter` for
such a prompt, `command` for a command the person ran, and `harness` for a prompt the harness
delivered. When a payload has a `toolframe` key, its prompt can be the owner's only when
`toolframe` is an object whose `prompt_origin` is exactly `harness` or `command`, and then by the
string rule; any other origin or shape is not the owner's. A Claude Code payload, which has no
`toolframe` key, is read exactly as before.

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


ODD_EXTENSIONS = (
    {'prompt_origin': 'Adapter'},
    {'prompt_origin': ['adapter']},
    {'prompt_origin': 'other'},
    {'prompt_origin': None},
    {'prompt_origin': 1},
    {'harness': 'opencode'},
    {},
    None,
    'adapter',
    'harness',
    [1],
    7,
)


def test_an_unknown_origin_or_an_odd_extension_is_never_owner_typed():
    for extension in ODD_EXTENSIONS:
        payload = _payload(OWNER_TEXT)
        payload['toolframe'] = extension
        assert pk.is_owner_typed(OWNER_TEXT)
        assert not pk.is_owner_typed_payload(payload), extension


def test_a_payload_that_is_not_an_object_is_not_owner_typed():
    for value in (None, OWNER_TEXT, ['prompt'], 3):
        assert not pk.is_owner_typed_payload(value), value


def test_the_string_rule_keeps_its_name_and_meaning():
    assert pk.is_owner_typed(OWNER_TEXT)
    assert not pk.is_owner_typed(HAND_BACK)
    assert pk.is_synthetic(HAND_BACK)


# Origins compare exactly: a comparison that strips, folds case or stringifies would take
# each of these for `harness` or `command`.
INEXACT_ORIGINS = ('Harness', 'COMMAND', ' harness ', '', ['harness'], 'ADAPTER', ' adapter')


def test_an_inexact_origin_is_never_owner_typed():
    for origin in INEXACT_ORIGINS:
        assert not pk.is_owner_typed_payload(_payload(OWNER_TEXT, origin)), origin


def test_the_origin_reads_the_three_recognized_values_exactly():
    for origin in ('harness', 'command', 'adapter'):
        assert pk.read_prompt_origin(_payload(OWNER_TEXT, origin)) == origin


def test_a_payload_without_the_key_has_no_origin():
    assert pk.read_prompt_origin(_payload(OWNER_TEXT)) is None
    for value in (None, OWNER_TEXT, ['prompt'], 3):
        assert pk.read_prompt_origin(value) is None, value


def test_any_other_origin_or_shape_is_unrecognized():
    for origin in INEXACT_ORIGINS:
        assert pk.read_prompt_origin(_payload(OWNER_TEXT, origin)) == pk.UNRECOGNIZED_ORIGIN, origin
    for extension in ODD_EXTENSIONS:
        payload = _payload(OWNER_TEXT)
        payload['toolframe'] = extension
        assert pk.read_prompt_origin(payload) == pk.UNRECOGNIZED_ORIGIN, extension
    assert pk.UNRECOGNIZED_ORIGIN not in pk.RECOGNIZED_PROMPT_ORIGINS


def test_the_origin_and_the_owner_rule_agree():
    for extension in (*ODD_EXTENSIONS, *({'prompt_origin': o} for o in INEXACT_ORIGINS)):
        payload = _payload(OWNER_TEXT)
        payload['toolframe'] = extension
        owner = pk.read_prompt_origin(payload) in pk.OWNER_PROMPT_ORIGINS
        assert owner == pk.is_owner_typed_payload(payload), extension


if __name__ == '__main__':
    test_a_claude_code_payload_reads_as_the_string_rule()
    test_an_adapter_prompt_is_never_owner_typed()
    test_harness_and_command_prompts_follow_the_string_rule()
    test_an_unknown_origin_or_an_odd_extension_is_never_owner_typed()
    test_a_payload_that_is_not_an_object_is_not_owner_typed()
    test_the_string_rule_keeps_its_name_and_meaning()
    test_an_inexact_origin_is_never_owner_typed()
    test_the_origin_reads_the_three_recognized_values_exactly()
    test_a_payload_without_the_key_has_no_origin()
    test_any_other_origin_or_shape_is_unrecognized()
    test_the_origin_and_the_owner_rule_agree()
    print('ok: prompt_kind reads a payload whose prompt the adapter sent as not owner-typed')
