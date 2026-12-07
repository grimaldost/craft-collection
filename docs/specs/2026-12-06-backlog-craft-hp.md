# Spec — humblepowers backlog of 2026-12-06: three corrections and unheld rows, and the 0.19.0 release

- **Date:** 2026-12-06
- **Status:** draft
- **Kit:** 0.25.1
- **Audience:** implementing agents (one per PR), the reviewer, the supervising session that merges and tags
- **Rows:** T455a, T112a, T105b, T104a, T104b
- **Output artifact(s):** `plugins/humblepowers/skills/choosing-models/{SKILL.md,references/scoring-rubric.md,references/emission-and-effort.md,scripts/test_scoring_rubric.py,scripts/test_batch_scoring.py}`; `plugins/humblepowers/skills/test-driven-development/{SKILL.md,testing-anti-patterns.md}`; `scripts/word_budget.json`; `plugins/humblepowers/{.claude-plugin/plugin.json,CHANGELOG.md}`.

## Context

The humblepowers backlog was re-read against `origin/main` 179981b on 2026-12-06. The status of record
for each row is the craft-collection consolidating triage of 2026-11-28 and its delta of 2026-12-06.

The authority to build this series is the owner's request of 2026-12-06 to re-assess each tool's backlog
and carry what should be done now through spec, build, pull request and merge. Since 2026-10-08 the
owner's policy D8 held every row that was not a correction or a removal; on 2026-12-06 the owner lifted
that hold for rows with three or more reports (keel triage delta of 2026-11-28, line 515: the answer to
its decision 5, option (a)). That answer settles which rows D8 no longer holds; the request of the same
day is what authorises building them. The policy is one across the owner's tools, so the same rule applies here.

A row enters this series when its premise is confirmed in today's code, it is either a correction or
removal (any number of reports) or a row with three or more reports, and it is not held by a pending owner
decision without a recorded recommendation, by an act only the owner can take, or by the choosing-models
rewrite (C8). A pending owner decision that is a technical choice with a recommendation recorded in a triage
document is adopted here by the supervising session under the owner's go-ahead of 2026-12-06, open to veto;
each such adoption names its source below, and the veto window closes when the release PR merges (§5).

Nothing has shipped in humblepowers since 0.18.3 (2026-10-27), so no row was overtaken by a release.

## Goal

Correct two inconsistent statements in shipped humblepowers files, settle who scores a batch of agents,
and release the three changes as humblepowers 0.19.0.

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
commands hold local paths).

## Non-goals

- No threshold or tier cut moves, and no rubric axis or its rule changes (the rubric never moves without
  calibration evidence). §2 brings one worked example into line with a rule that already governs.
- No change to `plugins/harness-kit/` or `harness-kit/`, and none outside humblepowers except
  `scripts/word_budget.json`.
- Not the choosing-models rewrite (owner decision C8 of 2026-11-17): T68d, T294a, T393a, T69e, T297d,
  T80d and T457a stay for it. §4 takes only the three rows that rewrite one bullet.
- Not T541a, T102a, T110a, T111a, T113a, T454a or T540a (see "Rows left out").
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
| batch scoring rule | `plugins/humblepowers/skills/choosing-models/SKILL.md` |
| batch scorer stage | `plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md` |
| batch scoring pins | `plugins/humblepowers/skills/choosing-models/scripts/test_batch_scoring.py` (to be created) |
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

### §4 Who scores a batch, and the agent that is not scored (T105b, T104a, T104b)

`plugins/humblepowers/skills/choosing-models/SKILL.md:45` `- **Score batches, and score them at the weak tier.** The fixed cost amortises`
has three defects the triage has carried since October:

- It contradicts `plugins/humblepowers/skills/choosing-models/SKILL.md:82` `- **Review and design judgment route by stakes,** not by implementation`
  for an agent in a review, verify, refute or design-judgment role, or one whose tier a declared default pins
  (T105b; eight reports in five arcs by 2026-10-19, three more by 2026-11-17, per the triage status). The usual
  series batch mixes implementers with verifiers or reviewers, so the rule is per agent, not per batch.
- It gives a session that writes six or fewer briefs itself no inline path, though that is what sessions do;
  the T104a lineage holds 21 reports (2026-12-06 status), none with a routing miss from inline scoring.
- The weak-tier scorer it prescribes has no ready shape (T104b); where one ran it cost seconds and once caught a
  tier-crossing arithmetic error.

Adopted directions, by the supervising session under the owner's go-ahead of 2026-12-06, open to veto until the
release merges: T105b by owner decision C1 of the 2026-11-17 triage, option (a), its recommendation; T104a against
T104b by the 2026-10-19 humblepowers triage, owner decision 2, recommendation "A for batches of six or fewer
self-authored tasks, B as the documented path for larger batches", restated by the 2026-10-25 triage. C8 (the
choosing-models rewrite) recommends landing these rows together because the body has no headroom; this
section lands the three that share one bullet together, word-neutral, and leaves the rest of C8's list to it.

What changes:

- `SKILL.md`: the batch bullet becomes two: **Score batches** (a session that wrote the briefs of six or fewer
  tasks scores them inline; a larger batch, or briefs it did not write, goes through the weak-tier scorer stage
  in the emission reference; numbers in `models.toml`) and **An agent routed by stakes is not scored** (an agent
  in a review, verify, refute or design-judgment role, or one whose tier a declared default pins: record role,
  tier and reason instead of a score; in step 5's per-task table they stand in for its score column). The rule
  is per agent: in a mixed batch the implementers are scored and the reviewers are not. The single-task bullet
  keeps its rule and its batch-definition sentence; its evidence clause leaves.
- Word-neutral at the 786 ceiling: the evidence clause at
  `plugins/humblepowers/skills/choosing-models/SKILL.md:43` `reach a batch**: twenty un-routed dispatches took their alibi from this`
  leaves the body, and "check an emitted tier against the thresholds" moves into the scorer stage. A scratch
  build of the earlier wording fitted at 785 words; the per-agent wording is to be counted by the implementer.
- `SKILL.md`, section "Emission, effort, and staleness": its closing sentence
  (`plugins/humblepowers/skills/choosing-models/SKILL.md:98` `when writing a tier out, not while deciding one.`)
  sends a deciding session away from the reference that now holds the batch scorer stage; it is reworded so it no
  longer says "not while deciding one" (for example "...when writing a tier out, or to run the batch scorer
  stage"), within the same 786 words.
- `references/emission-and-effort.md`: its opening sentence
  (`plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md:3` `Lookup material, not decision material.`)
  is reworded so it also covers the batch scorer stage, which a session reads while deciding a large batch; and a
  `## Batch scorer stage` section before
  `plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md:67` `## Staleness tripwires`,
  with when it applies, a short fenced snippet (one weak-tier agent, a schema, task summaries in, a score
  table out) and the check of each emitted tier against the `models.toml` thresholds. The snippet follows the
  Workflow `agent(prompt, {label, model, effort, schema})` call shape that the PR04 brief pastes, and it is
  labelled a sketch to adapt, not tested code, unless the PR body records one run of it and its outcome.
- `scripts/test_batch_scoring.py` (to be created) pins the bound, the inline path, the scorer-stage pointer and
  the per-agent stakes exemption. It resolves every file it reads from its own location and reads nothing
  outside the skill directory, as the sibling tests do, because the oracle runs it on a copy of that directory.

Out-of-wave consumers: `models.toml` `deciding_context` records on 2026-08-12 that "score batches at the
weak tier" was licensed and shipped; it is a dated record, and the scorer stage keeps that path for large
batches, so it stays.

**Acceptance criterion:** in "Where the decision is taken" the unconditional weak-tier sentence is gone;
"six or fewer", "inline", the scorer-stage pointer and one per-agent "not scored" bullet naming role, tier, reason and
a declared default are present, with no "every agent" narrowing; the single-task bullet keeps its rule and its
batch-definition sentence while its evidence clause leaves; "Emission, effort, and staleness" no longer says
"not while deciding one"; the stakes modifier and step 6 are unchanged; the
body is at most 786 words with the ceiling still 786; the emission reference has exactly one scorer-stage
section with a snippet labelled a sketch (or a recorded run), the weak tier, a schema and the thresholds of
`models.toml`; and `test_batch_scoring.py` goes red when the old sentence is put back or the bound is changed
in a copy, after passing on the unchanged copy (the oracle runs it there first as a control, so a test that
crashes in the copy never counts as red). Red at the base.

### §5 Release humblepowers 0.19.0

The three changes ship in one release PR from `release/humblepowers-0.19.0`, after §2-§4 merge. The release
branch is cut from a freshly fetched `origin/main`; that commit is `RELEASE_BASE`, recorded in the PR body, and
the release-phase scope scan and release-discipline check read `RELEASE_BASE..HEAD`, so commits of other
series merged to `main` since 179981b are not judged as this release's. Minor, not patch: §4 changes the
procedure a session follows when it routes a batch, where 0.18.3 was a patch because it changed no behaviour.
`plugin.json` 0.18.3 to 0.19.0; a `## [0.19.0] - <date>` CHANGELOG section on top records each change. The
release PR body lists the three adopted decisions (C4, C1, decision 2) with their sources; the veto window
on them closes when it merges. The supervising session (strong tier) merges it and tags the merge commit
`humblepowers--v0.19.0` with `claude plugin tag` from `main` at the merge.

**Acceptance criterion:** `plugin.json` says 0.19.0; the CHANGELOG's top heading is `[0.19.0]` dated on or
after 2026-12-06, with a Changed or Fixed subsection recording Example 5, the moved "retries failed
operations" example, the scorer stage and the "six or fewer" bound, and stating the stakes exemption per agent
(no "batch routed by stakes"); no `[Unreleased]` heading; the release
range from `RELEASE_BASE` touches only `plugin.json` and the CHANGELOG; all three section oracles still pass.
Red at the base.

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
| PR04 | 58 | strong | strong, Opus 5.5, high | interface-defining doctrine under a zero-headroom ceiling |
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
| oracle-pr04-batch-scoring | red: 10 conditions; 11 after the fold; 13 after the round-2 fold |
| oracle-pr05-release | red: 9 conditions; 8 after the fold (the frontier entry left with `§1`); 9 after the round-2 fold |

Every behaviour check is red at the base. The oracles were also run on a scratch reference build of §2-§4
(not kept): each section oracle and the scope scan went green there, which shows each is satisfiable as
written, §4 included at 785 words. After the pre-mortem fold the oracles of §3, §4 and §5 gained conditions
(the step-1 pointer, the per-agent wording, the snippet label); their re-run at the base, recorded in the table, is
red. The release-phase scope scan and release-discipline wrapper were run on a scratch release commit cut from
`origin/main`: the scan passed and the wrapper failed on the missing CHANGELOG heading, as it should.
After the round-2 fold the oracles of §4 (the not-scored checks now read that bullet alone and need its tier; the
Emission sentence) and §5 (the per-agent CHANGELOG wording) gained conditions, and the shared mutation helper
runs a green control on the unchanged copy first; re-run at the spec commit, §2 to §5 are red with 5, 8, 13 and 9
conditions.

## Pre-mortem certification

- **Reviewer:** pre-mortem-review@0.25.1 (non-author; round 2). Round 1: pre-mortem-review@0.25.0, NEEDS-REVISION.
- **Verdict:** CONDITIONAL-CERTIFY (round 2; no Operator is named, because the one who would accept the conditions unchecked is the owner; instead the six conditions C1-C6 are folded below, and a re-gate of the folded text by a non-author reviewer is pending)
- **Certification artifact:** docs/specs/2026-12-06-backlog-craft-hp.premortem-r2.md (round 1: docs/specs/2026-12-06-backlog-craft-hp.premortem.md)
- **Date:** 2026-12-06
- **Post-fold coherence:** re-read top to bottom after the fold by the author. Withdrawing `§1` changed the header rows and output artifacts, the goal (two corrections), Non-goals, the concept map, the enforcement table (the thresholds row left with `§1`), the manifest and routing (four PRs), §5's content and acceptance (three section oracles), the DoD (no mirror walk) and the gate-at-the-base table; each was re-derived. The per-agent rule of §4 reads the same in its problem list, its change list and its acceptance criterion.
- **Failure modes considered & folded in:** FM-1 (release range), FM-4 (per-agent exemption), FM-5 (snippet shape, sketch label), FM-6 (serialized gates), FM-8 to FM-13, FM-16, FM-17 folded; FM-2, FM-3, FM-7, FM-14, FM-15 resolved by withdrawing `§1` (T541a). Round 2: FM-R2-1 to FM-R2-6 (conditions C1-C6) folded; advisory (b) folded into the §4 criterion and advisory (a) into the §4 oracle (the not-scored checks read that bullet alone); advisory (c) needs no fold (a miss fails safe as a red PR04); advisory (d) stays, since the line cites its source by date and line and the decision it records is paraphrased in the Context.

### Fold ledger

| Finding | Target section | artifact:line | Confirmed |
|---|---|---|---|
| FM-1 release range: RELEASE_BASE from fetched origin/main; release-phase scan narrowed (BLOCKER) | §5 | `docs/specs/2026-12-06-backlog-craft-hp.md:231` `series merged to` | yes |
| FM-2 fable alias unmeasured; owner-only /refresh-models: `§1` withdrawn | Rows left out | `docs/specs/2026-12-06-backlog-craft-hp.md:279` `The id the harness alias` | yes |
| FM-3 unverifiable price ratio: `§1` withdrawn, prices deferred when it returns | Rows left out | `docs/specs/2026-12-06-backlog-craft-hp.md:283` `has no tool to check it` | yes |
| FM-4 per-agent stakes exemption, not every agent | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:187` `in a mixed batch the implementers are scored` | yes |
| FM-5 agent() call shape pasted; snippet labelled a sketch unless run | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:206` `labelled a sketch to adapt` | yes |
| FM-6 one gate at a time across series; timeout reported as not run | Gate commands | `docs/specs/2026-12-06-backlog-craft-hp.md:54` `reports a check that hits its 3600 s bound` | yes |
| FM-7 no mirror walk in the DoD (no lineup row changes after `§1` left) | Definition of Done | `docs/specs/2026-12-06-backlog-craft-hp.md:308` `registered mirror is aged by this series` | yes |
| FM-8 AC: single-task bullet keeps rule and batch sentence, evidence clause leaves | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:218` `batch-definition sentence while its evidence clause leaves` | yes |
| FM-9 reference opening covers the scorer stage; role/reason stand in for step-5 score | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:200` `is reworded so it also covers the batch scorer stage` | yes |
| FM-10 pointer inside step 1; step 3 referent; placement before Quick reference | §3 | `docs/specs/2026-12-06-backlog-craft-hp.md:155` `the step-1 section itself points at` | yes |
| FM-11 series release-discipline check waived by the spec trailer; release phase uses RELEASE_BASE | Definition of Done | `docs/specs/2026-12-06-backlog-craft-hp.md:305` `cannot fail on its own` | yes |
| FM-12 structure line on one line; no axis or rule moves | §2 | `docs/specs/2026-12-06-backlog-craft-hp.md:122` `the example moves to the rule` | yes |
| FM-13 build authority is the owner request; entry rule holds; veto window closes at release | Context | `docs/specs/2026-12-06-backlog-craft-hp.md:20` `is what authorises building them` | yes |
| FM-14 drift count wording: moot, `§1` withdrawn | Rows left out | `docs/specs/2026-12-06-backlog-craft-hp.md:278` `Withdrawn after the pre-mortem.` | yes |
| FM-15 frontier typical_cost provenance: moot, `§1` withdrawn | Rows left out | `docs/specs/2026-12-06-backlog-craft-hp.md:278` `Withdrawn after the pre-mortem.` | yes |
| FM-16 implementation budget 20.0 with reason | Routing | `docs/specs/2026-12-06-backlog-craft-hp.md:273` `The series implementation budget is 20.0` | yes |
| FM-17 attribution regex anchored at line start; artifacts cite series files by relative path | Gate commands | `docs/specs/2026-12-06-backlog-craft-hp.md:58` `cite series files by relative path only` | yes |
| FM-R2-1 (C1) stakes exemption per agent in the CHANGELOG order, PR04 title and commit subject; §5 oracle checks it | §5 | `docs/specs/2026-12-06-backlog-craft-hp.md:241` `(no "batch routed by stakes")` | yes |
| FM-R2-2 (C6) SKILL.md Emission sentence no longer says "not while deciding one"; §4 oracle checks it | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:196` `longer says "not while deciding one"` | yes |
| FM-R2-3 (C2) mutation helper runs a green control on the unchanged copy; the test resolves files from its own location | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:223` `the oracle runs it there first as a control` | yes |
| FM-R2-4 (C3) PR03 prompt places the example before Quick reference only | §3 | `docs/specs/2026-12-06-backlog-craft-hp.md:147` `placed before` | yes |
| FM-R2-5 (C4) certification records committed on the base branch before PR branches; spec_sha256 re-pinned | PR ↔ section manifest | `docs/specs/2026-12-06-backlog-craft-hp.md:257` `Certification order:` | yes |
| FM-R2-6 (C5) PR titles and bodies scanned with scope_scan.py --text; no pasted gate output | Gate commands | `docs/specs/2026-12-06-backlog-craft-hp.md:60` `Pull request titles and bodies:` | yes |
| R2 advisories (a), (b): the not-scored bullet names role, tier, reason and a declared default, and the oracle reads that bullet alone | §4 | `docs/specs/2026-12-06-backlog-craft-hp.md:216` `one per-agent "not scored" bullet naming role, tier` | yes |
