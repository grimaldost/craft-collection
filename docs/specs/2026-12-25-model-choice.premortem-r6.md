Spec-hash: 494b65b574391da1d4a79e69f29bd50732ec8d65d085e2cd257222995e527ecd

spec.premortem-r6.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

# Pre-mortem, SPEC pass, round 6 (re-gate): model choice for several harnesses and model families

**Anchors.** In this copy a path outside craft-collection is reduced to its file name, after its repository when it has one; `spec.md` is the draft this pass read.

**Profile.** The header declares none, so I applied no profile sheet. I read the pasted vocabulary and have no noun finding.

```yaml
- id: FM-79
  severity: MINOR
  evidence: "The spec does not state the data scope of a paid route's reach entry. spec.md:1598-1601 has section 27 write 'its reach entry in reach/personal.toml' and does not say which `data` value it carries. Section 9 says only that the reach file holds 'with which data' (1307-1308). Step 3 admits a route on that list alone (860-863). The owner's decision 9, option a, allows public repositories only, for the pilot and the first round (documento-rev88.md:101-104). The spec cites that decision once, as the source of the test tasks (1480-1481). The only other cue is the owner-wait kind `data_policy_change` (1104). An entry that also lists `private` would make a paid route eligible for private code in production, and no criterion would catch it. MINOR because the design and that kind point a careful implementer to the right value."
  smallest_fix: "Section 27: 'its reach entry, currency usd and data public only (decision 9, option a; adding private is a data_policy_change)'. Add to its criterion: a private request lists no paid route."
  disconfirming_test: "Find in the spec the sentence that fixes the `data` list of a paid route. A search for 'private', 'public repositor' and 'decision 9' returns none."
  consumed_input: "routes[].data of the rendered file, read by step 3 of resolve."
  target_section: "section 27"

- id: FM-80
  severity: MINOR
  evidence: "Introduced by the FM-75 fold. spec.md:1602-1604 now stops the paid round at the owner's ceiling, but no text says what happens to a route the stop leaves with fewer tasks than its plan. The criterion asks for 'one valid record per route' (1613), and its only alternative is the owner's no (1617), so a stopped round cannot close. If the partial result is written as a record, section 11 rule (3) reads 'failed otherwise' (1353-1356): 11 passes in 12 tasks under mark 18 renders `failed`. Section 27 then lets the route return at that class only as a new route (1609-1610). Section 28 names the two owner refusals and not this stop (1627-1629). The case is plausible, since the ceiling is projected from three tasks per route."
  smallest_fix: "Section 27: 'a route the ceiling stops before its last planned task gets no qualification record and keeps its provisional grants; its partial count goes to the report of section 28, and more spend is a new answer from the owner'. Add that branch to the criteria of sections 27 and 28."
  disconfirming_test: "Walk a round that stops with one route at 11 of 12 through section 11 rule (3) and the section 27 criterion."
  consumed_input: "tasks, passed and pass mark of the qualification record, read by the renderer."
  target_section: "sections 27, 28"

- id: FM-81
  severity: MINOR
  evidence: "Introduced by the FM-72 fold. spec.md:1358-1359 states in general that a route that failed its code_change tasks at a class 'is not returned there for code_change'. That does not hold for the routes most likely to meet it. Section 20 runs Haiku 5.5 and Sonnet 5.6 on bounded (1524-1525), and the enforcement table counts its records as qualification records (155). A Sonnet that fails keeps its `inherited` grant at bounded and is still returned, as section 20 wants (1526-1527). A Haiku that fails at bounded is still returned there by the gate exception, through its `inherited` grant one class below (876-879), because a `failed` grant only 'admits nothing' (849). The rules of resolve are clear, so the command would be built right. The section 11 sentence is wrong as a general claim, and hand-back choice 14 repeats it for a paid route."
  smallest_fix: "Section 11 rule (3): replace 'is not returned there for code_change' with 'has no provisional code_change grant left there; an inherited grant, or a grant one class below under the gate exception, still admits it by the rules of resolve'."
  disconfirming_test: "Resolve implement, bounded, independent_gate, first attempt against a file where Haiku is inherited at enumerated and failed at bounded for code_change."
  target_section: "section 11 rule (3)"

- id: FM-82
  severity: MINOR
  evidence: "Advisory. The criterion for the retirement rule passes when the rule is missing. spec.md:1392-1393 asks only that two renders made on either side of a retirement date be identical bytes, which a renderer that ignores retirement dates also satisfies. No fixture renders a `retired` grant. Section 7 tests `verify` on a retired route (1287-1291) but does not test the renderer that produces the status."
  smallest_fix: "Section 11 criterion: 'a route whose retirement date is on or before `reviewed` renders every grant `retired`, and one retired the day after does not'."
  disconfirming_test: "Delete rule (4) from the renderer and run the listed criterion."
  target_section: "section 11"

- id: FM-83
  severity: MINOR
  evidence: "Advisory. The word 'candidate' has two senses since the FM-70 fold. Section 11 makes it a route with a reach entry and no other fact, and leaves a route with no reach entry out of the file (spec.md:1346, 1363-1366). Section 21 calls every new catalog entry 'a candidate' (1535-1536). Section 27 says the untested enumerated route 'stays a candidate' (1607-1608), although it left the pilot, had no smoke call and so gets no reach entry (1583-1584, 1598-1599). A reader who looks for it in the rendered file will not find it."
  smallest_fix: "Sections 21 and 27: 'stays in the catalog only, untested and not rendered' in place of 'candidate'."
  disconfirming_test: "Render after section 27 with section 18 ended in a no, and look for the GPT-6 Luna route."
  target_section: "sections 21, 27"
```

```yaml
cleared:
  - "Gate exception for role review: the exclusion (spec.md:881-883), the second-reader rule (884-890) and the section 5 case (1249-1251) agree. With review.second_reader `never`, no provisional grant admits a review route."
  - "The retirement comparison uses no clock in the bytes. Spec 1361-1363 and the registry's decision record, lines 70-71, agree. The --check note changes no byte."
  - "Pass mark: one reading in section 11 (1354-1356), section 27 (1608), the policy table, where only the frozen plan reads pass_min (1012), section 16 (1488-1489) and ADR 51 and 67-69."
  - "Grant shapes the rules produce are valid in model-routes.file/1, including the candidate grant with basis null, expires null and class enumerated: 1363-1366 against 494-504."
  - "A record with no accepted task gives no cost row, which fits accepted_tasks minimum 1: 529 against 1615-1616."
  - "Cost rule for verdict none: spec 1072-1074, section 10 criterion 1330-1333 and ADR 114-116 say the same."
  - "The owner-wait enum and kind table hold the same 15 kinds: 692-696 against 1094-1108. Both paid kinds now have a section that raises them (1581-1583, 1588-1590)."
  - "Manifest and order table both hold PR01 to PR35: 1687-1721, 1734-1763. The PR27 and PR28 rows match the owner-answer branches of sections 26 to 28."
  - "The Definition of Done on paid calls (1773-1776) matches sections 26 and 27, both of which now have a ceiling."
  - "The registry repository sections listed in ADR line 6 match the registry repository rows of the order table."
```

```yaml
conditions:
  - "FM-79: section 27 states that a paid route's reach entry carries data `public` only (decision 9, option a)."
  - "FM-80: sections 27 and 28 say what a round stopped at its ceiling leaves: no qualification record for an unfinished route, partial count reported."
  - "FM-81: section 11 rule (3) no longer claims that a failed route is never returned at that class; inherited grants and the gate exception still apply."
```

## Prose

**Verdict in one line.** All ten round-5 conditions are met. I found no BLOCKER or MAJOR. Three MINOR fixes of one or two lines remain as conditions, and two more are advisories.

**How it most likely fails now.** It fails in section 27, where money, data and the registry meet. A paid route could be entered with the wrong data scope (FM-79). A round cut short by its ceiling has no defined outcome (FM-80).

**Resolution audit**

| Finding | State | Current evidence (`spec.md` unless noted) |
|---|---|---|
| FM-69 | RESOLVED | 1361-1363, criterion 1392-1393; ADR 70-71. The criterion does not prove the rule exists (FM-82) |
| FM-70 | RESOLVED | (a) 1346, 1363-1366, criterion 1391-1392; ADR 66, 71. (b) 1305-1309; ADR 45-50. (c) 1350 now cites section 27. Two older uses of "candidate" were left (FM-83) |
| FM-71 | RESOLVED | 1353-1356, criterion 1390-1391, 1608; ADR 51, 67-69 |
| FM-72 | RESOLVED | The text took the first fix: a failure removes only the provisional grant of its own role group and class, so `review` stays. The spec says so at 1356-1361, 1388-1390 and 1609-1610, and the ADR at 67-70 ("and no other"). Hand-back choice 14 also tells the owner (`handback.md:200-205`). The new wording overreaches for Claude routes (FM-81) |
| FM-73 | RESOLVED | 881-883; section 5 case at 1249-1251 |
| FM-74 | RESOLVED | 1072-1074; section 10 at 1330-1333; ADR 114-116 |
| FM-75 | RESOLVED | 1095-1096, 1588-1590, 1594, 1602-1604, 1616-1617. The stop at that ceiling has no outcome (FM-80) |
| FM-76 | RESOLVED | Section 18 at 1505-1509; section 26 at 1583-1584 and 1594-1595 |
| FM-77 | RESOLVED | 1622-1627; hand-back question 5 at `handback.md:136-140` |
| FM-78 | RESOLVED | 1670-1671 names the registry's `routes/` folder |

No fold silently narrowed what its finding asked.

**Why none is a MAJOR**
- **FM-79:** the spec is silent rather than wrong. The design document and the `data_policy_change` kind both point to the right value. I list it first because the cost of a mistake is private code leaving the machine.
- **FM-80:** the criterion blocks a silent close, so the implementer would have to stop and ask.
- **FM-81:** the rules of `resolve` are the contract and give one answer. Only the comment in section 11 is wrong.

**Conditions and advisories.** FM-79, FM-80 and FM-81 are conditions because each leaves a value, a branch or a contradiction open. FM-82 and FM-83 are advisories that the tasks can settle in their own pull requests. The convergence rule does not call for another full round: a check of the edited lines against the three conditions is enough.

**Scope of this pass.** I read the spec, the ADR, the round-5 record and the hand-back whole, and the design document from line 75 to line 618. I did not re-open the source files behind round 5's code claims (sections 8, 12, 14 and 15). Those clearances are carried from round 5, not re-verified, and no round-5 condition concerned those claims.

**Not run, hence unverified-offline**
- `check_appendix_c.py` and `keel check-ready` (the author's exit codes are taken as stated)
- `qualification_stats.py`
- the two test commands of section 8 on both systems
- `railform adopt` with the new job

I opened no folder named `oracles*` and no credential file.

Unverified-offline: 5
PREMORTEM-VERDICT: CONDITIONAL-CERTIFY pre-mortem-review@0.27.1
