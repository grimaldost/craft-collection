"""Tests for anchor_inject.py on payloads from another harness.

An adapter that runs this hook on another harness gives a file call under the harness's own
tool name (`write`, `edit`, `patch`) with a `tool_profile` of name `file.modify`, whose
operations carry absolute paths (`write` and `edit` a `path`, `move` a `from` and a `to`,
`delete` a `path`). The post-write arm reads such a call through the plugin's shared call
reader, `hooks/tool_call.py`, and treats every path that still exists after the call as a
written file, so a deleted anchor or a move's source is no write; Claude Code's names keep
their reading of `tool_input.file_path`.

The same adapter supplies no `transcript_path`, so the SessionStart arm cannot read where a
continuing session started from the transcript. It takes the start folder from
`toolframe.start_folder` instead, when the transcript path is absent.

Every case runs the script as published, in a subprocess fed a real payload.
Stdlib-runnable: `python test_anchor_inject_harness_payloads.py` runs every test and prints `ok:`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / 'anchor_inject.py'
SESSION = 'harness-session-0002'
HANG_GUARD_S = 120  # stops a stuck run; no case passes or fails on elapsed time
_PLUGIN_DATA = tempfile.TemporaryDirectory(prefix='anchor-harness-test-data-')
LIVE_BODY = '# Mission\n{m}\n# Cursor\nnext: {m} next step\n'


def _anchor(base: Path, name: str, mission: str, *, big: bool = False) -> Path:
    anchors = base / '.claude' / 'anchors'
    anchors.mkdir(parents=True, exist_ok=True)
    body = LIVE_BODY.format(m=mission)
    if big:
        body += '# Notes\n' + ('a long line of notes kept above the tail marker\n' * 200)
    path = anchors / name
    path.write_text('---\nformat: anchor/v1\nstep: 3\n---\n' + body, encoding='utf-8')
    return path


def _env() -> dict:
    env = dict(os.environ)
    env['CLAUDE_PLUGIN_DATA'] = _PLUGIN_DATA.name
    env.pop('SESSION_WORKFLOW_ANCHOR_HOOKS', None)
    env['PYTHONIOENCODING'] = 'utf-8'
    return env


def _run(args: list[str], payload: dict) -> subprocess.CompletedProcess:
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(SCRIPT), *args],
        input=json.dumps(payload),
        capture_output=True,
        encoding='utf-8',
        env=_env(),
        timeout=HANG_GUARD_S,
    )


def _owners(anchors: Path) -> dict:
    path = anchors / '.owners.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}


def _file_call(tool: str, operations: list[dict], tool_input: dict, cwd: Path) -> dict:
    return {
        'hook_event_name': 'PostToolUse',
        'session_id': SESSION,
        'cwd': str(cwd),
        'tool_name': tool,
        'tool_input': tool_input,
        'tool_use_id': 'call-1',
        'tool_response': {},
        'tool_profile': {
            'name': 'file.modify',
            'input': {'operations': operations},
            'result': {},
        },
        'toolframe': {'harness': 'opencode', 'harness_version': '2.2.5'},
    }


def _write(path: Path, cwd: Path) -> dict:
    return _file_call(
        'write',
        [{'kind': 'write', 'path': str(path)}],
        {'filePath': str(path), 'content': 'x'},
        cwd,
    )


def _warning(proc: subprocess.CompletedProcess) -> str:
    assert proc.returncode == 0, proc
    out = json.loads(proc.stdout)['hookSpecificOutput']
    assert out['hookEventName'] == 'PostToolUse', out
    return out['additionalContext']


# --- the post-write arm -----------------------------------------------------------


def test_a_profile_write_to_a_large_open_anchor_warns_and_records_its_owner():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        anchor = _anchor(base, 'run.md', 'ship the release', big=True)
        warning = _warning(_run(['--post-write'], _write(anchor, base)))
        assert 'anchor-size-warning' in warning and 'run.md' in warning, warning
        assert _owners(anchor.parent) == {'run.md': SESSION}
        assert (anchor.parent / '.gitignore').read_text(encoding='utf-8').strip() == '*'


def test_a_profile_edit_to_a_small_open_anchor_records_its_owner_silently():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        anchor = _anchor(base, 'run.md', 'ship the release')
        payload = _file_call(
            'edit',
            [{'kind': 'edit', 'path': str(anchor)}],
            {'filePath': str(anchor), 'oldString': 'a', 'newString': 'b'},
            base,
        )
        proc = _run(['--post-write'], payload)
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert _owners(anchor.parent) == {'run.md': SESSION}


def test_a_windows_path_in_a_profile_is_read_as_an_anchor_path():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        anchor = _anchor(base, 'run.md', 'ship the release')
        raw = str(anchor).replace('/', '\\')
        payload = _file_call('write', [{'kind': 'write', 'path': raw}], {'filePath': raw}, base)
        assert _run(['--post-write'], payload).returncode == 0
        assert _owners(anchor.parent) == {'run.md': SESSION}


def test_a_patch_move_records_the_destination_and_not_the_source():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        anchors = base / '.claude' / 'anchors'
        destination = _anchor(base, 'moved.md', 'ship the release')
        source = anchors / 'draft.md'  # gone after the move
        payload = _file_call(
            'patch',
            [
                {'kind': 'edit', 'path': str(source)},
                {'kind': 'move', 'from': str(source), 'to': str(destination)},
            ],
            {'patchText': '*** Begin Patch\n*** End Patch'},
            base,
        )
        proc = _run(['--post-write'], payload)
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert _owners(anchors) == {'moved.md': SESSION}


def test_a_patch_over_two_large_anchors_records_both_and_prints_one_json_object():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        first = _anchor(base, 'one.md', 'first track', big=True)
        second = _anchor(base, 'two.md', 'second track', big=True)
        payload = _file_call(
            'patch',
            [{'kind': 'edit', 'path': str(first)}, {'kind': 'edit', 'path': str(second)}],
            {'patchText': '*** Begin Patch\n*** End Patch'},
            base,
        )
        warning = _warning(_run(['--post-write'], payload))
        assert 'one.md' in warning and 'two.md' in warning, warning
        assert _owners(first.parent) == {'one.md': SESSION, 'two.md': SESSION}


def test_a_deleted_anchor_and_a_file_outside_the_anchors_are_no_anchor_write():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        anchors = base / '.claude' / 'anchors'
        _anchor(base, 'live.md', 'a live track')
        gone = anchors / 'gone.md'
        other = base / 'notes.md'
        other.write_text('notes\n', encoding='utf-8')
        payload = _file_call(
            'patch',
            [{'kind': 'delete', 'path': str(gone)}, {'kind': 'write', 'path': str(other)}],
            {'patchText': '*** Begin Patch\n*** End Patch'},
            base,
        )
        proc = _run(['--post-write'], payload)
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert _owners(anchors) == {}


def test_a_closed_anchor_written_through_a_profile_is_ignored():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        anchor = _anchor(base, 'done.closed.md', 'finished', big=True)
        proc = _run(['--post-write'], _write(anchor, base))
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert _owners(anchor.parent) == {}


def test_claude_code_names_keep_reading_tool_input_file_path():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        named = _anchor(base, 'named.md', 'the named file')
        profiled = _anchor(base, 'profiled.md', 'only in the profile')
        payload = _file_call(
            'Write',
            [{'kind': 'write', 'path': str(profiled)}],
            {'file_path': str(named), 'content': 'x'},
            base,
        )
        proc = _run(['--post-write'], payload)
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert _owners(named.parent) == {'named.md': SESSION}


def test_a_dotdot_path_through_an_anchors_folder_is_no_anchor_write():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        project = base / 'proj'
        docs = project / 'docs'
        (docs / '.claude' / 'anchors').mkdir(parents=True)
        note = docs / 'note.md'  # where the path lands once its '..' are resolved
        note.write_text('notes\n', encoding='utf-8')
        real = _anchor(project, 'run.md', 'the real track')
        sneaky = str(docs / '.claude' / 'anchors') + '/../../note.md'
        payload = _file_call(
            'patch',
            [{'kind': 'write', 'path': sneaky}, {'kind': 'edit', 'path': str(real)}],
            {'patchText': '*** Begin Patch\n*** End Patch'},
            project,
        )
        proc = _run(['--post-write'], payload)
        assert proc.returncode == 0 and proc.stdout == '', proc
        for folder in (docs, project, docs / '.claude', docs / '.claude' / 'anchors'):
            assert not (folder / '.gitignore').exists(), folder
            assert not (folder / '.owners.json').exists(), folder
        assert _owners(real.parent) == {'run.md': SESSION}


def test_a_dotdot_file_path_is_no_anchor_write_for_claude_code_either():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        docs = base / 'docs'
        (docs / '.claude' / 'anchors').mkdir(parents=True)
        note = docs / 'note.md'
        note.write_text('notes\n', encoding='utf-8')
        sneaky = str(docs / '.claude' / 'anchors') + '/../../note.md'
        payload = _file_call('Write', [], {'file_path': sneaky, 'content': 'x'}, base)
        proc = _run(['--post-write'], payload)
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert not (docs / '.gitignore').exists()
        assert not (docs / '.owners.json').exists()


def _run_with_data(args: list[str], payload: dict, data: Path) -> subprocess.CompletedProcess:
    env = _env()
    env['CLAUDE_PLUGIN_DATA'] = str(data)
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(SCRIPT), *args],
        input=json.dumps(payload),
        capture_output=True,
        encoding='utf-8',
        env=env,
        timeout=HANG_GUARD_S,
    )


def _written_files(data: Path) -> list[str]:
    """The `file` of each `anchor-write` record in the central log under `data`."""
    log = data / 'anchor-hooks' / 'log.ndjson'
    if not log.is_file():
        return []
    records = [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines() if line]
    return [r['file'] for r in records if r.get('event') == 'anchor-write']


def test_a_deleted_anchor_leaves_no_anchor_write_record():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        data = base / 'data'
        anchors = base / '.claude' / 'anchors'
        live = _anchor(base, 'live.md', 'a live track')
        gone = anchors / 'gone.md'
        payload = _file_call(
            'patch',
            [{'kind': 'delete', 'path': str(gone)}, {'kind': 'edit', 'path': str(live)}],
            {'patchText': '*** Begin Patch\n*** End Patch'},
            base,
        )
        proc = _run_with_data(['--post-write'], payload, data)
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert _written_files(data) == ['live.md']


def test_a_moves_source_leaves_no_anchor_write_record():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        data = base / 'data'
        anchors = base / '.claude' / 'anchors'
        destination = _anchor(base, 'moved.md', 'ship the release')
        source = anchors / 'draft.md'  # gone after the move
        payload = _file_call(
            'patch',
            [
                {'kind': 'edit', 'path': str(source)},
                {'kind': 'move', 'from': str(source), 'to': str(destination)},
            ],
            {'patchText': '*** Begin Patch\n*** End Patch'},
            base,
        )
        proc = _run_with_data(['--post-write'], payload, data)
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert _written_files(data) == ['moved.md']


def test_a_profile_is_read_whole_even_when_file_path_names_an_anchor():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        first = _anchor(base, 'one.md', 'first track')
        second = _anchor(base, 'two.md', 'second track')
        payload = _file_call(
            'patch',
            [{'kind': 'edit', 'path': str(first)}, {'kind': 'edit', 'path': str(second)}],
            {'file_path': str(first)},
            base,
        )
        proc = _run(['--post-write'], payload)
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert _owners(first.parent) == {'one.md': SESSION, 'two.md': SESSION}


def test_a_deleted_anchor_named_by_file_path_beside_a_profile_is_no_write():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        data = base / 'data'
        anchors = base / '.claude' / 'anchors'
        live = _anchor(base, 'live.md', 'a live track')
        gone = anchors / 'gone.md'
        payload = _file_call(
            'patch',
            [{'kind': 'delete', 'path': str(gone)}, {'kind': 'edit', 'path': str(live)}],
            {'file_path': str(gone)},
            base,
        )
        proc = _run_with_data(['--post-write'], payload, data)
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert _written_files(data) == ['live.md']
        assert _owners(anchors) == {'live.md': SESSION}


def test_another_name_without_a_profile_still_reads_file_path():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        anchor = _anchor(base, 'run.md', 'ship the release')
        payload = {
            'hook_event_name': 'PostToolUse',
            'session_id': SESSION,
            'cwd': str(base),
            'tool_name': 'apply',
            'tool_input': {'file_path': str(anchor)},
            'tool_response': {},
        }
        assert _run(['--post-write'], payload).returncode == 0
        assert _owners(anchor.parent) == {'run.md': SESSION}


def test_a_file_in_a_subfolder_of_the_anchors_is_no_anchor_write():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        sub = base / '.claude' / 'anchors' / 'archive'
        sub.mkdir(parents=True)
        note = sub / 'note.md'
        note.write_text('---\nformat: anchor/v1\n---\n# Cursor\nnext: x\n', encoding='utf-8')
        payload = _file_call('Write', [], {'file_path': str(note), 'content': 'x'}, base)
        proc = _run(['--post-write'], payload)
        assert proc.returncode == 0 and proc.stdout == '', proc
        assert not (sub / '.gitignore').exists()
        assert not (sub / '.owners.json').exists()


def test_a_dotdot_that_lands_in_an_anchors_folder_is_an_anchor_write():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        anchor = _anchor(base, 'run.md', 'the real track')
        (base / 'sub').mkdir()
        raw = str(base / 'sub') + '/../.claude/anchors/run.md'
        payload = _file_call('write', [{'kind': 'write', 'path': raw}], {'filePath': raw}, base)
        assert _run(['--post-write'], payload).returncode == 0
        assert _owners(anchor.parent) == {'run.md': SESSION}


# --- the SessionStart arm ---------------------------------------------------------


def _session_start(cwd: Path, source: str, start_folder: Path | None, transcript=None) -> dict:
    payload = {
        'hook_event_name': 'SessionStart',
        'session_id': SESSION,
        'source': source,
        'cwd': str(cwd),
        'toolframe': {'harness': 'opencode', 'session_start_detail': 'continued'},
    }
    if start_folder is not None:
        payload['toolframe']['start_folder'] = str(start_folder)
    if transcript is not None:
        payload['transcript_path'] = str(transcript)
    return payload


def test_the_start_folder_finds_the_anchor_after_the_folder_moved():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        start, moved = base / 'start', base / 'moved'
        moved.mkdir(parents=True)
        _anchor(start, 'run.md', 'armed where the session started')
        for source in ('resume', 'compact'):
            proc = _run([], _session_start(moved, source, start))
            assert proc.returncode == 0, proc
            context = json.loads(proc.stdout)['hookSpecificOutput']['additionalContext']
            assert 'armed where the session started' in context, (source, context)


def test_without_the_start_folder_the_moved_session_finds_nothing():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        start, moved = base / 'start', base / 'moved'
        moved.mkdir(parents=True)
        _anchor(start, 'run.md', 'armed where the session started')
        proc = _run([], _session_start(moved, 'resume', None))
        assert proc.returncode == 0 and proc.stdout == '', proc


def test_a_transcript_path_wins_over_the_start_folder():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        start, other, moved = base / 'start', base / 'other', base / 'moved'
        for folder in (other, moved):
            folder.mkdir(parents=True)
        _anchor(start, 'run.md', 'armed where the extension says')
        transcript = base / 't.jsonl'
        transcript.write_text(json.dumps({'cwd': str(other)}) + '\n', encoding='utf-8')
        proc = _run([], _session_start(moved, 'resume', start, transcript))
        assert proc.returncode == 0 and proc.stdout == '', proc


def test_an_odd_start_folder_value_is_ignored():
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        moved = base / 'moved'
        moved.mkdir(parents=True)
        for value in ('', 7, None, ['x']):
            payload = _session_start(moved, 'resume', None)
            payload['toolframe']['start_folder'] = value
            proc = _run([], payload)
            assert proc.returncode == 0 and proc.stdout == '', (value, proc)


def test_a_relative_or_dotdot_start_folder_reports_no_move():
    import anchor_inject as ai

    with tempfile.TemporaryDirectory() as d:
        cwd = Path(d) / 'here'
        (cwd / 'sub').mkdir(parents=True)
        for value in ('.', 'here', str(cwd / 'sub') + '/..', str(cwd) + '/./'):
            _, _, moved = ai.resolve_anchors(cwd, 'resume', None, '', start_folder=value)
            assert moved is None, (value, moved)


def test_a_dotdot_cwd_equal_to_the_start_folder_reports_no_move():
    import anchor_inject as ai

    with tempfile.TemporaryDirectory() as d:
        here = Path(d) / 'here'
        (here / 'sub').mkdir(parents=True)
        cwd = Path(str(here / 'sub') + '/..')
        for value in (str(cwd), str(here)):
            _, _, moved = ai.resolve_anchors(cwd, 'resume', None, '', start_folder=value)
            assert moved is None, (value, moved)


def test_a_dotdot_cwd_with_an_anchor_injects_no_move_line():
    with tempfile.TemporaryDirectory() as d:
        here = Path(d) / 'here'
        (here / 'sub').mkdir(parents=True)
        _anchor(here, 'run.md', 'armed here')
        cwd = Path(str(here / 'sub') + '/..')
        proc = _run([], _session_start(cwd, 'resume', cwd))
        assert proc.returncode == 0, proc
        context = json.loads(proc.stdout)['hookSpecificOutput']['additionalContext']
        assert 'armed here' in context, context
        assert 'This session started in' not in context, context
        assert 'also in the current directory' not in context, context


def test_an_absolute_start_folder_elsewhere_still_reports_the_move():
    import anchor_inject as ai

    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        cwd, start = base / 'here', base / 'start'
        cwd.mkdir()
        _anchor(start, 'run.md', 'armed where the session started')
        raw = str(base / 'here') + '/../start'
        here_dir, opened, moved = ai.resolve_anchors(cwd, 'resume', None, '', start_folder=raw)
        assert moved is not None and moved.start == start, moved
        assert here_dir == start / '.claude' / 'anchors' and [a.name for a in opened] == ['run.md']


if __name__ == '__main__':
    test_a_profile_write_to_a_large_open_anchor_warns_and_records_its_owner()
    test_a_profile_edit_to_a_small_open_anchor_records_its_owner_silently()
    test_a_windows_path_in_a_profile_is_read_as_an_anchor_path()
    test_a_patch_move_records_the_destination_and_not_the_source()
    test_a_patch_over_two_large_anchors_records_both_and_prints_one_json_object()
    test_a_deleted_anchor_and_a_file_outside_the_anchors_are_no_anchor_write()
    test_a_closed_anchor_written_through_a_profile_is_ignored()
    test_claude_code_names_keep_reading_tool_input_file_path()
    test_a_dotdot_path_through_an_anchors_folder_is_no_anchor_write()
    test_a_dotdot_file_path_is_no_anchor_write_for_claude_code_either()
    test_a_deleted_anchor_leaves_no_anchor_write_record()
    test_a_moves_source_leaves_no_anchor_write_record()
    test_a_profile_is_read_whole_even_when_file_path_names_an_anchor()
    test_a_deleted_anchor_named_by_file_path_beside_a_profile_is_no_write()
    test_another_name_without_a_profile_still_reads_file_path()
    test_a_file_in_a_subfolder_of_the_anchors_is_no_anchor_write()
    test_a_dotdot_that_lands_in_an_anchors_folder_is_an_anchor_write()
    test_the_start_folder_finds_the_anchor_after_the_folder_moved()
    test_without_the_start_folder_the_moved_session_finds_nothing()
    test_a_transcript_path_wins_over_the_start_folder()
    test_an_odd_start_folder_value_is_ignored()
    test_a_relative_or_dotdot_start_folder_reports_no_move()
    test_a_dotdot_cwd_equal_to_the_start_folder_reports_no_move()
    test_a_dotdot_cwd_with_an_anchor_injects_no_move_line()
    test_an_absolute_start_folder_elsewhere_still_reports_the_move()
    print('ok: anchor_inject reads file profiles and the start folder of another harness')
