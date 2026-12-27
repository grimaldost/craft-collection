# Base gate run - 290e08e, 2026-12-27

A copy of the outputs, with folder paths removed. The base is `main` at 106003f and the commits of this spec. The repository
checks are green on it; each judge of new behaviour is red there. The lines on the branch, on `[Unreleased]` and on the
version only say that the branch is empty; the others are the behaviour that is missing. The judges of PR03 and PR05 stop with
an error where they need the files of PR01 and PR02. The whole suite runs in CI, not here.

## gates-and-touched-tests: exit 0

```
GATE rc=0 2.3s scripts/lint_register.py
GATE rc=0 1.3s scripts/validate_plugins.py
GATE rc=0 0.4s scripts/word_budget.py
GATE rc=0 0.5s scripts/gen_agents_md.py --check
GATE rc=0 2.2s scripts/check_gate_claims.py
GATE rc=0 2.5s scripts/ascii_runtime_lint.py
GATE rc=0 1.3s scripts/subprocess_encoding_lint.py
GATE rc=0 2.9s uvx --python 3.14.3 ruff@0.16.8 check .
GATE rc=0 2.1s uvx --python 3.14.3 ruff@0.16.8 format --check .
PASS 6.9s plugins\session-workflow\hooks\test_final_block_gate.py
PASS 0.3s scripts\test_phase_briefs_text.py
PASS 0.2s scripts\test_step_digest_text.py
--- modules 3, failed in the shared run 0, bad after rerun 0: []
TOTAL rc=0 in 15s
```

## judge-pr01: exit 1, 4 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL session-workflow: CHANGELOG opens with [Unreleased]
FAIL release discipline finds only the unmoved version: ['release discipline: no plugin files touched']
FAIL report_form.py exists
```

## judge-pr02: exit 1, 4 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL session-workflow: CHANGELOG opens with [Unreleased]
FAIL release discipline finds only the unmoved version: ['release discipline: no plugin files touched']
FAIL panel.py exists
```

## judge-pr03: exit 1, 29 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL session-workflow: CHANGELOG opens with [Unreleased]
FAIL release discipline finds only the unmoved version: ['release discipline: no plugin files touched']
FAIL the next prompt, even a notice, gives it: ''
FAIL two labels with the style are the form
FAIL a fault goes to its own session
FAIL the switch wins over the setting
FAIL field check off: the gate still keeps its list, nothing of the check is written: []
FAIL gate off: the field check still works, no ledger is written
FAIL renamed fields are checked
FAIL back after 25 hours, style True: notice '', owner ''
FAIL told with the gate off too
FAIL numbered decisions are the asks, whatever their words; Ask repeats one: []
FAIL closing lines inside the list work: []
FAIL gate on: both are owed a line: ''
FAIL after a day each is owed a line, not its full text: ''
FAIL a line does not close what the panel holds open
FAIL the session that asked is told the words: ''
FAIL the ask left the list: []
FAIL a later ask with nearly the same words stays: []
FAIL a withdrawal is told with its reason
FAIL opened again: back on the list: []
FAIL told with the gate off
FAIL the advice names the panel commands for an ask it holds: ''
FAIL a session that cited the panel left it out: ''
FAIL nothing to say, nothing printed
FAIL the covering panel is named: "EXIT 2
FAIL a folder below counts, one outside does not, every source speaks
FAIL a linked worktree beside it counts: b''
FileNotFoundError: [WinError 3] The system cannot find the path specified: 'panel.json' -> 'kept.json'
```

## judge-pr04: exit 1, 4 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL session-workflow: CHANGELOG opens with [Unreleased]
FAIL release discipline finds only the unmoved version: ['release discipline: no plugin files touched']
FAIL closing-report.md exists
```

## judge-pr05: exit 1, 22 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL table row word for word: | form | when | what it holds | limit, decisions apart |
FAIL table row word for word: | turn reply | a turn that did work | the four fields | 900
FAIL table row word for word: | notice | something ended and nothing changes for the reade
FAIL table row word for word: | explanation | the reader asks what, why or how | the four
FAIL table row word for word: | program state | asked for; the reader is back after more t
FAIL table row word for word: | closing report | a series ends; a study is delivered; aske
FAIL the four labels in order: [-1, -1, -1, -1]
FAIL rule: labels stay in English
FAIL rule: counts go to the PR or report
FAIL rule: numbered list or None
FAIL rule: three in full with a panel
FAIL rule: without a panel all
FAIL rule: says what a yes takes away
FAIL rule: I chose
FAIL rule: never for money and the rest
FAIL rule: names the decision
FAIL rule: 400
FAIL rule: panel link or path
FAIL rule: settings replace these
FAIL rule: the skill for the report
FAIL the old rule is gone
ModuleNotFoundError: No module named 'report_form'
```
