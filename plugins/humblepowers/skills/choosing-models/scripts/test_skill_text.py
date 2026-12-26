#!/usr/bin/env python3
"""Docs-truth checks for SKILL.md and its references (no pytest required).

An agent reads the skill cold and copies what it shows, so what it shows is run here: the
request and the outcome line go through `model_routes.py` in a temporary home, every field
and value named is one the command knows, and every policy key is one a policy file may set.
SKILL.md and measure.md name no model and no family alias: the answer of the command does.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import model_routes as mr  # noqa: E402 - sys.path set up first

SKILL = SCRIPTS.parent / 'SKILL.md'
MEASURE = SCRIPTS.parent / 'references' / 'measure.md'
EMISSION = SCRIPTS.parent / 'references' / 'emission-and-effort.md'
FACTORY = SCRIPTS.parent / 'factory-routes.json'

FENCE = re.compile(r'^```(\w+)\n(.*?)^```$', re.M | re.S)
RESOLVE = re.compile(r'model_routes\.py" resolve <<\'EOF\'\n(\{.*?\n?\})\nEOF\n', re.S)
CODE = re.compile(r'`([^`\n]+)`')
EXAMPLE_NAMES = ('retry_max', 'max_retries')  # inside a brief that measure.md quotes
POLICY_SECTIONS = '|'.join(json.loads(FACTORY.read_text(encoding='utf-8'))['policy'])
POLICY_KEY = re.compile(rf'^(?:{POLICY_SECTIONS})\.\w+$')


def text(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def flat(path: Path) -> str:
    return ' '.join(text(path).split())


def names_of_models() -> set[str]:
    """Every model identifier and launch alias of the factory table, and the families' names."""
    routes = json.loads(text(FACTORY))['routes']
    names = {route[key] for route in routes for key in ('model', 'launch_model')}
    return names | {route['model_key'] for route in routes}


def shown_request() -> dict:
    found = RESOLVE.findall(text(SKILL))
    assert len(found) == 1, f'{len(found)} resolve commands with a request in SKILL.md'
    return json.loads(found[0])


def shown_outcome() -> dict:
    found = [json.loads(body) for lang, body in FENCE.findall(text(SKILL)) if lang == 'json']
    assert len(found) == 1, f'{len(found)} json blocks in SKILL.md'
    return found[0]


def run(home: Path, command: str, given: dict) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith(('MODEL_ROUTES_', 'XDG_'))}
    done = subprocess.run(  # noqa: S603 - this interpreter, our own script
        [sys.executable, str(SCRIPTS / 'model_routes.py'), command],
        input=json.dumps(given).encode('utf-8'),
        capture_output=True,
        env={**env, 'HOME': str(home), 'USERPROFILE': str(home)},
        check=False,
    )
    assert done.returncode == 0, (command, done.stderr)
    return json.loads(done.stdout)


def test_no_model_and_no_alias_is_named():
    pattern = '|'.join(re.escape(name) for name in sorted(names_of_models()))
    for path in (SKILL, MEASURE):
        hit = re.search(rf'\b(?:{pattern})\b|\bclaude-[a-z]+-\d', text(path), re.I)
        assert not hit, f'{path.name} names a model: {hit.group(0)}'


def test_the_shown_request_and_outcome_run():
    with tempfile.TemporaryDirectory() as folder:
        answer = run(Path(folder), 'resolve', shown_request())
        first = answer['candidates'][0]
        assert first['launch_model'] and first['effort'], first
        outcome = shown_outcome()
        assert outcome['prediction_id'] == '<prediction_id>', outcome
        assert outcome['route_run'] == '<route>', outcome
        same = ('environment', 'task_ref')
        assert [outcome[k] for k in same] == [shown_request()['context'][k] for k in same]
        ran = {'prediction_id': answer['prediction_id'], 'route_run': first['route']}
        line = run(Path(folder), 'record', {**outcome, **ran})
        assert line['kind'] == 'outcome', line


def test_the_command_is_spelled_so_a_transcript_shows_it():
    """Routed launches are counted from transcripts: the script and its subcommand stand
    side by side, and the answer reaches the screen."""
    commands = [body for lang, body in FENCE.findall(text(SKILL)) if lang == 'bash']
    assert commands, 'no command shown'
    for command in commands:
        assert re.search(r'model_routes\.py" resolve\b', command), command
        assert not re.search(r'(?<!<)>(?!=)', command), f'a redirect hides the answer: {command}'
    said = flat(SKILL)
    assert '**Each launch gets its own call, and a set of launches is resolved before' in said
    assert 'One answer accounts for one launch' in said


def test_every_value_of_the_measure_is_explained():
    values = [*mr.ROLE_GROUPS, *mr.CLASSES, *mr.INTENTS]
    values += ['independent_gate', 'agent_review', 'none', 'first', 'repair', 'escalation']
    for path in (SKILL, MEASURE):
        shown = {word for code in CODE.findall(text(path)) for word in re.findall(r'\w+', code)}
        shown |= set(re.findall(r'"(\w+)"', text(path)))
        missing = [value for value in values if value not in shown]
        assert not missing, f'{path.name} leaves out {missing}'


def test_every_field_reason_and_warning_named_exists():
    source = text(SCRIPTS / 'model_routes.py')
    schemas = text(SCRIPTS.parent / 'contracts' / 'model-routes.schemas.json')
    for path in (SKILL, MEASURE):
        for code in CODE.findall(text(path)):
            if re.fullmatch(r'[a-z]+(?:_[a-z]+)+', code) and code not in EXAMPLE_NAMES:
                assert f"'{code}'" in source or f'"{code}"' in schemas, f'{path.name}: {code}'


def test_the_two_questions_come_in_order():
    said = flat(MEASURE)
    order = [said.index('leave open a decision'), said.index('list what to change and where')]
    assert order == sorted(order), order
    row = next(line for line in text(SKILL).splitlines() if line.startswith('| `class` |'))
    order = [row.index(f'`{name}`') for name in ('open', 'enumerated', 'bounded')]
    assert order == sorted(order), row


def test_every_policy_key_named_can_be_set():
    named = [code for code in CODE.findall(text(MEASURE)) if POLICY_KEY.match(code)]
    assert 'class_floor.fix' in named and 'class_floor.review' in named, named
    for key in named:
        section, name = key.split('.')
        problems = mr.policy_problems({section: {name: object()}})
        assert problems and 'unknown key' not in problems[0], f'{key}: {problems}'


def test_no_floor_value_is_copied():
    """A policy may change a floor, so the guide names the key and not the value."""
    for line in text(MEASURE).splitlines():
        if '`class_floor' in line:
            assert not re.search(r'`(?:enumerated|bounded|open)`', line), line


def test_a_later_attempt_sends_its_own_request():
    section = flat(MEASURE).split('## Repairs and escalations', 1)[1].split(' ## ', 1)[0]
    assert 'a request of its own, with the same `task_ref`' in section
    assert 'recorded with the `prediction_id` of that request' in section


def test_an_escalation_paid_in_money_sends_the_spend():
    """The escalation a candidate announces was resolved with the first request's spend."""
    section = flat(MEASURE).split('## Repairs and escalations', 1)[1].split(' ## ', 1)[0]
    assert (
        'Before escalating to a route paid in money, resolve again with `spent_usd` updated'
        in section
    )
    assert '`spent_usd` updated if money was spent' in flat(SKILL)


def test_the_problems_of_verify_are_the_ones_listed():
    source = text(SCRIPTS / 'model_routes.py')
    given = set(re.findall(r"problem\('(\w+)'|'code': '(\w+)'", source))
    given = {code for pair in given for code in pair if code}
    listed = re.findall(r'^\| `(\w+)` \|', text(EMISSION).split('| Code |', 1)[1], re.M)
    assert given and sorted(listed) == sorted(given), (listed, given)


def test_the_ledger_section_gives_the_wait_and_the_way_out():
    section = flat(MEASURE).split('## The ledger', 1)[1].split(' ## ', 1)[0]
    assert f'up to {mr.LOCK_WAIT_SECONDS} seconds for the lock' in section
    assert '`--no-record`' in section
    assert 'no place for the text of a task' in section


def test_the_body_covers_a_harness_with_no_spawn_tool():
    said = flat(SKILL)
    assert '**No spawn tool, or none that takes a model:**' in said
    assert "cannot be told its model gets the session's" in said


def main() -> int:
    for name, test in list(globals().items()):
        if name.startswith('test_') and callable(test):
            test()
            print(f'ok: {name}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
