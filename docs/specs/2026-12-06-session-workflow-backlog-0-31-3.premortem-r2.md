# Pre-mortem pass — round 2 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.1 (fresh subagent, non-author), round 2
- Spec-hash: 4949730d2eeaea786aa0dffdfafa260ddebfa9dcfac5e54c9b0e2f37794af2d4
- Spec read: commit f5ff966 (file sha256 3676c67c9671ceacd31514a1e8e679e832bbb7145b326bb8cdeb0c16cae73b24); the Spec-hash above is `keel spec-hash` of that file, stamped before any round-2 fold.
- Redaction: none needed; the returned pass names no machine path (it writes the series folder as `<series>/`). Nothing differs from the returned output.

---
docs/specs/2026-12-06-session-workflow-backlog-0-31-3.premortem-r2.md
After the last fold this pass read, stamp `keel spec-hash <spec>` into this file's header before editing the spec.

Pre-mortem, round 2 (blind re-gate, non-author). Spec: docs/specs/2026-12-06-session-workflow-backlog-0-31-3.md as committed at f5ff966 on fix/backlog-2026-12-craft-sw. I read the worktree ref: `.git/refs/heads/fix/backlog-2026-12-craft-sw` = f5ff96683353…; the local origin/main is 179981b. The plan gives the file's sha256 as 3676c67c…, the value pinned at `<series>/series.toml:24`. I could not compute a hash, since this pass is read-only.

What I read:
- the round-1 artifact (docs/specs/2026-12-06-session-workflow-backlog-0-31-3.premortem.md, dated 2026-12-06, by @0.25.0);
- the series folder outside the tree (`<series>/`): series.toml, prompts pr00/01/02/04/05, oracles/*.py and common.py;
- every code anchor the spec cites.

Directives: keel 0.25.1 templates/pre-mortem-prompt.md. Profile: the header has no `Profile:` field, so no sheet applies. No vocabulary was pasted, so I raise no noun findings. I applied two lenses: the re-gate (resolution audit, then the hunt for defects the fold introduced, under the rising bar) and the SERIES checklist.

## Resolution audit of round 1 (findings dated 2026-12-06, re-checked on the current tree)

- FM-1, FM-4, FM-5, FM-10: RESOLVED by withdrawal.
  - T418a is in Non-goals (spec:81-87).
  - `<series>/series.toml` has no PR03 and no oracle-t418a, and PR04 depends on PR02 (series.toml:155-162).
  - Invariants (spec:90-101) name no `git` child.
- FM-2: PARTIALLY-RESOLVED.
  - The named sentences are covered (spec:182-187, pr02.md:15).
  - The fold's sibling sweep grepped only "untouched for", so two other sentences that tie the full tier to recency survive (FM-12).
- FM-3: RESOLVED (spec:304-308; line 8 of every prompt).
- FM-6: RESOLVED (spec:179-182; pr02.md:17). No other consumer reads `stale`: the only readers are anchor_inject.py:1027 and the test pins.
- FM-7: RESOLVED in text (spec:274-280). There is still no executable closing check (FM-19).
- FM-8: RESOLVED in the spec text (spec:225-230; pr05.md:19). The ledger's sibling-sweep result is false (FM-16).
- FM-9: RESOLVED for the two named items. The open list misses a class the 0.31.2 CHANGELOG already records (FM-15).
- FM-11: RESOLVED (spec:268-272). The fold put the owner's own words into a file that ships to main (FM-14).

```yaml
- id: FM-12
  severity: MINOR
  evidence: "plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md:157-158 ('A session whose own anchor is open, a payload with no session id and an anchor with no owner record get the injection they got before'); plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:12 ('FULL tier (anchor updated within STALE_AFTER_S)') and :94 ('older than this -> pointer tier, not the full body'). spec:182-187 and pr02.md:15 name only anchor-spec.md:141, README.md:145-147 and the POINTER paragraph (anchor_inject.py:18-21)."
  failure: "After PR02 a session's own stale anchor injects in full, but anchor-spec.md still says a session whose own anchor is open gets 'the injection they got before', and the docstring still says the FULL tier means 'updated within STALE_AFTER_S'. 0.31.3 ships with its reference contradicting the new behaviour."
  smallest_fix: "§2 and pr02.md Files: also give the owner exception to anchor-spec.md:157-158 and to the FULL-tier line and the STALE_AFTER_S comment of anchor_inject.py (:12, :94)."
  disconfirming_test: "After PR02, read anchor-spec.md 'What the injection does with all this' end to end, and anchor_inject.py:1-25 and :94. Any sentence that still makes the full tier depend on recency alone confirms this mode."
  target_section: "section 2"

- id: FM-13
  severity: MINOR
  evidence: "<series>/series.toml:23-24 pins spec_sha256 3676c67c…. convoy's preflight compares that pin with the bytes of the spec in the workspace and reports a spec_pin problem on any difference (convoy src/convoy/interface/preflight_probe.py:285-313, convoy repository). Recording this round's `## Pre-mortem certification` block (the Verdict, Reviewer and ledger rows) and updating the Status header changes those bytes."
  failure: "The first convoy run after the certification reports 'the spec … has changed since this series was decomposed', or someone silently re-pins without looking."
  smallest_fix: "Plan and spec Status: after recording the round-2 certification and any fold, commit the spec on fix/backlog-2026-12-craft-sw and re-pin `spec_sha256` in series.toml as one deliberate step before the first `convoy` run."
  blast_radius: "series.toml only; the pin is the series' own"
  consumed_input: "series.spec_sha256 against sha256(workspace/spec_path), read by convoy preflight_probe.py:290-302"
  disconfirming_test: "After recording the certification, run convoy's preflight on the series. A spec_pin problem confirms this mode."
  target_section: "Pre-mortem certification; series.toml"

- id: FM-14
  severity: MINOR
  evidence: "spec:269-272 quotes the owner's 2026-12-06 request verbatim in Portuguese, the FM-11 fold. spec:15 and :23 cite home-relative paths to the owner's private feedback ledger. The round-1 artifact's opening line names the series folder's location under the home directory. A grep shows these are the first files under docs/specs/ to carry `claude/feedback` or `Documents/` paths: only this spec and its premortem match. All of this reaches main, because the integration branch is cut from fix/backlog-2026-12-craft-sw, which carries the spec and premortem commits (series.toml:26-28; §6 PR to main)."
  failure: "The release PR publishes the owner's private instruction and the layout of their local folders to main (public if the repository is). That publication cannot be undone after the merge, and the owner never chose it."
  smallest_fix: "§6: replace the verbatim quote with a dated English paraphrase that says where the verbatim words are kept (the series folder, outside the tree). Context: cite the triage docs by name, not by home path. Or record the owner's yes to publish them."
  disconfirming_test: "grep the diff of the release PR for 'subsessoes', 'claude/feedback' and 'Documents/'. Any hit, plus a public repository, confirms this mode."
  target_section: "section 6; Context"

- id: FM-15
  severity: MINOR
  evidence: "The 0.31.2 CHANGELOG records that 'The 0.31.0 reader is unchanged and still takes time in the square of a long word's length' (plugins/session-workflow/CHANGELOG.md:87-88). It measured 5.84 s for the 0.31.0 hook on a 16,000-character word after `git config --global` (CHANGELOG.md:69-71). The new reader caps path resolution at MAX_SHELL_PATH for this reason (plugins/session-workflow/hooks/owner_acts_gate.py:1088-1091), and the frozen copy's _same_path has no cap (plugins/session-workflow/hooks/owner_acts_gate_0_31_0.py:699-707). spec:146-149 and pr01.md:19 list only two items as still open: the 1 MB string and mapped drives."
  failure: "unverified-offline: the README and docstrings present a two-item list as everything that is still open. A long word or deep path (square-time, about 13 s or more inferred at 24,000 characters) still keeps the frozen copy past 10 s, so the README reads as if only two holes remained."
  smallest_fix: "§1 and pr01.md: the open list says the 0.31.0 copy keeps its square-time cost on a long word or deep path (CHANGELOG 0.31.2), of which the 1 MB double-quoted string is the measured case, and mapped drives are inferred."
  disconfirming_test: "Through the 0.31.0 hook, time `git config --global user.name foo` followed by a word of 24,000 characters. Over 10 s confirms that the class is open."
  target_section: "section 1"

- id: FM-16
  severity: MINOR
  evidence: "The fold ledger's FM-8 row (spec:360) records the sibling sweep `grep -rn CLAUDE_PLUGIN_ROOT plugins/session-workflow --include=*.md --include=*.json` as 'only hooks.json lines outside the CHANGELOG'. The current tree, which the fold did not touch, has SKILL.md hits: plugins/session-workflow/skills/tool-feedback/SKILL.md:85, :98; skills/feedback-triage/SKILL.md:38; skills/llm-signature/SKILL.md:50; skills/toolkit-awareness/SKILL.md:19-20. It also has skills/compaction-survival/references/cold-start.md:58 ('`${CLAUDE_PLUGIN_ROOT}` does not resolve outside plugin manifests'). scripts/validate_plugins.py:171-176 already checks these references in SKILL.md. The oracle docstring (<series>/oracles/t325a_t311b_skill_text.py:6-8) still carries the 'every other copyable command' claim that FM-8 asked to narrow."
  failure: "The ledger's 'Confirmed' column misreports what its own grep returns. After PR05, compaction-survival's SKILL.md uses the variable while its own cold-start.md says it does not resolve outside manifests, which a reader takes as a contradiction."
  smallest_fix: "Correct the ledger row's sweep result. §5 Problem: name the SKILL.md precedent (tool-feedback, feedback-triage, llm-signature, toolkit-awareness), and state that cold-start.md:58 concerns settings files, untouched here."
  disconfirming_test: "Run the ledger's own grep and compare its output with the row."
  target_section: "Fold ledger; section 5"

- id: FM-17
  severity: MINOR
  evidence: "harness-kit/packs/owner-acts/test_owner_acts_rule.py:349-351 runs every `test_*` callable in test_owner_acts_gate.py (by vars(), not the __main__ list) with Sandbox.run patched. It asserts that no core-allow command reaches a pack match unless that command is listed (:371-373), and `replay.skipped == 8` (:376). PR01 adds a test to that module, and every prompt forbids touching harness-kit/ (pr01.md:6)."
  failure: "A PR01 test that also goes through the hook (as its sibling does at plugins/session-workflow/hooks/test_owner_acts_gate.py:1795-1801) with an extra skipped payload, or with an unlisted match, turns harness-kit's suite red. The prompt leaves no permitted fix."
  smallest_fix: "pr01.md: harness-kit's pack replays every test_* of test_owner_acts_gate.py; keep the new test to direct shell_acts/_frozen_acts calls (as §1 says) or check that test_owner_acts_rule.py stays green, and stop and report if it does not."
  consumed_input: "vars(test_owner_acts_gate) test_* functions and their Sandbox.run payloads (harness-kit/packs/owner-acts/test_owner_acts_rule.py:349-376)"
  disconfirming_test: "After PR01, run harness-kit/packs/owner-acts/test_owner_acts_rule.py alone."
  target_section: "section 1; pr01.md"

- id: FM-18
  severity: MINOR
  evidence: "anchor_inject.py:1437-1440 clears `owner` to '' when the session owns ANY open anchor (`owns`), not only the selected one. In <series>/oracles/t495a_owned_stale_head.py:92-97 the 'other session' and 'no session id' cases own nothing. No case has the session owning one anchor (for example a content-terminal one, de-ranked at anchor_inject.py:306) while another session's stale anchor is the one selected."
  failure: "An implementation keyed on `owns` or on the cleared `owner` passes the oracle and injects the full body of another session's stale anchor."
  smallest_fix: "§2 acceptance (or the PR02 repo test): add one case. The session owns a content-terminal anchor, another session's 48 h anchor is selected, and the output keeps the STALE pointer."
  disconfirming_test: "The case above, run against the PR02 build."
  target_section: "section 2"

- id: FM-19
  severity: MINOR
  evidence: "The §6 closing acceptance (spec:276-280: placeholder gone, five Fixed entries, checks green, tag on the merge commit) has no implementing prompt: pr00.md:13 says 'the first commit only'. It also has no executable check: <series>/oracles/release_0_31_3.py:14-19 checks only the version and the heading."
  failure: "The closing steps run from memory of the spec, and the placeholder or a short Fixed list ships (FM-7 is held in prose only)."
  smallest_fix: "§6: name who runs the closing steps (the build supervisor) and give a one-line closing check (grep the [0.31.3] section: no placeholder, five '- **' entries) to run before the PR to main."
  disconfirming_test: "Before the PR to main, run that grep on the integration branch."
  target_section: "section 6"

- id: FM-20
  severity: MINOR
  evidence: "§4's new rule (spec:208-211) says the receiver confirms a public or irreversible act once, in its own conversation. §4's Problem (spec:202-203) says a receiving session's permission rules accept a yes only from the user in its own chat. §6 (spec:264-272) has a sub-session open the PR, merge and tag on the owner's request relayed from another conversation."
  failure: "The executing session stalls for an unplanned re-ask at merge time, or acts on a relayed yes, the practice this release's own §4 retires."
  smallest_fix: "§6: name the session that runs the PR, merge and tag, and say whether the owner's explicit delegation to sub-sessions stands as given or a one-time confirmation in that session is planned before the PR."
  disconfirming_test: "Read §6 for the executing session and its confirmation plan."
  target_section: "section 6"
```

## What would fail, in prose

The folds hold. Nothing I found would corrupt the decision this spec gates, so under the rising bar there is no new BLOCKER or MAJOR. What remains are instance-scoped folds.

- **FM-2 (FM-12).** The fold fixed the sentences it was handed but did not sweep their class. In the same anchor-spec.md paragraph, line 157 promises a session whose own anchor is open "the injection they got before". In the docstring, the FULL tier is still defined by recency.
- **FM-8 (FM-16).** The fold's sweep reports a grep result that the tree contradicts. This is the "verifier's own script" blind spot: the claim was wrong when written, because f5ff966 changed only spec and series files.
- **FM-11 (FM-14).** The fold traded "unquoted authority" for "the owner's verbatim words published to main". That is a public, irreversible act the owner did not choose.
- **FM-13.** A pure process trap: the step that records this round re-pins nothing, and convoy's preflight will flag the drift.

**The questions asked:**
- **Does each acceptance test reproduce the problem?**
  - t495a: yes. The 48 h owned anchor gets the pointer on the base, and its SENTINEL check discriminates.
  - t491a: yes, by its cause (resolve and realpath spies). It does not time the real hook.
  - t434a and t325a: text checks. The Skill-tool load stays unmeasured, and the spec says so.
  - The release close: no executable check (FM-19).
- **Does any step depend on an act only the owner can do?** No step is in an owner-acts family. `claude plugin tag` and `gh` are outside it (plugins/session-workflow/hooks/owner_acts_gate.py:817-818). The merge and tag rest on the owner's delegation relayed to a sub-session (FM-20).
- **Does anything touch another repository?** No. harness-kit is in-tree and is not edited, but it is coupled through the pack's replay (FM-17). convoy, railform, the series folder and the triage docs are only read.
- **Machine paths or the owner's words in a public repository?** Yes: FM-14. This artifact names the series folder as `<series>/` and carries no home path or owner quote.

**SERIES pass:**
- **Base content.** fix/backlog-2026-12-craft-sw at f5ff966 is 179981b plus the spec commits, and it contains every symbol the series consumes (cited below).
- **Order and topology.** PR00, PR01, PR02, PR04, PR05 run in a line. README hunks are disjoint: PR01 touches 303-307 and PR02 touches 116-151. The [0.31.3] CHANGELOG list is appended in order.
- **Gates.** oracle-release has no phases and runs on every PR, green from PR00. The release-discipline check needs PR00's bump, and the chain guarantees it. Each oracle's `phases` start at its own PR.
- **Contract drift between prompts.** None found. pr02.md matches §2, and pr05.md matches §5 and the oracle regex, including the backticks.
- **Branch names.** They pass railform's default pattern (railform src/railform/default_frame.toml:113, railform repository). The integration branch carries the `release/` prefix the release check uses to identify the release PR (default_frame.toml:174; CONTRIBUTING.md:375-378). No local branch of the same name exists.

```yaml
cleared:
  - claim: "§1 anchors are exact; patching the loaded module's _same_path reaches its only on-disk resolve"
    cite: "plugins/session-workflow/hooks/owner_acts_gate.py:24, :1081-1085, :1336; plugins/session-workflow/hooks/owner_acts_gate_0_31_0.py:699-720; plugins/session-workflow/README.md:305"
  - claim: "the gate calls the frozen copy only through shell_acts, so its edit arm (deny side) is never reached and no verdict loosens"
    cite: "plugins/session-workflow/hooks/owner_acts_gate.py:1248, :1353, :1754; plugins/session-workflow/hooks/owner_acts_gate_0_31_0.py:847-856"
  - claim: "test_ownership_ranks_before_staleness is the only existing test that pins an owned stale pointer; other stale cases are another session's or have no owner record"
    cite: "plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_ownership.py:250-258, :360-366; plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_hook_records.py:197-220"
  - claim: "the new ${CLAUDE_PLUGIN_ROOT} path is checked to exist by the structure gate; SKILL.md is 136 lines against a cap of 500; word baseline 1225"
    cite: "scripts/validate_plugins.py:40, :171-176; scripts/word_budget.json:16"
  - claim: "the §4 old sentence is at phase-briefs.md:152-154, and the text test has a run list to register in"
    cite: "plugins/session-workflow/skills/context-handoff/references/phase-briefs.md:152-154; scripts/test_phase_briefs_text.py:197-204"
  - claim: "the oracles' FAIL counts at base and their phases match series.toml; t418a is removed"
    cite: "<series>/series.toml:84-126; <series>/oracles/*.py"
```

```yaml
conditions:
  - "FM-12: §2 and pr02.md also give the owner exception to anchor-spec.md:157-158 and anchor_inject.py:12 and :94."
  - "FM-13: after recording the round-2 certification, commit the spec on the base branch and re-pin series.toml spec_sha256 before the first convoy run."
  - "FM-14: §6 paraphrases the owner's request in English with its date (verbatim kept outside the tree), and Context cites the triage docs by name rather than by home path, unless the owner says to publish them."
  - "FM-15: §1 and pr01.md state the 0.31.0 copy's square-time long-word or deep-path cost as still open, with the 1 MB string as its measured case."
```

Advisories, not conditions: FM-16, FM-17, FM-18, FM-19, FM-20.

Unverified-offline: 4
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.25.1
