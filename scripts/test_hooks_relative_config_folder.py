"""The governed files are found also when a variable gives the configuration folder as relative.

Contract under test. `CLAUDE_CONFIG_DIR`, and `SESSION_WORKFLOW_GOVERNED_HOME` before it, may hold
a relative path. It is relative to the project, where the harness was started, and not to the
folder the script runs in, which is the plugin's. `CLAUDE_PROJECT_DIR` names the project; a harness
that does not set it leaves the event's `cwd`. The gate refuses a write to a governed file of
that folder, named by its whole path or from the project, and lets a write to another file of the
project pass. A gate that looked for the folder in the plugin would find no governed file, and
let every write pass without a word. The notice of a change to `CLAUDE.md` reads the same folder.

The hooks are started by their whole command, as `hooks.json` writes it, and what is read is
their answer to the harness: a refusal, a line of context or nothing.

Stdlib-runnable: `python scripts/test_hooks_relative_config_folder.py` prints `ok:`. It needs
`uv`.
"""

from __future__ import annotations

import itertools
import sys
from pathlib import Path

from test_hooks_folder_python import (
    HOOKS,
    Answer,
    World,
    _each,
    context,
    denial,
    payload,
    world,
)

GATE = 'PreToolUse owner_acts_gate.py --pre-tool-use'
NOTICE_START = 'SessionStart governance_notice.py --session-start'
NOTICE_PROMPT = 'UserPromptSubmit governance_notice.py --prompt-submit'
CONFIG = 'CLAUDE_CONFIG_DIR'
OVERRIDE = 'SESSION_WORKFLOW_GOVERNED_HOME'
FOLDER = 'tools/assistant'  # the configuration folder, from the project
GOVERNED = ('CLAUDE.md', 'settings.json')


def _start(w: World, key: str, event: dict, folder: Path | None = None) -> Answer:
    hook = HOOKS[key]
    return w.run(hook.as_shipped(), event, hook.folder, folder or w.repo)


def _write_to(w: World, path: str, folder: Path | None = None) -> Answer:
    """The gate's answer to a write, with the session and the process in `folder`, by default
    the project."""
    given = {'file_path': path, 'content': '{}\n'}
    event = payload(w, 'PreToolUse', tool_name='Write', tool_input=given)
    return _start(w, GATE, {**event, 'cwd': str(folder or w.repo)}, folder)


def _given(w: World, variable: str, value: str, project: bool = True) -> Path:
    """The configuration folder in the project, named by `variable` as `value`. The override is
    set beside another CLAUDE_CONFIG_DIR, which it goes before. Without `project`, the harness
    sets no CLAUDE_PROJECT_DIR."""
    folder = w.repo / FOLDER
    for name in GOVERNED:
        w.write(folder / name, '{}\n')
    w.extra = {variable: value}
    if not project:
        w.extra['CLAUDE_PROJECT_DIR'] = None
    assert w.env().get('CLAUDE_PROJECT_DIR') == (str(w.repo) if project else None)
    return folder


def _not_refused(variable: str, name: str, whole: bool, project: bool = True) -> str | None:
    with world() as w:
        file = _given(w, variable, FOLDER, project) / name
        answer = _write_to(w, str(file) if whole else f'{FOLDER}/{name}')
    if answer.status == 0 and name in denial(answer):
        return None
    return f'- {variable}, {name} by its {"whole" if whole else "relative"} path: {answer}'


def _not_let_through(variable: str, path: str, project: bool = True) -> str | None:
    with world() as w:
        _given(w, variable, FOLDER, project)
        w.write(w.repo / path, '{}\n')
        answer = _write_to(w, path)
    return None if answer == Answer(0, '', '') else f'- {variable}, {path}: {answer}'


def _not_announced(variable: str, project: bool) -> str | None:
    """A change to CLAUDE.md between the start of a session and its next prompt."""
    with world() as w:
        file = _given(w, variable, FOLDER, project) / 'CLAUDE.md'
        started = _start(w, NOTICE_START, payload(w, 'SessionStart', source='startup'))
        w.write(file, '# rules, second version\n')
        answer = _start(w, NOTICE_PROMPT, payload(w, 'UserPromptSubmit', prompt='go on'))
    if started == Answer(0, '', '') and 'CLAUDE.md' in context(answer):
        return None
    return f'- {variable}, {"a" if project else "no"} project: {started} and {answer}'


# ------------------------------------------------------------------------ cases


def test_a_relative_config_folder_is_guarded():
    _each([(CONFIG, name, whole) for name in GOVERNED for whole in (True, False)], _not_refused)


def test_a_relative_override_is_guarded():
    _each([(OVERRIDE, name, whole) for name in GOVERNED for whole in (True, False)], _not_refused)


def test_another_file_of_the_project_passes():
    """One beside the governed files, and one of the same name elsewhere in the project."""
    paths = (f'{FOLDER}/notes.json', 'settings.json')
    _each([(variable, path) for variable in (CONFIG, OVERRIDE) for path in paths], _not_let_through)


def test_without_a_project_the_folder_of_the_event_is_the_start():
    cases = itertools.product((CONFIG, OVERRIDE), GOVERNED, (True, False), (False,))
    _each(list(cases), _not_refused)


def test_without_a_project_another_file_passes():
    paths = (f'{FOLDER}/notes.json', 'settings.json')
    _each([(CONFIG, path, False) for path in paths], _not_let_through)


def test_the_project_goes_before_the_folder_of_the_event():
    """A session below the project: the governed folder is the project's, and a folder of the
    same name where the session is now is not."""
    with world() as w:
        governed = _given(w, CONFIG, FOLDER) / 'CLAUDE.md'
        other = w.write(w.sub / FOLDER / 'CLAUDE.md', '# notes\n')
        answer = _write_to(w, str(governed), w.sub)
        assert answer.status == 0 and 'CLAUDE.md' in denial(answer), answer
        answer = _write_to(w, str(other), w.sub)
        assert answer == Answer(0, '', ''), answer


def test_a_change_to_the_rules_is_announced():
    _each([(v, project) for v in (CONFIG, OVERRIDE) for project in (True, False)], _not_announced)


def test_a_whole_config_folder_is_guarded():
    for name in GOVERNED:
        with world() as w:
            folder = w.repo / FOLDER
            _given(w, CONFIG, str(folder))
            for path in (str(folder / name), f'{FOLDER}/{name}'):
                answer = _write_to(w, path)
                assert answer.status == 0 and name in denial(answer), (path, answer)


def main() -> int:
    cases = [case for name, case in globals().items() if name.startswith('test_')]
    failed = 0
    for case in cases:
        try:
            case()
        except AssertionError as exc:
            failed += 1
            print(f'FAIL {case.__name__}: {exc}')
    if failed:
        print(f'{failed} of {len(cases)} cases failed')
        return 1
    print('ok: a configuration folder given as relative is the one in the project')
    return 0


if __name__ == '__main__':
    sys.exit(main())
