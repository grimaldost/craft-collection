"""Tests for series_guard.py: a leading `cd` out of the start folder is refused.

In the Bash tool a `cd` outside parentheses becomes the session's working folder. The
series guard, which already parses `cd`, refuses one that opens a command and leaves the
folder the session started in (the first `cwd` of its transcript, else the payload's
`cwd`), and names the two forms that work: `git -C <folder>` and `( cd <folder> && x )`.

Every case drives `hooks/series_guard.py --pre-tool-use` as the harness does: a
subprocess fed a JSON payload on stdin, with the plugin's data in a temporary folder.
No command is run; the folders are fixtures.

Stdlib-runnable: `python plugins/session-workflow/hooks/test_series_guard_leading_cd.py`
prints `ok:`.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPT = PLUGIN / 'hooks' / 'series_guard.py'
HOOKS_JSON = PLUGIN / 'hooks' / 'hooks.json'
README = PLUGIN / 'README.md'
GATE = 'SESSION_WORKFLOW_SERIES_GUARD'
RULE = 'SESSION_WORKFLOW_LEADING_CD_GUARD'  # this rule's own mode; it observes unless `deny`
SESSION = 'section-10-0001'


class World:
    """A start folder with a subfolder, a folder with a space and a worktree in it, and
    folders outside it, one of which has the start folder's name as a prefix."""

    def __init__(self, root: Path):
        self.root = root
        self.rule: str | None = 'deny'
        self.start = root / 'start'
        self.sub = self.start / 'sub'
        self.spaced = self.start / 'with space'
        self.worktree = self.start / '.claude' / 'worktrees' / 'wt'
        self.elsewhere = root / 'elsewhere'
        self.sibling = root / 'start-two'
        self.far_spaced = root / 'other place'
        for path in (
            self.sub,
            self.spaced,
            self.worktree,
            self.elsewhere / 'inner',
            self.sibling,
            self.far_spaced,
            root / 'home',
            root / 'data',
        ):
            path.mkdir(parents=True)
        self.transcript = root / 'transcript.jsonl'
        records = (
            {'type': 'queue-operation'},
            {'type': 'user', 'cwd': str(self.start)},
            {'type': 'user', 'cwd': str(self.elsewhere)},
        )
        self.transcript.write_text(''.join(json.dumps(r) + '\n' for r in records), encoding='utf-8')

    def env(self, mode: str | None) -> dict:
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in (GATE, RULE, 'PYTHONUTF8', 'KEEL_SERIES')
        }
        env.update(
            {
                'PYTHONIOENCODING': 'cp1252',
                'PYTHONDONTWRITEBYTECODE': '1',
                'CLAUDE_PLUGIN_DATA': str(self.root / 'data'),
                'HOME': str(self.root / 'home'),
                'USERPROFILE': str(self.root / 'home'),
            }
        )
        if mode is not None:
            env[GATE] = mode
        if self.rule is not None:
            env[RULE] = self.rule
        return env

    def run(self, payload: dict, mode: str | None = None, args: list[str] | None = None) -> str:
        proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, *(args or [str(SCRIPT), '--pre-tool-use'])],
            input=json.dumps(payload).encode('utf-8'),
            capture_output=True,
            env=self.env(mode),
            timeout=60,
        )
        assert proc.returncode == 0, proc.stderr
        return proc.stdout.decode('utf-8')

    def payload(self, command: str, tool: str = 'Bash', cwd: Path | None = None) -> dict:
        return {
            'session_id': SESSION,
            'hook_event_name': 'PreToolUse',
            'cwd': str(cwd or self.start),
            'transcript_path': str(self.transcript),
            'tool_name': tool,
            'tool_input': {'command': command},
        }

    def refusal(self, command: str, tool: str = 'Bash', cwd: Path | None = None) -> str:
        """The reason of a deny, '' when the call passes."""
        return reason(self.run(self.payload(command, tool, cwd)))

    def log(self) -> str:
        return ''.join(
            p.read_text(encoding='utf-8') for p in (self.root / 'data').rglob('*.ndjson')
        )


def reason(out: str) -> str:
    if not out.strip():
        return ''
    spec = json.loads(out)['hookSpecificOutput']
    assert spec['hookEventName'] == 'PreToolUse' and spec['permissionDecision'] == 'deny', spec
    return spec['permissionDecisionReason']


@contextlib.contextmanager
def world():
    with tempfile.TemporaryDirectory() as tmp:
        yield World(Path(tmp).resolve())


def link(at: Path, target: Path) -> Path:
    """A link to a folder; a junction on Windows, which needs no privilege."""
    if os.name == 'nt':
        import _winapi

        _winapi.CreateJunction(str(target), str(at))
    else:
        at.symlink_to(target, target_is_directory=True)
    return at


def msys(path: Path) -> str:
    text = path.as_posix()
    return '/' + text[0].lower() + text[2:] if text[1:2] == ':' else text


# ------------------------------------------------------------------- refused


def test_a_leading_cd_out_of_the_start_folder_is_refused_with_the_two_forms():
    with world() as w:
        text = w.refusal(f'cd {w.elsewhere.as_posix()} && git log --oneline -3')
        assert text, 'the call passed'
        assert 'git -C' in text and '( cd ' in text and '&&' in text, text


def test_every_leading_form_that_leaves_is_refused():
    with world() as w:
        far = w.elsewhere.as_posix()
        commands = {
            'semicolon': f'cd {far}; ls',
            'newline': f'cd {far}\nls',
            'or exit': f'cd {far} || exit 1',
            'nothing after it': f'cd {far}',
            'quoted, with a space': f'cd "{w.far_spaced.as_posix()}" && ls',
            'parent': 'cd .. && ls',
            'relative': 'cd ../elsewhere && ls',
            'end of options': f'cd -- {far} && ls',
            'after a comment': f'# look there\ncd {far} && ls',
            'a name that extends the start folder': f'cd {w.sibling.as_posix()} && ls',
            'home': 'cd ~ && ls',
            'the second of two': f'cd sub && cd {far} && ls',
        }
        if os.name == 'nt':
            commands['git bash path'] = f'cd {msys(w.elsewhere)} && ls'
        passed = [name for name, command in commands.items() if not w.refusal(command)]
        assert not passed, f'passed: {passed}'


def test_the_start_folder_comes_from_the_transcript():
    # The session sits in `elsewhere` already; that does not make it the start folder.
    with world() as w:
        command = f'cd {w.sibling.as_posix()} && ls'
        assert w.refusal(command, cwd=w.elsewhere)
        assert w.refusal('cd ../.. && ls', cwd=w.sub)


def test_a_relative_transcript_path_is_read_from_the_payload_folder():
    with world() as w:
        payload = w.payload('cd .. && ls', cwd=w.sub)
        payload['transcript_path'] = '../../transcript.jsonl'
        assert reason(w.run(payload)) == ''


def test_without_a_transcript_the_payload_folder_is_the_start_folder():
    with world() as w:
        payload = w.payload(f'cd {w.elsewhere.as_posix()} && ls')
        del payload['transcript_path']
        assert reason(w.run(payload))


def test_observe_mode_logs_the_refusal_without_the_path_and_prints_nothing():
    with world() as w:
        payload = w.payload(f'cd {w.elsewhere.as_posix()} && ls')
        assert w.run(payload, mode='observe') == ''
        entries = [json.loads(line) for line in w.log().splitlines()]
        assert [e.get('decision') for e in entries] == ['observe-deny'], entries
        assert 'elsewhere' not in w.log(), 'the log holds no command text'


def test_by_default_the_refusal_is_only_logged():
    # Most of the calls it would refuse had not moved the folder, so it observes until
    # its precision is read on real sessions. An unknown value observes too.
    for rule in (None, 'observe', 'yes'):
        with world() as w:
            w.rule = rule
            assert w.run(w.payload(f'cd {w.elsewhere.as_posix()} && ls')) == '', rule
            entries = [json.loads(line) for line in w.log().splitlines()]
            assert [e.get('decision') for e in entries] == ['observe-deny'], (rule, entries)
            assert 'elsewhere' not in w.log(), 'the log holds no command text'
    with world() as w:
        w.rule = '0'
        assert w.run(w.payload(f'cd {w.elsewhere.as_posix()} && ls')) == '' and not w.log()


def test_a_call_from_a_subagent_passes():
    # A subagent's folder is set back after each call: there is no harm to prevent.
    with world() as w:
        payload = {**w.payload(f'cd {w.elsewhere.as_posix()} && ls'), 'agent_id': 'a1b2c3'}
        assert w.run(payload) == '' and not w.log()
        assert reason(w.run({**payload, 'agent_id': ''})), 'an empty id is the main session'


def test_the_wired_hook_refuses():
    # The entry as hooks.json gives it, with this interpreter in place of `uv run python`.
    with world() as w:
        groups = json.loads(HOOKS_JSON.read_text(encoding='utf-8'))['hooks']['PreToolUse']
        outs = []
        for group in groups:
            for hook in group['hooks']:
                args = [a.replace('${CLAUDE_PLUGIN_ROOT}', str(PLUGIN)) for a in hook['args']]
                if 'Bash' in group['matcher'].split('|') and 'series_guard.py' in ' '.join(args):
                    script = args[args.index('python') + 1 :]
                    outs.append(w.run(w.payload(f'cd {w.elsewhere.as_posix()} && ls'), args=script))
        assert len(outs) == 1, f'{len(outs)} Bash entries run the guard'
        assert reason(outs[0])


def test_the_readme_describes_the_refusal():
    flat = ' '.join(README.read_text(encoding='utf-8').split())
    assert 'leading `cd`' in flat and '( cd "<folder>" && ' in flat


# -------------------------------------------------------------------- passes


def test_ordinary_commands_pass():
    with world() as w:
        far = w.elsewhere.as_posix()
        commands = {
            'subshell': f'( cd {far} && ls )',
            'subshell, no spaces': f'(cd {far} && ls)',
            'git -C': f'git -C {far} log -1',
            'inside': f'cd {w.sub.as_posix()} && ls',
            'relative, inside': 'cd sub && ls',
            'out and back inside': 'cd sub/../sub && ls',
            'a chain that stays': 'cd sub && cd .. && ls',
            'quoted, with a space': f'cd "{w.spaced.as_posix()}" && ls',
            'the start folder': f'cd {w.start.as_posix()} && ls',
            'the start folder, trailing slash': f'cd {w.start.as_posix()}/ && ls',
            'a worktree under it': f'cd {w.worktree.as_posix()} && git status',
            'pushd': f'pushd {far} && ls && popd',
            'not leading': f'ls && cd {far}',
            'cd -': 'cd - && ls',
            'cd alone': 'cd',
            'cd alone, then a command': 'cd && ls',
            'an unread variable': 'cd "$PROJECT" && ls',
            'a command substitution': 'cd "$(git rev-parse --show-toplevel)" && ls',
            'an unquoted substitution': 'cd $(git rev-parse --show-toplevel) && ls',
            'in a substitution': f'here=$(cd {far} && pwd); echo "$here"',
            'in a pipeline': f'cd {far} | cat',
            'in the background': f'cd {far} & ls',
            'in a child shell': f'bash -c "cd {far} && ls"',
            'quoted text': f'git commit -m "cd {far} && ls"',
            'heredoc text': f'cat <<EOF\ncd {far} && ls\nEOF',
            'another program': f'cdk deploy {far}',
        }
        if os.name == 'nt':
            commands['another case'] = f'cd {w.sub.as_posix().upper()} && ls'
            commands['git bash path'] = f'cd {msys(w.sub)} && ls'
        refused = [name for name, command in commands.items() if w.refusal(command)]
        assert not refused, f'refused: {refused}'


def test_powershell_calls_pass():
    with world() as w:
        for command in (
            f"Set-Location '{w.elsewhere}'; ls",
            f'cd "{w.elsewhere}"; ls',
            f"Push-Location '{w.elsewhere}'; ls; Pop-Location",
            'Set-Location sub; ls',
        ):
            assert not w.refusal(command, tool='PowerShell'), command


def test_the_way_back_to_the_start_folder_passes():
    with world() as w:
        assert not w.refusal(f'cd {w.start.as_posix()} && ls', cwd=w.elsewhere)
        assert not w.refusal('cd .. && ls', cwd=w.sub)


def test_a_folder_reached_by_a_link_is_compared_by_both_names():
    with world() as w:
        to_start = link(w.root / 'linked', w.start)
        assert not w.refusal(f'cd {to_start.as_posix()} && ls'), 'a link to the start folder'
        assert not w.refusal(f'cd {to_start.as_posix()}/sub && ls')
        to_far = link(w.start / 'out', w.elsewhere)
        assert not w.refusal(f'cd {to_far.as_posix()} && ls'), 'inside as written'


def test_a_link_out_of_the_start_folder_is_refused():
    with world() as w:
        to_far = link(w.root / 'linked', w.elsewhere)
        assert w.refusal(f'cd {to_far.as_posix()} && ls')


def test_a_relative_target_resolves_against_the_folder_the_chain_reached():
    with world() as w:
        assert not w.refusal('cd sub && cd .. && ls')
        assert w.refusal('cd sub && cd ../.. && ls')


def test_a_cd_inside_the_folder_the_session_is_in_passes():
    # A session the harness itself moved is not refused inside its new folder.
    with world() as w:
        assert not w.refusal('cd inner && ls', cwd=w.elsewhere)


def test_a_call_from_another_harness_passes():
    # Whether a `cd` outlives the call there is not measured, so nothing is refused.
    with world() as w:
        command = f'cd {w.elsewhere.as_posix()} && ls'
        payload = w.payload(command, tool='shell')
        payload['tool_profile'] = {'name': 'shell', 'input': {'command': command}}
        payload['toolframe'] = {'shell': '/usr/bin/bash'}
        assert w.run(payload) == ''


def test_the_off_switch_and_an_unreadable_folder_pass():
    with world() as w:
        payload = w.payload(f'cd {w.elsewhere.as_posix()} && ls')
        assert w.run(payload, mode='0') == ''
        del payload['transcript_path'], payload['cwd']
        assert w.run(payload) == '', 'no folder to compare with: the call passes'


def test_the_form_in_parentheses_is_still_read_by_the_series_rule():
    with world() as w:
        config = w.elsewhere / '.git' / 'config'
        config.parent.mkdir()
        config.write_text(
            '[remote "origin"]\n\turl = https://github.com/o/r.git\n', encoding='utf-8'
        )
        created = w.payload('gh pr create -R o/r --fill')
        created['hook_event_name'] = 'PostToolUse'
        created['tool_response'] = {'stdout': 'https://github.com/o/r/pull/1', 'stderr': ''}
        w.run(created, args=[str(SCRIPT), '--post-tool-use'])
        text = w.refusal(f'( cd {w.elsewhere.as_posix()} && gh pr create --fill )')
        assert 'KEEL_SERIES' in text, text or 'the second create passed'


# ------------------------------------------ shapes the section's rules decide


def test_a_call_that_runs_in_the_background_passes():
    with world() as w:
        payload = w.payload(f'cd {w.elsewhere.as_posix()} && npm start')
        payload['tool_input']['run_in_background'] = True
        assert not reason(w.run(payload))
        payload['tool_input']['run_in_background'] = False
        assert reason(w.run(payload))


def test_everyday_forms_pass():
    with world() as w:
        far = w.elsewhere.as_posix()
        commands = {
            'the folder itself': 'cd . && ls',
            'dot slash': 'cd ./sub && ls',
            'the folder of a script': 'cd "$(dirname "$0")" && ls',
            'backticks': 'cd `git rev-parse --show-toplevel` && ls',
            'a variable in braces': 'cd "${PROJECT_DIR}/sub" && ls',
            'a chain after an unread folder': 'cd "$PROJECT" && cd .. && ls',
            'an empty argument': 'cd "" && ls',
            "another user's home": 'cd ~someone && ls',
            'a pattern': f'cd {far}* && ls',
            'after an export': f'export X=1 && cd {far} && ls',
            'after an assignment': f'X=1 cd {far} && ls',
            'after set -e': f'set -e; cd {far}; ls',
            'in a condition': f'if cd {far}; then ls; fi',
            'a subshell after a cd that stays': f'cd sub && ( cd {far} && ls )',
            'inside, or stop': 'cd sub || exit 1',
            'over several lines': 'cd sub\n\ncd ..\nls',
            'no program of that name in Bash': f'Set-Location {far}; ls',
        }
        refused = [name for name, command in commands.items() if w.refusal(command)]
        assert not refused, f'refused: {refused}'


def test_everyday_forms_that_leave_are_refused():
    with world() as w:
        far = w.elsewhere.as_posix()
        commands = {
            'an error hidden': f'cd {far} 2>/dev/null && ls',
            'a pipeline after it': f'cd {far} && ls 2>&1 | tail -3',
            'the first of two that fails': f'cd sub || cd {far}',
            'out and back': f'cd {far} && ls && cd {w.start.as_posix()}',
            'an option': f'cd -P {far} && ls',
            'indented, after a blank line': f'\n  cd {far} && ls',
            'past an alias': f'\\cd {far} && ls',
            'home by its variable': 'cd "$HOME" && ls',
            'under home by its variable': 'cd $HOME/x && ls',
            'relative to home': 'cd && cd x && ls',
            'after an unread folder': f'cd "$PROJECT" && cd {far} && ls',
            'the root': 'cd / && ls',
        }
        if os.name == 'nt':
            commands['a drive in Git Bash'] = f'cd /{w.start.drive[0].lower()} && ls'
        passed = [name for name, command in commands.items() if not w.refusal(command)]
        assert not passed, f'passed: {passed}'


def test_the_second_of_two_alternatives_starts_where_the_first_did():
    # `cd a || cd b`: b is tried only when a was not reached.
    with world() as w:
        command = 'cd ../../../sub || cd ../../../other && ls'
        assert not w.refusal(command, cwd=w.worktree)
        assert w.refusal('cd sub || cd ../sub && ls'), 'read from the start folder, not from sub'


def test_the_temporary_folder_of_git_bash_is_read_as_the_system_one():
    # Git Bash mounts the user's temporary folder at /tmp, and the fixtures live there.
    if os.name != 'nt':
        return
    with world() as w:
        temp = Path(os.environ['TEMP']).resolve()
        if not w.start.is_relative_to(temp):
            return
        start = '/tmp/' + w.start.relative_to(temp).as_posix()  # noqa: S108 - text of a command
        assert not w.refusal(f'cd {start}/sub && ls')
        assert w.refusal(f'cd {start}/../elsewhere && ls')


def test_a_start_folder_that_is_a_link_holds_its_real_path():
    with world() as w:
        linked = link(w.root / 'linked', w.start)
        payload = w.payload(f'cd {w.sub.as_posix()} && ls', cwd=linked)
        del payload['transcript_path']
        assert not reason(w.run(payload))


def test_a_link_into_the_current_folder_passes():
    # The session sits outside its start folder, and the target reaches it by another name.
    with world() as w:
        linked = link(w.root / 'linked', w.elsewhere)
        assert not w.refusal(f'cd {linked.as_posix()}/inner && ls', cwd=w.elsewhere)


def test_a_network_target_is_compared_only_as_written():
    # Resolving a server that does not answer can outlast the hook's time limit.
    if os.name != 'nt':
        return
    guard = _guard()
    asked, kept = [], (os.path.realpath, os.path.samefile)
    with world() as w:
        payload = w.payload('cd //server.invalid/share/x && ls')
        inside = w.payload('cd sub && ls', cwd=Path('//server.invalid/share'))
        os.path.realpath = lambda path, **_: asked.append(path) or str(path)
        os.path.samefile = lambda one, other: asked.append(one) or False
        try:
            assert guard.leaving_cd(payload) is not None
            assert guard.leaving_cd(inside) is None
        finally:
            os.path.realpath, os.path.samefile = kept
    assert not asked, asked


def test_the_reason_names_both_folders_as_bash_reads_them():
    with world() as w:
        text = w.refusal(f'cd sub && cd "{w.far_spaced}" && ls')
        for folder in (w.far_spaced, w.start):
            assert f'"{folder.as_posix()}"' in text, text
        assert '\\' not in text, text


def _bash() -> str:
    """The Bash of the Bash tool; on Windows, Git's, since the one in System32 is WSL's."""
    if os.name != 'nt':
        found = shutil.which('bash')
    else:
        folders = Path(shutil.which('git') or '').resolve().parents
        paths = (folder / 'bin' / 'bash.exe' for folder in folders)
        found = next((str(path) for path in paths if path.is_file()), None)
    assert found, 'no bash'
    return found


def test_the_forms_the_reason_gives_run_in_bash_and_move_nothing():
    # Filled in from the reason itself, on commands that end in a heredoc and in a comment.
    with world() as w:
        text = w.refusal(f'cd "{w.far_spaced.as_posix()}" && ls')
        assert 'closing parenthesis on its own line' in text, text
        group = re.search(r'`(\( cd [^`]* \))`', text).group(1)
        git = re.search(r'`(git -C [^`]* \.\.\.)`', text).group(1)
        heredoc = "<<'EOF'\nfrom the text\nEOF"
        commands = (
            group.replace('<command> )', f'cat {heredoc}\n)'),
            group.replace('<command> )', 'basename "$PWD" # the folder\n)'),
            git.replace('...', f'hash-object --stdin {heredoc}'),
        )
        script = f'cd "{w.start.as_posix()}"\nstart=$PWD\n'
        for command in commands:
            script += command.replace('<folder>', w.far_spaced.as_posix())
            script += '\n[ "$PWD" = "$start" ] && echo stayed\n'
        proc = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [_bash(), '--noprofile', '--norc', '-s'],
            input=script.encode('utf-8'),
            capture_output=True,
            timeout=60,
        )
        lines = proc.stdout.decode('utf-8').splitlines()
        assert not proc.stderr and proc.returncode == 0, proc.stderr
        assert lines[:4] == ['from the text', 'stayed', w.far_spaced.name, 'stayed'], lines
        assert len(lines[4]) == 40 and lines[5:] == ['stayed'], lines


def test_the_log_line_holds_these_fields_and_no_other():
    for rule, decision in (('deny', 'deny'), (None, 'observe-deny')):
        with world() as w:
            w.rule = rule
            w.run(w.payload(f'cd {w.elsewhere.as_posix()} && ls'))
            (entry,) = (json.loads(line) for line in w.log().splitlines())
            assert re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d', entry.pop('ts'))
            assert entry == {
                'session': SESSION,
                'event': 'PreToolUse',
                'tool': 'Bash',
                'rule': 'leading-cd',
                'decision': decision,
            }, entry


def test_observe_mode_still_runs_the_series_rule():
    with world() as w:
        created = w.payload('gh pr create -R o/r --fill')
        created['hook_event_name'] = 'PostToolUse'
        created['tool_response'] = {'stdout': 'https://github.com/o/r/pull/1', 'stderr': ''}
        w.run(created, args=[str(SCRIPT), '--post-tool-use'])
        command = f'cd {w.elsewhere.as_posix()} && gh pr create -R o/r'
        assert w.run(w.payload(command), mode='observe') == ''
        entries = [json.loads(line) for line in w.log().splitlines()]
        seen = [(e['decision'], e.get('rule'), e.get('repo')) for e in entries]
        assert seen == [
            ('record', None, 'o/r'),
            ('observe-deny', 'leading-cd', None),
            ('observe-deny', None, 'o/r'),
        ], entries


def _guard():
    for name in (GATE, RULE):
        os.environ.pop(name, None)
    if str(PLUGIN / 'hooks') not in sys.path:
        sys.path.insert(0, str(PLUGIN / 'hooks'))
    import series_guard

    return series_guard


def test_the_transcript_is_read_only_when_a_leading_cd_leaves_the_current_folder():
    guard = _guard()
    read, kept = [], guard.start_cwd
    guard.start_cwd = lambda path: read.append(path) or kept(path)
    try:
        with world() as w:
            far = w.elsewhere.as_posix()
            for command in ('ls', f'( cd {far} && ls )', f'ls && cd {far}', 'cd sub && ls'):
                assert guard.handle_pre_tool_use(w.payload(command)) is None, command
                assert not read, command
            assert guard.handle_pre_tool_use(w.payload('cd .. && ls', cwd=w.sub)) is None
            assert len(read) == 1, read
    finally:
        guard.start_cwd = kept


def test_a_command_with_no_leading_cd_is_not_lexed():
    guard = _guard()
    read, kept = [], guard.statements
    guard.statements = lambda *args: read.append(args) or kept(*args)
    try:
        with world() as w:
            for command in ('ls', f'( cd {w.elsewhere.as_posix()} && ls )', '# cd x\nls', 'cdk ls'):
                assert guard.handle_pre_tool_use(w.payload(command)) is None, command
            assert not read, read
            assert guard.handle_pre_tool_use(w.payload('cd sub && ls')) is None
            assert len(read) == 1, read
    finally:
        guard.statements = kept


def test_the_start_folder_is_read_as_the_anchor_script_reads_it():
    scripts = PLUGIN / 'skills' / 'compaction-survival' / 'scripts'
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    import anchor_inject

    guard = _guard()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'transcript.jsonl'
        texts = (
            '',
            'not json\n{"cwd": "first"}\n{"cwd": "second"}\n',
            '[1]\n{"cwd": 3}\n{"cwd": ""}\n{"cwd": "late"}',
            '{"type": "user"}\n',
        )
        for text in texts:
            path.write_text(text, encoding='utf-8')
            assert guard.start_cwd(str(path)) == anchor_inject.start_cwd(str(path)), text
        assert guard.start_cwd(str(path)) is None
        for value in (None, '', 7, str(Path(tmp) / 'absent.jsonl'), tmp):
            assert guard.start_cwd(value) is None and anchor_inject.start_cwd(value) is None, value


# ------------------------------------------------ the rule's own mode, subagents


def _leading(w: World) -> list[str]:
    """The decisions the log holds for this rule."""
    entries = [json.loads(line) for line in w.log().splitlines()]
    return [e['decision'] for e in entries if e.get('rule') == 'leading-cd']


def test_only_deny_refuses_and_the_series_switch_comes_first():
    cases = {
        (None, 'DENY'): (False, ['observe-deny']),
        (None, 'on'): (False, ['observe-deny']),
        (None, 'deny'): (True, ['deny']),
        ('observe', 'deny'): (False, ['observe-deny']),
        ('observe', '0'): (False, []),
        ('0', 'deny'): (False, []),
        ('0', None): (False, []),
    }
    for (series, rule), expected in cases.items():
        with world() as w:
            w.rule = rule
            text = reason(w.run(w.payload(f'cd {w.elsewhere.as_posix()} && ls'), mode=series))
            assert (bool(text), _leading(w)) == expected, (series, rule, text, _leading(w))


def test_an_observed_cd_leaves_the_series_rule_denying():
    for rule, logged in ((None, ['observe-deny']), ('0', [])):
        with world() as w:
            w.rule = rule
            created = w.payload('gh pr create -R o/r --fill')
            created['hook_event_name'] = 'PostToolUse'
            created['tool_response'] = {'stdout': 'https://github.com/o/r/pull/1', 'stderr': ''}
            w.run(created, args=[str(SCRIPT), '--post-tool-use'])
            text = w.refusal(f'cd {w.elsewhere.as_posix()} && gh pr create -R o/r')
            assert 'KEEL_SERIES' in text and _leading(w) == logged, (rule, text, w.log())


def test_only_an_agent_id_that_is_a_non_empty_string_marks_a_subagent():
    with world() as w:
        payload = w.payload(f'cd {w.elsewhere.as_posix()} && ls')
        for value in (None, 7, ['a1b2']):
            assert reason(w.run({**payload, 'agent_id': value})), value
        # A main session started with an agent sends `agent_type` alone.
        assert reason(w.run({**payload, 'agent_type': 'Explore'}))
        w.rule = None
        before = w.log()
        assert w.run({**payload, 'agent_id': 'a1b2'}) == '' and w.log() == before


def test_the_known_false_match_is_the_one_the_readme_names():
    # `&` runs the whole list in a subshell, so this `cd` moves nothing.
    with world() as w:
        assert w.refusal(f'cd {w.elsewhere.as_posix()} && npm start &')
    assert '`cd <folder> && server &`' in ' '.join(README.read_text(encoding='utf-8').split())


if __name__ == '__main__':
    test_a_leading_cd_out_of_the_start_folder_is_refused_with_the_two_forms()
    test_every_leading_form_that_leaves_is_refused()
    test_the_start_folder_comes_from_the_transcript()
    test_a_relative_transcript_path_is_read_from_the_payload_folder()
    test_without_a_transcript_the_payload_folder_is_the_start_folder()
    test_observe_mode_logs_the_refusal_without_the_path_and_prints_nothing()
    test_by_default_the_refusal_is_only_logged()
    test_a_call_from_a_subagent_passes()
    test_the_wired_hook_refuses()
    test_the_readme_describes_the_refusal()
    test_ordinary_commands_pass()
    test_powershell_calls_pass()
    test_the_way_back_to_the_start_folder_passes()
    test_a_folder_reached_by_a_link_is_compared_by_both_names()
    test_a_link_out_of_the_start_folder_is_refused()
    test_a_relative_target_resolves_against_the_folder_the_chain_reached()
    test_a_cd_inside_the_folder_the_session_is_in_passes()
    test_a_call_from_another_harness_passes()
    test_the_off_switch_and_an_unreadable_folder_pass()
    test_the_form_in_parentheses_is_still_read_by_the_series_rule()
    test_a_call_that_runs_in_the_background_passes()
    test_everyday_forms_pass()
    test_everyday_forms_that_leave_are_refused()
    test_the_second_of_two_alternatives_starts_where_the_first_did()
    test_the_temporary_folder_of_git_bash_is_read_as_the_system_one()
    test_a_start_folder_that_is_a_link_holds_its_real_path()
    test_a_link_into_the_current_folder_passes()
    test_a_network_target_is_compared_only_as_written()
    test_the_reason_names_both_folders_as_bash_reads_them()
    test_the_forms_the_reason_gives_run_in_bash_and_move_nothing()
    test_the_log_line_holds_these_fields_and_no_other()
    test_observe_mode_still_runs_the_series_rule()
    test_the_transcript_is_read_only_when_a_leading_cd_leaves_the_current_folder()
    test_a_command_with_no_leading_cd_is_not_lexed()
    test_the_start_folder_is_read_as_the_anchor_script_reads_it()
    test_only_deny_refuses_and_the_series_switch_comes_first()
    test_an_observed_cd_leaves_the_series_rule_denying()
    test_only_an_agent_id_that_is_a_non_empty_string_marks_a_subagent()
    test_the_known_false_match_is_the_one_the_readme_names()
    print('ok: a leading cd out of the start folder is refused and ordinary commands pass')
