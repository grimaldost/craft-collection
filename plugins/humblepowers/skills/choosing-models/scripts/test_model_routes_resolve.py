#!/usr/bin/env python3
"""Decision table of `model_routes.py resolve` and `check` (no pytest required).

One case or more per step of the rules, per empty reason, per warning, per part of the
order key and per policy key that `resolve` reads. The corpus holds the command's own
validation to the JSON Schemas of `contracts/`: with `jsonschema` installed the two must
agree on every instance; without it the corpus still holds the command to the verdicts
written here. `MODEL_ROUTES_REQUIRE_JSONSCHEMA=1` turns a missing package into a failure.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import model_routes as mr  # noqa: E402 - sys.path set up first

try:
    import jsonschema
except ImportError:
    jsonschema = None

SKILL = SCRIPTS.parent
COMMAND = SCRIPTS / 'model_routes.py'
SCHEMAS = SKILL / 'contracts' / 'model-routes.schemas.json'
FACTORY = json.loads((SKILL / 'factory-routes.json').read_text(encoding='utf-8'))
NOW_TEXT = '2027-01-12T14:03:00Z'
NOW = datetime(2027, 1, 12, 14, 3, tzinfo=timezone.utc)
CLASSES = ('enumerated', 'bounded', 'open')


# --- Builders. The base request, file and route are complete and trip no warning. ---


def grant(cls='bounded', status='inherited', roles='*', basis=None, expires=None) -> dict:
    basis_of = {'inherited': 'operating_default', 'provisional': 'smoke'}
    basis_of |= {'qualified': 'qualification', 'failed': 'qualification'}
    return {
        'roles': roles,
        'class': cls,
        'status': status,
        'basis': basis or basis_of.get(status),
        'expires': expires,
    }


def route(name: str, *grants: dict, **over) -> dict:
    """A reachable subscription route of family `fam` at effort intent `standard`."""
    base = {
        'id': f'claude-code/acme/{name}@high',
        'harness': 'claude-code',
        'provider': 'acme',
        'endpoint': None,
        'model': name,
        'launch_model': name,
        'model_key': f'acme/{name}',
        'family': 'fam',
        'effort': 'high',
        'intent': 'standard',
        'currency': 'subscription',
        'data': ['public', 'private'],
        'main_session_only': False,
        'reach': {'status': 'reachable', 'checked': '2027-01-10', 'expires': None},
        'grants': list(grants) if grants else [grant()],
        'cost': {'list_usd_per_mtok': None, 'measured': []},
    }
    reach = over.pop('reach', {})
    return {**base, **over, 'reach': {**base['reach'], **reach}}


def measured(usd: float, cls='bounded', group='code_change') -> dict:
    row = {'role_group': group, 'class': cls, 'usd_per_accepted_task': usd}
    row |= {'accepted_tasks': 20, 'source': 'qualification'}
    return {'list_usd_per_mtok': None, 'measured': [row]}


def listed(output: float, input_: float = 1.0) -> dict:
    price = {'input': input_, 'output': output, 'as_of': '2027-01-01'}
    return {'list_usd_per_mtok': price, 'measured': []}


def paid(name: str, *grants: dict, usd: float | None = 1.0, **over) -> dict:
    """A money route; `usd` is its measured cost for code change at `bounded`."""
    cost = measured(usd) if usd is not None else {'list_usd_per_mtok': None, 'measured': []}
    grants = grants or (grant(status='qualified', roles='code_change'),)
    return route(name, *grants, **{'currency': 'usd', 'cost': cost, **over})


def table(*routes: dict, **over) -> dict:
    base = {
        'schema': 'model-routes.file/1',
        'registry': '2027-01-10',
        'source_commit': 'abc1234',
        'environment': 'personal',
        'rules': 'v1',
        'policy': {},
        'routes': list(routes),
    }
    return {**base, **over}


def request(measure: dict | None = None, **context) -> dict:
    base_measure = {
        'role': 'implement',
        'class': 'bounded',
        'effort': 'standard',
        'reversible': True,
        'public': False,
        'judge': 'agent_review',
        'attempt': 'first',
    }
    base_context = {
        'environment': 'personal',
        'harnesses': ['claude-code'],
        'data': 'public',
        'subscription_headroom': True,
        'spent_today_usd': 0,
    }
    merged = {k: v for k, v in {**base_context, **context}.items() if v is not None}
    return {'measure': {**base_measure, **(measure or {})}, 'context': merged}


# --- The corpus: the command's own validation against the schemas. ---


def full_request() -> dict:
    asked = request(
        {
            'answers': {'open_decision': False, 'itemised': False},
            'attempt': 'escalation',
            'failed_route': 'claude-code/acme/a@high',
            'failed_class': 'enumerated',
            'failed_model_key': 'acme/a',
            'second_reader': False,
        },
        launch='subagent',
        exclude_families=['x'],
        avoid_families=['y'],
        max_usd=5.0,
        spent_usd=0,
        task_ref='series/PR-01#a',
    )
    return {'schema': 'model-routes.request/1', **asked}


def full_policy() -> dict:
    return {
        **copy.deepcopy(FACTORY['policy']),
        'evidence': {'validity_days': 90},
        'defaults': {'review_days': 90},
        'qualification': {'tasks_per_class': 20, 'pass_min': 18, 'floor': 0.7, 'confidence': 0.95},
        'class_floor': dict.fromkeys(
            [
                'implement',
                'fix',
                'mechanical',
                'review',
                'explore',
                'plan',
                'write_public',
                'repair',
            ],
            'bounded',
        ),
        'families': {'exclude': ['x'], 'avoid': ['y']},
    }


def full_file() -> dict:
    tested = grant(status='qualified', roles='code_change', expires='2027-04-01')
    tested |= {'tasks': 20, 'passed': 18, 'record': 'evidence/a.toml', 'tested': '2027-01-01'}
    cost = {**measured(1.1), **{'list_usd_per_mtok': listed(5.0)['list_usd_per_mtok']}}
    full = route('a', tested, cost=cost, endpoint='edge', reach={'expires': '2027-06-01'})
    extra = {'generated': True, 'defaults_review_by': '2027-04-01', 'policy': full_policy()}
    return table(full, **extra)


def walk(value, path=()):
    """Every path of a JSON value, containers included, the root first."""
    yield path
    if isinstance(value, dict):
        for key in value:
            yield from walk(value[key], (*path, key))
    elif isinstance(value, list):
        for index in range(len(value)):
            yield from walk(value[index], (*path, index))


def at(value, path):
    for part in path:
        value = value[part]
    return value


def replaced(value, path, new):
    if not path:
        return new
    out = copy.deepcopy(value)
    at(out, path[:-1])[path[-1]] = new
    return out


def without(value, path):
    out = copy.deepcopy(value)
    del at(out, path[:-1])[path[-1]]
    return out


SUBSTITUTES = (None, True, False, 0, 1, 1.0, 0.5, -1, 'no-such-value', '', [], [1], ['x'], {})


def variants(base: dict):
    """The instance itself, and for each of its paths: the value dropped, replaced by each
    substitute, and (for an object) one unknown key added."""
    yield 'as it is', base
    for path in walk(base):
        where = '/'.join(map(str, path)) or '(root)'
        for new in SUBSTITUTES:
            yield f'{where} = {new!r}', replaced(base, path, new)
        if path:
            yield f'{where} dropped', without(base, path)
        if isinstance(at(base, path), dict):
            yield f'{where} with an unknown key', replaced(base, (*path, 'zzz'), 1)


VALIDATORS = {
    'request': (mr.request_problems, full_request),
    'file': (mr.file_problems, full_file),
    'policy': (mr.policy_problems, full_policy),
}

# Written verdicts, so that the corpus judges the command where jsonschema is absent.
# (kind, path, substitute or DROP, valid)
DROP = object()
VERDICTS = [
    ('request', (), [], False),
    ('request', ('schema',), DROP, True),
    ('request', ('schema',), 'model-routes.request/2', False),
    ('request', ('measure',), DROP, False),
    ('request', ('context',), DROP, False),
    *[
        ('request', ('measure', key), DROP, False)
        for key in ('role', 'class', 'effort', 'reversible', 'public', 'judge', 'attempt')
    ],
    ('request', ('measure', 'role'), 'refactor', False),
    ('request', ('measure', 'effort'), 'high', False),
    ('request', ('measure', 'judge'), 'lint', False),
    ('request', ('measure', 'attempt'), 'second', False),
    ('request', ('measure', 'attempt'), 'repair', True),
    ('request', ('measure', 'reversible'), 1, False),
    ('request', ('measure', 'answers'), DROP, True),
    ('request', ('measure', 'answers', 'itemised'), DROP, False),
    ('request', ('measure', 'failed_route'), DROP, False),
    ('request', ('measure', 'failed_class'), DROP, False),
    ('request', ('measure', 'failed_model_key'), DROP, True),
    ('request', ('measure', 'score'), 40, False),
    ('request', ('context', 'environment'), '', False),
    ('request', ('context', 'environment'), DROP, False),
    ('request', ('context', 'harnesses'), [], False),
    ('request', ('context', 'harnesses'), [1], False),
    ('request', ('context', 'launch'), 'workflow', False),
    ('request', ('context', 'data'), 'secret', False),
    ('request', ('context', 'max_usd'), -0.01, False),
    ('request', ('context', 'max_usd'), True, False),
    ('request', ('context', 'max_usd'), 0, True),
    ('request', ('context', 'task_ref'), 'a b', False),
    ('request', ('context', 'task_ref'), 'a' * 80, True),
    ('request', ('context', 'task_ref'), 'a' * 81, False),
    ('request', ('context', 'budget'), 5, False),
    ('file', ('schema',), DROP, False),
    ('file', ('registry',), DROP, False),
    ('file', ('registry',), None, False),
    ('file', ('generated',), False, False),
    ('file', ('generated',), DROP, True),
    ('file', ('defaults_review_by',), None, True),
    ('file', ('bank_commit',), 'abc', False),
    ('file', ('policy', 'speed'), {}, False),
    ('file', ('routes',), [], True),
    ('file', ('routes', 0, 'model_key'), DROP, False),
    ('file', ('routes', 0, 'intent'), 'high', False),
    ('file', ('routes', 0, 'data'), ['secret'], False),
    ('file', ('routes', 0, 'reach', 'status'), 'maybe', False),
    ('file', ('routes', 0, 'grants', 0, 'status'), 'approved', False),
    ('file', ('routes', 0, 'grants', 0, 'tasks'), 1.5, False),
    ('file', ('routes', 0, 'grants', 0, 'tasks'), 20.0, True),
    ('file', ('routes', 0, 'cost', 'list_usd_per_mtok'), None, True),
    ('file', ('routes', 0, 'cost', 'measured', 0, 'accepted_tasks'), 0, False),
    ('policy', ('ceilings', 'per_task_usd'), '5', False),
    ('policy', ('ceilings', 'per_task'), 5, False),
    ('policy', ('stale_file', 'after_days'), 0, False),
    ('policy', ('escalation', 'max'), 2, False),
    ('policy', ('escalation', 'max'), True, False),
    ('policy', ('class_floor', 'audit'), 'open', False),
    ('policy', ('hook', 'mode'), 'warn', False),
    ('policy', (), {}, True),
]


def schema_validators() -> dict | None:
    """kind -> `is_valid`, or None without the package."""
    if jsonschema is None:
        if os.environ.get('MODEL_ROUTES_REQUIRE_JSONSCHEMA') == '1':
            raise AssertionError('jsonschema is required by MODEL_ROUTES_REQUIRE_JSONSCHEMA=1')
        return None
    schemas = {s['$id']: s for s in json.loads(SCHEMAS.read_text(encoding='utf-8'))['schemas']}
    file_schema = schemas['model-routes.file/1']
    policy_schema = {'$ref': '#/$defs/policy', '$defs': file_schema['$defs']}
    draft = jsonschema.Draft202012Validator
    return {
        'request': draft(schemas['model-routes.request/1']).is_valid,
        'response': draft(schemas['model-routes.response/1']).is_valid,
        'file': draft(file_schema).is_valid,
        'policy': draft(policy_schema).is_valid,
    }


SCHEMA_VALID = schema_validators()


def test_written_verdicts_of_the_corpus():
    for kind, path, new, valid in VERDICTS:
        problems, build = VALIDATORS[kind]
        value = without(build(), path) if new is DROP else replaced(build(), path, new)
        found = problems(value)
        where = f'{kind} {"/".join(map(str, path))} -> {"dropped" if new is DROP else new!r}'
        assert (not found) == valid, f'{where}: expected valid={valid}, problems {found}'
        if SCHEMA_VALID:
            assert SCHEMA_VALID[kind](value) == valid, f'{where}: the schema disagrees'


def test_validation_agrees_with_the_schemas_on_every_variant():
    if not SCHEMA_VALID:
        return
    for kind, (problems, build) in VALIDATORS.items():
        counts = {True: 0, False: 0}
        for name, value in variants(build()):
            own = not problems(value)
            assert own == SCHEMA_VALID[kind](value), f'{kind} {name}: command {own}'
            counts[own] += 1
        assert counts[True] > 10 and counts[False] > 100, f'{kind}: a one-sided corpus {counts}'


def test_shipped_factory_table_is_valid_and_complete():
    assert mr.file_problems(table(*FACTORY['routes'], policy=FACTORY['policy'])) == []
    assert FACTORY['rules'] == 'v1'
    assert len(FACTORY['routes']) == 12
    for entry in FACTORY['routes']:
        assert entry['id'] == f'claude-code/anthropic/{entry["model"]}@{entry["effort"]}'
    native = {(entry['intent'], entry['effort']) for entry in FACTORY['routes']}
    assert native == {('economy', 'medium'), ('standard', 'high'), ('careful', 'xhigh')}


def test_a_task_reference_with_a_trailing_newline_is_refused():
    """JSON Schema patterns anchor at the end of the text; Python's `$` does not."""
    asked = replaced(full_request(), ('context', 'task_ref'), 'series/PR-01\n')
    assert mr.request_problems(asked), 'a trailing newline passed the pattern'


def test_unusable_dates_and_grants_of_a_valid_shape_are_refused():
    """The schemas say `string`; a date the command cannot compare is refused, not guessed."""
    assert mr.unusable_values(full_file()) == []
    for path in (
        ('registry',),
        ('defaults_review_by',),
        ('routes', 0, 'reach', 'expires'),
        ('routes', 0, 'grants', 0, 'expires'),
    ):
        for text in ('soon', '2027-13-01', '20270101', ''):
            found = mr.unusable_values(replaced(full_file(), path, text))
            assert found and str(path[-1]) in found[0], f'{path} = {text!r}: {found}'
    assert mr.unusable_values(replaced(full_file(), ('registry',), '2027-01-10T23:00:00Z')) == []
    nameless = replaced(full_file(), ('routes', 0, 'grants', 0, 'basis'), None)
    assert mr.unusable_values(nameless), 'an admitting grant with no basis passed'


# --- check, and where files are found. ---


def run(*args: str, stdin: bytes = b'', home: Path, env: dict | None = None):
    """The command as a process, with every variable it reads under the test's control."""
    keep = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(('MODEL_ROUTES_', 'XDG_')) and k not in ('HOME', 'USERPROFILE')
    }
    keep |= {'HOME': str(home), 'USERPROFILE': str(home), **(env or {})}
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, str(COMMAND), *args],
        input=stdin,
        capture_output=True,
        env=keep,
        timeout=60,
        check=False,
    )


def write_json(path: Path, value) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json.dumps(value).encode('utf-8'))
    return path


def test_check_says_ok_or_why():
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        home = Path(tmp)
        good = write_json(home / 'good.json', full_file())
        done = run('check', str(good), home=home)
        assert (done.returncode, done.stdout) == (0, f'ok: {good}\n'.encode()), done
        default = write_json(home / '.config' / 'model-routes' / 'routes.json', full_file())
        done = run('check', home=home)
        assert (done.returncode, done.stdout) == (0, f'ok: {default}\n'.encode()), done
        bad = {
            'an unknown key': (write_json(home / 'b1.json', table(extra=1)), b'extra'),
            'another version': (
                write_json(home / 'b2.json', table(schema='model-routes.file/2')),
                b'model-routes.file/2',
            ),
            'an unusable date': (write_json(home / 'b3.json', table(registry='x')), b'registry'),
            'a missing file': (home / 'absent.json', b'absent.json'),
        }
        broken = home / 'b4.json'
        broken.write_bytes(b'{')
        bad['no JSON'] = (broken, b'JSON')
        for name, (path, needle) in bad.items():
            done = run('check', str(path), home=home)
            assert done.returncode == 1 and done.stdout == b'', f'{name}: {done}'
            assert needle in done.stderr, f'{name}: {done.stderr}'
            assert done.stderr.isascii(), done.stderr


def test_the_first_location_set_wins_and_never_falls_through():
    home = Path('home dir')
    given, xdg = Path('given.file'), Path('xdg')
    for kind, variable, name in (
        ('routes', 'MODEL_ROUTES_FILE', 'routes.json'),
        ('policy', 'MODEL_ROUTES_POLICY', 'policy.toml'),
    ):
        in_home = home / '.config' / 'model-routes' / name
        for env, expected in (
            ({}, in_home),
            ({variable: '', 'XDG_CONFIG_HOME': ''}, in_home),
            ({'XDG_CONFIG_HOME': str(xdg)}, xdg / 'model-routes' / name),
            ({variable: str(given)}, given),
            ({variable: str(given), 'XDG_CONFIG_HOME': str(xdg)}, given),
        ):
            assert mr.locate(kind, env, lambda: home) == expected, f'{kind} {env}'


def main() -> int:
    for name, test in list(globals().items()):
        if name.startswith('test_') and callable(test):
            test()
    print('ok: model_routes_resolve')
    return 0


if __name__ == '__main__':
    sys.exit(main())
