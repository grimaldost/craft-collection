#!/usr/bin/env python3
"""The ledger of `model_routes.py`: what `resolve` and `record` append, what `spend` and
`verify` read back (no pytest required).

Every state folder here is a temporary one. The validation of outcome lines and owner-wait
records is held to the JSON Schemas by the corpus of `test_model_routes_resolve.py`: with
`jsonschema` installed the two must agree on every instance.
"""

from __future__ import annotations

import contextlib
import io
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

    def no_routes_file(self) -> dict:
        """The variables of the same machine with no routes file and none named."""
        return {'MODEL_ROUTES_FILE': '', 'XDG_CONFIG_HOME': str(self.folder / 'no config')}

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
        print('skip: jsonschema is not installed; no instance was validated')
        return
    for build, problems in own.items():
        schema_id = build()['schema']
        for name, value in base.variants(build()):
            got, want = not problems(value), valid(schema_id, value)
            assert got == want, f'{build.__name__} {name}: command {got}, schema {want}'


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
    """The response echoes what was received; the line keeps what the contract admits of it."""
    ref = 'series/PR-01'
    asked = base.request(task_ref=ref)
    measure, context = asked['measure'], asked['context']
    role, cls, task = ('measure', 'role'), ('measure', 'class'), ('context', 'task_ref')
    text = 'two words'
    noted = {
        'brief': text,
        'measure': {**measure, 'why': text, 'answers': {'open_decision': True, 'note': text}},
        'context': {**context, 'notes': [text], 'max_usd': text},
    }
    kept = {'measure': {**measure, 'answers': {'open_decision': True}}, 'context': context}
    no_role = base.without(asked, role)
    odd = {'environment': 5, 'task_ref': 5}
    code, here = 'code_change', 'personal'
    for name, given, request, group, environment, task_ref in (
        ('no role', no_role, no_role, None, here, ref),
        ('nothing', {}, {}, None, '', None),
        ('a role not in the list', base.replaced(asked, role, text), no_role, None, here, ref),
        ('a role that is a list', base.replaced(asked, role, []), no_role, None, here, ref),
        ('no class', base.replaced(asked, cls, text), base.without(asked, cls), code, here, ref),
        ('no measure', {**asked, 'measure': text}, {'context': context}, None, here, ref),
        ('no context', {**asked, 'context': [text]}, {'measure': measure}, code, '', None),
        ('odd', {**asked, 'context': odd}, {'measure': measure, 'context': {}}, code, '', None),
        ('no ref', base.replaced(asked, task, text), base.without(asked, task), code, here, None),
        ('texts under unknown keys', noted, kept, code, here, ref),
    ):
        with house() as at:
            exit_code, out, _ = at('resolve', given=given)
            response = json.loads(out)
            assert exit_code == 0 and response['empty_reason'] == 'incomplete_measure', name
            assert response['request'] == given, f'{name}: the response is no echo'
            (line,) = at.ledger()
            assert valid('model-routes.outcome/1', line), f'{name}: {line}'
            assert text not in json.dumps(line), f'{name}: the ledger holds the text of a task'
            assert line['request'] == request and line['candidates'] == [], f'{name}: {line}'
            assert line['effective_class'] is line['class_basis'] is None, name
            assert line['empty_reason'] == 'incomplete_measure', name
            assert line['prediction_id'] == response['prediction_id'], name
            assert line['role_group'] == group, name
            assert line['environment'] == environment, name
            assert line['task_ref'] == task_ref, name
    with house() as at:
        at('resolve', given=noted)
        at('resolve', given=kept)
        whole, part = (line['prediction_id'] for line in at.ledger())
        assert whole != part, 'the prediction id is not that of the whole input'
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
        if os.name == 'posix' and os.geteuid() != 0:
            at.state.mkdir()
            at.state.chmod(0o500)
            code, out, err = at('resolve', given=asked)
            at.state.chmod(0o700)
            assert (code, out) == (0, want) and b'ledger' in err, f'{code} {err}'
        else:
            print('skip: a read-only state folder, which needs POSIX and an ordinary user')


def test_an_unknown_home_folder_holds_no_ledger():
    with house() as at:
        asked = base.request()
        want = at('resolve', '--no-record', given=asked)[1]
        with mock.patch.object(Path, 'home', side_effect=RuntimeError('no home')):
            for args, given, status in (
                (['resolve'], asked, 0),
                (['record'], outcome(), 1),
                (['record', '--owner-wait'], wait(), 1),
                (['spend'], None, 0),
            ):
                code, out, err = at(*args, given=given, MODEL_ROUTES_STATE='')
                assert code == status, f'{args}: {code} {err}'
                assert err.count(b'\n') == 1 and b'no home folder' in err, f'{args}: {err}'
                assert b'internal' not in err, f'{args}: {err}'
                if args == ['spend']:
                    assert json.loads(out) == day(0, 0, 0), out
                else:
                    assert out == (want if status == 0 else b''), f'{args}: {out}'


def test_a_state_folder_that_is_not_absolute_is_none():
    """Such a path is another folder in each working folder: a cost recorded in one would be
    missing from the sum of another."""
    with house() as at, contextlib.chdir(at.folder):
        asked = base.request()
        want = at('resolve', '--no-record', given=asked)[1]
        before = sorted(at.folder.iterdir())
        for state in ('state', '~/state', './state'):
            for name, env in (
                ('MODEL_ROUTES_STATE', {'MODEL_ROUTES_STATE': state}),
                ('XDG_STATE_HOME', {'MODEL_ROUTES_STATE': '', 'XDG_STATE_HOME': state}),
            ):
                for args, given, status in (
                    (['resolve'], asked, 0),
                    (['record'], outcome(cost_usd=5), 1),
                    (['record', '--owner-wait'], wait(), 1),
                    (['spend'], None, 0),
                    (['spend'], None, 0),
                ):
                    code, out, err = at(*args, given=given, **env)
                    where = f'{name}={state} {args}: {code} {out} {err}'
                    assert code == status and err.count(b'\n') == 1, where
                    assert f'{name} is not an absolute path'.encode() in err, where
                    if args == ['spend']:
                        assert json.loads(out) == day(0, 0, 0), where
                    else:
                        assert out == (want if status == 0 else b''), where
        assert sorted(at.folder.iterdir()) == before, 'a ledger was begun in the working folder'
        relative_and_unused = {'XDG_STATE_HOME': 'state'}
        assert at('record', given=outcome(), **relative_and_unused)[0] == 0


@contextmanager
def writes(raw: type[io.FileIO]):
    """Ledger files opened as this kind of raw file, buffered when the command asks for it."""
    real = Path.open

    def opened(path, mode='r', buffering=-1, **more):
        if mode != 'a+b':
            return real(path, mode, buffering, **more)
        file = raw(path, 'a+')
        return file if buffering == 0 else io.BufferedRandom(file)

    with mock.patch.object(Path, 'open', opened):
        yield


class FullOnce(io.FileIO):
    """A disk that is full at the first write and has room again at the second."""

    full = True

    def write(self, data):
        if self.full:
            self.full = False
            raise OSError(28, 'No space left on device')
        return super().write(data)


class Short(io.FileIO):
    """A disk with room for a part of what is written."""

    def write(self, data):
        return super().write(bytes(data)[:9])


def test_a_write_that_fails_leaves_no_line_behind():
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        path = Path(tmp) / 'outcomes' / MONTH
        for raw, left in ((FullOnce, b''), (Short, b'{"n":"xxx')):
            with writes(raw):
                try:
                    mr.append_line(path, {'n': 'x' * 20})
                except OSError:
                    pass
                else:
                    raise AssertionError(f'{raw.__name__}: a failed write was taken for a line')
            assert path.read_bytes() == left, f'{raw.__name__}: {path.read_bytes()}'
        mr.append_line(path, {'n': 1})
        assert path.read_bytes() == b'{"n":"xxx\n{"n":1}\n', 'the fragment was not isolated'


HOLDER = """
import sys, time
sys.path.insert(0, sys.argv[1])
import model_routes as mr
from pathlib import Path
with mr.locked(Path(sys.argv[2])):
    print('held', flush=True)
    time.sleep(100)
"""


def test_a_process_that_dies_releases_the_lock():
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        path = Path(tmp) / MONTH
        holder = subprocess.Popen(  # noqa: S603 - fixed argv, no shell
            [sys.executable, '-c', HOLDER, str(SCRIPTS), str(path)], stdout=subprocess.PIPE
        )
        try:
            assert holder.stdout.readline().strip() == b'held'
            with mock.patch.object(mr, 'LOCK_WAIT_SECONDS', 0.2):
                try:
                    mr.append_line(path, {'n': 0})
                except TimeoutError:
                    pass
                else:
                    raise AssertionError('the child does not hold the lock')
        finally:
            holder.kill()
            holder.communicate(timeout=60)
        mr.append_line(path, {'n': 1})
        assert lines(path) == [{'n': 1}]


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
        out_by_then = []

        def held(*_):
            out_by_then.append(sys.stdout.buffer.getvalue())
            raise TimeoutError('held')

        with mock.patch.object(mr, 'append_line', held):
            at('resolve', given=base.request())
        assert out_by_then == [want], 'the answer waits for the lock'
        assert at('record', given=outcome())[0] == 0 and len(at.ledger()) == 1


APPENDER = """
import sys
sys.path.insert(0, sys.argv[1])
import model_routes as mr
from pathlib import Path
mr.LOCK_WAIT_SECONDS = 90  # this test is about whole lines, not about a loaded machine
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


def test_the_help_states_the_limits():
    for command, needle in (
        ('resolve', f'{mr.LOCK_WAIT_SECONDS} seconds'),
        ('record', 'never the text of a task'),
        ('spend', '1 with none when the ledger is there and cannot be read'),
        ('verify', 'escalation is not checked'),
        ('verify', 'the routes the list held waiting, or a change of the currency'),
    ):
        code, out, _ = base.inside(command, '--help')
        said = ' '.join(out.decode('ascii').split())
        assert code == 0 and needle in said, f'{command}: {said}'
    assert f'{mr.LOCK_WAIT_SECONDS} seconds' in mr.__doc__


# --- record. ---


def wait(**over) -> dict:
    """What a caller hands to `record --owner-wait`."""
    given = {'kind': 'defaults_review', 'subject': 'the operating defaults'}
    return {key: value for key, value in {**given, **over}.items() if value is not DROP}


def test_record_fills_the_line_and_prints_it():
    with house() as at:
        tokens = {'input': 3, 'cache': {'read': 0}, 'output': None}
        given = outcome(cost_usd=0.5, tokens=tokens, request=base.request())
        given['model_served'] = 'mod\u00e8le'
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
            ('a text among the tokens', [], outcome(tokens={'input': 3, 'note': 'text'})),
            ('a text below the tokens', [], outcome(tokens={'cache': {'note': 'text'}})),
            ('a text in the request', [], outcome(request={**base.request(), 'brief': 'text'})),
            ('an answer', ['--owner-wait'], wait(answer='yes')),
            ('the time of an answer', ['--owner-wait'], wait(answered_at=NOW)),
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
            (wait(id='w-given', answer=None, answered_at=None), NOW),
        ):
            assert at('record', '--owner-wait', given=given, now=now)[0] == 0
        same, *others = [record['id'] for record in lines(path)[1:]]
        assert same == made and len({made, *others}) == 5 and others[-1] == 'w-given', others
        assert at.ledger() == [], 'an owner-wait record in the ledger'


# --- spend. ---


def day(count: int, total: float, uncosted: int) -> dict:
    said = {'date': '2027-01-12', 'lines': count, 'spent_today_usd': total}
    return {**said, 'outcomes_without_cost': uncosted}


def test_spend_sums_the_day():
    with house() as at:
        at.state.mkdir()
        code, out, err = at('spend')
        assert (code, err) == (0, b''), err
        assert json.loads(out) == day(0, 0, 0)
        for cost, now in (
            (0.1, '2027-01-12T00:00:00Z'),
            (0.2, '2027-01-12T23:59:59Z'),
            (None, NOW),
            (DROP, NOW),
            (0, NOW),
            (5, '2027-01-11T23:59:59Z'),
            (None, '2027-01-11T23:59:59Z'),
            (7, '2027-01-13T00:00:00Z'),
        ):
            assert at('record', given=outcome(cost_usd=cost), now=now)[0] == 0
        at('resolve', given=base.request())
        code, out, err = at('spend')
        assert (code, err) == (0, b''), f'a subscription route has no cost to state: {err}'
        got = json.loads(out)
        assert got == day(3, 0.3, 2), got
        assert out == (json.dumps(got, sort_keys=True, indent=2) + '\n').encode(), out
        with (at.state / 'outcomes' / MONTH).open('ab') as ledger:
            ledger.write(b'{"kind":"outc\n{"kind":"outcome","cost_usd":9}\n')
        code, out, err = at('spend')
        assert code == 0 and json.loads(out) == got and b'2 lines' in err, f'{code} {out} {err}'


def test_spend_names_the_paid_routes_that_state_no_cost():
    paid = 'claude-code/acme/p@high'
    with house(base.route('a'), base.paid('p')) as at:
        for route, cost in ((A, None), (paid, None), (paid, DROP), (paid, 0.5), ('gone', None)):
            assert at('record', given=outcome(route_run=route, cost_usd=cost))[0] == 0
        code, out, err = at('spend')
        assert code == 0 and json.loads(out) == day(1, 0.5, 4), f'{code} {out}'
        assert err.count(b'\n') == 1 and b'2 outcomes' in err and paid.encode() in err, err
        assert A.encode() not in err and b'gone' not in err, err
        code, out, err = at('spend', **at.no_routes_file())
        assert (code, err) == (0, b'') and json.loads(out) == day(1, 0.5, 4), f'{code} {err}'


def test_spend_gives_no_sum_when_the_ledger_cannot_be_read():
    with house() as at:
        (at.state / 'outcomes' / MONTH).mkdir(parents=True)
        code, out, err = at('spend')
        assert (code, out) == (1, b''), f'an unreadable ledger was taken for no spend: {out}'
        assert b'the ledger cannot be read' in err and b'internal' not in err, err


def test_spend_says_when_the_state_folder_named_is_none():
    with house() as at:
        file = at.folder / 'a file'
        file.write_bytes(b'')
        for state in (at.folder / 'absent', file, file / 'below'):
            code, out, err = at('spend', MODEL_ROUTES_STATE=str(state))
            assert code == 0 and json.loads(out) == day(0, 0, 0), f'{code} {out}'
            assert b'MODEL_ROUTES_STATE' in err and err.count(b'\n') == 1, f'{state}: {err}'
        unnamed = {'MODEL_ROUTES_STATE': '', 'XDG_STATE_HOME': str(at.folder / 'absent')}
        assert at('spend', **unnamed)[2] == b'', 'a first day with nothing recorded is no news'


# --- verify. ---


def problems(done: tuple[int, bytes, bytes], said: bytes = b'') -> list[tuple]:
    """The problems of a `verify` that answered, after what its exit code and its standard error
    must say: nothing, unless a case names what is `said`."""
    code, out, err = done
    found = json.loads(out)
    assert set(found) == {'ok', 'problems'}, found
    assert said in err if said else err == b'', err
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
        unasked = {**json.loads(Path(recorded).read_bytes()), 'request': {}}
        done = at('verify', str(base.write_json(at.folder / 'unasked.json', unasked)))
        assert len(problems(done)) == 2, 'a request that asks for nothing admits nothing'
        at.policy('[families]\nexclude = ["fam"]\n')
        assert len(problems(at('verify', recorded))) == 2, 'the policy in force is not applied'
        assert not at.state.exists(), 'verify wrote to the ledger'


def test_an_input_nested_too_deeply_is_one_that_cannot_be_read():
    """JSON reads far more levels than Python's own stack walks, and how many depends on its
    version: the command stops at a number of its own."""

    def nested(levels: int, given: dict, *where: str) -> bytes:
        """The object with this many levels in all, the deepest ones at `where`."""
        text = json.dumps(base.replaced(given, where, '@'))
        inner = levels - len(where)
        return text.replace('"@"', '{"a": ' * inner + '1' + '}' * inner).encode()

    with house() as at:
        listed = json.loads(at('resolve', '--no-record', given=base.request())[1])
        path = at.folder / 'nested.json'
        for levels in (mr.DEEPEST, mr.DEEPEST + 1, 400, 900, 1500, 3000):
            read = levels <= mr.DEEPEST
            code, _, err = at('resolve', given=nested(levels, base.request(), 'brief'))
            assert code == (0 if read else 2), f'resolve, {levels} levels: {code} {err[:200]}'
            code, _, err = at('record', given=nested(levels, outcome(), 'tokens'))
            assert code == (0 if read else 2), f'record, {levels} levels: {code} {err[:200]}'
            path.write_bytes(nested(levels, listed, 'request', 'context', 'task_ref'))
            code, _, err = at('verify', str(path))
            assert code == (1 if read else 2), f'verify, {levels} levels: {code} {err[:200]}'
            assert read or b'nested too deeply' in err, f'{levels} levels: {err[:200]}'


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


def test_verify_refuses_a_list_of_the_future():
    with house() as at:
        recorded = at.written(json.loads(at('resolve', given=base.request())[1]))
        assert problems(at('verify', recorded, now='2027-01-11T14:03:00Z')) == [], 'one day'
        ahead = problems(at('verify', recorded, now='2027-01-11T14:02:59Z'))
        assert ahead == [(None, 'resolved_in_the_future')], ahead


def test_verify_says_when_there_is_no_routes_file():
    with house() as at:
        at.routes(*base.FACTORY['routes'])
        response = json.loads(at('resolve', given=base.request())[1])
        assert response['candidates'], response
        recorded = at.written(response)
        assert problems(at('verify', recorded)) == []
        gone = at.no_routes_file()
        got = problems(at('verify', recorded, **gone), said=b'factory table')
        assert got == [(None, 'no_routes_file')], got
        of_the_factory = json.loads(at('resolve', given=base.request(), **gone)[1])
        recorded = at.written(of_the_factory)
        assert problems(at('verify', recorded, **gone), said=b'factory table') == []


def test_verify_names_a_file_it_cannot_use_and_blames_no_route():
    with house() as at:
        response = json.loads(at('resolve', given=base.request())[1])
        listed = at.written(response)
        nobody = str(base.write_json(at.folder / 'e.json', {**response, 'candidates': []}))
        block = f"[[model_routes]]\nresponse = '{json.dumps(response)}'\n"
        series = at.folder / 'series.toml'
        series.write_text(2 * block, encoding='utf-8')
        routes = at.folder / 'routes.json'
        good = routes.read_bytes()
        newer = json.dumps(base.table(schema='model-routes.file/2')).encode()
        for name, data, policy, needle in (
            ('no JSON', b'{', '', 'JSON'),
            ('another version', newer, '', 'model-routes.file/2'),
            ('no TOML', good, '[', 'TOML'),
        ):
            routes.write_bytes(data)
            at.policy(policy)
            for path in (listed, nobody, str(series)):
                done = at('verify', path)
                got = problems(done, said=b'file')
                assert got == [(None, 'invalid_file')], f'{name}: {got}'
                reason = json.loads(done[1])['problems'][0]['reason']
                assert needle in reason and str(at.folder) not in reason, f'{name}: {reason}'


def test_verify_reports_a_route_that_is_only_a_second_reader_now():
    review = {'role': 'review', 'public': True, 'judge': 'independent_gate', 'second_reader': True}
    asked = base.request(review)
    with house(base.route('a')) as at:
        response = json.loads(at('resolve', given=asked)[1])
        (held,) = response['candidates']
        assert held['first_attempt_only'] and 'second_reader' not in held, held
        recorded = at.written(response)
        assert problems(at('verify', recorded)) == []
        at.routes(base.route('a', base.grant('bounded', 'provisional')))
        now_held = json.loads(at('resolve', given=asked)[1])
        assert now_held['candidates'][0]['second_reader'], now_held
        assert problems(at('verify', recorded)) == [(A, 'not_admitted')]
        assert problems(at('verify', at.written(now_held))) == [], 'it was a second reader before'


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
