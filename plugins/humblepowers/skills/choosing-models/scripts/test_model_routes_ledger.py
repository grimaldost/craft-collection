#!/usr/bin/env python3
"""The ledger of `model_routes.py`: what `resolve` and `record` append, what `spend` and
`verify` read back (no pytest required).

Every state folder here is a temporary one. The validation of outcome lines and owner-wait
records is held to the JSON Schemas by the corpus of `test_model_routes_resolve.py`: with
`jsonschema` installed the two must agree on every instance.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import model_routes as mr  # noqa: E402 - sys.path set up first
import test_model_routes_resolve as base  # noqa: E402 - its builders and its two runners

SCHEMAS = {
    schema['$id']: schema
    for schema in json.loads(base.SCHEMAS.read_text(encoding='utf-8'))['schemas']
}
NOW = base.NOW_TEXT
MONTH = '2027-01.jsonl'


def valid(schema_id: str, value) -> bool:
    """The schema's verdict, or the command's own where jsonschema is absent."""
    if base.jsonschema is None:
        own = {'model-routes.outcome/1': mr.outcome_problems}
        return not own.get(schema_id, mr.owner_wait_problems)(value)
    return base.DRAFT(SCHEMAS[schema_id]).is_valid(value)


class House:
    """A temporary machine: its routes file, its policy file and its state folder."""

    def __init__(self, folder: Path, *routes: dict):
        self.folder = folder
        self.state = folder / 'state of tasks'
        self.env = {
            'MODEL_ROUTES_FILE': str(folder / 'routes.json'),
            'MODEL_ROUTES_POLICY': str(folder / 'policy.toml'),
            'MODEL_ROUTES_STATE': str(self.state),
        }
        self.routes(*(routes or [base.route('a')]))
        self.policy('')

    def routes(self, *routes: dict, **over) -> None:
        base.write_json(self.folder / 'routes.json', base.table(*routes, **over))

    def policy(self, text: str) -> None:
        (self.folder / 'policy.toml').write_text(text, encoding='utf-8')

    def __call__(self, *args: str, given=None, now: str | None = NOW, **env):
        stdin = given if isinstance(given, bytes) else json.dumps(given).encode('utf-8')
        clock = ['--now', now] if now else []
        return base.inside(*args, *clock, stdin=stdin, env={**self.env, **env})

    def ledger(self, month: str = MONTH) -> list[dict]:
        path = self.state / 'outcomes' / month
        return lines(path) if path.exists() else []

    def written(self, response) -> str:
        """A recorded response, as a file."""
        return str(base.write_json(self.folder / 'recorded.json', response))


@contextmanager
def house(*routes: dict):
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        yield House(Path(tmp), *routes)


def lines(path: Path) -> list[dict]:
    """The objects of a ledger file, which must be compact, sorted, LF-ended lines."""
    data = path.read_bytes()
    assert data.endswith(b'\n') and b'\r' not in data, data[-80:]
    found = []
    for raw in data.split(b'\n')[:-1]:
        value = json.loads(raw)
        compact = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        assert raw == compact.encode('utf-8'), raw
        found.append(value)
    return found


def outcome(**over) -> dict:
    """What a caller hands to `record`."""
    given = {
        'prediction_id': 'p-3f9c2a71d04e',
        'environment': 'personal',
        'task_ref': 'series/PR-01',
        'route_run': 'claude-code/acme/a@high',
        'attempt': 'first',
        'gate': {'verdict': 'pass', 'failure_class': None},
    }
    return {key: value for key, value in {**given, **over}.items() if value is not base.DROP}


def full_resolution() -> dict:
    """A resolution line, with every optional field that a line may carry."""
    return {
        'schema': 'model-routes.outcome/1',
        'kind': 'resolution',
        'prediction_id': 'p-3f9c2a71d04e',
        'recorded_at': NOW,
        'environment': 'personal',
        'task_ref': 'series/PR-01',
        'request': {'measure': 1},
        'role_group': 'code_change',
        'effective_class': 'bounded',
        'class_basis': 'measure',
        'candidates': [
            {
                'route': 'r',
                'class': 'bounded',
                'basis': 'operating_default',
                'first_attempt_only': False,
            }
        ],
        'empty_reason': None,
    }


def full_outcome() -> dict:
    return {
        **outcome(gate={'verdict': 'fail', 'failure_class': 'content'}),
        'schema': 'model-routes.outcome/1',
        'kind': 'outcome',
        'recorded_at': NOW,
        'model_served': 'a',
        'effort_served': 'high',
        'repair_rounds': 1,
        'cost_usd': 0.5,
        'tokens': {'input': 10},
        'duration_s': 2.5,
        'caller': {'tool': 'runner', 'version': '1'},
    }


def full_owner_wait() -> dict:
    return {
        'schema': 'model-routes.owner-wait/1',
        'id': 'w-0123456789ab',
        'kind': 'defaults_review',
        'raised_at': NOW,
        'subject': 'the operating defaults',
        'detail': 'due',
        'status': 'answered',
        'answered_at': NOW,
        'answer': 'kept',
    }


DROP = base.DROP
# (the instance, path, substitute or DROP, valid)
VERDICTS = [
    (full_resolution, ('empty_reason',), DROP, False),
    (full_resolution, ('request',), DROP, False),
    (full_resolution, ('role_group',), None, True),
    (full_resolution, ('role_group',), 'implement', False),
    (full_resolution, ('candidates', 0, 'basis'), None, False),
    (full_resolution, ('route_run',), 'r', True),
    (full_resolution, ('kind',), 'outcome', False),
    (full_outcome, ('route_run',), DROP, False),
    (full_outcome, ('attempt',), DROP, False),
    (full_outcome, ('gate',), DROP, False),
    (full_outcome, ('gate', 'verdict'), 'maybe', False),
    (full_outcome, ('gate', 'failure_class'), DROP, False),
    (full_outcome, ('recorded_at',), '2027-01-12T14:03:00', False),
    (full_outcome, ('recorded_at',), '2027-02-30T14:03:00Z', True),
    (full_outcome, ('repair_rounds',), 1.5, False),
    (full_outcome, ('repair_rounds',), -1, False),
    (full_outcome, ('repair_rounds',), 0, True),
    (full_outcome, ('cost_usd',), -0.01, False),
    (full_outcome, ('duration_s',), -1, False),
    (full_outcome, ('cost_usd',), None, True),
    (full_outcome, ('cost_usd',), '1', False),
    (full_outcome, ('tokens',), [], False),
    (full_outcome, ('caller', 'version'), DROP, True),
    (full_outcome, ('prompt',), 'text', False),
    (full_owner_wait, ('subject',), DROP, False),
    (full_owner_wait, ('kind',), 'other', False),
    (full_owner_wait, ('status',), 'closed', False),
    (full_owner_wait, ('raised_at',), '2027-01-12', False),
    (full_owner_wait, ('answered_at',), 'yesterday', False),
    (full_owner_wait, ('answered_at',), None, True),
    (full_owner_wait, ('answer',), None, True),
]


def test_lines_are_validated_as_the_schemas_say():
    own = {
        full_resolution: mr.outcome_problems,
        full_outcome: mr.outcome_problems,
        full_owner_wait: mr.owner_wait_problems,
    }
    for build, path, new, expected in VERDICTS:
        value = base.without(build(), path) if new is DROP else base.replaced(build(), path, new)
        problems = own[build](value)
        assert (not problems) == expected, f'{build.__name__} {path} = {new}: {problems}'
    if base.jsonschema is None:
        return
    for build, problems in own.items():
        schema_id = build()['schema']
        for name, value in base.variants(build()):
            got, want = not problems(value), valid(schema_id, value)
            assert got == want, f'{build.__name__} {name}: command {got}, schema {want}'


def test_an_instant_on_no_day_of_the_calendar_is_unusable():
    """The schemas give an instant its form alone, so this check stays outside the corpus."""
    for build, problems, key in (
        (full_outcome, mr.outcome_problems, 'recorded_at'),
        (full_owner_wait, mr.owner_wait_problems, 'raised_at'),
        (full_owner_wait, mr.owner_wait_problems, 'answered_at'),
    ):
        line = {**build(), key: '2027-02-30T00:00:00Z'}
        assert problems(line) == [] and valid(line['schema'], line), f'{key}: a matter of form'
        assert mr.unusable_instants(build()) == [], key
        found = mr.unusable_instants(line)
        assert len(found) == 1 and found[0].startswith(key), f'{key}: {found}'


# --- What `resolve` appends. ---


def test_resolve_appends_one_resolution_line():
    with house(base.route('a'), base.route('b', base.grant('enumerated'))) as at:
        asked = base.request({'judge': 'independent_gate'}, task_ref='series/PR-01')
        code, out, err = at('resolve', given=asked)
        response = json.loads(out)
        assert (code, err) == (0, b''), err
        (line,) = at.ledger()
        assert valid('model-routes.outcome/1', line), line
        assert line == {
            'schema': 'model-routes.outcome/1',
            'kind': 'resolution',
            'prediction_id': response['prediction_id'],
            'recorded_at': response['resolved_at'],
            'environment': 'personal',
            'task_ref': 'series/PR-01',
            'request': response['request'],
            'role_group': 'code_change',
            'effective_class': 'bounded',
            'class_basis': 'measure',
            'candidates': [
                {
                    'route': f'claude-code/acme/{model}@high',
                    'class': cls,
                    'basis': 'operating_default',
                    'first_attempt_only': only,
                }
                for model, cls, only in (('a', 'bounded', False), ('b', 'enumerated', True))
            ],
            'empty_reason': None,
        }


def test_the_ledger_is_append_only_and_split_by_month():
    with house() as at:
        path = at.state / 'outcomes' / MONTH
        at('resolve', given=base.request())
        first = path.read_bytes()
        at('resolve', given=base.request(environment='another'))
        both = path.read_bytes()
        assert both.startswith(first) and len(both) > len(first), 'the first line changed'
        at('record', given=outcome())
        assert path.read_bytes().startswith(both)
        one, two, three = at.ledger()
        assert one['task_ref'] is None and one['empty_reason'] is None
        assert two['candidates'] == [] and two['empty_reason'] == 'no_route_in_reach'
        assert three['kind'] == 'outcome'
        at('resolve', given=base.request(), now='2027-02-01T00:00:00Z')
        assert len(at.ledger()) == 3 and len(at.ledger('2027-02.jsonl')) == 1


def test_a_line_never_joins_one_that_was_cut_short():
    with house() as at:
        path = at.state / 'outcomes' / MONTH
        path.parent.mkdir(parents=True)
        path.write_bytes(b'{"kind":"outc')
        at('record', given=outcome())
        cut, whole, end = path.read_bytes().split(b'\n')
        assert (cut, end) == (b'{"kind":"outc', b'') and json.loads(whole)['kind'] == 'outcome'


def test_the_line_of_a_request_refused_at_step_0():
    asked = base.request(task_ref='series/PR-01')
    no_role = base.without(asked, ('measure', 'role'))
    for name, given, group, environment, task_ref in (
        ('no role', no_role, None, 'personal', 'series/PR-01'),
        ('nothing', {}, None, '', None),
        ('a role not in the list', base.replaced(asked, ('measure', 'role'), 'x'), None, 0, 0),
        ('a role that is a list', base.replaced(asked, ('measure', 'role'), []), None, 0, 0),
        ('a class not in the list', base.replaced(asked, ('measure', 'class'), 'x'), 1, 0, 0),
        ('no measure', {**asked, 'measure': 'none'}, None, 0, 0),
        ('no context', {**asked, 'context': [1]}, 1, '', None),
        ('odd context', {**asked, 'context': {'environment': 5, 'task_ref': 5}}, 1, '', None),
        ('a bad reference', base.replaced(asked, ('context', 'task_ref'), 'a b'), 1, 0, 'a b'),
    ):
        with house() as at:
            code, out, _ = at('resolve', given=given)
            response = json.loads(out)
            assert code == 0 and response['empty_reason'] == 'incomplete_measure', name
            (line,) = at.ledger()
            assert valid('model-routes.outcome/1', line), f'{name}: {line}'
            assert line['request'] == given and line['candidates'] == [], name
            assert line['effective_class'] is line['class_basis'] is None, name
            assert line['empty_reason'] == 'incomplete_measure', name
            assert line['prediction_id'] == response['prediction_id'], name
            assert line['role_group'] == ('code_change' if group else None), name
            assert line['environment'] == ('personal' if environment == 0 else environment), name
            assert line['task_ref'] == ('series/PR-01' if task_ref == 0 else task_ref), name
    with house() as at:
        at.policy('[')
        at('resolve', given=asked)
        (line,) = at.ledger()
        assert (line['role_group'], line['empty_reason']) == ('code_change', 'invalid_file')


def test_what_leaves_no_line():
    with house() as at:
        assert at('resolve', '--no-record', given=base.request())[0] == 0
        assert at('resolve', given=b'[]')[0] == 2
        at('spend')
        assert not at.state.exists(), 'something was written'


def test_two_tasks_with_one_measure_are_told_apart_and_joined_by_reference():
    with house() as at:
        ids = {}
        for ref in ('series/PR-01', 'series/PR-02'):
            ids[ref] = json.loads(at('resolve', given=base.request(task_ref=ref))[1])[
                'prediction_id'
            ]
        assert len(set(ids.values())) == 2, ids
        again = json.loads(at('resolve', given=base.request(task_ref='series/PR-01'))[1])
        assert again['prediction_id'] == ids['series/PR-01']
        failed = {'verdict': 'fail', 'failure_class': 'content'}
        for ref, attempt, gate in (
            ('series/PR-01', 'first', failed),
            ('series/PR-02', 'first', failed),
            ('series/PR-01', 'escalation', {'verdict': 'pass', 'failure_class': None}),
        ):
            given = outcome(task_ref=ref, prediction_id=ids[ref], attempt=attempt, gate=gate)
            assert at('record', given=given)[0] == 0
        task = [entry for entry in at.ledger() if entry['task_ref'] == 'series/PR-01']
        attempts = [entry['attempt'] for entry in task if entry['kind'] == 'outcome']
        assert attempts == ['first', 'escalation'], attempts
        assert {entry['prediction_id'] for entry in task} == {ids['series/PR-01']}


# --- A state folder that cannot be written, and the lock. ---


def test_a_failed_write_leaves_the_answer_unchanged():
    with house() as at:
        asked = base.request()
        code, want, _ = at('resolve', '--no-record', given=asked)
        assert code == 0
        in_the_way = at.folder / 'a file'
        in_the_way.write_bytes(b'')
        state = str(in_the_way / 'state')
        code, out, err = at('resolve', given=asked, MODEL_ROUTES_STATE=state)
        assert (code, out) == (0, want), f'{code} {out}'
        assert b'ledger' in err and err.isascii(), err
        for args, given in ((['record'], outcome()), (['record', '--owner-wait'], wait())):
            code, out, err = at(*args, given=given, MODEL_ROUTES_STATE=state)
            assert (code, out) == (1, b'') and b'ledger' in err, f'{args}: {code} {out} {err}'
        with mock.patch.object(Path, 'home', side_effect=RuntimeError('no home')):
            code, out, err = at('resolve', given=asked, MODEL_ROUTES_STATE='')
        assert (code, out) == (0, want) and b'no home' in err, f'{code} {err}'
        if os.name == 'posix' and os.geteuid() != 0:
            at.state.mkdir()
            at.state.chmod(0o500)
            code, out, err = at('resolve', given=asked)
            at.state.chmod(0o700)
            assert (code, out) == (0, want) and b'ledger' in err, f'{code} {err}'


def test_a_lock_not_obtained_is_a_ledger_that_cannot_be_written():
    with house() as at, mock.patch.object(mr, 'LOCK_WAIT_SECONDS', 0.2):
        want = at('resolve', '--no-record', given=base.request())[1]
        path = at.state / 'outcomes' / MONTH
        path.parent.mkdir(parents=True)
        with mr.locked(path):
            before = time.monotonic()
            code, out, err = at('resolve', given=base.request())
            took = time.monotonic() - before
            assert (code, out) == (0, want) and b'ledger' in err, f'{code} {err}'
            assert 0.2 <= took < 5, took
            assert at('record', given=outcome())[0] == 1
        assert path.read_bytes() == b'', 'a line was written without the lock'
        assert at('record', given=outcome())[0] == 0 and len(at.ledger()) == 1


APPENDER = """
import sys
sys.path.insert(0, sys.argv[1])
import model_routes as mr
from pathlib import Path
for n in range(100):
    mr.append_line(Path(sys.argv[2]), {'writer': int(sys.argv[3]), 'n': n, 'pad': 'x' * 400})
"""


def test_eight_processes_append_and_every_line_is_whole():
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        path = Path(tmp) / 'outcomes' / MONTH
        writers = [
            subprocess.Popen(  # noqa: S603 - fixed argv, no shell
                [sys.executable, '-c', APPENDER, str(SCRIPTS), str(path), str(writer)]
            )
            for writer in range(8)
        ]
        codes = [writer.wait(timeout=100) for writer in writers]
        assert codes == [0] * 8, f'{codes}: a writer waited out the lock'
        got = [(line['writer'], line['n']) for line in lines(path)]
        assert len(got) == 800, f'{len(got)} of 800 lines'
        for writer in range(8):
            assert [n for w, n in got if w == writer] == list(range(100)), writer


def test_where_the_state_folder_is():
    home, given, xdg = Path('home dir'), Path('given'), Path('xdg')
    in_home = home / '.local' / 'state' / 'model-routes'
    config = {'XDG_CONFIG_HOME': 'elsewhere'}
    for env, expected in (
        ({}, in_home),
        (config, in_home),
        ({'MODEL_ROUTES_STATE': '', 'XDG_STATE_HOME': ''}, in_home),
        ({'XDG_STATE_HOME': str(xdg), **config}, xdg / 'model-routes'),
        ({'MODEL_ROUTES_STATE': str(given), 'XDG_STATE_HOME': str(xdg)}, given),
    ):
        assert mr.locate('state', env, lambda: home) == expected, env


# --- record. ---


def wait(**over) -> dict:
    """What a caller hands to `record --owner-wait`."""
    given = {'kind': 'defaults_review', 'subject': 'the operating defaults'}
    return {key: value for key, value in {**given, **over}.items() if value is not DROP}


def test_record_fills_the_line_and_prints_it():
    with house() as at:
        given = outcome(cost_usd=0.5, tokens={'input': 3}, model_served='mod\u00e8le')
        code, out, err = at('record', given=given)
        assert (code, err) == (0, b''), err
        (line,) = at.ledger()
        filled = {'schema': 'model-routes.outcome/1', 'kind': 'outcome', 'recorded_at': NOW}
        assert line == {**given, **filled} and valid('model-routes.outcome/1', line), line
        assert out == (at.state / 'outcomes' / MONTH).read_bytes(), 'not the line written'
        path = base.write_json(at.folder / 'given.json', given)
        assert at('record', '--input', str(path), now=None)[0] == 0


def twice(value: dict) -> bytes:
    """The object as JSON with its first key given a second time."""
    key = next(iter(value))
    text = json.dumps(value)
    return f'{text[:-1]}, {json.dumps(key)}: {json.dumps(value[key])}}}'.encode()


def test_record_refuses_what_makes_no_line():
    with house() as at:
        for name, args, given in (
            ('no JSON', [], b'{'),
            ('a list', [], []),
            ('nothing', [], {}),
            ('a repeated key', [], twice(outcome())),
            ('a repeated key of a wait', ['--owner-wait'], twice(wait())),
            ('no gate', [], outcome(gate=DROP)),
            ('a verdict not in the list', [], outcome(gate={'verdict': 'ok'})),
            ('an unknown key', [], outcome(prompt='text')),
            ('a kind of its own', [], outcome(kind='resolution')),
            ('a time of its own', [], outcome(recorded_at=NOW)),
            ('no subject', ['--owner-wait'], wait(subject=DROP)),
            ('a kind not in the list', ['--owner-wait'], wait(kind='other')),
            ('a status of its own', ['--owner-wait'], wait(status='answered')),
            ('an id that is no text', ['--owner-wait'], wait(id=None)),
            ('an outcome', ['--owner-wait'], outcome()),
            ('a negative cost', [], outcome(cost_usd=-0.01)),
            ('a negative duration', [], outcome(duration_s=-1)),
            ('an answer at a word', ['--owner-wait'], wait(answered_at='yesterday')),
            (
                'an answer on no day of the calendar',
                ['--owner-wait'],
                wait(answered_at='2027-02-30T00:00:00Z'),
            ),
            ('a file that is absent', ['--input', str(at.folder / 'absent')], None),
        ):
            code, out, err = at('record', *args, given=given)
            assert (code, out) == (2, b'') and err.isascii() and err, f'{name}: {code} {out} {err}'
        assert not at.state.exists(), 'something was written'


def test_record_owner_wait():
    with house() as at:
        code, out, err = at('record', '--owner-wait', given=wait(detail='due'))
        assert (code, err) == (0, b''), err
        path = at.state / 'owner-wait.jsonl'
        (record,) = lines(path)
        assert out == path.read_bytes() and valid('model-routes.owner-wait/1', record), record
        made = record.pop('id')
        assert len(made) == 14 and made[:2] == 'w-' and int(made[2:], 16) >= 0, made
        filled = {'schema': 'model-routes.owner-wait/1', 'raised_at': NOW, 'status': 'open'}
        assert record == {**wait(detail='due'), **filled}
        for given, now in (
            (wait(), NOW),
            (wait(subject='another'), NOW),
            (wait(kind='phase_stop'), NOW),
            (wait(), '2027-01-13T00:00:00Z'),
            (wait(id='w-given'), NOW),
        ):
            assert at('record', '--owner-wait', given=given, now=now)[0] == 0
        same, *others = [record['id'] for record in lines(path)[1:]]
        assert same == made and len({made, *others}) == 5 and others[-1] == 'w-given', others
        assert at.ledger() == [], 'an owner-wait record in the ledger'


# --- spend. ---


def test_spend_sums_the_day():
    with house() as at:
        code, out, err = at('spend')
        assert (code, err) == (0, b''), err
        assert json.loads(out) == {'date': '2027-01-12', 'lines': 0, 'spent_today_usd': 0}
        for cost, now in (
            (0.1, '2027-01-12T00:00:00Z'),
            (0.2, '2027-01-12T23:59:59Z'),
            (None, NOW),
            (DROP, NOW),
            (0, NOW),
            (5, '2027-01-11T23:59:59Z'),
            (7, '2027-01-13T00:00:00Z'),
        ):
            assert at('record', given=outcome(cost_usd=cost), now=now)[0] == 0
        at('resolve', given=base.request())
        code, out, err = at('spend')
        assert (code, err) == (0, b''), err
        got = json.loads(out)
        assert got == {'date': '2027-01-12', 'lines': 3, 'spent_today_usd': 0.3}, got
        assert out == (json.dumps(got, sort_keys=True, indent=2) + '\n').encode(), out
        with (at.state / 'outcomes' / MONTH).open('ab') as ledger:
            ledger.write(b'{"kind":"outc\n{"kind":"outcome","cost_usd":9}\n')
        code, out, err = at('spend')
        assert code == 0 and json.loads(out) == got and b'2 lines' in err, f'{code} {out} {err}'


# --- verify. ---


def problems(done: tuple[int, bytes, bytes]) -> list[tuple]:
    """The problems of a `verify` that answered, after what its exit code must say."""
    code, out, err = done
    found = json.loads(out)
    assert err == b'' and set(found) == {'ok', 'problems'}, f'{found} {err}'
    assert found['ok'] == (not found['problems']) and code == (0 if found['ok'] else 1), done
    assert all(set(p) == {'route', 'reason', 'code'} and p['reason'] for p in found['problems'])
    return [(p['route'], p['code']) for p in found['problems']]


A, B = 'claude-code/acme/a@high', 'claude-code/acme/b@high'


def test_verify_reports_a_route_retired_after_authoring():
    with house(base.route('a'), base.route('b')) as at:
        recorded = at.written(json.loads(at('resolve', '--no-record', given=base.request())[1]))
        assert problems(at('verify', recorded)) == []
        retired = base.route('a', base.grant(status='retired', basis='operating_default'))
        for name, routes, expected in (
            ('retired', [retired, base.route('b')], [(A, 'not_admitted')]),
            ('gone from the file', [base.route('b')], [(A, 'not_admitted')]),
            ('out of reach', [base.route('a', reach={'status': 'unreachable'})], [A, B]),
            ('expired', [base.route('a', base.grant(expires='2027-01-11'))], [A, B]),
            ('an empty file', [], [A, B]),
        ):
            at.routes(*routes)
            expected = [p if isinstance(p, tuple) else (p, 'not_admitted') for p in expected]
            assert problems(at('verify', recorded)) == expected, name
        at.routes(base.route('a'), base.route('b'))
        at.policy('[families]\nexclude = ["fam"]\n')
        assert len(problems(at('verify', recorded))) == 2, 'the policy in force is not applied'
        assert not at.state.exists(), 'verify wrote to the ledger'


def test_verify_refuses_an_old_list():
    with house() as at:
        recorded = at.written(json.loads(at('resolve', given=base.request())[1]))
        assert problems(at('verify', recorded, now='2027-01-26T23:59:59Z')) == []
        late = '2027-01-27T00:00:00Z'
        assert problems(at('verify', recorded, now=late)) == [(None, 'list_too_old')]
        at.policy('[verify]\nmax_list_age_days = 15\n')
        assert problems(at('verify', recorded, now=late)) == []
        at.routes()
        both = problems(at('verify', recorded, now='2027-01-28T00:00:00Z'))
        assert both == [(None, 'list_too_old'), (A, 'not_admitted')], both


def test_verify_admits_a_route_whose_grant_changed():
    """The class and the basis of a grant may change under a list. What is a loss is an
    admission that no longer holds beyond a first attempt."""
    gated = base.request({'judge': 'independent_gate'})
    exact = base.grant('bounded', 'qualified', roles='code_change', expires='2027-06-01')
    lower = base.route('a', base.grant('enumerated'))
    with house(base.route('a', base.grant('open'))) as at:
        response = json.loads(at('resolve', given=gated)[1])
        recorded = at.written(response)
        at.routes(base.route('a', base.grant('open'), exact))
        now_held = json.loads(at('resolve', given=gated)[1])['candidates'][0]
        assert (now_held['class'], now_held['basis']) == ('bounded', 'qualification')
        assert problems(at('verify', recorded)) == [], 'a change of class is no loss'
        at.routes(lower)
        assert problems(at('verify', recorded)) == [(A, 'not_admitted')], 'a first attempt only'
        response['candidates'][0]['first_attempt_only'] = True
        assert problems(at('verify', at.written(response))) == [], 'it was a first attempt before'


def test_verify_counts_a_route_that_waits_as_admitted():
    gated = base.request({'judge': 'independent_gate'}, subscription_headroom=None)
    with house(base.route('a'), base.paid('p')) as at:
        recorded = at.written(json.loads(at('resolve', given=gated)[1]))
        at.policy('[headroom]\nassume_when_absent = false\n')
        waiting = json.loads(at('resolve', given=gated)[1])['waiting']
        assert [entry['route'] for entry in waiting] == [A]
        assert problems(at('verify', recorded)) == []
        at.routes(base.route('a', base.grant('enumerated')), base.paid('p'))
        assert problems(at('verify', recorded)) == [(A, 'not_admitted')], 'waiting hid the loss'


def test_verify_applies_the_recorded_spend():
    with house(base.paid('p', usd=1.0)) as at:
        asked = base.request(max_usd=3, spent_usd=1.5)
        recorded = at.written(json.loads(at('resolve', given=asked)[1]))
        assert problems(at('verify', recorded)) == []
        at.routes(base.paid('p', usd=2.0))
        assert problems(at('verify', recorded)) == [(A.replace('/a@', '/p@'), 'not_admitted')]


def test_verify_reads_the_blocks_of_a_series_file():
    with house(base.route('a'), base.route('b')) as at:
        blocks = []
        for ref in ('s/1', 's/2'):
            response = at('resolve', given=base.request(task_ref=ref))[1].decode('utf-8')
            blocks.append(f"[[model_routes]]\ntask = '{ref}'\nresponse = '''\n{response}'''\n")
        series = at.folder / 'series.toml'
        series.write_text('[series]\nname = "s"\n' + ''.join(blocks), encoding='utf-8')
        assert problems(at('verify', str(series))) == []
        at.routes(base.route('b'))
        assert problems(at('verify', str(series))) == [(A, 'not_admitted')] * 2
        reasons = [p['reason'] for p in json.loads(at('verify', str(series))[1])['problems']]
        assert 's/1' in reasons[0] and 's/2' in reasons[1], 'the task is not named'


def test_verify_exits_2_on_what_it_cannot_read():
    with house() as at:
        good = json.loads(at('resolve', given=base.request())[1])
        path = at.folder / 'input'
        for name, data in (
            ('nothing', b''),
            ('neither JSON nor TOML', b'{'),
            ('a list', b'[]'),
            ('a repeated key', twice(good)),
            (
                'a block with a repeated key',
                b"[[model_routes]]\nresponse = '''" + twice(good) + b"'''\n",
            ),
            ('another object', b'{}'),
            ('another schema', json.dumps({**good, 'schema': 'other/1'}).encode()),
            ('no request', json.dumps(base.without(good, ('request',))).encode()),
            ('no time', json.dumps({**good, 'resolved_at': 'yesterday'}).encode()),
            ('candidates that are names', json.dumps({**good, 'candidates': ['a']}).encode()),
            ('a series file with no block', b'[series]\nname = "s"\n'),
            ('a block that is no table', b'model_routes = ["x"]\n'),
            ('one table, not a list', b'[model_routes]\nresponse = "{}"\n'),
            ('a block with no response', b'[[model_routes]]\ntask = "s/1"\n'),
            ('a response that is no JSON', b'[[model_routes]]\nresponse = "x"\n'),
        ):
            path.write_bytes(data)
            code, out, err = at('verify', str(path))
            assert (code, out) == (2, b'') and err and err.isascii(), f'{name}: {code} {out} {err}'
            assert ('repeated' in name) == (b'repeated' in err), f'{name}: {err}'
        code, out, err = at('verify', str(at.folder / 'absent'))
        assert (code, out) == (2, b'') and b'absent' in err, f'{code} {out} {err}'


def test_the_ledger_as_a_process():
    """One real run with no variable set: the line lands under the home folder."""
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        home = Path(tmp) / 'a home'
        home.mkdir()
        asked = json.dumps(base.request()).encode('utf-8')
        done = base.run('resolve', '--now', NOW, stdin=asked, home=home)
        assert done.returncode == 0 and done.stderr == b'', done
        given = json.dumps(outcome(cost_usd=1.25)).encode('utf-8')
        done = base.run('record', '--now', NOW, stdin=given, home=home)
        assert done.returncode == 0 and done.stderr == b'', done
        ledger = home / '.local' / 'state' / 'model-routes' / 'outcomes' / MONTH
        assert [line['kind'] for line in lines(ledger)] == ['resolution', 'outcome']
        done = base.run('spend', '--now', NOW, home=home)
        assert json.loads(done.stdout)['spent_today_usd'] == 1.25, done


def main() -> int:
    for name, test in list(globals().items()):
        if name.startswith('test_') and callable(test):
            test()
            print(f'ok: {name}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
