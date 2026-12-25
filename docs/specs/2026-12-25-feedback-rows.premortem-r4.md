Spec-hash: 511ea64dc82196f3d021637343753b0df2911c1f26233fa901eac058aeecf512

docs/specs/2026-12-25-feedback-rows.premortem-r4.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

Round 4, over the amendment, **without section 9**. This report replaces the one I handed back earlier: your change of scope reached me after I had sent it. Save this one and discard the other. FM-23 and FM-29 were about section 9; they are withdrawn here and their numbers are not reused.

Directives: `pre-mortem-prompt.md` of keel 0.27.1, with the re-gate posture and the rising bar. The header has no `Profile:`, so no profile sheet applies. I used the pasted vocabulary and have no noun findings.

Paths are relative to the root of the spec worktree. `spec:N` is a line of `docs/specs/2026-12-25-feedback-rows.md`. `t10` and `t11` are the acceptance test files of sections 10 and 11 in the series' `outputs/hook-tests`. I read files only and ran nothing. Statements about bash, `sudo` and `ssh` are tagged unverified-offline.

**Verdict in short.** The verdict covers the spec without section 9, its tests and its open points 1 to 5. §7 can be built as written. §8 needs five edits before it is built, because as specified it can pass a real loosening and can block every pull request for a loosening made on purpose. §11 needs one edit that prevents lost state. The rest is minor.

**Resolution audit.** FM-17 is RESOLVED (spec:78). FM-1 to FM-16 stay RESOLVED: the ledger lines (spec:552-568) still land on their text, and the amendment changes none of it. The T71b edit (spec:257-259) is correct and breaks nothing in §5.

```yaml
- id: FM-18
  severity: MAJOR
  title: "§8 drops real loosenings as 'syntax errors'"
  evidence: "spec:336-337 says a command that bash refuses as a syntax error 'cannot run'. That is false for multi-line text: bash reads and runs one complete line at a time, so `bash <<EOF / pip install x / EOF / )` runs pip and then reports the error. For owner_acts_gate the error can come from the function wrapper itself: an unterminated heredoc is valid on its own, but inside `f() { ... }` it swallows the closing brace. These shapes are in the present tests: plugins/engineering-discipline/hooks/test_uv_enforce.py:202 (unterminated) and :305 (text glued to the terminator). Bash behaviour is unverified-offline."
  smallest_fix: "spec:336-337: 'The run decides first: if a stub ran in a blocked form, it is a regression whatever bash printed. A case counts as a syntax error only when bash refuses it and nothing ran. For owner_acts_gate, a command that only the function form refuses is one bash cannot settle, so it is a regression.' Add both shapes to the acceptance criterion."
  disconfirming_test: "Run `bash -c $'echo ran\\n)'` and see whether `ran` prints. Define a function whose body ends in an unterminated heredoc and see whether bash refuses it."
  target_section: "§8"

- id: FM-19
  severity: MAJOR
  title: "The stub cannot give the evidence the verdict needs"
  evidence: "spec:330-332: the stubs 'only print their name', yet a case is a regression when a stub ran 'in a blocked form'. The name does not tell `pip install` from `pip list`, and the hook blocks by form (plugins/engineering-discipline/hooks/uv_enforce.py:40-52). Printed output is also lost when the command redirects or pipes it, and redirections are part of the corpus. The result is a loosening reported as harmless."
  smallest_fix: "spec:330-332: 'stubs that append their name and arguments to a log file outside the run folder, by absolute path. The form is blocked when the baseline's `blocked_match` matches that name and arguments.' Add a test whose blocked program has its output sent to /dev/null."
  disconfirming_test: "Give the harness a candidate that allows `bash > /dev/null <<EOF / pip install x / EOF` and see whether it reports a regression."
  target_section: "§8"

- id: FM-20
  severity: MAJOR
  title: "Generated commands can reach real programs, and the case then reads as harmless"
  evidence: "spec:330 says only that PATH 'starts with' stubs, so any program without a stub is the real one. The hook's own tests, the natural source of the wrapper grid, hold `ssh build-host <<EOF`, `sudo bash <<EOF` and `cat <<EOF | sudo -u ci bash` (plugins/engineering-discipline/hooks/test_uv_enforce.py:287, :292, :299). `sudo`, `env -i` and a login shell replace PATH. On a CI runner with passwordless sudo that is a real `pip install` as root. On a developer's machine it is a password prompt or a network call. In both the stub never runs, so the loosening is not reported. Stdin is not specified either, so a command that reads it waits until the time limit and becomes a false regression (spec:336). `sudo` and login-shell behaviour is unverified-offline."
  smallest_fix: "Add to spec:330: 'PATH holds only the stub folder, which has a stub for every program name the generators emit and links to a closed list of real tools (bash, sh, cat, tee and the like). Wrappers that change PATH or leave the machine (sudo, env, ssh) are stubs that run the rest under the same PATH. A generated name in neither list is an error, exit 2. Stdin is empty, HOME is the run folder, and the environment is built, not inherited.'"
  disconfirming_test: "In a throwaway container, run `sudo bash <<EOF / command -v pip / EOF` with a stub folder first on PATH and read which pip is found."
  target_section: "§8"

- id: FM-21
  severity: MAJOR
  title: "No way to accept an intended loosening, so `gate` stays red for everyone"
  evidence: "spec:346 exits 1 on any regression and spec:349 makes `gate` need the job. The baseline is the last release tag, so after such a change merges, every later pull request is red too, the release one included. This has happened: 0.6.1 let `cat > x.sh <<EOF ... EOF` then `bash x.sh` pass on purpose (plugins/engineering-discipline/CHANGELOG.md:95-97). spec:359 speaks of regressions 'a person has explained in the pull request', but the job cannot read that. Two more cases are red without being a loosening. (a) A lost `shell-write` act, which the hook only logs and never denies (plugins/session-workflow/hooks/owner_acts_gate.py:1810-1811). (b) A corrected over-match inside a quoted wrapper argument (owner_acts_gate.py:1469-1486): `declare -f` prints quoted text unchanged, so the baseline finds the same false act again."
  smallest_fix: "Add to §8: 'An accepted loosening is one entry in a tracked file beside the harness: hook, baseline tag, the exact command or a named generator class, and the reason. Accepted cases are counted and printed, and an entry whose baseline tag is no longer the baseline is an error. Lost acts of the `shell-write` arm are counted and shown, never a failure.' Test an accepted case and a stale entry."
  blast_radius: "The required `gate` status of every pull request in the repository."
  consumed_input: "`gate` reads `needs.*.result` (.github/workflows/ci.yml:61-68), so an exit 1 of the harness is a red gate."
  disconfirming_test: "Run the 0.6.1 loosening against the 0.6.0 folder and look for any route in §8 to a green job."
  target_section: "§8"

- id: FM-22
  severity: MAJOR
  title: "A half-loaded side compares as if it were whole"
  evidence: "spec:322-327 treats only a missing function as 'does not load', but the hook fails open on its imports. (a) If `governed_home` or `prompt_kind` does not import, GOVERNED_FILES is empty and `main` returns before deciding, so the hook allows everything (owner_acts_gate.py:127-134, :1993), while `_frozen_acts` and `read_shell_acts` still find acts of families 2 to 4. The harness is green with the gate off. (b) If the 0.31.0 copy does not load, `_frozen_acts` returns an empty list and raises nothing (:1400-1412). On the baseline side that removes acts and hides losses. (c) `read_shell_acts` may raise. The hook then keeps the 0.31.0 verdict (:1873-1876), and the spec does not say what the harness does. (d) 'Empty corpus' is an error, but a corpus on which the baseline blocks nothing is not, and it passes."
  smallest_fix: "spec:322-327: 'For owner_acts_gate a side loads only when GOVERNED_FILES is not empty and `_frozen_reader()` returns a module. A reader that raises on a command gives no acts for it, as in the hook, and is counted and printed. A corpus on which the baseline finds nothing to block is an error, exit 2, and the baseline's block count is printed beside the count read.' Add tests for a side without `governed_home.py` and one without the 0.31.0 copy."
  disconfirming_test: "Delete `governed_home.py` from a candidate copy: the hook denies nothing. See whether the harness exits 2."
  target_section: "§8"

- id: FM-24
  severity: MAJOR
  title: "`--set-cursor` silently drops every old line that has no id"
  evidence: "spec:439 accepts losing old bullets with no id 'as a hand edit would', but spec:429 refuses other losses and this one exits 0 with no message. Point 15 (spec:524) sends exactly those anchors to this arm: on the Cursor of spec:413 (`- Passo 25: novo`, `- Passo 24: antigo`) every old entry disappears. Prose is lost too, and the risk does not name it: the reference puts the unanswered question for verbatim re-ask in the Cursor (plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md:58-62). Where an entry ends is also undefined (an unindented line after a bullet, a blank line), as are an id both kept and folded, and a nested bullet with no id. No case in t11 covers any of these."
  smallest_fix: "spec:428-429 and :439: 'Old lines that belong to no entry and are not in the new text move, word for word, with the folded entries; with no tail marker the arm exits 2. An entry is its bullet and the indented lines after it. Only top-level bullets need an id. An id both kept and folded is refused.' Add t11 cases for a `Passo N` Cursor and for a prose line."
  disconfirming_test: "Specify the `Passo` case in t11: write the two bullets, run `--set-cursor` with one new entry, and expect both old lines in the file."
  target_section: "§11"

- id: FM-25
  severity: MINOR
  title: "§10's rule text says the opposite of two tests, and misses two false refusals"
  evidence: "(a) spec:394 resolves a relative target against the payload's cwd, but t10:222 (`cd sub && cd .. && ls` passes) needs the folder the previous `cd` reached, as the present loop does (plugins/session-workflow/hooks/series_guard.py:488). (b) spec:395 refuses any `cd` that leaves the start folder, but t10:267-270 passes one inside the payload's cwd. That rule is only in point 7 (spec:513), although spec:500 says the text above takes each recommendation. (c) Links: `resolve_dir` normalizes text only (series_guard.py:416), so where the harness records the real path of a linked folder, `cd` by the linked name into the start folder itself is refused. t10:124 resolves its temporary folder, which hides this. (d) Folders the owner added to the session are refused, and Risks does not say so."
  smallest_fix: "spec:394-395: 'A relative target resolves against the folder the previous `cd` reached, first the payload's cwd. A target inside the payload's cwd also passes. Folders are compared after resolving links, with the system's case rule.' Name added folders under Risks."
  disconfirming_test: "Add a t10 case with a link to the start folder as the `cd` target."
  target_section: "§10"

- id: FM-26
  severity: MINOR
  title: "Three open points are the owner's choices, and the text already takes them"
  evidence: "Point 10 applies an active refusal to every subagent call on a behaviour 'said to be' true (spec:516). Point 11 decides between a row that exempts a temporary folder and the owner's answer, which does not mention it (spec:517). Point 12 makes turning off the `cd` rule turn off the series rule too (spec:518). spec:459 holds PR10 only for the port's release, not for an answer."
  smallest_fix: "spec:500: 'Points 10, 11 and 12 wait for the owner's answer before PR10 is built; the other points of §10 and §11 are defaults the implementer follows.'"
  disconfirming_test: "Find a recorded owner answer for points 10, 11 and 12."
  target_section: "Open points of the held sections"

- id: FM-27
  severity: MINOR
  title: "PR08 must edit `scripts/red_proofs.json`, and nothing says so"
  evidence: "evals/harness/test_red_proofs.py:56-61 globs `evals/harness/*.py`, so both new files fail the suite until they are classified. spec:476-477 mentions the registry only for renamed tests."
  smallest_fix: "spec:352: 'Both files are classified in `scripts/red_proofs.json`: the harness under proofs, the corpora under exempt.'"
  consumed_input: "`shipped_scripts` in evals/harness/test_red_proofs.py:66-75 reads the file names under evals/harness."
  disconfirming_test: "Run test_red_proofs.py on the PR08 branch before the registry edit."
  target_section: "§8"

- id: FM-28
  severity: MINOR
  title: "What a green harness does not cover is not said"
  evidence: "spec:324-327 does not name the dialect, and the check by bash can only serve bash. The PowerShell reading is not compared, though the hook decides on it (owner_acts_gate.py:1600). A change from `shell` to `shell-write` is invisible, because (family, key) drops the arm that decides between deny and log (:1810). The rule that authorizes an act is not compared, and neither is a reader that became slow. spec:345 offers `--sample` without saying that CI does not use it. `__pycache__` in the working tree would defeat `unchanged since` on a developer's machine."
  smallest_fix: "spec:324-327 and :348: 'The bash reading only. An act is (family, key, denied or only logged). CI runs without `--sample`. Files git ignores are left out of the folder comparison. The harness prints that PowerShell, the authorizing sentence and the time limit are not compared.'"
  disconfirming_test: "Change one act's arm to `shell-write` in a candidate and see whether the harness reports it."
  target_section: "§8"

- id: FM-30
  severity: MINOR
  title: "Text left behind by the amendment"
  evidence: "spec:27 still says nineteen rows in six changes; the header and manifest now give twenty-one rows in the eight changes built now. spec:98 says every branch starts at `1be3d81`, against spec:459 for the held changes. spec:100 gives the CHANGELOG rule to PR02 to PR06 only, so PR07, PR10 and PR11 have none. t11:267 requires the reference and the recipe to name `--set-cursor`, which spec:433 does not say. PR11 must also change the text pins PR02 adds."
  smallest_fix: "spec:27: 'Twenty-one rows land as eight changes now; the held sections land later.' spec:98: add 'the held changes from the port's release'. spec:100: 'In every PR that touches a plugin'. spec:433: add 'both texts name `--set-cursor`, and PR02's pins on the two shapes change here'."
  disconfirming_test: "Count the rows per section against the header."
  target_section: "Goal; Numbered sections; §11"
```

**Your questions on §8**

- **Can it pass while a loosening ships?** Yes.
  - Cases dropped as syntax errors: FM-18.
  - Evidence lost or never produced: FM-19 and FM-20.
  - A half-loaded side, or a corpus that blocks nothing: FM-22.
  - Sampling: FM-28.
  - A wrong tag is not a real risk. The rule is precise and the tags exist. I would add that "newest" means by version number, not by text order.
  - A sibling loaded from the other folder is not a risk either, given separate processes. The owner gate puts its own folder first (`owner_acts_gate.py:123`) and loads the 0.31.0 copy by path (`:1342`). `uv_enforce` has a plain `import hook_log` (`:23`), so the loader must put that folder on the path.
- **Can it be red without a loosening?** Yes: a corrected over-match, a lost act that is only logged, or a command waiting on stdin (FM-20, FM-21).
- **Are the two private functions equivalent to `_decide_shell`?** For the set of acts, yes. `_decide_reading` decides the 0.31.0 acts and then the new ones by the same (family, key) (`:1862-1878`). For the decision, no: the arm, the failed-import exit, the reader that raises and the time limit all differ (FM-22, FM-28).
- **Does "bash's own reading" hold for wrappers and nested shells?** For prefix words such as `sudo -u` and `env`, yes. For quoted nested commands, no: `declare -f` prints the quoted text as it is, so it confirms nothing about the inner command (FM-21). The spec should also say that the placeholder names are changed back before the baseline reads the text; otherwise the baseline can find no act at all.
- **Is running the commands safe?** Not as specified (FM-20).
- **Does the `gate` dependency fit?** Yes. `railform adopt` builds the list as `railform`, then every job outside its markers in file order. With the new job placed after `release-discipline`, the line is `needs: [railform, plugins, release-discipline, hook-differential]`. A job skipped on a push counts as passing, as `release-discipline` does today (`ci.yml:35-37`). CONTRIBUTING.md:67 says `gate` needs every other job, so listing the new one there is enough.

**Your questions on §10 and §11**

- **What is left to the implementer?** The end of an entry and lines with no id (FM-24), and link and case comparison (FM-25).
- **Which risks are missing?** Refusals through links and in added folders (FM-25), and old Cursor prose lost by `--set-cursor` (FM-24).
- **Do the tests match the text?** The recorded base runs match the counts in spec:494-496 for these two sections (7 fail and 7 pass, 13 fail and 2 pass). The mismatches are the two in FM-25 and the `--set-cursor` naming in FM-30.
- **Is a decision taken for the owner?** Points 10, 11 and 12 (FM-26). The others in points 6 to 16 are technical defaults.

**Do §2 and §11 contradict each other?** No. §2 says that one shape for both cases is an open decision (spec:131-132). §11 takes that decision later and names what it replaces (spec:433). The order PR02 then PR11 is in the manifest (spec:459-460). Only the pins in FM-30 need a sentence.

```yaml
cleared:
  - "§7: the three skills the bullet names are exactly session-workflow's skills with the flag (consolidate-knowledge/SKILL.md:4, evaluate-skill/SKILL.md:4, feedback-triage/SKILL.md:21). `anchor.md` also has it but is a command."
  - "§7 and §4 insert at different places in the same list: the PR04 worktree adds its bullet after the first one, and §7 puts its bullet at the end."
  - "§8: `_frozen_acts` and `read_shell_acts` exist at the base, and by the CHANGELOG the 0.31.0 copy ships since 0.31.2, so the release before the newest (0.32.0) has it."
  - "§8: the baseline tags session-workflow--v0.32.1 and engineering-discipline--v0.6.5 exist in the workspace clone."
  - "§10: the anchors :395, :419, :482 and :640 of series_guard.py are right, and so is the count of one changed test and three others."
  - "§10: the two README files and `hooks.json` do describe the guard today (README.md:132-133, plugins/session-workflow/README.md:231-249), so the three texts §10 names are the right ones."
  - "§11: the anchors :156, :482, :501 and :1210 of anchor_inject.py are right. In the plugins' Markdown outside the CHANGELOG, only anchor-spec.md and commands/anchor.md teach the `Step N` shape, and §11 names both."
```

The certification block (spec:527-538) still records round 3. It does not cover the amended text until a later pass certifies it, and section 9 needs its own round.

Not verified by running: the bash parsing claims in FM-18; the PATH behaviour of `sudo` and login shells in FM-20; the 29 acceptance tests of sections 10 and 11, whose saved output I read; and the length of the `feedback-triage` description after PR07 against the 1,536-character cap (`scripts/validate_plugins.py:39`).

Unverified-offline: 4
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1 (covers the spec without section 9)
