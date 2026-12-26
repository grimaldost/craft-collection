"""The prompt-origin marker of a bridged payload. Runnable with pytest or `python`.

A harness bridge adds `toolframe.prompt_origin` to the UserPromptSubmit payload:
`harness` for a prompt the harness delivered, `command` for a command a person ran
(its `prompt` is the command line, so it starts with `/`), and `adapter` for a
prompt the bridge sent itself, which no person wrote.
"""

from __future__ import annotations

import json
import sys

from test_inject_dispatch import ROUTING, _Env, _log_records, _run


def _payload(**extra):
    return json.dumps(
        {'session_id': 's1', 'hook_event_name': 'UserPromptSubmit', 'prompt': ROUTING, **extra}
    )


def _decide(tmp_path, **extra):
    """Run one prompt against a fresh state dir: (exit code, stdout, telemetry records)."""
    with _Env(tmp_path):
        code, out = _run(['--prompt-submit'], stdin_text=_payload(**extra))
        records = _log_records(tmp_path)  # inside: the log path reads the scoped state dir
    return code, out, records


def test_an_adapter_prompt_injects_nothing_and_logs_nothing(tmp_path):
    code, out, records = _decide(tmp_path, toolframe={'prompt_origin': 'adapter'})
    assert (code, out, records) == (0, '', [])


def test_a_harness_prompt_gets_the_same_block_as_a_payload_without_the_marker(tmp_path):
    _, plain, _ = _decide(tmp_path / 'plain')
    code, bridged, records = _decide(tmp_path / 'bridged', toolframe={'prompt_origin': 'harness'})
    assert code == 0
    assert '<toolkit-dispatch>' in plain
    assert bridged == plain
    assert len(records) == 1 and records[0]['injected'] is True


def test_a_marker_of_an_unexpected_shape_does_not_silence_the_prompt(tmp_path):
    for i, toolframe in enumerate((None, 'adapter', ['adapter'], {}, {'prompt_origin': None})):
        code, out, _ = _decide(tmp_path / str(i), toolframe=toolframe)
        assert code == 0 and '<toolkit-dispatch>' in out, f'toolframe={toolframe!r}'


if __name__ == '__main__':
    import tempfile
    from pathlib import Path

    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            with tempfile.TemporaryDirectory() as td:
                try:
                    fn(Path(td))
                except AssertionError as exc:
                    failed += 1
                    print(f'FAIL {name}: {exc}')
    if failed:
        sys.exit(1)
    print('ok: all inject_dispatch prompt-origin tests passed')
