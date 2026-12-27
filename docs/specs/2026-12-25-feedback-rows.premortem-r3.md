Spec-hash: d1ce7edca94690ea15a1b719119de01293924d9e7636e9fec12923078dcb8e81

docs/specs/2026-12-25-feedback-rows.premortem-r3.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.
Round 3, confirming pass over the round 2 folds. Same directives as rounds 1 and 2 (`pre-mortem-prompt.md`, keel 0.27.1), re-gate posture and rising bar applied. The header has no `Profile:`, so no profile sheet applies.

All paths are relative to the repository root. `spec:N` is a line of the current spec. Code was read in the base worktree.

**Resolution audit**

- FM-4: RESOLVED, spec:240-243. The payment is now the wording section (about 39 words), the repeated end of Boundaries (about 20) and tightening. I estimate that 30 to 50 words still have to come from tightening. The spec says so openly and names where to start.
- FM-13: RESOLVED, spec:244-247, with the criterion at spec:267. The exit-code mechanics, the inverse-edit restore and the baseline recipe stay in the body. "Exactly those three" matches evals/arms/verification-vnext/README.md:22.
- FM-14: RESOLVED, spec:195. The errors must now also print the usage line. The base does not print it for these calls: it stops at "no such doc" or "no such feedback dir" (plugins/session-workflow/skills/feedback-triage/scripts/triage_audit.py:426-435).
- FM-15: RESOLVED, spec:143-144. "Two sentences" matches the two edits at spec:167-168 and spec:181-182.
- FM-16: RESOLVED, spec:136-137 for the `--step` paragraph and spec:139 for the test that pins the changed lines of `commands/anchor.md`.

**Fold-introduced defects**

```yaml
- id: FM-17
  severity: MINOR
  title: "The module map still names only the three bullets of the `/anchor` recipe"
  evidence: "spec:77 says 'The `/anchor` recipe's three bullets'. The FM-16 fold added a fourth edit to that file, the `--step` paragraph (spec:136-137; plugins/session-workflow/commands/anchor.md:116-120). §2 and its criterion are correct, so nothing is built wrongly. Only the map is behind."
  smallest_fix: "spec:77: 'The `/anchor` recipe's three bullets and its `--step` paragraph'."
  disconfirming_test: "Read spec:77 beside spec:136-137."
  target_section: "Concept -> module map"
```

FM-17 is an advisory. It does not hold the verdict.

**Prose**

I found no contradiction between sections and no criterion that no longer matches its section. I checked these fold claims against the code:

- **§5, Boundaries.** The text to be removed (plugins/humblepowers/skills/verification-before-completion/SKILL.md:96-97) does repeat the rule at :44-49. The spec also tightens that second paragraph, so both copies change in one edit. The independent reader should check that "a bug fix is not done until that test exists", with its exceptions, survives. The criterion at spec:267 already requires it.
- **§5, scope of the removal.** The removed text is not one of the three procedures the arm displaces.
- **§2, `/anchor`.** The section-order test reads only the bold bullet names of the snapshot step (plugins/session-workflow/skills/compaction-survival/scripts/test_anchor_section_order.py:53-58). Rewording the bullets, or the later `--step` paragraph, does not break it if the names stay.

One note outside the spec: the saved round 2 pass and the saved series pass in `docs/specs/` each hold a private absolute path in their opening lines (line 7 and line 6). The path in the round 2 file came from my own report. The round 1 file still has two absolute paths, with the user name replaced. The spec's rule at spec:94 forbids private paths in committed text, so clean these files before the commit.

```yaml
cleared:
  - "The ledger rows for FM-13 to FM-16 point to the text that carries each fold, and the re-pointed rows for FM-1 to FM-12 still land on theirs."
  - "The arm's test needs no change: the three row labels and the `references/non-vacuity.md` string stay out of the shipped body, and the description does not move."
```

Not run by this reviewer: the word counts, the base gate run, and the row counts measured on the feedback folders. I also did not verify that the base worktree is at `1be3d81`.

Unverified-offline: 3
PREMORTEM-VERDICT: CERTIFIED pre-mortem-review@0.27.1
