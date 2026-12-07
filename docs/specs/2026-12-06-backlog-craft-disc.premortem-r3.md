# Pre-mortem pass — round 3 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-backlog-craft-disc.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.1 (fresh subagent, non-author; re-gate plus SERIES pass)
- Spec-hash: a32c5168546790bc294e26ba140adf5a86856732a10aed765827b23b256106b9
- Note: the hash is of the spec this pass read (commit 3eb61cb, the round-2 folds), stamped before any round-3 edit; recording the certification changes only the certification section, which the hash excludes. The pass held no absolute machine path, so no `~/` substitution was made. One change from the returned text: in FM-25's evidence the first PRIVATE pattern of the series oracle, which is the local account name, is written as `<local account name>` instead of the literal, because this repository is public.

---
docs/specs/2026-12-06-backlog-craft-disc.premortem-r3.md
After the last fold this pass read, stamp `keel spec-hash <spec>` into this file's header before editing the spec.

# Pre-mortem, round 3 (re-gate and SERIES pass): backlog-2026-12-craft-disc

**What I read.** I read the directive file `templates/pre-mortem-prompt.md` (keel 0.25.1) and applied it. I read these in full:
- the current spec, including the fold ledger and the certification block;
- the round-2 pass (`.premortem-r2.md`);
- `series.toml`, `prompts/pr01.md` and `prompts/pr02.md`;
- `oracles/common.py`, `oracle_pr01_engineering.py` and `oracle_pr02_experiment.py`.

I also read the base tree at `179981b` (the detached base worktree): CONTRIBUTING, ci.yml, railform.toml, scaffold.py, check_uv_hygiene.py, word_budget.json, test_release_docs_agree.py, measurement.yaml, render.py and SCHEMA.md.

Outside the repository I read three things:
- the planning hand-back JSON;
- the build phase's common brief;
- the local source of convoy (core/gate.py, interface/cli.py) and of railform (changelog_gate.py). I did not record the commit of either local checkout. CI pins railform at `3e6f27f` (`.github/workflows/ci.yml:54`).

**Lenses.** The spec header has no `Profile:` field, so no profile sheet applies. No vocabulary was pasted, so I raise no noun findings.

**Anchors.**
- A path with no prefix is relative to the repository root, at `179981b`.
- `series:` is the out-of-tree series folder.
- `plan:` is the planning hand-back JSON (`plan-craft-disc.json`, kept outside the repository).
- `brief:` is the build phase's common brief (outside the repository).
- `convoy:` and `railform:` are the local source checkouts of those tools.

## Resolution audit (round-2 findings, dated 2026-12-06, re-checked against the current text)

| Finding | Status | Current-text evidence |
|---|---|---|
| FM-7 (partially resolved in round 2) | RESOLVED by the FM-20 fold | spec:277-283. The FM-7 fold-ledger row still states the superseded premise (FM-29). |
| FM-16 | RESOLVED | spec:50-55; series:series.toml:15-19 |
| FM-17 | RESOLVED | spec:52-53, 268-270; series:series.toml:17-18. `--phase` runs the unscoped checks plus the ones scoped to that phase (convoy:src/convoy/core/gate.py:155-160; convoy:src/convoy/interface/cli.py:383-392). |
| FM-18 | RESOLVED, with a floor caveat (FM-28) | spec:170-174, 216-218; series:prompts/pr01.md:18-21 |
| FM-19 | RESOLVED for the redaction. The handoff to the PR body is not assigned to any role (FM-27). | spec:177-180; series:prompts/pr01.md:23-26, 44-45 |
| FM-20 | RESOLVED | spec:277-283 (ruleset read, waits for `gate`, no `--admin`, the owner is asked if a review is required) |
| FM-21 | RESOLVED | series:oracles/oracle_pr01_engineering.py:71-75. Traced by reading: it flags `> requirements.txt`, `-o "requirements.txt"` and `-o ./requirements-x.txt`, and does not flag `-o "$RUNNER_TEMP/requirements.txt"`. |
| FM-22 | RESOLVED | series:oracles/common.py:29 `^[^\w\n]*Generated with` (re.I, re.M); series:prompts/pr02.md:26-27 |
| FM-23 | RESOLVED in bash; a PowerShell caveat remains (FM-28) | spec:175-176; series:prompts/pr01.md:21-23 |
| FM-24 | RESOLVED | spec:286-293 |

Each fold-ledger anchor resolves on the current spec to the quoted text: lines 50, 53, 81, 85, 86, 93, 96, 99, 162, 164, 171, 172, 175, 177, 184, 200, 204, 228, 251, 273, 277, 286 and 294. The round-2 folds open no new problem inside the spec text. The new findings sit where the folds did not reach: the planning JSON, the common brief, and the interaction between the pinned oracle base and a rebase.

## Findings

```yaml
- id: FM-25
  severity: MINOR
  evidence: >-
    The oracles judge the fixed range 179981b..HEAD (series:oracles/common.py:15, 66, 78, 84-87, 119-125).
    The repository lands pull requests as merge commits (CONTRIBUTING.md:298-300). Each merge commit
    message on main reads "Merge pull request #N from <owner-login>/<branch>", and the first PRIVATE
    pattern (series:oracles/common.py:18, '<local account name>', case-insensitive) matches that login.
    brief: the delivery role's step 1 rebases the branch onto origin/main whenever main has moved.
    Sibling series of the same pass, and PR01 itself, move main the same day.
    Effect: any gate re-run after a rebase or a branch update is red by construction. The commit-message
    scan hits the merge messages. For PR02 rebased past PR01, the scope check also fails on
    plugins/engineering-discipline/ (series:oracles/oracle_pr02_experiment.py:47), and so does the
    release-commit check, on PR01's `release:` commit (common.py:115-125).
    The default path re-runs only the suite after a rebase (brief), so this bites only on a fix after
    review on a rebased branch, or a pre-merge re-gate. The result is a false red that stops the series,
    not a bad release.
  smallest_fix: "series.toml header and pr01.md/pr02.md, one line each: 'The convoy gate verdict is taken on the branch as cut from 179981b. Do not rebase or update a PR branch onto a moved main: a --merge merge needs neither unless the ruleset requires an up-to-date branch. If one is forced, do not re-run the oracles; the repository gates and CI `gate` judge the rebased head.'"
  disconfirming_test: "`git log --format=%B 179981b..origin/main` in the main clone: any line matching the PRIVATE patterns confirms that a rebased branch fails the commit-message scan. An empty range (main has not moved) defers the mode."
  consumed_input: "The oracles consume `git log --format=%B BASE..HEAD`, `git diff --name-only BASE..HEAD` and `git log --format='%H %s' BASE..HEAD` of the workspace (series:oracles/common.py:66, 84, 119), with BASE fixed at common.py:15."
  target_section: "series:series.toml header; series:prompts/pr01.md and pr02.md, Rules"
- id: FM-26
  severity: MINOR
  evidence: >-
    The planning hand-back JSON was not refreshed after the round-2 folds.
    plan:release.how still reads "main has no branch protection (gh api returned 404 ...)" and
    "Then check out main at the merge commit and run `claude plugin tag plugins/<p> --push`". That is
    the FM-20 premise and the FM-24 hazard that spec:277-293 now forbid.
    plan:prs[PR01].acceptance asks only for "one scratch uv project run ... with the exit codes". It
    lacks the reproduction from FM-18 and the redaction from FM-19 (spec:170-180, 216-218).
    plan:prs[PR02].acceptance cites the superseded word-boundary attribution pattern (FM-12), not the
    badge-line pattern (series:oracles/common.py:29).
    plan:check_ready and plan:risks still say round 2 is pending.
    The task that dispatched this pass reads the plan from disk. If the release step's prompt is
    rendered from release.how, the shared clone's main is moved under other sessions: FM-24 undone.
  smallest_fix: "plan JSON: replace release.how and prs[].acceptance with the folded text, or with 'see spec DoD (spec:266-300)' and 'see spec §1/§2 Acceptance'. This is outside the spec, so the spec hash does not move."
  disconfirming_test: "Grep the build/release workflow for `release.how` and `acceptance`. If neither field reaches any build, gate, review or delivery prompt, the mode is dead."
  consumed_input: "Hypothesis, not verified: whichever build or release prompt the workflow renders from plan.release.how and plan.prs[].acceptance. I could not read that consumer."
  target_section: "plan:release.how; plan:prs[].acceptance (outside the spec)"
- id: FM-27
  severity: MINOR
  evidence: >-
    The common brief drifts from the series contract in three places, and both the brief and the PR
    prompts call themselves the whole task.
    (a) The implementation role adds the CHANGELOG entry under `[Unreleased]`. The PR prompts cut
    `## [0.6.3] - <today>` and `## [0.3.7] - <today>` in the release commit
    (series:prompts/pr01.md:37-40, pr02.md:20-23). An `[Unreleased]` heading left on top is invisible
    to the oracle's dated-heading regex (series:oracles/common.py:99). The repository's top-heading
    check is the weaker guard.
    (b) The gate role names the MCP `convoy_gate`. The spec records that the MCP call was aborted after
    1800 s and mandates the CLI with `--phase` (spec:50-53, 71-76, 268-270). An unphased run blocks
    on the other PR's oracle.
    (c) The delivery role's PR-body recipe does not mention PR01's redacted scratch-run record. The
    spec makes that record part of PR01's acceptance (spec:216-218), and no gate reads the PR body
    for it, so it can be dropped silently.
  smallest_fix: "pr01.md and pr02.md, one line: 'Where the common brief differs, this prompt and the spec win: no [Unreleased] heading; gate with the convoy CLI and --phase prNN.' Spec DoD (or the merge checklist): 'PR01 merges only once its body carries the redacted scratch-run record.'"
  disconfirming_test: "Read the prompts the build workflow actually dispatches for the gate and delivery roles. If they already carry the CLI, --phase and the record handoff, the mode is dead."
  target_section: "series:prompts/pr01.md, pr02.md; Definition of Done"
- id: FM-28
  severity: MINOR
  evidence: >-
    The reproduction requires 'old command at exit 0, new pair non-zero' (spec:172-174, 216-218;
    series:prompts/pr01.md:19-21). The old `uv run pip-audit` audits the installed environment, which
    holds pip-audit and its dependencies, pip included. In the scaffold, the security group sits in the
    default dev group (plugins/engineering-discipline/skills/python-engineering/scripts/scaffold.py:61-69).
    If any of those has an open advisory on the run day, both commands exit non-zero. The new pair
    still works, but the record cannot take the required shape: the predicted discriminator hits its
    ceiling. A related gap: the FM-23 fix sets RUNNER_TEMP, but in PowerShell `$RUNNER_TEMP` expands
    a PowerShell variable, not the environment variable, so a verbatim run still targets a filesystem
    root unless it runs in bash.
  smallest_fix: "§1 and pr01.md: 'The discriminator is the extra's pin: absent from the old command's findings and named by the new pair. Record exit codes, but do not require 0 for the old form. Run render_ci's lines in bash (the Bash tool).'"
  disconfirming_test: "On the run day, `uv run pip-audit` in a fresh scratch project with only the security group: a non-zero exit confirms the ceiling."
  target_section: "§1 T357a; series:prompts/pr01.md step 1"
- id: FM-29
  severity: MINOR
  evidence: "The FM-7 fold-ledger row still says 'main unprotected (read 2026-12-06)' (spec:324). The FM-20 fold replaced that premise with the ruleset read (spec:277-283), so the ledger now contradicts the DoD."
  smallest_fix: "Fold ledger, FM-7 row: replace 'main unprotected (read 2026-12-06)' with 'branch-protection premise superseded by FM-20 (ruleset read)'."
  disconfirming_test: "Grep the spec for 'unprotected': a hit outside a superseded note confirms the mode."
  target_section: "Pre-mortem certification, Fold ledger"
```

```yaml
cleared:
  - "No other repository is touched. PR scope is plugins/engineering-discipline/ plus scripts/word_budget.json (series:oracles/oracle_pr01_engineering.py:116; it also admits scripts/test_release_docs_agree.py, which no section edits, a harmless widening) and plugins/experiment-discipline/ (series:oracles/oracle_pr02_experiment.py:47). railform, convoy and keel are only read. T430a, which spans other plugins' hooks, stays out (spec:101-103)."
  - "Owner acts are fallbacks, not acceptance steps: an owner go when the session listing is unclear (spec:271-276), a ruleset that requires a review (spec:281-283), a refused detached-HEAD tag (spec:290-291), and the renumbering of the other session's 0.6.3 branch (spec:204-206). No acceptance criterion needs an owner act."
  - "The railform changelog gate works over the whole range: a fix commit with no CHANGELOG line passes when the range records something in that CHANGELOG (railform:src/railform/changelog_gate.py:7-20, 368-388). The FM-1 split (release commit = plugin.json + CHANGELOG.md only) does not trip it."
  - "check_uv_hygiene flags a root requirements*.txt only beside uv.lock (scripts/check_uv_hygiene.py:73-78). The FM-2 premise holds."
  - "The word baselines in the oracle match the register (scripts/word_budget.json:2-3 against series:oracles/oracle_pr01_engineering.py:104-105). Non-negotiable 3 runs from SKILL.md:116 to :141, so the oracle's `### 3.`..`### 4.` window covers the emitter bullet at :131 (plugins/engineering-discipline/skills/data-engineering-discipline/SKILL.md)."
  - "T270a: `results` is optional at every tier (plugins/experiment-discipline/skills/experiment-rigor/templates/SCHEMA.md:22). The header passages to reconcile are measurement.yaml:1-2 and :16-22."
  - "T86w: the retitle has no other referents. 'Q1, closed' appears only at scripts/render.py:1003 and templates/SCHEMA.md:31. experiment-rigor SKILL.md:112 already says 'core threat in the closed enum'. The oracle's section window stops at the next `### ` (series:oracles/oracle_pr02_experiment.py:34-36), and the next heading generated is 'Threat status' (render.py:1004)."
  - "test_release_docs_agree passes on a bump that edits no README: it requires only manifest == CHANGELOG top dated heading (scripts/test_release_docs_agree.py:167-172)."
  - "Public text: the spec, r1 and r2 hold no machine path or private-repository name. The only pattern hits are `fix:/docs:` (false positives) and the public repository slug at spec:284, which plugin.json:10 already ships. Context reports the owner's decisions in indirect speech, not quotes (spec:12, 21-30)."
```

## Prose

**Re-gate verdict on the round-2 folds.** All nine round-2 findings are resolved in the spec, the prompts and the oracles, and so is round 1's FM-7. Each fold-ledger anchor resolves. Within the spec, the folds open nothing new at BLOCKER or MAJOR. What they missed is their class outside the spec.

**Most likely failure: the folds stopped at the spec.** The planning JSON still carries the pre-FM-20 premise ("no branch protection") and the pre-FM-24 tagging step ("check out main at the merge commit"). It also has the pre-FM-18/19 PR01 acceptance and the pre-FM-22 attribution note (FM-26). The common brief tells the gate role to use the MCP call the spec abandoned, and tells the implementer to write `[Unreleased]` (FM-27). I could not see whether any dispatched prompt is rendered from those fields, so FM-26 is a hypothesis with a cheap disconfirming test, not a must-fix. Each fix lands outside the spec's hashed text.

**Pinned base against a moving main (FM-25).** The oracles judge `179981b..HEAD` and scan commit messages for a pattern that matches the GitHub merge-commit message. Any rebase or branch update before a re-gate is therefore a false red. The default role order re-runs only the suite after a rebase, so this is a stall risk, not a shipping risk.

**Acceptance that could fail to reproduce (FM-28).** FM-18's reproduction is the right test. Its exit-code form can hit a ceiling when the audit tool's own environment carries an advisory. Discriminating on the pin name keeps the test valid.

**SERIES checklist.**
- Base reality: `179981b` holds every file and symbol both PRs consume (cleared list). Both branches are cut from it, not from the stale local main (spec:50-52).
- Gate interactions: the phases are scoped correctly (FM-17 resolved). The oracles' pinned base interacts with rebases (FM-25).
- Prompt drift: the brief and the plan drift from the prompts and the spec (FM-26, FM-27).
- Decomposition: PR01 and PR02 build every promised property. The docs(specs) PR is a DoD step, outside series.toml by design. The scratch record's route to the PR body has no owning role (FM-27c).

**Verdict reasoning.** Under the rising bar, none of the five findings plausibly corrupts the decision the spec gates.
- FM-25 and FM-28 can only stall the series.
- FM-26's coupling is unverified.
- FM-27 is overridden by the more specific PR prompts and the spec.
- FM-29 is cosmetic.

So this pass is CERTIFY with advisories, not another round. I did not choose CONDITIONAL-CERTIFY: no remaining finding is a blocking condition. That verdict would also need a named Operator, the owner, under keel B1 (keel check_ready.py:2710; definition-of-ready.md:72). That would turn advisories into an owner act. Fold FM-25 to FM-28 into the prompts, `series.toml` and the plan JSON before the build starts. None of those edits moves the spec hash. Folding FM-29, or any spec line of FM-27 or FM-28, moves the hash, so `check-ready` will report B2. Re-stamp the hash or accept the change knowingly.

Unverified-offline items:
1. FM-25's post-rebase red: inferred from oracle source, not executed.
2. Whether the ruleset requires an up-to-date branch: not read (no `gh`).
3. The FM-21 and FM-22 regexes: traced by reading, not executed.
4. render_ci's emitted workflow on GitHub Actions: never run on the real target.
5. The base FAIL counts (24 and 6): not re-run by this pass.
6. FM-28's exit-code ceiling: not executed.

Unverified-offline: 6
PREMORTEM-VERDICT: CERTIFIED pre-mortem-review@0.25.1
