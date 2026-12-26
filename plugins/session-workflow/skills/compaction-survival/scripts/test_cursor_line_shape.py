"""Acceptance tests of section 11: one cursor line shape, and the arm that writes it.

A cursor entry is a bullet that opens with its id in brackets: `- [12] text` for a
numbered entry, `- [parser] text` for a live track. `--step` writes it, the fold ranking
and the pointer read it, and `--set-cursor <anchor> [id ...]` replaces the Cursor with
the text on stdin and moves the named old entries, with every old line that has no id and
is not in the new text, below the tail marker in one write.
An older anchor's `- Step 12: text` is read as the numbered entry 12.

Every case runs `anchor_inject.py` as a subprocess on an anchor in a temporary folder.

The plugin folder is found from this file: `python test_cursor_line_shape.py` prints `ok:`.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[3]
SKILL = PLUGIN / 'skills' / 'compaction-survival'
SCRIPT = SKILL / 'scripts' / 'anchor_inject.py'
SPEC = SKILL / 'references' / 'anchor-spec.md'
COMMAND = PLUGIN / 'commands' / 'anchor.md'
MARKER = '<!-- anchor:tail -->'

HEAD = '---\nformat: anchor/v1\ntask: demo\n---\n# Mission\nship it\n\n## Cursor\n\n'
REST = '\n## Invariants\nkeep [9] out of this prose\n' + MARKER + '\n'
TAIL = '## Decisions log\n- [2] a line of the tail\n'
ENTRIES = '- [3] portão rodado; falta o merge\n- [2] migração aberta\n  segunda linha da entrada\n- [1] esquema lido\n'
TRACKS = '- [parser] in review | merge after the yes | owner\n- [docs] drafting | write section 2 | this session\n'


class Rig:
    def __init__(self, root: Path):
        self.anchors = root / '.claude' / 'anchors'
        self.anchors.mkdir(parents=True)
        self.file = self.anchors / 'run.md'
        self.env = {k: v for k, v in os.environ.items() if k != 'SESSION_WORKFLOW_ANCHOR_HOOKS'}
        self.env.update(
            {
                'PYTHONIOENCODING': 'cp1252',
                'PYTHONDONTWRITEBYTECODE': '1',
                'CLAUDE_PLUGIN_DATA': str(root / 'data'),
            }
        )

    def write(self, cursor: str, pad: int = 0, tail: str = TAIL, eol: str = '\n') -> bytes:
        head = HEAD.replace('ship it', 'ship it' + 'x' * pad)
        raw = (head + cursor + REST + tail).replace('\n', eol).encode('utf-8')
        self.file.write_bytes(raw)
        return raw

    def text(self) -> str:
        return self.file.read_bytes().decode('utf-8')

    def run(self, *args: str, stdin: bytes = b'') -> subprocess.CompletedProcess:
        return subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, str(SCRIPT), *args],
            input=stdin,
            capture_output=True,
            env=self.env,
            timeout=60,
        )

    def step(self, entry: str) -> None:
        proc = self.run('--step', str(self.file), entry)
        assert proc.returncode == 0, proc.stderr

    def set_cursor(self, body: str, *ids: str) -> subprocess.CompletedProcess:
        return self.run('--set-cursor', str(self.file), *ids, stdin=body.encode('utf-8'))

    def size_warning(self) -> str:
        """What the PostToolUse hook says about the anchor just written."""
        payload = {
            'hook_event_name': 'PostToolUse',
            'tool_name': 'Write',
            'tool_input': {'file_path': str(self.file)},
            'session_id': 'section-11-0001',
        }
        proc = self.run('--post-write', stdin=json.dumps(payload).encode('utf-8'))
        assert proc.returncode == 0 and proc.stdout.strip(), (proc.returncode, proc.stderr)
        return json.loads(proc.stdout.decode('utf-8'))['hookSpecificOutput']['additionalContext']

    def dormant_line(self) -> str:
        old = time.time() - 100 * 3600
        os.utime(self.file, (old, old))
        proc = self.run('--list-dormant', str(self.anchors))
        assert proc.returncode == 0, proc.stderr
        return proc.stdout.decode('utf-8')


@contextlib.contextmanager
def rig():
    with tempfile.TemporaryDirectory() as tmp:
        yield Rig(Path(tmp))


# ------------------------------------------------------------- --step writes it


def test_step_numbers_after_the_newest_bracketed_entry():
    with rig() as r:
        r.write(ENTRIES)
        r.step('merge feito')
        assert '## Cursor\n\n- [4] merge feito\n- [3] port' in r.text(), r.text()


def test_step_continues_the_count_of_an_old_anchor_and_leaves_its_lines():
    with rig() as r:
        r.write('- Step 9: ran the gate\n- **Step 8**: wired it\n')
        r.step('pushed the branch')
        want = '## Cursor\n\n- [10] pushed the branch\n- Step 9: ran the gate\n- **Step 8**: wired it\n'
        assert want in r.text(), r.text()


def test_a_checkbox_and_a_link_are_not_entries():
    with rig() as r:
        r.write(
            '- [x] an old checkbox\n- [ ] another\n- [12](https://example.com) a link\n- [3] real\n'
        )
        r.step('next')
        assert '- [4] next\n' in r.text(), r.text()


# ----------------------------------------------------------- the readers read it


def test_the_ranking_reads_the_shape_in_any_language():
    with rig() as r:
        r.write(ENTRIES, pad=8_000)  # over the budget, where the entries' text is repeated
        text = r.size_warning()
        assert '- [1] esquema lido' in text and '- [2] migração aberta' in text, text
        assert text.index('[1] esquema') < text.index('[2] migração'), 'oldest first'
        assert 'portão rodado' not in text, 'the newest entry is never offered'


def test_the_ranking_reads_old_and_new_entries_as_one_count():
    with rig() as r:
        r.write('- [10] newest\n- Step 9: middle\n- Step 8: oldest\n', pad=8_000)
        text = r.size_warning()
        assert text.index('Step 8: oldest') < text.index('Step 9: middle'), text
        assert 'newest' not in text


def test_a_live_track_is_never_offered_for_folding():
    with rig() as r:
        r.write(TRACKS, pad=8_000)
        text = r.size_warning()
        assert 'in review' not in text and 'drafting' not in text, text
        assert 'Fold candidates: none in the Cursor' in text, text


def test_the_pointer_shows_the_newest_numbered_entry():
    with rig() as r:
        r.write('- [1] oldest\n- [2] middle\n- [3] newest\n')
        line = r.dormant_line()
        assert 'newest' in line and 'oldest' not in line, line


def test_the_pointer_shows_the_first_track():
    with rig() as r:
        r.write(TRACKS)
        line = r.dormant_line()
        assert 'in review' in line and 'drafting' not in line, line


def test_an_old_anchor_is_read_as_before():
    with rig() as r:
        r.write('- Step 1: oldest\n- Step 2: middle\n- Step 3: newest\n', pad=8_000)
        text = r.size_warning()
        assert text.index('Step 1: oldest') < text.index('Step 2: middle')
        assert 'Step 3: newest' not in text
        assert 'Step 3: newest' in r.dormant_line()


# -------------------------------------------------------------- --set-cursor


def test_set_cursor_replaces_the_section_and_nothing_else():
    with rig() as r:
        r.write('- Step 1: old\n')
        proc = r.set_cursor('- [1] trilha → pronta\n  segunda linha\nBefore resuming: fetch.\n')
        assert proc.returncode == 0, proc.stderr
        want = (
            HEAD + '- [1] trilha → pronta\n  segunda linha\nBefore resuming: fetch.\n' + REST + TAIL
        )
        assert r.text() == want, r.text()
        assert 'head:' in proc.stdout.decode('utf-8'), 'the head size is printed, as --step does'


def test_set_cursor_keeps_the_line_endings_of_the_file():
    with rig() as r:
        r.write('- [1] old\n', eol='\r\n')
        assert r.set_cursor('- [2] new\n- [1] old\n').returncode == 0
        raw = r.file.read_bytes()
        assert b'\r\n- [2] new\r\n- [1] old\r\n' in raw
        assert raw.count(b'\n') == raw.count(b'\r\n'), 'a bare LF in a CRLF file'


def test_set_cursor_folds_the_named_entries_below_the_marker_in_the_same_write():
    with rig() as r:
        r.write(ENTRIES)
        proc = r.set_cursor('- [3] portão rodado; falta o merge\n', '1', '2')
        assert proc.returncode == 0, proc.stderr
        head, below = r.text().split(MARKER + '\n')
        assert '## Cursor\n\n- [3] portão rodado; falta o merge\n\n## Invariants' in head, head
        assert 'migração aberta' not in head and 'esquema lido' not in head
        assert below.startswith(TAIL), 'the tail is append-only'
        added = below[len(TAIL) :]
        assert '- [2] migração aberta\n  segunda linha da entrada\n' in added, 'moved word for word'
        assert '- [1] esquema lido\n' in added


def test_set_cursor_folds_an_old_entry_and_a_track_by_id():
    with rig() as r:
        r.write('- [parser] merged | none | nobody\n- Step 7: ran the gate\n')
        proc = r.set_cursor('- [docs] drafting | write section 2 | this session\n', 'parser', '7')
        assert proc.returncode == 0, proc.stderr
        below = r.text().split(MARKER + '\n')[1]
        assert (
            '- [parser] merged | none | nobody\n' in below and '- Step 7: ran the gate\n' in below
        )


def test_set_cursor_moves_old_lines_that_have_no_id():
    # An anchor written in another language, with a question kept for the next session.
    old = (
        '- Passo 25: novo\n  com uma segunda linha\n- Passo 24: antigo\n\n'
        'Ask again, word for word: may I delete the old index?\n'
    )
    with rig() as r:
        r.write(old)
        proc = r.set_cursor('- [1] retomada\n')
        assert proc.returncode == 0, proc.stderr
        head, below = r.text().split(MARKER + '\n')
        assert '## Cursor\n\n- [1] retomada\n\n## Invariants' in head, head
        assert below.startswith(TAIL), 'the tail is append-only'
        added = [ln for ln in below[len(TAIL) :].splitlines() if ln and not ln.startswith('#')]
        assert added == [ln for ln in old.splitlines() if ln], added


def test_set_cursor_does_not_move_a_line_the_new_text_keeps():
    ask = 'Ask again, word for word: may I delete the old index?'
    with rig() as r:
        r.write(f'- [1] old\n{ask}\nstale prose\n')
        proc = r.set_cursor(f'- [1] new\n{ask}\n')
        assert proc.returncode == 0, proc.stderr
        head, below = r.text().split(MARKER + '\n')
        assert ask in head and ask not in below
        assert 'stale prose\n' in below and 'stale prose' not in head


def test_an_entry_is_its_bullet_and_the_indented_lines_after_it():
    old = '- [2] two\n  - a nested bullet, with no id\n\n  after a blank line\n- [1] one\n'
    with rig() as r:
        r.write(old)
        proc = r.set_cursor('- [3] three\n  - nested, with no id\n- [1] one\n', '2')
        assert proc.returncode == 0, proc.stderr
        head, below = r.text().split(MARKER + '\n')
        assert '- [3] three\n  - nested, with no id\n- [1] one\n' in head, head
        for line in old.splitlines()[:4]:
            assert line in below, line
        assert '[1] one' not in below


def test_an_entry_folded_and_kept_moves_its_old_text_and_keeps_the_new():
    with rig() as r:
        r.write('- [2] a long story of two\n- [1] one\n')
        proc = r.set_cursor('- [2] two, in short\n- [1] one\n', '2')
        assert proc.returncode == 0, proc.stderr
        head, below = r.text().split(MARKER + '\n')
        assert '- [2] two, in short\n' in head and 'long story' not in head
        assert '- [2] a long story of two\n' in below


def test_set_cursor_refuses_what_would_lose_or_break_state():
    with rig() as r:
        r.write(ENTRIES)
        assert r.set_cursor('- [3] x\n- [2] y\n- [1] z\n').returncode == 0, 'the arm works'
        keep = '- [3] x\n- [2] y\n- [1] z\n'
        cases = {
            'empty stdin': ('', ()),
            'only blank lines': ('\n \n', ()),
            'a heading': ('- [3] x\n- [2] y\n- [1] z\n## Next\n', ()),
            'the marker': (keep + MARKER + '\n', ()),
            'a bullet with no id': (keep + '- done\n', ()),
            'an id twice': (keep + '- [3] again\n', ()),
            'an unknown id to fold': (keep, ('8',)),
            'an old entry neither kept nor folded': ('- [3] x\n- [2] y\n', ()),
        }
        before = r.file.read_bytes()
        for name, (body, ids) in cases.items():
            proc = r.set_cursor(body, *ids)
            assert proc.returncode == 2, (name, proc.returncode, proc.stdout)
            assert str(r.file) in proc.stderr.decode('utf-8', 'replace'), (name, proc.stderr)
            assert r.file.read_bytes() == before, name
        r.file.write_bytes((HEAD + '- [2] y\n- [1] z\n').encode('utf-8'))
        before = r.file.read_bytes()
        assert r.set_cursor('- [2] y\n', '1').returncode == 2, 'nowhere to fold: no tail marker'
        assert r.file.read_bytes() == before
        r.file.write_bytes((HEAD + '- [1] y\nprose\n').encode('utf-8'))
        before = r.file.read_bytes()
        assert r.set_cursor('- [1] y\n').returncode == 2, 'nowhere to move the prose line'
        assert r.file.read_bytes() == before
        assert [p.name for p in r.anchors.iterdir()] == ['run.md'], 'a temporary file was left'


# ------------------------------------------------------------------ the texts


def _section(text: str, start: str, end: str) -> str:
    return text.split(start, 1)[1].split(end, 1)[0]


def test_the_reference_the_recipe_and_the_usage_teach_one_shape():
    cursor = _section(SPEC.read_text(encoding='utf-8'), '### Cursor\n', '\n### ')
    recipe = COMMAND.read_text(encoding='utf-8')
    for name, text in (('anchor-spec.md', cursor), ('anchor.md', recipe)):
        assert '- [N] ' in text, f'{name} does not show the shape'
        assert '--set-cursor' in text, f'{name} does not name the arm'
        assert '- Step N' not in text, f'{name} still teaches the old shape'
    with rig() as r:
        assert b'--set-cursor' in r.run('--help').stdout


# ------------------------------------------ cases beyond the acceptance tests


def _tail_of(text: str) -> str:
    return text.split(MARKER, 1)[1]


def _assert_refused(r: Rig, proc: subprocess.CompletedProcess, before: bytes, says: str) -> None:
    err = proc.stderr.decode('utf-8', 'replace')
    assert proc.returncode == 2, (proc.returncode, proc.stdout)
    assert 'unknown argument' not in err and says in err, err
    assert r.file.read_bytes() == before, 'the file changed on a refusal'


def test_set_cursor_folds_in_a_crlf_anchor_with_a_byte_order_mark_and_accents():
    with rig() as r:
        raw = b'\xef\xbb\xbf' + r.write(ENTRIES, eol='\r\n')
        r.file.write_bytes(raw)
        proc = r.set_cursor('- [3] portão → pronto\n', '1', '2')
        assert proc.returncode == 0, proc.stderr
        got = r.file.read_bytes()
        old = ENTRIES.replace('\n', '\r\n').encode('utf-8')
        kept = raw.replace(old, '- [3] portão → pronto\r\n'.encode())
        assert got.startswith(kept), 'a byte outside the Cursor and the new tail lines changed'
        added = got[len(kept) :]
        assert old[old.index(b'- [2]') :] in added, added
        assert got.count(b'\n') == got.count(b'\r\n'), 'a bare LF in a CRLF file'
        assert got.count(b'\xef\xbb\xbf') == 1


def test_set_cursor_reads_a_crlf_stdin_with_a_byte_order_mark():
    # What a Windows shell pipes.
    with rig() as r:
        r.write('- [1] old\n')
        proc = r.run('--set-cursor', str(r.file), stdin=b'\xef\xbb\xbf- [2] new\r\n- [1] old\r\n')
        assert proc.returncode == 0, proc.stderr
        assert r.text() == HEAD + '- [2] new\n- [1] old\n' + REST + TAIL


def test_set_cursor_refuses_bytes_that_are_not_utf8():
    with rig() as r:
        before = r.write('- [1] old\n')
        _assert_refused(
            r, r.run('--set-cursor', str(r.file), stdin=b'- [1] n\xe3o\n'), before, 'utf-8'
        )
        before = before.replace(b'ship it', b'ship n\xe3o')
        r.file.write_bytes(before)
        _assert_refused(r, r.set_cursor('- [1] new\n'), before, 'utf-8')


def test_set_cursor_usage_errors_name_what_is_missing():
    with rig() as r:
        before = r.write('- [1] old\n')
        _assert_refused(r, r.run('--set-cursor', stdin=b'- [1] x\n'), before, 'the path')
        gone = r.anchors / 'gone.md'
        _assert_refused(r, r.run('--set-cursor', str(gone), stdin=b'- [1] x\n'), before, str(gone))
        before = b'---\nformat: anchor/v1\n---\n# Mission\nship it\n'
        r.file.write_bytes(before)
        _assert_refused(r, r.set_cursor('- [1] new\n'), before, 'no Cursor section')


def test_set_cursor_needs_no_frontmatter_and_no_tail_when_nothing_moves():
    with rig() as r:
        r.file.write_bytes(b'# Mission\nship it\n## Cursor')
        proc = r.set_cursor('\n- [1] first\n\n')
        assert proc.returncode == 0, proc.stderr
        assert r.text() == '# Mission\nship it\n## Cursor\n- [1] first\n'


def test_set_cursor_appends_to_a_tail_with_no_final_newline():
    with rig() as r:
        r.write('- [2] two\n- [1] one\n', tail='last line of the tail')
        assert r.set_cursor('- [2] two\n', '1').returncode == 0
        assert '\nlast line of the tail\n' in _tail_of(r.text())
        assert r.text().endswith('\n- [1] one\n')


def test_a_heading_in_a_fence_is_text_and_an_open_fence_is_refused():
    # An open fence would hide every heading after the Cursor from the readers.
    fenced = '- [2] run:\n  ```\n  make\n  ```\nthen\n```\n# a shell comment\n```\n'
    with rig() as r:
        r.write('- [1] old\n')
        proc = r.set_cursor(fenced, '1')
        assert proc.returncode == 0, proc.stderr
        assert HEAD + fenced + REST in r.text(), r.text()
        before = r.file.read_bytes()
        _assert_refused(r, r.set_cursor('- [2] run:\n```\nmake\n'), before, 'fence')
        before = r.write('- [1] old\n```\nnever closed\n')
        _assert_refused(r, r.set_cursor('- [1] new\n'), before, 'fence')


def test_two_old_entries_with_one_id_are_never_replaced_by_one():
    with rig() as r:
        before = r.write('- [2] first story\n- Step 2: second story\n')
        _assert_refused(r, r.set_cursor('- [2] new\n'), before, '2')
        proc = r.set_cursor('- [2] new\n', '2')
        assert proc.returncode == 0, proc.stderr
        tail = _tail_of(r.text())
        assert '- [2] first story\n' in tail and '- Step 2: second story\n' in tail


def test_the_refusal_names_every_entry_that_would_be_lost():
    with rig() as r:
        before = r.write('- [3] c\n- [parser] p\n- Step 1: a\n')
        _assert_refused(r, r.set_cursor('- [3] c\n'), before, 'parser, 1')


def test_a_step_named_inside_a_bracketed_entry_is_not_an_entry():
    with rig() as r:
        r.write(
            '- [3] following the recipe\n  - Step 40: from its text\n  - [50] nested\n- [2] old\n'
        )
        assert '[3] following' in r.dormant_line()
        r.step('next')
        assert '## Cursor\n\n- [4] next\n- [3] following' in r.text(), r.text()


def test_step_goes_above_the_first_entry_not_inside_a_nested_list():
    with rig() as r:
        r.write('Before resuming:\n  - fetch\n- [1] one\n')
        r.step('two')
        assert 'Before resuming:\n  - fetch\n- [2] two\n- [1] one\n' in r.text(), r.text()


def test_set_cursor_leaves_the_recorded_owner_unchanged():
    with rig() as r:
        r.write('- [1] old\n')
        owners = r.anchors / '.owners.json'
        owners.write_bytes(b'{"run.md": "someone"}')
        assert r.set_cursor('- [1] new\n').returncode == 0
        assert owners.read_bytes() == b'{"run.md": "someone"}'
        assert sorted(p.name for p in r.anchors.iterdir()) == ['.owners.json', 'run.md']


@contextlib.contextmanager
def _in_process(r: Rig, body: str, **patched):
    """`set_cursor_main` in this process, with functions of its `os` module replaced."""
    sys.path.insert(0, str(SCRIPT.parent))
    import anchor_inject as ai

    real = {name: getattr(os, name) for name in patched}
    stdin = sys.stdin
    sys.stdin = io.TextIOWrapper(io.BytesIO(body.encode('utf-8')))
    out, err = io.StringIO(), io.StringIO()
    try:
        for name, fake in patched.items():
            setattr(os, name, fake)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            yield lambda: ai.set_cursor_main([str(r.file), '1'])
    finally:
        for name, function in real.items():
            setattr(os, name, function)
        sys.stdin = stdin
        sys.path.remove(str(SCRIPT.parent))


def test_a_crash_at_the_replace_leaves_the_old_file_and_a_complete_new_one_was_ready():
    ready = []

    def crash(src, dst):
        ready.append((Path(src), Path(dst), Path(src).read_bytes()))
        raise KeyboardInterrupt

    with rig() as r:
        before = r.write(ENTRIES)
        body = '- [3] novo → três\n- [2] y\n'
        with _in_process(r, body, replace=crash) as run:
            try:
                run()
            except KeyboardInterrupt:
                pass
            else:
                raise AssertionError('the crash was swallowed')
        assert r.file.read_bytes() == before
        [(src, dst, content)] = ready
        assert src.parent == dst.parent == r.file.parent and dst == r.file and src != dst
        assert [p.name for p in r.anchors.iterdir()] == ['run.md'], 'a temporary file was left'
        assert r.set_cursor(body, '1').returncode == 0
        # The two runs differ only in the time written in the heading.
        assert len(content) == len(r.file.read_bytes())
        assert '- [3] novo → três'.encode() in content and b'- [1] esquema lido' in content


def test_a_failed_write_exits_2_with_the_old_file_and_no_leftover():
    def refuse(*_args):
        raise PermissionError('in use')

    for name in ('fsync', 'replace'):
        with rig() as r:
            before = r.write(ENTRIES)
            with _in_process(r, '- [3] x\n- [2] y\n', **{name: refuse}) as run:
                assert run() == 2, name
            assert r.file.read_bytes() == before, name
            assert [p.name for p in r.anchors.iterdir()] == ['run.md'], name


# --------------------------------------- what the independent review found


FENCE = '```\nmake\n\nmake test\n```\n'
TABLE = '| track | state |\n|---|---|\n| a | done |\n'
KEEP = '- [2] review\n'


def _anchor(r: Rig, head: str) -> bytes:
    """An anchor with a HEAD of its own, for shapes `Rig.write` does not make."""
    raw = ('---\nformat: anchor/v1\n---\n' + head + MARKER + '\n' + TAIL).encode('utf-8')
    r.file.write_bytes(raw)
    return raw


def _set(r: Rig, body: str, *ids: str) -> tuple[str, str]:
    """(head, what the edit added to the tail) after an accepted `--set-cursor`."""
    proc = r.set_cursor(body, *ids)
    assert proc.returncode == 0, proc.stderr
    head, below = r.text().split(MARKER + '\n')
    assert below.startswith(TAIL), below
    return head, below[len(TAIL) :]


def test_a_bullet_without_id_moves_whole_when_its_lines_repeat_elsewhere():
    old = '- Passo 25: writer\n  estado: pronto\n- Passo 24: parser\n  estado: pronto\n'
    with rig() as r:
        r.write(old)
        head, added = _set(r, '- [26] review\n  estado: pronto\n')
        assert '- [26] review\n  estado: pronto\n' in head
        assert added.endswith('\n\n' + old), added


def test_a_line_of_prose_keeps_the_indented_lines_under_it():
    old = 'Writer:\n  estado: pronto\nParser:\n  estado: pronto\n'
    with rig() as r:
        r.write(old)
        _, added = _set(r, '- [1] review\n  estado: pronto\n')
        assert added.endswith('\n\n' + old), added


def test_a_bullet_without_id_keeps_the_line_wrapped_under_it():
    old = '- Passo 25: writer\nestado: pronto\n- Passo 24: parser\nestado: pronto\n'
    with rig() as r:
        r.write(old)
        _, added = _set(r, KEEP + 'estado: pronto\n')
        assert added.endswith('\n\n' + old), added


def test_a_line_the_old_text_has_twice_and_the_new_once_moves_once():
    with rig() as r:
        r.write('- [1] a\nestado: pronto\n- [2] b\nestado: pronto\n')
        _, added = _set(r, '- [1] a\n- [2] b\nestado: pronto\n')
        assert added.count('estado: pronto\n') == 1, added


def test_a_fence_and_a_table_move_whole_when_the_new_text_repeats_part_of_them():
    for old, part in (
        (FENCE, '```\nmake\n```\n'),
        (TABLE, '| track | state |\n|---|---|\n| b | open |\n'),
    ):
        with rig() as r:
            r.write(old)
            _, added = _set(r, KEEP + part)
            assert added.endswith('\n\n' + old), added


def test_a_fence_and_a_table_the_new_text_repeats_whole_do_not_move():
    for old in (FENCE, TABLE):
        with rig() as r:
            r.write('stale prose\n\n' + old)
            head, added = _set(r, KEEP + '\n' + old)
            assert old in head
            assert [ln for ln in added.splitlines() if ln and ln[0] != '#'] == ['stale prose']


def test_two_headings_that_name_a_cursor_are_refused_by_name():
    head = '# Fix the cursor shape\nthe goal\n\n## Cursor\n\n- [1] old\n\n## Invariants\nkeep\n'
    with rig() as r:
        before = _anchor(r, head)
        proc = r.set_cursor('- [2] new\n- [1] old\n')
        _assert_refused(r, proc, before, '# Fix the cursor shape')
        assert '## Cursor' in proc.stderr.decode('utf-8')
        _anchor(r, head.replace('the cursor shape', 'the line shape'))
        got, _ = _set(r, '- [2] new\n- [1] old\n')
        assert '# Fix the line shape\nthe goal\n\n## Cursor\n\n- [2] new\n' in got


def test_a_fence_left_open_in_the_cursor_is_refused_wherever_the_next_one_stands():
    # The readers close it at a fence of a later section, so that section looks like
    # the Cursor's own text and its heading like a line of code.
    for later in (
        '## Invariants\nkeep\n```\nmake\n',
        '## Plan\n```\nmake\n```\n',
        '# Notes\n```\n# build\nmake\n```\n',
    ):
        with rig() as r:
            before = _anchor(
                r, '## Cursor\n\n- [1] old\n```\nnever closed\n\n' + later + '## Last\nx\n'
            )
            _assert_refused(r, r.set_cursor('- [1] new\n'), before, 'fence')


def test_a_fence_the_readers_do_not_read_as_markdown_does_is_refused():
    for odd in (
        '~~~\n- old\n~~~\n',
        '````\n```\nx\n```\n````\n',
        '```\na\n```sh\nb\n```\nc\n```\n',
    ):
        with rig() as r:
            before = r.write(KEEP)
            _assert_refused(r, r.set_cursor(KEEP + odd), before, 'fence')
            before = r.write(KEEP + odd)
            _assert_refused(r, r.set_cursor(KEEP), before, 'fence')


def test_an_entry_whose_fence_holds_a_line_that_is_not_indented_is_refused():
    odd = '- [2] run:\n  ```\nmake\n  ```\n'
    with rig() as r:
        before = r.write(odd)
        _assert_refused(r, r.set_cursor('- [2] ran\n'), before, 'fence')
        before = r.write(KEEP)
        _assert_refused(r, r.set_cursor(odd), before, 'fence')


def test_a_bullet_inside_a_fence_is_neither_an_entry_nor_a_bullet():
    fenced = '```\n- [12] example\n- old\n```\n'
    with rig() as r:
        before = r.write('- [12] real\n- [2] b\n')
        _assert_refused(r, r.set_cursor('- [2] b\n' + fenced), before, 'kept nor folded: 12')
        r.write('- [2] b\n')
        head, _ = _set(r, fenced + '- [2] b\n')
        assert '## Cursor\n\n' + fenced + '- [2] b\n' in head
        # The readers and the other writer agree: the example is not entry 12.
        r.step('next')
        assert '## Cursor\n\n' + fenced + '- [3] next\n- [2] b\n' in r.text(), r.text()
        assert 'cursor: [3] next' in r.dormant_line()


def test_a_sub_heading_under_the_cursor_is_refused():
    with rig() as r:
        before = _anchor(r, '## Cursor\n\n### Trilha A\n- [1] old state\n\n## Invariants\nkeep\n')
        _assert_refused(r, r.set_cursor('- [2] new\n'), before, '### Trilha A')


def test_a_heading_of_any_level_in_the_new_text_is_refused():
    with rig() as r:
        before = r.write(KEEP)
        for marks in ('#', '##', '###', '######'):
            _assert_refused(r, r.set_cursor(f'{KEEP}{marks} Trilha\n'), before, f'{marks} Trilha')


def test_stdin_indented_as_a_whole_is_refused():
    with rig() as r:
        before = r.write('')
        for body in (
            '  - [3] x\n  - [2] y\n',
            '\n  Now:\n  - [3] x\n',
            '  - fetch\n- [3] x\n',
            'Now:\n  - [3] x\n',
        ):
            _assert_refused(r, r.set_cursor(body), before, 'indented')
        _set(r, 'Before resuming:\n  - fetch\n- [3] x\n  - [9] nested\n')


def test_the_output_counts_the_entries_whose_old_text_was_replaced():
    with rig() as r:
        r.write('- [3] c\n- [parser] p\n- [1] a\n  detail\n')
        proc = r.set_cursor('- [3] c, shorter\n- [parser] q\n- [1] a\n  detail\n', 'parser')
        assert proc.returncode == 0, proc.stderr
        assert 'entries replaced: 1 (3)' in proc.stdout.decode('utf-8'), proc.stdout
        out = r.set_cursor(r.text().split('## Cursor\n')[1].split('\n## ')[0]).stdout
        assert 'entries replaced: 0' in out.decode('utf-8'), out


def test_an_indented_line_does_not_stand_for_one_that_is_not():
    with rig() as r:
        r.write('- [1] a\nestado: pronto\n')
        _, added = _set(r, '- [1] a\n- [2] b\n  estado: pronto\n')
        assert added.endswith('\n\nestado: pronto\n'), added


def test_moved_text_keeps_its_blank_lines():
    old = '- Passo 24: antigo\n\n  depois de uma linha vazia\n\nAsk: may I?\n'
    with rig() as r:
        r.write(old)
        _, added = _set(r, KEEP)
        assert added.endswith('\n\n' + old), added


def test_a_kept_entry_goes_on_past_a_blank_line():
    with rig() as r:
        r.write('- [1] old wording\n  first\n\n  after a blank line\n')
        head, added = _set(r, '- [1] new wording\n')
        assert '## Cursor\n\n- [1] new wording\n\n## Invariants' in head, head
        assert added == '', added


def test_the_texts_say_what_happens_to_the_old_text_of_a_kept_entry():
    cursor = _section(SPEC.read_text(encoding='utf-8'), '### Cursor\n', '\n### ')
    with rig() as r:
        usage = r.run('--help').stdout.decode('utf-8')
    for name, text in (
        ('anchor-spec.md', cursor),
        ('anchor.md', COMMAND.read_text(encoding='utf-8')),
        ('--help', usage),
    ):
        flat = ' '.join(text.split())
        assert 'bullet with the same id keeps an entry and replaces its old text' in flat, name
        assert 'name the id too' in flat, name
    assert 'each top-level bullet of the text needs an id' in ' '.join(usage.split())


def test_an_indented_heading_in_the_present_cursor_is_refused():
    for heading in (' ## Invariants', '   ### Plan'):
        with rig() as r:
            before = _anchor(r, f'## Cursor\n\n- [1] a\n\n{heading}\n- never push\n')
            _assert_refused(r, r.set_cursor('- [1] b\n'), before, heading.strip())
    with rig() as r:
        r.write('- [1] a\n  # a shell comment\n')
        _set(r, '- [1] b\n')


def test_an_indented_heading_in_the_new_text_is_refused():
    with rig() as r:
        before = r.write(KEEP)
        for heading in (' ## Invariants', '   ### Plan'):
            _assert_refused(r, r.set_cursor(f'{KEEP}\n{heading}\n'), before, heading.strip())
        _set(r, KEEP + '  # a shell comment\n    ## four spaces are code\n')


def test_a_line_of_a_kept_entry_does_not_stand_for_one_above_it():
    with rig() as r:
        r.write('  - x\n- [1] a\n  - x\n')
        _, added = _set(r, '- [1] a\n  - x\n')
        assert added.endswith('\n\n  - x\n'), added


def test_a_refusal_about_the_anchor_says_what_to_do():
    by_hand = 'edit that line in the anchor by hand first'
    with rig() as r:
        for odd in ('~~~\nx\n~~~\n', '```\na\n```sh\nb\n```\nc\n```\n'):
            before = r.write(KEEP + odd)
            _assert_refused(r, r.set_cursor(KEEP), before, by_hand)
            r.write(KEEP)
            assert by_hand not in r.set_cursor(KEEP + odd).stderr.decode('utf-8')
        before = b'## Cursor\n- [1] a\nprose\n'
        r.file.write_bytes(before)
        _assert_refused(r, r.set_cursor('- [1] a\n'), before, 'add that line after the HEAD')


def test_a_track_named_with_two_words_is_an_entry():
    a = '- [trilha A] em revisão | mesclar | dono\n'
    b = '- [trilha B] rascunho | escrever | esta sessão\n'
    with rig() as r:
        before = r.write(a + b + KEEP)  # two names with one first word are two ids
        _assert_refused(r, r.set_cursor(KEEP), before, 'folded: trilha A, trilha B;')  # forgotten
        _assert_refused(r, r.set_cursor(a + KEEP), before, 'folded: trilha B;')
        head, added = _set(r, a + b + KEEP)  # kept
        assert a + b + KEEP in head and added == '', added
        head, added = _set(r, a + KEEP, 'trilha B')  # folded, its name quoted on the command line
        assert b not in head and added.endswith('\n\n' + b), added


def test_an_id_in_bold_or_with_a_space_before_the_bracket_closes_is_read():
    for old, name in (('- **[parser]** in review\n', 'parser'), ('- [docs ] draft\n', 'docs')):
        with rig() as r:
            before = r.write(old + KEEP)
            _assert_refused(r, r.set_cursor(KEEP), before, f'folded: {name};')
            _set(r, f'- [{name}] merged\n' + KEEP)


def test_a_link_and_a_check_box_with_spaces_are_no_ids():
    old = '- [the plan](plan.md) is written\n- **[the log](log.md)** is read\n- [x ] done\n'
    with rig() as r:
        r.write(old + KEEP)
        _, added = _set(r, KEEP)  # no id to keep or to fold, so moved as text
        assert added.endswith('\n\n' + old), added


def test_a_number_with_a_leading_zero_is_the_same_id():
    with rig() as r:
        r.write('- [07] a\n')
        _set(r, '- [8] b\n', '7')
        r.write('- [07] a\n')
        _set(r, '- [7] a\n')


def test_a_write_made_after_the_read_is_not_overwritten():
    real = os.fsync
    with rig() as r:
        before = r.write(ENTRIES)
        theirs = before + b'- a line another session wrote\n'

        def other_writer(fd):
            r.file.write_bytes(theirs)
            real(fd)

        with _in_process(r, '- [3] x\n- [2] y\n', fsync=other_writer) as set_cursor:
            step = sys.modules['anchor_inject'].step_main
            for arm, run in (('set', set_cursor), ('step', lambda: step([str(r.file), 'z']))):
                r.file.write_bytes(before)
                assert run() == 2, arm
                assert r.file.read_bytes() == theirs, arm
                assert [p.name for p in r.anchors.iterdir()] == ['run.md'], arm


if __name__ == '__main__':
    test_step_numbers_after_the_newest_bracketed_entry()
    test_step_continues_the_count_of_an_old_anchor_and_leaves_its_lines()
    test_a_checkbox_and_a_link_are_not_entries()
    test_the_ranking_reads_the_shape_in_any_language()
    test_the_ranking_reads_old_and_new_entries_as_one_count()
    test_a_live_track_is_never_offered_for_folding()
    test_the_pointer_shows_the_newest_numbered_entry()
    test_the_pointer_shows_the_first_track()
    test_an_old_anchor_is_read_as_before()
    test_set_cursor_replaces_the_section_and_nothing_else()
    test_set_cursor_keeps_the_line_endings_of_the_file()
    test_set_cursor_folds_the_named_entries_below_the_marker_in_the_same_write()
    test_set_cursor_folds_an_old_entry_and_a_track_by_id()
    test_set_cursor_moves_old_lines_that_have_no_id()
    test_set_cursor_does_not_move_a_line_the_new_text_keeps()
    test_an_entry_is_its_bullet_and_the_indented_lines_after_it()
    test_an_entry_folded_and_kept_moves_its_old_text_and_keeps_the_new()
    test_set_cursor_refuses_what_would_lose_or_break_state()
    test_the_reference_the_recipe_and_the_usage_teach_one_shape()
    test_set_cursor_folds_in_a_crlf_anchor_with_a_byte_order_mark_and_accents()
    test_set_cursor_reads_a_crlf_stdin_with_a_byte_order_mark()
    test_set_cursor_refuses_bytes_that_are_not_utf8()
    test_set_cursor_usage_errors_name_what_is_missing()
    test_set_cursor_needs_no_frontmatter_and_no_tail_when_nothing_moves()
    test_set_cursor_appends_to_a_tail_with_no_final_newline()
    test_a_heading_in_a_fence_is_text_and_an_open_fence_is_refused()
    test_two_old_entries_with_one_id_are_never_replaced_by_one()
    test_the_refusal_names_every_entry_that_would_be_lost()
    test_a_step_named_inside_a_bracketed_entry_is_not_an_entry()
    test_step_goes_above_the_first_entry_not_inside_a_nested_list()
    test_set_cursor_leaves_the_recorded_owner_unchanged()
    test_a_crash_at_the_replace_leaves_the_old_file_and_a_complete_new_one_was_ready()
    test_a_failed_write_exits_2_with_the_old_file_and_no_leftover()
    test_a_bullet_without_id_moves_whole_when_its_lines_repeat_elsewhere()
    test_a_line_of_prose_keeps_the_indented_lines_under_it()
    test_a_bullet_without_id_keeps_the_line_wrapped_under_it()
    test_a_line_the_old_text_has_twice_and_the_new_once_moves_once()
    test_a_fence_and_a_table_move_whole_when_the_new_text_repeats_part_of_them()
    test_a_fence_and_a_table_the_new_text_repeats_whole_do_not_move()
    test_two_headings_that_name_a_cursor_are_refused_by_name()
    test_a_fence_left_open_in_the_cursor_is_refused_wherever_the_next_one_stands()
    test_a_fence_the_readers_do_not_read_as_markdown_does_is_refused()
    test_an_entry_whose_fence_holds_a_line_that_is_not_indented_is_refused()
    test_a_bullet_inside_a_fence_is_neither_an_entry_nor_a_bullet()
    test_a_sub_heading_under_the_cursor_is_refused()
    test_a_heading_of_any_level_in_the_new_text_is_refused()
    test_stdin_indented_as_a_whole_is_refused()
    test_the_output_counts_the_entries_whose_old_text_was_replaced()
    test_an_indented_line_does_not_stand_for_one_that_is_not()
    test_moved_text_keeps_its_blank_lines()
    test_a_kept_entry_goes_on_past_a_blank_line()
    test_the_texts_say_what_happens_to_the_old_text_of_a_kept_entry()
    test_an_indented_heading_in_the_present_cursor_is_refused()
    test_an_indented_heading_in_the_new_text_is_refused()
    test_a_line_of_a_kept_entry_does_not_stand_for_one_above_it()
    test_a_refusal_about_the_anchor_says_what_to_do()
    test_a_track_named_with_two_words_is_an_entry()
    test_an_id_in_bold_or_with_a_space_before_the_bracket_closes_is_read()
    test_a_link_and_a_check_box_with_spaces_are_no_ids()
    test_a_number_with_a_leading_zero_is_the_same_id()
    test_a_write_made_after_the_read_is_not_overwritten()
    print('ok: one cursor shape is written, read and folded, and old anchors still read')
