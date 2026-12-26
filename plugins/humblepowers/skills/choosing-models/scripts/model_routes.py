#!/usr/bin/env python3
"""Choose a model route for a task: read a request and a routes file, write a list.

    python model_routes.py check [PATH]

`check` says whether a routes file is one the command can use.

The contracts are the JSON Schemas of `../contracts/model-routes.schemas.json`. This file
needs nothing outside the standard library (Python 3.11 or later), so it validates requests,
files and policy with its own tables below; the test module holds the two to one corpus.

Where files are found (the first location that is set wins; a file absent there is an
absent file, never a reason to look in the next location):

    routes file   $MODEL_ROUTES_FILE,   $XDG_CONFIG_HOME/model-routes/routes.json,
                  ~/.config/model-routes/routes.json
    local policy  $MODEL_ROUTES_POLICY, $XDG_CONFIG_HOME/model-routes/policy.toml,
                  ~/.config/model-routes/policy.toml

Layout: pure functions first (validate, load), then the shell that owns files, streams and
the command line. Nothing here calls a model or uses the network.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from collections.abc import Callable, Mapping
from datetime import date, datetime, timezone
from pathlib import Path

FILE_SCHEMA = 'model-routes.file/1'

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
ADMITTING = ('provisional', 'inherited', 'qualified')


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


def _text(least: int = 0, pattern: str | None = None) -> Check:
    def check(value, where):
        if not isinstance(value, str):
            return [f'{where}: not a string']
        if len(value) < least:
            return [f'{where}: shorter than {least}']
        if pattern and not re.fullmatch(pattern, value):
            return [f'{where}: does not match {pattern}']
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


def _object(required: Mapping[str, Check], optional: Mapping[str, Check] | None = None) -> Check:
    known = {**required, **(optional or {})}

    def check(value, where):
        if not isinstance(value, dict):
            return [f'{where or "the document"}: not an object']
        place = f'{where}.' if where else ''
        problems = [f'{place}{key}: missing' for key in required if key not in value]
        for key, item in value.items():
            if key in known:
                problems += known[key](item, place + key)
            else:
                problems.append(f'{place}{key}: unknown key')
        return problems

    return check


_TEXT = _text()
_TEXTS = _list(_TEXT)
_CLASS = _one_of(*CLASSES)
_MONEY = _number(0)
_DAYS = _number(1, whole=True)
_CURRENCY = _one_of('subscription', 'usd')
_DATA = _one_of('public', 'private')

_MEASURE = _object(
    {
        'role': _one_of(*ROLE_GROUPS),
        'class': _CLASS,
        'effort': _one_of(*INTENTS),
        'reversible': _flag,
        'public': _flag,
        'judge': _one_of('independent_gate', 'agent_review', 'none'),
        'attempt': _one_of('first', 'repair', 'escalation'),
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
        'task_ref': _text(pattern=r'[A-Za-z0-9._:/#-]{1,80}'),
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
        'expires': _or_null(_TEXT),
    },
    {
        'tasks': _number(0, whole=True),
        'passed': _number(0, whole=True),
        'record': _TEXT,
        'tested': _TEXT,
    },
)
_COST = _object(
    {
        'list_usd_per_mtok': _or_null(
            _object({'input': _number(), 'output': _number(), 'as_of': _TEXT})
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
                'checked': _TEXT,
                'expires': _or_null(_TEXT),
            }
        ),
        'grants': _list(_GRANT),
        'cost': _COST,
    }
)
_FILE = _object(
    {
        'schema': _one_of(FILE_SCHEMA),
        'registry': _TEXT,
        'source_commit': _TEXT,
        'environment': _TEXT,
        'rules': _TEXT,
        'policy': _POLICY,
        'routes': _list(_ROUTE),
    },
    {'generated': _one_of(True), 'defaults_review_by': _or_null(_TEXT)},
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


def file_problems(value: object) -> list[str]:
    """What keeps a value from being a `model-routes.file/1`."""
    return _FILE(value, '')


def policy_problems(value: object) -> list[str]:
    """What keeps a value from being the `policy` of a `model-routes.file/1`."""
    return _POLICY(value, '')


# --- Dates. Every comparison is between UTC days. ---

_STAMP = r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z'


def utc_day(text: str) -> date:
    """The UTC day of `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM:SSZ`; ValueError on another form."""
    if re.fullmatch(_STAMP, text, re.ASCII):
        return parse_now(text).date()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', text, re.ASCII):
        return date.fromisoformat(text)
    raise ValueError(f'{text!r} is not a date')


def parse_now(text: str) -> datetime:
    if not re.fullmatch(_STAMP, text, re.ASCII):
        raise ValueError(f'{text!r} is not YYYY-MM-DDTHH:MM:SSZ')
    return datetime.strptime(text, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def unusable_values(table: dict) -> list[str]:
    """Values a valid file may hold by its schema and the rules cannot read: a date that is
    no date, and an admitting grant that says no basis."""
    dates = [
        ('registry', table['registry']),
        ('defaults_review_by', table.get('defaults_review_by')),
    ]
    problems = []
    for i, route in enumerate(table['routes']):
        dates.append((f'routes[{i}].reach.expires', route['reach']['expires']))
        for j, grant in enumerate(route['grants']):
            place = f'routes[{i}].grants[{j}]'
            dates.append((f'{place}.expires', grant['expires']))
            if grant['status'] in ADMITTING and grant['basis'] is None:
                problems.append(f'{place}.basis: null on a grant that admits')
    for place, text in dates:
        try:
            if text is not None:
                utc_day(text)
        except ValueError:
            problems.append(f'{place}: not a date')
    return problems


# --- Reading what the shell hands over as bytes. ---


def parse_json(data: bytes) -> object:
    """Strict UTF-8 JSON: no byte-order mark, no NaN, nothing UTF-8 cannot write back.
    ValueError otherwise."""

    def constant(token):
        raise ValueError(f'{token} is not a JSON value')

    def number(token):
        value = float(token)
        if not math.isfinite(value):
            raise ValueError(f'{token} is out of range')
        return value

    try:
        value = json.loads(data.decode('utf-8'), parse_constant=constant, parse_float=number)
        json.dumps(value, ensure_ascii=False).encode('utf-8')
    except RecursionError:
        raise ValueError('nested too deeply') from None
    return value


def parse_table(data: bytes) -> dict:
    """The routes file of these bytes; RefusalError when the command cannot use it."""

    def invalid(message: str) -> RefusalError:
        return RefusalError('invalid_file', {'file': 'routes', 'message': message})

    try:
        table = parse_json(data)
    except ValueError:
        raise invalid('not valid UTF-8 JSON') from None
    schema = table.get('schema') if isinstance(table, dict) else None
    if isinstance(schema, str) and schema != FILE_SCHEMA:
        message = f'the file is {schema!a}; this command reads {FILE_SCHEMA}'
        detail = {'file': 'routes', 'schema': schema, 'message': message}
        raise RefusalError('unknown_file_version', detail)
    problems = file_problems(table) or unusable_values(table)
    if problems:
        raise invalid('; '.join(problems))
    return table


# --- The shell: files, streams, the command line. ---

LOCATIONS = {
    'routes': ('MODEL_ROUTES_FILE', 'routes.json'),
    'policy': ('MODEL_ROUTES_POLICY', 'policy.toml'),
}


def locate(kind: str, env: Mapping[str, str], home: Callable[[], Path]) -> Path:
    """Where the file of this kind is, by the first variable that is set and not empty."""
    variable, name = LOCATIONS[kind]
    if env.get(variable):
        return Path(env[variable])
    base = env.get('XDG_CONFIG_HOME')
    return (Path(base) if base else home() / '.config') / 'model-routes' / name


def command_check(args: argparse.Namespace, env: Mapping[str, str]) -> int:
    path = args.path or locate('routes', env, Path.home)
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


def emit(text: str) -> None:
    """Standard output as bytes: UTF-8 and LF whatever the platform's text mode does."""
    sys.stdout.buffer.write(text.encode('utf-8'))
    sys.stdout.buffer.flush()


def warn(message: str) -> None:
    print(f'model-routes: {message}', file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='model_routes.py', allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    check = commands.add_parser('check', help='say whether a routes file can be used')
    check.add_argument('path', nargs='?', type=Path, help='default: the routes file in use')
    check.set_defaults(run=command_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    # Diagnostics are ASCII whatever a path or a key holds.
    sys.stderr.reconfigure(encoding='ascii', errors='backslashreplace')
    args = build_parser().parse_args(argv)
    return args.run(args, os.environ)


if __name__ == '__main__':
    sys.exit(main())
