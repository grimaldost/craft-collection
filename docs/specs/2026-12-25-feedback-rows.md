# Spec — the certain rows of the 2026-12-25 feedback triage

- **Date:** 2026-12-25
- **Kit:** 0.27.1
- **Status:** ready
- **Audience:** the implementing agents of the series `feedback-rows-2026-12-25` and their reviewers
- **Rows:** T544a (repository); T306a, T374a, T311a, T410a, T376a, T376e, T316a, T304b, T379a, T379b, T441a (session-workflow); T395a, T331a, T109a, T95a, T71b, T296a (humblepowers); T556a (experiment-discipline)
- **Output artifact(s):** six pull requests against `main`, none with a version change; the five that touch a plugin carry a CHANGELOG entry under `## [Unreleased]`, and PR01 touches no plugin and has none

## Context

The craft-collection triage of 2026-12-25 marks 24 rows as certain: corrections with any count, and
additions with three or more reports. Nineteen are built here. Five are not: T432a and T418b
(`anchor_inject.py`), T545a (`owner_acts_gate.py`) and T421a (`feedback_nudge.py`) change files that the
opencode port owns this week, and T547a changes the output style, whose text another change holds.

Every premise was read again on `1be3d81` on 2026-12-25, and the script defects were run there:

- With stdout piped, a suite of three modules printed nothing until its end, 6.1 s, and the failing
  module's traceback went to stderr, away from its `FAIL` line.
- `triage_audit.py open-rows` on keel's feedback folder reads 12 rows and says that 18 documents hold
  rows it did not read. Read by id, that folder has 93 open `SW` rows. `open-rows --table` and
  `coverage --emit --untriaged <dir>` exit 2: neither option exists.

## Goal

Nineteen rows land as six reviewable changes, each proved by a check that is red on `1be3d81`.

## Gate commands

Run from the repository root, with Python pinned to 3.14.3:

- `python scripts/run_tests.py` with PyYAML available: every `test_*.py` under `plugins/`, `evals/` and `scripts/`
- `validate_plugins.py`, `check_gate_claims.py`, `gen_agents_md.py --check`, `lint_register.py`, `word_budget.py`, `ascii_runtime_lint.py` and `subprocess_encoding_lint.py`, all under `scripts/`
- `ruff check .` and `ruff format --check .` at 0.16.8
- the held-out judge of each section, kept outside the repository and run by `convoy gate` with the phase of that change

Base run on `1be3d81`, 2026-12-25: the 91 test modules, the seven scripts and both ruff commands exit 0.

`scripts/check_release_discipline.py` is red on every change that touches a plugin, by design of this
series: no change here moves a version, because the release pull requests of the port come first and the
release that follows them takes the number. The judge accepts that one finding ("the version is still")
and no other.

## Non-goals

- The five rows named in Context, and every row the triage marks design or deferred.
- Any version, tag or release.
- Skill descriptions: an edit there moves a measured trigger baseline.
- `scripts/word_budget.json` and `scripts/reference_budget.json`: no ceiling rises.
- The arm `evals/arms/verification-vnext/`: its body is compared with the shipped one, so §5 keeps the
  shipped body at or above the arm's word count and leaves the arm alone.
- Closing old rows that the widened reader makes visible: that is a triage pass, not this change.

## Invariants touched

- **Word budgets:** a skill body stays within its baseline (`scripts/word_budget.json`).
- **Release discipline:** a plugin change is recorded in that plugin's CHANGELOG; the version moves with the release (CONTRIBUTING, "Releasing").
- **Finding ids and row ids:** the feedback index and the triage documents are read by regular expression; a row id that names one row keeps naming it.
- **Section order of the anchor:** four files list the HEAD sections in one order (`test_anchor_section_order.py`).

## Enforcement status

| Invariant | Status | Gate/mechanism |
|---|---|---|
| Word budgets | enforced | `scripts/word_budget.py` |
| Release discipline | review-only | the series judge reads the CHANGELOG entry; the version waits for the release |
| Finding ids and row ids | enforced | `test_triage_audit.py` |
| Section order of the anchor | enforced | `test_anchor_section_order.py` |

## Concept → module map

| Concept introduced/changed | Module / file it lives in |
|---|---|
| Runner output | `scripts/run_tests.py` |
| Anchor facts, track lines, in-flight items | `plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md` |
| The `/anchor` recipe's three bullets and its `--step` paragraph | `plugins/session-workflow/commands/anchor.md` |
| Row ids of any prefix, the backlog table, the pre-document checklist | `plugins/session-workflow/skills/feedback-triage/scripts/triage_audit.py` |
| How the delta form uses the table | `plugins/session-workflow/skills/feedback-triage/references/mechanics.md` |
| Reviewer brief and second round | `plugins/session-workflow/skills/review-panel/references/prompt-template.md` |
| Security lens | `plugins/session-workflow/skills/review-panel/references/personas-design.md` |
| Constraints in a phase brief | `plugins/session-workflow/skills/context-handoff/references/phase-briefs.md` |
| Claims table | `plugins/humblepowers/skills/verification-before-completion/SKILL.md` |
| Evidence reference | `plugins/humblepowers/skills/verification-before-completion/references/evidence-fabrication.md` |
| What a design reads first | `plugins/humblepowers/skills/brainstorming/SKILL.md` |
| Shared-task paragraph of the skeleton | `plugins/experiment-discipline/skills/experiment-rigor/templates/measurement.yaml` |

## Numbered sections

Rules for every section. Each change is its own branch from `1be3d81`, with a test in the repository that
was watched failing first. Prose stays plain; a change to a body or a reference names in its CHANGELOG
entry what it took out. In PR02 to PR06 a CHANGELOG entry goes under `## [Unreleased]`, placed above the
newest release heading, and names its rows. Commits are Conventional Commits, with no version change and no attribution
line, and neither text nor commits name a private path, machine or repository.

### §1 The test runner prints a failure with its reason, at once (T544a)

`scripts/run_tests.py:99` prints the verdict without a flush, and `scripts/run_tests.py:107` `sys.stderr.write(proc.stderr)`
sends the reason to the other stream. The verdict line is flushed as each module ends, and a failing
module's stdout and then its stderr are written to the runner's stdout right after its `FAIL` line, and
flushed. The exit codes, the sentinel rule and the summary line do not change.

The tests sit in `evals/harness/test_run_tests.py`. The flush test uses no clock as its proof: a second
fixture module waits for a marker file that the test creates only after it has read the first module's
verdict from the pipe, so with a buffered runner the second module gives up and fails.

**Acceptance criterion:** with stdout and stderr on separate pipes, the first verdict is readable while the second module still runs, and a failing module's exception text is on stdout between its own `FAIL` line and the next verdict; both tests fail on `1be3d81`.

### §2 The anchor reference states facts with their source, one line per track, one line per item in flight (T306a, T374a, T311a)

One rewrite of three sections of `plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md`.
The file has 1,696 words by `wc -w` and does not grow; what makes room is the present text of the three
sections and repeated explanation elsewhere in the file, never a rule.

- **Cursor.** A time comes from the clock and is written in ISO form. A fact about external state, another
  session's included, carries the time and the source it was read from, and is read again before an ask or
  an act rests on it. In a run with several tracks the Cursor holds one line per track (track, state, next
  action, who acts), and the story of each goes to the TAIL; the present rule of the newest two steps
  (`plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md:68` `newest two steps`)
  stays for a run with one track. A track line carries no `Step N`: the numbered-entry paragraph and
  `--step` apply to a run with one track, and the paragraph gains only that scope. The script reads a
  numbered entry as history that can be folded, which a live track is not, and the pointer it prints for
  another session shows the first track line only, so the track that acts next is written first. One
  shape that covers both cases is an open owner decision and is not anticipated here.
- **Parallel tracks.** A claim about a peer lives here and never in the Invariants, with the peer's anchor
  path, which is the first source to read again. The never-touch surface and the two disclosure rules stay.
- **In-flight work.** One fixed line per item: what it is (a subagent, a shell task, a session, a terminal
  card, an action another party owes), where its output lands, the command that proves its state, and what
  happens next. "Running" is unverified until that command shows a result, and after a restart every proof
  is run again. A verdict is quoted from its file, with the path and the commit it judged. The guard
  against relaunching over the same output stays.

The section names and their order stay. `compaction-survival/SKILL.md` is not touched: its body has no
headroom. The three matching bullets of `plugins/session-workflow/commands/anchor.md`, which teach the old
shapes when `/anchor` writes a file (its Cursor, Parallel tracks and In-flight work bullets), are aligned
in a few words each, with the reference as the source, and its paragraph on `--step` says that it applies
to a run with one track.

**Acceptance criterion:** the text tests of the reference, extended for the three sections and for the changed lines of `commands/anchor.md` and red on `1be3d81`, pass; `test_anchor_section_order.py` passes; the file has at most 1,696 words; no rule of the present file is lost, by an independent reader's comparison.

### §3 The triage scripts read every row id, print the backlog table, and list findings before a document exists (T410a, T376a, T376e)

All in `plugins/session-workflow/skills/feedback-triage/scripts/triage_audit.py` and its test, with two
sentences of `references/mechanics.md`.

**T410a.** `plugins/session-workflow/skills/feedback-triage/scripts/triage_audit.py:68` `_ROW` accepts an
id of one to four capital letters, digits and an optional lower-case letter. `_OTHER_ROW`,
`unread_row_counts` and the "not read" note go. Widening the expression alone is wrong: outside
craft-collection a row is keyed by id and description, so a row reworded in a later document counts again,
and keel's folder would list 223 open `SW` rows where it has 93. So the table of unique ids
(`plugins/session-workflow/skills/feedback-triage/scripts/triage_audit.py:138` `_UNIQUE_IDS_FROM`) is
keyed by folder and prefix: craft-collection `T` from 67, as today; keel `E`, `Q`, `SW` and `W` from the
first. Measured on 2026-12-25 over every triage document of keel, no id of those prefixes names two
different rows. Every other pair keeps the present keying by id and description, `T` outside
craft-collection included, because losing an open row in silence is worse than listing one twice. Convoy's
`B` rows are such a pair on purpose: its two newest tables end in a note after the status, so by id the
note would replace the status and eight open rows would vanish. The status stays the last cell: reading
it by its header was measured and more than triples the open rows of another folder, which is a change of
its own.

A `superseded` status closes an id-keyed row only when it names an id of a prefix that is keyed by id in
that folder (any number for keel, 1 or more digits for craft-collection's `T`, as today), so an `E` row
`superseded by SW57a` closes, and one that mentions a decision such as D8 does not. `waiting` joins the
open statuses, or a keel row that was `proposed` and is now `waiting - owner decision` would leave the
list; no other folder has one.
Rows sort by prefix, then number, then letter. The other reader of `_ROW`, `routed_rows`, follows it: a
row of any prefix whose status opens "routed" is a routed row, and the docstrings and the sentence of
`references/mechanics.md` that says `T<n>` say so. Four closed keel documents hold ten such rows with no
delivered path, so `coverage` run on them again would now fail; that is accepted, since coverage is run
on the document being emitted.

**T376a.** `open-rows --table [dir]` prints a Markdown table with the columns id, promotion, home, status
and set by, one line per open row, and then the count, which is the number of lines printed. The rows are
exactly the rows of plain `open-rows`. The id is in backticks, so the table pasted into a triage document
restates no row. The promotion is the row's first cell after the id. The home is the cell under a header
whose name is `home` in any case, in the table the row sits in. When that table has no such column, or the cell is
empty, `unchanged`, or opens with `same`, the home comes from context: for `same`, the nearest row above in
that table that states one, and when the cell says more than `same` (`same file, "Re-review mode"`) its
whole text follows the resolved home in parentheses; otherwise the newest earlier statement of the row
that states one; otherwise `-`. Promotion and status are cut at a word boundary to at most 160 characters, ending in ` ...`, with
backticks balanced; an escaped pipe inside a cell stays escaped. `references/mechanics.md` says, in the
delta form's bullet on the consolidated table, to paste this output rather than write the table by hand.

**T376e.** `coverage --emit --untriaged <dir>` prints the checklist lines of `coverage --emit` for every
report that no triage document's Inputs or addendum covers. It composes `_is_report`, `_is_triage_doc` and
`extract_inputs_coverage` of `build_feedback_index.py`, whose `build_index` does the same inline, and never
reads a possibly stale index file; that module is not changed. A test asserts that its reports equal the
Untriaged list of `build_index` on the same fixture. An uncovered report that declares no finding is still
named, on one line that says so. With no such report it prints one sentence
and exits 0. `--untriaged` without `--emit`, or `--table` outside `open-rows`, is a usage error, exit 2.

The usage text and the module docstring name the new forms. Runtime output stays ASCII except for text
quoted from the documents.

**Acceptance criterion:** each of these is a fixture whose test fails on `1be3d81`: in a folder named `keel` a reworded row of each of `E`, `Q`, `SW` and `W` is one row with the newest status, and in an unlisted folder it is two; a `B` row in a folder named `convoy` whose newer table ends in a note stays open; `E3b` superseded by an `SW` id closes and one superseded with only a decision id does not; a `waiting` row is open; rows sort by prefix, number and letter; `--table` prints as many table lines as its count and as plain `open-rows`, resolves `same`, `same file, ...`, `unchanged`, a `Home` header and a missing home column, cuts at 160 characters with balanced backticks, and keeps an escaped pipe; a corpus with that output pasted into a newer triage document has the same open rows; `--untriaged` lists exactly the uncovered reports, one without findings included, and prints its sentence when there is none; both usage errors exit 2 and print the usage line, which today's code does not. On craft-collection's real folder the `T` rows listed are the same before and after.

### §4 The review-panel and phase-brief references (T316a, T304b, T379a, T379b, T441a)

Text in three references, pinned by `scripts/test_review_panel_text.py` and
`scripts/test_phase_briefs_text.py`.

- **T316a.** The output block of `plugins/session-workflow/skills/review-panel/references/prompt-template.md`
  gains a "Could not verify" line: each claim the review rests on that the reviewer could not check, and
  what would check it. The synthesis starts its check of factual claims from those lines.
- **T304b.** For a design that carries a recommendation, the reviewer gets a copy without the
  recommendation and without its per-option verdicts, and the output block has a "Candidate ranking" line,
  used when the brief names options.
- **T379a.** In "Re-review mode", each lens gets the difference between the two versions with its prior
  findings and reads the changed lines first, and one fresh reviewer who has not seen the first round joins
  the resolution check.
- **T379b.** `plugins/session-workflow/skills/review-panel/references/personas-design.md` gains a security
  lens framed as a defensive coverage review: gaps are reported as missing or wrong rows (source, asset,
  missing control, evidence), with no exploitation steps, commands or payloads. For a confinement or
  boundary design, the reviewer builds the smallest stand-in and lists what can be reached from inside it.
- **T441a.** In `plugins/session-workflow/skills/context-handoff/references/phase-briefs.md`, a fixed
  constraint quotes the owner's words with their date, or cites the file that holds the rule, and the
  author's own suggestions are labelled "the author proposes" and never listed as fixed. The rule is stated
  once, in "How a brief uses a phase", and the Design phase's "constraints already fixed" points to it.

`prompt-template.md` has 657 words by `wc -w` and ends at 657 or fewer: the additions are paid for by
tightening its present prose, with no field, rule or warning lost. `personas-design.md` and
`phase-briefs.md` have no ceiling, and each grows only by the text named here.

**Acceptance criterion:** the two test files pin the new fields and rules and are red on `1be3d81`; `prompt-template.md` has at most 657 words; every field and rule the template has today is still there, by an independent reader's comparison.

### §5 The claims table and the brainstorming read (T395a, T331a, T109a, T95a, T71b; T296a in its own commit)

**The claims table**, one edit of `plugins/humblepowers/skills/verification-before-completion/SKILL.md`:

- T395a: the row `plugins/humblepowers/skills/verification-before-completion/SKILL.md:34` `Delegated work done`
  covers another actor's report by any channel: a subagent, a peer session, a workflow's summary. "Delegated
  work" says the same. One new row covers a claim handed on or recorded (a command someone will run, a
  figure, a fact in a document): it requires the reading that shows it, with the condition it was measured
  in. A recommendation about existing work is such a claim and cites that work's record.
- T331a: one new row, an operation applied (a rebase, merge, upgrade, deploy or data move): it requires the
  end state read back on each target the request named; a success line or exit 0 is not sufficient.
  "Requirements met" is checked against the request in the user's words and the plan.
- T109a: "Artifact ships right" also covers emitted output (SQL, a generated script or plan), which is run
  once on its real target; a green suite over a double is not sufficient.
- What pays for the rows, since the body is at 799 of 800 words: the section "Wording that signals an
  unverified claim" moves to `references/evidence-fabrication.md` (about 39 words with its heading), the end
  of "Boundaries" that repeats the bug-fix rule goes (about 20), and the rest is tighter wording of rules
  that stay, the bug-fix paragraph of "Regression tests are red-green verified" first. The body points to
  the reference for the moved section. Three procedures stay in the body with their mechanics: the exit
  code after a pipe (gate step 3), the restore by the inverse edit, and the baseline of "Finishing a
  change". The arm in `evals/arms/verification-vnext/` displaces exactly those three, and its README holds
  that change out of the plugin until it is measured.
- T95a, in the reference: a delegation that expects a proof asks for the exact command that produced it,
  with its flags and working directory, so checking it again is running it again.
- T71b, in the reference: a pipe into `tail` returns the pipe's exit code and drops the part that names the
  failure; save the whole output to a file and search it, and for a count run the counting form.

The body ends at 800 words or fewer by `scripts/word_budget.py`, and at or above the body of the arm in
`evals/arms/verification-vnext/`, whose test compares them. The description does not change.

**T296a, in its own commit.** In step 1 of `plugins/humblepowers/skills/brainstorming/SKILL.md:18`, the
sentence "Read the area's ADRs and invariants; a conflict with an Accepted invariant is raised, never
softened." becomes: "Read the source of everything the design
asserts or asks about: ADRs and invariants, the code of each repository it will change, the current text of
any rule it says exists; a conflict with an Accepted invariant is raised, never softened." The body stays
at 560 words or fewer: the sentence is paid for in the same body, by text it makes redundant (the start of
"In existing codebases") and by tightening, with no step or gate lost.

A new test, `scripts/test_humblepowers_text.py` (to be created), pins the rows, the moved section, the two
reference lines and the step 1 sentence.

**Acceptance criterion:** the new test is red on `1be3d81` and passes; both bodies are within their baselines with `scripts/word_budget.json` unchanged; both descriptions are byte-identical to the base; `test_vnext_arm.py` passes; the three procedures the arm displaces are still in the body with their mechanics; every rule of the two bodies is still in the body or, for the moved section, in the reference, by an independent reader's comparison.

### §6 The measurement skeleton's shared-task paragraph (T556a)

`plugins/experiment-discipline/skills/experiment-rigor/templates/measurement.yaml:17` `only per-arm Wilson intervals`
describes intervals the skeleton stopped carrying when its `results` block left in 0.3.7. The paragraph says
instead that the per-arm intervals are planned, naming `analysis_plan.ci_method`, and keeps its warning:
those intervals price independent trials on a design whose unit is the prompt, so they will be descriptive
and the headline belongs on the clustered scale. Line 4, which runs past the block's width, is wrapped.
Comments only: the parsed document does not change. The skill's description is not touched.

**Acceptance criterion:** a test beside the template's existing tests, red on `1be3d81`, pins that the paragraph names `analysis_plan.ci_method` and calls the intervals planned, and that no comment line is longer than 100 characters; the file parses to the same document as the base; `validate.py --schema-only` passes on it.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR01 | §1 | yes |
| PR02 | §2 | yes |
| PR03 | §3 | yes |
| PR04 | §4 | yes |
| PR05 | §5 | yes |
| PR06 | §6 | yes |

No PR depends on another. PR02, PR03 and PR04 add to the same place of one CHANGELOG, so the second and
third to merge need that one conflict resolved by keeping all entries; the build session proves the six
together on a local integration branch.

## Definition of Done (this spec)

- Each PR is green under `convoy gate` with its phase, run by the build session and not by the
  implementer, and a reviewer who did not write it has run its checks and one adversarial mutation.
- The six branches merged together in a scratch integration branch pass every gate command.
- Every CI job is green except `release-discipline`, and `gate`, which needs it, on the five PRs that touch
  a plugin; the PR body says so and why.
- PRs stay open. The merge, the versions and the tags belong to the release.
- Generated / mirrored / snapshot artifacts downstream of touched surfaces: `AGENTS.md` (generated from
  descriptions, none of which changes; `scripts/gen_agents_md.py --check`); `scripts/red_proofs.json` (its
  entries name test functions, so a renamed test is updated there; `evals/harness/test_red_proofs.py`).

## Pre-mortem certification

- **Reviewer:** pre-mortem-review@0.27.1, a subagent that did not write the spec; the same reviewer read rounds 1, 2 and 3
- **Verdict:** CERTIFIED
- **Verdict source:** blind-round
- **State reviewed:** as-design
- **Base:** 1be3d8114150f01c45c42b143edefc6831dd6dcf
- **Certification artifact:** `docs/specs/2026-12-25-feedback-rows.premortem-r3.md`; rounds 1 and 2 are saved beside it
- **Date:** 2026-12-25
- **Reviewed against:** `1be3d81`
- **Post-fold coherence:** the reviewer read the whole folded spec again in round 3 and found one advisory, FM-17: one cell of the module map. It was folded after that pass, so the saved hash is the one of the text the reviewer read and `check-ready` warns that the hash moved. No other line of the body changed after the pass.
- **Failure modes considered & folded in:** FM-1 to FM-12 (round 1), FM-13 to FM-16 (round 2), FM-17 (round 3). In the saved passes a private folder path was replaced by a neutral one; nothing else in them was edited.

### Series review

- **Series reviewer:** pre-mortem-review@0.27.1, a second subagent that wrote neither the spec nor the series
- **Series verdict:** CONDITIONAL-CERTIFY
- **Operator:** the build session of this series, which applied the one condition (FM-14 of the series pass: the brief of PR02 now names the `--step` paragraph beside the three bullets) before any task started
- **Series artifact:** `docs/specs/2026-12-25-feedback-rows.series-premortem-r2.md`; the first pass is saved beside it
- **Base gate run:** docs/specs/2026-12-25-feedback-rows.base-gate.md

### Fold ledger

| Finding | Target section | artifact:line | Confirmed |
|---|---|---|---|
| FM-1 | §3 | `docs/specs/2026-12-25-feedback-rows.md:156` | yes |
| FM-2 | §3 | `docs/specs/2026-12-25-feedback-rows.md:161` | yes |
| FM-3 | §2 | `docs/specs/2026-12-25-feedback-rows.md:120` | yes |
| FM-4 | §5 | `docs/specs/2026-12-25-feedback-rows.md:240` | yes |
| FM-5 | §3 | `docs/specs/2026-12-25-feedback-rows.md:163` | yes |
| FM-6 | §3 | `docs/specs/2026-12-25-feedback-rows.md:195` | yes |
| FM-7 | §3 | `docs/specs/2026-12-25-feedback-rows.md:168` | yes |
| FM-8 | §3 | `docs/specs/2026-12-25-feedback-rows.md:185` | yes |
| FM-9 | §3 | `docs/specs/2026-12-25-feedback-rows.md:176` | yes |
| FM-10 | rules for every section | `docs/specs/2026-12-25-feedback-rows.md:92` | yes |
| FM-11 | §5 | `docs/specs/2026-12-25-feedback-rows.md:256` | yes |
| FM-12 | §2 | `docs/specs/2026-12-25-feedback-rows.md:134` | yes |
| FM-13 | §5 | `docs/specs/2026-12-25-feedback-rows.md:244` | yes |
| FM-14 | §3 | `docs/specs/2026-12-25-feedback-rows.md:195` | yes |
| FM-15 | §3 | `docs/specs/2026-12-25-feedback-rows.md:144` | yes |
| FM-16 | §2 | `docs/specs/2026-12-25-feedback-rows.md:136` | yes |
| FM-17 | Concept → module map | `docs/specs/2026-12-25-feedback-rows.md:77` | yes |
