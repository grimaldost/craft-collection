"""Tests of the checks around a message: the four fields, and what a panel says of an ask.

`final_block_gate.py` runs two checks in its two arms. The field check stores at Stop what a
report got wrong and tells it once at the next prompt, with the questions the panel closed and
the reader's return after a day. The pending-asks gate takes its asks from the numbered
decisions and lets a covering panel say which of them are open.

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

    def settings(self, style: bool = False, **given: object) -> None:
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

    def panel(self, *args: object) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert panel.main([str(arg) for arg in args]) == 0, args
        return out.getvalue()

    def open(self, name: str = 'pilot') -> None:
        self.panel('open', name, '--title', 'The pilot', '--folder', self.project, '--also')

    def ask(self, question: str, name: str = 'pilot') -> None:
        given = {
            'name': question,
            'context': 'Nothing reads it.',
            'recommendation': {'option': 'none', 'reason': 'It is yours.'},
            'if_it_waits': 'The night stays long.',
        }
        self._file('question.json', json.dumps(given))
        self.panel('ask', name, '--from', self.root / 'question.json', '--by', 'someone else')

    def answer(self, number: int, words: str, name: str = 'pilot') -> None:
        self._file('answer.txt', words)
        self.panel('answer', name, number, '--from', self.root / 'answer.txt', '--by', 'b')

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
def rig(style: bool = False, check: str | None = None, mode: str | None = 'on', **given: object):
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
    for message in (PLAIN, notes):
        with rig() as r:
            r.stop(message)
            assert r.prompt() == '', message
    with rig(style=True) as r:
        r.stop(notes)
        assert 'Outcome is missing' in r.prompt()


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


def test_the_state_folder_can_be_moved():
    with rig() as r:
        os.environ['SESSION_WORKFLOW_REPORT_FORM_DIR'] = str(r.root / 'elsewhere')
        r.stop(NO_NEXT)
        assert (r.root / 'elsewhere' / 'a.json').is_file()
        assert not (r.data / 'report-form').exists()


def test_a_fault_that_could_not_be_printed_is_told_again():
    class Broken(io.StringIO):
        def write(self, text):
            raise UnicodeEncodeError('charmap', str(text), 0, 1, 'no such character')

    with rig() as r:
        r.stop(NO_NEXT)
        payload = {'session_id': 'a', 'cwd': str(r.project), 'prompt': 'go on'}
        with contextlib.redirect_stdout(Broken()):
            assert gate.handle_prompt_submit(payload) == 0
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
        for shown in (page, page.replace('\\', '/')):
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
        r.panel('close', 'pilot')
        r.stop(RIGHT)
        assert r.prompt() == '', 'the panel is closed'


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
        assert r.prompt() == ''


def test_a_reader_who_did_not_choose_the_style_is_not_told_of_the_day():
    with rig() as r:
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


def test_the_last_field_repeats_only_a_decision_of_its_message():
    asked = 'Decision 3: should I delete the old index?'
    for decisions in ('None', f'1. **{INDEX}** Yes or no.'):
        with rig() as r:
            r.stop(f'**Outcome**: a.\n**Decisions**\n{decisions}\n**Next**: b.\n**Ask**: {asked}')
            assert any('Decision 3' in ask for ask in r.asks()), (decisions, r.asks())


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
        (f'{line}\n\nShould I restart the server?', ['Should I restart the server?']),
        (line, []),
        ('None', []),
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


def test_a_withdrawn_question_is_told_with_its_reason():
    with rig(check='observe') as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.panel('withdraw', 'pilot', 1, '--reason', 'the index is gone', '--by', 'b')
        told = r.prompt()
        assert INDEX in told and 'the index is gone' in told, told


def test_a_question_closed_before_this_session_put_it_is_not_told():
    with rig() as r:
        r.open()
        r.ask(INDEX)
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


def test_an_ask_a_line_closed_keeps_its_question_from_the_next_one():
    with rig() as r:
        r.open()
        r.stop(report(INDEX, BACKUP))
        r.stop(f'{PLAIN}\nAnswered (delete the old index before the release): "yes"')
        r.ask(INDEX)
        r.answer(1, 'yes')
        r.stop(PLAIN)
        assert r.asks() == [BACKUP], r.asks()


def test_a_question_that_may_be_either_of_two_asks_closes_none():
    asks = [f'Delete the old index before the {word} release?' for word in ('next', 'spring')]
    with rig() as r:
        r.open()
        r.stop(report(*asks))
        r.ask(INDEX)
        r.answer(1, 'yes')
        r.stop(PLAIN)
        assert r.asks() == asks, r.asks()


def test_an_ask_the_panel_no_longer_blocks_can_be_closed_by_a_line():
    with rig() as r:
        r.open()
        r.ask(INDEX)
        r.stop(report(INDEX))
        r.answer(1, 'later')
        r.stop(PLAIN)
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
        r.panel('open', 'far', '--title', 'Far', '--folder', r.root / 'elsewhere')
        r.ask(INDEX, 'far')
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
        assert r.prompt() == ''
        assert _named(r.stop(PLAIN)) == [asks[1]], r.asks()
        r.prompt()
        assert r.stop(f'{PLAIN}\n{line}') == '', 'the ask was owed in full'
        assert 'answered: Should I merge it?' in gate.health()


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
