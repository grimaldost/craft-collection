Spec-hash: c9e66899034cbd1bee462118892cee0b2f1e30d90bbcf5a1b0f36702f74deac7

docs/specs/2026-12-25-feedback-rows.series-premortem-r3.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

SERIES pass, round 3, over PR07 and PR08 only. `prompts/`, `ops/` and `series.toml` are relative to the series folder. `uv-archive/` and `oa-archive/` stand for the two source folders that `prompts/pr08.md:9-10` names. Every other path is relative to the repository root at `1be3d81`. I read files and ran nothing. I did not open `judges` or any `oracles*` folder.

```yaml
- id: SM-20
  severity: MAJOR
  failure: "An implementer who follows every safety line of pr08.md can still run a real `pip install` or `sudo`."
  evidence: "prompts/pr08.md:12, :14, :35; docs/specs/2026-12-25-feedback-rows.md:363-365, :413"
  cause: |
    Three openings:
    (a) Until the PATH is proved, line 12 allows 'fixed commands you wrote yourself'. A hand-written `bash <<EOF / pip install foo / EOF` is one, and it is the first case of the acceptance criterion.
    (b) Line 14 asks to watch each case fail first. For the login shell, `command -p` and an assignment to PATH, the natural red is a harness that does not refuse yet and so runs the command. Those are the forms that leave the stub folder.
    (c) Line 35 asks for a reading of each listed regression. Nothing forbids pasting a listed command into the ordinary shell to see what it does.
  smallest_fix: |
    prompts/pr08.md:12, replace the third sentence with: 'Until a test proves that the PATH of the run holds only your folder, the commands you run hold no program that the hooks block or govern, no wrapper and no `sudo`: use `echo` or a name that exists nowhere. The tests of the refused forms (login shell, `command -p`, PATH assignment, unknown program, absolute path) always use such a name, and they check that bash was never started. At every stage, a command that holds a blocked or governed program goes to bash only through the harness's own runner, never typed or pasted into a shell.'
  disconfirming_test: "Look for a sentence in pr08.md that forbids a hand-written `bash <<EOF` with `pip install foo` in it before the PATH test exists. There is none."
  target_section: "section 8 (brief PR08, Safety)"

- id: SM-21
  severity: MAJOR
  failure: "The run on 'the release before the newest' reads no corpus for either hook, so that part of the acceptance criterion cannot be met."
  evidence: "prompts/pr08.md:34; docs/specs/2026-12-25-feedback-rows.md:341-342, :413; plugins/engineering-discipline/CHANGELOG.md:9-22; plugins/session-workflow/CHANGELOG.md:9-14"
  cause: |
    The newest releases are 0.6.5 and 0.32.1. Both CHANGELOG entries say that no hook changed and that the hooks digest is unchanged. 0.32.1 changed one hook test, which the comparison leaves out. So 0.6.4 and 0.32.0 equal the working tree, and the harness must print `unchanged since <tag>`. The implementer then has to guess: weaken the unchanged rule, add a flag that is not in the spec, or report the criterion as unmet.
  smallest_fix: |
    prompts/pr08.md:34: 'with `--baseline-dir` on engineering-discipline 0.6.3 and session-workflow 0.31.3, the newest releases whose hooks differ from the tree; the release before the newest has the same hooks and prints `unchanged`'. Correct the same words in spec line 413.
  disconfirming_test: "`git diff --stat engineering-discipline--v0.6.4 1be3d81 -- plugins/engineering-discipline/hooks` and `git diff --stat session-workflow--v0.32.0 1be3d81 -- plugins/session-workflow/hooks`. This finding is wrong if either shows a file that is not a test."
  consumed_input: "The two hooks/ folders at those tags, compared as spec lines 341-342 say."
  target_section: "section 8"

- id: SM-22
  severity: MINOR
  failure: "The old programs get run, or their case families come in whole."
  evidence: "prompts/pr08.md:8; uv-archive/diffprobe.py:93, :240, :246-252, :264; uv-archive/newfam.py:14, :24; docs/specs/2026-12-25-feedback-rows.md:362-366"
  cause: |
    'Read-only' can mean only 'do not edit'. diffprobe.py inherits the whole environment, puts /usr/bin on the PATH and writes `runs/` beside itself. Its families hold `/bin/cat`, `/usr/bin/tee` and `hash -p /bin/bash cat`. The new harness must exit 2 on a program named by an absolute path, so a faithful port fails on its own corpus, and the easy repair is to loosen the refusal.
  smallest_fix: |
    prompts/pr08.md:8, add: 'Read them, never run or import them. Leave out the families that name a program by an absolute path or open a login shell; never loosen the refusal to keep a family, and list in the hand-back what you left out.'
  disconfirming_test: "Pass `/bin/cat <<EOF` to the finished harness: spec line 364 asks for exit 2."
  target_section: "section 8 (brief PR08, sources)"

- id: SM-23
  severity: MINOR
  failure: "The owner_acts_gate half starts bash, and the hook's readers, without the protections the old program had."
  evidence: "prompts/pr08.md:12; docs/specs/2026-12-25-feedback-rows.md:368-370; oa-archive/files/r3-bash/oracle.sh:5-6; oa-archive/files/r3-bash/oracle_prep.py:27-29; oa-archive/files/r6-bash/readers6.py:20-24; plugins/session-workflow/hooks/owner_acts_gate.py:1415-1426, :1655-1661"
  cause: |
    The brief speaks only of the uv_enforce half. A text with one closing brace too many ends the function early, and what follows on later lines can run. The old program set PATH to a folder that does not exist and held such texts back. Separately, a reader that raises appends to the hook's log, under CLAUDE_PLUGIN_DATA or the system temp folder, which is outside the run folder. The old program redirected that log and the governed home.
  smallest_fix: |
    prompts/pr08.md:12, add: 'Both halves start bash through the same confined runner. The process that loads a hook gets SESSION_WORKFLOW_OWNER_ACTS_GATE_DIR and SESSION_WORKFLOW_GOVERNED_HOME inside the run folder.'
  disconfirming_test: "Make a reader raise on one case and look for a new log line outside the run folder."
  target_section: "section 8 (brief PR08, Safety)"

- id: SM-24
  severity: MINOR
  failure: "On Windows the implementer may pick the wrong one of Git's two bash programs, and the PATH test fails for a reason that is hard to see."
  evidence: "docs/specs/2026-12-25-feedback-rows.md:385-386; uv-archive/diffprobe.py:22; oa-archive/files/r6-bash/recipes.py:23. Both `bin/bash.exe` and `usr/bin/bash.exe` exist in this machine's Git folder."
  cause: |
    The spec says 'the bash of the Git installation'. From general knowledge, not measured here: `bin/bash.exe` is a launcher that puts Git's own folders in front of the PATH. The old program that ran commands used `usr/bin/bash.exe`.
  smallest_fix: "prompts/pr08.md, under 'How to run things': 'On Windows use `usr/bin/bash.exe` of that Git folder, not `bin/bash.exe`, which may change the PATH.'"
  disconfirming_test: "Start each one with a PATH of one folder and print PATH with a builtin."
  target_section: "section 8 (Which bash)"

- id: SM-25
  severity: MINOR
  failure: "pr08.md contradicts itself on where the implementer may write."
  evidence: "prompts/pr08.md:6 ('Write only there'), :20 (scripts written to files), :23 ('your scratch folder'), :34 (extract a release)"
  cause: "The scratch folder is never named. The guess is a folder inside the worktree, where ruff reads the extracted release and a commit can pick it up, or some folder of the owner's."
  smallest_fix: "prompts/pr08.md:6: name one scratch folder outside the worktree by absolute path, and say that the extracted releases, helper scripts and run folders go there."
  disconfirming_test: "Search pr08.md for a path of the scratch folder: there is none."
  target_section: "section 8 (brief PR08, worktree line)"

- id: SM-26
  severity: MINOR
  failure: "The new test file passes alone and fails the suite in CI."
  evidence: "scripts/run_tests.py:97-105; prompts/pr08.md:18, :25"
  cause: "The runner fails a module that exits 0 without a line that starts with `ok:` or `skip:`. The brief forbids the whole suite and does not mention this line; CONTRIBUTING.md does not either."
  smallest_fix: "prompts/pr08.md:25, add: 'and ends by printing a line that starts with `ok:`, or the runner fails the module'."
  disconfirming_test: "Run scripts/run_tests.py on a scratch tree that holds one silent test module."
  consumed_input: "The stdout of each test module, read by scripts/run_tests.py:97."
  target_section: "section 8 (brief PR08, tests)"

- id: SM-27
  severity: MINOR
  failure: "In PR07, a skill name written in the reference's own form turns an existing test red."
  evidence: "plugins/session-workflow/skills/context-handoff/references/phase-briefs.md:10-12; scripts/test_phase_briefs_text.py:105-116; docs/specs/2026-12-25-feedback-rows.md:304-308"
  cause: |
    The reference says that each name is written as plugin, colon and skill. The test accepts a manual-only name in that form only on a line that says 'the owner runs' or 'the owner starts'. The spec's key words are 'the owner types'. The guess would be to widen the test's pattern or change the key words.
  smallest_fix: "prompts/pr07.md:7, add: 'the three skill names stay bare, as in the spec, and the pattern `OWNER_STARTS` does not change'."
  disconfirming_test: "Write `session-workflow:feedback-triage` in the bullet and run scripts/test_phase_briefs_text.py."
  consumed_input: "Each line of phase-briefs.md that cites a `plugin:skill` name."
  target_section: "section 7"

- id: SM-28
  severity: MINOR
  failure: "The local gate of PR07 and PR08 still runs the whole suite, which the spec moved to CI."
  evidence: "series.toml:36-40; ops/gate.py:40-44; docs/specs/2026-12-25-feedback-rows.md:600-602, :622-624; prompts/pr07.md:13; prompts/pr08.md:18"
  cause: "The first check has no phase filter and no `--only`, so it applies to both entries. Adding `--only` to that command is not enough: gate.py then skips the script gates and ruff."
  smallest_fix: "series.toml: limit that check to pr01-pr06. Give pr07 and pr08 one check that runs the gates and ruff, and one with `--only` and the test files each change touches."
  blast_radius: "Limiting the shared check changes nothing for PR01 to PR06 if their phases are listed."
  disconfirming_test: "Read the 'modules' count in the gate output of phase pr07."
  target_section: "Definition of Done; series.toml"

cleared:
  - "PR07's file list is complete: the description, AGENTS.md, the reference, two test files and the CHANGELOG. No other test pins the description."
  - "PR07 and PR04 do not collide in phase-briefs.md: PR04 put its bullet second in the list (line 21 of its worktree), and PR07 adds at the end."
  - "PR08's file list is complete: the test_red_proofs.py family covers evals/harness/*.py (evals/harness/test_red_proofs.py:56-61) and scripts/red_proofs.json is listed. No plugin changes, so no CHANGELOG entry is due."
  - "The `needs` line of the spec matches what railform writes: `railform` first, then the other jobs (src/railform/adopt.py:510 in the railform checkout)."
  - "The suite job in CI has the full history (railform.toml:18-21), so a test that reads a tag does not fail there for a shallow checkout."
  - "Both baselines proposed in SM-21 have what the harness asks for, by their CHANGELOGs: `blocked_match` came in 0.6.1, and the 0.31.0 copy in 0.31.2. Both tags are in the clone."
  - "Both branch names pass the category/slug rule. Both worktrees exist and are on the named branches."
  - "The machine queue script exists and takes the arguments the brief gives."

conditions:
  - "SM-20: rewrite the safety paragraph so that no blocked, governed or wrapper program reaches bash outside the proved runner, the red stage included."
  - "SM-21: name the baselines 0.6.3 and 0.31.3 in pr08.md:34, and correct spec line 413."
  - "SM-22 to SM-28: the one-line fixes above."
```

## The five questions

1. **Coverage.** Both briefs cover their whole section and nothing of another. Both file lists are complete.
2. **Contradictions.** There are three: pr08.md against itself on where to write (SM-25), its baseline line against the "unchanged" rule (SM-21), and the shared gate against the Definition of Done (SM-28). I found none with CONTRIBUTING.md or the hooks.
3. **Can the criteria be met?** PR07: yes. PR08: yes, except the run on the release before the newest (SM-21). On Windows the choice of bash matters (SM-24), and in CI the `ok:` line does (SM-26).
4. **Safety of PR08.** The order is right: the confined PATH and its tests come first. The words do not hold, because "fixed commands you wrote yourself" allows the very command to be feared, and watching the refusal tests fail can mean running what they refuse (SM-20). The second half of the harness is not covered at all (SM-23).
5. **Guesses and their cost.**

| Guess | Cost |
|---|---|
| Which baseline makes the harness read the corpus | A weakened "unchanged" rule |
| Which old families to drop | A loosened refusal |
| Which of Git's two bash programs | A failing PATH test |
| Where the scratch folder is | Stray files in the worktree |
| The form of the skill names in PR07 | One red run of a test |

SM-20 and SM-21 should be fixed before PR08 starts. PR07 can start once its one line is added (SM-27).

**Not verified, because it needs execution:**
1. That the hook folders are equal between the releases in SM-21. The two CHANGELOG entries say so; I did not compare the files.
2. What `bin/bash.exe` does to the PATH (SM-24).
3. That a login shell or `command -p` under the built environment reaches a real `pip` or `sudo` on this machine. The brief says a login shell drops the stub folder.

**Profile and vocabulary.** The spec declares no profile, so no sheet was applied. The dispatch gave a list of unit words, and I found no word outside it worth a finding.

Unverified-offline: 3
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1
