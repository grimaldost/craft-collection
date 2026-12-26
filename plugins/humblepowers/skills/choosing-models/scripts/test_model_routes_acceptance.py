#!/usr/bin/env python3
"""`model_routes.py resolve` gives the audited launches the route they were meant to get.

`fixtures/audited-launches.jsonl` holds 112 agent launches as requests. Two readers answered
the class questions for each, blind to each other. Where they agreed on the role and on the
class after the role rules, the row carries that class; the other rows carry none, with the
reason. A field the first reader could not answer is left out of the row's request, so some of
the rows with no expected class are not complete requests.

The expected answers do not come from the command. The class was derived from the readers'
answers by a script frozen before they read, and the route comes from the table below. The
negative cases are written by hand from the rules of `resolve` in the model-choice spec.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMAND = HERE / 'model_routes.py'
LAUNCHES = HERE / 'fixtures' / 'audited-launches.jsonl'
NOW = '2027-01-12T12:00:00Z'

HAIKU = 'claude-code/anthropic/claude-haiku-5-5@high'
SONNET = 'claude-code/anthropic/claude-sonnet-5-6@high'
OPUS = 'claude-code/anthropic/claude-opus-5-6@high'
PAID = 'opencode/example/vendor/model@high'

ROUTE_OF_CLASS = {
    'enumerated': HAIKU,
    'bounded': SONNET,
    'open': OPUS,
}

NO_EXPECTED_CLASS = {
    'a reader could not classify': 7,
    'readers differ on role': 2,
    'readers differ on route class': 4,
}
# What the readers were not asked, so every row holds the same value.
FIXED_MEASURE = {
    'effort': 'standard',
    'judge': 'agent_review',
    'attempt': 'first',
    'reversible': True,
}
FIXED_CONTEXT = {'environment': 'personal', 'harnesses': ['claude-code']}

Resolve = Callable[[dict], dict]


def resolve(request: dict, routes_file: dict | None = None) -> dict:
    """Run the command in an empty home, with `routes_file` or with the factory table."""
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        env = {k: v for k, v in os.environ.items() if not k.startswith('MODEL_ROUTES_')}
        env |= {'HOME': tmp, 'USERPROFILE': tmp}
        env |= {'XDG_CONFIG_HOME': str(home / 'config'), 'XDG_STATE_HOME': str(home / 'state')}
        if routes_file is not None:
            path = home / 'routes.json'
            path.write_text(json.dumps(routes_file), encoding='utf-8', newline='\n')
            env['MODEL_ROUTES_FILE'] = str(path)
        run = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, str(COMMAND), 'resolve', '--no-record', '--now', NOW],
            input=json.dumps(request),
            capture_output=True,
            encoding='utf-8',
            env=env,
        )
    assert run.returncode == 0, f'resolve exited {run.returncode}: {run.stderr.strip()}'
    return json.loads(run.stdout)


# --- the audited launches -------------------------------------------------------------------


def launches() -> list[dict]:
    return [json.loads(line) for line in LAUNCHES.read_text(encoding='utf-8').splitlines()]


def check_launches(resolve: Resolve) -> int:
    """Every row with an expected class gets that class's route first; returns how many.

    `resolve` is the command or a stand-in for it. Equal requests are resolved once.
    """
    answers: dict[str, str | None] = {}
    checked, wrong = 0, []
    for row in launches():
        if row['expected_class'] is None:
            continue
        key = json.dumps(row['request'], sort_keys=True)
        if key not in answers:
            candidates = resolve(row['request'])['candidates']
            answers[key] = candidates[0]['route'] if candidates else None
        checked += 1
        expected = ROUTE_OF_CLASS[row['expected_class']]
        if answers[key] != expected:
            wrong.append(f'{row["id"]}: expected {expected}, got {answers[key]}')
    assert not wrong, f'{len(wrong)} of {checked} launches: ' + '; '.join(wrong)
    return checked


def test_the_fixture_holds_99_rows_with_an_expected_class_and_13_without():
    rows = launches()
    assert len({row['id'] for row in rows}) == len(rows) == 112
    for row in rows:
        assert re.fullmatch(r'launch-\d{3}', row['id']), row['id']
        assert row['request'].keys() == {'measure', 'context'}, row['id']
        assert row['request']['context'] == FIXED_CONTEXT, row['id']
        assert FIXED_MEASURE.items() <= row['request']['measure'].items(), row['id']
        reason = {'reason'} if row['expected_class'] is None else set()
        assert row.keys() == {'id', 'request', 'expected_class'} | reason, row['id']
    expected = Counter(row['expected_class'] for row in rows if row['expected_class'])
    assert expected.keys() == ROUTE_OF_CLASS.keys() and expected.total() == 99, expected
    without = Counter(row['reason'] for row in rows if row['expected_class'] is None)
    assert without == NO_EXPECTED_CLASS and without.total() == 13, without
    print(f'ok: {expected.total()} launches with an expected class, {without.total()} without')


def test_the_first_candidate_of_each_launch_is_the_route_of_its_class():
    checked = check_launches(resolve)
    assert checked == 99, checked
    print(f'ok: {checked} of {checked} first candidates match')


def test_a_stub_that_returns_one_fixed_route_fails_the_launch_check():
    for route in ROUTE_OF_CLASS.values():
        try:
            check_launches(lambda request, route=route: {'candidates': [{'route': route}]})
        except AssertionError:
            continue
        raise AssertionError(f'a stub that always returns {route} passed')
    print('ok: a stub that returns one fixed route fails')


# --- the negative cases ---------------------------------------------------------------------


def route(route_id: str, grant: dict, **other: object) -> dict:
    harness, provider, model = route_id.removesuffix('@high').split('/', 2)
    return {
        'id': route_id,
        'harness': harness,
        'provider': provider,
        'endpoint': None,
        'model': model,
        'launch_model': model,
        'model_key': model if '/' in model else f'{provider}/{model}',
        'family': 'anthropic',
        'effort': 'high',
        'intent': 'standard',
        'currency': 'subscription',
        'data': ['public', 'private'],
        'main_session_only': False,
        'reach': {'status': 'reachable', 'checked': '2027-01-10', 'expires': None},
        'grants': [grant],
        'cost': {'list_usd_per_mtok': None, 'measured': []},
    } | other


def default_grant(cls: str) -> dict:
    return {
        'roles': '*',
        'class': cls,
        'status': 'inherited',
        'basis': 'operating_default',
        'expires': None,
    }


def tested_grant(roles: str, cls: str) -> dict:
    return {
        'roles': roles,
        'class': cls,
        'status': 'qualified',
        'basis': 'qualification',
        'expires': '2027-06-01',
    }


def measured(cls: str, usd: float) -> dict:
    return {
        'role_group': 'code_change',
        'class': cls,
        'usd_per_accepted_task': usd,
        'accepted_tasks': 20,
        'source': 'production',
    }


def routes_file(
    *,
    schema: str = 'model-routes.file/1',
    registry: str = '2027-01-10',
    stale_mode: str = 'warn',
    opus_grant: dict | None = None,
    paid_cost: dict | None = None,
) -> dict:
    """Haiku, Sonnet and Opus on the subscription and one paid route, all reachable."""
    return {
        'schema': schema,
        'generated': True,
        'registry': registry,
        'source_commit': 'abc1234',
        'environment': 'personal',
        'rules': 'v1',
        'defaults_review_by': None,
        'policy': {'stale_file': {'mode': stale_mode, 'after_days': 30}},
        'routes': [
            route(HAIKU, default_grant('enumerated')),
            route(SONNET, default_grant('bounded')),
            route(OPUS, opus_grant or default_grant('open')),
            route(
                PAID,
                tested_grant('code_change', 'bounded'),
                family='vendor',
                currency='usd',
                cost={
                    'list_usd_per_mtok': {'input': 10.0, 'output': 40.0, 'as_of': '2027-01-10'},
                    'measured': [paid_cost or measured('bounded', 1.10)],
                },
            ),
        ],
    }


def request(measure: dict | None = None, **context: object) -> dict:
    """A bounded change read by another agent, so the gate exception never applies."""
    return {
        'measure': {
            'role': 'implement',
            'class': 'bounded',
            'effort': 'standard',
            'reversible': True,
            'public': False,
            'judge': 'agent_review',
            'attempt': 'first',
        }
        | (measure or {}),
        'context': {
            'environment': 'personal',
            'harnesses': ['claude-code', 'opencode'],
            'data': 'public',
            'subscription_headroom': True,
            'max_usd': 5.0,
            'spent_today_usd': 0,
        }
        | context,
    }


def assert_answer(
    response: dict,
    *,
    candidates: tuple[str, ...] = (),
    waiting: tuple[str, ...] = (),
    empty_reason: str | None = None,
    warnings: tuple[str, ...] = (),
    excluded: dict[str, int] | None = None,
    effective: tuple[str | None, str | None] = ('bounded', 'measure'),
) -> None:
    """Compare the routes in their order, the waiting ones, the empty reason, the warning codes,
    the counters and the effective class with its basis; what a case does not name is expected
    empty or zero. The marks, cost and escalation of a candidate are not compared here."""
    got = {
        'candidates': [c['route'] for c in response['candidates']],
        'waiting': response['waiting'],
        'empty_reason': response['empty_reason'],
        'warnings': sorted(w['code'] for w in response['warnings']),
        'excluded': {step: n for step, n in response['excluded'].items() if n},
        'effective': (response['effective_class'], response['class_basis']),
    }
    assert got == {
        'candidates': list(candidates),
        'waiting': [{'route': r, 'reason': 'subscription_exhausted'} for r in waiting],
        'empty_reason': empty_reason,
        'warnings': sorted(warnings),
        'excluded': excluded or {},
        'effective': effective,
    }, got


def test_a_stale_file_under_each_mode():
    # Step 2: a file is stale when its registry date is more than `after_days` old; here it is
    # 42 days old against 30. The Opus grant is a tested one, and no grant has expired.
    stale = {'registry': '2026-12-01', 'opus_grant': tested_grant('*', 'open')}

    # `defaults_only` drops every grant that is not an operating default, whatever its family,
    # and warns. Haiku then leaves at step 4: its grant is a class below.
    assert_answer(
        resolve(request(), routes_file(stale_mode='defaults_only', **stale)),
        candidates=(SONNET,),
        warnings=('registry_stale',),
        excluded={'stale': 2, 'role_class': 1},
    )
    # `warn` drops nothing and warns. Step 7: subscription first, then the lower class.
    assert_answer(
        resolve(request(), routes_file(stale_mode='warn', **stale)),
        candidates=(SONNET, OPUS, PAID),
        warnings=('registry_stale',),
        excluded={'role_class': 1},
    )
    # `refuse` stops at step 2, counts every route that reached it and sets no warning. The
    # effective class depends on request and policy alone, so it is still returned.
    assert_answer(
        resolve(request(), routes_file(stale_mode='refuse', **stale)),
        empty_reason='registry_stale',
        excluded={'stale': 4},
    )
    # Exactly 30 days old is not more than 30: the strictest mode then changes nothing.
    fresh = stale | {'registry': '2026-12-13'}
    assert_answer(
        resolve(request(), routes_file(stale_mode='refuse', **fresh)),
        candidates=(SONNET, OPUS, PAID),
        excluded={'role_class': 1},
    )
    print('ok: a stale file under defaults_only, warn and refuse')


def test_an_excluded_family_that_leaves_no_route():
    # Step 6: an excluded family leaves, after step 1 removed the paid route's harness and
    # step 4 removed Haiku.
    assert_answer(
        resolve(request(harnesses=['claude-code'], exclude_families=['anthropic']), routes_file()),
        empty_reason='only_excluded_families',
        excluded={'reach': 1, 'role_class': 1, 'families': 2},
    )
    print('ok: an excluded family that leaves no route')


def test_a_measured_cost_above_the_ceiling():
    # Step 7: a money route is compared by its measured cost, 1.10, with the ceiling left, 1.00.
    assert_answer(
        resolve(request(harnesses=['opencode'], max_usd=1.0), routes_file()),
        empty_reason='above_ceiling',
        excluded={'reach': 3, 'ceiling': 1},
    )
    print('ok: a measured cost above the ceiling')


def test_a_route_of_unknown_cost_is_listed_with_a_warning():
    # Step 7: the only measured cost is for another class, and an entry for another class is
    # never used in its place. The list price is per million tokens, so its 40.00 is not
    # compared with the ceiling of 1.00 either.
    response = resolve(
        request(harnesses=['opencode'], max_usd=1.0),
        routes_file(paid_cost=measured('open', 9.0)),
    )
    assert_answer(
        response,
        candidates=(PAID,),
        warnings=('cost_unknown',),
        excluded={'reach': 3},
    )
    candidate = response['candidates'][0]
    assert candidate['expected_cost_usd'] is None, candidate
    assert candidate['cost_basis'] == 'unknown', candidate
    # Escalation: the class above is `open`, and no route of this harness is admitted there.
    assert candidate['escalation'] == {
        'route': None,
        'empty_reason': 'no_route_for_role_class',
    }, candidate
    print('ok: a route of unknown cost is listed with a warning')


def test_no_headroom_on_a_plan_request():
    # Step 7: with no headroom a subscription route waits and is never a candidate. At step 4
    # only Opus is admitted: the other two are below `open`, and the paid route's grant is for
    # code changes. `subscription_waiting` is a warning for a list that still has candidates.
    assert_answer(
        resolve(
            request({'role': 'plan', 'class': 'open'}, subscription_headroom=False),
            routes_file(),
        ),
        waiting=(OPUS,),
        empty_reason='subscription_exhausted',
        excluded={'role_class': 3},
        effective=('open', 'measure'),
    )
    print('ok: no headroom on a plan request')


def test_a_caller_that_accepts_only_a_harness_with_no_route():
    # Step 1: a route stays only on a harness the caller accepts.
    assert_answer(
        resolve(request(harnesses=['another-harness']), routes_file()),
        empty_reason='no_route_in_reach',
        excluded={'reach': 4},
    )
    print('ok: a caller that accepts only a harness with no route')


def test_an_unknown_file_version():
    # Step 0: the request is refused before any route is read, so no class is computed, every
    # counter is zero and the request comes back as it was sent.
    sent = request()
    response = resolve(sent, routes_file(schema='model-routes.file/2'))
    assert_answer(response, empty_reason='unknown_file_version', effective=(None, None))
    assert response['request'] == sent, response['request']
    print('ok: an unknown file version')


def main() -> int:
    test_the_fixture_holds_99_rows_with_an_expected_class_and_13_without()
    test_a_stub_that_returns_one_fixed_route_fails_the_launch_check()
    test_the_first_candidate_of_each_launch_is_the_route_of_its_class()
    test_a_stale_file_under_each_mode()
    test_an_excluded_family_that_leaves_no_route()
    test_a_measured_cost_above_the_ceiling()
    test_a_route_of_unknown_cost_is_listed_with_a_warning()
    test_no_headroom_on_a_plan_request()
    test_a_caller_that_accepts_only_a_harness_with_no_route()
    test_an_unknown_file_version()
    return 0


if __name__ == '__main__':
    sys.exit(main())
