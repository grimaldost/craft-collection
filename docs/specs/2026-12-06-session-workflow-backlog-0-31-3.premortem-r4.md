# Pre-mortem pass — round 4 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.1 (fresh subagent, non-author), round 4
- Spec-hash: 9edcc7fedd4265005199aa09478adac93e4fde7d4d55838dfc28c1ec439439f4
- Spec read: commit fec50c8 (file sha256 eb42cdb30b64d06a17c8ad2976369c8f3b4c7868f0df57777915c544c23ed4fa); the Spec-hash above is `keel spec-hash` of that file, stamped before the certification was recorded in the spec.
- Redaction: none needed; the returned pass names no machine path (it writes the series folder as `<series>/`) and quotes no owner sentence. The only difference from the returned output is the two-space indent the relay added to every line, removed here.

---
docs/specs/2026-12-06-session-workflow-backlog-0-31-3.premortem-r4.md
After the last fold this pass read, stamp `keel spec-hash <spec>` into this file's header before editing the spec.

Pre-mortem, round 4: a blind re-gate by a non-author reviewer. Note: I read the directives (keel 0.25.1 `templates/pre-mortem-prompt.md`) from the keel install.

**What I read**
- The spec, `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md`, on `fix/backlog-2026-12-craft-sw`. The branch ref is at fec50c8 ("fold pre-mortem round 3"). Its reflog runs 179981b, 99fd3b0, f5ff966, 955305a, fec50c8.
- The round-1, round-2 and round-3 pass files beside the spec.
- The series folder, written `<series>/` in this file: `series.toml`, prompts `pr00`, `pr01`, `pr02`, `pr04` and `pr05`, the oracles and `common.py`.
- Every code anchor the spec cites, plus the in-place gates and hooks that the touched files and commits feed.
- Local `origin/main` is 179981b. No local `release/session-workflow-0.31.3` exists yet.

**Directives and lenses**
- Profile: the header has no `Profile:` field, so no sheet applies.
- No vocabulary was pasted, so I raise no noun findings.
- Lenses: the re-gate (a resolution audit, then a hunt for fold-introduced defects under the rising bar) and the SERIES checklist.

## Resolution audit of round 3 (findings dated 2026-12-06, re-checked on the fec50c8 tree)

- **FM-21: RESOLVED.**
  - `pr04.md:17` keeps both phrases unbroken in one literal.
  - `<series>/oracles/t434a_phase_briefs.py:31-38` joins adjacent literals with `(['"])\s+\1` before matching. The repair_hint (`series.toml:117`) names both phrases.
  - Read by hand: the join removes only quote-whitespace-quote runs, and neither phrase contains a quote. So it cannot break a correct pin. The base still gives 4 FAIL lines: the old sentence, a new-sentence count of 0, no pin, and no section.
- **FM-22: RESOLVED in text.**
  - Spec:196-201 and :227-228, and `pr02.md:19`, name the `run.update(stale=pointer…)` feed (`plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:1467` → `:1027-1028`) and require the record test.
  - The location the fold suggests introduces a trap (FM-28).
- **FM-23: RESOLVED.**
  - Spec:321-338 gives the push, the pull request, the merge and the tag to the supervising session. The delivery agent stops locally.
  - Every prompt says "Do not push" (`pr0*.md:9`). The closing check's docstring (`<series>/oracles/release_close_0_31_3.py:3-6`) and `series.toml:176-180` agree.
  - The pre-push locale claim is plausible: `harness-kit/tests/test_interactive_mode.py:58-65` pins `LANG` in its terminal environment. The command's shell syntax is a nit (FM-30).
- **FM-24: RESOLVED.**
  - Spec:4 states a standing rule.
  - `series.toml:24` pins `eb42cdb3…`, which matches what the caller's plan records for fec50c8. I could not compute the file hash (unverified-offline).
- **FM-25: RESOLVED.**
  - DoD (spec:378-381), `pr01.md:21` and `pr02.md:21` name the forms.
  - The regex is `scripts/test_release_docs_agree.py:95-97`, as described.
- **FM-26: RESOLVED.**
  - `<series>/oracles/release_close_0_31_3.py:28-42` matches subjects inside `fixed_text` only, and the docstring names the delivery agent.
  - The base still gives 7 FAIL lines: no section, 0 entries, and five subjects.
- **FM-27: RESOLVED.**
  - Spec:147-155 cites `plugins/session-workflow/CHANGELOG.md:87` (a long word only) and `plugins/session-workflow/hooks/owner_acts_gate.py:1088-1090` (deep path, new reader), and marks the frozen copy's cost as inferred.
  - `pr01.md:19` agrees.

No fold narrowed a promoted item.

```yaml
- id: FM-28
  severity: MINOR
  evidence: "pr02.md:19 places the new record test 'in test_anchor_hook_records.py, beside test_pointer_stale_outcome'. That neighbour runs through `_case` (plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_hook_records.py:197-206). `_case` asserts the new script's stdout equals the pre-records 0.30.0 script's (:125-140, the assert at :138), and the module docstring states that contract 'on every path' (:13). For the owned stale case the 0.30.0 script prints the STALE pointer and the fixed script prints the HEAD, so a test copied from the neighbour fails AFTER the fix (at :138). It fails before the fix too, at the outcome assert (:147), so watching it fail first looks normal. Review is non-blocking (series.toml:55-57)."
  failure: "The PR02 implementer gets a red test after a correct fix. The cheapest way out is to drop or loosen the stdout-identity assert in the shared `_case` helper, which hollows the byte-identity guard for every SessionStart case, and no blocking gate notices. Otherwise it burns a fix attempt."
  smallest_fix: "pr02.md (and §2 'A repository test …'): run the owned-stale record test with `_run(SCRIPT, …)` and read `_central(data)`, not through `_case`, since its stdout must differ from the 0.30.0 script by design; leave `_case` unchanged, and add the owned stale case as a named exception to the 'on every path' line of test_anchor_hook_records.py's docstring (or put the test in test_anchor_ownership.py)."
  disconfirming_test: "On a scratch copy of the PR02 fix, write the record test as a copy of test_pointer_stale_outcome with an `.owners.json` entry for the payload's session, and run the module. A failure at line 138 confirms this mode."
  target_section: "section 2; pr02.md"

- id: FM-29
  severity: MINOR
  evidence: "Every prompt asks the commit body to say how the test was seen failing (pr0*.md:7) and to name a run_tests output line (pr0*.md:8). run_tests prints relative paths (scripts/run_tests.py:99), but the failure text itself does not. The SessionStart record carries absolute `cwd` and `anchors_dir` (plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:1041-1042), and the record asserts print the whole record (test_anchor_hook_records.py:147, :152, :157). The t495a oracle prints injected text that names the temp anchor path. The repository's private-refs hook is `railform-private-refs` (.pre-commit-config.yaml:27). Its hook manifest declares stage pre-commit on staged files only, so commit messages are not scanned locally (inferred from the cached railform hook manifest; the pinned rev was not confirmed). No CI workflow runs it (no match under .github/). PRs land by merge commit, which keeps every branch commit on main (CONTRIBUTING.md:298-300). §6 (spec:321-338) has the supervising session push without a message check. No prompt carries the caller's plan risk 6 (keep machine paths out of commits)."
  failure: "A delivery agent pastes an assertion line containing a home-directory temp path into a commit body. The push and merge publish it permanently in main's history, in the possibly public repository."
  smallest_fix: "Add to the shared rules of pr00-pr05: 'Commit bodies, CHANGELOG and README carry no absolute machine path (temp folders included) and no private name: describe a failure, do not paste a record or traceback'; and to §6 before the push: the supervising session runs `railform private-refs --diff origin/main...HEAD` (it checks the range's commit messages) or greps `git log --format=%B origin/main..HEAD` for home-path shapes."
  disconfirming_test: "After the build, grep `git log --format=%B origin/main..release/session-workflow-0.31.3` for a drive-letter or home-directory path. Any hit confirms this mode."
  target_section: "pr00-pr05 shared rules; section 6"

- id: FM-30
  severity: MINOR
  evidence: "Spec:326 gives the push as `LANG=en_GB.UTF-8 git push -u origin release/session-workflow-0.31.3`. That environment prefix is POSIX-shell syntax. The supervising session's primary shell on this machine is PowerShell, where the line is a command-not-found error. It fails safe (nothing is pushed), but a retry without the variable reaches the pre-push locale failure that §6 names."
  failure: "The push stalls on a shell-syntax error, and the obvious retry drops the locale and turns pre-push red."
  smallest_fix: "§6: name both forms, e.g. 'in Bash `LANG=en_GB.UTF-8 git push …`; in PowerShell `$env:LANG='en_GB.UTF-8'; git push …`'."
  disconfirming_test: "Run the line as written in PowerShell. A 'not recognized' error confirms this mode."
  target_section: "section 6"
```

## In prose

The round-3 folds hold. Each is class-scoped, and I re-read each one on the tree. None introduces a defect that could corrupt the gated decision: shipping 0.31.3 with these four corrections and only them. The three findings above are advisories at the series' edges:
- **FM-28:** a test-helper trap created by the suggested location of the FM-22 test.
- **FM-29:** the machine-path class, moved from files, where the hook catches it, to commit messages, where nothing does.
- **FM-30:** shell syntax.

Under the rising bar none is a condition.

**The questions asked**
- **Does each acceptance test reproduce the problem?**
  - t491a: yes, at the cause. Its spies on `Path.resolve` and `os.path.realpath` catch the only on-disk resolve of the frozen shell path. The frozen `_expand` (`plugins/session-workflow/hooks/owner_acts_gate_0_31_0.py:675-696`) is pure, and the gate calls only the frozen `shell_acts` (`plugins/session-workflow/hooks/owner_acts_gate.py:1345-1357`). The frozen Edit arm (`owner_acts_gate_0_31_0.py:853-856`) never runs, so the patch loosens no deny.
  - t495a: yes. It runs the real script in a subprocess, and the SENTINEL check is the discriminator. On the base, the age regex passes on the pointer's own text.
  - t434a and t325a/t311b: text checks, adequate for doc fixes. The Skill-tool load stays unmeasured, and the spec says so (spec:276-279).
  - The closing check: yes.
- **Does any step depend on an act only the owner can do?**
  - No build step falls in an owner-acts family. `claude plugin tag` is not a governed verb (`owner_acts_gate.py:817-818`).
  - The push, the PR, the merge and the tag rest on the supervising session's own-conversation yes, and that session asks once if it cannot confirm the yes (spec:337-338). That dependency is planned, not hidden.
  - DoR B1 itself waits on this pass or an Operator line.
- **Does anything touch another repository?** No.
  - harness-kit is in this tree. It is not edited, and the pack replay is guarded (`pr01.md:23`).
  - The series folder, convoy and the feedback store are only read. convoy records agents' external writes and does not push.
- **Would a machine path or the owner's words reach a public repository?**
  - The spec and the three pass files carry no home path and no owner sentence. I grepped for drive letters, `Users/`, `AppData`, `Documents` and accented Portuguese: the only hits are the repository slug, grep patterns quoted in ledger rows, and the round-1 header's `~/` keel-cache path, which is home-relative and not identifying.
  - The open channel is commit messages (FM-29).
  - This file writes the series folder as `<series>/`.

**SERIES pass**
- **Base content.** `fix/backlog-2026-12-craft-sw` at fec50c8 is 179981b plus four docs-only spec commits. Every symbol the series consumes is at its cited line: `owner_acts_gate.py:1081`, `:1090`, `:1336`; `owner_acts_gate_0_31_0.py:702`; `anchor_inject.py:12`, `:94`, `:1437`, `:1450`, `:1467`; `phase-briefs.md:153`; `SKILL.md:83`, `:87`, `:99`; `CHANGELOG.md:9`, `:87`; `plugin.json:4`.
- **Order and topology.** The chain is PR00, PR01, PR02, PR04, PR05 (`series.toml:128-171`). The README hunks are disjoint (:116-151 and :303-307).
  - Only `release/session-workflow-0.31.3` is pushed, and it matches the release-branch grammar (CONTRIBUTING.md:276-279).
  - The per-PR branch names never reach pre-push.
- **Gates across the series.**
  - Each oracle's `phases` start at its own PR.
  - No new shipped script is added, so the `scripts/red_proofs.json` registry is untouched.
  - `lint_register` (scope `plugins/`, `scripts/lint_register.py:34-56`) denies nothing in the §4 sentence.
  - `test_the_closing_block_names_its_fields` (`scripts/test_phase_briefs_text.py:59-68`, `:182-188`) survives the §4 replacement.
  - Gate interaction: FM-28.
- **Contract drift between prompts.** None. pr01, pr02, pr04 and pr05 match §1, §2, §4 and §5. The t325a regex (`<series>/oracles/t325a_t311b_skill_text.py:29-30`) accepts the pr05 command form.
- **Decomposition completeness.** Every headline property has a PR: four rows, the release open (PR00) and the close (§6 actors named).
- **Base FAIL counts, derived by reading:** release 2, t491a 3, t495a 4, t434a 4, t325a/t311b 7, close check 7, as the spec states.
- **History nit, not a finding:** commit 99fd3b0's subject still says "five corrections". The release now ships four corrections in five Fixed entries. History is not rewritten for this.

```yaml
cleared:
  - claim: "patching the loaded frozen module's _same_path covers its only on-disk resolve on the shell path; the gate calls only the frozen shell_acts, so the frozen Edit arm never runs"
    cite: "plugins/session-workflow/hooks/owner_acts_gate_0_31_0.py:75, :675-720, :847-857; plugins/session-workflow/hooks/owner_acts_gate.py:1322-1357"
  - claim: "the owned stale record reads stale from `pointer`, and tier from the outcome"
    cite: "plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:1027-1028, :1450-1467"
  - claim: "the hole is stated only in the three places §1 names (no harness-kit doc names UNC)"
    cite: "plugins/session-workflow/hooks/owner_acts_gate.py:22-24; plugins/session-workflow/README.md:303-307; plugins/session-workflow/CHANGELOG.md:140 (0.31.2 history, left as is)"
  - claim: "the stale-tier statements are the ones §2 names"
    cite: "plugins/session-workflow/README.md:145-147; plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md:141, :157-158; plugins/session-workflow/skills/compaction-survival/SKILL.md:134-136 (startup 6h cut, unaffected)"
  - claim: "OWN_DATING forms are as the DoD states"
    cite: "scripts/test_release_docs_agree.py:25-27, :95-97"
  - claim: "the tag command and placement follow CONTRIBUTING; tag is not an owner-acts verb"
    cite: "CONTRIBUTING.md:368-378; plugins/session-workflow/hooks/owner_acts_gate.py:817-818"
  - claim: "run_tests output lines are repository-relative"
    cite: "scripts/run_tests.py:99"
```

Advisories, not conditions: FM-28, FM-29, FM-30. Each is a fix of at most two lines to a prompt or to §6.

Unverified-offline: 1
PREMORTEM-VERDICT: CERTIFIED pre-mortem-review@0.25.1
