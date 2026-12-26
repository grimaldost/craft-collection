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
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import tomllib

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import model_routes as mr  # noqa: E402 - sys.path set up first

try:
    import jsonschema
except ModuleNotFoundError as exc:
    if exc.name != 'jsonschema':  # present but broken is a failure, never a skip
        raise
    jsonschema = None


def whole_text(validator, pattern, instance, schema):
    """The `pattern` keyword as JSON Schema defines it. A pattern is an ECMA-262 expression,
    where `$` is the end of the text; `jsonschema` hands it to `re.search`, where `$` also
    matches before a final newline."""
    ends = pattern.removesuffix('$') + r'\Z' if pattern.endswith('$') else pattern
    if validator.is_type(instance, 'string') and not re.search(ends, instance):
        yield jsonschema.ValidationError(f'{instance!r} does not match {pattern!r}')


# The validator every comparison with the schemas uses; None without the package.
DRAFT = jsonschema and jsonschema.validators.extend(
    jsonschema.Draft202012Validator, {'pattern': whole_text}
)

SKILL = SCRIPTS.parent
COMMAND = SCRIPTS / 'model_routes.py'
SCHEMAS = SKILL / 'contracts' / 'model-routes.schemas.json'
CONTRACTS = {s['$id']: s for s in json.loads(SCHEMAS.read_text(encoding='utf-8'))['schemas']}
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


SUBSTITUTES = (
    *(None, True, False, 0, 1, 1.0, 0.5, -1, 'no-such-value', '', [], [1], ['x'], {}),
    *('2027-01-12', '2027-01-12\n', '2027-1-12', '2027-13-01', '2027-02-30'),
    *(NOW_TEXT, NOW_TEXT + '\n', NOW_TEXT.removesuffix('Z'), '2027-01-12T24:00:00Z'),
)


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
    ('request', ('context', 'task_ref'), 'series/PR-01\n', False),
    ('request', ('context', 'budget'), 5, False),
    ('file', ('schema',), DROP, False),
    ('file', ('registry',), DROP, False),
    ('file', ('registry',), None, False),
    ('file', ('registry',), 'soon', False),
    ('file', ('registry',), NOW_TEXT, False),
    ('file', ('registry',), '2027-01-12\n', False),
    ('file', ('registry',), '20270112', False),
    ('file', ('registry',), '2027-13-01', False),
    ('file', ('registry',), '2027-02-30', True),
    ('file', ('defaults_review_by',), 'soon', False),
    ('file', ('routes', 0, 'reach', 'checked'), 'yesterday', False),
    ('file', ('routes', 0, 'reach', 'expires'), 'never', False),
    ('file', ('routes', 0, 'grants', 0, 'expires'), NOW_TEXT, False),
    ('file', ('routes', 0, 'grants', 0, 'tested'), 'lately', False),
    ('file', ('routes', 0, 'cost', 'list_usd_per_mtok', 'as_of'), '2027', False),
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
    file_schema = CONTRACTS['model-routes.file/1']
    policy_schema = {'$ref': '#/$defs/policy', '$defs': file_schema['$defs']}
    return {
        'request': DRAFT(CONTRACTS['model-routes.request/1']).is_valid,
        'response': DRAFT(CONTRACTS['model-routes.response/1']).is_valid,
        'file': DRAFT(file_schema).is_valid,
        'policy': DRAFT(policy_schema).is_valid,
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


def closed_lists(schema: dict, value, root: dict, path=()):
    """The path and the `enum` of every closed list that this instance has a value for."""
    if '$ref' in schema:
        schema = root['$defs'][schema['$ref'].removeprefix('#/$defs/')]
    if 'enum' in schema:
        yield path, schema['enum']
    if isinstance(value, dict):
        for key, inner in schema.get('properties', {}).items():
            if key in value:
                yield from closed_lists(inner, value[key], root, (*path, key))
    elif isinstance(value, list) and value:
        yield from closed_lists(schema.get('items', {}), value[0], root, (*path, 0))


def test_every_value_of_a_closed_list_is_accepted():
    """The corpus tries values outside the lists; this one tries every value inside them. It
    reads the schemas as data, so it runs without `jsonschema`."""
    root = CONTRACTS['model-routes.file/1']
    seen = {}
    for kind, schema in (
        ('request', CONTRACTS['model-routes.request/1']),
        ('file', root),
        ('policy', root['$defs']['policy']),
    ):
        problems, build = VALIDATORS[kind]
        for path, allowed in closed_lists(schema, build(), root):
            seen[(kind, *path)] = allowed
            for one in allowed:
                found = problems(replaced(build(), path, one))
                assert found == [], f'{kind} {path} = {one!r}: {found}'
    assert 'deny' in seen[('policy', 'hook', 'mode')], 'the walk missed the hook'
    source = ('file', 'routes', 0, 'cost', 'measured', 0, 'source')
    assert 'production' in seen[source], 'the walk missed the measured costs'


def test_shipped_factory_table_is_valid_and_complete():
    assert mr.file_problems(table(*FACTORY['routes'], policy=FACTORY['policy'])) == []
    assert mr.unusable_values(table(*FACTORY['routes'])) == []
    assert mr.parse_json((SKILL / 'factory-routes.json').read_bytes()) == FACTORY
    assert set(FACTORY) == {'policy', 'routes'}, sorted(FACTORY)
    assert len(FACTORY['routes']) == 12
    for entry in FACTORY['routes']:
        name = entry['id']
        assert name == f'claude-code/anthropic/{entry["model"]}@{entry["effort"]}'
        cls, input_, output = {
            'claude-haiku-5-5': ('enumerated', 0.1, 0.5),
            'claude-sonnet-5-6': ('bounded', 2, 10),
            'claude-opus-5-6': ('open', 4, 20),
            'claude-fable-5-2': ('open', 8, 40),
        }[entry['model']]
        assert entry['grants'] == [grant(cls)], f'{name}: {entry["grants"]}'
        price = {'input': input_, 'output': output, 'as_of': '2026-12-25'}
        assert entry['cost'] == {'list_usd_per_mtok': price, 'measured': []}, name
        shared = {key: entry[key] for key in ('harness', 'provider', 'endpoint', 'family')}
        shared |= {key: entry[key] for key in ('currency', 'data', 'reach')}
        assert shared == {
            'harness': 'claude-code',
            'provider': 'anthropic',
            'endpoint': None,
            'family': 'anthropic',
            'currency': 'subscription',
            'data': ['public', 'private'],
            'reach': {'status': 'reachable', 'checked': '2026-12-25', 'expires': None},
        }, f'{name}: {shared}'
    native = {(entry['intent'], entry['effort']) for entry in FACTORY['routes']}
    assert native == {('economy', 'medium'), ('standard', 'high'), ('careful', 'xhigh')}


def test_the_checks_a_schema_cannot_make():
    """Four things the schemas let through and the command refuses. They stay outside the
    comparison above: each instance here is valid by the schema, and by the command's copy."""
    contradiction = request({'answers': {'open_decision': True, 'itemised': False}})
    twice = [route('a'), route('a')]
    costs = {'list_usd_per_mtok': None, 'measured': 2 * measured(1.0)['measured']}
    basis = ('routes', 0, 'grants', 0, 'basis')
    rows = [
        ('answers against the class', 'request', contradiction, 'measure.class'),
        ('a route twice', 'file', table(*twice), 'routes[1].id'),
        ('a measured cost twice', 'file', table(route('a', cost=costs)), 'cost.measured'),
        ('no basis', 'file', replaced(full_file(), basis, None), 'grants[0].basis'),
    ]
    for path, place in (
        (('registry',), 'registry'),
        (('defaults_review_by',), 'defaults_review_by'),
        (('routes', 0, 'reach', 'checked'), 'reach.checked'),
        (('routes', 0, 'reach', 'expires'), 'reach.expires'),
        (('routes', 0, 'grants', 0, 'expires'), 'grants[0].expires'),
        (('routes', 0, 'grants', 0, 'tested'), 'grants[0].tested'),
        (('routes', 0, 'cost', 'list_usd_per_mtok', 'as_of'), 'as_of'),
    ):
        for day in ('2027-02-30', '0000-01-01'):
            rows.append((f'{place} {day}', 'file', replaced(full_file(), path, day), place))
    own = {'request': mr.contradictions, 'file': mr.unusable_values}
    assert own['request'](full_request()) == own['file'](full_file()) == []
    for name, kind, value, place in rows:
        assert VALIDATORS[kind][0](value) == [], f'{name}: refused as a matter of form'
        if SCHEMA_VALID:
            assert SCHEMA_VALID[kind](value), f'{name}: the schema refuses it'
        found = own[kind](value)
        assert len(found) == 1 and place in found[0], f'{name}: {found}'


def test_a_repeated_key_is_refused_at_any_depth():
    """`json.loads` keeps the last value, which would let one text say two things."""
    for text in (
        '{"a": 1, "a": 1}',
        '{"a": {"b": "private", "b": "public"}}',
        '{"a": [{"b": 1}, {"b": 1, "c": 2, "b": 3}]}',
    ):
        try:
            value = mr.parse_json(text.encode('utf-8'))
        except ValueError as exc:
            assert 'repeated' in str(exc), exc
        else:
            raise AssertionError(f'{text} was read as {value}')
    assert mr.parse_json(b'{"a": {"b": 1}, "c": {"b": 1}}') == {'a': {'b': 1}, 'c': {'b': 1}}


def test_a_route_or_a_measured_cost_given_twice_is_refused():
    twice = table(route('a'), route('b'), route('a', grant('open')))
    found = mr.unusable_values(twice)
    assert len(found) == 1 and 'claude-code/acme/a@high' in found[0], f'one id, two routes: {found}'
    cost = measured(1.0)
    cost['measured'] += [*measured(9.0, cls='open')['measured'], *measured(9.0)['measured']]
    found = mr.unusable_values(table(route('a', cost=cost)))
    assert len(found) == 1, f'one pair, two costs: {found}'
    for needle in ('claude-code/acme/a@high', 'code_change', 'bounded'):
        assert needle in found[0], f'{needle} is not named: {found}'
    cost['measured'].pop()
    cost['measured'] += measured(2.0, group='plan')['measured']
    assert mr.unusable_values(table(route('a', cost=cost), route('b', cost=cost))) == []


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
            'a date that is a word': (
                write_json(home / 'b3.json', table(registry='x')),
                b'registry',
            ),
            'a date in no calendar': (
                write_json(home / 'b7.json', table(registry='2027-02-30')),
                b'registry',
            ),
            'a missing file': (home / 'absent.json', b'absent.json'),
            'an id twice': (
                write_json(home / 'b5.json', table(route('a'), route('a'))),
                b'claude-code/acme/a@high',
            ),
        }
        repeated = home / 'b6.json'
        repeated.write_bytes(json.dumps(table()).encode().replace(b'{', b'{"registry": "x", ', 1))
        bad['a repeated key'] = (repeated, b'repeated')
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


# --- Asking in process: what `resolve` does with the bytes of its files. ---


def setup(file: dict | None, policy: str | None = None) -> mr.Setup:
    """The files as the shell would hand them over; no file means the factory table."""
    routes = None if file is None else json.dumps(file).encode('utf-8')
    return mr.load_setup(FACTORY, routes, None if policy is None else policy.encode('utf-8'))


def ask(asked: dict, file: dict | None, policy: str | None = None) -> dict:
    """The response, after the invariants every response keeps."""
    response = mr.answer(asked, setup(file, policy), NOW)
    if SCHEMA_VALID:
        assert SCHEMA_VALID['response'](response), f'not a valid response: {response}'
    codes = [w['code'] for w in response['warnings']]
    assert len(codes) == len(set(codes)), f'a warning twice: {codes}'
    listed_ = len(response['candidates']) + len(response['waiting'])
    assert (response['empty_reason'] is None) == bool(response['candidates']), response
    if response['effective_class'] is not None:
        held = len((file or FACTORY)['routes'])
        assert listed_ + sum(response['excluded'].values()) == held, 'a route is unaccounted for'
    return response


def models(response: dict) -> list[str]:
    return [c['model'] for c in response['candidates']]


CASES: list[dict] = []


def case(name: str, asked: dict, file: dict | None, policy: str | None = None, **expected):
    """One row of the decision table. What a row does not name is expected to be absent: no
    warning, no exclusion, nobody waiting, no empty reason."""
    CASES.append(
        {'name': name, 'asked': asked, 'file': file, 'policy': policy, 'expected': expected}
    )


EXPECTED_DEFAULTS = {'models': [], 'reason': None, 'excluded': {}, 'warnings': [], 'waiting': []}


def test_decision_table():
    for row in CASES:
        response = ask(row['asked'], row['file'], row['policy'])
        got = {
            'models': models(response),
            'reason': response['empty_reason'],
            'excluded': {k: n for k, n in response['excluded'].items() if n},
            'warnings': sorted(w['code'] for w in response['warnings']),
            'waiting': [w['route'].split('/')[2].split('@')[0] for w in response['waiting']],
            'cls': response['effective_class'],
            'basis': response['class_basis'],
            'detail': response.get('empty_detail'),
            'first_only': [c['model'] for c in response['candidates'] if c['first_attempt_only']],
            'second': [c['model'] for c in response['candidates'] if c.get('second_reader')],
        }
        for key, want in {**EXPECTED_DEFAULTS, **row['expected']}.items():
            assert got[key] == want, f'{row["name"]}: {key} is {got[key]!r}, expected {want!r}'


# One call per row, laid out by hand so that a row reads as a line of the rules table.
# fmt: off

# Step 1, reach.
case('1 another environment', request(environment='other'), table(route('a')),
     reason='no_route_in_reach', excluded={'reach': 1})
case('1 a harness the caller does not accept', request(harnesses=['opencode']), table(route('a')),
     reason='no_route_in_reach', excluded={'reach': 1})
case('1 an unreachable route leaves, the other stays', request(),
     table(route('a', reach={'status': 'unreachable'}), route('b')),
     models=['b'], excluded={'reach': 1})
case('1 a reach entry that expired yesterday', request(),
     table(route('a', reach={'expires': '2027-01-11'}), route('b')),
     models=['b'], excluded={'reach': 1})
case('1 a reach entry in its last day', request(),
     table(route('a', reach={'expires': '2027-01-12'})),
     models=['a'])
case('1 main session only, asked for a subagent', request(),
     table(route('a', main_session_only=True)), reason='no_route_in_reach', excluded={'reach': 1})
case('1 main session only, asked for the main session', request(launch='main_session'),
     table(route('a', main_session_only=True)), models=['a'])
case('1 a file with no route', request(), table(), reason='no_route_in_reach')

# Step 2, grants in force.
for status in ('candidate', 'failed', 'retired'):
    case(f'2 a grant {status} admits nothing', request(), table(route('a', grant(status=status))),
         reason='no_route_for_role_class', excluded={'role_class': 1})
LAPSED = grant(status='qualified', expires='2027-01-11')
for mode in ('defaults_only', 'warn', 'refuse'):
    case(f'2 a lapsed grant is dropped under {mode}', request(), table(route('a', LAPSED)),
         f'[stale_file]\nmode = "{mode}"\n', reason='no_route_for_role_class',
         detail={'cause': 'all_grants_expired'}, excluded={'expired': 1})
case('2 a grant in its last day', request(),
     table(route('a', grant(status='qualified', expires='2027-01-12'))), models=['a'])
case('2 one lapsed grant of two', request(), table(route('a', LAPSED, grant())), models=['a'])
case('2 a failed grant beside a lapsed one', request(),
     table(route('a', grant(status='failed'), LAPSED), route('b')),
     models=['b'], excluded={'expired': 1})
case('2 a lapsed default review warns and drops nothing', request(),
     table(route('a'), defaults_review_by='2027-01-11'),
     models=['a'], warnings=['defaults_review_due'])
case('2 the day of the default review', request(),
     table(route('a'), defaults_review_by='2027-01-12'), models=['a'])
TESTED = grant(status='qualified', expires='2027-03-01')
STALE = {'registry': '2026-12-12'}  # 31 days before the clock
case('2 thirty days is not stale', request(), table(route('a'), registry='2026-12-13'),
     models=['a'])
case('2 a stale file warns and drops nothing by default', request(),
     table(route('a', TESTED), route('b'), **STALE), models=['a', 'b'], warnings=['registry_stale'])
case('2 stale_file.after_days moves the limit', request(), table(route('a'), **STALE),
     '[stale_file]\nafter_days = 31\n', models=['a'])
case('2 stale under defaults_only', request(), table(route('a', TESTED), route('b'), **STALE),
     '[stale_file]\nmode = "defaults_only"\n',
     models=['b'], excluded={'stale': 1}, warnings=['registry_stale'])
case('2 stale under defaults_only, nothing left', request(), table(route('a', TESTED), **STALE),
     '[stale_file]\nmode = "defaults_only"\n',
     reason='registry_stale', excluded={'stale': 1}, warnings=['registry_stale'])
case('2 fresh under defaults_only', request(), table(route('a', TESTED)),
     '[stale_file]\nmode = "defaults_only"\n', models=['a'])
case('2 stale under refuse', request(),
     table(route('a'), route('b', LAPSED), route('c', reach={'status': 'unreachable'}), **STALE),
     '[stale_file]\nmode = "refuse"\n',
     reason='registry_stale', excluded={'reach': 1, 'stale': 2}, cls='bounded', basis='measure')
case('2 stale under refuse, nothing reached the step', request(harnesses=['x']),
     table(route('a'), **STALE), '[stale_file]\nmode = "refuse"\n',
     reason='no_route_in_reach', excluded={'reach': 1})
case('2 fresh under refuse', request(), table(route('a')), '[stale_file]\nmode = "refuse"\n',
     models=['a'])

# Step 3, data.
PUBLIC_ONLY = {'data': ['public']}
case('3 without the field the data is private', request(data=None),
     table(route('a', **PUBLIC_ONLY), route('b')),
     models=['b'], excluded={'data': 1}, warnings=['data_assumed_private'])
case('3 no route takes private data', request(data='private'), table(route('a', **PUBLIC_ONLY)),
     reason='no_route_for_data', excluded={'data': 1})
case('3 public data', request(data='public'), table(route('a', **PUBLIC_ONLY)), models=['a'])

# Step 4, the effective class.
THREE = [route('low', grant('enumerated')), route('mid'), route('top', grant('open'))]
def of(role='implement', cls='bounded', **measure):
    return {'role': role, 'class': cls, **measure}
case('4 the class asked or above', request(of(cls='enumerated')), table(*THREE),
     models=['low', 'mid', 'top'], cls='enumerated', basis='measure')
case('4 nothing below the class', request(), table(*THREE),
     models=['mid', 'top'], excluded={'role_class': 1}, cls='bounded', basis='measure')
case('4 no route at the class', request(of(cls='open')), table(route('a')),
     reason='no_route_for_role_class', excluded={'role_class': 1}, cls='open', basis='measure')
case('4 review of private, reversible work is bounded whatever the measure says',
     request(of('review', 'enumerated')), table(*THREE),
     models=['mid', 'top'], excluded={'role_class': 1}, cls='bounded', basis='review_stakes')
for stakes in ({'public': True}, {'reversible': False}):
    case(f'4 review is open when {stakes}', request(of('review', 'enumerated', **stakes)),
         table(*THREE), models=['top'], excluded={'role_class': 2}, cls='open',
         basis='review_stakes')
for role in ('fix', 'explore', 'write_public'):
    case(f'4 the shipped floor of {role}', request(of(role, 'enumerated')), table(*THREE),
         models=['mid', 'top'], excluded={'role_class': 1}, warnings=['class_raised'],
         cls='bounded', basis='floor')
    case(f'4 class_floor.{role} lowered', request(of(role, 'enumerated')), table(*THREE),
         f'[class_floor]\n{role} = "enumerated"\n', models=['low', 'mid', 'top'],
         cls='enumerated', basis='measure')
for role in ('implement', 'mechanical', 'plan'):
    case(f'4 no shipped floor for {role}', request(of(role, 'enumerated')), table(*THREE),
         models=['low', 'mid', 'top'], cls='enumerated')
for role in ('implement', 'mechanical', 'plan', 'review'):
    case(f'4 class_floor.{role} set', request(of(role)), table(*THREE),
         f'[class_floor]\n{role} = "open"\n', models=['top'], excluded={'role_class': 2},
         warnings=['class_raised'], cls='open', basis='floor')
case('4 a floor at the class changes nothing', request(of('fix')), table(*THREE),
     models=['mid', 'top'], excluded={'role_class': 1}, cls='bounded', basis='measure')
case('4 a repair has the floor of repairs', request(of(cls='enumerated', attempt='repair')),
     table(*THREE), models=['mid', 'top'], excluded={'role_class': 1},
     warnings=['class_raised'], cls='bounded', basis='floor')
case('4 class_floor.repair lowered', request(of(cls='enumerated', attempt='repair')),
     table(*THREE), '[class_floor]\nrepair = "enumerated"\n',
     models=['low', 'mid', 'top'], cls='enumerated', basis='measure')
case('4 the class is returned when the list emptied at step 1',
     request(of('explore', 'enumerated', judge='none'), harnesses=['x'], data=None),
     table(*THREE), reason='no_route_in_reach', excluded={'reach': 3},
     cls='bounded', basis='floor', warnings=['class_raised', 'data_assumed_private', 'no_judge'])

# Step 4, admission.
case('4 a grant for another role group', request(),
     table(route('a', grant(roles='review')), route('b', grant(roles='code_change'))),
     models=['b'], excluded={'role_class': 1})
for role, group in (('fix', 'code_change'), ('mechanical', 'code_change'), ('plan', 'plan'),
                    ('explore', 'explore'), ('write_public', 'write_public'),
                    ('review', 'review')):
    case(f'4 {role} takes the grants of {group}', request(of(role)),
         table(route('a', grant(roles=group))), models=['a'])
PROVISIONAL = grant(status='provisional')
case('4 a provisional grant is no full admission', request(), table(route('a', PROVISIONAL)),
     reason='no_route_for_role_class', excluded={'role_class': 1})

# Step 4, the gate exception.
GATED = {'judge': 'independent_gate'}
LOW = route('low', grant('enumerated'))
case('4 gated: one class below, for the first attempt', request(GATED), table(LOW, route('mid')),
     models=['mid', 'low'], first_only=['low'])
case('4 gated: a provisional grant at the class', request(GATED), table(route('a', PROVISIONAL)),
     models=['a'], first_only=['a'])
case('4 gated: a provisional grant above the class', request(GATED),
     table(route('a', grant('open', 'provisional'))), models=['a'], first_only=['a'])
case('4 gated: a provisional grant below the class', request(GATED),
     table(route('a', grant('enumerated', 'provisional'))),
     reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 gated: two classes below', request(of(cls='open', **GATED)), table(LOW),
     reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 gated: a full admission is not an exception', request(GATED),
     table(route('a', grant('enumerated'), grant('open'))), models=['a'], first_only=[])
for name, measure in (
    ('another judge', {'judge': 'agent_review'}),
    ('an error that is not reversible', {**GATED, 'reversible': False}),
    ('a repair', {**GATED, 'attempt': 'repair'}),
):
    case(f'4 no gate exception for {name}', request(measure), table(LOW),
         reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 a repair has no exception for a provisional grant', request({**GATED, 'attempt': 'repair'}),
     table(route('a', PROVISIONAL)), reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 a repair has no exception above its floor',
     request(of(cls='open', **GATED, attempt='repair')),
     table(route('mid')), reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 no judge', request({'judge': 'none'}), table(LOW, route('mid')), models=['mid'],
     excluded={'role_class': 1}, warnings=['no_judge'])
case('4 gate_exception.enabled off', request(GATED), table(LOW, route('a', PROVISIONAL)),
     '[gate_exception]\nenabled = false\n',
     reason='no_route_for_role_class', excluded={'role_class': 2})
case('4 gated: not below the floor of the role', request(of('fix', **GATED)), table(LOW),
     reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 gated: one below, above the floor', request(of('fix', 'open', **GATED)),
     table(route('mid')), models=['mid'], first_only=['mid'])
READING = grant(status='provisional', roles='review')
case('4 gated review: a provisional grant is not listed unless asked',
     request(of('review', **GATED)),
     table(route('a', READING)), reason='no_route_for_role_class', excluded={'role_class': 1})

# Step 4, the second reader.
SECOND = of('review', second_reader=True)
case('4 a second reader comes last', request(SECOND), table(route('a', READING), route('b')),
     models=['b', 'a'], second=['a'], first_only=['a'])
case('4 a second reader by a grant for every role', request(SECOND),
     table(route('a', PROVISIONAL)), models=['a'], second=['a'], first_only=['a'])
case('4 a second reader at bounded for work reviewed at open', request({**SECOND, 'public': True}),
     table(route('a', READING)), models=['a'], second=['a'], first_only=['a'])
case('4 no second reader below bounded', request(SECOND),
     table(route('a', grant('enumerated', 'provisional', 'review'))),
     reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 no second reader by a grant for code', request(SECOND),
     table(route('a', grant(status='provisional', roles='code_change'))),
     reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 a grant below the class is no second reader', request({**SECOND, 'public': True}),
     table(route('a')), reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 review.second_reader never', request(SECOND), table(route('a', READING)),
     '[review]\nsecond_reader = "never"\n',
     reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 no second reader in a repair', request({**SECOND, 'attempt': 'repair'}),
     table(route('a', READING)), reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 no second reader for another role', request(of('plan', second_reader=True)),
     table(route('a', PROVISIONAL)), reason='no_route_for_role_class', excluded={'role_class': 1})
case('4 a full admission is no second reader', request(SECOND),
     table(route('a', READING, grant())), models=['a'], second=[], first_only=[])

# Step 4, a caller's own escalation request.
def failed(name='mid', cls='bounded', **measure):
    return {'attempt': 'escalation', 'failed_route': f'claude-code/acme/{name}@high',
            'failed_class': cls, **measure}
case('4 an escalation goes one class up', request(failed('low', 'enumerated')), table(*THREE),
     models=['mid', 'top'], excluded={'role_class': 1}, cls='bounded', basis='measure')
case('4 an escalation raises the class', request(failed()), table(*THREE), models=['top'],
     excluded={'role_class': 2}, cls='open', basis='escalation')
case('4 a floor raised it first, the failed class last',
     request(failed(cls='bounded', **{'class': 'enumerated'})), table(*THREE), models=['top'],
     excluded={'role_class': 2}, cls='open', basis='escalation', warnings=['class_raised'])
case('4 nothing above open', request(failed('top', 'open')), table(*THREE),
     reason='escalation_exhausted', excluded={'role_class': 3})
SAME_KEY = route('twin', grant('open'), model_key='acme/mid')
case('4 the failed model leaves on every path', request(failed()), table(*THREE, SAME_KEY),
     models=['top'], excluded={'role_class': 3})
case('4 failed_model_key wins over the file', request(failed(failed_model_key='acme/top')),
     table(*THREE, SAME_KEY), models=['twin'], excluded={'role_class': 3})
case('4 a failed route nobody knows', request(failed('gone')), table(*THREE, SAME_KEY),
     models=['top', 'twin'], excluded={'role_class': 2}, warnings=['failed_route_unknown'])
case('4 a key makes an unknown route known', request(failed('gone', failed_model_key='acme/x')),
     table(*THREE), models=['top'], excluded={'role_class': 2})
case('4 no exception for an escalation', request(failed('x', failed_model_key='x', **GATED)),
     table(route('a'), route('b', grant('open', 'provisional'))),
     reason='no_route_for_role_class', excluded={'role_class': 2})

# Step 5, effort.
ECONOMY, CAREFUL = {'intent': 'economy'}, {'intent': 'careful'}
case('5 only the intent asked', request(), table(route('a', **CAREFUL), route('b')),
     models=['b'], excluded={'effort': 1})
case('5 the command does not substitute by itself', request(),
     table(route('a', **CAREFUL), route('b', **ECONOMY), route('c', **CAREFUL)),
     reason='no_route_for_effort', excluded={'effort': 3},
     detail={'available_intents': ['economy', 'careful']})
NEAREST = '[effort]\nfallback = "nearest"\n'
case('5 nearest to standard is careful', request(),
     table(route('a', **ECONOMY), route('b', **CAREFUL)), NEAREST,
     models=['b'], excluded={'effort': 1}, warnings=['effort_substituted'])
case('5 nearest to economy is standard', request({'effort': 'economy'}),
     table(route('a', **CAREFUL), route('b')), NEAREST,
     models=['b'], excluded={'effort': 1}, warnings=['effort_substituted'])
case('5 nearest to careful is standard', request({'effort': 'careful'}),
     table(route('a', **ECONOMY), route('b')), NEAREST,
     models=['b'], excluded={'effort': 1}, warnings=['effort_substituted'])
case('5 nearest substitutes nothing when the intent has a route', request(),
     table(route('a', **CAREFUL), route('b')), NEAREST, models=['b'], excluded={'effort': 1})

# Step 6, families.
OTHER = {'family': 'other'}
case('6 the request excludes', request(exclude_families=['fam']),
     table(route('a'), route('b', **OTHER)), models=['b'], excluded={'families': 1})
case('6 the policy excludes and the request adds', request(exclude_families=['fam']),
     table(route('a'), route('b', **OTHER), route('c', family='third')),
     '[families]\nexclude = ["other"]\n', models=['c'], excluded={'families': 2})
case('6 nothing but excluded families', request(exclude_families=['fam']), table(route('a')),
     reason='only_excluded_families', excluded={'families': 1})

case('6 no case and no surrounding space, in the request', request(exclude_families=[' FAM\t']),
     table(route('a'), route('b', **OTHER)), models=['b'], excluded={'families': 1})
case('6 no case and no surrounding space, in the policy', request(),
     table(route('a'), route('b', **OTHER)), '[families]\nexclude = ["Other "]\n',
     models=['a'], excluded={'families': 1})
case('6 no case and no surrounding space, in the file', request(exclude_families=['fam']),
     table(route('a', family=' Fam')), reason='only_excluded_families', excluded={'families': 1})
case('6 case is folded, not lowered', request(exclude_families=['STRASSE']),
     table(route('a', family='stra\u00dfe'), route('b')), models=['b'], excluded={'families': 1})
case('6 a name inside another is another family', request(exclude_families=['fa']),
     table(route('a')), models=['a'])

# The order of the steps: a route that fails two of them is counted at the first.
case('2 before 3: a lapsed grant on public data only', request(data='private'),
     table(route('a', LAPSED, **PUBLIC_ONLY), route('b')), models=['b'], excluded={'expired': 1})
case('3 before 4: public data only, below the class', request(data='private'),
     table(route('a', grant('enumerated'), **PUBLIC_ONLY), route('b')),
     models=['b'], excluded={'data': 1})
case('5 before 6: the intent had a route, whose family is excluded',
     request(exclude_families=['fam']), table(route('a'), route('b', **OTHER, **CAREFUL)), NEAREST,
     reason='only_excluded_families', excluded={'effort': 1, 'families': 1})
case('6 before 7: an excluded family above the ceiling', request(exclude_families=['other']),
     table(paid('p', usd=9.0, **OTHER), route('b')), models=['b'], excluded={'families': 1})

# Step 7, the subscription.
case('7 no headroom', request(subscription_headroom=False), table(route('a'), paid('p')),
     models=['p'], waiting=['a'], warnings=['subscription_waiting'])
case('7 no headroom and nothing else', request(of('plan'), subscription_headroom=False),
     table(route('a')), waiting=['a'], reason='subscription_exhausted')
case('7 waiting beats the ceiling as a reason', request(subscription_headroom=False, max_usd=0.5),
     table(route('a'), paid('p')), waiting=['a'], reason='subscription_exhausted',
     excluded={'ceiling': 1})
case('7 headroom taken for granted', request(subscription_headroom=None), table(route('a')),
     models=['a'], warnings=['headroom_assumed'])
case('7 headroom matters to no money route', request(subscription_headroom=None),
     table(paid('p')), models=['p'])
case('7 headroom.assume_when_absent off', request(subscription_headroom=None),
     table(route('a'), paid('p')), '[headroom]\nassume_when_absent = false\n',
     models=['p'], waiting=['a'], warnings=['subscription_waiting'])

# Step 7, money.
case('7 at the ceiling', request(max_usd=1.0), table(paid('p')), models=['p'])
case('7 above the request ceiling', request(max_usd=0.99), table(paid('p')),
     reason='above_ceiling', excluded={'ceiling': 1})
case('7 above the policy ceiling', request(max_usd=9), table(paid('p', usd=5.01)),
     reason='above_ceiling', excluded={'ceiling': 1})
case('7 ceilings.per_task_usd raised', request(), table(paid('p', usd=5.01)),
     '[ceilings]\nper_task_usd = 6\n', models=['p'])
case('7 what the task already spent', request(spent_usd=4.5), table(paid('p')),
     reason='above_ceiling', excluded={'ceiling': 1})
case('7 what the task spent leaves the request ceiling too', request(max_usd=2, spent_usd=1.5),
     table(paid('p')), reason='above_ceiling', excluded={'ceiling': 1})
case('7 the sums are decimal', request(spent_usd=4.9), table(paid('p', usd=0.1)), models=['p'])
case('7 what the day already spent', request(spent_today_usd=19.5), table(paid('p')),
     reason='above_ceiling', excluded={'ceiling': 1})
case('7 ceilings.per_day_usd raised', request(spent_today_usd=19.5), table(paid('p')),
     '[ceilings]\nper_day_usd = 21\n', models=['p'])
case('7 the day spend is unknown', request(spent_today_usd=None), table(paid('p')),
     models=['p'], warnings=['daily_spend_unknown'])
case('7 the day spend matters to no subscription route', request(spent_today_usd=None),
     table(route('a')), models=['a'])
case('7 unknown cost warns', request(max_usd=0.01), table(paid('p', usd=None)),
     models=['p'], warnings=['cost_unknown'])
case('7 order.unknown_cost exclude', request(), table(paid('p', usd=None), route('a')),
     '[order]\nunknown_cost = "exclude"\n', models=['a'], excluded={'ceiling': 1})
case('7 unknown cost when the day ceiling is spent', request(spent_today_usd=20),
     table(paid('p', usd=None), route('a')), models=['a'], excluded={'ceiling': 1})
case('7 a ceiling of zero buys nothing', request(max_usd=0), table(paid('p', usd=0)),
     reason='above_ceiling', excluded={'ceiling': 1})
case('7 a cost of another class is no cost', request(),
     table(paid('p', cost=measured(9.0, cls='open'))), models=['p'], warnings=['cost_unknown'])
case('7 a cost of another role group is no cost', request(),
     table(paid('p', cost=measured(9.0, group='plan'))), models=['p'], warnings=['cost_unknown'])
case('7 the list price is never the ceiling', request(max_usd=1),
     table(paid('p', cost=listed(99.0))), models=['p'], warnings=['cost_unknown'])

# Step 7, the order. The names run against the order wanted, so the last part cannot give it.
case('order 2 an avoided family is last, on the subscription too',
     request(avoid_families=['fam']), table(route('a'), paid('p', **OTHER)), models=['p', 'a'])
case('order 2 families.avoid', request(), table(route('a'), paid('p', **OTHER)),
     '[families]\navoid = ["fam"]\n', models=['p', 'a'])
case('order 2 avoided without case or surrounding space, in the request',
     request(avoid_families=['Fam ']), table(route('a'), paid('p', **OTHER)), models=['p', 'a'])
case('order 2 avoided without case or surrounding space, in the policy and the file', request(),
     table(route('a', family=' fam'), paid('p', **OTHER)), '[families]\navoid = ["FAM"]\n',
     models=['p', 'a'])
case('order 1 a second reader after an avoided family', request(SECOND, avoid_families=['fam']),
     table(route('a'), route('b', READING, **OTHER)),
     models=['a', 'b'], second=['b'], first_only=['b'])
case('order 1 a second reader after the others, on the other currency',
     request(SECOND), table(route('a', READING), paid('p', grant(status='qualified'), usd=None)),
     models=['p', 'a'], second=['a'], first_only=['a'], warnings=['cost_unknown'])
case('order 3 the subscription first', request(), table(paid('a'), route('b')), models=['b', 'a'])
case('order 3 order.subscription_first off', request(), table(route('a'), paid('b')),
     '[order]\nsubscription_first = false\n', models=['b', 'a'])
case('order 4 the exception after, in the same currency', request(GATED),
     table(LOW, route('mid'), paid('p')), models=['mid', 'low', 'p'], first_only=['low'])
case('order 4 gate_exception.order first', request(GATED), table(LOW, route('mid')),
     '[gate_exception]\norder = "first"\n', models=['low', 'mid'], first_only=['low'])
case('order 5 the lowest class first', request(), table(route('a', grant('open')), route('b')),
     models=['b', 'a'])
case('order 6 the measured cost', request(), table(paid('a', usd=2.0), paid('b', usd=1.5)),
     models=['b', 'a'])
case('order 6 no measured cost after one', request(), table(paid('a', usd=None), paid('b')),
     models=['b', 'a'], warnings=['cost_unknown'])
case('order 6 the list price of output', request(),
     table(route('a', cost=listed(20)), route('b', cost=listed(3))), models=['b', 'a'])
case('order 6 no list price last', request(), table(route('a'), route('b', cost=listed(3))),
     models=['b', 'a'])
case('order 6 the list price of input', request(),
     table(route('a', cost=listed(3, 2)), route('b', cost=listed(3, 1))), models=['b', 'a'])
case('order 6 a measured cost of a subscription route orders nothing', request(),
     table(route('a', cost=measured(9.0)), route('b', cost=measured(1.0))), models=['a', 'b'])
def costs(usd: float, output: float) -> dict:
    return {**measured(usd), 'list_usd_per_mtok': listed(output)['list_usd_per_mtok']}
case('order 5 before 6: the class before the cost', request(),
     table(paid('a', grant('open', 'qualified'), usd=1.0), paid('b', usd=2.0)), models=['b', 'a'])
case('order 6 the measured cost before the list price', request(),
     table(paid('a', cost=costs(2.0, 1)), paid('b', cost=costs(1.0, 20))), models=['b', 'a'])
case('order 6 the price of output before that of input', request(),
     table(route('a', cost=listed(20, 1)), route('b', cost=listed(3, 9))), models=['b', 'a'])
case('order 7 the identifier by code point', request(), table(route('a'), route('B')),
     models=['B', 'a'])

# The factory table.
case('factory: any environment, never stale', request(environment='elsewhere'), None,
     models=['claude-sonnet-5-6', 'claude-opus-5-6'], warnings=['factory_table'],
     excluded={'reach': 3, 'role_class': 3, 'effort': 4})
case('factory: the main session at open lists the lower price first',
     request(of(cls='open'), launch='main_session'), None,
     models=['claude-opus-5-6', 'claude-fable-5-2'], warnings=['factory_table'],
     excluded={'role_class': 6, 'effort': 4})
# fmt: on


# --- What a candidate says. ---


def only(response: dict) -> dict:
    assert len(response['candidates']) == 1, models(response)
    return response['candidates'][0]


def test_a_candidate_carries_the_route_and_the_grant_that_counts():
    entry = paid('p', endpoint='edge', usd=1.1)
    assert only(ask(request(), table(entry))) == {
        'route': entry['id'],
        'harness': 'claude-code',
        'provider': 'acme',
        'endpoint': 'edge',
        'model': 'p',
        'launch_model': 'p',
        'model_key': 'acme/p',
        'family': 'fam',
        'effort': 'high',
        'status': 'qualified',
        'basis': 'qualification',
        'class': 'bounded',
        'currency': 'usd',
        'expected_cost_usd': 1.1,
        'cost_basis': 'measured',
        'first_attempt_only': False,
        'reason': 'qualified for code change, within the ceiling',
        'escalation': {'route': None, 'empty_reason': 'no_route_for_role_class'},
    }


def test_the_cost_a_candidate_states():
    for entry, cost, basis in (
        (route('a', cost=measured(3.0)), None, 'subscription'),
        (paid('p', usd=2.5), 2.5, 'measured'),
        (paid('p', usd=None, cost=listed(5.0)), None, 'unknown'),
    ):
        got = only(ask(request(), table(entry)))
        assert (got['expected_cost_usd'], got['cost_basis']) == (cost, basis), got


def test_which_grant_counts():
    """The first of: full before exception, exact group before `*`, lowest class, then
    qualified before inherited before provisional."""
    code = 'code_change'
    for name, measure, grants, want in (
        (
            'a full admission before an exception',
            GATED,
            [grant('bounded', 'provisional', code), grant('open', 'inherited')],
            ('open', 'inherited', 'operating_default'),
        ),
        (
            'the exact group before every role',
            {},
            [grant('bounded', 'qualified'), grant('open', 'inherited', code)],
            ('open', 'inherited', 'operating_default'),
        ),
        (
            'the lowest class',
            {},
            [grant('open', 'qualified'), grant('bounded', 'inherited')],
            ('bounded', 'inherited', 'operating_default'),
        ),
        (
            'qualified before inherited',
            {},
            [grant('bounded', 'inherited'), grant('bounded', 'qualified')],
            ('bounded', 'qualified', 'qualification'),
        ),
        (
            'inherited before provisional',
            of(cls='open', **GATED),
            [grant('open', 'provisional'), grant('bounded', 'inherited')],
            ('bounded', 'inherited', 'operating_default'),
        ),
    ):
        for order in (grants, grants[::-1]):
            got = only(ask(request(measure), table(route('a', *order))))
            assert (got['class'], got['status'], got['basis']) == want, f'{name}: {got}'


def test_reasons_say_how_a_route_was_admitted():
    for asked, entry, want in (
        (request(), route('a'), 'operating default at the class asked'),
        (request(), route('a', grant('open')), 'operating default above the class asked'),
        (
            request(of('fix', 'enumerated')),
            route('a'),
            'operating default at the class required',
        ),
        (
            request(GATED),
            LOW,
            'one class below, first attempt under an independent gate',
        ),
        (
            request(GATED),
            route('a', PROVISIONAL),
            'provisional, first attempt under an independent gate',
        ),
        (request(SECOND), route('a', READING), 'provisional, as a second reader only'),
        (request(), paid('p', usd=None), 'qualified for code change, cost unknown'),
        (
            request(),
            route('a', grant('open', 'qualified')),
            'qualified for code change above the class asked',
        ),
    ):
        got = only(ask(asked, table(entry)))['reason']
        assert got == want, f'{got!r} != {want!r}'


def test_an_avoided_candidate_says_so():
    response = ask(request(avoid_families=['fam']), table(route('a'), route('b', **OTHER)))
    assert [c.get('avoided') for c in response['candidates']] == [None, True]


def test_warnings_carry_their_detail():
    def detail(code, *args):
        return next(w for w in ask(*args)['warnings'] if w['code'] == code).get('detail')

    stale = table(route('a'), **STALE)
    assert detail('registry_stale', request(), stale) == {'age_days': 31}
    assert detail('effort_substituted', request(), table(route('a', **CAREFUL)), NEAREST) == {
        'asked': 'standard',
        'used': 'careful',
    }
    raised = request(of('fix', 'enumerated'))
    assert detail('class_raised', raised, table(route('a'))) == {
        'from': 'enumerated',
        'to': 'bounded',
    }
    unknown = table(paid('p', usd=None))
    assert detail('cost_unknown', request(), unknown) == {'routes': ['claude-code/acme/p@high']}


# --- The escalation of each candidate. ---


def escalations(response: dict) -> dict:
    return {
        c['model']: c['escalation']['route'] or c['escalation']['empty_reason']
        for c in response['candidates']
    }


MID, TOP = 'claude-code/acme/mid@high', 'claude-code/acme/top@high'


def test_an_escalation_is_one_class_above_the_candidate():
    response = ask(request(of(cls='enumerated')), table(*THREE))
    assert escalations(response) == {'low': MID, 'mid': TOP, 'top': 'open_class'}
    assert response['candidates'][0]['escalation'] == {
        'route': MID,
        'status': 'inherited',
        'class': 'bounded',
        'currency': 'subscription',
    }


def test_an_escalation_applies_every_step_again():
    top = grant('open')
    dear = {'currency': 'usd', 'cost': measured(9.0, 'open')}
    for name, asked, others, want in (
        ('reach', request(), [route('top', top, reach={'status': 'unreachable'})], 'role_class'),
        ('grants', request(), [route('top', {**top, 'expires': '2027-01-11'})], 'role_class'),
        ('data', request(data='private'), [route('top', top, data=['public'])], 'role_class'),
        ('effort', request(), [route('top', top, **CAREFUL)], 'effort'),
        ('families', request(exclude_families=['other']), [route('top', top, **OTHER)], 'families'),
        ('ceiling', request(), [route('top', top, **dear)], 'ceiling'),
        ('the failed model', request(), [route('top', top, model_key='acme/mid')], 'role_class'),
        (
            'an exception',
            request(GATED),
            [route('top', grant('open', 'provisional'))],
            'role_class',
        ),
        ('nothing', request(), [route('top', top)], TOP),
    ):
        reasons = {
            'role_class': 'no_route_for_role_class',
            'effort': 'no_route_for_effort',
            'families': 'only_excluded_families',
            'ceiling': 'above_ceiling',
        }
        got = escalations(ask(asked, table(route('mid'), *others)))['mid']
        assert got == reasons.get(want, want), f'{name}: {got}'
    waiting = ask(
        request(subscription_headroom=False), table(paid('mid'), route('top', grant('open')))
    )
    assert escalations(waiting) == {'mid': 'subscription_exhausted'}


def test_an_escalation_adds_nothing_to_the_response():
    """The inner run raises the class, waits for nobody's headroom and lists a money route."""
    asked = request(subscription_headroom=None, spent_today_usd=None)
    top = route('top', grant('open'), currency='usd', **CAREFUL)
    response = ask(asked, table(route('mid'), top), NEAREST)
    assert response['candidates'][0]['escalation']['route'] == TOP
    assert [w['code'] for w in response['warnings']] == ['headroom_assumed']
    assert (response['effective_class'], response['class_basis']) == ('bounded', 'measure')
    assert response['excluded']['effort'] == 1 and sum(response['excluded'].values()) == 1


def test_a_callers_escalation_request_gets_the_same_route():
    file = table(*THREE, paid('p'), route('z', grant('open'), cost=listed(1.0)))
    first = ask(request(GATED), file)
    for candidate in first['candidates']:
        own = failed(
            cls=candidate['class'],
            failed_route=candidate['route'],
            failed_model_key=candidate['model_key'],
        )
        asked = {**request(GATED), 'measure': {**request(GATED)['measure'], **own}}
        again = ask(asked, file)
        if candidate['class'] == 'open':
            assert again['empty_reason'] == 'escalation_exhausted'
        else:
            assert again['candidates'][0]['route'] == candidate['escalation']['route']
            assert set(escalations(again).values()) == {'already_escalated'}


def test_the_escalation_of_a_second_reader_is_a_full_admission():
    file = table(
        route('a', READING), route('b', grant('open', 'provisional')), route('top', grant('open'))
    )
    response = ask(request(SECOND), file)
    assert escalations(response) == {'top': 'open_class', 'a': TOP, 'b': 'open_class'}
    asked = request({**SECOND, **failed('a')})
    assert models(ask(asked, file)) == ['top']


def test_escalation_max_zero():
    response = ask(request(), table(*THREE), '[escalation]\nmax = 0\n')
    assert escalations(response) == {'mid': 'already_escalated', 'top': 'already_escalated'}


# --- Step 0, the policy layers and the identifiers. ---


def test_a_request_refused_at_step_0():
    good = table(route('a'))
    odd = {'measure': 'none', 'note': 'na\u00efve'}
    contradiction = request({'answers': {'open_decision': True, 'itemised': False}})
    newer = table(route('a'), schema='model-routes.file/2')
    for name, asked, file, policy, reason, detail in (
        ('a broken request', odd, good, None, 'incomplete_measure', {}),
        ('no request', {}, None, None, 'incomplete_measure', {}),
        ('answers against the class', contradiction, good, None, 'incomplete_measure', {}),
        ('another version', request(), newer, None, 'unknown_file_version', {'file': 'routes'}),
        ('a broken file', request(), table(1), None, 'invalid_file', {'file': 'routes'}),
        (
            'a file whose date is a word',
            request(),
            table(route('a'), registry='soon'),
            None,
            'invalid_file',
            {'file': 'routes'},
        ),
        (
            'a file whose date is no day of the calendar',
            request(),
            table(route('a'), registry='2027-02-30'),
            None,
            'invalid_file',
            {'file': 'routes'},
        ),
        (
            'an id twice in the file',
            request(),
            table(route('a'), route('a')),
            None,
            'invalid_file',
            {'file': 'routes'},
        ),
        (
            'a measured cost twice in the file',
            request(max_usd=1),
            table(
                paid(
                    'p',
                    cost={
                        'list_usd_per_mtok': None,
                        'measured': measured(1.0)['measured'] + measured(9.0)['measured'],
                    },
                )
            ),
            None,
            'invalid_file',
            {'file': 'routes'},
        ),
        (
            'an unknown policy key in the file',
            request(),
            table(route('a'), policy={'speed': {}}),
            None,
            'invalid_file',
            {'file': 'routes'},
        ),
        (
            'an unknown policy key',
            request(),
            good,
            '[ceilings]\nper_week_usd = 1\n',
            'invalid_file',
            {'file': 'policy'},
        ),
        ('no TOML', request(), good, '[', 'invalid_file', {'file': 'policy'}),
        ('the request is judged first', odd, newer, '[', 'incomplete_measure', {}),
    ):
        response = ask(asked, file, policy)
        assert response['empty_reason'] == reason, f'{name}: {response["empty_reason"]}'
        found = response['empty_detail']
        assert found.items() >= detail.items() and found['message'], f'{name}: {found}'
        assert response['request'] == asked, f'{name}: the input is not echoed as received'
        assert response['candidates'] == response['waiting'] == response['warnings'] == [], name
        assert response['effective_class'] is None and response['class_basis'] is None, name
        assert set(response['excluded'].values()) == {0}, name
    long = ask({}, good)['empty_detail']['message']
    assert 'measure: missing' in long and 'context: missing' in long, long


def test_answers_that_agree_with_the_class():
    for open_decision, itemised, cls in (
        (True, True, 'open'),
        (True, False, 'open'),
        (False, True, 'enumerated'),
        (False, False, 'bounded'),
    ):
        answers = {'open_decision': open_decision, 'itemised': itemised}
        for asked in CLASSES:
            got = ask(request(of(cls=asked, answers=answers)), table(*THREE))['empty_reason']
            want = None if asked == cls else 'incomplete_measure'
            assert got == want, f'{answers} with {asked}: {got}'


def test_the_request_is_echoed_with_its_defaults():
    asked = request(max_usd=5.0)
    response = ask(asked, table(route('a')))
    filled = {'launch': 'subagent', 'exclude_families': [], 'avoid_families': [], 'spent_usd': 0}
    assert response['request'] == {
        'measure': asked['measure'],
        'context': {**filled, **asked['context']},
    }
    spelled = {**asked, 'context': {**filled, **asked['context']}}
    assert ask(spelled, table(route('a'))) == response, 'a default spelled out changed the answer'


def test_provenance_names_the_file_the_rules_and_the_policy():
    got = ask(request(), table(route('a')))['provenance']
    shipped = got['policy_digest']
    compact = json.dumps(FACTORY['policy'], sort_keys=True, separators=(',', ':'))
    assert shipped == 'sha256:' + hashlib.sha256(compact.encode()).hexdigest()
    assert got == {
        'registry': '2027-01-10',
        'source_commit': 'abc1234',
        'rules': 'v1',
        'file_schema': 'model-routes.file/1',
        'policy_digest': shipped,
    }
    none = {'registry': None, 'source_commit': None, 'file_schema': None}
    assert ask(request(), None)['provenance'] == {**got, **none}
    broken = ask(request(), table(route('a'), policy={'escalation': {'max': 0}}), '[')
    assert broken['provenance'] == got, 'a broken policy file leaves the shipped defaults'
    assert ask(request(), table(1))['provenance'] == {**got, **none}


def test_policy_layers_merge_by_key():
    """The local file wins over the block of the routes file, which wins over the shipped
    defaults, key by key: a layer that sets one key of a table leaves the others."""
    block = {'ceilings': {'per_task_usd': 1.0}, 'families': {'avoid': ['fam'], 'exclude': ['x']}}
    local = '[ceilings]\nper_task_usd = 2.0\n[families]\nexclude = []\n'
    merged = setup(table(policy=block), local).policy
    assert merged['ceilings'] == {'per_task_usd': 2.0, 'per_day_usd': 20.0}
    assert merged['families'] == {'exclude': [], 'avoid': ['fam']}
    assert merged['stale_file'] == {'after_days': 30, 'mode': 'warn'}
    assert setup(None).policy == FACTORY['policy']
    assert setup(None, local).policy['ceilings']['per_task_usd'] == 2.0, 'no registry needed'


def test_the_request_only_tightens():
    policy = '[ceilings]\nper_task_usd = 1\n[families]\nexclude = ["fam"]\navoid = ["other"]\n'
    file = table(
        route('a'),
        paid('p', usd=1.5, family='third'),
        route('b', **OTHER),
        route('c', family='third'),
    )
    asked = request(max_usd=50, exclude_families=[], avoid_families=[])
    response = ask(asked, file, policy)
    assert models(response) == ['c', 'b'], models(response)
    assert response['excluded']['families'] == 1 and response['excluded']['ceiling'] == 1


def test_prediction_id():
    asked, file = request(), table(route('a'))
    response = ask(asked, file)

    def expected(response):
        digested = {
            'policy_digest': response['provenance']['policy_digest'],
            'registry': response['provenance']['registry'],
            'request': response['request'],
            'rules': 'v1',
            'source_commit': response['provenance']['source_commit'],
        }
        text = json.dumps(digested, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        return 'p-' + hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]

    base = response['prediction_id']
    assert base == expected(response)
    later = datetime(2027, 1, 13, tzinfo=timezone.utc)
    again = mr.answer(asked, setup(file), later)
    assert again['prediction_id'] == base and again['resolved_at'] == '2027-01-13T00:00:00Z'
    for name, other in (
        ('the request', ask(request(task_ref='s/1'), file)),
        ('the registry date', ask(asked, {**file, 'registry': '2027-01-11'})),
        ('the commit', ask(asked, {**file, 'source_commit': 'def'})),
        ('the policy', ask(asked, file, '[escalation]\nmax = 0\n')),
        ('no file', ask(asked, None)),
        ('text beyond ASCII', ask(request(avoid_families=['na\u00efve']), file)),
        ('a refused request', ask({'b': 1, 'a': '\u00e3'}, file)),
    ):
        assert other['prediction_id'] == expected(other) != base, name


def test_the_table_covers_the_closed_lists_and_the_policy_keys():
    """A warning, an empty reason or a policy key that `resolve` reads has a row above, or is
    named here with the test that holds it."""
    elsewhere = {
        'incomplete_measure',
        'unknown_file_version',
        'invalid_file',  # refused at step 0
    }
    reasons = {row['expected'].get('reason') for row in CASES} - {None}
    assert reasons | elsewhere == set(mr.EMPTY_REASONS), 'an empty reason has no case'
    warned = {code for row in CASES for code in row['expected'].get('warnings', [])}
    assert warned == set(mr.WARNINGS), set(mr.WARNINGS) ^ warned
    properties = CONTRACTS['model-routes.response/1']['properties']
    codes = properties['warnings']['items']['properties']['code']['enum']
    assert set(codes) == set(mr.WARNINGS), set(codes) ^ set(mr.WARNINGS)
    assert set(properties['empty_reason']['enum']) - {None} == set(mr.EMPTY_REASONS)
    set_by_a_row = {
        (name, key)
        for row in CASES
        if row['policy']
        for name, keys in tomllib.loads(row['policy']).items()
        for key in keys
    }
    read = {(t, k) for t, keys in FACTORY['policy'].items() for k in keys}
    read |= {('class_floor', role) for role in ('implement', 'mechanical', 'plan', 'review')}
    not_resolve = {('verify', 'max_list_age_days')} | {
        ('hook', key) for key in FACTORY['policy']['hook']
    }
    other_tests = {('escalation', 'max')}  # test_escalation_max_zero
    missing = read - not_resolve - other_tests - set_by_a_row
    assert not missing, f'policy keys with no case: {sorted(missing)}'


# --- The command: streams, exit codes, golden bytes. ---

GOLDEN = SCRIPTS / 'fixtures' / 'golden'


def inside(*args: str, stdin: bytes = b'', env: dict | None = None) -> tuple[int, bytes, bytes]:
    """`main` in this process, with its streams and every variable it reads replaced. The state
    folder is a temporary one unless `env` names it: no test writes to the user's ledger."""
    streams = {name: io.TextIOWrapper(io.BytesIO(), encoding='cp1252') for name in ('out', 'err')}
    clean = {k: v for k, v in os.environ.items() if not k.startswith(('MODEL_ROUTES_', 'XDG_'))}
    saved = sys.stdin, sys.stdout, sys.stderr
    sys.stdin = io.TextIOWrapper(io.BytesIO(stdin), encoding='cp1252')
    sys.stdout, sys.stderr = streams['out'], streams['err']
    try:
        with tempfile.TemporaryDirectory(prefix='model routes ') as state:
            given = {**clean, 'MODEL_ROUTES_STATE': state, **(env or {})}
            with mock.patch.dict(os.environ, given, clear=True):
                code = mr.main(list(args))
    except SystemExit as leaving:
        code = leaving.code
    finally:
        sys.stdin, sys.stdout, sys.stderr = saved
    for stream in streams.values():
        stream.flush()
    return code, streams['out'].buffer.getvalue(), streams['err'].buffer.getvalue()


def test_golden_responses_are_the_same_bytes_everywhere():
    """`<case>.request.json`, with `<case>.routes.json` and `<case>.policy.toml` when the case
    has them, gives `<case>.response.json` to the byte."""
    cases = sorted(p.name.removesuffix('.request.json') for p in GOLDEN.glob('*.request.json'))
    assert len(cases) >= 4, cases
    for name in cases:
        env = {
            'MODEL_ROUTES_FILE': str(GOLDEN / f'{name}.routes.json'),
            'MODEL_ROUTES_POLICY': str(GOLDEN / f'{name}.policy.toml'),
        }
        asked = GOLDEN / f'{name}.request.json'
        code, out, _ = inside('resolve', '--request', str(asked), '--now', NOW_TEXT, env=env)
        want = (GOLDEN / f'{name}.response.json').read_bytes()
        assert code == 0, f'{name}: exit {code}'
        assert out == want, f'{name}: the bytes differ from the golden response'


def test_the_example_of_the_contract():
    """The documented response, but for the digests, which are invented there."""
    example = json.loads(
        (SCRIPTS / 'fixtures' / 'model-routes-response.json').read_text(encoding='utf-8')
    )
    got = json.loads((GOLDEN / 'example.response.json').read_text(encoding='utf-8'))
    for response in (example, got):
        del response['prediction_id'], response['provenance']['policy_digest']
    assert got == example


def test_the_command_as_a_process():
    """One real run: standard input to bytes on standard output, files under a home folder
    with a space in its name, text beyond ASCII, no carriage return and no mark."""
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        home = Path(tmp) / 'a home'
        asked = request(avoid_families=['na\u00efve'])
        write_json(
            home / '.config' / 'model-routes' / 'routes.json',
            table(*THREE),
        )
        (home / '.config' / 'model-routes' / 'policy.toml').write_bytes(b'[escalation]\nmax = 0\n')
        stdin = json.dumps(asked, ensure_ascii=False).encode('utf-8')
        done = run('resolve', '--now', NOW_TEXT, '--no-record', stdin=stdin, home=home)
        assert done.returncode == 0 and done.stderr == b'', done
        response = json.loads(done.stdout)
        text = json.dumps(response, sort_keys=True, indent=2, ensure_ascii=False) + '\n'
        assert done.stdout == text.encode('utf-8'), done.stdout[:80]
        assert 'na\u00efve'.encode() in done.stdout
        assert escalations(response) == {'mid': 'already_escalated', 'top': 'already_escalated'}


def test_exit_codes_of_resolve():
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        absent = str(Path(tmp) / 'absent')
        env = {'MODEL_ROUTES_FILE': absent, 'MODEL_ROUTES_POLICY': absent}
        good = json.dumps(request()).encode('utf-8')
        code, out, _ = inside('resolve', stdin=good, env=env)
        stamp = json.loads(out)['resolved_at']
        assert code == 0 and abs(mr.parse_now(stamp) - datetime.now(timezone.utc)).days == 0
        code, out, _ = inside('resolve', '--request', '-', stdin=b'{}', env=env)
        assert code == 0 and json.loads(out)['empty_reason'] == 'incomplete_measure'
        for name, args, stdin in (
            ('no JSON', [], b'measure'),
            ('no input', [], b''),
            ('a list', [], b'[]'),
            ('a string', [], b'"x"'),
            ('NaN', [], b'{"a": NaN}'),
            ('data said twice', [], good.replace(b'"data"', b'"data": "private", "data"')),
            (
                'a ceiling said twice',
                [],
                good.replace(b'"data"', b'"max_usd": 1, "max_usd": 9, "data"'),
            ),
            ('a number out of range', [], b'{"a": 1e999}'),
            ('a byte-order mark', [], b'\xef\xbb\xbf{}'),
            ('Latin-1', [], b'{"a": "\xe3"}'),
            ('half a surrogate pair', [], b'{"a": "\\ud800"}'),
            ('a request file that is absent', ['--request', absent], good),
            ('an absent file with a name beyond ASCII', ['--request', absent + '\u00e9'], good),
            ('a clock in another form', ['--now', '2027-01-12'], good),
            ('a clock that is no time', ['--now', '2027-02-30T00:00:00Z'], good),
            ('an unknown option', ['--fast'], good),
        ):
            code, out, err = inside('resolve', *args, stdin=stdin, env=env)
            assert (code, out) == (2, b'') and err and err.isascii(), f'{name}: {code} {out} {err}'
        assert inside(env=env)[0] == 2, 'no subcommand'
        with mock.patch.object(mr, 'answer', side_effect=KeyError('boom')):
            code, out, err = inside('resolve', stdin=good, env=env)
        assert (code, out) == (1, b'') and b'boom' in err, f'{code} {out} {err}'


def test_a_named_file_that_is_absent_is_said_on_standard_error():
    """The answer is that of no file at all; the caller who named one is told."""
    good = json.dumps(request()).encode('utf-8')
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        here = {'XDG_CONFIG_HOME': tmp}
        quiet = inside('resolve', '--now', NOW_TEXT, stdin=good, env=here)
        assert quiet[0] == 0 and quiet[2] == b'', f'nothing was named: {quiet[2]}'
        for variable, needle in (
            ('MODEL_ROUTES_POLICY', b'no machine-local policy applies'),
            ('MODEL_ROUTES_FILE', b'the factory table answers'),
        ):
            env = {**here, variable: str(Path(tmp) / 'gone.file')}
            code, out, err = inside('resolve', '--now', NOW_TEXT, stdin=good, env=env)
            assert (code, out) == quiet[:2], f'{variable} changed the answer'
            assert err.count(b'\n') == 1 and needle in err and b'gone.file' in err, (
                f'{variable}: {err}'
            )


def test_family_names_are_echoed_as_written():
    asked = request(exclude_families=[' X '], avoid_families=['FAM'])
    response = ask(asked, table(route('a', family=' Fam')))
    assert only(response)['family'] == ' Fam' and only(response)['avoided'] is True
    assert response['request']['context']['exclude_families'] == [' X ']
    assert response['request']['context']['avoid_families'] == ['FAM']


def test_an_excluded_name_that_matches_no_family_is_said_on_standard_error():
    names = ['fam', ' Opnai', 'opnai', 'caf\u00e9']
    given = json.dumps(request(exclude_families=names, avoid_families=['nobody'])).encode()
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        here = {'XDG_CONFIG_HOME': tmp}
        code, out, err = inside('resolve', '--now', NOW_TEXT, stdin=given, env=here)
        assert (code, err) == (0, b''), f'the factory table has nothing to match: {err}'
        folder = Path(tmp) / 'model-routes'
        write_json(folder / 'routes.json', table(route('a'), route('b', **OTHER)))
        (folder / 'policy.toml').write_bytes(b'[families]\nexclude = ["OTHER", "Zeta"]\n')
        code, out, err = inside('resolve', '--now', NOW_TEXT, stdin=given, env=here)
        assert code == 0 and json.loads(out)['empty_reason'] == 'only_excluded_families', out
        assert json.loads(out)['warnings'] == [], 'a code was added to the closed list'
        lines = err.decode('ascii').splitlines()
        assert len(lines) == 3, f'one line for each of Opnai, caf\u00e9 and Zeta: {lines}'
        for line, name in zip(lines, ("' Opnai'", "'caf\\xe9'", "'Zeta'"), strict=True):
            assert name in line and 'no family of the routes file' in line, line
        broken = json.dumps(request(exclude_families='x')).encode()
        code, out, err = inside('resolve', '--now', NOW_TEXT, stdin=broken, env=here)
        assert (code, err) == (0, b''), f'a refused request excludes nothing: {code} {err}'


def test_an_unknown_home_folder_is_an_absent_file():
    good = json.dumps(request()).encode('utf-8')
    unknown = mock.patch.object(mr.Path, 'home', side_effect=RuntimeError('no home'))
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp, unknown:
        code, out, err = inside('resolve', stdin=good)
        assert code == 0, f'{code} {err}'
        assert [w['code'] for w in json.loads(out)['warnings']] == ['factory_table']
        lines = err.decode('ascii').splitlines()
        assert len(lines) == 2 and all('home folder' in line for line in lines), lines
        assert 'factory table' in lines[0] and 'machine-local policy' in lines[1], lines
        named = write_json(Path(tmp) / 'routes.json', table(route('a')))
        code, out, err = inside('resolve', stdin=good, env={'MODEL_ROUTES_FILE': str(named)})
        assert code == 0 and models(json.loads(out)) == ['a'], f'{code} {err}'
        assert err.count(b'\n') == 1 and b'machine-local policy' in err, err
        code, out, err = inside('check')
        assert (code, out) == (1, b'') and b'home folder' in err and b'internal' not in err, err


def test_a_refused_file_says_why():
    """The text of the exception, in the response and on standard error, and no path."""
    good = json.dumps(request()).encode('utf-8')
    routes = json.dumps(table(route('a'))).encode('utf-8')
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        folder = Path(tmp) / 'model-routes'
        folder.mkdir()
        for name, data, needle in (
            ('routes.json', b'\xef\xbb\xbf' + routes, 'BOM'),
            ('routes.json', b'{\n"a": }', 'line 2'),
            ('routes.json', b'{"a": "\xe3"}', '0xe3'),
            ('policy.toml', b'[order]\nunknown_cost\n', 'line 2'),
            ('policy.toml', '[order]\n\u00e9 = 1\n'.encode(), 'line 2'),
            ('policy.toml', b'a = ' + b'[' * 100_000, 'nested too deeply'),
        ):
            (folder / name).write_bytes(data)
            code, out, err = inside('resolve', stdin=good, env={'XDG_CONFIG_HOME': tmp})
            (folder / name).unlink()
            response = json.loads(out)
            assert code == 0 and response['empty_reason'] == 'invalid_file', f'{name}: {response}'
            said = response['empty_detail']['message']
            form = 'not valid UTF-8 ' + ('JSON' if name.endswith('json') else 'TOML')
            assert said.startswith(form + ': ') and needle in said, f'{name} {data[:20]}: {said}'
            assert tmp not in said, f'a path of this machine in the response: {said}'
            assert needle.encode() in err and err.isascii(), f'{name}: {err}'


def test_a_file_that_exists_and_cannot_be_read_is_not_an_absent_one():
    with tempfile.TemporaryDirectory(prefix='model routes ') as tmp:
        absent, folder = str(Path(tmp) / 'absent'), tmp
        good = json.dumps(request()).encode('utf-8')
        for routes, policy, file in ((folder, absent, 'routes'), (absent, folder, 'policy')):
            env = {'MODEL_ROUTES_FILE': routes, 'MODEL_ROUTES_POLICY': policy}
            code, out, err = inside('resolve', stdin=good, env=env)
            response = json.loads(out)
            assert code == 0 and response['empty_reason'] == 'invalid_file', response
            assert response['empty_detail']['file'] == file
            said = response['empty_detail']['message']
            assert tmp not in said, f'a path of this machine in the response: {said}'
            assert err, 'the path is not named on standard error'


def main() -> int:
    for name, test in list(globals().items()):
        if name.startswith('test_') and callable(test):
            test()
    if SCHEMA_VALID is None:
        print('skip: jsonschema is not installed; no instance was validated')
    print('ok: model_routes_resolve')
    return 0


if __name__ == '__main__':
    sys.exit(main())
