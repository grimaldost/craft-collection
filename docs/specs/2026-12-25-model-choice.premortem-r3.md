Spec-hash: c228a57996102bce2bf65ca41d68bc470d34ecb7c4c8458a736cdc93a6151766

spec.premortem-r3.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

# Pre-mortem, SPEC pass, round 3: model choice for several harnesses and model families

**Anchors.** In this copy a path outside craft-collection is reduced to its file name, after its repository when it has one; `spec.md` is the draft this pass read. `registry:` is the registry repository's checkout at 1981dee. `railform:` is the local railform checkout; I did not compare its commit with the pin in ci.yml.

**Profile.** The header declares none, so no profile sheet was applied. The pasted vocabulary was read and gives no noun finding.

**Method.** I read the spec whole and formed my findings before opening rounds 1 and 2.

```yaml
- id: FM-50
  severity: MAJOR
  evidence: "The harvest and the freshness check contradict each other. spec.md:1274-1277: harvest rewrites routes/evidence/measured-costs.toml from all lines held, with tasks, accepted tasks and 'the date of the newest line counted' per route. spec.md:1287-1291: that file is an input of render, and source_commit is 'the last commit that touched an input'. So a harvest with one new outcome line, even for a subscription route with no cost, changes an input, moves source_commit and turns --check red. spec.md:1294-1296 says a harvest leaves it green, and the criterion at 1306-1307 requires '--check stays green after a harvest commit'. That holds only for a harvest that adds no outcome. The draft ADR states both halves too (the registry's decision record, lines 63-66, 88-91, 97-100). Introduced by the fold of FM-36."
  smallest_fix: "Section 11 and ADR decision 5: 'a harvest that changes no rendered cost, or a commit elsewhere, leaves --check green; one that changes a rendered cost turns it red, the signal to regenerate'. Section 10: measured-costs.toml holds only the figures render uses, only for routes with a recorded cost, and is rewritten only when one changes. Make the criterion test both cases."
  blast_radius: "Draft ADR decisions 2, 5 and 6; source_commit in file/1 and so the prediction id; the ritual step that runs --check, since each regeneration is an owner's act."
  disconfirming_test: "On paper: render, harvest one new outcome line for an existing route, commit, run --check. Name the source_commit of the fresh render."
  consumed_input: "The last commit over catalog.toml, the reach file, routes/evidence/ and policy.toml, written as source_commit into the bytes that --check compares."
  target_section: "sections 10, 11; Recording outcomes; the registry's decision record, decisions 2, 5, 6"

- id: FM-51
  severity: MAJOR
  evidence: "The measured cost has no defined path from what is measured to the one number the command compares. (a) Harvest computes cost per route, role group AND class (spec.md:1044-1049, 1276-1277), but file/1 holds one cost per ROUTE (spec.md:509-523), and section 11 gives no rule to reduce several rows to one. Step 7 removes routes by that number (901-903), so a route used for cheap reviews and for bounded code changes is judged by whichever figure the implementer picks. (b) 'Per route' is undefined when a task's attempts ran on two routes, the normal case after an escalation (1044-1046). (c) The rows come only from ledger lines and convoy runs (1041-1044, 1275-1276). The pilot and qualification runs are fathom runs, and an evidence record has no cost field (the registry's decision record, lines 50-51). A route that just passed twenty measured, paid tasks is therefore rendered with cost_basis unknown, and the US$ 5 task ceiling cannot exclude it (903-905). The spec's own example shows the opposite: qualified, cost_basis measured, 1.10 (spec.md:765-773)."
  smallest_fix: "Move cost onto the grant in file/1, so step 7 reads the cost of the grant that counts; or state in section 11 the one reduction rule. In Recording outcomes, say which route is charged when a task's attempts span routes. Add the cost per accepted task and n to the evidence record of a qualification (section 27), and say whether it or production wins when both exist."
  blast_radius: "file/1 and the policy of step 7, the golden responses, measured-costs.toml, ADR decision 6. Cheap now, a version change after section 4 lands."
  disconfirming_test: "Give two readers a measured-costs file with (route R, review, bounded, 0.10) and (route R, code_change, bounded, 6.00). Ask what routes.json holds for R and whether R survives a US$ 5 ceiling on an implement request."
  consumed_input: "routes[].cost.measured_usd_per_accepted_task, read by step 7."
  target_section: "Contracts (file/1); step 7; Recording outcomes; sections 9, 10, 11, 27; the registry's decision record, decisions 1 and 6"

- id: FM-52
  severity: MINOR
  evidence: "The owner-wait kinds are a closed list (spec.md:680-684, 1053-1068), and three questions have no kind that fits: fewer than twenty bounded tasks, where the criterion itself requires the record (1397-1402); whether to build the enumerated set (1412-1414); and subscription terms that forbid automated runs (1426-1427). policy_default is the nearest, but it is defined for the defaults named in the hand-back. Also, phase_stop is raised 'when phase 2 ends' (1055), and no section of phase 2 raises it; only section 28 does (1501)."
  smallest_fix: "Add one kind, for example qualification_choice, to the enum and the table before section 4 lands, and cite it in sections 16, 18 and 20. Say that section 15 raises phase_stop."
  blast_radius: "owner-wait/1, a schema shared with the work register."
  disconfirming_test: "Write the owner-wait record of section 16 for a count of 13 and validate it."
  target_section: "Contracts (owner-wait/1); Recording outcomes; sections 15, 16, 18, 20"

- id: FM-53
  severity: MINOR
  evidence: "spec.md:1663-1665: section 21 reads each identifier and price at its source before a plan names it. The order table lets PR26, which freezes a plan naming those routes, start without PR21 (1626), and PR27 likewise (1627). PR26 also takes bounded tasks from sections 16 and 17 and does not list them. No section writes the paid routes into the reach layer: section 21 'never changes reach' (1438), and section 27's criterion needs the render to show their statuses (1493-1494)."
  smallest_fix: "PR26 depends on PR16, PR17, PR21 and PR25. Name the section that adds the paid routes to catalog.toml with endpoint and effort, and to reach/personal.toml."
  disconfirming_test: "Walk the table from PR19 to PR26 without passing through PR21."
  target_section: "Order and repositories; sections 21, 26, 27"

- id: FM-54
  severity: MINOR
  evidence: "A no from the owner has no path in phase 4. Without a yes to the smoke calls section 26 runs nothing paid (spec.md:1479-1480). PR27 depends on PR26, and PR28 depends on PR27 (1627-1628). A no there, or a no to the full round after the pilot, leaves the report of the second stop with no way to be written, although that report is what the owner decides on. Section 18 states its own no; these two do not."
  smallest_fix: "Sections 26 and 27: 'on a no, the task closes with the answer recorded and section 28 reports what exists'. PR28 depends on PR27, or on the owner's no at PR26 or PR27."
  disconfirming_test: "Walk the order table with a no at paid_round."
  target_section: "sections 26, 27, 28; Order and repositories"

- id: FM-55
  severity: MINOR
  evidence: "Two checks that will go red are not named. (a) Section 12 strips models.toml to its [[models]] rows plus last_reviewed and review_by (spec.md:1322-1324), and its criterion counts four tests to change (1328-1330). A fifth, plugins/humblepowers/skills/choosing-models/scripts/test_shipped_lineup.py:54-77, 80-90 and 97, pins [meta].calibration, [thresholds], [typical_cost] and lineup_reconciled, so it fails. Section 5 touches that test only for the identifier rows (1204-1206). (b) Section 14 names the hook count in the root README (1357-1358). scripts/check_gate_claims.py:391-404 also requires one row per hook entry in the README's Hooks table."
  smallest_fix: "Section 12: add test_shipped_lineup.py to the tests rewritten by name and say five. Section 14: add the Hooks table row."
  disconfirming_test: "Remove [meta].calibration in a scratch clone and run test_shipped_lineup.py."
  consumed_input: "models.toml keys read by tomllib in that test; hooks.json entries counted against README table rows."
  target_section: "sections 12, 14"

- id: FM-56
  severity: MINOR
  evidence: "Three required fields have an input for which no rule gives a value. (a) The ledger line requires environment as a string (spec.md:611, 617). A request refused at step 0 for a missing context has none, and only role_group is given a null (936-937). (b) provenance.policy_digest is a required string (383, 389), and nothing says what it holds when the policy file is the invalid one (827-829). (c) first_attempt_only is required (399). The second-reader rule (870-876) does not say its value, although such a route is barred from repair and escalation, and convoy keys its refusal on that field (1115-1116)."
  smallest_fix: "Add to 'A request refused at step 0': environment is the request's when it is a string, otherwise the empty string; the digest is that of the shipped defaults. Add to the second-reader rule: first_attempt_only is true."
  disconfirming_test: "Write by hand the ledger line for the input {} and the candidate of a second reader."
  target_section: "The rules of resolve; section 7"

- id: FM-57
  severity: MINOR
  evidence: "spec.md:430-433 lists no_route_in_reach, no_route_for_data and registry_stale as escalation reasons. The re-resolve repeats the same request against the same file (918-922). Steps 1 to 3 do not read the attempt, and the candidate itself passed them, so these three can never be produced. Section 5's 'every empty reason has a case' (1213-1214) cannot be met for them if read to include this enum."
  smallest_fix: "Remove the three values, or say in section 5 that the criterion covers the top-level list and the reachable escalation reasons."
  blast_radius: "The response/1 schema only."
  disconfirming_test: "Construct a candidate whose re-resolve empties at step 1, 2 or 3."
  target_section: "Contracts (response/1); section 5"

- id: FM-58
  severity: MINOR
  evidence: "spec.md:1219-1222 says a row carries an expected answer when both readers 'derive the same class', and gives 99. The 99 counts the same ROUTE class (fixture_count.py:34-41). S025, S030 and S041 have different classes and the same route class (analysis.json:138-140, 159-161, 180-182), so the literal rule gives fewer than 99. Their requests also need one class and one pair of answers, and the text does not say whose."
  smallest_fix: "Say 'the same route class (after the role rules)', and that the request takes reader A's answers."
  disconfirming_test: "Count the rows by the literal sentence."
  target_section: "section 6"

- id: FM-59
  severity: MINOR
  evidence: "spec.md:958-961: both policy files validate against the policy definition and an unknown key is refused. That definition has additionalProperties false (530-532). Section 9 puts the default admissions and 'reviewed' in the same policy.toml (1265-1267), so the registry's own file fails the stated validation."
  smallest_fix: "Say that the [policy] table of routes/policy.toml validates against the definition, and that the admissions and 'reviewed' sit beside it and are checked by the lint."
  disconfirming_test: "Validate a policy.toml holding 'reviewed' against the definition."
  target_section: "Policy configuration; section 9"
```

```yaml
cleared:
  - "Each of the 12 warning codes and 13 top-level empty reasons has a rule that produces it: spec.md:367-378 against 813-931."
  - "refuse, defaults_only and warn each give one answer for a stale file, and the table row now agrees with the prose: spec.md:817, 841-847."
  - "A spent ceiling removes every money route, whatever its cost basis: spec.md:900-901; a test case is named at 1209-1210."
  - "An escalation route is always inherited or qualified, so the escalation status enum holds: spec.md:427, 874-876."
  - "The worked example follows from the rules: spec.md:722-782."
  - "Policy table and policy schema hold the same keys, and the last six rows are the registry-only ones: spec.md:530-599, 964-991. The owner-wait enum and its table hold the same 14 kinds: 680-684, 1053-1068."
  - "Manifest and order table both hold PR01 to PR35, and the section numbers cited across the text resolve: spec.md:1557-1593, 1604-1635."
  - "The registry date is the owner's review date and no script moves it. ADR and spec agree on this: spec.md:1290, 1296-1298; the registry's decision record, lines 64-66, 91-93."
  - "The runner command of section 8 reaches the skill's tests, and the hooks tests are run directly: scripts/run_tests.py:30-40; spec.md:91-96."
  - "railform adopt builds gate.needs from every job outside its region: railform:adopt.py:497-511. The branch name series/model-choice passes the default pattern: railform:default_frame.toml:113. ci.yml has no base-branch filter: .github/workflows/ci.yml:5-6."
  - "One trailer in the range waives the release check, as section 15 now says, and its own criterion can fail: scripts/check_release_discipline.py:273-279; spec.md:1375-1385."
  - "The boundary note is a value in the registry repository's own configuration, so section 11 needs no engine release: registry:configuration-file:203-204; registry:test_render_parity.py:63-65."
  - "The exclusions of section 34 now cover the remaining identifier sites found in the clones: convoy's scaffold, fathom's smoke and arming probe, the two eval reference pages, and toolframe's probe homes."
```

## Prose

**How it most likely fails.** The rules of `resolve` are now sound: one answer per input I tried, with small gaps only for malformed requests. What fails is the return path. Results come back from production, and the text gives two answers on whether that turns the routes file stale (FM-50). It gives none on which cost reaches the file (FM-51). Both sit in the file that round 2's FM-36 asked for, so they are defects of that fold. FM-51 is the worse one. It fails silently, and it decides whether the owner's per-task ceiling works on the routes it was written for.

**The five questions**

1. **Rules and contracts.** One answer for a stale file in each mode, an escalation, a second reader and a spent ceiling. For a refused request, two field values have no rule (FM-56). Three escalation reasons are unreachable (FM-57).
2. **Two repositories.** What moves `registry` is settled. What moves `source_commit` contradicts the criterion (FM-50), and the measured cost has no complete path (FM-51). The draft ADR says the same as the spec, including the contradiction.
3. **Sections 1 to 15.** Section 11 has one criterion that a real harvest breaks. Section 12's criterion undercounts the tests by one (FM-55). The others can be met and can fail.
4. **Sections 16 to 35.** Every paid act sits behind an owner answer. Two owner answers have no written path for a no (FM-54), and the pilot can start before the names it uses are checked (FM-53).
5. **Consistency.** Numbers, counts, manifest and policy table agree. The wait kinds miss three uses (FM-52).

**Earlier findings against the current text**

| Finding | State | Where |
|---|---|---|
| FM-34 | folded | spec.md:91-96, 1251-1254 |
| FM-35 | folded | spec.md:1374-1385 |
| FM-36 | in part | review date and cost file done (1289-1298, 1043-1049); the harvest still turns `--check` red (FM-50) |
| FM-37 | folded | 344, 620, 859-861, 922-923, 933-938; remainder in FM-56 |
| FM-38 | folded | 870-876 |
| FM-39 | folded | 900-901, 1209-1210 |
| FM-40 | in part | the two `[meta]` keys are kept (1322-1325); `test_shipped_lineup.py`, which round 2 asked to name, is missing from section 12 (FM-55) |
| FM-41 | folded | 817, 841-847 |
| FM-42 | folded | 1542-1547 |
| FM-43 | folded | section 35, 1549-1553; 1634-1635 |
| FM-44 | folded | 1414-1416, 1431-1434, 1480-1482, 1490-1491, 1626-1627 |
| FM-45 | folded | 108-110, 1057, 1477-1480; the path of a no is in FM-54 |
| FM-46 | folded | 1349-1358; the Hooks table row is in FM-55 |
| FM-47 | folded | 1313-1315 |
| FM-48 | folded | 1300-1301, 1608 |
| FM-49 | folded | 1178-1184 |
| FM-4 | folded | 1213-1216, 1327-1330, 1542-1547 |
| FM-9 | folded | 813-822, 841-847; the unreachable values in FM-57 are new |
| FM-12 | folded | 1290-1298: no clock value, a review clears the age, an unrelated commit does nothing; the harvest case is FM-50 |
| FM-16 | folded | 84-96, 1212-1213, 1250-1259 |
| FM-17 | folded | 1372-1385 |
| FM-18 | folded | 1322-1325, 1337, 1616; remainder in FM-55 |

Of FM-34 to FM-49, 14 are folded, 2 in part and 0 not folded. All six round-1 findings that were in part are now folded.

**Not run, hence unverified-offline**
- `check_appendix_c.py`
- `keel check-ready`
- `qualification_stats.py`
- the two test commands of section 8 on both systems
- `railform adopt` with the new job (read from its source)

No folder named `oracles*` was opened.

Unverified-offline: 5
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1
