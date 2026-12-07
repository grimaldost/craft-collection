# Pre-mortem pass — round 1 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-backlog-craft-disc.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.0 (fresh subagent, non-author)
- Spec-hash: c61e077fd70f0dba0bb651ac9529fd306e2523bfe45a89b91bc2aa1c82a2f268
- Note: the hash is of the spec this pass read (commit 31e3bee), taken before any fold; the folds of this round follow it, so B2 reports the later revision until a round-2 pass re-reads the folded spec.

---
# Pre-mortem, round 1 (SERIES pass): backlog-2026-12-craft-disc

**What I read.** The spec (`31e3bee`). From the series folder: `series.toml`, `prompts/pr01-03.md`, `oracles/*.py` and `outputs/base-gate-179981b.json`. The base tree at `179981b` (the detached worktree). The research harness in the main checkout (`docs/research/2026-10-08-uv-enforce-differential/`, git-ignored). The local railform clone, for `release_check.py` and `default_frame.toml`. The refs and config of the main clone.

**Lenses.** No `Profile:` field, so no profile sheet applies. No vocabulary was pasted, so I raise no noun findings.

**Anchors.** Paths without a prefix are relative to the repo root. `series:` means `craft-collection-series/backlog-2026-12-craft-disc/`. `railform:` means the railform repo. `research:` means `docs/research/2026-10-08-uv-enforce-differential/` in the main checkout (ignored, not tracked).

```yaml
- id: FM-1
  severity: BLOCKER
  evidence: "series:prompts/pr01.md:19-20 puts the `scripts/word_budget.json` lowering under 'Release commit'. CONTRIBUTING.md:380-383 says a `release:` commit touches only release metadata. railform:src/railform/release_check.py:24-27 and :521-544 enforce that. railform:src/railform/default_frame.toml:239 sets metadata_paths to marketplace.json and plugins/*/.claude-plugin/plugin.json, and railform.toml:27-32 adds the CHANGELOG records. word_budget.json is in neither list."
  smallest_fix: "§1 Release and pr01.md step 3 (same sentence in §2 and pr02.md): the `release:` commit changes only plugins/<p>/.claude-plugin/plugin.json and plugins/<p>/CHANGELOG.md. Any scripts/word_budget.json lowering rides in a fix:/docs: commit."
  disconfirming_test: "Before merge, for each commit in `git log --format='%H %s' 179981b..HEAD` whose subject starts with `release`, run `git show --name-only <sha>`. If it lists only plugin.json and CHANGELOG.md, the mode is refuted."
  consumed_input: "railform release-check (railform-tag-watch.yml, on every tag push and daily) reads `git rev-list <tag>^1..<tag>`. For each single-parent commit whose subject matches ^release(\\(...\\))?!?: it fails on any changed path outside the metadata. The release commit stays in main's history, so once tagged the failure is permanent."
  target_section: "§1 Release; §2 Release; series:prompts/pr01.md step 3"
- id: FM-2
  severity: MAJOR
  evidence: "scripts/check_uv_hygiene.py:73-78 flags any root requirements*.txt next to uv.lock, tracked or not. The plugin points users at that hook (plugins/engineering-discipline/skills/python-engineering/SKILL.md:307). The spec leaves the export target open (`-o <file>`, spec §1). plugins/engineering-discipline/skills/python-engineering/references/security.md:18-19 already teaches `uv run pip-audit -r requirements.txt`. The oracle passes that line because it carries -r."
  smallest_fix: "§1: the export target is a path outside the project root that does not match requirements*.txt ($RUNNER_TEMP in CI, a temp path locally). The T357a sweep also converts security.md:19 to the lock-export form."
  disconfirming_test: "In the scratch run, run the documented pair exactly as written, then `python scripts/check_uv_hygiene.py <scratch>`. Exit 0 refutes the mode."
  consumed_input: "check_tree globs `root/requirements*.txt` on the filesystem whenever uv.lock exists (scripts/check_uv_hygiene.py:74)."
  target_section: "§1 T357a"
- id: FM-3
  severity: MAJOR
  evidence: "The spec writes the audit as bare `pip-audit -r <file> --no-deps --disable-pip` (§1). The scaffolded CI never activates the venv and runs every tool through `uv run` (plugins/engineering-discipline/skills/python-engineering/scripts/scaffold.py:140-156). The oracle accepts a bare `run: pip-audit -r ...` line (series:oracles/oracle_pr01_engineering.py:38). If the step is ported literally, every scaffolded project's CI fails with 'pip-audit: command not found', and the oracle stays green."
  smallest_fix: "§1: wherever the audit is a command, write `uv run pip-audit -r <file> --no-deps --disable-pip` (or `uvx pip-audit ...`). The PR-body scratch run executes render_ci's audit lines verbatim."
  disconfirming_test: "List the pip-audit lines in `scaffold.render_ci('x')`. A line starting `run: pip-audit` confirms the mode."
  target_section: "§1 T357a; §1 Acceptance criterion"
- id: FM-4
  severity: MAJOR
  evidence: "§1 sells the fix as also covering 'platform markers' and as no longer auditing 'pip-audit's own dependencies'. The scaffold and the templates put pip-audit in a `security` group that dev includes (scaffold.py:60-69; references/project_templates.md:135-153; references/security.md:13). `uv export --all-groups` exports that group too, so the new audit still covers pip-audit and its dependencies. Whether `pip-audit -r` audits pins whose marker is false on the current platform is unverified (inferred; pip-audit source not read)."
  smallest_fix: "§1: drop the 'pip-audit's own dependencies' and 'platform markers' claims from the rationale and the CHANGELOG unless the scratch run shows them. Alternative: add `--no-group security` and have the run show the export has no pip-audit and that a marker-gated pin for another platform gets audited."
  disconfirming_test: "Make a scratch project with the security group and a known-vulnerable pin gated on `sys_platform == 'win32'`, and run the pair on a non-matching platform. Check whether `grep pip-audit <export>` is empty and whether the win32 pin is reported."
  target_section: "§1 T357a"
- id: FM-5
  severity: MAJOR
  evidence: "The research harness verifies and separates 'accepted write-then-run' cases: a body written to a file and then run by `bash notes.md` / `. ./out.txt`. Evidence: research:diffprobe.py:119-121,276; research:analyze.py:13-34,55-61; research:newfam_analyze.py:13-19. §3 counts every executed blocked program as a regression, and pr03.md:11-13 does not list analyze.py or newfam_analyze.py among the files to port."
  smallest_fix: "§3: decide the class. Either report verified write-then-run cases on their own `accepted:` line, as the research's analyze.py did after stripping the run-the-file line, so they do not fail the run. Or state that they count and why. Add analyze.py and newfam_analyze.py to pr03.md's port list."
  disconfirming_test: "Run the ported harness with a --hook candidate whose only change treats a `cat > s.sh <<EOF ... EOF` + `bash s.sh` body as data where the baseline blocks it. Exit 1 on that alone confirms the mode."
  consumed_input: "The CI step's exit code in the `plugins` job, which `gate` needs (.github/workflows/ci.yml:14,61). This is the judge that T180b/T520a (N4) wait on (inferred effect on those future PRs)."
  target_section: "§3 Shape; series:prompts/pr03.md"
- id: FM-6
  severity: MAJOR
  evidence: "series:oracles/oracle_pr03_uv_enforce_diff.py:32-61 checks: the real run (0 regressions), a mutant that allows poetry (exit 1), and the two refusals. On the base the working-tree hook is the v0.6.2 hook (nothing has shipped since 0.6.2, plugins/engineering-discipline/CHANGELOG.md:9, and scripts/check_release_discipline.py:154-159 forces a bump on any plugin change). So the real run has zero divergent cases and runs no bash. A harness that skips bash and calls every block-to-allow divergence a regression passes every check. The stub execution, the core of the judge (spec §3), is unproven."
  smallest_fix: "§3 acceptance and the pr03.md test: add a second mutant that allows only a case the baseline blocks but bash never executes, e.g. `cat <<EOF\\n$(true)\\npip install x\\nEOF`. Require exit 0 with `regressions: 0`, and require a `divergent: N` line showing N >= 1."
  disconfirming_test: "Run that mutant against the delivered harness. Exit 1 means the bash layer is absent or broken."
  target_section: "§3 Acceptance criterion"
- id: FM-7
  severity: MAJOR
  evidence: "The spec's DoD (lines 242-243) requires 'no other session is mid-task in work that loads these plugins' before merging PR01/PR02. Only the owner can know that, and no mechanism is named. The owner's request lets subsessions merge. Unverified-offline: whether main's branch protection requires an approving review the owner's own account cannot give, and who may push the annotated tags (CONTRIBUTING.md:368-378)."
  smallest_fix: "DoD: name how the build session satisfies the release rule. For example, the hand-back asks the owner for a go and the merge waits for it, or a named command lists live sessions. State who pushes `<plugin>--vX.Y.Z` (`claude plugin tag plugins/<p> --push` from main at the merge commit)."
  disconfirming_test: "Name the command a subsession would run to prove no other session has the plugin loaded. If none exists, the mode is confirmed. Read `gh api repos/{owner}/{repo}/branches/main/protection` for review requirements."
  target_section: "Definition of Done"
- id: FM-8
  severity: MAJOR
  evidence: "The main clone has a local branch release/engineering-discipline-0.6.3 at aaa07ba (.git/refs/heads/release/engineering-discipline-0.6.3) holding another session's uv_enforce commits. The spec (§1 Release) and series.toml:9-11 handle the branch name but not the version number. The oracle hard-codes 0.6.3 (series:oracles/oracle_pr01_engineering.py:99)."
  smallest_fix: "§1: record that PR01 takes 0.6.3 and the other session renumbers to 0.6.4 once PR01 merges, said in the hand-back. Before opening PR01, check origin and `gh pr list` for a competing engineering-discipline bump. If one merged first, stop and re-gate with the oracle re-pinned."
  disconfirming_test: "`git show aaa07ba:plugins/engineering-discipline/.claude-plugin/plugin.json`. If it says 0.6.3, the collision is real."
  consumed_input: "check_release_discipline.py:154-166 requires the version to increase over the merge base. Once PR01 lands, the other branch fails it. railform release_check.py:214-236 picks the release PR by branch or title plus version."
  target_section: "§1 Release"
- id: FM-9
  severity: MINOR
  evidence: "plugins/engineering-discipline/hooks/uv_enforce.py:23 imports a sibling module (`import hook_log`). §3 has the harness `git show` only uv_enforce.py into a temp folder, so the baseline import fails, or quietly resolves to the working tree's hook_log depending on load order. The research loaded the candidate with its own dir on sys.path (research:diffprobe.py:25-36)."
  smallest_fix: "§3: `git show REF:` every module the hook imports from its directory (today hook_log.py) into the temp folder. Load baseline and candidate under distinct module names, each with its own dir first on sys.path."
  disconfirming_test: "Load the baseline before the candidate in a fresh interpreter. A ModuleNotFoundError confirms the mode."
  target_section: "§3 Shape"
- id: FM-10
  severity: MINOR
  evidence: "The research ran cases in HERE/'runs' inside the folder and kept /usr/bin on PATH (research:diffprobe.py:236-246,264). Ported literally, that writes into the repo. scripts/run_tests.py:111-122 fails a suite that changes the tree, and series:oracles/common.py:72 requires a clean tree. §3 never states the isolation rules."
  smallest_fix: "§3: each case runs in a fresh system temp dir outside the repo, with exported stub functions plus a stub dir first on PATH, stdin closed, and a per-case timeout. Nothing is written under the repo."
  disconfirming_test: "Run `git status --porcelain` after one mutant run. Any new path confirms the mode."
  target_section: "§3 Shape"
- id: FM-11
  severity: MINOR
  evidence: "§3 is ambiguous about order: 'default: shutil.which; on Windows Git for Windows' bash ... WSL under System32 refused'. On Windows, which('bash') may return the WSL bash, and the WSL alias can live under WindowsApps rather than System32. The research used Git\\usr\\bin\\bash.exe (research:diffprobe.py:22)."
  smallest_fix: "§3: on Windows, try the git-derived bash first (Git\\usr\\bin\\bash.exe, then Git\\bin\\bash.exe), and refuse any bash under System32 or WindowsApps."
  disconfirming_test: "On the laptop, check where `shutil.which('bash')` points."
  target_section: "§3 Shape"
- id: FM-12
  severity: MINOR
  evidence: "series:oracles/common.py:26 matches `Generated with` with no word boundary, so it also matches 'regenerated with'. That is the natural PR02 commit wording, and it echoes series.toml:110 'SCHEMA.md regenerated with render.py'. Result: a false FAIL on a correct commit."
  smallest_fix: "Before the run, the series author changes the pattern to `\\bGenerated with`. Or pr02.md says: do not write 'regenerated with' in a commit message."
  disconfirming_test: "`re.search(r'Generated with', 'SCHEMA.md regenerated with render.py', re.I)` returns a match."
  target_section: "series:oracles/common.py; series:prompts/pr02.md"
- id: FM-13
  severity: MINOR
  evidence: "T86w keeps the heading 'Threat coverage (Q1, closed)' (plugins/experiment-discipline/skills/experiment-rigor/scripts/render.py:1003) next to a new sentence saying extensions are accepted. T270a leaves the template header claiming 'a reported CI per arm' and 'add the two blocks below under results.footprint' (plugins/experiment-discipline/skills/experiment-rigor/templates/measurement.yaml:1-5,16-22) after the results block is gone."
  smallest_fix: "§2: retitle the heading, e.g. 'Threat coverage (Q1, closed core set)', since the oracle only needs the '### Threat coverage' prefix. Reconcile measurement.yaml:1-5 and 16-22 with the removal."
  disconfirming_test: "Read the regenerated SCHEMA.md and measurement.yaml together for contradictions."
  target_section: "§2"
- id: FM-14
  severity: MINOR
  evidence: "series.toml:12 says no request leaves the machine except the PRs. pr01.md:11-13 requires a Context7 lookup and a scratch `uv lock` plus pip-audit run, which reach PyPI and OSV."
  smallest_fix: "series.toml:12: allow documentation lookups and the PyPI/OSV reads of the one scratch audit."
  disconfirming_test: "Run the pair offline. It fails, so the mode is confirmed."
  target_section: "series:series.toml header; §1"
- id: FM-15
  severity: MINOR
  evidence: "The spec's DoD (lines 238-247) covers merging and tagging PR01/PR02 but not PR03. The spec itself exists only on the local, unpushed fix/backlog-2026-12-craft-disc. The 'bare `gh pr merge`' run from a non-TTY subsession may require a method flag (unverified-offline). CONTRIBUTING.md:298 says PRs land via a merge commit."
  smallest_fix: "DoD: add PR03's merge, say how the spec lands on main (its own docs PR, or carried by one of the three PRs; the oracle scopes would need to allow it), and write `gh pr merge --merge` unless bare is deliberate."
  disconfirming_test: "`gh pr merge <n>` with stdin not a TTY, on a test PR."
  target_section: "Definition of Done"
```

## Prose

**Most likely way the series fails (FM-1).** PR01's prompt puts the word-budget ratchet in the `release:` commit. railform's release-check, which this repo pins and documents at CONTRIBUTING.md:380-383, permanently reddens the 0.6.3 tag once that commit is tagged. It is a one-line prompt fix. Without it the damage can only be undone by editing railform.toml.

**Next most likely: §1 ships a correction that contradicts the plugin itself.**
- FM-2: if the lock export is written to `requirements*.txt` at the project root, the plugin's own `check-uv-hygiene` flags it. security.md:19 already does this today.
- FM-3: the spec's bare `pip-audit` would break every scaffolded CI, and the oracle would not notice.
- FM-4: two of the three defects the row says it fixes survive the row's own command: the self-audit (observed) and platform markers (inferred).

The oracle checks spellings, not whether the commands run. The only real-process proof is the PR-body run, and no gate checks it. Fixes 2 to 4 all tighten what that run must show.

**§3 is designed well, but its acceptance cannot see its core.**
- FM-6: the working-tree hook equals v0.6.2, so the real-hook check never runs bash.
- The poetry mutant discriminates only at the verdict layer. A harness with no bash execution passes every check.
- FM-5: the research's accepted write-then-run class is not carried over. The harness and its CI step would then judge T180b/T520a by a stricter rule than the one the research applied, without anyone having decided that.

**Owner acts and other repositories.**
- FM-7: the merge-time check that no other session has the plugins loaded needs knowledge only the owner has, and there is no mechanism for it.
- FM-8: another session's local `release/engineering-discipline-0.6.3` sets up a version collision that the spec does not resolve.
- Nothing in the series changes another repository. PR03 reads only this repo's refs. The railform workflows and pre-commit blocks are left untouched (oracle-checked for ci.yml). The research source is an ignored folder of the same repo.

**SERIES checklist.**
- Base content: the base contains every symbol the series uses (cleared below).
- Gate interactions: no PR adds a gate that trips a later PR.
- Prompt drift: the release-commit wording in pr01.md (FM-1) is the one drift found.
- Decomposition: PR03's merge and the spec's landing are not covered by any PR or DoD item (FM-15).

**Stress-tested predictions.** The predicted base reds reproduce. I recounted PR01's 23 from the oracle: T357a = 7 env audits + 3 missing exports + 3 missing flag sets + 2 render_ci checks; T182a = 4; release = 4. That matches `outputs/base-gate-179981b.json` (23/6/2, outcome blocked, 3 passed and 3 failed). Each red is a genuine absence on the base. The PR03 "real hook green" expectation is vacuous until the hook changes (FM-6).

```yaml
cleared:
  - "The §1 anchors match the base: plugins/engineering-discipline/skills/python-engineering/SKILL.md:356; references/security.md:16,22,29,115; references/project_templates.md:280; scripts/scaffold.py:156."
  - "data-engineering-discipline/SKILL.md:131 sits inside '### 3.' (lines 116-140), and the oracle's section regex captures it. scripts/word_budget.json:2 is 2312. scripts/reference_budget.json covers only the data-engineering references."
  - "T86w is true as described: validate.py:1102 accepts custom_<slug>, :1088-1091 makes every core key mandatory (so an extension never replaces one), and :1109-1117 gives custom rows the same shape. render.py:1003 and templates/SCHEMA.md:31 match. The sync gate is test_schema.py:118."
  - "T270a stays schema-valid: results is optional at the measurement tier (templates/schema.json:21-29,47-53). ER-RECON is satisfied by disposition plus design alone (validate.py:686-708)."
  - "uv_enforce.py:274 has the cited signature, and :44 blocks poetry add/install/update only when cwd_has_uv is true and allow_env is false (:276-277)."
  - "The kept `plugins` job is outside the railform block (.github/workflows/ci.yml:14-32 versus 52-69), and `gate` needs it (:61)."
  - "Tag engineering-discipline--v0.6.2 exists in the clone (.git/refs/tags/engineering-discipline--v0.6.2), and so does the research source."
  - "The release PR is identifiable: the `release: engineering-discipline 0.6.3` title and the release/experiment-discipline-0.3.7 branch both satisfy railform release_check.py:214-236. marketplace.json has no version fields, and check_release_discipline.py needs only plugin.json and the CHANGELOG."
  - "evals/shell_hooks/ is outside test_red_proofs.py's FAMILY (:56-61), so no registry entry is needed. ruff and the ascii/subprocess-encoding lints run at commit time because the clone is armed (.git/config hooksPath=.githooks; .pre-commit-config.yaml:48-101)."
```

Unverified-offline items:
1. Bare `gh pr merge` behaviour with no TTY.
2. Whether pip-audit `-r` evaluates environment markers.
3. uv `--all-groups` / `--no-group` precedence over include-group.
4. Branch protection and tag-push rights on main.
5. The python-engineering SKILL.md "zero headroom" figure (not run through `word_budget.py --report`).

Unverified-offline: 5
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.25.0
