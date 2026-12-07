# Pre-mortem pass — round 2 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-backlog-craft-disc.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.1 (fresh subagent, non-author; re-gate plus SERIES pass)
- Spec-hash: 5b5db4518e5ba564b6046f278265fc83454b6aa3f426602cd008d2a960c9b0b2
- Note: the hash is of the folded spec this pass read (commit 18339f1), stamped before any round-2 fold; the folds of this round follow it. The pass held no absolute machine path, so no `~/` substitution was made.

---
docs/specs/2026-12-06-backlog-craft-disc.premortem-r2.md
After the last fold this pass read, stamp `keel spec-hash <spec>` into this file's header before editing the spec.

# Pre-mortem, round 2 (re-gate + SERIES pass): backlog-2026-12-craft-disc

**What I read.** The folded spec (fold ledger and certification block included), the round-1 pass (`.premortem.md`), the series folder (`series.toml`, `prompts/pr01.md` and `pr02.md`, `oracles/common.py`, `oracle_pr01_engineering.py`, `oracle_pr02_experiment.py`), the base tree at `179981b` (the detached base worktree), the refs and reflog of the main clone, and the convoy 0.18.2 driver source.

**Lenses.** The header has no `Profile:` field, so no profile sheet applies. No vocabulary was pasted, so I raise no noun findings.

**Anchors.**
- Paths without a prefix are relative to the repo root.
- `series:` means the out-of-tree series folder `craft-collection-series/backlog-2026-12-craft-disc/`.
- `convoy:` means the installed convoy 0.18.2 package root.
- `clone:` means the main clone's `.git/` directory.

## Resolution audit (round-1 findings)

| Finding | Status | Current-text evidence |
|---|---|---|
| FM-1 | RESOLVED | spec §1 Release (lines 180-181) and §2 Release (230-231); series:prompts/pr01.md:28-33 and pr02.md:20-23; series:oracles/common.py:104-122 (the regex matches railform's subject shape) |
| FM-2 | RESOLVED, with a verifier blind spot (FM-21) | spec:151-155; series:prompts/pr01.md:12-15; series:oracles/oracle_pr01_engineering.py:70-73. The count of 16 T357a FAIL lines is confirmed: security.md:19 is the only `requirements*.txt` in python-engineering. |
| FM-3 | RESOLVED | spec:149-151; series:oracles/oracle_pr01_engineering.py:83-84 |
| FM-4 | RESOLVED | spec:161-164; series:prompts/pr01.md:20-22 |
| FM-5, FM-6 | RESOLVED by withdrawal | Non-goals at spec:79-87 states it with its reason, so the narrowing is not silent. series.toml has no PR03 entry or check. |
| FM-7 | PARTIALLY-RESOLVED | The session check and the tag pusher are named (spec:249-260). The "main has no branch protection" premise is not proven; see FM-20. |
| FM-8 | RESOLVED | spec:183-188 |
| FM-9 to FM-11 | RESOLVED (moot; carried with the withdrawal) | spec:86-87 |
| FM-12 | RESOLVED for the instance, open for the class | series:oracles/common.py:26; see FM-22 |
| FM-13 | RESOLVED | spec:207-212, 225; series:prompts/pr02.md:12-18. No anchor link to the old heading exists in the plugin (grep for `q1-closed` and `Q1, closed`). |
| FM-14 | RESOLVED | series:series.toml:13-14 |
| FM-15 | RESOLVED | spec:255-263 |

## Findings

```yaml
- id: FM-16
  severity: MAJOR
  evidence: >-
    series:series.toml:20-22 sets base = "main" and integration = "main". The header never says how the
    series is driven. In convoy, `convoy run` runs `git checkout <base>` and then `git checkout -b
    <integration>` (convoy:src/convoy/interface/drivers/headless.py:374-375; interface/git.py:92). With
    both set to main, that fails ("branch main already exists"). `git checkout main` succeeds only in
    the main clone, which has main checked out (clone:HEAD). There, local main is 7d27178 (clone:refs/heads/main;
    reflog last fast-forward about 2026-11-01, clone:logs/refs/heads/main:24), not 179981b
    (clone:refs/remotes/origin/main). A `--fresh` retry runs `git reset --hard` and `git clean -fd` in
    that workspace before trying to delete the checked-out main
    (convoy:src/convoy/interface/run_service.py:304-308; interface/git.py:110-147). That is the shared
    main clone. convoy also builds every PR off the accumulated integration branch
    (headless.py:378-397). PR02 would then carry PR01's commits, and PR02's oracle diffs
    `179981b..HEAD` (series:oracles/common.py:63,75,116). So PR02 is red by construction: PR01's
    `release: engineering-discipline 0.6.3` commit is an out-of-set release commit, and
    plugins/engineering-discipline/ is out of scope. The sibling series of the same pass (craft-hp,
    craft-sw) set base to their own fix branch and integration to a separate branch.
  smallest_fix: >-
    series.toml header and spec "Gate commands": "Not driven by `convoy run`. Each PR is built by an
    agent on its own branch cut from 179981b (never from local main, which is stale), in its own worktree,
    and judged with `convoy gate <series.toml> --workspace <that worktree> --phase prNN`. [branches] is
    not enforced."
  blast_radius: "The series header and spec text only. Nothing shared changes."
  disconfirming_test: "`git -C <main clone> merge-base --is-ancestor main 179981b && git rev-parse main`: if main resolves to 179981b, the stale-base half is refuted. Grep the build plan for `convoy run`: if it is absent, the accumulation half is moot."
  consumed_input: "convoy run_series reads series.branches.base and series.branches.integration (headless.py:374-375). The oracles consume `git diff 179981b..HEAD` and `git log 179981b..HEAD` of the workspace."
  target_section: "Gate commands; series:series.toml header"
- id: FM-18
  severity: MAJOR
  evidence: >-
    T357a's defect is that the environment audit misses packages in extras and groups that are not
    installed (spec:134-136). The only real-process acceptance is "runs the pair once on a scratch uv
    project" (spec:157-160; series:prompts/pr01.md:17-20). It needs no vulnerable pin outside the
    installed set, so the expected record is exit 0 and "No known vulnerabilities". An export emptied
    by a wrong flag gives the same record: pip-audit on an empty file exits 0. The oracle checks only
    spellings (series:oracles/oracle_pr01_engineering.py:53-67). Nothing in the series shows the new
    pair catches what `uv run pip-audit` misses.
  smallest_fix: >-
    §1 and pr01.md: the scratch project carries one known-vulnerable pin in an optional extra that
    `uv sync` does not install. The record shows `uv run pip-audit` exiting 0 and the new pair exiting
    non-zero and naming that pin.
  disconfirming_test: "Run the pair on a scratch project that has only default dependencies. If it exits 0 exactly as the old command does, the run cannot tell them apart and the mode is confirmed."
  target_section: "§1 T357a; series:prompts/pr01.md step 1"
- id: FM-19
  severity: MAJOR
  evidence: >-
    The scratch-run record goes "in the PR body" (spec:160, 196-197; series:prompts/pr01.md:19-20), but
    the same prompt says "Do not push or open the PR" (series:prompts/pr01.md:37-38). The record has no
    carrier from the implementer to whoever opens the PR. No redaction rule covers it either. The scratch folder
    on this Windows laptop sits under the user profile. uv prints the interpreter path, and the commands
    carry the scratch path (`-o <tmp>/...`, `check_uv_hygiene.py <scratch>`). The no-local-paths rule
    covers only "committed lines" (pr01.md:36). The oracles read only the diff and commit messages
    (series:oracles/common.py:69-84), and CI checks the PR body only for attribution
    (CONTRIBUTING.md:293-294). A machine path or user name would be published to the public repository.
  smallest_fix: >-
    pr01.md and §1: the implementer returns the record in its hand-back, with every path written as
    `<scratch>` or `<tmp>`. The build session pastes it into the PR body only after a search for
    series:oracles/common.py's PRIVATE patterns finds nothing.
  disconfirming_test: "Do the scratch run in the system temp folder and search its transcript for the user profile path. Any hit confirms the leak."
  target_section: "§1 T357a; §1 Acceptance criterion; series:prompts/pr01.md"
- id: FM-20
  severity: MAJOR
  evidence: >-
    The DoD merges right after the convoy gate (spec:255-257), on the premise "main has no branch
    protection ... so no approving review is required", which was read from the classic protection
    endpoint (404). That endpoint does not report repository rulesets. CONTRIBUTING.md:272-273 says
    "Direct pushes to main are blocked — all changes land via pull request with the `gate` check
    passing". CI's `gate` needs the railform job (.github/workflows/ci.yml:53-68), which runs checks the
    convoy gate does not: pre-commit on all files, the commit lane, and the PR title and body
    attribution rule. Two outcomes are possible. (a) No ruleset: `gh pr merge` succeeds while CI is
    pending or red, and the release installs through autoUpdate unverified by CI. (b) A ruleset: the
    merge is refused, or needs a review or bypass that only the owner can give, which the spec does
    not plan for.
  smallest_fix: >-
    DoD: before each merge, `gh pr checks <N> --watch` shows `gate` passing. Read
    `gh api repos/<owner>/<repo>/rules/branches/main` (rulesets), not only the classic endpoint. Never use
    `--admin`. If a rule requires a review, the merge waits and the hand-back asks the owner.
  disconfirming_test: "`gh api repos/<owner>/<repo>/rules/branches/main` returns []. That refutes (b); (a) stands unless the DoD waits for CI."
  target_section: "Definition of Done"
- id: FM-17
  severity: MINOR
  evidence: "The only recorded gate command is `convoy gate <series.toml> --workspace <...> --json` (spec:64). Without `--phase`, it runs every check (convoy:src/convoy/interface/cli.py:383-392), so the 6-check base gate ran all oracles. A PR01 worktree gated that way is blocked by oracle-pr02, and the reverse holds too. series.toml:94,103 scopes the oracles by phase."
  smallest_fix: "DoD and Gate commands: per PR, `convoy gate <series.toml> --workspace <pr worktree> --phase pr01` (or `pr02`)."
  disconfirming_test: "Gate a PR01-complete worktree without --phase. If the outcome is blocked with only oracle-pr02 red, the mode is confirmed."
  target_section: "Definition of Done; Gate commands"
- id: FM-21
  severity: MINOR
  evidence: "series:oracles/oracle_pr01_engineering.py:72 detects a root `requirements*.txt` only after `-o`/`--output-file` or `-r`. It misses the most common uv idiom, `uv export ... > requirements.txt`, and quoted targets (`-o \"requirements.txt\"`). The oracle's check (2) therefore claims more than it tests (verifier blind spot)."
  smallest_fix: "Oracle: also flag `>\\s*[\"']?(\\./)?requirements[^/\\s\"']*\\.txt` and quoted -o/-r targets. Re-run on the base: the count stays at 24."
  disconfirming_test: "`re.search(<line-72 pattern>, 'uv export --frozen > requirements.txt')` returns None."
  target_section: "series:oracles/oracle_pr01_engineering.py"
- id: FM-22
  severity: MINOR
  evidence: "series:oracles/common.py:26 `\\bGenerated with` with re.I over the whole message body still matches 'SCHEMA.md generated with render.py' (the word boundary sits before 'generated'). That is the natural PR02 wording, a class sibling of FM-12. The repo hook targets a badge line (CONTRIBUTING.md:289-291), so the oracle is stricter than the gate it mirrors."
  smallest_fix: "common.py: `re.compile(r'^\\s*Generated with', re.I | re.M)`, matching the badge-line shape. Alternatively, pr02.md tells the implementer not to write 'generated with' in a commit message."
  disconfirming_test: "`re.search(r'\\bGenerated with', 'docs: SCHEMA.md generated with render.py', re.I)` matches."
  target_section: "series:oracles/common.py; series:prompts/pr02.md"
- id: FM-23
  severity: MINOR
  evidence: "The scratch run executes render_ci's audit lines verbatim (spec:158-159). Those lines will name `$RUNNER_TEMP` (spec:152), which is unset on the laptop. In Git Bash or PowerShell, the export target collapses to `/requirements.txt` (a filesystem or Git-install root), which either fails or writes outside the scratch folder. The run then improvises, so it no longer executes the CI lines."
  smallest_fix: "§1 and pr01.md: run the lines verbatim with RUNNER_TEMP set to a fresh temp dir."
  disconfirming_test: "`echo \"[$RUNNER_TEMP]\"` in the build shell prints `[]`."
  target_section: "§1 T357a; series:prompts/pr01.md step 1"
- id: FM-24
  severity: MINOR
  evidence: "The DoD says to check out `main` at the merge commit and run `claude plugin tag` (spec:258-260). main is checked out in the shared main clone (clone:HEAD), so no other worktree can check it out. Fast-forwarding the main clone moves the HEAD that other sessions work from."
  smallest_fix: "DoD: tag from a throwaway `git worktree add --detach <tmp> <merge-sha>`. First confirm that `claude plugin tag` tags a detached HEAD. If it does not, fast-forward the main clone's main only when its tree is clean."
  disconfirming_test: "`git worktree add <tmp> main` from the spec worktree fails with 'already checked out'."
  target_section: "Definition of Done"
```

```yaml
cleared:
  - "No other repository is touched. The PR scopes are plugins/engineering-discipline/ plus scripts/word_budget.json (series:oracles/oracle_pr01_engineering.py:110) and plugins/experiment-discipline/ (series:oracles/oracle_pr02_experiment.py:47). The class sweep of `pip-audit` commands found them only in python-engineering (SKILL.md:356; references/security.md:16,19,22,29,115; references/project_templates.md:280; scripts/scaffold.py:156)."
  - "The public spec text holds no machine path. The only `~/.claude/feedback` path is a convention already documented in the public session-workflow skill (plugins/session-workflow/skills/tool-feedback/SKILL.md). The spec reports owner decisions, not the owner's words."
  - "The scaffolded CI runs on ubuntu-latest and syncs with `uv sync --frozen` (plugins/engineering-discipline/skills/python-engineering/scripts/scaffold.py:125,141), so `$RUNNER_TEMP` and `uv run pip-audit` both resolve in CI. The security group is in dev (scaffold.py:61-69)."
  - "doctor.py's presence check (plugins/engineering-discipline/skills/python-engineering/scripts/doctor.py:137) still passes on the new form."
  - "Removing measurement.yaml's results block breaks no test. Only test_schema.py:157 loads the template, at schema-only. The header passages FM-13 names are at templates/measurement.yaml:1-2 and 16-22."
  - "Both release PRs are identifiable by railform: PR01 by its `release:` title and PR02 by its release/ branch. railform.toml:43-44 judges both from v0.6.2 and v0.3.6."
  - "The base red counts reproduce: T357a 16, T182a 4, release 4 for PR01, and 6 for PR02."
```

## Prose

**Most likely way the series fails (FM-16).** series.toml reads like a `convoy run` file, but it cannot work as one. Base and integration are both `main`, and local `main` is a month behind 179981b. convoy also stacks PR02 on PR01, which reddens PR02's oracle by construction. Round 1 cleared "base content" against the detached base worktree, which is correct for 179981b but not for the branch the series file names. The overturn timeline: local main was last fast-forwarded around 2026-11-01, origin/main moved to 179981b later, and round 1 read only the detached worktree. A one-line header that names the driver fixes it.

**Acceptance that does not reproduce the defect (FM-18).** The folds tightened what the scratch run may claim (FM-4) but not what it must show. A run on a project with nothing uninstalled and nothing vulnerable is green whether the new pair works or audits nothing.

**Owner act, and a public leak.**
- FM-20: the merge premise rests on an endpoint that cannot see rulesets, and the DoD never waits for CI's `gate`. Since merging is the install, a red CI would ship.
- FM-19: the scratch-run record has no carrier between the implementer and the PR opener, and no redaction rule, so a Windows scratch path would land in a public PR body.

**SERIES checklist.**
- Base reality: FM-16.
- Gate interactions: FM-17 (an unphased gate blocks both PRs) and FM-22 (the attribution regex is stricter than the repo hook).
- Prompt drift: pr01.md contradicts itself on the PR body (FM-19).
- Decomposition: every promised property is built by PR01 or PR02. The one exception is T357a's "audits the lock" property, which no acceptance proves (FM-18).

**Verdict reasoning.** Under the rising bar, FM-16, FM-18, FM-19 and FM-20 each plausibly corrupt what the spec gates:
- FM-16: a destructive `--fresh` in the shared clone, or a stale base.
- FM-18: an unproven correction ships.
- FM-19: private paths reach a public PR body.
- FM-20: a release installs with CI red.

Each fix is a one- or two-line spec or prompt edit, so a narrow round 3 over those lines is enough.

Unverified-offline items:
1. The `convoy run` failure path, inferred from source and not executed.
2. Whether local main is an ancestor of 179981b, inferred from the reflog.
3. The FM-21 and FM-22 regex behaviour, read and not executed.
4. The generated SCHEMA.md after the retitle, and the lint and format pass on the in-place bullet edit, not executed.

Unverified-offline: 4
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.25.1
