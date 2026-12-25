---
name: verification-before-completion
description: "Evidence before completion claims: identify the command that would prove the claim, run it fresh in this session, read the full output including exit code, and only then state the result — with the evidence. Use when about to report work as done, fixed, passing, or ready; before committing, opening a PR, or moving to the next task; when relaying a subagent's result (verify the diff, not the report); and when adding a regression test (red-green it: revert the fix, watch it fail, restore, watch it pass). Claims match their evidence — 'tests pass' means this session's run with zero failures, not a previous run or an expectation; if verification fails, the deliverable is the actual state with output. Prefer wiring recurring checks into pre-commit or CI over re-remembering them. Not for designing what to verify (a test-strategy concern) — this skill governs the moment of claiming, not the shape of the suite."
---

# Verification Before Completion

Evidence before claims — a **rigid** skill. The bright line: **a
completion claim is made only after the command that proves it has run in
this session and its output has been read.**

## The gate

Before stating any status — done, fixed, passing, ready, complete:

1. **Identify** the command that would prove the claim.
2. **Run it**, fresh and in full — not a remembered result or partial check.
3. **Read** the output: exit code, counts, failures, warnings. (`$?` is the
   LAST command's exit code — read it right after the bare command, never
   after a pipe; capture output to a file instead.)
4. **State the result that the output supports.** Confirmed → the claim, with
   the evidence. Refuted → the actual state, with the output. A true "still
   failing" beats a false "done".

## What claims require

| Claim | Requires | Not sufficient |
|-------|----------|----------------|
| Tests pass | This session's run: zero failures | A previous run, "should pass" |
| Linter clean | Linter output: zero errors | A partial check, extrapolation |
| Build succeeds | Build command: exit 0 | Linter passing, logs looking fine |
| Bug fixed | Symptom re-tested gone **and** a regression test that red-greens | Symptom gone, no test left behind |
| Regression test works | Red-green verified (below) | The test passing once |
| Delegated work done | The diff inspected, checks re-run | Another actor's report by any channel: a subagent, a peer session, a workflow's summary |
| Claim handed on or recorded (a command someone will run, a figure, a fact in a document) | The reading that shows it, with the condition it was measured in; a recommendation about existing work cites that work's record | Recall |
| Operation applied (a rebase, merge, upgrade, deploy or data move) | The end state read back on each target the request named | A success line or exit 0 |
| Requirements met | Line-by-line check against the request in the user's words and the plan | Tests passing |
| Artifact ships right (wheel, image, bundle; SQL, a generated script or plan) | The built artifact inspected directly; emitted output run once on its real target | A green editable/CI run (may never build it); a green suite over a double |

## Regression tests are red-green verified

Write the test → it passes → revert the fix → it fails → restore it → it
passes again. A regression test never seen failing against the bug proves
nothing.

**A bug fix is not done until that test exists** — even a one-line fix, even when
you judged the test-driven-development cycle not worth loading (its exceptions
hold: throwaway spikes, generated code, pure config — agreed with the user, not
self-granted). Shipping without it, however "obvious" the fix, is an unverified
durability claim, not a smaller scope.

## A verifier is trusted green only after it has been seen red, over real input

Likewise for *any* verifier — a gate, a parity diff, a contract check, an eval
assertion. A check seen only green is indistinguishable from testing nothing.
Confirm both halves: it read the input you think it did — count the files, rows,
or cases it saw — and it can fail. Plant a known violation, confirm the catch,
then remove the plant **by the inverse edit**; a checkout discards that file's
other changes, and only a byte-precise restore is verifiable.
`references/evidence-fabrication.md` catalogues the four ways evidence goes
wrong: invented events, confabulated anchors, silence read as finished, a gate
green because it never ran; and the wording that signals an unverified claim.
(Canonical non-vacuity matrix, when installed: `data-engineering-discipline`'s
`scenarios.md`, Step 8.2.)

## Delegated work

A subagent's "success", like another actor's report by any channel (a peer
session, a workflow's summary), is a claim, not evidence. Inspect the diff, run
the verification yourself, and report what you observed, including any gap
between report and diff.

## Finishing a change

Before committing, opening a PR, or moving on: the full test command ran this
session with zero failures; requirements re-read and checked off
individually; the output is pristine — no stray errors or warnings. Recurring
checks belong in pre-commit or CI, not memory. With irreducible pre-existing
failures, the honest gate is "zero net regression" against a baseline, not
absolute zero: diff this run's failure set against the baseline's, require an
empty difference, and capture the baseline by stashing the change and running
the suite, or by running it at the base commit.

## Boundaries

Designing what to verify — suite shape, coverage strategy — is test-strategy
work. This skill governs the moment of claiming. The reproducing-test cycle for
a fix belongs to test-driven-development, whose evidence this skill takes.
