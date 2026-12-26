#!/usr/bin/env python3
"""Checks for the formats of emit_lineup.py that read a response (no pytest required).

The fixture is a `model-routes.response/1` object: four candidates, the first on Claude Code.
It is checked against the contract where `jsonschema` is installed; elsewhere that check
prints `skip:`, or fails when MODEL_ROUTES_REQUIRE_JSONSCHEMA=1.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import tomllib

try:
    from jsonschema import Draft202012Validator
except ModuleNotFoundError as exc:
    if exc.name != 'jsonschema':  # present but broken is a failure, never a skip
        raise
    Draft202012Validator = None

sys.path.insert(0, str(Path(__file__).resolve().parent))

import emit_lineup as el

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / 'fixtures' / 'emit-response.json'
CONTRACTS = HERE.parent / 'contracts' / 'model-routes.schemas.json'
REQUIRE = 'MODEL_ROUTES_REQUIRE_JSONSCHEMA'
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


def _run_script(
    fmt: str, source: str, data: bytes | None = None
) -> subprocess.CompletedProcess[bytes]:
    """The script in its own process, on a console whose encoding is not UTF-8."""
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(HERE / 'emit_lineup.py'), '--format', fmt, '--response', source],
        input=data,
        capture_output=True,
        check=False,
        env={**os.environ, 'PYTHONIOENCODING': 'cp1252'},
    )


def test_the_fixture_is_a_valid_response():
    if Draft202012Validator is None:
        assert os.environ.get(REQUIRE) != '1', f'{REQUIRE}=1 and jsonschema is not installed'
        print('skip: the fixture against the contract (jsonschema is not installed)')
        return
    schemas = json.loads(CONTRACTS.read_text(encoding='utf-8'))['schemas']
    (schema,) = [item for item in schemas if item['$id'] == el.RESPONSE_SCHEMA]
    errors = [error.message for error in Draft202012Validator(schema).iter_errors(_response())]
    assert errors == [], errors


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


def test_the_comment_shows_the_role_and_the_attempt_of_the_request():
    """A review's answer is not refused; its comment line says what it answered."""
    data = _response()
    data['request']['measure'].update(role='review', attempt='repair')
    for fmt in NEW_FORMATS:
        rc, out, err = _emit(fmt, json.dumps(data))
        assert rc == 0, err
        head = out.splitlines()[0]
        assert 'role review' in head and 'attempt repair' in head, head


def test_without_a_task_reference_the_comment_names_none():
    rc, out, err = _run(['--format', 'task', '--response', str(FIXTURE)])
    assert rc == 0, err
    head = out.splitlines()[0]
    assert 'p-3f9c2a71d04e' in head and '2027-01-12T14:03:00Z' in head, head
    assert 'task' not in head and 'None' not in head, head


def test_stdin_gives_the_same_bytes_as_a_path_with_lf_ends():
    """The input holds a letter whose UTF-8 bytes cp1252 cannot decode."""
    response = _response()
    response['candidates'][0]['reason'] = '\u00c1'
    data = json.dumps(response, ensure_ascii=False).encode('utf-8')
    assert b'\xc3\x81' in data
    for fmt in NEW_FORMATS:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'response.json'
            path.write_bytes(data)
            by_path = _run_script(fmt, str(path))
        by_stdin = _run_script(fmt, '-', data)
        assert by_path.returncode == by_stdin.returncode == 0, (by_path.stderr, by_stdin.stderr)
        assert by_path.stdout == by_stdin.stdout, (by_path.stdout, by_stdin.stdout)
        by_path.stdout.decode('ascii')
        assert b'\r' not in by_path.stdout, by_path.stdout
        assert by_path.stdout.endswith(b'"\n'), by_path.stdout


def test_invalid_utf8_is_refused_from_a_path_and_from_stdin():
    """The bad byte sits in a field that is not printed; read as cp1252 it would pass."""
    data = FIXTURE.read_bytes().replace(b'operating default at', b'operating default \xff', 1)
    assert b'\xff' in data
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'response.json'
        path.write_bytes(data)
        for fmt in NEW_FORMATS:
            for done in (_run_script(fmt, str(path)), _run_script(fmt, '-', data)):
                assert (done.returncode, done.stdout) == (1, b''), (fmt, done)
                assert 'utf-8' in done.stderr.decode('ascii'), (fmt, done)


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


def test_the_two_marks_are_refused_unless_they_say_false():
    """A missing or odd `first_attempt_only` must not let a candidate into a repair."""
    cases = (
        ('first_attempt_only', None),
        ('first_attempt_only', 0),
        ('first_attempt_only', 'false'),
        ('second_reader', None),
        ('second_reader', 0),
    )
    for key, value in cases:
        data = _response()
        data['candidates'][0][key] = value
        _assert_refused(json.dumps(data), key)
    data = _response()
    del data['candidates'][0]['first_attempt_only']
    _assert_refused(json.dumps(data), 'first_attempt_only')


def test_a_second_reader_that_is_false_is_not_a_mark():
    data = _response()
    data['candidates'][0]['second_reader'] = False
    for fmt in NEW_FORMATS:
        rc, _, err = _emit(fmt, json.dumps(data))
        assert rc == 0, err


def test_a_request_that_is_not_an_object_is_refused():
    missing = _response()
    del missing['request']
    for data in (missing, dict(_response(), request=None), dict(_response(), request=[])):
        _assert_refused(json.dumps(data), 'request')


def test_a_prediction_id_outside_the_contract_is_refused():
    for value in ('x', 'p-12345', 'p-3F9C2A71', 'p-' + 'a' * 41, 'p-3f9c2a71d04e\n', None):
        data = dict(_response(), prediction_id=value)
        _assert_refused(json.dumps(data), 'prediction_id')


def test_a_key_given_twice_is_refused():
    """`json` keeps the last value, so the first would vanish without a word."""
    text = json.dumps(_response())
    once = '"first_attempt_only": false'
    twice = text.replace(once, f'"first_attempt_only": true, {once}', 1)
    assert json.loads(twice) == _response()
    _assert_refused(twice, 'first_attempt_only', 'twice')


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


def test_a_tier_flag_with_a_response_format_is_refused_by_name():
    flags = (('--tier', 'strong'), ('--models-toml', 'm.toml'), ('--resolved-on', '2026-01-01'))
    for fmt in NEW_FORMATS:
        for flag, value in flags:
            rc, out, err = _run(['--format', fmt, '--response', str(FIXTURE), flag, value])
            assert (rc, out) == (1, ''), (fmt, flag, rc, out)
            named = [name for name, _ in flags if name in err]
            assert named == [flag], (fmt, flag, err)


def main() -> int:
    test_the_fixture_is_a_valid_response()
    test_governance_block_parses_and_holds_only_keys_convoy_accepts()
    test_task_keys_parse_inside_a_task_table()
    test_the_first_candidate_is_the_one_emitted()
    test_one_comment_line_carries_the_id_the_task_and_the_time()
    test_the_comment_shows_the_role_and_the_attempt_of_the_request()
    test_without_a_task_reference_the_comment_names_none()
    test_stdin_gives_the_same_bytes_as_a_path_with_lf_ends()
    test_invalid_utf8_is_refused_from_a_path_and_from_stdin()
    test_an_empty_list_is_refused_with_its_reason()
    test_a_second_reader_first_candidate_is_refused()
    test_a_first_attempt_only_first_candidate_is_refused()
    test_the_two_marks_are_refused_unless_they_say_false()
    test_a_second_reader_that_is_false_is_not_a_mark()
    test_a_request_that_is_not_an_object_is_refused()
    test_a_prediction_id_outside_the_contract_is_refused()
    test_a_key_given_twice_is_refused()
    test_a_first_candidate_on_another_harness_is_refused()
    test_an_input_that_is_not_a_response_is_refused()
    test_a_value_that_would_break_out_of_its_line_is_refused()
    test_a_missing_file_and_a_missing_flag_are_refused()
    test_a_response_with_a_tier_format_is_refused_not_ignored()
    test_a_tier_flag_with_a_response_format_is_refused_by_name()
    print('ok: emit_response')
    return 0


if __name__ == '__main__':
    sys.exit(main())
