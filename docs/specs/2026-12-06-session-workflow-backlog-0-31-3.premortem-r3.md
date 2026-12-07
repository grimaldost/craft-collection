# Pre-mortem pass — round 3 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.1 (fresh subagent, non-author), round 3
- Spec-hash: cdea42504f4bfcc2be98a854aa9ea163df8615c649d5b93e485af7e90af4ec16
- Spec read: commit 955305a (file sha256 525ec442dc96cb211c4486edd3692546aa64af553398c62397b0172f7ff49916); the Spec-hash above is `keel spec-hash` of that file, stamped before any round-3 fold.
- Redaction: none needed; the returned pass names no machine path (it writes the series folder as `<series>/`) and quotes no owner sentence. The only difference from the returned output is the two-space indent the relay added to every line, removed here.

---
docs/specs/2026-12-06-session-workflow-backlog-0-31-3.premortem-r3.md
After the last fold this pass read, stamp `keel spec-hash <spec>` into this file's header before editing the spec.

Pre-mortem, round 3: a blind re-gate by a non-author reviewer.

**What I read**
- The spec: `docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md`, in the working tree of `fix/backlog-2026-12-craft-sw`. That branch ref is at 955305a, the commit "fold pre-mortem round 2". Its reflog runs 179981b, then 99fd3b0, then f5ff966, then 955305a.
- The caller's plan file is stale. It still names f5ff966, sha256 3676c67c… and "round 2 required" (see FM-24).
- The series folder, written `<series>/` in this file: `series.toml`, the prompts `pr00`, `pr01`, `pr02`, `pr04` and `pr05`, the oracles and `common.py`.
- The round-1 and round-2 pass files.
- Every code anchor the spec cites, and the in-place gates that the touched files feed.

**Directives and lenses**
- Directives: keel 0.25.1 `templates/pre-mortem-prompt.md`.
- Profile: the header has no `Profile:` field, so no sheet applies. No vocabulary was pasted, so I raise no noun findings.
- Lenses: the re-gate (a resolution audit, then a hunt for defects the folds introduced, under the rising bar) and the SERIES checklist.

## Resolution audit of round 2 (findings dated 2026-12-06, checked again on the 955305a tree)

- **FM-12: RESOLVED.**
  - §2 names `references/anchor-spec.md:157` and `anchor_inject.py:12` and `:94` (spec:195-203). `pr02.md:15` asks for an end-to-end re-read.
  - A sweep of `plugins/session-workflow/**/*.md` and `commands/` found no other sentence that ties the tier to recency alone. The only hits are `README.md:145` and `anchor-spec.md:141`, and §2 names both.
- **FM-13: RESOLVED for that fold.**
  - `series.toml:2` and `:24` are re-pinned to 525ec442…. I could not compute the hash (unverified-offline).
  - The class comes back on the next edit (FM-24).
- **FM-14: RESOLVED.**
  - §6 gives a paraphrase marked as such (spec:309-313). Context names the triage files, not their paths (spec:15-17). The round-1 file's header records its redaction.
  - In this release's files, a grep for home paths and folder names finds none. What remains is the one-word grep fragment `subsess`/`subsessoes` in the ledger row (spec:419) and in the round-2 file (:63). That is negligible and not a finding.
- **FM-15: RESOLVED** (spec:146-151; `pr01.md:19`). One citation is loose (FM-27).
- **FM-16: RESOLVED.** I re-ran the ledger's grep. It returns exactly what the FM-8 row now lists: `tool-feedback/SKILL.md:85` and `:98`, `feedback-triage/SKILL.md:38`, `llm-signature/SKILL.md:50`, `toolkit-awareness/SKILL.md:19-20`, `llm-signature/references/spec.md:129` and `cold-start.md:58`.
- **FM-17: RESOLVED** (spec:155-159; `pr01.md:21`). `harness-kit/packs/owner-acts/test_owner_acts_rule.py:349` and `:376` are unchanged.
- **FM-18: RESOLVED.**
  - The oracle case is at `<series>/oracles/t495a_owned_stale_head.py:110-121`.
  - It discriminates as claimed:
    - `done.md` is content-terminal by `_TERMINAL_STATUS` (`anchor_inject.py:137-140`), so it ranks below `run.md` (`:304-310`).
    - On the base, `owns` clears `owner` (`:1437-1440`) and staleness gives the pointer, so the case passes there.
    - A fix keyed on `owns` sets `pointer` to False and falls through to `build_context`, so the body leaks and the case fails.
- **FM-19: RESOLVED.** §6 names the closing check, and `<series>/oracles/release_close_0_31_3.py` exists. On 179981b I derive its seven FAIL lines by reading the code: no section, zero entries, and five subjects. One residual drift remains (FM-26).
- **FM-20: PARTIALLY-RESOLVED.** The merge and the tag now rest on a yes given in the supervising session's own conversation. The push and the PR that come before them still rest on a relayed yes (FM-23).

```yaml
- id: FM-21
  severity: MINOR
  evidence: "<series>/oracles/t434a_phase_briefs.py:31-36 checks the test's SOURCE text after norm_ws for the contiguous phrases 'each quoted with the question it answered' and 'in its own conversation, before the first such act'. norm_ws (<series>/oracles/common.py:26-27) collapses whitespace but does not join Python string literals that are concatenated across lines. The oracle's own NEW constant (t434a_phase_briefs.py:22-26) breaks the line between 'each quoted ' and 'with the question', inside the first phrase. ruff.toml:10 sets line-length 100, and the repository wraps long text at that width. At 4-8 spaces of indent, a 100-column wrap lands at about character 90 of the sentence, and the first phrase spans characters 73-114. The repair_hint (series.toml:117) says only 'must contain the new wording'."
  failure: "PR04 writes a correct test whose pinned sentence wraps like the oracle's own constant. oracle-t434a then reports 'does not pin the new wording' on a correct build. The oracle is held out, so the fix agent cannot see the reason, and it can use both of its fix attempts (series.toml:57) without clearing the gate."
  smallest_fix: "Either pr04.md says: in scripts/test_phase_briefs_text.py, keep each of the two phrases 'each quoted with the question it answered' and 'in its own conversation, before the first such act' unbroken inside one string literal (ruff ignores E501, ruff.toml:27). Or the oracle strips the quote-and-whitespace joins between adjacent literals (re.sub(r\"'\\s*'\", '', ...)) before it matches, and the repair_hint names the two phrases."
  disconfirming_test: "Put the oracle's own NEW constant (lines 22-26) into a copy of test_phase_briefs_text.py and run the oracle's pin check (lines 31-36) on that copy. A FAIL confirms this mode."
  target_section: "section 4; pr04.md; <series>/oracles/t434a_phase_briefs.py"

- id: FM-22
  severity: MINOR
  evidence: "spec:187-190 and pr02.md:19 require the owned stale record to read outcome full, tier full and stale true. The obvious change at plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:1450 (adding the owner exception to `pointer`) feeds `run.update(stale=pointer, ...)` at :1467, which the record reads at :1027. So the record logs stale false. The t495a oracle checks only the injected text, the prompt asks for no test of the record, and review is non-blocking (series.toml:55-57)."
  failure: "0.31.3 logs an owned stale injection as stale false, the same as a fresh one. The age fact that the FM-6 fold chose to keep for usage reports is lost, and no gate notices."
  smallest_fix: "§2 and pr02.md: a repository test (test_anchor_hook_records.py or test_anchor_ownership.py) asserts that the owned stale case's record reads outcome 'full', tier 'full' and stale True, and watches it fail first."
  disconfirming_test: "After PR02, run SessionStart for the owner of a 48 h anchor with CLAUDE_PLUGIN_DATA set and read the last central record's `stale`."
  target_section: "section 2; pr02.md"

- id: FM-23
  severity: MINOR
  evidence: "spec:305-306 has the delivery agent open the PR to main. That needs a push of release/session-workflow-0.31.3, which also publishes the base branch's spec commits; the base is local only (plan; .git refs). spec:315-316 says this agent 'received the request only by relay'. §4's new rule (spec:236-237) and phase-briefs.md:148-150 count a public act ('a publish, a push to a shared branch') as one the receiver confirms in its own conversation. Every prompt says 'Do not push, do not open a pull request' (pr0*.md:9). The spec names no actor for the push. CONTRIBUTING.md:56 runs the gates at pre-push, and the plan's risk 5 (LANG=en_GB.UTF-8 for pre-push) appears nowhere in the spec."
  failure: "Either the delivery agent pushes and opens a public PR on a relayed yes, the practice this release's own §4 retires, or it stalls on an unplanned re-ask. In both cases the pre-push hook may fail on the locale."
  smallest_fix: "§6: the push of release/session-workflow-0.31.3 and the PR to main are run by the supervising session, on the same own-conversation yes as the merge. The delivery agent stops after the closing check and the gate, with the branch ready locally. Name LANG=en_GB.UTF-8 for the push."
  disconfirming_test: "Read §6 for the actor and the confirmation behind `git push` and `gh pr create`."
  target_section: "section 6"

- id: FM-24
  severity: MINOR
  evidence: "The spec's Status line (spec:4) phrases the re-pin as 'After this fold is committed'. Recording this round's certification and its ledger rows changes the spec bytes again. series.toml:24 pins 525ec442… for 955305a, and convoy's preflight compares that pin with the workspace spec (round-2 FM-13, convoy preflight_probe.py:285-313). The caller's plan file still records f5ff966, 3676c67c… and 'Not before a round 2 pre-mortem certifies'."
  failure: "The first convoy run after round 3 is recorded reports a spec_pin problem, or someone re-pins it silently. A build supervisor that reads the plan file checks the wrong hash."
  smallest_fix: "Status: make the rule standing. After any edit of the spec (a fold or a recorded certification), commit it, then re-pin spec_sha256 before the next convoy run. Refresh the plan file's spec commit, hash and round."
  blast_radius: "series.toml and the plan file only"
  consumed_input: "series.spec_sha256 against sha256(workspace/spec_path), read by convoy preflight (round-2 FM-13 cite)"
  disconfirming_test: "After recording round 3, run convoy's preflight on the series. A spec_pin problem confirms this mode."
  target_section: "Status; series.toml"

- id: FM-25
  severity: MINOR
  evidence: "scripts/test_release_docs_agree.py:95-96 (OWN_DATING) treats 'in|since|until X.Y.Z' and 'X.Y.Z removed|added|retired' in a plugin README as a dated claim. Such a claim must be registered in DATED_CLAIMS (:45), a file outside every PR's file list (pr0*.md:6). PR01 rewrites README.md:303-307, which today says 'as 0.31.0 did' and so is safe. PR02 rewrites README.md:145-147."
  failure: "A README sentence such as 'as in 0.31.0' or 'since 0.31.3' turns the suite red, and the prompt gives no permitted fix."
  smallest_fix: "pr01.md and pr02.md: in README text, do not write 'in/since/until <version>' or '<version> added/removed/retired' (keep the 'as 0.31.0 did' / 'the 0.31.0 copy' forms)."
  disconfirming_test: "Run scripts/test_release_docs_agree.py after PR01 and after PR02."
  target_section: "pr01.md; pr02.md"

- id: FM-26
  severity: MINOR
  evidence: "<series>/oracles/release_close_0_31_3.py:3 says 'Run by the supervising session', but spec:305-306 gives the closing check to the delivery agent. Its subject checks (:29-39) search the whole section, so the summary paragraph can satisfy 'stale' or 'complet'. The five-entry count at :26-28 is the real guard."
  failure: "Two actors each assume the other ran the check. A weak subject match passes when an entry is misnamed."
  smallest_fix: "Make the docstring's actor match §6, and match the subjects inside fixed.group(1)."
  disconfirming_test: "Run the check on a closed section whose summary says 'stale' and whose T495a entry does not."
  target_section: "section 6; <series>/oracles/release_close_0_31_3.py"

- id: FM-27
  severity: MINOR
  evidence: "spec:147-148 cites plugins/session-workflow/CHANGELOG.md:87 for 'a long word's or deep path's length'. The CHANGELOG (:87-88) says only 'a long word's length'. The deep-path square-time cost is recorded at plugins/session-workflow/hooks/owner_acts_gate.py:1088-1090 (MAX_SHELL_PATH, measured for the new reader). The frozen _same_path resolves every candidate (owner_acts_gate_0_31_0.py:699-707), so the claim holds there by inference."
  failure: "The README states a measured-sounding claim with a citation that does not carry it."
  smallest_fix: "§1 and pr01.md: cite owner_acts_gate.py:1088-1090 for deep paths and mark the frozen copy's deep-path cost as inferred."
  disconfirming_test: "Read CHANGELOG.md:87-88 and owner_acts_gate.py:1088-1090."
  target_section: "section 1"
```

## In prose

The round-2 folds hold. Each of them is a class-scoped change that I confirmed on the tree, and none introduced a defect of BLOCKER or MAJOR weight. What I found is at the edges where the series meets the mechanisms that consume it.

**The most likely failure is FM-21: an acceptance oracle that rejects a correct build.**
- The t434a pin check reads Python source text, and the oracle's own wrapping style would fail it.
- I rate it MINOR only because the error is safe in direction: it stalls PR04, it never ships wrong text. In likelihood it is the top risk, and the fix is one line.

**FM-22 is the reverse case: a requirement with no gate.** The natural implementation logs `stale: false`, and nothing checks it.

**The questions asked:**
- **Does each acceptance test reproduce the problem?**
  - t491a: yes, through its resolve and realpath spies, which find the cause.
  - t495a: yes, but the SENTINEL check is the discriminator. Its `~4[89]h ago` check passes on the base, because the stale pointer's own text already says `last updated ~48h ago` (`anchor_inject.py:857-858`).
  - t434a: yes for the markdown, but FM-21 applies to its pin of the test.
  - t325a and t311b: text checks only. The Skill-tool load stays unmeasured, and the spec says so.
  - The closing check: yes (FM-26 is a nit).
- **Does any step depend on an act only the owner can do?**
  - No build step falls in an owner-acts family (`owner_acts_gate.py:20-30`).
  - The merge is, in effect, a plugin update for every installed copy. §6 places it in the session where the owner gave the request, and asks once if that yes cannot be confirmed.
  - The push and the PR before it are left on a relayed yes (FM-23).
- **Does anything touch another repository?** No.
  - harness-kit is in the tree and is not edited. The pack replay is the coupling, and FM-17 covers it.
  - convoy, railform, the series folder and the feedback store are only read.
- **Would a machine path or the owner's words reach a public repository?**
  - The spec and both pass files carry no home path and no owner sentence. The repository slug at spec:300 is the repository's own name.
  - This file writes the series folder as `<series>/`.

**SERIES pass:**
- **Base content.** `fix/backlog-2026-12-craft-sw` at 955305a is 179981b plus the three spec commits. Every symbol the series consumes is present at its cited line. No local `release/session-workflow-0.31.3` exists yet.
- **Order and topology.** The chain is PR00, PR01, PR02, PR04, PR05 (`series.toml:128-171`). The README hunks are disjoint (303-307 and 116-151). The `[0.31.3]` Fixed list is appended in order.
- **Gates across the series.**
  - Each oracle's phases start at its own PR. oracle-release has no phases and is green from PR00.
  - No session-workflow references ceiling exists (`scripts/reference_budget.json:1-3`), so PR02's anchor-spec.md growth trips no gate.
  - `test_anchor_spec_disciplines.py` and `test_anchor_authority.py` pin no sentence that PR02 edits.
  - Gate interactions are FM-21 and FM-25.
- **Contract drift between prompts.** None, apart from the actor drift in FM-26. pr01, pr02, pr04 and pr05 match §1, §2, §4 and §5. The pr05 command form matches the oracle regex at `t325a_t311b_skill_text.py:29-30`.
- **Base FAIL counts, derived by reading the code (not executed):** t491a 3, t495a 4, t434a 4, close check 7, as the spec states.

```yaml
cleared:
  - claim: "patching the loaded frozen module's _same_path reaches its only on-disk resolve on the shell path; the other resolve is module-load only, and there is no exists/stat call"
    cite: "plugins/session-workflow/hooks/owner_acts_gate.py:1333-1336; plugins/session-workflow/hooks/owner_acts_gate_0_31_0.py:75, :699-707, :718"
  - claim: "§2 anchors are exact; the selected anchor's owner is owner_of(anchor) at :1435, before the clear at :1439-1440"
    cite: "plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:12, :94, :1435-1450, :1467; plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md:141, :157-158; plugins/session-workflow/README.md:145-147"
  - claim: "the only existing owned stale test is test_ownership_ranks_before_staleness; the stale cases in test_anchor_hook_records and in the moved-directory tests carry no owner record"
    cite: "plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_ownership.py:250-258; plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_hook_records.py:48-56, :197-206; plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_inject.py:1764-1784"
  - claim: "the FM-18 oracle case passes on the base and fails a fix keyed on owns"
    cite: "<series>/oracles/t495a_owned_stale_head.py:110-121; plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:137-140, :294-310, :1437-1466"
  - claim: "the FM-8/FM-16 ledger grep result matches the tree"
    cite: "plugins/session-workflow/skills/*/SKILL.md (tool-feedback :85, :98; feedback-triage :38; llm-signature :50; toolkit-awareness :19-20); plugins/session-workflow/skills/compaction-survival/references/cold-start.md:58"
  - claim: "the §4 old sentence and the §6 version anchor are exact"
    cite: "plugins/session-workflow/skills/context-handoff/references/phase-briefs.md:152-154; plugins/session-workflow/CHANGELOG.md:9; plugins/session-workflow/CHANGELOG.md:28 (entries start '- **', as the closing check counts)"
```

```yaml
conditions:
  - "FM-21: pr04.md keeps each of the two pinned phrases unbroken inside one string literal in scripts/test_phase_briefs_text.py, or the t434a oracle joins adjacent literals before it matches; the repair_hint names the two phrases."
  - "FM-22: §2 and pr02.md require a repository test asserting the owned stale record reads outcome full, tier full, stale true."
  - "FM-23: §6 gives the push of release/session-workflow-0.31.3 and the PR to main to the supervising session, on its own-conversation yes (with LANG=en_GB.UTF-8 for pre-push); the delivery agent stops after the closing check and the gate."
  - "FM-24: Status makes the re-pin standing (after any spec edit, including recording this certification, commit and re-pin spec_sha256 before the next convoy run); the plan file is refreshed to the current commit and hash."
```

Advisories, not conditions: FM-25, FM-26, FM-27.

Unverified-offline: 1
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.25.1
