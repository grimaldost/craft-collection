#!/usr/bin/env python3
"""Choose a model route for a task: read a request and a routes file, write a list.

    python model_routes.py resolve [--request PATH|-] [--now TIME] [--no-record]
    python model_routes.py check [PATH]
    python model_routes.py record [--input PATH|-] [--owner-wait] [--now TIME]
    python model_routes.py spend [--now TIME]
    python model_routes.py verify PATH [--now TIME]

`resolve` writes an ordered list of candidate routes, each with its escalation, or an empty
list with its reason. It exits 0 when it wrote a response, 2 when the input is not a JSON
object or the command line is wrong, 1 on an internal error. `check` says whether a routes
file is one the command can use: 0 or 1. With no routes file the factory table beside this
skill answers. TIME is `YYYY-MM-DDTHH:MM:SSZ`, by default the system clock.

`resolve` also appends what it answered to a ledger, one JSON line per resolution. A ledger
that cannot be written is a warning and never changes the answer. The answer is out before the
line is written, and the process may then wait up to 5 seconds for the lock of the ledger: a
caller with a shorter limit passes `--no-record`. Of a refused request the line keeps only
what the request contract admits, so no unknown key and no invalid value reaches the ledger.

`record` appends what came of a run, or with `--owner-wait` opens a matter that waits for the
owner, and prints the line; it exits 2 on an input that makes no valid line and 1 when the line
could not be written. `spend` sums the costs recorded this UTC day, which a caller passes as
`spent_today_usd`, and counts the day's outcomes that state no cost; it exits 0 with the sum,
a missing ledger being none, and 1 with no sum when the ledger is there and cannot be read.
The ledger is no place for the text of a task: names (of a route, a family, an environment, a
tool) are free text in the contracts, and whoever records keeps them to names.

`verify` reads a recorded response, or a TOML series file with `[[model_routes]]` tables whose
`response` holds one. It exits 0 when each list still holds, 1 with the problems found, and 2
when it cannot read the input. It does not check the recorded escalation of a candidate:
resolve again before escalating. Nor does it look at the routes the list held waiting, or say
that a route is paid in another currency now. The codes of its problems:

    not_admitted            a candidate is no longer admitted for the recorded request, or is
                            admitted now for a first attempt or as a second reader only
    list_too_old            resolved more than `verify.max_list_age_days` days ago
    resolved_in_the_future  resolved more than one day ahead of the clock
    no_routes_file          the list came from a routes file, and there is none here now
    invalid_file            the routes file or the policy here cannot be used

The contracts are the JSON Schemas of `../contracts/model-routes.schemas.json`. This file
needs nothing outside the standard library (Python 3.11 or later), so it validates requests,
files and policy with its own tables below; the test module holds the two to one corpus.

Where files are found (the first location that is set wins; a file absent there is an
absent file, never a reason to look in the next location):

    routes file   $MODEL_ROUTES_FILE,   $XDG_CONFIG_HOME/model-routes/routes.json,
                  ~/.config/model-routes/routes.json
    local policy  $MODEL_ROUTES_POLICY, $XDG_CONFIG_HOME/model-routes/policy.toml,
                  ~/.config/model-routes/policy.toml
    state folder  $MODEL_ROUTES_STATE,  $XDG_STATE_HOME/model-routes,
                  ~/.local/state/model-routes

The state folder holds `outcomes/YYYY-MM.jsonl` (the ledger) and `owner-wait.jsonl`. One named by
a path that is not absolute counts as none, since every working folder would have its own ledger.

Layout: pure functions first (validate, load, resolve), then the shell that owns files, streams and
the command line. Nothing here calls a model or uses the network.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import sys
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import tomllib

if os.name == 'nt':
    import msvcrt
else:
    import fcntl

FACTORY = Path(__file__).resolve().parent.parent / 'factory-routes.json'
FILE_SCHEMA = 'model-routes.file/1'
RESPONSE_SCHEMA = 'model-routes.response/1'
OUTCOME_SCHEMA = 'model-routes.outcome/1'
OWNER_WAIT_SCHEMA = 'model-routes.owner-wait/1'
RULES = 'v1'

CLASSES = ('enumerated', 'bounded', 'open')
INTENTS = ('economy', 'standard', 'careful')
ROLE_GROUPS = {
    'implement': 'code_change',
    'fix': 'code_change',
    'mechanical': 'code_change',
    'review': 'review',
    'explore': 'explore',
    'plan': 'plan',
    'write_public': 'write_public',
}
GROUPS = tuple(dict.fromkeys(ROLE_GROUPS.values()))
ADMITTING = ('provisional', 'inherited', 'qualified')  # weakest first
NEAREST_INTENT = ('standard', 'careful', 'economy')
CONTEXT_DEFAULTS = {
    'launch': 'subagent',
    'exclude_families': [],
    'avoid_families': [],
    'spent_usd': 0,
}
ROUTE_PARTS = (
    'harness',
    'provider',
    'endpoint',
    'model',
    'launch_model',
    'model_key',
    'family',
    'effort',
    'currency',
)
COUNTERS = ('reach', 'expired', 'stale', 'data', 'role_class', 'effort', 'families', 'ceiling')
WARNINGS = (
    'data_assumed_private',
    'no_judge',
    'registry_stale',
    'cost_unknown',
    'effort_substituted',
    'headroom_assumed',
    'daily_spend_unknown',
    'factory_table',
    'class_raised',
    'subscription_waiting',
    'defaults_review_due',
    'failed_route_unknown',
)
EMPTY_REASONS = (
    'no_route_in_reach',
    'no_route_for_data',
    'no_route_for_role_class',
    'no_route_for_effort',
    'only_excluded_families',
    'above_ceiling',
    'incomplete_measure',
    'unknown_file_version',
    'invalid_file',
    'subscription_exhausted',
    'registry_stale',
    'escalation_exhausted',
)
OWNER_WAIT_KINDS = (
    'phase_stop',
    'pilot_result',
    'paid_round',
    'default_route_below_floor',
    'open_class_failure',
    'routes_file_regeneration',
    'defaults_review',
    'hook_activation',
    'harness_loss',
    'credential_path_review',
    'data_policy_change',
    'ceiling_change',
    'governance_file_edit',
    'policy_default',
    'qualification_choice',
)
LOCK_WAIT_SECONDS = 5
DEEPEST = 100  # levels of JSON: the contracts need fewer than ten, and the stack of Python ends


class RefusalError(Exception):
    """A file the command cannot use: the empty reason and its detail."""

    def __init__(self, reason: str, detail: dict):
        super().__init__(detail.get('message', reason))
        self.reason = reason
        self.detail = detail


# --- Validation. A check takes a value and its place and returns the problems found. ---

Check = Callable[[object, str], list[str]]


def _same(value: object, allowed: object) -> bool:
    """Equality of JSON values: 1.0 equals 1, and true equals neither."""
    return isinstance(value, bool) == isinstance(allowed, bool) and value == allowed


def _one_of(*allowed: object) -> Check:
    names = ', '.join(json.dumps(a) for a in allowed)

    def check(value, where):
        return [] if any(_same(value, a) for a in allowed) else [f'{where}: not one of {names}']

    return check


def _text(least: int = 0, pattern: str | None = None, called: str | None = None) -> Check:
    """A string; `pattern` is held to the whole text, and `called` names it in the problem."""

    def check(value, where):
        if not isinstance(value, str):
            return [f'{where}: not a string']
        if len(value) < least:
            return [f'{where}: shorter than {least}']
        if pattern and not re.fullmatch(pattern, value):
            return [f'{where}: not {called or pattern}']
        return []

    return check


def _number(least: float | None = None, whole: bool = False) -> Check:
    kind = 'an integer' if whole else 'a number'

    def check(value, where):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return [f'{where}: not {kind}']
        if isinstance(value, float) and not math.isfinite(value):
            return [f'{where}: not a finite number']
        if whole and value != int(value):
            return [f'{where}: not {kind}']
        return [f'{where}: below {least}'] if least is not None and value < least else []

    return check


def _flag(value: object, where: str) -> list[str]:
    return [] if isinstance(value, bool) else [f'{where}: not a boolean']


def _or_null(inner: Check) -> Check:
    return lambda value, where: [] if value is None else inner(value, where)


def _list(item: Check, least: int = 0) -> Check:
    def check(value, where):
        if not isinstance(value, list):
            return [f'{where}: not a list']
        if len(value) < least:
            return [f'{where}: fewer than {least} items']
        return [p for i, v in enumerate(value) for p in item(v, f'{where}[{i}]')]

    return check


def _mapping(value: object, where: str) -> list[str]:
    return [] if isinstance(value, dict) else [f'{where}: not an object']


def _object(
    required: Mapping[str, Check],
    optional: Mapping[str, Check] | None = None,
    closed: bool = True,
) -> Check:
    known = {**required, **(optional or {})}

    def check(value, where):
        if not isinstance(value, dict):
            return [f'{where or "the document"}: not an object']
        place = f'{where}.' if where else ''
        problems = [f'{place}{key}: missing' for key in required if key not in value]
        for key, item in value.items():
            if key in known:
                problems += known[key](item, place + key)
            elif closed:
                problems.append(f'{place}{key}: unknown key')
        return problems

    check.known = known  # what `admitted_part` walks
    return check


# The forms of the contracts, without their anchors: the command matches the whole text, as
# JSON Schema reads `^...$`. Python's own `$` would let a final newline through.
DATE = r'[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])'
INSTANT = DATE + r'T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z'

_TEXT = _text()
_DATE = _text(pattern=DATE, called='a date, YYYY-MM-DD')
_INSTANT = _text(pattern=INSTANT, called='an instant, YYYY-MM-DDTHH:MM:SSZ')
_TEXTS = _list(_TEXT)
_CLASS = _one_of(*CLASSES)
_MONEY = _number(0)
_DAYS = _number(1, whole=True)
_CURRENCY = _one_of('subscription', 'usd')
_DATA = _one_of('public', 'private')
_ATTEMPT = _one_of('first', 'repair', 'escalation')

_MEASURE = _object(
    {
        'role': _one_of(*ROLE_GROUPS),
        'class': _CLASS,
        'effort': _one_of(*INTENTS),
        'reversible': _flag,
        'public': _flag,
        'judge': _one_of('independent_gate', 'agent_review', 'none'),
        'attempt': _ATTEMPT,
    },
    {
        'answers': _object({'open_decision': _flag, 'itemised': _flag}),
        'failed_route': _TEXT,
        'failed_class': _CLASS,
        'failed_model_key': _TEXT,
        'second_reader': _flag,
    },
)
_CONTEXT = _object(
    {'environment': _text(least=1), 'harnesses': _list(_TEXT, least=1)},
    {
        'launch': _one_of('subagent', 'main_session'),
        'data': _DATA,
        'exclude_families': _TEXTS,
        'avoid_families': _TEXTS,
        'subscription_headroom': _flag,
        'max_usd': _MONEY,
        'spent_usd': _MONEY,
        'spent_today_usd': _MONEY,
        'task_ref': _text(
            pattern=r'[A-Za-z0-9._:/#-]{1,80}', called='1 to 80 of A-Z a-z 0-9 . _ : / # -'
        ),
    },
)
_REQUEST = _object(
    {'measure': _MEASURE, 'context': _CONTEXT}, {'schema': _one_of('model-routes.request/1')}
)

_POLICY = _object(
    {},
    {
        'ceilings': _object({}, {'per_task_usd': _MONEY, 'per_day_usd': _MONEY}),
        'order': _object(
            {}, {'subscription_first': _flag, 'unknown_cost': _one_of('warn', 'exclude')}
        ),
        'headroom': _object({}, {'assume_when_absent': _flag}),
        'families': _object({}, {'exclude': _TEXTS, 'avoid': _TEXTS}),
        'stale_file': _object(
            {}, {'after_days': _DAYS, 'mode': _one_of('defaults_only', 'warn', 'refuse')}
        ),
        'evidence': _object({}, {'validity_days': _DAYS}),
        'defaults': _object({}, {'review_days': _DAYS}),
        'qualification': _object(
            {},
            {
                'tasks_per_class': _number(1, whole=True),
                'pass_min': _number(0, whole=True),
                'floor': _number(),
                'confidence': _number(),
            },
        ),
        'gate_exception': _object({}, {'enabled': _flag, 'order': _one_of('after', 'first')}),
        'escalation': _object({}, {'max': _one_of(0, 1)}),
        'effort': _object({}, {'fallback': _one_of('report', 'nearest')}),
        'class_floor': _object({}, dict.fromkeys((*ROLE_GROUPS, 'repair'), _CLASS)),
        'review': _object({}, {'second_reader': _one_of('on_request', 'never')}),
        'verify': _object({}, {'max_list_age_days': _DAYS}),
        'hook': _object(
            {}, {'mode': _one_of('off', 'observe', 'deny'), 'exempt_agent_types': _TEXTS}
        ),
    },
)

_GRANT = _object(
    {
        'roles': _one_of('*', *GROUPS),
        'class': _CLASS,
        'status': _one_of('candidate', *ADMITTING, 'failed', 'retired'),
        'basis': _one_of('operating_default', 'smoke', 'qualification', None),
        'expires': _or_null(_DATE),
    },
    {
        'tasks': _number(0, whole=True),
        'passed': _number(0, whole=True),
        'record': _TEXT,
        'tested': _DATE,
    },
)
_COST = _object(
    {
        'list_usd_per_mtok': _or_null(
            _object({'input': _number(), 'output': _number(), 'as_of': _DATE})
        ),
        'measured': _list(
            _object(
                {
                    'role_group': _one_of(*GROUPS),
                    'class': _CLASS,
                    'usd_per_accepted_task': _MONEY,
                    'accepted_tasks': _number(1, whole=True),
                    'source': _one_of('production', 'qualification'),
                }
            )
        ),
    }
)
_ROUTE = _object(
    {
        'id': _TEXT,
        'harness': _TEXT,
        'provider': _TEXT,
        'endpoint': _or_null(_TEXT),
        'model': _TEXT,
        'launch_model': _TEXT,
        'model_key': _TEXT,
        'family': _TEXT,
        'effort': _TEXT,
        'intent': _one_of(*INTENTS),
        'currency': _CURRENCY,
        'data': _list(_DATA),
        'main_session_only': _flag,
        'reach': _object(
            {
                'status': _one_of('reachable', 'unreachable'),
                'checked': _DATE,
                'expires': _or_null(_DATE),
            }
        ),
        'grants': _list(_GRANT),
        'cost': _COST,
    }
)
_FILE = _object(
    {
        'schema': _one_of(FILE_SCHEMA),
        'registry': _DATE,
        'source_commit': _TEXT,
        'environment': _TEXT,
        'rules': _TEXT,
        'policy': _POLICY,
        'routes': _list(_ROUTE),
    },
    {'generated': _one_of(True), 'defaults_review_by': _or_null(_DATE)},
)

_BASIS = _one_of('operating_default', 'smoke', 'qualification')
_OUTCOME = _object(
    {
        'schema': _one_of(OUTCOME_SCHEMA),
        'kind': _one_of('resolution', 'outcome'),
        'prediction_id': _TEXT,
        'recorded_at': _INSTANT,
        'environment': _TEXT,
    },
    {
        'task_ref': _or_null(_TEXT),
        'request': _mapping,
        'role_group': _one_of(*GROUPS, None),
        'effective_class': _or_null(_CLASS),
        'class_basis': _one_of('measure', 'review_stakes', 'floor', 'escalation', None),
        'candidates': _list(
            _object({'route': _TEXT, 'class': _CLASS, 'basis': _BASIS, 'first_attempt_only': _flag})
        ),
        'empty_reason': _or_null(_TEXT),
        'route_run': _TEXT,
        'model_served': _or_null(_TEXT),
        'effort_served': _or_null(_TEXT),
        'attempt': _ATTEMPT,
        'gate': _object(
            {
                'verdict': _one_of('pass', 'fail', 'none'),
                'failure_class': _one_of(None, 'content', 'model_limit', 'infrastructure'),
            }
        ),
        'repair_rounds': _or_null(_number(0, whole=True)),
        'cost_usd': _or_null(_MONEY),
        'tokens': _or_null(_mapping),
        'duration_s': _or_null(_number(0)),
        'caller': _object({}, {'tool': _TEXT, 'version': _TEXT}),
    },
)
_REQUIRED_BY_KIND = {
    'resolution': (
        'request',
        'role_group',
        'effective_class',
        'class_basis',
        'candidates',
        'empty_reason',
    ),
    'outcome': ('route_run', 'attempt', 'gate'),
}
_OWNER_WAIT = _object(
    {
        'schema': _one_of(OWNER_WAIT_SCHEMA),
        'id': _TEXT,
        'kind': _one_of(*OWNER_WAIT_KINDS),
        'raised_at': _INSTANT,
        'subject': _TEXT,
        'status': _one_of('open', 'answered'),
    },
    {'detail': _TEXT, 'answered_at': _or_null(_INSTANT), 'answer': _or_null(_TEXT)},
)
# What `verify` reads of a recorded response.
_HELD = _object(
    {'route': _TEXT, 'first_attempt_only': _flag}, {'second_reader': _flag}, closed=False
)
_RECORDED = _object(
    {
        'schema': _one_of(RESPONSE_SCHEMA),
        'resolved_at': _TEXT,
        'request': _mapping,
        'prediction_id': _TEXT,
        'candidates': _list(_HELD),
    },
    {'provenance': _object({}, {'file_schema': _or_null(_TEXT)}, closed=False)},
    closed=False,
)


def request_problems(value: object) -> list[str]:
    """What keeps a value from being a `model-routes.request/1`."""
    problems = _REQUEST(value, '')
    measure = value.get('measure') if isinstance(value, dict) else None
    if isinstance(measure, dict) and measure.get('attempt') == 'escalation':
        problems += [
            f'measure.{key}: missing, and attempt is escalation'
            for key in ('failed_route', 'failed_class')
            if key not in measure
        ]
    return problems


def admitted_part(value: dict, check: Check = _REQUEST) -> dict:
    """The keys of an object that its contract knows and whose value is valid there, at every
    level: of an object that is not wholly valid, its valid part."""
    part = {}
    for key, item in value.items():
        inner = check.known.get(key)
        if hasattr(inner, 'known') and isinstance(item, dict):
            part[key] = admitted_part(item, inner)
        elif inner and not inner(item, key):
            part[key] = item
    return part


def file_problems(value: object) -> list[str]:
    """What keeps a value from being a `model-routes.file/1`."""
    return _FILE(value, '')


def policy_problems(value: object) -> list[str]:
    """What keeps a value from being the `policy` of a `model-routes.file/1`."""
    return _POLICY(value, '')


def outcome_problems(value: object) -> list[str]:
    """What keeps a value from being a `model-routes.outcome/1`."""
    problems = _OUTCOME(value, '')
    kind = value.get('kind') if isinstance(value, dict) else None
    needed = _REQUIRED_BY_KIND.get(kind, ()) if isinstance(kind, str) else ()
    return problems + [f'{key}: missing, and kind is {kind}' for key in needed if key not in value]


def owner_wait_problems(value: object) -> list[str]:
    """What keeps a value from being a `model-routes.owner-wait/1`."""
    return _OWNER_WAIT(value, '')


# --- Dates. Every comparison is between UTC days. ---


def utc_day(text: str) -> date:
    """The UTC day of a date or an instant; ValueError on another form, and on a day that is
    not in the calendar."""
    if re.fullmatch(INSTANT, text):
        return parse_now(text).date()
    if re.fullmatch(DATE, text):
        return date.fromisoformat(text)
    raise ValueError(f'{text!r} is not a date')


def stamp(moment: datetime) -> str:
    return moment.strftime('%Y-%m-%dT%H:%M:%SZ')


def parse_now(text: str) -> datetime:
    if not re.fullmatch(INSTANT, text):
        raise ValueError(f'{text!r} is not YYYY-MM-DDTHH:MM:SSZ')
    return datetime.strptime(text, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def unusable_values(table: dict) -> list[str]:
    """What a file valid by its schema may still hold and the rules cannot read: a date that is
    no day of the calendar, an admitting grant that says no basis, and a route or a measured
    cost given twice, where the order of the file would decide."""
    dates = [
        ('registry', table['registry']),
        ('defaults_review_by', table.get('defaults_review_by')),
    ]
    problems = []
    seen = set()
    for i, route in enumerate(table['routes']):
        if route['id'] in seen:
            problems.append(f'routes[{i}].id: {route["id"]} is there twice')
        seen.add(route['id'])
        pairs = [(row['role_group'], row['class']) for row in route['cost']['measured']]
        problems += [
            f'routes[{i}].cost.measured: {route["id"]} has two costs for {group} at {cls}'
            for group, cls in dict.fromkeys(pair for pair in pairs if pairs.count(pair) > 1)
        ]
        price = route['cost']['list_usd_per_mtok'] or {}
        dates += [
            (f'routes[{i}].reach.checked', route['reach']['checked']),
            (f'routes[{i}].reach.expires', route['reach']['expires']),
            (f'routes[{i}].cost.list_usd_per_mtok.as_of', price.get('as_of')),
        ]
        for j, grant in enumerate(route['grants']):
            place = f'routes[{i}].grants[{j}]'
            dates += [
                (f'{place}.expires', grant['expires']),
                (f'{place}.tested', grant.get('tested')),
            ]
            if grant['status'] in ADMITTING and grant['basis'] is None:
                problems.append(f'{place}.basis: null on a grant that admits')
    for place, text in dates:
        try:
            if text is not None:
                utc_day(text)
        except ValueError:
            problems.append(f'{place}: no day of the calendar')
    return problems


# --- Reading what the shell hands over as bytes. ---


class RepeatedKeyError(ValueError):
    """An object that gives one key twice: valid JSON by its grammar, and ambiguous."""


class TooDeepError(ValueError):
    """JSON of more than DEEPEST levels, or of more than its own reader follows."""

    def __init__(self):
        super().__init__('nested too deeply')


def parse_json(data: bytes) -> object:
    """Strict UTF-8 JSON: no byte-order mark, no NaN, no key given twice in an object, nothing
    UTF-8 cannot write back, and no more than DEEPEST levels, so that whatever walks the value
    or writes it again comes to its end. ValueError otherwise."""

    def members(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise RepeatedKeyError(f'the key {key!a} is repeated in one object')
            value[key] = item
        return value

    def constant(token):
        raise ValueError(f'{token} is not a JSON value')

    def number(token):
        value = float(token)
        if not math.isfinite(value):
            raise ValueError(f'{token} is out of range')
        return value

    try:
        value = json.loads(
            data.decode('utf-8'),
            object_pairs_hook=members,
            parse_constant=constant,
            parse_float=number,
        )
        json.dumps(value, ensure_ascii=False).encode('utf-8')
    except RecursionError:
        raise TooDeepError from None
    level = [value]
    for _ in range(DEEPEST):
        nested = [item for item in level if isinstance(item, (dict, list))]
        inner = [item.values() if isinstance(item, dict) else item for item in nested]
        level = [item for items in inner for item in items]
    if any(isinstance(item, (dict, list)) for item in level):
        raise TooDeepError
    return value


def parse_table(data: bytes) -> dict:
    """The routes file of these bytes; RefusalError when the command cannot use it."""

    def invalid(message: str) -> RefusalError:
        return RefusalError('invalid_file', {'file': 'routes', 'message': message})

    try:
        table = parse_json(data)
    except RepeatedKeyError as exc:
        raise invalid(str(exc)) from None
    except ValueError as exc:
        raise invalid(f'not valid UTF-8 JSON: {exc}') from None
    schema = table.get('schema') if isinstance(table, dict) else None
    if isinstance(schema, str) and schema != FILE_SCHEMA:
        message = f'the file is {schema!a}; this command reads {FILE_SCHEMA}'
        detail = {'file': 'routes', 'schema': schema, 'message': message}
        raise RefusalError('unknown_file_version', detail)
    problems = file_problems(table) or unusable_values(table)
    if problems:
        raise invalid('; '.join(problems))
    return table


def parse_policy(data: bytes) -> dict:
    """The machine-local policy file of these bytes: the tables of `policy`, at top level."""

    def invalid(message: str) -> RefusalError:
        return RefusalError('invalid_file', {'file': 'policy', 'message': message})

    try:
        policy = tomllib.loads(data.decode('utf-8'))
    except RecursionError:
        raise invalid('not valid UTF-8 TOML: nested too deeply') from None
    except ValueError as exc:
        raise invalid(f'not valid UTF-8 TOML: {exc}') from None
    problems = policy_problems(policy)
    if problems:
        raise invalid('; '.join(problems))
    return policy


# --- What a resolution reads: the routes and the policy in force. ---


@dataclass(frozen=True)
class Table:
    """The routes and what the rules read about their file. The factory table has no
    environment, no date and no commit: it matches any environment and is never stale."""

    routes: list[dict]
    environment: str | None = None
    registry: str | None = None
    source_commit: str | None = None
    schema: str | None = None
    review_by: str | None = None

    @property
    def is_factory(self) -> bool:
        return self.schema is None


@dataclass(frozen=True)
class Setup:
    """The table and the merged policy, or why there is none."""

    table: Table
    policy: dict
    refusal: RefusalError | None = None


def merge_policy(*layers: dict) -> dict:
    """The layers merged key by key, later ones winning; a table is never replaced whole."""
    merged: dict = {}
    for layer in layers:
        for name, keys in layer.items():
            merged[name] = {**merged.get(name, {}), **keys}
    return merged


def load_setup(
    factory: dict,
    routes: bytes | RefusalError | None,
    policy: bytes | RefusalError | None,
) -> Setup:
    """The setup of these files. None is an absent file: the factory table, or no local
    layer. A refused policy file leaves the shipped defaults alone in force."""
    shipped, refusals = factory['policy'], []
    table, block, local = Table(factory['routes']), {}, {}
    try:
        if routes is not None:
            data = parse_table(_bytes(routes))
            block = data['policy']
            table = Table(
                routes=data['routes'],
                environment=data['environment'],
                registry=data['registry'],
                source_commit=data['source_commit'],
                schema=data['schema'],
                review_by=data.get('defaults_review_by'),
            )
    except RefusalError as refusal:
        table = Table([], schema=refusal.detail.get('schema'))
        refusals.append(refusal)
    try:
        if policy is not None:
            local = parse_policy(_bytes(policy))
        merged = merge_policy(shipped, block, local)
    except RefusalError as refusal:
        merged = merge_policy(shipped)
        refusals.append(refusal)
    return Setup(table, merged, refusals[0] if refusals else None)


def _bytes(source: bytes | RefusalError) -> bytes:
    if isinstance(source, RefusalError):
        raise source
    return source


# --- The steps of `resolve`. Each takes the entries that reached it and returns those that
# stay; it counts what it removes, and names the empty reason when it leaves none. ---


@dataclass(frozen=True)
class Ask:
    """One resolution's input: a canonical request, the setup and the day."""

    measure: dict
    context: dict
    table: Table
    policy: dict
    today: date

    @property
    def group(self) -> str:
        return ROLE_GROUPS[self.measure['role']]

    @property
    def escalating(self) -> bool:
        return self.measure['attempt'] == 'escalation'

    @property
    def file_age(self) -> int | None:
        """Days since the registry's date, when that makes the file stale."""
        if self.table.registry is None:
            return None
        age = (self.today - utc_day(self.table.registry)).days
        return age if age > self.policy['stale_file']['after_days'] else None

    def passed(self, day: str | None) -> bool:
        """A date is in force through its own day."""
        return day is not None and utc_day(day) < self.today


@dataclass(frozen=True)
class Entry:
    """A route on its way through the steps, with the grants that still count."""

    route: dict
    grants: tuple[dict, ...] = ()
    grant: dict | None = None  # the one that admitted it, from step 4 on
    first_attempt_only: bool = False
    second_reader: bool = False

    @property
    def on_subscription(self) -> bool:
        return self.route['currency'] == 'subscription'


@dataclass
class Run:
    """What a resolution found: the response's variable half."""

    effective_class: str | None = None
    class_basis: str | None = None
    candidates: list[dict] = field(default_factory=list)
    waiting: list[dict] = field(default_factory=list)
    excluded: dict[str, int] = field(default_factory=lambda: dict.fromkeys(COUNTERS, 0))
    warnings: dict[str, dict | None] = field(default_factory=dict)
    empty_reason: str | None = None
    empty_detail: dict | None = None

    @classmethod
    def refused(cls, reason: str, detail: dict) -> Run:
        """What a request refused at step 0 gets: a reason and nothing else."""
        return cls(empty_reason=reason, empty_detail=detail)

    def keep(self, entries, counter: str, reason: str, test) -> list[Entry]:
        kept = [entry for entry in entries if test(entry)]
        self.excluded[counter] += len(entries) - len(kept)
        if not kept:
            self.empty_reason = reason
        return kept


def effective_class(ask: Ask, run: Run) -> None:
    """The class the rules use. It depends on the request and the policy alone."""
    measure = ask.measure
    if measure['role'] == 'review':
        stakes = measure['public'] or not measure['reversible']
        start, basis = ('open' if stakes else 'bounded'), 'review_stakes'
    else:
        start, basis = measure['class'], 'measure'
    cls = _higher(start, class_floor(ask))
    if cls != start:
        basis = 'floor'
        run.warnings['class_raised'] = {'from': start, 'to': cls}
    if ask.escalating and measure['failed_class'] != 'open':
        raised = _higher(cls, CLASSES[_rank(measure['failed_class']) + 1])
        if raised != cls:
            cls, basis = raised, 'escalation'
    run.effective_class, run.class_basis = cls, basis


def class_floor(ask: Ask) -> str:
    """The floor that applies: the role's, and that of repairs after a first attempt."""
    floors = ask.policy['class_floor']
    floor = floors.get(ask.measure['role'], CLASSES[0])
    if ask.measure['attempt'] in ('repair', 'escalation'):
        floor = _higher(floor, floors.get('repair', CLASSES[0]))
    return floor


def _rank(cls: str) -> int:
    return CLASSES.index(cls)


def _higher(one: str, other: str) -> str:
    return max(one, other, key=_rank)


def standing_warnings(ask: Ask, run: Run) -> None:
    """The warnings that the request and the file give by themselves, whatever the steps
    leave: a list that empties early still says them."""
    if ask.table.is_factory:
        run.warnings['factory_table'] = None
    if ask.passed(ask.table.review_by):
        run.warnings['defaults_review_due'] = {'defaults_review_by': ask.table.review_by}
    if ask.file_age is not None and ask.policy['stale_file']['mode'] != 'refuse':
        run.warnings['registry_stale'] = {'age_days': ask.file_age}
    if 'data' not in ask.context:
        run.warnings['data_assumed_private'] = None
    if ask.measure['judge'] == 'none':
        run.warnings['no_judge'] = None


def step_reach(ask: Ask, run: Run, entries: list[Entry]) -> list[Entry]:
    here = ask.table.is_factory or ask.table.environment == ask.context['environment']
    main_session = ask.context['launch'] == 'main_session'

    def reachable(entry: Entry) -> bool:
        route, reach = entry.route, entry.route['reach']
        return (
            here
            and route['harness'] in ask.context['harnesses']
            and reach['status'] == 'reachable'
            and not ask.passed(reach['expires'])
            and (main_session or not route['main_session_only'])
        )

    return run.keep(entries, 'reach', 'no_route_in_reach', reachable)


def step_grants(ask: Ask, run: Run, entries: list[Entry]) -> list[Entry]:
    mode = ask.policy['stale_file']['mode'] if ask.file_age is not None else None
    if mode == 'refuse':
        run.empty_detail = {'age_days': ask.file_age}
        return run.keep(entries, 'stale', 'registry_stale', lambda entry: False)
    kept = []
    for entry in entries:
        # A route whose grants never admit goes on, and leaves at step 4.
        admitting = [g for g in entry.route['grants'] if g['status'] in ADMITTING]
        current = [g for g in admitting if not ask.passed(g['expires'])]
        counted = [
            g for g in current if mode != 'defaults_only' or g['basis'] == 'operating_default'
        ]
        if admitting and not current:
            run.excluded['expired'] += 1
        elif current and not counted:
            run.excluded['stale'] += 1
        else:
            kept.append(replace(entry, grants=tuple(counted)))
    if not kept and run.excluded['stale']:
        run.empty_reason, run.empty_detail = 'registry_stale', {'age_days': ask.file_age}
    elif not kept:
        run.empty_reason = 'no_route_for_role_class'
        run.empty_detail = {'cause': 'all_grants_expired'}
    return kept


def step_data(ask: Ask, run: Run, entries: list[Entry]) -> list[Entry]:
    data = ask.context.get('data', 'private')
    return run.keep(entries, 'data', 'no_route_for_data', lambda e: data in e.route['data'])


def step_role_class(ask: Ask, run: Run, entries: list[Entry]) -> list[Entry]:
    exhausted = ask.escalating and ask.measure['failed_class'] == 'open'
    failed_key = failed_model_key(ask, run) if ask.escalating else None

    def stays(entry: Entry) -> bool:
        return entry.grant is not None and not exhausted and entry.route['model_key'] != failed_key

    admitted = [admit(ask, run.effective_class, entry) for entry in entries]
    reason = 'escalation_exhausted' if exhausted else 'no_route_for_role_class'
    return run.keep(admitted, 'role_class', reason, stays)


def failed_model_key(ask: Ask, run: Run) -> str | None:
    """The key of the model that failed, from the request or from the file's own route."""
    if 'failed_model_key' in ask.measure:
        return ask.measure['failed_model_key']
    failed = ask.measure['failed_route']
    for route in ask.table.routes:
        if route['id'] == failed:
            return route['model_key']
    run.warnings['failed_route_unknown'] = {'failed_route': failed}
    return None


def admit(ask: Ask, cls: str, entry: Entry) -> Entry:
    """The entry with the grant that admits it, or as it came when none does.

    A full admission counts before an exception; then the exact role group before `*`, the
    lowest class, and qualified before inherited before provisional."""
    grants = sorted(
        (g for g in entry.grants if g['roles'] in (ask.group, '*')),
        key=lambda g: (g['roles'] == '*', _rank(g['class']), -ADMITTING.index(g['status'])),
    )
    for grant in grants:
        if grant['status'] != 'provisional' and _rank(grant['class']) >= _rank(cls):
            return replace(entry, grant=grant)
    for grant in grants:
        if gate_exception(ask, cls, grant):
            return replace(entry, grant=grant, first_attempt_only=True)
        if second_reader(ask, grant):
            return replace(entry, grant=grant, first_attempt_only=True, second_reader=True)
    return entry


def gate_exception(ask: Ask, cls: str, grant: dict) -> bool:
    """A first attempt under an independent gate, on work that can be undone, may take a route
    that is only provisional, or one admitted a class below (never below the floor)."""
    measure = ask.measure
    if not (
        ask.policy['gate_exception']['enabled']
        and measure['judge'] == 'independent_gate'
        and measure['reversible']
        and measure['attempt'] == 'first'
    ):
        return False
    if grant['status'] == 'provisional':
        return ask.group != 'review' and _rank(grant['class']) >= _rank(cls)
    one_below = _rank(grant['class']) == _rank(cls) - 1
    return one_below and _rank(grant['class']) >= _rank(class_floor(ask))


def second_reader(ask: Ask, grant: dict) -> bool:
    """A provisional route may give a review a second reading when the request asks for one."""
    return (
        ask.measure.get('second_reader', False)
        and ask.measure['role'] == 'review'
        and ask.measure['attempt'] == 'first'
        and ask.policy['review']['second_reader'] == 'on_request'
        and grant['status'] == 'provisional'
        and _rank(grant['class']) >= _rank('bounded')
    )


def step_effort(ask: Ask, run: Run, entries: list[Entry]) -> list[Entry]:
    asked = ask.measure['effort']
    present = {entry.route['intent'] for entry in entries}
    used = asked
    if asked not in present and ask.policy['effort']['fallback'] == 'nearest':
        used = next(intent for intent in NEAREST_INTENT if intent in present)
        run.warnings['effort_substituted'] = {'asked': asked, 'used': used}
    kept = run.keep(entries, 'effort', 'no_route_for_effort', lambda e: e.route['intent'] == used)
    if not kept:
        run.empty_detail = {'available_intents': [i for i in INTENTS if i in present]}
    return kept


def step_families(ask: Ask, run: Run, entries: list[Entry]) -> list[Entry]:
    out = {family_key(name) for name in excluded_families(ask.context, ask.policy)}
    return run.keep(
        entries,
        'families',
        'only_excluded_families',
        lambda e: family_key(e.route['family']) not in out,
    )


def family_key(name: str) -> str:
    """What two family names are compared by: a person writes them in a request or a policy,
    so neither letter case nor surrounding space tells one from another."""
    return name.strip().casefold()


def excluded_families(context: dict, policy: dict) -> list[str]:
    """The names excluded by the request and by the policy, as they were written."""
    return [*context.get('exclude_families', []), *policy['families']['exclude']]


def unmatched_exclusions(request: dict, setup: Setup) -> list[str]:
    """The excluded names that no route of the routes file has as its family, each once: most
    likely misspelt, and then excluding nothing. None with the factory table: it holds one
    family, so almost any other name would get a line on every call. A misspelt name of that
    one family is therefore not said."""
    if setup.table.is_factory:
        return []
    known = {family_key(route['family']) for route in setup.table.routes}
    names = {}
    for name in excluded_families(request['context'], setup.policy):
        names.setdefault(family_key(name), name)
    return [name for key, name in names.items() if key not in known]


def step_money(ask: Ask, run: Run, entries: list[Entry]) -> list[Entry]:
    """The subscription's headroom, the ceiling left, and the order of the list."""
    entries = sorted(entries, key=lambda entry: order_key(ask, run.effective_class, entry))
    assumed = ask.policy['headroom']['assume_when_absent']
    if not ask.context.get('subscription_headroom', assumed):
        run.waiting = [
            {'route': entry.route['id'], 'reason': 'subscription_exhausted'}
            for entry in entries
            if entry.on_subscription
        ]
        entries = [entry for entry in entries if not entry.on_subscription]
    left = ceiling_left(ask)

    def affordable(entry: Entry) -> bool:
        if entry.on_subscription:
            return True
        if left <= 0:
            return False
        cost = measured_cost(ask, run.effective_class, entry.route)
        if cost is None:
            return ask.policy['order']['unknown_cost'] == 'warn'
        return _decimal(cost) <= left

    reason = 'subscription_exhausted' if run.waiting else 'above_ceiling'
    kept = run.keep(entries, 'ceiling', reason, affordable)
    money = [entry.route for entry in kept if not entry.on_subscription]
    unknown = [r['id'] for r in money if measured_cost(ask, run.effective_class, r) is None]
    if kept and run.waiting:
        run.warnings['subscription_waiting'] = None
    if len(money) < len(kept) and 'subscription_headroom' not in ask.context:
        run.warnings['headroom_assumed'] = None
    if money and 'spent_today_usd' not in ask.context:
        run.warnings['daily_spend_unknown'] = None
    if unknown:
        run.warnings['cost_unknown'] = {'routes': unknown}
    return kept


def ceiling_left(ask: Ask) -> Decimal:
    """What this task may still spend: its own ceiling less what it spent, and never more than
    the day's ceiling less the day's spend."""
    ceilings, context = ask.policy['ceilings'], ask.context
    task = _decimal(ceilings['per_task_usd'])
    if 'max_usd' in context:
        task = min(task, _decimal(context['max_usd']))
    day = _decimal(ceilings['per_day_usd']) - _decimal(context.get('spent_today_usd', 0))
    return min(task - _decimal(context['spent_usd']), day)


def _decimal(number: float) -> Decimal:
    """The number as it was written, so that 5 less 4.9 leaves 0.1."""
    return Decimal(str(number))


def measured_cost(ask: Ask, cls: str, route: dict) -> float | None:
    """The cost per accepted task measured for this role group and this class, or None."""
    for row in route['cost']['measured']:
        if (row['role_group'], row['class']) == (ask.group, cls):
            return row['usd_per_accepted_task']
    return None


def order_key(ask: Ask, cls: str, entry: Entry) -> tuple:
    """The order of the list, each part ascending; the identifier makes it total. A second
    reader comes after an avoided family: avoiding is a preference, and being only a second
    reader is a limit on what the route may do."""
    route = entry.route
    cost = None if entry.on_subscription else measured_cost(ask, cls, route)
    price = route['cost']['list_usd_per_mtok'] or {'output': None, 'input': None}
    return (
        entry.second_reader,
        is_avoided(ask, route),
        entry.on_subscription != ask.policy['order']['subscription_first'],
        entry.first_attempt_only and ask.policy['gate_exception']['order'] == 'after',
        _rank(entry.grant['class']),
        _none_last(cost),
        _none_last(price['output']),
        _none_last(price['input']),
        route['id'],
    )


def _none_last(number: float | None) -> tuple:
    return (number is None, number or 0)


def is_avoided(ask: Ask, route: dict) -> bool:
    avoided = [*ask.context['avoid_families'], *ask.policy['families']['avoid']]
    return family_key(route['family']) in {family_key(name) for name in avoided}


STEPS = (
    step_reach,
    step_grants,
    step_data,
    step_role_class,
    step_effort,
    step_families,
    step_money,
)


# --- From the steps to a response. ---


def run_steps(ask: Ask) -> Run:
    """Apply the steps in order, up to the first that leaves no route."""
    run = Run()
    effective_class(ask, run)
    standing_warnings(ask, run)
    entries = [Entry(route) for route in ask.table.routes]
    for step in STEPS:
        entries = step(ask, run, entries)
        if not entries:
            break
    run.candidates = [candidate(ask, run.effective_class, entry) for entry in entries]
    return run


def candidate(ask: Ask, cls: str, entry: Entry) -> dict:
    """The entry as the response lists it, but for its escalation."""
    route, grant = entry.route, entry.grant
    cost = None if entry.on_subscription else measured_cost(ask, cls, route)
    known = 'subscription' if entry.on_subscription else 'unknown' if cost is None else 'measured'
    marks = {'avoided': is_avoided(ask, route), 'second_reader': entry.second_reader}
    return {
        'route': route['id'],
        **{key: route[key] for key in ROUTE_PARTS},
        'status': grant['status'],
        'basis': grant['basis'],
        'class': grant['class'],
        'expected_cost_usd': cost,
        'cost_basis': known,
        'first_attempt_only': entry.first_attempt_only,
        'reason': admission_reason(ask, cls, entry, known),
        **{key: True for key, holds in marks.items() if holds},
    }


def admission_reason(ask: Ask, cls: str, entry: Entry, cost_basis: str) -> str:
    grant = entry.grant
    if entry.second_reader:
        return 'provisional, as a second reader only'
    if entry.first_attempt_only:
        how = 'provisional' if grant['status'] == 'provisional' else 'one class below'
        return f'{how}, first attempt under an independent gate'
    above = grant['class'] != cls
    asked = 'asked' if cls == ask.measure['class'] else 'required'
    if grant['basis'] == 'operating_default':
        said = f'operating default {"above" if above else "at"} the class {asked}'
    else:
        said = f'{grant["status"]} for {ask.group.replace("_", " ")}'
        said += f' above the class {asked}' if above else ''
    return said + {'measured': ', within the ceiling', 'unknown': ', cost unknown'}.get(
        cost_basis, ''
    )


def escalation(ask: Ask, failed: dict) -> dict:
    """Where to go once when this candidate fails its gate: the first candidate of the same
    request asked again as an escalation from it."""
    if ask.escalating or ask.policy['escalation']['max'] == 0:
        return {'route': None, 'empty_reason': 'already_escalated'}
    if failed['class'] == 'open':
        return {'route': None, 'empty_reason': 'open_class'}
    measure = {
        **ask.measure,
        'attempt': 'escalation',
        'failed_route': failed['route'],
        'failed_class': failed['class'],
        'failed_model_key': failed['model_key'],
    }
    run = run_steps(replace(ask, measure=measure))
    if not run.candidates:
        return {'route': None, 'empty_reason': run.empty_reason}
    return {key: run.candidates[0][key] for key in ('route', 'status', 'class', 'currency')}


def answer(raw: dict, setup: Setup, now: datetime) -> dict:
    """The response to a request as received: resolved, or refused at step 0."""
    problems = request_problems(raw) or contradictions(raw)
    if problems:
        detail = {'message': '; '.join(problems)}
        return response(raw, Run.refused('incomplete_measure', detail), setup, now)
    if setup.refusal:
        refused = Run.refused(setup.refusal.reason, setup.refusal.detail)
        return response(raw, refused, setup, now)
    request = canonical_request(raw)
    ask = Ask(request['measure'], request['context'], setup.table, setup.policy, now.date())
    run = run_steps(ask)
    for listed in run.candidates:
        listed['escalation'] = escalation(ask, listed)
    return response(request, run, setup, now)


def contradictions(request: dict) -> list[str]:
    """The two class questions, when the request answers them, must give its class."""
    answers = request['measure'].get('answers')
    if answers is None:
        return []
    follows = 'enumerated' if answers['itemised'] else 'bounded'
    if answers['open_decision']:
        follows = 'open'
    if follows == request['measure']['class']:
        return []
    return [f'measure.class: the answers give {follows}']


def canonical_request(request: dict) -> dict:
    """The request with the schema's defaults filled and other absent fields left absent."""
    return {**request, 'context': {**CONTEXT_DEFAULTS, **request['context']}}


def response(request: dict, run: Run, setup: Setup, now: datetime) -> dict:
    provenance = {
        'registry': setup.table.registry,
        'source_commit': setup.table.source_commit,
        'rules': RULES,
        'file_schema': setup.table.schema,
        'policy_digest': f'sha256:{digest(setup.policy)}',
    }
    detail = {} if run.empty_detail is None else {'empty_detail': run.empty_detail}
    return {
        'schema': RESPONSE_SCHEMA,
        'resolved_at': stamp(now),
        'request': request,
        'candidates': run.candidates,
        'waiting': run.waiting,
        'effective_class': run.effective_class,
        'class_basis': run.class_basis,
        'excluded': run.excluded,
        'warnings': [
            {'code': code, **({'detail': run.warnings[code]} if run.warnings[code] else {})}
            for code in WARNINGS
            if code in run.warnings
        ],
        'empty_reason': run.empty_reason,
        **detail,
        'provenance': provenance,
        'prediction_id': prediction_id(request, provenance),
    }


def prediction_id(request: dict, provenance: dict) -> str:
    """A digest of the resolution: the same request against the same file and policy has the
    same identifier on every system, whenever it is asked."""
    parts = ('policy_digest', 'registry', 'rules', 'source_commit')
    return 'p-' + digest({**{key: provenance[key] for key in parts}, 'request': request})[:12]


def digest(value: object) -> str:
    return hashlib.sha256(compact(value).encode('utf-8')).hexdigest()


def compact(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


# --- What is recorded, and what is read back from it. ---


def ledger_name(now: datetime) -> str:
    return f'outcomes/{now:%Y-%m}.jsonl'


def resolution_line(response: dict) -> dict:
    """The ledger line of a response. A refused request is whatever was received, and the ledger
    holds no text of a task: the line keeps the part of it that the contract admits. The
    prediction id is still that of the whole input."""
    request = admitted_part(response['request'])
    measure, context = request.get('measure', {}), request.get('context', {})
    parts = ('route', 'class', 'basis', 'first_attempt_only')
    return {
        'schema': OUTCOME_SCHEMA,
        'kind': 'resolution',
        'recorded_at': response['resolved_at'],
        'environment': context.get('environment', ''),
        'task_ref': context.get('task_ref'),
        'request': request,
        'role_group': ROLE_GROUPS.get(measure.get('role')),
        'candidates': [{key: c[key] for key in parts} for c in response['candidates']],
        **{
            key: response[key]
            for key in ('prediction_id', 'effective_class', 'class_basis', 'empty_reason')
        },
    }


def outcome_line(given: dict, now: datetime) -> dict:
    """The ledger line of a caller's outcome; ValueError when the two make no valid line. The
    contract leaves `tokens` and `request` open; here they hold counts, and a request."""
    filled = {'schema': OUTCOME_SCHEMA, 'kind': 'outcome', 'recorded_at': stamp(now)}
    line = {**given, **filled}
    problems = outcome_problems(line)
    if not problems:
        problems = _counts(line.get('tokens'), 'tokens')
        request = line.get('request', {})
        if admitted_part(request) != request:
            problems.append('request: holds what the request contract does not admit')
    return _completed(line, given, filled, problems)


def _counts(value: object, where: str) -> list[str]:
    if isinstance(value, dict):
        return [p for key, item in value.items() for p in _counts(item, f'{where}.{key}')]
    return _or_null(_number(0))(value, where)


def owner_wait_record(given: dict, now: datetime) -> dict:
    """The record that opens a matter for the owner; ValueError as for an outcome."""
    filled = {'schema': OWNER_WAIT_SCHEMA, 'raised_at': stamp(now), 'status': 'open'}
    named = {'kind': given.get('kind'), 'subject': given.get('subject'), 'raised_at': stamp(now)}
    line = {'id': f'w-{digest(named)[:12]}', **given, **filled}
    problems = owner_wait_problems(line) + [
        f'{key}: this command only opens a record'
        for key in ('answer', 'answered_at')
        if given.get(key) is not None
    ]
    return _completed(line, given, filled, problems)


def _completed(line: dict, given: dict, filled: dict, problems: list[str]) -> dict:
    problems = [f'{key}: filled by the command' for key in filled if key in given] + problems
    if problems:
        raise ValueError('; '.join(problems))
    return line


@dataclass
class DaySpend:
    """What the ledger says of one UTC day."""

    lines: int = 0  # outcomes that state a cost
    total: Decimal = Decimal(0)
    uncosted: list[str] = field(default_factory=list)  # the routes of those that state none
    unread: int = 0  # lines of the whole ledger that are no ledger lines


def day_spend(ledger: bytes, day: date) -> DaySpend:
    spend = DaySpend()
    for raw in filter(None, ledger.split(b'\n')):
        try:
            line = parse_json(raw)
            if outcome_problems(line):
                raise ValueError('no ledger line')
            on_the_day = utc_day(line['recorded_at']) == day
        except ValueError:
            spend.unread += 1
            continue
        if not on_the_day or line['kind'] != 'outcome':
            continue
        if line.get('cost_usd') is None:
            spend.uncosted.append(line['route_run'])
        else:
            spend.lines += 1
            spend.total += _decimal(line['cost_usd'])
    return spend


def recorded_responses(data: bytes) -> list[dict]:
    """The responses a file holds: itself, or one per `[[model_routes]]` table of a series
    file. ValueError when there is none, or one that `verify` cannot read."""
    try:
        found = [parse_json(data)]
    except (RepeatedKeyError, TooDeepError):  # JSON, so there is no TOML to look for
        raise
    except ValueError:
        found = [parse_json(text.encode('utf-8')) for text in _series_blocks(data)]
    for response in found:
        problems = _RECORDED(response, '')
        if problems:
            raise ValueError('; '.join(problems))
        parse_now(response['resolved_at'])
    return found


def _series_blocks(data: bytes) -> list[str]:
    try:
        blocks = tomllib.loads(data.decode('utf-8')).get('model_routes')
    except (ValueError, RecursionError):
        raise ValueError('neither a response in JSON nor a series file in TOML') from None
    if not blocks:
        raise ValueError('a series file with no [[model_routes]] table')
    problems = _list(_object({'response': _TEXT}, closed=False))(blocks, 'model_routes')
    if problems:
        raise ValueError('; '.join(problems))
    return [block['response'] for block in blocks]


def verify_problems(recorded: list[dict], setup: Setup, now: datetime) -> list[dict]:
    """Why these recorded lists no longer hold; the codes are listed at the top."""
    problems = []
    if setup.refusal:
        reason = f'{setup.refusal.detail["file"]} file: {setup.refusal}'
        problems.append({'code': 'invalid_file', 'route': None, 'reason': reason})
    return problems + [p for each in recorded for p in recorded_list_problems(each, setup, now)]


def recorded_list_problems(recorded: dict, setup: Setup, now: datetime) -> list[dict]:
    """Its date, the file it came from, and each candidate that the file and the policy in force
    do not admit for the request it answered. With a file that cannot be used, nothing can be
    said of the candidates."""
    context = recorded['request'].get('context')
    task = context.get('task_ref') if isinstance(context, dict) else None
    task = task or recorded['prediction_id']
    problems = []

    def problem(code: str, reason: str, route: str | None = None) -> None:
        problems.append({'code': code, 'route': route, 'reason': f'{task}: {reason}'})

    resolved = parse_now(recorded['resolved_at'])
    age = (now.date() - resolved.date()).days
    most = setup.policy['verify']['max_list_age_days']
    if age > most:
        problem('list_too_old', f'resolved {age} days ago, above {most}')
    if resolved - now > timedelta(days=1):
        problem('resolved_in_the_future', f'resolved at {stamp(resolved)}, and it is {stamp(now)}')
    if setup.refusal:
        return problems
    if setup.table.is_factory and recorded.get('provenance', {}).get('file_schema'):
        problem('no_routes_file', 'the list came from a routes file, and there is none here')
    admitted = admitted_routes(recorded['request'], setup, now)
    for held in recorded['candidates']:
        route = admitted.get(held['route'])
        if route is None:
            reason = 'no longer admitted for the recorded request'
        elif route.get('second_reader') and not held.get('second_reader'):
            reason = 'now admitted as a second reader only'
        elif route['first_attempt_only'] and not held['first_attempt_only']:
            reason = 'now admitted for a first attempt only'
        else:
            continue
        problem('not_admitted', reason, held['route'])
    return problems


def admitted_routes(request: dict, setup: Setup, now: datetime) -> dict[str, dict]:
    """Each route a fresh resolution lists or holds waiting, by its identifier, as a candidate.
    Headroom alone decides which of the two a route gets, and `waiting` does not say how it is
    admitted: asked with headroom, the resolution lists both kinds."""
    if isinstance(request.get('context'), dict):
        request = {**request, 'context': {**request['context'], 'subscription_headroom': True}}
    return {entry['route']: entry for entry in answer(request, setup, now)['candidates']}


# --- The shell: files, streams, the command line. ---

LOCATIONS = {
    'routes': ('MODEL_ROUTES_FILE', 'XDG_CONFIG_HOME', '.config', 'model-routes/routes.json'),
    'policy': ('MODEL_ROUTES_POLICY', 'XDG_CONFIG_HOME', '.config', 'model-routes/policy.toml'),
    'state': ('MODEL_ROUTES_STATE', 'XDG_STATE_HOME', '.local/state', 'model-routes'),
}

WITHOUT = {
    'routes': 'the factory table answers',
    'policy': 'no machine-local policy applies',
}


def locate(kind: str, env: Mapping[str, str], home: Callable[[], Path]) -> Path:
    """Where the file or folder of this kind is, by the first variable set and not empty."""
    variable, xdg, under_home, name = LOCATIONS[kind]
    if env.get(variable):
        return Path(env[variable])
    base = env.get(xdg)
    return (Path(base) if base else home() / under_home) / name


def state_folder(env: Mapping[str, str]) -> Path:
    """Where the ledger is; FileNotFoundError when there is no such place: no home folder is
    known, or a variable names a path that would be another folder in each working folder."""
    for variable in LOCATIONS['state'][:2]:
        if env.get(variable):
            if not Path(env[variable]).is_absolute():
                why = f'{variable} is not an absolute path ({env[variable]})'
                raise FileNotFoundError(f'{why}, so there is no state folder')
            break
    try:
        return locate('state', env, Path.home)
    except RuntimeError:
        raise FileNotFoundError('no home folder is known, so there is no state folder') from None


def read_source(kind: str, env: Mapping[str, str]) -> bytes | RefusalError | None:
    """The bytes of the file of this kind; None when it is absent, which is said on standard
    error when its variable names it, or when the home folder it would be in is unknown. One
    that is there and cannot be read is refused, since answering from the defaults would hide
    it."""
    try:
        path = locate(kind, env, Path.home)
    except RuntimeError:  # what Path.home() raises when the system names no home folder
        warn(f'no home folder is known, so there is no {kind} file: {WITHOUT[kind]}')
        return None
    try:
        return path.read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        variable = LOCATIONS[kind][0]
        if env.get(variable):
            warn(f'{variable} names an absent file, {path}: {WITHOUT[kind]}')
        return None
    except OSError:
        return RefusalError('invalid_file', {'file': kind, 'message': 'cannot be read'})


def read_object(source: str) -> dict:
    """The object received, from a path or `-`; ValueError when it is no JSON object."""
    try:
        data = sys.stdin.buffer.read() if source == '-' else Path(source).read_bytes()
    except OSError as exc:
        raise ValueError(exc.strerror or 'cannot be read') from None
    value = parse_json(data)
    if not isinstance(value, dict):
        raise ValueError('not a JSON object')
    return value


def current_setup(env: Mapping[str, str]) -> Setup:
    """The table and the policy in force here; a file that cannot be used is named."""
    setup = load_setup(
        json.loads(FACTORY.read_text(encoding='utf-8')),
        read_source('routes', env),
        read_source('policy', env),
    )
    if setup.refusal:
        kind = setup.refusal.detail['file']
        warn(f'{kind} file {locate(kind, env, Path.home)}: {setup.refusal}')
    return setup


def append_line(path: Path, record: dict) -> str:
    """Append a record to a file of JSON lines and return the line; OSError when it cannot.

    Appending alone loses lines on Windows when several processes do it, so a lock serialises
    the writers. The file is opened and closed outside the lock: those are the slow parts, and
    writers held up by them starve. There is no buffer, which could write once more on closing,
    after the lock. A last line that some writer left unfinished is closed first."""
    line = compact(record) + '\n'
    data = line.encode('utf-8')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b', buffering=0) as lines, locked(path):
        if lines.seek(0, os.SEEK_END):
            lines.seek(-1, os.SEEK_END)
            if lines.read(1) != b'\n':
                data = b'\n' + data
        written = lines.write(data)
        if written != len(data):
            raise OSError(f'{written} of {len(data)} bytes were written to {path}')
    return line


@contextmanager
def locked(path: Path) -> Iterator[None]:
    """Hold the lock of this file: an operating-system lock on `<name>.lock` beside it, which a
    process that dies releases. TimeoutError after LOCK_WAIT_SECONDS."""
    beside = path.with_name(path.name + '.lock')
    deadline = time.monotonic() + LOCK_WAIT_SECONDS
    with beside.open('ab') as lock:
        while not _take(lock.fileno()):
            if time.monotonic() >= deadline:
                raise TimeoutError(f'{beside} is held by another process')
            time.sleep(random.uniform(0.001, 0.01))  # noqa: S311 - spreads the waiting writers
        try:
            yield
        finally:
            _release(lock.fileno())


# Nothing is ever written to a lock file, so its position stays 0 and byte 0 is the lock.
def _take(descriptor: int) -> bool:
    try:
        if os.name == 'nt':
            msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (BlockingIOError, PermissionError):
        return False
    return True


def _release(descriptor: int) -> None:
    if os.name == 'nt':
        msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
    else:
        fcntl.flock(descriptor, fcntl.LOCK_UN)


def command_resolve(args: argparse.Namespace, env: Mapping[str, str]) -> int:
    try:
        request = read_object(args.request)
    except ValueError as exc:
        warn(f'request {args.request}: {exc}')
        return 2
    now, setup = _now(args), current_setup(env)
    result = answer(request, setup, now)
    if result['effective_class'] is not None:  # not refused at step 0
        for name in unmatched_exclusions(request, setup):
            warn(f'excluded family {name!a} is no family of the routes file')
    emit_json(result)
    if not args.no_record:
        try:
            append_line(state_folder(env) / ledger_name(now), resolution_line(result))
        except Exception as exc:  # the answer is out: nothing here may change it
            warn(f'no line in the ledger: {type(exc).__name__}: {exc}')
    return 0


def command_check(args: argparse.Namespace, env: Mapping[str, str]) -> int:
    try:
        path = args.path or locate('routes', env, Path.home)
    except RuntimeError:
        warn('no home folder is known, so there is no routes file to check')
        return 1
    try:
        parse_table(path.read_bytes())
    except OSError as exc:
        warn(f'{path}: {exc.strerror or "cannot be read"}')
        return 1
    except RefusalError as refusal:
        warn(f'{path}: {refusal}')
        return 1
    emit(f'ok: {path}\n')
    return 0


def command_record(args: argparse.Namespace, env: Mapping[str, str]) -> int:
    now = _now(args)
    make, name = outcome_line, ledger_name(now)
    if args.owner_wait:
        make, name = owner_wait_record, 'owner-wait.jsonl'
    try:
        line = make(read_object(args.input), now)
    except ValueError as exc:
        warn(f'input {args.input}: {exc}')
        return 2
    try:
        written = append_line(state_folder(env) / name, line)
    except OSError as exc:
        warn(f'no line in the ledger: {exc}')
        return 1
    emit(written)
    return 0


def read_ledger(env: Mapping[str, str], now: datetime) -> bytes:
    """The ledger of this month, empty when there is none. A state folder that is named and is
    not there, or that has no home folder to be in, is said on standard error."""
    variable = LOCATIONS['state'][0]
    try:
        folder = state_folder(env)
    except FileNotFoundError as exc:
        warn(f'{exc}: nothing is recorded there')
        return b''
    if env.get(variable) and not folder.is_dir():
        warn(f'{variable} names no existing folder, {folder}: nothing is recorded there')
    try:
        return (folder / ledger_name(now)).read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        return b''


def command_spend(args: argparse.Namespace, env: Mapping[str, str]) -> int:
    now = _now(args)
    try:
        ledger = read_ledger(env, now)
    except OSError as exc:
        warn(f'the ledger cannot be read: {exc}')
        return 1
    spend = day_spend(ledger, now.date())
    if spend.unread:
        warn(f'{spend.unread} lines of the ledger cannot be read and are not in the sum')
    if spend.uncosted:
        paid = {r['id'] for r in current_setup(env).table.routes if r['currency'] == 'usd'}
        missing = [route for route in spend.uncosted if route in paid]
        if missing:
            names = ', '.join(sorted(set(missing)))
            warn(f'{len(missing)} outcomes on paid routes state no cost: {names}')
    emit_json(
        {
            'date': f'{now:%Y-%m-%d}',
            'lines': spend.lines,
            'spent_today_usd': float(spend.total),
            'outcomes_without_cost': len(spend.uncosted),
        }
    )
    return 0


def command_verify(args: argparse.Namespace, env: Mapping[str, str]) -> int:
    try:
        recorded = recorded_responses(args.path.read_bytes())
    except OSError as exc:
        warn(f'{args.path}: {exc.strerror or "cannot be read"}')
        return 2
    except ValueError as exc:
        warn(f'{args.path}: {exc}')
        return 2
    now, setup = _now(args), current_setup(env)
    if setup.table.is_factory and not setup.refusal:
        warn('there is no routes file here: compared with the factory table')
    problems = verify_problems(recorded, setup, now)
    emit_json({'ok': not problems, 'problems': problems})
    return 1 if problems else 0


def emit_json(value: object) -> None:
    emit(json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + '\n')


def emit(text: str) -> None:
    """Standard output as bytes: UTF-8 and LF whatever the platform's text mode does."""
    sys.stdout.buffer.write(text.encode('utf-8'))
    sys.stdout.buffer.flush()


def warn(message: str) -> None:
    print(f'model-routes: {message}', file=sys.stderr)


def _clock(text: str) -> datetime:
    try:
        return parse_now(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from None


def _now(args: argparse.Namespace) -> datetime:
    return args.now or datetime.now(timezone.utc)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='model_routes.py', allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    clock = argparse.ArgumentParser(add_help=False)
    clock.add_argument('--now', type=_clock, metavar='TIME', help='default: the system clock')

    def add(name: str, run: Callable, about: str, *parents, more='') -> argparse.ArgumentParser:
        whole = f'{about[0].upper()}{about[1:]}. {more}'
        command = commands.add_parser(name, help=about, description=whole, parents=parents)
        command.set_defaults(run=run)
        return command

    resolve = add(
        'resolve',
        command_resolve,
        'list the routes a request may take',
        clock,
        more=f'After the answer it may wait up to {LOCK_WAIT_SECONDS} seconds for the lock of the '
        'ledger; --no-record avoids that.',
    )
    resolve.add_argument('--request', default='-', metavar='PATH', help='default: standard input')
    resolve.add_argument('--no-record', action='store_true', help='leave no line in the ledger')
    check = add('check', command_check, 'say whether a routes file can be used')
    check.add_argument('path', nargs='?', type=Path, help='default: the routes file in use')
    record = add(
        'record',
        command_record,
        'append what came of a run to the ledger',
        clock,
        more='`tokens` holds numbers and `request` what the request contract admits. The other '
        'texts, the keys of `tokens` included, are free: keep them to names, never the text of '
        'a task.',
    )
    record.add_argument('--input', default='-', metavar='PATH', help='default: standard input')
    record.add_argument(
        '--owner-wait', action='store_true', help='record a matter that waits for the owner'
    )
    add(
        'spend',
        command_spend,
        'sum the costs recorded this UTC day',
        clock,
        more='Exits 0 with the sum, and 1 with none when the ledger is there and cannot be read.',
    )
    verify = add(
        'verify',
        command_verify,
        'say whether a recorded list still holds',
        clock,
        more='The recorded escalation is not checked: resolve again before escalating. Nor are '
        'the routes the list held waiting, or a change of the currency of a route.',
    )
    verify.add_argument('path', type=Path, help='a response, or a TOML series file')
    return parser


def main(argv: list[str] | None = None) -> int:
    # Diagnostics are ASCII whatever a path or a key holds.
    sys.stderr.reconfigure(encoding='ascii', errors='backslashreplace')
    args = build_parser().parse_args(argv)
    try:
        return args.run(args, os.environ)
    except Exception as exc:
        warn(f'internal error: {type(exc).__name__}: {exc}')
        return 1


if __name__ == '__main__':
    sys.exit(main())
