Spec-hash: 1976445599e716863ceff3428106b9e5a4c5b84070da5d2fd45a93991f08a8b8

docs/specs/2026-12-25-feedback-rows.series-premortem-r2.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

SERIES pass, round 2: an audit of FM-1 to FM-13, then a search for defects the folds introduced. Anchors starting `judges/`, `prompts/`, `ops/`, `outputs/` or `series.toml` are relative to the series folder; all others are relative to the repository root at `1be3d81`. Spec line numbers are those of the spec as it stands now. I read files only. Base results come from the saved `outputs/base-judge-pr0N.txt`.

## Audit of round 1

| Finding | Status | What settles it |
|---|---|---|
| FM-1 reflective test runners | resolved | `judges/common.py:74` accepts a `globals()` block and `:67` reads stdout and stderr. `prompts/pr06.md:17` agrees. |
| FM-2 literal phrases | resolved | Line 18 of all six briefs asks for the spec's own key words and for the opening words of an extended sentence. `judges/pr04.py:9` accepts three wordings. |
| FM-3 shared stash | resolved | Line 16 of all six briefs forbids it and gives two other ways to see the red. |
| FM-4 commit message file | resolved | Line 15 of each brief names its own file and asks for the message to be read back. |
| FM-5 template headings | resolved | `prompts/pr04.md:7` |
| FM-6 the 160 characters | resolved | `prompts/pr03.md:7` states the reading, and it matches `judges/pr03.py:35` and `:49`. |
| FM-7 flush of a PASS verdict | resolved | `judges/pr01.py:6-8,16,21,24`: a passing module comes first, and the next one waits for its verdict. |
| FM-8 T rows, routed rows, `T<n>` | resolved | `judges/pr03.py:69-76`. On the base the first two are red and the T rows compare 374 with 374 (`outputs/base-judge-pr03.txt:48-50`). |
| FM-9 moved recipes | moot | The spec now keeps the three procedures in the body (`docs/specs/2026-12-25-feedback-rows.md:244-247`), and `judges/pr05.py:15` checks that. My proposed check would now be wrong. |
| FM-10 red proof of PR06 | resolved | `judges/pr06.py:14` runs it. |
| FM-11 shared timing file | resolved | `ops/gate.py:47-48` survives a damaged file; `:56` writes only on a full run. |
| FM-12 gate load | resolved | `series.toml:5` (two gates at a time) and `:19` (7200 s). |
| FM-13 cut gate report | resolved | `judges/common.py:78` prints every FAIL again at the end. |

## New findings

```yaml
- id: FM-14
  severity: MINOR
  evidence: "prompts/pr02.md:7; docs/specs/2026-12-25-feedback-rows.md:136-137; judges/pr02.py:15-16"
  failure: "An implementer who follows the brief's file list leaves the `--step` paragraph of commands/anchor.md alone and is judged red."
  cause: "The spec gained a fourth edit in that file: the paragraph on `--step` says it applies to a run with one track. The judge checks it, but the brief still limits the file to '(three bullets)'."
  smallest_fix: "prompts/pr02.md:7: replace '(three bullets)' with '(its three bullets and the paragraph on `--step`)'. Make the same change in ops/make_series.py if it still generates the briefs."
  disconfirming_test: "Edit only the three bullets and run pr02.py: 'FAIL /anchor recipe: --step is scoped to a run with one track'."
  consumed_input: "The text blocks of plugins/session-workflow/commands/anchor.md that contain `--step`."
  target_section: "section 2"

cleared:
  - "judges/pr02.py:15 finds the right text: `--step` occurs in two blocks of commands/anchor.md (lines 68 and 117), and the spec's words 'a run with one track' in either block pass."
  - "judges/pr03.py:62 agrees with the spec, which now asks both usage errors to print the usage line. On the base both exit 2 without it, so the check is red for the right reason."
  - "judges/pr03.py:70: the fixture is one routed row under the widened expression; its header and rule lines are not counted."
  - "judges/pr03.py:71-76: the base copy needs only the two scripts it writes. No T row in the real craft-collection folder has a `waiting` status today, so the new open status does not break the comparison."
  - "judges/pr05.py:15 is green on the base, so it guards text that must stay. evals/arms/verification-vnext/README.md:22 names the same three procedures as the spec and the brief."
  - "The PR05 size window is open: 787 to 800 words, and the body is at 799 (outputs/base-judge-pr05.txt:13)."
  - "The PR06 red proof works in a tree with no git history for test_schema.py: its decision template has `commit: PENDING`, which fails the same gates without git (scripts/validate.py:1236-1239 and 1568-1571 under plugins/experiment-discipline/skills/experiment-rigor). A red there comes from the new test."
  - "judges/pr01.py: with test_0 and test_b passing and test_a and test_c failing, '2/4 passed' is the right summary."

conditions:
  - "FM-14: in prompts/pr02.md:7, name the `--step` paragraph beside the three bullets."
```

**Folds.** Twelve of the thirteen findings are resolved and one is moot. I found no judge that would refuse a correct implementation of the present spec. The one defect the folds left is a brief that fell behind a spec edit (FM-14).

**Left to the independent reader, by design.** The judges do not check that the reference tests cover the changed lines of `commands/anchor.md`, or that no rule was lost in a tightened text. The spec gives the second to an independent reader.

**Before committing the round 1 report.** Its introduction names the series folder by an absolute private path. Replace that path with "the series folder" if the file goes to the public repository.

**Not verified, because it needs execution:**
1. That `cmd.exe` starts the unquoted interpreter path in `series.toml`. The saved outputs do not show whether they came through `convoy gate`.
2. The judges on a real correct branch. The fixtures were traced by hand.
3. The pre-commit hooks when several worktrees commit at once.

**Profile and vocabulary.** The spec declares no profile, so no sheet was applied. No vocabulary was pasted, so there are no noun findings.

Unverified-offline: 3
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.27.1
