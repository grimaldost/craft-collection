# Pre-mortem certification artifact — round 3 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-backlog-craft-hp.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.1 (fresh subagent, non-author)
- Spec-hash: 36f3faa3944495290fe522bb0b62e938844d9265a99951607cc7164e2be49e1c
- Spec commit read: 0c48562 (on 87a7278 and ec874ce); file sha256 480b2bfc473b37c8b8ff97d8d62039663d7e38818c7b644c481372c8ee42895a, which equals the series.toml pin the reviewer left unverified
- Verdict: NEEDS-REVISION (one MAJOR, three MINOR; folded in the commit that adds this file, with a round-4 re-gate by a non-author reviewer pending)
- Redaction: none. The pass carries no absolute machine path and no private name, so nothing was replaced; the text below is the pass as the reviewer returned it.

---

docs/specs/2026-12-06-backlog-craft-hp.premortem-r3.md
After the last fold this pass read, stamp `keel spec-hash <spec>` into this file's header before editing the spec.

Pre-mortem round 3: a re-gate of the round-2 fold, plus the SERIES pass. Reviewer: pre-mortem-review@0.25.1, a fresh agent that did not write the spec. I read the spec as it stands at worktree HEAD 0c48562 (the round-2 fold commit, on 87a7278 and ec874ce). I also read the round-1 and round-2 artifacts saved beside it, series.toml, prompts pr02-pr05, every oracle and `_common.py`, and the code and triage records the spec cites.

Directives: I read and applied keel 0.25.1 `templates/pre-mortem-prompt.md`, including the re-gate posture, the rising bar and the SERIES checklist. The header has no `Profile:` field, so no profile sheet applies. No vocabulary was pasted, so this pass raises no noun findings.

Anchors:
- Repository files are cited repo-root-relative.
- Series files carry the prefix `series:`.
- The owner's triage records sit outside the repository. They are cited by tool, date and line only, with no path, because this file lands in docs/specs and passes through the scope scan.

## Resolution audit of round 2

| R2 finding | Status | Current-text evidence |
|---|---|---|
| FM-R2-1 (C1): CHANGELOG, PR04 title and commit subject say per batch | RESOLVED | `series:prompts/pr04.md:1,78-79` ("agents routed by stakes"); `series:prompts/pr05.md:20-21`; `series:oracles/pr05_release.py:34-36`; spec :240-241 |
| FM-R2-2 (C6): SKILL.md says "not while deciding one" | RESOLVED | `series:prompts/pr04.md:54-57`; `series:oracles/pr04_batch_scoring.py:51-53`; spec :193-197,219. The rewording costs words; see FM-R3-3. |
| FM-R2-3 (C2): no green control in the mutation helper | RESOLVED | `series:oracles/_common.py:107-110` runs the control first; `series:prompts/pr04.md:35-38`. The pr02 control will pass after PR02, because `plugins/humblepowers/skills/choosing-models/scripts/test_scoring_rubric.py:17,113` reads only inside the skill directory. |
| FM-R2-4 (C3): PR03 prompt places the example in two conflicting spots | RESOLVED | `series:prompts/pr03.md:19-20` now says before `## Quick reference`; :24 repeats it, which is harmless. `series:oracles/pr03_tdd_example.py:35-37`. |
| FM-R2-5 (C4): certification commit order | RESOLVED, hash not checked | Spec :257-260. series.toml:23 is re-pinned to 480b2bfc… The worktree reflog shows the round-2 fold committed as 0c48562 on the base branch, and no PR branch has been cut. I did not recompute the hash (unverified-offline). |
| FM-R2-6 (C5): PR titles and bodies not scanned | RESOLVED | Spec :60-64; `series:oracles/scope_scan.py:15-18,73-86` |
| R2 advisory (a): oracle checks read the whole section | PARTIALLY-RESOLVED, accepted | `series:oracles/pr04_batch_scoring.py:40-47` now reads the not-scored bullet alone. `'tier' in xb` stays nearly vacuous, because the required wording "whose tier a declared default pins" already holds the word. This stays an advisory. |
| R2 advisory (b): §4 criterion omitted the tier | RESOLVED | Spec :216 |
| R2 advisory (c): the 785-word fit predates the folds | UNRESOLVED | Raised as FM-R3-3. |
| R2 advisory (d): the D8 source cannot be opened | Checked at the source | keel triage delta of 2026-11-28, line 515 records the 2026-12-06 answer: D8 is lifted for rows with three or more reports, and the answer "does not authorize building them". Spec :17-20 matches, and names the owner's request as the build authority. |

The round-1 findings, re-checked against the current tree, stay as round 2 recorded them: FM-1, FM-4 to FM-13, FM-16 and FM-17 are resolved, and FM-2, FM-3, FM-7, FM-14 and FM-15 were closed by withdrawing §1. Nothing from §1 is left in series.toml, the oracles or the DoD.

```yaml
- id: FM-R3-1
  severity: MAJOR
  evidence: "The spec's entry rule (docs/specs/2026-12-06-backlog-craft-hp.md:22-25) admits no row held by the choosing-models rewrite (C8). The spec names the 2026-12-06 triage delta as the status of record (spec :12-13). That delta (row T104a, line 92) says: 'Status unchanged: proposed, owner decision with T104b, held for the choosing-models rewrite.' Owner decision C8 (craft-collection triage delta of 2026-11-17, lines 1426-1431) names T105b and T104a among the rows waiting on the rewrite. Option (a), its recommendation, is to schedule the rewrite as one series, 'so these rows can only land together'. Option (b) is to release the hold. §4 (spec :176-178) does neither: the supervising session lifts the hold for three rows on its own reading ('word-neutral'). The spec's adoption rule (spec :25-27) covers adopting a recorded recommendation, not departing from one. T105b is covered on its own, because C1 (same delta, lines 1399-1402) recommends it 'now, as a correction'. T104a and T104b are not. T104b also has no report count on record (2026-10-25 craft-collection triage, line 332: 'held: D8, reference addition'), so the three-report rule that lifted D8 is unproven for it. The veto record leaves the departure out. series:prompts/pr05.md:32-35 lists C4, C1 and decision 2 for the PR body, not C8. Non-goals (spec :72-73) list C8's rows without T105b and T104a. So the release can merge, and close the veto window, with the owner never shown that an owner-held decision was taken for them. Round 2 cleared 'no step depends on an act only the owner can take' (r2 artifact, cleared item 9) after reading only the spec's §4 note, not C8's text. The current state is unchanged since 2026-11-17, and the 2026-12-06 delta reaffirms the hold. The round-1 fold of FM-13 added the C8 clause to the entry rule without testing §4's rows against it."
  smallest_fix: "§4 and Rows left out: state that T104a and T104b are held by C8 in the 2026-12-06 status. Then either (i) record the owner's answer to C8 for these rows before the PR04 branch is cut, and add C8 to the decisions the release PR body lists (pr05.md:32-35); or (ii) narrow §4 to T105b under C1 and move T104a and T104b to Rows left out. Non-goals :72 then list C8's full row list."
  blast_radius: "Option (ii) shrinks PR04, its oracle and prompt, test_batch_scoring.py's pins, §5's CHANGELOG items and the pr05 oracle's 'scorer stage' and 'six or fewer' needles, and may turn the release from minor into a patch. Option (i) makes PR04, and so PR05, wait on an owner act. PR02 and PR03 can proceed either way."
  disconfirming_test: "Find a recorded owner answer to C8, or to T104a or T104b, dated after 2026-11-17 that releases the hold. If one exists, cite it in §4 and the mode closes."
  consumed_input: "Whoever holds the veto reads the decisions listed in the release PR body (series:prompts/pr05.md:32-35), and the build supervisor reads the entry rule and the Rows left out list (spec :22-27, :276-296). Neither names the C8 departure."
  target_section: "Context (entry rule); §4; Non-goals; §5 and the PR05 prompt"
- id: FM-R3-2
  severity: MINOR
  evidence: "C1 option (a) as recorded (2026-11-17 delta, lines 1399-1400) is per batch: 'a batch whose tiers are set by stakes or a declared default records role and reason once instead of scores'. What ships is per agent (spec :186-187, after round-1 FM-4). Spec :174 calls it 'option (a), its recommendation', and series:prompts/pr05.md:34 calls it 'C1 option (a) for the agent routed by stakes'. The veto record describes a different option from the one that ships."
  smallest_fix: "Spec :174 and pr05.md:34: 'C1 option (a), narrowed from per batch to per agent by the pre-mortem (a mixed batch scores its implementers)'."
  disconfirming_test: "Put the recorded C1 option text next to the bullet PR04 ships. If they match, the mode is dead."
  target_section: "§4; §5; PR05 prompt"
- id: FM-R3-3
  severity: MINOR
  evidence: "Spec :327-329 says the scratch build showed every oracle 'satisfiable as written, §4 included at 785 words'. That build came before three folds that raised the §4 word cost or its conditions: the per-agent bullet (FM-4), the tier in the bullet, and the Emission rewording (FM-R2-2). By my token count, the rewording example in series:prompts/pr04.md:56-57 adds 2 words (11 to 13). The words freed are the old batch bullet (51 tokens, plugins/humblepowers/skills/choosing-models/SKILL.md:45-48) plus the evidence clause (22, :43-44), so 71 remain for two bullets at a 786/786 ceiling (scripts/word_budget.json:7). The spec's own full wording (:182-188) is longer than that. A compressed wording fits, at about 57. series.toml:73 forbids a ceiling raise, so a miss fails safe as a red PR04, but the spec still claims satisfiability it no longer shows. The plan's risk 2 names a ceiling-raise fallback that contradicts the Invariants (spec :80-81)."
  smallest_fix: "Spec :329: 'shown before the folds; the current §4 wording's fit within 786 is to be counted by the implementer, and no ceiling is raised (a miss stops the series at PR04)'. Or re-run a scratch build against the current oracle."
  disconfirming_test: "A scratch build of the current §4 wording, with word_budget.py --report choosing-models and series:oracles/pr04_batch_scoring.py, exits 0."
  target_section: "Gate at the base; §4"
- id: FM-R3-4
  severity: MINOR
  evidence: "The build plan record (plan-craft-hp.json, outside the repository) still says the spec's file sha256 e01650… is 'pinned in series.toml', and that 'a round-2 pre-mortem … (spec-hash e5596f27…)' must run before any PR is built. series.toml:23 now pins 480b2bfc…, and round 2 ran and was folded at 0c48562. A build phase that reads the plan first would either see a pin mismatch or re-run round 2."
  smallest_fix: "After this round's fold, update the plan record's spec_path, premortem_folded and check_ready fields to the committed spec, the series.toml pin and the round-3 verdict."
  disconfirming_test: "Compare the plan record's pinned hash with series.toml:23 after the round-3 fold."
  target_section: "plan record (orchestration); not the spec"
```

```yaml
cleared:
  - "The oracle red counts at the base agree with the spec (:333-336: 5, 8, 13, 9). I re-derived pr04's 13 condition by condition from plugins/humblepowers/skills/choosing-models/SKILL.md:32-98 and references/emission-and-effort.md:1-6. The reference's opening has no 'batch' or 'scorer stage', so that check is red. I re-derived pr05's 9 from series:oracles/pr05_release.py:20-38, including the 0.18.3 date and the empty top section."
  - "The pr04 put-back mutation lands inside 'Where the decision is taken'. '## The procedure' directly follows that section (plugins/humblepowers/skills/choosing-models/SKILL.md:49-50), so the reinserted sentence is where the in-repo test looks."
  - "scripts/run_tests.py:38 discovers test_*.py by rglob, so the new test_batch_scoring.py joins the suite with no registration step."
  - "No repository test pins the text PR03 or PR04 changes. A grep for 'retries failed operations', 'three retries', 'not while deciding', 'Score batches', 'score them at the weak tier' and 'Lookup material' finds only the shipped files, the spec, its records and a dated CHANGELOG line."
  - "Only plugins/humblepowers/.claude-plugin/plugin.json:4 carries 0.18.3 outside the CHANGELOG, so the release's two-file scope (series:oracles/scope_scan.py:39-42) is enough for a bump."
  - "No other repository is touched. The sibling series edit other plugins' word_budget.json keys (scripts/word_budget.json:2-5,16-25) and their own CHANGELOGs, not humblepowers'."
  - "SERIES topology: PR02-PR04 touch disjoint files and branch from the base branch, which already holds every file they need. The release re-runs all three section oracles. The release-phase scan and the discipline wrapper both take the merge base with origin/main (series:oracles/scope_scan.py:91-94; series:oracles/release_discipline_release.py:18-27)."
  - "Publication: the spec and both prior artifacts contain none of the scope scan's FORBIDDEN terms (grep). Owner answers are paraphrased and cited by date and line, not quoted. The new --text mode covers PR titles and bodies."
  - "No PR prompt has a step that only the owner can take. Merge and tag go to the supervising session. FM-R3-1 is about authority to build, not an execution step."
```

The likeliest failure in what remains is governance, not code. §4 builds T104a and T104b, and the status of record dated today holds both for the choosing-models rewrite (C8). C8's recorded recommendation is to land those rows in one rewrite series. The spec's entry rule, added by the round-1 fold, excludes such rows, but §4 lifts the hold on the supervising session's own reading. The PR body the owner would read before the veto window closes does not list that departure (FM-R3-1). Under the rising bar this is MAJOR, because it decides whether the strong-tier PR and the minor release should be built now at all. T105b is not affected: C1 recommends it now. Round 2 cleared "no owner-only act" without reading C8's text. That clearance is overturned here with the timeline above: C8 dates from 2026-11-17, and the hold was reaffirmed on 2026-12-06.

The round-2 folds themselves are clean. All six conditions are resolved in the current text, and the new control in the mutation helper adds no regression: the pr02 test reads only inside the copied skill directory. Three folds raised the cost of §4's word-neutral rewrite, so the "satisfiable as written" claim is now stale (FM-R3-3). The failure is safe, because no ceiling can rise, but the spec should not assert a fit it no longer shows. FM-R3-2 makes the veto record honest about C1 being narrowed to per agent. FM-R3-4 is about orchestration hygiene outside the spec.

SERIES pass: the base branch holds every file and symbol the PRs consume. No gate or contract test added by one PR trips another. The contract each prompt emits matches what the next PR consumes (per-agent wording in pr04 and pr05, and placement in pr03). Every asserted property has a building PR. Every acceptance mutation now proves its invariant against a green control.

Advisories, not findings:
- (a) The PR prompts still say "origin/main 179981b plus the spec commit". The base branch now carries three spec commits, and will carry four after this round.
- (b) The supervising session should write the --text title and body files outside the worktree. Inside it, an untracked file turns the scope scan's clean-tree check red on any gate re-run.
- (c) series:prompts/pr04.md:18 quotes "every agent strong" as a declared-default example, next to the "do not write 'every agent'" rule. An implementer who copies it fails the oracle. That failure is safe and fixable.

Unverified-offline: 4 (series.toml spec_sha256 480b2bfc… was not hashed against the committed spec; the fit of the current §4 wording within 786 words was estimated by hand, not run through word_budget.py; the oracle red counts at the base were re-derived by reading, not executed; the shape of the Workflow agent() call was not run)
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.25.1
