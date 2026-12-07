# Pre-mortem pass — round 4 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-backlog-craft-disc.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.1 (fresh subagent, round 4; non-author, and not the round-3 certifier; re-gate plus SERIES pass)
- Spec-hash: a32c5168546790bc294e26ba140adf5a86856732a10aed765827b23b256106b9
- Note: the hash is of the spec this pass read (commit 8187a0a, the round-3 certification record), stamped before any round-4 edit; recording this pass changes only the certification section, which the hash excludes. The pass held no absolute machine path and no local account name, so no `~/` substitution was made, and it quotes no owner words. The text below is unchanged from the returned pass. Per its FM-33, this pass is recorded in one slot only: the Series review sub-block of the spec's certification section.

---
docs/specs/2026-12-06-backlog-craft-disc.premortem-r4.md
After the last fold this pass read, stamp `keel spec-hash <spec>` into this file's header before editing the spec.

# Pre-mortem, round 4 (re-gate and SERIES pass): backlog-2026-12-craft-disc

**What I read.** I read the directive file `templates/pre-mortem-prompt.md` (keel 0.25.1) and applied it. I read these in full:
- the current spec, including the certification block, the fold ledger and the Series review sub-block;
- the round-3 and round-2 passes, and the round-1 pass for its public-text content;
- `series.toml`, `prompts/pr01.md` and `prompts/pr02.md`;
- `oracles/common.py`, `oracle_pr01_engineering.py` and `oracle_pr02_experiment.py`.

I also read the base tree at `179981b` (the detached base worktree): scaffold.py, test_scaffold.py, check_uv_hygiene.py, uv_enforce.py, hooks.json, word_budget.json, railform.toml, CONTRIBUTING (Commits, Reviewing, Releasing), .gitattributes, .pre-commit-config.yaml, .githooks/pre-push, scripts/run_tests.py, check_gate_claims.py (header), measurement.yaml, render.py:975-1034, test_schema.py and test_render.py (their `__main__` blocks), and marketplace.json.

Outside the repository I read:
- the planning hand-back JSON (`plan:`), the build phase's common brief (`brief:`), and the risks of one sibling series' planning hand-back;
- the main clone's refs and the spec worktree's reflog (`clone:`);
- keel 0.25.1 `decompose_check.py` and `check_ready.py:660-740` (`keel:`);
- the local convoy source, `cli.py` and `gate_service.py` (`convoy:`; its pyproject says 0.18.1, while the base gate ran convoy 0.18.2);
- the local railform source, `release_check.py` (`railform:`).

I could not run git, so I did not record a SHA for the convoy or railform checkout.

**What changed since round 3.** The spec worktree's reflog ends at `8187a0a`, the round-3 certification record (clone: worktree logs/HEAD:6), and `fix/backlog-2026-12-craft-disc` points there. The round-3 folds went to places outside the hashed spec text:
- `series.toml` header lines 20-29;
- pr01.md:21-27 and pr01.md:51-56;
- pr02.md:30-33;
- `plan:release.how` and `plan:prs[].acceptance`;
- the FM-29 ledger row (spec:327), which sits inside the certification block.

This pass re-gates those folds.

**Lenses.** The header has no `Profile:` field, so no profile sheet applies. No vocabulary was pasted, so I raise no noun findings.

**Anchors.**
- A path with no prefix is relative to the repository root at `179981b`.
- `spec:` is the spec file.
- `series:` is the out-of-tree folder `craft-collection-series/backlog-2026-12-craft-disc/`.
- `plan:` and `brief:` are the planning hand-back JSON and the common build brief, both outside the repository.

## Resolution audit (round-3 findings, dated 2026-12-06, re-checked against the current text)

| Finding | Status | Current-text evidence |
|---|---|---|
| FM-25 | RESOLVED | series:series.toml:20-25; series:prompts/pr01.md:53-54; pr02.md:32-33. The brief's delivery role still rebases when main moves (brief:66). The header's "if one is forced, do not re-run the oracles" covers that path, and brief:66 re-runs the suite. clone:refs/remotes/origin/main is still `179981b`. |
| FM-26 | PARTIALLY-RESOLVED | `plan:release.how` now carries the ruleset, the detached-worktree tag and the FM-25/FM-27 rules. `plan:prs[].acceptance` defers to the spec and the prompts. The finding's evidence also named `plan:check_ready` and `plan:risks`, and both still say round 2 is pending; `plan:risks` item 1 says "The build phase must not start before that". `plan:premortem_folded` covers round 1 only, and `plan:spec_path` still says "committed locally as 18339f1". See FM-35. |
| FM-27 | RESOLVED | (a) and (b): pr01.md:51-53, pr02.md:30-32 and series.toml:26-28. brief:34-36 already points the gate at the CLI "as the series folder records". (c): series.toml:28-29, pr01.md:55-56 and plan:release.how. |
| FM-28 | PARTIALLY-RESOLVED | The prompt half is folded (pr01.md:21-27: the pin is the discriminator, and the run is in bash, never PowerShell). The spec half was deliberately not taken (spec:310). spec:172-174 and spec:216-218 still require "the old command at exit 0", and the spec is what the review role reads. See FM-30. |
| FM-29 | RESOLVED | spec:327 now reads "branch-protection premise superseded by FM-20 (ruleset read; round-3 FM-29)". No "unprotected" remains in the spec. |

The fold-ledger anchors I re-checked resolve: spec:162, 164, 172, 175, 177, 184, 200, 204, 251, 273, 277, 286 and 294. Within the spec text, the round-3 folds open nothing at BLOCKER or MAJOR. The new modes sit where the folds did not reach: the spec/prompt seam, the repo's test runner, the PR body, and the merge predicate.

## Findings

```yaml
- id: FM-31
  severity: MINOR
  evidence: >-
    plugins/engineering-discipline/skills/python-engineering/scripts/test_scaffold.py:55-62 runs only
    the functions listed by name under `if __name__ == '__main__':`. The suite runs each module as
    `python test_x.py` and needs only exit 0 plus an `ok:` line (scripts/run_tests.py:89-98). It has
    no guard for a `def test_*` that is never called. series:prompts/pr01.md:46 asks for "a test that
    render_ci emits the lock audit" without saying this. A new function left out of the list is red
    under pytest (the red-first step) but never runs in the suite or in CI.
    The held-out oracle (series:oracles/oracle_pr01_engineering.py:81-92) proves render_ci at gate
    time. Once the series ends, though, the repository's own regression guard for T357a in render_ci
    would be hollow. PR02 is not exposed: test_schema.py:171-173 and test_render.py:616-619 run every
    `test_` function through globals().
  smallest_fix: "pr01.md, Rules: 'test_scaffold.py runs only the functions listed under its __main__ block (test_scaffold.py:55-62): add the new test to that list and show it red with `python test_scaffold.py` run from its folder, not only under pytest.'"
  disconfirming_test: "After PR01: `python test_scaffold.py` with render_ci reverted to the base CI string. If it still prints `ok:`, the mode is confirmed."
  target_section: "series:prompts/pr01.md, Rules"
- id: FM-34
  severity: MINOR
  evidence: >-
    spec:271-276 holds the merge when another session is "working in a repository or task that loads
    engineering-discipline or experiment-discipline". engineering-discipline ships hooks that are
    "always on once the plugin is installed": PreToolUse on every Bash/PowerShell call and
    PostToolBatch (plugins/engineering-discipline/hooks/hooks.json:2, :4-37). So every live session
    with the plugin installed loads it, whatever its task. The backlog pass runs about nine sibling
    series at once (nine plan files beside plan:). brief:86-88 hands the merge to the supervising
    session.
    The narrow reading, "only a task that uses the plugin's skills", lets a session merge PR01 under
    live siblings, which is the act the owner's rule forbids. The broad reading makes the owner's go
    the expected path for PR01, not a fallback (round 3's cleared list called it a fallback), and the
    spec does not name that terminal state.
  smallest_fix: "DoD (or the series.toml header, which leaves the hash alone): 'engineering-discipline's hooks load in every session that has it installed, so for PR01 any other live session counts. The expected terminal state while siblings run is: PR green, merge awaiting the owner's go.'"
  disconfirming_test: "At merge time, ListAgents/list_sessions shows no other live session. The predicate then cannot fire and the mode is dead for that merge."
  target_section: "Definition of Done (or series:series.toml header)"
- id: FM-30
  severity: MINOR
  evidence: >-
    spec:172-174 ("the run shows `uv run pip-audit` exiting 0 while the new pair exits non-zero") and
    spec:216-218 ("with the old command at exit 0") contradict series:prompts/pr01.md:21-24, which
    accepts a non-zero old exit when the pin is absent from the old form's findings (the round-3 FM-28
    fold). pr01.md:51 ranks "this prompt and the spec" together over the brief, but not against each
    other. The review role reads "the spec section of the change and the diff" (brief:59-61), not the
    prompt. brief:22 tells every role to stop and hand back when the spec is wrong.
    If the ceiling fires on the run day (pip-audit's own environment carries an advisory), a valid
    record fails the spec's acceptance. The series then stalls. A false record does not ship.
  smallest_fix: "§1, spec:173-174 and :217: 'the old form's findings do not name that pin (its exit code is recorded; a non-zero exit from pip-audit's own environment is allowed), while the new pair exits non-zero and names it.' This moves the spec hash: re-stamp (B2) and re-pin series.toml spec_sha256, or accept the change knowingly."
  disconfirming_test: "On the run day, `uv run pip-audit` in a fresh scratch project that holds only the security group. Exit 0 means the contradiction cannot fire on this run."
  target_section: "§1 T357a; §1 Acceptance criterion"
- id: FM-35
  severity: MINOR
  evidence: >-
    This is the FM-26 class beyond the two fields that were folded. Four plan fields are still stale.
    plan:check_ready still says the next step is to dispatch round 2. plan:risks item 1 says "The spec
    is not Ready ... The build phase must not start before that [round 2]". plan:premortem_folded
    describes round 1 only. plan:spec_path says the spec is "committed locally as 18339f1"; it is at
    8187a0a (clone: worktree logs/HEAD:6).
    A supervising or build session that reads plan:risks either holds a certified series, or learns to
    discount the plan's risk list. The second also discounts items 2, 5 and 7, which are still live.
  smallest_fix: "plan JSON: replace check_ready, risks[1] and premortem_folded with 'see the spec's Pre-mortem certification block'; update spec_path to 8187a0a. This is outside the spec, so no hash moves."
  disconfirming_test: "Grep the build workflow for `check_ready`, `risks` and `premortem_folded`. If no dispatched prompt renders them, the mode is dead."
  consumed_input: "Hypothesis, not verified: whichever supervising or build prompt renders plan.risks or plan.check_ready. I did not read that consumer."
  target_section: "plan:check_ready, plan:risks, plan:premortem_folded, plan:spec_path (outside the spec)"
- id: FM-32
  severity: MINOR
  evidence: >-
    The only mechanical private-name search before publication is the one on PR01's scratch record
    (spec:177-180; series:prompts/pr01.md:28-30). It uses the five patterns of the series oracle
    (series:oracles/common.py:17-23).
    The delivery role writes both PR bodies from the recipe "how it was verified (with what ran and
    the result)" (brief:74-75). Each oracle check's `run` line in series:series.toml:111 and :120
    carries an absolute path under the user profile. CI applies only the attribution rule to the PR
    title and body (CONTRIBUTING.md:293-294). The repo's private-refs and pre-push egress hooks see
    commits and pushes, not a `gh pr create --body-file` body.
    A sibling series' planning hand-back records that the egress guard's private-name list is wider
    than a series oracle's list. The only guard on the bodies is therefore prose (brief:30-33).
  smallest_fix: "series.toml header (or DoD): 'Before `gh pr create` and before merge, search the whole title and body of both PRs, not only PR01's record, for common.py's PRIVATE patterns and for any absolute path. Name gate checks by check name and exit code, never by their `run` line.'"
  disconfirming_test: "Render the delivery role's body for PR02 from a real gate envelope, then grep it for a drive-letter path. No hit means the mode is dead for that body."
  consumed_input: "Hypothesis, not verified: the delivery role's body recipe (brief:74-75) consumes the gate output. I did not read convoy's envelope fields to confirm that it echoes each check's `run` string."
  target_section: "series:series.toml header; Definition of Done"
- id: FM-33
  severity: MINOR
  evidence: >-
    The spec's own rule (spec:350) says a series review must come from a reviewer that is neither the
    author nor the certifier, saved as `.series-premortem.md`. This pass is dispatched as round 4 and
    saved as `.premortem-r4.md`.
    keel's D1 compares the two Reviewer fields as whole strings (keel:src/keel/decompose_check.py:119-142;
    `_field` returns the whole value, keel:src/keel/check_ready.py:734-740). The certifier's value at
    spec:304 carries a long parenthetical. So D1 cannot catch one pass recorded in both slots, and
    only the caller enforces the stricter rule at spec:350.
    If this pass becomes the round-4 certification and also the series review, the gate passes and
    the spec's rule is broken.
  smallest_fix: "Caller: record this pass in exactly one slot. Either it is the round-4 certification, and a separate fresh series review is still owed; or it is the series review, so spec:350 and `Series artifact:` name `.premortem-r4.md` and the Reviewer and Verdict lines keep round 3."
  disconfirming_test: "Read the certification block after recording. One reviewer line naming round 4 in both the Reviewer and the Series reviewer field confirms the mode."
  target_section: "Pre-mortem certification, Series review"
```

```yaml
cleared:
  - "Base reality: clone:refs/remotes/origin/main is 179981beea7e8c32e6268d2e86d26bec8fee3053, equal to the pinned BASE (series:oracles/common.py:15). Neither PR branch exists yet. release/engineering-discipline-0.6.3 (aaa07ba) is local only, and origin has no such ref."
  - "Every §1/§2 anchor resolves on the base: python-engineering SKILL.md:356, references/security.md:16,19,22,29,115, references/project_templates.md:280, scripts/scaffold.py:156; data-engineering-discipline SKILL.md:116/:131/:141; scripts/word_budget.json:2-3; measurement.yaml:2,:19,:85; render.py:1003; templates/SCHEMA.md:31; validate.py:1102. The `uv run pip-audit` class appears in no other file of the tree."
  - "The scratch run is not blocked at act time: uv_enforce's _BLOCKED names no pip-audit or `uv export` form (plugins/engineering-discipline/hooks/uv_enforce.py:40-52)."
  - "railform identifies both release PRs: the title 'release: engineering-discipline 0.6.3' and the head branch release/experiment-discipline-0.3.7 each carry the version as the first version token, plus the name token (railform:src/railform/release_check.py:195-236). The tag goes on the merge commit (DoD), which tag-placement requires."
  - "The release commit needs no third file: .claude-plugin/marketplace.json carries no version field."
  - "SCHEMA.md line endings cannot false-red: *.md is eol=lf (.gitattributes:5), the sync test reads with universal newlines (plugins/experiment-discipline/skills/experiment-rigor/scripts/test_schema.py:116), and the oracle normalizes CRLF (series:oracles/oracle_pr02_experiment.py:40)."
  - "`--phase` exists in the convoy CLI and runs the unscoped checks plus the scoped ones (convoy:src/convoy/interface/cli.py:383-393). `convoy gate` does not read the spec pin, which matches the series.toml:34-37 note."
  - "check_uv_hygiene flags a root requirements*.txt only beside uv.lock (scripts/check_uv_hygiene.py:73-78), so the out-of-root export target satisfies it."
  - "Public text: the spec and the r1, r2 and r3 artifacts carry no machine path, no local account name and no quoted owner words. The only pattern hit is the public repository slug at spec:284. Context reports decisions in indirect speech (spec:12-30)."
  - "No step touches another repository. Owner acts sit behind fallbacks: the session listing (see FM-34 on how often it fires), a ruleset requiring review, a refused detached-HEAD tag, and the renumbering of the other session's branch. No acceptance criterion needs an owner act."
```

## Prose

**Re-gate verdict.** FM-25, FM-27 and FM-29 are resolved. FM-26 and FM-28 are partially resolved: each fold reached the files it named but not the rest of its class. The plan has four more stale fields (FM-35). The spec still states the exit-code shape that the prompt relaxed (FM-30). No round-3 fold opens a BLOCKER or MAJOR.

**Most likely failure: a hollow regression test (FM-31).** test_scaffold.py runs a hand-written list, and the repo runner cannot see a test function that is never called. The oracle proves render_ci only while the series lives. One line in pr01.md closes it.

**Owner act on the critical path (FM-34).** engineering-discipline's hooks load in every session that has it installed. During a pass with about nine parallel series, PR01's merge almost certainly waits for the owner. The spec's fail-safe ("or the listing cannot tell, the merge waits") is correct, but its predicate invites a narrow reading. The expected terminal state should be named.

**Acceptance that could fail to reproduce (FM-30).** The prompt now discriminates on the pin. The spec, which the review role reads and treats as the judge, still demands exit 0 from the old form. On a run day when the ceiling fires, the series stalls.

**Publication (FM-32).** Only PR01's scratch record is searched before it is published. Both PR bodies are written from a recipe that asks for "what ran". The `run` lines in series.toml carry absolute profile paths, and no gate reads the body for paths.

**SERIES checklist.**
- Base reality: origin/main is still `179981b`, both branches are cut from it, and every consumed file and symbol is present.
- Gate interactions: the phases are scoped correctly. The pinned-base and rebase hazard is closed by the header. PR01 and PR02 share only `scripts/word_budget.json` in scope, and sibling series lower other lines of it, so the edits do not overlap.
- Prompt drift: spec against pr01.md on the exit-code shape (FM-30), and the plan's stale fields (FM-35).
- Decomposition: every headline property is built by PR01 or PR02.
  - The T357a reproduction is a real-process run, carried in the hand-back.
  - The T86w heading retitle is mandated by §2 and pr02.md:17, but no oracle asserts it (the oracle reads the `### Threat coverage` prefix only). The review role is the only check. This is advisory, not a mode.

**Verdict reasoning.** Under the rising bar, none of the six findings plausibly corrupts the decision the spec gates.
- FM-30 and FM-34 can stall the series. Each has a fail-safe default.
- FM-31 weakens a guard that matters after the series ends. The in-series oracle still proves the property.
- FM-32 has a prose guard in the brief.
- FM-33 and FM-35 are record hygiene.

So this is CERTIFY with advisories. Fold FM-31, FM-32, FM-34 (header form) and FM-35 outside the hash. FM-30 and FM-34 in DoD form move the hash: re-stamp it, or accept the change knowingly. FM-33 is the caller's recording choice. CONDITIONAL-CERTIFY would need a named Operator under keel B1, which would turn advisories into an owner act.

Unverified-offline items:
1. FM-30's exit-code ceiling on the run day: not executed.
2. FM-31's hollow test: inferred from source (test_scaffold.py:55-62, run_tests.py:89-98), not executed.
3. The base FAIL counts (24 and 6): not re-run by this pass.
4. render_ci's emitted workflow on a GitHub Actions runner: never run on the real target.
5. That the spec text is byte-identical to `8187a0a` (no `keel spec-hash` run): inferred from the reflog and the unchanged certification text.

Unverified-offline: 5
PREMORTEM-VERDICT: CERTIFIED pre-mortem-review@0.25.1
