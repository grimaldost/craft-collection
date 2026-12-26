#!/usr/bin/env python3
"""The model-routes contracts hold what their readers were told they hold.

`contracts/model-routes.schemas.json` is data other tools read: the request and the
response of the command, the routes file, the outcome line and the owner-wait record.
Two kinds of check:

  * with the standard library alone, the five `$id`s and a digest per schema, so no
    change to a published schema passes unseen;
  * with `jsonschema`, that each schema is valid draft 2020-12, accepts a valid instance
    and rejects each invalid one for the listed reason and no other.

Without `jsonschema` the second kind prints `skip:`, or fails when
MODEL_ROUTES_REQUIRE_JSONSCHEMA=1.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ModuleNotFoundError as exc:
    if exc.name != 'jsonschema':  # present but broken is a failure, never a skip
        raise
    Draft202012Validator = None

HERE = Path(__file__).resolve().parent
CONTRACTS = HERE.parent / 'contracts' / 'model-routes.schemas.json'
FIXTURES = HERE / 'fixtures'
REQUIRE = 'MODEL_ROUTES_REQUIRE_JSONSCHEMA'

REQUEST = 'model-routes.request/1'
RESPONSE = 'model-routes.response/1'
FILE = 'model-routes.file/1'
OUTCOME = 'model-routes.outcome/1'
OWNER_WAIT = 'model-routes.owner-wait/1'

# SHA-256 of each schema as compact JSON with sorted keys, in the file's order. A new value
# here is a contract change: decide first whether readers of the old version survive it.
DIGESTS = {
    REQUEST: 'a12f6c1dbc795744f9d7295e207cf951d684d3c6ac8a5bc507c5e64a6676f81e',
    RESPONSE: 'fde4f04dd1da3cce90cd41c946b5c95cae0ab1de75559b6ea151c2cf268df90e',
    FILE: '6ec1cb2a01c5ffbcc5c3b0ebe116be3321a16887ebab597fd9c8a375cebda301',
    OUTCOME: '98ed4e344978850d0a576824dc30860b145df140425f0c899926977ca11a0622',
    OWNER_WAIT: 'd761493331ca4f5b3900d2945b31e19832933f13a9dfa83331f6de15362c3b50',
}

# What the response contract added to or renamed in the design's first sketch of a response,
# which the appendix fixture keeps as it was printed.
APPENDIX_CANDIDATE = {
    'harness',
    'model',
    'launch_model',
    'model_key',
    'family',
    'effort',
    'basis',
    'class',
    'expected_cost_usd',
    'cost_basis',
    'first_attempt_only',
    'escalation',
}
APPENDIX_ERRORS = (
    {
        ('', 'required', name)
        for name in (
            'schema',
            'resolved_at',
            'request',
            'waiting',
            'effective_class',
            'class_basis',
            'excluded',
        )
    }
    | {('', 'additional', 'escalation'), ('provenance', 'additional', 'bank_commit')}
    | {
        ('provenance', 'required', name)
        for name in ('source_commit', 'file_schema', 'policy_digest')
    }
    | {('candidates/0', 'required', name) for name in APPENDIX_CANDIDATE}
    | {('candidates/1', 'required', name) for name in APPENDIX_CANDIDATE - {'expected_cost_usd'}}
)

VALID_FILE = {
    'schema': FILE,
    'generated': True,
    'registry': '2027-01-12',
    'source_commit': 'abc1234',
    'environment': 'personal',
    'rules': 'v1',
    'defaults_review_by': None,
    'policy': {
        'ceilings': {'per_task_usd': 5.0},
        'class_floor': {'explore': 'bounded'},
        'hook': {'mode': 'observe', 'exempt_agent_types': []},
    },
    'routes': [
        {
            'id': 'opencode/example/vendor/model@medium',
            'harness': 'opencode',
            'provider': 'example',
            'endpoint': None,
            'model': 'vendor/model',
            'launch_model': 'vendor/model',
            'model_key': 'vendor/model',
            'family': 'vendor',
            'effort': 'medium',
            'intent': 'standard',
            'currency': 'usd',
            'data': ['public'],
            'main_session_only': False,
            'reach': {'status': 'reachable', 'checked': '2027-01-10', 'expires': None},
            'grants': [
                {
                    'roles': 'code_change',
                    'class': 'bounded',
                    'status': 'qualified',
                    'basis': 'qualification',
                    'tasks': 20,
                    'passed': 19,
                    'expires': '2027-07-01',
                }
            ],
            'cost': {
                'list_usd_per_mtok': {'input': 1.0, 'output': 4.0, 'as_of': '2027-01-10'},
                'measured': [
                    {
                        'role_group': 'code_change',
                        'class': 'bounded',
                        'usd_per_accepted_task': 1.1,
                        'accepted_tasks': 19,
                        'source': 'qualification',
                    }
                ],
            },
        }
    ],
}

VALID_RESOLUTION = {
    'schema': OUTCOME,
    'kind': 'resolution',
    'prediction_id': 'p-3f9c2a71d04e',
    'recorded_at': '2027-01-12T14:03:00Z',
    'environment': 'personal',
    'request': {},
    'role_group': 'code_change',
    'effective_class': 'bounded',
    'class_basis': 'measure',
    'candidates': [
        {
            'route': 'claude-code/anthropic/claude-sonnet-5-6@high',
            'class': 'bounded',
            'basis': 'operating_default',
            'first_attempt_only': False,
        }
    ],
    'empty_reason': None,
}

VALID_OUTCOME = {
    'schema': OUTCOME,
    'kind': 'outcome',
    'prediction_id': 'p-3f9c2a71d04e',
    'recorded_at': '2027-01-12T15:20:00Z',
    'environment': 'personal',
    'route_run': 'claude-code/anthropic/claude-sonnet-5-6@high',
    'attempt': 'first',
    'gate': {'verdict': 'pass', 'failure_class': None},
}

VALID_OWNER_WAIT = {
    'schema': OWNER_WAIT,
    'id': 'w-0123456789ab',
    'kind': 'defaults_review',
    'raised_at': '2027-01-12T14:03:00Z',
    'subject': 'the operating defaults are due for review',
    'status': 'open',
}

DROP = object()


def fixture(name: str):
    return json.loads((FIXTURES / f'model-routes-{name}.json').read_text(encoding='utf-8'))


def load_schemas() -> dict[str, dict]:
    data = json.loads(CONTRACTS.read_text(encoding='utf-8'))
    assert list(data) == ['schemas'], f'top-level keys are {list(data)}, not ["schemas"]'
    return {schema['$id']: schema for schema in data['schemas']}


def digest(schema: dict) -> str:
    text = json.dumps(schema, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def errors_of(schema_id: str, instance) -> set[tuple[str, str, str]]:
    """Each violation as (path, kind, subject); one item per missing or unknown key."""
    found = set()
    for err in Draft202012Validator(load_schemas()[schema_id]).iter_errors(instance):
        path = '/'.join(str(part) for part in err.absolute_path)
        if err.validator == 'required':
            missing = [name for name in err.validator_value if name not in err.instance]
            found |= {(path, 'required', name) for name in missing}
        elif err.validator == 'additionalProperties':
            known = err.schema.get('properties', {})
            found |= {(path, 'additional', name) for name in err.instance if name not in known}
        else:
            found.add((path, str(err.validator), ''))
    return found


def changed(instance: dict, path: str, value) -> dict:
    """A copy of `instance` with the slash-separated `path` set to `value`, or removed."""
    out = copy.deepcopy(instance)
    *parents, last = path.split('/')
    node = out
    for part in parents:
        node = node[int(part)] if isinstance(node, list) else node[part]
    if value is DROP:
        del node[last]
    else:
        node[last] = value
    return out


def assert_only_error(schema_id: str, valid: dict, path: str, value, expected) -> None:
    got = errors_of(schema_id, changed(valid, path, value))
    assert got == {expected}, f'{schema_id} with {path} changed: {sorted(got)}, not {expected}'


def test_the_file_holds_the_five_schemas_unchanged():
    schemas = load_schemas()
    assert list(schemas) == list(DIGESTS), f'schema ids are {list(schemas)}'
    drifted = [name for name, schema in schemas.items() if digest(schema) != DIGESTS[name]]
    assert not drifted, f'schemas changed without their pinned digest: {drifted}'
    print('ok: five schema ids, contents as pinned')


def test_each_schema_is_valid_draft_2020_12():
    for schema in load_schemas().values():
        assert schema['$schema'] == Draft202012Validator.META_SCHEMA['$id'], schema['$id']
        Draft202012Validator.check_schema(schema)
    print('ok: each schema is valid draft 2020-12')


def test_request():
    valid = fixture('request-appendix-c')
    assert errors_of(REQUEST, valid) == set()
    for path, value, expected in (
        ('measure/judge', DROP, ('measure', 'required', 'judge')),
        ('context/harnesses', [], ('context/harnesses', 'minItems', '')),
        ('context/launch', 'cron', ('context/launch', 'enum', '')),
        ('context/budget', 1, ('context', 'additional', 'budget')),
    ):
        assert_only_error(REQUEST, valid, path, value, expected)
    escalation = changed(valid, 'measure/attempt', 'escalation')
    assert errors_of(REQUEST, escalation) == {
        ('measure', 'required', 'failed_route'),
        ('measure', 'required', 'failed_class'),
    }
    print('ok: request')


def test_response():
    valid = fixture('response')
    assert errors_of(RESPONSE, valid) == set()
    for path, value, expected in (
        ('waiting', DROP, ('', 'required', 'waiting')),
        ('candidates/0/basis', DROP, ('candidates/0', 'required', 'basis')),
        ('empty_reason', 'other', ('empty_reason', 'enum', '')),
        ('warnings/0/code', 'other', ('warnings/0/code', 'enum', '')),
        ('prediction_id', '3f9c2a71d04e', ('prediction_id', 'pattern', '')),
        ('resolved_at', '2027-01-12T14:03:00', ('resolved_at', 'pattern', '')),
        ('provenance/registry', 'today', ('provenance/registry', 'pattern', '')),
    ):
        assert_only_error(RESPONSE, valid, path, value, expected)
    print('ok: response')


def test_appendix_response_fails_with_the_listed_differences_only():
    got = errors_of(RESPONSE, fixture('response-appendix-c'))
    assert got == APPENDIX_ERRORS, (
        f'unlisted: {sorted(got - APPENDIX_ERRORS)}; absent: {sorted(APPENDIX_ERRORS - got)}'
    )
    print('ok: the appendix response fails with the listed differences only')


def test_routes_file():
    assert errors_of(FILE, VALID_FILE) == set()
    for path, value, expected in (
        ('schema', 'model-routes.file/2', ('schema', 'const', '')),
        ('policy/colour', 'blue', ('policy', 'additional', 'colour')),
        ('policy/class_floor/explore', 'closed', ('policy/class_floor/explore', 'enum', '')),
        ('routes/0/grants/0/expires', DROP, ('routes/0/grants/0', 'required', 'expires')),
        ('routes/0/launch_model', DROP, ('routes/0', 'required', 'launch_model')),
        ('registry', 'today', ('registry', 'pattern', '')),
        ('defaults_review_by', '2027-13-01', ('defaults_review_by', 'pattern', '')),
        ('routes/0/reach/checked', 'today', ('routes/0/reach/checked', 'pattern', '')),
        ('routes/0/reach/expires', '20270701', ('routes/0/reach/expires', 'pattern', '')),
        (
            'routes/0/grants/0/expires',
            '2027-07-01T00:00:00Z',
            ('routes/0/grants/0/expires', 'pattern', ''),
        ),
        ('routes/0/grants/0/tested', 'today', ('routes/0/grants/0/tested', 'pattern', '')),
        (
            'routes/0/cost/list_usd_per_mtok/as_of',
            '2027',
            ('routes/0/cost/list_usd_per_mtok/as_of', 'pattern', ''),
        ),
    ):
        assert_only_error(FILE, VALID_FILE, path, value, expected)
    print('ok: routes file')


def test_outcome():
    assert errors_of(OUTCOME, VALID_RESOLUTION) == set()
    assert errors_of(OUTCOME, VALID_OUTCOME) == set()
    for valid, path, value, expected in (
        (VALID_RESOLUTION, 'empty_reason', DROP, ('', 'required', 'empty_reason')),
        (VALID_OUTCOME, 'gate', DROP, ('', 'required', 'gate')),
        (VALID_OUTCOME, 'gate/verdict', 'maybe', ('gate/verdict', 'enum', '')),
        (VALID_OUTCOME, 'prompt', 'text', ('', 'additional', 'prompt')),
        (VALID_OUTCOME, 'recorded_at', '2027-01-12T15:20:00', ('recorded_at', 'pattern', '')),
        (VALID_OUTCOME, 'repair_rounds', -1, ('repair_rounds', 'minimum', '')),
        (VALID_OUTCOME, 'cost_usd', -0.01, ('cost_usd', 'minimum', '')),
        (VALID_OUTCOME, 'duration_s', -1, ('duration_s', 'minimum', '')),
    ):
        assert_only_error(OUTCOME, valid, path, value, expected)
    print('ok: outcome')


def test_owner_wait():
    assert errors_of(OWNER_WAIT, VALID_OWNER_WAIT) == set()
    for path, value, expected in (
        ('subject', DROP, ('', 'required', 'subject')),
        ('kind', 'other', ('kind', 'enum', '')),
        ('status', 'closed', ('status', 'enum', '')),
        ('raised_at', '2027-01-12T24:00:00Z', ('raised_at', 'pattern', '')),
        ('answered_at', '2027-01-12', ('answered_at', 'pattern', '')),
    ):
        assert_only_error(OWNER_WAIT, VALID_OWNER_WAIT, path, value, expected)
    print('ok: owner-wait')


def main() -> int:
    test_the_file_holds_the_five_schemas_unchanged()
    if Draft202012Validator is None:
        assert os.environ.get(REQUIRE) != '1', f'{REQUIRE}=1 and jsonschema is not installed'
        print('skip: jsonschema is not installed; no instance was validated')
        return 0
    test_each_schema_is_valid_draft_2020_12()
    test_request()
    test_response()
    test_appendix_response_fails_with_the_listed_differences_only()
    test_routes_file()
    test_outcome()
    test_owner_wait()
    return 0


if __name__ == '__main__':
    sys.exit(main())
