# Spec — humblepowers backlog of 2026-12-06: four corrections and unheld rows, and the 0.19.0 release

- **Date:** 2026-12-06
- **Status:** draft
- **Kit:** 0.25.1
- **Audience:** implementing agents (one per PR), the reviewer, the supervising session that merges and tags
- **Rows:** T541a, T455a, T112a, T105b, T104a, T104b
- **Output artifact(s):** `plugins/humblepowers/skills/choosing-models/{models.toml,SKILL.md,references/scoring-rubric.md,references/emission-and-effort.md,scripts/test_shipped_lineup.py,scripts/test_scoring_rubric.py,scripts/test_batch_scoring.py}`; `plugins/humblepowers/skills/test-driven-development/{SKILL.md,testing-anti-patterns.md}`; `scripts/word_budget.json`; `plugins/humblepowers/{.claude-plugin/plugin.json,CHANGELOG.md}`.

## Context

The humblepowers backlog was re-read against `origin/main` 179981b on 2026-12-06. The status of record
for each row is the craft-collection consolidating triage of 2026-11-28 and its delta of 2026-12-06.
Since 2026-10-08 the owner's policy D8 held every row that was not a correction or a removal. On
2026-12-06 the owner lifted that hold for rows with three or more reports (keel triage delta of
2026-11-28, line 515: the answer to its decision 5, option (a)); the policy is one across the owner's
tools, so the same rule applies here.

A row enters this series when its premise is confirmed in today's code and it is either a correction
or removal (any number of reports) or a row with three or more reports. A pending owner decision that is
a technical choice with a recommendation recorded in a triage document is adopted here by the
supervising session under the owner's go-ahead of 2026-12-06, open to veto; each such adoption names
its source below.

Nothing has shipped in humblepowers since 0.18.3 (2026-10-27), so no row was overtaken by a release.

## Goal

Correct three false or inconsistent statements in shipped humblepowers files, settle who scores a batch
of agents, and release the four changes as humblepowers 0.19.0.

## Gate commands

Run from the repository root:

- `uv run --no-project --python 3.14.3 --with pyyaml -- python scripts/run_tests.py` (the whole suite)
- `uv run --no-project --python 3.14.3 --with pyyaml -- python scripts/validate_plugins.py`, `scripts/gen_agents_md.py --check`, `scripts/lint_register.py`, `scripts/word_budget.py`
- `uv run --no-project --python 3.14.3 --with ruff==0.16.8 -- ruff check plugins/humblepowers scripts` and `ruff format --check` on the same paths
- `uv run --no-project --python 3.14.3 python scripts/check_release_discipline.py --base 179981beea7e8c32e6268d2e86d26bec8fee3053`
- one held-out acceptance oracle per section, plus a scope-and-publication scan, kept out of the tree with
  the series file and run by `convoy gate` with the PR's phase tag. The oracles are not shown to the
  implementers; each section below states in words what its oracle checks.

## Non-goals

- No threshold, tier cut or rubric axis moves (the rubric never moves without calibration evidence).
- No change to `plugins/harness-kit/` or `harness-kit/`, and none outside humblepowers except
  `scripts/word_budget.json`.
- Not the choosing-models rewrite (owner decision C8 of 2026-11-17): T68d, T294a, T393a, T69e, T297d,
  T80d and T457a stay for it. §4 takes only the three rows that rewrite one bullet.
- Not T102a, T110a, T111a, T113a, T454a or T540a (see "Rows left out").
- No new hook, no CLI arm, no new script outside a test.

## Invariants touched

- **Word ceilings of skill bodies** (`scripts/word_budget.json`, ratchet of issue #54): a body never
  grows past its baseline; this series raises no baseline and lowers one (§3).
- **Release discipline** (CONTRIBUTING "Releasing"): a PR that touches a plugin bumps it or carries the
  `Changelog: none (<reason>)` trailer; the release PR bumps and heads the CHANGELOG.
- **Thin `models.toml`** (its header): no sticker prices; thresholds change only with calibration evidence.

## Enforcement status

| Invariant | Status | Gate/mechanism |
|---|---|---|
| word ceilings | enforced | `scripts/word_budget.py` via `validate_plugins.py` and pre-commit |
| release discipline | enforced | `scripts/check_release_discipline.py`, CI `release-discipline` job |
| thresholds unmoved | review-only | the §1 oracle checks them; no repository test pins them |

## Concept → module map

| Concept introduced/changed | Module / file it lives in |
|---|---|
| frontier lineup row | `plugins/humblepowers/skills/choosing-models/models.toml` |
| frontier pin | `plugins/humblepowers/skills/choosing-models/scripts/test_shipped_lineup.py` |
| Example 5 score | `plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md` |
| worked-example arithmetic test | `plugins/humblepowers/skills/choosing-models/scripts/test_scoring_rubric.py` |
| TDD Red-step example | `plugins/humblepowers/skills/test-driven-development/testing-anti-patterns.md` |
| TDD body ceiling | `scripts/word_budget.json` |
| batch scoring rule | `plugins/humblepowers/skills/choosing-models/SKILL.md` |
| batch scorer stage | `plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md` |
| batch scoring pins | `plugins/humblepowers/skills/choosing-models/scripts/test_batch_scoring.py` (to be created) |
| release record | `plugins/humblepowers/CHANGELOG.md` |

## Numbered sections

### §1 The frontier row names the served model (T541a, correction)

`plugins/humblepowers/skills/choosing-models/models.toml:63` `api_string = 'claude-fable-5-1'` and
`plugins/humblepowers/skills/choosing-models/models.toml:65` `display = 'Fable 5.1'` are false: the served
frontier model has been Claude Fable 5.2 (`claude-fable-5-2`) since 2026-11-09, the third time this row
has drifted (2026-09-05, 2026-10-08, now). The note at
`plugins/humblepowers/skills/choosing-models/models.toml:67` `2.5x Opus 5.5 pricing` is Fable 5.1's ratio;
the platform model reference (claude-api skill, cached 2026-11-03) lists Fable 5.2 at $8/$40 per MTok against
Opus 5.5's $4/$20, so 2x, with Fable 5.1 still served at $10/$50.

What changes: the frontier `api_string`, `display` and `notes`; `[meta].last_reviewed` to the day of the
change and `review_by` three months later; one dated sentence appended to `lineup_reconciled`. The alias
`fable` is not re-measured by a spawned agent, because the frontier tier never runs in a subagent; the
sentence says the id rests on the platform reference and the main-session model id. Every threshold and
the weak, mid and strong rows stay. `test_shipped_lineup.py` gains the frontier pin and the new stamps. The
`fable-5-1` strings in `test_lineup_check.py` and `refresh-models/scripts/test_mirror_check.py` are fixtures and stay.

Home: `plugins/humblepowers/skills/choosing-models/`. Out-of-wave consumers: `scripts/test_shipped_lineup.py`
(`test_review_stamp` pins the stamps), and `emit_lineup.py`, which reads the rows and needs no change.

**Acceptance criterion:** the frontier row reads `claude-fable-5-2` / `Fable 5.2` with a note that names
`claude-fable-5-1` as superseded and carries no `2.5x`; `last_reviewed` is on or after 2026-12-06 and
`review_by` after it; `lineup_reconciled` names `claude-fable-5-2`; the other rows and the thresholds are
unchanged; and `test_shipped_lineup.py` goes red when the row is reverted to Fable 5.1 in a copy. Red at the base.

### §2 Example 5 scores structure under the coverage paragraph (T455a, correction)

The coverage paragraph says that where the prompt enumerates the edit sites
"the structure and reasoning axes fall with it"
(`plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md:71` `the structure and reasoning axes fall with it`).
Worked Example 5, a rename across six files listed in the prompt, scores
`plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md:266` `- Task structure: 6 files -> +10`
and totals `plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md:272` `- Additive total: 15 + 10 + 3 - 5 = 23 -> weak`.
A scorer who read the paragraph as governing scored two tasks a tier lower than the example implies
(one report, 2026-11-15).

Direction adopted from owner decision C4 of the 2026-11-17 craft-collection triage, option (a), its
recommendation: structure +0 under coverage, total 13, tier unchanged (weak). The example's closing
contrast already credits coverage for reasoning +0; it now says coverage is why both fall.

`test_scoring_rubric.py` gains a test that Example 5's structure line ends `-> +0` with total 13, and a test
that every worked example's stated total is the arithmetic of its expression.

**Acceptance criterion:** Example 5's structure line ends `-> +0` and cites coverage; its additive total is
13 and its axis points sum to 13; its floor reading and final line ("weak, confidence: high") are unchanged;
every worked example's stated total equals its expression; and `test_scoring_rubric.py` goes red when the
old +10 and 23 are put back in a copy. Red at the base.

### §3 The TDD Red-step example leaves the skill body (T112a, removal)

`plugins/humblepowers/skills/test-driven-development/SKILL.md:28` `test('retries failed operations 3 times', async () => {`
opens a 13-line TypeScript block in the eagerly loaded body of a skill whose ceiling is
`scripts/word_budget.json:14` `"plugins/humblepowers/skills/test-driven-development/SKILL.md": 1054,`.
The block illustrates the one-line rule above it. The row offers "move to `testing-anti-patterns.md` or drop";
this spec moves it (the row's title), since that file is read on demand and already holds good and bad test
pairs. The row's "discipline merge" label points at a plan with no spec or ADR at the base; a removal does
not pre-empt it.

What changes: the block moves whole to the end of `testing-anti-patterns.md` under its own heading; step 1
keeps its rule line and points at the reference; the ceiling is ratcheted to the new body count, as the
2026-09-13 triage wave did for its moves (a shrink that is not ratcheted is not banked).

**Acceptance criterion:** the TDD body holds no fenced code block and no "retries failed operations"; the
rule line and the cycle headings stay; `testing-anti-patterns.md` holds the example whole; the body count is
below 1054 and the ceiling in `scripts/word_budget.json` equals it. Red at the base.

### §4 Who scores a batch, and the batch that is not scored (T105b, T104a, T104b)

`plugins/humblepowers/skills/choosing-models/SKILL.md:45` `- **Score batches, and score them at the weak tier.** The fixed cost amortises`
has three defects the triage has carried since October:

- It contradicts `plugins/humblepowers/skills/choosing-models/SKILL.md:82` `- **Review and design judgment route by stakes,** not by implementation`
  for a batch of review lenses, verifiers or refuters, or a batch whose every tier a declared default pins
  (T105b; eight reports in five arcs by 2026-10-19, three more by 2026-11-17, per the triage status).
- It gives a session that writes six or fewer briefs itself no inline path, though that is what sessions do;
  the T104a lineage holds 21 reports (2026-12-06 status), none with a routing miss from inline scoring.
- The weak-tier scorer it prescribes has no ready shape (T104b); where one ran it cost seconds and once caught a
  tier-crossing arithmetic error.

Adopted directions, by the supervising session under the owner's go-ahead of 2026-12-06, open to veto:
T105b by owner decision C1 of the 2026-11-17 triage, option (a), its recommendation; T104a against T104b by
the 2026-10-19 humblepowers triage, owner decision 2, recommendation "A for batches of six or fewer
self-authored tasks, B as the documented path for larger batches", restated by the 2026-10-25 triage. C8 (the
choosing-models rewrite) recommends landing these rows together because the body has no headroom; this
section lands the three that share one bullet together, word-neutral, and leaves the rest of C8's list to it.

What changes:

- `SKILL.md`: the batch bullet becomes two: **Score batches** (a session that wrote the briefs of six or fewer
  tasks scores them inline; a larger batch, or briefs it did not write, goes through the weak-tier scorer stage
  in the emission reference; numbers in `models.toml`) and **A batch routed by stakes is not scored** (every
  agent a review, verify, refute or design-judgment role, or a declared default pinning every tier: record
  role, tier and reason once instead of scores). The single-task bullet keeps its batch sentence.
- Word-neutral at the 786 ceiling: the evidence clause at
  `plugins/humblepowers/skills/choosing-models/SKILL.md:43` `reach a batch**: twenty un-routed dispatches took their alibi from this`
  leaves the body, and "check an emitted tier against the thresholds" moves into the scorer stage. A scratch
  build of this section fitted at 785 words.
- `references/emission-and-effort.md`: a `## Batch scorer stage` section before
  `plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md:67` `## Staleness tripwires`,
  with when it applies, a short fenced snippet (one weak-tier agent, a schema, task summaries in, a score
  table out) and the check of each emitted tier against the `models.toml` thresholds.
- `scripts/test_batch_scoring.py` (to be created) pins the bound, the inline path, the scorer-stage pointer and
  the stakes exemption.

Out-of-wave consumers: `models.toml` `deciding_context` records on 2026-08-12 that "score batches at the
weak tier" was licensed and shipped; it is a dated record, and the scorer stage keeps that path for large
batches, so it stays.

**Acceptance criterion:** in "Where the decision is taken" the unconditional weak-tier sentence is gone;
"six or fewer", "inline", the scorer-stage pointer and a "not scored" clause covering role, reason and a
declared default are present; the single-task bullet, the stakes modifier and step 6 are unchanged; the body is
at most 786 words with the ceiling still 786; the emission reference has exactly one scorer-stage section with
a snippet, the weak tier, a schema and the thresholds of `models.toml`; and `test_batch_scoring.py` goes red when
the old sentence is put back or the bound is changed in a copy. Red at the base.

### §5 Release humblepowers 0.19.0

The four changes ship in one release PR from `release/humblepowers-0.19.0`, after §1-§4 merge. Minor, not
patch: §4 changes the procedure a session follows when it routes a batch, where 0.18.3 was a patch because
it changed no behaviour. `plugin.json` 0.18.3 to 0.19.0; a `## [0.19.0] - <date>` CHANGELOG section on top
records each change; the supervising session (strong tier) tags the merge commit `humblepowers--v0.19.0`
with `claude plugin tag` from `main` at the merge.

**Acceptance criterion:** `plugin.json` says 0.19.0; the CHANGELOG's top heading is `[0.19.0]` dated on or
after 2026-12-06, with a Changed or Fixed subsection recording `claude-fable-5-2`, Example 5, the moved
"retries failed operations" example, the scorer stage and the "six or fewer" bound; no `[Unreleased]`
heading; all four section oracles still pass. Red at the base.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR01 | §1 | yes |
| PR02 | §2 | yes |
| PR03 | §3 | yes |
| PR04 | §4 | yes |
| PR05 | §5 | yes |

PR01-PR04 are independent of each other and branch from `fix/backlog-2026-12-craft-hp` (the base plus this spec, which lands with the first of them to merge); each carries the trailer
`Changelog: none (series backlog-2026-12-craft-hp; released by its release pull request)`. PR05 depends on all four.

## Routing

Scored with humblepowers choosing-models, inline by the author of the briefs (five tasks):

| PR | score | scored tier | routed tier, model, effort | reason |
|---|---|---|---|---|
| PR01 | 8 | weak | mid, Sonnet 5.5, medium | role floor: notes read in public |
| PR02 | 28 | mid | mid, Sonnet 5.5, medium | |
| PR03 | 13 | weak | mid, Sonnet 5.5, medium | role floor: prose read in public |
| PR04 | 58 | strong | strong, Opus 5.5, high | interface-defining doctrine under a zero-headroom ceiling |
| PR05 | 13 | weak | mid, Sonnet 5.5, medium | role floor: public CHANGELOG; merge and tag by the strong-tier supervisor |

## Rows left out

- **T102a** (re-home the lineup tripwire; four occurrences, +1 on 2026-12-06). The only recorded
  recommendation is to decline it unless lineup drift goes unnoticed past a `review_by` date (2026-10-19
  triage, owner decision 6); `review_by` is 2027-01-08, not yet passed. Where the check would live (which
  hook event, what it reads) has no recommendation on record, and it adds an always-on hook. Owner's choice.
- **T110a, T111a** (TDD prose that §3's freed words could pay for): one or two reports each, additive, held.
- **T113a** (named-mutation red): two reports; owner decision C5 recommends (a), but it is additive prose under
  three reports.
- **T454a with T295a** (stop growth in `models.toml`): five reports each and C6 recommends (a); left for the
  choosing-models rewrite (C8) with which the 2026-11-28 triage groups it, and kept out to hold this series to
  the rows its candidate list named.
- **T68d, T294a, T393a and the rest of C8's list**: the choosing-models rewrite, a series of its own.
- **T540a, T540b** (agent waits past the cache TTL): watch, one report, no home chosen.

## Definition of Done (this spec)

- Each section's oracle and the scope scan are green on its PR; the release gate runs all five oracles.
- The whole suite, the structure checks, ruff and release discipline are green on every PR.
- Generated / mirrored / snapshot artifacts downstream of touched surfaces: `AGENTS.md` (generated from skill
  descriptions; no description changes, `gen_agents_md.py --check` gates it); the out-of-repository lineup
  mirrors registered for `/refresh-models` name the frontier model and are walked by the supervising session
  after the release, outside this repository.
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
| oracle-pr01-frontier | red: 7 conditions |
| oracle-pr02-example5 | red: 5 conditions |
| oracle-pr03-tdd-example | red: 5 conditions |
| oracle-pr04-batch-scoring | red: 10 conditions |
| oracle-pr05-release | red: 9 conditions |

Every behaviour check is red at the base. The oracles were also run on a scratch reference build of §1-§4
(not kept): each section oracle and the scope scan went green there, which shows each is satisfiable as
written, §4 included at 785 words.

## Pre-mortem certification

- **Reviewer:**
- **Verdict:** not yet certified
- **Certification artifact:**
- **Date:**
- **Post-fold coherence:**
- **Failure modes considered & folded in:**

### Fold ledger

| Finding | Target section | artifact:line | Confirmed |
|---|---|---|---|
