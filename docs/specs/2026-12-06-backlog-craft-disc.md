# Spec — backlog pass of 2026-12-06: engineering-discipline and experiment-discipline

- **Date:** 2026-12-06
- **Kit:** 0.25.1
- **Status:** certified (round-3 pre-mortem, 2026-12-06); the series review is the next step
- **Audience:** the implementing agents of the series `backlog-2026-12-craft-disc` and their reviewers
- **Rows:** T357a, T182a (engineering-discipline); T270a, T86w remainder (experiment-discipline)
- **Output artifact(s):** engineering-discipline 0.6.3; experiment-discipline 0.3.7

## Context

The owner asked on 2026-12-06 for a fresh pass over each tool's backlog and for the work that is ready
to be built. The status of record is the consolidated backlog of the 2026-11-28 craft-collection triage
(engineering-discipline 28 rows, experiment-discipline 14, repository 31) plus the 2026-12-06 delta.
Neither plugin has shipped since 2026-10-24 (engineering-discipline 0.6.2, experiment-discipline 0.3.6).

Selection rule, written before the rows were read: a row enters when its premise holds on `origin/main`
today and it is a correction or a removal (any report count), has three or more reports, releases merged
fixes, or carries a confirmed safety, money or data-loss risk.

Policy D8 (2026-10-08) held every addition until a triage ledger existed. On 2026-12-06 the owner
answered the keel triage's decision 5 with option (a): the consolidated table of each triage is that
ledger, and the hold is lifted for rows with three or more reports
(`~/.claude/feedback/keel/2026-11-28-triage-keel-delta.md`, line 515). The supervising session applies
the same rule to every tool, since D8 is one policy.

The 2026-10-25 craft-collection triage, decision 1, recommends one PR per plugin when several rows of one
plugin ship together, because the release gate turns two PRs of one plugin into two versions (T370b);
that recommendation is **adopted by the supervising session under the owner's yes of 2026-12-06, open to
veto**.

The first draft of this spec also carried a third section, the uv_enforce differential harness (T530a,
uv_enforce half, under owner decision N3). The round-1 pre-mortem showed it was not ready (see
Non-goals), and it was withdrawn from this series.

## Goal

Ship two plugin patch releases that correct three shipped statements and add one rule that has three
reports.

## Gate commands

Run from the repository root, Python 3.14.3 (the series file pins it):

- `uv run --no-project --python 3.14.3 --with pyyaml -- python scripts/run_tests.py` (every `test_*.py` under `plugins/`, `evals/`, `scripts/`, `harness-kit/`)
- `uv run --no-project --python 3.14.3 --with pyyaml -- python scripts/validate_plugins.py`, then `check_gate_claims.py`, `gen_agents_md.py --check`, `lint_register.py`, `word_budget.py`
- `uv run --no-project --python 3.14.3 python scripts/check_release_discipline.py --base 179981beea7e8c32e6268d2e86d26bec8fee3053`
- The held-out oracle of each section, in the out-of-tree series folder `craft-collection-series/backlog-2026-12-craft-disc/oracles/`, beside the clone, judged by `convoy_gate` with that folder's `series.toml`.

**Driver.** The series is not driven by `convoy run`. Each PR is built by an agent on its own branch cut
from `179981b`, never from the main clone's local `main` (which is behind `origin/main`), in its own
worktree, and judged with `convoy gate <series.toml> --workspace <that worktree> --phase pr01` (or
`--phase pr02`). Without `--phase` every oracle runs, so each PR would be blocked by the other's oracle.
The `[branches]` table of `series.toml` names `main` for both base and integration and is not enforced;
the series file's header says so.

Base gate, run once on `179981b` on 2026-12-06 (the oracles were also run by hand from the worktree,
with the same counts), and the two oracles re-run by hand on the base after the pre-mortem folds:

| Check | Result on the base | Expected after |
|---|---|---|
| repo-suite | green (exit 0) | green |
| repo-structure | green (exit 0) | green |
| repo-release-discipline | green (exit 0) | green |
| oracle-pr01-engineering | red, exit 1, 23 FAIL lines (T357a 15, T182a 4, release 4); after the folds 24 (T357a 16: the `requirements.txt` audit example) | green |
| oracle-pr02-experiment | red, exit 1, 6 FAIL lines (T270a 1, T86w 1, release 4); unchanged after the folds | green |
| oracle-pr03-uv-enforce-diff | red, exit 1, 2 FAIL lines | withdrawn with the harness section |

### Base gate record

convoy 0.18.2, `convoy gate <series.toml> --workspace <detached worktree at 179981b> --json`, run
from the command line on 2026-12-06 19:52-20:29 (-0300): outcome `blocked`, exit 1, 6 checks, 3 passed,
3 failed, and the three failures are exactly the three new-behaviour oracles. The envelope is saved as
`outputs/base-gate-179981b.json` in the series folder. The MCP form of `convoy_gate` was tried first and
was aborted by the client after 1800 s with no response (the full suite runs long while other series
gate on the same laptop), so later gates run from the command line in the Bash tool's background mode.

The pre-mortem folds added three oracle checks: a `release:` commit touches only the plugin's
`plugin.json` and `CHANGELOG.md` (both oracles), no export target or audited file is a root
`requirements*.txt`, and `scaffold.render_ci` never runs a bare `pip-audit` (PR01 oracle). The attribution
pattern gained a word boundary, so `regenerated with` in a commit message is not read as attribution. The
withdrawn PR03 check left `series.toml`.

The round-2 folds changed two oracle patterns. The root `requirements*.txt` check also catches a shell
redirect (`uv export ... > requirements.txt`) and quoted targets. The attribution pattern now matches only
a badge line, a line that starts with `Generated with` after an optional emoji, so a sentence such as
"SCHEMA.md generated with render.py" passes. Both oracles were re-run by hand on the base after these
edits and stay red with the same counts, 24 and 6 FAIL lines.

## Non-goals

- The uv_enforce differential harness (T530a, uv_enforce half; owner decision N3), withdrawn from this
  series by the round-1 pre-mortem. Its judge needs a design decision no triage doc records a
  recommendation for: whether a verified write-then-run case (a body written to a file, then run with
  `bash <file>`) counts as a regression or as accepted, as the research harness's `analyze.py` treated it
  (FM-5); that choice sets the rule T180b and T520a will later be judged by. Its acceptance also could not
  see the bash layer, because the working-tree hook equals v0.6.2 and no divergent case runs (FM-6). The
  series that takes it up starts from the prompt and oracle kept in the series folder and folds FM-5,
  FM-6, FM-9 (copy the hook's sibling modules from the ref), FM-10 (run cases in a system temp folder) and
  FM-11 (prefer the bash next to git on Windows) of `2026-12-06-backlog-craft-disc.premortem.md`.
- T430a (the hook launch line that leaks kernel pool): it spans the hooks of session-workflow and
  humblepowers, which other series own, and its end-to-end acceptance needs a user environment variable
  on the owner's machine.
- T370b (compare the plugin version against the latest tag): two reports by its own status, classed as a
  mechanism, and it changes the release model that the owner's auto-update depends on.
- The owner-acts half of T530a (session-workflow) and preserving its scratchpad copy outside the repository.
- T180b and T520a (narrowing the uv_enforce heredoc walk): owner decision N4 recommends leaving the false
  block until the differential harness exists, and that harness left this series.
- Every other open row of the three tables; the planning hand-back lists each with its reason.

## Invariants touched

- **Release discipline:** a PR that touches `plugins/<p>/` bumps that plugin's version and puts it at the
  top of its CHANGELOG (CONTRIBUTING "Releasing"; `scripts/check_release_discipline.py`).
- **Release commit holds only metadata:** a commit whose subject starts `release:` changes only the
  plugin's `plugin.json` and `CHANGELOG.md`, or railform's release-check fails the tag for good
  (CONTRIBUTING "Releasing"; `railform.toml` judges both plugins from their current tags on).
- **Word budgets:** a SKILL.md body does not grow past its baseline in `scripts/word_budget.json`; the
  data-engineering references stay under the ceiling in `scripts/reference_budget.json`.
- **Generated SCHEMA.md:** `templates/SCHEMA.md` equals `render.py --schema-md` output (sync test in the suite).

## Enforcement status

| Invariant | Status | Gate/mechanism |
|---|---|---|
| Release discipline | enforced | `scripts/check_release_discipline.py` in CI and in the series gate |
| Release commit holds only metadata | enforced | railform release-check on every tag push and daily; before merge, both series oracles |
| Word budgets | enforced | `scripts/word_budget.py` |
| Generated SCHEMA.md | enforced | sync test under `scripts/run_tests.py`, and the PR02 oracle |

## Concept → module map

| Concept introduced/changed | Module / file it lives in |
|---|---|
| CVE audit of the lock | `plugins/engineering-discipline/skills/python-engineering/references/security.md` |
| CVE audit in the scaffolded CI | `plugins/engineering-discipline/skills/python-engineering/scripts/scaffold.py` |
| Consumer-side check of a mirror | `plugins/engineering-discipline/skills/data-engineering-discipline/SKILL.md` |
| Measurement template without results | `plugins/experiment-discipline/skills/experiment-rigor/templates/measurement.yaml` |
| Extension threat key in the field guide | `plugins/experiment-discipline/skills/experiment-rigor/scripts/render.py` |

## Numbered sections

### §1 engineering-discipline 0.6.3: audit the lock (T357a) and check mirrors where they are read (T182a)

One PR, which is also the release: two fix commits and one release commit.

**T357a, a correction (1 report; the triage classes it "correction of a command's scope").** For a uv
project the shipped CVE check audits the installed environment, not the lock: it misses packages in
extras and dependency groups that are not installed. Grounded on the base:

- `plugins/engineering-discipline/skills/python-engineering/SKILL.md:356` `uv run pip-audit`
- `plugins/engineering-discipline/skills/python-engineering/references/security.md:16` `uv run pip-audit`
- `plugins/engineering-discipline/skills/python-engineering/references/security.md:19` `uv run pip-audit -r requirements.txt`
- `plugins/engineering-discipline/skills/python-engineering/references/security.md:22` `uv run pip-audit --format json`
- `plugins/engineering-discipline/skills/python-engineering/references/security.md:29` `run: uv run pip-audit`
- `plugins/engineering-discipline/skills/python-engineering/references/security.md:115` `run: uv run pip-audit`
- `plugins/engineering-discipline/skills/python-engineering/references/project_templates.md:280` `run: uv run pip-audit`
- `plugins/engineering-discipline/skills/python-engineering/scripts/scaffold.py:156` `run: uv run pip-audit`

The fix shape is the row's: export the lock, then audit the file,
`uv export --frozen --all-extras --all-groups --no-hashes --no-emit-project -o <file>` followed by
`uv run pip-audit -r <file> --no-deps --disable-pip` (or `uvx pip-audit ...`). The audit always runs
through uv: the scaffolded CI never activates the virtual environment, so a bare `pip-audit` step fails
with "command not found". The exported file lives outside the project root and is not a root
`requirements*.txt` (`$RUNNER_TEMP` in CI, a temporary path locally), because the plugin's own
`check-uv-hygiene` flags any root `requirements*.txt` beside `uv.lock`
(`scripts/check_uv_hygiene.py:74` `for req in sorted(root.glob('requirements*.txt')):`); the
`security.md:19` example above is converted the same way.

Before writing it, the implementer checks both commands against the current uv and pip-audit
documentation (Context7 first) and runs the pair once on a scratch uv project that reproduces the
defect: the project carries one known-vulnerable pin in an optional extra that `uv sync` does not
install, and the run shows `uv run pip-audit` exiting 0 while the new pair exits non-zero and names that
pin. A run where both exit 0 does not count, since an empty export also exits 0. The run executes
`scaffold.render_ci`'s audit lines verbatim with `RUNNER_TEMP` set to a fresh temporary folder (unset on
the laptop, an empty value points the export at a filesystem root), then runs
`scripts/check_uv_hygiene.py` on the scratch project. The implementer returns the commands, their exit
codes and an output summary in its hand-back, never in a commit, with every path written as `<scratch>`
or `<tmp>` and no user name, interpreter path or drive path. The build session pastes that record into
the PR body only after a search for the series oracle's private-name patterns finds nothing. If uv now ships its own
lock audit, the PR says so and keeps the row's form. The rationale and the CHANGELOG claim only what that
run shows: the export still includes the `security` group, so the audit still covers pip-audit's own
dependencies, and whether `pip-audit -r` audits pins whose environment marker is false on the running
platform is unverified, so neither is claimed as fixed. Line 356 of the python-engineering SKILL.md may
point at `references/security.md` instead of carrying the full pair, since that body has no word
headroom. `doctor.py` keeps its presence check unchanged.

**T182a, unheld by the three-report rule.** The row extends non-negotiable 3: an emitted or frozen
artifact loads and validates where its real consumer reads it, and a mirror or generated copy in
another repository is such an artifact, checked in a battery that runs on every change of the source.
The existing bullet at
`plugins/engineering-discipline/skills/data-engineering-discipline/SKILL.md:131` `For a metadata/catalog or tool/API-payload emitter`
is widened in place, and the body stays at or under its baseline
(`scripts/word_budget.json:2` `data-engineering-discipline/SKILL.md": 2312`), so the PR names the words it
displaces. The new text uses the words "mirror", "generated copy", "another repository" and "every
change" (the oracle reads them).

**Release.** `plugins/engineering-discipline/.claude-plugin/plugin.json:4` `"version": "0.6.2"` becomes
0.6.3, with a `## [0.6.3] - <date>` CHANGELOG section naming both rows. The release commit (subject
`release: engineering-discipline 0.6.3`) changes only `plugin.json` and `CHANGELOG.md`; any lowering of
`scripts/word_budget.json` rides in a `fix:` or `docs:` commit. The PR branch is
`fix/backlog-2026-12-craft-disc-engineering` and its title starts `release: engineering-discipline 0.6.3`,
because a local, unpushed branch named `release/engineering-discipline-0.6.3` already holds another
session's commits, and that branch's own release commit also says 0.6.3. PR01 takes 0.6.3; the build
session's hand-back tells the owner that the other branch renumbers to 0.6.4 once PR01 merges. Before
opening PR01 the build session checks `origin` and `gh pr list` for a competing engineering-discipline
bump; if one has merged first, it stops, and the oracle is re-pinned and the gate re-run before anything
else.

**Acceptance criterion:** `oracle_pr01_engineering.py` passes: no pip-audit invocation in the four
files or in `scaffold.render_ci` output audits without `-r`, none exports to or audits a root
`requirements*.txt`, `render_ci` runs pip-audit only through `uv run` or `uvx`, the lock export with
`--frozen`, `--no-deps` and `--disable-pip` is shown in `security.md`, `project_templates.md` and
`scaffold.py`, non-negotiable 3 carries the four phrases, neither SKILL.md baseline rises, the 0.6.3
metadata is in place, every `release:` commit touches only the release metadata, and the diff stays in
scope with no private name; the repository gates stay green. The PR body records the measured scratch run
described above, with the old command at exit 0 and the new pair non-zero on the uninstalled vulnerable
pin, redacted as described.

### §2 experiment-discipline 0.3.7: no result in the measurement skeleton (T270a), the extension threat key in the field guide (T86w)

One PR, which is also the release, from `release/experiment-discipline-0.3.7`.

**T270a, a removal.** The measurement template ships a filled `results` block
(`plugins/experiment-discipline/skills/experiment-rigor/templates/measurement.yaml:85` `results:`), so a
freeze committed from the skeleton shows result-shaped numbers. The row made the removal ready once
T261a put the results-entry shape into the schema; T261a shipped in 0.3.6. The block is removed (a
commented pointer to SCHEMA.md's results shape may stay). The template's header comment is reconciled
with the removal: it no longer promises a reported CI per arm in the skeleton
(`plugins/experiment-discipline/skills/experiment-rigor/templates/measurement.yaml:2` `structured decision_rule) and a reported CI per arm`),
and the passage that says to add two blocks under `results.footprint`
(`plugins/experiment-discipline/skills/experiment-rigor/templates/measurement.yaml:19` `headline belongs on the clustered scale. Add the two blocks below under`)
says those go in once results exist. The template still passes schema-only validation at its tier
(`test_each_template_passes_schema_only_at_its_tier`). The probe and decision templates are out of this
row's scope.

**T86w remainder, a correction.** Two of its three clauses shipped in 0.3.6. The third: the validator
accepts an extension threat key
(`plugins/experiment-discipline/skills/experiment-rigor/scripts/validate.py:1102` `if not key.startswith('custom_'):`)
while the field guide lists the threat enum under a heading that calls it closed
(`plugins/experiment-discipline/skills/experiment-rigor/templates/SCHEMA.md:31` `### Threat coverage (Q1, closed)`),
generated by
`plugins/experiment-discipline/skills/experiment-rigor/scripts/render.py:1003` `('Threat coverage (Q1, closed)', 'threat_enum'),`.
`render.py --schema-md` gains one sentence in that section saying an extension threat is accepted as
`custom_<slug>`, holds the same row shape, and never replaces a core key, and the heading becomes
`Threat coverage (Q1, closed core set)` so it does not contradict that sentence (the oracle reads only the
`### Threat coverage` prefix); `templates/SCHEMA.md` is regenerated from it. This change is independent
of the open experiment-discipline path decision: it describes the validator as it ships.

**Release.** 0.3.7 in `plugin.json` and a `## [0.3.7] - <date>` CHANGELOG section naming T270a and T86w;
it also carries the comment-only `render.py` change merged after 0.3.6. The release commit (subject
`release: experiment-discipline 0.3.7`) changes only `plugin.json` and `CHANGELOG.md`.

**Acceptance criterion:** `oracle_pr02_experiment.py` passes: `measurement.yaml` loads with no `results`
key, the threat section of `render.py --schema-md` names `custom_<slug>`, `templates/SCHEMA.md` equals
that output, the 0.3.7 metadata is in place, every `release:` commit touches only the release metadata,
and the diff stays in scope with no private name; the repository gates stay green.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR01 | §1 | yes (one plugin release) |
| PR02 | §2 | yes (one plugin release) |

## Definition of Done (this spec)

- Each PR's held-out oracle and the three repository gates are green under `convoy_gate` (the command-line
  form, `convoy gate <series.toml> --workspace <pr worktree> --phase pr01` or `--phase pr02`, in the Bash
  tool's background mode), run by a session other than the implementer.
- Before merging PR01 or PR02, the build session applies the owner's rule on releases (no release while
  another session is mid-task in work that loads the plugin; merging is the install, since the
  marketplace auto-updates): it lists the live sessions with `ListAgents` and `list_sessions` and reads
  what each is doing. If any session is working in a repository or task that loads engineering-discipline
  or experiment-discipline, or the listing cannot tell, the merge waits and the hand-back asks the owner
  for a go. Neither PR changes a hook.
- `main` is governed by a repository ruleset, not classic branch protection (read on 2026-12-06 from
  `gh api repos/<owner>/<repo>/rules/branches/main`): a pull request is required with zero approving
  reviews, and the `gate` status check must pass. Before each merge, the build session waits with
  `gh pr checks <N> --watch` until `gate` passes (CI's `gate` runs checks the convoy gate does not:
  pre-commit on all files, the commit lane, and the attribution rule over the PR title and body). It
  re-reads the rules endpoint before merging; if a rule now requires a review or anything only the owner
  can give, the merge waits and the hand-back asks the owner. `--admin` is never used.
- Each PR is merged with `gh pr merge <N> -R grimaldost/craft-collection --merge`, alone in its own Bash
  call, and the merge is confirmed with `git fetch` and `git log origin/main`.
- Right after each merge, the build session tags from a throwaway detached worktree,
  `git worktree add --detach <tmp> <merge-sha>`, never by checking out `main` (it is checked out in the
  shared main clone, which other sessions work from). There it runs `claude plugin tag plugins/<p>
  --dry-run`, then `claude plugin tag plugins/<p> --push`, which pushes the annotated
  `engineering-discipline--v0.6.3` or `experiment-discipline--v0.3.7` on that commit. If the tool refuses
  a detached HEAD, the build session stops and asks the owner rather than moving the main clone's `main`.
  The worktree is removed afterwards. Release tags matching `*-v*` are protected against deletion and
  non-fast-forward updates by a second ruleset, so a wrong tag cannot be moved: the dry run comes first.
- This spec and its pre-mortem artifacts land on `main` in their own `docs(specs):` PR from
  `fix/backlog-2026-12-craft-disc`, opened after PR01 and PR02 merge, so neither plugin PR's oracle scope
  has to admit them.
- Generated / mirrored / snapshot artifacts downstream of touched surfaces: `templates/SCHEMA.md`
  (regenerated by `render.py --schema-md`, gated by the suite's sync test); `AGENTS.md` (regenerated by
  `scripts/gen_agents_md.py`, gated by `--check`; no description changes, so it should not move);
  `scripts/word_budget.json` (lowered only, never raised, outside the release commit).

## Pre-mortem certification

- **Reviewer:** pre-mortem-review@0.25.1 (fresh subagent, non-author; round 3, a re-gate plus SERIES pass over the round-2 folds, the series folder, the base, the planning hand-back and the build brief); round 2 was pre-mortem-review@0.25.1 (NEEDS-REVISION), round 1 pre-mortem-review@0.25.0 (NEEDS-REVISION), both SERIES passes
- **Verdict:** CERTIFIED (round 3, Spec-hash a32c5168...); five MINOR advisories (FM-25 to FM-29), none a blocking condition, handled as recorded below
- **Certification artifact:** docs/specs/2026-12-06-backlog-craft-disc.premortem-r3.md (round 3, Spec-hash a32c5168...); round 2: docs/specs/2026-12-06-backlog-craft-disc.premortem-r2.md (Spec-hash 5b5db451...); round 1: docs/specs/2026-12-06-backlog-craft-disc.premortem.md
- **Date:** 2026-12-06
- **Round-3 resolution audit:** the reviewer marked FM-16 to FM-24 resolved and round 1's FM-7 resolved by the FM-20 fold; every fold-ledger anchor resolved on the spec it read; the round-2 folds opened nothing at BLOCKER or MAJOR
- **Round-3 offline items executed after the pass:** item 1, `git log 179981b..origin/main` after `git fetch` is empty, so main has not moved and FM-25 is deferred, not refuted; item 2, the rules endpoint shows `strict_required_status_checks_policy: false`, so no up-to-date branch is required and no rebase is needed to merge; item 3, the FM-21 regex flags the three root targets and passes the two `$RUNNER_TEMP` forms, and the FM-22 pattern flags a bare, a bulleted and an emoji badge line and passes two mid-line mentions; item 5, both oracles re-run on the base worktree: exit 1 with 24 and 6 FAIL lines. Items 4 and 6 need a live run (GitHub Actions, the run-day advisory database) and ride open
- **Round-3 advisories:** FM-29 (the FM-7 ledger row kept the superseded no-protection premise) is folded in the ledger below; the certification section is outside the spec hash, so the hash did not move. FM-25 (oracles pinned to `179981b..HEAD` go red after a rebase or branch update), FM-27 (the build brief's `[Unreleased]` entry, MCP gate call and PR-body recipe drift from the prompts and this spec) and FM-28 (the old audit can exit non-zero on the run day, so the discriminator is the extra's pin; render_ci's lines run in bash) are folded into the out-of-tree series folder (`series.toml` header, `prompts/pr01.md`, `prompts/pr02.md`), and FM-26 (stale release and acceptance fields) into the planning hand-back, so none moves the spec hash. The spec lines the reviewer offered as alternatives for FM-27 and FM-28 were not taken, for the same reason: the prompts carry them
- **Round-4 pass (recorded as the series review, below):** pre-mortem-review@0.25.1, a fresh non-author subagent that is not the round-3 certifier, re-gated the round-3 folds and read the series folder: CERTIFIED with six MINOR advisories (FM-30 to FM-35). Per its FM-33 the pass sits in one slot only, the Series review, so the Reviewer and Verdict lines above keep round 3. Its resolution audit marks FM-25, FM-27 and FM-29 resolved and FM-26 and FM-28 partially resolved (their remainders are FM-35 and FM-30). Offline item 5 executed after the pass: `keel spec-hash` on the spec it read is a32c5168..., equal to round 3's, so the spec text did not move
- **Round-4 advisories:** none moves the spec hash. FM-31 (test_scaffold.py runs only the tests listed under its `__main__` block) is folded into `prompts/pr01.md` Rules; FM-32 (search both PR titles and bodies for private names and absolute paths; name gate checks by name and exit code) and FM-34 (engineering-discipline's hooks load in every session that has it installed, so PR01's expected terminal state while sibling series run is green and awaiting the owner's go) into the `series.toml` header; FM-35 (stale planning hand-back fields) into the planning hand-back. FM-30 (§1 still says the old audit exits 0, while the PR01 prompt accepts a non-zero old exit when the extra's pin is absent from its findings) is not folded into the spec, because that edit would move the hash and void this certification; it is recorded in the `series.toml` header with its fail-safe: if the run day shows that case, the review role stops and hands it back, and no false record ships
- **Round-2 resolution audit:** the reviewer marked FM-1 to FM-6, FM-8 to FM-11 and FM-13 to FM-15 resolved; FM-7 partially resolved (its branch-protection premise is FM-20); FM-2's verifier blind spot is FM-21 and FM-12's class is FM-22
- **Round-2 failure modes folded in:** FM-16 series driver and stale local `main` (Gate commands, series.toml header); FM-17 per-PR `--phase` (Gate commands, Definition of Done); FM-18 the scratch run reproduces the defect with an uninstalled vulnerable pin (§1, PR01 prompt); FM-19 the scratch-run record travels in the hand-back, redacted, and is searched before it reaches the PR body (§1, PR01 prompt); FM-20 the ruleset was read (PR required, zero approvals, `gate` required) and the merge waits for `gate` (Definition of Done); FM-21 the oracle also catches a redirect and quoted targets (PR01 oracle, Gate commands); FM-22 the attribution pattern matches only a badge line (common oracle, PR02 prompt, Gate commands); FM-23 `RUNNER_TEMP` set for the scratch run (§1, PR01 prompt); FM-24 tagging from a detached worktree, never moving the shared clone's `main` (Definition of Done). Disconfirming tests run: the rules endpoint returned the ruleset (refutes the no-protection premise); local `main` is `7d27178`, an ancestor of `179981b` and behind it; both old regexes missed the cases named and the new ones were checked on thirteen hand cases; `claude plugin tag --dry-run` in the detached base worktree got as far as the tag-exists check (exit 1, the tag `experiment-discipline--v0.3.6` exists), so a detached HEAD was not refused there, but a successful detached tag is still unverified
- **Post-fold coherence:** the author re-read the folded spec against the series folder: the header rows and output artifacts, the goal, the gate table, the invariants, the enforcement table, the concept map, the manifest and the Definition of Done no longer name the withdrawn harness section; `series.toml` lists PR01 and PR02 and the five checks that judge them; both prompts carry the release-commit rule, and the PR01 prompt the export target, the `uv run` form and the claims rule; both oracles were re-run on the base after the folds (24 and 6 FAIL lines)
- **Failure modes considered & folded in:** FM-1 release commit carried the word-budget lowering (BLOCKER; folded in §1, §2, both prompts and both oracles); FM-2 root `requirements*.txt` export target (§1 and PR01 oracle); FM-3 bare `pip-audit` in the scaffolded CI (§1 and PR01 oracle); FM-4 two unsupported claims dropped (§1); FM-5 and FM-6 not folded: they show the harness section was not ready, so it was withdrawn (Non-goals), and FM-9, FM-10, FM-11 go with it as inputs to the series that takes it up; FM-7 release-rule mechanism and tag pusher named (Definition of Done); FM-8 version collision with the other session's branch (§1 Release); FM-12 attribution pattern word boundary (series oracle, recorded in Gate commands); FM-13 heading and template header reconciled (§2 and PR02 prompt); FM-14 network allowance (series.toml header; §1 names the scratch run); FM-15 merge flag, PR03 merge moot, and how the spec lands (Definition of Done)

### Fold ledger

| Finding | Target section | artifact:line | Confirmed |
|---|---|---|---|
| FM-1 release commit holds only plugin.json and CHANGELOG.md; word-budget lowering in a fix:/docs: commit (also §2, both prompts, both oracles) | §1 Release | `docs/specs/2026-12-06-backlog-craft-disc.md:200` `changes only` | yes |
| FM-1 same rule for experiment-discipline | §2 Release | `docs/specs/2026-12-06-backlog-craft-disc.md:251` `The release commit (subject` | yes |
| FM-2 export target outside the root, never a root requirements*.txt; security.md:19 converted (PR01 oracle check added) | §1 T357a | `docs/specs/2026-12-06-backlog-craft-disc.md:164` `is not a root` | yes |
| FM-3 audit always through `uv run` / `uvx`; render_ci lines run verbatim in the scratch run (PR01 oracle check added) | §1 T357a | `docs/specs/2026-12-06-backlog-craft-disc.md:162` `The audit always runs` | yes |
| FM-4 self-audit and platform-marker claims dropped unless the run shows them | §1 T357a | `docs/specs/2026-12-06-backlog-craft-disc.md:184` `so neither is claimed as fixed` | yes |
| FM-5 not folded: the write-then-run class is a design choice with no recorded recommendation, so the harness section was withdrawn | Non-goals | `docs/specs/2026-12-06-backlog-craft-disc.md:93` `Its judge needs a design decision` | yes |
| FM-6 not folded: acceptance blind to the bash layer; withdrawn with the harness | Non-goals | `docs/specs/2026-12-06-backlog-craft-disc.md:96` `Its acceptance also could not` | yes |
| FM-7 release rule applied with ListAgents / list_sessions, owner go when unclear; tag pusher named; branch-protection premise superseded by FM-20 (ruleset read; round-3 FM-29) | Definition of Done | `docs/specs/2026-12-06-backlog-craft-disc.md:273` `lists the live sessions with` | yes |
| FM-8 PR01 takes 0.6.3, other branch renumbers, competing-bump check before opening | §1 Release | `docs/specs/2026-12-06-backlog-craft-disc.md:204` `PR01 takes 0.6.3` | yes |
| FM-9, FM-10, FM-11 carried to the series that takes the harness up | Non-goals | `docs/specs/2026-12-06-backlog-craft-disc.md:99` `FM-9 (copy` | yes |
| FM-12 attribution pattern given a word boundary in the series oracle | Gate commands | `docs/specs/2026-12-06-backlog-craft-disc.md:81` `pattern gained a word boundary` | yes |
| FM-13 heading retitled `closed core set`; template header reconciled | §2 | `docs/specs/2026-12-06-backlog-craft-disc.md:228` `header comment is reconciled` | yes |
| FM-14 documentation lookups and the scratch run's PyPI/OSV reads allowed (series.toml header) | §1 T357a | `docs/specs/2026-12-06-backlog-craft-disc.md:171` `runs the pair once on a scratch uv project` | yes |
| FM-15 merge with `--merge`; PR03 withdrawn; spec lands in its own docs PR | Definition of Done | `docs/specs/2026-12-06-backlog-craft-disc.md:294` `land on` | yes |
| FM-16 (round 2) series driven by per-PR worktrees cut from 179981b and `convoy gate --phase`, not `convoy run`; `[branches]` not enforced (series.toml header) | Gate commands | `docs/specs/2026-12-06-backlog-craft-disc.md:50` `The series is not driven by` | yes |
| FM-17 (round 2) each PR gated with `--phase pr01` / `--phase pr02` (also Definition of Done) | Gate commands | `docs/specs/2026-12-06-backlog-craft-disc.md:53` `every oracle runs, so each PR would be blocked` | yes |
| FM-18 (round 2) scratch run reproduces the defect: an uninstalled vulnerable pin in an extra, old command exit 0, new pair non-zero (PR01 prompt) | §1 T357a | `docs/specs/2026-12-06-backlog-craft-disc.md:172` `defect: the project carries one known-vulnerable pin` | yes |
| FM-19 (round 2) scratch-run record returned in the hand-back, redacted, searched before the PR body (PR01 prompt) | §1 T357a | `docs/specs/2026-12-06-backlog-craft-disc.md:177` `The implementer returns the commands, their exit` | yes |
| FM-20 (round 2) ruleset read (PR required, zero approvals, `gate` required); merge waits for `gate`; no `--admin`; owner asked if a rule needs a review | Definition of Done | `docs/specs/2026-12-06-backlog-craft-disc.md:277` `is governed by a repository ruleset` | yes |
| FM-21 (round 2) root requirements check also catches a redirect and quoted targets (PR01 oracle; base count still 24) | Gate commands | `docs/specs/2026-12-06-backlog-craft-disc.md:85` `and quoted targets` | yes |
| FM-22 (round 2) attribution pattern matches only a badge line (common oracle; PR02 prompt) | Gate commands | `docs/specs/2026-12-06-backlog-craft-disc.md:86` `after an optional emoji` | yes |
| FM-23 (round 2) `RUNNER_TEMP` set to a fresh temporary folder for the scratch run (PR01 prompt) | §1 T357a | `docs/specs/2026-12-06-backlog-craft-disc.md:175` `set to a fresh temporary folder` | yes |
| FM-24 (round 2) tag from a throwaway detached worktree with a dry run first; never move the shared clone's `main` | Definition of Done | `docs/specs/2026-12-06-backlog-craft-disc.md:286` `tags from a throwaway detached worktree` | yes |

### Series review

- **Series reviewer:** pre-mortem-review@0.25.1, round-4 fresh subagent (non-author, not the round-3 certifier)
- **Series verdict:** CERTIFIED (round 4, six MINOR advisories FM-30 to FM-35, handled as recorded above)
- **Series artifact:** docs/specs/2026-12-06-backlog-craft-disc.premortem-r4.md

Rounds 2 and 3 of the pre-mortem read `series.toml`, the prompts and the oracles as part of their SERIES pass, but the round-3 reviewer is the reviewer who certified this spec, so its reading does not count as the series review (`keel decompose-check` D1). The series review is the round-4 pass, by a fresh reviewer that is neither the author nor that certifier, over the series folder as folded on 2026-12-06 (round-3 FM-25, FM-27 and FM-28 in `series.toml` and both prompts), saved as `docs/specs/2026-12-06-backlog-craft-disc.premortem-r4.md` (dispatched as round 4, so it keeps that name rather than `.series-premortem.md`; round-4 FM-33).
