"""Tests of `panel.py session-start`: what a session is told of the settings and the panels.

The harness runs it as a SessionStart hook, so every case starts a process with a JSON payload
on stdin, in a temporary home.

Stdlib-runnable:
`python plugins/session-workflow/skills/reader-reports/scripts/test_panel_session_start.py`
prints `ok:`.
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'panel.py'
HOOKS_JSON = SCRIPT.parents[3] / 'hooks' / 'hooks.json'


class Home:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.panels = root / 'panels'
        self.project = root / 'project'
        self.project.mkdir()
        kept = {
            name: value
            for name, value in os.environ.items()
            if not name.startswith(('SESSION_WORKFLOW_', 'CLAUDE_', 'READER_REPORTS', 'XDG_'))
        }
        # A console that cannot encode everything, as on Windows.
        self.env = {
            **kept,
            'HOME': str(root),
            'USERPROFILE': str(root),
            'CLAUDE_CONFIG_DIR': str(root),
            'PYTHONIOENCODING': 'cp1252',
        }
        # The default root, so that no setting differs until a case says so.
        self.env['XDG_DATA_HOME'] = str(root / 'data')
        self.panels = root / 'data' / 'session-workflow' / 'panels'

    def _run(self, args: tuple, raw: bytes = b'') -> subprocess.CompletedProcess:
        return subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, '-B', str(SCRIPT), *map(str, args)],
            input=raw,
            capture_output=True,
            env=self.env,
            timeout=60,
        )

    def panel(self, *args: object) -> None:
        proc = self._run(args)
        assert proc.returncode == 0, proc

    def open(self, name: str, title: str = 'The pilot', *more: object) -> None:
        self.panel('open', name, '--title', title, '--folder', self.project, '--also', *more)

    def ask(self, name: str) -> None:
        question = {
            'name': 'Delete the old index?',
            'context': 'Nothing reads it.',
            'recommendation': {'option': 'none', 'reason': 'It is yours.'},
            'if_it_waits': 'The night stays long.',
        }
        path = self.root / 'question.json'
        path.write_text(json.dumps(question), encoding='utf-8')
        self.panel('ask', name, '--from', path, '--by', 'a')

    def settings(self, text: str) -> None:
        (self.root / 'reader-reports.json').write_text(text, encoding='utf-8')

    def start(self, cwd: Path | None = None, raw: bytes | None = None) -> str:
        """The context the hook adds, '' when it prints nothing."""
        if raw is None:
            payload = {'session_id': 'a', 'source': 'startup', 'cwd': str(cwd or self.project)}
            raw = json.dumps(payload).encode('utf-8')
        proc = self._run(('session-start',), raw)
        assert proc.returncode == 0 and proc.stderr == b'', proc
        if not proc.stdout:
            return ''
        given = json.loads(proc.stdout.decode('utf-8'))['hookSpecificOutput']
        assert given['hookEventName'] == 'SessionStart', given
        assert len(given['additionalContext']) <= 600, given
        return given['additionalContext']


@contextlib.contextmanager
def home():
    with tempfile.TemporaryDirectory() as tmp:
        yield Home(Path(tmp).resolve())


def test_with_nothing_to_say_it_prints_nothing():
    with home() as h:
        assert h.start() == ''
        h.settings('{}')
        assert h.start() == ''


def test_a_covered_folder_hears_of_its_panel():
    with home() as h:
        h.open('pilot', 'O piloto \u2192 \u00edndice')
        h.ask('pilot')
        below = h.project / 'src'
        below.mkdir()
        for cwd in (h.project, below):
            told = h.start(cwd)
            for part in (
                'pilot',
                'O piloto \u2192 \u00edndice',
                str(h.panels / 'pilot' / 'index.html'),
                'no link',
                '1 open question',
            ):
                assert part in told, (part, told)
        h.panel('sent', 'pilot', '0' * 12, 'https://pages.example/p1')
        assert 'https://pages.example/p1' in h.start()


def test_a_panel_is_for_the_sessions_that_work_on_its_program():
    with home() as h:
        h.open('p' * 40, 'A title as long as titles are, with some words more in it')
        h.ask('p' * 40)
        h.panel('sent', 'p' * 40, '0' * 12, f'https://pages.example/{"x" * 60}')
        (line,) = h.start().splitlines()
        assert 'give its link, only if this session works on that program' in line, line


def test_a_folder_no_open_panel_covers_hears_nothing():
    with home() as h:
        h.open('pilot')
        assert h.start(h.root) == ''
        h.panel('close', 'pilot')
        assert h.start() == ''


def test_a_worktree_beside_the_folder_is_covered():
    with home() as h:
        tree = h.root / 'tree'
        admin = h.project / '.git' / 'worktrees' / 'tree'
        admin.mkdir(parents=True)
        (admin / 'commondir').write_text('../..\n', encoding='utf-8')
        tree.mkdir()
        (tree / '.git').write_text(f'gitdir: {admin}\n', encoding='utf-8')
        h.open('pilot')
        assert 'pilot' in h.start(tree)


def test_a_panel_with_a_source_names_the_file():
    with home() as h:
        source = h.root / 'register.md'
        source.write_text('# Register\n', encoding='utf-8')
        h.open('pilot', 'The pilot', '--source', source)
        told = h.start()
        assert str(source) in told and 'open question' not in told, told


def test_the_settings_that_differ_come_with_the_labels_first():
    with home() as h:
        fields = ['Resultado', 'Decis\u00f5es', 'A seguir', 'Pergunta']
        given = {'away_hours': 24, 'limits': {'turn': 1200}, 'panel': {'link': True}}
        h.settings(json.dumps({**given, 'fields': fields}))
        told = h.start()
        assert 'Resultado, Decis\u00f5es, A seguir, Pergunta' in told, told
        assert told.index('Resultado') < told.index('limits.turn') < told.index('panel.link')
        assert '1200' in told and 'true' in told, told
        assert 'away_hours' not in told and 'notice' not in told, told


def test_a_long_value_of_a_setting_is_cut():
    with home() as h:
        h.settings(json.dumps({'panel': {'root': str(h.root / ('p' * 700)), 'link': True}}))
        told = h.start()
        assert 'panel.root: ' in told and '...' in told, told
        assert 'panel.link: true' in told, told


def test_a_problem_in_the_settings_comes_first():
    with home() as h:
        h.settings('{"limits": {"turn": 1200}, "colour": 1}')
        told = h.start()
        assert told.index('colour') < told.index('limits.turn'), told


def test_a_problem_says_what_the_key_takes_and_once_to_tell_the_reader():
    with home() as h:
        h.settings('{"panel": {"link": "yes"}, "check": 1, "away_hours": 0}')
        told = h.start()
        for part in (
            'panel.link takes true or false',
            'check takes "on", "observe" or "off"',
            'away_hours takes a number above 0',
        ):
            assert part in told, told
        assert told.lower().count('tell the reader') == 1, told


def test_renamed_fields_and_three_panels_stop_at_the_limit_and_say_what_is_left_out():
    with home() as h:
        h.settings(json.dumps({'fields': ['Resultado', 'Decis\u00f5es', 'A seguir', 'Pergunta']}))
        for name in ('one', 'two', 'three'):
            h.open(name, f'The {name} program, with a title of a common length')
        long = 'x' * 200
        h.open('four', f'{long} {long} {long}')
        told = h.start()
        assert told.index('Resultado') < told.index('one'), told
        shown = [n for n in ('one', 'two', 'three', 'four') if str(h.panels / n) in told]
        left = told[told.index('Left out') :]
        assert shown and 'four' not in shown, told
        assert all(n in left for n in ('one', 'two', 'three', 'four') if n not in shown), told
        assert 'show' in left, told


def test_the_limit_holds_with_more_left_out_than_names_fit():
    with home() as h:
        h.settings(json.dumps({f'unknown setting number {n}': 1 for n in range(40)}))
        for n in range(3):
            h.open(f'{"p" * 38}-{n}')
        told = h.start()
        assert 'Left out' in told, told


def test_a_lost_panel_is_named_wherever_the_session_starts():
    with home() as h:
        h.open('pilot')
        h.open('other')
        (h.panels / 'pilot' / 'panel.json').unlink()
        (h.panels / 'other' / 'panel.json').write_text('{', encoding='utf-8')
        for cwd in (h.project, h.root):
            told = h.start(cwd)
            for name in ('pilot', 'other'):
                assert str(h.panels / name / 'panel.json') in told, told
            assert told.count('if this session works on it, tell the reader') == 2, told
        assert not (h.panels / 'pilot' / 'panel.json').exists()


def test_the_switch_turns_it_off_and_the_file_does_not():
    with home() as h:
        h.open('pilot')
        h.settings('{"check": "off"}')
        told = h.start()
        assert 'pilot' in told and 'check' in told, told
        h.env['SESSION_WORKFLOW_REPORT_FORM'] = '0'
        assert h.start() == ''


def test_a_payload_it_cannot_read_is_silent():
    with home() as h:
        h.open('pilot')
        for raw in (b'', b'{', b'[1]', b'"x"', b'\xff\xfe\x00', b'{"cwd": 3}'):
            assert h.start(raw=raw) == '', raw


def test_the_hook_is_wired_for_the_four_sources():
    groups = json.loads(HOOKS_JSON.read_text(encoding='utf-8'))['hooks']['SessionStart']
    wired = [
        (group['matcher'], hook['command'], hook['args'])
        for group in groups
        for hook in group['hooks']
        if hook['args'][-1] == 'session-start'
    ]
    script = '${CLAUDE_PLUGIN_ROOT}/skills/reader-reports/scripts/panel.py'
    folder = ['--directory', '${CLAUDE_PLUGIN_ROOT}', '--no-env-file']
    args = ['run', *folder, '--no-project', '--', 'python', script, 'session-start']
    assert wired == [('startup|resume|clear|compact', 'uv', args)], wired


if __name__ == '__main__':
    for name, case in list(globals().items()):
        if name.startswith('test_'):
            case()
    print('ok: a session starts with the settings that differ and the panels of its folder')
