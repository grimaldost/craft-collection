Spec-hash: 8f17fd5545757d8df02999add77d9a79f3532d19b102e9553332f74623eb7fa7

2026-12-25-feedback-rows.premortem-r2.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.
Round 2, re-gate. Directives are the same file as round 1 (`pre-mortem-prompt.md`, keel 0.27.1), re-gate posture and rising bar applied. No `Profile:` in the header, so no profile sheet.

`FB/` stands for `<home>/.claude/feedback/`. Other paths are relative to the repository root. `spec:N` is a line of the folded spec.

**Resolution audit**

- FM-1: RESOLVED. `B` is out of the id-keyed table with its reason (spec:154-158) and has a fixture (spec:194). Under id and description keying, B38's 2026-09-13 `proposed` row survives, because the later rows have different middle cells.
- FM-2: RESOLVED. A successor of any prefix keyed by id in that folder closes the row (spec:160-162), with both fixtures.
- FM-3: RESOLVED. Track lines carry no `Step N`, and the numbered-entry paragraph is scoped to one track (spec:120-124). The claim about the pointer matches `anchor_cursor` (anchor_inject.py:468-489).
- FM-4: PARTLY. The arithmetic is now stated, but two of the texts chosen to pay for the rows are ones the repository holds back until measured. See FM-13.
- FM-5: RESOLVED. `waiting` is an open status (spec:162-164). Three rows in keel is consistent with the source: E11a, plus two wordings of D5.
- FM-6: RESOLVED. Every rule now has a fixture (spec:194). One red-on-base claim is false, see FM-14.
- FM-7: RESOLVED. The mechanics sentence and the ten closed rows are named (spec:165-169). One stale scope line remains, see FM-15.
- FM-8: RESOLVED (spec:183-188).
- FM-9: RESOLVED (spec:174-179).
- FM-10: RESOLVED (spec:8 and 92).
- FM-11: RESOLVED. The replaced sentence is quoted (spec:252-254).
- FM-12: RESOLVED. The three bullets are named (spec:134-136). Nothing checks them, see FM-16.

Both departures from my round-1 fixes are sound. Keeping the last cell as the status is the smaller change, and removing `B` was one of the two options I gave.

```yaml
- id: FM-13
  severity: MAJOR
  title: "The FM-4 fold ships two displacements that the repository withholds until they are measured"
  evidence: "spec:239-243 moves the exit-code mechanics of gate step 3 and the baseline-capture recipe out of the shipped body. Those are two of the three procedures the vNext arm displaces. evals/arms/verification-vnext/README.md:22 says why they are 'here and not in the plugin': non-inferiority against the current body on the code class has not been measured. README:75-77 sets that obligation at margin -0.10. plugins/humblepowers/CHANGELOG.md:886-891 says the shipped body did not move on purpose, and that 'a test fails if any of it reaches the plugin before its evidence does'. That test looks only for three row labels and the string `references/non-vacuity.md` (evals/arms/verification-vnext/test_vnext_arm.py:115-123). Moving the same text to `evidence-fabrication.md` therefore passes every gate in the spec while breaking the rule. It also changes the control body the arm is to be measured against. The spec names the arm only for its word count (spec:51-52, 249-250)."
  origin: "Fold-introduced, and partly my own error. My round-1 fix for FM-4 suggested the baseline recipe without checking it against the arm's README."
  smallest_fix: "§5: keep both recipes in the body and pay from text the arm does not displace: the wording section, the second half of the Boundaries sentence that repeats the bug-fix rule (SKILL.md:96-97, about 20 words), and shorter rows. Or cite a dated owner decision that lets this displacement ship unmeasured, and record it in the CHANGELOG entry. Then make the exception in the criterion (spec:263) match."
  blast_radius: "The shipped body is the control for the vNext arm, so any later run of that arm compares against a different text."
  disconfirming_test: "Find a recorded result or owner decision that discharges 'The displacement' in the arm's README. I found none in the README or in the plugin CHANGELOG lines I read."
  target_section: "section 5"

- id: FM-14
  severity: MINOR
  title: "The usage-error fixtures cannot fail on the base as written"
  evidence: "spec:194 says each item is a fixture 'whose test fails on `1be3d81`', and ends the list with 'both usage errors exit 2'. The base already exits 2 for them. `coverage --untriaged <dir>` and `coverage --table <doc>` take the flag as the document name and stop at 'no such doc' (triage_audit.py:426-430). A correct implementation with an exit-code test would then break the criterion."
  smallest_fix: "spec:194: 'both usage errors exit 2 and print the usage line', which the base does not print for them."
  disconfirming_test: "Run both commands on the base and read stderr."
  target_section: "section 3"

- id: FM-15
  severity: MINOR
  title: "§3's scope line still allows one paragraph of mechanics.md, and the folded text needs two edits"
  evidence: "spec:142-143 says 'with one paragraph of `references/mechanics.md`'. spec:166-167 edits the `T<n>` sentence (mechanics.md:35-36) and spec:180-181 edits the delta-form bullet (mechanics.md:48-49), in different sections of that file."
  smallest_fix: "spec:143: 'with two sentences of `references/mechanics.md`'."
  disconfirming_test: "Read the two places."
  target_section: "section 3"

- id: FM-16
  severity: MINOR
  title: "The `/anchor` alignment has no check, and the recipe's `--step` paragraph keeps the old scope"
  evidence: "§2's criterion (spec:138) covers only the reference, so PR02 passes with commands/anchor.md untouched. commands/anchor.md:116-120 recommends `--step` with no one-track scope. On a Cursor of track lines, `--step` inserts `- Step 1: ...` on top (anchor_inject.py:547-556), and the pointer then shows only that line (:480-485)."
  smallest_fix: "spec:134-138: add the `--step` paragraph to the aligned text, and add to the criterion 'the text test also pins the changed lines of commands/anchor.md'."
  disconfirming_test: "Leave commands/anchor.md unchanged and run the planned PR02 checks."
  target_section: "section 2"
```

**Prose**

The §3 folds hold together. I attacked the id-keyed set again. In keel's 2026-10-19, 2026-10-26 and 2026-11-28 documents, the 'Promote now' tables end in a reason and not a status. Every id there is restated with a status in the consolidated table lower in the same document, so by-id reading is safe for keel. The other places the folds touch agree with each other: the header, the module map, the rules for every section, the manifest and the Definition of Done.

FM-13 is the one that matters. Every named gate would pass, so neither the judge nor the word budget would report it. Only the independent reader might, and the spec tells that reader the move is allowed.

```yaml
cleared:
  - "All twelve fold-ledger lines point to the text that carries the fold."
  - "The superseded rule is scoped to id-keyed rows (spec:160), so description-keyed rows keep their present behaviour."
  - "The other §3 fixtures should be red on the base: it reads no E, Q, SW, W or B row, `waiting` is not an open status, and `open-rows --table <dir>` stops at 'no such feedback dir'."
```

Not run by this reviewer: the fathom (57 to 182) and convoy (112 to 209) counts; the `waiting` count across folders; the word counts; the Spec-hash and the worktree's HEAD.

Unverified-offline: 4
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1
