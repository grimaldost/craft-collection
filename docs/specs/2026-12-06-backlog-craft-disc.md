# Spec — backlog pass of 2026-12-06: engineering-discipline and experiment-discipline

- **Date:** 2026-12-06
- **Kit:** 0.25.1
- **Status:** draft (Part A of the Definition of Ready passes; the pre-mortem is the build phase's first step)
- **Audience:** the implementing agents of the series `backlog-2026-12-craft-disc` and their reviewers
- **Rows:** T357a, T182a (engineering-discipline); T270a, T86w remainder (experiment-discipline); T530a, uv_enforce half (repository)
- **Output artifact(s):** engineering-discipline 0.6.3; experiment-discipline 0.3.7; `evals/shell_hooks/uv_enforce_diff.py` and a CI step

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

Owner decision N3 of the 2026-11-28 craft-collection triage (preserve and version the differential
oracles; recommendation (a): copy them to a durable place, then build one harness under `evals/` with a
CI job) is a technical choice with a recorded recommendation. It is **adopted by the supervising session
under the owner's yes of 2026-12-06, open to veto** (source: the 2026-11-28 triage, "Owner decisions",
item N3). The 2026-10-25 craft-collection triage, decision 1, recommends one PR per plugin when several
rows of one plugin ship together, because the release gate turns two PRs of one plugin into two
versions (T370b); that recommendation is **adopted the same way, open to veto**.

## Goal

Ship two plugin patch releases that correct three shipped statements and add one rule that has three
reports, and check in the uv_enforce differential oracle as a maintained harness that CI runs.

## Gate commands

Run from the repository root, Python 3.14.3 (the series file pins it):

- `uv run --no-project --python 3.14.3 --with pyyaml -- python scripts/run_tests.py` (every `test_*.py` under `plugins/`, `evals/`, `scripts/`, `harness-kit/`)
- `uv run --no-project --python 3.14.3 --with pyyaml -- python scripts/validate_plugins.py`, then `check_gate_claims.py`, `gen_agents_md.py --check`, `lint_register.py`, `word_budget.py`
- `uv run --no-project --python 3.14.3 python scripts/check_release_discipline.py --base 179981beea7e8c32e6268d2e86d26bec8fee3053`
- The held-out oracle of each section, in the out-of-tree series folder `craft-collection-series/backlog-2026-12-craft-disc/oracles/`, beside the clone, judged by `convoy_gate` with that folder's `series.toml`.

Base gate, run once on `179981b` on 2026-12-06 (the oracles were also run by hand from the worktree,
with the same counts):

| Check | Result on the base | Expected after |
|---|---|---|
| repo-suite | green (exit 0) | green |
| repo-structure | green (exit 0) | green |
| repo-release-discipline | green (exit 0) | green |
| oracle-pr01-engineering | red, exit 1, 23 FAIL lines (T357a 15, T182a 4, release 4) | green |
| oracle-pr02-experiment | red, exit 1, 6 FAIL lines (T270a 1, T86w 1, release 4) | green |
| oracle-pr03-uv-enforce-diff | red, exit 1, 2 FAIL lines (no harness, no CI step) | green |

### Base gate record

convoy 0.18.2, `convoy gate <series.toml> --workspace <detached worktree at 179981b> --json`, run
from the command line on 2026-12-06 19:52-20:29 (-0300): outcome `blocked`, exit 1, 6 checks, 3 passed,
3 failed, and the three failures are exactly the three new-behaviour oracles. The envelope is saved as
`outputs/base-gate-179981b.json` in the series folder. The MCP form of `convoy_gate` was tried first and
was aborted by the client after 1800 s with no response (the full suite runs long while other series
gate on the same laptop), so later gates run from the command line in the Bash tool's background mode.

## Non-goals

- T430a (the hook launch line that leaks kernel pool): it spans the hooks of session-workflow and
  humblepowers, which other series own, and its end-to-end acceptance needs a user environment variable
  on the owner's machine.
- T370b (compare the plugin version against the latest tag): two reports by its own status, classed as a
  mechanism, and it changes the release model that the owner's auto-update depends on.
- The owner-acts half of T530a (session-workflow) and preserving its scratchpad copy outside the repository.
- T180b and T520a (narrowing the uv_enforce heredoc walk): owner decision N4 recommends leaving the false
  block until this harness exists; this series only builds the harness.
- Every other open row of the three tables; the planning hand-back lists each with its reason.

## Invariants touched

- **Release discipline:** a PR that touches `plugins/<p>/` bumps that plugin's version and puts it at the
  top of its CHANGELOG (CONTRIBUTING "Releasing"; `scripts/check_release_discipline.py`).
- **Word budgets:** a SKILL.md body does not grow past its baseline in `scripts/word_budget.json`; the
  data-engineering references stay under the ceiling in `scripts/reference_budget.json`.
- **Generated SCHEMA.md:** `templates/SCHEMA.md` equals `render.py --schema-md` output (sync test in the suite).
- **Railform-owned CI block:** the lines between `# >>> railform` and `# <<< railform` in `ci.yml` are owned
  by `railform adopt`, whose check fails on any edit.

## Enforcement status

| Invariant | Status | Gate/mechanism |
|---|---|---|
| Release discipline | enforced | `scripts/check_release_discipline.py` in CI and in the series gate |
| Word budgets | enforced | `scripts/word_budget.py` |
| Generated SCHEMA.md | enforced | sync test under `scripts/run_tests.py`, and the PR02 oracle |
| Railform-owned CI block | enforced | `railform adopt --check` in CI, and the PR03 oracle |

## Concept → module map

| Concept introduced/changed | Module / file it lives in |
|---|---|
| CVE audit of the lock | `plugins/engineering-discipline/skills/python-engineering/references/security.md` |
| CVE audit in the scaffolded CI | `plugins/engineering-discipline/skills/python-engineering/scripts/scaffold.py` |
| Consumer-side check of a mirror | `plugins/engineering-discipline/skills/data-engineering-discipline/SKILL.md` |
| Measurement template without results | `plugins/experiment-discipline/skills/experiment-rigor/templates/measurement.yaml` |
| Extension threat key in the field guide | `plugins/experiment-discipline/skills/experiment-rigor/scripts/render.py` |
| uv_enforce differential harness | `evals/shell_hooks/uv_enforce_diff.py` (to be created) |

## Numbered sections

### §1 engineering-discipline 0.6.3: audit the lock (T357a) and check mirrors where they are read (T182a)

One PR, which is also the release: two fix commits and one release commit.

**T357a, a correction (1 report; the triage classes it "correction of a command's scope").** For a uv
project the shipped CVE check audits the installed environment, not the lock: it misses packages in
extras, groups and platform markers that are not installed, and it audits pip-audit's own dependencies.
Grounded on the base:

- `plugins/engineering-discipline/skills/python-engineering/SKILL.md:356` `uv run pip-audit`
- `plugins/engineering-discipline/skills/python-engineering/references/security.md:16` `uv run pip-audit`
- `plugins/engineering-discipline/skills/python-engineering/references/security.md:22` `uv run pip-audit --format json`
- `plugins/engineering-discipline/skills/python-engineering/references/security.md:29` `run: uv run pip-audit`
- `plugins/engineering-discipline/skills/python-engineering/references/security.md:115` `run: uv run pip-audit`
- `plugins/engineering-discipline/skills/python-engineering/references/project_templates.md:280` `run: uv run pip-audit`
- `plugins/engineering-discipline/skills/python-engineering/scripts/scaffold.py:156` `run: uv run pip-audit`

The fix shape is the row's: export the lock, then audit the file,
`uv export --frozen --all-extras --all-groups --no-hashes --no-emit-project -o <file>` followed by
`pip-audit -r <file> --no-deps --disable-pip`. Before writing it, the implementer checks both commands
against the current uv and pip-audit documentation (Context7 first) and runs the pair once on a scratch
uv project; if uv now ships its own lock audit, the PR says so and keeps the row's form. Line 356 of the
python-engineering SKILL.md may point at `references/security.md` instead of carrying the full pair, since that body has no word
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
0.6.3, with a `## [0.6.3] - <date>` CHANGELOG section naming both rows. The PR branch is
`fix/backlog-2026-12-craft-disc-engineering` and its title starts `release: engineering-discipline 0.6.3`,
because a local, unpushed branch named `release/engineering-discipline-0.6.3` already holds another
session's commits.

**Acceptance criterion:** `oracle_pr01_engineering.py` passes: no pip-audit invocation in the four
files or in `scaffold.render_ci` output audits without `-r`, the lock export with `--frozen`,
`--no-deps` and `--disable-pip` is shown in `security.md`, `project_templates.md` and `scaffold.py`,
non-negotiable 3 carries the four phrases, neither SKILL.md baseline rises, the 0.6.3 metadata is in
place, and the diff stays in scope with no private name; the repository gates stay green. The PR body
records one measured run of the lock pair on a scratch project.

### §2 experiment-discipline 0.3.7: no result in the measurement skeleton (T270a), the extension threat key in the field guide (T86w)

One PR, which is also the release, from `release/experiment-discipline-0.3.7`.

**T270a, a removal.** The measurement template ships a filled `results` block
(`plugins/experiment-discipline/skills/experiment-rigor/templates/measurement.yaml:85` `results:`), so a
freeze committed from the skeleton shows result-shaped numbers. The row made the removal ready once
T261a put the results-entry shape into the schema; T261a shipped in 0.3.6. The block is removed (a
commented pointer to SCHEMA.md's results shape may stay). The template still passes schema-only
validation at its tier (`test_each_template_passes_schema_only_at_its_tier`). The probe and decision
templates are out of this row's scope.

**T86w remainder, a correction.** Two of its three clauses shipped in 0.3.6. The third: the validator
accepts an extension threat key
(`plugins/experiment-discipline/skills/experiment-rigor/scripts/validate.py:1102` `if not key.startswith('custom_'):`)
while the field guide lists the threat enum under a heading that calls it closed
(`plugins/experiment-discipline/skills/experiment-rigor/templates/SCHEMA.md:31` `### Threat coverage (Q1, closed)`),
generated by
`plugins/experiment-discipline/skills/experiment-rigor/scripts/render.py:1003` `('Threat coverage (Q1, closed)', 'threat_enum'),`.
`render.py --schema-md` gains one sentence in that section saying an extension threat is accepted as
`custom_<slug>`, holds the same row shape, and never replaces a core key; `templates/SCHEMA.md` is
regenerated from it. This change is independent of the open experiment-discipline path decision: it
describes the validator as it ships.

**Release.** 0.3.7 in `plugin.json` and a `## [0.3.7] - <date>` CHANGELOG section naming T270a and T86w;
it also carries the comment-only `render.py` change merged after 0.3.6.

**Acceptance criterion:** `oracle_pr02_experiment.py` passes: `measurement.yaml` loads with no `results`
key, the threat section of `render.py --schema-md` names `custom_<slug>`, `templates/SCHEMA.md` equals
that output, the 0.3.7 metadata is in place, and the diff stays in scope with no private name; the
repository gates stay green.

### §3 The uv_enforce differential harness under evals/ (T530a, uv_enforce half)

**Problem (3 reports, unheld; N3 adopted).** The only judge that held across the uv_enforce narrowing
rounds is a research harness in a git-ignored folder of one working tree, with hard-coded local paths
and a bare bash that resolved to WSL in one run. It is in no clone, so no later change to the hook can
be judged by it, and T180b and T520a wait on it (N4).

**Shape.** `evals/shell_hooks/uv_enforce_diff.py` (to be created), stdlib only, with this interface:

- `--baseline-ref REF` (required): the hook at that git ref, read with `git show REF:plugins/engineering-discipline/hooks/uv_enforce.py` into a temporary folder.
- `--hook PATH` (default: the working tree's hook): the candidate, loaded from the file; the harness calls its `verdict(command, cwd_has_uv, allow_env)`, the signature at `plugins/engineering-discipline/hooks/uv_enforce.py:274` `def verdict(command: str, cwd_has_uv: bool, allow_env: bool) -> str:`.
- `--bash PATH` (default: located with `shutil.which`; on Windows the `bash.exe` of Git for Windows, found from `shutil.which('git')`, and a WSL bash under `System32` is refused).
- A seeded, deterministic corpus that holds every blocked command bare, the research harness's heredoc families (delimiters, bodies, operator lines, wrappers, suffixes, terminator variants), and the family of one-line `$(...)` prefix lines; at least 1000 cases.
- For each case where the baseline blocks and the candidate allows, the command runs under bash with stub executables and stub functions on `PATH`; a case where a blocked program ran is a regression.
- Output: `cases: N`, `regressions: N`, then one line per regression. Exit 0 with no regression, 1 with any, 2 when it cannot judge (no usable bash, a refused bash, an unresolvable ref).

The research harness in the main checkout's ignored `docs/research/2026-10-08-uv-enforce-differential/`
is the source to port; nothing from it that names a local path or a user name enters the repository.
`evals/README.md` gets a short entry. A test beside the harness (found by `scripts/run_tests.py`,
`scripts/run_tests.py:30` `SEARCH_DIRS = ('plugins', 'evals', 'scripts', 'harness-kit')`) runs a small
corpus slice so the suite exercises it.

**CI.** A step in the kept `plugins` job of `.github/workflows/ci.yml` runs the harness against the
latest `engineering-discipline--v*` tag, with the checkout at `fetch-depth: 0` so the tag resolves. The
`gate` job's `needs` list sits inside the railform-owned block, so the step goes into a job already in it;
the block itself is not edited.

**Acceptance criterion:** `oracle_pr03_uv_enforce_diff.py` passes: the harness exits 0 with at least
1000 cases and `regressions: 0` on the working tree's hook against `engineering-discipline--v0.6.2`;
a seeded mutant that allows every `poetry` command exits 1 and names a poetry case; a missing bash and
an unresolvable ref each exit 2; `ci.yml` runs the harness outside the railform block, which is
byte-identical to the base; and the diff stays in scope with no private name. The repository gates stay
green.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR01 | §1 | yes (one plugin release) |
| PR02 | §2 | yes (one plugin release) |
| PR03 | §3 | yes |

## Definition of Done (this spec)

- Each PR's held-out oracle and the three repository gates are green under `convoy_gate`, run by a
  session other than the implementer.
- PR01 and PR02 are merged with the bare `gh pr merge` command, and each merge commit is tagged
  (`engineering-discipline--v0.6.3`, `experiment-discipline--v0.3.7`, annotated) right after its merge.
- Before merging PR01 or PR02, the build session checks that no other session is mid-task in work that
  loads these plugins (the owner's rule on releases); neither PR changes a hook.
- Generated / mirrored / snapshot artifacts downstream of touched surfaces: `templates/SCHEMA.md`
  (regenerated by `render.py --schema-md`, gated by the suite's sync test); `AGENTS.md` (regenerated by
  `scripts/gen_agents_md.py`, gated by `--check`; no description changes, so it should not move);
  `scripts/word_budget.json` (lowered only, never raised).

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
