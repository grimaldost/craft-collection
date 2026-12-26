Spec-hash: 504ab123e9be1a57d23947700fa27bafefeebe95f6a4eb528a1526a37679741c

docs/specs/2026-12-25-feedback-rows.premortem-r7.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

Round 7, over the whole amended text, with the changes since round 6 read as new text. State reviewed: as-design. Directives: `pre-mortem-prompt.md` of keel 0.27.1, with the re-gate posture and the rising bar. The header has no `Profile:`, so no profile sheet applies. No vocabulary findings.

Paths are relative to the root of the spec worktree. `spec:N` is a line of `docs/specs/2026-12-25-feedback-rows.md`. `t9` is `outputs/hook-tests/test_section_9_final_block.py` in the series folder; "the candidate" is `outputs/step-digest.candidate.md` there. I read files only and ran nothing.

**Verdict in short.** The whole text, sections 1 to 12, may be certified once two sentences are added: one in §8 (FM-54) and one in §9 (FM-55). Both are MINOR and need no further round. All fourteen findings of round 6 are resolved, and the departure in FM-46 is right.

**Resolution audit**

| Finding | State | Current text |
|---|---|---|
| FM-40 | RESOLVED | spec:372-374. A bare `pip install x` reaches `blocked_match` unquoted; spec:424 tries `pip install` and `python -m venv` |
| FM-41 | RESOLVED | spec:360, :370-371; both cases are in spec:424 |
| FM-42 | RESOLVED | spec:364-366 (`ssh`), :375-376 (two runs, log read at the end), :404 (`harmless`). One relative of the branch case is left, FM-54 |
| FM-43 | RESOLVED | spec:476, :478; t9:225-237 |
| FM-44 | RESOLVED | spec:473; t9:497-530 cover the wordless parenthesis, the exact text, the order and two lines in one message |
| FM-45 | RESOLVED | spec:444, :454; t9:240-259. The four forms the style teaches all hold a word the detector knows (plugins/session-workflow/hooks/final_block_gate.py:74-84) |
| FM-46 | RESOLVED, with the departure | spec:474; t9:652-676. See below |
| FM-47 | RESOLVED | spec:100, :592-593, :633-636 |
| FM-48 | RESOLVED | spec:475, :478; t9:533-539 |
| FM-49 | RESOLVED | spec:450, :480; t9:639-649 |
| FM-50 | RESOLVED | spec:8, :48, :603-604, :636-637 |
| FM-51 | RESOLVED | spec:395-397, confirmed by your run |
| FM-52 | RESOLVED | spec:353-354 |
| FM-53 | RESOLVED | spec:469, :478; t9:300-306, :542-548 |

**The departure in FM-46.** I accept the reason. My rule let a new question about a neighbouring subject carry an old ask, which hides an open decision; t9:667-676 shows two such cases. The same-ask rule errs the other way: a reworded question is recorded as a second ask, and the old one is still named. If a later closing line fits both, neither closes and the advice names both (spec:473), so nothing leaves in silence. One extra line is the right price.

```yaml
- id: FM-54
  severity: MINOR
  title: "A `cd` into a folder that does not exist stops the command before the blocked call"
  evidence: "spec:360 starts each case in an empty folder. The two runs of spec:375 change only what recorders return, not what bash's own commands return. In `cd a && pip3 install x` (plugins/engineering-discipline/hooks/test_uv_enforce.py:389) the `cd` fails in both runs, so the log stays empty and the loosening counts as harmless. `mkdir -p docs && cd docs && ...` fails too, since `mkdir` is a recorder unless it is on the list of real tools, and so does `source venv/bin/activate && ...`. It is MINOR because a loosening behind `&&` normally also shows with another prefix, such as `echo hi &&` (:120). The bash behaviour is unverified-offline."
  smallest_fix: "spec:360, after 'inside the run folder': 'which holds every folder and file that the generators name to enter or to read, so that a `cd` or `source` before the call does not end the command'. spec:424: add 'when the call follows a `cd`' to the list of regressions."
  disconfirming_test: "Give the harness a candidate that allows `cd a && pip install x` and nothing else new, and see whether it prints a regression or a harmless case."
  target_section: "§8"

- id: FM-55
  severity: MINOR
  title: "After a day, plain progress can still count as the full text"
  evidence: "spec:474 defines 'in full' and adds that until the next owner-typed prompt the two-word rule also counts. When a notice ends the gap there has been no owner prompt since the ask, so read literally the looser rule applies to the one message that must hold everything (spec:477). With 'Should I merge pull request 214 into main now?' on the list, 'The checks of pull request 214 passed.' after 25 hours shares three words and counts as carried in full, once for the gap. The return then does not ask for it. The ask stays on the list and is owed a line at the next prompt, so it is not lost for good, which is why this is MINOR. The gap tests do not see it: their messages hold only PLAIN_END and the exact line (t9:639-649, :652-660)."
  smallest_fix: "spec:474, last sentence: 'Until the next owner-typed prompt, and not after a gap, the present two-word rule also counts for the rest of the text.' Add the case above to t9, ended by a notice."
  disconfirming_test: "Raise the ask, move the ledger 25 hours, send a notice, stop with 'The checks of pull request 214 passed.', and expect the ask to be named."
  target_section: "§9"
```

**What you asked about**

- **§8, the five points.** They agree with each other and with the criterion. With FM-54 folded I see no way for a generated command to reach a real program or write outside the run's folder. The two older baselines are the right ones by the CHANGELOGs: engineering-discipline 0.6.4 is the last change to `uv_enforce`, and session-workflow 0.32.1 changed only a test under `hooks/`, so 0.6.3 and 0.31.3 are the newest that differ.
- **§9.** An open decision now leaves the list by a closing line, as a courtesy, by joining or by a cap, and each of these is printed by `--health`. The remaining silent case is disclosed in spec:490: the last message of a turn can omit an ask that an earlier one carried.
- **The owner's answers.** spec:647 records them with their words and date, and they agree with spec:514 and with points 1, 2, 9, 10 and 11. §12 still waits for its own answer (spec:571, :593).
- **Release plan.** The base of the held changes, the non-goal, the five pull requests plus PR12, and the Definition of Done agree with each other, with CONTRIBUTING and with `scripts/check_release_discipline.py`.

**Smaller notes, not findings**

- §8: the `env` recorder must also skip assignments (`env FOO=1 cat`, test_uv_enforce.py:293), and `sudo -u ci` has an option with a value; if either is run as a program, the case reads as harmless.
- §8: each of the two runs of a case needs its own new folder, or the second sees the files of the first.
- §9: the style does not say that a closing line uses the ask's own words, which spec:473 needs. A paraphrase closes nothing, which is the safe side.
- Amendment: the rebase after the port's release changes the judged commits (spec:633). Say that the gate runs again on the rebased branches.
- spec:663 still says the owner's answer 'does not mention' the temporary folder, although the point is now settled.
- spec:750 lists `SM-21`, an id that nothing in the spec explains.

```yaml
cleared:
  - "§9: t9 calls 69 tests (t9:881-949). The figures of spec:641-643 add up: 69+17+19 = 105, 56+9+17 = 82, 13+8+2 = 23."
  - "§9: the table of spec:432-438 and the pins of t9:764-770 agree word for word, the new 'first screen' cell included, and the candidate holds both."
  - "§9: the present stop list plus the fifteen words of spec:469 satisfies t9:300-306 and t9:487-494."
  - "§8: the ledger lines for FM-18 to FM-22, FM-27, FM-28, FM-35 and FM-39 to FM-42 land on their moved text."
  - "§1 to §7 and §10 to §12: nothing in the changes since round 6 opens a new failure mode."
conditions:
  - "FM-54: in spec:360 the case's folder holds what the generators enter or read; spec:424 gains the case 'after a `cd`'."
  - "FM-55: spec:474 excludes the two-word rule after a gap; t9 gains the progress sentence after 25 hours and a notice."
```

**May the whole text be certified?** Yes, sections 1 to 12, with the two conditions above. Both are edits of at most two lines, and I need no further round to see them folded. The certification block (spec:674-685) still records round 3 and has to be updated to this pass.

Not verified by running: the 105 acceptance tests, whose results I take from spec:641-643, and the exit status of `cd` and `source` in FM-54.

Unverified-offline: 2
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.27.1
