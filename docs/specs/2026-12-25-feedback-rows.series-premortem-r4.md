Spec-hash: 504ab123e9be1a57d23947700fa27bafefeebe95f6a4eb528a1526a37679741c

docs/specs/2026-12-25-feedback-rows.series-premortem-r4.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

SERIES pass, round 4, over PR07 and PR08: an audit of SM-20 to SM-28, then a search for defects the folds or the rewritten section 8 introduced. `prompts/`, `ops/` and `series.toml` are relative to the series folder. `uv-archive/` and `oa-archive/` stand for the two source folders that `prompts/pr08.md:9-10` names. Every other path is relative to the repository root, and spec line numbers are those of the spec as it stands now. I read files and ran nothing; results marked "relayed" come from the dispatch.

## Audit of round 3

| Finding | Status | What settles it |
|---|---|---|
| SM-20 real commands before the PATH is proved | resolved | `prompts/pr08.md:12` allows only `echo` or a name that exists nowhere, says what the refusal tests may hold, and forbids typing or pasting a listed command at every stage. The new refusal of file targets is not in it: see SM-29. |
| SM-21 baseline with the same hooks | resolved | `prompts/pr08.md:35` and spec line 424 both name 0.6.3 and 0.31.3. Relayed: 0.6.4 and 0.32.0 differ from the base only in tests; 0.6.3 and 0.31.3 differ in hooks. |
| SM-22 old programs run, or families taken whole | resolved | `prompts/pr08.md:8`: never run or import them, what to leave out, never loosen the refusal, list what was left out. The rule needs one more family now: see SM-29. |
| SM-23 the owner_acts_gate half without protection | resolved | `prompts/pr08.md:12`, last sentences; spec lines 353-354 agree on the state folder. |
| SM-24 which of Git's two bash programs | resolved | `prompts/pr08.md:17` and spec lines 395-397 agree. Relayed: measured on this machine. |
| SM-25 no named scratch folder | resolved | `prompts/pr08.md:6` names it, and `:24` agrees. |
| SM-26 the `ok:` line | resolved | `prompts/pr08.md:26` |
| SM-27 form of the skill names in PR07 | resolved | `prompts/pr07.md:7` |
| SM-28 whole suite in the local gate | resolved | `series.toml:41` limits the suite to pr01-pr06; `:43-55` add one check each for pr07 and pr08; `ops/gate.py:40` runs the script gates and ruff when `--gates` comes with `--only`. |

## New findings

```yaml
- id: SM-29
  severity: MINOR
  failure: "Watching the new 'absolute file target' test fail writes a file outside the run folder, and a ported family makes the harness exit 2 on its own corpus."
  evidence: "docs/specs/2026-12-25-feedback-rows.md:368-371, :424; prompts/pr08.md:8, :12; uv-archive/newfam.py:16-17"
  cause: |
    The spec now also refuses a redirection target or file argument that is absolute or holds `..`. The brief's list of refused forms does not have it. Its rule for those tests, a program name that exists nowhere, does not protect here: bash creates the target of a redirection before it looks for the program. So the red stage, with a harness that does not refuse yet, writes the file. The brief's list of families to leave out misses it too: the old corpus has `tee /dev/stdout`, `tee /dev/fd/1`, `tee /proc/self/fd/1` and `. /dev/fd/0`, and only `/dev/null` and `/dev/stdin` are allowed.
  smallest_fix: |
    prompts/pr08.md:12, in the list of refused forms: add 'an absolute file target or one with `..`', and after 'use such a name': 'and a file target in them points inside the scratch folder or the test's own temporary folder, since bash creates it even when the program does not exist'. prompts/pr08.md:8: 'name a program or a file target by an absolute path (`/dev/null` and `/dev/stdin` apart)'.
  disconfirming_test: "In a temporary folder, run `no_such_name > <that folder>/x` in bash and look for the file x."
  target_section: "section 8 (brief PR08)"

- id: SM-30
  severity: MINOR
  failure: "The refusals land in the shared runner, and the owner_acts_gate half exits 2 on good cases or loses them in silence."
  evidence: "prompts/pr08.md:12 ('Both halves start bash through that one confined runner'); docs/specs/2026-12-25-feedback-rows.md:359-371, :378-380; oa-archive/files/r3-bash/gen.py:33, :36, :140"
  cause: |
    The spec lists the refusals under uv_enforce only. In the other half nothing runs, and its families hold `command -p` before the governed command and targets such as `/c/tmp/f`. An implementer who puts the refusals in the one runner, or applies the leave-out rule of line 8 to both programs, drops cases that the comparison must read.
  smallest_fix: |
    prompts/pr08.md:12, after 'the reading of a function included': 'What the two halves share is the environment, the PATH, the folder and the time limit. The refusals of section 8 and the leave-out rule above are for uv_enforce, whose commands run; the owner_acts_gate corpus keeps `command -p` and absolute targets.'
  disconfirming_test: "Give the finished harness an owner_acts_gate case `command -p git config --global user.name foo` that the candidate misses: it must be a regression, not exit 2."
  target_section: "section 8 (brief PR08)"

cleared:
  - "Apart from SM-29 and SM-30, the brief agrees with the rewritten uv_enforce part: recorders, wrappers, refusal of login shells, `command -p` and PATH assignments, choice of bash, state folder, baselines."
  - "ops/gate.py: `--only` with several paths after `--gates` parses as meant, and a run with `--only` does not overwrite times.json (`:56`)."
  - "series.toml: every phase now has exactly one check for gates and tests and one judge. The PR07 and PR08 entries did not change otherwise."
  - "If PR08 never created its test file, its gate check would still pass, because the name would match nothing. evals/harness/test_red_proofs.py does not catch that alone; the held-out judge must."

conditions:
  - "SM-29: add file targets to the refused forms and to the leave-out rule in pr08.md, and keep the targets of those tests inside a temporary folder."
  - "SM-30: say in pr08.md:12 that the refusals and the leave-out rule are for the uv_enforce half only."
```

All nine findings of round 3 are resolved. The two new ones come from the rewrite of section 8, which the brief has not caught up with. Both are fixed by a sentence in `prompts/pr08.md`, and neither needs another round. PR07 can start now. PR08 can start once the two conditions are applied.

**Not verified, because it needs execution:** a run of the two new checks of `series.toml` through `convoy gate`.

**Profile and vocabulary.** The spec declares no profile, so no sheet was applied. I have no noun findings.

Unverified-offline: 1
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.27.1
