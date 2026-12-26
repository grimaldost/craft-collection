Spec-hash: b9a8272ac95289c155efa634aefef888a0a44c13d42c9edba58ea780bcbd26c1

spec.premortem-r5.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

# Pre-mortem, SPEC pass, round 5: model choice for several harnesses and model families

**Anchors.** In this copy a path outside craft-collection is reduced to its file name, after its repository when it has one; `spec.md` is the draft this pass read. `registry:` is the registry repository's checkout at 1981dee.

**Profile.** The header declares none, so I applied no profile sheet. I read the pasted vocabulary and have no noun finding.

**Method.** I read the spec whole, then the draft ADR, the design document, the clones and the registry repository. I formed my findings before opening rounds 1 to 4.

```yaml
- id: FM-69
  severity: MINOR
  evidence: "The retirement rule needs a date to compare with, and the renderer has none. spec.md:1348-1349: a route 'past its retirement date' has every grant retired. spec.md:1333 says the file holds no clock value, 1041-1042 that one commit gives the same bytes, and the registry's decision record, lines 98-101, that the file depends on its inputs alone. With today's date, --check turns red with no input changed. With the `reviewed` date, a retired route stays listed until the next review. No field of file/1 carries the retirement date (spec.md:457-537), so the command cannot decide it either. The criterion at 1368-1369 passes on both readings when both renders run on one day."
  smallest_fix: "Section 11 rule (4) and ADR decision 1: 'past' means on or before the `reviewed` date of policy.toml. Add that --check prints a note (no byte change) when a retirement date falls between `reviewed` and today."
  disconfirming_test: "Render one commit on the day before and the day after a route's retirement date and compare bytes."
  consumed_input: "The bytes that render --check compares, which hold grants[].status."
  target_section: "section 11; the registry's decision record, decision 1"

- id: FM-70
  severity: MINOR
  evidence: "Some values the renderer needs have no writer. (a) spec.md:1349-1351 gives a route with no admission and no record a `candidate` grant, but file/1 requires currency, data and reach on every route (462-464), and those come only from the reach file (1300-1301). After section 21 five or six paid routes sit in the catalog with no reach entry (1517-1519) until section 27. The text does not say whether they are left out or rendered. The design's candidate is 'no catálogo e ao alcance' (documento-rev88.md:328). Section 11's fixtures have no such route, so its criterion does not catch a crash or an invalid file. (b) reach.status `unreachable` and reach.expires (spec.md:482-486, read at 846-847) have no stated source; section 9 names only 'checked when'. `intent` and `main_session_only` are assigned to no layer. (c) spec.md:1339-1340 says the frozen plan of section 26 names the smoke record's role groups; section 26's list of plan contents (1557-1560) does not include them, while 1576-1578 fixes them directly."
  smallest_fix: "Section 11: 'a catalog route with no entry in the environment's reach file is not rendered; candidate is a route with a reach entry and none of (1) to (4)', plus one fixture. Section 9: list status and expires for the reach file, intent and main_session_only for the catalog. Section 11 rule (2): cite section 27 for the role groups."
  disconfirming_test: "Add a catalog route with no reach entry to the section 11 fixture and validate the output."
  target_section: "sections 9, 11, 26; the registry's decision record, decision 1"

- id: FM-71
  severity: MINOR
  evidence: "spec.md:1343-1344 makes a grant `qualified` 'when its passes reach the pass mark' and does not say which mark. qualification.pass_min is one key for the registry (574-578), and the policy table says the frozen plan reads it, not the renderer (1010). The evidence record holds tasks and passes and no mark (the registry's decision record, lines 51-52). Section 16 expects fewer than twenty bounded tasks and allows a plan at the number found with a recomputed mark (spec.md:1466-1472); section 27 still says 18 of 20 (1584). On that branch a renderer that reads the policy key marks 14 of 14 as `failed` and drops the provisional grants too. Lowering the key instead would let a twenty-task record pass below 18."
  smallest_fix: "The qualification record carries the pass mark of its frozen plan and the renderer compares with that. State it in section 11 rule (3) and ADR decision 1. Section 27: 'passes at the mark of the frozen plan (18 of 20 by default)'."
  disconfirming_test: "Render a record of 14 passes in 14 tasks, frozen with mark 14, under pass_min 18, and read the status."
  consumed_input: "The pass mark the renderer compares with the record's `passed`."
  target_section: "sections 9, 11, 16, 27; Policy configuration; the registry's decision record, decision 1"

- id: FM-72
  severity: MINOR
  evidence: "The new failure rule narrows an owner answer, and nobody has told him. spec.md:1345-1348: a failed code_change record also removes the `review` grant of the route at that class. Decision 12 option b ties the second reader to the smoke test alone and says that route runs without passing this test, 'que não cobre o papel' (documento-rev88.md:132-133). The design's state 'Reprovada' does support the rule (332), so two accepted texts disagree. The case is likely: a true rate of 0.85 fails 59.5 percent of the time (spec.md:1784-1785). The result is also uneven. A route that fails the enumerated class keeps `review` at bounded, because the rule matches the class, while a route that fails the harder bounded class loses it. The hand-back does not mention the choice (handback.md:126-142, 195-196)."
  smallest_fix: "Either limit the removal to role group code_change, or keep the rule, state it as a choice between the two texts in section 11, and add it to the hand-back's list of choices open to veto."
  disconfirming_test: "Render two routes, one with 12 of 20 at enumerated and one with 12 of 20 at bounded, and list their review grants."
  target_section: "section 11 rule (3); the registry's decision record, decision 1; hand-back"

- id: FM-73
  severity: MINOR
  evidence: "The gate exception has no role condition (spec.md:876-881). Since round 4's fold a paid route holds a provisional `review` grant at bounded (1576-1578). A review request with judge independent_gate, reversible and first attempt, and no second_reader, therefore lists that route as an ordinary candidate without the second-reader mark. It does so also when review.second_reader is `never` (1003). With no subscription headroom it is the only candidate. Decision 12 allows such a route only as a second reader, only when asked (documento-rev88.md:132). MINOR because a caller who applies the judge definition (spec.md:254) would rarely give a review that judge."
  smallest_fix: "Step 4, gate exception: 'for role review a provisional grant is admitted only by the second-reader rule'. Add one case to section 5."
  disconfirming_test: "Resolve role review, judge independent_gate, second_reader absent, headroom false, against a file with one provisional review route."
  target_section: "The rules of resolve, step 4; section 5"

- id: FM-74
  severity: MINOR
  evidence: "spec.md:1066-1069 charges the cost of every attempt on the route and counts a task as accepted only when its last line has gate.verdict pass. The ledger also has the verdict `none` (659), the normal case with judge agent_review or none. A qualified route may run such tasks, so their cost enters the numerator and they never enter the denominator. If half the tasks have no gate, the figure doubles, and step 7 can drop the route as above_ceiling (913-917). The effect is delayed, since a qualification figure wins until production has as many accepted tasks (1079-1081)."
  smallest_fix: "'A task whose last outcome has verdict none was not judged: it is left out of the row, cost and count, and counted in the harvest's log.' Same line in ADR decision 6; one such task in the section 10 fixture."
  disconfirming_test: "Work by hand two tasks at US$ 1.00 on one route, one with verdict pass and one with none."
  consumed_input: "gate.verdict and cost_usd of the outcome lines, read by harvest."
  target_section: "Recording outcomes; section 10; the registry's decision record, decision 6"

- id: FM-75
  severity: MINOR
  evidence: "The paid round has an owner answer in front of it but no amount. The kind table says paid_round is raised when the round of section 27 is ready, with the measured cost (spec.md:1092). No section raises it: section 26 raises pilot_result (1569) and section 27 starts on 'the owner's yes to the pilot' (1575). Section 27 names no spend ceiling, although the Definition of Done says it ran under one (1743-1744) and section 22 refuses a remote run without one (1525-1527). The US$ 25 covers the pilot only (documento-rev88.md:95-96), so the task would pick the owner's limit itself."
  smallest_fix: "Section 26: the pilot_result record carries the measured cost, the projected cost of the round and a proposed ceiling; the answer fixes the ceiling. Section 27: runs under that ceiling. Drop the second use of paid_round from the table, or raise it in section 27."
  disconfirming_test: "Find in sections 26 and 27 the number the operator writes as fathom's spend ceiling for the round."
  target_section: "sections 26, 27; Recording outcomes (kind table)"

- id: FM-76
  severity: MINOR
  evidence: "Two branches close a task that its criterion does not let close. (a) When the terms forbid the baseline, section 18 is not asked (spec.md:1499-1503), but its criterion requires the owner's recorded answer (1487-1488), and section 26 drops the enumerated route only 'when section 18 ended in a no' (1563-1564). (b) Section 26 closes on a no to the smoke calls (1564-1565), but its criterion still demands a record with the spend and the owner-wait record (1569-1572); section 27's criterion has the alternative (1591). The Definition of Done asks for every section's criterion (1737)."
  smallest_fix: "Section 18: 'or section 20 closed without runs, and this task closes with it'. Section 26: 'ended in a no or was not asked', and 'or the owner's no is recorded and nothing paid was run'."
  disconfirming_test: "Walk both branches against the two criteria."
  target_section: "sections 18, 26"

- id: FM-77
  severity: MINOR
  evidence: "Section 28 reports what second readers produced in production (spec.md:1595-1597). The grants exist only from section 27 on (1575-1578), nothing between 27 and 28 asks the owner to render the file or a caller to request a second reader, and the skill that offers one is changed in section 31, after the stop (1614-1618, 1731). The likely figure is zero reviews. One of the three figures, findings a Claude reviewer had not raised, has no field in outcome/1 (617-672), while the criterion requires each figure to name its record or ledger (1599-1600). Hand-back question 5 offers this evidence to the owner (handback.md:136-138)."
  smallest_fix: "Section 28: 'zero reviews is reported as zero, and the second gain then has no evidence at this stop', and name where the findings count is recorded (the review's own report, cited by path). Say the same in hand-back question 5."
  disconfirming_test: "List the callers that can send second_reader true before PR28."
  target_section: "section 28; hand-back question 5"

- id: FM-78
  severity: MINOR
  evidence: "Section 34's search must find the four identifiers in no other live place than factory-routes.json and the registry's catalog.toml (spec.md:1640-1645). The registry's own policy.toml names admitted routes and reach/personal.toml names callable ones (1301-1303), and a route identifier contains the model identifier (221). Neither is in the exclusions, so the search as written always finds them."
  smallest_fix: "Say 'the registry's `routes/` folder' in place of 'the registry's `catalog.toml`'."
  disconfirming_test: "Search the section 9 registry for claude-sonnet-5-6."
  target_section: "section 34"
```

```yaml
cleared:
  - "Entry of a paid route. Smoke record written by section 27 after the owner's yes (spec.md:1575-1578), derivation rule (1337-1351), no reach or evidence written in the pilot (1565-1567), criterion with both renders (1372-1375). ADR decision 1 states the same rule (the registry's decision record, lines 60-68)."
  - "Each of the six grant statuses and four basis values has a rule: spec.md:1337-1351 against 498-499. Steps 2 and 4 read the same fields (849-891)."
  - "A second reader is possible: a provisional review grant at bounded passes the rule even when the effective class is open (882-888, 1576-1578)."
  - "Every warning, empty reason, class_basis value and escalation reason has a rule: 344, 360-378, 430-432 against 825-954."
  - "The worked example follows from the rules: 734-794."
  - "The owner-wait enum and table hold the same 15 kinds: 692-696, 1088-1104."
  - "Policy table and policy schema hold the same keys; the last six rows are the registry-only ones: 542-611, 985-1012."
  - "Manifest and order table both hold PR01 to PR35: 1655-1691, 1702-1733. The ADR's list of registry repository sections matches the registry repository rows: the registry's decision record, line 6."
  - "99 rows with an expected answer and 13 without, also under the explore floor: S043 differs on role (fixture_count.py:33-41; A.json:339-342; B.json:667-670)."
  - "Section 8's two commands reach their tests, and pull requests to the integration branch run CI: scripts/run_tests.py:30-40; .github/workflows/ci.yml:3-6."
  - "Section 15's trailer claim and its own criterion: scripts/check_release_discipline.py:273-279."
  - "Section 12's named tests and kept [meta] keys match their readers: plugins/humblepowers/skills/choosing-models/scripts/test_shipped_lineup.py:54-97; plugins/humblepowers/skills/choosing-models/scripts/emit_lineup.py:44-64."
  - "Section 11's refusal and ritual line follow their precedent: registry:work_vocabulary.py:218-245; registry:OPERATING.md:59. The boundary note is the registry repository's own value: registry:configuration-file:203-204. The planned number of the registry's decision record is the next free one."
```

```yaml
conditions:
  - "FM-69: rule (4) compares the retirement date with `reviewed`; same line in the ADR."
  - "FM-70: a catalog route with no reach entry is not rendered; name the source of reach.status, reach.expires, intent and main_session_only."
  - "FM-71: the qualification record carries its plan's pass mark and the renderer reads that."
  - "FM-72: limit the removal to code_change, or record the choice and put it in the hand-back."
  - "FM-73: a provisional grant for review is admitted only by the second-reader rule."
  - "FM-74: a task whose last verdict is none is left out of the cost row."
  - "FM-75: the owner's answer to the pilot fixes the ceiling of the round."
  - "FM-76: add the 'not asked' and 'no' branches to the criteria of sections 18 and 26."
  - "FM-77: section 28 may report zero reviews and names where the findings count is recorded."
  - "FM-78: section 34 excludes the registry's routes/ folder."
```

## Prose

**Verdict in one line.** I found no BLOCKER or MAJOR; ten MINOR fixes remain, each of one or two lines.

**How it most likely fails now.** It fails late and in small ways, in phase 4. The hole round 4 found is closed: a paid route now has a record, a writer, a derivation rule and a criterion. What is left are inputs of that rule that the text leaves open. If only some fixes are made, do FM-71, FM-72 and FM-75 first. They touch the result the owner decides on at the second stop, or an answer he already gave.

**Why none is a MAJOR.** I weighed FM-69 to FM-73 for it.
- FM-69, FM-70 and FM-71 can be settled inside section 11's own pull request without changing a schema or another task.
- FM-72 is explicit in the text and has support in the design, so nothing wrong gets built by accident. The gap is that the owner has not been told.
- FM-73 needs a review request whose judge value contradicts the judge definition.

**The six questions**

1. **Entry of a paid route.** Complete, and the ADR agrees with the spec. A paid route can first be offered after section 27's first write and the owner's render. A failed qualification removes every provisional grant at that class, the review grant included (FM-72). Open points: FM-69, FM-70, FM-71, FM-73.
2. **Return path.** One reading only. The three wording gaps of round 4 are closed. The rule itself overstates cost when a route also runs tasks with no gate (FM-74).
3. **Rules and contracts.** One answer per input I tried, and every enum value the command produces has a rule. In the routes file, `reach.status` `unreachable` has no stated source (FM-70).
4. **Sections 1 to 15.** The criteria can be met and can fail. Section 11's should gain a catalog route with no reach entry and a fixed date for retirement.
5. **Sections 16 to 35.** Every paid act sits behind an owner answer. The round's ceiling is missing (FM-75), two criteria miss a branch (FM-76), the second-reader evidence will probably be empty at the stop that uses it (FM-77), and section 34's search cannot come back clean (FM-78).
6. **Consistency.** Counts, manifest, order table, policy table and wait kinds agree. One mismatch: the second use of `paid_round` has no section that raises it (FM-75).

**Round 4 findings against the current text**

| Finding | State | Where |
|---|---|---|
| FM-60 | folded | spec.md:1337-1351, 1372-1375, 1542-1543, 1565-1567, 1575-1578, 1589-1591; ADR 50-54, 60-68. The fold leaves FM-69 to FM-73 |
| FM-61 | folded | 1743-1746, 1565-1567 |
| FM-62 | folded | (a) 1069-1071; (b) 1067-1069; (c) 1079-1080, 1344-1345. The definition in (b) leaves FM-74 |
| FM-63 | folded | 960-962, 1383-1384 |
| FM-64 | folded | section 16 at 1469-1474; section 20 at 1499-1503, 1510-1511. Section 18's own criterion was not adjusted (FM-76) |
| FM-65 | folded | PR11 at 1712, PR21 at 1721, PR15 at 1716 |
| FM-66 | folded | 1361-1364, 1375-1376; ADR 97-99 |
| FM-67 | folded | 1558-1560, 1580, 1775 |
| FM-68 | folded | 950-952 |

All nine are folded.

**Not run, hence unverified-offline**
- `check_appendix_c.py` (read in part)
- `keel check-ready`
- `qualification_stats.py`
- the two test commands of section 8 on both systems
- `railform adopt` with the new job (I did not re-read its source this round)

I opened no folder named `oracles*` and no credential file.

Unverified-offline: 5
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.27.1
