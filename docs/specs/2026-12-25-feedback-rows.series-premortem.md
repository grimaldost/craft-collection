Spec-hash: 8f17fd5545757d8df02999add77d9a79f3532d19b102e9553332f74623eb7fa7

docs/specs/2026-12-25-feedback-rows.series-premortem.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

SERIES pass over `series.toml`, six briefs, seven judge files and `ops/gate.py`, read against the spec and base `1be3d81`. Anchors starting `judges/`, `prompts/`, `ops/`, `series.toml` or `outputs/` are relative to `<series folder>`. All others are relative to the root of the base worktree. I read files only and ran nothing.

```yaml
- id: FM-1
  severity: BLOCKER
  evidence: "judges/common.py:71-74 and :67; judges/pr06.py:14; plugins/experiment-discipline/skills/experiment-rigor/scripts/test_schema.py:193-201 (same loop in test_render.py:618 and test_validate.py:1780)"
  failure: "Every correct PR06 fails its judge."
  cause: "main_calls_every_test wants each `def test_*` called by name after `if __name__ ==`. Every candidate module in that folder runs its tests with `for name, fn in sorted(globals().items())`, so all the names are reported uncalled. The base run could not show this, because `if tests:` skipped the call (tests was [])."
  smallest_fix: "common.py:74: pass when `'globals()' in block`, else keep the by-name rule. common.py:67: search `p.stdout + p.stderr` for 'Error', because the reflective runner prints its failures on stdout. prompts/pr06.md:16: say that a module with a globals() loop needs no explicit call."
  blast_radius: "common.py is shared by all six judges. Explicit-call files (PR01 to PR04) behave as before; PR05's new file may then use either idiom."
  disconfirming_test: "Call main_calls_every_test on the unchanged test_schema.py: it prints FAIL with all 12 names."
  consumed_input: "The text after `if __name__ ==` in the changed test file (read: test_schema.py:193-205)."
  target_section: "section 6"

- id: FM-2
  severity: MAJOR
  evidence: "judges/pr02.py:9-14; judges/pr04.py:9,12,15; judges/pr05.py:10,15; judges/pr06.py:9"
  failure: "A text change that states every rule in other words is judged red, in the three tasks that work under a word ceiling and so must compress."
  cause: "The judges match literal phrases. The spec never says its wording is binding, and the implementers cannot see the judges. Examples: 'read again' (fails 're-read'), 'one line per track', 'never in the invariants' (also in the /anchor bullet, with 'proves'), 'no step n' (fails 'does not carry a Step N'), 'fresh reviewer', 'recommendation about existing work', 'counting form', and 'figure' + 'condition' + 'reading' in one row. Three anchors are present text the spec does not quote: 'do not include' (pr04.py:9), 'both anchors' (pr02.py:10) and 'this skeleton models' (pr06.py:9)."
  smallest_fix: "Add to prompts/pr02.md, pr04.md, pr05.md and pr06.md: 'State each rule with the spec's own key words, not a synonym; keep the opening words of a sentence you only extend.' In pr04.py:9 accept `re.search('do not include|leave out|without', art)`."
  disconfirming_test: "Write the Cursor section with 're-read before an ask' and 'a line for each track', then run pr02.py: two FAIL lines on correct text."
  target_section: "sections 2, 4, 5, 6"

- id: FM-3
  severity: MAJOR
  evidence: "prompts/pr01.md:9 (same line in all six); plugins/humblepowers/skills/verification-before-completion/SKILL.md:82-83"
  failure: "One implementer pops another's stash and commits or loses the wrong change."
  cause: "The six worktrees belong to one clone, so they share refs/stash. The briefs ask for a red proof on the unchanged code and load a skill that says to 'capture the baseline by stashing the change'. No brief mentions stash."
  smallest_fix: "Add to every brief: 'Never use git stash: the six worktrees share one stash. For a red on the old code, run the test before the change, or against a `git archive 1be3d81` copy in a temporary folder.'"
  disconfirming_test: "`git stash push` in pr01, then `git stash list` in pr02: the entry is listed."
  consumed_input: "refs/stash in the common .git folder (each worktree's .git file points to workspace/craft-collection/.git)."
  target_section: "Rules for every section"

- id: FM-4
  severity: MAJOR
  evidence: "prompts/pr01.md:6,15 (same in all six); judges/common.py:32,39"
  failure: "A commit carries another task's message, or the judge reports a dirty tree."
  cause: "The briefs require `git commit -F <file>` but name no place for the file. Six agents running at once are likely to pick the same name in a shared temporary folder. The judge checks only the subject's form, so a swapped message passes. Inside the worktree ('Write only there') the leftover file fails 'tree is clean'."
  smallest_fix: "Name the file in each brief: '<series folder>/outputs/prNN-commit-msg.txt, the one file you write outside your worktree; after each commit, read `git log -1 --format=%B` back.'"
  disconfirming_test: "Compare the message paths two implementers choose from the present brief."
  target_section: "Rules for every section"

- id: FM-5
  severity: MINOR
  evidence: "judges/pr04.py:6; spec section 4 (lines 219-221)"
  failure: "A PR04 that shortens a template heading to pay for its additions is red."
  cause: "The judge wants every `##` heading identical to the base. Section 4 protects fields, rules and warnings only; section 2 does say that names stay. Headings such as '## Output - return EXACTLY this, so panels can be compared:' are obvious places to save words."
  smallest_fix: "prompts/pr04.md:7: add 'The headings of prompt-template.md stay word for word.'"
  disconfirming_test: "Shorten that heading and run pr04.py."
  target_section: "section 4"

- id: FM-6
  severity: MINOR
  evidence: "judges/pr03.py:35 against :49; spec line 179"
  failure: "A cell cut to 160 characters plus ' ...' (up to 164) is red, with the misleading message 'promotion cut at a word'."
  cause: "'cut at a word boundary to at most 160 characters, ending in ` ...`' reads two ways. Line 35 wants the total at 160 or fewer; line 49 allows 162."
  smallest_fix: "prompts/pr03.md:7: 'the 160 characters include the ` ...`; a backtick added for balance may follow.' Change the message at pr03.py:35 to print len(pr)."
  disconfirming_test: "The fixture `'word ' * 120` cut at 160 and then marked is 163 characters."
  target_section: "section 3"

- id: FM-7
  severity: MINOR
  evidence: "judges/pr01.py:6,14,17; spec lines 99-101"
  failure: "A runner that flushes only in its failure branch passes, though a PASS verdict is then not readable at once."
  cause: "The only module whose output releases the marker is a failing one."
  smallest_fix: "Put a passing test_0.py first and make test_a.py wait for a marker written when `PASS .*test_0` is read (otherwise SystemExit('gave up')). Then use `s.find('PASS', i)` at :18 and '2/4 passed' at :21."
  disconfirming_test: "Run the judge on a runner whose only flush is inside `if not ok:`."
  target_section: "section 1"

- id: FM-8
  severity: MINOR
  evidence: "judges/pr03.py:63-68; spec lines 165-169 and 194"
  failure: "PR03 can lose or gain craft-collection T rows, or leave `T<n>` in mechanics.md, and pass."
  cause: "The criterion 'the T rows listed are the same before and after' has no check: line 68 only compares the table with its own count. Nothing tests routed_rows on another prefix, or the reworded sentence."
  smallest_fix: "In pr03.py, write base_text of triage_audit.py and build_feedback_index.py to a temporary folder, run open-rows on the real folder with both, and compare the T lines. Add a `| SW3a | x | gate | keel | routed out to keel |` case for ta.routed_rows, and `check('T<n>' not in text(M))`."
  disconfirming_test: "Set the craft-collection cut to 1 instead of 67 and run only the real-folder lines: still green."
  target_section: "section 3"

- id: FM-9
  severity: MINOR
  evidence: "judges/pr05.py:14-15; spec lines 239-243; plugins/humblepowers/skills/verification-before-completion/references/evidence-fabrication.md:144,157"
  failure: "PR05 can delete the two moved recipes instead of moving them, and the judge stays green."
  cause: "Only the wording section is checked in the reference. 'tail' and 'exit code' are already in that file on the base, so those two keys prove nothing."
  smallest_fix: "pr05.py:15: add `check('$?' in e and 'base commit' in e, 'both recipes moved')`."
  disconfirming_test: "Search the base reference for `$?` and 'base commit'."
  target_section: "section 5"

- id: FM-10
  severity: MINOR
  evidence: "judges/pr06.py:14; ops/times.json:42"
  failure: "A PR06 test that is green on the base passes the judge."
  cause: "The judge skips the red proof because 'the module takes minutes'. test_schema.py, which holds the measurement-skeleton tests, takes 2.6 s; the slowest candidate, test_validate.py, took 108 s against a 300 s limit."
  smallest_fix: "After FM-1's change to common.py:67, call run_test_at_base(tests[0]) in pr06.py:14."
  disconfirming_test: "Add `def test_x(): pass` to test_schema.py and run the judge."
  target_section: "section 6"

- id: FM-11
  severity: MINOR
  evidence: "ops/gate.py:46-47,54; prompts/pr01.md:13"
  failure: "A gate run crashes with JSONDecodeError and reads as a red."
  cause: "All runs share ops/times.json. write_text truncates it before writing, and up to six implementers plus the build session read and write it at once."
  smallest_fix: "gate.py:47: on ValueError use {}. gate.py:54: write only when `not a.only`."
  blast_radius: "ops/gate.py serves every task and the build session; only the scheduling hint changes."
  disconfirming_test: "Truncate times.json to zero bytes and run gate.py with --only."
  target_section: "Gate commands"

- id: FM-12
  severity: MINOR
  evidence: "series.toml:19,38; ops/times.json:64; docs/specs/2026-12-25-feedback-rows.base-gate.md:20"
  failure: "Gates of several PRs run side by side time out and are reported as blocked."
  cause: "One suite alone took 1186 s, and test_owner_acts_gate.py alone 1065 s, against a 3600 s limit per check. Six at once means 30 workers. The rerun of a failed module is 'alone' only within its own gate."
  smallest_fix: "series.toml:3: add 'run at most two gates at a time'. series.toml:19: timeout_seconds = 7200."
  disconfirming_test: "Time two concurrent gates before starting a third."
  target_section: "Gate commands"

- id: FM-13
  severity: MINOR
  evidence: "judges/common.py:76-77; convoy 0.20.0 src/convoy/interface/gate_runner.py:29,181-198"
  failure: "The gate's report of a red judge can omit the FAIL line that made it red."
  cause: "convoy keeps the last 2000 characters of output. The judges print ok and FAIL lines interleaved, and pr02 and pr03 print more than that, so an early FAIL is cut."
  smallest_fix: "common.py done(): print every entry of FAILS again, just before the count."
  blast_radius: "Output of all six judges; no verdict changes."
  disconfirming_test: "Read the `detail` field of a pr03 gate whose only failure is the CHANGELOG check."
  target_section: "Gate commands"

cleared:
  - "Phase selection: `--phase prNN` selects repo-suite-and-gates plus judge-prNN and nothing else (convoy 0.20.0 src/convoy/core/gate.py:165-169; series.toml:36-49). An unknown tag is refused (src/convoy/interface/gate_service.py:837-845)."
  - "Isolation holds: each asset exists outside the worktree (src/convoy/interface/fs_probe.py:53-60). The 3600 s limit is the one the gate reads (src/convoy/core/spec.py:722-731)."
  - "The release-discipline check matches the tool: a leading [Unreleased] is skipped and one unmoved version prints one line (scripts/check_release_discipline.py:94-95,154-159). The pre-commit stage does not run that script, so commits are not blocked (.pre-commit-config.yaml)."
  - "PR03 fixtures agree with section 3 on SW7a, SW10a, SW9b, E3b/E4b/E5b, convoy B38, craft-collection T5a/T70a and the pasted table, traced by hand."
  - "PR03's real-folder count (pr03.py:68) takes the first 'N open row' in the output. No first cell in the craft-collection folder contains that text, so it reads the count line today."
  - "Explicit-call style holds in the test files of PR01 to PR04, so main_calls_every_test is right there."
  - "PR05's 'seven steps' and kept-row checks match the base text, and pr05.py:19 agrees with the brief's commit split."
  - "PR06: the only line over 100 characters is the comment at measurement.yaml:4, so the length check and 'non-comment lines unchanged' do not conflict."
  - "Shared files: only the session-workflow CHANGELOG is edited by more than one task (PR02, PR03, PR04), and the spec already plans that merge. Each worktree has its own index and branch."
```

**Attack 1, judges.** FM-1 is certain, not probable: PR06 cannot go green whatever the implementer writes, because every test module in that folder uses the reflective loop. The repository accepts that idiom itself (`evals/harness/test_red_proofs.py:63,127`). FM-2 is the most likely source of false reds elsewhere. One line per brief prevents most of it without showing the judge. FM-7 to FM-10 are wrong results that would pass; the independent reader in the spec may catch FM-9, but nothing planned is certain to catch FM-7, FM-8 or FM-10.

**Attack 2, briefs.** The file lists match what each judge allows. The gaps are the message file (FM-4), the template headings (FM-5) and the 160-character reading (FM-6).

**Attack 3, collisions.** The stash (FM-3) and the message file (FM-4) can damage another task's work silently. The timing file (FM-11) only causes a false red.

**Attack 4, gate.** Selection is right. What remains is load and the cut report (FM-12, FM-13). The saved base run used 4 workers and `series.toml` asks for 5, so that run did not use the command in the series file.

**Not verified, because it needs execution:**
1. That `cmd.exe` starts the unquoted `C:/.../python.exe` command in `series.toml`. I expect it to work.
2. The judges' behaviour on a real correct branch. The fixtures were traced by hand.
3. The pre-commit hooks under six simultaneous commits. The railform hooks' own code was not read.

**Profile and vocabulary.** The spec header declares no profile, so no sheet was applied. No vocabulary was pasted, so there are no noun findings.

**What clears this.** Fold FM-1 to FM-4 before the implementers start. The MINOR ones are one- to three-line edits to the same files. After the edit to `common.py`, run `main_calls_every_test` once on the unchanged `test_schema.py`.

Unverified-offline: 3
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1
