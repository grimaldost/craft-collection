#!/usr/bin/env python3
"""Checks for the formats of emit_lineup.py that read a response (no pytest required).

The fixture is a `model-routes.response/1` object: four candidates, the first on Claude Code.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import tomllib

sys.path.insert(0, str(Path(__file__).resolve().parent))

import emit_lineup as el

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / 'fixtures' / 'emit-response.json'
NEW_FORMATS = ('governance', 'task')

# What convoy accepts, read from src/convoy/core/spec.py at convoy commit
# 93aa9df19ef9df5281e3d1a2ab67f736de4da976. convoy refuses a [governance] table with a key
# outside the first set (`_KNOWN_GOVERNANCE_KEYS`, enforced by `_parse_governance`). The second
# set is every key `_parse_pr` reads from a [[prs]] table.
CONVOY_GOVERNANCE_KEYS = frozenset(
    {
        'effort',
        'permission_mode',
        'timeout_seconds',
        'budgets',
        'tools',
        'model',
        'tier',
        'tier_models',
    }
)
CONVOY_TASK_KEYS = frozenset(
    {'id', 'branch', 'prompt', 'phase', 'depends_on', 'model', 'tier', 'effort'}
)


def _response() -> dict:
    return json.loads(FIXTURE.read_text(encoding='utf-8'))


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = el.main(argv)
        except SystemExit as exc:
            rc = int(exc.code or 0)
    return rc, out.getvalue(), err.getvalue()


def _emit(fmt: str, text: str) -> tuple[int, str, str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'response.json'
        path.write_text(text, encoding='utf-8', newline='\n')
        return _run(['--format', fmt, '--response', str(path)])


def _assert_refused(text: str, *needles: str) -> None:
    """Both formats exit 1, say why in ASCII on stderr and leave stdout empty."""
    for fmt in NEW_FORMATS:
        rc, out, err = _emit(fmt, text)
        assert rc == 1, f'{fmt}: exit {rc}, out {out!r}, err {err!r}'
        assert out == '', f'{fmt}: a refusal printed {out!r}'
        err.encode('ascii')
        for needle in needles:
            assert needle in err, f'{fmt}: {needle!r} missing from {err!r}'


def test_governance_block_parses_and_holds_only_keys_convoy_accepts():
    rc, out, err = _run(['--format', 'governance', '--response', str(FIXTURE)])
    assert rc == 0, err
    parsed = tomllib.loads(out)
    assert set(parsed) == {'governance'}, out
    assert set(parsed['governance']) <= CONVOY_GOVERNANCE_KEYS, out
    assert parsed['governance'] == {'model': 'claude-sonnet-5-6', 'effort': 'high'}, out


def test_task_keys_parse_inside_a_task_table():
    rc, out, err = _run(['--format', 'task', '--response', str(FIXTURE)])
    assert rc == 0, err
    parsed = tomllib.loads('[[prs]]\nid = "PR01"\n' + out + '\n[[prs]]\nid = "PR02"\n')
    first, second = parsed['prs']
    assert set(first) <= CONVOY_TASK_KEYS, out
    assert first == {'id': 'PR01', 'model': 'claude-sonnet-5-6', 'effort': 'high'}, out
    assert second == {'id': 'PR02'}, out


def test_the_first_candidate_is_the_one_emitted():
    """Not a literal of the emitter: moving Opus to the head moves the answer."""
    data = _response()
    data['candidates'].insert(0, data['candidates'].pop(1))
    data['candidates'][0]['effort'] = 'xhigh'
    for fmt in NEW_FORMATS:
        rc, out, err = _emit(fmt, json.dumps(data))
        assert rc == 0, err
        assert out.splitlines()[-2:] == ['model = "claude-opus-5-6"', 'effort = "xhigh"'], out


def test_one_comment_line_carries_the_id_the_task_and_the_time():
    data = _response()
    data['request']['context']['task_ref'] = 'series-x/PR03'
    for fmt, length in (('governance', 4), ('task', 3)):
        rc, out, err = _emit(fmt, json.dumps(data))
        assert rc == 0, err
        lines = out.splitlines()
        assert len(lines) == length, out
        assert [line for line in lines if line.startswith('#')] == lines[:1], out
        for part in ('p-3f9c2a71d04e', 'series-x/PR03', '2027-01-12T14:03:00Z'):
            assert part in lines[0], f'{fmt}: {part} missing: {lines[0]}'


def test_without_a_task_reference_the_comment_names_none():
    rc, out, err = _run(['--format', 'task', '--response', str(FIXTURE)])
    assert rc == 0, err
    head = out.splitlines()[0]
    assert 'p-3f9c2a71d04e' in head and '2027-01-12T14:03:00Z' in head, head
    assert 'task' not in head and 'None' not in head, head


def test_stdin_gives_the_same_bytes_as_a_path_with_lf_ends():
    for fmt in NEW_FORMATS:
        base = [sys.executable, str(HERE / 'emit_lineup.py'), '--format', fmt, '--response']
        by_path = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [*base, str(FIXTURE)], capture_output=True, check=True
        )
        by_stdin = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [*base, '-'], input=FIXTURE.read_bytes(), capture_output=True, check=True
        )
        assert by_path.stdout == by_stdin.stdout, (by_path.stdout, by_stdin.stdout)
        by_path.stdout.decode('ascii')
        assert b'\r' not in by_path.stdout, by_path.stdout
        assert by_path.stdout.endswith(b'"\n'), by_path.stdout


def test_an_empty_list_is_refused_with_its_reason():
    data = _response()
    data['candidates'] = []
    data['empty_reason'] = 'above_ceiling'
    _assert_refused(json.dumps(data), 'above_ceiling')


def test_a_second_reader_first_candidate_is_refused():
    data = _response()
    data['candidates'][0]['second_reader'] = True
    _assert_refused(json.dumps(data), 'second_reader', data['candidates'][0]['route'])


def test_a_first_attempt_only_first_candidate_is_refused():
    """The runner uses one model for every role of a task, and a repair is one of them."""
    data = _response()
    data['candidates'].insert(0, data['candidates'].pop(2))
    assert data['candidates'][0]['first_attempt_only'] is True
    assert 'second_reader' not in data['candidates'][0]
    _assert_refused(json.dumps(data), 'first_attempt_only', data['candidates'][0]['route'])


def test_a_first_candidate_on_another_harness_is_refused():
    """The next candidate is on Claude Code; it is not used in place of the first."""
    data = _response()
    data['candidates'].insert(0, data['candidates'].pop())
    _assert_refused(json.dumps(data), 'opencode', data['candidates'][0]['route'])


def test_an_input_that_is_not_a_response_is_refused():
    data = _response()
    other_version = dict(data, schema='model-routes.response/2')
    no_model = copy.deepcopy(data)
    del no_model['candidates'][0]['model']
    for text in ('{"schema": ', '[]', '{}', json.dumps(other_version), json.dumps(no_model)):
        _assert_refused(text)
    _assert_refused(json.dumps(other_version), 'model-routes.response/2')


def test_a_value_that_would_break_out_of_its_line_is_refused():
    """A quote or a line break in a value would write other keys into the series file."""
    cases = (
        (('candidates', 0, 'model'), 'm"\npermission_mode = "bypassPermissions'),
        (('candidates', 0, 'effort'), 'high\\'),
        (('candidates', 0, 'model'), 'mod\u00e9lo'),
        (('prediction_id',), 'p-000000\ntier = "x"'),
        (('resolved_at',), '2027-01-12\rx'),
        (('request', 'context', 'task_ref'), 'a\nb'),
    )
    for keys, value in cases:
        data = _response()
        node = data
        for key in keys[:-1]:
            node = node[key]
        node[keys[-1]] = value
        _assert_refused(json.dumps(data), str(keys[-1]))


def test_a_missing_file_and_a_missing_flag_are_refused():
    for fmt in NEW_FORMATS:
        for extra in ([], ['--response', str(HERE / 'fixtures' / 'no-such-file.json')]):
            rc, out, err = _run(['--format', fmt, *extra])
            assert (rc, out) == (1, ''), (fmt, extra, rc, out)
            assert '--response' in err or 'no-such-file' in err, err


def test_a_response_with_a_tier_format_is_refused_not_ignored():
    rc, out, err = _run(['--format', 'model', '--tier', 'weak', '--response', str(FIXTURE)])
    assert (rc, out) == (1, ''), (rc, out)
    assert '--response' in err, err


def main() -> int:
    test_governance_block_parses_and_holds_only_keys_convoy_accepts()
    test_task_keys_parse_inside_a_task_table()
    test_the_first_candidate_is_the_one_emitted()
    test_one_comment_line_carries_the_id_the_task_and_the_time()
    test_without_a_task_reference_the_comment_names_none()
    test_stdin_gives_the_same_bytes_as_a_path_with_lf_ends()
    test_an_empty_list_is_refused_with_its_reason()
    test_a_second_reader_first_candidate_is_refused()
    test_a_first_attempt_only_first_candidate_is_refused()
    test_a_first_candidate_on_another_harness_is_refused()
    test_an_input_that_is_not_a_response_is_refused()
    test_a_value_that_would_break_out_of_its_line_is_refused()
    test_a_missing_file_and_a_missing_flag_are_refused()
    test_a_response_with_a_tier_format_is_refused_not_ignored()
    print('ok: emit_response')
    return 0


if __name__ == '__main__':
    sys.exit(main())
