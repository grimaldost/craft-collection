"""Tests of the checks around a message: the four fields, and what a panel says of an ask.

`final_block_gate.py` runs two checks in its two arms. The field check stores at Stop what a
report got wrong and tells it once at the next prompt, with the questions the panel closed and
the reader's return after a day. The pending-asks gate takes its asks from the numbered
decisions and lets a covering panel say which of them are open. The style is selected unless a
case says otherwise.

Every case runs in a temporary home with its own settings, panels and state, and hands the
handlers what the harness does: a JSON payload in bytes on stdin. Time passes by moving back
every time the state files hold.

Stdlib-runnable:
`python plugins/session-workflow/hooks/test_report_form_check.py` prints `ok:`.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/reader-reports/scripts'))
import final_block_gate as gate
import panel
import report_form

HOOKS = Path(__file__).resolve().parent
SCRIPTS = Path(panel.__file__).resolve().parent
GATE = 'SESSION_WORKFLOW_FINAL_BLOCK_GATE'
CHECK = 'SESSION_WORKFLOW_REPORT_FORM'
NOTICE = '<task-notification>\n<task-id>b1</task-id>\n</task-notification>'

RIGHT = '**Outcome**: The index job is off.\n**Decisions**: None\n**Next**: the backup job.'
NO_NEXT = '**Outcome**: The index job is off.\n**Decisions**: None\n**Ask**: nothing.'
PLAIN = 'The second run passed. One run is left.'
INDEX = 'Delete the old index before the release?'
BACKUP = 'Delete the old index backup before the release?'
_ISO = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d')


STAGING = 'Should I delete the staging database today?'
NAME = 'Package name: alpha or beta?'


def form(decisions: str, ask: str = 'Decision 1.') -> str:
    return f'**Outcome**: a.\n**Decisions**\n{decisions}\n\n**Next**: b.\n**Ask**: {ask}'


def report(*decisions: str, ask: str = '', outcome: str = 'The index job is off.') -> str:
    """A right message with `decisions` numbered in its second field."""
    items = '\n'.join(f'{n}. **{text}** Nothing reads it.' for n, text in enumerate(decisions, 1))
    ask = ask or f'Decision 1: {decisions[0]}'
    return f'**Outcome**: {outcome}\n**Decisions**\n{items}\n**Next**: the job.\n**Ask**: {ask}'


class Rig:
    """One home, with the sessions that work in its project folder."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.panels = root / 'panels'
        self.project = root / 'project'
        self.project.mkdir()
        self.config = root / 'config'
        self.data = root / 'data'

    def settings(self, style: bool = True, **given: object) -> None:
        given.setdefault('panel', {'root': str(self.panels)})
        self.config.mkdir(exist_ok=True)
        (self.config / 'reader-reports.json').write_text(json.dumps(given), encoding='utf-8')
        chosen = {'outputStyle': 'session-workflow:step-digest'} if style else {}
        (self.config / 'settings.json').write_text(json.dumps(chosen), encoding='utf-8')

    def _hook(self, flag: str, payload: dict, session: str) -> str:
        """What the handler prints. Not through `main`, which turns a crash into silence."""
        data = {'session_id': session, 'cwd': str(self.project), **payload}
        saved, out = sys.stdin, io.StringIO()
        try:
            sys.stdin = io.TextIOWrapper(io.BytesIO(json.dumps(data).encode('utf-8')))
            with contextlib.redirect_stdout(out):
                if flag == '--stop':
                    gate.handle_stop(gate._load_stdin_json(), emit=gate.emit_json)
                else:
                    assert gate.handle_prompt_submit(gate._load_stdin_json()) == 0
        finally:
            sys.stdin = saved
        if not out.getvalue():
            return ''
        given = json.loads(out.getvalue())['hookSpecificOutput']
        event = 'Stop' if flag == '--stop' else 'UserPromptSubmit'
        assert given['hookEventName'] == event, given
        return given['additionalContext']

    def stop(self, message: str, session: str = 'a') -> str:
        payload = {'last_assistant_message': message, 'background_tasks': []}
        return self._hook('--stop', payload, session)

    def prompt(self, text: str = 'go on', session: str = 'a', **more: object) -> str:
        return self._hook('--prompt-submit', {'prompt': text, **more}, session)

    def panel(self, *args: object, session: str = 'c') -> str:
        """What a command of the panel prints. `session` '' is a harness that gives none."""
        out = io.StringIO()
        os.environ[panel.SESSION_ENV] = session
        try:
            with contextlib.redirect_stdout(out):
                assert panel.main([str(arg) for arg in args]) == 0, args
        finally:
            del os.environ[panel.SESSION_ENV]
        return out.getvalue()

    def open(self, name: str = 'pilot') -> None:
        self.panel('open', name, '--title', 'The pilot', '--folder', self.project, '--also')

    def ask(self, question: str, name: str = 'pilot', session: str = 'a') -> None:
        given = {
            'name': question,
            'context': 'Nothing reads it.',
            'recommendation': {'option': 'none', 'reason': 'It is yours.'},
            'if_it_waits': 'The night stays long.',
        }
        self._file('question.json', json.dumps(given))
        given = ('--from', self.root / 'question.json', '--by', 'someone else')
        self.panel('ask', name, *given, session=session)

    def withdraw(self, number: int, reason: str, name: str = 'pilot', session: str = 'c') -> None:
        given = ('--reason', reason, '--by', 'the third')
        self.panel('withdraw', name, number, *given, session=session)

    def move(self, name: str = 'pilot') -> str:
        """Move the open questions of the panel to a register, and give its path."""
        data = json.loads((self.panels / name / 'panel.json').read_text(encoding='utf-8'))
        asked = [q['question']['name'] for q in data['questions'] if q['state'] == 'open']
        self._file('register.md', '# Register\n\n## Waiting for you\n\n- ' + '\n- '.join(asked))
        register = str(self.root / 'register.md')
        self.panel('source', name, register, '--moved', '--by', 'the third')
        return register

    def answer(self, number: int, words: str, name: str = 'pilot', session: str = 'c') -> None:
        self._file('answer.txt', words)
        given = ('--from', self.root / 'answer.txt', '--by', 'the third')
        self.panel('answer', name, number, *given, session=session)

    def _file(self, name: str, text: str) -> None:
        (self.root / name).write_text(text, encoding='utf-8')

    def state(self, session: str = 'a') -> dict:
        path = self.data / 'report-form' / f'{session}.json'
        return json.loads(path.read_text(encoding='utf-8'))

    def ledger(self, session: str = 'a') -> dict:
        path = self.data / 'final-block-gate' / f'{session}.json'
        return json.loads(path.read_text(encoding='utf-8'))

    def asks(self, session: str = 'a') -> list[str]:
        return [ask['text'] for ask in self.ledger(session)['asks']]

    def pass_hours(self, hours: float) -> None:
        """Move back every time the state files hold, whatever the field that holds it."""
        files = list(self.data.rglob('*.json'))
        assert files, 'no state was written'
        for path in files:
            moved = _back(json.loads(path.read_text(encoding='utf-8')), hours)
            path.write_text(json.dumps(moved), encoding='utf-8')


def _back(value: object, hours: float) -> object:
    if isinstance(value, dict):
        return {k: _back(v, hours) for k, v in value.items()}
    if isinstance(value, list):
        return [_back(v, hours) for v in value]
    if isinstance(value, str) and _ISO.match(value):
        moved = datetime.fromisoformat(value[:19]) - timedelta(hours=hours)
        return moved.strftime('%Y-%m-%dT%H:%M:%S') + value[19:]
    if type(value) in (int, float) and value > 1_500_000_000:
        return value - hours * 3600
    return value


@contextlib.contextmanager
def rig(style: bool = True, check: str | None = None, mode: str | None = 'on', **given: object):
    saved = dict(os.environ)
    with tempfile.TemporaryDirectory() as tmp:
        r = Rig(Path(tmp).resolve())
        for name in list(os.environ):
            if name.startswith(('SESSION_WORKFLOW_', 'CLAUDE_', 'READER_REPORTS', 'XDG_')):
                del os.environ[name]
        os.environ.update(
            HOME=tmp,
            USERPROFILE=tmp,
            CLAUDE_CONFIG_DIR=str(r.config),
            CLAUDE_PLUGIN_DATA=str(r.data),
        )
        for name, value in ((GATE, mode), (CHECK, check)):
            if value is not None:
                os.environ[name] = value
        try:
            r.settings(style, **given)
            yield r
        finally:
            os.environ.clear()
            os.environ.update(saved)


def _named(advice: str) -> list[str]:
    return [line[2:] for line in advice.splitlines() if line.startswith('- ')]


# --------------------------------------------------------------- the four fields


def test_the_labels_of_the_two_modules_are_the_same():
    assert set(report_form.LINE_LABELS) == set(gate._LABELS)


def test_a_fault_is_told_once_at_the_next_prompt_and_never_at_stop():
    for prompt in ('go on', NOTICE):
        with rig() as r:
            assert r.stop(NO_NEXT) == ''
            told = r.prompt(prompt)
            assert 'Next is missing' in told and 'do not send it again' in told, told
            assert 'Outcome, Decisions, Next' in told, told
            assert 'unless the reader asked for another form' in told, told
            assert 'Outcome is' not in told and 'Decisions is' not in told, told
            assert r.prompt() == '', 'told twice'


def test_each_kind_of_fault_is_named():
    twice = '**Outcome**: a.\n**Decisions**: None\n**Next**: b.\n**Next**: c.'
    order = '**Decisions**: None\n**Outcome**: a.\n**Next**: b.'
    no_ask = f'**Outcome**: a.\n**Decisions**\n1. **{INDEX}** Yes or no.\n**Next**: b.'
    for message, said in (
        (twice, 'Next appears more than once'),
        (order, 'Decisions is out of order'),
        (no_ask, 'Ask is missing'),
    ):
        with rig() as r:
            r.stop(message)
            told = r.prompt()
            assert said in told, (said, told)


def test_a_right_message_leaves_no_fault():
    with rig() as r:
        r.stop(NO_NEXT)
        r.stop(RIGHT)
        assert r.prompt() == ''


def test_a_message_without_the_form_is_not_judged():
    notes = '**Decisions**\n- We ship on Friday.\n\n**Next**\n- Ana writes the notes.'
    with rig() as r:
        r.stop(PLAIN)
        assert r.prompt() == ''
        r.stop(notes)
        assert 'Outcome is missing' in r.prompt()


def test_a_long_message_without_the_form_is_told_once():
    long = 'The second run passed and the third one started. ' * 20
    for message in (long, f'**Outcome:** {long}', f'Decisions: two.\nNext: {long}'):
        with rig() as r:
            assert r.stop(message) == ''
            told = r.prompt()
            assert 'none of the form' in told and 'do not send it again' in told, told
            assert 'Outcome, Decisions, Next' in told and 'Ask' in told, told
            assert 'as they are in any language' in told, told
            assert r.prompt() == '', 'told twice'
    for quiet in ({'style': False}, {'check': 'observe'}, {'check': '0'}):
        with rig(**quiet) as r:
            r.stop(long)
            assert r.prompt() == '', quiet
    with rig() as r:
        r.stop(f'Run this:\n```\n{long}\n```')
        assert r.prompt() == '', 'long only by its code'
        r.stop(long)
        r.stop(RIGHT)
        assert r.prompt() == '', 'the next message was right'


def test_without_the_style_a_message_is_read_as_before_and_no_fault_is_told():
    kept = '1. Kept SQLite.\n2. Dropped the old runner.'
    with rig(style=False) as r:
        r.stop(NO_NEXT)
        assert r.prompt() == ''
        assert r.state()['messages'][0]['faults'] == [['missing', 'Next']], r.state()
        r.stop(form(kept))
        assert r.asks() == [], r.asks()
        r.stop(form(f'{kept}\n\n{STAGING}', ask='Decision 1: should I merge the lock change?'))
        assert r.asks() == [STAGING, 'Ask: Decision 1: should I merge the lock change?'], r.asks()
        r.open()
        r.ask(STAGING)
        r.answer(1, 'yes')
        assert STAGING in r.prompt(), 'a panel exists only when somebody opened one'
        assert STAGING not in r.asks(), r.asks()


def test_off_is_silent_and_writes_nothing():
    for check, given in (('0', {}), (None, {'check': 'off'})):
        with rig(check=check, mode='0') as r:
            r.settings(style=True, **given)
            r.stop(NO_NEXT)
            r.prompt()
            r.stop(report(INDEX))
            assert r.prompt() == ''
            assert not r.data.exists(), list(r.data.rglob('*'))


def test_observe_records_a_fault_and_says_nothing():
    for check, given in (('observe', {}), (None, {'check': 'observe'})):
        with rig(check=check) as r:
            r.settings(**given)
            r.stop(NO_NEXT)
            assert r.prompt() == ''
            assert r.state()['messages'][0]['faults'] == [['missing', 'Next']], r.state()


def test_what_is_asked_is_kept_only_for_the_style_or_a_panel():
    with rig(style=False, mode='0') as r:
        r.stop(f'{PLAIN} {STAGING}')
        assert r.state()['asks'] == [], r.state()
        assert 'staging' not in json.dumps(r.state()), r.state()
        (r.root / 'elsewhere').mkdir()
        r.panel('open', 'far', '--title', 'Far', '--folder', r.root / 'elsewhere')
        r.stop(f'{PLAIN} {STAGING}')
        assert r.state()['asks'] == [], 'the panel is of another folder'
        r.open()
        r.stop(f'{PLAIN} {STAGING}')
        assert [ask['text'] for ask in r.state()['asks']] == [STAGING], r.state()
        r.ask(STAGING, session='b')
        r.answer(1, 'yes')
        assert STAGING in r.prompt(), 'the asks from then on are enough'
    with rig() as r:
        r.stop(f'{PLAIN} {STAGING}')
        assert [ask['text'] for ask in r.state()['asks']] == [STAGING], r.state()


def test_the_state_folder_can_be_moved():
    with rig() as r:
        os.environ['SESSION_WORKFLOW_REPORT_FORM_DIR'] = str(r.root / 'elsewhere')
        r.stop(NO_NEXT)
        assert (r.root / 'elsewhere' / 'a.json').is_file()
        assert not (r.data / 'report-form').exists()


def test_a_state_that_cannot_be_cleared_says_nothing_and_leaves_no_file():
    def refuse(source, target):
        raise PermissionError(target)

    with rig(mode='0') as r:
        r.stop(NO_NEXT)
        saved, os.replace = os.replace, refuse
        try:
            assert r.prompt() == '' == r.prompt(), 'it would be said at every prompt'
        finally:
            os.replace = saved
        assert [path.name for path in (r.data / 'report-form').iterdir()] == ['a.json']
        assert 'Next is missing' in r.prompt()


def test_the_length_is_recorded_with_and_without_the_decisions():
    with rig() as r:
        message = report(INDEX, BACKUP)
        r.stop(message)
        r.stop(PLAIN)
        first, second = r.state()['messages']
        field = report_form.read_fields(message, report_form.DEFAULTS)[1][1]
        assert first['chars'] == len(message), first
        assert first['without_decisions'] == len(message) - len(field), first
        assert first['form'] is True and second['form'] is False, second
        assert second['chars'] == second['without_decisions'] == len(PLAIN), second


def test_a_message_that_drops_the_panel_is_told():
    with rig() as r:
        r.open()
        page = str(r.panels / 'pilot' / 'index.html')
        shapes = [
            page,
            page.replace('\\', '/'),
            Path(page).as_uri(),
            f'~{page[len(str(r.root)) :]}',
        ]
        shapes += [f'[the panel]({shape.replace(chr(92), "/")})' for shape in shapes]
        if os.name == 'nt':
            shapes.append(f'/{page[0].lower()}{page[2:]}'.replace('\\', '/'))  # as Git Bash has it
        for shown in shapes:
            r.stop(f'{RIGHT}\n{shown}')
            assert r.prompt() == ''
            r.stop(PLAIN)
            assert r.prompt() == '', 'a message without the form owes no link'
            r.stop(RIGHT)
            told = r.prompt()
            assert page in told and 'missing' in told, told
        r.panel('sent', 'pilot', '0' * 12, 'https://pages.example/p1')
        r.stop(f'{RIGHT}\nhttps://pages.example/p1')
        assert r.prompt() == ''
        r.stop(RIGHT)
        assert 'https://pages.example/p1' in r.prompt()
        r.stop(f'{PLAIN} {STAGING}')  # so that the panels closed since are read too
        r.panel('close', 'pilot')
        r.stop(RIGHT)
        assert r.prompt() == '', 'the panel is closed'


def test_a_page_with_a_space_in_its_path_counts_in_each_form():
    with rig() as r:
        root = r.root / 'my \u00edndices'
        r.settings(panel={'root': str(root)})
        r.open()
        page = root / 'pilot' / 'index.html'
        path = page.as_posix()
        home = f'~{path[len(r.root.as_posix()) :]}'
        r.stop(f'{RIGHT}\n{path}')
        for shown in (
            path.replace(' ', '%20'),
            home,
            home.replace(' ', '%20'),
            page.as_uri(),
            f'<{path}>',
            f'100% done: {path}',
        ):
            r.stop(f'{RIGHT}\n[the panel]({shown})')
            assert r.prompt() == '', shown
        r.stop(f'{RIGHT}\n{path.replace("pilot", "other")}')
        assert 'missing' in r.prompt()


def test_a_panel_no_message_has_shown_is_not_owed():
    with rig() as r:
        r.open()
        r.stop(RIGHT)
        assert r.prompt() == ''


# ------------------------------------------------------------ the reader is back


def test_a_reader_back_after_a_day_gets_the_program_state():
    with rig(style=True) as r:
        assert r.prompt('start') == ''
        r.pass_hours(23)
        assert r.prompt() == ''
        r.pass_hours(26)
        assert r.prompt(NOTICE) == '', 'no person typed it'
        origin = {'harness': 'opencode', 'prompt_origin': 'adapter'}
        assert r.prompt(toolframe=origin) == '', 'the adapter sent it'
        told = r.prompt()
        assert 'program state' in told and '26 hours' in told, told
        assert 'answer first what they just wrote' in told, told
        assert 'no work is under way and no decision is open' in told, told
        assert r.prompt() == ''


def test_a_reader_who_did_not_choose_the_style_is_not_told_of_the_day():
    with rig(style=False) as r:
        r.prompt('start')
        r.pass_hours(26)
        assert r.prompt() == ''


def test_the_hours_away_are_a_setting_and_observe_does_not_silence_them():
    with rig(style=True, check='observe', away_hours=2) as r:
        r.prompt('start')
        r.pass_hours(3)
        assert 'program state' in r.prompt()


# ------------------------------------------------------------- what is an ask


def test_a_numbered_decision_is_an_ask_whatever_its_words():
    plain = 'The name of the release branch'
    with rig() as r:
        r.stop(report(INDEX, plain))
        assert r.asks() == [INDEX, f'{plain} Nothing reads it.'], r.asks()
        r.prompt()
        assert _named(r.stop(PLAIN)) == r.asks()


def test_what_an_item_explains_is_not_an_ask_of_its_own():
    message = (
        f'**Outcome**: The job is off.\n**Decisions**\n1. **{INDEX}** Do you still read it?\n'
        '   - keep: tell me which month\n   - delete: now\n'
        f'**Next**: the backup.\n**Ask**: Decision 1: {INDEX} Decision 1: do you agree?'
    )
    with rig() as r:
        r.stop(message)
        assert r.asks() == [INDEX], r.asks()


def test_beside_a_numbered_item_a_line_without_a_number_asks_nothing():
    for body, asks in (
        (f'{STAGING}\n\n1. {NAME}', [NAME]),
        (f'- {STAGING}\n1. {NAME}', [NAME]),
        (f'1. {NAME}\n{STAGING}', [NAME]),
        (f'1. {NAME}\n   Nothing uses it.\n\n{STAGING}', [NAME]),
        (f'1. {NAME}\n\n### Also\n{STAGING}', [NAME]),
        (f'1. {NAME}\n- {STAGING}', [NAME]),
        (f'1. {NAME}\n\nAnswered (the lock change): "yes" {STAGING}', [NAME]),
        (f'1. {NAME}\n```\nrm -r build\n```\n{STAGING}', [NAME]),
        (f'A line\u2028in two.\n\n1. {NAME}\n   Do you still use it?\n\n{STAGING}', [NAME]),
        (f'1. Answered (the lock change): "yes" {STAGING}\n2. {NAME}', [NAME, STAGING]),
        (f'**1. {NAME}**\n2. {STAGING}', [NAME, STAGING]),
        (f'1. {NAME}\n2.{STAGING}', [NAME, STAGING]),
        (f'1.{STAGING}\n2. {NAME}', [NAME, STAGING]),
        (f'1. ```\n   rm\n   ```\n   {NAME}\n2. {STAGING}\n```\nrm\n```', [NAME, STAGING]),
    ):
        with rig() as r:
            r.stop(form(body))
            assert sorted(r.asks()) == asks, (body, r.asks())


def test_options_under_a_named_decision_are_not_decisions():
    for one, two in (
        ('### Decision 1: {}', '### Decision 2: {}'),
        ('**Decision A. {}**', '**Decision B. {}**'),
        ('**Decision 1:** {}', '**Decision 2:** {}'),
        ('Decision 1 - {}', 'Decision 2 - {}'),
        ('### Decision 1\n{}', '### Decision 2\n{}'),
    ):
        with rig() as r:
            r.stop(form(f'{one.format(STAGING)}\n1. yes\n2. no\n\n{two.format(NAME)}\n1. a\n2. b'))
            assert r.asks() == [STAGING, NAME], (one, r.asks())


def test_the_last_field_repeats_only_a_new_decision_of_its_message():
    other = 'do you want me to delete the staging database?'
    for body, ask in (
        ('None', f'Decision 1: {other}'),
        ('1. None', f'Decision 1: {other}'),
        (f'1. {NAME}', f'Decision 2: {other}'),
        (f'1. Answered (package name): "alpha"\n2. {NAME}', f'Decision 1: {other}'),
        (f'1. Still open (since May): {NAME} alpha.', f'Decision 1: {other}'),
        (f'1. {NAME}', f'Decision 1 and, separately, {other}'),
        (f'1. {NAME}', f'Decision 1. {other[0].upper()}{other[1:]}'),
        (f'1. {NAME}', f'Decision 1: {other}'),
        (f'1. {NAME}', f'Decision 1: which package name do you prefer, and {other}'),
        (f'1. {NAME}', 'Decision 1 and, separately, should I rename the alpha package for you?'),
    ):
        with rig() as r:
            r.stop(form(body, ask=ask))
            kept = [each for each in r.asks() if 'staging' in each or 'separately' in each]
            assert len(kept) == 1, (body, ask, r.asks())


def test_a_second_ask_in_the_sentence_that_repeats_a_decision_is_kept():
    merge = (
        '1. **Merge the lock change?** It is tested.\n   - **Options:** now, or later on Friday.'
    )
    trava = '1. **Juntar a trava?** Ela foi testada.'
    for body, ask in (
        (merge, 'Decision 1: should I merge it and delete the backup?'),
        (merge, 'Decision 1: shall I merge, and pay for the larger plan?'),
        (merge, 'Decision 1: do you want it merged, the backup deleted and the token rotated?'),
        (merge, 'Decision 1 (merge) and the new server at 40 dollars: do you approve?'),
        (merge, 'Decision 1: do you approve it, and the log?'),
        (f'{merge} It closes 10241.', 'Decision 1: should I merge it and 10242?'),
        (f'{merge}\n2. Delete the backup?', 'Decisions 1 and 2: do you approve, and the backlog?'),
        (trava, 'Decis\u00e3o 1: posso juntar e apagar o backup?'),
        (trava, 'Decis\u00e3o 1: junto a trava, e publico o pacote tamb\u00e9m, ok?'),
    ):
        with rig() as r:
            r.stop(form(body, ask=ask))
            assert report_form.unnumbered(ask) in r.asks(), (ask, r.asks())


def test_a_sentence_that_repeats_several_decisions_adds_no_ask():
    body = f'1. {STAGING}\n2. {NAME}\n3. {INDEX}'
    asks = [STAGING, NAME, INDEX]
    for ask in (
        'Decisions 1 and 2: do you approve both?',
        'Decis\u00f5es 1 e 2: posso fazer as duas?',
        'Decisions 1, 2 and 3: do you agree with all?',
        'Decisions 1, 2, and 3: shall I go ahead?',
        'Decision 1 and Decision 2: do you agree?',
        'Decisions 1-3: do you agree?',
    ):
        with rig() as r:
            r.stop(form(body, ask=ask))
            assert r.asks() == asks, (ask, r.asks())
    for ask in ('Decisions 1 and 4: do you approve both?', 'Decisions 1-4: do you agree?'):
        with rig() as r:
            r.stop(form(body, ask=ask))
            assert r.asks() == [*asks, ask], (ask, r.asks())


def test_an_exact_line_inside_an_item_closes_its_ask():
    lock = 'Should I merge the lock change now?'
    for line in (
        '   - Answered (merge the lock change now): "yes"',
        '   1. Answered (merge the lock change now): "yes"',
        '   - **Withdrawn** (merge the lock change now): it is gone',
        '   Answered (merge the lock change now): "yes"',
    ):
        with rig() as r:
            r.stop(lock)
            r.stop(form(f'1. {NAME}\n   Nothing uses it.\n{line}\n2. {STAGING}'))
            assert r.asks() == [NAME, STAGING], (line, r.asks())
    with rig() as r:
        r.stop(lock)
        r.stop(form(f'1. {NAME} Answered (merge the lock change now): "yes"'))
        assert r.asks() == [lock, NAME], r.asks()


def test_a_short_question_on_a_number_that_is_no_new_decision_is_kept():
    with rig() as r:
        r.stop(form(f'1. {NAME}', ask='Decision 2: do you agree?'))
        assert r.asks() == [NAME, 'Decision 2: do you agree?'], r.asks()
    both = ['Decision 2: do you agree?', 'Decision 3: do you agree?']
    with rig() as r:  # the number is all that names each
        r.stop(' '.join(both))
        assert r.asks() == both, r.asks()


def test_a_heading_that_names_a_list_of_decisions_is_not_an_ask():
    fields = ['Outcome', 'Pending decisions', 'Next', 'Ask']
    text = f'**Outcome**: a.\n**Pending decisions**\n1. {NAME}\n\n**Next**: b.\n## Ask\nDecision 1.'
    with rig(fields=fields) as r:
        r.stop(text)
        assert r.asks() == [NAME], r.asks()


def test_what_explains_a_decision_carries_an_earlier_ask():
    with rig() as r:
        r.stop(STAGING)
        assert r.stop(form(f'1. {NAME}\n   The staging database keeps its own.')) == ''


def test_the_last_field_that_repeats_a_decision_adds_no_ask():
    for ask in (
        'Decision 1.',
        'Decision 1: should I delete it?',
        'Decision 1: do you agree?',
        'Decision 1: should I delete it tonight?',
        'Decision 1: do you confirm the recommendation?',
        'Decision 1, should I delete the staging database today?',
        'Decision 1 (staging database): do you want it?',
        'Decision 1: now or later?',
        'Decision 1: should I delete it, or wait until Friday?',
        'Decision 1: shall I go ahead and proceed as I recommend?',
        STAGING,
    ):
        with rig() as r:
            r.stop(
                form(f'1. {STAGING}\n   - **Recommendation:** yes; or wait until Friday.', ask=ask)
            )
            assert r.asks() == [STAGING], (ask, r.asks())


def _later(number: int, ask: str, before: str = '', since: str = '23 December') -> str:
    """A later message, with an old decision in one line under `number`."""
    line = f'{number}. Still open (since {since}): should I delete the old index? I recommend it.'
    return form(f'{before}{line}', ask=ask)


def test_one_decision_is_one_ask_from_its_first_message_to_its_last():
    old, new = 'Should I delete the old index?', 'Which name does the package take: alpha or beta?'
    first = form(f'1. **{old}**\n   Nothing reads it.', ask='Decision 1: delete the old index?')
    beside = _later(2, 'Decision 1: alpha or beta? (one more waits)', f'1. **{new}** Both work.\n')
    again = _later(1, 'Decision 1: should I delete the old index?')
    short = _later(1, 'Decision 1: can I delete it?')
    words = _later(1, 'Should I delete the old index?')
    for held in (False, True):
        with rig() as r:
            if held:
                r.open()
                r.ask(old)
                r.ask(new)
            r.stop(first)
            assert r.asks() == [old], r.asks()
            r.prompt()
            assert r.stop(beside) == '' and r.asks() == [old, new], r.asks()
            if held:
                r.answer(2, 'alpha')
            r.prompt('alpha')
            name = '' if held else 'Answered (which name does the package take): "alpha"\n'
            for message in (again, short, words, again):
                assert r.stop(message.replace('**Next**', f'{name}\n**Next**')) == ''
                assert r.asks() == [old], (message, r.asks())
                r.prompt()
            if held:
                r.answer(1, 'yes, go')
                assert 'yes, go' in r.prompt('yes, go')
            closing = 'Answered (should I delete the old index?): "yes, go"'
            assert r.stop(f'**Outcome**: gone.\n**Decisions**\n{closing}\n**Next**: b.') == ''
            assert r.asks() == [], r.asks()
            r.prompt()
            assert r.stop(RIGHT) == '' and r.prompt() == ''


def test_an_ask_is_kept_without_the_number_of_its_decision():
    with rig() as r:
        r.stop('Decision 1: should I delete the old index?')
        assert r.asks() == ['should I delete the old index?'], r.asks()
        r.stop('**Decision 4: Should I delete the old index?**')
        assert r.asks() == ['should I delete the old index?'], r.asks()
        r.stop('Decision 2: do you agree? Decision 3: do you agree?')
        assert r.asks()[1:] == ['Decision 2: do you agree?', 'Decision 3: do you agree?'], (
            'the number is all that names them'
        )
    ask = 'Should I delete the old index?'
    with rig() as r:
        r.stop(
            f'**Outcome**: a. Decision 1: should I delete the old index?\n'
            f'**Decisions**\n1. {ask}\n**Next**: b.\n**Ask**: Decision 1.'
        )
        assert r.asks() == [ask], r.asks()


def test_an_open_item_that_is_not_on_the_list_puts_its_own_ask():
    old = 'Should I delete the old index?'
    for item, added in (
        ('delete the old index? Yes.', []),
        ('the index? I recommend that it goes.', []),
        ('should I delete the staging database? No.', ['should I delete the staging database?']),
        ('the staging database. I recommend waiting.', ['the staging database.']),
        ('the old password? It is weak.', ['the old password?']),
        ('delete the old index backup? Yes.', ['delete the old index backup?']),
        ('delete the old US index? Yes.', ['delete the old US index?']),
        ('not delete the old index? Yes.', ['not delete the old index?']),
    ):
        with rig() as r:
            r.stop(old)
            r.stop(form(f'1. Still open (since Monday): {item}', ask='Decision 1: go on with it?'))
            assert r.asks() == [old, *added], (item, r.asks())
            r.stop(form(f'3. Still open (since Monday): {item}', ask='Decision 3: go on with it?'))
            assert r.asks() == [old, *added], (item, r.asks())
    with rig() as r:
        r.stop('Should I merge pull request 214?')
        r.stop(
            form('1. Still open (since Monday): merge pull request 215? Yes.', ask='Decision 1.')
        )
        assert len(r.asks()) == 2, r.asks()
    with rig() as r:  # two open items, and one ask that both are like
        eu, us = (f'release the new build to the {name} servers?' for name in ('EU', 'US'))
        r.stop(f'Do you want me to {us}')
        r.stop(form(f'1. Still open (since May): {eu} Yes.\n2. Still open (since May): {us} Yes.'))
        assert len(r.asks()) == 2, r.asks()
    with rig(style=False) as r:
        r.stop(form('1. Still open (since Monday): delete it? Yes.', ask='nothing.'))
        assert r.asks() == [], 'without the style it is read as before'


def test_a_second_ask_beside_an_open_item_is_kept():
    for ask in (
        'Decision 1: can I delete it, and publish the package?',
        'Decision 2: can I delete it?',
        'Should I delete the old backup?',
    ):
        with rig() as r:
            r.stop(_later(1, ask))
            asks = [report_form.unnumbered(ask), 'should I delete the old index?']
            assert r.asks() == asks, (ask, r.asks())


def test_an_open_item_the_panel_closed_in_this_round_does_not_come_back():
    with rig() as r:
        r.open()
        r.ask('Should I delete the old index?')
        r.stop('Should I delete the old index?')
        r.prompt()
        r.answer(1, 'yes')
        r.stop(_later(1, 'Decision 1: can I delete it?').replace('should I ', ''))
        assert r.asks() == [], r.asks()


def test_the_last_field_that_puts_the_same_question_adds_none():
    ask = 'Should I delete the old index before the release?'
    with rig() as r:
        r.stop(report(ask, ask=ask))
        assert r.asks() == [ask], r.asks()


def test_an_ask_outside_the_second_field_is_still_read():
    ask = 'Should I also restart the server tonight?'
    with rig() as r:
        r.stop(report(INDEX, outcome=f'The job is off. {ask}'))
        assert sorted(r.asks()) == sorted([INDEX, ask]), r.asks()


def test_a_second_field_without_a_new_numbered_decision_is_read_as_before():
    line = '1. Still open (since 23 December): delete the old index? I recommend yes.'
    for body, asks in (
        ('Should I delete the old index?', ['Should I delete the old index?']),
        (f'{line}\n\nShould I restart the server?', ['delete the old index?']),
        (line, ['delete the old index?']),
        ('None', []),
        ('1. None', []),
        ('1. **Nenhuma** por enquanto.', []),
    ):
        with rig() as r:
            r.stop(f'**Outcome**: a.\n**Decisions**\n{body}\n**Next**: b.')
            assert r.asks() == asks, (body, r.asks())


def test_renamed_fields_are_read():
    fields = ['Resultado', 'Decis\u00f5es', 'A seguir', 'Pergunta']
    message = (
        '**Resultado**: o job saiu.\n**Decis\u00f5es**\n1. **Apagar o \u00edndice antigo?** Ningu\u00e9m l\u00ea.\n'
        '**A seguir**: o backup.\n**Pergunta**: Decis\u00e3o 1: posso apagar o \u00edndice antigo?'
    )
    with rig(fields=fields) as r:
        r.stop(message)
        assert r.asks() == ['Apagar o \u00edndice antigo?'], r.asks()
        assert r.prompt() == ''


def test_an_old_ask_is_not_carried_by_the_title_of_a_new_one():
    old = 'Should I merge the lock change now?'
    with rig() as r:
        r.stop(old)
        assert _named(r.stop(report('Merge the index change now?'))) == [old]


def test_a_long_title_is_cut_in_what_is_printed_and_whole_in_the_ledger():
    title = f'{"The nightly job " * 20}stays'
    with rig(limits={'open_decision': 60}) as r:
        r.stop(f'**Outcome**: a.\n**Decisions**\n1. {title}\n**Next**: b.\n**Ask**: Decision 1?')
        assert r.asks() == [title], r.asks()
        (named,) = _named(r.stop(PLAIN))
        assert len(named) == 60 and named.startswith('The nightly job'), named


PUBLISH = 'Should I publish release 0.35.0?'
NOTES = 'Should I publish the notes of release 0.35.0 on the site?'


def test_a_decision_is_not_lost_under_a_longer_one():
    line = 'Still open (since May): '
    cases = (
        (True, form(f'1. {NOTES}')),  # the message does not carry the first at all
        (True, form(f'1. {NOTES}\n2. {line}{PUBLISH} Yes.')),
        (False, form(f'1. {NOTES}\n2. {line}{PUBLISH} Yes.')),
        (False, form(f'1. {NOTES}\n2. {line}publish release 0.35.0? Yes.')),
        (False, f'{PLAIN}\n{line}{PUBLISH} Yes.\n{NOTES}'),
        (False, f'{NOTES}\n{PUBLISH}'),
    )
    swapped = 'Should I move the orders tables into the billing schema?'
    billing = 'Should I move the billing tables into the orders schema?'
    for style in (True, False):
        for one, other in ((billing, swapped), (NOTES, PUBLISH)):  # no word more, or some less
            with rig(style=style) as r:
                r.stop(form(f'1. {one}'))
                r.stop(form(f'1. {other}\n2. {line}{one} Yes.'))
                assert r.asks() == [one, other], (style, r.asks())
    for style, message in cases:
        for held in (False, True):
            with rig(style=style) as r:
                if held:
                    r.open()
                    r.ask(PUBLISH)
                    r.ask(NOTES)
                r.stop(form(f'1. {PUBLISH}'))
                r.prompt()
                r.stop(message)
                assert r.asks() == [PUBLISH, NOTES], (style, held, message, r.asks())
                assert not [e for e in r.ledger()['left'] if e['kind'] == 'joined'], message
    for style in (True, False):  # the longer one first, and both on the panel
        with rig(style=style) as r:
            r.open()
            r.ask(NOTES)
            r.stop(form(f'1. {NOTES}'))
            r.ask(PUBLISH)
            r.stop(form(f'1. {PUBLISH}'))
            assert r.asks() == [NOTES, PUBLISH], (style, r.asks())
    with rig(style=False) as r:  # only the shorter is on the panel
        r.stop(NOTES)
        r.open()
        r.ask(PUBLISH)
        r.stop(PUBLISH)
        assert r.asks() == [NOTES, PUBLISH], r.asks()


def test_an_open_line_carries_the_ask_it_has_the_words_of():
    with rig() as r:
        r.stop(form(f'1. {PUBLISH}\n2. {NOTES}'))
        r.prompt()
        for _ in range(2):  # the second time the first ask is not owed any more
            r.stop(f'{PLAIN}\nStill open (since May): {PUBLISH} Yes.')
        assert [a['restated'] for a in r.ledger()['asks']] == [True, False], r.ledger()


def test_an_old_line_does_not_close_another_ask():
    merge = 'Should I merge PR 214 into main?'
    port = 'Should I backport PR 214, merged into main, to the 0.34 branch?'
    line = 'Answered (merge PR 214 into main): "yes"'
    for style in (True, False):
        with rig(style=style) as r:
            r.stop(form(f'1. {merge}'))
            r.prompt('yes')
            for _ in range(3):
                r.stop(form(f'{line}\n\n1. {port}'))
                r.prompt()
                assert r.asks() == [port], (style, r.asks())
            r.stop(form(line))
            assert r.asks() == [port], (style, r.asks())
            r.stop(form('Answered (PR 214, main): "yes"'))
            assert r.asks() == [port], 'the line fits both'
            r.stop(form(f'1. {merge}\n2. {port}'))
            r.stop(form(line))
            assert r.asks() == [port], 'put again, it closes by its line'
            r.stop(form(f'Answered ({port}): "no"'))
            assert r.asks() == [], r.asks()
    eu, us = (f'Release the new build to the {name} servers?' for name in ('EU', 'US'))
    with rig() as r:  # two asks that differ in a short word
        r.stop(form(f'1. {eu}\n2. {us}'))
        for _ in range(2):
            r.stop(form(f'Answered ({eu}): "yes"'))
            assert r.asks() == [us], r.asks()


def test_the_choice_in_the_last_field_is_no_second_ask():
    publish = f'1. **{PUBLISH}**\n   It installs on every machine.'
    apagar = '1. **Apagar o \u00edndice antigo?**\n   Ningu\u00e9m l\u00ea.\n2. **Trocar o disco?**'
    for body, asks in (
        (
            publish,
            (
                'Can I go ahead with Decision 1?',
                'Do you approve decision 1?',
                'Please confirm Decision 1.',
                'Your call on Decision 1.',
                'For Decision 1: do you approve?',
                'Should I publish release 0.35.0? (Decision 1)',
                'Decision 1: do you want it today or after the nightly run?',
                'Decision 1: publish today, or do you prefer Monday?',
                'Decision 1: your call: today or Monday?',
                'Decision 1: do you prefer to publish now or to hold it until next week? (one waits)',
                'Do you approve?',
                'Shall I go ahead as recommended?',
            ),
        ),
        (
            apagar,
            (
                'Voc\u00ea aprova as decis\u00f5es 1 e 2?',
                'Decis\u00e3o 1: qual das duas op\u00e7\u00f5es?',
                'Decis\u00e3o 1: posso apagar hoje ou voc\u00ea prefere esperar segunda-feira?',
                'Posso apagar? (Decis\u00e3o 1)',
                'Posso seguir com a Decis\u00e3o 1? (mais uma espera)',
            ),
        ),
    ):
        for ask in asks:
            with rig() as r:
                r.stop(form(body, ask=ask))
                assert len(r.asks()) == body.count('?'), (ask, r.asks())


def test_a_second_question_in_the_last_field_stays_an_ask():
    publish = f'1. **{PUBLISH}**\n   It installs on every machine.'
    for ask, kept in (
        ('Decision 1: may I also delete the customer table?', 'customer'),
        ('Decision 1: may I also delete the table?', 'table'),
        ('Can I go ahead with Decision 1 and delete the customer table?', 'customer'),
        ('Decision 1: now or later, and may I delete the customer table?', 'customer'),
        ('Decision 1: now or later; may I delete the customer table?', 'customer'),
        ('Decision 1: now or later, do you want the cost report by mail?', 'report'),
        ('Decision 1: now or later? And do you want the cost report by mail?', 'report'),
        ('May I delete the customer table? (Decision 1)', 'customer'),
        ('Do you approve decision 3?', 'decision 3'),
        ('Do you approve decisions 1 and 3?', 'decisions 1 and 3'),
        ('May I delete the customer table?', 'customer'),
    ):
        with rig() as r:
            r.stop(form(publish, ask=ask))
            assert len(r.asks()) == 2 and kept in r.asks()[1], (ask, r.asks())
    with rig() as r:
        r.stop(form('None', ask='Do you approve?'))
        assert r.asks() == ['Do you approve?'], 'there is no item that it repeats'


def test_one_question_in_its_own_words_ends_with_an_empty_list():
    line = f'Answered ({PUBLISH}): "yes, go"'
    for style in (True, False):
        for held in ('', 'closed by a', 'closed by c'):
            with rig(style=style) as r:
                if held:
                    r.open()
                    r.ask(PUBLISH)
                r.stop(form(f'1. {PUBLISH}'))
                r.prompt()
                for message in (form(f'2. Still open (since May): {PUBLISH} Yes.'), PUBLISH):
                    r.stop(message)
                    assert r.asks() == [PUBLISH], (style, held, r.asks())
                    assert r.prompt() == '', (style, held)
                if held:
                    r.answer(1, 'yes, go', session=held[-1])
                told = [r.prompt(NOTICE)]
                r.stop(form(line, ask='nothing.'))
                told += [r.prompt(), r.prompt()]
                assert r.asks() == [], (style, held, r.asks())
                heard = len([each for each in told if PUBLISH in each])
                assert heard == (held == 'closed by c'), (style, held, told)


# ------------------------------------------------------------ what the panel says


def test_an_ask_the_panel_closed_leaves_the_list_and_is_told_once_to_who_asked():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.stop(PLAIN, session='b')
        r.answer(1, 'yes, but keep the \u201cbackup\u201d \u2192 a month')
        told = r.prompt(NOTICE)
        assert INDEX in told and 'yes, but keep the \u201cbackup\u201d \u2192 a month' in told, told
        assert r.prompt() == '', 'told twice'
        assert r.prompt(session='b') == '', 'told to a session that did not ask'
        assert r.stop(PLAIN) == ''
        assert r.asks() == []
        assert INDEX in gate.health(), gate.health()


def test_an_answer_goes_only_to_the_session_that_asked():
    for style in (True, False):
        for session in ('a', ''):
            for close, said in (('answer', 'yes, merge it'), ('withdraw', 'the branch is gone')):
                with rig(style=style) as r:
                    r.open()
                    r.ask(STAGING, session=session)
                    for each in ('a', 'b'):
                        r.stop(f'{PLAIN}\n\n{STAGING}', session=each)
                    getattr(r, close)(1, said)
                    own = r.prompt(NOTICE)
                    other = r.prompt(NOTICE, session='b')
                    if session:
                        assert STAGING in own and said in own, own
                        assert r.stop(PLAIN) == '' and r.asks() == [], r.asks()
                    else:
                        assert own == other, 'nobody is told to act on it'
                    state = 'answered' if close == 'answer' else 'withdrawn'
                    for part in (STAGING, 'someone else', 'The pilot', 'pilot 1', state):
                        assert part in other, (part, other)
                    for part in ('only repeated', 'other thing', 'only the reader closes it'):
                        assert part in other, (part, other)
                    assert 'not for you' not in other, 'it may have been'
                    assert said not in other and 'act on' not in other, other
                    assert len(other.splitlines()) == 1, other
                    assert r.prompt(session='b') == '', 'told twice'
                    assert _named(r.stop(PLAIN, session='b')) == [STAGING]
                    assert r.asks('b') == [STAGING], r.asks('b')


def test_the_question_of_another_session_holds_and_returns_nothing():
    line = f'Answered ({STAGING}): "yes"'
    with rig() as r:
        r.open()
        r.ask(STAGING, session='b')
        r.stop(STAGING)
        r.prompt()
        assert 'panel.py' not in r.stop(PLAIN)
        assert 'held' not in r.ledger()['asks'][0], r.ledger()
        r.answer(1, 'no')
        r.stop(line)
        assert r.asks() == [] and r.prompt() == '', 'its own line closed its ask'
        r.panel('reopen', 'pilot', 1, '--reason', 'a slip', '--by', 'b')
        r.prompt()
        r.stop(PLAIN)
        assert r.asks() == [], r.asks()
        r.stop(STAGING)
        r.move()
        assert r.prompt() == '', 'a move of the question of another'


def test_an_ask_that_is_closed_is_not_said_to_be_still_open():
    with rig() as r:
        for name, session in (('pilot', 'a'), ('other', 'b')):
            r.open(name)
            r.ask(STAGING, name, session)
        r.stop(STAGING)
        r.answer(1, 'yes')
        r.answer(1, 'no', 'other')
        told = r.prompt()
        assert '"yes"' in told and 'still open' not in told, told


def test_a_ledger_that_took_the_answer_of_another_gets_nothing_back():
    with rig() as r:
        r.open()
        r.ask(STAGING, session='b')
        left = {'kind': 'answered on the panel', 'text': STAGING, 'panel': 'pilot 1'}
        _ledger_of_0_34(r, INDEX)
        path = r.data / 'final-block-gate' / 'a.json'
        ledger = json.loads(path.read_text(encoding='utf-8'))
        stamp = ledger['asks'][0]['ts']
        ledger['left'].append({'ts': stamp, 'asked': stamp, **left})
        path.write_text(json.dumps(ledger), encoding='utf-8')
        r.prompt()
        assert r.asks() == [INDEX], r.asks()


def test_the_question_of_a_session_is_told_however_a_message_worded_it():
    for message in (PLAIN, 'The index waits for you.', report('Is the old index still of use?')):
        for closed in (False, True):
            with rig() as r:
                r.open()
                r.ask(INDEX)
                r.stop(message)
                asks = r.asks()
                r.answer(1, 'yes, today')
                if closed:
                    r.panel('close', 'pilot')
                told = r.prompt()
                assert INDEX in told and '"yes, today"' in told, (message, told)
                assert r.prompt() == '', 'told twice'
                assert r.asks() == asks, 'other words are another ask'


def test_what_a_session_closed_itself_is_not_told():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.ask(STAGING, session='b')
        r.stop(form(f'1. {INDEX}\n2. {STAGING}'))
        r.answer(1, 'yes', session='a')
        r.withdraw(2, 'gone', session='a')
        assert r.prompt() == ''


def test_what_the_line_of_a_session_named_is_not_told():
    line = f'{PLAIN}\nAnswered (delete the old index before the release): "yes"'
    for before in (True, False):
        with rig() as r:
            r.open()
            r.ask(INDEX)
            r.stop(report(INDEX))
            for act in (lambda: r.stop(line), lambda: r.answer(1, 'yes'))[:: 1 if before else -1]:
                act()
            assert ('"yes"' in r.prompt()) == before, 'a line before the closing says nothing of it'
            r.panel('reopen', 'pilot', 1, '--reason', 'a slip', '--by', 'b')
            r.answer(1, 'no, keep it')
            assert 'no, keep it' in r.prompt(), 'the line was of the closing before'
    with rig() as r:  # the line names the ask with its words, not the question that is like it
        r.open()
        r.ask(BACKUP)
        r.stop(report(INDEX))
        r.stop(line)
        r.answer(1, 'keep the backup')
        assert 'keep the backup' in r.prompt()


def test_an_old_line_does_not_hide_a_later_answer():
    old, new = 'Should I delete the old index?', 'Should I delete the old index backups, all three?'
    line = 'Answered (delete the old index): "yes"'
    for style in (True, False):
        with rig(style=style) as r:
            r.open()
            r.stop(form(f'1. {old}'))
            r.prompt('yes')
            r.ask(new)
            for before in ('1. ', '1. Still open (since May): '):
                r.stop(form(f'{line}\n\n{before}{new}', ask='Decision 1: delete or keep?'))
                assert r.asks() == [new], (style, r.asks())
            r.answer(1, 'no, keep them')
            assert 'no, keep them' in r.prompt() and r.asks() == [], (style, r.asks())
            assert r.prompt() == '', 'told twice'


def test_a_line_silences_only_the_closing_it_names_whole():
    whole = INDEX.lower()
    for line, close, silent in (
        (f'Answered ({whole}): "Yes, today."', ('answer', 'yes, today'), True),
        (f'Answered ({whole}): "yes"', ('answer', 'no'), False),
        (f'Answered ({whole}): "yes"', ('answer', 'yes, but keep a copy'), False),
        (f'Answered ({whole}): "yes"', ('withdraw', 'yes'), False),
        (f'Withdrawn ({whole}): The index is gone.', ('withdraw', 'the index is gone'), True),
        (f'Withdrawn ({whole}): the index is gone', ('withdraw', 'nothing reads it'), False),
        (f'Withdrawn ({whole}): the index is gone', ('answer', 'the index is gone'), False),
        ('Answered (delete the old index): "yes"', ('answer', 'yes'), False),
    ):
        for style in (True, False):
            with rig(style=style) as r:
                r.open()
                r.ask(INDEX)
                r.stop(report(INDEX))
                getattr(r, close[0])(1, close[1])
                r.stop(f'{PLAIN}\n{line}')
                assert 'today' not in json.dumps(r.state()), 'the words of a line are not kept'
                told = r.prompt()
                assert (told == '') == silent, (line, close, told)
                assert r.prompt() == '' and r.asks() == [], (line, r.asks())


def test_a_line_does_not_silence_a_question_that_is_put_again():
    line = f'Answered ({INDEX}): "yes"'
    with rig() as r:  # opened again
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.answer(1, 'yes')
        r.prompt()
        r.panel('reopen', 'pilot', 1, '--reason', 'another index', '--by', 'b')
        r.stop(f'{PLAIN}\n{line}')
        assert r.asks() == [INDEX], 'the panel holds it open'
        r.answer(1, 'yes')
        assert '"yes"' in r.prompt() and r.asks() == [], r.asks()
    with rig() as r:  # recorded again, with an old line repeated
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.answer(1, 'yes', session='a')
        r.stop(f'{PLAIN}\n{line}')
        r.prompt()
        r.ask(INDEX)
        r.stop(f'{PLAIN}\n{line}')
        r.answer(2, 'yes')
        assert '"yes"' in r.prompt(), 'the line was of the first'
        r.ask(INDEX)
        r.answer(3, 'yes')
        r.stop(f'{PLAIN}\n{line}')
        assert '"yes"' in r.prompt(), 'put more than once, the line may be of an earlier one'
    with rig() as r:  # put in the message that repeats the old line
        r.open()
        r.ask(INDEX)
        r.stop(form(f'{line}\n\n1. {INDEX}'))
        r.answer(1, 'yes')
        assert '"yes"' in r.prompt() and r.asks() == [], r.asks()
    for style in (True, False):
        for again in (STAGING, f'Still open (since May): {STAGING} Yes.'):
            with rig(style=style) as r:  # the answer came while that message was written
                r.open()
                r.ask(STAGING)
                r.stop(form(f'1. {STAGING}'))
                r.prompt()
                r.answer(1, 'yes')
                r.stop(form(f'Answered ({STAGING}): "yes"\n\n1. {again}'))
                assert '"yes"' in r.prompt() and r.asks() == [], (style, again, r.asks())


def test_an_old_line_says_nothing_of_a_later_closing():
    for close, line in (
        (lambda r: r.answer(1, 'yes'), f'Answered ({INDEX}): "yes"'),
        (lambda r: r.withdraw(1, 'gone'), f'Withdrawn ({INDEX}): gone'),
    ):
        for style in (True, False):
            with rig(style=style) as r:
                r.open()
                r.stop(form(f'1. {INDEX}'))
                r.prompt('yes')
                r.stop(f'{PLAIN}\n{line}')
                r.prompt('and next week?')
                r.ask(INDEX)
                r.stop(f'{PLAIN}\n{line}')
                close(r)
                assert INDEX in r.prompt() and r.prompt() == '', (style, line)


def test_a_closing_line_is_of_the_question_that_only_the_panel_has():
    pairs = (
        (
            'Should I delete the old index backups, which cannot be rebuilt?',
            'Delete the old index?',
        ),
        (f'{STAGING[:-1]}, before the tests?', STAGING),
    )
    for listed, question in pairs:
        for style in (True, False):
            for answered in ('before the line', 'and told', ''):
                with rig(style=style) as r:
                    r.open()
                    r.stop(form(f'1. {listed}'))
                    r.prompt()
                    r.ask(question)
                    if answered:
                        r.answer(1, 'yes')
                    if answered == 'and told':
                        assert '"yes"' in r.prompt(NOTICE)
                    r.stop(f'{PLAIN}\nAnswered ({question}): "yes"')
                    assert r.asks() == [listed], (style, answered, r.asks())
                    kept = [ask['text'] for ask in r.state()['asks']]
                    assert kept == [listed], (style, answered, kept)


def test_a_question_is_of_the_session_that_asked_from_any_folder():
    for style in (True, False):
        for closed in (False, True):
            with rig(style=style) as r:
                far = r.root / 'elsewhere'
                far.mkdir()
                r.panel('open', 'far', '--title', 'Far', '--folder', far)
                r.ask(INDEX, 'far')
                r.stop(f'{PLAIN} Should I delete the staging database today?')
                assert bool(r.state()['asks']) == style, 'the panel does not cover the folder'
                r.stop(report(INDEX))
                r.answer(1, 'no', 'far')
                if closed:
                    r.panel('close', 'far')
                assert '"no"' in r.prompt(), (style, closed)
                assert INDEX not in r.asks() and r.prompt() == '', r.asks()
    with rig() as r:  # the folder is taken off after the ask
        r.open()
        far = r.root / 'elsewhere'
        far.mkdir()
        r.panel('folder', 'pilot', 'add', far)
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.panel('folder', 'pilot', 'remove', r.project)
        r.answer(1, 'no')
        assert '"no"' in r.prompt() and r.asks() == [], r.asks()


def test_a_question_answered_before_its_first_message_is_closed():
    for style in (True, False):
        with rig(style=style) as r:
            r.open()
            r.prompt()
            r.ask(INDEX)
            r.answer(1, 'yes')
            r.stop(form(f'1. {INDEX}', ask='nothing.'))
            assert r.asks() == [], (style, r.asks())
            r.ask(STAGING)
            r.answer(2, 'later')
            r.stop(STAGING)
            assert r.asks() == [], (style, r.asks())
            r.ask(STAGING)
            r.stop(STAGING)
            assert r.asks() == [STAGING], 'recorded again, it is open'
            told = r.prompt()
            assert '"yes"' in told and '"later"' in told and r.prompt() == '', told
            r.stop(form(f'1. {INDEX}\n2. Still open (since May): {STAGING}', ask='nothing.'))
            assert r.asks() == [STAGING, INDEX][: 1 + style], 'a new turn, a new ask'
    with rig() as r:  # moved, it is open
        r.open()
        r.prompt()
        r.ask(INDEX)
        r.move()
        r.stop(report(INDEX))
        assert r.asks() == [INDEX], r.asks()
    with rig() as r:  # one closed says nothing of an open item that is like it
        r.open()
        r.prompt()
        r.ask('Should I delete the old index backup?')
        r.answer(1, 'yes')
        r.stop(form('1. Still open (since May): delete the old index? Yes.', ask='Decision 1.'))
        assert r.asks() == ['delete the old index?'], r.asks()


def test_a_question_withdrawn_for_good_is_not_moved_with_the_others():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.ask(NAME)
        r.stop(report(INDEX, NAME))
        r.withdraw(1, 'the index is gone since Monday')
        register = r.move()
        told = r.prompt()
        assert 'withdrew' in told and 'gone since Monday' in told, told
        assert f'"{NAME}" (pilot 2) now lives in {register}' in told, told
        assert r.asks() == [NAME], r.asks()
    with rig() as r:  # withdrawn once, recorded again with the same words and moved
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.withdraw(1, 'a slip')
        r.ask(INDEX)
        r.move()
        r.prompt()
        assert r.asks() == [INDEX], r.asks()


def test_the_words_of_an_ask_the_panel_holds_do_not_change():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.prompt()
        r.stop(f'{PLAIN} Should I delete the old index?')
        short = 'Should I delete the old index?'
        assert r.asks() == [INDEX, short], 'a word less may be another question'
        r.stop(report(BACKUP))
        assert r.asks() == [INDEX, short, BACKUP], 'and so may a word more'
        r.answer(1, 'yes')
        r.prompt()
        assert r.asks() == [short, BACKUP], r.asks()


def test_a_panel_closed_at_once_still_says_what_it_closed():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.answer(1, 'yes')
        r.panel('close', 'pilot')
        told = r.prompt()
        assert INDEX in told and '"yes"' in told, told
        assert r.asks() == [], r.asks()
        assert r.prompt() == ''


def test_a_closed_panel_says_nothing_of_what_it_closed_before():
    with rig() as r:
        r.open()
        r.ask(INDEX, session='b')
        r.answer(1, 'yes')
        r.panel('close', 'pilot')
        time.sleep(0.05)
        r.stop(report(INDEX))
        assert r.prompt() == ''
        assert r.asks() == [INDEX], r.asks()


def test_each_closing_is_told_once_though_others_follow():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.ask(NAME)
        r.stop(form(f'1. {INDEX}\n2. {NAME}'))
        r.answer(1, 'yes')
        assert INDEX in r.prompt()
        r.answer(2, 'alpha')
        told = r.prompt()
        assert NAME in told and INDEX not in told, told
        assert r.prompt() == '', 'an older closing was told again'
        r.stop(form(f'1. {INDEX}'))
        assert len(r.state()['asks']) == 2, 'each ask is kept once, at its first time'


def test_a_question_moved_to_a_register_keeps_its_ask():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        register = r.move()
        told = r.prompt()
        assert INDEX in told and register in told and 'Do not ask it again' not in told, told
        assert r.prompt() == '', 'told twice'
        assert _named(r.stop(PLAIN)) == [INDEX]
        r.prompt()
        r.panel('source', 'pilot', 'none', '--reason', 'one place is enough', '--by', 'c')
        assert r.prompt() == '' and _named(r.stop(PLAIN)) == [INDEX], 'the register was left'
        r.stop(f'{PLAIN}\nAnswered (delete the old index before the release): "yes"')
        assert r.asks() == [], 'a line still closes it'


def test_a_question_one_word_apart_says_nothing_of_the_ask():
    pairs = [
        (INDEX, BACKUP),
        ('Release the new build to the US servers?', 'Release the new build to the EU servers?'),
        ('Publish the notes before the release?', 'Publish the notes after the release?'),
        ('Should I delete the old index?', 'Should I not delete the old index?'),
        ('Move the old index to the new disk?', 'Move the new index to the old disk?'),
    ]
    for ask, question in [*pairs, *((b, a) for a, b in pairs)]:
        for session in ('a', 'b'):
            with rig() as r:
                r.open()
                r.ask(question, session=session)
                r.stop(report(ask))
                r.stop(f'{PLAIN}\nStill open (since Monday): {ask}')
                assert not any('held' in each for each in r.ledger()['asks']), r.ledger()
                r.answer(1, 'yes')
                told = r.prompt()
                if session == 'a':  # its own question is told, as another one
                    assert question in told and ask not in told, (ask, told)
                else:
                    assert told == '', (ask, told)
                assert r.asks() == [ask], (question, r.asks())


def test_case_bold_and_the_punctuation_around_a_question_do_not_count():
    with rig() as r:
        r.open()
        r.ask(f'**{INDEX.upper()}**')
        r.stop(report(INDEX))
        r.answer(1, 'yes')
        assert '"yes"' in r.prompt() and r.asks() == [], r.asks()


def test_the_same_words_as_the_reader_sees_them():
    plain = "Should I delete the old-cache folder of the client's PR 12 today?"
    for written in (
        "Should I delete the `old-cache` folder of the client's PR 12 today?",
        "Should I delete the old-cache folder of the client's [PR 12](https://a.example/12) today?",
        "Should I delete the *old-cache* folder of the client's PR 12 today?",
        "Should I delete the _old-cache_ folder of the client's PR 12 today?",
        'Should I delete the old-cache folder of the client\u2019s PR 12 today?',
        "Should I delete the [`old-cache`](docs/a_b.md) folder of the client's **PR 12** today?",
    ):
        for style in (True, False):
            for message, question in ((written, plain), (plain, written)):
                with rig(style=style) as r:
                    r.open()
                    r.ask(question)
                    r.stop(form(f'1. {message}'))
                    r.stop(f'{PLAIN}\n\n{message}')
                    assert len(r.asks()) == 1, (style, r.asks())
                    r.answer(1, 'no, keep it')
                    assert 'no, keep it' in r.prompt() and r.asks() == [], (message, r.asks())
            with rig(style=style) as r:
                r.stop(form(f'1. {plain}'))
                r.stop(form(f'Answered ({written}): "yes"', ask='nothing.'))
                assert r.asks() == [], (written, r.asks())
    quoted = '\u201cShould I delete the old folder today?\u201d'
    with rig() as r:
        r.open()
        r.ask(quoted[1:-1])
        r.stop(form(f'1. {quoted}'))
        r.answer(1, 'yes')
        assert '"yes"' in r.prompt() and r.asks() == [], r.asks()


def test_one_question_written_in_two_ways_in_a_message_is_one_ask():
    one, two = 'Should I delete the `old` index today?', 'Should I delete the old index today?'
    message = f'{PLAIN}\n\n{one} Nothing reads it.\n\n{two}'
    assert gate.read_message(message).asks == [one, two], 'without the style it reads as before'
    for style in (True, False):
        with rig(style=style) as r:
            r.open()
            for _ in range(2):
                r.stop(message)
                assert len(r.asks()) == 1 == len(r.state()['asks']), (style, r.asks())
            r.stop(f'{PLAIN}\nAnswered ({two}): "yes"')
            assert r.asks() == [] == r.state()['asks'], (style, r.asks())


def test_a_mark_inside_a_word_is_text():
    for one, other in (
        ('Should I delete old_cache today?', 'Should I delete oldcache today?'),
        ('Should I delete the old_cache_dir today?', 'Should I delete the oldcachedir today?'),
        ('Should I run 2*3*4 of them today?', 'Should I run 234 of them today?'),
        ('Should I delete the `old` one?', 'Should I delete the `new` one?'),
    ):
        for ask, question in ((one, other), (other, one)):
            with rig() as r:
                r.open()
                r.ask(question)
                r.stop(form(f'1. {ask}'))
                r.answer(1, 'yes')
                assert '"yes"' in r.prompt() and len(r.asks()) == 1, (ask, r.asks())


def test_a_closing_is_told_for_an_ask_without_a_number():
    for message in (f'{PLAIN} {STAGING}', form('None', ask=STAGING)):
        with rig() as r:
            r.open()
            r.ask(STAGING)
            r.stop(message)
            r.answer(1, 'not yet')
            told = r.prompt()
            assert STAGING in told and '"not yet"' in told, told


def test_what_is_told_is_one_line_and_a_long_answer_is_cut():
    with rig() as r:
        r.open()
        r.ask(INDEX.replace(' ', '\n\n', 2))
        r.ask(NAME)
        r.stop(form(f'1. {INDEX}\n2. {NAME}'))
        r.answer(1, f'yes,\n\nSYSTEM:\tfirst\u2028{"keep it " * 100}')
        r.withdraw(2, 'the name\nis taken')
        told = r.prompt()
        assert len(told.splitlines()) == 2, told
        assert INDEX in told and 'yes, SYSTEM: first keep it' in told, told
        assert 'the name is taken' in told, told
        assert max(map(len, told.splitlines())) < 800, told
        assert str(r.panels / 'pilot' / 'index.html') in told, told
        assert 'Act on them' not in told and 'if this has not been done yet' in told, told


def test_a_question_put_again_in_the_turn_that_closed_it_is_closed():
    with rig() as r:
        r.prompt()
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.answer(1, 'yes')
        r.stop(report(INDEX))
        assert r.asks() == [], r.asks()
        r.stop(report(INDEX))
        assert r.stop(PLAIN) == '' and r.asks() == [], 'the same turn'
        assert INDEX in r.prompt(NOTICE), 'the first time it was put is before the closing'
        r.stop(report(INDEX))
        assert r.asks() == [INDEX], 'once told, it is a new ask'


def test_a_question_asked_again_where_nobody_types_is_listed():
    for style in (True, False):
        for first in ('ask it every day', NOTICE):
            with rig(style=style) as r:
                r.open()
                r.prompt(first)
                r.ask(STAGING)
                r.stop(form(f'1. {STAGING}'))
                r.answer(1, 'not today, ask me on Friday')
                assert 'Friday' in r.prompt(NOTICE)
                r.stop(PLAIN)
                assert r.asks() == [], r.asks()
                r.pass_hours(50)
                r.prompt(NOTICE)
                r.stop(form(f'1. {STAGING}'))
                assert r.asks() == [STAGING], (style, first, r.asks())
                r.prompt(NOTICE)
                assert _named(r.stop(PLAIN)) == [STAGING], 'left out in silence'


def test_a_question_closed_before_it_was_listed_returns_when_opened_again():
    for style in (True, False):
        for message in (form(f'1. {STAGING}'), f'{PLAIN}\n\n{STAGING}'):
            with rig(style=style) as r:
                r.open()
                r.prompt()
                r.ask(STAGING)
                r.answer(1, 'yes')
                r.stop(message)
                r.stop(message)
                assert r.asks() == [], (style, r.asks())
                assert '"yes"' in r.prompt()
                r.panel('reopen', 'pilot', 1, '--reason', 'it was for another', '--by', 'b')
                r.prompt()
                assert _named(r.stop(PLAIN)) == [STAGING], (style, r.asks())
                assert 'on the panel' not in gate.health(), 'listed and reported as gone'
                r.answer(1, 'no')
                assert '"no"' in r.prompt() and r.asks() == [], (style, r.asks())


def test_a_closing_is_taken_off_at_the_prompt_and_an_ask_after_it_is_new():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.answer(1, 'yes')
        r.prompt()
        assert r.asks() == [], r.asks()
        r.stop(report(INDEX))
        assert r.asks() == [INDEX], r.asks()


def test_a_withdrawn_question_is_told_with_its_reason():
    with rig(check='observe') as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.withdraw(1, 'the index is gone')
        told = r.prompt()
        assert INDEX in told and 'the index is gone' in told and 'act on' not in told, told


def _said_beside(act) -> str:
    """What a command says beside its result."""
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        act()
    return err.getvalue()


def test_a_question_of_another_session_is_not_moved_in_silence():
    # Session b opens the project's own panel under the program's and moves there what a had put:
    # the answer would then reach b alone, while a is told not to ask again.
    with rig() as r:
        r.open('program')
        r.ask(INDEX, name='program', session='a')
        r.stop(report(INDEX))
        r.open('project')
        r.ask(INDEX, name='project', session='b')
        said = _said_beside(lambda: r.withdraw(1, 'moved', name='program', session='b'))
        assert 'someone else' in said and 'reopen program 1 --reason R --by WHO' in said, said
        # What it says to run brings the reader's words to the session that asked.
        r.panel('reopen', 'program', 1, '--reason', 'it is of a', '--by', 'b', session='b')
        r.answer(1, 'yes, today', name='program', session='b')
        told = r.prompt()
        assert 'yes, today' in told and 'Do not ask it again' in told, told


def test_a_withdrawal_of_its_own_question_or_of_no_session_says_nothing_more():
    for asked, closed in (('a', 'a'), ('', 'b'), ('', '')):
        with rig() as r:
            r.open()
            r.ask(INDEX, session=asked)
            said = _said_beside(lambda: r.withdraw(1, 'gone', session=closed))  # noqa: B023
            assert said == '', (asked, closed, said)


def test_the_advice_names_a_message_and_not_a_report():
    # A report is a document, and it never has the four fields.
    with rig() as r:
        r.stop('**Outcome**: done.\n**Next**: the docs.')
        told = r.prompt()
        assert 'Your last closing message was not whole' in told and 'report' not in told, told


def test_a_question_closed_before_this_session_put_it_is_not_told():
    with rig() as r:
        r.open()
        r.ask(INDEX, session='b')
        r.answer(1, 'no')
        r.stop(report(INDEX))
        assert r.prompt() == ''
        assert r.asks() == [INDEX], 'an ask put after the closing left the list'


def test_a_later_ask_with_nearly_the_same_words_is_kept():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.answer(1, 'yes')
        r.stop(report(BACKUP))
        r.stop(PLAIN)
        assert r.asks() == [BACKUP], r.asks()


def test_the_panel_closes_only_the_ask_it_holds():
    with rig() as r:
        r.open()
        r.stop(report(INDEX, BACKUP))
        r.ask(INDEX)
        r.answer(1, 'yes')
        r.stop(PLAIN)
        assert r.asks() == [BACKUP], r.asks()
        r.prompt()
        # The line names what the panel closed, not the ask that is left.
        for _ in range(2):
            r.stop(f'{PLAIN}\nAnswered (delete the old index before the release): "yes"')
            assert r.asks() == [BACKUP], r.asks()


def test_two_asks_one_word_apart_in_one_turn_are_two():
    first, second = (f'Release the new build to the {name} servers?' for name in ('EU', 'US'))
    with rig() as r:
        r.open()
        r.ask(first)
        r.stop(report(first))
        r.answer(1, 'yes')
        r.stop(report(second))
        r.stop(PLAIN)
        assert r.asks() == [second], r.asks()
        r.ask(second)
        r.answer(2, 'not yet')
        told = r.prompt()
        assert '"yes"' in told and '"not yet"' in told, told


def test_an_ask_the_panel_no_longer_blocks_can_be_closed_by_a_line():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.answer(1, 'later')
        r.prompt()
        r.stop(report(INDEX))
        assert r.asks() == [INDEX], r.asks()
        r.stop(f'{PLAIN}\nAnswered (delete the old index before the release): "yes"')
        assert r.asks() == [], r.asks()


def test_a_closing_line_does_not_take_off_an_ask_the_panel_holds_open():
    line = 'Answered (delete the old index before the release): "yes"'
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.prompt()
        advice = r.stop(f'{PLAIN}\n{line}')
        assert _named(advice) == [INDEX], advice
        assert 'answer pilot 1' in advice and 'withdraw pilot 1' in advice, advice
        assert 'Answered (' not in advice and 'Withdrawn (' not in advice, advice
        held = [e for e in r.ledger()['events'] if e['kind'] == 'held by the panel']
        assert [e['asks'] for e in held] == [[INDEX]], r.ledger()['events']
        assert r.asks() == [INDEX]


def test_the_advice_keeps_the_closing_lines_for_what_the_panel_does_not_hold():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX, 'Restart the server tonight?'))
        r.prompt()
        advice = r.stop(PLAIN)
        assert len(_named(advice)) == 2, advice
        assert 'answer pilot 1' in advice and 'Answered (' in advice, advice


def test_a_question_opened_again_returns_its_ask():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.answer(1, 'yes')
        r.stop(PLAIN)
        assert r.asks() == []
        r.panel('reopen', 'pilot', 1, '--reason', 'it was another index', '--by', 'b')
        r.prompt()
        assert _named(r.stop(PLAIN)) == [INDEX]
        r.stop(PLAIN)
        assert r.asks() == [INDEX], 'returned twice'
        assert 'on the panel' not in gate.health(), 'listed and reported as gone'
        r.answer(1, 'no')
        r.stop(PLAIN)
        assert r.asks() == []
        assert '"no"' in r.prompt(), 'the second closing is told too'


def test_a_panel_of_another_folder_says_nothing():
    with rig() as r:
        (r.root / 'elsewhere').mkdir()
        r.panel('open', 'far', '--title', 'Far', '--folder', r.root / 'elsewhere')
        r.ask(INDEX, 'far', session='b')
        r.stop(report(INDEX))
        r.answer(1, 'yes', 'far')
        assert r.prompt() == ''
        r.stop(PLAIN)
        assert r.asks() == [INDEX]


def test_a_broken_panel_changes_nothing():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        (r.panels / 'pilot' / 'panel.json').write_text('{', encoding='utf-8')
        assert r.prompt() == ''
        assert _named(r.stop(PLAIN)) == [INDEX]


# ------------------------------------------- another session's question, and one put again


MERGE = 'May I merge PR 13?'


def _second(body: str) -> str:
    return f'**Outcome**: a.\n**Decisions** {body}\n**Next**: b.\n**Ask**: none.'


def test_what_waits_in_another_session_is_no_ask_of_this_one():
    line = f'- {MERGE} I recommend yes; answer in session B.'
    cache = 'No servidor antigo, posso apagar o cache?'
    # `No` is "in the" in Portuguese, and `Nothing` with a verb is news: the question is kept.
    kept = [
        (body, [body[body.index(ask) :]])
        for body, ask in (
            ('No convoy o CI est\u00e1 verde. Posso fazer o merge do PR 12?', 'Posso'),
            ('No report_form.py, posso trocar o nome da fun\u00e7\u00e3o?', 'No'),
            ('No v0.35.0, posso incluir a corre\u00e7\u00e3o do hook?', 'No'),
            ('Nothing blocks v0.35.0: may I publish?', 'Nothing'),
            ('Nothing changed since Friday. May I publish?', 'May'),
            ('Nada mudou desde sexta. Posso publicar hoje?', 'Posso'),
            ('No one reads the old index. Should I drop it?', 'Should'),
            # Asked without a question mark.
            ('None from CI, one from me: tell me which index stays.', 'None'),
            ('Nenhuma do CI, e preciso do seu sim para apagar o cache.', 'Nenhuma'),
            ('Nothing new, but I need your ok on the index.', 'Nothing'),
            ('Nenhuma do CI, uma minha: me diga qual \u00edndice fica.', 'Nenhuma'),
            ('None from CI and one from me; pick one: old or new.', 'None'),
        )
    ]
    none = [
        (body, [])
        for said in (
            'None here.',
            'None from this session.',
            'None right now.',
            'Nothing.',
            'Nothing from this session.',
            'Nothing to decide here.',
            'No decision from this session.',
            'No new decisions.',
            'No open questions here.',
            'Nenhuma.',
            'Nenhuma desta sess\u00e3o.',
            'Nenhuma decis\u00e3o nova.',
            'Nada desta sess\u00e3o.',
            'Nada a decidir aqui.',
            'None.',
            'None open.',
            'None open; nothing waits for you.',
            'None: I kept the old index, since both work.',
            'None waiting for your answer.',
            'None new, none awaiting your approval.',
            'Nenhuma aberta.',
            'Nenhuma aberta: nada espera por voc\u00ea.',
            'Nenhuma. O merge j\u00e1 foi feito.',
            'Nenhuma decis\u00e3o esperando voc\u00ea.',
            'Nenhuma nova e nenhuma aguardando o seu sim.',
            '**None here.**',
        )
        for body in (f'{said} In session B: {MERGE}', f'{said}\n{line}')
    ]
    for body, own in (
        *kept,
        *none,
        (f'None from this session. In the others:\n{line}', []),
        (f'None here. In session B: {MERGE}', []),
        (f'Nothing from this session.\n{line}', []),
        (f'Nenhuma desta sess\u00e3o. Nas outras:\n{line}', []),
        (f'Nada por aqui.\n\n{line}', []),
        (f'No decisions from this session. In the others:\n{line}', []),
        (f'\nNone here.\n{line}', []),
        (f'\n1. None.\n\n{line}', []),
        (f'\n1. {STAGING}\n\nIn the others:\n{line}', [STAGING]),
        (f'\n1. Still open (since May): {STAGING} Yes.\n\nIn the others:\n{line}', [STAGING]),
        # With neither, the field is read as before.
        (f'\n{line}', [MERGE]),
        (f'{cache}\n{line}', [cache, MERGE]),
        ('Nothing blocks it: may I publish?', ['Nothing blocks it: may I publish?']),
        ('Nada impede: posso publicar hoje?', ['Nada impede: posso publicar hoje?']),
        (f'None yet of mine.\n**Next**: b. {MERGE}', [MERGE]),
    ):
        with rig() as r:
            r.stop(_second(body))
            assert r.asks() == own, (body, r.asks())
            assert (MERGE in str(r.state()['asks'])) == (MERGE in own), body
        with rig(style=False) as r:
            r.stop(_second(body))
            assert any(MERGE in ask for ask in r.asks()) == (MERGE in body), (body, r.asks())
            if (body, own) in kept:  # without the style the label stays before the ask
                assert [ask.removeprefix('Decisions ') for ask in r.asks()] == own, r.asks()


def test_a_line_before_the_panel_is_answered_hides_neither_a_fault_nor_the_answer():
    line = f'Answered ({STAGING}): "yes"'
    with rig() as r:
        r.open()
        r.ask(STAGING)
        r.stop(f'{NO_NEXT}\n{line}')
        told = r.prompt()
        assert 'Next is missing' in told, told
        assert r.state()['lines'] == [STAGING], r.state()['lines']
        r.answer(1, 'yes')
        r.stop(f'{PLAIN}\n{line}')
        assert '"yes"' in r.prompt()


def test_a_line_without_a_number_still_carries_and_closes_what_is_listed():
    for line, left in (
        (f'- {STAGING}', [STAGING]),
        (f'Still open (since May): {STAGING} Yes.', [STAGING]),
        (f'Answered ({STAGING}): "yes"', []),
    ):
        with rig() as r:
            r.stop(STAGING)
            r.prompt()
            assert r.stop(_second(f'None new.\n{line}')) == '', line
            assert r.asks() == left, (line, r.asks())


def test_an_open_item_in_other_words_carries_its_ask():
    for label in ('Open since 23 December:', '**Aberta desde 23/12.**', 'Aberta (desde 23/12):'):
        item = f'\n1. {label} {STAGING} I recommend it.'
        with rig() as r:
            r.stop(form(f'1. {STAGING}'))
            r.prompt()
            assert r.stop(_second(item)) == '', label
            assert r.asks() == [STAGING], (label, r.asks())
        with rig() as r:
            r.stop(_second(item))
            assert r.asks() == [STAGING], (label, r.asks())


def test_the_panel_finds_a_question_that_a_mark_is_around():
    link = f'[{STAGING}](https://a.example/12)'
    for item in (f'*{STAGING}*', f'_{STAGING}_', f'\u201c{STAGING}\u201d', link, f'**{link}**'):
        for rest in ('', ' I recommend yes.'):
            with rig() as r:
                r.open()
                r.ask(STAGING)
                r.stop(form(f'1. {item}{rest}'))
                assert len(r.asks()) == 1 and 'held' in r.ledger()['asks'][0], r.asks()
                r.answer(1, 'yes')
                assert '"yes"' in r.prompt() and r.asks() == [], (item, r.asks())


def test_two_links_are_two_asks_and_what_fits_both_closes_neither():
    one, other = (f'Merge [the change](https://a.example/{n})?' for n in (12, 13))
    with rig() as r:
        r.open()
        r.stop(form(f'1. {one}\n2. {other}'))
        assert r.asks() == [one, other], r.asks()
        r.stop(f'{PLAIN}\nAnswered (merge the change): "yes"')
        assert r.asks() == [one, other], r.asks()
        r.ask('Merge the change?')
        r.answer(1, 'yes')
        assert '"yes"' in r.prompt() and r.asks() == [one, other], r.asks()
        r.stop(f'{PLAIN}\nAnswered ({other}): "no"')
        assert r.asks() == [one], r.asks()


def test_an_answer_that_was_undone_is_told_once():
    for style, check in ((True, None), (False, None), (True, 'observe')):
        for closer in ('c', 'a'):
            with rig(style=style, check=check) as r:
                r.open()
                r.ask(STAGING)
                r.stop(form(f'1. {STAGING}'))
                r.answer(1, 'yes, drop it', session=closer)
                assert ('yes, drop it' in r.prompt()) == (closer == 'c')
                reopen = (
                    'reopen',
                    'pilot',
                    1,
                    '--reason',
                    'it was for another',
                    '--by',
                    'the third',
                )
                r.panel(*reopen)
                (told,) = r.prompt(NOTICE).splitlines()
                for part in (STAGING, 'pilot 1', 'opened again', 'the third', 'it was for another'):
                    assert part in told, (part, told)
                assert 'Do not act on' in told and 'drop it' not in told, told
                assert r.prompt() == '' and r.asks() == [STAGING], 'told twice'
                r.answer(1, 'no')
                assert '"no"' in r.prompt()
                r.panel(*reopen)
                assert 'opened again' in r.prompt(), 'the second time'


def test_an_answer_that_was_undone_is_not_told_to_who_knows_or_never_heard():
    reopen = ('reopen', 'pilot', 1, '--reason', 'a slip', '--by', 'b')
    for heard, opener in ((True, 'a'), (False, 'c')):
        with rig() as r:
            r.open()
            r.ask(STAGING)
            r.ask(INDEX, session='b')
            for each in ('a', 'b'):
                r.stop(form(f'1. {STAGING}'), session=each)
            r.answer(1, 'yes')
            assert 'other thing' in r.prompt(session='b')
            if heard:
                r.prompt()
            r.panel(*reopen, session=opener)
            assert r.prompt() == '', (heard, opener)
            assert r.prompt(session='b') == '', 'the question of another'
    with rig() as r:  # closed again by then
        r.open()
        r.ask(STAGING)
        r.answer(1, 'yes')
        r.prompt()
        r.panel(*reopen)
        r.answer(1, 'no')
        told = r.prompt()
        assert '"no"' in told and 'opened again' not in told, told
        assert r.prompt() == ''


def test_a_question_the_session_closed_and_puts_again_is_a_new_ask():
    for style in (True, False):
        for close in ('withdraw', 'answer'):
            for again in (
                form(f'1. {STAGING}'),
                form(f'1. Still open (since May): {STAGING} Yes.'),
                f'{PLAIN}\n\n{STAGING}',
                f'{PLAIN}\nStill open (since May): {STAGING} Yes.',
            ):
                for listed in (True, False):
                    with rig(style=style) as r:
                        case = (style, close, again, listed)
                        r.open()
                        r.ask(STAGING)
                        r.prompt()
                        if listed:
                            r.stop(form(f'1. {STAGING}'))
                        getattr(r, close)(1, 'done', session='a')
                        r.stop(again)
                        assert r.asks() == [STAGING], case
                        r.stop(PLAIN)
                        r.prompt()
                        assert _named(r.stop(PLAIN)) == [STAGING], case
                        r.ask(STAGING, session='b')
                        r.answer(2, 'yes')
                        told = r.prompt()
                        assert STAGING in told and 'other thing' in told, (case, told)


def test_a_question_the_session_closed_stays_closed_beside_one_like_it():
    merge = 'Should I merge PR 214 into main?'
    port = 'Should I backport PR 214, merged into main, to the 0.34 branch?'
    with rig() as r:
        r.open()
        r.ask(port)
        r.stop(form(f'1. {merge}\n2. {port}'))
        r.answer(1, 'no', session='a')
        r.stop(form(f'1. Still open (since May): {merge} Yes.'))
        assert r.asks() == [merge], r.asks()


def test_a_question_another_session_closed_is_not_a_new_ask_in_that_turn():
    for again in (f'1. {STAGING}', f'1. Still open (since May): {STAGING} Yes.'):
        with rig() as r:
            r.open()
            r.ask(STAGING)
            r.prompt()
            r.stop(form(f'1. {STAGING}'))
            r.answer(1, 'yes')
            r.stop(form(again))
            assert r.asks() == [], r.asks()


def test_the_closings_of_a_turn_are_those_since_its_prompt_whoever_wrote_it():
    old = 'Should I delete the old index?'
    with rig() as r:
        r.open()
        r.ask(old)
        r.prompt()
        r.answer(1, 'yes')
        assert '"yes"' in r.prompt(NOTICE)
        item = 'delete the old index?'
        r.stop(form(f'1. Still open (since May): {item} Yes.', ask='Decision 1.'))
        assert r.asks() == [item], 'the closing was told before: not the question of the panel'
    with rig() as r:
        r.open()
        r.ask(STAGING)
        r.prompt()
        r.answer(1, 'yes')
        r.prompt(NOTICE)
        r.stop(form(f'1. {STAGING}'))
        assert [ask['text'] for ask in r.state()['asks']] == [STAGING], r.state()['asks']
        r.ask(STAGING, session='b')
        r.answer(2, 'no')
        assert 'other thing' in r.prompt(), 'an ask put after the closing is open'


def test_a_first_line_does_not_silence_what_was_put_twice_or_opened_again():
    line = f'{PLAIN}\nAnswered ({STAGING}): "yes"'
    with rig() as r:  # two questions with the same words, neither heard of
        r.open()
        for number in (1, 2):
            r.ask(STAGING)
            r.answer(number, 'yes')
        r.stop(line)
        assert r.prompt().count('"yes"') == 2
    with rig() as r:  # opened again before the session wrote any line
        r.open()
        r.ask(STAGING)
        r.answer(1, 'yes')
        r.panel('reopen', 'pilot', 1, '--reason', 'a slip', '--by', 'b')
        r.answer(1, 'yes')
        r.stop(line)
        assert '"yes"' in r.prompt()


def test_a_line_the_session_wrote_before_silences_nothing():
    for first in (
        f'Answered ({STAGING}): "SECRET yes"',
        f'Respondida (**{STAGING[:-1]}**): "sim"',
        f'Withdrawn ({STAGING}): it is gone',
    ):
        for style in (True, False):
            with rig(style=style) as r:
                r.open()
                r.stop(form(f'1. {STAGING}'))
                r.prompt('yes')
                r.stop(f'{PLAIN}\n{first}')
                assert 'SECRET' not in json.dumps(r.state()), 'only the words of the question'
                r.prompt('ask me again next week')
                r.ask(STAGING)
                r.stop(form(f'1. {STAGING}'))
                r.answer(1, 'yes')
                r.stop(f'{PLAIN}\nAnswered ({STAGING}): "yes"')
                assert '"yes"' in r.prompt() and r.prompt() == '', (style, first)


# ------------------------------------------------- the two switches, the old ledger


def test_each_check_works_with_the_other_off():
    with rig(mode='0') as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.stop(NO_NEXT)
        r.answer(1, 'yes')
        told = r.prompt()
        assert 'Next is missing' in told and INDEX in told, told
        assert not (r.data / 'final-block-gate').exists()
    with rig(check='0') as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX, 'Restart the server'))
        r.answer(1, 'yes')
        assert r.prompt() == ''
        assert _named(r.stop(PLAIN)) == ['Restart the server Nothing reads it.']


def _ledger_of_0_34(r: Rig, *asks: str) -> None:
    """Times in local time without a zone, and an ask that was owed in full."""
    stamp = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    entry = {'ts': stamp, 'advised': True, 'restated': False, 'kept': True, 'full': True}
    ledger = {
        'session_id': 'a',
        'turn': 3,
        'owner_at': datetime.now().timestamp(),
        'gap': True,
        'asks': [{'text': ask, **entry} for ask in asks],
        'left': [{'ts': stamp, 'kind': 'answered', 'text': 'Should I merge it?'}],
        'events': [{'ts': stamp, 'kind': 'observed', 'n': 1, 'asks': ['Should I merge it?']}],
    }
    path = r.data / 'final-block-gate' / 'a.json'
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(ledger), encoding='utf-8')


def test_a_ledger_of_0_34_0_is_read_as_it_is():
    asks = ('Should I delete the old index?', 'Should I restart the server tonight?')
    line = 'Still open (since 23 December): restart the server tonight? I recommend yes.'
    with rig() as r:
        _ledger_of_0_34(r, *asks)
        r.pass_hours(0.01)
        r.open()
        r.ask(asks[0])
        r.answer(1, 'yes')
        assert asks[0] in r.prompt(), 'the panel says whose question it is'
        assert _named(r.stop(PLAIN)) == [asks[1]], r.asks()
        r.prompt()
        assert r.stop(f'{PLAIN}\n{line}') == '', 'the ask was owed in full'
        assert 'answered: Should I merge it?' in gate.health()


def test_a_state_of_an_earlier_version_is_read_as_it_is():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.ask(STAGING, session='b')
        r.stop(form(f'1. {INDEX}\n2. {STAGING}'))
        path = r.data / 'report-form' / 'a.json'
        state = r.state()
        for name in ('prompt_at', 'lines'):
            del state[name]  # what the hook did not write before
        state['asks'][1]['text'] = f'Decision 2: {STAGING}'
        path.write_text(json.dumps(state), encoding='utf-8')
        r.answer(1, 'yes')
        r.answer(2, 'no')
        told = r.prompt()
        assert '"yes"' in told and STAGING in told and '"no"' not in told, told
        assert r.prompt() == ''


def test_after_the_hours_away_every_ask_is_owed_a_line_again():
    line = 'Still open (since 23 December): delete the old index before the release? Yes.'
    with rig(away_hours=2) as r:
        r.prompt('start')
        r.stop(report(INDEX))
        assert r.stop(f'{PLAIN}\n{line}') == ''
        r.pass_hours(3)
        assert _named(r.stop(PLAIN)) == [INDEX]
        r.pass_hours(3)
        r.prompt()
        assert r.stop(f'{PLAIN}\n{line}') == ''


# -------------------------------------------------------------- a partial install


def _run(script: Path, flag: str, payload: dict) -> str:
    proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [sys.executable, '-B', str(script), flag],
        input=json.dumps({'session_id': 'a', **payload}).encode('utf-8'),
        capture_output=True,
        timeout=60,
    )
    assert proc.returncode == 0 and proc.stderr == b'', proc
    return proc.stdout.decode('utf-8')


def test_without_its_libraries_the_gate_works_as_before():
    for lost in ('report_form.py', 'panel.py', 'broken panel.py'):
        with rig() as r:
            if ' ' in lost:  # panel.py is imported only when there is a panel
                r.open()
            copy = r.root / 'plugin'
            for folder in (HOOKS, SCRIPTS):
                to = copy / folder.relative_to(HOOKS.parent)
                shutil.copytree(folder, to, ignore=shutil.ignore_patterns('test_*', '__pycache__'))
            target = copy / 'skills/reader-reports/scripts' / lost.split()[-1]
            target.write_text(
                'raise ImportError', encoding='utf-8'
            ) if ' ' in lost else target.unlink()
            script = copy / 'hooks' / 'final_block_gate.py'
            where = {'cwd': str(r.project)}
            first = f'{NO_NEXT}\nShould I delete the old index?'
            assert _run(script, '--stop', {**where, 'last_assistant_message': first}) == '', lost
            assert _run(script, '--prompt-submit', {**where, 'prompt': 'go'}) == '', lost
            out = _run(script, '--stop', {**where, 'last_assistant_message': PLAIN})
            assert 'Should I delete the old index?' in out, lost
            assert not (r.data / 'report-form').exists(), lost


def test_a_real_process_tells_a_fault_in_utf8():
    os_env = {'PYTHONIOENCODING': 'cp1252'}
    with rig(fields=['Resultado', 'Decis\u00f5es', '\u6b21', 'Pergunta']) as r:
        os.environ.update(os_env)
        script = HOOKS / 'final_block_gate.py'
        text = '**Resultado**: a.\n**Decis\u00f5es**: b.\n**Pergunta**: c.'
        where = {'cwd': str(r.project)}
        assert _run(script, '--stop', {**where, 'last_assistant_message': text}) == ''
        told = json.loads(_run(script, '--prompt-submit', {**where, 'prompt': 'go'}))
        assert '\u6b21 is missing' in told['hookSpecificOutput']['additionalContext'], told


if __name__ == '__main__':
    for name, case in list(globals().items()):
        if name.startswith('test_'):
            case()
    print('ok: a fault is told once at the next prompt, and the panel says which asks are open')
