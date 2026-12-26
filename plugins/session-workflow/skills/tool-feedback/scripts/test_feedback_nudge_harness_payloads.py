"""Tests for feedback_nudge.py on payloads from another harness.

Both arms read Claude Code's transcript. An adapter that runs these hooks on another harness
never supplies `transcript_path`, since that harness keeps no Claude Code transcript, so both
arms must stay silent there: no nudge, no stale-body notice, no once-per-session marker spent,
exit 0. The adapter also marks each prompt with `toolframe.prompt_origin`; a prompt it sent
itself (`adapter`) is no owner turn, so the nudge does not ride it and keeps its slot for the
owner's next prompt, while `harness` and `command` prompts are read by the owner-typed rule of
`prompt_kind.py`, as a Claude Code prompt is.

Every case runs the script as published, in a subprocess.
Stdlib-runnable: `python test_feedback_nudge_harness_payloads.py` prints `ok:`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / 'feedback_nudge.py'
SESSION = 'harness-session-0001'
HANG_GUARD_S = 120  # stops a stuck run; no case passes or fails on elapsed time
EXTENSION = {'harness': 'opencode', 'harness_version': '2.2.5', 'start_folder': '/work/demo'}


def _env(state: Path, targets: Path) -> dict:
    env = {
        k: v
        for k, v in os.environ.items()
        if k
        not in (
            'SESSION_WORKFLOW_FEEDBACK_NUDGE',
            'SESSION_WORKFLOW_STALE_BODY_CHECK',
            'CLAUDE_PLUGIN_DATA',
        )
    }
    env['SESSION_WORKFLOW_NUDGE_STATE_DIR'] = str(state)
    env['FEEDBACK_TARGETS_FILE'] = str(targets)
    env['SESSION_WORKFLOW_NUDGE_MIN_TURNS'] = '2'
    env['PYTHONIOENCODING'] = 'utf-8'
    return env


def _run(flag: str, payload: dict, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(SCRIPT), flag],
        input=json.dumps(payload).encode('utf-8'),
        capture_output=True,
        env=env,
        timeout=HANG_GUARD_S,
    )


def _setup(root: Path) -> tuple[Path, dict]:
    """A state folder, a targets file naming keel, and a transcript that owes a report."""
    state = root / 'state'
    targets = root / 'feedback-targets.toml'
    targets.write_text('[keel]\nrepo = "/tmp/keel"\n', encoding='utf-8')
    transcript = root / 't.jsonl'
    records = [
        {'type': 'user', 'message': {'content': 'first prompt'}},
        {'type': 'user', 'message': {'content': 'second prompt'}},
        {
            'type': 'assistant',
            'message': {
                'content': [
                    {'type': 'tool_use', 'id': 'tu1', 'name': 'Skill', 'input': {'skill': 'keel'}}
                ]
            },
        },
    ]
    transcript.write_text(''.join(json.dumps(r) + '\n' for r in records), encoding='utf-8')
    return transcript, _env(state, targets)


def _prompt(origin: str | None, transcript: Path | None) -> dict:
    payload: dict = {
        'session_id': SESSION,
        'hook_event_name': 'UserPromptSubmit',
        'prompt': 'carry on with the next step',
        'cwd': '/work/demo',
    }
    if transcript is not None:
        payload['transcript_path'] = str(transcript)
    if origin is not None:
        payload['toolframe'] = {**EXTENSION, 'prompt_origin': origin}
    return payload


def _marker(env: dict) -> Path:
    return Path(env['SESSION_WORKFLOW_NUDGE_STATE_DIR']) / f'{SESSION}.nudged'


def _silent(proc: subprocess.CompletedProcess) -> None:
    assert proc.returncode == 0, proc
    assert proc.stdout == b'', proc.stdout
    assert proc.stderr == b'', proc.stderr


def test_a_prompt_with_no_transcript_prints_nothing_and_keeps_the_slot():
    with tempfile.TemporaryDirectory() as tmp:
        _, env = _setup(Path(tmp))
        for origin in ('harness', 'command', 'adapter', None):
            _silent(_run('--prompt-nudge', _prompt(origin, None), env))
            assert not _marker(env).exists(), origin


def test_a_prompt_whose_transcript_cannot_be_read_prints_nothing():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _, env = _setup(root)
        for missing in (root / 'absent.jsonl', root):
            _silent(_run('--prompt-nudge', _prompt('harness', missing), env))
            assert not _marker(env).exists(), missing


def test_a_session_start_with_no_transcript_prints_nothing():
    with tempfile.TemporaryDirectory() as tmp:
        _, env = _setup(Path(tmp))
        for source, detail in (('resume', 'continued'), ('compact', 'compaction')):
            payload = {
                'session_id': SESSION,
                'hook_event_name': 'SessionStart',
                'source': source,
                'cwd': '/work/demo',
                'toolframe': {**EXTENSION, 'session_start_detail': detail},
            }
            _silent(_run('--stale-bodies', payload, env))


def test_an_adapter_prompt_gets_no_nudge_and_leaves_the_slot_unspent():
    with tempfile.TemporaryDirectory() as tmp:
        transcript, env = _setup(Path(tmp))
        _silent(_run('--prompt-nudge', _prompt('adapter', transcript), env))
        assert not _marker(env).exists()
        later = _run('--prompt-nudge', _prompt('harness', transcript), env)
        assert later.returncode == 0, later
        context = json.loads(later.stdout)['hookSpecificOutput']['additionalContext']
        assert 'keel' in context, context
        assert _marker(env).exists()


def test_a_malformed_origin_gets_no_nudge_and_leaves_the_slot_unspent():
    malformed = (
        {**EXTENSION, 'prompt_origin': 'Harness'},
        {**EXTENSION, 'prompt_origin': ' command '},
        {**EXTENSION, 'prompt_origin': ['harness']},
        dict(EXTENSION),
        None,
    )
    for extension in malformed:
        with tempfile.TemporaryDirectory() as tmp:
            transcript, env = _setup(Path(tmp))
            payload = _prompt(None, transcript)
            payload['toolframe'] = extension
            _silent(_run('--prompt-nudge', payload, env))
            assert not _marker(env).exists(), extension
            later = _run('--prompt-nudge', _prompt('harness', transcript), env)
            assert later.returncode == 0 and later.stdout, (extension, later)
            assert _marker(env).exists(), extension


def test_harness_command_and_claude_code_prompts_are_nudged_alike():
    outputs = []
    for origin in ('harness', 'command', None):
        with tempfile.TemporaryDirectory() as tmp:
            transcript, env = _setup(Path(tmp))
            proc = _run('--prompt-nudge', _prompt(origin, transcript), env)
            assert proc.returncode == 0 and proc.stdout, (origin, proc)
            outputs.append(proc.stdout)
    assert len(set(outputs)) == 1, outputs


if __name__ == '__main__':
    test_a_prompt_with_no_transcript_prints_nothing_and_keeps_the_slot()
    test_a_prompt_whose_transcript_cannot_be_read_prints_nothing()
    test_a_session_start_with_no_transcript_prints_nothing()
    test_an_adapter_prompt_gets_no_nudge_and_leaves_the_slot_unspent()
    test_a_malformed_origin_gets_no_nudge_and_leaves_the_slot_unspent()
    test_harness_command_and_claude_code_prompts_are_nudged_alike()
    print('ok: feedback_nudge stays silent with no transcript and skips prompts the adapter sent')
