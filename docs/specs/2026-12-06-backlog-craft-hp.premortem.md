# Pre-mortem certification artifact — round 1 (saved verbatim by the caller)

- Spec: docs/specs/2026-12-06-backlog-craft-hp.md
- Date: 2026-12-06
- Reviewer: pre-mortem-review@0.25.0 (fresh subagent, non-author)
- Spec-hash: c3df41b0d98eff259e4ca1af86fb942a20bc45347529ec37aebee21fe6888be3
- Spec commit read: ec874ce
- Verdict: NEEDS-REVISION
- Redaction: one private repository name, which appears twice (FM-7 evidence and the closing paragraph), is replaced by "[a private repository]" because this file is published; nothing else differs from the returned pass.

---

Pre-mortem, round 1. Reviewer: pre-mortem-review@0.25.0 (not the author). Spec read at commit ec874ce (sha256 ab75d980…, as pinned in series.toml), base 179981b. origin/main was still 179981b at the last fetch (reflog line 58). Directives: `pre-mortem-prompt.md` from keel 0.25.0, read and applied. Profile: the header has no `Profile:` field, so no profile sheet was applied. No vocabulary was pasted, so this pass raises no noun findings.

Anchor convention: repository paths are repo-root-relative. Files in the out-of-tree series directory carry the prefix `series:`. Absolute paths and private names are left out on purpose: this file lands in docs/specs, and `series:oracles/scope_scan.py` scans every line it adds.

```yaml
- id: FM-1
  severity: BLOCKER
  evidence: "series:oracles/scope_scan.py:21,56-69 (fixed BASE 179981b; three-dot diff and log over BASE..HEAD); series:prompts/pr05.md:5 ('cut from main after PR01-PR04 have merged'); spec §5 (docs/specs/2026-12-06-backlog-craft-hp.md:204); sibling series backlog-2026-12-craft-sw and backlog-2026-12-craft-disc are in flight on the same repo, both based on 179981b (disc oracles/common.py:15); local refs/heads/main is the stale 7d27178"
  smallest_fix: "PR05 prompt and §5: cut the release branch from freshly fetched origin/main and record that SHA as RELEASE_BASE. The scope scan, and release-discipline's --base, read RELEASE_BASE..HEAD in phase `release`, with ALLOWED narrowed to plugins/humblepowers/.claude-plugin/plugin.json and plugins/humblepowers/CHANGELOG.md. Or build PR05 on the integration branch and state which of the two is meant."
  blast_radius: "scope_scan.py is shared by every phase; make the release-phase base conditional so PR01-PR04 keep 179981b"
  disconfirming_test: "Merge any sibling-series PR into a scratch main, cut a release branch from it, run `convoy gate --phase release`. The scope scan reports paths outside the series scope (and a FORBIDDEN term if the sibling's lines carry one)."
  consumed_input: "scope_scan.py reads `git diff --name-only BASE...HEAD`, `git diff --unified=0 BASE...HEAD` and `git log BASE..HEAD`. All three take in every commit merged to main since 179981b."
  target_section: "§5; PR05 prompt; series.toml oracle-scope-scan"
- id: FM-2
  severity: MAJOR
  evidence: "spec §1 (:98-100) skips re-measuring the `fable` alias because 'the frontier tier never runs in a subagent'. Contradicted by plugins/humblepowers/skills/choosing-models/models.toml:27 (2026-09-26: 'measured ... by asking a spawned agent ... fable -> claude-fable-5-1'), plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md:46 (Agent-tool alias `fable`) and plugins/humblepowers/skills/choosing-models/SKILL.md:85-88 (frontier opt-in on a retry, which is a spawn). The 2026-12-06 craft triage, row T541a, says the fix comes 'after /refresh-models re-measures the harness alias', and /refresh-models is manual-only (plugins/humblepowers/skills/refresh-models/SKILL.md:4-5)."
  smallest_fix: "Before PR01 is dispatched, the supervising session spawns one agent with model `fable`, asks for its model id, and pastes the answer and its date into prompts/pr01.md and §1. lineup_reconciled records the measured mapping. If the alias still serves claude-fable-5-1, the note says so. Replace the 'never runs in a subagent' sentence."
  disconfirming_test: "One Agent spawn with model=fable that reports its system-prompt model id. If it says claude-fable-5-2, the mode is closed."
  target_section: "§1; PR01 prompt"
- id: FM-3
  severity: MAJOR
  evidence: "§1 (:93-95) takes '$8/$40, 2x' from 'claude-api skill, cached 2026-11-03', a cache dated before the model's first serving (2026-11-09, :91). series:prompts/pr01.md:16 asks the implementer to 'confirm with the claude-api skill', but series.toml:46 gives implementers no Skill or WebFetch tool. The thin-file rule is at plugins/humblepowers/skills/choosing-models/models.toml:6-8; the sibling rows defer prices at models.toml:43,51."
  smallest_fix: "The frontier note carries no price ratio and reads 'prices: the platform model reference', as the weak and mid rows do. Drop the 'confirm prices' step from pr01.md, or have the supervisor paste figures it verified, with their source date."
  disconfirming_test: "Open the platform model reference today and check that Fable 5.2 is $8/$40 and Fable 5.1 is $10/$50. Any difference makes the shipped note false."
  target_section: "§1; PR01 prompt"
- id: FM-4
  severity: MAJOR
  evidence: "§4 (:177-179) exempts a batch only when 'every agent' is in a review, verify, refute or design-judgment role. The promoted row T105b (2026-11-17 craft triage) says 'records role and reason per agent'. A mixed batch (implementers plus verifiers or reviewers, the usual series shape) still has its reviewers scored, and that contradicts plugins/humblepowers/skills/choosing-models/SKILL.md:82-84. This is a silent narrowing of the promoted item."
  smallest_fix: "§4, pr04.md and the AC: 'an agent in a review, verify, refute or design-judgment role, or one whose tier a declared default pins, is not scored: record role, tier and reason'. The rule is per agent, not 'every agent'. test_batch_scoring.py pins the per-agent wording."
  disconfirming_test: "Apply the PR04 text to a 4-implementer + 2-verifier batch. If the text sends the verifiers through scoring, the mode is live."
  target_section: "§4; PR04 prompt"
- id: FM-5
  severity: MAJOR
  evidence: "§4 (:184-187) and series:prompts/pr04.md:43-47 add a public fenced snippet of a 'first Workflow stage' calling one weak-tier agent with a schema. The tree has no agent() or schema snippet to model it on (grep over plugins/). The implementer's tools (series.toml:46) cannot reach the Workflow API, and series:oracles/pr04_batch_scoring.py:57-61 checks only that a fence and some keywords are present."
  smallest_fix: "pr04.md pastes the exact agent() call shape (model, effort, schema parameter names), verified by the supervising session. The AC requires either that the snippet was run once (outcome noted in the PR body) or that it is labelled a sketch, not runnable code."
  disconfirming_test: "Run the merged snippet once as a Workflow stage with two task summaries. It returns a schema-valid score table, or it fails."
  target_section: "§4; PR04 prompt"
- id: FM-6
  severity: MAJOR
  evidence: "Spec 'Gate at the base' (:271): the suite needs 2305 s when it runs alone and already overran the 1200 s bound under load. series.toml:33 bounds each check at 3600 s. The sibling series run the same full suite under the same bound (backlog-2026-12-craft-sw series.toml:38,61; backlog-2026-12-craft-disc series.toml:30,53)."
  smallest_fix: "Gate commands: the supervising session serializes convoy gates across the concurrent craft backlog series (one gate at a time on this machine) and reports a timeout as 'not run', never as red, so it does not start a fix loop."
  disconfirming_test: "Time `scripts/run_tests.py` while one sibling gate runs at the same time. Under 3600 s with margin closes the mode."
  target_section: "Gate commands; series.toml governance"
- id: FM-7
  severity: MAJOR
  evidence: "DoD (:259-262) includes a walk of the out-of-repository lineup mirrors 'after the release, outside this repository', but no PR builds it. The registry lists sites in four other repositories (convoy, fathom, [a private repository], keel). convoy: src/convoy/core/governance.py:36 still maps frontier to claude-fable-5-1. Each of those tools has its own subagent working in parallel under the same owner request."
  smallest_fix: "Move the mirror walk out of the DoD into a hand-off line: after the release, run refresh-models/scripts/mirror_check.py, report its closing line verbatim, and file each finding (convoy governance.py:36 first) with that tool's own intake or its running series. This series edits no other repository."
  disconfirming_test: "Run mirror_check.py after PR01 lands. If every site reads clean and none maps frontier to 5-1, close the mode."
  consumed_input: "mirror_check.py holds each registered site's 'lineup synced <date>' stamp against [meta].last_reviewed (plugins/humblepowers/skills/choosing-models/scripts/test_emit_lineup.py:81-90), so PR01's new stamp ages every registered site."
  target_section: "Definition of Done"
- id: FM-8
  severity: MINOR
  evidence: "§4 AC (:197) says 'the single-task bullet ... unchanged', but §4 (:180-182) and pr04.md:40-42 remove that bullet's evidence clause (plugins/humblepowers/skills/choosing-models/SKILL.md:43-44)"
  smallest_fix: "AC: 'the single-task bullet keeps its rule and its batch-definition sentence; its evidence clause leaves'"
  disconfirming_test: "A reviewer reads the AC against the PR04 diff and flags the removed clause"
  target_section: "§4 acceptance criterion"
- id: FM-9
  severity: MINOR
  evidence: "plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md:3-5 ('Lookup material, not decision material') and plugins/humblepowers/skills/choosing-models/SKILL.md:95-98 ('not while deciding one') contradict the new scorer-stage pointer, and the scorer stage is a decision procedure. SKILL.md:59-61 (step 5) still asks for a score column for every batch."
  smallest_fix: "pr04.md: reword the reference's opening sentence so it covers the batch scorer stage (the reference has no word ceiling). The new 'not scored' bullet says its role and reason stand in for the step-5 score column."
  disconfirming_test: "Read the merged body top to bottom as a session deciding a 9-task batch: does it send you to the reference, and does the reference say not to read it?"
  target_section: "§4; PR04 prompt"
- id: FM-10
  severity: MINOR
  evidence: "series:oracles/pr03_tdd_example.py:31 checks for 'testing-anti-patterns.md' in the body, which is already true at the base (plugins/humblepowers/skills/test-driven-development/SKILL.md:144,148). The step-3 text at SKILL.md:62-63 ('when the test asked for three retries') loses its referent once the example moves."
  smallest_fix: "pr03.md: the pointer goes inside the step-1 section (the oracle checks that section, not the whole body), and step 3 reads 'a test that asked for three retries'. The appended example goes before '## Quick reference' or is linked from it."
  disconfirming_test: "Remove the step-1 pointer in a copy and run the oracle: it stays green today"
  target_section: "§3; PR03 prompt"
- id: FM-11
  severity: MINOR
  evidence: "The spec commit ec874ce carries 'Changelog: none (a spec; ...)' (worktree COMMIT_EDITMSG:11). scripts/check_release_discipline.py:273-279 waives the whole range on any trailer, so the series' release-discipline check passes on every phase, the release included."
  smallest_fix: "DoD: say that the version bump is proved by the pr05 oracle and by CI's release-discipline (base origin/main), not by the series check. In phase release, run the check with --base RELEASE_BASE (see FM-1)."
  disconfirming_test: "On the release worktree, revert plugin.json to 0.18.3 and run the series check. It still prints 'declared'."
  target_section: "Definition of Done; Gate commands"
- id: FM-12
  severity: MINOR
  evidence: "series:oracles/pr02_example5.py:59-60,43 read only the first line of '- Task structure:'. A wrapped explanation (the rubric wraps at about 80 columns, plugins/humblepowers/skills/choosing-models/references/scoring-rubric.md:246-248) fails both the end-check and ex5_sum. Non-goals (:46) say 'no rubric axis moves', yet §2 changes how the structure axis is scored under coverage."
  smallest_fix: "pr02.md: 'keep the Task structure line on one line ending -> +0'. §2 adds one sentence: the coverage paragraph (scoring-rubric.md:68-72) already governs, so the example moves to the rule and no axis or threshold changes."
  disconfirming_test: "Wrap the line in a copy and run the oracle"
  target_section: "§2; PR02 prompt"
- id: FM-13
  severity: MINOR
  evidence: "Context (:14-17) cites keel triage delta 2026-11-28 line 515 for lifting D8. That answer is about keel's ledger and says it 'does not authorize building them'. The entry rule (:19-20) would also admit T454a and T102a (3 or more reports), which 'Rows left out' excludes. The adoptions are 'open to veto', but the public 0.19.0 release closes that window."
  smallest_fix: "Context: the build authority is the owner's request of 2026-12-06. The entry rule adds 'and not held by a pending owner decision without a recommendation, or by the C8 rewrite'. §5: the veto window closes at the release merge, and the release PR body lists the three adopted decisions."
  disconfirming_test: "Ask whether the owner reads the 2026-12-06 request as covering the C1/C4/decision-2 adoptions before the release merges"
  target_section: "Context; §5"
- id: FM-14
  severity: MINOR
  evidence: "§1 (:91-92) says 'the third time this row has drifted (2026-09-05, 2026-10-08, now)'. On 2026-10-08 the weak and mid rows moved, not frontier (plugins/humblepowers/skills/choosing-models/models.toml:27). The craft triage of 2026-12-06 says 'a second time'."
  smallest_fix: "'the second time (2026-09-05, now)'"
  disconfirming_test: "Read lineup_reconciled for frontier entries"
  target_section: "§1"
- id: FM-15
  severity: MINOR
  evidence: "plugins/humblepowers/skills/choosing-models/models.toml:79 frontier typical_cost was measured on an earlier Fable model and names no model. pr01.md:29 freezes it under a 5.2 row."
  smallest_fix: "pr01.md: the frontier cost row may gain '(measured on an earlier frontier model)', with no number changed"
  disconfirming_test: "Check the provenance of the $0.29 baseline in the CHANGELOG"
  target_section: "§1; PR01 prompt"
- id: FM-16
  severity: MINOR
  evidence: "series.toml:41 sets implementation = 8.0 for the whole series (convoy forbids per-PR budgets: convoy core/spec.py:45). PR04 runs at strong/high. The guidance is $20 (plugins/humblepowers/skills/choosing-models/models.toml:87)."
  smallest_fix: "Set the implementation budget to 20.0 and record why"
  blast_radius: "raises the cap for every PR of the series, not only PR04"
  disconfirming_test: "Check PR04's spend in the run telemetry against 8.0"
  target_section: "series.toml governance"
- id: FM-17
  severity: MINOR
  evidence: "series:oracles/scope_scan.py:43 matches 'generated with' anywhere in any commit message, so benign prose ('the index is generated with gen_agents_md.py') fails it. The pre-mortem and fold artifacts land in docs/specs and are scanned for FORBIDDEN terms."
  smallest_fix: "Anchor the badge branch at line start, as railform's frame does. Note in the spec that certification artifacts cite series files by relative path only."
  disconfirming_test: "Commit a body line 'generated with gen_agents_md.py' on a scratch branch and run the scan"
  target_section: "series.toml oracle-scope-scan"
```

```yaml
cleared:
  - "Every section is red at the base. Each oracle condition was read against the base files: models.toml:63-67, scoring-rubric.md:266,272, test-driven-development/SKILL.md:26-39, choosing-models/SKILL.md:45, .claude-plugin/plugin.json:4."
  - "The oracle mutation runs cannot pass vacuously: series:oracles/_common.py:84-86 rejects a no-op mutation. The copied test modules resolve paths from __file__ (choosing-models/scripts/test_shipped_lineup.py:19, test_scoring_rubric.py:17)."
  - "No references-directory ceiling covers humblepowers (scripts/reference_budget.json:1-3), so PR02 and PR04 cannot trip a reference budget."
  - "No repository test pins the removed evidence clause, the weak-tier batch sentence or the TDD example (grep over tests). test_effort_guidance.py pins nothing that PR04 removes."
  - "No harness-kit or evals mirror of these files exists. AGENTS.md is unaffected because no skill description changes."
  - "The worked-example totals are true arithmetic at the base (scoring-rubric.md:220,231,242,255,272). The new all-examples test is a guard, not a red."
  - "railform's frame allows the commit types refactor and release (railform default_frame.toml:53-66). The release/ branch and the tag grammar match CONTRIBUTING.md:276-279,368-378."
  - "The spec file carries none of the scope scan's FORBIDDEN terms (grep)."
  - "origin/main is 179981b as of the last fetch (origin/main reflog line 58)."
  - "test_emit_lineup.py:86-90 needs last_reviewed in double quotes. The repo-suite gate would catch a single-quoted stamp."
```

The likeliest failure is at the release. The spec and the PR05 prompt cut the release branch from main after PR01-PR04 merge, but the scope scan and the release-discipline check are both fixed to base 179981b. Two other craft-collection backlog series (sw, disc) are in flight from the same base and will merge into the same main. The release-phase scope scan would then see their paths, and possibly their FORBIDDEN terms, and turn red on a correct release. That is a BLOCKER for the spec as written (FM-1).

Next most likely, the four changes ship new false or unverified statements:
- §1 skips the alias measurement on a premise models.toml itself contradicts (FM-2).
- The §1 note keeps a price ratio the implementer cannot verify (FM-3).
- §4 narrows T105b from a per-agent rule to 'every agent', so mixed batches keep the contradiction (FM-4).
- §4 publishes a Workflow snippet that nothing runs (FM-5).

Two failures come from running in parallel: the full suite under a 3600 s bound across three series at once (FM-6), and a DoD that reaches into four other repositories (FM-7). The MINORs are wording, oracle blind spots and gates that cannot fail.

Acts only the owner can do: /refresh-models is manual-only. The spec avoids needing it, but on a false premise (FM-2). The 'open to veto' adoptions lose their veto window at the public release (FM-13).

Other repositories: none is edited by PR01-PR05. The DoD mirror walk would edit convoy, fathom, [a private repository] and keel (FM-7).

Unverified-offline: 4 (the suite duration under concurrent load; the Workflow snippet's behaviour at runtime; the oracles' red counts at the base and the green scratch build, which were read, not executed; the body word counts 786, 785 and 1054, which were not run through word_budget.py)
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.25.0
