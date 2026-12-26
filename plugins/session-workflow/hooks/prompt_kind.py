"""Is a UserPromptSubmit `prompt` owner-typed or synthetic? One rule for every hook.

    from prompt_kind import is_owner_typed, is_synthetic

    is_owner_typed(payload.get('prompt'))  # True only for text the owner sent
    is_synthetic(payload.get('prompt'))    # the complement; a non-string is synthetic
    is_owner_typed_payload(payload)        # the same rule, read from the whole payload

A subagent hand-back, a cross-session message, a task notification, a system
notification and a desktop side-session event reach the session through
UserPromptSubmit exactly like a prompt the owner typed. No owner wrote them, so a
hook that counts owner turns or reads the owner's words must skip them. This module
is that rule, shared by the pending-asks gate (a new turn), the feedback nudge (owner
turns) and the owner-acts gate (the owner's latest words), so they cannot disagree.

The rule is lexical, on the head of the prompt:
- a synthetic prefix at the start (`SYNTHETIC_PREFIXES`), or a synthetic marker in
  the first `SYNTHETIC_HEAD_CHARS` characters (`SYNTHETIC_MARKERS`), as in
  humblepowers' `inject_dispatch.py`, whose tuples are a subset of these (a parity
  test pins it);
- the same two checks again after the leading `<system-reminder>` blocks the desktop
  app prepends to a prompt, so a long reminder cannot push the real head out of the
  window; a prompt that is nothing but reminders carries no owner text and is synthetic.

Shapes added here beyond humblepowers' (found in the eleven transcripts diagnosed
on 2026-10-25, reported as a humblepowers follow-up): the desktop side-session event
(`<side-sessions-event>` after the reminders) and the first prompt of a session that
another session started (`Background (from the session that started this one):`).

On another harness, an adapter that runs these hooks may send a prompt of its own through the
same UserPromptSubmit entry, and names where each prompt came from in its extension object:
`toolframe.prompt_origin` is `adapter` for a prompt the adapter sent, `command` for a command the
person ran, and `harness` for a prompt the harness delivered. `is_owner_typed_payload` reads the
whole payload and fails closed: with a `toolframe` key, only an object whose `prompt_origin` is
`harness` or `command` lets `is_owner_typed` of its `prompt` decide; anything else is not the
owner's. Origins compare exactly (`Harness` or ` harness ` is not `harness`). A Claude Code
payload has no `toolframe` key, so the payload form gives the string rule's answer for it.
`read_prompt_origin` names the origin itself, for a hook that treats an `adapter` prompt and
an unrecognized one differently (the owner-acts gate keeps its record across the first and
clears it on the second). `harness` says the harness delivered the prompt, not that a person
typed it: opencode does not tell a typed prompt from one an API client sent (craft-collection
ADR-0015).

Pure: no I/O, no environment. Stdlib only.
"""

from __future__ import annotations

import re

SYNTHETIC_PREFIXES = ('[SYSTEM NOTIFICATION', '<task-notification>', '<side-sessions-event')
SYNTHETIC_MARKERS = (
    '[Subagent hand-back]',
    '<agent-message',
    '<cross-session-message',
    'Another Claude session sent a message',
    'Background (from the session that started this one)',
)
SYNTHETIC_HEAD_CHARS = 500
_LEADING_REMINDER = re.compile(r'\A\s*<system-reminder>.*?</system-reminder>\s*', re.S)


def _head_is_synthetic(text: str) -> bool:
    return text.startswith(SYNTHETIC_PREFIXES) or any(
        marker in text[:SYNTHETIC_HEAD_CHARS] for marker in SYNTHETIC_MARKERS
    )


def _strip_leading_reminders(text: str) -> str:
    while True:
        match = _LEADING_REMINDER.match(text)
        if match is None:
            return text
        text = text[match.end() :]


def is_synthetic(prompt: object) -> bool:
    """True when no owner typed `prompt`: a notice, a hand-back, a peer message, or not a string."""
    if not isinstance(prompt, str):
        return True
    text = prompt.strip()
    if _head_is_synthetic(text):
        return True
    body = _strip_leading_reminders(text).strip()
    if not body and body != text:
        return True  # only reminders: no owner text
    return _head_is_synthetic(body)


def is_owner_typed(prompt: object) -> bool:
    """True when `prompt` is text the owner sent (typed, pasted, or a slash command)."""
    return not is_synthetic(prompt)


# The adapter's prompt origins that can carry the owner's words: a prompt the harness
# delivered and a command the person ran. Every other origin is no person's words.
OWNER_PROMPT_ORIGINS = ('harness', 'command')
# Every origin the adapter defines; `adapter` is a prompt it sent itself.
RECOGNIZED_PROMPT_ORIGINS = (*OWNER_PROMPT_ORIGINS, 'adapter')
# What `read_prompt_origin` gives for any other value or shape.
UNRECOGNIZED_ORIGIN = 'unrecognized'


def read_prompt_origin(payload: object) -> str | None:
    """The prompt origin a payload carries: None when it has no `toolframe` key (a Claude Code
    payload) or is not an object; `harness`, `command` or `adapter` when `toolframe` is an
    object whose `prompt_origin` is exactly that string; `UNRECOGNIZED_ORIGIN` for anything
    else (no value, null, another type, another string, a value differing only in case or
    spaces, or a `toolframe` that is not an object)."""
    if not isinstance(payload, dict) or 'toolframe' not in payload:
        return None
    extension = payload['toolframe']
    origin = extension.get('prompt_origin') if isinstance(extension, dict) else None
    if isinstance(origin, str) and origin in RECOGNIZED_PROMPT_ORIGINS:
        return origin
    return UNRECOGNIZED_ORIGIN


def is_owner_typed_payload(payload: object) -> bool:
    """True when the payload's `prompt` is text the owner sent, read with the adapter's marker.

    Fails closed: when the payload has a `toolframe` key, the prompt can be the owner's only
    when `toolframe` is an object whose `prompt_origin` is exactly `harness` or `command`;
    `adapter` (a prompt the adapter sent, which no person typed), any other value, a missing
    value or a `toolframe` that is not an object is not the owner's. A payload that is not an
    object is not the owner's either. Otherwise `is_owner_typed` of the payload's `prompt`, so
    a Claude Code payload, with no `toolframe` key, reads the prompt as before."""
    if not isinstance(payload, dict):
        return False
    origin = read_prompt_origin(payload)
    if origin is not None and origin not in OWNER_PROMPT_ORIGINS:
        return False
    return is_owner_typed(payload.get('prompt'))
