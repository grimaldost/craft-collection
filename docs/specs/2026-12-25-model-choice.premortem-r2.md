Spec-hash: c228a57996102bce2bf65ca41d68bc470d34ecb7c4c8458a736cdc93a6151766

spec.premortem-r2.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

# Pre-mortem, SPEC pass, round 2: model choice for several harnesses and model families

**Anchors.** In this copy a path outside craft-collection is reduced to its file name, after its repository when it has one; `spec.md` is the draft this pass read. `registry:` is the registry repository's checkout at 1981dee. `railform:` is the local railform checkout; I did not compare its commit with the pin in ci.yml.

**Profile.** The header declares none, so no profile sheet was applied. The vocabulary was read and gives no noun finding.

**Method.** I read the spec whole and formed my findings before opening round 1. FM-40 and FM-42 were found first and then matched to round 1's FM-18 and FM-4.

```yaml
- id: FM-34
  severity: MAJOR
  evidence: "spec.md:91-93 and 1220-1227 run `python scripts/run_tests.py plugins/humblepowers/hooks`. scripts/run_tests.py:30-40 looks only in <root>/plugins, <root>/evals and <root>/scripts, and lines 70-72 print 'no test_*.py files found' and return 1. The hooks folder has none of the three; its test sits directly in it (plugins/humblepowers/hooks/test_hooks_registration.py). The skill's folder works only because it has a scripts/ subfolder."
  smallest_fix: "In Gate commands and section 8, replace the second command by one that reaches the folder: run each hooks/test_*.py under plain python and require the ok:/skip: line, or name a change to run_tests.py as part of section 8."
  blast_radius: "If run_tests.py is changed: the whole craft-collection suite, and the pre-push hook that calls it."
  disconfirming_test: "Run `python scripts/run_tests.py plugins/humblepowers/hooks` on the clone; exit 0 refutes this."
  consumed_input: "run_tests.py's SEARCH_DIRS joined to its root argument."
  target_section: "Gate commands; section 8; section 14 (its payload tests run in this job)"

- id: FM-35
  severity: MAJOR
  evidence: "spec.md:1315-1318 puts the trailer 'Changelog: none (...)' on the phase-2 pull requests, and 1322-1323 judges the release by check_release_discipline.py against main. That script reads every commit in merge-base..HEAD (scripts/check_release_discipline.py:223-225) and returns 0 as soon as ONE carries the trailer (273-279), before it looks at the version. Pull requests land by merge commit, so the trailers stay in the range (CONTRIBUTING.md:298-300). The release pull request therefore passes with no version bump, and no installed copy would receive the release. The release convention is also missing: a head branch release/<plugin>-<version> or a 'release:' title (CONTRIBUTING.md:276-279, 383), which railform's release check needs (railform:release_check.py:214-236)."
  smallest_fix: "Section 15: state that the check is waived by the inner trailers, and add its own criterion: plugin.json's version is greater than main's and equals the top CHANGELOG heading, shown by command. Open the pull request from release/humblepowers-<version>. Say the trailer is one line; the parser rejects a wrapped one."
  disconfirming_test: "On a scratch branch, make one commit with the trailer that touches plugins/, bump nothing, and run the check with --base origin/main; exit 1 refutes this."
  consumed_input: "git log --format=%(trailers:key=Changelog,valueonly) over merge-base..HEAD."
  target_section: "section 15; Order and repositories"

- id: FM-36
  severity: MAJOR
  evidence: "spec.md:1252-1257: registry is the date of the last commit that touched routes/, and a file goes stale 'when nobody has reviewed the registry'. But harvested outcomes live in routes/outcomes/ (spec.md:175, 1020-1021, 1242) and section 21 writes catalog.toml by script. Each such commit moves registry and source_commit with no review, so with a regular harvest or refresh the 30-day rule the owner accepted (decision 3) stops firing at the next render. Each harvest also turns --check red. The draft ADR carries the same contradiction (the registry's decision record, lines 63-67, 84-90, 94). Also, render reads 'the four registry files' (spec.md:1251), so no stated input carries the measured cost that 1022-1024 says the next render writes."
  smallest_fix: "Take registry from the review date stored in policy.toml, not from a commit. Take source_commit from the last commit touching the files render reads. Either move outcomes out of routes/, or exclude them and name the file where harvest's measured cost is written for render to read. Make the same edit in ADR decisions 2, 5 and 6."
  blast_radius: "file/1's registry and source_commit, the prediction id, section 11's criterion, the draft ADR."
  disconfirming_test: "On paper: the last review is 40 days old, harvest commits today, render. Does resolve warn registry_stale?"
  consumed_input: "git log -1 -- routes/ as read by render, and the registry value step 2 compares."
  target_section: "sections 9, 10, 11, 21; step 2; the registry's decision record"

- id: FM-37
  severity: MAJOR
  evidence: "Outputs with no rule. (a) A request that fails step 0: resolve appends a resolution line (spec.md:1011), whose schema requires role_group from a five-value enum with no null (spec.md:615, 657-658). A request with a missing or invalid role has none, so section 7's 'each ledger line validates' (1214-1215) cannot hold for the incomplete_measure case that section 5 requires (1183-1184). The prediction id is a digest of the canonical request (918-920), which is undefined for an invalid one, yet it is required (323). (b) effective_class and class_basis allow null (338-339), and no rule says when: for a list emptied at steps 1 to 3 one reader writes null and another the computed class. (c) An escalation is computed by running every step again with attempt escalation (905-911). For an enumerated request that applies class_floor.repair and sets class_raised (847-850); nothing says whether the inner run's warnings reach the response. (d) When failed_class raises the class and no floor does, class_basis has no value that says so."
  smallest_fix: "Add a short table 'what the response and the ledger line hold when the list empties at step N'. Make role_group nullable, or say an invalid request writes no line. Say what the id digests then. State that warnings and excluded come from the outer run only. Add an escalation value to class_basis or state that it stays measure."
  blast_radius: "The response/1 and outcome/1 schemas and every golden response."
  disconfirming_test: "Two readers write by hand the full response and ledger line for (1) a request without role and (2) an enumerated, gated first attempt against the factory table, then compare them."
  target_section: "The rules of resolve; Contracts (response/1, outcome/1); section 7"

- id: FM-38
  severity: MAJOR
  evidence: "spec.md:861-865: the second-reader rule has no condition on attempt or on the effective class, so it also applies inside the escalation re-resolve (905-911). Its grant is provisional, but escalation.status allows only inherited and qualified (422). Case: role review, second_reader true, subscription_headroom false, two provisional review routes of different models. Claude goes to waiting; candidate X's re-resolve leaves only Y, provisional, so the response fails its own schema. It would also escalate a failed review to a reader the rule says is 'never the only judge'."
  smallest_fix: "Add to the second-reader rule: 'it applies only when attempt is first', and require a full admission for an escalation route."
  disconfirming_test: "Resolve that case by hand and validate the escalation object against spec.md:416-430."
  target_section: "The rules of resolve, step 4 and Escalation"

- id: FM-39
  severity: MAJOR
  evidence: "spec.md:886-893: a money route with no measured cost is never compared with the ceiling, and the default order.unknown_cost is warn (947). When spent_usd has used the task ceiling or spent_today_usd has used the day's US$ 20, the ceiling left is zero or below and the command still lists that route, with cost_unknown as its only signal. Request 6 to the convoy session says 'spending stops at the first one reached' (1102-1105), and the ceilings are the owner's answer to decision 13. The second readers of decision 12 are routes with no measured cost."
  smallest_fix: "Step 7: 'when the ceiling left is zero or below, every money route is counted under ceiling, whatever its cost basis', plus one case in section 5."
  disconfirming_test: "Resolve with spent_today_usd 20 and one money route whose measured cost is null."
  target_section: "The rules of resolve, step 7; section 5"

- id: FM-40
  severity: MAJOR
  evidence: "spec.md:1275-1277: models.toml 'keeps only its identifier rows until section 34' because three readers need it. Two of them also read [meta]: plugins/humblepowers/skills/choosing-models/scripts/emit_lineup.py:45, 63-64 (last_reviewed, printed in every emission) and plugins/humblepowers/skills/refresh-models/scripts/mirror_check.py:87-94, 148-149 (each stamped mirror becomes a finding without it). plugins/humblepowers/skills/refresh-models/SKILL.md:41-42 also needs review_by. plugins/humblepowers/skills/choosing-models/scripts/test_emit_lineup.py:86-89 fails when last_reviewed is absent and is not a rubric test, so section 12's 'run_tests.py passes with the rubric's tests removed' fails. Section 34's promise that the refresh skill 'keeps working as today' if the series stops (1473-1475) is false."
  smallest_fix: "Section 12: 'models.toml keeps its [[models]] rows and [meta].last_reviewed and review_by'. Name test_shipped_lineup.py and test_meta_evidence.py among the tests to rewrite; test_shipped_lineup.py also pins the old identifiers that section 5 changes (lines 22-26)."
  disconfirming_test: "Strip models.toml to its [[models]] rows in a scratch clone and run test_emit_lineup.py."
  consumed_input: "models.toml [meta].last_reviewed and review_by."
  target_section: "sections 5, 12, 34"

- id: FM-41
  severity: MINOR
  evidence: "spec.md:812 gives registry_stale 'when stale is above zero or the mode is refuse'; the prose at 836-840 applies refuse only when the file is stale. With mode refuse, a fresh file and every grant expired, the table says registry_stale and the prose says no_route_for_role_class. The text also does not say what stale counts, or whether the registry_stale warning is set, under refuse."
  smallest_fix: "Table row: 'when stale is above zero, or the file is stale and the mode is refuse'. State the counter and the warning for refuse."
  disconfirming_test: "Fill in the reason for that input from the table and from the prose."
  target_section: "The rules of resolve, step 2"

- id: FM-42
  severity: MINOR
  evidence: "spec.md:1475-1478: a search of six repositories must find the four identifiers nowhere else outside the listed exclusions. claude-haiku-5-5 also sits in convoy:scaffold.py:82, fathom:smoke.py:96, fathom:armingprobe.py:41, fathom:arming.md:39 and fathom:recipe-guardrail-tiers.md:72, 88. No section changes them and no exclusion covers them."
  smallest_fix: "Exclude probe defaults and reference examples by name, or assign the files to sections 29 and 32."
  disconfirming_test: "Run the search on the clones, ignoring the excluded classes."
  target_section: "section 34"

- id: FM-43
  severity: MINOR
  evidence: "spec.md:1437-1442: section 29 changes convoy's governance.py AND emit_lineup.py, which lives in craft-collection. The order table gives PR29 one repository, convoy (1553), built by the convoy session, so no pull request builds the ordered-candidates format that section 13 defers to it (1287-1288)."
  smallest_fix: "Split the emission format into its own craft-collection task before PR34, or add it to PR34 with its own criterion."
  disconfirming_test: "Find the row of the order table that edits emit_lineup.py in phase 5."
  target_section: "section 29; PR manifest; order table"

- id: FM-44
  severity: MINOR
  evidence: "spec.md:1369-1371: section 20 closes with one record 'per route and class'. The enumerated class needs section 18, and PR18 depends on PR20's bounded baseline and on the owner's yes (1545-1546). On a no, section 20 can never close. PR27 depends only on PR26 (1551), yet GPT-6 Luna is tested on the enumerated class (1594)."
  smallest_fix: "Section 20's criterion: 'per route for the bounded class; for the enumerated class when section 18 gave a yes'. PR26 and PR27: enumerated routes depend on PR18, and state which tasks Luna gets on a no."
  disconfirming_test: "Walk the dependency table with a no in section 18."
  target_section: "sections 18, 20, 26, 27; order table"

- id: FM-45
  severity: MINOR
  evidence: "spec.md:1412-1415: fifteen task runs plus a real smoke test per paid route, up to five more sets of paid calls. The approval covers fifteen paid runs under a ceiling of US$ 25 (brief, phase-1 brief:64), and Non-goals repeats 15 runs (spec.md:105-106). The ceiling holds; the run count does not."
  smallest_fix: "Say the smoke calls are extra to the 15 runs and inside the US$ 25, and put that sentence to the owner before PR26."
  disconfirming_test: "Count the paid calls of PR26 for five routes."
  target_section: "section 26; Non-goals"

- id: FM-46
  severity: MINOR
  evidence: "Section 14 names one pin to update (spec.md:1300-1302). Also affected: plugins/humblepowers/hooks/test_hooks_registration.py:31-33 (hooks must equal ['UserPromptSubmit']); the root README hook counts (scripts/test_release_docs_agree.py:19-22, 226-238). The hook reads hook.mode from policy.toml, while CONTRIBUTING.md:23-25 says hooks avoid tomllib so that they import on older interpreters. There the hook would crash and fail open, ignoring the owner's deny."
  smallest_fix: "Name both pins and the README text in section 14. Say how the hook reads its mode below Python 3.11, or record that as a limit."
  disconfirming_test: "Register the hook in a scratch clone and run the two tests."
  target_section: "section 14"

- id: FM-47
  severity: MINOR
  evidence: "spec.md:1270-1272 resolves a set of tasks 'in the script that launches them'. The design has the routes resolved before launch and passed to the workflow as an argument of the script (documento-rev88.md:846). If a workflow script cannot run a command (inferred, not verified), the instruction cannot be followed on that surface."
  smallest_fix: "Use the design's wording: 'before launching, one call per task; in a workflow the resolved routes enter as the script's argument'."
  disconfirming_test: "Try to start a subprocess from a workflow script."
  target_section: "section 12"

- id: FM-48
  severity: MINOR
  evidence: "registry:pyproject.toml:16-26 has no jsonschema, yet section 11's criterion is that the output validates against the vendored schema (spec.md:1258-1266). PR10 depends on PR09 only (1532), but harvest reads outcome/1 lines and coverage reads resolve responses, contracts that PR04 lands."
  smallest_fix: "Section 11: name the dev dependency and the uv.lock change. PR10 depends on PR09 and PR04."
  disconfirming_test: "Run uv sync in the registry repository and import jsonschema."
  target_section: "sections 10, 11; order table"

- id: FM-49
  severity: MINOR
  evidence: "spec.md:1146-1157 lands the pre-mortem files with the spec, but the four permitted edits and the needle search are written for 'the landed copy' of the spec. The saved passes cite registry repository file paths and session folders."
  smallest_fix: "Say whether the pre-mortem files land verbatim, and run the same search over them."
  disconfirming_test: "Search the saved passes for the private names the search uses."
  target_section: "section 3"
```

```yaml
cleared:
  - "The third example follows from the rules (worked by hand in the prose): spec.md:726-777."
  - "Section 8's job can join gate.needs without editing the owned block: adopt builds needs from every job in the file (railform:adopt.py:497-511). 'railform's own configuration' means re-running adopt."
  - "Golden JSON files are LF on Windows checkouts: .gitattributes:5-7."
  - "ci.yml has no branch filter on pull_request, so pull requests to the integration branch run CI: .github/workflows/ci.yml:3-6. The name series/model-choice fits railform's default pattern: railform:default_frame.toml:113."
  - "The Agent tool takes effort since Claude Code 2.1.292, so the hook's trigger exists: plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md:29-30."
  - "99 rows with an expected answer and 13 without (7, 2, 4): fixture_count.txt:1. With judge agent_review the gate exception never applies, so the three-line table of section 6 holds."
  - "convoy's model is one per series or per task and the same for every role: convoy:governance.py:116-122. The key list exists: convoy:spec.py:52-63."
  - "The planned number of the registry's decision record and craft-collection ADR 0016 are still the next free numbers (directory listings)."
  - "The renderer's refusal follows its precedent: registry:work_vocabulary.py:218-245, with the reason in that precedent's record, lines 94-96."
  - "None of the six refused proposals is adopted (spec.md:117-120). All 14 review items have a disposition (1063-1078). No unverified supplier fact is stated as fact."
```

## Prose

**How it most likely fails.** The core of the rewrite is sound: the rules now give one candidate list for ordinary input. What remains sits at the edges and in the folds. Four folds of round 1 introduced or left a defect in the thing they fixed: the test command (FM-34), the release check (FM-35), the staleness date (FM-36) and the kept table (FM-40). FM-35 and FM-36 are the worst, because both fail silently: a green release that no copy receives, and a stale-file rule that never fires.

**The third example, by hand**
- Reach drops Fable, so `reach` is 1. No grant is expired or stale, and the data value is public.
- The effective class is `bounded` with no floor. Sonnet, Opus and the paid route are fully admitted. Haiku enters by the gate exception, one class below.
- All are of intent `standard`. The order is Sonnet (bounded), Opus (open), Haiku (first attempt only), then the paid route (money).
- Sonnet and the paid route escalate to `open`, which gives Opus. Haiku escalates from `enumerated` to `bounded`, which gives Sonnet. Opus gives `open_class`.
- The only warning is `daily_spend_unknown`. The example matches on every point.

**The eight points**
1. **Rules.** One answer for ordinary input. Not for early exits, for warnings of the inner escalation run (FM-37), or for `refuse` (FM-41).
2. **Example.** It follows.
3. **Schemas.** They carry the fields that `verify`, the ledger and coverage need. The exceptions are the ledger's `role_group`, the unexplained nulls (FM-37) and the escalation status (FM-38).
4. **Two repositories.** The rule that no tool depends on the registry at run time is held as the spec says, and the ADR agrees with the spec. Both share the date defect of FM-36.
5. **Sections 1 to 15.** Sections 7, 8 and 12 have criteria that cannot be met as written; section 15 has one that cannot fail.
6. **Sections 16 to 34.** Honest about what is unknown, and paid acts sit behind owner answers. The smoke calls of the pilot go past the approved run count (FM-45).
7. **Ordering.** The port's precondition is now in the right place. Gaps: FM-43, FM-44, FM-48.
8. **Refused proposals, supplier facts, review items.** Clean.

**Round 1 findings against the current text**

| Finding | State | Where |
|---|---|---|
| FM-1 | folded | spec.md:717-777; `gate_exception.order` at 954 |
| FM-2 | folded | `launch_model`, 218-220, 402, 467; section 12 at 1270 |
| FM-3 | folded | 1521-1526, 1533-1542; section 15 preconditions |
| FM-4 | in part | sections 5 and 12 folded; section 34's search still fails (FM-42) |
| FM-5 | folded | `task_ref`, 309, 918-925 |
| FM-6 | folded | 615-661; the new required field causes FM-37(a) |
| FM-7 | folded | `resolved_at` and `request`, 322-327; section 7 |
| FM-8 | folded | 855-868 |
| FM-9 | in part | reason table 808-817 and enums done; the `refuse` row contradicts the prose (FM-41) |
| FM-10 | folded | 286-292, 850-852, 869-871; the shared re-resolve causes FM-38 |
| FM-11 | folded | 824-825, 834-836 |
| FM-12 | in part | clock value gone; the commit date is moved by harvest and catalog commits (FM-36) |
| FM-13 | folded | 143, 1260-1266; ADR decision 4 |
| FM-14 | folded | ADR lines 5, 98-103, 111-116; section 1 at 1131-1133 |
| FM-15 | folded | section 3; remainder in FM-49 |
| FM-16 | in part | sentinel, red_proofs, needs and AGENTS.md done; the hooks command exits 1 (FM-34) |
| FM-17 | in part | integration branch and trailer done; the trailer waives the release's own check (FM-35) |
| FM-18 | in part | PR13 before PR12 and rows kept; `[meta]`, which round 1 named as consumed, is dropped (FM-40) |
| FM-19 | folded | section 14; `hook.mode` at 962; remainder in FM-46 |
| FM-20 | folded | 1298-1305, 1039, 1571-1580 |
| FM-21 | folded | 1189-1205 |
| FM-22 | folded | 1049-1057, 1244-1247 |
| FM-23 | folded | 245-251, 1273-1274 |
| FM-24 | folded | 803-804, 825-828, 894-903 |
| FM-25 | folded | 525-596, 933-940, 1180-1182 |
| FM-26 | folded | 1333-1340, section 18, 1586-1598, 1609-1610; its new section causes FM-44 |
| FM-27 | folded | 1413-1418, 1619-1622; causes FM-45 |
| FM-28 | folded | 1364-1365, 1383-1387, 1410-1412 |
| FM-29 | folded | 1283-1290 |
| FM-30 | folded | 1455-1460 |
| FM-31 | folded | 48-54 |
| FM-32 | folded | 1604-1606 |
| FM-33 | folded | 1258-1260; ADR decision 7 |

Totals: 27 folded, 6 in part (FM-4, 9, 12, 16, 17, 18), 0 not folded.

**Not run, hence unverified-offline**
- `check_appendix_c.py` (I read it; its expected set agrees with the difference table)
- `keel check-ready`
- `qualification_stats.py`
- `run_tests.py` on the hooks folder (FM-34 is read from its source)
- `check_release_discipline.py` over a range that carries the trailer (FM-35 is read from its source)

No folder named `oracles*` was opened.

Unverified-offline: 5
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1
