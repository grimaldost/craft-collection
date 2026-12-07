# Pre-mortem certification artifact — round 4 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-backlog-craft-hp.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.1 (fresh subagent, non-author)
- Spec-hash: e203068060b1ccb8adafa97f51f73da01c130ba869b39175bfb45809a0937024
- Spec commit read: d58912a (on 0c48562, 87a7278 and ec874ce); file sha256 b4a65a638254f0fbf42283aedf0fc980533ea8ac2864714fc49726735cea84fc, which equals the series.toml pin the reviewer left unverified
- Verdict: CONDITIONAL-CERTIFY (four MINOR findings, two of them conditions; folded in the commit that adds this file)
- Redaction: none. The pass carries no absolute machine path and no private name, so nothing was replaced; the quoted record text is triage-document prose, not the owner's words. The text below is the pass as the reviewer returned it.

---

docs/specs/2026-12-06-backlog-craft-hp.premortem-r4.md
After the last fold this pass read, stamp `keel spec-hash <spec>` into this file's header before editing the spec.

Pre-mortem round 4 re-gates the round-3 fold and repeats the SERIES pass. The reviewer is pre-mortem-review@0.25.1, a fresh agent that did not write the spec. I read the spec as it stands in the spec worktree (round-3 fold d58912a, on 0c48562, 87a7278 and ec874ce) together with the fold ledger and the saved artifacts for rounds 1 to 3. I also read series.toml, prompts pr02 to pr05, every live oracle and `_common.py`, the repository code the spec cites, and the triage records the spec relies on.

Directives: I read and applied keel 0.25.1 `templates/pre-mortem-prompt.md`, including the re-gate posture, the rising bar and the SERIES checklist. The spec header has no `Profile:` field, so no profile sheet applies. No vocabulary was pasted, so this pass raises no noun findings.

Anchor conventions:
- Repository files are cited repo-root-relative.
- Series files carry the prefix `series:`.
- The owner's triage records sit outside the repository. They are cited by tool, date and line only, because this file lands in docs/specs and passes the scope scan.

## Resolution audit of round 3

| R3 finding | Status | Current-text evidence |
|---|---|---|
| FM-R3-1 (MAJOR): T104a and T104b are held by C8 | RESOLVED | spec :28-30 (no departure from a recommendation), :77-80 (C8's full row list), :182-186 (held), :217 (patch), :219-221 (PR body names the C8 position), :282-287 (Rows left out); `series:prompts/pr04.md:25-28`; `series:prompts/pr05.md:14-16,22-23,34-39`; `series:oracles/pr04_stakes_exemption.py:58-60` (the batch bullet must match word for word, and "six or fewer" and "scorer stage" must be absent); `series:oracles/pr05_release.py:41-42`; series.toml:178-184 wires the new oracle, and the round-2 oracle is no longer wired. |
| FM-R3-2: C1 was recorded per batch | RESOLVED | spec :177-179; `series:prompts/pr05.md:36-37`; `series:prompts/pr04.md:21-23`. |
| FM-R3-3: the §4 fit was stale | RESOLVED | spec :330-333 records a scratch build at 786/786. I recounted by hand. The evidence clause at `plugins/humblepowers/skills/choosing-models/SKILL.md:43-44` is 22 whitespace tokens, from "twenty" to "34.", and the token "batch**:" stays. The brief's bullet (`series:prompts/pr04.md:51`) is also 22 tokens, counting "-". The body therefore cannot grow past the base count, which is green. |
| FM-R3-4: the plan record was stale | PARTIALLY-RESOLVED | The plan now pins sha256 b4a65a63…, which equals series.toml:26, and records round 3 and the round-4 need. Its risk 1 still says "until a round-2 re-gate". Its adopted_decisions still carry the FM-5 scorer-stage snippet, which left with T104b. See FM-R4-4 (outside the spec). |
| R3 advisory (a): brief base wording | RESOLVED | `series:prompts/pr02.md:6`, `pr03.md:6`, `pr04.md:6-7` ("the spec and its pre-mortem records"). |
| R3 advisory (b): --text files inside the worktree | RESOLVED | spec :67-69. |
| R3 advisory (c): "every agent" example in the PR04 brief | RESOLVED | `series:prompts/pr04.md:17-18` now says "sends all agents to the strong tier". |

The round-1 and round-2 findings stay as round 3 recorded them. I re-checked them against the current tree: every fold-ledger anchor (spec :348-380) resolves to the current line and text.

```yaml
- id: FM-R4-1
  severity: MINOR
  evidence: "series:oracles/pr04_stakes_exemption.py:92-96: the declared-default mutation is a raw `t.replace('declared default', 'stated preference')`. It matches only the lower-case pair on one physical line. Every other pr04 check flattens whitespace first (`flat`, series:oracles/_common.py:46-48), and drop_exempt_bullet also works on flattened bullets (:40-48). plugins/humblepowers/skills/choosing-models/SKILL.md:39-48 hard-wraps its bullets at about 76 columns. An implementer who follows that house style and rewords the bullet can put a line break between 'declared' and 'default', or capitalise the pair. The mutation then returns 'mutation of SKILL.md did not apply' (series:oracles/_common.py:89-91), and the oracle fails on a correct PR04. This is the same defect class as round-1 FM-12, a raw-text mutation that breaks when a line wraps, which was fixed for PR02 only (series:prompts/pr02.md:31) and not swept to PR04. It fails safe: PR04 goes red, and nothing wrong ships."
  smallest_fix: "series:prompts/pr04.md step 2: 'Write the words \"declared default\" in lower case and on one line; the gate replaces that literal.' Alternative in the oracle: re.sub(r'(?i)declared\\s+default', 'stated preference', t)."
  disconfirming_test: "On a scratch copy, wrap the brief's bullet so that 'declared' ends a line, then run series:oracles/pr04_stakes_exemption.py. If it still exits 0, the mode is dead."
  target_section: "PR04 prompt (§4)"
- id: FM-R4-2
  severity: MINOR
  evidence: "Spec :17-23 builds the entry rule's 'three or more reports' clause on the keel ledger's answer of 2026-12-06 (keel triage delta of 2026-11-28, line 515). That answer lifts D8 for the rows of the keel table. The spec adds that 'the policy is one across the owner's tools'. The status of record the spec names (spec :12-13), the craft-collection delta of 2026-12-06 at line 9, says on the same day that D8 'still governs: only a correction or a removal is promoted now'. The two records are dated the same day, and their order cannot be told from the files. As the rule is written, it admits humblepowers rows that the spec neither builds nor lists under Rows left out: T296a (4 reports, held under D8 only, 2026-11-28 status line 910) and T395a (6 reports, and C2 recommends yes, line 936). The plan record lists T395a as 'not on this tool's candidate list' and does not mention T296a. The rule is not load-bearing for what ships, because T455a and T105b are corrections and T112a is a removal, so D8 admits all three. But the public spec attributes a cross-tool policy reading to the owner that the craft-collection status does not record. And the owner, who holds the veto, is not told about rows the stated rule would admit."
  smallest_fix: "Context: add 'Every row built here is a correction or a removal, so none relies on the lift.' Rows left out: add 'T296a, T395a (three or more reports; the 2026-12-06 craft-collection status still holds them under D8, and the lift was answered in the keel ledger; next series).'"
  disconfirming_test: "Find a craft-collection record dated 2026-12-06 or later that applies the three-report lift to craft-collection rows. If one exists, cite it at spec :18, and only the Rows left out line is still needed."
  target_section: "Context; Rows left out"
- id: FM-R4-3
  severity: MINOR
  evidence: "PR04 pays for its bullet with the evidence clause of the single-task bullet (spec :194-196; plugins/humblepowers/skills/choosing-models/SKILL.md:39-44). That bullet is the home of T294a (2026-10-19 humblepowers triage, line 214: 'displacement named at build time against 786/786'), which is held for the C8 rewrite. C1's recorded effort (2026-11-17 delta, line 1402) reads 'with the T294a wording of the same bullet'. C8's recommendation (line 1430) rests on 'no headroom, so these rows can only land together'. The spec (:219-221) and series:prompts/pr05.md:34-39 tell the person holding the veto that T105b ships ahead of C8. They do not say that the only cheap displacement in the rewrite's own bullet is spent now. No evidence is lost, because the clause's numbers survive at plugins/humblepowers/CHANGELOG.md:471 and docs/specs/2026-09-13-triage-wave-t67-t68-t70.md:122. This is a disclosure gap, not a defect in the build."
  smallest_fix: "§5 PR-body list and series:prompts/pr05.md:39: add 'its 22 words are paid by the evidence clause of the single-task bullet, the home of T294a, which stays held for the rewrite'."
  disconfirming_test: "Read C1 option (a) together with T294a. If C1 already assumes the evidence clause is displaced without T294a, the mode is dead."
  target_section: "§5; PR05 prompt"
- id: FM-R4-4
  severity: MINOR
  evidence: "The build plan record (outside the repository) still has risk 1 'fails B1 until a round-2 re-gate returns CERTIFIED'. Its adopted_decisions still keep 'The scorer-stage snippet follows the Workflow agent(...) shape' (FM-5), which left with T104b (spec :352 ledger row). Its premortem_folded field still carries the round-1 instruction to run round 2 on spec-hash e5596f27…. A build phase that reads the plan before the spec sees work and gates that no longer exist."
  smallest_fix: "After this round's fold, mark the FM-5 decision withdrawn, change risk 1 to the round-4 verdict, and remove the stale round-2 instruction from the plan record."
  disconfirming_test: "grep the plan record for 'scorer-stage snippet' and 'round-2 re-gate' after the fold."
  target_section: "plan record (orchestration); not the spec"
```

```yaml
cleared:
  - "T112a's 'owner-decision: D8 and the humblepowers discipline merge' label does not hold it out. The 2026-10-19 humblepowers triage (line 310) reads that label for T112a as 'held under D8'. D8 admits a removal (2026-12-06 craft-collection delta, line 9). The 2026-11-17 delta (lines 1236-1237) treats T112a as the shrink row. The 2026-10-06 owner decision 2 recommends writing TDD rows into a merged discipline rather than dropping them, and §3 moves the example; it does not drop it."
  - "T105b under C1 is sanctioned by the record itself: 2026-11-17 delta, lines 1225-1226 ('carries an owner hold for the choosing-models rewrite, so its status names both and Owner decision C1 settles it')."
  - "pr04's red count at the base (6) re-derived from plugins/humblepowers/skills/choosing-models/SKILL.md:32-98 against series:oracles/pr04_stakes_exemption.py:58-96. The batch bullet, the single-task text, the batch definition, Emission (:97-98), the stakes modifier (:82) and step 6 (:62) all pass at the base. The five not-scored checks and the missing test fail. pr05's 9 re-derived from series:oracles/pr05_release.py:23-44 against plugins/humblepowers/.claude-plugin/plugin.json:4 and plugins/humblepowers/CHANGELOG.md:11."
  - "The brief's scratch bullet (series:prompts/pr04.md:51) satisfies every content check of the pr04 oracle: 'not scored', 'role', 'reason', the whole word 'tier', 'declared default', 'reviewer', and no 'every agent' or 'per batch'."
  - "No repository test pins the TDD body or the evidence clause. A grep for 'un-routed' and 'alibi' finds only SKILL.md, the CHANGELOG and an old spec. plugins/humblepowers/skills/test-driven-development/scripts/check_red_exception.py:23-30 needs phrases PR03 does not touch. test_effort_guidance.py and test_meta_evidence.py read only models.toml and the emission reference."
  - "The release needs no README edit. scripts/test_release_docs_agree.py:158-209 checks the manifest against the CHANGELOG head and README datings, and no README dates anything to 0.18.4. So the two-file release scope (series:oracles/scope_scan.py:39-42) holds, and series:prompts/pr05.md:24 stays inert."
  - "The scope scan admits this artifact's name: docs/specs/2026-12-06-backlog-craft-hp.premortem-r4.md matches series:oracles/scope_scan.py:37."
  - "Publication: the spec contains no absolute path and no FORBIDDEN term (grep over the spec and its three saved artifacts; round 1 names one sibling tool repository that is not on the list, which the egress guard already passed). Owner answers are paraphrased and cited by date and line. PR titles and bodies go through --text (spec :64-69)."
  - "No other repository is touched. Non-goals (spec :75-82) and the release tag go to this repository (CONTRIBUTING.md:368-378). No step needs an act only the owner can take: merge and tag go to the supervising session, and the repository has no CODEOWNERS file."
  - "SERIES: the base branch holds every file PR02-PR04 read. PR02-PR04 touch disjoint files. The only test PR04 adds reads inside the skill directory. No gate one PR adds trips another: test_scoring_rubric.py:113 reads a SKILL.md sentence PR04 keeps. The contract the PR04 prompt emits (per agent, declared default, role/tier/reason) is what pr05's prompt and oracle consume (series:prompts/pr05.md:20-22; series:oracles/pr05_release.py:33-42). The release re-runs all three section oracles (series.toml:168,176,184)."
```

```yaml
conditions:
  - "FM-R4-1: series:prompts/pr04.md step 2 must require 'declared default' in lower case on one line, or the pr04 oracle's declared-default mutation must match case-insensitively across whitespace."
  - "FM-R4-2: Context states that every built row is a correction or a removal, so none relies on the three-report lift; Rows left out adds T296a and T395a with the reason that the 2026-12-06 craft-collection status still holds them under D8."
```

## Summary

The round-3 fold resolved what round 3 raised. §4 now builds only T105b under C1. T104a and T104b are recorded as held by C8 in every place a reader looks: the entry rule, Non-goals, §4, Rows left out, the PR05 body list, and both oracles. The release becomes a patch, 0.18.4, and the oracle and prompt changes match it. The 786/786 fit holds by arithmetic, since 22 tokens leave and 22 enter, as well as by the recorded scratch build. The withdrawn PR04 oracle is no longer wired in series.toml.

The fold introduced no BLOCKER or MAJOR. Under the rising bar, what remains is MINOR:
- **FM-R4-1:** one wrap-sensitive mutation in the new PR04 oracle. It is a sibling of round-1 FM-12 that the fold did not sweep. It fails safe, but it can stall the strong-tier PR on a correct change.
- **FM-R4-2:** a record-honesty gap. The entry rule claims a cross-tool D8 lift that the craft-collection status of the same day does not record, and the rule would admit two rows the spec never mentions.
- **FM-R4-3:** a disclosure gap. The bullet is paid for with displacement words from the home of held row T294a, and the PR body does not say so.
- **FM-R4-4:** stale fields in the build plan record outside the spec.

I also checked T112a's "discipline merge" label, which no earlier round had examined. The record reads it as held under D8, which admits a removal, so it is not a hold.

On the four things the brief asked about:
- **Acceptance tests:** each one reproduces its problem and is red at the base.
- **Owner-only acts:** no step depends on one.
- **Other repositories:** none is touched.
- **Publication:** the spec publishes no machine path. This artifact also carries none.

Unverified-offline: 5 (series.toml spec_sha256 b4a65a63… was not hashed against the current spec; the base body count of 786 was not run through word_budget.py, so the fit rests on token arithmetic; the oracle red counts at the base were re-derived by reading, not executed; the spec commits' 'Changelog: none' trailer was not read from git; the FM-R3-3 scratch build was not re-run)
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.25.1
