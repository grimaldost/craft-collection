Spec-hash: db5893b08475f22dca7e016dca455efd039c460d875cd71be2f02e0b2dd5517a

docs/specs/2026-12-25-feedback-rows.premortem-r5.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

Round 5, over the whole text, section 9 included. State reviewed: as-design. Directives: `pre-mortem-prompt.md` of keel 0.27.1, with the re-gate posture and the rising bar. The header has no `Profile:`, so no profile sheet applies. No vocabulary findings.

Paths are relative to the root of the spec worktree. `spec:N` is a line of `docs/specs/2026-12-25-feedback-rows.md`. `t9`, `t10` and `t11` are the acceptance tests in the series' `outputs/hook-tests`; "the candidate" is `outputs/step-digest.candidate.md`. "The gate" is `plugins/session-workflow/hooks/final_block_gate.py`. I read files only and ran nothing.

**Verdict in short.** Ten of the eleven audited findings are resolved and one is partly resolved: §8 still lets a login shell leave the stub folder (FM-35). §7, §10, §11 and §12 have no new finding. §9 has four rules that lose an open decision or fill the list with noise while all 43 tests pass. Each needs one or two sentences and a test.

**Resolution audit**

| Finding | State | Current text |
|---|---|---|
| FM-18 | RESOLVED | spec:364-367; both shapes are in the criterion, spec:405 |
| FM-19 | RESOLVED | spec:354-360; one detail in FM-39 |
| FM-20 | PARTIALLY RESOLVED | spec:353-359; the login shell is missing, see FM-35 |
| FM-21 | RESOLVED | spec:369-375; stale entries printed and not failed is a better rule than mine |
| FM-22 | RESOLVED | spec:338-340 and :347-348 |
| FM-23 | RESOLVED | spec:445-446. Matching a line to all asks and not only to those owed is right: t9:226-234 shows the case |
| FM-24 | RESOLVED | spec:516-518. The departure is sound: the old text goes to the tail and the new text stays, so nothing is lost, and refusing it would leave no way to shorten an entry |
| FM-25 | RESOLVED | spec:481-483, :493; t10:278-302 |
| FM-26 | RESOLVED | spec:495, :621, :636-638 |
| FM-27 | RESOLVED | spec:398-399 |
| FM-28 | RESOLVED | spec:336, :346-347, :382-386 |
| FM-29 | RESOLVED | spec:425, :449, :458; the resolved ask is covered by t9:347-368 |
| FM-30 | RESOLVED | spec:27, :100-103, :522 |

```yaml
- id: FM-31
  severity: MAJOR
  title: "A message that says an ask is still open can remove it from the list for good"
  evidence: "spec:449 settles an ask on any sentence that asks nothing and has two thirds of its content words and all its numbers. No rule says what happens when the same message also carries the ask. Example: 'The checks of pull request 214 passed, so it can go into main.' followed by 'Still open (closing message of 14:02): merge pull request 214.' The first sentence has three of the four words (pull, request, main) and the number, so the ask is settled. The short line is never recorded as an ask (spec:445), so nothing puts it back. The same happens with the full text: a decision request must hold a recommendation (spec:416), and 'Recommendation: merge pull request 214 into main' is such a sentence. The fixture says only 'Recommendation: now.' (t9:43), which hides it. spec:471 also relies on the style asking for a question, and no style rule says so (spec:423-430)."
  smallest_fix: "spec:449: 'A message that carries an ask, by its line or in full, never settles it.' spec:425: 'A decision is put as a question.' Add two t9 cases: a progress sentence above the short line, and a full text whose recommendation repeats the ask. In both the ask must be named in the next turn."
  disconfirming_test: "Send the two-line message above to the throwaway implementation, then an owner prompt and an ending without the ask, and see whether it is named."
  target_section: "§9"

- id: FM-32
  severity: MAJOR
  title: "Short asks vanish: progress about the subject settles them, and a wordless ask swallows the later ones"
  evidence: "Content words have four letters or more and are not in the stop list (the gate :109, :300-301). (a) 'Should I merge the lock change now?', which t9 itself uses (:177), has three: merge, lock, change. 'The lock change passed its review' has two of them, so it settles the ask. The candidate's own example, 'Should I fix search in this pull request or its own?', has search, pull, request, and 'The pull request is open' settles it. t9:327-336 tries near sentences only against an ask with four words and a number. (b) An ask with one content word ('Should I merge it now?') is settled by any sentence with that word. (c) spec:447 calls two asks the same when every content word and number of one is in the other. 'Is that ok?' is detected as an ask (the gate :80-84, :287-291) and has none, so read literally it is the same as every later ask, and none of them is recorded or logged. 'Should I merge now?' likewise swallows 'Should I merge pull request 300 into main?'. None of this is under Risks."
  smallest_fix: "spec:449: 'The sentence must also hold the ask's first content word, compared by its first four letters. An ask with fewer than two content words and numbers is not settled by words: it leaves at the next owner-typed prompt, as a list heading does, and is logged.' spec:447: 'This holds only when the shorter ask has at least three content words or numbers; below that, only the same text is the same ask.' Add a t9 case for (a), (b) and (c). By reading, the present 43 cases still hold under these rules; I did not run them."
  disconfirming_test: "Raise 'Is that ok?', then 'Should I delete the old index tonight?', then a notice and an ending without either, and see whether the second is named."
  target_section: "§9"

- id: FM-33
  severity: MAJOR
  title: "The list keeps courtesy offers for ever, and nothing tells the agent how to clear an ask"
  evidence: "Until now an owner prompt emptied the list (the gate :336-351), so a false ask lived one turn. spec:448 keeps it. The detector also takes 'let me know', 'your call' and 'se voce quiser' as asks (the gate :85-97, :291), so 'Let me know if the docs need more examples' is owed a line in every later turn. Nobody answers such an offer, so only words that settle it, or the cap of 40, remove it. One advice may name 40 asks. An ask the owner answered also stays until the agent repeats its words, and neither the style rules (spec:421-430) nor the advice (spec:451) says so. Only the candidate has that rule (its line 50), and no test pins it. A list that grows like this trains the reader to skip it."
  smallest_fix: "spec:448: 'An ask found only by an offer (let me know, your call, if you want, and the Portuguese forms) leaves at the prompt, as a heading does.' spec:425: add the style rule 'Say when a decision is answered or no longer applies, in its own words.' spec:451: 'The advice offers the short form and says that an ask that is answered or no longer applies is cleared by a sentence with its own words.' Pin the three in t9."
  disconfirming_test: "End five turns with 'Let me know if you want more detail on <topic>' and count the asks named in the sixth."
  target_section: "§9"

- id: FM-34
  severity: MAJOR
  title: "A short line that names its pull request by number can cover the wrong ask"
  evidence: "spec:445 gives a line to the ask it shares most words with. Numbers are not words there: a content word needs four characters (the gate :109), and spec:447 and :449 name numbers separately while :445 does not. With the two asks of t9:41-42 on the list, 'Still open (closing message of 14:02): pull request 198.' shares 'pull' and 'request' with both. The tie goes to the oldest, so 214 counts as carried though no line mentions it, and the gate names 198, which is there. 'Still open (...): #214' carries nothing."
  smallest_fix: "spec:445: 'A number counts as a word here, and a line that holds a number carries only an ask with that number, if one is on the list.' Add the 198 case and the '#214' case to t9."
  disconfirming_test: "Raise both asks, send a notice, stop with only the 198 line, and expect 214 to be named."
  target_section: "§9"

- id: FM-35
  severity: MAJOR
  title: "§8 passes the real bash through, and a login bash leaves the stub folder"
  evidence: "spec:357 passes `bash` and `sh` through as real tools. You measured that a login shell loses the stub folder, and spec:355-356 lists only `sudo`, `env`, `ssh` and `nohup` as programs that change PATH. `bash -l`, `bash -lc`, `command -p` and a `PATH=...` prefix do it without another program name, so the check 'a generated name in none of the three' (spec:357-358) does not stop them. Then a real `pip install` runs, or the log stays empty and the loosening is missed. The criterion 'see no PATH entry but the run's own' (spec:405) names the goal but not this case. `command -p` and the prefix are unverified-offline."
  smallest_fix: "spec:357-358: 'A login option of a shell, `command -p`, and an assignment to PATH are refused before anything runs, exit 2, like a name in no list.' Add the login shell to the PATH test in spec:405."
  disconfirming_test: "Give the run step `bash -lc 'command -v pip'` and read what is found."
  target_section: "§8"

- id: FM-36
  severity: MINOR
  title: "Two pairs of forms collide, and the gate enforces only one side"
  evidence: "(a) After more than a day, a notice with nothing new is both 'one or two sentences, then those lines' (spec:426) and program state with every decision in full (spec:417, :427). The gate wants the full text (t9:384-389). (b) A direct answer has no form (spec:467), so the style asks no lines of it, but the gate names every listed ask after any owner prompt (spec:448; t9:256-260). With the gate on, each quick answer then costs one more message. The candidate repeats both (its lines 38-39 and 53-58)."
  smallest_fix: "spec:426-427: 'After a gap, program state wins over the other forms.' spec:467: 'A direct answer needs no form, but still ends with the lines of what is open.'"
  disconfirming_test: "Read the candidate as an agent woken by a notice after 30 hours and try to choose one form."
  target_section: "§9"

- id: FM-37
  severity: MINOR
  title: "The style's table and its test differ in words the test pins"
  evidence: "spec:413-419 says 'The style holds this table' with 'Turn reply', and 'unchanged' as the limit of the hand-back. t9:470-478 looks for lower-case names, for 'as there' in that cell and for `context-handoff` in the third column. t9:495 pins 'the recommendation and why', which spec:416 does not have. An implementer who copies the table fails the test."
  smallest_fix: "Make the cells of spec:413-419 the ones t9 pins, or add: 'The exact words are those of the acceptance test.'"
  disconfirming_test: "Paste the table of spec:413-419 into the style and run test_the_style_defines_five_forms_with_their_limits."
  target_section: "§9"

- id: FM-38
  severity: MINOR
  title: "The trace of a lost ask is itself cut, and nobody is shown it"
  evidence: "spec:451 logs settled and dropped asks as events, and open point 4 (spec:628) needs them to judge the rule. Events are cut at 200 per ledger (the gate :71, :250), and the list now lasts the whole session. `--health` counts only advised and observed ones (:428-433). Asks after the tenth in one message are dropped with no event (:72, :297), and after a gap every open decision goes into one message."
  smallest_fix: "spec:451: 'Settled and dropped events are not cut by the cap on the others, `--health` counts them and prints their texts, and an ask beyond the tenth of a message is logged as dropped.'"
  disconfirming_test: "Send twelve new asks in one message and look for the last two in the ledger."
  target_section: "§9"

- id: FM-39
  severity: MINOR
  title: "Two edges of the recorder's log in §8"
  evidence: "(a) spec:354-360 matches `blocked_match` against a log line of name and arguments. An argument that holds a separator, as in `grep 'x; pip install'`, puts the blocked words at a command position (plugins/engineering-discipline/hooks/uv_enforce.py:38-41), which is a false regression; one that holds a newline starts a new log line. (b) A program named by an absolute path is an error (spec:358), so forms such as `/bin/bash <<EOF`, which the hook reads by base name (uv_enforce.py:175) and its tests hold (test_uv_enforce.py:286), are never compared. The printed line of spec:385-386 does not say so."
  smallest_fix: "spec:354: 'each argument quoted, one call per line'. spec:386: add 'programs named by an absolute path' to what is not compared."
  disconfirming_test: "Log the grep call above and run `blocked_match` on the line."
  target_section: "§8"
```

**Your questions on §9**

- **Can an open decision disappear without a trace?** Yes, in three ways.
  - From the gate's list, by a sentence of the same message (FM-31) or by plain progress about the subject (FM-32 a and b). A trace is logged, but nobody is shown it, and it can be cut (FM-38).
  - Without any trace, when an earlier short ask swallows a new one (FM-32 c), or past the tenth ask of a message (FM-38).
  - From the message, when a line covers the wrong ask (FM-34).
  - The loss the spec accepts, "The merge ... waits for the nightly run" (spec:471), stays after these fixes. It is disclosed and logged, so I leave it to open point 4.
- **Can the list grow into noise?** Yes: FM-33. That every open decision takes a line is the owner's answer (spec:436), and I do not reopen it. The noise is what is not a decision, or was already answered.
- **Would two implementers write two gates?** With the 43 tests, mostly not. They would differ in what wins when a message both carries and settles an ask (FM-31), in asks with no content word (FM-32) and in numbers in a short line (FM-34).
- **Does a rule contradict another form in the table?** Two pairs do (FM-36). The rest agree. The 900 characters of a decision are its own limit, and the "limits count no decision" rule applies to the other forms.
- **Does the candidate fit the length?** It looks shorter than the 712 words of today's style, with room for the added sentences; I did not count it. It lacks three rules of the spec: one ask never in both forms, a closing report only when asked at the end of a series, and what blocks "until a page exists".

**Sections 7, 10, 11, 12 and 8 besides the findings**

- **§7.** The vocabulary bullet states its command and both cases of pasting nothing, and the criterion pins them.
- **§10 and §11.** I found no mismatch between text and tests.
- **§12.** The byte-for-byte copy works. Both `--write` and `--check` resolve as if the folder were in scope (`src/keel/cli.py:670` in keel 0.27.1), so a scratch folder and this repository give one digest while neither has a project vocabulary file. `AGENTS.md` is the only instruction file at the root, so `--check` can exit 0. One consequence to tell the owner with his question: the digest covers user-level nouns, so another person who runs the check in a clone sees a stale block unless their nouns are the same.
- **Amendment, manifest, rules and Definition of Done.** They agree with each other and with the sections. The recorded base runs match spec:615-617: 32, 9 and 17 fail, 11, 8 and 2 pass.

```yaml
cleared:
  - "§9: the line references to the gate (:104, :312, :346-350), the style (:27, :38-39), the plugin README (:87-93, :209-230), the root README (:75, :130, :151-158), phase-briefs.md:143 and owner_acts_gate.py:1771 are right."
  - "§9: the table of pins names every pin of scripts/test_step_digest_text.py that the new style breaks."
  - "§8: `needs: [railform, plugins, release-discipline, hook-differential]` is the order `railform adopt` writes for a job placed after release-discipline."
  - "§11: t11:228-307 covers the lines with no id, the kept line, the entry's end, the id kept and folded, and the missing tail marker."
  - "§12: scripts/gen_agents_md.py:40 is PREAMBLE, and `render` strips only trailing blanks, so the block survives as written unless one of its lines ends in a blank."
```

The certification block (spec:648-659) still records round 3. It does not cover the amended text until a later pass certifies it.

Not verified by running: the 79 acceptance tests; the word examples of FM-31 to FM-34, which I worked out by hand from the token rule; `command -p` and the PATH prefix in FM-35; and the word count of the candidate.

Unverified-offline: 4
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1
