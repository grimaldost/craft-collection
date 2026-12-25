# Base gate run - 1be3d81, 2026-12-25

A copy of the outputs, with folder paths removed. The repository checks are green on the base; each judge
of new behaviour is red there, and the first three FAIL lines of each are only the empty branch.

## repo-suite-and-gates: exit 0

```
python 3.14.3 workers 4
GATE rc=0 9.2s scripts/lint_register.py
GATE rc=0 4.8s scripts/validate_plugins.py
GATE rc=0 4.7s scripts/word_budget.py
GATE rc=0 4.6s scripts/gen_agents_md.py --check
GATE rc=0 6.8s scripts/check_gate_claims.py
GATE rc=0 7.7s scripts/ascii_runtime_lint.py
GATE rc=0 7.7s scripts/subprocess_encoding_lint.py
GATE rc=0 5.2s uvx --python 3.14.3 ruff@0.16.8 check .
GATE rc=0 3.0s uvx --python 3.14.3 ruff@0.16.8 format --check .
--- modules 91, failed in the shared run 0, bad after rerun 0: []
TOTAL rc=0 in 1186s
```

## judge-pr01: exit 1, 5 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL b saw the marker: a's verdict and reason arrived while b ran
FAIL a: verdict, stdout, stderr, then the next verdict
FAIL sentinel rule and summary kept
FAIL red proof: evals/harness/test_run_tests.py fails on the base (ok: run_tests gate checks passed)
```

## judge-pr02: exit 1, 27 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL session-workflow: CHANGELOG opens with [Unreleased]
FAIL release discipline finds only the unmoved version: ['release discipline: no plugin files touched']
FAIL Cursor: iso
FAIL Cursor: clock
FAIL Cursor: source
FAIL Cursor: another session
FAIL Cursor: read again
FAIL Cursor: one line per track
FAIL Cursor: who acts
FAIL Parallel tracks: never in the invariants
FAIL Parallel tracks: first
FAIL In-flight: subagent
FAIL In-flight: shell
FAIL In-flight: session
FAIL In-flight: terminal
FAIL In-flight: owes
FAIL In-flight: command
FAIL In-flight: unverified
FAIL In-flight: restart
FAIL In-flight: verdict
FAIL In-flight: commit
FAIL Cursor: a track line carries no Step N
FAIL /anchor recipe: proves
FAIL /anchor recipe: never in the invariants
FAIL /anchor recipe: --step is scoped to a run with one track
FAIL red proof: plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_spec_disciplines.py fails on the base (ok: the anchor spec names the disciplines in force an
```

## judge-pr03: exit 1, 38 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL session-workflow: CHANGELOG opens with [Unreleased]
FAIL release discipline finds only the unmoved version: ['release discipline: no plugin files touched']
FAIL keel: one row per id, sorted by prefix, number: ['T3a']
FAIL no "not read" note; count
FAIL newest status and its document
FAIL an unlisted folder keeps id + description keying
FAIL --table prints 6 rows and says so: 0 ''
FAIL --table prints 6 rows and says so: 0 '  T3a  proposed   set by 2026-01-01-triage-x\n1 open row(s)\n'
FAIL home of SW7a: None
FAIL home of SW10a: None
FAIL home of SW11a: None
FAIL home of SW12a: None
FAIL home of T3a: None
FAIL home of W2: None
FAIL promotion cut at a word, within 160 characters: 0
FAIL promotion and document of the newest statement
FAIL keel E4a: one row []
FAIL keel Q5b: one row []
FAIL keel W6c: one row []
FAIL keel SW3: one row []
FAIL convoy B38 stays open when a later table ends in a note
FAIL cross-prefix successor closes, decision id does not, waiting is open: []
FAIL Home header and same file, X: ['', '', '', '', '']
FAIL empty home and escaped pipe: ['', '', '', '', '']
FAIL craft-collection keying kept: ['T5a', 'T5a', 'T70a']
FAIL untriaged lists only the uncovered report, not the stale index: []
FAIL none untriaged: a sentence, exit 0
FAIL an uncovered report with no finding is named: ''
FAIL usage errors exit 2 with the usage line: [(2, '', 'error: no such doc: --untriaged\n'), (2, '', 'error: no such doc: --table\n')]
FAIL old reader note gone
FAIL usage names the options
FAIL mechanics.md says to paste the table
FAIL real keel folder: 0 SW rows, none twice
FAIL real craft-collection table: None rows
FAIL mechanics.md no longer says T<n>
FAIL a routed row of any prefix is read
FAIL red proof: plugins/session-workflow/skills/feedback-triage/scripts/test_triage_audit.py fails on the base (ok: all triage_audit tests passed)
```

## judge-pr04: exit 1, 21 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL session-workflow: CHANGELOG opens with [Unreleased]
FAIL release discipline finds only the unmoved version: ['release discipline: no plugin files touched']
FAIL output field: Could not verify
FAIL output field: Candidate ranking
FAIL artifact: copy without the recommendation and per-option verdicts
FAIL synthesis starts from Could not verify
FAIL re-review: changed
FAIL re-review: fresh reviewer
FAIL re-review: the difference between versions
FAIL security lens: security
FAIL security lens: defensive
FAIL security lens: source
FAIL security lens: asset
FAIL security lens: missing control
FAIL security lens: no exploitation
FAIL security lens: inside
FAIL phase briefs: constraint rule in How a brief uses a phase
FAIL rule stated once
FAIL red proof: scripts/test_review_panel_text.py fails on the base (ok: review-panel keeps its hand-off trigger and its one-reviewer default)
FAIL red proof: scripts/test_phase_briefs_text.py fails on the base (ok: phase-briefs cites only resolvable skills and carries its closing block)
```

## judge-pr05: exit 1, 16 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL humblepowers: CHANGELOG opens with [Unreleased]
FAIL release discipline finds only the unmoved version: ['release discipline: no plugin files touched']
FAIL claims table: relay row, any channel
FAIL claims table: operation applied
FAIL claims table: emitted output on its real target
FAIL claims table: claim handed on or recorded
FAIL claims table: requirements
FAIL wording section moved
FAIL T95a
FAIL T71b
FAIL recommendation is a claim
FAIL T296a sentence
FAIL T296a in its own commit
FAIL scripts/test_humblepowers_text.py exists
FAIL scripts/test_humblepowers_text.py exists
```

## judge-pr06: exit 1, 7 FAIL lines

```
FAIL branch is cut from the base and has commits
FAIL experiment-discipline: CHANGELOG opens with [Unreleased]
FAIL release discipline finds only the unmoved version: ['release discipline: no plugin files touched']
FAIL names the planned intervals
FAIL old claim gone
FAIL no line over 100
FAIL one test file changed: []
```
