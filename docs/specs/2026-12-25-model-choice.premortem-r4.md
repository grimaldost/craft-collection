Spec-hash: b5701be14516023675e5286dbd492e1d6aa59516191980ba3ed11248a9436675

spec.premortem-r4.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

# Pre-mortem, SPEC pass, round 4: model choice for several harnesses and model families

**Anchors.** In this copy a path outside craft-collection is reduced to its file name, after its repository when it has one; `spec.md` is the draft this pass read. `registry:` is the registry repository's checkout at 1981dee. `railform:` is the local railform checkout; I did not compare its commit with the pin in ci.yml.

**Profile.** The header declares none, so I applied no profile sheet. I read the pasted vocabulary and have no noun finding.

**Method.** I read the spec whole and formed my findings before opening rounds 1 to 3.

```yaml
- id: FM-60
  severity: MAJOR
  evidence: "The provisional grant has readers and no writer. The schema and rules use it: spec.md:498-499 (status provisional, basis smoke; roles and class required at 494), 877-878 (gate exception) and 882-884 (second reader, only with a provisional grant for review or * at bounded or above). Section 24 says a pass 'makes the route provisional' (1512), but no text says for which role group and class. After a real smoke pass, section 26 writes only a reach entry pointing at the record (1532-1533). policy.toml holds only operating defaults (1297-1299). Section 11 says 'deriving each grant's status' with no derivation rule (1324-1325). The ADR's evidence record needs role group, class, tasks and passes, which a smoke test does not have (the registry's decision record, lines 50-52). Two readings give opposite products. (1) code_change at the tested class: no route can ever be a second reader, so decision 12 option b (documento-rev88.md:132) is dead and the second-gain figure in section 28 (1557-1559) is always zero. (2) * at open: an untested paid route enters every role under the gate exception. Also, a failed grant 'admits nothing' (849) but does not cancel a provisional one. A route that fails its twenty tasks can therefore still be returned at that class, against the design ('Reprovada ... não a devolve naquela classe', documento-rev88.md:332). No criterion checks any of this."
  smallest_fix: "Section 11 and ADR decision 1: state the derivation. For example: a reach entry that points at a passed smoke record gives provisional grants, basis smoke, for code_change at the class the route is listed for and for review at bounded; a test record for a role group and class replaces the provisional grant there. Add to section 26's criterion that the render shows those grants."
  blast_radius: "Renderer and lint (sections 9, 11), reach file and smoke record format (24, 26), draft ADR decision 1, section 28's evidence. No schema change."
  disconfirming_test: "Give two readers one route with a passed smoke record and ask for its grants array in routes.json, then for the same route after 12 of 20. Or find the sentence that gives roles and class to a grant of basis smoke."
  consumed_input: "routes[].grants[].roles, class, status and basis, read by step 4 of resolve."
  target_section: "sections 9, 11, 24, 26; the registry's decision record, decision 1"

- id: FM-61
  severity: MINOR
  evidence: "spec.md:1705 requires that no paid call happened outside sections 26 and 27. Section 28 reports second-reader reviews run in production, with their cost (1557-1559), and those are paid calls outside both. Either the Definition of Done fails or section 28 has nothing to report. The text also does not say when paid routes may enter the owner's rendered file, although 1535 says nothing further is spent until the owner answers the pilot."
  smallest_fix: "Definition of Done: 'no task of this series made a paid call outside ...; production use falls under the policy ceilings'. Section 26: the file with paid routes is rendered on a machine only after the owner's answer to the pilot."
  disconfirming_test: "Run one second-reader review in production and evaluate line 1705."
  target_section: "Definition of Done; sections 26, 28"

- id: FM-62
  severity: MINOR
  evidence: "Three gaps in the rewritten cost rule. (a) spec.md:1065-1066: an attempt on one route of a task accepted on another counts 'in neither's accepted tasks'. Read quickly, that drops the task from the accepting route's count too. That contradicts 1064-1065, the ADR (the registry's decision record, lines 102-103) and the fixture that expects a figure for each route (1317-1319). (b) 'Accepted' is never tied to a field; the ledger has gate.verdict pass, fail and none (659). (c) 1075-1076 picks between a production row and a qualification record, but not between two qualification records of the same route, role group and class. A retest after the 90-day validity (1005) produces that case, and step 7 expects one entry (914-917)."
  smallest_fix: "(a) 'adds nothing to the first route's accepted tasks; the task counts as accepted on the second'. (b) 'accepted: an outcome line with gate.verdict pass'. (c) 'the latest test record of a triple is the one rendered'."
  disconfirming_test: "Work the section 10 fixture by hand from line 1065-1066 alone, then from line 1064-1065 alone."
  target_section: "Recording outcomes; section 10"

- id: FM-63
  severity: MINOR
  evidence: "spec.md:960-962 gives 'a task number, a branch name' as examples of task_ref and joins outcomes by it within an environment. The ledger holds no project (the registry's decision record, lines 165-166). Two series in one environment that both use PR05 become one task, so the harvest adds two costs over one accepted task. That figure can push a route over the US$ 5 ceiling in step 7."
  smallest_fix: "Say the reference must be unique within the environment (series and task, for example), here and in section 12's instruction."
  disconfirming_test: "Harvest two accepted tasks of different series that share a task_ref and read the accepted_tasks figure."
  target_section: "Prediction id and task reference; section 12"

- id: FM-64
  severity: MINOR
  evidence: "Two owner answers of phase 3 have no written continuation. (a) Section 16 with fewer than twenty tasks: the task 'builds nothing further' (spec.md:1441-1444) and its criterion is already met by the owner-wait record (1446-1447). No text says who writes the tasks after the owner picks 'widen' or 'freeze at the number found', and section 17's 'every task has a validation record' is then true of zero tasks. The spec itself expects this count (1440-1441). (b) Section 20 stops when the subscription terms forbid automated runs (1472-1474), but its criterion still demands the records (1478-1480), and section 18 waits for a baseline that will not run (1457)."
  smallest_fix: "Section 16: 'the task stays open until the owner answers and then writes the tasks under the answer'. Section 20: 'when the terms forbid it and the owner confirms, the task closes with the reading recorded, section 18 is not asked, and section 28 reports no baseline'."
  disconfirming_test: "Walk the order table with 13 tasks found, then with terms that forbid the baseline."
  target_section: "sections 16, 18, 20; Order and repositories"

- id: FM-65
  severity: MINOR
  evidence: "Three rows of the order table are short. (a) PR11 depends on PR09 and PR04 (spec.md:1674), but its criterion runs a harvest and reads a production row (1346-1349), both built by PR10; both tasks also edit ops/routes.py. (b) PR21 is phase 4 and depends only on PR09 (1683), so by dependency it can start before the first stop. (c) PR15 raises the phase stop (1432) and depends on no registry repository task (1678), while phase 2 closes only when the registry repository's catalog holds the three identifiers (1700-1701)."
  smallest_fix: "PR11 also depends on PR10. PR21 also depends on the first stop. PR15 raises phase_stop after PR09 to PR11 are merged too."
  disconfirming_test: "Topologically sort the table and look for PR21 before the first stop."
  target_section: "Order and repositories; section 15"

- id: FM-66
  severity: MINOR
  evidence: "spec.md:1080-1091 says the registry repository's script writes owner-wait records, and the kinds routes_file_regeneration and defaults_review describe a check on a schedule. No numbered section builds that write. The ADR says the ritual in OPERATING.md runs render --check (the registry's decision record, lines 90-91), and no section edits that file; the precedent's line is at registry:OPERATING.md:59."
  smallest_fix: "Section 11: add the OPERATING.md line, and say that --check writes the two records (or that the ritual step does)."
  disconfirming_test: "Search sections 1 to 15 for routes_file_regeneration, defaults_review or OPERATING."
  target_section: "section 11; Recording outcomes"

- id: FM-67
  severity: MINOR
  evidence: "spec.md:1734 leaves the choice between Kimi K3.1 Pro and DeepSeek V4 Pro open 'until the plan of section 27 is frozen'. The pilot of section 26 freezes its own plan for five paid routes at three tasks each (1525-1527), so it must already have chosen. A later change in section 27 would run a route whose cost the owner never saw. The design lets the smoke test decide (documento-rev88.md:118)."
  smallest_fix: "Say the choice is made in section 26 (both get the smoke call, the one that passes enters the pilot, and the plan states the reason), and that section 27 keeps it."
  disconfirming_test: "List the five routes of the fifteen pilot runs from the text."
  target_section: "sections 26, 27; Experiment design"

- id: FM-68
  severity: MINOR
  evidence: "spec.md:950-952 says what the ledger line of a refused request holds for role_group and environment, but not for task_ref. The schema allows only a string or null (630). A request refused because task_ref is a number would be copied into an invalid line, against section 7's criterion (1277-1278)."
  smallest_fix: "Add: 'task_ref is the request's when it is a valid reference, otherwise null'."
  disconfirming_test: "Write the ledger line for a request whose only fault is task_ref 5 and validate it."
  target_section: "The rules of resolve, A request refused at step 0"
```

```yaml
cleared:
  - "Path of a measured cost, end to end: ledger line (spec.md:617-679), harvest per route, role group and class (1062-1072), measured-costs.toml (1309-1313), render with the winning figure (1072-1076, 1334-1336), cost.measured (519-533), step 7 (914-918). The ADR agrees on the charge, the winner and the tie (the registry's decision record, lines 101-107)."
  - "Freshness: the cost file has no date and is rewritten only when a row changes. Subscription-only harvests leave --check green and a changed cost turns it red, in the spec (1332-1334, 1345-1348) and the ADR (88-93)."
  - "Every warning, top-level empty reason, class_basis value and escalation reason is produced by a rule: 344, 360-378, 430-432 against 825-954."
  - "The worked example follows from the rules and matches the schema fields by hand: 734-794."
  - "The policy table and the policy schema hold the same keys, and the last six rows are the registry-only ones: 542-611, 983-1010."
  - "The owner-wait enum and table hold the same 15 kinds: 692-696, 1083-1099."
  - "Manifest and order table both hold PR01 to PR35; the cited section numbers resolve: 1617-1653, 1664-1695."
  - "99 rows with an expected answer and 13 without. The explore floor does not change this: S043, the only launch it brings into agreement, differs on role (fixture_count.py:32-41; A.json:339-342; B.json:667-670)."
  - "Section 8's two commands reach their tests: scripts/run_tests.py:30-40. gate.needs is rebuilt from the other jobs: railform:adopt.py:510-511. The integration and release branch names fit railform:default_frame.toml:113."
  - "Section 15's own version criterion can fail, although the inner trailers waive the shared check: scripts/check_release_discipline.py:273-279."
  - "Section 12's five named tests and the kept [meta] keys match the readers: plugins/humblepowers/skills/choosing-models/scripts/test_shipped_lineup.py:54-97; plugins/humblepowers/skills/choosing-models/scripts/emit_lineup.py:44-64; plugins/humblepowers/skills/refresh-models/scripts/mirror_check.py:87-94."
  - "The planned number of the registry's decision record is the next free one: registry:decisions/ ends just before it."
```

## Prose

**How it most likely fails.** The return path that round 3 found broken now holds together. The remaining hole is at the entry of paid routes. The command knows what to do with a provisional route, but nothing says what a smoke pass grants (FM-60). The renderer is built in phase 2, when no smoke record exists, so nobody meets the gap until phase 4. By then the second reader the owner accepted either never appears or appears far too widely. The second-stop report then shows a figure that reflects the implementer's guess, not the routes.

**The five questions**

1. **Return path.** Complete and consistent, with three wording gaps (FM-62) and one join that can merge two tasks (FM-63). The ADR says the same as the spec. It omits the rule for an attempt with no recorded cost, and its list of sections that change the registry repository (line 6) omits 26 and 27, which write reach and evidence there.
2. **Rules and contracts.** One answer per input I tried, including a refused request and a second reader. The only gap in the rules is `task_ref` in a refused request (FM-68). `provisional` is handled by the rules but produced by no task (FM-60).
3. **Sections 1 to 15.** The criteria can be met and can fail. Section 11's depends on PR10, which the table does not say (FM-65). Two owner-wait kinds and the ritual step have no builder (FM-66).
4. **Sections 16 to 35.** Every paid task sits behind an owner answer. Phase 4 now has a path for a no. Two answers in phase 3 do not (FM-64). The Definition of Done contradicts the production evidence section 28 reports (FM-61).
5. **Consistency.** Counts, manifest, policy table and wait kinds agree. The open-weights choice is dated to the wrong section (FM-67).

**Earlier findings against the current text**

| Finding | State | Where |
|---|---|---|
| FM-50 | folded | spec.md:1069-1072, 1309-1313, 1332-1334, 1345-1348; ADR 88-93, 101-105 |
| FM-51 | folded | 519-533, 914-918, 1062-1076, 1548-1550; ADR 50-53, 101-107; wording left in FM-62 |
| FM-52 | folded | 695-696, 1085, 1099, 1432, 1443, 1458, 1473-1474 |
| FM-53 | folded | 1486-1491, 1532-1533, 1686; the grant that should go with the reach entry is FM-60 |
| FM-54 | folded | 1531-1532, 1543-1544, 1559-1561, 1688 |
| FM-55 | folded | 1361-1366, 1372-1374, 1401-1403 |
| FM-56 | folded | 885, 950-953; a sibling field is in FM-68 |
| FM-57 | folded | 430-432 |
| FM-58 | folded | 1250-1256 |
| FM-59 | folded | 976-980, 1297-1301 |
| FM-36 | folded | 1326-1338; its remainder was FM-50 |
| FM-40 | folded | 1361-1369; its remainder was FM-55 |

All twelve are folded. FM-62 comes from the fold of FM-51. FM-60 is older: the first draft already left the grant's class open, and round 1's FM-8 fixed only the reading side.

**Not run, hence unverified-offline**
- `check_appendix_c.py`
- `keel check-ready`
- `qualification_stats.py`
- the two test commands of section 8 on both systems
- `railform adopt` with the new job (read from its source)

I opened no folder named `oracles*`.

Unverified-offline: 5
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1
