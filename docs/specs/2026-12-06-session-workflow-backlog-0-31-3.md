# Spec — session-workflow 0.31.3: five corrections from the 2026-12-06 backlog review

- **Date:** 2026-12-06
- **Status:** ready (DoR Part A)
- **Kit:** 0.25.1
- **Audience:** the implementing agents of series `backlog-2026-12-craft-sw`, their reviewers, the owner
- **Rows:** T491a (time half, UNC and device paths), T495a, T418a, T434a, T325a part 1, T311b
- **Output artifact(s):** `plugins/session-workflow/hooks/owner_acts_gate.py`, `plugins/session-workflow/hooks/test_owner_acts_gate.py`, `plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py` and its tests, `plugins/session-workflow/commands/anchor.md`, `plugins/session-workflow/skills/compaction-survival/SKILL.md`, `plugins/session-workflow/skills/context-handoff/references/phase-briefs.md`, `scripts/test_phase_briefs_text.py`, `plugins/session-workflow/README.md`, `plugins/session-workflow/CHANGELOG.md`, `plugins/session-workflow/.claude-plugin/plugin.json`

## Context

On 2026-12-06 the owner asked for the backlog of each tool to be reassessed and for what should
be done now to be specified, built, released and merged under the repository's usual rigour. The
status of record for session-workflow is the consolidated backlog of
`~/.claude/feedback/craft-collection/2026-11-28-triage-craft-collection-delta.md` (148 open
session-workflow rows) plus the rows of `2026-12-06-triage-craft-collection-delta.md` (T311b,
T542a). session-workflow 0.31.2 (PR #209, merge `179981b`) shipped the owner-acts reader union
the same day; every premise below was re-read on that tree.

**Selection rule.** Owner policy D8 (2026-10-08) held everything but corrections and removals.
On 2026-12-06 the owner answered decision 5 of the keel triage with option (a): a triage doc's
consolidated table is the ledger D8 waited on, and the D8 hold is lifted for rows with three or
more reports (source: `~/.claude/feedback/keel/2026-11-28-triage-keel-delta.md`, line 515). The
supervising session applies the same rule to every tool, since D8 is one policy. A row enters
when its premise is confirmed today in the code and it is a correction or removal (any report
count), a row with three or more reports, a release of merged corrections, or a security, money
or data-loss risk with a confirmed report. At most five PR-sized changes, the release PR aside,
ordered risk and corrections first, then by report count.

**Owner decisions adopted.** Each of these is a technical choice with a recommendation recorded
in a triage doc; each is adopted by the supervising session under the owner's yes of 2026-12-06,
open to veto:

- T434a, owner decision 4 of group B (2026-11-17 triage, "Owner decisions", group B item 4):
  option (a), replace the sentence as the row says, in the next session-workflow patch.
- T418a, owner decision A2 (2026-11-17 triage, group A item 2): option (a), detect the linked
  worktree and name the main worktree's file; extended by the 2026-11-28 triage ("A2 (T418a).
  Extend the fix to every close path.").
- T325a, owner decision A1 (2026-11-17 triage, group A item 1): option (a), fix the two relative
  commands now and decide the disk-read base separately; the 2026-11-28 triage records the
  substitution premise as measured for a slash-command load ("A1 (T325a) ... its recommendation
  (a) stands").
- T491a, N1 of the 2026-11-28 triage: option (a) put T491a's time-hole fix in the patch after
  0.31.2, which is this release.

## Goal

Ship session-workflow 0.31.3 with five corrections: the frozen owner-acts reader no longer
resolves a UNC or device path on disk (a timeout there lets an owner-only act run); a session
coming back to its own stale anchor gets its HEAD; a close from a linked worktree closes the real
anchor; the phase briefs stop relaying approvals a receiver cannot act on; and the
compaction-survival protocol gives runnable commands and names a background task's completion as
an update moment.

## Gate commands

Run from the repository root of the PR's worktree. The series gate (`series.toml` of series
`backlog-2026-12-craft-sw`, kept outside the repository with its oracles) runs the same commands
through `convoy gate`.

- Suite: `uv run --no-project --python 3.14.3 --with pyyaml -- python scripts/run_tests.py`
- Structure: `uv run --no-project --python 3.14.3 --with pyyaml -- python scripts/validate_plugins.py`, then `scripts/check_gate_claims.py`, `scripts/gen_agents_md.py --check`, `scripts/ascii_runtime_lint.py`, `scripts/subprocess_encoding_lint.py`, `scripts/lint_register.py` and `scripts/word_budget.py`, each as `uv run --no-project --python 3.14.3 python <script>`
- Release discipline: `uv run --no-project --python 3.14.3 python scripts/check_release_discipline.py --base origin/main`
- Lint: `uv run --no-project --python 3.14.3 --with ruff==0.16.8 -- ruff check plugins/session-workflow scripts` and `... ruff format --check plugins/session-workflow scripts`
- Acceptance oracles, held out of the tree under the series folder's `oracles/`, one per section,
  each run as `uv run --no-project --python 3.14.3 -- python -B <oracle>` from the repository root.

## Non-goals

- T491a's other parts: the 1 MB double-quoted string after a governed act, which the 0.31.0
  reader does not finish (its bound has no recorded shape), and the lexical holes that go to the
  reader rewrite and T530a.
- T430a (the hook launch line): its fix shape is an open owner decision and it changes how every
  hook is launched.
- T301a, T433a, T433b, T494a (the Cursor line shape and its write arm): decision B5 recommends
  settling one shape but no triage doc records which shape.
- T530a (the differential oracle harness): step 1 rebuilds an oracle whose only copy was lost;
  the series is at its five-change cap.
- T325a parts 2 and 3, and the bare command in `commands/anchor.md` step 1 of `close --stale`.
- Anything under `plugins/harness-kit` or `harness-kit/`: the portability session owns it.

## Invariants touched

- **The frozen reader stays byte for byte the 0.31.0 hook.** `hooks/owner_acts_gate_0_31_0.py`
  is pinned by sha256 in `test_owner_acts_gate.py` (`FROZEN_SHA256`); the 0.31.2 CHANGELOG
  records the rule. §1 changes how it is loaded, never its bytes. No ADR: the rule is a release
  decision recorded in the CHANGELOG and enforced by the test.
- **The owner-acts core is called by harness-kit's pack through `shell_acts`**
  (`docs/adr/0009-harness-kit-outside-the-harness.md`, `docs/adr/0003-hooks-core-adapter-precommit-floor.md`):
  §1 keeps `shell_acts(command, shell, cwd)` and `_frozen_acts(command, shell, cwd)` with their
  names, signatures and return types.
- **The anchor hook never fails a session start** (the module docstring of `anchor_inject.py`;
  no ADR): §2 and §3 add no path that raises out of the SessionStart arm, and §3's `git` call
  fails open to today's output.

## Enforcement status

| Invariant | Status | Gate/mechanism |
|---|---|---|
| frozen reader bytes | enforced | `test_owner_acts_gate.py` sha256 pin; oracle `t491a_frozen_unc.py` |
| `shell_acts` and `_frozen_acts` signatures | review-only | harness-kit's pack tests in the suite exercise `shell_acts` |
| anchor hook fails open | review-only | existing `test_anchor_inject.py` cases; review |

## Concept → module map

| Concept introduced/changed | Module / file it lives in |
|---|---|
| frozen reader loaded with remote paths compared as text | `plugins/session-workflow/hooks/owner_acts_gate.py` (`_frozen_reader`) |
| owned stale anchor gets its HEAD with its age | `plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py` (SessionStart selection) |
| linked-worktree close paths name the main checkout's anchor | `plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py`; `plugins/session-workflow/commands/anchor.md` |
| approvals in a phase brief confirmed by the receiver | `plugins/session-workflow/skills/context-handoff/references/phase-briefs.md`; `scripts/test_phase_briefs_text.py` |
| runnable protocol commands and the completion update moment | `plugins/session-workflow/skills/compaction-survival/SKILL.md` |
| the 0.31.3 release | `plugins/session-workflow/.claude-plugin/plugin.json`; `plugins/session-workflow/CHANGELOG.md` |

## Numbered sections

### §1 T491a: the frozen reader compares a UNC or device path by its text

**Problem.** 0.31.2 runs the frozen 0.31.0 reader first, with no limit of its own. Its
shell-write arm resolves every path word on disk
`plugins/session-workflow/hooks/owner_acts_gate_0_31_0.py:702` `p = p.resolve(strict=False)`,
and on Windows resolving `//192.0.2.1/x/CLAUDE.md` opens an SMB connection: about 21 s measured
through the hook (2026-11-22, `2026-11-22-owner-acts-0-31-2-rounds-session-workflow#6`), past the
hook's 10 s. A hook that runs out of time decides nothing, so `git config --global user.name foo`
followed by `ls` of such a path runs on a generic go-on. The README states the hole
`plugins/session-workflow/README.md:305` `network connection; the 0.31.0 copy still resolves it, as 0.31.0 did, so a command that`.
Rows: T491a (2 reports in one lineage; criteria C and R).

**Change.** In `_frozen_reader`, right after
`plugins/session-workflow/hooks/owner_acts_gate.py:1336` `spec.loader.exec_module(module)`,
replace the loaded module's `_same_path` with a function that, when either path is a UNC or
device path (`_remote_or_device`, `plugins/session-workflow/hooks/owner_acts_gate.py:1081`
`def _remote_or_device(p: Path) -> bool:`), compares the two by
`os.path.normcase(os.path.normpath(str(p)))` without resolving, and otherwise calls the original.
Read the copy first and confirm `_same_path` is the only resolve site on its shell path; if
another exists, treat it the same way and say so in the commit. The copy's bytes and its sha256
pin do not change. That arm only logs, so no verdict loosens. Update the statements of the hole:
the module docstring (`plugins/session-workflow/hooks/owner_acts_gate.py:24`), the README hooks
paragraph (lines 303-307) and the `_frozen_reader` docstring; leave the 0.31.2 CHANGELOG entry
as history. Add a test to `test_owner_acts_gate.py` beside
`test_the_shell_write_arm_compares_unc_and_device_paths_as_text`, reusing its
`_no_remote_resolve` helper, that calls `shell_acts` and `_frozen_acts`, and watch it fail first.
CHANGELOG: a `### Fixed` entry under `## [0.31.3]` that names UNC.

**Acceptance criterion:** the oracle `t491a_frozen_unc.py` passes: with `Path.resolve` and
`os.path.realpath` spied, `shell_acts` on six UNC and device commands (including the measured
`git config --global user.name foo` plus `ls //192.0.2.1/x/CLAUDE.md`) resolves no remote path;
the `git config` act is still found; `_frozen_acts` still finds a local governed write and finds
a governed file under a UNC home by its text; the frozen file's sha256 is
`3faddce7f54ad61908331318b06f59475127524ae69e99b9c630fe4894790af5`; and the `[0.31.3]` section
names UNC. Red on `179981b` (three FAIL lines), green on a reference fix.

### §2 T495a: a session's own stale anchor injects its HEAD with its age

**Problem.** The SessionStart arm takes the stale pointer on age alone
`plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:1450` `pointer = stale_s > STALE_AFTER_S`,
with no exception for the session that wrote the anchor. A session that waits more than 24 hours
for the owner and then compacts gets a pointer to its own track and must re-read the file
(`2026-11-21-keel-0.25.0-followups-release-session-workflow#1`, a three-day wait). Row: T495a
(2 reports in one lineage; criterion C).

**Change.** When the payload carries a non-empty `session_id` and the selected anchor's recorded
owner (`owner_of`) is that session, a stale anchor takes the full tier instead of the pointer,
and its block names the age in the pointer's own words, `last updated ~<N>h ago`. Every other case
keeps today's output: another session's stale anchor, an anchor with no owner record, a payload
with no session id, a parked anchor, and the `startup` source's recency cut. The existing test
`test_ownership_ranks_before_staleness`
(`plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_ownership.py:250`
`def test_ownership_ranks_before_staleness():`) pins today's pointer for this exact case and is
updated in the same commit, with the reason in the commit body. Telemetry keeps its fields; the
outcome of this case is `full`. CHANGELOG: a `### Fixed` entry naming the stale anchor.

**Acceptance criterion:** the oracle `t495a_owned_stale_head.py` passes: for `compact`, `resume`
and `clear`, the owner of a 48-hour-old anchor gets its body and the text `~48h ago` (or `~49h`);
another session and a payload without a session id get the `STALE` pointer and no body; an
anchor with no owner record gets the pointer; the `[0.31.3]` section names the stale anchor.
Red on `179981b` (four FAIL lines), green on a reference fix.

### §3 T418a: in a linked worktree, every close path names the main checkout's anchor

**Problem.** The desktop app copies `.claude/anchors/` into a new linked worktree (measured
2026-11-28: every file carries the worktree's creation time). `anchor_inject.py` treats the copy
as the anchor: the owner pointer shows the copy's cursor and
`plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:906` `f'mv {anchor.name} {anchor.stem}.closed.md'`,
the stale pointer prints the same `mv` (line 862), and `list_stale` prints
`plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:331` `f'mv {f.name} {f.stem}.closed.md'`.
Renaming the copy leaves the main checkout's file open; on 2026-11-21 it was then injected into
another live session (`2026-11-21-vocabulary-supervision-session-workflow §Misses`). Row: T418a
(2 reports on the residual, 3 on the worktree route; criterion C).

**Change.** Detect a linked worktree by asking git, `git rev-parse --git-common-dir` and
`--show-toplevel` from the anchors directory (a `.git` that is a file is the cheap pre-check, so a
main checkout spawns no `git`). The main checkout's anchor is the same relative path under the
main worktree's root. When that file exists and is open:

- the owner pointer names the main checkout's anchor path, says the worktree file is a copy made
  when the worktree was created, and carries neither the cursor line nor the `mv` command;
- every `mv` the script prints (the stale pointer, the parked block, the concurrent-tracks
  warning at line 670, and `--list-stale`) renames the main checkout's file, by absolute path in
  forward slashes; the same command may also rename the copy;
- `commands/anchor.md`, under `close` and `close --stale`, says that in a linked worktree the
  file to rename is the main checkout's, found with `git rev-parse --git-common-dir`.

When `git` is missing, fails or takes more than 2 s, or the main file is absent or closed, the
output is today's. A main checkout's output is byte for byte today's. Tests in
`test_anchor_inject.py` (or a new `test_anchor_worktree.py`) build a real repository and
`git worktree add`, and each is watched fail first. CHANGELOG: a `### Fixed` entry naming the
linked worktree.

**Acceptance criterion:** the oracle `t418a_worktree_close.py` passes: in a linked worktree under
`.claude/worktrees/` the owner pointer names the main checkout's anchor and has no cursor line and
no `mv run.md run.closed.md`; the stale pointer's `mv` and `--list-stale`'s `mv` name the main
checkout's file; the main checkout's owner pointer, stale pointer and `--list-stale` output are
unchanged; `commands/anchor.md` names `git rev-parse --git-common-dir`; the `[0.31.3]` section
names the linked worktree. Red on `179981b` (seven FAIL lines), green on a reference fix.

### §4 T434a: a phase brief names approvals and the receiver confirms once

**Problem.** The closing block of the phase briefs asks the brief to carry the owner's approvals
of owner-only acts
`plugins/session-workflow/skills/context-handoff/references/phase-briefs.md:153` `does not cover them; the brief names any of them the owner has already`.
A receiving session's permission rules accept a yes only from the user in its own chat, so a
relayed approval yields either an unplanned re-ask or an act on a relayed yes
(`2026-11-16-keel-build-brief-session-workflow#1`; the fixed form worked on 2026-11-16). Row:
T434a (1 report plus a confirming run; criterion C).

**Change.** Replace the sentence "A generic go-ahead in the brief does not cover them; the brief
names any of them the owner has already approved, one by one." with "The brief names, one by
one, the owner-only acts the owner has approved, each quoted with the question it answered. The
receiver confirms a public or irreversible one once, in its own conversation, before the first
such act; the work up to that act proceeds." No other sentence changes. Pin the new wording in
`scripts/test_phase_briefs_text.py` (a new test, watched fail first). `context-handoff/SKILL.md`
is untouched (it sits at its word ceiling). CHANGELOG: a `### Fixed` entry naming the phase
briefs.

**Acceptance criterion:** the oracle `t434a_phase_briefs.py` passes: the old sentence is gone,
the new one appears exactly once (whitespace normalized), the text test pins it, and the
`[0.31.3]` section names the phase briefs. Red on `179981b` (four FAIL lines).

### §5 T325a part 1 and T311b: the compaction-survival protocol text

**Problem.** Protocol steps 1 and 5 give two bare relative commands,
`plugins/session-workflow/skills/compaction-survival/SKILL.md:83` `` `scripts/anchor_inject.py --list-dormant <anchors dir>` `` and line 99
(`--head-fit`), which fail from any directory but the skill's own, while every other copyable
command in the plugin uses the `${CLAUDE_PLUGIN_ROOT}` form (row T325a, criterion C; the
substitution was measured for a slash-command load on 2026-11-28). Protocol step 2 lists
`plugins/session-workflow/skills/compaction-survival/SKILL.md:87` `background launch, or write outside the repo. State only in the context window is`
as an update moment but not the launch's completion, which arrives as a notification; a cursor
then read "in progress" for a finished workflow at compaction
(`2026-12-05-telemetry-usage-report-session-workflow#1`; row T311b, 10 reports in the T311
lineage, criterion U).

**Change.** The two commands become
`uv run --no-project python "${CLAUDE_PLUGIN_ROOT}/skills/compaction-survival/scripts/anchor_inject.py" --list-dormant <anchors dir>`
and the same with `--head-fit <anchor>`. In step 2, "background launch" becomes "background
launch or completion (the notice that a task finished)". The body is 1221 words against a
baseline of 1225 (`scripts/word_budget.py --report`), and the two changes add about 15. Either
cut that many words elsewhere in the same SKILL.md without changing a rule, or raise the
baseline in `scripts/word_budget.json`; in both cases the commit body names what the growth
displaces. CHANGELOG: one `### Fixed` entry per row, the first naming `CLAUDE_PLUGIN_ROOT`, the
second the completion.

**Acceptance criterion:** the oracle `t325a_t311b_skill_text.py` passes: no bare
`` `scripts/anchor_inject.py `` command remains, both `uv run --no-project python
"${CLAUDE_PLUGIN_ROOT}/.../anchor_inject.py"` commands are present with their arms, step 2 reads
"background launch or completion (the notice that a task finished)", and the `[0.31.3]` section
carries both entries; `scripts/word_budget.py` exits 0. Red on `179981b` (seven FAIL lines).

### §6 The 0.31.3 release

**Problem.** Corrections that are merged but unreleased reach no installed copy: Claude Code pulls
an update only when `plugin.json`'s version changes
`plugins/session-workflow/.claude-plugin/plugin.json:4` `"version": "0.31.2",`.

**Change.** First commit of the series, on the integration branch
`release/session-workflow-0.31.3`: bump `plugin.json` to `0.31.3` and open
`## [0.31.3] - <date>` above
`plugins/session-workflow/CHANGELOG.md:9` `## [0.31.2] - 2026-11-21`
with a `### Fixed` list that §1 to §5 fill. After §1 to §5 are integrated: write the section's
opening summary (what an installed copy notices), run the full gate on the integration branch,
open one pull request from `release/session-workflow-0.31.3` to `main`, merge it with the bare
`gh pr merge N -R grimaldost/craft-collection --merge` once checks are green, and tag the merge
commit `session-workflow--v0.31.3` with `claude plugin tag plugins/session-workflow --push` on
`main` at that commit (CONTRIBUTING, "Releasing").

**Acceptance criterion:** the oracle `release_0_31_3.py` passes (version `0.31.3`, top heading
`## [0.31.3] - <date>`), `scripts/check_release_discipline.py --base origin/main` exits 0 on the
integration branch, the pull request's checks are green before the merge, and
`git ls-remote origin refs/tags/session-workflow--v0.31.3` names the merge commit.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR00 | §6 | yes |
| PR01 | §1 | yes |
| PR02 | §2 | yes |
| PR03 | §3 | yes |
| PR04 | §4 | yes |
| PR05 | §5 | yes |

PR00 runs first (every other PR needs the bumped version for the release-discipline check) and
its closing steps (summary, pull request, merge, tag) run after PR05. PR02 and PR03 both edit
`anchor_inject.py` and run in that order; PR05 runs after PR03.

## Definition of Done (this spec)

- Every oracle under the series folder's `oracles/` passes on the integration branch, and each
  was red on `179981b` (recorded below).
- The suite, structure, lint and release-discipline checks pass on the integration branch.
- Every section's CHANGELOG entry is in the `[0.31.3]` section, and the README hooks paragraph no
  longer says the 0.31.0 copy resolves a UNC path.
- Each new repository test was watched fail before its fix (the commit body says how).
- Generated / mirrored / snapshot artifacts downstream of touched surfaces: `AGENTS.md` (generated
  by `scripts/gen_agents_md.py`, checked by `--check`; no skill description changes here, so it
  should not move) and `scripts/word_budget.json` (only if §5 raises the baseline).

## Base gate (convoy gate on the spec commit, over `179981b`)

Run once on 2026-12-06 with convoy 0.18.2's gate (`convoy gate <series.toml> --workspace <this
worktree> --json`, the command-line twin of the `convoy_gate` tool, run in the background because
the suite alone outlasts a tool call), all checks selected. Outcome `blocked`: 4 passed, 6 failed,
which is the expected base state. The suite took most of the 47 minutes of the run, slowed by
other sessions running suites on the same laptop.

| Check | Expected at base | Result at base |
|---|---|---|
| repo-suite | green | green (exit 0) |
| repo-structure | green | green (exit 0) |
| repo-release-discipline | green | green (exit 0) |
| sw-ruff | green | green (exit 0) |
| oracle-release (every PR) | red | red (exit 1; 2 FAIL lines: version, heading) |
| oracle-t491a (PR01 on) | red | red (exit 1; 3 FAIL lines) |
| oracle-t495a (PR02 on) | red | red (exit 1; 4 FAIL lines) |
| oracle-t418a (PR03 on) | red | red (exit 1; 7 FAIL lines when run directly, the gate's detail is cut) |
| oracle-t434a (PR04 on) | red | red (exit 1; 4 FAIL lines) |
| oracle-t325a-t311b (PR05) | red | red (exit 1; 7 FAIL lines) |

The oracles of §1, §2 and §3 were also run green against throwaway reference fixes outside the
repository, so each can pass; those fixes are not part of the series.

## Pre-mortem certification

- **Reviewer:**
- **Verdict:** not yet certified
- **Operator:**
- **Certification artifact:**
- **Date:**
- **Reviewed against:** craft-collection `179981b`
- **Post-fold coherence:**
- **Failure modes considered & folded in:**

### Fold ledger

| Finding | Target section | artifact:line | Confirmed |
|---|---|---|---|
