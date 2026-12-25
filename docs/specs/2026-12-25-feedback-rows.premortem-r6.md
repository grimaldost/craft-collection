Spec-hash: c9e66899034cbd1bee462118892cee0b2f1e30d90bbcf5a1b0f36702f74deac7

docs/specs/2026-12-25-feedback-rows.premortem-r6.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

Round 6, over the whole amended text. State reviewed: as-design. Directives: `pre-mortem-prompt.md` of keel 0.27.1, with the re-gate posture and the rising bar. The header has no `Profile:`, so no profile sheet applies. No vocabulary findings.

Paths are relative to the root of the spec worktree. `spec:N` is a line of `docs/specs/2026-12-25-feedback-rows.md`. `t9` is `outputs/hook-tests/test_section_9_final_block.py` in the series folder; "the candidate" is `outputs/step-digest.candidate.md` there. "The gate" is `plugins/session-workflow/hooks/final_block_gate.py`. I read files only and ran nothing. Regular-expression results are traced by hand.

**Verdict in short.** Needs revision.
- FM-31 to FM-38 are resolved. The fold of FM-39 broke the rule it repaired: read literally, §8 now reports a real `pip install` as harmless (FM-40).
- §8 needs three edits before it is built (FM-40 to FM-42).
- §9's exact closing lines are the right design. Four places still lose, skip or freeze an open decision while the text and the 56 tests allow it (FM-43 to FM-46).
- The release plan contradicts the base it gives PR11 (FM-47).
- §7 can be built as written.

**Resolution audit**

| Finding | State | Current text |
|---|---|---|
| FM-31 | RESOLVED | spec:462, :468; t9:413-414, :487-491. No sentence removes an ask any more |
| FM-32 | RESOLVED | (a), (b) by spec:462 and t9:419-420; (c) by the three-word floor, spec:464 and t9:186-194. The new closing rule opens FM-44 |
| FM-33 | RESOLVED | spec:465, :435, :469; t9:197-215, :467-472 |
| FM-34 | RESOLVED | spec:461; t9:320-333 |
| FM-35 | RESOLVED | spec:363-365, :413 |
| FM-36 | RESOLVED | spec:438-439; t9:699-701. A smaller problem remains, FM-49 |
| FM-37 | RESOLVED | spec:421-427 and t9:634-640 agree word for word |
| FM-38 | RESOLVED | spec:467; t9:508-536 |
| FM-39 | (a) PARTIALLY RESOLVED, (b) RESOLVED | (a) spec:360 stops the false regression but creates a false clean, see FM-40. (b) spec:394-395 |

```yaml
- id: FM-40
  severity: MAJOR
  title: "With each argument quoted in the log, `blocked_match` no longer sees `pip install`"
  evidence: "spec:360 wants 'each argument quoted' and spec:366-367 runs the baseline's `blocked_match` on that line. `blocked_match` first replaces every quoted span with a space (plugins/engineering-discipline/hooks/uv_enforce.py:62-64, :250-252, :272), and its patterns need the bare words `pip install`, `poetry add`, `python -m venv` (:40-52). A log line `pip 'install' 'x'` becomes `pip` plus blanks and matches nothing. Only the one-word forms, `pipenv` and `virtualenv`, survive. Every other real loosening is then reported as harmless. The first case of spec:413 would go red if it uses `pip install`, and stay green if it uses `virtualenv`."
  smallest_fix: "spec:360: 'an argument made only of letters, digits and `-_./=:@%+,` is written bare; any other goes between single quotes, with a newline or a single quote inside it replaced'. spec:413: say that the recorder case is tried with `pip install` and with `python -m venv`."
  disconfirming_test: "Call `blocked_match(\"pip 'install' 'x'\")` and `blocked_match('pip install x')`."
  target_section: "§8"

- id: FM-41
  severity: MAJOR
  title: "Nothing keeps a generated command's files inside the run's folder"
  evidence: "spec:358-366 fixes PATH, HOME, stdin and the environment, but not the working folder, and spec:364 refuses absolute paths only for programs. `cat` and `tee` are passed through as real tools (spec:363). The hook's own tests, the natural source of the grid, write by relative and absolute path: `cat > b.md` (plugins/engineering-discipline/hooks/test_uv_enforce.py:177), `cd docs` then `cat > b.md` (:192), and `sudo tee /etc/x` (:377), where the `sudo` recorder runs the real `tee` on `/etc/x`. Started from the repository, as spec:405 asks before each push, the relative ones write into the working tree. A shared folder also lets the file of one case (`x.sh`) be run by a later one, which changes a verdict."
  smallest_fix: "spec:366: 'Each case starts in a new empty folder inside the run folder. A redirection target or file argument that is absolute or holds `..` is an error, exit 2, before anything runs; `/dev/null` and `/dev/stdin` are the exceptions.' spec:413: add a case with an absolute target, and one that shows that the folder the harness was started from is unchanged."
  disconfirming_test: "Run the corpus from a clean clone and read `git status --porcelain --ignored`; grep the generated commands for `> /`, `tee /` and `..`."
  target_section: "§8"

- id: FM-42
  severity: MAJOR
  title: "A real loosening can leave the log without the blocked call, and the case then counts as harmless"
  evidence: "spec:367 calls a case a regression only when the log shows the blocked call. Three shapes hide it. (a) `ssh build-host <<EOF` (test_uv_enforce.py:287): spec:361-362 has the `ssh` recorder 'run the rest', which is the host name; the body, which the remote shell would run, is never run. (b) A branch after a recorder, such as `gh pr view || pip install x`: the recorder's exit status is not given, and with 0 the second half never runs. (c) A background job or `tee >(bash) <<EOF` (:301): bash can exit before that process has logged, so the log is read too early and the result depends on timing. The output list (spec:393-394) has no count for 'loosened and harmless', so nobody would notice. The bash and ssh behaviour is unverified-offline."
  smallest_fix: "spec:361-363: 'A wrapper skips its own options and, for `ssh`, the host; with nothing left it runs `bash` on its stdin.' spec:366: 'Each loosened case runs twice, with recorders that return 0 and then 1, and is a regression when either log shows it. The log is read after every process of the run has ended; if one outlives the time limit, that is a timeout.' spec:393: add 'harmless' to the counts."
  disconfirming_test: "Give the harness a candidate that skips every heredoc body and the three commands above, and see whether each is a regression in ten runs out of ten."
  target_section: "§8"

- id: FM-43
  severity: MAJOR
  title: "An approval written after a label is a 'list heading', so it leaves at the prompt with no trace"
  evidence: "spec:465 lets 'a list heading' leave at the owner's prompt, and the only definition of one is `_LIST_MARKER` (the gate :98-107, used at :283). It also matches a full request: `decisions?`, `approvals? needed` or `your call`, then up to 60 characters. 'Approval needed: delete the old index tonight.' matches it and no other detector, so it is recorded only as a heading. 'Decision: should I merge pull request 214 now?' matches both. An implementer who reuses the pattern drops these at the next prompt. spec:467 counts courtesies, closing lines and cut asks, not headings, so `--health` shows nothing. t9:218-222 tries only 'Open questions for you:', which holds no request."
  smallest_fix: "spec:465: 'A list heading is a label with nothing after its colon. A label followed by a request is an ask and stays.' spec:467: add headings to what is counted and printed. Add both sentences above to t9: after an owner prompt each is still named."
  disconfirming_test: "Stop with 'Approval needed: delete the old index tonight.', send an owner prompt, stop with PLAIN_END, and see whether it is named."
  target_section: "§9"

- id: FM-44
  severity: MAJOR
  title: "The closing rule can close the wrong ask, cannot close some asks, and has no order"
  evidence: "spec:462 closes 'the one ask that has every word of the parenthesis'. (a) A parenthesis with no content word, `Answered (PR): \"yes\"` or `Answered (it): \"ok\"`, has every word in any ask, so with one ask on the list it closes that one. t9:409-421 has no such line. (b) With two asks of t9:187, 'Should I merge now?' and 'Should I merge pull request 214 into main now?', every word of the first is in the second. No parenthesis fits the first alone, not even its own text, so it is never closed and is named after every prompt. t9:451-455 needs an exact-text rule for the wordless ask, and the text gives none. (c) The order inside one message is not given. `Answered (merge pull request 214): \"only after the nightly run\"` followed by 'Should I merge pull request 214 into main tonight?' closes the old ask if closing lines are read first. If the new ask is recorded first, there are two fits, and neither closes."
  smallest_fix: "spec:462: 'A parenthesis with the same text as an ask closes that ask, whatever else it fits; one with no content word closes only so. Closing lines are read against the list as it stood before the message, and before its new asks are recorded.' Add the three cases to t9."
  disconfirming_test: "Send (a), (b) with the ask's exact text, and (c) to the throwaway implementation, and read what the next owner prompt names."
  target_section: "§9"

- id: FM-45
  severity: MAJOR
  title: "The style tells the agent to write questions the gate does not see"
  evidence: "spec:443 says 'the gate sees an ask by its question', and spec:433 asks only for 'a question'. The gate records a question only when it also holds a word addressed to the reader (the gate :74-84, :289-291). 'Delete the old index tonight, or keep it until January?' has none, so it is never listed, named or counted. t9:495 says this of its own second example. The style teaches the unseen shape: its line form is 'delete the old index?' (spec:434, the candidate :81). A new decision written that way is then outside every guarantee of §9, with no trace."
  smallest_fix: "spec:433: 'put as a question to the reader: `Should I ...?`, `Do you want ...?`, `Posso ...?`', with the same words in the style and a pin in t9. spec:443: 'the gate sees an ask by a question addressed to the reader'."
  disconfirming_test: "Stop with 'Delete the old index tonight, or keep it until January? I recommend tonight.', then a notice, then PLAIN_END, and see whether anything is named."
  target_section: "§9"

- id: FM-46
  severity: MAJOR
  title: "After a day, one full question can count as two decisions"
  evidence: "spec:463 defines 'in full' as put again as a question, but not which ask a question carries. A `Still open` line has a one-to-one rule (spec:461); a question has none. The natural reuse is `restated`, two shared words (the gate :304-314). With 'Should I merge the lock change now?' and 'Should I merge the index change now?' on the list, a message after 25 hours that holds only the first shares 'merge' and 'change' with the second. Both count as carried, once for the whole gap, and the second is missing from the one message meant to hold everything. The gap tests use a single ask (t9:539-605) or repeat every ask word for word (t9:608-616), so both readings pass."
  smallest_fix: "spec:463: 'One question carries one ask: the same one by the next rule, else the one it shares most words with, as a line does.' Add the lock and index case to t9, after a gap and after an owner prompt."
  disconfirming_test: "Raise both asks, move the ledger 25 hours, send a notice, stop with only the lock question, and expect the index ask to be named."
  target_section: "§9"

- id: FM-47
  severity: MAJOR
  title: "PR11 has no base that holds both of the things it needs"
  evidence: "spec:100 starts a held change from the `main` of its day, and spec:591-592 puts PR11 after PR02, 'whose text and pins it changes'. The new plan keeps PR02 out of `main`: it waits in the session-workflow pull request (spec:628), which PR09, PR10 and PR11 also join (spec:631-632). From `main`, PR11 would edit a reference without §2's track line, count its word ceiling on the old text and miss §2's pins. The plan also makes the four finished session-workflow changes wait for PR10, which waits for the owner's answers and a run in a real session (spec:513), and it adds commits after the commit that is to end the pull request."
  smallest_fix: "spec:631-632: 'PR09, PR10 and PR11 branch from the rebased session-workflow branch, and its release commit is made after the last of them. One that is not ready when the owner approves the merge goes into the next session-workflow release.' Make spec:100 and :591 say the same."
  disconfirming_test: "Create PR11's branch from the `main` of spec:591 and look for the track line of spec:126-134 in anchor-spec.md."
  target_section: "Amendment; Numbered sections; PR ↔ section manifest"

- id: FM-48
  severity: MINOR
  title: "Joining two asks removes the shorter text with no trace"
  evidence: "spec:462 says only the two closing lines take a decision off the list. spec:464 replaces an ask by a longer one that holds all its words. 'Should I delete the old index?' and a later 'Should I delete the old index backup?' become one entry, and one `Answered` line closes both. spec:467 does not count this."
  smallest_fix: "spec:467: add 'the shorter text of two asks that were joined' to what is counted and printed."
  disconfirming_test: "Raise both, close the second, and look for the first in `--health`."
  target_section: "§9"

- id: FM-49
  severity: MINOR
  title: "The agent is not told how to notice the day, and the advice can undo the rule"
  evidence: "(a) spec:439 rests on hours since the reader last typed. The style names no source for that time, and by default the gate prints nothing (spec:485). (b) When the reader's own prompt ends the gap, 'after the reader last typed' reads as a moment ago, although t9:540-546 wants the full text there too. (c) spec:469 offers all three lines in every advice. After a gap the `Still open` line is not enough (t9:546), so the advice would suggest the form it has just refused, and it is given once."
  smallest_fix: "spec:439: 'The time comes from the clock and the reader's previous prompt; the prompt that ends the gap does not count.' spec:469: 'After a gap the advice asks for each ask in full and offers only the two closing lines.' Pin the second in t9."
  disconfirming_test: "Read the advice that the throwaway implementation prints in test_after_a_day_without_the_owner_the_line_is_not_enough."
  target_section: "§9"

- id: FM-50
  severity: MINOR
  title: "Four lines still describe the plan before the release pull requests"
  evidence: "(a) spec:48 lists 'Any version, tag or release' as a non-goal, while spec:628-630 sets three versions. (b) spec:602 wants CI green 'on the head that was judged'. The judge runs before the release commit (spec:41-42), and PR02 to PR07 have no pull request of their own, so no judged head of a plugin change gets a green CI. (c) spec:8 brings twelve changes to `main` in five pull requests, but PR12 touches no plugin and is in none of them (spec:628-632). (d) CONTRIBUTING.md:276-279 wants a release branch named `release/<plugin>-<version>`, since the release check finds the pull request by that name or by a `release:` title; the plan names neither."
  smallest_fix: "spec:48: 'Any tag or merge; versions only in the release commits of the Amendment.' spec:602: 'on the final head of each of the five, whose only commit after the judged ones is the release commit.' spec:8: 'PR12 goes alone.' spec:628: name the three `release/` branches."
  disconfirming_test: "For each of the twelve changes, name its pull request and the head on which its CI is green."
  target_section: "Header; Non-goals; Definition of Done; Amendment"

- id: FM-51
  severity: MINOR
  title: "Git for Windows has two bash programs, and one adds folders to PATH"
  evidence: "spec:385 says 'the bash of the Git installation'. The installation on this machine has both `bin/bash.exe` and `usr/bin/bash.exe`. The first is a launcher that, as far as I know, puts the installation's own folders in front of PATH. The real `ssh`, `env` and `nohup` of `usr/bin` would then win over the recorders. The PATH case of spec:413 should catch it on Windows, but CI runs on Linux. Unverified-offline."
  smallest_fix: "spec:385: 'its `usr/bin/bash.exe`, not the launcher in `bin`, which changes PATH'."
  disconfirming_test: "Start both with a PATH of one folder and print `$PATH`."
  target_section: "§8"

- id: FM-52
  severity: MINOR
  title: "A failure of the 0.31.0 reader is swallowed and logged outside the run"
  evidence: "spec:352-353 counts readers that raise. `_frozen_acts` catches its own exception and returns no acts (plugins/session-workflow/hooks/owner_acts_gate.py:1400-1412), so the harness cannot count it. It also writes to the hook's real log folder (:1415-1426, :1655-1660)."
  smallest_fix: "spec:352: 'Each side's process has the hook's state folder set inside the run folder, and the failures the hook logs there are part of the count.'"
  disconfirming_test: "Make the frozen copy raise on one command and look at the count and at the user's log."
  target_section: "§8"

- id: FM-53
  severity: MINOR
  title: "`--health`, the only trace of what left, can print nothing; and the short stop words are not listed"
  evidence: "(a) `--health` uses a plain `print` (the gate :440-442). An ask with a character outside the console's code page, such as an arrow, raises, and `main` swallows it (:451-452), so nothing is shown for any session. t9:86-92 reads cp1252 but has only characters it can encode. (b) spec:458 lowers a content word to three letters, while the stop list (the gate :110-174) was made for four. t9:242-248 forces 'the' into it; 'and', 'for' and 'now' are left to the implementer, and one of them is enough for a line to carry the wrong ask."
  smallest_fix: "spec:467: 'what the console cannot encode is printed escaped'. spec:458: 'the stop list gains the three-letter function words of both languages (the, and, for, not, now, you, can, may, que, com, por, uma, dos, das)'. Add an ask with an arrow to a health case."
  disconfirming_test: "Close an ask that holds an arrow and run `--health` under cp1252."
  target_section: "§9"
```

**Your questions on §9**

- **Do the exact lines close FM-31 and FM-32?** Yes. Progress about the subject, a recommendation or a near sentence can no longer remove an ask. What they open is FM-44. The other cost, an answered ask that is named until its line is written, is disclosed in spec:489.
- **Can an open decision disappear without a trace?** Yes, in four ways:
  - an approval behind a label (FM-43);
  - a question without a word to the reader, which is never listed (FM-45);
  - the shorter of two joined asks (FM-48);
  - after a day, from the message only, when one question covers two asks (FM-46).

  A fifth is specified and pinned: once a line has carried an ask, later messages of the same turn may omit it without a word from the gate (t9:375-381). The present gate does the same, so it is not a finding, but the last message, the one the reader sees, can lack it.
- **Would two implementers write two gates?** On most points no; the tests are strong. They would differ on the wordless parenthesis, exact text and order (FM-44), on what a question carries (FM-46), on what a heading is (FM-43) and on the short stop words (FM-53).
- **Do the day-gap rule and the notice rule contradict each other?** Not any more. 'Whatever prompted it' settles the style, and t9:559-596 settles the gate: once per gap, also after a notice, and not lost while work is in flight. What is left is how the agent knows the time and what the advice says (FM-49).
- **Is a rule impossible to follow?** The day-gap rule is hard to follow without a source for the time (FM-49). 'Put as a question' is likely to be followed in a form the gate misses (FM-45).
- **Does the candidate fit?** By reading, it holds every rule that t9 pins and does not look longer than today's style. I did not count its words.

**Release plan**

With `scripts/check_release_discipline.py` the plan works. A skipped number passes, since only an increase is asked (:160-166). A leading `[Unreleased]` is skipped (:94-95), and the release commit gives the top heading. One release pull request per plugin and entries that move under the new heading agree with CONTRIBUTING. The gaps are FM-47 and FM-50.

```yaml
cleared:
  - "§9: the 56 names called at t9:750-805 match the count in spec:636-638, and 45+9+17 = 71 and 11+8+2 = 21 add up to 92."
  - "§9: the present two-word rule does not leak through the exact lines; t9:263-269 and :431-438 force them out of it."
  - "§8: the ledger lines for FM-18 to FM-22, FM-27, FM-28, FM-35 and FM-39 land on their text."
  - "§8: `needs: [railform, plugins, release-discipline, hook-differential]` fits .github/workflows/ci.yml:59-68, and a job skipped on a push counts as passing."
  - "§7: no new finding; its text and criterion agree."
  - "§10, §11, §12: no new finding beyond PR11's base (FM-47)."
  - "Sections 1 to 6: the amendment changes only the T71b sentence, and it is correct."
```

The certification block (spec:669-680) still records round 3. It does not cover the amended text until a later pass certifies it.

Not verified by running: the 92 acceptance tests; the bash, `ssh` and process-substitution behaviour in FM-42; the effect of `sudo tee /etc/x` in FM-41; and the PATH of the Git launcher in FM-51.

Unverified-offline: 4
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1
