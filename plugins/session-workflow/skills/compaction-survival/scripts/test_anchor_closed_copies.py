"""Tests of the copies of closed anchors in a linked worktree (T418b).

A tool that makes a worktree can copy `.claude/anchors/` into it. When the anchor is then
closed in the main checkout, the copy still looks open. `anchor_inject.py` leaves it out
while nobody has written it since the worktree was made, and shows it on any doubt.

`python test_anchor_closed_copies.py` runs every test and prints `ok:`.
"""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'anchor_inject.py'
sys.path.insert(0, str(SCRIPT.parent))
import anchor_inject  # noqa: E402

HOUR = 3600
OPEN = '---\nformat: anchor/v1\ntask: {0}\n---\n# {0}\nship it\n\n## Cursor\n- [1] {0} goes on\n'
STUB = '---\nformat: anchor/v1\ntask: {0}\n---\n# {0}\nstatus: closed\nresume: none\n'


def put(folder: Path, name: str, text: str, age_h: float) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    f = folder / name
    f.write_text(text, encoding='utf-8', newline='\n')
    at = time.time() - age_h * HOUR
    os.utime(f, (at, at))
    return f


class Trees:
    """A main checkout and a linked worktree of it, with the files git writes for them."""

    def __init__(self, root: Path):
        self.root = root
        self.main = root / 'main' / '.claude' / 'anchors'
        self.tree = root / 'tree' / '.claude' / 'anchors'
        self.admin = root / 'main' / '.git' / 'worktrees' / 'tree'
        self.git_file = root / 'tree' / '.git'
        for folder in (self.main, self.tree, self.admin):
            folder.mkdir(parents=True)
        self.git_file.write_text(f'gitdir: {self.admin.as_posix()}\n', encoding='utf-8')
        (self.admin / 'commondir').write_text('../..\n', encoding='utf-8')
        (self.admin / 'gitdir').write_text(f'{self.git_file.as_posix()}\n', encoding='utf-8')

    def made(self, age_h: float) -> None:
        """Set the time at which git made the worktree."""
        at = time.time() - age_h * HOUR
        for f in (self.git_file, self.admin / 'commondir'):
            os.utime(f, (at, at))

    def closed_copy(
        self,
        name: str = 'run',
        copy_h: float = 3,
        closed_h: float = 1,
        made_h: float | None = None,
    ) -> Path:
        """`<name>.md` last written in the worktree `copy_h` hours ago, with the worktree
        itself unless `made_h` says earlier, and closed with a stub in the main checkout."""
        self.made(copy_h if made_h is None else made_h)
        put(self.main, f'{name}.closed.md', STUB.format(name), closed_h)
        return put(self.tree, f'{name}.md', OPEN.format(name), copy_h)

    def owner(self, name: str, session: str) -> None:
        (self.tree / '.owners.json').write_text(json.dumps({name: session}), encoding='utf-8')

    def open_names(self) -> list[str]:
        return [f.name for f in anchor_inject.find_open_anchors(self.tree)]

    def run(self, *args: str, **payload):
        env = {k: v for k, v in os.environ.items() if k != 'SESSION_WORKFLOW_ANCHOR_HOOKS'}
        env.update(CLAUDE_PLUGIN_DATA=str(self.root / 'data'), PYTHONIOENCODING='cp1252')
        fields = {
            'hook_event_name': 'SessionStart',
            'source': 'compact',
            'session_id': 'me',
            'cwd': str(self.root / 'tree'),
            **payload,
        }
        proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, '-B', str(SCRIPT), *args],
            input=json.dumps(fields),
            capture_output=True,
            encoding='utf-8',
            env=env,
            timeout=60,
        )
        assert proc.returncode == 0, proc.stderr
        return proc

    def context(self, **payload) -> str:
        out = self.run(**payload).stdout
        return json.loads(out)['hookSpecificOutput']['additionalContext'] if out else ''


@contextlib.contextmanager
def trees():
    with tempfile.TemporaryDirectory() as d:
        yield Trees(Path(d).resolve())


# --------------------------------------------------------------- what is left out


def test_a_copy_of_a_closed_anchor_is_neither_injected_nor_pointed_to():
    for copy_h in (3, 48):  # the full tier, and the pointer of a stale anchor
        with trees() as t:
            t.closed_copy(copy_h=copy_h)
            assert t.context() == ''
            log = (t.root / 'data' / 'anchor-hooks' / 'log.ndjson').read_text(encoding='utf-8')
            record = json.loads(log.splitlines()[-1])
            assert (record['outcome'], record['open_anchors']) == ('no-anchors', 0), record


def test_the_count_and_the_warning_leave_the_copy_out():
    with trees() as t:
        t.closed_copy('dead')
        put(t.tree, 'live.md', OPEN.format('live'), 4)
        text = t.context()
        assert 'live goes on' in text, text
        assert 'dead' not in text and 'WARNING' not in text, text
        put(t.tree, 'peer.md', OPEN.format('peer'), 5)
        text = t.context()
        assert '1 other open anchor(s) in this dir: peer.md.' in text, text


def test_a_session_that_moved_into_the_worktree_is_not_warned_about_the_copy():
    with trees() as t:
        t.closed_copy('dead')
        put(t.main, 'live.md', OPEN.format('live'), 1)
        log = t.root / 'transcript.jsonl'
        log.write_text(json.dumps({'cwd': str(t.root / 'main')}) + '\n', encoding='utf-8')
        text = t.context(transcript_path=str(log))
        assert 'live goes on' in text and 'dead' not in text, text


def test_the_sweeps_leave_the_copy_out_and_say_so():
    with trees() as t:
        t.closed_copy('one', copy_h=100)
        put(t.main, 'two.closed.md', STUB.format('two'), 1)
        put(t.tree, 'two.md', STUB.format('two'), 100)
        for arm in ('--list-dormant', '--list-stale'):
            proc = t.run(arm, str(t.tree))
            assert proc.stdout == '', proc.stdout
            assert '0 open' in proc.stderr, proc.stderr
            assert '2 left out: closed in the main checkout' in proc.stderr, proc.stderr
    with trees() as t:
        assert 'left out' not in t.run('--list-stale', str(t.tree)).stderr


def test_an_anchor_closed_by_a_bare_rename_is_known_by_its_content():
    # A rename keeps the time of the last write, which can be before the copy was made.
    with trees() as t:
        text = OPEN.format('run')
        put(t.main, 'run.closed.md', text, 48)
        put(t.tree, 'run.md', text, 1)
        t.made(1)
        t.owner('run.md', 'someone')  # the owner record travels with the folder
        assert t.open_names() == []


def test_where_no_session_is_known_an_owned_copy_is_left_out_by_time_and_bytes():
    with trees() as t:
        t.closed_copy(copy_h=100)
        t.owner('run.md', 'me')
        proc = t.run('--list-dormant', str(t.tree))
        assert proc.stdout == '' and '1 left out' in proc.stderr, (proc.stdout, proc.stderr)
        assert t.context(session_id='') == '', 'a payload with no session id'
        assert t.context(session_id='another') == '', 'the owner is not this session'


def test_a_relative_gitdir_and_a_folder_below_the_root_are_read():
    with trees() as t:
        t.git_file.write_text('gitdir: ../main/.git/worktrees/tree\n', encoding='utf-8')
        t.closed_copy()
        assert t.open_names() == []
        inner = Path('pkg', '.claude', 'anchors')
        put(t.root / 'main' / inner, 'run.closed.md', STUB.format('run'), 1)
        copy = put(t.root / 'tree' / inner, 'run.md', OPEN.format('run'), 3)
        assert anchor_inject.find_open_anchors(copy.parent) == []


# ------------------------------------------------------------------ what stays live


def test_a_copy_the_session_owns_is_never_left_out_even_when_older_than_the_close():
    # Hiding the running session's own anchor right after a compaction loses its state.
    with trees() as t:
        copy = t.closed_copy()
        t.owner('run.md', 'me')
        assert 'run goes on' in t.context()
        put(t.main, 'run.closed.md', OPEN.format('run'), 1)  # the same bytes, too
        assert 'run goes on' in t.context()
        put(t.tree, 'run.md', OPEN.format('run') + 'x' * 8_000, 3)
        proc = t.run('--post-write', tool_name='Edit', tool_input={'file_path': str(copy)})
        assert 'anchor-size-warning' in proc.stdout, 'the write warning'


def test_an_owned_copy_is_known_in_another_letter_case():
    one_file = os.path.normcase('Run.md') == os.path.normcase('run.md')
    for name, recorded in (('run', 'Run.md'), ('Run', 'run.md')):
        with trees() as t:
            t.closed_copy(name)
            t.owner(recorded, 'me')
            assert (f'{name} goes on' in t.context()) == one_file, recorded


def test_an_owned_copy_in_the_start_directory_is_live_after_a_move():
    with trees() as t:
        t.closed_copy()
        t.owner('run.md', 'me')
        log = t.root / 'transcript.jsonl'
        log.write_text(json.dumps({'cwd': str(t.root / 'tree')}) + '\n', encoding='utf-8')
        elsewhere = t.root / 'elsewhere'
        elsewhere.mkdir()
        assert 'run goes on' in t.context(cwd=str(elsewhere), transcript_path=str(log))


def test_a_copy_worked_on_in_the_worktree_is_live_even_when_closed_later():
    # The session that works there can be unknown: `--step` records no owner, and a restart
    # after a crash has a new session id.
    with trees() as t:
        t.closed_copy(made_h=5, copy_h=3, closed_h=1)
        assert 'run goes on' in t.context(), 'no owner record'
        assert t.open_names() == ['run.md'], 'the sweeps too'
        t.owner('run.md', 'before-the-crash')
        assert 'last written by session before-the-crash' in t.context()


def test_untouched_means_within_seconds_of_the_making_of_the_worktree():
    # On seven real worktrees the copies followed `.git` by at most 6 s, and the next write
    # of an open anchor by hours.
    for after_s, names in ((-HOUR, []), (0, []), (8, []), (12, ['run.md']), (60, ['run.md'])):
        with trees() as t:
            t.closed_copy(made_h=3, copy_h=3 - after_s / HOUR)
            assert t.open_names() == names, after_s


def test_a_git_file_written_again_does_not_make_a_worked_copy_look_untouched():
    with trees() as t:
        t.closed_copy(made_h=5, copy_h=3, closed_h=1)
        os.utime(t.git_file)  # as `git worktree repair` can do
        assert t.open_names() == ['run.md']


def test_the_same_time_and_other_bytes_is_a_doubt():
    with trees() as t:
        copy = t.closed_copy()
        at = copy.stat().st_mtime_ns
        os.utime(t.main / 'run.closed.md', ns=(at, at))
        assert t.open_names() == ['run.md']


def test_a_copy_written_after_the_close_is_live_for_its_owner():
    with trees() as t:
        t.closed_copy(made_h=5, copy_h=1, closed_h=3)
        t.owner('run.md', 'me')
        text = t.context()
        assert 'run goes on' in text and 'OWNER' not in text, text


def test_a_copy_written_after_the_close_is_live_whoever_wrote_it():
    # A restart after a crash has a new session id, and `--step` records no owner: a rule
    # that asked for the owner would hide both.
    with trees() as t:
        t.closed_copy(made_h=5, copy_h=1, closed_h=3)
        assert 'run goes on' in t.context(), 'no owner record'
        t.owner('run.md', 'before-the-crash')
        assert 'last written by session before-the-crash' in t.context()


def test_a_step_written_into_the_copy_brings_it_back():
    with trees() as t:
        copy = t.closed_copy()
        assert t.open_names() == []
        t.run('--step', str(copy), 'work goes on here')
        assert t.open_names() == ['run.md']


def test_on_any_doubt_the_copy_is_shown_as_before():
    def no_git_file(t):
        t.git_file.unlink()

    def a_plain_checkout(t):
        t.git_file.unlink()
        t.git_file.mkdir()

    def not_a_gitdir_line(t):
        t.git_file.write_text('hello\n', encoding='utf-8')

    def an_empty_git_file(t):
        t.git_file.write_text('', encoding='utf-8')

    def bytes_that_are_not_text(t):
        t.git_file.write_bytes(b'gitdir: \xff\xfe\x00\n')

    def a_folder_that_is_gone(t):
        t.git_file.write_text('gitdir: /nowhere/.git/worktrees/tree\n', encoding='utf-8')

    def no_commondir(t):
        (t.admin / 'commondir').unlink()

    def an_empty_commondir(t):
        (t.admin / 'commondir').write_text('\n', encoding='utf-8')

    def a_submodule(t):
        # Its git folder lies in the superproject's, with no `commondir`.
        module = t.root / 'main' / '.git' / 'modules' / 'tree'
        module.mkdir(parents=True)
        t.git_file.write_text(f'gitdir: {module.as_posix()}\n', encoding='utf-8')

    def a_worktree_of_a_submodule(t):
        admin = t.root / 'main' / '.git' / 'modules' / 'sub' / 'worktrees' / 'tree'
        admin.mkdir(parents=True)
        (admin / 'commondir').write_text('../..\n', encoding='utf-8')
        t.git_file.write_text(f'gitdir: {admin.as_posix()}\n', encoding='utf-8')

    def a_twin_that_is_open_too(t):
        put(t.main, 'run.md', OPEN.format('run'), 1)

    def no_twin(t):
        (t.main / 'run.closed.md').unlink()

    def a_twin_that_is_a_folder(t):
        (t.main / 'run.closed.md').unlink()
        (t.main / 'run.closed.md').mkdir()

    for doubt in (v for v in list(locals().values()) if callable(v)):
        with trees() as t:
            t.closed_copy()
            assert t.open_names() == [], 'the case starts from a copy that is left out'
            doubt(t)
            assert t.open_names() == ['run.md'], doubt.__name__


# ----------------------------------------------------------------- how it is decided


def _state(folder: Path) -> dict:
    return {
        f.relative_to(folder).as_posix(): (f.stat().st_mtime_ns, f.is_file() and f.read_bytes())
        for f in folder.rglob('*')
    }


def test_nothing_is_renamed_or_written_in_either_folder():
    with trees() as t:
        copy = t.closed_copy(copy_h=100)
        main, tree = _state(t.root / 'main'), _state(t.root / 'tree')
        assert t.open_names() == []
        t.run('--list-dormant', str(t.tree))
        assert _state(t.root / 'tree') == tree
        t.run()  # the hook keeps its own log beside the anchors, as before
        assert _state(t.root / 'main') == main
        assert (
            _state(t.root / 'tree')[copy.relative_to(t.root / 'tree').as_posix()]
            == (tree['.claude/anchors/run.md'])
        )


def test_no_process_is_started():
    def refuse(*args, **kwargs):
        raise AssertionError(f'started a process: {args}')

    with trees() as t:
        t.closed_copy()
        real = subprocess.Popen, os.system
        subprocess.Popen, os.system = refuse, refuse
        try:
            assert t.open_names() == []
        finally:
            subprocess.Popen, os.system = real


def test_a_worktree_that_git_made_is_read():
    git = shutil.which('git')
    if git is None:
        return
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
    who = ('-c', 'user.name=t', '-c', 'user.email=t@example.com')
    with tempfile.TemporaryDirectory() as d:
        root = Path(d).resolve()
        for args in (
            ['init', '-q', 'main'],
            ['-C', 'main', *who, 'commit', '-q', '--allow-empty', '-m', 'one'],
            ['-C', 'main', 'worktree', 'add', '-q', '--detach', '../tree'],
        ):
            subprocess.run([git, *args], cwd=root, env=env, check=True, timeout=60)  # noqa: S603
        anchors = Path('.claude', 'anchors')
        put(root / 'main' / anchors, 'run.closed.md', STUB.format('run'), 1)
        put(root / 'tree' / anchors, 'run.md', OPEN.format('run'), 3)
        put(root / 'tree' / anchors, 'other.md', OPEN.format('other'), 3)
        found = anchor_inject.find_open_anchors(root / 'tree' / anchors)
        assert [f.name for f in found] == ['other.md'], found


if __name__ == '__main__':
    for name, test in list(globals().items()):
        if name.startswith('test_'):
            test()
    print('ok: a copy of a closed anchor is left out, and a live or doubtful one is shown')
