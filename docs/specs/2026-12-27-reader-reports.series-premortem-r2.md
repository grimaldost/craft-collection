Spec-hash: 621566dda35ca5e2cd39372ef982e2c459a5a7d47d7084049d54125e18a75c46

docs/specs/2026-12-27-reader-reports.series-premortem-r2.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

`judges/`, `prompts/`, `ops/`, `wt/` and `series.toml` are relative to S; other paths are relative to the repository root. I ran nothing; every finding comes from reading the source.

**1. Audit of round 1**

| Finding | State | Evidence |
|---|---|---|
| FM-1 | folded | prompts/interfaces.md:19-21, :34-35 |
| FM-2 | folded | judges/pr01.py:33-35, :58. The default built is `on` (wt/pr01 report_form.py:55), so pr03's rigs stand |
| FM-3 | folded | prompts/interfaces.md:21-23; judges/pr01.py:36-37 |
| FM-4 | folded | judges/pr01.py:115 |
| FM-5 | not folded, overtaken | prompts/pr01.md:8 has no exception to prompts/common.md:25, but the sample was run (wt/pr01 session-workflow CHANGELOG.md:20, 4533 messages) |
| FM-6 | folded | prompts/pr02.md:8-9; judges/pr02.py:142-145. `.main_dir.parent` was left out, harmlessly: the mapped child still lies below the covered folder |
| FM-7 | folded | prompts/interfaces.md:43-44; judges/pr02.py:137. `open` now has to accept a missing folder, so :106 is right |
| FM-8 | folded | judges/pr03.py:128-129 matches plugins/session-workflow/hooks/hooks.json:10-17 |
| FM-9 | folded | judges/pr03.py:21-22 |
| FM-10 | folded | judges/pr03.py:2, :40-42 |
| FM-11 | folded | judges/common.py:12-14 |
| FM-12 | folded | prompts/interfaces.md:70 |
| FM-13 | folded | series.toml:88, :113, :138; ops/gate.py:55 |
| FM-14 | folded | prompts/pr04.md:9-11 |
| FM-15 | folded | judges/pr05.py:8-9 |
| FM-16 | folded | judges/pr05.py:23, :31 |
| FM-17 | partly | prompts/pr05.md:7-9 omits words the judge still wants: FM-20 |
| FM-18 | folded | ops/bases.json:1; judges/common.py:8 |
| FM-19 | folded | prompts/pr03.md:11; series.toml:77; judges/pr02.py:89; judges/pr03.py:131 |

Of round 1's uncovered list, four now have a check: the old ledger (judges/pr03.py:116-118), `owed in full` (:119), the name `reports` (judges/pr02.py:41) and the cp1252 console (:146).

**2. New findings**

```yaml
- id: FM-20
  severity: MINOR
  evidence: "prompts/pr05.md:6-9; judges/pr05.py:17-21"
  failure: "The keep-list says a test reads the words, but omits some that RULES requires: reader's language, tested, Ask ... only, reason, deadline, document, settings. Four groups are also matched in one order only. 'Write in the language of the reader', or 'outside tables, on its own line', fails a right style."
  smallest_fix: "Add to prompts/pr05.md:9: 'Each group in the order given. Keep also: reader's language, tested, reason, deadline, document, settings, and Ask with only in one sentence.'"
  disconfirming_test: "Run RULES on a paraphrase that follows prompts/pr05.md:7-9 and nothing more."
  target_section: "§5"
- id: FM-21
  severity: MINOR
  evidence: "judges/pr02.py:138, :142-145; docs/specs/2026-12-27-reader-reports.md:114, :195-196"
  failure: "The added worktree cases run after beta has lost its panel.json. They want `open` to exit 1 and name alpha. A build that takes spec:195 literally stops `open` with exit 2 on the lost panel, and fails for a reason the case does not test."
  smallest_fix: "Start judges/pr02.py:143 with: (PR / 'beta/panel.md').unlink()  # beta is no longer a lost panel"
  disconfirming_test: "Run :145 on a build whose `open` stops at any unreadable panel."
  target_section: "§2"
- id: FM-22
  severity: MINOR
  evidence: "series.toml:138; judges/pr05.py:8-9"
  failure: "PR05 may edit final_block_gate.py, hooks.json and test_report_form_check.py, but its gate list does not run test_report_form_check.py. A break there shows only in CI."
  smallest_fix: "Add to series.toml:138: hooks/test_report_form_check.py scripts/test_closing_report_text.py"
  blast_radius: "The pr05 gate check only. Both files exist on its base, the merge of PR03 and PR04, so ops/gate.py:55 stays quiet."
  disconfirming_test: "Break one case in that file on the pr05 branch and run its gate check: green today."
  target_section: "§5"

cleared:
  - "Question numbers after the added cases agree: alpha has 1 to 5, and judges/pr02.py:151 withdraws 2 to 5. Beta has 1 + 40 = 41, then 42 (:129-132)."
  - "judges/pr02.py:143 reuses the name `g`, but only after its last use as a page (:110)."
  - "The old-ledger rig has the 0.34.0 shape (plugins/session-workflow/hooks/final_block_gate.py:282-294, :304-315), and `time` is imported (judges/pr03.py:2)."
  - "The default panel root matches the rig's path (judges/pr03.py:21; wt/pr01 report_form.py:37-39, :141)."
  - "Comparing the switch with '0', 'on' and 'observe' reads as on by default (scripts/check_gate_claims.py:172-186), the default the spec asks for."
  - "The spec's own sentences for §5 pass every regex of judges/pr05.py:17-21, so FM-20 is about paraphrase only."
  - "The hook count goes from twelve to thirteen: hooks.json has 12 commands today."
  - "judges/common.py:57 compares the older CHANGELOG text correctly, with or without [Unreleased] on the base."

conditions:
  - "FM-20: one sentence added at prompts/pr05.md:9, before the pr05 builder starts."
  - "FM-21: one statement at judges/pr02.py:143, before pr02 is judged."
  - "FM-22: two filters added at series.toml:138, before pr05 is judged."
```

**Reading.** I found no rule given in one brief and denied in another, apart from FM-5, whose work is done. No finding blocks PR01. The three blockers of round 1 (FM-8, FM-9, FM-15) are gone, and what is left takes three small edits.

**Advisory, no condition**
- Nothing in the series judges the merge that PR05 starts from. Run the pr03 and pr04 gate lists on it before cutting the branch.
- `main_calls_every_test` (judges/common.py:77) is still called by no judge.

The spec declares no profile, so I applied no profile sheet. No vocabulary findings.

Unverified-offline: the judges themselves, and the timing cases (judges/pr03.py:40-42, judges/pr02.py:117-132).

Unverified-offline: 2
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.28.0
