"""Tests of the panel: its commands and refusals, its page, and which panel covers a folder.

Every case runs in a temporary home whose settings file points `panel.root` into it, so no
file of the machine is read or written.

Stdlib-runnable:
`python plugins/session-workflow/skills/reader-reports/scripts/test_panel.py` prints `ok:`.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import panel
import report_form as rf

SCRIPTS = Path(__file__).resolve().parent
SKILL = SCRIPTS.parent

VARIABLES = (
    'CLAUDE_CODE_SESSION_ID',
    'READER_REPORTS_FILE',
    'CLAUDE_CONFIG_DIR',
    'CLAUDE_PROJECT_DIR',
    'XDG_DATA_HOME',
    'SESSION_WORKFLOW_REPORT_FORM',
)
QUESTION = {
    'name': 'Should the old index go?',
    'context': 'Nothing reads it since the move.',
    'options': [
        {'label': 'delete', 'text': 'remove it now'},
        {'label': 'keep', 'text': 'leave it for a month'},
    ],
    'recommendation': {'option': 'delete', 'reason': 'It costs a rebuild every night.'},
    'if_it_waits': 'The nightly job stays slow.',
}


ALL_EMPTY = 'What it is, Under way, What changed, Reports and documents, Glossary'


class Home:
    """A temporary home: `panels` is the panel root and `project` a folder to cover."""

    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.root = tmp / 'panels'
        self.project = tmp / 'project'
        self.project.mkdir()
        self.configure(root=self.root)

    def configure(self, root: Path, link: bool = False) -> None:
        given = {'panel': {'root': str(root), 'link': link}}
        write(self.tmp / '.claude/reader-reports.json', json.dumps(given))

    def settings(self) -> dict:
        return rf.load_settings(self.project)[0]

    def file(self, name: str, content: object) -> Path:
        text = content if isinstance(content, str) else json.dumps(content)
        return write(self.tmp / 'in' / name, text)

    def open(self, name: str = 'pilot', *more: str, folder: Path | None = None) -> None:
        folder = folder or self.project
        folder.mkdir(parents=True, exist_ok=True)
        ok('open', name, '--title', 'The pilot', '--folder', folder, *more)

    def ask(self, program: str = 'pilot', **over: object) -> str:
        path = self.file('question.json', {**QUESTION, **over})
        return ok('ask', program, '--from', path, '--by', 'builder')

    def panel(self, name: str = 'pilot') -> dict:
        return json.loads((self.root / name / 'panel.json').read_text(encoding='utf-8'))


@contextlib.contextmanager
def home():
    saved = dict(os.environ)
    with tempfile.TemporaryDirectory() as tmp:
        for name in VARIABLES:
            os.environ.pop(name, None)
        os.environ.update(HOME=tmp, USERPROFILE=tmp)
        try:
            yield Home(Path(tmp))
        finally:
            os.environ.clear()
            os.environ.update(saved)


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def run(*args: object) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = panel.main([str(arg) for arg in args])
        except SystemExit as stop:
            code = stop.code
    return code, out.getvalue(), err.getvalue()


def ok(*args: object) -> str:
    code, out, err = run(*args)
    assert code == 0, (args[0], code, err)
    return out


def refused(code: int, *args: object) -> str:
    """The message of a command that has to exit `code`, on stderr with nothing on stdout."""
    found, out, err = run(*args)
    assert (found, out) == (code, ''), (args, found, out, err)
    assert err.strip(), args
    return err


# ---------------------------------------------------------------- sessions


def test_a_question_keeps_the_session_that_put_it_and_the_one_that_closed_it():
    with home() as h:
        h.open()
        os.environ['CLAUDE_CODE_SESSION_ID'] = 'asks'
        h.ask()
        h.ask(name='Should the job go?')
        os.environ['CLAUDE_CODE_SESSION_ID'] = 'closes'
        ok('answer', 'pilot', '1', '--from', h.file('words.txt', 'yes'), '--by', 'other')
        first, second = h.panel()['questions']
        assert (first['session'], first['closed_session']) == ('asks', 'closes'), first
        assert (second['session'], second['closed_session']) == ('asks', None), second
        os.environ['CLAUDE_CODE_SESSION_ID'] = 'opens'
        ok('reopen', 'pilot', '1', '--reason', 'too soon', '--by', 'other')
        first = h.panel()['questions'][0]
        assert (first['session'], first['closed_session']) == ('asks', None), first
        undone = first['history'][0]
        assert (undone['closed_session'], undone['reopened_session']) == ('closes', 'opens')


def test_a_harness_that_names_no_session_leaves_the_question_without_one():
    with home() as h:
        h.open()
        for value in (None, ''):
            if value is not None:
                os.environ['CLAUDE_CODE_SESSION_ID'] = value
            h.ask(name=f'Should the {value} index go?')
        assert [q['session'] for q in h.panel()['questions']] == [None, None]


# ---------------------------------------------------------------- open


def test_open_makes_the_folder_with_five_empty_sections():
    with home() as h:
        out = ok('open', 'pilot', '--title', 'The pilot', '--folder', h.project)
        folder = h.root / 'pilot'
        assert str(folder) in out.splitlines()[0], out
        assert (folder / 'reports').is_dir()
        assert (folder / 'panel.md').read_text(encoding='utf-8') == (
            '## What it is\n\n## Under way\n\n## What changed\n\n'
            '## Reports and documents\n\n## Glossary\n'
        )
        assert h.panel() == {
            'version': 1,
            'title': 'The pilot',
            'lang': 'en',
            'folders': [str(h.project)],
            'source': None,
            'link': None,
            'closed': None,
            'history': [],
            'questions': [],
            'sent': None,
        }


def test_a_panel_in_portuguese_has_portuguese_sections():
    with home() as h:
        h.open('piloto', '--lang', 'pt')
        text = (h.root / 'piloto/panel.md').read_text(encoding='utf-8')
        assert text == (
            '## O que \u00e9\n\n## Em andamento\n\n## O que mudou\n\n'
            '## Relat\u00f3rios e documentos\n\n## Gloss\u00e1rio\n'
        ), text


def test_a_name_that_is_not_one_is_refused():
    with home() as h:
        for name in ('../x', 'reports', 'Upper', 'a b', 'a' * 41, '', 'x\n'):
            refused(2, 'open', name, '--title', 'T', '--folder', h.project)
            refused(2, 'show', name or '.')
        assert not (h.tmp / 'x').exists()
        assert not h.root.exists() or not [p for p in h.root.iterdir() if p.is_dir()]


def test_open_refuses_a_covered_folder_unless_also():
    with home() as h:
        h.open()
        below = h.project / 'sub'
        below.mkdir()
        err = refused(1, 'open', 'other', '--title', 'T', '--folder', below)
        assert 'pilot' in err, err
        assert not (h.root / 'other').exists()
        ok('open', 'other', '--title', 'T', '--folder', below, '--also')


def test_a_name_in_use_is_refused_even_when_closed_and_with_also():
    with home() as h:
        h.open()
        refused(1, 'open', 'pilot', '--title', 'T', '--folder', h.tmp / 'far', '--also')
        ok('close', 'pilot')
        refused(1, 'open', 'pilot', '--title', 'T', '--folder', h.project, '--also')
        assert h.panel()['title'] == 'The pilot'


def test_a_closed_panel_covers_nothing():
    with home() as h:
        h.open(folder=h.tmp / 'later')
        ok('close', 'pilot')
        h.open('next', folder=h.tmp / 'later')


def test_open_refuses_a_folder_that_does_not_exist_and_expands_the_home():
    with home() as h:
        args = ('open', 'pilot', '--title', 'T', '--folder')
        gone = h.tmp / 'gone'
        assert str(gone) in refused(2, *args, h.project, gone)
        assert str(h.tmp / 'nor-this') in refused(2, *args, '~/nor-this')
        refused(2, *args, h.file('a-file', 'x'))
        assert not (h.root / 'pilot').exists()
        ok(*args, '~/project')
        assert h.panel()['folders'] == [str(h.project)]


# ---------------------------------------------------------------- folder


def test_a_folder_is_added_with_the_refusals_of_open():
    with home() as h:
        far, sub, taken = h.tmp / 'far', h.project / 'sub', h.tmp / 'taken'
        h.open()
        h.open('other', folder=taken)
        far.mkdir()
        sub.mkdir()
        assert str(far) in ok('folder', 'pilot', 'add', '~/far')
        assert h.panel()['folders'] == [str(h.project), str(far)]
        before = (h.root / 'pilot/panel.json').read_bytes()
        assert 'other' in refused(1, 'folder', 'pilot', 'add', taken)
        assert 'already' in refused(1, 'folder', 'pilot', 'add', far, '--also')
        assert str(h.tmp / 'gone') in refused(2, 'folder', 'pilot', 'add', h.tmp / 'gone', '--also')
        refused(2, 'folder', 'pilot', 'add', '')
        assert (h.root / 'pilot/panel.json').read_bytes() == before
        ok('folder', 'pilot', 'add', taken, '--also')
        assert names(h, taken) == ['pilot', 'other']
        ok('folder', 'pilot', 'add', sub)  # what it covers itself is no obstacle
        ok('close', 'pilot')
        refused(1, 'folder', 'pilot', 'add', h.tmp)
        refused(1, 'folder', 'pilot', 'remove', far)


def test_a_folder_is_taken_off_even_when_it_is_gone_and_the_last_one_stays():
    with home() as h:
        far = h.tmp / 'far'
        far.mkdir()
        h.open('pilot', '--folder', str(far))
        far.rmdir()
        assert str(h.tmp / 'nor-this') in refused(
            1, 'folder', 'pilot', 'remove', h.tmp / 'nor-this'
        )
        ok('folder', 'pilot', 'remove', '~/far')
        assert h.panel()['folders'] == [str(h.project)]
        assert 'last' in refused(1, 'folder', 'pilot', 'remove', h.project)
        assert h.panel()['folders'] == [str(h.project)]


def test_a_worktree_is_added_as_its_main_checkout():
    with home() as h:
        main, linked = linked_worktree(h)
        h.open()
        ok('folder', 'pilot', 'add', linked)
        assert h.panel()['folders'] == [str(h.project), str(main)]
        refused(1, 'folder', 'pilot', 'add', main)
        ok('folder', 'pilot', 'remove', linked)
        assert h.panel()['folders'] == [str(h.project)]


# ---------------------------------------------------------------- a panel that closed


def test_a_closed_panel_says_so_on_its_page_and_opens_again():
    with home() as h:
        h.open()
        h.open('piloto', '--lang', 'pt', folder=h.tmp / 'far')
        again = ('--reason', 'closed too soon', '--by', 'x')
        assert 'open' in refused(1, 'reopen', 'pilot', *again)
        for name, form, label in (
            ('pilot', '%Y-%m-%d', 'Closed on'),
            ('piloto', '%d/%m/%Y', 'Encerrado em'),
        ):
            assert label not in written(h, name)
            ok('close', name)
            closed = h.panel(name)['closed']
            page = written(h, name)
            assert_in_order(page, '</h1>', f'{label} {local(closed, form)}', '<nav>')
        assert 'reopen' in refused(1, 'reopen', 'pilot', 1, *again)
        refused(2, 'reopen', 'pilot', '--reason', ' ', '--by', 'x')
        closed = h.panel()['closed']
        out = ok('reopen', 'pilot', *again)
        assert out.startswith('reopen pilot: ') and 'Closed on' not in written(h), out
        found = h.panel()
        (undone,) = found['history']
        assert found['closed'] is None and undone.pop('reopened_at').endswith('Z')
        assert undone == {
            'closed': closed,
            'reopened_by': 'x',
            'reopen_reason': 'closed too soon',
        }
        h.ask()


def test_a_panel_with_a_source_opens_again_even_when_the_register_is_gone():
    with home() as h:
        source = write(h.project / 'r.md', '## Now\n\nx\n')
        h.open('pilot', '--source', str(source))
        ok('close', 'pilot')
        source.unlink()
        out = ok('reopen', 'pilot', '--reason', 'r', '--by', 'x')
        assert str(source) in out.splitlines()[1] and h.panel()['closed'] is None, out


# ---------------------------------------------------------------- questions


def test_ask_numbers_the_questions_and_keeps_each_as_given():
    with home() as h:
        h.open()
        assert 'question 1' in h.ask()
        more = {'deadline': 'Friday', 'risk': 'data', 'blocks': 'the move', 'where': 'the chat'}
        more['name'] = 'And the new one?'
        assert 'question 2' in h.ask(**more)
        first, second = h.panel()['questions']
        assert first['question'] == QUESTION and second['question'] == {**QUESTION, **more}
        assert first.pop('at').endswith('Z')
        del first['question']
        assert first == {
            'n': 1,
            'by': 'builder',
            'state': 'open',
            'answer': None,
            'session': None,
            'closed_session': None,
            'reason': None,
            'moved': None,
            'closed_by': None,
            'closed_at': None,
            'history': [],
        }


def test_a_bad_question_file_is_refused_and_nothing_is_recorded():
    with home() as h:
        h.open()
        before = (h.root / 'pilot/panel.json').read_bytes()
        options = QUESTION['options']
        bad = [
            {**QUESTION, 'colour': 'red'},
            {**QUESTION, 'name': ' '},
            {**QUESTION, 'name': 'n' * 161},
            {key: value for key, value in QUESTION.items() if key != 'if_it_waits'},
            {**QUESTION, 'options': options[:1]},
            {**QUESTION, 'options': [options[0], options[0]]},
            {**QUESTION, 'options': [{**options[0], 'extra': 'x'}, options[1]]},
            {**QUESTION, 'recommendation': {'option': 'burn', 'reason': 'r'}},
            {**QUESTION, 'recommendation': {'option': 'delete', 'reason': ''}},
            {**QUESTION, 'risk': 3},
            {**QUESTION, 'context': '\ud800'},
            ['not', 'an', 'object'],
            '{"name": ',
        ]
        for content in bad:
            path = h.file('question.json', content)
            refused(2, 'ask', 'pilot', '--from', path, '--by', 'builder')
        refused(2, 'ask', 'pilot', '--from', h.tmp / 'gone.json', '--by', 'builder')
        refused(2, 'ask', 'pilot', '--from', h.file('q.json', QUESTION), '--by', ' ')
        assert (h.root / 'pilot/panel.json').read_bytes() == before


def test_an_act_only_the_reader_can_do_may_leave_out_options():
    with home() as h:
        h.open()
        act = {key: value for key, value in QUESTION.items() if key != 'options'}
        act['recommendation'] = {'option': 'none', 'reason': 'Only you hold the account.'}
        ok('ask', 'pilot', '--from', h.file('act.json', act), '--by', 'builder')


def test_any_session_answers_with_the_reader_words():
    with home() as h:
        h.open()
        h.ask()
        words = h.file('words.txt', '\ufeff yes, delete it \n')
        refused(2, 'answer', 'pilot', 1, '--from', h.file('blank.txt', ' \n'), '--by', 'other')
        refused(1, 'answer', 'pilot', 2, '--from', words, '--by', 'other')
        ok('answer', 'pilot', 1, '--from', words, '--by', 'other')
        entry = h.panel()['questions'][0]
        assert (entry['state'], entry['answer'], entry['reason']) == (
            'answered',
            'yes, delete it',
            None,
        )
        assert (entry['by'], entry['closed_by']) == ('builder', 'other')
        assert entry['closed_at'].endswith('Z')
        assert 'already' in refused(1, 'answer', 'pilot', 1, '--from', words, '--by', 'other')
        refused(1, 'withdraw', 'pilot', 1, '--reason', 'r', '--by', 'other')


def test_withdraw_needs_a_reason():
    with home() as h:
        h.open()
        h.ask()
        refused(2, 'withdraw', 'pilot', 1, '--reason', '  ', '--by', 'other')
        ok('withdraw', 'pilot', 1, '--reason', 'the index is gone', '--by', 'other')
        entry = h.panel()['questions'][0]
        assert (entry['state'], entry['reason'], entry['answer']) == (
            'withdrawn',
            'the index is gone',
            None,
        )


def test_reopen_undoes_a_closing_and_keeps_the_record():
    with home() as h:
        h.open()
        h.ask()
        refused(1, 'reopen', 'pilot', 1, '--reason', 'r', '--by', 'x')
        ok('answer', 'pilot', 1, '--from', h.file('words.txt', 'keep'), '--by', 'builder')
        refused(2, 'reopen', 'pilot', 1, '--reason', '', '--by', 'x')
        ok('reopen', 'pilot', 1, '--reason', 'that was about another index', '--by', 'x')
        ok('withdraw', 'pilot', 1, '--reason', 'gone', '--by', 'y')
        ok('reopen', 'pilot', 1, '--reason', 'it is back', '--by', 'z')
        entry = h.panel()['questions'][0]
        assert (entry['state'], entry['answer'], entry['reason'], entry['closed_at']) == (
            'open',
            None,
            None,
            None,
        )
        first, second = entry['history']
        assert (first['state'], first['answer'], first['reopened_by']) == ('answered', 'keep', 'x')
        assert first['reopen_reason'] == 'that was about another index'
        assert (second['state'], second['reason']) == ('withdrawn', 'gone')
        assert 'question 2' in h.ask(name='Another?')


def test_a_question_is_kept_without_the_number_of_its_message():
    with home() as h:
        h.open()
        for given, kept in (
            ('Decision 1: go on?', 'go on?'),
            ('**Decision 2:** stop **now**?', 'stop **now**?'),
            ('Decis\u00e3o 3: parar?', 'parar?'),
            ('Decision 4: ' + 'n' * 160, 'n' * 160),
        ):
            assert kept in h.ask(name=given) + ok('show', 'pilot')
            assert h.panel()['questions'][-1]['question'] == {**QUESTION, 'name': kept}


def test_a_question_with_the_words_of_an_open_one_is_refused():
    with home() as h:
        h.open()
        h.ask(name='Another?')
        h.ask(name='Should the old index go?')
        before = (h.root / 'pilot/panel.json').read_bytes()
        for name in (
            'Should the old index go?',
            'Decision 4: should the OLD index  go',
            '**Should the old index** go?!',
            '\u201cShould the old\nindex go?\u201d',
        ):
            path = h.file('q.json', {**QUESTION, 'name': name, 'context': 'Other words.'})
            err = refused(1, 'ask', 'pilot', '--from', path, '--by', 'other')
            for part_ in ('question 2', 'Should the old index go?', 'builder'):
                assert part_ in err, (name, part_, err)
        assert (h.root / 'pilot/panel.json').read_bytes() == before
        for name in (
            'Should the new index go?',
            'Should the old index go now?',
            'Use C?',
            'Use C++?',
        ):
            h.ask(name=name)
        ok('withdraw', 'pilot', 2, '--reason', 'r', '--by', 'x')
        assert 'question 7' in h.ask(name='Should the old index go?')


def test_close_is_refused_while_a_question_is_open():
    with home() as h:
        h.open()
        h.ask()
        assert '1' in refused(1, 'close', 'pilot')
        ok('withdraw', 'pilot', 1, '--reason', 'gone', '--by', 'x')
        ok('close', 'pilot')
        assert datetime.fromisoformat(h.panel()['closed'].replace('Z', '+00:00'))
        refused(1, 'close', 'pilot')
        refused(1, 'ask', 'pilot', '--from', h.file('q.json', QUESTION), '--by', 'x')
        refused(1, 'reopen', 'pilot', 1, '--reason', 'r', '--by', 'x')


# ---------------------------------------------------------------- show


def test_show_lists_the_open_panels_and_one_of_them():
    with home() as h:
        assert str(h.root) in ok('show')
        h.open()
        h.open('next', folder=h.tmp / 'far')
        h.open('done', folder=h.tmp / 'old')
        ok('close', 'done')
        h.ask()
        h.ask(name='Second?')
        ok('withdraw', 'pilot', 2, '--reason', 'gone', '--by', 'x')
        lines = ok('show').splitlines()
        assert lines == ['pilot: The pilot (1 open)', 'next: The pilot (0 open)'], lines
        lines = ok('show', 'pilot').splitlines()
        assert lines == [
            str(h.root / 'pilot/index.html'),
            str(h.root / 'pilot/panel.md'),
            'no link',
            f'covers {h.project}',
            '1. Should the old index go?',
            f'empty: {ALL_EMPTY}',
            'never sent',
        ], lines
        refused(2, 'show', 'nothing')


def short_of_a_state(h: Home) -> bytes:
    """A panel.json edited by hand, with an entry that lost its state."""
    h.ask()
    data = h.panel()
    del data['questions'][0]['state']
    return json.dumps(data).encode()


def test_a_broken_panel_json_is_left_as_it_was_and_named():
    with home() as h:
        h.open()
        h.open('next', folder=h.tmp / 'far')
        path = h.root / 'pilot/panel.json'
        for broken in (
            b'{"version": 1,',
            b'[]',
            b'{"version": 2}',
            b'\xff\xfe',
            short_of_a_state(h),
        ):
            path.write_bytes(broken)
            question = h.file('q.json', QUESTION)
            assert str(path) in refused(2, 'ask', 'pilot', '--from', question, '--by', 'x')
            assert path.read_bytes() == broken
        code, out, err = run('show')
        assert code == 2 and str(path) in err and 'next' in out and 'pilot:' not in out, (out, err)
        assert 'questions[0].state' in err, err
        assert panel.unreadable(h.settings()) == [str(path)]
        assert panel.covering(h.project, h.settings()) == []


def test_a_broken_panel_json_says_where_and_what_is_wrong():
    with home() as h:
        h.open()
        path = h.root / 'pilot/panel.json'
        for broken, wrong in (
            ('{\n  "version": 1,\n  "title": }', 'line 3 column 12'),
            ('{"version": 1}', 'closed is missing'),
            ('[]', 'JSON object'),
            (json.dumps({**h.panel(), 'version': 2}), 'version'),
            (json.dumps({**h.panel(), 'folders': 'x'}), 'folders'),
        ):
            write(path, broken)
            err = refused(2, 'page', 'pilot')
            assert str(path) in err and wrong in err, (wrong, err)
            assert 'no command writes it' in err and 'repair' in err and 'restore' in err, err


def test_a_panel_json_held_by_another_program_is_not_called_broken():
    real = Path.read_text

    def held(path, *args, **kwargs):
        if path.name == 'panel.json':
            raise PermissionError(13, 'in use')
        return real(path, *args, **kwargs)

    with home() as h:
        h.open()
        Path.read_text = held
        try:
            err = refused(2, 'close', 'pilot')
        finally:
            Path.read_text = real
        assert 'run the command again' in err and 'repair' not in err, err


def test_a_folder_closed_even_to_reading_names_the_setting():
    def denied(*args, **kwargs):
        raise PermissionError(13, 'Permission denied')

    with home() as h:
        h.open()
        question = h.file('q.json', QUESTION)
        real_load, real_open, load = panel._read_text, os.open, panel._read_text

        def held(path, deadline=None):
            return denied() if path.name == 'panel.json' else load(path, deadline)

        panel._read_text, os.open = held, denied
        try:
            err = refused(2, 'ask', 'pilot', '--from', question, '--by', 'x')
        finally:
            panel._read_text, os.open = real_load, real_open
        assert 'panel.root' in err and 'another program' not in err, err


def test_a_lost_panel_json_is_named_and_not_created_again():
    with home() as h:
        h.open()
        path = h.root / 'pilot/panel.json'
        path.unlink()
        assert str(path) in refused(2, 'show', 'pilot')
        assert str(path) in refused(2, 'open', 'pilot', '--title', 'T', '--folder', h.project)
        refused(2, 'close', 'pilot')
        code, _, err = run('show')
        assert code == 2 and str(path) in err, err
        assert panel.unreadable(h.settings()) == [str(path)]
        assert not path.exists()


# ---------------------------------------------------------------- writing


def test_a_root_that_cannot_be_written_is_named_with_the_setting_that_moves_it():
    with home() as h:
        blocked = write(h.tmp / 'file', 'x') / 'panels'
        h.configure(root=blocked)
        err = refused(2, 'open', 'pilot', '--title', 'T', '--folder', h.project)
        assert str(blocked) in err and 'panel.root' in err, err
        assert (h.tmp / 'file').read_text(encoding='utf-8') == 'x'
        assert panel.covering(h.project, h.settings()) == []


@contextlib.contextmanager
def replacing(fail):
    """`os.replace` calls `fail(target)` first."""
    real = os.replace

    def patched(source, target):
        fail(target)
        real(source, target)

    os.replace = patched
    try:
        yield
    finally:
        os.replace = real


def test_a_folder_that_cannot_be_written_is_the_only_failure_that_names_the_setting():
    def denied(*args, **kwargs):
        raise PermissionError(13, 'Permission denied')

    with home() as h:
        h.open()
        before = (h.root / 'pilot/panel.json').read_bytes()
        for module, step in ((os, 'open'), (panel, 'open')):  # the lock, the file made aside
            real = getattr(module, step, None)
            setattr(module, step, denied)
            try:
                err = refused(2, 'close', 'pilot')
            finally:
                if real:
                    setattr(module, step, real)
                else:
                    delattr(module, step)
            assert str(h.root / 'pilot') in err and 'panel.root' in err, err
            assert 'stay where they are' in err and 'free space' not in err, err
        assert (h.root / 'pilot/panel.json').read_bytes() == before


def test_a_write_that_fails_leaves_nothing_half_made():
    def fail(target):
        raise OSError(28, 'No space left on device')

    with home() as h:
        with replacing(fail):
            refused(2, 'open', 'pilot', '--title', 'T', '--folder', h.project)
        assert [p for p in h.root.iterdir() if p.is_dir()] == []
        h.open()
        before = (h.root / 'pilot/panel.json').read_bytes()
        with replacing(fail):
            err = refused(2, 'close', 'pilot')
        assert 'panel.json' in err and 'free space' in err and 'panel.root' not in err, err
        assert (h.root / 'pilot/panel.json').read_bytes() == before
        assert sorted(p.name for p in (h.root / 'pilot').iterdir()) == [
            'index.html',
            'panel.json',
            'panel.lock',
            'panel.md',
            'reports',
        ]


def test_a_file_a_reader_holds_open_is_replaced_once_it_lets_go():
    held = [PermissionError(13, 'in use'), PermissionError(13, 'in use')]

    def fail(target):
        if held:
            raise held.pop()

    with home() as h:
        h.open()
        with replacing(fail):
            ok('close', 'pilot')
        assert h.panel()['closed'] and not held


def test_a_lock_held_elsewhere_stops_the_command_after_the_wait():
    with home() as h:
        h.open()
        wait, panel.WAIT_S = panel.WAIT_S, 0.2
        try:
            with panel._locked(h.root / 'pilot'):
                assert 'panel.lock' in refused(2, 'close', 'pilot')
        finally:
            panel.WAIT_S = wait
        ok('close', 'pilot')


WORKER = """
import json, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import panel, report_form
role, stop, project, question = sys.argv[2], Path(sys.argv[3]), sys.argv[4], sys.argv[5]
while not stop.with_name('go').exists():
    time.sleep(0.005)
if role == 'reader':
    settings = report_form.load_settings(project)[0]
    reads = 0
    while not stop.exists():
        found = panel.covering(project, settings)
        assert len(found) == 1, (reads, found, panel.unreadable(settings))
        reads += 1
    assert reads
else:
    given = json.loads(Path(question).read_text(encoding='utf-8'))
    mine = stop.with_name(role + '.json')
    for number in range(20):
        mine.write_text(json.dumps({**given, 'name': f'{role} {number}?'}), encoding='utf-8')
        code = panel.main(['ask', 'pilot', '--from', str(mine), '--by', role])
        assert code == 0, (role, number, code)
"""


def test_two_writers_and_a_reader_lose_no_entry():
    with home() as h:
        h.open()
        stop, question = h.tmp / 'stop', h.file('q.json', QUESTION)
        command = [sys.executable, '-B', '-c', WORKER, str(SCRIPTS)]
        rest = [str(stop), str(h.project), str(question)]
        workers = [
            subprocess.Popen(  # noqa: S603 - fixed argv, no shell
                [*command, role, *rest],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                encoding='utf-8',
            )
            for role in ('one', 'two', 'reader')
        ]
        try:
            stop.with_name('go').touch()
            errors = [worker.communicate(timeout=120)[1] for worker in workers[:2]]
            stop.touch()
            errors.append(workers[2].communicate(timeout=120)[1])
        finally:
            for worker in workers:
                worker.kill()
        assert [worker.returncode for worker in workers] == [0, 0, 0], errors
        assert errors == ['', '', ''], errors
        entries = h.panel()['questions']
        assert [entry['n'] for entry in entries] == list(range(1, 41))
        assert [entry['by'] for entry in entries].count('one') == 20


# ---------------------------------------------------------------- covering


def names(h: Home, folder: Path) -> list[str]:
    return [found['name'] for found in panel.covering(folder, h.settings())]


def test_a_panel_covers_its_folders_and_below_oldest_first():
    with home() as h:
        h.open('zulu')
        time.sleep(0.05)
        h.open('alpha', '--also', folder=h.project / 'sub')
        deep = h.project / 'sub' / 'deeper'
        assert names(h, deep) == ['zulu', 'alpha']
        assert names(h, h.project) == ['zulu']
        assert names(h, h.tmp) == [] == names(h, Path(f'{h.project}-old'))
        found = panel.covering(h.project, h.settings())[0]
        assert found == {**h.panel('zulu'), 'name': 'zulu', 'dir': str(h.root / 'zulu')}
        if os.name == 'nt':
            assert names(h, Path(str(h.project).upper())) == ['zulu']
        ok('close', 'zulu')
        assert names(h, deep) == ['alpha']


def test_a_caller_may_ask_for_the_panels_closed_since_an_instant():
    with home() as h:
        h.open('zulu')
        ok('close', 'zulu')
        written = (h.root / 'zulu' / 'panel.json').stat().st_mtime
        for since, found in ((None, []), (written - 1, ['zulu']), (written + 1, [])):
            panels = panel.covering(h.project, h.settings(), since)
            assert [each['name'] for each in panels] == found, since


def linked_worktree(h: Home) -> tuple[Path, Path]:
    """A main checkout and a linked worktree beside it, as the files git keeps."""
    main, linked = h.tmp / 'repo', h.tmp / 'repo-wt'
    admin = main / '.git/worktrees/repo-wt'
    write(admin / 'commondir', '../..\n')
    write(linked / '.git', f'gitdir: {admin.as_posix()}\n')
    (linked / 'src').mkdir()
    (main / 'src').mkdir()
    return main, linked


def test_a_linked_worktree_counts_as_its_main_checkout():
    with home() as h:
        main, linked = linked_worktree(h)
        h.open(folder=main)
        assert names(h, linked) == ['pilot'] == names(h, linked / 'src')
        refused(1, 'open', 'other', '--title', 'T', '--folder', linked)
        ok('close', 'pilot')
        h.open('from-wt', folder=linked / 'src')
        assert h.panel('from-wt')['folders'] == [str(main / 'src')]
        assert names(h, main / 'src') == ['from-wt'] == names(h, linked / 'src')


def test_the_worktree_reading_agrees_with_the_one_of_the_anchors():
    sys.path.append(str(SKILL.parent / 'compaction-survival' / 'scripts'))
    import anchor_inject

    with home() as h:
        main, linked = linked_worktree(h)
        for folder in (linked, linked / 'src', main, h.project):
            found = anchor_inject.linked_folder(folder / 'x')
            expected = str(found.main_dir.parent) if found else str(folder)
            assert panel._main_checkout(str(folder)) == expected, folder


def test_covering_never_raises_and_writes_nothing():
    with home() as h:
        assert panel.covering('\0', h.settings()) == []
        assert panel.covering(h.project, {}) == []
        assert panel.unreadable(h.settings()) == []
        assert not h.root.exists()


# ---------------------------------------------------------------- the page follows the commands


def test_every_command_that_changes_the_panel_renders_the_page():
    with home() as h:
        words = h.file('w.txt', 'WORDS')
        register = write(h.project / 'r.md', '## Now\n\nFROM-THE-REGISTER\n')
        question = h.file('q.json', QUESTION)
        by = ('--by', 'x')
        shown = [
            (('open', 'pilot', '--title', 'OPENED', '--folder', h.project), 'OPENED'),
            (('ask', 'pilot', '--from', question, *by), QUESTION['context']),
            (('answer', 'pilot', 1, '--from', words, *by), 'WORDS'),
            (('reopen', 'pilot', 1, '--reason', 'r', *by), QUESTION['context']),
            (('withdraw', 'pilot', 1, '--reason', 'WHY-NOT', *by), 'WHY-NOT'),
            (('source', 'pilot', register), 'FROM-THE-REGISTER'),
            (('close', 'pilot'), 'FROM-THE-REGISTER'),
        ]
        for args, found in shown:
            first, second, *_ = ok(*args).splitlines()
            page = written(h)
            assert first.startswith(f'{args[0]} pilot: ') and found in page, (args, first)
            assert second == ok('page', 'pilot').splitlines()[0], (args, second)


def test_a_change_says_to_send_the_page_when_the_settings_allow_it():
    with home() as h:
        h.configure(root=h.root, link=True)
        out = ok('open', 'pilot', '--title', 'T', '--folder', h.project)
        assert 'sent pilot' in out.splitlines()[1], out
        assert 'sent pilot' in h.ask().splitlines()[1]


def test_a_command_that_records_and_cannot_render_says_so_and_ends_well():
    def held(target):
        if Path(target).name == 'index.html':
            raise PermissionError(13, 'in use')

    with home() as h:
        h.open()
        before = written(h)
        wait, panel.WAIT_S = panel.WAIT_S, 0.2
        try:
            with replacing(held):
                first, second, *rest = h.ask().splitlines()
                assert 'index.html' in refused(2, 'page', 'pilot')
        finally:
            panel.WAIT_S = wait
        assert 'question 1' in first and not rest, rest
        assert 'index.html' in second and 'page pilot' in second, second
        assert 'run the command again' not in second, second
        assert len(h.panel()['questions']) == 1 and written(h) == before
        lost = h.root / 'pilot/panel.md'
        lost.unlink()
        second = h.ask(name='Another?').splitlines()[1]
        assert str(lost) in second and 'page pilot' in second, second
        assert 'is lost' in second and 'even empty' in second, second
        assert second.count('page pilot') == 2, second
        real, panel._page = panel._page, None  # a defect in the page is no refusal either
        try:
            assert 'page pilot' in h.ask(name='A third?').splitlines()[1]
        finally:
            panel._page = real
        assert len(h.panel()['questions']) == 3


def test_open_that_cannot_render_leaves_no_panel():
    real = panel._save

    def full(path, text):
        if path.name == 'index.html':
            raise OSError(28, 'No space left on device')
        real(path, text)

    with home() as h:
        panel._save = full
        try:
            err = refused(2, 'open', 'pilot', '--title', 'T', '--folder', h.project)
        finally:
            panel._save = real
        assert 'free space' in err, err
        assert [p for p in h.root.iterdir() if p.is_dir()] == []


def test_the_empty_sections_are_named():
    with home() as h:
        out = ok('open', 'pilot', '--title', 'T', '--folder', h.project)
        assert out.splitlines()[-1] == f'empty: {ALL_EMPTY}', out
        md(h, ('What it is', 'ABOUT'), ('Under way', ''), ('Waiting for you', ''), ('Mine', ' '))
        for args in (('page', 'pilot'), ('show', 'pilot')):
            lines = [line for line in ok(*args).splitlines() if line.startswith('empty: ')]
            assert lines == ['empty: Under way, Mine'], lines
        assert 'empty: Under way, Mine' in h.ask().splitlines()
        md(h, ('What it is', 'ABOUT'))
        assert 'empty' not in ok('page', 'pilot') + ok('show', 'pilot')


# ---------------------------------------------------------------- page


def rendered(h: Home, name: str = 'pilot') -> tuple[str, str]:
    """The page and its identifier."""
    out = ok('page', name)
    path = h.root / name / 'index.html'
    first, *rest = out.splitlines()
    assert str(path) in first and len(rest) <= 1, out
    assert all(line.startswith(('not shown: ', 'empty: ')) for line in rest), out
    identifier = out.split(' id ', 1)[1].split()[0]
    assert len(identifier) == 12 and int(identifier, 16) >= 0, out
    return path.read_text(encoding='utf-8'), identifier


def sections(h: Home, *bodies: str) -> None:
    """panel.md with these bodies, in order; the sections that get none stay empty."""
    heads = ('What it is', 'Under way', 'What changed', 'Reports and documents', 'Glossary')
    bodies = (*bodies, '', '', '', '', '')[:5]
    text = ''.join(f'## {head}\n\n{body}\n\n' for head, body in zip(heads, bodies, strict=True))
    write(h.root / 'pilot/panel.md', text)


def assert_in_order(page: str, *parts: str) -> None:
    places = [page.find(part) for part in parts]
    assert -1 not in places and places == sorted(places), list(zip(parts, places, strict=True))


def test_the_page_shows_its_parts_in_order():
    with home() as h:
        h.open()
        sections(h, 'WHAT-IT-IS', 'UNDER-WAY', 'CHANGED', 'DOCUMENTS', 'GLOSSARY')
        h.ask(name='OLDEST?')
        h.ask(name='RISKY?', risk='data')
        h.ask(name='BLOCKING?', blocks='the move')
        h.ask(name='FIRST-ANSWERED?')
        h.ask(name='LAST-ANSWERED?')
        h.ask(name='DROPPED?')
        for number, words in ((4, 'WORDS-ONE'), (5, 'WORDS-TWO')):
            ok('answer', 'pilot', number, '--from', h.file('w.txt', words), '--by', 'x')
            time.sleep(0.02)
        ok('withdraw', 'pilot', 6, '--reason', 'NO-LONGER', '--by', 'x')
        page, _ = rendered(h)
        day = local(h.panel()['questions'][4]['closed_at'], '%Y-%m-%d')
        assert f'LAST-ANSWERED?</strong> ({day})' in page
        assert_in_order(
            page,
            '<h1>The pilot</h1>',
            'id="rendered"',
            'WHAT-IT-IS',
            'BLOCKING?',
            'RISKY?',
            'OLDEST?',
            'UNDER-WAY',
            '>What you already decided</h2>',
            'LAST-ANSWERED?',
            'WORDS-TWO',
            'FIRST-ANSWERED?',
            'WORDS-ONE',
            '<h3>Withdrawn, no need of you</h3>',
            'DROPPED?',
            'NO-LONGER',
            'CHANGED',
            'DOCUMENTS',
            'GLOSSARY',
        )
        card = page[page.find('OLDEST?') :]
        assert_in_order(
            card, 'Nothing reads it', 'remove it now', 'It costs a rebuild', 'The nightly job'
        )
        assert page.startswith('<!DOCTYPE html><html lang="en">')
        for needed in ('name="viewport"', 'color-scheme:light dark', '@media(max-width:640px)'):
            assert needed in page, needed
        assert 'http' not in page and ' src=' not in page and '@import' not in page


def test_the_page_shows_no_question_by_its_number():
    with home() as h:
        h.open()
        for name in ('ONE?', 'TWO?', 'THREE?', 'FOUR?'):
            h.ask(name=name)
        ok('answer', 'pilot', 1, '--from', h.file('w.txt', 'yes'), '--by', 'x')
        ok('withdraw', 'pilot', 2, '--reason', 'gone', '--by', 'x')
        ok('withdraw', 'pilot', 3, '--reason', 'gone', '--by', 'x')
        ok('reopen', 'pilot', 3, '--reason', 'back', '--by', 'x')
        page, _ = rendered(h)
        for shown in ('<strong>ONE?', '<strong>TWO?', '<h3>THREE?', '<h3>FOUR?'):
            assert shown in page, shown
        assert '3. THREE?' in ok('show', 'pilot').splitlines()


def test_a_question_opened_again_shows_what_was_said_before_and_why_it_is_back():
    with home() as h:
        h.open()
        h.open('piloto', '--lang', 'pt', folder=h.tmp / 'far')
        for name in ('pilot', 'piloto'):
            h.ask(name)
            words = h.file('w.txt', 'EARLIER-ANSWER\nin two lines')
            ok('answer', name, 1, '--from', words, '--by', 'x')
            ok('reopen', name, 1, '--reason', 'FIRST-WHY', '--by', 'x')
            ok('withdraw', name, 1, '--reason', 'EARLIER-REASON', '--by', 'x')
            ok('reopen', name, 1, '--reason', 'SECOND-WHY', '--by', 'x')
        for name, labels in (
            ('pilot', ('Answered before', 'Withdrawn before', 'Opened again')),
            ('piloto', ('Respondida antes', 'Retirada antes', 'Aberta de novo')),
        ):
            card = written(h, name).split('<section class="ask">', 1)[1].split('</section>', 1)[0]
            assert_in_order(
                card, 'EARLIER-ANSWER\nin two', 'FIRST-WHY', 'EARLIER-REASON', 'SECOND-WHY'
            )
            for label in labels:
                assert label in card, label


def test_html_in_every_field_is_shown_as_text():
    with home() as h:
        ok('open', 'pilot', '--title', '<i>title</i>', '--folder', h.project)
        sections(h, '<i>what</i>', '| <i>head</i> |\n|---|\n| <i>cell</i> |', '- <i>item</i>', '')
        bad = {
            'name': '<i>name</i>?',
            'context': '<i>context</i>',
            'options': [
                {'label': '<i>label</i>', 'text': '<i>text</i>'},
                {'label': 'b', 'text': 'c'},
            ],
            'recommendation': {'option': '<i>label</i>', 'reason': '<i>reason</i>'},
            'if_it_waits': '<i>waits</i>',
            'deadline': '<i>deadline</i>',
            'risk': '<i>risk</i>',
            'blocks': '<i>blocks</i>',
            'where': 'https://example.com/"><i>where</i>',
        }
        for n in range(3):
            h.ask(**{**bad, 'name': f'<i>name</i> {n}?'})
        words = h.file('w.txt', '<i>words</i>')
        ok('answer', 'pilot', 2, '--from', words, '--by', 'x')
        ok('withdraw', 'pilot', 3, '--reason', '<i>why</i>', '--by', 'x')
        ok('answer', 'pilot', 1, '--from', h.file('w.txt', '<i>before</i>'), '--by', 'x')
        ok('reopen', 'pilot', 1, '--reason', '<i>again</i>', '--by', 'x')
        page, _ = rendered(h)
        assert '<i>' not in page, page[page.find('<i>') - 100 :][:200]
        for word in [
            'title',
            'what',
            'head',
            'cell',
            'item',
            'name',
            'context',
            'label',
            'text',
            'reason',
            'waits',
        ]:
            assert f'&lt;i&gt;{word}&lt;/i&gt;' in page, word
        for word in ['deadline', 'risk', 'blocks', 'where', 'words', 'why', 'before', 'again']:
            assert f'&lt;i&gt;{word}&lt;/i&gt;' in page, word


def test_the_markdown_the_page_reads_and_what_it_shows_as_text():
    with home() as h:
        h.open()
        body = '\n'.join(
            [
                'A **bold** word, `a<b` code and',
                'a second line.',
                '',
                '### A part',
                '- [site](https://example.com/a?b=1&c=2)',
                '- [report](reports/one.md)',
                '  continued here',
                '- item one',
                '  - inner a',
                '  - inner b',
                '',
                '| Front | State |',
                '|---|---|',
                '| a \\| b | **done** |',
                '',
                '[plain](http://example.com) [js](javascript:alert) [up](reports/../../x)',
                '[wiki](https://example.com/a_(b)) then',
                '[enc](reports/%2E%2e/x) [abs](/etc) [proto](//example.com)',
                '',
                '1. numbered',
                '2. items',
                '> quoted',
                '```',
                '## not a section',
                '**not bold**',
                '```',
            ]
        )
        sections(h, body, 'UNDER-WAY')
        page, _ = rendered(h)
        for shown in (
            '<a href="https://example.com/a_(b)">wiki</a> then',
            '<p>A <strong>bold</strong> word, <code>a&lt;b</code> code and a second line.</p>',
            '<h3>A part</h3>',
            '<li><a href="https://example.com/a?b=1&amp;c=2">site</a></li>',
            '<li><a href="reports/one.md">report</a> continued here</li>',
            '<li>item one<ul><li>inner a</li><li>inner b</li></ul></li></ul>',
            '<th>Front</th><th>State</th>',
            '<td data-l="Front">a | b</td><td data-l="State"><strong>done</strong></td>',
            '1. numbered\n2. items\n&gt; quoted',
            '## not a section\n**not bold**',
        ):
            assert shown in page, shown
        assert page.count('<a href') == 3 + page.count('<a href="#'), page
        for text in ('[plain](http://example.com)', '[js](javascript:alert)', '[up](reports/'):
            assert text in page, text
        assert_in_order(page, 'not a section', 'UNDER-WAY')


def test_a_source_takes_the_place_of_the_questions():
    with home() as h:
        source = write(
            h.project / 'register.md', '# The register\n\n## Open\n\n- SOURCE-ITEM\n\n### Sub\n'
        )
        h.open('pilot', '--source', str(source))
        question = h.file('q.json', QUESTION)
        words = h.file('w.txt', 'yes')
        for args in (
            ('ask', 'pilot', '--from', question, '--by', 'x'),
            ('answer', 'pilot', 1, '--from', words, '--by', 'x'),
            ('withdraw', 'pilot', 1, '--reason', 'r', '--by', 'x'),
            ('reopen', 'pilot', 1, '--reason', 'r', '--by', 'x'),
        ):
            assert str(source) in refused(2, *args), args
        sections(h, 'WHAT-IT-IS', 'UNDER-WAY', '', '', 'GLOSSARY')
        assert str(source) in ok('show') and 'open)' not in ok('show')
        assert ok('show', 'pilot').splitlines()[4:] == [
            str(source),
            'not shown: What you already decided, What changed, Reports and documents',
            'never sent',
        ]
        page, _ = rendered(h)
        assert_in_order(
            page, 'WHAT-IT-IS', '>Open</h2>', 'SOURCE-ITEM', '<h3>Sub</h3>', 'UNDER-WAY'
        )
        assert '>What changed</h2>' not in page and '>Open</a>' in page
        assert 'The register' not in page and 'Waiting for you' not in page
        source.unlink()
        assert str(source) in refused(2, 'page', 'pilot')
        assert (h.root / 'pilot/index.html').read_text(encoding='utf-8') == page
        ok('close', 'pilot')


def test_a_source_without_a_level_two_heading_and_with_markup_is_copied():
    with home() as h:
        source = write(
            h.project / 'register.md', '# Register\nNothing is <b>open</b>.\n\n#### Deep\n'
        )
        h.open('pilot', '--source', str(source))
        page, _ = rendered(h)
        assert 'Nothing is &lt;b&gt;open&lt;/b&gt;.' in page and '#### Deep' in page
        assert '<b>' not in page and 'Register</' not in page


def test_without_a_source_an_empty_section_says_that_nothing_is_written_yet():
    with home() as h:
        h.open()
        h.open('piloto', '--lang', 'pt', folder=h.tmp / 'far')
        page, _ = rendered(h)
        assert_in_order(
            page,
            '>What it is</h2>',
            '>Waiting for you</h2>',
            '>Under way</h2>',
            '>What you already decided</h2>',
            '>What changed</h2>',
            '>Reports and documents</h2>',
            '>Glossary</h2>',
        )
        assert page.count('<p class="mute">Nothing is written yet.</p>') == 6
        portuguese, _ = rendered(h, 'piloto')
        assert_in_order(
            portuguese,
            '>O que \u00e9</h2>',
            '>Esperam por voc\u00ea</h2>',
            '>Em andamento</h2>',
            '>O que voc\u00ea j\u00e1 decidiu</h2>',
            '>O que mudou</h2>',
            '>Relat\u00f3rios e documentos</h2>',
            '>Gloss\u00e1rio</h2>',
        )
        assert 'Nada escrito ainda.' in portuguese


# ---------------------------------------------------------------- registers

REGISTER = """# Registro de decis\u00f5es

## Esperam por voc\u00ea (2)

- **Q7** Trocar o formato do arquivo?
  - Op\u00e7\u00f5es: trocar ou manter.
  - Recomendo: manter,
    porque dois leitores dependem dele.

  - Se esperar: nada muda.
- **Q8** Apagar a fila antiga?
    - Recomendo: apagar.
      - um terceiro n\u00edvel

## Agora

- a carga roda \u00e0 noite
"""


def test_items_inside_an_item_are_a_list_inside_a_list():
    with home() as h:
        source = write(h.project / 'register.md', REGISTER)
        h.open('pilot', '--lang', 'pt', '--source', str(source))
        page, _ = rendered(h)
        assert (
            '<ul><li><strong>Q7</strong> Trocar o formato do arquivo?<ul>'
            '<li>Op\u00e7\u00f5es: trocar ou manter.</li>'
            '<li>Recomendo: manter, porque dois leitores dependem dele.</li>'
            '<li>Se esperar: nada muda.</li></ul></li>'
            '<li><strong>Q8</strong> Apagar a fila antiga?<ul>'
            '<li>Recomendo: apagar.</li></ul></li></ul>'
        ) in page, page[page.find('Q7') - 100 :][:900]
        assert '<p class="text">      - um terceiro n\u00edvel</p>' in page
        assert_in_order(
            page,
            '<nav>',
            '">Esperam por voc\u00ea (2)</a>',
            '">Agora</a>',
            '</nav>',
            '>Esperam por voc\u00ea (2)</h2>',
            '>Agora</h2>',
        )


def not_shown(h: Home, *command: str) -> str:
    lines = [line for line in ok(*command).splitlines() if line.startswith('not shown: ')]
    assert len(lines) <= 1, lines
    return lines[0].removeprefix('not shown: ') if lines else ''


def written(h: Home, name: str = 'pilot') -> str:
    return (h.root / name / 'index.html').read_text(encoding='utf-8')


def test_a_part_neither_the_source_nor_panel_md_has_is_named():
    with home() as h:
        source = write(
            h.project / 'register.md', '## AGORA, na fila\n\n## O que mudou desde 2026-12-21\n'
        )
        h.open('pilot', '--lang', 'pt', '--source', str(source))
        write(
            h.root / 'pilot/panel.md',
            '## O que \u00e9\n\nA carga.\n\n## Gloss\u00e1rio\n\n',
        )
        missing = 'O que voc\u00ea j\u00e1 decidiu, Relat\u00f3rios e documentos, Gloss\u00e1rio'
        assert not_shown(h, 'page', 'pilot') == missing
        assert not_shown(h, 'show', 'pilot') == missing
        last = written(h).split('<script>')[0].rstrip().splitlines()[-2]
        assert last == (
            '<p class="mute">Faltam nesta p\u00e1gina: O que voc\u00ea j\u00e1 decidiu; '
            'Relat\u00f3rios e documentos; Gloss\u00e1rio. '
            'Nem o registro nem o painel t\u00eam essas partes.</p>'
        ), last


def test_the_names_of_either_language_count_and_only_whole_words():
    with home() as h:
        heads = ('what it is (short)', 'Nowadays', 'O que voc\u00ea j\u00e1 decidiu', 'Glossaries')
        source = write(h.project / 'r.md', ''.join(f'## {head}\n' for head in heads))
        h.open('pilot', '--source', str(source))
        missing = 'Under way, What changed, Reports and documents, Glossary'
        assert not_shown(h, 'page', 'pilot') == missing
        heads = ('Now', 'Changes', 'O que mudou', 'Reports and documents', 'Glossary')
        write(source, ''.join(f'## {head}\n' for head in heads))
        sections(h, 'about')
        assert not_shown(h, 'page', 'pilot') == 'What you already decided'
        write(source, source.read_text(encoding='utf-8') + '## What you already decided\n')
        assert not_shown(h, 'page', 'pilot') == ''
        assert not_shown(h, 'show', 'pilot') == ''
        assert 'Missing from this page' not in written(h)


def marked(word: str, heading: str, tool: str = 'keel', gap: str = '') -> str:
    return f'<!-- {tool}:section {word} -->\n{gap}## {heading}\n\ntexte\n\n'


def test_marks_say_which_part_a_heading_opens_whatever_its_language():
    with home() as h:
        register = '# Registre\n\n' + ''.join(
            marked(word, heading, gap=gap)
            for word, heading, gap in (
                ('waiting', 'En attente', ''),
                ('what', "De quoi il s'agit", ''),
                ('now', 'Maintenant', '\n\n'),
                ('decided', 'D\u00e9j\u00e0 d\u00e9cid\u00e9', ''),
                ('changed', 'Changements', ''),
                ('reports', 'Comptes rendus', ''),
                ('legend', 'Lexique', ''),
            )
        )
        register += (
            '<!-- keel:section legend -->\nune ligne\n\n```\n<!-- keel:section fenced -->\n```\n'
        )
        h.open('pilot', '--source', str(write(h.project / 'r.md', register)))
        assert not_shown(h, 'page', 'pilot') == ''
        page = written(h)
        assert page.count(':section') == 1 and '&lt;!-- keel:section fenced --&gt;' in page
        assert_in_order(page, '>En attente</h2>', '>Maintenant</h2>', '>Lexique</h2>', 'une ligne')


def test_a_marked_heading_is_known_by_its_mark_alone():
    with home() as h:
        register = (
            marked('now', 'Glossary', tool='other-register')
            + marked('later', 'What changed')
            + marked('waiting', 'Reports and documents')
        )
        h.open('pilot', '--source', str(write(h.project / 'r.md', register)))
        missing = (
            'What it is, What you already decided, What changed, Reports and documents, Glossary'
        )
        assert not_shown(h, 'page', 'pilot') == missing
        page = written(h)
        assert ':section' not in page
        assert_in_order(page, '>Glossary</h2>', '>What changed</h2>', '>Reports and documents</h2>')


def test_a_panel_moves_to_a_register_and_keeps_its_answers():
    with home() as h:
        h.open()
        h.ask(name='ANSWERED-ONE?')
        h.ask(name='MOVED-ONE?')
        ok('answer', 'pilot', 1, '--from', h.file('w.txt', 'KEPT-WORDS'), '--by', 'x')
        register = write(h.project / 'register.md', '# R\n\n## Waiting\n\n- MOVED-ONE?\n')
        err = refused(1, 'source', 'pilot', register)
        assert '- 2. MOVED-ONE?\n' in err and '--moved --by WHO' in err, err
        refused(1, 'source', 'pilot', 'none')
        assert str(h.tmp / 'gone.md') in refused(2, 'source', 'pilot', h.tmp / 'gone.md')
        assert h.panel()['source'] is None
        out = ok('source', 'pilot', register, '--moved', '--by', 'mover')
        assert str(register) in out.splitlines()[0], out
        assert h.panel()['source'] == str(register)
        first, second = h.panel()['questions']
        assert first['moved'] is None and first['state'] == 'answered', first
        assert (second['state'], second['moved']) == ('withdrawn', str(register)), second
        assert str(register) in second['reason'] and second['closed_by'] == 'mover', second
        refused(2, 'ask', 'pilot', '--from', h.file('q.json', QUESTION), '--by', 'x')
        page, _ = rendered(h)
        assert_in_order(page, '<li>MOVED-ONE?</li>', '>What you already decided</h2>', 'KEPT-WORDS')
        assert page.count('MOVED-ONE?') == 1, 'the register has it already'
        assert 'Withdrawn, no need of you' not in page
        assert 'What you already decided' not in not_shown(h, 'show', 'pilot')
        ok('source', 'pilot', 'none')
        assert h.panel()['source'] is None
        assert 'question 3' in h.ask()
        refused(1, 'source', 'pilot', register)
        ok('withdraw', 'pilot', 3, '--reason', 'gone', '--by', 'x')
        ok('close', 'pilot')
        refused(1, 'source', 'pilot', register)


def test_every_open_question_moves_in_one_step():
    by = ('--moved', '--by', 'x')
    with home() as h:
        h.open('pilot', '--lang', 'pt')
        h.ask(name='ONE?')
        h.ask(name='TWO?')
        register = write(h.project / 'r.md', '# R\n\n## Now\n\n- **one?**\n')
        for wrong in (
            ('none', *by),
            (register, '--moved'),
            (register, '--moved', '--by', ' '),
            (register, *by, '--reason', 'r'),
            (h.tmp / 'gone.md', *by),
        ):
            refused(2, 'source', 'pilot', *wrong)
        assert [q['state'] for q in h.panel()['questions']] == ['open', 'open']
        os.environ['CLAUDE_CODE_SESSION_ID'] = 'mover'
        before = (h.root / 'pilot/panel.json').read_bytes()
        err = refused(1, 'source', 'pilot', register, *by)
        assert '- 2. TWO?\n' in err and 'ONE?' not in err, err
        assert (h.root / 'pilot/panel.json').read_bytes() == before
        write(register, '# R\n\n## Now\n\n- **one?**\n- TWO?\n')
        code, _, err = run('source', 'pilot', register, *by)
        assert (code, err) == (0, ''), (code, err)
        for entry in h.panel()['questions']:
            assert entry['state'] == 'withdrawn' and entry['moved'] == str(register), entry
            assert entry['closed_session'] == 'mover' and entry['closed_at'], entry
            assert entry['reason'] == f'passou para {register}', entry
        assert 'no open question' in refused(1, 'source', 'pilot', register, *by)
        ok('source', 'pilot', 'none')
        ok('reopen', 'pilot', 1, '--reason', 'r', '--by', 'x')
        first = h.panel()['questions'][0]
        assert first['state'] == 'open' and first['moved'] is None, first
        assert first['history'][0]['moved'] == str(register), first
        ok('withdraw', 'pilot', 1, '--reason', 'gone', '--by', 'x')
        assert h.panel()['questions'][0]['moved'] is None


def test_a_question_the_register_lacks_is_not_moved():
    nothing = '## Esperam por voc\u00ea\n\nNada espera por voc\u00ea.\n'
    for names, text, lacking in (
        (('ONE?',), nothing, '- 1. ONE?\n'),
        (('ONE?', 'TWO?'), '## Esperam por voc\u00ea\n\n- ONE?\n', '- 2. TWO?\n'),
        (
            ('ONE?', 'TWO?', 'THREE?'),
            '## Esperam por voc\u00ea\n\n- TWO?\n',
            '- 1. ONE?\n- 3. THREE?\n',
        ),
    ):
        with home() as h:
            h.open('pilot', '--lang', 'pt')
            for name in names:
                h.ask(name=name)
            before = (h.root / 'pilot/panel.json').read_bytes()
            register = write(h.project / 'r.md', f'{text}\n## Agora\n\nR-NOW\n')
            err = refused(1, 'source', 'pilot', register, '--moved', '--by', 'x')
            assert lacking in err, err
            assert [name for name in names if name in err] == [n for n in names if n in lacking]
            assert (h.root / 'pilot/panel.json').read_bytes() == before
            for page in (written(h), rendered(h)[0]):
                waiting = part(page, 'Esperam por voc\u00ea')
                assert all(f'<h3>{name}</h3>' in waiting for name in names), waiting
                assert 'R-NOW' not in page


def test_a_moved_question_is_only_in_the_register_while_the_panel_shows_one():
    waiting = '## Waiting for you\n\n- MOVED-ONE?\n'
    with home() as h:
        two_questions(h)
        ok('withdraw', 'pilot', 2, '--reason', 'NO-LONGER-ASKED', '--by', 'x')
        h.ask(name='MOVED-ONE?')
        first = write(h.project / 'first.md', waiting)
        ok('source', 'pilot', first, '--moved', '--by', 'x')
        for register in (first, write(h.project / 'second.md', waiting)):
            ok('source', 'pilot', register)
            page, _ = rendered(h)
            assert page.count('MOVED-ONE?') == 1, page.count('MOVED-ONE?')
            assert '<li>MOVED-ONE?</li>' in part(page, 'Waiting for you')
            assert 'moved to' not in page
            assert_in_order(
                part(page, 'What you already decided'),
                'FIRST?',
                'WORDS',
                '<h3>Withdrawn, no need of you</h3>',
                'SECOND?',
                'NO-LONGER-ASKED',
            )
        ok('source', 'pilot', 'none', '--reason', 'one place is enough', '--by', 'x')
        page, _ = rendered(h)
        decided = part(page, 'What you already decided').split('Withdrawn, no need of you')[1]
        assert_in_order(decided, 'MOVED-ONE?', f'moved to {first}', 'SECOND?', 'NO-LONGER-ASKED')


def test_no_heading_is_left_empty_when_every_closed_question_moved():
    with home() as h:
        h.open()
        h.ask(name='MOVED-ONE?')
        register = write(h.project / 'r.md', '## Waiting for you\n\n- MOVED-ONE?\n')
        ok('source', 'pilot', register, '--moved', '--by', 'x')
        page, _ = rendered(h)
        assert '<h3>Withdrawn, no need of you</h3>' not in page, 'nothing is under it'
        assert '>What you already decided</h2>' not in page, 'nothing is under it'
        with register.open('a', encoding='utf-8') as file:
            file.write('\n## What you already decided\n\nR-DECIDED\n')
        decided = part(rendered(h)[0], 'What you already decided')
        assert 'R-DECIDED' in decided and '<h3>' not in decided, decided


def test_an_item_of_a_moved_question_stays_on_the_page_without_it():
    decided = '\n<!-- k:section decided -->\n## Decided\n\nR-DECIDED\n'
    for more, heading in (('', 'What you already decided'), (decided, 'Decided')):
        with home() as h:
            h.open()
            h.ask(name='MOVED-ONE?')
            register = write(h.project / 'r.md', f'## Waiting for you\n\n- MOVED-ONE?\n{more}')
            ok('source', 'pilot', register, '--moved', '--by', 'x')
            md(h, ('What you already decided', '- 1: carried out at 18:06'))
            page, _ = rendered(h)
            assert page.count('MOVED-ONE?') == 1, page.count('MOVED-ONE?')
            assert '1: carried out at 18:06' in part(page, heading)
            assert page.count('carried out at 18:06') == 1
            ok('source', 'pilot', 'none', '--reason', 'one place is enough', '--by', 'x')
            page, _ = rendered(h)
            shown = part(page, 'What you already decided')
            assert_in_order(shown, 'MOVED-ONE?', '<ul><li>carried out at 18:06</li></ul>')


def one_moved(h: Home) -> Path:
    """Question 1 moved to the register that the panel shows, and the register."""
    h.open()
    h.ask(name='MOVED-ONE?')
    register = write(h.project / 'r.md', '## Waiting for you\n\n- MOVED-ONE?\n')
    ok('source', 'pilot', register, '--moved', '--by', 'x')
    return register


def test_a_moved_question_is_listed_when_the_next_register_lacks_it():
    with home() as h:
        first = one_moved(h)
        md(h, ('What you already decided', '- 1: carried out at 18:06'))
        second = write(h.project / 'second.md', '## Waiting for you\n\n- OTHER?\n')
        ok('source', 'pilot', second, '--reason', 'dropped', '--by', 'x')
        page, _ = rendered(h)
        assert page.count('MOVED-ONE?') == 1, page.count('MOVED-ONE?')
        assert_in_order(
            part(page, 'What you already decided'),
            '<h3>Withdrawn, no need of you</h3>',
            'MOVED-ONE?',
            f'moved to {first}',
            '<ul><li>carried out at 18:06</li></ul>',
        )
        assert 'What you already decided' not in not_shown(h, 'page', 'pilot')


def test_a_moved_question_is_not_listed_when_the_next_register_has_its_words():
    with home() as h:
        one_moved(h)
        second = write(h.project / 'second.md', '## Waiting for you\n\n- **moved-one?**\n')
        ok('source', 'pilot', second, '--reason', 'one file is enough', '--by', 'x')
        page, _ = rendered(h)
        assert '<strong>moved-one?</strong>' in part(page, 'Waiting for you')
        assert 'MOVED-ONE?' not in page and 'Withdrawn, no need of you' not in page


def test_a_register_that_rewrites_a_moved_question_does_not_bring_it_back():
    with home() as h:
        register = one_moved(h)
        write(register, '## What you already decided\n\n- The old index goes: yes.\n')
        page, _ = rendered(h)
        assert 'The old index goes: yes.' in page
        assert 'MOVED-ONE?' not in page and 'Withdrawn, no need of you' not in page
        if os.name == 'nt':  # the same file in other letters
            ok('source', 'pilot', str(register).upper())
            assert 'MOVED-ONE?' not in written(h)


def test_the_decided_part_is_named_as_missing_when_every_closed_question_moved():
    decided = 'What you already decided'
    with home() as h:
        register = one_moved(h)
        assert decided in not_shown(h, 'page', 'pilot')
        foot = written(h).split('Missing from this page: ')[1].split('</p>')[0]
        assert decided in foot, foot
        waiting = register.read_text(encoding='utf-8')
        write(register, f'{waiting}\n## {decided}\n\nR-DECIDED\n')
        assert decided not in not_shown(h, 'page', 'pilot')
        write(register, waiting)
        md(h, (decided, 'MINE'))
        assert decided not in not_shown(h, 'page', 'pilot')


def test_the_decided_part_is_not_missing_when_an_answer_is_listed():
    with home() as h:
        two_questions(h)
        register = write(h.project / 'r.md', '## Waiting for you\n\n- SECOND?\n')
        ok('source', 'pilot', register, '--moved', '--by', 'x')
        assert 'What you already decided' not in not_shown(h, 'page', 'pilot')
        page = written(h)
        assert 'WORDS' in part(page, 'What you already decided')
        foot = page.split('Missing from this page: ')[1].split('</p>')[0]
        assert 'What you already decided' not in foot, foot


SHORTER = 'Delete the index?'
LONGER = 'Before the release, should we delete the index?'


def waiting_in(h: Home, name: str, *questions: str) -> Path:
    """A register with these questions in the part that waits."""
    items = ''.join(f'- {each}\n' for each in questions)
    return write(h.project / name, f'## Waiting for you\n\n{items}')


def test_a_question_inside_a_longer_one_of_the_panel_is_not_moved_with_it():
    for asked in ((SHORTER, LONGER), (LONGER, SHORTER)):
        for there in ((SHORTER, LONGER), (LONGER, SHORTER)):
            with home() as h:
                h.open()
                for name in asked:
                    h.ask(name=name)
                before = (h.root / 'pilot/panel.json').read_bytes()
                register = waiting_in(h, 'r.md', LONGER)
                err = refused(1, 'source', 'pilot', register, '--moved', '--by', 'x')
                assert f'- {asked.index(SHORTER) + 1}. {SHORTER}\n' in err, err
                assert LONGER not in err, err
                assert (h.root / 'pilot/panel.json').read_bytes() == before
                waiting_in(h, 'r.md', *there)
                code, _, err = run('source', 'pilot', register, '--moved', '--by', 'x')
                assert (code, err) == (0, ''), (asked, there, err)


def test_a_question_inside_a_longer_one_the_panel_does_not_have_is_found():
    with home() as h:
        h.open()
        h.ask(name=SHORTER)
        register = waiting_in(h, 'r.md', LONGER)
        code, _, err = run('source', 'pilot', register, '--moved', '--by', 'x')
        assert (code, err) == (0, ''), err


def test_a_register_is_not_left_with_a_question_inside_a_longer_one():
    with home() as h:
        first = waiting_in(h, 'first.md', SHORTER, LONGER)
        h.open('pilot', '--source', str(first))
        second = waiting_in(h, 'second.md', LONGER)
        err = refused(1, 'source', 'pilot', second)
        assert f'- {SHORTER}\n' in err and LONGER not in err, err
        assert h.panel()['source'] == str(first)
        waiting_in(h, 'second.md', LONGER, SHORTER)
        ok('source', 'pilot', second)
        assert h.panel()['source'] == str(second)


def test_a_moved_question_inside_a_longer_one_of_the_next_register_is_listed():
    with home() as h:
        h.open()
        h.ask(name=SHORTER)
        h.ask(name=LONGER)
        first = waiting_in(h, 'first.md', SHORTER, LONGER)
        ok('source', 'pilot', first, '--moved', '--by', 'x')
        second = waiting_in(h, 'second.md', LONGER)
        ok('source', 'pilot', second, '--reason', 'dropped', '--by', 'x')
        page, _ = rendered(h)
        assert SHORTER in page, 'it is nowhere on the page'
        withdrawn = part(page, 'What you already decided').split('Withdrawn, no need of you')[1]
        assert_in_order(withdrawn, SHORTER, f'moved to {first}')
        assert page.count(LONGER) == 1, page.count(LONGER)
        waiting_in(h, 'second.md', LONGER, SHORTER)
        page, _ = rendered(h)
        assert page.count(SHORTER) == 1 and 'Withdrawn, no need of you' not in page


def close_longer(h: Home, state: str) -> None:
    """Close question 1 of the panel, for good."""
    if state == 'answered':
        ok('answer', 'pilot', 1, '--from', h.file('w.txt', 'WORDS'), '--by', 'x')
    else:
        ok('withdraw', 'pilot', 1, '--reason', 'gone', '--by', 'x')


def test_a_question_inside_a_longer_one_already_closed_is_not_moved():
    for state in ('answered', 'withdrawn'):
        with home() as h:
            h.open()
            h.ask(name=LONGER)
            h.ask(name=SHORTER)
            close_longer(h, state)
            before = (h.root / 'pilot/panel.json').read_bytes()
            register = write(h.project / 'r.md', f'## What you already decided\n\n- {LONGER}\n')
            err = refused(1, 'source', 'pilot', register, '--moved', '--by', 'x')
            assert f'- 2. {SHORTER}\n' in err and LONGER not in err, err
            assert (h.root / 'pilot/panel.json').read_bytes() == before
            write(register, f'## Waiting for you\n\n- {SHORTER}\n')
            code, _, err = run('source', 'pilot', register, '--moved', '--by', 'x')
            assert (code, err) == (0, ''), 'the closed one need not be there'


def test_a_moved_question_inside_a_longer_one_already_closed_is_listed():
    for state in ('answered', 'withdrawn'):
        with home() as h:
            h.open()
            h.ask(name=LONGER)
            h.ask(name=SHORTER)
            close_longer(h, state)
            first = waiting_in(h, 'first.md', SHORTER)
            ok('source', 'pilot', first, '--moved', '--by', 'x')
            second = waiting_in(h, 'second.md', LONGER)
            ok('source', 'pilot', second, '--reason', 'dropped', '--by', 'x')
            page, _ = rendered(h)
            assert SHORTER in page, 'it is nowhere on the page'
            decided = part(page, 'What you already decided')
            withdrawn = decided.split('Withdrawn, no need of you')[1]
            assert_in_order(withdrawn, SHORTER, f'moved to {first}')


def test_a_register_is_not_left_for_a_file_without_its_questions():
    with home() as h:
        waiting = '## Waiting for you\n\n- **Q1** Publish the release?\n- Q2 Delete it?\n'
        old = write(h.project / 'old.md', waiting)
        h.open('pilot', '--source', str(old))
        new = write(
            h.project / 'new.md',
            '## Now\n\nQ1 PUBLISH\nthe release?\n\nQ2 Delete it?s Q1 Publish the release notes?\n',
        )
        err = refused(1, 'source', 'pilot', new)
        assert '- Q2 Delete it?\n' in err and 'Q1' not in err and str(old) in err, err
        assert 'source pilot FILE --reason' in err and h.panel()['history'] == [], err
        write(new, waiting.replace('Waiting', 'WAITING'))
        code, _, err = run('source', 'pilot', new)
        assert (code, err) == (0, ''), err
        (left,) = h.panel()['history']
        assert left.pop('at').endswith('Z')
        assert left == {'source': str(old), 'reason': None, 'by': None}, left
        ok('source', 'pilot', new)
        assert len(h.panel()['history']) == 1, 'the same register was not left'
        empty = write(h.project / 'empty.md', '# R\n')
        ok('source', 'pilot', empty, '--reason', 'dropped', '--by', 'x')
        assert h.panel()['history'][1]['reason'] == 'dropped'
        empty.unlink()
        ok('source', 'pilot', old)
        assert h.panel()['source'] == str(old) and len(h.panel()['history']) == 3


def test_a_closed_panel_takes_only_the_new_place_of_its_register():
    reason = ('--reason', 'r', '--by', 'x')
    with home() as h:
        source = write(h.project / 'r.md', '## Now\n\nx\n')
        moved = write(h.project / 'moved.md', '## Now\n\nMOVED\n')
        h.open('pilot', '--source', str(source))
        ok('close', 'pilot')
        for given in ((moved,), ('none',), ('none', *reason), (moved, *reason)):
            assert 'reopen' in refused(1, 'source', 'pilot', *given), given
        source.unlink()
        for given in (('none',), ('none', *reason), (moved, '--moved', '--by', 'x')):
            refused(1, 'source', 'pilot', *given)
        ok('source', 'pilot', moved)
        assert 'MOVED' in written(h) and h.panel()['closed'] and h.panel()['source'] == str(moved)


def test_show_prints_what_it_can_when_the_page_cannot_be_made():
    with home() as h:
        h.open()
        h.ask(name='FIRST?')
        h.ask(name='SECOND?')
        lost = h.root / 'pilot/panel.md'
        lost.unlink()
        code, out, err = run('show', 'pilot')
        assert code == 2 and '1. FIRST?\n2. SECOND?' in out and 'no link' in out, (code, out)
        assert str(lost) in err and 'is lost' in err and 'page pilot' in err, err
        assert 'is lost' in refused(2, 'page', 'pilot')
        write(lost, '')
        ok('page', 'pilot')
        ok('show', 'pilot')
        source = write(h.project / 'r.md', '- FIRST?\n- SECOND?\n')
        ok('source', 'pilot', source, '--moved', '--by', 'x')
        source.unlink()
        code, out, err = run('show', 'pilot')
        assert code == 2 and str(source) in out and 'source pilot FILE' in err, (code, out, err)


def test_a_file_marked_read_only_is_named_so():
    if os.name != 'nt':  # elsewhere the mark does not keep a file from being replaced
        return
    with home() as h:
        h.open()
        question = h.file('q.json', QUESTION)
        started = time.monotonic()
        for name, code in (('panel.json', 2), ('panel.lock', 2), ('index.html', 0)):
            path = h.root / 'pilot' / name
            path.chmod(0o444)
            try:
                found, out, err = run('ask', 'pilot', '--from', question, '--by', 'x')
            finally:
                path.chmod(0o666)
            said = out + err
            assert found == code and str(path) in said and 'read-only' in said, (name, said)
            assert 'take the mark off' in said and 'another program' not in said, said
            assert 'panel.root' not in said, said
        assert time.monotonic() - started < panel.WAIT_S, 'it waited for nobody'
        assert 'page pilot' in out and 'recorded question 1' in out, out


def test_covering_adds_the_panels_that_hold_a_question_of_the_session():
    with home() as h:
        h.open('far', folder=h.tmp / 'far')
        h.open('near')
        os.environ['CLAUDE_CODE_SESSION_ID'] = 'a'
        h.ask('far')
        for session, names in (('a', ['far', 'near']), ('b', ['near']), (None, ['near'])):
            found = panel.covering(h.project, h.settings(), session=session)
            assert [each['name'] for each in found] == names, (session, found)
            assert [each['name'] for each in found if 'elsewhere' in each] == names[:-1], found


def test_a_register_in_a_worktree_is_recorded_by_its_place_in_the_main_checkout():
    with home() as h:
        main, linked = linked_worktree(h)
        kept = write(main / 'docs/r.md', '## Now\n\nIN-MAIN\n')
        write(linked / 'docs/r.md', '## Now\n\nIN-THE-WORKTREE\n')
        only = write(linked / 'only.md', '## Now\n\nONLY-THERE\n')
        args = ('open', 'pilot', '--title', 'T', '--folder', linked)
        code, out, err = run(*args, '--source', linked / 'docs/r.md')
        assert (code, err) == (0, '') and str(kept) in out.splitlines()[0], (code, out, err)
        assert h.panel()['source'] == str(kept) and 'IN-MAIN' in written(h)
        code, out, err = run('source', 'pilot', only)
        assert code == 0 and str(only) in out.splitlines()[0], (code, out, err)
        assert str(only) in err and 'worktree' in err, err
        assert h.panel()['source'] == str(only)
        code, out, err = run('source', 'pilot', linked / 'docs/r.md')
        assert code == 0 and str(kept) in out.splitlines()[0], (code, out, err)
        assert 'worktree' not in err and 'known to wait' in err, err
        assert h.panel()['source'] == str(kept)
        assert str(only) in run('open', 'b', *args[2:], '--also', '--source', only)[2]


def test_a_refused_move_says_that_the_file_read_is_the_one_of_the_main_checkout():
    said = 'its place in the main checkout, not in the worktree'
    with home() as h:
        main, linked = linked_worktree(h)
        h.open()
        h.ask(name='ONE?')
        kept = write(main / 'docs/r.md', '## Now\n\nR-NOW\n')
        copy = write(linked / 'docs/r.md', '## Waiting for you\n\n- ONE?\n')
        err = refused(1, 'source', 'pilot', copy, '--moved', '--by', 'x')
        assert '- 1. ONE?\n' in err and f'{kept} ({said})' in err, err
        err = refused(1, 'source', 'pilot', kept, '--moved', '--by', 'x')
        assert str(kept) in err and 'worktree' not in err, err


def test_a_register_that_is_gone_names_the_command_that_points_to_its_new_place():
    with home() as h:
        source = write(h.project / 'r.md', '## Now\n\nx\n')
        h.open('pilot', '--source', str(source))
        source.unlink()
        for args in (('show', 'pilot'), ('page', 'pilot'), ('source', 'pilot', 'none')):
            code, _, err = run(*args)
            assert code == 2 and str(source) in err and 'source pilot FILE' in err, (args, err)
        assert '--reason' in err, err
        out = ok('close', 'pilot')
        assert str(source) in out and 'source pilot FILE' in out, out
        source.write_bytes(b'\xff\xfe')
        assert 'source pilot FILE' in refused(2, 'page', 'pilot')
        ok('reopen', 'pilot', '--reason', 'r', '--by', 'x')
        ok('source', 'pilot', write(h.project / 'moved.md', '## Now\n\nMOVED\n'))
        assert 'MOVED' in written(h)


def leaving(h: Home, waiting: str) -> list[str]:
    """What `source NAME none` names of a register with this in the part that waits."""
    register = (
        f'# R\n\n## Now\n\n- running\n\n<!-- k:section waiting -->\n## En attente\n\n{waiting}'
    )
    source = write(h.project / 'r.md', f'{register}\n\n## Glossary\n\n### word\n')
    ok('source', 'pilot', source)
    code, _, err = run('source', 'pilot', 'none')
    assert h.panel()['source'] == (None if code == 0 else str(source))
    assert code in (0, 1) and (code == 0 or str(source) in err), (code, err)
    return [line.removeprefix('- ') for line in err.splitlines() if line.startswith('- ')]


def test_a_register_with_a_question_in_the_part_that_waits_is_not_left():
    with home() as h:
        h.open()
        for waiting, named in (
            (
                '### A-D1: one?\n\ntext\n\n- a\n\n#### x\n\n### A-D2: **two**?\n',
                ['A-D1: one?', 'A-D2: two?'],
            ),
            (
                '- **Q7** One?\n  - inner\n    more\n\n  - inner b\n- Q8\n  goes on\n',
                ['Q7 One?', 'Q8'],
            ),
            ('1. One?\n   - a\n2. Two?\n', ['One?', 'Two?']),
            (
                '| Code | Ask |\n|---|---|\n| Q1 | One? |\n| Q2 | Two? |\n',
                ['Q1 | One?', 'Q2 | Two?'],
            ),
            ('Shall we go on?\nIt matters.\n\nMore of it.\n', ['Shall we go on?']),
            ('Also this.\n\n- Q7\n\nAnd that.\n', ['Also this.', 'Q7']),
            ('- before\n\n### Q1\n\n- a\n', ['before', 'Q1']),
            # a heading over questions only groups them
            (
                '### Also open\n\n- PARSE-D5 \u2014 Target: asked today.\n- D6: name\n- other\n',
                ['PARSE-D5 \u2014 Target: asked today.', 'D6: name'],
            ),
            (
                '### Release\n\n- Publish it today?\n  - Options: now or later?\n- **Drop it?**\n',
                ['Publish it today?', 'Drop it?'],
            ),
            ('### Release\n\n- [A-D1](a.md)\n  Drop it?\n', ['[A-D1](a.md)']),
            # one with a code or a question mark is a question, whatever its items say
            (
                '### A-D1 \u2014 Drop it\n\n- Options: now or later?\n- A-S2 waits for it.\n',
                ['A-D1 \u2014 Drop it'],
            ),
            ('### Drop it?\n\n- Options: now or later?\n', ['Drop it?']),
            ('### Drop the table\n\n- Options: now or later.\n', ['Drop the table']),
            ('### Drop the table\n\n- Q1 budget\n- 2026-12-01: asked\n', ['Drop the table']),
            # in a doubt both are named
            (
                '### Drop the table\n\n- Today? I recommend yes.\n- Options: a or b.\n',
                ['Drop the table', 'Today? I recommend yes.'],
            ),
            (
                'Go on with it?\n\n- Options: a or b.\n\nDrop the table?\nIt is old.\n\nMore.\n',
                ['Go on with it?', 'Drop the table?'],
            ),
            (
                '### Release\n\nPublish it today?\n\nIt waits.\n',
                ['Release', 'Publish it today?'],
            ),
            ('```\n### not a heading\n```\n', ['### not a heading']),
            ('- Q7\n\n---\n', ['Q7']),
            ('Nada espera por voc\u00ea.\n\n---\n', []),
            ('#### Deep?\n', ['#### Deep?']),
            ('Nothing is waiting for you.\n\nBut this?\n', ['But this?']),
            ('Nothing is waiting for you.\n', []),
            ('*Nada espera por voc\u00ea.*\n', []),
            ('- Nothing is waiting for you.\n', []),
            ('| Code | Ask |\n|---|---|\n', []),
            ('', []),
        ):
            assert leaving(h, waiting) == named, waiting


def test_a_register_is_not_left_for_one_without_an_item_of_a_group():
    before = '### Release\n\n- Publish it today?\n- Drop the bucket?\n'
    for after, code in (
        (before, 0),
        ('### Release\n\n- Publish it today?\n', 1),
        ('- `Publish` it today?\n\nDrop *the* bucket?\n', 0),
    ):
        with home() as h:
            old, new = (
                write(h.project / name, f'# R\n\n## Waiting for you\n\n{text}')
                for name, text in (('old.md', before), ('new.md', after))
            )
            h.open('pilot', '--source', str(old))
            given, _, err = run('source', 'pilot', new)
            assert given == code and ('- Drop the bucket?\n' in err) == bool(code), (after, err)


def test_the_words_of_a_question_are_those_that_the_reader_sees():
    plain = "Delete the old-cache of the client's PR 12?"
    for written in (
        "Delete the `old-cache` of the client's PR 12?",
        "Delete the old-cache of the client's [PR 12](https://a.example/12)?",
        "Delete the *old-cache* of the client's _PR 12_?",
        'Delete the old-cache of the client\u2019s PR 12?',
        'Delete the old\u2011cache, of the client\u2019s PR #12\u2026?',
        f'\u201c{plain}\u201d',
        f'[{plain}](https://a.example/12)',
        f'\u2753 _{plain}_',
    ):
        for first, second in ((plain, written), (written, plain)):
            with home() as h:
                h.open()
                h.ask(name=first)
                given = h.file('q.json', {**QUESTION, 'name': second})
                code, _, err = run('ask', 'pilot', '--from', given, '--by', 's')
                assert code == 1 and '1' in err, (first, second, code, err)
                register = write(h.project / 'r.md', f'# R\n\n## Waiting for you\n\n- {second}\n')
                code, _, err = run('source', 'pilot', register, '--moved', '--by', 's')
                assert (code, err) == (0, ''), (first, second, err)
    with home() as h:  # two addresses are two questions
        h.open()
        link = 'Merge [the change](https://a.example/{})?'
        h.ask(name=link.format(12))
        h.ask(name=link.format(13))
        assert '1' in refused(
            1,
            'ask',
            'pilot',
            '--from',
            h.file('q.json', {**QUESTION, 'name': 'Merge the change?'}),
            '--by',
            's',
        )
        register = write(h.project / 'r.md', f'# R\n\n- {link.format(13)} Yes.\n')
        err = refused(1, 'source', 'pilot', register, '--moved', '--by', 's')
        assert f'- 1. {link.format(12)}\n' in err and link.format(13) not in err, err
    with home() as h:  # a mark inside a word is text
        h.open()
        h.ask(name='Delete old_cache?')
        h.ask(name='Delete oldcache?')


def test_every_part_that_waits_is_read_and_one_known_by_its_title_too():
    with home() as h:
        text = (
            '## Esperam por voc\u00ea (2)\n\n- Q1\n\n## Now\n\n- x\n\n## Waiting for you\n\n- Q2\n'
        )
        source = write(h.project / 'r.md', text)
        h.open('pilot', '--source', str(source))
        err = refused(1, 'source', 'pilot', 'none')
        assert '- Q1\n- Q2\n' in err and '- x' not in err, err


def test_leaving_a_register_whose_waiting_part_is_not_found_says_so():
    with home() as h:
        source = write(h.project / 'r.md', '## Open points\n\n- Q1\n\n## Now\n\nx\n')
        h.open('pilot', '--source', str(source))
        code, _, err = run('source', 'pilot', 'none')
        assert code == 0 and 'Open points' in err and 'Now' not in err, (code, err)
        for text, said in (
            ('# R\n\n### Ship it?\n\nShould I?\n', True),
            ('# R\n\n- D1: ship it?\n\n## Glossary\n\n- x: y\n', True),
            ('## Now\n\nx\n', True),
            ('# R\n\n', False),
            ('', False),
            ('## Waiting for you\n\nNothing is waiting for you.\n', False),
        ):
            ok('source', 'pilot', write(source, text))
            code, _, err = run('source', 'pilot', 'none')
            assert code == 0 and ('known to wait' in err) == said, (text, err)


def test_a_register_is_left_with_a_reason_and_the_panel_keeps_it():
    with home() as h:
        source = write(h.project / 'r.md', '## Waiting for you\n\n- Q1\n')
        h.open('pilot', '--source', str(source))
        by = ('--by', 'x')
        refused(2, 'source', 'pilot', 'none', '--reason', 'r')
        refused(2, 'source', 'pilot', 'none', *by)
        refused(2, 'source', 'pilot', 'none', '--reason', ' ', *by)
        refused(2, 'source', 'pilot', source, '--reason', 'r', *by)
        assert h.panel()['source'] == str(source) and h.panel()['history'] == []
        source.unlink()
        ok('source', 'pilot', 'none', '--reason', 'the register was dropped', *by)
        found = h.panel()
        (left,) = found['history']
        assert found['source'] is None and left.pop('at').endswith('Z')
        assert left == {'source': str(source), 'reason': 'the register was dropped', 'by': 'x'}


def test_the_identifier_is_of_the_content_and_not_of_the_time():
    with home() as h:
        h.open()
        page, first = rendered(h)
        time.sleep(0.02)
        later, second = rendered(h)
        assert first == second and page != later
        h.ask()
        assert rendered(h)[1] != first


def state(h: Home) -> str:
    return ok('show', 'pilot').splitlines()[-1]


def test_sent_records_the_page_and_show_says_when_it_is_behind():
    with home() as h:
        h.open()
        _, old = rendered(h)
        link = 'https://example.com/p/1'
        ok('sent', 'pilot', old, link)
        recorded = h.panel()
        assert (recorded['link'], recorded['sent']['id']) == (link, old)
        assert recorded['sent']['link'] == link and recorded['sent']['at'].endswith('Z')
        assert state(h) == 'up to date'
        assert ok('show', 'pilot').splitlines()[2] == link
        h.ask()
        assert state(h) == 'behind'
        _, new = rendered(h)
        ok('sent', 'pilot', old, link)
        assert state(h) == 'behind'
        ok('sent', 'pilot', new, link)
        assert state(h) == 'up to date'
        sections(h, 'changed')
        assert state(h) == 'behind'


def test_sent_refuses_a_link_that_is_not_https():
    with home() as h:
        h.open()
        _, identifier = rendered(h)
        for link in ('http://example.com', 'file:///tmp/x', 'https://', 'https://a b', 'x'):
            refused(2, 'sent', 'pilot', identifier, link)
        for bad in ('123', 'G' * 12, identifier + '0'):
            refused(2, 'sent', 'pilot', bad, 'https://example.com')
        assert h.panel()['sent'] is None


def test_page_says_to_send_it_when_the_settings_allow_sending():
    with home() as h:
        h.open()
        assert 'sent' not in ok('page', 'pilot').replace(str(h.tmp), '')
        h.configure(root=h.root, link=True)
        out = ok('page', 'pilot')
        assert 'send' in out and 'sent pilot' in out, out
        identifier = out.split(' id ', 1)[1].split()[0]
        ok('sent', 'pilot', identifier, 'https://example.com/p/1')
        assert 'https://example.com/p/1' in ok('page', 'pilot')


def test_a_page_older_than_a_day_says_its_age():
    with home() as h:
        h.open()
        h.open('piloto', '--lang', 'pt', folder=h.tmp / 'far')
        page, _ = rendered(h)
        portuguese, _ = rendered(h, 'piloto')
        assert 'data-days="{n} days old, it may be behind"' in page
        assert 'pode estar atrasada' in portuguese and '<html lang="pt">' in portuguese
        assert 'Esperam por voc\u00ea' in portuguese
        stamp = page.split('datetime="', 1)[1].split('"', 1)[0]
        assert stamp.endswith('Z') and stamp[:4].isdigit()
        script = page.split('<script>', 1)[1].split('</script>', 1)[0]
        assert 'h>24' in script and 'insertAdjacentText' in script
        node = shutil.which('node')
        if node:
            added = [age_line(node, script, hours) for hours in (23, 30, 80)]
            assert added == ['', ' (30 HOURS)', ' (3 DAYS)'], added


def age_line(node: str, script: str, hours: int) -> str:
    """What the page's script adds beside the date of a page `hours` old."""
    fake = (
        "let added='';const t={dataset:{hours:'{n} HOURS',days:'{n} DAYS'},"
        f'getAttribute:()=>new Date(Date.now()-{hours}*36e5-6e4).toISOString(),'
        'insertAdjacentText:(where,text)=>{added+=text}};'
        'const document={getElementById:()=>t};'
    )
    done = subprocess.run(  # noqa: S603 - fixed argv, no shell
        [node, '-e', f'{fake}{script};process.stdout.write(added)'],
        capture_output=True,
        encoding='utf-8',
        timeout=60,
        check=True,
    )
    return done.stdout


def test_output_is_utf8_whatever_the_console_code_page():
    with home() as h:
        title = 'Vers\u00e3o \u2192 nova'
        ok('open', 'pilot', '--title', title, '--folder', h.project)
        done = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, '-B', str(SCRIPTS / 'panel.py'), 'show'],
            capture_output=True,
            env={**os.environ, 'PYTHONIOENCODING': 'cp1252', 'PYTHONUTF8': '0'},
            timeout=60,
            check=False,
        )
        assert done.returncode == 0, done.stderr
        assert title in done.stdout.decode('utf-8')


# ---------------------------------------------------------------- refused inputs and states


def test_every_command_says_what_is_wrong_with_the_settings_file():
    with home() as h:
        h.open()
        settings = h.tmp / '.claude/reader-reports.json'
        for content, named in (
            (settings.read_text(encoding='utf-8')[:-1] + ',}', 'is not JSON'),
            ('{"panel": {"rot": "x"}}', 'panel.rot'),
        ):
            write(settings, content)
            code, _, err = run('show')
            assert code == 0 and named in err and str(settings) in err, (code, err)


def test_a_panel_json_with_a_wrong_value_is_refused_by_every_command():
    def entry(data):
        return data['questions'][0]

    def answered(data, **over):
        entry(data).update(state='answered', answer='yes', closed_at='2026-12-27T00:00:00Z')
        entry(data).update(over)

    edits = {
        'state': lambda d: entry(d).update(state='Open'),
        'n-text': lambda d: entry(d).update(n='1'),
        'n-twice': lambda d: d['questions'].append(dict(entry(d))),
        'at': lambda d: entry(d).update(at=5),
        'closed-at': lambda d: answered(d, closed_at=None),
        'answer': lambda d: answered(d, answer=None),
        'history': lambda d: entry(d).update(history=None),
        'undone': lambda d: entry(d).update(history=[{'state': 'answered'}]),
        'no-name': lambda d: entry(d)['question'].pop('name'),
        'folder': lambda d: d.update(folders=['a\0b']),
        'title': lambda d: d.update(title=3),
        'closed': lambda d: d.update(closed=True),
        'panel history': lambda d: d.update(history=None),
        'session': lambda d: d['questions'][0].update(session=7),
        'moved': lambda d: entry(d).pop('moved'),
        'moved-type': lambda d: entry(d).update(moved=3),
        'moved-open': lambda d: entry(d).update(moved='r.md'),
        'sent': lambda d: d.update(sent={}),
        'surrogate': lambda d: d.update(title='\ud800'),
    }
    with home() as h:
        h.open()
        h.ask()
        path = h.root / 'pilot/panel.json'
        good = h.panel()
        question, words = h.file('q.json', QUESTION), h.file('w.txt', 'yes')
        commands = (
            ('show', 'pilot'),
            ('page', 'pilot'),
            ('close', 'pilot'),
            ('ask', 'pilot', '--from', question, '--by', 'x'),
            ('answer', 'pilot', 1, '--from', words, '--by', 'x'),
            ('withdraw', 'pilot', 1, '--reason', 'r', '--by', 'x'),
            ('reopen', 'pilot', 1, '--reason', 'r', '--by', 'x'),
            ('sent', 'pilot', '0' * 12, 'https://example.com'),
            ('source', 'pilot', 'none'),
        )
        for name, edit in edits.items():
            data = json.loads(json.dumps(good))
            edit(data)
            path.write_text(json.dumps(data), encoding='utf-8')
            before = path.read_bytes()
            for command in commands:
                assert str(path) in refused(2, *command), (name, command)
            assert path.read_bytes() == before, name
            assert panel.unreadable(h.settings()) == [str(path)], name


def test_a_replace_that_is_never_allowed_fails_and_keeps_the_old_file():
    def fail(target):
        raise PermissionError(13, 'in use')

    with home() as h:
        h.open()
        before = (h.root / 'pilot/panel.json').read_bytes()
        wait, panel.WAIT_S = panel.WAIT_S, 0.2
        try:
            with replacing(fail):
                err = refused(2, 'close', 'pilot')
                assert 'panel.json' in err and 'run the command again' in err, err
                assert 'panel.root' not in err and 'free space' not in err, err
        finally:
            panel.WAIT_S = wait
        assert (h.root / 'pilot/panel.json').read_bytes() == before


def test_covering_waits_once_for_all_the_files_that_are_held():
    real = Path.read_text

    def held(path, *args, **kwargs):
        if path.name == 'panel.json':
            raise PermissionError(13, 'in use')
        return real(path, *args, **kwargs)

    with home() as h:
        for number in range(4):
            h.open(f'p{number}', folder=h.tmp / f'f{number}')
        settings = h.settings()
        Path.read_text = held
        try:
            start = time.monotonic()
            assert panel.covering(h.tmp / 'f0', settings) == []
            assert time.monotonic() - start < 2.5
        finally:
            Path.read_text = real


def test_a_panel_with_an_impossible_folder_hides_no_other():
    with home() as h:
        h.open()
        h.open('bad', folder=h.tmp / 'far')
        data = h.panel('bad')
        data['folders'] = ['a\0b']
        write(h.root / 'bad/panel.json', json.dumps(data))
        assert names(h, h.project) == ['pilot']
        assert panel.unreadable(h.settings()) == [str(h.root / 'bad/panel.json')]


def test_open_names_the_panels_it_could_not_read():
    with home() as h:
        h.open()
        path = write(h.root / 'pilot/panel.json', '{')
        code, out, err = run('open', 'again', '--title', 'T', '--folder', h.project)
        assert code == 0 and str(path) in err and 'open again' in out, (code, out, err)


def test_open_refuses_a_source_that_is_not_there_and_an_empty_folder():
    with home() as h:
        gone = h.tmp / 'gone.md'
        args = ('open', 'pilot', '--title', 'T', '--folder', h.project)
        assert str(gone) in refused(2, *args, '--source', gone)
        assert '--folder' in refused(2, 'open', 'pilot', '--title', 'T', '--folder', '')
        assert not (h.root / 'pilot').exists()


def test_an_option_labelled_none_is_a_bad_input():
    with home() as h:
        h.open()
        options = [{'label': 'none', 'text': 'do nothing'}, {'label': 'b', 'text': 'B'}]
        over = {**QUESTION, 'options': options}
        over['recommendation'] = {'option': 'none', 'reason': 'cheap'}
        path = h.file('q.json', over)
        assert 'none' in refused(2, 'ask', 'pilot', '--from', path, '--by', 'x')


def test_closing_and_reopening_print_the_name_of_the_question():
    with home() as h:
        h.open()
        h.ask()
        words = h.file('w.txt', 'keep')
        for args in (
            ('answer', 'pilot', 1, '--from', words, '--by', 'x'),
            ('reopen', 'pilot', 1, '--reason', 'r', '--by', 'x'),
            ('withdraw', 'pilot', 1, '--reason', 'r', '--by', 'x'),
        ):
            out = ok(*args)
            assert QUESTION['name'] in out.splitlines()[0], out


def test_a_file_is_on_the_disk_before_it_replaces_the_old_one():
    seen = []
    real = os.fsync

    def synced(descriptor):
        seen.append('fsync')
        real(descriptor)

    with home() as h:
        h.open()
        os.fsync = synced
        try:
            with replacing(lambda target: seen.append('replace')):
                ok('close', 'pilot')
        finally:
            os.fsync = real
        assert seen == ['fsync', 'replace'] * 2, seen


def test_a_fence_opens_and_closes_as_in_the_reading_of_a_message():
    with home() as h:
        register = (
            '## Waiting\n\n```keel show Q7``` prints it\n\n## Now\n\n'
            '````\n```\n## inside\n```\n````\n\n## Glossary\n\ny\n'
        )
        h.open('pilot', '--source', str(write(h.project / 'r.md', register)))
        page, _ = rendered(h)
        assert_in_order(page, '>Waiting</h2>', '>Now</h2>', '>Glossary</h2>')
        assert '>inside</h2>' not in page and '## inside' in page


# ---------------------------------------------------------------- the reader's clock and words


def local(stamp: str, form: str) -> str:
    return datetime.fromisoformat(stamp.replace('Z', '+00:00')).astimezone().strftime(form)


def test_the_page_shows_dates_and_times_in_the_zone_of_the_machine():
    with home() as h:
        h.open()
        h.open('piloto', '--lang', 'pt', folder=h.tmp / 'far')
        for name in ('pilot', 'piloto'):
            h.ask(name)
            h.ask(name, name='Another?')
            data = h.panel(name)
            late = '2026-12-28T01:30:00.000Z'
            data['questions'][0]['at'] = late
            data['questions'][1].update(state='answered', answer='yes', closed_at=late)
            write(h.root / name / 'panel.json', json.dumps(data))
        for name, day, moment in (
            ('pilot', '%Y-%m-%d', '%Y-%m-%d %H:%M'),
            ('piloto', '%d/%m/%Y', '%d/%m/%Y, %H:%M'),
        ):
            page, _ = rendered(h, name)
            date = local(late, day)
            assert f' {date}.</span>' in page and f'({date})' in page, (name, date)
            stamp, shown = page.split('datetime="', 1)[1].split('</time>', 1)[0].split('"', 1)
            assert stamp.endswith('Z') and shown.endswith(f'>{local(stamp, moment)}'), shown


def test_headings_have_room_and_the_menu_holds_no_link_of_a_heading():
    with home() as h:
        h.open()
        write(
            h.root / 'pilot/panel.md',
            'intro\n```\n# keep me\n```\n\n## [Under](https://example.com/) way\n\nz\n',
        )
        page, _ = rendered(h)
        menu = page.split('<nav>', 1)[1].split('</nav>', 1)[0]
        assert '>Under way</a>' in menu and menu.count('<a ') == menu.count('href="#'), menu
        assert '<a href="https://example.com/">Under</a> way</h2>' in page
        assert '# keep me' in page
        assert 'ul+h3{margin-top:' in page and 'nav{margin-bottom:' in page


# ---------------------------------------------------------------- what followed a question


def md(h: Home, *sections: tuple[str, str]) -> None:
    write(h.root / 'pilot/panel.md', ''.join(f'## {head}\n\n{body}\n\n' for head, body in sections))


def part(page: str, heading: str) -> str:
    """What the page shows under the one level-2 heading with this text."""
    assert page.count(f'>{heading}</h2>') == 1, (heading, page.count(f'>{heading}</h2>'))
    return page.split(f'>{heading}</h2>', 1)[1].split('<h2 ', 1)[0].split('<script>', 1)[0]


def two_questions(h: Home) -> None:
    """Question 1 answered, question 2 open."""
    h.open()
    h.ask(name='FIRST?')
    h.ask(name='SECOND?')
    ok('answer', 'pilot', 1, '--from', h.file('w.txt', 'WORDS'), '--by', 'x')


def test_each_part_has_one_heading_without_a_source():
    with home() as h:
        two_questions(h)
        md(
            h,
            ('What it is', 'ABOUT'),
            ('Esperam por voc\u00ea', 'ALSO-WAITING'),
            ('Under way', 'RUNNING'),
            ('What you already decided', 'ALSO-DECIDED'),
            ('Glossary', 'WORDS-USED'),
        )
        page, _ = rendered(h)
        assert_in_order(part(page, 'Waiting for you'), 'SECOND?', 'ALSO-WAITING')
        assert_in_order(part(page, 'What you already decided'), 'FIRST?', 'ALSO-DECIDED')
        assert '>Esperam por voc\u00ea</h2>' not in page
        assert page.count('href="#') == len(page.split('<h2 ')) - 1
        assert_in_order(page, 'ABOUT', 'SECOND?', 'RUNNING', 'FIRST?', 'WORDS-USED')
        ok('withdraw', 'pilot', 2, '--reason', 'gone', '--by', 'x')
        page, _ = rendered(h)
        waiting = part(page, 'Waiting for you')
        assert 'ALSO-WAITING' in waiting and 'Nothing is waiting' not in waiting


def test_each_part_has_one_heading_with_a_source():
    with home() as h:
        two_questions(h)
        ok('withdraw', 'pilot', 2, '--reason', 'moved', '--by', 'x')
        register = (
            '<!-- keel:section waiting -->\n## En attente\n\nR-WAITING\n\n'
            '## O que voc\u00ea j\u00e1 decidiu\n\nR-DECIDED\n\n'
            '## Agora\n\nR-NOW\n\n## Glossary\n\nR-LEGEND\n'
        )
        ok('source', 'pilot', write(h.project / 'r.md', register))
        md(
            h,
            ('What it is', 'ABOUT'),
            ('Under way', 'RUNNING'),
            ('What changed', 'CHANGED'),
            ('Gloss\u00e1rio', 'WORDS-USED'),
            ('Waiting for you', 'ALSO-WAITING'),
            ('What you already decided', 'ALSO-DECIDED'),
        )
        page, _ = rendered(h)
        assert_in_order(part(page, 'En attente'), 'R-WAITING', 'ALSO-WAITING')
        decided = part(page, 'O que voc\u00ea j\u00e1 decidiu')
        assert_in_order(decided, 'R-DECIDED', 'FIRST?', 'WORDS', 'moved', 'ALSO-DECIDED')
        assert_in_order(part(page, 'Agora'), 'R-NOW', 'RUNNING')
        assert_in_order(part(page, 'Glossary'), 'R-LEGEND', 'WORDS-USED')
        for gone in ('Under way', 'What you already decided', 'Gloss\u00e1rio', 'Waiting for you'):
            assert f'>{gone}</h2>' not in page, gone
        assert_in_order(page, 'ABOUT', 'R-WAITING', 'R-LEGEND', 'CHANGED')


def test_a_part_only_panel_md_has_keeps_its_own_heading_beside_a_source():
    with home() as h:
        h.open('pilot', '--source', str(write(h.project / 'r.md', '## Now\n\nR-NOW\n')))
        md(h, ('What it is', 'ABOUT'), ('Esperam por voc\u00ea', '- 4: STAYS'))
        page, _ = rendered(h)
        assert '<li>4: STAYS</li>' in part(page, 'Esperam por voc\u00ea')
        assert_in_order(page, 'ABOUT', 'STAYS', 'R-NOW')


def test_an_item_that_names_a_question_goes_with_it_without_a_source():
    with home() as h:
        two_questions(h)
        md(
            h,
            (
                'Waiting for you',
                '- 2: ANSWER-IN-THE-CHAT\n  - ITS-OWN-LINE\n- 1: NOT-WAITING\n- 22: NO-SUCH',
            ),
            (
                'What you already decided',
                '- **1**: CARRIED-OUT `18:06`;\n  to be installed\n- 2: NOT-DECIDED',
            ),
        )
        page, _ = rendered(h)
        card = page.split('<section class="ask">', 1)[1].split('</section>', 1)[0]
        assert '<li>ANSWER-IN-THE-CHAT<ul><li>ITS-OWN-LINE</li></ul></li></ul>' in card, card
        row = '<li>CARRIED-OUT <code>18:06</code>; to be installed</li></ul></li>'
        assert row in part(page, 'What you already decided'), page[page.find('CARRIED') - 200 :]
        for stays, heading in (
            ('<li>1: NOT-WAITING</li>', 'Waiting for you'),
            ('<li>22: NO-SUCH</li>', 'Waiting for you'),
            ('<li>2: NOT-DECIDED</li>', 'What you already decided'),
        ):
            assert stays in part(page, heading), stays
        assert page.count('ANSWER-IN-THE-CHAT') == 1 == page.count('CARRIED-OUT')


CODED = """## Esperam por voc\u00ea

- **PARSE-D31** Outra pergunta?
- **PARSE-D3** Trocar o formato?
  - Recomendo: manter.
      - um terceiro n\u00edvel
- 2026-12-27 \u2014 `PARSE-D5`: Apagar a fila?

### PARSE-D7 \u00b7 Com bloco

Texto do bloco.

- um item do bloco

#### Detalhe

### PARSE-D8

fim

## O que voc\u00ea j\u00e1 decidiu

- 27/12, PARSE-D2: manter.
"""


def test_an_item_that_names_a_code_goes_with_it_in_a_source():
    with home() as h:
        h.open('pilot', '--lang', 'pt', '--source', str(write(h.project / 'r.md', CODED)))
        md(
            h,
            (
                'Esperam por voc\u00ea',
                '- PARSE-D3: NOTE-THREE\n- PARSE-D5: NOTE-FIVE\n\n'
                '- PARSE-D7: NOTE-SEVEN\n  - UNDER-SEVEN\n- PARSE-D2: NOT-HERE\n'
                '- PARSE-D: NOT-WHOLE',
            ),
            ('O que voc\u00ea j\u00e1 decidiu', '- PARSE-D2: FEITA; a instalar'),
        )
        page, _ = rendered(h)
        waiting = part(page, 'Esperam por voc\u00ea')
        for shown in (
            '<li><strong>PARSE-D31</strong> Outra pergunta?</li>',
            '<strong>PARSE-D3</strong> Trocar o formato?<ul><li>Recomendo: manter.</li>'
            '<li>NOTE-THREE</li></ul></li>',
            '<code>PARSE-D5</code>: Apagar a fila?<ul><li>NOTE-FIVE</li></ul></li>',
            '<h4',
            '<ul><li>NOTE-SEVEN<ul><li>UNDER-SEVEN</li></ul></li></ul>\n<h3>PARSE-D8</h3>',
            '<li>PARSE-D2: NOT-HERE</li>',
            '<li>PARSE-D: NOT-WHOLE</li>',
        ):
            if shown != '<h4':
                assert shown in waiting, (shown, waiting)
        assert_in_order(waiting, 'um item do bloco', '#### Detalhe', 'NOTE-SEVEN', 'PARSE-D8')
        decided = part(page, 'O que voc\u00ea j\u00e1 decidiu')
        assert '27/12, PARSE-D2: manter.<ul><li>FEITA; a instalar</li></ul></li>' in decided


def test_a_number_names_an_answer_recorded_before_the_register():
    with home() as h:
        two_questions(h)
        ok('withdraw', 'pilot', 2, '--reason', 'moved', '--by', 'x')
        ok('source', 'pilot', write(h.project / 'r.md', '## Now\n\nR-NOW\n'))
        md(h, ('What you already decided', '- 1: INSTALLED'))
        page, _ = rendered(h)
        assert '<ul><li>INSTALLED</li></ul></li>' in part(page, 'What you already decided')
        assert '1: INSTALLED' not in page


def test_a_number_alone_is_never_that_of_a_line_of_the_register():
    register = (
        '## Decided\n\n- 1 machine was bought\n- 2 machines were rented\n\n### 2 machines\n\nR\n'
    )
    with home() as h:
        two_questions(h)
        ok('withdraw', 'pilot', 2, '--reason', 'moved', '--by', 'x')
        ok(
            'source',
            'pilot',
            write(h.project / 'r.md', '<!-- keel:section decided -->\n' + register),
        )
        md(h, ('What you already decided', '- 1: INSTALLED\n- 2: MOVED\n- 3: NO-SUCH'))
        page, _ = rendered(h)
        decided = part(page, 'Decided')
        assert '<li>1 machine was bought</li>' in decided, decided
        assert '<li>2 machines were rented</li>' in decided, decided
        assert_in_order(decided, 'FIRST?', '<li>INSTALLED</li>')
        assert_in_order(decided, 'SECOND?', '<li>MOVED</li>')
        assert '<li>3: NO-SUCH</li>' in decided, decided


def test_an_unknown_mark_joins_nothing():
    with home() as h:
        source = write(h.project / 'r.md', '<!-- keel:section later -->\n## Theirs\n\nR-LATER\n')
        h.open('pilot', '--source', str(source))
        md(h, ('What it is', 'ABOUT'), ('Mine', 'M'))
        write(
            h.root / 'pilot/panel.md',
            '## What it is\n\nABOUT\n\n<!-- x:section later -->\n## Mine\n\nMINE-TEXT\n',
        )
        page, _ = rendered(h)
        assert 'MINE-TEXT' in part(page, 'Mine') and 'MINE-TEXT' not in part(page, 'Theirs')


# ---------------------------------------------------------------- help


def test_the_help_names_every_command_and_what_they_share():
    code, out, _ = run('--help')
    assert code == 0
    usage = out.split('\n\n')[2 if out.startswith('usage') else 1]
    commands = next(
        action.choices for action in panel._parser()._actions if hasattr(action.choices, 'keys')
    )
    for name in commands:
        assert f'panel.py {name}' in usage, (name, usage)
    said = ' '.join(out.split())
    for needed in ('folder NAME add|remove DIR [--also]', 'reopen NAME [N]', 'the exit is 0'):
        assert needed in said, needed


# ---------------------------------------------------------------- the settings page


def leaves(tree: dict, prefix: str = '') -> dict:
    found = {}
    for key, value in tree.items():
        if isinstance(value, dict):
            found.update(leaves(value, f'{prefix}{key}.'))
        else:
            found[prefix + key] = value
    return found


def test_the_settings_page_states_every_key_and_its_default():
    text = (SKILL / 'references/settings.md').read_text(encoding='utf-8')
    rows = [line.split('|')[1:3] for line in text.splitlines() if line.startswith('| `')]
    stated = {key.strip().strip('`'): value.strip() for key, value in rows}
    with home() as h:
        (h.tmp / '.claude/reader-reports.json').unlink()
        defaults = leaves(rf.load_settings(h.project)[0])
        del defaults['style_selected']
        assert set(stated) == set(defaults), set(stated) ^ set(defaults)
        root = stated.pop('panel.root')
        assert '$XDG_DATA_HOME/session-workflow/panels' in root
        fallback = root.split('`')[3]
        assert Path(os.path.expanduser(fallback)) == Path(defaults.pop('panel.root'))
        assert {key: json.loads(value.strip('`')) for key, value in stated.items()} == defaults
        example = text.split('```json\n', 1)[1].split('```', 1)[0]
        write(h.tmp / '.claude/reader-reports.json', example)
        assert rf.load_settings(h.project)[1] == []


if __name__ == '__main__':
    cases = [value for name, value in list(globals().items()) if name.startswith('test_')]
    for case in cases:
        case()
    print(f'ok: {len(cases)} panel cases')
