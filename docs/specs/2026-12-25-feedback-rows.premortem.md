Spec-hash: a57276303f7b763df6d3c5e5b3cd0c9f1114ca2919acaea3619501dea8f7397e

2026-12-25-feedback-rows.premortem.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.
Directives read from `<home>/.claude/plugins/cache/keel/keel/0.27.1/src/keel/templates/pre-mortem-prompt.md`. The header declares no `Profile:`, so no profile sheet applies.

`FB/` stands for `<home>/.claude/feedback/`. Other paths are relative to the repository root.

```yaml
- id: FM-1
  severity: MAJOR
  title: "Keying convoy `B` rows by id closes open rows in silence, because their last cell is a note and not a status"
  evidence: "triage_audit.py takes the LAST cell as status (plugins/session-workflow/skills/feedback-triage/scripts/triage_audit.py:68). Convoy's two newest B tables end in a note column after `status`: headers at FB/convoy/2026-10-06-triage-convoy-delta.md:450 and FB/convoy/2026-10-19-triage-convoy-delta.md:494. B38 reads `proposed | owner to classify (ADR-0011)` (10-19:496), so its status becomes `owner to classify`. B39, B40, B60, B63 (10-19:497-503) and B10, B44, B46 (10-06:456, 459, 471) fail the same way. FB/convoy/2026-09-13-triage-delta-hooks-gate-and-recovery.md:600-622 states all eight as proposed or watch in the last cell. Keyed by id, the later note overwrites that status and the row leaves the open set. The spec measured id uniqueness only, not where the status sits, and its own rule says losing an open row in silence is the worse error."
  smallest_fix: "§3 T410a: remove convoy `B` from the unique-id table (keep id and description keying) and say why. Or: 'a row takes its status from the column headed `status` when its table has one, else from the last cell', with a fixture whose table ends in `status | note`."
  disconfirming_test: "Run the widened reader on FB/convoy and look for B38, B39, B40, B60 and B63."
  consumed_input: "The last pipe-delimited cell of each row, group 3 of `_ROW`"
  target_section: "section 3"

- id: FM-2
  severity: MAJOR
  title: "The rule 'superseded closes only with a successor of the row's own prefix' keeps a really superseded keel row open"
  evidence: "FB/keel/2026-10-26-triage-keel-delta.md:194 gives E3b `superseded by SW57a`. SW57a shipped in 0.26.0, and keel's newest table of record (FB/keel/2026-12-25-triage-keel-delta.md:270-279) no longer lists E3b. Under §3 the E row is id-keyed and its successor is an SW id, so the skip branch (triage_audit.py:178-184) discards the closing statement. E3b then stays `proposed, held` from 2026-10-19:317. keel moved its rows from E, Q and W to SW, so cross-prefix succession is the normal case there."
  smallest_fix: "§3: 'closes a row when it names an id of any prefix that is keyed by id in that folder', with a fixture `E3b ... superseded by SW57a` that closes and one naming an unlisted kind of id that does not."
  disconfirming_test: "Run the reader on FB/keel and check whether E3b is listed."
  target_section: "section 3"

- id: FM-3
  severity: MAJOR
  title: "The anchor reference will give two incompatible shapes for a Cursor line"
  evidence: "§2 asks for one line per track (track, state, next action, who acts) and also keeps the numbered-entry text as it is. That text says entries are 'newest first, each opening with `Step N`' (plugins/session-workflow/skills/compaction-survival/references/anchor-spec.md:72-75). The scripts key on it. If track lines are unnumbered, `anchor_cursor` returns only the first line, one track of several (anchor_inject.py:468-489, same skill's scripts/), and one later `--step` makes the pointer show only that step. If they are numbered, `fold_candidates` offers every track line but the highest as an entry to fold below the tail marker (anchor_inject.py:1199-1219), which is a live track. The line shape itself is the triage's open design question C4."
  smallest_fix: "§2 Cursor: state the relation, for example 'track lines carry no `Step N`; the numbered-entry paragraph and `--step` apply to a run with one track', and let that paragraph gain only that scope phrase. Pin it in the text test."
  disconfirming_test: "Write a three-track Cursor from the new text and run `--head-fit`, `--step` and the pointer path on it."
  consumed_input: "Cursor bullets matched by `_CURSOR_STEP` (anchor_inject.py:156)"
  target_section: "section 2"

- id: FM-4
  severity: MAJOR
  title: "The moved wording section does not pay for the claims-table rows, and the criterion forbids any other move"
  evidence: "The section is about 39 words with its heading (plugins/humblepowers/skills/verification-before-completion/SKILL.md:85-89; evals/arms/verification-vnext/README.md:52 counts 32 for its text). The ceiling is 800 (scripts/word_budget.json:15), and FB/craft-collection/2026-12-25-triage-craft-collection-delta.md:574 records the body at 799. §5 adds two rows and widens the relay row, the 'Delegated work' section, 'Requirements met' and 'Artifact ships right'. Table pipes count as words (scripts/word_budget.py:51-56). My estimate is 90 to 110 words added, so 50 to 70 must come from other rules. The criterion says every rule stays in the body except the moved section. An implementer must overrun, drop a rule, or thin a row."
  smallest_fix: "§5: replace 'which pays for the rows' with the counted arithmetic, and name what else may move to the reference with its bright line kept in the body, for example the baseline-capture recipe (SKILL.md:79-83). Extend the criterion's exception to that text."
  disconfirming_test: "Draft the rows and run `word_budget.py --report verification-before-completion`."
  target_section: "section 5"

- id: FM-5
  severity: MINOR
  title: "keel's `waiting` rows leave the open set"
  evidence: "`_OPEN_STATUSES` is proposed, watch, accepted (triage_audit.py:69). E11a is `proposed` at FB/keel/2026-09-13-triage-post-0181-field.md:462 and `waiting - owner decision D4` in every later table, up to 2026-12-25:279. That document counts '2 waiting' among its open rows (line 198). Keyed by id, E11a disappears."
  smallest_fix: "§3: add `waiting` to the open statuses with a fixture, or name the exclusion as a known limit."
  disconfirming_test: "Look for E11a in `open-rows` on FB/keel."
  target_section: "section 3"

- id: FM-6
  severity: MINOR
  title: "A wrong §3 implementation can pass the acceptance criterion"
  evidence: "The criterion exercises only `SW` in `keel` and an unlisted folder. Nothing pins E, Q, W, `B`, the superseded rule, the sort order, the 160-character cut with balanced backticks, the escaped pipe, the two exit-2 usage errors, or the 'no such report' sentence. A reader that lists only SW passes."
  smallest_fix: "§3 criterion: add one fixture for each of these, including a cross-prefix superseded row and a table whose status is not the last cell."
  disconfirming_test: "Mutate the unique-id table to SW only and run the planned tests."
  target_section: "section 3"

- id: FM-7
  severity: MINOR
  title: "Widening `routed_rows` changes `coverage` on existing documents, and the shipped mechanics text goes stale"
  evidence: "Ten non-T rows with status `routed` sit in four keel documents (2026-06-06-tu-waves-triage.md:64-85, 2026-06-13-post-040-field-triage.md:335, 2026-06-14-post-050-field-triage.md:99 and 138, 2026-08-28-post-0150-delta-triage.md:280). Each becomes a routed row that needs a delivered path (triage_audit.py:313-316, 355-358). The spec does not say so. references/mechanics.md:35-36 still says 'a `T<n>` row whose status opens \"routed\"', while §3 limits the mechanics edit to the delta-form bullet and updates only docstrings."
  smallest_fix: "§3: state that coverage of those four closed documents turns red and is accepted, and add the mechanics.md:35 phrase to the edit."
  disconfirming_test: "Run `coverage` on the four documents before and after."
  target_section: "section 3"

- id: FM-8
  severity: MINOR
  title: "`--untriaged` has no shared function to call, and is silent for an uncovered report with no findings"
  evidence: "The untriaged set is computed inline in `build_index` (plugins/session-workflow/skills/feedback-triage/scripts/build_feedback_index.py:567-593). Only its parts are functions, and that file is outside the spec's module map. A report with no numbered proposal and no Misses or Friction bullet yields no line from `finding_ids` (triage_audit.py:83-99), though the index lists it as untriaged. The one-sentence case does not apply either, so the output is empty."
  smallest_fix: "§3 T376e: 'composes `_is_report`, `_is_triage_doc` and `extract_inputs_coverage`; a test asserts its stems equal the index's `### Untriaged` list on the same fixture; an uncovered report with no findings is named on its own line'."
  disconfirming_test: "Fixture with one uncovered report that has only a Context section."
  target_section: "section 3"

- id: FM-9
  severity: MINOR
  title: "Home resolution prints the wrong section for `same file, ...`, and may miss `Home` headers"
  evidence: "T379a's home is `same file, \"Re-review mode\"` (FB/craft-collection/2026-12-25-triage-craft-collection-delta.md:176). The nearest stated home above it is T316a's, `prompt-template.md` Output (line 174), so the table would name Output. keel's June tables head the column `Home` (for example FB/keel/2026-06-09-backlog-triage.md:86), and the spec says a header 'whose name is `home`'."
  smallest_fix: "§3 T376a: 'text after `same` is kept after the resolved home; the header match ignores case'."
  disconfirming_test: "Run `--table` on the craft-collection folder and read T379a's home."
  target_section: "section 3"

- id: FM-10
  severity: MINOR
  title: "PR01 cannot carry the CHANGELOG entry the header requires"
  evidence: "The spec's line 8 says 'six pull requests ... each with its CHANGELOG entry'. The only CHANGELOG files are the four under plugins/*/, and §1 touches scripts/ and evals/ only. The Definition of Done already treats PR01 as touching no plugin ('the five PRs that touch a plugin')."
  smallest_fix: "Header and section rules: 'five with a CHANGELOG entry; PR01 touches no plugin and has none'."
  disconfirming_test: "Glob CHANGELOG* in the worktree: four files, none at the root."
  target_section: "header, rules for every section"

- id: FM-11
  severity: MINOR
  title: "T296a names the wrong sentence by position"
  evidence: "In plugins/humblepowers/skills/brainstorming/SKILL.md:17-20 the second sentence of step 1 is 'Files, docs, recent commits - before asking the user anything they shouldn't have to repeat.' The sentence to replace, 'Read the area's ADRs and invariants; ...', is the third if the bold lead counts. A literal edit deletes the rule about not asking the user to repeat."
  smallest_fix: "§5: quote the sentence being replaced."
  disconfirming_test: "Read lines 17-20."
  target_section: "section 5"

- id: FM-12
  severity: MINOR
  title: "The `/anchor` recipe keeps teaching the old section shapes"
  evidence: "plugins/session-workflow/commands/anchor.md:76-88 tells the writer to number Cursor entries, gives In-flight work as 'ids, log paths, and a do-not-relaunch guard', and Parallel tracks as the peer's path and the never-touch surface. §2 rewrites only the reference and explains leaving out SKILL.md, not this file."
  smallest_fix: "§2: name commands/anchor.md, either as a short aligned edit or as a stated exclusion with its reason."
  disconfirming_test: "Compare the three bullets with the new reference text."
  target_section: "section 2"
```

**Prose**

§3 carries most of the risk. The spec checked that an id names one row. It did not check that the last cell is the status, or that successors stay within one prefix. Both fail on the folders it names (FM-1, FM-2). Its fixtures would not show either failure, because they use only `SW` in the standard table shape. FM-5 is the same kind of loss on one row.

In §2 the prose and the scripts read the same lines. The spec has to choose how a track line relates to `Step N`, even if that choice is temporary until C4 is decided.

In §5 the edit may still be possible by tightening, but the stated payment covers less than half of it by my estimate. §4 has a milder form of this. `prompt-template.md` takes four additions at a fixed 657 words with 'no field, rule or warning lost'. I found no gate that blocks it, so it is not a finding.

The brief's vocabulary nouns raised no finding.

```yaml
cleared:
  - "§1: nothing in the repository reads the runner's stderr or its line order. The CI, pre-commit and docs hits only invoke it, .githooks has no reference to it, and test_run_tests.py uses stderr only in assertion messages (evals/harness/test_run_tests.py:86-87)."
  - "§1: verdicts are unflushed and the reason goes to stderr (scripts/run_tests.py:99, 107). Both planned tests should be red on the base."
  - "§3: no id among keel E, Q and W names two different rows in the lines I read. SW I checked only in part."
  - "§3: 93 open SW rows is consistent with the source: 82 in keel's newest table plus the 11 it reports shipped only in prose. Inferred by counting lines, not run."
  - "§3: a pasted table with backticked ids restates no row, since `_ROW` needs a bare id after the pipe (triage_audit.py:68)."
  - "§3: red_proofs.json names two triage_audit tests (lines 76-79) and neither covers the 'not read' note, so removing that note's tests needs no change there."
  - "A leading [Unreleased] heading passes test_release_docs_agree.py (its HEADING at :99 skips it) and is not 'buried' for check_release_discipline.py:111-124."
  - "§4: the existing pins in test_review_panel_text.py and test_phase_briefs_text.py do not touch the text being edited."
  - "§5: test_vnext_arm.py needs shipped >= candidate (787 by its README), an unchanged description, and none of three row labels (:47-51, :62-77, :115-123). The planned rows do not collide with those labels."
  - "§5: reference_budget.json has no ceiling for the humblepowers references, so the moved section fits."
  - "§6: the paragraph at measurement.yaml:16-18 and the long line 4 are as described, and no comment line other than line 4 passes 100 characters."
  - "Row intent: T544a, T306a, T311a, T376a, T376e, T316a, T304b, T379a, T379b, T441a, T395a, T331a, T109a, T95a, T71b, T296a and T556a match the triage rows. T410a departs from the triage on purpose, and the reason is stated."
```

Not run by this reviewer: the base gate run and the 6.1 s timing; the 12, 93 and 223 row counts; the word counts (1,696, 657, 799 and 560); the red-on-base state of the new tests.

Unverified-offline: 4
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1
