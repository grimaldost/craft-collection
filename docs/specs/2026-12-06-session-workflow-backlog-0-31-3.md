# Spec — session-workflow 0.31.3: four corrections from the 2026-12-06 backlog review

- **Date:** 2026-12-06
- **Status:** certified by pre-mortem round 4 (CERTIFIED, three MINOR advisories, none a condition); DoR Parts A and B pass. Standing rule (FM-13, FM-24): after any edit of this spec (a fold or a recorded certification), commit it, then re-pin `spec_sha256` in the series' `series.toml` to the committed file before the next `convoy` run, and refresh the spec commit and hash wherever the build plan records them
- **Kit:** 0.25.1
- **Audience:** the implementing agents of series `backlog-2026-12-craft-sw`, their reviewers, the owner
- **Rows:** T491a (time half, UNC and device paths), T495a, T434a, T325a part 1, T311b (T418a withdrawn after pre-mortem round 1, see Non-goals)
- **Output artifact(s):** `plugins/session-workflow/hooks/owner_acts_gate.py`, `plugins/session-workflow/hooks/test_owner_acts_gate.py`, `plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py` and its tests, `plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md`, `plugins/session-workflow/skills/compaction-survival/SKILL.md`, `plugins/session-workflow/skills/context-handoff/references/phase-briefs.md`, `scripts/test_phase_briefs_text.py`, `plugins/session-workflow/README.md`, `plugins/session-workflow/CHANGELOG.md`, `plugins/session-workflow/.claude-plugin/plugin.json`

## Context

On 2026-12-06 the owner asked for the backlog of each tool to be reassessed and for what should
be done now to be specified, built, released and merged under the repository's usual rigour. The
status of record for session-workflow is the consolidated backlog of the owner's
craft-collection triage `2026-11-28-triage-craft-collection-delta.md` (148 open
session-workflow rows) plus the rows of `2026-12-06-triage-craft-collection-delta.md` (T311b,
T542a); the triage docs live in the owner's feedback store, outside this repository. session-workflow 0.31.2 (PR #209, merge `179981b`) shipped the owner-acts reader union
the same day; every premise below was re-read on that tree.

**Selection rule.** Owner policy D8 (2026-10-08) held everything but corrections and removals.
On 2026-12-06 the owner answered decision 5 of the keel triage with option (a): a triage doc's
consolidated table is the ledger D8 waited on, and the D8 hold is lifted for rows with three or
more reports (source: the keel triage `2026-11-28-triage-keel-delta.md`, line 515). The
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
  Extend the fix to every close path."). The decision stands, but its change is withdrawn from
  this release (see Non-goals): the adopted option does not settle which file's state decides a
  printed rename.
- T325a, owner decision A1 (2026-11-17 triage, group A item 1): option (a), fix the two relative
  commands now and decide the disk-read base separately; the 2026-11-28 triage records the
  substitution premise as measured for a slash-command load ("A1 (T325a) ... its recommendation
  (a) stands").
- T491a, N1 of the 2026-11-28 triage: option (a) put T491a's time-hole fix in the patch after
  0.31.2, which is this release.

## Goal

Ship session-workflow 0.31.3 with four corrections: the frozen owner-acts reader no longer
resolves a UNC or device path on disk (a timeout there lets an owner-only act run); a session
coming back to its own stale anchor gets its HEAD; the phase briefs stop relaying approvals a
receiver cannot act on; and the compaction-survival protocol gives runnable commands and names a
background task's completion as an update moment.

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
- T530a (the differential oracle harness): step 1 rebuilds an oracle whose only copy was lost,
  and its home is outside this repository; it is the first candidate for the next series.
- T325a parts 2 and 3, and the bare command in `commands/anchor.md` step 1 of `close --stale`.
- T418a (a close from a linked worktree names the main checkout's anchor), withdrawn after
  pre-mortem round 1: the planned change read staleness and the terminal state from the
  worktree's copy and then printed a rename of the main checkout's file, so a worktree older than
  a day could rename another session's live anchor (FM-1); it also adds a `git` child to an
  always-on hook that must scrub `GIT_*` and bound its time (FM-4, FM-5), and two of its five
  rename sites had no check (FM-10). The predicate on the main file's own state is a design
  choice no triage doc records; it goes back to triage before the next session-workflow patch.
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
  no ADR): §2 adds no path that raises out of the SessionStart arm.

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
as history. The new statements say what still remains open, so none reads as if the 10 s time
hole were closed: the 0.31.0 copy still takes time in the square of a long word's length
(`plugins/session-workflow/CHANGELOG.md:87` `equal). The 0.31.0 reader is unchanged and still takes time in the square of a long`,
the 0.31.2 entry), of which the 1 MB double-quoted string it does not finish is the measured
case (a non-goal here), and, by inference, in the square of a deep path's depth: that cost is
measured for the new reader
`plugins/session-workflow/hooks/owner_acts_gate.py:1090` `# depth on Windows (a word of 2,057 characters took 0.3 s, one of 32,009 took 22 s).`
and the frozen `_same_path` resolves every candidate
(`plugins/session-workflow/hooks/owner_acts_gate_0_31_0.py:702`), so the new statements mark
the frozen copy's deep-path cost as inferred (FM-27); and a path not in UNC or device form whose resolution still reaches a
network, such as a mapped drive letter (inferred, not measured). Add a test to
`test_owner_acts_gate.py` beside
`test_the_shell_write_arm_compares_unc_and_device_paths_as_text`, reusing its
`_no_remote_resolve` helper, that calls `shell_acts` and `_frozen_acts` directly, and watch it
fail first. harness-kit's owner-acts pack replays every `test_*` function of that module
`harness-kit/packs/owner-acts/test_owner_acts_rule.py:349` `for name, fn in sorted(vars(test_owner_acts_gate).items()):`
and asserts a fixed skip count and no unlisted pack match, so the new test runs no hook through
`Sandbox`; `test_owner_acts_rule.py` must stay green, and harness-kit is not edited (if it goes
red, the implementer stops and reports).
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
record of this case reads `outcome: full`, `tier: full` and `stale: true` (the age fact, so a
usage report can tell an owned stale injection from a fresh one); the existing records of every
other case do not change. The record's `stale` is fed by
`plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:1467` `run.update(stale=pointer, attempted=outcome)`,
so an owner exception written into `pointer` itself would log `stale: false`; the age fact stays
separate from the tier choice. A repository test (in `test_anchor_hook_records.py` or
`test_anchor_ownership.py`) runs SessionStart for the owner of a 48-hour-old anchor with
`CLAUDE_PLUGIN_DATA` set and asserts that the central record reads outcome `full`, tier `full`
and `stale` true, watched fail first (FM-22). The documents that state the stale pointer change with the code, each
gaining the owner exception: the README SessionStart paragraph
(`plugins/session-workflow/README.md`, lines 116-151, the sentence "an anchor untouched for
>24h degrades to a one-paragraph pointer"), `references/anchor-spec.md` under "What the injection
does with all this" (the sentence "An anchor untouched for 24h injects as a short pointer"), and
the POINTER tier paragraph of the `anchor_inject.py` module docstring. The sweep covers the class,
not only those sentences: in the same anchor-spec.md section, the sentence that promises a
session whose own anchor is open "the injection they got before"
`plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md:157` `in the directory). A session whose own anchor is open, a payload with no session id and`;
and in `anchor_inject.py`, the FULL tier line of the module docstring
`plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:12` `- FULL tier (anchor updated within STALE_AFTER_S): the HEAD`
and the `STALE_AFTER_S` comment
`plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:94` `STALE_AFTER_S = 24 * 3600  # older than this -> pointer tier, not the full body`.
After the change no sentence in that anchor-spec.md section or in the docstring makes the tier
depend on recency alone. The condition reads the selected anchor's own owner record, not
`owns`, which is true when the session owns any open anchor
`plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:1437` `owns = bool(session_id) and any(owner_of(a) == session_id for a in searched)`,
and not the `owner` variable that line 1440 clears: a session that owns only a content-terminal
anchor, while another session's stale anchor is the one selected, keeps the pointer. The PR02
repository test covers that case too. CHANGELOG: a `### Fixed` entry naming the stale anchor.

**Acceptance criterion:** the oracle `t495a_owned_stale_head.py` passes: for `compact`, `resume`
and `clear`, the owner of a 48-hour-old anchor gets its body and the text `~48h ago` (or `~49h`);
another session and a payload without a session id get the `STALE` pointer and no body; an
anchor with no owner record gets the pointer; a session that owns only a content-terminal anchor,
while another session's 48-hour-old anchor is selected, gets the `STALE` pointer and not that
anchor's body; the `[0.31.3]` section names the stale anchor; the repository test of the owned
stale record (outcome `full`, tier `full`, `stale` true) passes in the suite; and the README,
`references/anchor-spec.md` and module docstring sentences named above carry the owner
exception (review-only, not in the oracle). Red on `179981b` (four FAIL lines; the
content-terminal case passes there, as it must); the planning-phase reference fix ran green
before that case was added. The content-terminal case was checked to fail a one-line
implementation keyed on `owns` (`pointer = stale_s > STALE_AFTER_S and not owns`).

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
`scripts/test_phase_briefs_text.py` (a new test, watched fail first), keeping each of the two
phrases "each quoted with the question it answered" and "in its own conversation, before the
first such act" unbroken inside one string literal (the repository's ruff config ignores E501);
the series oracle also joins literals split across lines before it matches, and its repair hint
names the two phrases (FM-21). `context-handoff/SKILL.md`
is untouched (it sits at its word ceiling). CHANGELOG: a `### Fixed` entry naming the phase
briefs.

**Acceptance criterion:** the oracle `t434a_phase_briefs.py` passes: the old sentence is gone,
the new one appears exactly once (whitespace normalized), the text test pins it, and the
`[0.31.3]` section names the phase briefs. Red on `179981b` (four FAIL lines).

### §5 T325a part 1 and T311b: the compaction-survival protocol text

**Problem.** Protocol steps 1 and 5 give two bare relative commands,
`plugins/session-workflow/skills/compaction-survival/SKILL.md:83` `` `scripts/anchor_inject.py --list-dormant <anchors dir>` `` and line 99
(`--head-fit`), which fail from any directory but the skill's own, while the plugin's hook launch lines
(`hooks/hooks.json`) use the `${CLAUDE_PLUGIN_ROOT}` form, as do the copyable commands of four
other skills
`plugins/session-workflow/skills/tool-feedback/SKILL.md:98` `` `uv run --no-project python "${CLAUDE_PLUGIN_ROOT}/skills/tool-feedback/scripts/plugin_version.py" <name> [--tree <repo>]` ``
(also `plugins/session-workflow/skills/feedback-triage/SKILL.md:38`,
`plugins/session-workflow/skills/llm-signature/SKILL.md:50` and
`plugins/session-workflow/skills/toolkit-awareness/SKILL.md:19`;
row T325a, criterion C). `plugins/session-workflow/skills/compaction-survival/references/cold-start.md:58` says the variable "does not resolve
outside plugin manifests"; it concerns a hook registered by hand in a settings file and is left
untouched. The
substitution was measured for a slash-command load on 2026-11-28; a load through the Skill tool,
the usual route for this skill, was not measured, so the fix is checked as text and a Skill-tool
load that leaves the variable unsubstituted would keep the commands unrunnable. Other copyable
commands in the plugin use a `<this-plugin>` placeholder instead (`commands/anchor.md`,
`references/anchor-spec.md`) and are out of scope. Protocol step 2 lists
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
with a `### Fixed` list that §1, §2, §4 and §5 fill. After those four are integrated: write the section's
opening summary (what an installed copy notices), run the closing check (below), run the full
gate on the integration branch, push it, open one pull request from `release/session-workflow-0.31.3` to
`main`, merge it with the bare `gh pr merge N -R grimaldost/craft-collection --merge` once
checks are green, and tag the merge commit `session-workflow--v0.31.3` with
`claude plugin tag plugins/session-workflow --push` on `main` at that commit (CONTRIBUTING,
"Releasing").

Who runs the close. The build phase's delivery agent writes the summary, runs the closing check
and the gate, and stops with `release/session-workflow-0.31.3` ready locally; it does not push,
open the pull request, merge or tag. The push, the pull request, the merge and the tag are run
by the supervising session of the 2026-12-06 backlog work, the session in which the owner made
the request, on the same own-conversation yes (FM-23); the push publishes the base branch's spec
commits too, and runs as `LANG=en_GB.UTF-8 git push -u origin release/session-workflow-0.31.3`
(without a locale variable, Git for Windows hands the pre-push hook `LC_CTYPE=C.UTF-8`, and a
harness-kit locale test fails there; never `--no-verify`). Before the merge it checks that no
other session is mid-task in work that loads session-workflow (merging is the install). Paraphrase, not a quote
(the owner's words are kept outside this repository, in the supervising session's planning
brief): on 2026-12-06 the owner asked that each tool's backlog be reassessed and that what
should be done now be specified, built, released, opened as a pull request and merged under the
usual rigour. The planning brief records that request as made to the supervising session, so
the push, the pull request, the merge and the tag act on a yes given in that session's own
conversation, not on a relayed one; §4's rule (the receiver confirms once in its own
conversation) holds, and the delivery agent, which received the request only by relay, stops
before the push. If the supervising session cannot confirm the yes in its own conversation, it
asks the owner once before the push.

Closing check, run from the repository root on the integration branch before the pull request
to `main`: `uv run --no-project --python 3.14.3 -- python -B <series>/oracles/release_close_0_31_3.py`
(`<series>` is the series folder outside the tree). It passes when the placeholder summary is
gone, the `### Fixed` list holds exactly five `- **` entries, and each row's subject (UNC, stale
anchor, phase briefs, `CLAUDE_PLUGIN_ROOT`, completion) is named inside that list, not only in
the summary (FM-26; the check's docstring names the delivery agent as its runner). It is red on `179981b` (seven
FAIL lines) and on every PR branch by design, so it is not a `[[checks]]` entry of
`series.toml`; it was run green on a sample closed section outside the repository.

**Acceptance criterion:** the oracle `release_0_31_3.py` passes (version `0.31.3`, top heading
`## [0.31.3] - <date>`), `scripts/check_release_discipline.py --base origin/main` exits 0 on the
integration branch, before the pull request to `main` the `[0.31.3]` section no longer holds the
placeholder sentence "the summary is written when the series closes" and its `### Fixed` list
holds one entry per row (five: T491a, T495a, T434a, T325a, T311b), which the closing check
`release_close_0_31_3.py` passes on, the pull request's checks are green before the merge, and
`git ls-remote origin refs/tags/session-workflow--v0.31.3` names the merge commit.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR00 | §6 | yes |
| PR01 | §1 | yes |
| PR02 | §2 | yes |
| PR04 | §4 | yes |
| PR05 | §5 | yes |

PR00 runs first (every other PR needs the bumped version for the release-discipline check) and
its closing steps (summary, pull request, merge, tag) run after PR05. The chain is PR00, PR01,
PR02, PR04, PR05; PR03 was withdrawn with T418a (see Non-goals).

## Definition of Done (this spec)

- Every oracle the series runs (the `[[checks]]` of `series.toml`; the withdrawn T418a oracle
  sits in `oracles/withdrawn/` and is not run) passes on the integration branch, and each was red
  on `179981b` (recorded below).
- The suite, structure, lint and release-discipline checks pass on the integration branch, and
  so does the §6 closing check `release_close_0_31_3.py` before the pull request to `main`.
- README text written by §1 and §2 avoids the forms that `scripts/test_release_docs_agree.py`
  (`OWN_DATING`) reads as a dated claim, "in", "since" or "until" before a version and a version
  before "added", "removed" or "retired", since such a claim must be registered in a file outside
  every PR's list; forms such as "as 0.31.0 did" stay (FM-25).
- Every section's CHANGELOG entry is in the `[0.31.3]` section, and the README hooks paragraph no
  longer says the 0.31.0 copy resolves a UNC path.
- Each new repository test was watched fail before its fix (the commit body says how), and is
  called from its module's `if __name__ == '__main__':` run list (every touched test module runs
  from an explicit list, and a test no run list reaches is dead code, CONTRIBUTING); a new module
  ships a `__main__` block that calls every test and prints `ok:`, and the commit body names the
  `scripts/run_tests.py` output line that ran it.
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
| oracle-t418a (withdrawn with T418a) | red | red (exit 1; 7 FAIL lines when run directly, the gate's detail is cut); removed from the series after the pre-mortem |
| oracle-t434a (PR04 on) | red | red (exit 1; 4 FAIL lines) |
| oracle-t325a-t311b (PR05) | red | red (exit 1; 7 FAIL lines) |

The oracles of §1 and §2 (and the withdrawn T418a oracle) were also run green against throwaway
reference fixes outside the repository, so each can pass; those fixes are not part of the series.

## Pre-mortem certification

- **Reviewer:** pre-mortem-review@0.25.1 (fresh subagent, non-author), round 4; round 3 was pre-mortem-review@0.25.1, CONDITIONAL-CERTIFY; round 2 was pre-mortem-review@0.25.1, CONDITIONAL-CERTIFY; round 1 was pre-mortem-review@0.25.0, NEEDS-REVISION
- **Verdict:** CERTIFIED
- **Open:** none as a condition. Round 4 certified the spec of commit fec50c8, with the round-3 conditions folded, so no Operator line is needed. Its three MINOR advisories are handled without editing the certified spec body (see the round-4 fold note and the ledger): FM-28 and FM-29 are folded into the series prompts; two steps are carried to the supervising session's close in §6. Before the push, it scans the range's commit messages for an absolute machine path or a private name (`railform private-refs --diff origin/main...HEAD`, or `git log --format=%B origin/main..HEAD` searched for drive-letter and home-directory shapes), and stops on any hit (FM-29). It runs the push with the locale set in its own shell's syntax: in Bash `LANG=en_GB.UTF-8 git push -u origin release/session-workflow-0.31.3`; in PowerShell `$env:LANG='en_GB.UTF-8'; git push -u origin release/session-workflow-0.31.3` (FM-30). The pass's one Unverified-offline item (whether series.toml's pin matches the spec of fec50c8) was checked by the caller: the file sha256 of that spec is eb42cdb3…ed4fa, the pinned value; the pin is re-pinned after this record's commit by the standing rule
- **Certification artifact:** docs/specs/2026-12-06-session-workflow-backlog-0-31-3.premortem-r4.md (round 4; its Spec-hash is the spec of commit fec50c8, the spec certified, stamped before this record). Round 3: docs/specs/2026-12-06-session-workflow-backlog-0-31-3.premortem-r3.md (Spec-hash of the spec of commit 955305a). Round 2: docs/specs/2026-12-06-session-workflow-backlog-0-31-3.premortem-r2.md (Spec-hash of the spec of commit f5ff966). Round 1: docs/specs/2026-12-06-session-workflow-backlog-0-31-3.premortem.md (Spec-hash of the unfolded spec of commit 99fd3b0)
- **Date:** 2026-12-06
- **Reviewed against:** craft-collection `179981b`
- **Post-fold coherence:** round 1: the folding session re-read the whole spec after the folds; withdrawing T418a was carried into the title, header rows and artifacts, Goal, adopted decisions, Invariants, concept map, manifest and order paragraph, DoD oracle line, base-gate table and note, and the release's Fixed count; section numbers were kept, so section 3 is absent. Round 2: the folding session re-read the spec end to end after the folds. FM-12 and FM-18 landed in §2 Change and Acceptance and in pr02.md; FM-15 and FM-17 in §1 Change and pr01.md; FM-16 in §5 Problem, pr05.md and the t325a oracle docstring, and the FM-8 ledger row now reports what its grep returns; FM-14, FM-19 and FM-20 in §6 (the owner's request is a dated English paraphrase, the close has named actors and an executable check) and in Context (triage docs cited by name); FM-14 also redacted the round-1 artifact's home paths, noted in its header; FM-13 in the Status header and in the re-pin of `series.toml` after the fold commit. New claims re-grounded: every new `file:line` anchor was read on the tree; the t495a oracle's new case passes on `179981b` (the oracle still prints four FAIL lines there) and fails a one-line fix keyed on `owns`; the closing check prints seven FAIL lines on `179981b` and passes on a sample closed section. No section, PR or oracle FAIL count changed elsewhere; the plan keeps PR00, PR01, PR02, PR04 and PR05. Round 3: the folding session re-read the spec end to end after the folds. FM-21 landed in §4 Change, pr04.md, the t434a oracle (adjacent literals joined before the pin match) and its repair hint; FM-22 in §2 Change and Acceptance and pr02.md; FM-23 in §6 (the supervising session pushes, opens the pull request, merges and tags; the delivery agent stops with the branch ready locally; the push names `LANG=en_GB.UTF-8`) and in the closing check's docstring and the series.toml comment; FM-24 in the Status header (a standing re-pin rule) and in the re-pin of `series.toml` after this fold's commit; FM-25 in the DoD and in pr01.md and pr02.md; FM-26 in §6 and the closing check (subjects matched inside the `### Fixed` list); FM-27 in §1 and pr01.md. New claims re-grounded: the two new line anchors of §1 and §2 (the `MAX_SHELL_PATH` comment and the `run.update` line) were read on the tree; with its join the t434a oracle still prints four FAIL lines on `179981b` and passes a sample whose pin wraps like its own `NEW` constant (which the unjoined check failed); the closing check still prints seven FAIL lines on `179981b`, passes a sample closed section, and fails one whose summary says "stale" while the T495a entry does not. No section, PR or base FAIL count changed; the plan keeps PR00, PR01, PR02, PR04 and PR05. Round 4 (CERTIFIED): the spec body was not edited after the pass, so its Spec-hash still matches; only this section and the Status header changed (both outside the hash). FM-28 landed in pr02.md (the record test goes in test_anchor_ownership.py, or in test_anchor_hook_records.py through `_run` and `_central`, never through `_case`); §2 already allows either module, so the spec text and the prompt agree. FM-29 landed in the shared rules of pr00, pr01, pr02, pr04 and pr05 (no machine path or private name in commit bodies, CHANGELOG or README) and, for §6, in the Open line above as a pre-push check of the supervising session. FM-30 landed in the Open line above (both shell forms of the push). No section, PR, oracle or base FAIL count changed; the plan keeps PR00, PR01, PR02, PR04 and PR05.
- **Failure modes considered & folded in:** round 1: FM-2, FM-3, FM-6, FM-7, FM-8, FM-9, FM-11 folded; FM-1, FM-4, FM-5, FM-10 not folded (T418a withdrawn, Non-goals). Round 2: conditions FM-12, FM-13, FM-14, FM-15 folded; advisories FM-16, FM-17, FM-18, FM-19, FM-20 folded too, since the operator who would accept them is the owner. FM-11's quote was replaced under FM-14. One ledger row per finding below. Round 3: conditions FM-21, FM-22, FM-23, FM-24 folded; advisories FM-25, FM-26, FM-27 folded too, since the operator who would accept them is the owner. Round 4: no conditions; advisories FM-28 and FM-29 folded into the series prompts, and the §6 parts of FM-29 and FM-30 carried to the supervising session in the Open line, without editing the certified spec body.

### Fold ledger

| Finding | Target section | artifact:line | Confirmed | Sibling sweep |
|---|---|---|---|---|
| FM-1 not folded, change withdrawn | Non-goals | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:84` `a day could rename another session's live anchor` | T418a moved to Non-goals; PR03 and `oracle-t418a` removed from `series.toml` | `grep -n "T418a" docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md`: title, Rows, adopted decision, base-gate table and note updated |
| FM-4 not folded, change withdrawn | Non-goals | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:85` `always-on hook that must scrub` | no `git` child is added by this release; Invariants no longer name one | `grep -n "git rev-parse" docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md`: no hits left |
| FM-5 not folded, change withdrawn | Non-goals | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:85` `bound its time (FM-4, FM-5)` | same withdrawal as FM-4 | none |
| FM-10 not folded, change withdrawn | Non-goals | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:86` `rename sites had no check (FM-10)` | same withdrawal as FM-1 | none |
| FM-2 | §2 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:202` `the README SessionStart paragraph` | §2 Change names the README sentence, the anchor-spec.md sentence and the module docstring; Output artifacts names anchor-spec.md; pr02.md Files names all three | `grep -n "untouched for" plugins/session-workflow/README.md plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md`: README.md:145, anchor-spec.md:141, both named in §2 |
| FM-3 | Definition of Done | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:385` `if __name__ == '__main__':` | DoD requires the run-list registration; every prompt's rules carry it | `grep -c "run list" prompts/pr0*.md` in the series folder: 1, 1, 1, 2, 1 (pr04 already had one) |
| FM-6 | §2 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:193` `stale: true` | §2 states outcome, tier and stale for the owned stale case; pr02.md repeats it | none |
| FM-7 | §6 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:352` `placeholder sentence` | §6 acceptance requires the placeholder gone and five Fixed entries before the PR to main | none |
| FM-8 | §5 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:276` `a load through the Skill tool` | §5 Problem names the measured load path and the unmeasured Skill-tool load, and names the hooks.json launch lines and four other SKILL.md files as users of the form; pr05.md forbids claiming a Skill-tool check | corrected in round 2 (FM-16): `grep -rn "CLAUDE_PLUGIN_ROOT" plugins/session-workflow --include=*.md --include=*.json` returns hooks.json lines, tool-feedback/SKILL.md:85 and :98, feedback-triage/SKILL.md:38, llm-signature/SKILL.md:50, toolkit-awareness/SKILL.md:19-20, llm-signature/references/spec.md:129 and compaction-survival/references/cold-start.md:58 outside the CHANGELOG (the round-1 row said "only hooks.json") |
| FM-9 | §1 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:146` `still remains open` | §1 Change and pr01.md require the README and docstrings to state the 1 MB string and non-UNC network paths as still open | none |
| FM-11, superseded by FM-14 | §6 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:329` `Paraphrase, not a quote` | §6 states the owner's 2026-12-06 request with its date; round 2 replaced the verbatim quote with a dated English paraphrase (FM-14) | none |
| FM-12 | §2 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:206` `The sweep covers the class,` | §2 Change names anchor-spec.md:157 and anchor_inject.py:12 and :94 beside the round-1 sentences; pr02.md Files names them and asks for an end-to-end re-read | `grep -n "untouched for\|injection they got before\|updated within STALE_AFTER_S\|older than this" README.md references/anchor-spec.md scripts/anchor_inject.py` under plugins/session-workflow: README.md:145, anchor-spec.md:141 and :158, anchor_inject.py:12 and :94, all now named in §2 |
| FM-13 | Status; series.toml | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:4` `Standing rule (FM-13, FM-24)` | Status header says the pin follows the fold commit; `spec_sha256` in series.toml re-pinned to the committed spec right after the commit | none (the pin is the series' only copy of the hash) |
| FM-14 | §6; Context | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:329` `Paraphrase, not a quote` | verbatim Portuguese quote replaced by a dated English paraphrase marked as such; Context cites the triage docs by file name, not by home path; the round-1 artifact's home paths redacted to `<series>` and `<feedback>/`, noted in its header | `grep -n "subsess\|claude/feedback\|Documents/" docs/specs/2026-12-06-session-workflow-backlog-0-31-3*.md`: hits only in this row and in the round-2 artifact, both quoting the pattern itself; no owner sentence and no home path remain |
| FM-15 | §1 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:147` `still takes time in the square of a long word's length` | §1 Change and pr01.md state the 0.31.0 copy's square-time cost as open, the 1 MB string as its measured case, mapped drives as inferred | none |
| FM-16 | §5; Fold ledger | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:267` `as do the copyable commands of four` | §5 Problem names the four SKILL.md precedents and leaves cold-start.md:58 untouched with its reason; the FM-8 row reports the grep's real output; the t325a oracle docstring no longer says "every other copyable command" | the FM-8 row's grep, re-run on the tree (see that row) |
| FM-17 | §1; pr01.md | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:160` `harness-kit's owner-acts pack replays every` | §1 and pr01.md: the new test calls shell_acts and _frozen_acts directly, test_owner_acts_rule.py must stay green, harness-kit is not edited, stop and report if it goes red | none |
| FM-18 | §2 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:218` `variable that line 1440 clears` | §2 Change and Acceptance add the case; the t495a oracle gained it (passes on 179981b, fails a fix keyed on `owns`); pr02.md asks for the same case in the repository test | none |
| FM-19 | §6 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:340` `Closing check, run from the repository root` | §6 names the closing check `oracles/release_close_0_31_3.py` in the series folder (red on 179981b with seven FAIL lines, green on a sample closed section), the DoD requires it, and the delivery agent runs it before the PR to main | none |
| FM-20 | §6 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:321` `Who runs the close.` | §6 names the actors: the delivery agent opens the PR and stops; the supervising session, where the owner gave the request, merges and tags after checking for sessions that load the plugin | superseded in part by FM-23 (round 3): the supervising session now also pushes and opens the PR |
| FM-21 | §4; pr04.md; t434a oracle | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:254` `names the two phrases (FM-21)` | §4 Change and pr04.md keep each pinned phrase unbroken in one literal; the t434a oracle joins literals split across lines before the pin match and its repair hint in series.toml names both phrases; the join was checked to pass a sample whose pin wraps like the oracle's own `NEW` constant (the old check failed it), and the oracle still prints four FAIL lines on `179981b` | the series oracles read for Python source text: `grep -n "read_text" oracles/*.py` in the series folder; only t434a reads a test's source, the rest read markdown, JSON or the CHANGELOG |
| FM-22 | §2; pr02.md | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:197` `so an owner exception written into` | §2 Change names the `stale` feed (the `run.update` line) and requires a repository test of the owned stale record (outcome full, tier full, stale true), watched fail first; §2 Acceptance and pr02.md carry it | none: §2 holds the spec's only record requirement; the other cases' records stay pinned by test_anchor_hook_records.py |
| FM-23 | §6 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:325` `the request, on the same own-conversation yes (FM-23)` | §6 gives the push, the pull request, the merge and the tag to the supervising session on its own-conversation yes, names `LANG=en_GB.UTF-8` for the push and forbids `--no-verify`; the delivery agent stops with the branch ready locally; the closing check's docstring and the series.toml comment agree | `grep -n "pull request\|push"` over the spec: every remaining hit is the supervising session's step or a timing ("before the pull request"); every prompt still says "Do not push" (`pr0*.md:9`); the FM-20 row is marked superseded in part |
| FM-24 | Status; series.toml | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:4` `Standing rule (FM-13, FM-24)` | Status states the standing rule (commit, then re-pin `spec_sha256` before the next convoy run, and refresh the plan's spec commit and hash); `series.toml` re-pinned after this fold's commit and its header comment states the rule; the plan file refreshed | `grep -n "525ec442\|3676c67c\|f5ff966\|955305a"` over series.toml and the spec: only the pin itself and the artifact history line |
| FM-25 | Definition of Done; pr01.md; pr02.md | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:381` `every PR's list; forms such as` | the DoD names the `OWN_DATING` forms to avoid in README text; pr01.md and pr02.md forbid them and ask for test_release_docs_agree.py to be run after the README edit | the prompts that edit a plugin README: only pr01.md and pr02.md (`grep -ln README prompts/pr0*.md` lists pr01 and pr02 as editing it) |
| FM-26 | §6; closing check | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:345` `the summary (FM-26; the check` | the closing check matches each subject inside the `### Fixed` list only and its docstring names the delivery agent; still seven FAIL lines on `179981b`; passes a sample closed section and fails one whose summary says "stale" while the T495a entry does not | the per-PR oracles that match a subject in the whole `[0.31.3]` section (t491a, t495a, t434a, t325a): at PR time the summary is the placeholder sentence, which names none of the subjects, so they keep the whole-section match |
| FM-27 | §1; pr01.md | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:155` `deep-path cost as inferred (FM-27)` | §1 cites the CHANGELOG for the long-word cost only, the new reader's `MAX_SHELL_PATH` comment for the deep-path cost measured for the new reader, and marks the frozen copy's deep-path cost as inferred; pr01.md says the same | `grep -n "CHANGELOG.md:87\|deep path\|deep-path"` over the spec and prompts: only §1 and pr01.md |
| FM-28 | §2; pr02.md | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:198` `A repository test (in` | pr02.md steers the owned stale record test to test_anchor_ownership.py, or to test_anchor_hook_records.py through `_run` and `_central`, never through `_case`, and leaves `_case` unchanged; §2 already names both modules, so its text stands (body unchanged to keep the certified hash) | `grep -n "_case(" test_anchor_hook_records.py` under compaction-survival/scripts: `_case` is the only helper that asserts stdout identity with the 0.30.0 script; no other prompt asks for a record test |
| FM-29 | prompts; §6 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:326` `commits too, and runs as` | each of pr00, pr01, pr02, pr04 and pr05 carries a shared rule: no absolute machine path or private name in commit bodies, CHANGELOG or README; the Open line above gives the supervising session a pre-push scan of the range's commit messages | `grep -c FM-29 prompts/pr0*.md` in the series folder: 1 in each of the five prompts |
| FM-30 | §6 | `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md:326` `LANG=en_GB.UTF-8 git push` | the Open line above names the push in Bash and in PowerShell syntax for the supervising session | none: §6 holds the spec's only push command |

### Series review

- **Series reviewer:** pre-mortem-review@0.25.1 (fresh subagent, non-author), round 4, applying the SERIES-pass checklist over `series.toml`, the prompts of PR00, PR01, PR02, PR04 and PR05, the oracles and `common.py`
- **Series verdict:** CERTIFIED
- **Series artifact:** docs/specs/2026-12-06-session-workflow-backlog-0-31-3.premortem-r4.md (its "SERIES pass" section; the pass's one verdict covers the spec and the series)

After the review the series changed only by the two advisory folds the pass proposed: FM-28 in pr02.md and FM-29 in the shared rules of the five prompts; no oracle, check or dependency changed.
