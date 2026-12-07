# Spec — humblepowers backlog of 2026-12-06: two corrections and a removal, and the 0.18.4 release

- **Date:** 2026-12-06
- **Status:** draft
- **Kit:** 0.25.1
- **Audience:** implementing agents (one per PR), the reviewer, the supervising session that merges and tags
- **Rows:** T455a, T112a, T105b
- **Output artifact(s):** `plugins/humblepowers/skills/choosing-models/{SKILL.md,references/scoring-rubric.md,scripts/test_scoring_rubric.py,scripts/test_stakes_exemption.py}`; `plugins/humblepowers/skills/test-driven-development/{SKILL.md,testing-anti-patterns.md}`; `scripts/word_budget.json`; `plugins/humblepowers/{.claude-plugin/plugin.json,CHANGELOG.md}`.

## Context

The humblepowers backlog was re-read against `origin/main` 179981b on 2026-12-06. The status of record
for each row is the craft-collection consolidating triage of 2026-11-28 and its delta of 2026-12-06.

The authority to build this series is the owner's request of 2026-12-06 to re-assess each tool's backlog
and carry what should be done now through spec, build, pull request and merge. Since 2026-10-08 the
owner's policy D8 held every row that was not a correction or a removal; on 2026-12-06 the owner lifted
that hold for rows with three or more reports (keel triage delta of 2026-11-28, line 515: the answer to
its decision 5, option (a)). That answer settles which rows D8 no longer holds; the request of the same
day is what authorises building them. That answer was given in the keel ledger; the supervising session applies
it to every tool, while the craft-collection status of the same day (its 2026-12-06 delta, line 9) still records
D8 as governing, with only a correction or a removal promoted now. Every row built here is a correction or a
removal, so none relies on the three-report lift (round-4 pre-mortem FM-R4-2); rows the lift alone would admit
are listed under "Rows left out".

A row enters this series when its premise is confirmed in today's code, it is either a correction or
removal (any number of reports) or a row with three or more reports, and it is not held by a pending owner
decision without a recorded recommendation, by an act only the owner can take, or by the choosing-models
rewrite (C8). A pending owner decision that is a technical choice with a recommendation recorded in a triage
document is adopted here by the supervising session under the owner's go-ahead of 2026-12-06, open to veto;
each such adoption names its source below, and the veto window closes when the release PR merges (§5). Adopting
a recorded recommendation never covers departing from one: a row C8 holds stays out unless another recorded
recommendation asks for it now (T105b, under C1; §4), and T104a and T104b, which C8 holds in the 2026-12-06
status, are left out (round-3 pre-mortem FM-R3-1).

Nothing has shipped in humblepowers since 0.18.3 (2026-10-27), so no row was overtaken by a release.

## Goal

Correct two inconsistent statements in shipped humblepowers files (a worked example, and the batch-scoring rule
against the stakes modifier), move one example out of an eagerly loaded body, and release the three changes as
humblepowers 0.18.4.

## Gate commands

Run from the repository root:

- `uv run --no-project --python 3.14.3 --with pyyaml -- python scripts/run_tests.py` (the whole suite)
- `uv run --no-project --python 3.14.3 --with pyyaml -- python scripts/validate_plugins.py`, `scripts/gen_agents_md.py --check`, `scripts/lint_register.py`, `scripts/word_budget.py`
- `uv run --no-project --python 3.14.3 --with ruff==0.16.8 -- ruff check plugins/humblepowers scripts` and `ruff format --check` on the same paths
- `uv run --no-project --python 3.14.3 python scripts/check_release_discipline.py --base 179981beea7e8c32e6268d2e86d26bec8fee3053`
  in phases `pr02`-`pr04`. In phase `release` the check runs against `RELEASE_BASE`, the merge base of the
  release branch with `origin/main` (§5), through a held-out wrapper, so the range holds only the release commit.
- one held-out acceptance oracle per section, plus a scope-and-publication scan, kept out of the tree with
  the series file and run by `convoy gate` with the PR's phase tag. The oracles are not shown to the
  implementers; each section below states in words what its oracle checks. The scope scan reads
  179981b..HEAD in phases `pr02`-`pr04`, and `RELEASE_BASE..HEAD` in phase `release`, where it allows only
  `plugins/humblepowers/.claude-plugin/plugin.json` and `plugins/humblepowers/CHANGELOG.md`.

Running the gates: the whole suite took 2305 s alone on this machine and overran a 1200 s bound under load,
and two other craft-collection backlog series run the same suite in the same days. The supervising session
runs one `convoy gate` at a time across those series, and reports a check that hits its 3600 s bound as
"not run", never as red, so a timeout never starts a fix loop.

Certification artifacts of this spec (the pre-mortem record and any later round) land in `docs/specs` and
pass through the scope scan: they cite series files by relative path only (`series:oracles/...`).

Pull request titles and bodies: the scope scan covers diffs and commit messages, not what a PR publishes. Before
each pull request is opened, the supervising session writes its title and body to files and runs
`series:oracles/scope_scan.py --text <title file> <body file>`, which checks them against the same FORBIDDEN
list and attribution pattern; a body carries gate verdicts and check names, never pasted gate output (the run
commands hold local paths). The title and body files are written outside the worktree, since an untracked file
there turns the scope scan's clean-tree check red on a gate re-run.

## Non-goals

- No threshold or tier cut moves, and no rubric axis or its rule changes (the rubric never moves without
  calibration evidence). §2 brings one worked example into line with a rule that already governs.
- No change to `plugins/harness-kit/` or `harness-kit/`, and none outside humblepowers except
  `scripts/word_budget.json`.
- Not the choosing-models rewrite (owner decision C8 of 2026-11-17): of the rows C8 lists, T104a, T393a,
  T294a, T69e, T297d, T80d and T457a stay for it, with T104b, which the 2026-12-06 status holds with T104a, and
  T68d. §4 takes only T105b, which C8 also lists, because C1 recommends it now as a correction; the "Score
  batches" bullet, the inline path and the scorer stage are the rewrite's.
- Not T541a, T102a, T110a, T111a, T113a, T296a, T395a, T454a or T540a (see "Rows left out").
- No edit to any other repository, and no walk of the lineup mirrors registered outside this repository.
- No new hook, no CLI arm, no new script outside a test.

## Invariants touched

- **Word ceilings of skill bodies** (`scripts/word_budget.json`, ratchet of issue #54): a body never
  grows past its baseline; this series raises no baseline and lowers one (§3).
- **Release discipline** (CONTRIBUTING "Releasing"): a PR that touches a plugin bumps it or carries the
  `Changelog: none (<reason>)` trailer; the release PR bumps and heads the CHANGELOG.

## Enforcement status

| Invariant | Status | Gate/mechanism |
|---|---|---|
| word ceilings | enforced | `scripts/word_budget.py` via `validate_plugins.py` and pre-commit |
| release discipline | enforced | `scripts/check_release_discipline.py`, CI `release-discipline` job (base `origin/main`); in the series, the release-phase run against `RELEASE_BASE` and the §5 oracle |

## Concept → module map

| Concept introduced/changed | Module / file it lives in |
|---|---|
| Example 5 score | `plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md` |
| worked-example arithmetic test | `plugins/humblepowers/skills/choosing-models/scripts/test_scoring_rubric.py` |
| TDD Red-step example | `plugins/humblepowers/skills/test-driven-development/testing-anti-patterns.md` |
| TDD body ceiling | `scripts/word_budget.json` |
| stakes exemption from scoring | `plugins/humblepowers/skills/choosing-models/SKILL.md` |
| stakes exemption pins | `plugins/humblepowers/skills/choosing-models/scripts/test_stakes_exemption.py` (to be created) |
| release record | `plugins/humblepowers/CHANGELOG.md` |

## Numbered sections

Section numbers keep the plan's PR numbers: `§1` (T541a, the frontier row) was withdrawn after the pre-mortem
and is recorded under "Rows left out".

### §2 Example 5 scores structure under the coverage paragraph (T455a, correction)

The coverage paragraph says that where the prompt enumerates the edit sites
"the structure and reasoning axes fall with it"
(`plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md:71` `the structure and reasoning axes fall with it`).
Worked Example 5, a rename across six files listed in the prompt, scores
`plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md:266` `- Task structure: 6 files -> +10`
and totals `plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md:272` `- Additive total: 15 + 10 + 3 - 5 = 23 -> weak`.
A scorer who read the paragraph as governing scored two tasks a tier lower than the example implies
(one report, 2026-11-15).

The coverage paragraph (`plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md:68-72`) already
governs the axes; the example moves to the rule, and no axis, rule or threshold changes.

Direction adopted from owner decision C4 of the 2026-11-17 craft-collection triage, option (a), its
recommendation: structure +0 under coverage, total 13, tier unchanged (weak). The example's closing
contrast already credits coverage for reasoning +0; it now says coverage is why both fall. The Task structure
line stays on one line, ending `-> +0`.

`test_scoring_rubric.py` gains a test that Example 5's structure line ends `-> +0` with total 13, and a test
that every worked example's stated total is the arithmetic of its expression.

**Acceptance criterion:** Example 5's structure line is one line, ends `-> +0` and cites coverage; its additive
total is 13 and its axis points sum to 13; its floor reading and final line ("weak, confidence: high") are
unchanged; every worked example's stated total equals its expression; and `test_scoring_rubric.py` goes red when
the old +10 and 23 are put back in a copy, after passing on the unchanged copy. Red at the base.

### §3 The TDD Red-step example leaves the skill body (T112a, removal)

`plugins/humblepowers/skills/test-driven-development/SKILL.md:28` `test('retries failed operations 3 times', async () => {`
opens a 13-line TypeScript block in the eagerly loaded body of a skill whose ceiling is
`scripts/word_budget.json:14` `"plugins/humblepowers/skills/test-driven-development/SKILL.md": 1054,`.
The block illustrates the one-line rule above it. The row offers "move to `testing-anti-patterns.md` or drop";
this spec moves it (the row's title), since that file is read on demand and already holds good and bad test
pairs. The row's "discipline merge" label points at a plan with no spec or ADR at the base; a removal does
not pre-empt it.

What changes: the block moves whole to `testing-anti-patterns.md` under its own heading, placed before
`plugins/humblepowers/skills/test-driven-development/testing-anti-patterns.md:100` `## Quick reference`; step 1
keeps its rule line and, inside the step-1 section, points at the reference; step 3's
`plugins/humblepowers/skills/test-driven-development/SKILL.md:63` `test asked for three retries) is scope the tests don't cover.`
reads "a test that asked for three retries", since its referent leaves; the ceiling is ratcheted to the new body
count, as the 2026-09-13 triage wave did for its moves (a shrink that is not ratcheted is not banked).

**Acceptance criterion:** the TDD body holds no fenced code block and no "retries failed operations"; the
rule line and the cycle headings stay; the step-1 section itself points at `testing-anti-patterns.md`;
`testing-anti-patterns.md` holds the example whole; the body count is below 1054 and the ceiling in
`scripts/word_budget.json` equals it. Red at the base.

### §4 An agent routed by stakes is not scored (T105b, correction)

`plugins/humblepowers/skills/choosing-models/SKILL.md:45` `- **Score batches, and score them at the weak tier.** The fixed cost amortises`
gives no exception, and so contradicts
`plugins/humblepowers/skills/choosing-models/SKILL.md:82` `- **Review and design judgment route by stakes,** not by implementation`
for an agent in a review, verify, refute or design-judgment role, or one whose tier a declared default pins: such
an agent has no implementation score to give (T105b; eight reports in five arcs by 2026-10-19, three more by
2026-11-17, per the triage status). The usual series batch mixes implementers with verifiers or reviewers, so the
exemption is per agent, not per batch.

Adopted direction, by the supervising session under the owner's go-ahead of 2026-12-06, open to veto until the
release merges: owner decision C1 of the 2026-11-17 triage, option (a), its recommendation, which that triage
gives as a correction to land now. C1 option (a) as recorded is per batch (a batch whose tiers are set by stakes or
a declared default records role and reason once); the round-1 pre-mortem (FM-4) narrowed it to per agent, so a
mixed batch scores its implementers (FM-R3-2). C8 lists T105b among the rows waiting on the choosing-models
rewrite; this section takes it under C1's recommendation to land it now, and the release PR body says so (§5).

Held, and not in this section (round-3 pre-mortem FM-R3-1): T104a (inline scoring for a batch of six or fewer
self-authored tasks) and T104b (the weak-tier scorer stage). The 2026-12-06 status holds both for the
choosing-models rewrite (C8), whose recommendation is to land its rows together, and no owner answer after
2026-11-17 releases that hold. The "Score batches" bullet, the section "Emission, effort, and staleness" and
`references/emission-and-effort.md` stay as they are.

What changes:

- `SKILL.md`, "Where the decision is taken": one bullet after "Score batches" says an agent routed by stakes is
  not scored. It names a review or design-judgment role and an agent whose tier a declared default pins, says such
  an agent records role, tier and reason instead of a score, and says the rule is per agent. The single-task
  bullet keeps its rule and its batch-definition sentence; its evidence clause leaves.
- Word-neutral at the 786 ceiling: the evidence clause at
  `plugins/humblepowers/skills/choosing-models/SKILL.md:43` `reach a batch**: twenty un-routed dispatches took their alibi from this`
  frees 22 words, which pay for a bullet of at most 22. No ceiling is raised; a miss stops the series at PR04.
- `scripts/test_stakes_exemption.py` (to be created) pins the one not-scored bullet, its per-agent rule, its role,
  its declared default and its record of role, tier and reason. It resolves every file it reads from its own
  location and reads nothing outside the skill directory, as the sibling tests do, because the oracle runs it on a
  copy of that directory. The oracle's declared-default mutation matches the pair in any case and across a line
  break, so a bullet hard-wrapped in the house style is judged the same (round-4 pre-mortem FM-R4-1).

**Acceptance criterion:** in "Where the decision is taken" exactly one bullet carries "not scored", and that
bullet names a review or design-judgment role, a declared default, and role, tier and reason, with no "every
agent" and no per-batch wording; the "Score batches" bullet is unchanged word for word, and neither "six or fewer"
nor "scorer stage" enters the section; the single-task bullet keeps its rule and its batch-definition sentence;
"Emission, effort, and staleness", the stakes modifier and step 6 are unchanged; the body is at most 786 words with
the ceiling still 786; and `test_stakes_exemption.py` goes red when the bullet is removed or its declared-default
case is replaced in a copy, after passing on the unchanged copy (the oracle runs it there first as a control, so
a test that crashes in the copy never counts as red). Red at the base.

### §5 Release humblepowers 0.18.4

The three changes ship in one release PR from `release/humblepowers-0.18.4`, after §2-§4 merge. The release
branch is cut from a freshly fetched `origin/main`; that commit is `RELEASE_BASE`, recorded in the PR body, and
the release-phase scope scan and release-discipline check read `RELEASE_BASE..HEAD`, so commits of other
series merged to `main` since 179981b are not judged as this release's. Patch, not minor: the series ships two
corrections and a removal and adds no routing procedure, since T104a and T104b are held (§4).
`plugin.json` 0.18.3 to 0.18.4; a `## [0.18.4] - <date>` CHANGELOG section on top records each change. The
release PR body lists the decisions taken under the owner's go-ahead with their sources: C4 option (a); C1 option
(a), narrowed from per batch to per agent by the pre-mortem; and T105b taken now under C1 although C8 also lists
it, with T104a and T104b left held for the rewrite; and that the new bullet's 22 words are paid by the evidence
clause of the single-task bullet, the home of T294a, which stays held for the rewrite (round-4 pre-mortem
FM-R4-3; the clause's numbers survive in the CHANGELOG entry of the release that added it). The veto window on them closes when it merges. The supervising
session (strong tier) merges it and tags the merge commit `humblepowers--v0.18.4` with `claude plugin tag` from
`main` at the merge.

**Acceptance criterion:** `plugin.json` says 0.18.4; the CHANGELOG's top heading is `[0.18.4]` dated on or
after 2026-12-06, with a Changed or Fixed subsection recording Example 5, the moved "retries failed
operations" example, and the stakes exemption ("not scored", with its declared-default case) stated per agent
(no "batch routed by stakes"), and claiming neither "six or fewer" nor a "scorer stage"; no `[Unreleased]`
heading; the release range from `RELEASE_BASE` touches only `plugin.json` and the CHANGELOG; all three section
oracles still pass. Red at the base.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR02 | §2 | yes |
| PR03 | §3 | yes |
| PR04 | §4 | yes |
| PR05 | §5 | yes |

PR02-PR04 are independent of each other and branch from `fix/backlog-2026-12-craft-hp` (the base plus this spec and its pre-mortem record, which land with the first of them to merge); each carries the trailer
`Changelog: none (series backlog-2026-12-craft-hp; released by its release pull request)`. PR05 depends on all three.

Certification order: every pre-mortem record of this spec and the certification edit it causes are committed on
`fix/backlog-2026-12-craft-hp` before any PR branch is cut from it, and `series.toml` `spec_sha256` is re-pinned
to the committed spec each time, so the spec that reaches `main` with the first merge carries its final
certification.

## Routing

Scored with humblepowers choosing-models, inline by the author of the briefs (four tasks):

| PR | score | scored tier | routed tier, model, effort | reason |
|---|---|---|---|---|
| PR02 | 28 | mid | mid, Sonnet 5.5, medium | |
| PR03 | 13 | weak | mid, Sonnet 5.5, medium | role floor: prose read in public |
| PR04 | 58 | strong | strong, Opus 5.5, high | interface-defining doctrine under a zero-headroom ceiling; scored before the round-3 narrowing to T105b and not re-scored, the tier kept (a modifier never lowers interface-defining work below its scored tier) |
| PR05 | 13 | weak | mid, Sonnet 5.5, medium | role floor: public CHANGELOG; merge and tag by the strong-tier supervisor |

The series implementation budget is 20.0, the guidance for a strong-tier task (PR04); convoy sets one budget
per role for the whole series, so the cap rises for every PR.

## Rows left out

- **T541a** (the frontier row of `models.toml` still names `claude-fable-5-1`). Withdrawn after the pre-mortem.
  The id the harness alias `fable` serves has been measured before only by a spawned agent (`models.toml`
  `lineup_reconciled`, 2026-09-26), the triage row says the fix comes after `/refresh-models` re-measures the
  alias, and `/refresh-models` is a command only the owner runs; a frontier-tier spawn to measure it also needs
  the owner's leave. The price ratio in the row's note rests on a cache older than the model, and the implementer
  has no tool to check it. The row re-enters a later series once the alias is measured; its note then defers
  prices to the platform model reference, as the weak and mid rows do. The registered lineup mirrors outside this
  repository are walked after that change, by the sessions that own those repositories.
- **T102a** (re-home the lineup tripwire; four occurrences, +1 on 2026-12-06). The only recorded
  recommendation is to decline it unless lineup drift goes unnoticed past a `review_by` date (2026-10-19
  triage, owner decision 6); `review_by` is 2027-01-08, not yet passed. Where the check would live (which
  hook event, what it reads) has no recommendation on record, and it adds an always-on hook. Owner's choice.
- **T110a, T111a** (TDD prose that §3's freed words could pay for): one or two reports each, additive, held.
- **T113a** (named-mutation red): two reports; owner decision C5 recommends (a), but it is additive prose under
  three reports.
- **T454a with T295a** (stop growth in `models.toml`): five reports each and C6 recommends (a); held by the
  choosing-models rewrite (C8), with which the 2026-11-28 triage groups it.
- **T104a, T104b** (who scores a batch: inline for six or fewer self-authored tasks, the weak-tier scorer stage
  for larger batches). Taken out of §4 by the round-3 pre-mortem (FM-R3-1). The 2026-12-06 status holds both for
  the choosing-models rewrite (C8), whose recommendation is to land its rows together; no owner answer after
  2026-11-17 releases the hold. T104a has 21 reports; T104b has no report count on record, so the three-report
  rule that lifted D8 is unproven for it. The direction recorded for the pair (the 2026-10-19 triage, owner
  decision 2) goes to the rewrite series.
- **T296a, T395a** (brainstorming step-1 prose, four reports; the verification-before-completion description and
  claims table, six reports, owner decision C2 recommends yes). Three or more reports each, so the three-report
  rule alone would admit them, but the 2026-12-06 craft-collection status still holds them under D8 and the lift
  was answered in the keel ledger (round-4 pre-mortem FM-R4-2). Next series.
- **T68d, T294a, T393a and the rest of C8's list**: the choosing-models rewrite, a series of its own.
- **T540a, T540b** (agent waits past the cache TTL): watch, one report, no home chosen.

## Definition of Done (this spec)

- Each section's oracle and the scope scan are green on its PR; the release gate runs all three section oracles
  and the release oracle.
- The whole suite, the structure checks and ruff are green on every PR.
- Release discipline: the version bump is proved by the §5 oracle, by the release-phase check against
  `RELEASE_BASE`, and by CI's `release-discipline` job (base `origin/main`). The series check against 179981b
  cannot fail on its own: the spec commit's `Changelog: none` trailer waives that whole range.
- Generated / mirrored / snapshot artifacts downstream of touched surfaces: `AGENTS.md` (generated from skill
  descriptions; no description changes, `gen_agents_md.py --check` gates it). No lineup row changes, so no
  registered mirror is aged by this series.
- Release notes land in the release PR of the same series (§5).

## Gate at the base

`convoy_gate` (convoy 0.18.2) on the base 179981b with every phase selected, before any change:

| Check | Result at the base |
|---|---|
| repo-suite | timed out at the 1200 s check bound under load from other sessions; run alone on the spec commit: 166/166 modules passed, exit 0, 2305 s, so the series file bounds each check at 3600 s |
| repo-structure | green |
| ruff | green |
| release-discipline | green |
| oracle-scope-scan | red: no commit after the base (by design) |
| oracle-pr02-example5 | red: 5 conditions |
| oracle-pr03-tdd-example | red: 5 conditions; 8 after the fold |
| oracle-pr04-stakes-exemption | red: 6 conditions after the round-3 fold (the round-2 oracle, `oracle-pr04-batch-scoring`, was red with 10, 11 and 13 conditions and is withdrawn with T104a and T104b) |
| oracle-pr05-release | red: 9 conditions; 8 after the fold (the frontier entry left with `§1`); 9 after the round-2 fold; 9 after the round-3 fold (0.18.4) |

Every behaviour check is red at the base. The oracles were also run on a scratch reference build of §2-§4
(not kept): each section oracle and the scope scan went green there, which showed each satisfiable as
then written; that build predates the folds, and its §4 wording is gone. After the pre-mortem fold the oracles of §3, §4 and §5 gained conditions
(the step-1 pointer, the per-agent wording, the snippet label); their re-run at the base, recorded in the table, is
red. The release-phase scope scan and release-discipline wrapper were run on a scratch release commit cut from
`origin/main`: the scan passed and the wrapper failed on the missing CHANGELOG heading, as it should.
After the round-2 fold the oracles of §4 (the not-scored checks now read that bullet alone and need its tier; the
Emission sentence) and §5 (the per-agent CHANGELOG wording) gained conditions, and the shared mutation helper
runs a green control on the unchanged copy first; re-run at the spec commit, §2 to §5 were red with 5, 8, 13 and 9
conditions. After the round-3 fold (§4 narrowed to T105b, §5 a patch), re-run at the base commit 0c48562: §2 to §5
are red with 5, 8, 6 and 9 conditions. The §4 oracle was also run on a scratch copy of the skill directory with the
evidence clause removed and the 22-word bullet the PR04 brief gives, plus a scratch test (not kept): body 786 of
786, and the oracle exited 0, both mutations red after a green control, so the current §4 is satisfiable as
written (FM-R3-3). After the round-4 fold (FM-R4-1), the §4 oracle is red at the base with 6 conditions, and on a
scratch copy whose bullet wraps "Declared" and "Default" onto two lines in capitals, with a scratch test that
reads the bullet flattened (not kept), it exits 0 at 786 of 786 words.

## Pre-mortem certification

- **Reviewer:** pre-mortem-review@0.25.1 (non-author; round 4). Round 3: pre-mortem-review@0.25.1, NEEDS-REVISION. Round 2: pre-mortem-review@0.25.1, CONDITIONAL-CERTIFY. Round 1: pre-mortem-review@0.25.0, NEEDS-REVISION.
- **Verdict:** CONDITIONAL-CERTIFY — conditions discharged, accepted by the Operator, 2026-12-07 (round 4; four MINOR findings, two of them conditions FM-R4-1 and FM-R4-2, all folded at b469c0a and recorded in the fold ledger below; operator close per keel definition-of-ready, no round-5 re-gate)
- **Operator:** grimaldost
- **Certification artifact:** docs/specs/2026-12-06-backlog-craft-hp.premortem-r4.md (round 3: docs/specs/2026-12-06-backlog-craft-hp.premortem-r3.md; round 2: docs/specs/2026-12-06-backlog-craft-hp.premortem-r2.md; round 1: docs/specs/2026-12-06-backlog-craft-hp.premortem.md)
- **Date:** 2026-12-06
- **Post-fold coherence:** re-read top to bottom after the fold by the author. Withdrawing `§1` changed the header rows and output artifacts, the goal (two corrections), Non-goals, the concept map, the enforcement table (the thresholds row left with `§1`), the manifest and routing (four PRs), §5's content and acceptance (three section oracles), the DoD (no mirror walk) and the gate-at-the-base table; each was re-derived. The per-agent rule of §4 reads the same in its problem list, its change list and its acceptance criterion. After the round-3 fold, re-read again top to bottom by the author: the title, header rows, output artifacts, goal, Context entry rule, Non-goals, concept map, §4 (problem, direction, held rows, changes, criterion), §5 (patch 0.18.4, PR body list, criterion), routing row, Rows left out, gate-at-the-base table and the fold ledger anchors were re-derived; no part of the text still names the scorer stage, the inline bound or 0.19.0 as work of this series. After the round-4 fold, the Context, Non-goals, §4, §5, Rows left out and the fold ledger anchors were re-read and re-derived; the rows built and the PR list are unchanged.
- **Failure modes considered & folded in:** FM-1 (release range), FM-4 (per-agent exemption), FM-5 (snippet shape, sketch label), FM-6 (serialized gates), FM-8 to FM-13, FM-16, FM-17 folded; FM-2, FM-3, FM-7, FM-14, FM-15 resolved by withdrawing `§1` (T541a). Round 2: FM-R2-1 to FM-R2-6 (conditions C1-C6) folded; advisory (b) folded into the §4 criterion and advisory (a) into the §4 oracle (the not-scored checks read that bullet alone); advisory (c) needs no fold (a miss fails safe as a red PR04); advisory (d) stays, since the line cites its source by date and line and the decision it records is paraphrased in the Context. Round 3: FM-R3-1 folded by option (ii): §4 narrowed to T105b under C1, T104a and T104b moved to Rows left out, the release a patch (0.18.4), and the PR body names the C8 position; FM-R3-2 folded (C1 recorded as narrowed to per agent); FM-R3-3 folded by a scratch build of the current §4 wording at 786/786; FM-R3-4 folded in the build plan record outside the repository; advisory (a) folded into the PR02 and PR03 briefs, (b) recorded under Gate commands, (c) moot (the PR04 brief was rewritten). Round 4: FM-R4-1 (condition) folded in the §4 oracle (the declared-default mutation matches case-insensitively across whitespace) and in the PR04 brief; FM-R4-2 (condition) folded in the Context (no built row relies on the three-report lift) and Rows left out (T296a, T395a); FM-R4-3 folded in §5 and the PR05 brief (the displacement spends T294a's home bullet); FM-R4-4 folded in the build plan record outside the repository.

### Fold ledger

| Finding | Target section | artifact:line | Confirmed |
|---|---|---|---|
| FM-1 release range: RELEASE_BASE from fetched origin/main; release-phase scan narrowed (BLOCKER) | §5 | `docs/specs/2026-12-06-backlog-craft-hp.md:221` `series merged to` | yes |
| FM-2 fable alias unmeasured; owner-only /refresh-models: `§1` withdrawn | Rows left out | `docs/specs/2026-12-06-backlog-craft-hp.md:273` `The id the harness alias` | yes |
| FM-3 unverifiable price ratio: `§1` withdrawn, prices deferred when it returns | Rows left out | `docs/specs/2026-12-06-backlog-craft-hp.md:277` `has no tool to check it` | yes |
| FM-4 per-agent stakes exemption, not every agent | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:183` `mixed batch scores its implementers (FM-R3-2)` | yes |
| FM-5 agent() call shape and sketch label: superseded by FM-R3-1 (the scorer stage left with T104b) | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:187` `and T104b (the weak-tier scorer stage)` | yes |
| FM-6 one gate at a time across series; timeout reported as not run | Gate commands | `docs/specs/2026-12-06-backlog-craft-hp.md:62` `reports a check that hits its 3600 s bound` | yes |
| FM-7 no mirror walk in the DoD (no lineup row changes after `§1` left) | Definition of Done | `docs/specs/2026-12-06-backlog-craft-hp.md:312` `registered mirror is aged by this series` | yes |
| FM-8 AC: single-task bullet keeps rule and batch sentence, evidence clause leaves | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:197` `bullet keeps its rule and its batch-definition sentence; its evidence clause leaves.` | yes |
| FM-9 reference opening and step-5 stand-in: superseded by FM-R3-1 (the reference is not touched) | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:190` `stay as they are.` | yes |
| FM-10 pointer inside step 1; step 3 referent; placement before Quick reference | §3 | `docs/specs/2026-12-06-backlog-craft-hp.md:165` `the step-1 section itself points at` | yes |
| FM-11 series release-discipline check waived by the spec trailer; release phase uses RELEASE_BASE | Definition of Done | `docs/specs/2026-12-06-backlog-craft-hp.md:309` `cannot fail on its own` | yes |
| FM-12 structure line on one line; no axis or rule moves | §2 | `docs/specs/2026-12-06-backlog-craft-hp.md:132` `the example moves to the rule` | yes |
| FM-13 build authority is the owner request; entry rule holds; veto window closes at release | Context | `docs/specs/2026-12-06-backlog-craft-hp.md:20` `is what authorises building them` | yes |
| FM-14 drift count wording: moot, `§1` withdrawn | Rows left out | `docs/specs/2026-12-06-backlog-craft-hp.md:272` `Withdrawn after the pre-mortem.` | yes |
| FM-15 frontier typical_cost provenance: moot, `§1` withdrawn | Rows left out | `docs/specs/2026-12-06-backlog-craft-hp.md:272` `Withdrawn after the pre-mortem.` | yes |
| FM-16 implementation budget 20.0 with reason | Routing | `docs/specs/2026-12-06-backlog-craft-hp.md:267` `The series implementation budget is 20.0` | yes |
| FM-17 attribution regex anchored at line start; artifacts cite series files by relative path | Gate commands | `docs/specs/2026-12-06-backlog-craft-hp.md:66` `cite series files by relative path only` | yes |
| FM-R2-1 (C1) stakes exemption per agent in the CHANGELOG order, PR04 title and commit subject; §5 oracle checks it | §5 | `docs/specs/2026-12-06-backlog-craft-hp.md:235` `(no "batch routed by stakes")` | yes |
| FM-R2-2 (C6) Emission sentence: superseded by FM-R3-1 (with T104b held the sentence stays, and the §4 oracle pins it unchanged) | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:211` `"Emission, effort, and staleness", the stakes modifier and step 6 are unchanged` | yes |
| FM-R2-3 (C2) mutation helper runs a green control on the unchanged copy; the test resolves files from its own location | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:213` `the oracle runs it there first as a control` | yes |
| FM-R2-4 (C3) PR03 prompt places the example before Quick reference only | §3 | `docs/specs/2026-12-06-backlog-craft-hp.md:157` `placed before` | yes |
| FM-R2-5 (C4) certification records committed on the base branch before PR branches; spec_sha256 re-pinned | PR ↔ section manifest | `docs/specs/2026-12-06-backlog-craft-hp.md:251` `Certification order:` | yes |
| FM-R2-6 (C5) PR titles and bodies scanned with scope_scan.py --text; no pasted gate output | Gate commands | `docs/specs/2026-12-06-backlog-craft-hp.md:68` `Pull request titles and bodies:` | yes |
| R2 advisories (a), (b): the not-scored bullet names role, tier, reason and a declared default, and the oracle reads that bullet alone | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:207` `exactly one bullet carries "not scored"` | yes |
| FM-R3-1 (MAJOR) T104a and T104b held by C8: §4 narrowed to T105b under C1, release a patch | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:186` `Held, and not in this section (round-3 pre-mortem FM-R3-1)` | yes |
| FM-R3-1 entry rule: adopting a recommendation never covers departing from one | Context | `docs/specs/2026-12-06-backlog-craft-hp.md:32` `a recorded recommendation never covers departing from one` | yes |
| FM-R3-1 Non-goals list C8's rows, T104a and T104b among them | Non-goals | `docs/specs/2026-12-06-backlog-craft-hp.md:81` `Not the choosing-models rewrite (owner decision C8 of 2026-11-17): of the rows C8 lists` | yes |
| FM-R3-1 the pair recorded with their hold | Rows left out | `docs/specs/2026-12-06-backlog-craft-hp.md:290` `Taken out of §4 by the round-3 pre-mortem (FM-R3-1)` | yes |
| FM-R3-1 the release PR body lists T105b under C1 against C8, and the pair still held | §5 | `docs/specs/2026-12-06-backlog-craft-hp.md:225` `and T105b taken now under C1 although C8 also lists` | yes |
| FM-R3-2 C1 option (a) recorded as narrowed from per batch to per agent | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:182` `the round-1 pre-mortem (FM-4) narrowed it to per agent` | yes |
| FM-R3-3 the fit of the current §4 wording shown by a scratch build at 786/786 | Gate at the base | `docs/specs/2026-12-06-backlog-craft-hp.md:343` `so the current §4 is satisfiable as` | yes |
| FM-R3-4 the build plan record updated (outside the repository: spec pin, verdict, PRs) | Pre-mortem certification | `docs/specs/2026-12-06-backlog-craft-hp.md:356` `FM-R3-4 folded in the build plan record` | yes |
| R3 advisory (b): PR title and body files written outside the worktree | Gate commands | `docs/specs/2026-12-06-backlog-craft-hp.md:72` `The title and body files are written outside the worktree` | yes |
| FM-R4-1 (condition) declared-default mutation matches in any case and across a line break; PR04 brief says so | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:204` `declared-default mutation matches the pair in any case` | yes |
| FM-R4-2 (condition) no built row relies on the three-report lift; the craft-collection status still records D8 | Context | `docs/specs/2026-12-06-backlog-craft-hp.md:23` `so none relies on the three-report lift` | yes |
| FM-R4-2 T296a and T395a listed as rows the lift alone would admit | Rows left out | `docs/specs/2026-12-06-backlog-craft-hp.md:297` `still holds them under D8 and the lift` | yes |
| FM-R4-3 the release PR body names the displacement from T294a's home bullet | §5 | `docs/specs/2026-12-06-backlog-craft-hp.md:227` `the home of T294a, which stays held for the rewrite` | yes |
| FM-R4-4 the build plan record updated (FM-5 decision withdrawn, risk 1, stale round-2 instruction removed) | Pre-mortem certification | `docs/specs/2026-12-06-backlog-craft-hp.md:356` `FM-R4-4 folded in the build plan record` | yes |
