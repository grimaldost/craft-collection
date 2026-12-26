"""Tests of the forms of a report to the reader.

The style defines five forms in place of the four-field block. A new decision goes in full,
once; an old one takes one line, `Still open (since <date>): <the ask>? <recommendation>`, in
every closing message. The pending-asks gate reads the same rules, and its list now
outlives the turn: an owner-typed prompt opens a turn in which every ask still listed is
owed one line again. Only `Answered (<the ask>): "<words>"` and `Withdrawn (<the ask>):
<reason>` take an ask off.

Every gate case feeds `hooks/final_block_gate.py` what the harness does: a JSON payload in
bytes on stdin and a cp1252 stdout, with its ledger in a temporary folder. The rig calls the
handlers in this process, since a process a call made the file slow; two cases start real
ones. A gap is made by moving every time in the ledger back, so no case waits and none
depends on a field name.

Stdlib-runnable:
`python plugins/session-workflow/hooks/test_final_block_gate_report_forms.py` prints `ok:`.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import final_block_gate as gate

PLUGIN = Path(__file__).resolve().parent.parent
SCRIPT = PLUGIN / 'hooks' / 'final_block_gate.py'
STYLE = PLUGIN / 'output-styles' / 'step-digest.md'
GATE = 'SESSION_WORKFLOW_FINAL_BLOCK_GATE'
STATE_DIR = 'SESSION_WORKFLOW_FINAL_BLOCK_GATE_DIR'
SESSION = 'section-9-0001'

NOTICE = (
    '<task-notification>\n<task-id>b1</task-id>\n<status>completed</status>\n'
    '<summary>Background command completed (exit code 0)</summary>\n</task-notification>'
)
ASK = 'Should I merge pull request 214 into main now?'
OTHER = 'Should I close pull request 198 as superseded?'
FULL = f'{ASK} Options: now, or after the nightly run. Recommendation: now.'
PLAIN_END = 'The second gate run passed. One run is left.'
DONE = 'Merged pull request 214 into main. The nightly run is next.'
LINE = 'Still open (since 23 December): merge pull request 214? I recommend merging it.'
SHORT = f'{PLAIN_END}\n{LINE}'
ANSWERED = 'Answered (merging pull request 214): "yes, go ahead"'
TASK = {'id': 't1', 'type': 'shell'}
_ISO = re.compile(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d')


class Rig:
    """One session's gate, switched on, with its ledger in a temporary folder."""

    def __init__(self, root: Path, mode: str | None = 'on', real: bool = False):
        self.real = real  # start a process for each call, as the harness does
        self.state = root / 'ledger'
        drop = {'PYTHONUTF8', 'CLAUDE_PLUGIN_DATA'}
        self.env = {k: v for k, v in os.environ.items() if k not in drop}
        self.env.update(
            {
                'PYTHONIOENCODING': 'cp1252',
                'PYTHONDONTWRITEBYTECODE': '1',
                STATE_DIR: str(self.state),
            }
        )
        self.env.pop(GATE, None)
        if mode is not None:
            self.env[GATE] = mode

    def _run(self, flag: str, raw: bytes) -> bytes:
        """What the gate prints for `flag`, from a process of its own or in this one."""
        if self.real:
            proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
                [sys.executable, str(SCRIPT), flag],
                input=raw,
                capture_output=True,
                env=self.env,
                timeout=60,
            )
            assert proc.returncode == 0 and proc.stderr == b'', (proc.returncode, proc.stderr)
            return proc.stdout
        # The same bytes, console and environment, without an interpreter start. It calls the
        # handlers, not `main`, which turns a crash into silence.
        saved, saved_stdin, out = dict(os.environ), sys.stdin, io.BytesIO()
        stdout = io.TextIOWrapper(out, encoding='cp1252')
        try:
            os.environ.clear()
            os.environ.update(self.env)
            sys.stdin = io.TextIOWrapper(io.BytesIO(raw), encoding='utf-8')
            with contextlib.redirect_stdout(stdout):
                if flag == '--health':
                    gate._print_health()
                elif flag == '--prompt-submit':
                    assert gate.handle_prompt_submit(gate._load_stdin_json()) == 0
                else:
                    gate.handle_stop(gate._load_stdin_json(), emit=gate.emit_json)
            stdout.flush()
        finally:
            sys.stdin = saved_stdin
            os.environ.clear()
            os.environ.update(saved)
        return out.getvalue()

    def _hook(self, flag: str, payload: dict) -> str:
        raw = json.dumps({'session_id': SESSION, **payload}).encode('utf-8')
        return self._run(flag, raw).decode('utf-8')

    def owner(self, text: str = 'And what about the docs?') -> None:
        assert self._hook('--prompt-submit', {'prompt': text}) == ''

    def health(self) -> str:
        """What a person sees of the ledger."""
        return self._run('--health', b'').decode('cp1252')

    def events(self, kind: str) -> list[dict]:
        """The ledger's own record of what it decided, which observe mode is judged by."""
        out = []
        for path in self.state.rglob('*.json'):
            data = json.loads(path.read_text(encoding='utf-8'))
            out += [e for e in data.get('events', []) if e.get('kind') == kind]
        return out

    def notice(self) -> None:
        assert self._hook('--prompt-submit', {'prompt': NOTICE}) == ''

    def stop(self, message: str, tasks: tuple = ()) -> str:
        """The advice the gate gave at this stop, '' when it was silent."""
        out = self._hook(
            '--stop',
            {
                'hook_event_name': 'Stop',
                'last_assistant_message': message,
                'background_tasks': list(tasks),
            },
        )
        return json.loads(out)['hookSpecificOutput']['additionalContext'] if out.strip() else ''

    def pass_hours(self, hours: float) -> None:
        """Move every time the ledger holds back, whatever the field that holds it."""
        files = [p for p in self.state.rglob('*') if p.is_file()]
        assert files, 'the gate wrote no ledger'
        for path in files:
            data = json.loads(path.read_text(encoding='utf-8'))
            path.write_text(json.dumps(_back(data, hours)), encoding='utf-8')
            old = path.stat().st_mtime - hours * 3600
            os.utime(path, (old, old))


def _back(value: object, hours: float) -> object:
    if isinstance(value, dict):
        return {k: _back(v, hours) for k, v in value.items()}
    if isinstance(value, list):
        return [_back(v, hours) for v in value]
    if isinstance(value, str) and _ISO.match(value):
        moved = datetime.fromisoformat(value[:19]) - timedelta(hours=hours)
        return moved.strftime('%Y-%m-%dT%H:%M:%S') + value[19:]
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 1_500_000_000:
        return value - hours * 3600
    return value


@contextlib.contextmanager
def rig(mode: str | None = 'on', real: bool = False):
    with tempfile.TemporaryDirectory() as tmp:
        yield Rig(Path(tmp), mode, real)


def _asks_named(advice: str) -> list[str]:
    return [line[2:] for line in advice.splitlines() if line.startswith('- ')]


# ------------------------------------------------------------- what is an ask


def test_a_message_that_owes_nothing_is_not_an_ask():
    with rig() as r:
        assert r.stop('The lock change is in.\n**Decisions**: none') == ''
        r.notice()
        assert r.stop(PLAIN_END) == ''


def test_a_decisions_heading_is_not_an_ask():
    with rig() as r:
        r.stop(f'**Decisions**\n1. {FULL}')
        r.notice()
        assert _asks_named(r.stop(PLAIN_END)) == [ASK]


def test_two_asks_that_share_words_are_two_asks():
    with rig() as r:
        r.stop(f'{ASK}\n{OTHER}')
        r.notice()
        assert _asks_named(r.stop(PLAIN_END)) == [ASK, OTHER]


def test_an_ask_that_adds_a_subject_is_not_swallowed():
    first, second = (
        'Should I merge the lock change now?',
        'Should I merge the lock change and the index change now?',
    )
    with rig() as r:
        r.stop(f'Is that ok?\n{first}')
        r.notice()
        r.stop(f'Is that ok?\n{second}\nShould I delete the old folder tonight?')
        r.owner()
        named = _asks_named(r.stop(PLAIN_END))
        assert named == ['Is that ok?', second, 'Should I delete the old folder tonight?'], named


def test_a_short_ask_does_not_swallow_a_later_one():
    asks = ['Is that ok?', 'Should I merge now?', ASK]
    with rig() as r:
        for ask in asks:
            r.stop(ask)
            r.notice()
        r.owner()
        named = _asks_named(r.stop(PLAIN_END))
        assert named == asks, named


def test_an_offer_leaves_at_the_prompt_and_is_logged():
    offers = ['Let me know if the docs need more examples.', 'Me avise se quiser mais detalhes.']
    with rig() as r:
        r.stop('\n'.join(offers))
        r.owner()
        assert r.stop(PLAIN_END) == ''
        assert all(offer in r.health() for offer in offers), r.health()


def test_words_that_can_hold_a_decision_do_not_leave_at_the_prompt():
    asks = [
        'The name of the folder is your call.',
        'Let me know whether to merge pull request 214.',
        'If you want, should I delete the old index tonight?',
    ]
    with rig() as r:
        r.stop('\n'.join(asks))
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == asks


def test_a_list_heading_does_not_outlive_its_turn():
    with rig() as r:
        r.stop('Open questions for you:\nDecisões pendentes para você:')
        r.owner()
        assert r.stop(PLAIN_END) == ''


def test_a_label_followed_by_a_request_is_an_ask_and_stays():
    asks = [
        'Approval needed: delete the old index tonight.',
        'Decision: should I merge pull request 214 now?',
    ]
    with rig() as r:
        r.stop('\n'.join(asks))
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == asks


def test_a_heading_that_leaves_is_shown():
    with rig() as r:
        r.stop('Open questions for you:')
        r.owner()
        assert 'Open questions for you:' in r.health(), r.health()


def test_a_question_to_the_reader_is_seen_in_the_forms_the_style_teaches():
    asks = [
        'Should I delete the old index?',
        'Do you want pull request 214 merged?',
        'Devo rodar a suite inteira hoje?',
        'Posso apagar os seis itens da tabela?',
    ]
    with rig() as r:
        r.stop('\n'.join(asks))
        r.notice()
        assert _asks_named(r.stop(PLAIN_END)) == asks


def test_the_new_decision_of_the_style_example_is_seen():
    example = re.findall(r'(?ms)^```\n(.*?)^```', STYLE.read_text(encoding='utf-8'))[0]
    with rig() as r:
        r.stop(example)
        r.notice()
        named = _asks_named(r.stop(PLAIN_END))
        assert len(named) == 1 and named[0].startswith('Should I '), named


# --------------------------------------------------------------- the short form


def test_the_short_form_carries_an_ask_by_one_of_its_words():
    with rig() as r:
        r.stop('Should I merge the lock change now?')
        r.notice()
        assert r.stop(PLAIN_END + '\nStill open (since 23 December): the merge.') == ''


def test_a_marker_a_number_or_bold_before_the_label_is_ignored():
    with rig() as r:
        r.stop('Should I merge the lock change now?')
        r.notice()
        assert r.stop(PLAIN_END + '\n1. **Still open** (since 23 December): the merge.') == ''


def test_the_words_of_the_label_and_the_place_do_not_count():
    ask = 'Should I open the closing report now?'
    with rig() as r:
        r.stop(ask)
        r.notice()
        line = 'Still open (closing message, status report of 14:02): the merge.'
        assert _asks_named(r.stop(f'{PLAIN_END}\n{line}')) == [ask]


def test_the_short_form_line_is_not_a_new_ask():
    # The line is a question to the reader, and the ask has one content word, so the gate on
    # the base takes the line for a second ask.
    with rig() as r:
        r.stop('Posso juntar isso agora?')
        r.notice()
        line = 'Em aberto (desde 23/12): posso juntar o PR 214? Recomendo juntar.'
        assert r.stop('A segunda rodada passou.\n' + line) == ''
        r.notice()
        assert r.stop('A terceira rodada passou.') == '', 'the short line was recorded as an ask'


def test_short_function_words_do_not_name_an_ask():
    words = 'the and for not now you can may que com por uma dos das'
    ask = f'Should I archive reports {words} today?'
    with rig() as r:
        r.stop(ask)
        r.notice()
        assert _asks_named(r.stop(f'{PLAIN_END}\nStill open (since 23 December): {words}?')) == [
            ask
        ]


def test_the_recommendation_of_a_line_does_not_name_an_ask():
    lock, index = 'Should I merge the lock change now?', 'Should I delete the old index tonight?'
    line = 'Still open (since 23 December): the merge? I recommend deleting the old index tonight first.'
    with rig() as r:
        r.stop(f'{lock}\n{index}')
        r.notice()
        assert _asks_named(r.stop(f'{PLAIN_END}\n{line}')) == [index]


def test_the_number_of_an_ask_in_its_message_is_not_part_of_it():
    with rig() as r:
        r.owner('start')
        r.stop(f'1) {ASK}\n2) {OTHER}')
        r.pass_hours(25)
        r.owner()
        assert r.stop(f'1) {OTHER}\n2) {ASK}') == ''
        r.owner()
        assert len(_asks_named(r.stop(PLAIN_END))) == 2, 'an ask was recorded twice'


def test_a_decision_put_without_a_question_is_not_seen():
    # Why the style wants the question in the message even when a box carries it.
    decision = 'Pull request 214 can go into main now or after the nightly run. I recommend now.'
    for text, named in ((decision, []), (f'{ASK} {decision}', [ASK])):
        with rig() as r:
            r.stop(text)
            r.notice()
            assert _asks_named(r.stop(PLAIN_END)) == named


def test_a_line_without_its_place_is_not_the_short_form():
    ask = 'Should I merge the lock change now?'
    with rig() as r:
        r.stop(ask)
        r.notice()
        assert _asks_named(r.stop(PLAIN_END + '\nStill open: the merge.')) == [ask]


def test_a_short_line_covers_one_ask():
    other = 'Should I delete the merge worktree tonight?'
    with rig() as r:
        r.stop(f'{ASK}\n{other}')
        r.notice()
        assert _asks_named(r.stop(SHORT)) == [other]


def test_a_line_repeated_for_one_ask_does_not_cover_a_later_one():
    # Matching a line only to the asks still owed would give this one to `other`.
    other = 'Should I delete the merge worktree tonight?'
    with rig() as r:
        r.stop(ASK)
        r.notice()
        assert r.stop(f'{SHORT}\n{other}') == ''
        r.notice()
        assert _asks_named(r.stop(SHORT)) == [other]


def test_a_line_with_a_number_is_for_the_ask_with_that_number():
    line = 'Still open (since 23 December): pull request 198.'
    for ending in (line, f'{line}\n{line}'):
        with rig() as r:
            r.stop(f'{ASK}\n{OTHER}')
            r.notice()
            assert _asks_named(r.stop(ending)) == [ASK], ending


def test_a_number_alone_carries_its_ask():
    with rig() as r:
        r.stop(f'{ASK}\n{OTHER}')
        r.notice()
        assert _asks_named(r.stop('Still open (since 23 December): #214')) == [OTHER]


def test_a_tie_goes_to_the_oldest_ask_not_yet_covered():
    first, second = 'Should I merge the lock change now?', 'Should I merge the index change now?'
    line = 'Still open (since 23 December): the merge.'
    with rig() as r:
        r.stop(f'{first}\n{second}')
        r.notice()
        assert _asks_named(r.stop(f'{PLAIN_END}\n{line}')) == [second]


# ------------------------------------------------- the list outlives the turn


def test_an_ask_is_owed_a_line_after_the_owners_next_prompt():
    with rig() as r:
        r.stop(ASK)
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == [ASK]


def test_an_ask_is_named_once_a_turn():
    with rig() as r:
        r.stop(ASK)
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == [ASK]
        r.notice()
        assert r.stop(PLAIN_END) == ''
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == [ASK]


def test_a_line_keeps_the_ask_on_the_list():
    with rig() as r:
        r.stop(ASK)
        r.owner()
        assert r.stop(SHORT) == ''
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == [ASK]


def test_an_ask_carried_once_is_not_owed_again_in_the_same_turn():
    with rig() as r:
        r.stop(ASK)
        r.owner()
        assert r.stop(SHORT) == ''
        r.notice()
        assert r.stop(PLAIN_END) == ''


def test_a_closing_line_takes_an_ask_off_for_good():
    lines = (
        ANSWERED,
        'Withdrawn (merge pull request 214): the branch is gone.',
        '- **Respondida** (merge do pull request 214): “sim, pode”',
        '1. Retirada (merge do pull request 214): o ramo foi apagado.',
    )
    for line in lines:
        with rig() as r:
            r.owner('start')
            r.stop(ASK)
            r.owner('yes')
            r.stop(PLAIN_END)
            r.notice()
            assert r.stop(f'{PLAIN_END}\n{line}') == '', line
            r.pass_hours(25)
            r.notice()
            assert r.stop(PLAIN_END) == ''
            r.owner()
            assert r.stop(PLAIN_END) == ''
            assert ASK in r.health(), r.health()


def test_nothing_but_a_closing_line_takes_an_ask_off():
    lock, suite = 'Should I merge the lock change now?', 'Should I run the gate suite now?'
    for ask, message in (
        (ASK, DONE),
        (ASK, 'The merge of pull request 214 into main no longer applies.'),
        (ASK, 'I did not merge pull request 214 into main.'),
        (ASK, f'The checks of pull request 214 passed, so it can go into main.\n{LINE}'),
        (ASK, f'{ASK} Recommendation: merge pull request 214 into main.'),
        (ASK, 'Answered (merge pull request 214): yes'),
        (ASK, 'Answered (merge pull request 214): ""'),
        (ASK, 'Answered: merge pull request 214, "yes".'),
        (ASK, 'Withdrawn (merge pull request 214): -'),
        (lock, 'The lock change passed its review.'),
        (suite, 'The gate suite passed.'),
    ):
        with rig() as r:
            r.stop(ask)
            r.owner('yes')
            r.stop(message)
            r.owner()
            named = _asks_named(r.stop(PLAIN_END))
            assert named == [ask], (message, named)


def test_a_closing_line_does_not_close_an_ask_it_does_not_name():
    # Each shares a word with one of the asks, which is enough for a `Still open` line.
    for line in ('the lock change', 'pull request 231', 'the index change of pull request 231'):
        for ask in ('Should I merge the index change now?', ASK):
            with rig() as r:
                r.stop(ask)
                r.owner()
                assert _asks_named(r.stop(f'{PLAIN_END}\nAnswered ({line}): "yes"')) == [ask], line


def test_a_closing_line_that_fits_two_asks_closes_none_and_both_are_named():
    asks = ['Should I merge the lock change now?', 'Should I merge the index change now?']
    with rig() as r:
        r.stop('\n'.join(asks))
        r.owner('yes')
        r.stop(PLAIN_END)
        r.notice()
        assert _asks_named(r.stop(f'{PLAIN_END}\nAnswered (the merge): "yes"')) == asks


def test_a_parenthesis_without_a_content_word_closes_nothing():
    for name in ('PR', 'it', 'that one, now'):
        with rig() as r:
            r.stop(ASK)
            r.owner('yes')
            assert _asks_named(r.stop(f'{PLAIN_END}\nAnswered ({name}): "yes"')) == [ASK], name


def test_the_text_of_an_ask_closes_it_whatever_else_it_fits():
    short = 'Should I merge now?'
    with rig() as r:
        r.stop(f'{short}\n{ASK}')
        r.owner('yes')
        assert _asks_named(r.stop(f'{PLAIN_END}\nAnswered ({short}): "yes"')) == [ASK]


def test_a_closing_line_is_read_before_the_new_asks_of_its_message():
    new = 'Should I merge pull request 214 into main tonight?'
    with rig() as r:
        r.stop(ASK)
        r.owner('only after the nightly run')
        line = 'Answered (merge pull request 214): "only after the nightly run"'
        assert r.stop(f'{new}\n{line}') == ''
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == [new]


def test_every_closing_line_reads_the_list_as_the_message_found_it():
    lock, index = 'Should I merge the lock change now?', 'Should I merge the index change now?'
    with rig() as r:
        r.stop(f'{lock}\n{index}')
        r.owner('yes')
        lines = 'Answered (merge the lock change): "yes"\nAnswered (the merge): "yes"'
        assert _asks_named(r.stop(f'{PLAIN_END}\n{lines}')) == [index]


def test_the_shorter_of_two_joined_asks_is_shown():
    short, longer = 'Should I delete the old index?', 'Should I delete the old index backup?'
    for first, second in ((short, longer), (longer, short)):
        with rig() as r:
            r.stop(first)
            r.stop(second)
            assert short in r.health(), r.health()


def test_health_shows_what_the_console_cannot_encode():
    ask = 'Should I merge the change a → b now?'
    with rig() as r:
        r.stop(ask)
        r.owner('yes')
        r.stop('Answered (merge the change): "yes → go"')
        assert 'Should I merge the change a ' in r.health(), r.health()


def test_a_wordless_ask_can_be_closed():
    with rig() as r:
        r.stop(f'Is that ok?\n{ASK}')
        r.owner('yes')
        assert _asks_named(r.stop('Answered (Is that ok?): "yes"')) == [ASK]


def test_a_closing_line_is_not_a_new_ask():
    with rig() as r:
        r.stop(ASK)
        r.owner('yes')
        r.stop('Withdrawn (merge pull request 214): why would you merge it now?')
        r.owner()
        assert r.stop(PLAIN_END) == ''


def test_the_advice_offers_the_three_lines():
    with rig() as r:
        r.stop(ASK)
        r.owner()
        advice = r.stop(PLAIN_END)
        assert all(f'{label} (' in advice for label in ('Still open', 'Answered', 'Withdrawn')), (
            advice
        )


def test_the_word_rule_is_only_a_hint():
    def hints(r):
        return [ln for ln in r.health().splitlines() if 'maybe answered: ' in ln]

    for mode in (None, 'on'):
        with rig(mode) as r:
            r.stop(f'{ASK}\nShould I run the gate suite now?')
            r.owner('yes')
            r.stop(f'{DONE}\nThe gate suite passed.')
            seen = hints(r)
            assert len(seen) == 1 and ASK in seen[0], seen
            assert 'Merged pull request 214 into main.' in seen[0], seen
    with rig() as r:
        r.stop(ASK)
        r.owner()
        r.stop(f'{ASK} Recommendation: merge pull request 214 into main.')
        assert not hints(r), 'the message carries the ask'


def test_an_ask_put_again_as_a_question_stays_on_the_list():
    # The second has no word addressed to the reader, so the ask detector alone misses it.
    for again in (FULL, 'Merge pull request 214 into main now? Options: now or tonight.'):
        with rig() as r:
            r.stop(ASK)
            r.owner()
            assert r.stop(again) == '', again
            r.owner()
            assert ASK in _asks_named(r.stop(PLAIN_END)), again


# ------------------------------------------------------- a gap of more than a day


def test_an_ask_the_cap_pushes_out_is_shown():
    with rig() as r:
        words = [f'folder{a}{b}' for a in 'abcde' for b in 'abcdefghi']
        for i in range(0, 45, 9):
            r.stop('\n'.join(f'Should I archive {w} now?' for w in words[i : i + 9]))
            r.notice()
        health = r.health()
        assert [w for w in words if w in health] == words[:5], health


def test_an_ask_past_the_tenth_of_a_message_is_shown_as_dropped():
    asks = [f'Should I archive folder{c} now?' for c in 'abcdefghijkl']
    with rig() as r:
        r.stop('\n'.join(asks))
        health = r.health()
        assert [a for a in asks if a in health] == asks[10:], health


def test_what_left_the_list_outlives_the_cap_on_events():
    with rig() as r:
        r.stop(ASK)
        r.owner('yes')
        r.stop(ANSWERED)
        for path in r.state.rglob('*.json'):
            data = json.loads(path.read_text(encoding='utf-8'))
            data['events'] += [
                {'ts': '2026-01-01T00:00:00', 'kind': 'observed', 'n': 1, 'asks': ['x']}
            ] * 250
            path.write_text(json.dumps(data), encoding='utf-8')
        r.stop(PLAIN_END)
        assert ASK in r.health(), r.health()


def test_after_a_day_without_the_owner_the_line_is_not_enough():
    for ended_by in ('notice', 'owner'):
        with rig() as r:
            r.owner('start')
            r.stop(ASK)
            r.pass_hours(25)
            getattr(r, ended_by)()
            advice = r.stop(SHORT)
            assert _asks_named(advice) == [ASK], ended_by
            assert 'Still open (' not in advice, 'the advice offers the form it refused'
            assert 'Answered (' in advice and 'Withdrawn (' in advice, advice


def test_after_a_gap_progress_about_the_subject_is_not_the_full_text():
    with rig() as r:
        r.owner('start')
        r.stop(ASK)
        r.pass_hours(25)
        r.notice()
        assert _asks_named(r.stop('The checks of pull request 214 passed.')) == [ASK]


def test_one_question_carries_one_ask():
    lock, index = 'Should I merge the lock change now?', 'Should I merge the index change now?'
    for wait in (0, 25):
        with rig() as r:
            r.owner('start')
            r.stop(f'{lock}\n{index}')
            r.pass_hours(wait)
            r.notice()
            assert _asks_named(r.stop(f'{PLAIN_END}\n{lock}')) == [index], wait
    with rig() as r:
        r.stop(f'{lock}\n{index}')
        r.owner()
        assert _asks_named(r.stop(f'{PLAIN_END}\n{lock}')) == [index]


def test_a_new_question_does_not_carry_an_old_ask():
    # Each new one shares two words or more with the old, which would do for a line.
    for old, new in (
        ('Should I merge the lock change now?', 'Should I merge the index change now?'),
        (ASK, OTHER),
    ):
        with rig() as r:
            r.stop(old)
            r.owner()
            assert _asks_named(r.stop(f'{PLAIN_END}\n{new}')) == [old], new


def test_after_a_day_without_the_owner_the_full_text_is_enough():
    for ended_by in ('notice', 'owner'):
        with rig() as r:
            r.owner('start')
            r.stop(ASK)
            r.pass_hours(25)
            getattr(r, ended_by)()
            assert r.stop(FULL) == '', ended_by


def test_a_gap_is_carried_once_and_the_lines_are_enough_again():
    with rig() as r:
        r.owner('start')
        r.stop(ASK)
        r.pass_hours(25)
        r.notice()
        assert r.stop(FULL) == ''
        r.pass_hours(6)
        r.notice()
        assert r.stop(SHORT) == ''
        r.owner()
        assert r.stop(SHORT) == '', 'the return asked for the full text again'
        r.pass_hours(25)
        r.owner()
        assert _asks_named(r.stop(SHORT)) == [ASK], 'the next gap is a new one'


def test_messages_after_notices_do_not_hide_a_day_without_the_owner():
    with rig() as r:
        r.owner('start')
        r.stop(ASK)
        r.pass_hours(15)
        r.notice()
        assert r.stop(SHORT) == ''
        r.pass_hours(15)
        r.owner()
        assert _asks_named(r.stop(SHORT)) == [ASK]


def test_a_gap_is_still_owed_when_work_was_in_flight():
    with rig() as r:
        r.owner('start')
        r.stop(ASK)
        r.pass_hours(25)
        r.notice()
        assert r.stop(SHORT, tasks=(TASK,)) == '', 'no advice while a task runs'
        r.notice()
        assert _asks_named(r.stop(SHORT)) == [ASK]


def test_within_a_day_the_line_is_enough():
    with rig() as r:
        r.owner('start')
        r.stop(ASK)
        r.pass_hours(23)
        r.notice()
        assert r.stop(SHORT) == ''


def test_after_a_gap_more_than_ten_asks_can_be_carried_at_once():
    asks = [f'Should I archive folder{c} now?' for c in 'abcdefghijkl']
    with rig() as r:
        r.owner('start')
        r.stop('\n'.join(asks[:6]))
        r.stop('\n'.join(asks))
        r.pass_hours(25)
        r.owner()
        assert r.stop('\n'.join(asks)) == ''


def test_observe_mode_prints_nothing_and_records_what_it_would_say():
    with rig(mode=None) as r:
        r.stop(ASK)
        r.owner()
        assert r.stop(PLAIN_END) == ''
        assert [e['asks'] for e in r.events('observed')] == [[ASK]], r.events('observed')


# ------------------------------------------------------------------ the texts


def _style() -> str:
    return re.sub(r'\s+', ' ', STYLE.read_text(encoding='utf-8'))


FORMS = (
    (
        'turn reply',
        'a turn that did work',
        'what changed, what is needed from the reader, what comes next',
        '700 characters',
    ),
    (
        'decision request',
        'a new decision',
        'what to decide, between what, the recommendation and why, what waiting costs',
        '900 each',
    ),
    (
        'program state',
        'asked for; after more than a day; a series closes',
        'what it is, what runs, what changed, what waits for the reader',
        '1,200 characters',
    ),
    (
        'closing report',
        'a program closes; a study is delivered; asked for',
        'was the promise delivered, how it was checked, what is left, the decisions owed',
        'first screen',
    ),
    ('hand-back', 'between agents', '`context-handoff`', 'as there'),
)


def test_the_style_defines_the_five_forms():
    lines = STYLE.read_text(encoding='utf-8').splitlines()
    rows = [
        tuple(c.strip() for c in ln.strip('|').split('|')) for ln in lines if ln.startswith('|')
    ]
    assert tuple(rows[2:]) == FORMS, rows


def test_the_style_has_no_field_labels():
    text = STYLE.read_text(encoding='utf-8')
    found = [f for f in ('**Outcome**', '**Next**', '**Ask**', 'Decisions: none') if f in text]
    assert not found, found


def test_the_style_describes_the_reader():
    flat = _style()
    assert 'as a project manager would' in flat and 'do not keep the details' in flat


def test_the_style_puts_a_new_decision_in_full_and_an_old_one_in_a_line():
    flat = _style()
    for rule in (
        'The 700 and 1,200 leave decisions out: each new one has its 900, each old one its line',
        'A new decision goes in full, once, as a question to the reader: '
        '`Should I ...?`, `Do you want ...?`, `Devo ...?`, `Posso ...?`',
        'an act only the reader can do, needs no options. "No recommendation" is allowed',
        'gives it one line instead, and no count replaces a line',
        '`Still open (since <date>): <the ask>? <recommendation>`, about 160 characters',
        'with any deadline, and a place only if a document or link',
        'Several asks are numbered: never refer to an ask by its number alone',
        'These lines end the message: what blocks work now, what leaves a risk open, oldest first',
    ):
        assert rule in flat, rule
    for old in ('is repeated here in full', 'never points to an earlier message'):
        assert old not in flat, f'the old rule contradicts the new one: {old}'


def test_the_style_closes_a_decision_with_one_of_two_lines():
    flat = _style()
    assert '`Answered (<the ask>): "<the reader\'s words>"`' in flat
    assert '`Withdrawn (<the ask>): <reason>`' in flat


def test_the_style_shows_the_lines_in_both_languages():
    text = STYLE.read_text(encoding='utf-8')
    examples = '\n'.join(re.findall(r'(?ms)^```\n(.*?)^```', text))
    assert re.search(r'^Still open \(since [^()]+\): [^?]+\? \S', examples, re.M), examples
    assert re.search(r'^Em aberto \(desde [^()]+\): [^?]+\? \S', examples, re.M), examples
    assert re.search(r'^Answered \([^()]+\): "[^"]+"', examples, re.M), examples
    assert all(
        len(ln) <= 160 for ln in examples.splitlines() if ln.startswith(('Still open', 'Em aberto'))
    )
    flat = _style()
    assert '`Em aberto (desde <data>)`, `Respondida`, `Retirada`' in flat
    assert 'Other languages use the English labels' in flat


def test_the_style_states_the_notice_and_the_gap():
    flat = _style()
    for rule in (
        'with nothing new, write one or two sentences, then those lines',
        'A direct answer, clarifying question or trivial step needs no form, only those lines',
        "When the reader's last message, not one just received, is over a day old by the clock",
        'the next message is the program state, with every open decision in full, once',
        'from branches, pull requests and runs, and the decisions still open in this session from its anchor',
    ):
        assert rule in flat, rule
    assert 'state page' not in flat, 'there is no page to mention yet'


def test_the_style_states_the_other_rules_of_a_message():
    flat = _style()
    for rule in (
        'It says what is not done or verified, and when nothing is needed',
        "Use the reader's language",
        'A code or label coined in the session never stands alone',
        'A technical choice hard to undo or visible to the reader gets one line, once, when made',
        'A closing report is its own document, linked from the message; a series gets one only when asked',
    ):
        assert rule in flat, rule


def test_the_style_keeps_the_question_in_the_message_beside_a_box():
    flat = _style()
    assert 'The message still holds each new decision in full, question included' in flat
    assert 'wants its next-step tool first, call it, then write the message once' in flat


def test_the_style_keeps_what_the_new_forms_do_not_replace():
    text, flat = STYLE.read_text(encoding='utf-8'), _style()
    assert re.search(r'^name: step-digest$', text, re.M)
    assert re.search(r'^keep-coding-instructions: true$', text, re.M)
    assert '## While working' in text
    for kept in (
        'the load-bearing reasoning behind a non-obvious decision',
        'not a channel',
        'the box carries the question',
        'a deliverable a later step will',
    ):
        assert kept in flat, kept


def test_the_plugin_texts_no_longer_say_the_prompt_empties_the_list():
    hooks = (PLUGIN / 'hooks' / 'hooks.json').read_text(encoding='utf-8')
    readme = re.sub(r'\s+', ' ', (PLUGIN / 'README.md').read_text(encoding='utf-8'))
    assert 'empties the per-session ledger' not in hooks
    assert 'An owner-typed prompt empties it' not in readme
    for label in ('Still open', 'Answered', 'Withdrawn'):
        assert f'{label} (' in readme, f'the README does not show the line {label}'


# ------------------------------- cases of this repository, beside the acceptance tests


def _adapter(r: Rig) -> None:
    """A prompt that an adapter on another harness sent itself: no person typed it."""
    origin = {'harness': 'opencode', 'prompt_origin': 'adapter'}
    payload = {'prompt': 'go on with the next batch', 'toolframe': origin}
    assert r._hook('--prompt-submit', payload) == ''


def _write_old_ledger(r: Rig, asks: list[str]) -> None:
    """A ledger as 0.33.0 wrote it: no time of the owner's prompt, no record of what left."""
    stamp = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    entries = [{'text': a, 'ts': stamp, 'advised': True, 'restated': False} for a in asks]
    ledger = {'session_id': SESSION, 'turn': 3, 'asks': entries, 'events': []}
    r.state.mkdir(parents=True)
    (r.state / f'{SESSION}.json').write_text(json.dumps(ledger), encoding='utf-8')


def test_a_ledger_of_the_old_gate_loads_and_loses_no_ask():
    old = [ASK, f'- **{OTHER}**', '**Decisions**', '**Decisions**: none']
    with rig() as r:
        _write_old_ledger(r, old)
        assert r.stop(PLAIN_END) == '', 'they were named in this round already'
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == old[:2]
        r.notice()
        assert r.stop(f'{PLAIN_END}\nAnswered ({OTHER}): "yes"') == ''
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == [ASK]


def test_a_day_is_counted_from_the_first_ask_of_an_old_ledger():
    # The old gate emptied its list at each owner's prompt, so that prompt came before the ask.
    with rig() as r:
        _write_old_ledger(r, [ASK])
        r.pass_hours(25)
        r.owner()
        assert _asks_named(r.stop(SHORT)) == [ASK]


def test_an_adapter_prompt_does_not_start_a_new_round():
    with rig() as r:
        r.stop(ASK)
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == [ASK]
        _adapter(r)
        assert r.stop(PLAIN_END) == '', 'named twice in one round'


def test_an_adapter_prompt_is_not_the_owners_last_prompt():
    with rig() as r:
        r.owner('start')
        r.stop(ASK)
        r.pass_hours(15)
        _adapter(r)
        r.pass_hours(15)
        r.notice()
        assert _asks_named(r.stop(SHORT)) == [ASK]


def test_the_full_text_is_asked_for_only_in_the_round_after_the_gap():
    with rig() as r:
        r.owner('start')
        r.stop(ASK)
        r.pass_hours(25)
        r.owner()
        assert _asks_named(r.stop(SHORT)) == [ASK]
        r.owner()
        assert r.stop(SHORT) == ''


def test_a_day_owes_again_what_a_line_carried_in_the_same_turn():
    with rig() as r:
        r.owner('start')
        r.stop(ASK)
        r.pass_hours(5)
        r.notice()
        assert r.stop(SHORT) == ''
        r.pass_hours(20)
        r.notice()
        assert _asks_named(r.stop(SHORT)) == [ASK]


def test_an_ask_raised_after_the_gap_takes_a_line_and_the_advice_says_which():
    with rig() as r:
        r.owner('start')
        r.stop(ASK)
        r.pass_hours(25)
        r.notice()
        r.stop(OTHER, tasks=(TASK,))
        r.notice()
        advice = r.stop('Pull request 198 passed its checks.')
        line, full = advice.split('more than a day', 1)
        assert _asks_named(line) == [OTHER] and _asks_named(full) == [ASK], advice
        assert 'Still open (' in line and 'Still open (' not in full, advice


def test_a_heading_that_says_none_is_not_an_ask():
    for heading in (
        'Pending decisions: none',
        'Decisões pendentes: nenhuma.',
        '## Open questions: none',
    ):
        with rig() as r:
            r.stop(f'{PLAIN_END}\n{heading}')
            r.notice()
            assert r.stop(PLAIN_END) == '', heading


def test_an_unclear_closing_line_is_reported_once_a_round():
    # Without a limit, a model that repeats the line would be woken at every stop.
    asks = ['Should I merge the lock change now?', 'Should I merge the index change now?']
    line = f'{PLAIN_END}\nAnswered (the merge): "yes"'
    with rig() as r:
        r.stop('\n'.join(asks))
        r.owner('yes')
        assert r.stop(line, tasks=(TASK,)) == '', 'no advice while a task runs'
        r.notice()
        advice = r.stop(PLAIN_END)
        assert _asks_named(advice) == asks and '(the merge)' in advice, advice
        r.notice()
        assert r.stop(line) == ''


def test_a_parenthesis_inside_the_ask_does_not_end_its_name():
    ask = 'Should I merge the lock change (pull request 214) now?'
    with rig() as r:
        r.stop(f'{ASK}\n{ask}')
        r.owner('yes')
        assert _asks_named(r.stop(f'Answered ({ask}): "yes (now)"')) == [ASK]


def test_a_label_without_its_proof_is_read_as_text():
    ask = 'Answered (the lock change): should I merge the index change too?'
    with rig() as r:
        r.stop(ask)
        r.notice()
        assert _asks_named(r.stop(PLAIN_END)) == [ask]


def test_a_question_in_bold_is_seen():
    with rig() as r:
        r.stop(f'**{ASK}** Options: now or tonight.')
        r.notice()
        assert _asks_named(r.stop(PLAIN_END)) == [ASK]


def test_health_counts_what_left_and_shows_it_once():
    with rig() as r:
        for _ in range(3):
            r.stop('Open questions for you:')
            r.owner()
        health = r.health()
        assert health.count('Open questions for you:') == 1 and 'heading 3' in health, health


def test_a_hint_is_logged_once_and_while_work_is_in_flight():
    with rig(mode=None) as r:
        r.stop(ASK)
        r.owner('yes')
        r.stop(DONE, tasks=(TASK,))
        r.stop(DONE)
        assert len(r.events('maybe answered')) == 1, r.events('maybe answered')


def test_a_line_that_repeats_a_wordless_ask_carries_it():
    # No word names it, so only its text can.
    with rig() as r:
        r.stop(f'{ASK}\nIs that ok?')
        r.owner()
        line = 'Still open (since 23 December): is that ok? I recommend yes.'
        assert _asks_named(r.stop(f'{PLAIN_END}\n{line}')) == [ASK]


def test_real_processes_carry_one_ask_from_its_message_to_its_closing():
    ask = 'Posso apagar o índice antigo hoje?'
    with rig(real=True) as r:
        assert r.stop(f'A migração terminou. {ask}') == ''
        r.owner('sim, pode')
        assert _asks_named(r.stop('A segunda rodada passou.')) == [ask]
        assert r.stop('Respondida (apagar o índice antigo): \u201csim, pode\u201d') == ''
        health = r.health()
        assert 'asks 0,' in health and f'answered: {ask}' in health, health


def test_a_real_console_gets_what_it_cannot_encode():
    # The advice is UTF-8 whatever the console; the report for a person is escaped.
    ask = 'Should I merge the change a \u2192 b now?'
    with rig(real=True) as r:
        r.stop(ask)
        assert _asks_named(r.stop(PLAIN_END)) == [ask]
        r.stop('Withdrawn (merge the change): the branch is gone.')
        assert 'Should I merge the change a \\u2192 b now?' in r.health(), r.health()


def test_a_statement_that_opens_with_a_negation_leaves_at_the_prompt():
    statements = [
        'Nothing here is waiting for your decision.',
        'No step is waiting on your ok.',
        'None of this is your call today.',
        'Nada ficou esperando você.',
        'Nenhum passo fica com você.',
        'Nenhuma pasta está esperando você.',
        'Não preciso do seu ok para o relatório.',
    ]
    question = 'Não quer que eu apague o índice antigo hoje?'
    with rig() as r:
        r.stop('\n'.join([*statements, question]))
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == [question]
        health = r.health()
        assert 'negation 7' in health, health
        assert all(f'negation: {s}' in health for s in statements), health


def _still_listed(sentence: str) -> bool:
    """Whether `sentence`, the only ask of its message, is owed after the owner's prompt."""
    with rig() as r:
        r.stop(f'{PLAIN_END}\n{sentence}')
        r.owner()
        return _asks_named(r.stop(PLAIN_END)) == [sentence]


def test_a_negation_with_a_request_in_it_stays():
    for sentence in (
        'Não avancei: aguardo o seu ok para o merge do PR 214.',
        'Não fiz o merge do PR 214; preciso do seu ok.',
        'Nothing is merged yet, I am waiting for your ok on pull request 214.',
        'No push has happened: please confirm the release number.',
        'Nada subiu mas aguardo o seu ok.',
        'Nothing is merged but I need your ok.',
        'Nada subiu \u2014 me diga qual vai primeiro.',
        'Não avancei e preciso do seu ok.',
        'Não apago o índice antigo sem o seu ok.',
        'Nada sobe para o main sem o seu sim.',
        'Não apaguei nada sem o seu ok.',
        'Nothing ships without your ok, so I am waiting on your word.',
        'Nothing merges until you say yes.',
    ):
        assert _still_listed(sentence), sentence


def test_none_after_a_label_does_not_hide_a_request():
    for line in (
        'Decisões pendentes: nada trava, mas preciso do seu sim para o índice.',
        'Open questions: none blocking, but I need your ok on the index',
        'Approval needed: nothing merges until you say yes',
        'Decisions: none from CI, one from me: tell me which index stays',
        'Decisions: none blocks, should I delete the old index?',
    ):
        assert _still_listed(line), line


def test_a_label_followed_by_other_words_is_a_request():
    for line in (
        'Approval needed to delete the old index tonight',
        'Decisão pendente sobre o índice antigo',
    ):
        assert _still_listed(line), line
    for heading in (
        'Open questions for you',
        'Decisões pendentes para você (2)',
        'Pending decisions',
    ):
        assert not _still_listed(heading), heading


def test_a_label_followed_by_none_or_a_count_is_not_an_ask():
    lines = (
        'Decisions: none needed.',
        'Pendências: nenhuma para você',
        'Decisões pendentes: 2',
        'Open questions - none for now',
    )
    for line in lines:
        with rig() as r:
            r.stop(f'{PLAIN_END}\n{line}')
            r.notice()
            assert r.stop(PLAIN_END) == '', line


def test_none_later_in_a_request_does_not_hide_it():
    ask = 'Approval needed: delete the old index - none of its readers is left.'
    with rig() as r:
        r.stop(ask)
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == [ask]


def test_a_report_on_a_closed_ask_does_not_bring_it_back():
    ask = 'Posso fazer o merge do PR 214 agora?'
    closing = 'Respondida (fazer o merge do PR 214): "sim"'
    report = 'Com o seu sim, fiz o merge do PR 214.'
    with rig() as r:
        r.stop(ask)
        r.owner('sim')
        assert r.stop(f'{closing}\n{report}') == ''
        r.owner()
        assert r.stop(PLAIN_END) == ''
        assert f'about a closed ask: {report}' in r.health(), r.health()


def test_a_question_or_another_request_beside_a_closing_line_is_recorded():
    question = 'Devo apagar o ramo do merge do PR 214?'
    request = 'Aguardo o seu sim para publicar o relatório de custos.'
    with rig() as r:
        r.stop('Posso fazer o merge do PR 214 agora?')
        r.owner('sim')
        r.stop(f'Respondida (fazer o merge do PR 214): "sim"\n{question}\n{request}')
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == [question, request]


def test_only_the_shape_of_a_report_is_skipped_beside_a_closing_line():
    requests = [
        'Waiting for your ok to delete the branch of pull request 214.',
        'Let me know whether to revert pull request 214 when the nightly fails.',
        'Before pull request 198, please confirm the order of the two.',
        'Agora preciso do seu ok para apagar o ramo do merge do PR 214.',
        'Com o seu ok, faço o merge do pull request 215.',
    ]
    with rig() as r:
        r.stop(ASK)
        r.owner('yes')
        r.stop('\n'.join(['Answered (merge pull request 214): "yes"', *requests]))
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == requests


def test_a_decision_recorded_is_a_report():
    for line in ('Decision recorded: the index stays', 'Decisions recorded: 214 and 198 go in'):
        with rig() as r:
            r.stop(f'{PLAIN_END}\n{line}')
            r.notice()
            assert r.stop(PLAIN_END) == '', line


def test_an_item_number_in_the_parenthesis_does_not_stop_the_closing():
    for name in ('1. merge the lock change', '2) merge the lock change'):
        with rig() as r:
            r.stop('Should I merge the lock change now?')
            r.owner('yes')
            assert r.stop(f'{PLAIN_END}\nAnswered ({name}): "yes"') == '', name
            r.owner()
            assert r.stop(PLAIN_END) == '', name


def test_an_item_number_in_an_open_line_is_not_part_of_the_ask():
    # Read as a number, the 2 would keep the line to the ask that holds one.
    lock, index = (
        'Should I merge the lock change now?',
        'Should I delete 2 old index files tonight?',
    )
    with rig() as r:
        r.stop(f'{lock}\n{index}')
        r.owner()
        line = 'Still open (since 23 December): 2. merge the lock change? I recommend merging.'
        assert _asks_named(r.stop(f'{PLAIN_END}\n{line}')) == [index]


def test_a_lone_item_number_closes_nothing():
    ask = 'Should I delete 2 old index files tonight?'
    with rig() as r:
        r.stop(ask)
        r.owner('yes')
        advice = r.stop('Answered (2): "yes"')
        assert _asks_named(advice) == [ask] and '(2)' in advice, advice


def test_a_closing_line_that_fits_no_ask_is_named_once_a_round():
    line = f'{PLAIN_END}\nAnswered (the deployment): "yes"'
    with rig() as r:
        r.stop(ASK)
        for _ in range(2):
            r.owner('yes')
            assert _asks_named(r.stop(PLAIN_END)) == [ASK]
            # The ask was named already, so without this the line would fail in silence.
            advice = r.stop(line)
            assert '(the deployment)' in advice and _asks_named(advice) == [], advice
            assert r.stop(line) == '', 'named twice in one round'


def test_closing_lines_that_fit_no_ask_wake_the_session_once_a_round():
    def line(*names: str) -> str:
        return '\n'.join([PLAIN_END, *(f'Answered ({name}): "yes"' for name in names)])

    with rig() as r:
        r.stop(ASK)
        r.owner('yes')
        r.stop(PLAIN_END)
        advice = r.stop(line('the deployment', 'the rollout'))
        assert '(the deployment), (the rollout)' in advice, advice
        assert 'never on the list' in advice, advice
        for name in ('the deploy step', 'the release', '3'):
            assert r.stop(line(name)) == '', name
        assert len(r.events('advised')) == 2, r.events('advised')


def test_a_closing_line_repeated_later_is_no_failure():
    with rig() as r:
        r.stop(f'{ASK}\nShould I archive the closing report tonight?')
        r.owner('yes')
        r.stop(f'{ANSWERED}\nStill open (since 23 December): archive the closing report?')
        assert r.stop(f'{PLAIN_END}\n{ANSWERED}') == ''


def test_a_closing_line_with_an_empty_list_is_not_named():
    with rig() as r:
        assert r.stop(f'{PLAIN_END}\n{ANSWERED}') == ''


def test_short_words_do_not_carry_an_ask_in_the_same_turn():
    ask = 'Should I fix search here or in its own pull request?'
    with rig() as r:
        r.stop(ask)
        r.notice()
        assert _asks_named(r.stop('The fix is in and its regression test passes.')) == [ask]


def test_a_number_and_a_word_carry_an_ask_in_the_same_turn():
    with rig() as r:
        r.stop(ASK)
        r.notice()
        assert r.stop('The merge of 214 waits for the nightly run.') == ''


def test_a_tie_goes_to_the_ask_still_owed():
    asks = 'Should I merge the lock change now?\nShould I merge the index change now?'
    line = 'Still open (since 23 December): the merge.'
    with rig() as r:
        r.stop(asks)
        r.notice()
        assert r.stop(f'{PLAIN_END}\n{line}\n{line}') == ''


def test_a_hint_needs_the_numbers_of_the_ask():
    with rig() as r:
        r.stop(ASK)
        r.owner('yes')
        r.stop('Merged pull request 231 into main.')
        assert r.events('maybe answered') == []


def test_a_spaced_dash_counts_like_the_colon():
    asks = [
        'Approval needed - delete the old index tonight',
        'Decision needed \u2014 which index stays',
    ]
    with rig() as r:
        r.stop('\n'.join([*asks, 'Open questions for you \u2014']))
        r.owner()
        assert _asks_named(r.stop(PLAIN_END)) == asks


def test_a_question_after_the_quotation_is_recorded():
    question = "Should I delete the branch's copy too?"
    for words in ('"yes"', "'yes'", '\u201cyes, don\u2019t wait\u201d'):
        with rig() as r:
            r.stop(ASK)
            r.owner('yes')
            assert r.stop(f'Answered (merge pull request 214): {words}. {question}') == ''
            r.owner()
            assert _asks_named(r.stop(PLAIN_END)) == [question], words


def test_pipes_inside_a_sentence_do_not_make_it_a_table_row():
    ask = 'Should I keep the filter a | b | c in the report?'
    with rig() as r:
        r.stop(f'| 1 | Should I merge now? | yes |\n{ask}')
        r.notice()
        assert _asks_named(r.stop(PLAIN_END)) == [ask]


def test_the_style_can_be_followed_by_who_has_only_that_file():
    flat = _style()
    for rule in (
        "Close it once, in the ask's own words",
        'Each ask and each of the three lines stands on its own line, outside tables, '
        'quotations and code blocks',
        'an `Answered` line closes the question like any ask',
        '(a function body, a snippet, an exact value), outside the 700',
        'I recommend here, since ',
        "its anchor (the file that keeps this session's state)",
    ):
        assert rule in flat, rule


def test_the_readme_says_how_a_false_ask_leaves():
    readme = re.sub(r'\s+', ' ', (PLUGIN / 'README.md').read_text(encoding='utf-8'))
    assert 'a `Withdrawn` line takes it off' in readme


if __name__ == '__main__':
    test_a_message_that_owes_nothing_is_not_an_ask()
    test_a_decisions_heading_is_not_an_ask()
    test_two_asks_that_share_words_are_two_asks()
    test_an_ask_that_adds_a_subject_is_not_swallowed()
    test_a_short_ask_does_not_swallow_a_later_one()
    test_an_offer_leaves_at_the_prompt_and_is_logged()
    test_words_that_can_hold_a_decision_do_not_leave_at_the_prompt()
    test_a_list_heading_does_not_outlive_its_turn()
    test_a_label_followed_by_a_request_is_an_ask_and_stays()
    test_a_heading_that_leaves_is_shown()
    test_a_question_to_the_reader_is_seen_in_the_forms_the_style_teaches()
    test_the_new_decision_of_the_style_example_is_seen()
    test_the_short_form_carries_an_ask_by_one_of_its_words()
    test_a_marker_a_number_or_bold_before_the_label_is_ignored()
    test_the_words_of_the_label_and_the_place_do_not_count()
    test_the_short_form_line_is_not_a_new_ask()
    test_short_function_words_do_not_name_an_ask()
    test_the_recommendation_of_a_line_does_not_name_an_ask()
    test_the_number_of_an_ask_in_its_message_is_not_part_of_it()
    test_a_decision_put_without_a_question_is_not_seen()
    test_a_line_without_its_place_is_not_the_short_form()
    test_a_short_line_covers_one_ask()
    test_a_line_repeated_for_one_ask_does_not_cover_a_later_one()
    test_a_line_with_a_number_is_for_the_ask_with_that_number()
    test_a_number_alone_carries_its_ask()
    test_a_tie_goes_to_the_oldest_ask_not_yet_covered()
    test_an_ask_is_owed_a_line_after_the_owners_next_prompt()
    test_an_ask_is_named_once_a_turn()
    test_a_line_keeps_the_ask_on_the_list()
    test_an_ask_carried_once_is_not_owed_again_in_the_same_turn()
    test_a_closing_line_takes_an_ask_off_for_good()
    test_nothing_but_a_closing_line_takes_an_ask_off()
    test_a_closing_line_does_not_close_an_ask_it_does_not_name()
    test_a_closing_line_that_fits_two_asks_closes_none_and_both_are_named()
    test_a_parenthesis_without_a_content_word_closes_nothing()
    test_the_text_of_an_ask_closes_it_whatever_else_it_fits()
    test_a_closing_line_is_read_before_the_new_asks_of_its_message()
    test_every_closing_line_reads_the_list_as_the_message_found_it()
    test_the_shorter_of_two_joined_asks_is_shown()
    test_health_shows_what_the_console_cannot_encode()
    test_a_wordless_ask_can_be_closed()
    test_a_closing_line_is_not_a_new_ask()
    test_the_advice_offers_the_three_lines()
    test_the_word_rule_is_only_a_hint()
    test_an_ask_put_again_as_a_question_stays_on_the_list()
    test_an_ask_the_cap_pushes_out_is_shown()
    test_an_ask_past_the_tenth_of_a_message_is_shown_as_dropped()
    test_what_left_the_list_outlives_the_cap_on_events()
    test_after_a_day_without_the_owner_the_line_is_not_enough()
    test_one_question_carries_one_ask()
    test_a_new_question_does_not_carry_an_old_ask()
    test_after_a_day_without_the_owner_the_full_text_is_enough()
    test_after_a_gap_progress_about_the_subject_is_not_the_full_text()
    test_a_gap_is_carried_once_and_the_lines_are_enough_again()
    test_messages_after_notices_do_not_hide_a_day_without_the_owner()
    test_a_gap_is_still_owed_when_work_was_in_flight()
    test_within_a_day_the_line_is_enough()
    test_after_a_gap_more_than_ten_asks_can_be_carried_at_once()
    test_observe_mode_prints_nothing_and_records_what_it_would_say()
    test_the_style_defines_the_five_forms()
    test_the_style_has_no_field_labels()
    test_the_style_describes_the_reader()
    test_the_style_puts_a_new_decision_in_full_and_an_old_one_in_a_line()
    test_the_style_closes_a_decision_with_one_of_two_lines()
    test_the_style_shows_the_lines_in_both_languages()
    test_the_style_states_the_notice_and_the_gap()
    test_the_style_states_the_other_rules_of_a_message()
    test_the_style_keeps_the_question_in_the_message_beside_a_box()
    test_the_style_keeps_what_the_new_forms_do_not_replace()
    test_the_plugin_texts_no_longer_say_the_prompt_empties_the_list()
    test_a_ledger_of_the_old_gate_loads_and_loses_no_ask()
    test_a_day_is_counted_from_the_first_ask_of_an_old_ledger()
    test_an_adapter_prompt_does_not_start_a_new_round()
    test_an_adapter_prompt_is_not_the_owners_last_prompt()
    test_the_full_text_is_asked_for_only_in_the_round_after_the_gap()
    test_a_day_owes_again_what_a_line_carried_in_the_same_turn()
    test_an_ask_raised_after_the_gap_takes_a_line_and_the_advice_says_which()
    test_a_heading_that_says_none_is_not_an_ask()
    test_an_unclear_closing_line_is_reported_once_a_round()
    test_a_parenthesis_inside_the_ask_does_not_end_its_name()
    test_a_label_without_its_proof_is_read_as_text()
    test_a_question_in_bold_is_seen()
    test_health_counts_what_left_and_shows_it_once()
    test_a_hint_is_logged_once_and_while_work_is_in_flight()
    test_a_line_that_repeats_a_wordless_ask_carries_it()
    test_real_processes_carry_one_ask_from_its_message_to_its_closing()
    test_a_real_console_gets_what_it_cannot_encode()
    test_a_statement_that_opens_with_a_negation_leaves_at_the_prompt()
    test_a_negation_with_a_request_in_it_stays()
    test_none_after_a_label_does_not_hide_a_request()
    test_a_label_followed_by_other_words_is_a_request()
    test_a_label_followed_by_none_or_a_count_is_not_an_ask()
    test_none_later_in_a_request_does_not_hide_it()
    test_a_report_on_a_closed_ask_does_not_bring_it_back()
    test_a_question_or_another_request_beside_a_closing_line_is_recorded()
    test_only_the_shape_of_a_report_is_skipped_beside_a_closing_line()
    test_a_decision_recorded_is_a_report()
    test_an_item_number_in_the_parenthesis_does_not_stop_the_closing()
    test_an_item_number_in_an_open_line_is_not_part_of_the_ask()
    test_a_lone_item_number_closes_nothing()
    test_a_closing_line_that_fits_no_ask_is_named_once_a_round()
    test_closing_lines_that_fit_no_ask_wake_the_session_once_a_round()
    test_a_closing_line_repeated_later_is_no_failure()
    test_a_closing_line_with_an_empty_list_is_not_named()
    test_short_words_do_not_carry_an_ask_in_the_same_turn()
    test_a_number_and_a_word_carry_an_ask_in_the_same_turn()
    test_a_tie_goes_to_the_ask_still_owed()
    test_a_hint_needs_the_numbers_of_the_ask()
    test_a_spaced_dash_counts_like_the_colon()
    test_a_question_after_the_quotation_is_recorded()
    test_pipes_inside_a_sentence_do_not_make_it_a_table_row()
    test_the_style_can_be_followed_by_who_has_only_that_file()
    test_the_readme_says_how_a_false_ask_leaves()
    print('ok: the style states the five forms and the gate keeps an ask until a line closes it')
