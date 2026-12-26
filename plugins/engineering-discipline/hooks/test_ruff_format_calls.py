"""Tests for ruff_format on calls from another harness, read through `tool_call.read_call`.

Such a call keeps the harness's own tool name (`write`, `edit`, `patch`) and carries a
`tool_profile`, the portable view of the files it changes. `test_ruff_format.py` holds
Claude Code's own shapes.

Runnable with pytest or `python test_ruff_format_calls.py`.
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile

import ruff_format
from ruff_format import batch_files

STATE_DIR_ENV = 'ENGINEERING_DISCIPLINE_STATE_DIR'


def _write(path, text='x=[1,2,\n  3]\n'):
    """Write `text` to `path`, creating parent directories; return the path."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)
    return path


def _declare_ruff(d):
    _write(os.path.join(d, 'ruff.toml'), '')


def _op(kind, path):
    return {'kind': kind, 'path': path}


def _move(source, destination):
    return {'kind': 'move', 'from': source, 'to': destination}


def _call(tool_name, *operations, tool_input=None):
    """One `tool_calls` element: a native tool name and its `file.modify` profile."""
    return {
        'tool_name': tool_name,
        'tool_input': tool_input or {},
        'tool_use_id': 'call-1',
        'tool_response': 'ok',
        'tool_profile': {
            'name': 'file.modify',
            'input': {'operations': list(operations)},
            'result': {},
        },
    }


def _formatted(calls, stop_at):
    """Run main() on a batch of `calls`; return the argv lists it would have run."""
    return _formatted_payload({'tool_calls': calls}, stop_at)


def _formatted_payload(payload, stop_at):
    """Run main() on a whole PostToolBatch `payload`; return the argv lists it would have run."""
    ran = []

    def fake_run(args, **kwargs):
        ran.append(args)

    old_state = os.environ.get(STATE_DIR_ENV)
    old_stdin, old_run = sys.stdin, ruff_format.subprocess.run
    with tempfile.TemporaryDirectory() as state:
        os.environ[STATE_DIR_ENV] = state
        sys.stdin = io.StringIO(json.dumps(payload))
        ruff_format.subprocess.run = fake_run
        try:
            assert ruff_format.main(stop_at=stop_at) == 0
        finally:
            sys.stdin, ruff_format.subprocess.run = old_stdin, old_run
            if old_state is None:
                os.environ.pop(STATE_DIR_ENV, None)
            else:
                os.environ[STATE_DIR_ENV] = old_state
    return ran


def test_write_and_edit_profiles_are_formatted():
    with tempfile.TemporaryDirectory() as d:
        _declare_ruff(d)
        a = _write(os.path.join(d, 'a.py'))
        b = _write(os.path.join(d, 'b.py'))
        ran = _formatted(
            [
                _call('write', _op('write', a), tool_input={'path': a, 'content': 'x'}),
                _call('edit', _op('edit', b), tool_input={'path': b}),
            ],
            d,
        )
        assert ran == [['uvx', 'ruff', 'format', a, b]], ran


def test_patch_formats_what_exists_after_the_batch():
    # Added, updated and moved files are there afterwards; a deleted file and a move's
    # source are not.
    with tempfile.TemporaryDirectory() as d:
        _declare_ruff(d)
        added = _write(os.path.join(d, 'added.py'))
        updated = _write(os.path.join(d, 'updated.py'))
        destination = _write(os.path.join(d, 'pkg', 'new_name.py'))
        source = os.path.join(d, 'old_name.py')
        deleted = os.path.join(d, 'deleted.py')
        patch = _call(
            'patch',
            _op('write', added),
            _op('edit', updated),
            _op('edit', source),
            _move(source, destination),
            _op('delete', deleted),
        )
        ran = _formatted([patch], d)
        assert ran == [['uvx', 'ruff', 'format', added, updated, destination]], ran


def test_profile_paths_are_python_files_in_a_ruff_project_only():
    with tempfile.TemporaryDirectory() as d:
        ruff_repo = os.path.join(d, 'ruff-repo')
        other_repo = os.path.join(d, 'other-repo')
        for repo in (ruff_repo, other_repo):
            os.makedirs(os.path.join(repo, '.git'))
        _declare_ruff(ruff_repo)
        inside = _write(os.path.join(ruff_repo, 'a.py'))
        note = _write(os.path.join(ruff_repo, 'a.md'))
        outside = _write(os.path.join(other_repo, 'b.py'))
        patch = _call('patch', _op('write', inside), _op('write', note), _op('write', outside))
        assert _formatted([patch], d) == [['uvx', 'ruff', 'format', inside]]
        assert _formatted([_call('write', _op('write', outside))], d) == []


def test_one_file_named_by_both_readings_is_formatted_once():
    payload = {
        'tool_calls': [
            {'tool_name': 'Write', 'tool_input': {'file_path': '/a.py'}},
            _call('edit', _op('edit', '/b.py')),
            _call('patch', _op('edit', '/a.py'), _op('edit', '/b.py'), _op('write', '/c.py')),
        ]
    }
    assert batch_files(payload) == ['/a.py', '/b.py', '/c.py']


def test_claude_code_names_keep_their_reading():
    # Write and Edit read `tool_input` alone, whatever a profile says; the other names
    # Claude Code has stay out, with a profile or without one.
    for name in ('Write', 'Edit'):
        call = _call(name, _op('write', '/profile.py'), tool_input={'file_path': '/input.py'})
        assert batch_files({'tool_calls': [call]}) == ['/input.py'], name
        by_path = {'tool_name': name, 'tool_input': {'path': '/fallback.py'}}
        assert batch_files({'tool_calls': [by_path]}) == ['/fallback.py'], name
    for name, tool_input in (
        ('MultiEdit', {'file_path': '/a.py'}),
        ('NotebookEdit', {'notebook_path': '/a.py'}),
        ('Bash', {'command': 'touch /a.py', 'file_path': '/a.py'}),
        ('PowerShell', {'command': 'ni /a.py', 'file_path': '/a.py'}),
    ):
        plain = {'tool_name': name, 'tool_input': tool_input}
        profiled = _call(name, _op('write', '/a.py'), tool_input=tool_input)
        assert batch_files({'tool_calls': [plain]}) == [], name
        assert batch_files({'tool_calls': [profiled]}) == [], name


def test_a_call_without_a_file_profile_names_no_file():
    shell = {
        'tool_name': 'shell',
        'tool_input': {'command': 'touch /a.py'},
        'tool_profile': {'name': 'shell', 'input': {'command': 'touch /a.py'}},
    }
    untyped = {'tool_name': 'write', 'tool_input': {'path': '/a.py', 'file_path': '/a.py'}}
    assert batch_files({'tool_calls': [shell, untyped]}) == []


def test_malformed_calls_are_skipped():
    good = _call('write', _op('write', '/a.py'))
    bad = [
        None,
        'write',
        {},
        {'tool_name': ['write'], 'tool_input': {}},
        {'tool_name': 'write', 'tool_profile': 'file.modify'},
        {'tool_name': 'write', 'tool_profile': {'name': 'file.modify', 'input': {}}},
        _call('patch', 'not an operation', {'kind': 'write', 'path': 5}),
    ]
    assert batch_files({'tool_calls': [*bad, good]}) == ['/a.py']


def _opencode_batch(calls, outcomes):
    """An opencode PostToolBatch payload: its `toolframe` object holds `call_outcomes`."""
    return {'tool_calls': calls, 'toolframe': {'call_outcomes': outcomes}}


def _bytes(path):
    with open(path, 'rb') as fh:
        return fh.read()


def test_a_refused_call_formats_nothing():
    # The adapter refused the write, yet the call reaches the batch with its profile and
    # the file it names exists, unformatted.
    with tempfile.TemporaryDirectory() as d:
        _declare_ruff(d)
        a = _write(os.path.join(d, 'a.py'))
        before = _bytes(a)
        payload = _opencode_batch([_call('write', _op('write', a))], ['refused'])
        assert _formatted_payload(payload, d) == []
        assert _bytes(a) == before


def test_a_failed_call_formats_nothing():
    with tempfile.TemporaryDirectory() as d:
        _declare_ruff(d)
        a = _write(os.path.join(d, 'a.py'))
        before = _bytes(a)
        payload = _opencode_batch([_call('edit', _op('edit', a))], ['error'])
        assert _formatted_payload(payload, d) == []
        assert _bytes(a) == before


def test_an_interrupted_or_unknown_call_formats_nothing():
    with tempfile.TemporaryDirectory() as d:
        _declare_ruff(d)
        a = _write(os.path.join(d, 'a.py'))
        before = _bytes(a)
        for outcome in ('interrupted', 'unknown', 'OK', None, 1):
            payload = _opencode_batch([_call('patch', _op('edit', a))], [outcome])
            assert _formatted_payload(payload, d) == [], outcome
        assert _bytes(a) == before


def test_a_call_that_ended_without_error_is_formatted():
    with tempfile.TemporaryDirectory() as d:
        _declare_ruff(d)
        a = _write(os.path.join(d, 'a.py'))
        b = _write(os.path.join(d, 'b.py'))
        c = _write(os.path.join(d, 'c.py'))
        calls = [
            _call('write', _op('write', a)),
            _call('write', _op('write', b)),
            _call('edit', _op('edit', c)),
        ]
        payload = _opencode_batch(calls, ['ok', 'refused', 'ok'])
        assert _formatted_payload(payload, d) == [['uvx', 'ruff', 'format', a, c]]


def test_without_matching_call_outcomes_nothing_is_formatted():
    with tempfile.TemporaryDirectory() as d:
        _declare_ruff(d)
        a = _write(os.path.join(d, 'a.py'))
        calls = [_call('write', _op('write', a))]
        for toolframe in (
            {},
            {'call_outcomes': None},
            {'call_outcomes': 'ok'},
            {'call_outcomes': {'0': 'ok'}},
            {'call_outcomes': []},
            {'call_outcomes': ['ok', 'ok']},
            None,
            'ok',
        ):
            payload = {'tool_calls': calls, 'toolframe': toolframe}
            assert _formatted_payload(payload, d) == [], toolframe


def test_a_claude_code_payload_is_read_as_before():
    # No `toolframe` object: every listed call is read, whatever its outcome was.
    with tempfile.TemporaryDirectory() as d:
        _declare_ruff(d)
        a = _write(os.path.join(d, 'a.py'))
        b = _write(os.path.join(d, 'b.py'))
        payload = {
            'tool_calls': [
                {'tool_name': 'Write', 'tool_input': {'file_path': a}},
                {'tool_name': 'Edit', 'tool_input': {'file_path': b}, 'tool_response': 'denied'},
            ]
        }
        assert _formatted_payload(payload, d) == [['uvx', 'ruff', 'format', a, b]]


if __name__ == '__main__':
    test_write_and_edit_profiles_are_formatted()
    test_patch_formats_what_exists_after_the_batch()
    test_profile_paths_are_python_files_in_a_ruff_project_only()
    test_one_file_named_by_both_readings_is_formatted_once()
    test_claude_code_names_keep_their_reading()
    test_a_call_without_a_file_profile_names_no_file()
    test_malformed_calls_are_skipped()
    test_a_refused_call_formats_nothing()
    test_a_failed_call_formats_nothing()
    test_an_interrupted_or_unknown_call_formats_nothing()
    test_a_call_that_ended_without_error_is_formatted()
    test_without_matching_call_outcomes_nothing_is_formatted()
    test_a_claude_code_payload_is_read_as_before()
    print('ok: all ruff_format call-reading tests passed')
