Spec-hash: 7faa6bb5cf7bb0d8f45570f4ed5cb0310da021dad4307e2c6c9fb868ef8fd6de

docs/specs/2026-12-27-reader-reports.premortem-r2.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

Directives: `docs/method/pre-mortem-prompt.md` and the installed 0.28.0 copy. No `Profile:`, so no sheet applies. `spec:` is the spec; `gate:` is plugins/session-workflow/hooks/final_block_gate.py; `t1:` and `t2:` are test_final_block_gate.py and test_final_block_gate_report_forms.py beside it; `style:` is plugins/session-workflow/output-styles/step-digest.md. Other anchors are repo-relative.

## 1. First-round findings

- FM-1: folded as a reduction; one page copied, no part read (spec:216-221). It agrees with the register's contract.
- FM-2: folded (spec:162-163, 301-304).
- FM-3: folded (spec:153-155, 167-171); the fold leaves FM-18, FM-20 and FM-21.
- FM-4: partly; the five named rules are back (spec:376-400), but other sentences were not swept (part 3).
- FM-5: partly; the answer is told (spec:283-284), but "of this session" is undefined (FM-19).
- FM-6: partly; faults replaced and cleared (spec:271-272, 279), but the state's folder is not given (FM-17).
- FM-7: folded another way: worktree (spec:294-295), and the link fault only after the session cited a panel (spec:272-274).
- FM-8: folded (spec:113).
- FM-9: folded (spec:186-189, 258-259).
- FM-10: folded (spec:227-228).
- FM-11: folded (spec:434-437); the script gives exactly that one finding (scripts/check_release_discipline.py:154-171).
- FM-12: partly; count, row and wiring are in §3 (spec:314-316), but not where the new switch may be named (FM-26).
- FM-13: folded (spec:285-286, 457).
- FM-14: folded (spec:463-464).
- FM-15: folded (spec:290-293).
- FM-16: folded; both texts say 143 (spec:24). Not recounted here.

## 2. New findings

```yaml
- id: FM-17
  severity: MAJOR
  evidence: "spec:318-319 lets only the 'owed in full' cases change. The field check is on by default and records every Stop (spec:275-277), in 'a file of its own' with no folder named (spec:268-269). Inside the gate's folder it breaks t1:93-97 (no JSON with the gate off) and t1:305-306 (first JSON is the ledger), and the return line breaks t2:116-117 where a prompt follows 25 hours, as in t2:545-548, which is not an 'owed in full' case. Outside it, the rigs write to the real temporary folder under fixed session ids (t2:41, 65-66), so a run a day later can print. scripts/test_parity_seams.py:124-135 also pins both handlers' signatures, and the spec does not name it."
  smallest_fix: "§3: 'The field check keeps its state under `CLAUDE_PLUGIN_DATA/report-form/`, which `SESSION_WORKFLOW_REPORT_FORM_DIR` moves. The rigs of the three gate modules set `SESSION_WORKFLOW_REPORT_FORM=0`; new cases use their own rig. `handle_stop(payload, emit=None)` and `handle_prompt_submit(payload)` keep their signatures. When `report_form.py` or `panel.py` cannot be imported, the gate works without them and the field check is quiet.'"
  disconfirming_test: "Run the three modules on a build that writes its state in either place, twice, 25 hours apart."
  consumed_input: "JSON files under SESSION_WORKFLOW_FINAL_BLOCK_GATE_DIR; the SEAMS table."
  target_section: "section 3"
- id: FM-18
  severity: MAJOR
  evidence: "spec:107 and spec:449 promise that nothing changes without the style. spec:285-286 tells every session, after a day, that 'the next message is the program state', a form that user never chose. spec:153-157 also faults three labels without the style."
  smallest_fix: "§3: 'The return of the reader is told only when the harness settings select this style.' Row 1 of 'Without the other parts': 'the field check speaks only after a message with three of the labels'."
  disconfirming_test: "No style, stored time moved back 25 hours, owner prompt: the output must be empty."
  target_section: "section 3"
- id: FM-19
  severity: MAJOR
  evidence: "spec:283 tells 'each question of this session', but a question holds no session: `--by` is free text (spec:197, 207-208) and no field names one (spec:210-214). One implementer reads `--by`, another matches the ledger, which does not exist with the gate at `0`. First-day item 4 (spec:454-456) depends on it."
  smallest_fix: "§3: 'The field check's state keeps the titles of the numbered decisions this session put. A question is of this session when it is the same ask as one of them, by the gate's rule; `--by` is not read for this.'"
  disconfirming_test: "Gate at `0`, A asks, B answers, A gets a prompt."
  target_section: "section 3"
- id: FM-20
  severity: MAJOR
  evidence: "spec:149-151: a line 'whose first words are the label, in bold or as a heading' lets `## Next steps` or `**Decisions made**` open a field, so ordinary notes can reach three labels. `faults(text, settings)` and `load_settings()` (spec:129, 156) take no folder, yet the two-label rule needs the project's settings files. The value that means 'this style' is not given: README.md:158-160 has two. `CLAUDE_CONFIG_DIR`, which the plugin honours elsewhere (plugins/session-workflow/hooks/governed_home.py:34), is not mentioned."
  smallest_fix: "§1: 'The label is the whole bold or heading text, in the same letter case, with an optional colon or dash; `## Next steps` opens no field. `load_settings(folder)` takes the session's folder and its settings also say whether `outputStyle` is `session-workflow:step-digest` or `step-digest`; user files are read under `$CLAUDE_CONFIG_DIR` when set, else `~/.claude`.'"
  disconfirming_test: "Give two builds `## Outcome`, `## Decisions made`, `## Next steps`."
  target_section: "section 1"
- id: FM-21
  severity: MAJOR
  evidence: "spec:167-171 ships the check on when it names no message from sessions without the style. An empty sample passes. A session told to use the fields without selecting the style (the design says open sessions were) can be named rightly, which would wrongly force observe."
  smallest_fix: "§1: 'The hand-back gives how many messages were read and quotes each one named. The check ships on when at least 200 were read and none was named that did not mean to carry the fields; otherwise in observe.'"
  disconfirming_test: "Count the style-less closing messages available."
  target_section: "section 1"
- id: FM-22
  severity: MAJOR
  evidence: "Part 3: rules of 0.34.0 are neither kept nor listed, and one marked (kept) changed (spec:386 against style:54-55). The maintainer is approving from that list, and spec:71-72 calls it complete."
  smallest_fix: "§5: add the sentences given in part 3, and add the reversals there to the take-away list."
  disconfirming_test: "Repeat the comparison after the fold."
  target_section: "section 5"
- id: FM-23
  severity: MINOR
  evidence: "`session-start` is in §2's table (spec:205) and `test_panel.py` covers 'every command' (spec:257), but §3 defines it. `open` needs the coverage rule in PR02, and that rule is also only in §3 (spec:293-296)."
  smallest_fix: "Move the coverage rule to §2; in §2's acceptance write 'every command but `session-start`, which §3 builds and tests'."
  disconfirming_test: "Judge PR02 alone."
  target_section: "section 2"
- id: FM-24
  severity: MINOR
  evidence: "spec:305-307. (a) The ledger's times are local, with no offset (gate:319-320); a panel in UTC would misplace 'recorded before'. (b) With the gate `on`, its advice still offers `Answered` lines (gate:578-581), which no longer close an ask the panel holds, so it nags each round. (c) `reopen` after the ask left the list is not covered."
  smallest_fix: "§3: 'Times are compared as instants. For an ask the panel holds, the advice names `answer` and `withdraw` instead of the closing lines. A reopened question returns its ask to the list.'"
  disconfirming_test: "Gate `on`, panel question open, message with an `Answered` line, two rounds."
  target_section: "section 3"
- id: FM-25
  severity: MINOR
  evidence: "(a) `open` on a NAME that exists, closed or with other folders, is undefined (spec:196); overwriting loses questions. (b) With a source, the count of open questions (spec:292) and `close` (spec:204) have nothing to read. (c) Without `panel.json` nothing says which folders a panel covered (spec:114, 181), and `<panel.root>/reports/` (spec:340) looks like a panel that lost its file; `reports` is also a legal name."
  smallest_fix: "§2: 'An existing NAME is refused with exit 1, even with `--also`; `reports` is not a name. With a source, `show` and the session-start line name the file instead of a count, and `close` checks no question. A folder with `panel.md` and no `panel.json` is a loss, named at every session start.'"
  disconfirming_test: "Write a report with no panel, then start a session."
  target_section: "section 2"
- id: FM-26
  severity: MINOR
  evidence: "(a) `observe` and `off` are defined for faults only (spec:140), not for closed questions or the reader's return. (b) README.md:131-132 describe the two arms that now run an on-by-default check; naming the new switch there fails scripts/check_gate_claims.py:345-349, and 'on by default' beside the old switch fails :318-322."
  smallest_fix: "§3: '`observe` silences only the faults; `off` and `0` silence all three items. The new switch is named in the new README row and in a separate list item of the plugin README, never beside `SESSION_WORKFLOW_FINAL_BLOCK_GATE`.'"
  disconfirming_test: "Run check_gate_claims.py on PR03."
  consumed_input: "README table rows and list items, one claim each."
  target_section: "section 3"
- id: FM-27
  severity: MINOR
  evidence: "The page shows when it was rendered (spec:223) and its identifier is 'a digest of what it shows' (spec:202): a second render of equal content would read as behind. 'The path of an open panel' (spec:273) may be the folder or `index.html`, with either slash."
  smallest_fix: "§2: 'The digest leaves out the time of rendering.' §3: 'The path is that of `index.html` as `page` prints it; both slashes count.'"
  disconfirming_test: "`page`, `sent`, `page`, `show` with no change."
  target_section: "section 2, section 3"
- id: FM-28
  severity: MINOR
  evidence: "First-day item 3 (spec:453) expects a panel from one session with 'two days of work'. A panel is due only for a planned series, a second session or a request (spec:236-237), so a right build can fail."
  smallest_fix: "Item 3: 'session A plans two days of work as two pull requests, with four decisions'."
  disconfirming_test: "Play item 3 as written."
  target_section: "Definition of Done"
cleared:
  - "Importing across folders has a precedent that fails open: plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:1900-1910."
  - "PR01 may hold a skill folder with no SKILL.md: scripts/validate_plugins.py:145 reads only SKILL.md files."
  - "Faults given at a prompt no person typed: right, since that prompt wakes the model that writes the next message; only the reader's return needs an owner prompt (spec:279, 285)."
  - "The new SessionStart entry does not break the wiring test: it pins only entries of final_block_gate.py (t1:368-383)."
  - "PR05 after PR03 and PR04 merged is the right order."
conditions:
  - "FM-17: name the state folder, the rigs' switch, the fixed signatures and the failed-import behaviour."
  - "FM-18: tell the reader's return only when the style is selected; correct row 1."
  - "FM-19: define 'question of this session' without `--by`."
  - "FM-20: whole-label match; folder argument; the two style values; `CLAUDE_CONFIG_DIR`."
  - "FM-21: a minimum sample, with named messages quoted."
  - "FM-22: put back or list the rules of part 3."
```

## 3. Rules of 0.34.0 that §5 neither keeps nor lists

**Lost:**
1. "no count replaces a line" (style:41). Put back: "No count replaces a line."
2. "in the ask's own words" (style:44). The gate closes by words (gate:478-486). Put back.
3. "Each ask and each of the three lines stands on its own line, outside tables, quotations and code blocks" (style:50-51). The gate skips those places (gate:352-361). Put back.
4. The recommendation "and why" (style:25); spec:375 asks only for the recommendation. Put back.
5. "Other languages use the English labels" (style:47-48), for the three lines. Put back.
6. The question forms `Should I ...?`, `Devo ...?` (style:38-39). Numbered decisions no longer need them; list it.
7. A line gives a place "only if a document or link" (style:43).
8. "an `Answered` line closes the question like any ask", for a clarifying question (style:59-60).
9. "not one just received ... by the clock" (style:62-63), and what the anchor is (style:65).
10. "was the promise delivered" in a closing report (style:27); §4's six sections do not ask it.

**Changed or reversed without being listed:**
11. A technical choice got a line only when "hard to undo or visible to the reader", "when made" (style:54-55). spec:386 gives every one a line and marks it (kept).
12. "the box carries the question ... no second final question" (style:67-68). Now Ask repeats it (spec:390-391).
13. "a series gets one only when asked" (style:31-32). Now every series does (spec:363).
14. An open line of about 160 characters (style:42) is now 200.
15. Program state when "a series closes", and closing report when "a program closes" (style:26-27): both triggers are gone.
16. A direct answer carried only the open lines (style:58-59); with a decision open it now takes all the fields (spec:392-393).

The design tells the maintainer about 12, 13 and 14 outside its take-away list. It does not mention 1, 11 or 16.

## Reading of the whole

The folds are mostly sound, and `--source` as a plain copy holds. What remains is at the seams between §1, §2 and §3. Each fix is a few sentences and none changes the design, so the spec can be built well once the six conditions are folded.

**On the verdict:** the pass prompt keeps the conditional verdict for MINOR fixes, and the dispatch asks for it when small amendments suffice. I followed the dispatch. The six conditions are MAJOR, so fold them before PR01 starts; FM-23 to FM-28 are advisories.

Not executed: the gate modules against a build (FM-17), the count of style-less messages (FM-21), and the 143 and 751 counts.

Unverified-offline: 3
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.28.0
