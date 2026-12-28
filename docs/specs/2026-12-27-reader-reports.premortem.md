Spec-hash: 1f28ef749d83ba41dd9fbef38a7d5a72016a71c34c037ffadd9be42a066e9784

docs/specs/2026-12-27-reader-reports.premortem.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

Directives read: `docs/method/pre-mortem-prompt.md` and the installed keel 0.28.0 copy. The header has no `Profile:`, so no sheet applies. `design:` is the maintainer's design file and `keel-ro:` the keel copy beside the workspace. All other anchors are repo-relative.

```yaml
- id: FM-1
  severity: BLOCKER
  evidence: "design:251 says the keel link is not part of this construction. docs/specs/2026-12-27-reader-reports.md:206-209 builds it (`--source`) and :233-235 puts it in an ADR. The claim at :203-204, that a question moves to the register unrewritten, is false. In keel-ro:src/keel/work_register.py:78-90 `example` and `terms` are required, `name` holds 60 characters (spec: 160), `blocks` is a list (spec: a sentence), and a decision has no `where`."
  smallest_fix: "Delete `--source`, the 'One home for a question' paragraph, the sentence at :203-204, and the source clauses of the page, the tests and the ADR. Keep the non-goal."
  disconfirming_test: "Validate a §2 question against KINDS['decision']: it fails on `example` and `terms`."
  consumed_input: "KINDS['decision'] in keel's register module, read."
  target_section: "section 2"
- id: FM-2
  severity: BLOCKER
  evidence: "docs/specs/2026-12-27-reader-reports.md:268-269 makes numbered items the only asks once the second field exists; :278-279 lets only the 'owed in full' cases change. plugins/session-workflow/hooks/test_final_block_gate_report_forms.py:1187-1188 requires `Decisions: none from CI, one from me: tell me which index stays` to stay an ask. Also, docs/specs/2026-12-27-reader-reports.md:154-155 exempts only the `Still open` labels, so `1. Answered (...)` becomes a NEW ask."
  smallest_fix: "§3: 'numbered decisions replace the lexical reading of the second field only when it has a numbered item; the other fields are read as today'. §1: 'an item that starts with any of the three exact lines is not a new decision'."
  disconfirming_test: "Run that test module with the numbered-only rule."
  target_section: "section 1, section 3"
- id: FM-3
  severity: MAJOR
  evidence: "docs/specs/2026-12-27-reader-reports.md:103 promises silence without the style, but :143-150 names any message with two labels. `## Decisions` plus `## Next` is ordinary meeting-note prose. The sample (:21-25) is the maintainer's own sessions. The ship test (:157-160) asks whether named messages break the rule as written, which they do by construction."
  smallest_fix: "Require three different labels. Ship on only if no message is named in a sample of sessions run without the style; otherwise ship in observe."
  disconfirming_test: "Run `faults` on 'Decisions: we keep X' followed by 'Next: run the tests'."
  target_section: "section 1"
- id: FM-4
  severity: MAJOR
  evidence: "plugins/session-workflow/output-styles/step-digest.md:35-36 (a coined label never stands alone), :40 ('No recommendation' is allowed), :43 (a deadline in the open line), :65 (open decisions read from the anchor), :71-72 (a reusable deliverable stays in the message). None is in docs/specs/2026-12-27-reader-reports.md:324-353, nor in its take-away list (:357-360) or design:13-36. This repeats the failure named at docs/specs/2026-12-27-reader-reports.md:15-16."
  smallest_fix: "Give each a row in §5: kept (add the rule) or removed (add it to both lists). Keep the deliverable rule and the deadline."
  disconfirming_test: "Compare plugins/session-workflow/hooks/test_final_block_gate_report_forms.py:906-986 and :1338-1349 with the new rules."
  target_section: "section 5"
- id: FM-5
  severity: MAJOR
  evidence: "design:27 says the session that asked finds the answer when it resumes. docs/specs/2026-12-27-reader-reports.md:260-264 gives only a count of open questions, and :270-272 drops the ask silently. The asker can act on, or repeat, a settled question."
  smallest_fix: "§3: 'when an ask leaves because the panel closed it, the next prompt gives its name and the reader's words, once'."
  disconfirming_test: "Session B answers A's question; read everything A receives next."
  target_section: "section 3"
- id: FM-6
  severity: MAJOR
  evidence: "docs/specs/2026-12-27-reader-reports.md:248-258 does not say that a later correct message clears stored faults. The page-behind line repeats at every prompt, in every covered session, though :225-226 says the session that changed the panel sends it. The gate's ledger cannot hold the faults: plugins/session-workflow/hooks/test_final_block_gate.py:93-97 forbids any file with the gate off."
  smallest_fix: "'Each Stop replaces the stored faults, with none for a right message; they live in their own file and are cleared after the text is written.' Delete the page-behind sentence."
  disconfirming_test: "Faulty Stop, correct Stop, prompt: the output must be empty."
  target_section: "section 3"
- id: FM-7
  severity: MAJOR
  evidence: "docs/specs/2026-12-27-reader-reports.md:262-264 decides coverage by path. A worktree made beside the repository is uncovered, so its session opens a second panel. `--also` (:186) allows two covering panels, and :249-250 does not say whose link counts. A one-off session in the folder is faulted for a program it does not work on. plugins/session-workflow/skills/compaction-survival/scripts/anchor_inject.py:219-240 already resolves linked worktrees."
  smallest_fix: "'A linked worktree counts as its main checkout; the link of any covering panel satisfies the check; the link fault ships in observe, since working in the folder does not prove working on the program.'"
  disconfirming_test: "Run --session-start with cwd in `../repo-wt`."
  target_section: "section 3"
- id: FM-8
  severity: MAJOR
  evidence: "The default root is in the home folder (docs/specs/2026-12-27-reader-reports.md:135) and `panel.md` is edited there by the session (:174). A sandbox that allows writes only in the project refuses both. The table that says 'No row may fail in silence' (:99-109) has no such row."
  smallest_fix: "Add the row: 'The panel folder cannot be written: the command exits 2, names the folder and `panel.root`, leaves nothing half made, and the session works as without a panel'."
  disconfirming_test: "Run `open` with a read-only root."
  target_section: "section 2"
- id: FM-9
  severity: MAJOR
  evidence: "docs/specs/2026-12-27-reader-reports.md:177-180 replaces `panel.json` while hooks of other sessions read it without the lock. On Windows a replace fails while a reader holds the file; the repository already tests that case (plugins/session-workflow/hooks/test_owner_acts_gate_prompt_origin.py:494-508). The acceptance test (docs/specs/2026-12-27-reader-reports.md:238) has two writers and no reader."
  smallest_fix: "'A refused replacement is tried again within the same 5 s, then exits 2 with the old file intact'; add a reader to the two-process test."
  disconfirming_test: "Hold `panel.json` open on Windows and run `ask`."
  target_section: "section 2"
- id: FM-10
  severity: MAJOR
  evidence: "docs/specs/2026-12-27-reader-reports.md:211-219 renders any section of `panel.md` with the standard library and never says which Markdown. A glossary table may come out as raw pipes, and a held-out judge may refuse a build the spec allows."
  smallest_fix: "Name the subset: level-2 and level-3 headings, paragraphs, flat lists, pipe tables, bold, inline code, links; anything else is shown as text."
  disconfirming_test: "Two implementers render the same table."
  target_section: "section 2"
- id: FM-11
  severity: MAJOR
  evidence: "docs/specs/2026-12-27-reader-reports.md:391 wants every pull request green; :385 puts the release commit on PR05 only. scripts/check_release_discipline.py:154-159 fails a plugin change without a version bump, and .github/workflows/ci.yml:78 makes `gate` need that job. PR01 to PR04 stay red. The last spec stated this exception (docs/specs/2026-12-25-feedback-rows.md:40-43); this one lost it."
  smallest_fix: "DoD: 'PR01 to PR04 carry only the finding \"the version is still\"; the release head is fully green'. Say how the stack lands."
  disconfirming_test: "Run the script on PR01 against main."
  consumed_input: "plugin.json version at the merge base and at HEAD."
  target_section: "Definition of Done"
- id: FM-12
  severity: MINOR
  evidence: "PR03 adds a hook entry, but §5 owns the README edits (docs/specs/2026-12-27-reader-reports.md:362-367). scripts/test_release_docs_agree.py:386-389 fails on 'twelve' (README.md:76), and plugins/session-workflow/hooks/test_final_block_gate.py:380-383 pins two entries. The shared rows README.md:131-132 cannot state both defaults: scripts/check_gate_claims.py:318-322 and :345-349."
  smallest_fix: "Give §3 the README count, the new row and the wiring test. Name the new switch only in the new row."
  disconfirming_test: "Run both scripts on PR03's head."
  consumed_input: "hooks.json command entries; README table rows."
  target_section: "section 3"
- id: FM-13
  severity: MINOR
  evidence: "Nothing tells the model that `away_hours` passed (docs/specs/2026-12-27-reader-reports.md:132, :352): :254-258 does not list it, and today's 'by the clock' (plugins/session-workflow/output-styles/step-digest.md:62-63) is gone. The 'clock 25 hours ahead' check (docs/specs/2026-12-27-reader-reports.md:403) names no way to set a clock."
  smallest_fix: "§3: the first owner prompt after the gap says so in one sentence. DoD: 'with the stored time moved back 25 hours'."
  disconfirming_test: "Return after a gap; read the additionalContext."
  target_section: "section 3"
- id: FM-14
  severity: MINOR
  evidence: "design:242 promises the maintainer that sending is on for him; docs/specs/2026-12-27-reader-reports.md:136 ships it off, and no step writes his settings file."
  smallest_fix: "DoD: the install question names the settings line to add."
  disconfirming_test: "Install and render: no send line."
  target_section: "Definition of Done"
- id: FM-15
  severity: MINOR
  evidence: "docs/specs/2026-12-27-reader-reports.md:260-262 caps the session-start text at 600 characters with no order, so renamed fields could be cut and then faulted."
  smallest_fix: "Order: settings problem, field names, panels, the rest; say what was left out."
  disconfirming_test: "Renamed fields plus three covering panels."
  target_section: "section 3"
- id: FM-16
  severity: MINOR
  evidence: "design:268 says the check would name 145 messages; docs/specs/2026-12-27-reader-reports.md:24 says 143. FM-3 changes both."
  smallest_fix: "Measure again after FM-3 and use one number."
  disconfirming_test: "Rerun the count."
  target_section: "Context"
cleared:
  - "ADR number 0016 is free: docs/adr/ ends at 0015."
  - "Datasets, holdout and `plugin_of_skill` are in the right place: CONTRIBUTING.md:275-280, evals/config.json:18."
  - "The field check itself prints nothing at Stop: docs/specs/2026-12-27-reader-reports.md:250."
  - "The test §5 replaces exists: plugins/session-workflow/hooks/test_final_block_gate_report_forms.py:895."
```

**Reading of the whole.** The direction is sound: four fields, one page, one report. The two blockers are a feature the design excludes, and an ask rule its own acceptance test refuses. FM-4 matters most to the reader: this change exists because a removal was not listed, and it does that again.

## A. Design against spec

**Contradicted:** the keel link (FM-1).

**Dropped or changed:**
- The asker learns the answer (design:27; FM-5).
- The deadline of a question in another session (design:70, :74). docs/specs/2026-12-27-reader-reports.md:340-341 lists only the ask, the recommendation and the place.
- Only the reader's account sees the page (design:250). The spec says "private link" and never defines it.
- The link on for him (FM-14).
- The design's page order puts what was decided before the reports and glossary (design:9). docs/specs/2026-12-27-reader-reports.md:211-214 puts it after them.

**Taken away, and missing from his list:**
- A decision shrinks from 900 to 700 characters. design:240 gives 700 without saying it is a cut.
- The five rules of FM-4.
- Questions outside the numbered list are no longer tracked (FM-2).
- With a panel, a coined word need not be explained in the message (docs/specs/2026-12-27-reader-reports.md:350-351). design:35 only implies it.

## B. Placement

- **Panel's questions:** right home. The gate's per-session ledger is a second list, and "the panel wins" is the right rule. The match is lexical, though: three shared words with one side contained in the other (plugins/session-workflow/hooks/final_block_gate.py:459-462). A closed "delete the old index" would remove a later "delete the old index backup". Let a closing remove only asks recorded before it.
- **Session start:** I would move it out of `final_block_gate.py` into `panel.py`. It concerns panels, not the final message, and plugins/session-workflow/hooks/hooks.json:16 already runs a skill's script. "Which panel covers this folder" then has one home, which the gate imports.
- **Field check:** keep it in the same Stop process, with the logic in `report_form.py` and its own state file.
- **Anchor:** the spec never mentions it. The anchor already keeps the owner's dated quotes (plugins/session-workflow/skills/compaction-survival/SKILL.md:55-57) and the live state. The skill needs one sentence: with a panel, the anchor holds its path, not the open questions; "under way" is one line per piece of work, not the cursor.
- **keel register page:** out. When the register ships, link to its page; copying it would send register text to a link.
- **`phase-briefs.md` and the ADR:** right places.

## C. The newcomer

- **§1:** works without a file. The implementer guesses which values `SESSION_WORKFLOW_REPORT_FORM` accepts (only `0` appears) and what `observe` records.
- **§2:** four stops.
  - The launch form is not given. Use the anchor's `uv run --no-project python "${CLAUDE_PLUGIN_ROOT}/..."`, since many Linux systems have no `python`.
  - The characters allowed in NAME are not given, so `../x` is open.
  - A sandbox refuses the folder (FM-8).
  - The skill can open a panel in the home folder of someone who never chose the style. The first table row says only that replies do not change.
- **§3:** the misfire of FM-3 reaches exactly this person.
- **§4:** the report's file name is not given. "The panel lists it either way" (docs/specs/2026-12-27-reader-reports.md:298-299) is impossible in the no-panel case just before it.
- **§5:** no signal after a day away (FM-13). Without a panel, a fourth decision waits for "the next message", which may follow a notification he never reads.
- **First-day check:** steps 2, 3 and 5 depend on what a live model writes, in one run. Say which steps are deterministic and how often the others run.

## D. Shared files

- **Lock:** an operating-system lock is right. Say that hooks never wait for it: their limit is 10 s and the wait is 5 s.
- **Replace:** safe on POSIX; Windows needs FM-9.
- **Worktree and two panels:** FM-7. A worktree inside the repository folder is covered; one beside it is not.
- **Page race:** A renders and starts sending, B renders, A runs `sent`: B's page is marked as sent. `page` should print an identifier that `sent` takes.
- **`panel.md`:** two sessions editing it rely on their edit tools. "Changed since sent" should compare content, not time.
- **Sandbox:** FM-8.

## E. The checks

- **Misfire without the style:** yes (FM-3).
- **Exactness:** missing, repeated or out-of-order labels are exact once the message is known to use the form; two labels do not establish that. The panel-link fault is not exact (FM-7). The session-start text is exact except for coverage.
- **Delivered twice, wrongly or late:** a fault can arrive after a correction, and the page-behind line repeats and reaches the wrong sessions (FM-6).
- **Printing at Stop:** the field check does not. The pending-asks gate still does with `=on` (plugins/session-workflow/hooks/final_block_gate.py:643-653), which causes the second message that docs/specs/2026-12-27-reader-reports.md:250-251 warns about. Say so in §3.

## F. What to cut

1. `--source` and everything around it (FM-1): the largest cut.
2. The page-behind line at each prompt: the skill's rule and the age line on the page already cover it.
3. `panel.labels`: English and Portuguese ship, and nobody asked for more.
4. `panel.stale_hours` as a setting: fix it at 24.
5. `where` on a question: `--by` and the context suffice, unless the supervising session needs the link; then keep it and drop its register justification.
6. The "read the first 50" ritual: replace it with the no-style sample of FM-3.

`limits`, `away_hours` and `closing_report` are read by no check; they only reach the model as text. The design promises them (design:242), so keep them, but the settings page should say they are instructions, not enforcement.

Vocabulary, advisory only: "the round of a change" (docs/specs/2026-12-27-reader-reports.md:222) uses a listed noun for a procedure; "the steps of a change" avoids it.

Not executed: the gate tests under the new ask rule (FM-2), the Windows replace under a reader (FM-9), and a sandbox refusal (FM-8).

Unverified-offline: 3
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.28.0
