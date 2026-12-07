# Pre-mortem certification artifact — round 2 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-backlog-craft-hp.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.1 (fresh subagent, non-author)
- Spec-hash: e5596f2792a7c68680a53cf1aaab3fb591845ce35c3cdf332599004b4e55a85d
- Spec commit read: 87a7278 (on ec874ce)
- Verdict: CONDITIONAL-CERTIFY (six conditions, C1-C6; folded into the spec, the prompts and the oracles in the commit that adds this file)
- Redaction: none. The pass carries no absolute machine path and no private name, so nothing was replaced; the text below is the pass as the reviewer returned it, line-wrapped as returned.

---

docs/specs/2026-12-06-backlog-craft-hp.premortem-r2.md
After the last fold this pass read, stamp `keel spec-hash <spec>` into this file's header before editing the spec.

Pre-mortem round 2 (re-gate and SERIES pass). Reviewer: pre-mortem-review@0.25.1, a fresh non-author agent. It read the spec as it stands on branch fix/backlog-2026-12-craft-hp: commits ec874ce and 87a7278, keel spec-hash e5596f27… according to the plan. It also read the round-1 artifact (docs/specs/2026-12-06-backlog-craft-hp.premortem.md, dated 2026-12-06), series.toml, prompts pr02-pr05 and every oracle. Every round-1 finding was re-checked against the current tree, not against the round-1 citations.

Directives: keel 0.25.1 `templates/pre-mortem-prompt.md`, read and applied, including the re-gate, rising-bar and SERIES-pass rules. Profile: the header has no `Profile:` field, so no profile sheet was applied. No vocabulary was pasted, so this pass raises no noun findings.

Anchors: repository paths are repo-root-relative. Files in the series folder outside the repository carry the prefix `series:`. convoy source is cited as `convoy 0.18.2 src/...`. This file lands in docs/specs and passes through `series:oracles/scope_scan.py`, so it contains no absolute paths and no private names.

## Resolution audit of round 1

| R1 finding | Status | Current-text evidence |
|---|---|---|
| FM-1 (BLOCKER) release range | RESOLVED | docs/specs/2026-12-06-backlog-craft-hp.md:44-50,214-217; series:oracles/scope_scan.py:33-36,72-78; series:oracles/release_discipline_release.py:17-27; series:series.toml:86,95,98-113; series:prompts/pr05.md:5-8 |
| FM-2, FM-3, FM-14, FM-15 | RESOLVED by withdrawing §1 | docs/specs/2026-12-06-backlog-craft-hp.md:101-102,258-265. series.toml has no PR01 and series:oracles/pr05_release.py has no frontier check. |
| FM-4 (MAJOR) per-agent exemption | PARTIALLY-RESOLVED | Fixed in the spec (docs/specs/2026-12-06-backlog-craft-hp.md:176-181), in series:prompts/pr04.md:33-41 and in series:oracles/pr04_batch_scoring.py:42. Per-batch wording remains in series:prompts/pr05.md:20 (the public CHANGELOG), series:prompts/pr04.md:1 and series:prompts/pr04.md:69-70 (the public commit subject). See FM-R2-1. |
| FM-5 snippet shape and sketch label | RESOLVED (shape unverified-offline) | series:prompts/pr04.md:58-63; series:oracles/pr04_batch_scoring.py:67-68 |
| FM-6 serialized gates | RESOLVED | docs/specs/2026-12-06-backlog-craft-hp.md:52-55; series:series.toml:7-8,37. convoy 0.18.2 src/convoy/interface/gate_runner.py:89 applies timeout_seconds to each check. |
| FM-7 mirror walk | RESOLVED | docs/specs/2026-12-06-backlog-craft-hp.md:69,264-265,286-288 |
| FM-8 AC wording | RESOLVED | docs/specs/2026-12-06-backlog-craft-hp.md:205-206; series:oracles/pr04_batch_scoring.py:29-30 |
| FM-9 reference opening and step 5 | PARTIALLY-RESOLVED | The reference opening is covered (series:prompts/pr04.md:50-52; oracle :69-70). The body half of the round-1 evidence, plugins/humblepowers/skills/choosing-models/SKILL.md:97-98 "Read it when writing a tier out, not while deciding one.", is not addressed anywhere. See FM-R2-2. |
| FM-10 step-1 pointer, step-3 referent, placement | RESOLVED; the fold added a contradiction | series:oracles/pr03_tdd_example.py:31-37. See FM-R2-4. |
| FM-11 release-discipline waiver | RESOLVED | docs/specs/2026-12-06-backlog-craft-hp.md:283-285 |
| FM-12 one-line structure line, Non-goals | RESOLVED | docs/specs/2026-12-06-backlog-craft-hp.md:62-63,115-121; series:prompts/pr02.md:30-31 |
| FM-13 authority, entry rule, veto window | RESOLVED | docs/specs/2026-12-06-backlog-craft-hp.md:15-27,220-221; series:prompts/pr05.md:31-34 |
| FM-16 budget | RESOLVED | series:series.toml:44-46 |
| FM-17 attribution anchor, relative cites | RESOLVED | series:oracles/scope_scan.py:54-58; docs/specs/2026-12-06-backlog-craft-hp.md:57-58 |

```yaml
- id: FM-R2-1
  severity: MINOR
  evidence: "series:prompts/pr05.md:16-20 orders the public CHANGELOG entry 'a batch routed by stakes or a declared default not scored'. series:prompts/pr04.md:1 is titled 'the batch that is not scored', and series:prompts/pr04.md:69-70 gives the example commit subject 'exempt batches routed by stakes'. The rule that ships is per agent (docs/specs/2026-12-06-backlog-craft-hp.md:180-181). CONTRIBUTING.md:298-300 says PRs land by merge commit, so the commit subject is published as written. series:oracles/pr05_release.py:27-33 does not check this wording. The FM-4 fold was applied to the cited instance only, not to the whole class."
  smallest_fix: "pr05.md:20 -> 'an agent in a review, verify, refute or design-judgment role, or pinned by a declared default, is not scored (per agent: in a mixed batch the implementers are scored)'; pr04.md:1 and :70 -> 'agents routed by stakes'."
  disconfirming_test: "grep -n 'batch routed by stakes\\|batches routed by stakes\\|batch that is not scored' series:prompts/*.md returns nothing"
  consumed_input: "The PR05 implementer copies the CHANGELOG wording from pr05.md item 2. The PR04 implementer copies the commit subject from pr04.md:69-70."
  target_section: "§4, §5; PR04 and PR05 prompts"
- id: FM-R2-2
  severity: MINOR
  evidence: "plugins/humblepowers/skills/choosing-models/SKILL.md:97-98 'Read it when writing a tier out, not while deciding one.' The new Score batches bullet sends a session deciding a large batch to the same file (series:prompts/pr04.md:36-37). The round-1 FM-9 evidence named this line; the fold changed only plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md:3. series:oracles/pr04_batch_scoring.py does not read the '## Emission, effort, and staleness' section."
  smallest_fix: "pr04.md item 2: 'also reword SKILL.md:97-98 so it no longer says not while deciding one (e.g. \"...when writing a tier out, or to run the batch scorer stage\"), within the 786 ceiling'. Alternatively, §4 records why the line stays."
  disconfirming_test: "After PR04, grep 'not while deciding one' in plugins/humblepowers/skills/choosing-models/SKILL.md"
  target_section: "§4; PR04 prompt"
- id: FM-R2-3
  severity: MINOR
  evidence: "series:oracles/_common.py:91-100 counts any nonzero exit as 'red'. It never runs the unmutated copy first as a control. The copy lives in a temporary folder (series:oracles/_common.py:79-81), so a new test that reads anything outside the skill directory (for example, repo-root scripts/word_budget.json) crashes there. Both mutation checks of series:oracles/pr04_batch_scoring.py:84-91 then read red even if the test pins nothing. series:prompts/pr04.md:30-35 does not say how the test should resolve paths. The sibling tests resolve them from __file__ (plugins/humblepowers/skills/choosing-models/scripts/test_scoring_rubric.py:17, test_shipped_lineup.py:19), so a crash is not certain, but the acceptance test could pass without reproducing the problem."
  smallest_fix: "mutation_goes_red runs the test on the unmutated copy first and returns (False, 'test not green in copy') unless it exits 0. pr04.md item 1 adds: resolve files from Path(__file__).resolve().parent.parent, as the sibling tests do."
  blast_radius: "_common.py is shared by the pr02 and pr04 oracles (and the release phase); both mutation sites gain the same control"
  disconfirming_test: "Copy choosing-models to a temporary folder and run the merged test_batch_scoring.py unmutated there. Exit 0 closes the mode."
  consumed_input: "mutation_goes_red reads the subprocess returncode only (series:oracles/_common.py:100)"
  target_section: "series oracles; PR04 prompt"
- id: FM-R2-4
  severity: MINOR
  evidence: "series:prompts/pr03.md:19-20 says to move the block 'to the end of testing-anti-patterns.md', but :24 (added by the FM-10 fold) says to put it before '## Quick reference'. Quick reference is the last section (plugins/humblepowers/skills/test-driven-development/testing-anti-patterns.md:100), so the two instructions conflict. series:oracles/pr03_tdd_example.py:35-37 fails the 'end' reading."
  smallest_fix: "pr03.md:19-20: replace 'to the end of `testing-anti-patterns.md`' with 'into `testing-anti-patterns.md`, before `## Quick reference`'."
  disconfirming_test: "Read pr03.md item 1 alone: does it place the block after Quick reference?"
  target_section: "§3; PR03 prompt"
- id: FM-R2-5
  severity: MINOR
  evidence: "Recording the certification changes the spec's bytes. series:series.toml:23 pins spec_sha256 e01650…; convoy 0.18.2 src/convoy/interface/preflight_probe.py:302-313 blocks on a mismatch (that check is preflight and run-service only, not `convoy gate`, so it affects provenance only). docs/specs/2026-12-06-backlog-craft-hp.md:239 says the spec and 'its pre-mortem record' land with the first PR to merge. Nothing orders the round-2 record and the CERTIFIED edit before the PR02-PR04 branches are cut (series:prompts/pr02.md:6 says 'plus the spec commit'). If they come later, main receives the NEEDS-REVISION certification."
  smallest_fix: "Manifest note: commit this record and the certification edit on fix/backlog-2026-12-craft-hp before any PR branch is cut, then re-pin series.toml spec_sha256 to the committed spec."
  disconfirming_test: "On each PR branch, `git show HEAD:docs/specs/2026-12-06-backlog-craft-hp.md | grep Verdict` reads CERTIFIED or CONDITIONAL-CERTIFY"
  target_section: "PR ↔ section manifest"
- id: FM-R2-6
  severity: MINOR
  evidence: "The publication scan covers added diff lines and commit messages only (series:oracles/scope_scan.py:85-92). The fold put more content into PR bodies: RELEASE_BASE and the three adopted decisions (docs/specs/2026-12-06-backlog-craft-hp.md:215,219-221; series:prompts/pr05.md:7,30-34). The prompts ask implementers to report gate verdicts (series:prompts/pr04.md:76-78), and the run commands of series:series.toml:91-188 hold absolute local paths. No rule covers a PR title or body. CI checks only attribution there (CONTRIBUTING.md:293-294)."
  smallest_fix: "Gate commands: before `gh pr create`, the supervisor checks the PR title and body against scope_scan.py's FORBIDDEN list and pastes no gate output verbatim, only verdicts and check names."
  disconfirming_test: "Run the FORBIDDEN list over each drafted PR body. An empty result closes the mode."
  target_section: "Gate commands"
```

```yaml
cleared:
  - "All section oracles fail at the base by the counts the spec gives (pr02 5, pr03 8, pr04 11, pr05 8). Re-derived condition by condition by reading against plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md:263-278, plugins/humblepowers/skills/test-driven-development/SKILL.md:22-63, plugins/humblepowers/skills/choosing-models/SKILL.md:32-48, and the base plugin.json and CHANGELOG. The pr02 put_back is a no-op at the base and reports 'did not apply' (series:oracles/_common.py:85-86), which is the fifth pr02 failure."
  - "The release-phase range is sound. scope_scan --release and the release-discipline wrapper both take `git merge-base HEAD origin/main`. scripts/check_release_discipline.py:219 reduces --base <sha> to the same merge base, so the range holds only the release commit and the spec commit's trailer (worktree COMMIT_EDITMSG:14) no longer waives the release."
  - "The SERIES topology holds. PR02-PR04 touch disjoint files. Neither contract test (test_scoring_rubric.py, test_batch_scoring.py) reads a file another PR changes. The release phase re-runs all three oracles on main plus the release commit. PRs land by merge commit (CONTRIBUTING.md:298-300), so the spec commits reach main with the first merge."
  - "Line conflict in scripts/word_budget.json is unlikely. PR03 changes line 14. The disc series changes engineering/experiment keys (lines 2-5) and the sw series changes session-workflow keys (lines 16-25). Neither hunk is adjacent to line 14."
  - "No repository test pins the text PR04 changes, the reference's opening sentence, or SKILL.md:98 (grep for 'Lookup material', 'not while deciding', 'Score batches' finds only the spec, the round-1 artifact and a dated CHANGELOG line, plugins/humblepowers/CHANGELOG.md:451)."
  - "scripts/test_release_docs_agree.py:167-172 requires only that the manifest equal the top CHANGELOG heading. A new release needs no README dating, so pr05.md item 3 is inert and cannot push the release outside its two-file scope."
  - "The word counts agree. The oracles use len(body.split()) (series:oracles/pr04_batch_scoring.py:49, series:oracles/pr03_tdd_example.py:38), the same counter as scripts/word_budget.py:51-56. Ceilings are 786 and 1054 (scripts/word_budget.json:7,14)."
  - "No other repository is touched. Non-goals (docs/specs/2026-12-06-backlog-craft-hp.md:64-70) and the scope scan's ALLOWED lists (series:oracles/scope_scan.py:28-36) keep every diff inside humblepowers, scripts/word_budget.json and this spec's records."
  - "No step depends on an act only the owner can take. The step that did (T541a, /refresh-models) was withdrawn. The veto window is passive. Merge and tag are assigned to the supervising session (docs/specs/2026-12-06-backlog-craft-hp.md:221-222; CONTRIBUTING.md:368-378), and the repository has no CODEOWNERS file."
  - "The spec and the round-1 artifact contain none of the FORBIDDEN terms (grep). Owner decisions are cited by label and paraphrased, as in docs/specs/2026-09-13-triage-wave-t67-t68-t70.md:88. The one verbatim quote (docs/specs/2026-12-06-backlog-craft-hp.md:169-170) is a triage recommendation, not the owner's own words."
  - "The weak row of models.toml has harness_alias 'haiku' (plugins/humblepowers/skills/choosing-models/models.toml:40), so the snippet's model placeholder resolves."
```

```yaml
conditions:
  - "C1 (FM-R2-1): pr05.md:20 states the per-agent rule; pr04.md:1 and :70 say 'agents routed by stakes'."
  - "C2 (FM-R2-3): mutation_goes_red runs a green control on the unmutated copy first; pr04.md item 1 adds that the test resolves files from Path(__file__).resolve().parent.parent."
  - "C3 (FM-R2-4): pr03.md:19-20 places the block before '## Quick reference', not 'to the end'."
  - "C4 (FM-R2-5): commit this record and the certification edit on the base branch before any PR branch is cut; re-pin series.toml spec_sha256."
  - "C5 (FM-R2-6): Gate commands: PR titles and bodies pass the FORBIDDEN list before gh pr create; no verbatim gate output."
  - "C6 (FM-R2-2): pr04.md rewords SKILL.md:97-98 within the 786 ceiling, or §4 records why it stays."
```

All three round-1 BLOCKER/MAJOR findings that the fold targeted directly (FM-1, FM-5, FM-6) are resolved in the current text. FM-2, FM-3 and FM-7 were closed honestly by withdrawing §1, and nothing from them survives in series.toml, the oracles or the DoD. Two folds were applied to the cited instance only. FM-4 left per-batch wording in the PR05 CHANGELOG order and in PR04's title and commit subject. FM-9 rewrote the reference's opening sentence but left the body line that tells a session not to read the reference while deciding. Neither changes the rule that ships, so under the rising bar both residues are MINOR conditions, not a new round.

The likeliest failure in what remains is release text. The public CHANGELOG would describe the stakes exemption per batch, the exact narrowing round 1 rejected (FM-R2-1). Next is the shared mutation helper: a crash counts as red, so PR04's acceptance check can pass while the new test pins nothing (FM-R2-3). This is the "acceptance test that does not reproduce the problem" class.

The SERIES pass found the base content real: every quoted line exists at 179981b. Gates do not interact across PRs. The other findings are a prompt contradiction the fold introduced (FM-R2-4), commit ordering for this certification (FM-R2-5), and PR bodies, which no scan covers (FM-R2-6).

Advisories, not conditions:
- (a) Nothing in the repository guards the per-agent property against mutation. Mutations that add "every agent" or drop the not-scored bullet would close it. The oracle's tier check, `'tier' in where.split('not scored', 1)[-1]` (series:oracles/pr04_batch_scoring.py:43), is nearly vacuous.
- (b) The §4 AC (docs/specs/2026-12-06-backlog-craft-hp.md:204) lists role, reason and a declared default but omits the tier that §4's change list and the prompt require.
- (c) The 785-word fit for §4 (docs/specs/2026-12-06-backlog-craft-hp.md:185-186,307-309) was measured on the wording before the fold. The per-agent wording may not fit 786. series:series.toml:73 forbids a ceiling raise, so a miss fails safe as a red PR04, not a raised ceiling.
- (d) "keel triage delta of 2026-11-28, line 515" (docs/specs/2026-12-06-backlog-craft-hp.md:18) cites a document public readers cannot open.

The recording step should name an Operator, because check-ready parses CONDITIONAL-CERTIFY only with one.

Unverified-offline: 4 (the PR04 per-agent wording's fit within 786 words, not run through word_budget.py; the agent() call shape against the Workflow reference; the oracle failure counts at the base, re-derived by reading, not executed; the suite's wall-clock under serialized gates)
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.25.1
