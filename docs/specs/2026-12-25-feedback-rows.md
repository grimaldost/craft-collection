# Spec — the certain rows of the 2026-12-25 feedback triage

- **Date:** 2026-12-25
- **Kit:** 0.27.1
- **Status:** ready
- **Audience:** the implementing agents of the series `feedback-rows-2026-12-25` and their reviewers
- **Rows:** T544a (repository); T306a, T374a, T311a, T410a, T376a, T376e, T316a, T304b, T379a, T379b, T441a (session-workflow); T395a, T331a, T109a, T95a, T71b, T296a (humblepowers); T556a (experiment-discipline). Added by the amendment: T323a, T378a, T422a, T547a, T431a, T301a, T433a (session-workflow); T530a (repository). Added on 2026-12-26: T432a, T418b, T545a, T421a (session-workflow)
- **Output artifact(s):** nine changes now and three held ones, which reach `main` in five pull requests, PR12 alone, and one for engineering-discipline (see Amendment, "Release pull requests"); no change moves a version itself; those that touch a plugin carry a CHANGELOG entry under `## [Unreleased]`, and PR01, PR08 and PR12 touch no plugin and have none

## Context

The craft-collection triage of 2026-12-25 marks 24 rows as certain: corrections with any count, and
additions with three or more reports. Nineteen are built here. Five were not, until the Amendment took them in: T432a and T418b
(`anchor_inject.py`), T545a (`owner_acts_gate.py`) and T421a (`feedback_nudge.py`) change files that the
opencode port owns this week, and T547a changes the output style, whose text another change holds.

Every premise was read again on `1be3d81` on 2026-12-25, and the script defects were run there:

- With stdout piped, a suite of three modules printed nothing until its end, 6.1 s, and the failing
  module's traceback went to stderr, away from its `FAIL` line.
- `triage_audit.py open-rows` on keel's feedback folder reads 12 rows and says that 18 documents hold
  rows it did not read. Read by id, that folder has 93 open `SW` rows. `open-rows --table` and
  `coverage --emit --untriaged <dir>` exit 2: neither option exists.

## Goal

Nineteen rows land as six reviewable changes, and two more rows as two (see Amendment), each proved by a check that is red on `1be3d81`.

## Gate commands

Run from the repository root, with Python pinned to 3.14.3:

- `python scripts/run_tests.py` with PyYAML available: every `test_*.py` under `plugins/`, `evals/` and `scripts/`
- `validate_plugins.py`, `check_gate_claims.py`, `gen_agents_md.py --check`, `lint_register.py`, `word_budget.py`, `ascii_runtime_lint.py` and `subprocess_encoding_lint.py`, all under `scripts/`
- `ruff check .` and `ruff format --check .` at 0.16.8
- the held-out judge of each section, kept outside the repository and run by `convoy gate` with the phase of that change

Base run on `1be3d81`, 2026-12-25: the 91 test modules, the seven scripts and both ruff commands exit 0.

`scripts/check_release_discipline.py` is red on every change that touches a plugin, by design of this
series: no change here moves a version itself; a release commit on top of a plugin's changes does, after the judge
ran (see Amendment, "Release pull requests"). The judge accepts that one finding ("the version is still")
and no other.

## Non-goals

- Every row the triage marks design or deferred. The five rows named in Context were a non-goal until the Amendment took them in.
- Any tag or merge. A version moves only in the release commits that the Amendment names.
- Skill descriptions: an edit there moves a measured trigger baseline. One exception, §7: `feedback-triage` is
  manual-only, so its description is not in the model's listing and has no baseline to move.
- `scripts/word_budget.json` and `scripts/reference_budget.json`: no ceiling rises.
- The body of the arm `evals/arms/verification-vnext/`, a candidate not yet measured. §5 changes the shipped text it was
  written against, so its README marks it stale, to be built again before a run, and its test compares the two sizes only while it is not stale.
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
| Who starts a manual-only skill in a delegated run | `plugins/session-workflow/skills/feedback-triage/SKILL.md` |
| Comparison of a shell-reading hook with its last release | `evals/harness/hook_differential.py` (to be created) |
| Corpora of that comparison | `evals/harness/hook_corpora.py` (to be created) |
| Loosenings accepted on purpose | `evals/harness/hook_differential_accepted.json` (to be created) |
| The forms of a report to the reader | `plugins/session-workflow/output-styles/step-digest.md` |
| What carries an ask, and the list that outlives the turn | `plugins/session-workflow/hooks/final_block_gate.py` |
| The leading `cd` | `plugins/session-workflow/hooks/series_guard.py` |
| The Cursor's line shape and its writer | `plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py` |
| The vocabulary block | `scripts/gen_agents_md.py` |

## Numbered sections

Rules for every section. Each change is its own branch from `1be3d81` (a held one, from the base the manifest gives), with a test in the repository that
was watched failing first. Prose stays plain; a change to a body or a reference names in its CHANGELOG
entry what it took out. In PR02 to PR07 and PR09 to PR11 a CHANGELOG entry goes under `## [Unreleased]`, placed above the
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
  shape that covers both cases was an open owner decision when this section was written; §11 settles it.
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
- T109a: "Artifact ships right" also covers output generated to be run (SQL, a script, a query or infrastructure plan), new or changed in behavior, which is run once: on its
  real target only if read-only or the user asked for that run, else on a throwaway copy or as a dry run; the claim says which. Asking for a script is not asking to run it, and nothing in the skill authorizes an operation; a check that was not run is reported as not run, with the reason; a green suite over a double is not sufficient.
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
- T71b, in the reference: without `pipefail`, a pipe into `tail` returns `tail`'s exit code, not the command's, and drops the part that names the
  failure; save the whole output to a file and search it, and for a count run the counting form.

The body ends at 800 words or fewer by `scripts/word_budget.py`. The description does not change. The arm in
`evals/arms/verification-vnext/` is marked stale: its body copies text these rows rewrite, and a run on it would measure the old text beside the change it proposes. Its test keeps the digest of the shipped body the arm was built from, fails when the mark and that digest disagree, and holds a stale arm to the recorded word budget alone. (The first version of this section left the arm alone and relied on that comparison.)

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

### §7 What a brief must say because its reader cannot find it (T323a, and the vocabulary line)

Two things stop the reader of a brief, and only the author of the brief can prevent them.

**A brief cannot start the triage.** `feedback-triage` is manual-only, and the lock stays: that is the owner's
answer. Nothing tells the author of a brief, and six reports show a delegated triage that stops at the refusal. Two
texts say it.

- The description in `plugins/session-workflow/skills/feedback-triage/SKILL.md:12` `maintenance — never run proactively`:
  it keeps every present clause and says that a brief cannot start this skill, and that in a delegated pass the
  owner types `/feedback-triage` in the child session. The description is what `AGENTS.md` and the skill listing of
  a harness without the flag show, so it reaches a reader who has not started the skill. The body does not change:
  only a session where the owner already started the skill reads it, and it is at its word ceiling (1,827). The
  description stays under the validator's limit of 1,536 characters; it has 1,259 now.
- `plugins/session-workflow/skills/context-handoff/references/phase-briefs.md`, "How a brief uses a phase", one
  bullet at the end of the list: a brief cannot start a manual-only skill (`feedback-triage`, `evaluate-skill`,
  `consolidate-knowledge`); it says that the owner types the command in the child session, and the receiver asks
  for that in its first message and does the work that does not need it meanwhile. The Measurement phase's line on
  `evaluate-skill` stays.

**An agent that receives no instruction file does not know the nouns.** The project's words for units of work reach
a session through a block in its root instruction file, and some agents get no such file. In the same reference, one
bullet after the one above: when the receiver gets no instruction file, the author pastes the output of
`keel vocabulary` for the folder into the brief's opening context; when the command is absent, or reports
`not bound` or an error, nothing is pasted. The reference has no word ceiling.

`AGENTS.md` is generated from the descriptions and is regenerated with `scripts/gen_agents_md.py`. The frontmatter
stays valid for `scripts/validate_plugins.py`, with `disable-model-invocation: true` unchanged.

**Acceptance criterion:** a text test, red on `1be3d81`, pins the statements on manual-only skills, the flag and the order "the owner types the command in the child session", and the vocabulary bullet with its command and its two cases of nothing pasted; the test also asserts that every skill the bullet names carries the flag, read from the frontmatter, and that every manual-only skill of session-workflow is named; the skill body is byte-identical to the base; `gen_agents_md.py --check`, `validate_plugins.py` and `test_manual_only_skills.py` pass.

### §8 One comparison of a shell-reading hook with its last release (T530a)

Three hooks decide by reading shell text. Two are compared here: `plugins/engineering-discipline/hooks/uv_enforce.py` and
`plugins/session-workflow/hooks/owner_acts_gate.py`. The third, `plugins/session-workflow/hooks/series_guard.py`, is not yet, and the output says so. Their tests are lists of examples, and across the rounds that
changed them only a comparison over generated commands found every regression. The two programs that did it lived
outside the repository. They come in as one harness, reworked, not copied: `evals/harness/hook_differential.py` (to
be created), `evals/harness/hook_corpora.py` (to be created) with the generators, and
`evals/harness/test_hook_differential.py` (to be created).

**The command line.** `hook_differential.py [hook ...] [--candidate-dir DIR] [--baseline-dir DIR] [--accepted FILE]
[--sample N]`. A hook is `uv_enforce` or `owner_acts_gate`; none means both. Each folder option is a `hooks/` folder and
needs exactly one hook named, or it is a usage error. The release of a given baseline is the version in the plugin
manifest beside it (`../.claude-plugin/plugin.json`), written as its tag.

**The two sides.**

- The candidate is the working tree, or the folder given by `--candidate-dir`. The baseline is the same `hooks/` folder at the plugin's newest release tag,
  by version number, that is an ancestor of `HEAD` (`git archive <plugin>--vX.Y.Z`), or the folder given by
  `--baseline-dir`. Each side runs in a process of its own with its own folder first on the import path, since both
  hooks import siblings by name.
- When the hook's folder is equal on both sides, leaving out its tests, line endings and files that git ignores, the
  harness prints `unchanged since <tag>` and reads no corpus.
- A side that is only half loaded is an error, exit 2, never a pass: a function the harness asks for is missing;
  for `owner_acts_gate`, `GOVERNED_FILES` is empty (the hook then allows everything) or `_frozen_reader()` returns
  no module. So are a missing tag, an empty corpus, and a corpus on which the baseline finds nothing to block.

**The question asked of each hook,** in its reading of bash.

- `uv_enforce`: `verdict(command, True, False)`.
- `owner_acts_gate`: the acts that `_frozen_acts` and `read_shell_acts` find together, the two readers the hook
  decides with, called without its time limit so that a busy machine changes no verdict. An act is its family, its
  key and whether the hook would deny it or only log it (the `shell-write` arm). A reader that raises on a command
  gives no acts for it, as in the hook; such cases are counted and printed. `_frozen_acts` swallows its own failures
  and logs them, so the hook's state folder is set inside the run folder and what it logs there is part of the count.

**A loosened case** is a command that the baseline blocks and the candidate allows, or an act denied by the baseline
that the candidate does not find or would only log. Each one is taken to bash.

- For `uv_enforce` the command is run, and the run decides first.
  - **Where.** Each run of a case starts in a new folder inside the run folder, which is also its `HOME` and holds only what
    the generators name to enter or to read, so that a `cd` or a `source` before the call does not end the command. The environment
    is built and not inherited, stdin is empty, and there is a time limit.
  - **What it reaches.** Its `PATH` holds one folder and nothing else. In it, a recorder stands for every program the
    generators name and appends its name and arguments to a log outside the case's folder, by absolute path; wrappers that
    change `PATH`, raise privilege or leave the machine (`sudo`, `env`, `ssh`, `nohup` and the like) are recorders that
    then run the rest under the same `PATH`, after skipping their own options with their values, assignments for `env` and the host for `ssh`; with nothing
    left they run `bash` on their stdin. A closed list of real tools (`bash`, `sh`, `cat`, `tee` and the few the corpus
    needs) is passed through by absolute path.
  - **What is refused before anything runs, exit 2.** A generated name in none of the three; a program named by an
    absolute path; what gives a shell another `PATH` without naming a program (a login option, `command -p`, an
    assignment to `PATH`); and a redirection target or file argument that is absolute or holds `..`, `/dev/null` and
    `/dev/stdin` apart.
  - **The log.** One call to a line. An argument made only of letters, digits and `-_./=:@%+,` is written bare, since
    `blocked_match` drops quoted text; any other goes between single quotes, with a newline or a quote in it replaced,
    so that no text inside an argument reads as a command.
  - **The verdict.** Each loosened case runs twice, with recorders that return 0 and then 1, since a branch may hang on
    it. The log is read when every process of the run has ended. The case is a regression when the baseline's
    `blocked_match` matches a line of either log.
- For `owner_acts_gate` nothing runs. Bash prints its own reading of the command (`declare -f` of a function whose
  body is the command, with placeholder names for the governed programs, changed back before anything reads the
  result), and the case is a regression when the baseline still finds the lost act in that reading.
- **What bash cannot settle is a regression:** a timeout, no bash, or a command that only the function form refuses,
  such as one that ends in an open heredoc. A refused command is set apart as a syntax error only when nothing of it
  can have run: for `uv_enforce`, when the log is empty; for `owner_acts_gate`, when it is a single line that
  `bash -n` refuses. Bash runs each complete line before it reads the next, so a later error proves nothing.

**A loosening made on purpose** has one place: `evals/harness/hook_differential_accepted.json` (to be created), a
list of entries with the keys `hook`, `tag`, `command` (the exact text) or `class` (the name of a generator class), and
`reason`. A case it names is
counted and printed, not failed. An entry holds only for its own baseline tag: after the next release it matches
nothing, and the harness prints it as stale, to be removed. It is not a failure then, so that a release does not
turn every open pull request red. An entry is reviewed as evidence, as a red proof is.

**Shown and never a failure:** a tightened case (the candidate blocks more), and a lost act that the hook only logs.

**Which bash.** On Windows, `usr/bin/bash.exe` of the Git installation that `git` on the `PATH` belongs to: the one in
its `bin` puts system folders in front of the `PATH` it is given, and the launcher in the system folder starts another
system. Neither is used; elsewhere, `bash` on the `PATH`.

**Corpora.** Generated, deterministic, with a fixed seed: for `uv_enforce` the grid of heredoc operators, delimiters,
bodies, wrappers and terminators and the later family of programs, prefixes and suffixes; for `owner_acts_gate` the
grid of redirections in every position of a governed command, and its wrappers. `--sample N` takes a seeded sample
for a quick look; CI never uses it.

**Output and exit code.** The harness prints the count of cases read, blocked by the baseline, loosened, harmless, accepted,
tightened, set apart and raised, and one line that says what it does not compare: `series_guard.py`, PowerShell, the sentence that
authorizes an act, the time limit, and, for `uv_enforce`, programs named by an absolute path and login shells. It exits 0 with no regression; 1 with at least one, listing the shortest ten
with both verdicts and what bash showed; 2 for an error or usage.

**CI.** A job `hook-differential`, placed after `release-discipline` in `.github/workflows/ci.yml` and, like it, for
pull requests only, checks out the full history with tags and runs the harness for both hooks; it costs seconds
when neither hook changed. `gate` needs it: the line becomes
`needs: [railform, plugins, release-discipline, hook-differential]`, the exact form `railform adopt` writes, since
that block is compared with it. Actions are pinned by commit as in the other jobs.

**Documents.** `CONTRIBUTING.md` lists the job, says that a change to either hook runs the harness before the push,
and says when an entry in the accepted file is right. `evals/README.md` says what the harness is, in a few lines.
`scripts/red_proofs.json` classifies both new files, the harness under proofs and the corpora under exempt, or
`evals/harness/test_red_proofs.py` fails. A third hook that reads shell joins by one entry in the table of hooks;
none is added here.

The harness changes no hook. No text or fixture names a private path, and the generated commands use the
placeholder names of the present tests.

**Acceptance criterion:** each of these is a test, with a baseline folder given: a candidate `uv_enforce` that skips every heredoc body is a regression because the recorder ran (`bash <<EOF`, tried with `pip install` and with `python -m venv`), also when the output goes to `/dev/null`, when the text goes to `ssh`, when the call hangs on the exit code of another program, when it follows a `cd`, when it runs in the background, when the text has a syntax error on a later line, and when the heredoc is never closed, while one that skips only a body fed to `cat` is not; a candidate `owner_acts_gate` whose readers miss a governed command behind a redirection is a regression, with the act, and so is one that turns a denied act into a logged one; an open heredoc that only the function form refuses is a regression; an accepted case passes and is counted, and an entry for another tag is printed as stale and accepts nothing; a side without `governed_home.py`, one without the 0.31.0 copy, a missing tag, a corpus that blocks nothing, a generated program in no list, a login shell, `command -p`, an assignment to `PATH` and an absolute file target each exit 2, the last five before anything runs; the folder the harness was started from is unchanged after a run; an argument that holds a blocked command is not read as one; an unchanged folder prints `unchanged` and exits 0; a tightened case exits 0 and is counted; the system-folder bash is refused; two runs of a generator give the same corpus; and the commands run see no `PATH` entry but the run's own. On the repository as it is, the harness exits 0 for both hooks; with `--baseline-dir` on engineering-discipline 0.6.3 and on session-workflow 0.31.3, the newest releases whose hooks differ from the tree, it reads the whole corpus, and the pull request shows its output. `railform adopt --check`, at the commit that `ci.yml` pins, finds no drift.

### §9 The forms of a report to the reader (T378a, T422a, T547a)

**Today.** The style asks for a block of four labelled fields after any turn that did work (`plugins/session-workflow/output-styles/step-digest.md:27`), with every ask repeated in full (`:38-39`). The gate reads a Decisions heading as an ask (`plugins/session-workflow/hooks/final_block_gate.py:104`), takes two shared words for a repeated ask (`:312`), and empties its list at an owner-typed prompt (`:346-350`), so an ask dropped later is never named.

**The five forms.** The style holds this table, word for word:

| form | when | answers | limit |
|---|---|---|---|
| turn reply | a turn that did work | what changed, what is needed from the reader, what comes next | 700 characters |
| decision request | a new decision | what to decide, between what, the recommendation and why, what waiting costs | 900 each |
| program state | asked for; after more than a day; a series closes | what it is, what runs, what changed, what waits for the reader | 1,200 characters |
| closing report | a program closes; a study is delivered; asked for | was the promise delivered, how it was checked, what is left, the decisions owed | first screen |
| hand-back | between agents | `context-handoff` | as there |

**Rules of the style.**

- It describes its reader: a project manager of long work, who keeps no details.
- The 700 and 1,200 leave decisions out: each new one has its 900, each old one its line. No hook measures length.
- A new decision goes in full, once, as a question to the reader: `Should I ...?`, `Do you want ...?`, `Devo ...?`, `Posso ...?`. An approval, or an act only the reader can do, needs no options, and "no recommendation" is allowed.
- Every later message gives it one line, and no count replaces it: `Still open (since 23 December): delete the old index? I recommend deleting it.` About 160 characters, with any deadline, and a place only if a document or link.
- Two lines close a decision, once, in the ask's own words: `Answered (<the ask>): "<the reader's words>"` and `Withdrawn (<the ask>): <reason>`.
- The style shows the labels in English and in Portuguese (`Em aberto (desde 23/12)`, `Respondida`, `Retirada`); other languages get the English ones. The rest is in the reader's language.
- Several asks are numbered: never refer to an ask by its number alone. The lines end the message: what blocks work now, what leaves a risk open, oldest first.
- After a notice with nothing new, one or two sentences, then the lines. A direct answer, clarifying question or trivial step needs only the lines.
- When the reader's last message, not one just received, is over a day old by the clock, the next message is the program state, with every open decision in full, once. It is read from branches, pull requests and runs, and the decisions still open in this session from its anchor.
- A technical choice hard to undo or visible to the reader gets one line, once, when made.
- A turn reply has no field labels; it says what is not done or verified and when nothing is needed. A code or label coined in the session never stands alone.
- A closing report is its own document, linked from the message; a series gets one only when asked.
- A next-step box carries the question. The message still holds each new decision in full, question included, with no second final one: the gate sees only a question addressed to the reader. When the host wants its next-step tool first, the message is written once, after it.

**What the owner answered.** The question put on 2026-12-25 was option (a): one or two sentences when there is no new decision, one line for an ask already made, and the full list again after a day without conversation. The answer (paraphrased, 2026-12-25) accepted it as written and wins over the design of 2026-12-20:

| Point | Design | Specified |
|---|---|---|
| Old decisions | a line for the pressing ones, a count for the rest | a line each (open point 1) |
| Deadline | a reason for a line | said in the line |
| Nothing new | one line | one or two sentences after a notice, then the lines |
| After a day | the state, in a reply to the reader | also after a notice |
| The full list | on the page | each decision in full (open point 2) |
| The 700 and 1,200 | old decisions count | none counts: no page holds them |
| Choices to veto | on the page | one line, until a page exists |
| Closing | an entry with the reader's words | the two closing lines |

**Rules of the gate.** A word is a content word of three letters or more, or a number, but not the number of a list item, in the message or in a parenthesis; a lone number of one or two digits closes nothing. The stop list gains the short function words of both languages: the, and, for, not, now, you, can, may, que, com, por, uma, dos, das.

- Never an ask: a Decisions heading, alone or with "none" after it and no request in the rest of the line; a label that reports a decision as recorded; and the three exact lines. A list marker, number or bold before the label is ignored; the parenthesis is not empty.
- `Still open` names its ask between the colon and the question mark. It carries the ask it shares most words with; a tie goes to one still owed, then the oldest. A line with a number carries only an ask with that number, if one is listed.
- Only `Answered` and `Withdrawn` take a decision off the list. They close the ask whose text the parenthesis repeats, else the one ask that has all its words, compared by the first four letters and numbers whole. When two have them, neither closes and the advice names both; the lines that fit no ask are named together, once a round in all, and one written after that notice waits for the next round; with no content word, only the text closes. The list is read as the message found it, before its new asks are recorded. `Answered` needs a quotation and `Withdrawn` a reason. The quotation is not checked: that would mean storing the prompts.
- In full means the same ask put again, as a question or in words the detector reads as an ask; one question carries one ask. Until the next owner-typed prompt, and never after a gap, the present two-word rule, with its words of four letters or numbers, also counts for the rest of the text.
- Two asks are the same when the text is, or when one holds every word of the other and that is three words or more; they are joined under the longer text.
- An owner-typed prompt keeps the list, and each ask is owed a line again; one that nothing carries is named once until the next. Only two things leave at it: a list heading, a label with nothing after its colon or spaced dash (with a request there it is an ask), and a courtesy not put as a question: "let me know if", "if you want", "me avise se", "se você quiser".
- More than 24 hours after the last owner-typed prompt, every ask is owed in full, once: carried so after a notice, it is not asked again at the owner's return.
- `--health` counts and prints, from a record outside the cap on events: asks answered and withdrawn, headings and courtesies that left, the shorter text of joined asks, and asks cut by the cap of 40 or past the tenth new one of a message. What the console cannot encode is escaped.
- A hint, in every mode: a sentence that asks nothing and has the first word, two thirds of the words and all the numbers of an ask not carried is logged as `maybe answered`.
- The advice offers all three lines; after a gap it asks for each ask in full and offers only the two that close.

**What changes together.** The style and its description, so `AGENTS.md` too; the gate, its docstring and its text in `hooks.json`; the plugin README (`:87-93`, `:209-230`), the root README (`:75`, `:130`, `:151-158`) and `docs/portability.md:65-67`. Two of the 21 gate tests pin the emptied list and change: `test_prompt_submit_resets_the_ledger` and `test_an_owner_prompt_after_a_notification_still_resets`. In `scripts/test_step_digest_text.py`, `FIELDS`, `REPEATED_IN_FULL`, `NO_POINTER`, `NO_TOTAL_CAP` with its pattern and `ONE_QUESTION_LAST` go; `OPTIONS_AND_RECOMMENDATION` becomes the four parts of a decision request; `ASK_LINE_OMITTED_UNDER_A_BOX` and `DECISIONS_STILL_IN_FULL` become the sentence on a decision beside the box; the other pins stay.

**Other texts on putting a decision** stay, since their reader or moment differs: `context-handoff` (`plugins/session-workflow/skills/context-handoff/references/phase-briefs.md:143`), `plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md:59-61`, `brainstorming`, and the deny text of `plugins/session-workflow/hooks/owner_acts_gate.py:1771`. The release note says a reader's instruction file may define these forms too.

**Stays.** "While working"; the deliverable a later step reuses; `keep-coding-instructions: true`; the style's name and path; observe by default; exit 0 on every path. The style goes from 712 to 751 words: the 39 pay for the five forms and their limits, the lines that keep a decision open or close it in two languages, and the message after a day away.

**The opencode port and the release.** The bridge lists hooks by digest and version, so its session records the list again. This ships with the plugin's other changes, after 0.33.0.

**Risks.** An answered ask is named after each owner's prompt until its line is written: a line, where a wrong removal costs a decision. A mistaken closing line removes an open ask, and a decision put as a courtesy leaves; `--health` shows both. The last message before the owner's next prompt can omit an ask an earlier one carried. The list is per session, and the gate only records by default.

**Acceptance criterion:** the style states these forms and rules; the gate keeps an open decision until a closing line names it, names what the message leaves out, asks for the full text once after a day, and shows what left; new cases are red on `1be3d81`.

### §10 A leading `cd` out of the start folder is refused (T431a)

**Today.** `plugins/session-workflow/hooks/series_guard.py:419` `_cd_target` reads an opening `cd` only to find the repository of a `gh pr create`. Any other command leaves earlier, at `:640` `if 'create' not in command`. A Bash payload with `cd <elsewhere> && git log -1` gave exit 0 and an empty stdout. In the harness that `cd` can become the session's folder: seven reports record it, and a written rule did not stop it.

**Asked for.** In the PreToolUse arm, before that exit, for a call named `Bash`:

- The start folder is the first `cwd` in the session's transcript, as `plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:183` `start_cwd` reads it, else the payload's `cwd`. A relative target resolves against the folder the previous `cd` reached, first the payload's `cwd`.
- Each `cd` that opens the command is read in turn. The first that leaves the start folder refuses the call, whatever follows: `cd ../elsewhere; ls`, `cd <elsewhere> || exit 1`, `cd sub && cd <elsewhere> && ls`. Folders are compared by whole names, so `start-two` is outside `start`, with the system's rule for case, both as written and after links are resolved: inside by either reading passes. A network path (`\\server\share`) is compared as written only, since resolving it can wait on the network.
- A target inside the payload's `cwd` passes too, so a session the harness moved is not refused in its new folder.
- The reason names both forms, with the folder quoted and in forward slashes: `git -C "<folder>" ...` and `( cd "<folder>" && <command> )`, whose closing parenthesis stands on its own line after a heredoc or a comment.
- A target the text does not give (`cd -`, `cd "$DIR"`, a substitution) passes.
- It has its own mode, `SESSION_WORKFLOW_LEADING_CD_GUARD`: unset, `observe` or an unknown value logs `observe-deny` and prints nothing, `deny` refuses, `0` is off. `SESSION_WORKFLOW_SERIES_GUARD=0` turns both rules off, and its `observe` keeps this one from refusing. Each logs one line, with no path. A call whose payload has a non-empty `agent_id`, made inside a subagent, passes and logs nothing.
- The plugin README describes the leading `cd` and shows `( cd "<folder>" && <command> )`; the table in the root README and the description in `hooks.json` name the refusal.

**Stays.** The series rule and its log, which `test_series_guard.py` holds, and its reading of the form in parentheses, which a new guard holds. One existing test changes: `test_keel_series_relative_path_resolves_against_the_cd_directory` expects a leading `cd` to another folder to pass. Three others that `cd` elsewhere in Bash would still see a deny, but from the new rule. All four get a start folder that holds both repositories, so that they keep testing the series rule.

**The opencode port.** The digest is recorded again by the port's session. A call that arrives by `tool_profile` is not refused.

**Risks.** A false refusal costs most. These must pass, and each is a case in the tests: a subshell with or without spaces; `cd` inside the folder, by full or relative path; a quoted path with a space; the start folder itself; a worktree under it; `pushd`; a `cd` that is not leading; PowerShell's `Set-Location` and `cd`; `cd -`; `cd` alone; `cd` in a pipeline, `cd <folder> &` and any call sent with `run_in_background`, in `bash -c`, or in quoted or heredoc text. Two traps are in the code to be reused: `:482` skips the empty statement that an opening parenthesis leaves, so the same loop would refuse the subshell the message recommends; and `:395` reads `cd` with no argument as the home folder. One false refusal is accepted: a whole list in the background, `cd <elsewhere> && npm start &`, is refused though the shell does not move, because the `&` is read at the end of the list and not at the `cd`. The misses are accepted: `set -e; cd <elsewhere>` passes, and so does a `cd` into a worktree under the start folder. A `cd` into a folder the owner added to the session is refused, because the payload does not name those; the forms in the message work there.

The owner settled open points 9, 10 and 11 on 2026-12-25; 9 and 11 changed that night, after the measurement written there, and wait for the owner's review. **It ships observing. Before it refuses by default,** its precision is read on real sessions, and one real session run with `deny` shows the refusal, the session's folder unchanged, and both named forms working. The pull request records that run.

**Acceptance criterion:** each listed form that leaves the start folder is refused with both working forms named, each listed ordinary command and each call from a subagent passes, the default logs without output, and with `deny` the entry wired in `hooks.json` refuses; the refusals are red on `1be3d81`; the run in a real session is recorded before the rule refuses by default.

### §11 One cursor line shape, and the arm that writes it (T301a, T433a)

**Today.** Every reader keys on an English word: `plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:156` `_CURSOR_STEP`, used by the pointer (`:482`), the count (`:501`) and the fold ranking (`:1210`). On a Cursor with `- Passo 25: novo` and `- Passo 24: antigo`, the size warning printed ``Fold candidates: the Cursor has no `Step N` bullets to rank``, and `--step` then wrote `- Step 1: mais novo` above them. No arm replaces the section: `--set-cursor` gave `error: unknown argument --set-cursor`. Sessions write their own scripts for it.

New anchor features are frozen; the owner allowed this one as an exception.

**The shape.** An entry is a top-level bullet that opens with its id in brackets.

- `- [N] <text>`, with a whole number, is a numbered entry: `- [12] gate green, merge next`.
- `- [<track>] <state> | <next action> | <who acts>`, with a one-word name, is the line of a live track: `- [parser] in review | merge after the yes | owner`.
- The script reads the brackets and nothing after them. A checkbox (`[x]`, `[ ]`) and a link (`[12](...)`) are not ids.

**Who reads and writes it.**

- `--step` writes `- [N+1] <text>`; its printed line does not change.
- The ranking offers numbered entries, oldest first, never the highest and never a track.
- The pointer shows the highest number, else the first line, which for tracks is the one that acts next.
- An entry is its top-level bullet and the indented lines after it, nested bullets and a blank line between them included. Only top-level bullets need an id.
- `--set-cursor <anchor> [id ...]` replaces the body of the Cursor with stdin. To the end of the TAIL, under a dated heading, it moves word for word each old entry named by id, and every old line that belongs to no entry with an id and is not in the new text: prose, a kept question, a `Passo 24` bullet. A bullet with no id and its indented lines, a fenced block and a table move whole, unless all of it stands together in the new text. An id may be kept and folded at once: the old text moves, the new stays. Both happen in one atomic replace. The file's line endings and every other byte stay; the head size and the entries whose text was replaced are printed.
- It exits 2 and leaves the file untouched on: an empty stdin, a heading or the tail marker in it, a bullet with no id, an id twice, an unknown id to fold, an old entry neither kept nor folded, or anything to move in an anchor with no tail marker; and on a shape whose end is not certain: two headings that name the cursor, a heading under the Cursor's own, or one indented by up to three spaces that could be a section's, a line such as `## build` inside a code fence, a code fence left open or paired unlike Markdown, two old entries with one id, a new text that opens with an indented line, and a stdin that is not UTF-8.

**Old anchors.** `Step N`, bold or not, is read as the number N by the same readers. The count goes on: after `- Step 9: ...`, `--step` writes `- [10] ...`. A bullet with no id stays unranked, as today, and moves whole at the next `--set-cursor`.

**With §2.** This replaces the two shapes §2 gives the reference for now: the numbered-entry paragraph and the track line both take the bracket. §2's other rules stay, with the scope of `--step` (a run with one track) and the file's ceiling of 1,696 words. `commands/anchor.md` follows, in its Cursor bullet and its `--step` paragraph. Both texts name `--set-cursor`, and the pins §2 adds on its two shapes change here.

**Stays.** Selection, ownership, the budget and the reserved Cursor. In a scratch build, 12 existing tests changed because they pin the text written or printed: 11 in `test_anchor_inject.py`, one in `test_anchor_ownership.py`. The tests that read `Step N` stay, as the guard on old anchors.

**The opencode port.** The port's session records the digest again. It also held two open rows on this script (T432a, T418b): they are built on top of this change (see Amendment).

**Risks.** The new arm can lose state. The refusals above limit that, and the tail only grows. An entry kept by id with new text loses its old text, as a hand edit would, unless the id is folded too. An unanswered question kept as prose leaves the Cursor unless the new text repeats it; it is then in the tail.

**Acceptance criterion:** the writer, the ranking and the pointer agree on `- [N]` in an anchor that is not in English, an anchor with `Step N` reads as before, `--set-cursor` replaces and folds in one write with every other byte kept and no old line without an id lost, and each listed misuse exits 2 with the file unchanged; the new cases are red on `1be3d81`.

### §12 The vocabulary block in the generated AGENTS.md

**Today.** `keel vocabulary --check` on this repository prints `no vocabulary block` and exits 1. The block, five
lines with the nouns for units of work and the rule for when none fits, is how those nouns reach a session. keel
does not write it here, because `AGENTS.md` is generated: a hand-placed block would be erased by the next run.

**Asked for.** `scripts/gen_agents_md.py:40` `PREAMBLE` ends with the block, byte for byte as
`keel vocabulary --write` puts it into a file of a scratch folder, markers and digest included, and `AGENTS.md` is
regenerated. The generator does not call keel: the block is text, so the index stays reproducible where keel is not
installed. A comment beside it says how to renew it.

**The check.** `keel vocabulary --check` is run by hand, and by `keel check-ready` as a warning. It is not a CI job:
the digest is of the vocabulary resolved on the machine that runs it, which includes a user-level file that a CI
runner does not have.

**Stays.** Everything else in the preamble, `gen_agents_md.py --check` and `test_gen_agents_md.py`.

**Risks.** The block ages in silence when the vocabulary changes, until someone runs the check. The repository is
public; the block names nouns and one command, and nothing private.

**Released** on 2026-12-25: the owner answered that the block may enter each repository of the tools, one small pull
request in each.

**Acceptance criterion:** a test in `evals/harness/test_gen_agents_md.py`, red on `1be3d81`, finds exactly one block in the rendered index, with both markers and a digest, and finds it in the committed `AGENTS.md`; `gen_agents_md.py --check` passes; `keel vocabulary --check` exits 0 on the machine that wrote the block, and the pull request shows its output.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR01 | §1 | yes |
| PR02 | §2 | yes |
| PR03 | §3 | yes |
| PR04 | §4 | yes |
| PR05 | §5 | yes |
| PR06 | §6 | yes |
| PR07 | §7 | yes |
| PR08 | §8 | yes |
| PR09 | §9 | yes |
| PR10 | §10 | yes |
| PR11 | §11 | yes |
| PR12 | §12 | yes |

PR09, PR10 and PR11 were held until the port's release. (On 2026-12-26 that release reached `main`; the three are built and wait in the pull request of session-workflow 0.34.0.) They start after the port's release is on `main`, from the session-workflow
branch rebased on it, which holds PR02, whose text and pins PR11 changes. No other PR depends
on another. PR07 and PR04 edit `phase-briefs.md` in different paragraphs, and PR07 adds to the same CHANGELOG.
PR02, PR03 and PR04 add to the same place of one CHANGELOG, so the second and
third to merge need that one conflict resolved by keeping all entries; the build session proves the nine
together on a local integration branch.

## Definition of Done (this spec)

- Each PR is green under `convoy gate` with its phase, which runs the tests the change touches and the held-out
  judge, run by the build session and not by the implementer, and a reviewer who did not write it has run its checks and one adversarial mutation.
- The whole suite and the repository gates pass in the CI of each of the seven pull requests, on its final head, whose only commit after the judged ones and
  their merges is the release commit.
- The nine branches merge together in a scratch integration branch, and there the tests that any of them
  touches, `gen_agents_md.py --check` and `validate_plugins.py` pass.
- Every CI job of the seven pull requests is green on their final head, `release-discipline` and `gate` included.
- They stay open. The merges and the tags belong to the supervising session and wait for the owner's yes.
- Generated / mirrored / snapshot artifacts downstream of touched surfaces: `AGENTS.md` (generated from
  descriptions; PR07 and PR09 change one each and PR12 the preamble, and each regenerates it;
  `scripts/gen_agents_md.py --check`); `scripts/red_proofs.json` (its
  entries name test functions, so a renamed test is updated there; `evals/harness/test_red_proofs.py`).

## Amendment

On 2026-12-25 the owner accepted the triage's recommendation on its five open design questions, which released
seven rows in five changes, and asked that the design of the reports to him, approved on 2026-12-20, enter the same
work. §7 and §8 are built in this series, as PR07 and PR08. §9, §10 and §11 change hook scripts that the opencode
port owns this week: they are specified now, with their acceptance tests, and built after the port's release. §9
carries the first part of that design, and T547a, which edits the same text. §12 waited for one answer of
the owner, which came the same day, after the last review: PR12 is built in this series too.

- **Edits sections:** §2, §5, §8, §9, §10, §11. §5, where the T71b sentence hid its point: such a pipe returns `tail`'s exit code, not the
  command's (PR05 already says so) unless `pipefail` is set, and where T109a told the reader to run generated output on its real target with no condition: now only output that is new or changed in behavior is run, the real target is for a read-only run or one the user asked for, and every other run is on a copy or a dry run. §5 also says that the arm `verification-vnext` was marked stale; the build session decided that, and it waits for the owner's review. §2, §8, §9, §10 and §11, where an independent reading of 2026-12-26 found the text behind what was built: the settled shape, the third hook in the harness's output, how lines that fit no ask are named, what passes and what is refused in the background, and the refusals of `--set-cursor`.
- **Also changed:** the goal, the non-goal on descriptions, the module map, the rules for every section, the
  manifest, and the Definition of Done, where the whole suite moved from the local gate to CI. PR01 and PR06 had
  also passed it locally by then.
- **Added:** §7 to §12, and the two parts below. On 2026-12-26 §9, §10 and §11 took the points of their independent reviews. Four rows the port held on these files (T432a, T418b, T545a, T421a) are built with them from their own briefs, with no section here, and stop being a non-goal: they were certain rows of the same triage and only waited for the port. Of the four, T432a and T418b touch the anchor script, whose new features are frozen: both correct what it already does. Two forms of an install that `uv_enforce` missed are built the same way and leave in a pull request of their own, engineering-discipline 0.7.1, after 0.7.0. The build session decided both on 2026-12-26, with no section and no pre-mortem round, and they wait for the owner's review.
- **Release pull requests.** A change that touches a plugin cannot be green in CI without a new version, and
  CONTRIBUTING asks for one release pull request per plugin; the release check also reads one version from a title.
  So PR02, PR03, PR04 and PR07 join in one pull request that ends with a commit that sets session-workflow 0.34.0
  and moves its entries under that heading; PR05 ends with humblepowers 0.20.0 and PR06 with experiment-discipline
  0.3.9. PR01, PR08 and PR12 touch no plugin and go alone. The numbers follow the port's 0.33.0 and 0.19.0. None of them
  merges before the port's releases; then each is rebased, its AGENTS.md generated and its gate run again. PR09, PR10 and
  PR11 join the session-workflow one, since the port's bridge lists each entry by plugin version, and its release
  commit is made again after the last of them. One that is not ready when the owner approves the merge goes into the
  next session-workflow release. The titles are `release(<plugin>): X.Y.Z`, which the release check accepts from any
  branch (run on 2026-12-25 with the pinned railform: `is_release_pull` answered yes for the three titles from these branches); the `release/` names belong to the port this week.

### Acceptance tests of the held sections

They were written and kept with the series, outside the repository, until the changes were built, and entered with them: 70 tests for
§9, 19 for §10 (17 until it observed by default) and 19 for §11. The present files, run on `1be3d81` on 2026-12-26: 85 of the 108 fail, each on the behaviour asked for
(57, 11 and 17), and 23 pass and hold what must stay (13, 8 and 2). A throwaway implementation passed the first version of them all.

### Open points of the held sections

The owner's answers settle the direction of the three sections. The text above takes the recommendation in each point below. Points 1, 2 and 10 are settled: on 2026-12-25 the owner read the two readings of §9 and the three choices of §10, each with its alternative and its recommendation, and answered that the work should go on as recommended (paraphrased). Points 9 and 11 were part of that answer, then changed after a measurement, and wait for the owner's review. The others are defaults the implementer follows.

For §9:

1. **"An ask already made becomes one line."** Read as: every old ask, in every closing message. The other reading keeps a line only for what presses. Recommendation: every one, which loses less while no page holds the rest.
2. **"The full list returns."** Read as: each decision in full, up to 900 characters each. The alternative, from the design's author: every decision as a numbered line with its recommendation, and in full only what blocks work or leaves a risk open. Recommendation: each in full, which loses less; the alternative is shorter, and is the one to take if the first long message is skipped.
3. **The quotation is not checked.** Checking it means keeping the owner's prompts on disk. Recommendation: do not keep them; the reader sees the ask and the quotation side by side.
4. **When the hint may act.** Recommendation: judge 150 `maybe answered` events from at least ten real sessions by hand, and let it act only if none was an open decision, which puts the true error under 2% with 95% confidence. One wrong event means a new rule and a new sample. If most of them already had their closing line, drop the hint.

For §10:

5. **`cd <elsewhere>` with nothing after it, and `cd` with no argument.** Recommendation: refuse the first, since the move is the harm, and pass the second.
6. **Links.** Recommendation: a target passes when it is inside the folder either as written or after links are resolved. The cost: a link inside the start folder that leads out passes.
7. **PowerShell.** Parentheses do not contain a `Set-Location` there, so the second form would be wrong advice. Recommendation: pass it, and decide on a report.
8. **Calls from another harness.** Whether a `cd` outlives the call there is not measured. Recommendation: refuse only calls named `Bash`.
9. **Subagents (settled by the owner; the condition was then met; for the owner's review).** The answer was the same rule for every call until a payload field tells them apart. The hooks documentation lists that field, `agent_id`, and all 3,993 replayed subagent calls that opened with a `cd` elsewhere left the folder unchanged, so they pass. The field was not seen in a captured payload.
10. **A temporary folder outside the start folder (settled by the owner).** One row exempted it, the first question to the owner did not mention it, and the payload does not name it. Recommendation: refuse it; the subshell works.
11. **The switch (settled by the owner, then changed; for the owner's review).** The answer was to share the guard's. In a replay of 31,335 main-session calls the rule would refuse 3,480, and 999 of those had moved the folder, so it observes first and needs a mode of its own; the guard's `0` still turns off both.

For §11:

12. **The bracket itself.** Alternatives: `#12`, which reads as a pull request, and `12.`, which Markdown renders as a nested list. Recommendation: the bracket.
13. **An old entry neither kept nor folded.** Recommendation: refuse, as the text says; a warning would come after the loss.
14. **An id both kept and folded.** Refusing it was proposed. Recommendation: allow it, since it is the only way to shorten an entry and keep its old text.
15. **Old labels in other languages (`Passo 24`).** Recommendation: leave them unranked, as today. `--set-cursor` moves them to the tail, and the count then starts from the new text.
16. **The name of the arm.** Recommendation: `--set-cursor`, the name the reports use.

## Pre-mortem certification

- **Reviewer:** pre-mortem-review@0.27.1, subagents that did not write the spec: one read rounds 1 to 3, one rounds 4 and 5, and a fresh one rounds 6 and 7
- **Verdict:** CONDITIONAL-CERTIFY
- **Verdict source:** blind-round
- **State reviewed:** as-design
- **Base:** 1be3d8114150f01c45c42b143edefc6831dd6dcf
- **Certification artifact:** `docs/specs/2026-12-25-feedback-rows.premortem-r7.md`; the earlier rounds are saved beside it
- **Date:** 2026-12-25
- **Reviewed against:** `1be3d81`
- **Post-fold coherence:** the reviewer read the whole amended text in round 7 and certified sections 1 to 12 on two conditions, FM-54 and FM-55, each one sentence, and asked for no further round. Both are folded, with five of its six smaller notes and one new acceptance test; the sixth, an unexplained id, is a word in the ledger. So the saved hash is the one of the text the reviewer read, and `check-ready` warns that the hash moved. After that, the state of section 12 changed from held to released, and an independent reading of the open pull request corrected four statements: the owner's words became a paraphrase, the third hook that reads shell text is named, the branches are nine, and the title check cites its run. **Rules also changed after round 7, and no pre-mortem round read those changes:** T109a in section 5 (what is run, and where) and the stale mark on the arm; in section 9, the closing and recording rules of the gate, the style's rules that an ask is never referred to by its number alone and that the open decisions are read from the anchor, and the rule that words of four letters or numbers carry an ask in the rest of the text; in section 10, the default, the switch, the pass for subagents, the two forms the message names and what passes in the background; and the refusals and the whole-unit move of `--set-cursor` in section 11. The four rows T432a, T418b, T545a and T421a and the two forms of `uv_enforce` have no section here and passed no round either. They came from the independent reviewers of the built changes, one for each section, who read the text beside the code, and from replays of the hooks over recorded sessions.
- **Failure modes considered & folded in:** FM-1 to FM-17 (rounds 1 to 3, sections 1 to 6), FM-18 to FM-30 (round 4), FM-31 to FM-39 (round 5), FM-40 to FM-53 (round 6), FM-54 and FM-55 (round 7). FM-23 and FM-29 were folded into section 9 before it was written again. In the saved passes a private folder path was replaced by a neutral one and the names of private feedback documents by a description; nothing else in them was edited.

### Series review

- **Series reviewer:** pre-mortem-review@0.27.1, subagents that wrote neither the spec nor the series: one for the first two passes, another for the third and fourth
- **Series verdict:** CONDITIONAL-CERTIFY
- **Operator:** the build session of this series, which applied the conditions before the tasks they concern started: for PR01 to PR06, the one of the second pass; for PR07 and PR08, the two of the fourth (the refused forms and their tests in the brief of PR08)
- **Series artifact:** `docs/specs/2026-12-25-feedback-rows.series-premortem-r4.md`, over PR07 and PR08; the third pass, and the two over PR01 to PR06, are saved beside it. PR12 was released after the fourth pass and had no series pass; its judge was seen red on the base
- **Base gate run:** docs/specs/2026-12-25-feedback-rows.base-gate.md

### Fold ledger

| Finding | Target section | artifact:line | Confirmed |
|---|---|---|---|
| FM-1 | §3 | `docs/specs/2026-12-25-feedback-rows.md:166` | yes |
| FM-2 | §3 | `docs/specs/2026-12-25-feedback-rows.md:171` | yes |
| FM-3 | §2 | `docs/specs/2026-12-25-feedback-rows.md:130` | yes |
| FM-4 | §5 | `docs/specs/2026-12-25-feedback-rows.md:250` | yes |
| FM-5 | §3 | `docs/specs/2026-12-25-feedback-rows.md:173` | yes |
| FM-6 | §3 | `docs/specs/2026-12-25-feedback-rows.md:205` | yes |
| FM-7 | §3 | `docs/specs/2026-12-25-feedback-rows.md:178` | yes |
| FM-8 | §3 | `docs/specs/2026-12-25-feedback-rows.md:195` | yes |
| FM-9 | §3 | `docs/specs/2026-12-25-feedback-rows.md:186` | yes |
| FM-10 | rules for every section | `docs/specs/2026-12-25-feedback-rows.md:102` | yes |
| FM-11 | §5 | `docs/specs/2026-12-25-feedback-rows.md:266` | yes |
| FM-12 | §2 | `docs/specs/2026-12-25-feedback-rows.md:144` | yes |
| FM-13 | §5 | `docs/specs/2026-12-25-feedback-rows.md:254` | yes |
| FM-14 | §3 | `docs/specs/2026-12-25-feedback-rows.md:205` | yes |
| FM-15 | §3 | `docs/specs/2026-12-25-feedback-rows.md:154` | yes |
| FM-16 | §2 | `docs/specs/2026-12-25-feedback-rows.md:146` | yes |
| FM-17 | Concept → module map | `docs/specs/2026-12-25-feedback-rows.md:78` | yes |
| FM-18 | §8 | `docs/specs/2026-12-25-feedback-rows.md:382` | yes |
| FM-19 | §8 | `docs/specs/2026-12-25-feedback-rows.md:364` | yes |
| FM-20 | §8 | `docs/specs/2026-12-25-feedback-rows.md:363` | yes |
| FM-21 | §8 | `docs/specs/2026-12-25-feedback-rows.md:387` | yes |
| FM-22 | §8 | `docs/specs/2026-12-25-feedback-rows.md:343` | yes |
| FM-24 | §11 | `docs/specs/2026-12-25-feedback-rows.md:537` | yes |
| FM-25 | §10 | `docs/specs/2026-12-25-feedback-rows.md:501` | yes |
| FM-26 | Open points of the held sections | `docs/specs/2026-12-25-feedback-rows.md:648` | yes |
| FM-27 | §8 | `docs/specs/2026-12-25-feedback-rows.md:418` | yes |
| FM-28 | §8 | `docs/specs/2026-12-25-feedback-rows.md:406` | yes |
| FM-30 | Goal | `docs/specs/2026-12-25-feedback-rows.md:27` | yes |
| FM-31 | §9 | `docs/specs/2026-12-25-feedback-rows.md:474` | yes |
| FM-32 | §9 | `docs/specs/2026-12-25-feedback-rows.md:476` | yes |
| FM-33 | §9 | `docs/specs/2026-12-25-feedback-rows.md:477` | yes |
| FM-34 | §9 | `docs/specs/2026-12-25-feedback-rows.md:473` | yes |
| FM-35 | §8 | `docs/specs/2026-12-25-feedback-rows.md:370` | yes |
| FM-36 | §9 | `docs/specs/2026-12-25-feedback-rows.md:451` | yes |
| FM-37 | §9 | `docs/specs/2026-12-25-feedback-rows.md:431` | yes |
| FM-38 | §9 | `docs/specs/2026-12-25-feedback-rows.md:479` | yes |
| FM-39 | §8 | `docs/specs/2026-12-25-feedback-rows.md:375` | yes |
| FM-40 | §8 | `docs/specs/2026-12-25-feedback-rows.md:373` | yes |
| FM-41 | §8 | `docs/specs/2026-12-25-feedback-rows.md:360` | yes |
| FM-42 | §8 | `docs/specs/2026-12-25-feedback-rows.md:376` | yes |
| FM-43 | §9 | `docs/specs/2026-12-25-feedback-rows.md:477` | yes |
| FM-44 | §9 | `docs/specs/2026-12-25-feedback-rows.md:474` | yes |
| FM-45 | §9 | `docs/specs/2026-12-25-feedback-rows.md:445` | yes |
| FM-46 | §9 | `docs/specs/2026-12-25-feedback-rows.md:475` | yes |
| FM-47 | PR ↔ section manifest | `docs/specs/2026-12-25-feedback-rows.md:594` | yes |
| FM-48 | §9 | `docs/specs/2026-12-25-feedback-rows.md:479` | yes |
| FM-49 | §9 | `docs/specs/2026-12-25-feedback-rows.md:481` | yes |
| FM-50 | Definition of Done | `docs/specs/2026-12-25-feedback-rows.md:605` | yes |
| FM-51 | §8 | `docs/specs/2026-12-25-feedback-rows.md:397` | yes |
| FM-52 | §8 | `docs/specs/2026-12-25-feedback-rows.md:353` | yes |
| FM-53 | §9 | `docs/specs/2026-12-25-feedback-rows.md:470` | yes |
| FM-54 | §8 | `docs/specs/2026-12-25-feedback-rows.md:361` | yes |
| FM-55 | §9 | `docs/specs/2026-12-25-feedback-rows.md:475` | yes |
| SM-21 (series pass) | §8 | `docs/specs/2026-12-25-feedback-rows.md:425` | yes |
