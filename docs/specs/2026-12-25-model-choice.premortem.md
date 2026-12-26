Spec-hash: 191665fef758d5b3fc977facac7ae97561378d46326ce0d133c110783c2f6903

spec.premortem.md
After the last fold this pass read, save this message with `keel save-premortem <spec> <transcript-or-file> --as <path>` before editing the spec.

# Pre-mortem, SPEC pass, round 1: model choice for several harnesses and model families

**Anchors.** In this copy a path outside craft-collection is reduced to its file name, after its repository when it has one; `spec.md` is the draft this pass read. `registry:` is the registry repository's checkout at 1981dee.

**The spec moved during this pass.** Lines 47 and 733 first read "17" reading tasks and now read "16". `conferencia-das-classes.md` and `serie-retida-mapa.md` appeared after my first directory listing. I re-read spec lines 26-140, 574-821 and 864-1258 after that change. The findings are against that text.

**Profile.** The header declares none, so no profile sheet was applied.

```yaml
- id: FM-1
  severity: BLOCKER
  evidence: "spec.md:576-602 against spec.md:648-653, 672-679 and 550-554. The request has judge independent_gate, reversible true, attempt first, class bounded and no spent_today_usd. By rule 3 Haiku (inherited, enumerated) enters by the gate exception, and by rule 6 it comes FIRST (lowest admitted class first). Opus (inherited, open, so 'the effective class or above') must also be a candidate; the example shows it only as the escalation. The absent spent_today_usd must set daily_spend_unknown, but warnings is []."
  smallest_fix: "Recompute the example from the rules. Also state in the policy table what gate_exception.enabled=true does with 'lowest admitted class first': every gated, reversible first attempt at bounded goes to the enumerated default route, and at open to the bounded one. Either keep that and put it to the owner, or order first_attempt_only candidates after the fully admitted ones."
  blast_radius: "The golden responses of section 8, the fixture of section 6 and every caller that takes the first candidate."
  disconfirming_test: "Apply rules 1 to 6 by hand to the request at spec.md:550 with the four factory routes and the one paid route."
  target_section: "Contracts (example response); The rules of resolve, rules 3 and 6; Policy configuration"

- id: FM-2
  severity: BLOCKER
  evidence: "plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md:46-47 (Agent spawn and workflow agent() take a family alias: haiku/sonnet/opus/fable) and plugins/humblepowers/skills/choosing-models/models.toml:40 (harness_alias). The spec's claude-code routes carry model 'claude-sonnet-5-6' (spec.md:580), no schema has an alias field, and section 12 tells the caller to 'pass model and effort from the first candidate' (spec.md:965-966) while retiring the only file that holds the alias."
  smallest_fix: "Add a required field to the routes-file route and the candidate (for example launch_model: the value the harness's launch surface accepts; the alias for claude-code subagents, the full id for a series file). Say in sections 12, 13 and 10 which field each consumer uses."
  blast_radius: "The file/1 and response/1 schemas, the factory table, the registry repository's catalog, emit_lineup, coverage matching and the hook's refusal text."
  disconfirming_test: "Read the Agent tool's input schema on the installed Claude Code version: does model accept a full identifier? (Rejection is inferred from the reference file, not observed.)"
  consumed_input: "The model parameter of the Agent tool call."
  target_section: "Contracts; sections 5, 9, 12, 13"

- id: FM-3
  severity: BLOCKER
  evidence: "spec.md:1169-1177: PR02 and PR03 depend on 'none', and only PR15 waits for the port's prepared releases. The phase-1 brief (phase-1 brief:193-195) says nothing of craft-collection enters main before those releases. Section 15 (spec.md:992-995) states the precondition for the release alone. humblepowers 0.19.0 edits plugin.json and CHANGELOG.md of the same plugin."
  smallest_fix: "Move the precondition from section 15 to the first craft-collection task. In the order table, PR02 to PR08 and PR12 to PR15 depend on 'the port's three prepared releases merged, and the writing session's agreement'. Alternatively, name an integration branch that reaches main only after them."
  blast_radius: "The start date of phase 2 in craft-collection; PR09, which depends on PR04."
  disconfirming_test: "Ask the supervising session whether docs-only and plugin merges are allowed on main before 0.7.0, 0.33.0 and 0.19.0."
  target_section: "Order and repositories; section 15"

- id: FM-4
  severity: BLOCKER
  evidence: "Three acceptance criteria cannot be met. (a) Section 12 (spec.md:970-972): model identifiers 'only in factory-routes.json' across the plugin. The plugin's CHANGELOG.md holds 14 matching lines, refresh-models/scripts/test_mirror_check.py 29 and refresh-models/references/mirrors-file.md 2, and refresh-models is retired only in section 33. Section 6's own fixture (expected first candidate) and section 8's goldens also hold identifiers inside the plugin. (b) Section 33 (spec.md:1121-1122): the same search over six repositories. The four identifiers sit today in 26 files of the tool clones (convoy and fathom changelogs, docs and tests) and 9 registry repository files (feedback archive, experiment records), plus this spec once section 3 lands it. (c) Section 5 (spec.md:907-909): 'every empty reason ... and every policy key has a test that fails when its rule is removed', but qualification.*, evidence.validity_days, defaults.review_days, verify.* and hook.* have no rule in resolve or check, and escalation_exhausted is never a top-level reason (see FM-9)."
  smallest_fix: "Scope (a) and (b) to live routing tables, with a named exclusion list: changelogs, dated docs and specs, tests and fixtures, archived feedback, experiment records. Scope (c) to the keys resolve reads, and assign each other key to the section whose code reads it (7, 11, 14, 19)."
  disconfirming_test: "Run the section 12 search on the clone at 1be3d81 with only the planned edits removed."
  target_section: "sections 5, 12, 33"

- id: FM-5
  severity: MAJOR
  evidence: "spec.md:697-699: the prediction id is a hash of request, file and policy, so two tasks with the same measure get the SAME id. The measure has few values and 86 of 112 audited briefs share one class (analysis.md:36), so a set of similar tasks collapses to one id. Outcomes then cannot be joined to a task, and first-attempt cost cannot be added to its escalation's cost for 'cost per accepted task' (spec.md:789-790)."
  smallest_fix: "Keep the hash as a resolution digest. Add a per-task key: an optional caller-supplied task_ref in the request that enters the id, or a resolution_id unique per call. Define cost per accepted task as grouped by that key."
  blast_radius: "The request/1, response/1 and outcome/1 schemas; request 4 to the convoy session."
  disconfirming_test: "Resolve the appendix request twice for two different tasks and compare ids."
  target_section: "The rules of resolve, Prediction id; Recording outcomes; Contracts"

- id: FM-6
  severity: MAJOR
  evidence: "spec.md:485-520 against 789-791. Harvest must compute gate pass rate and cost 'per route and class', but outcome/1 has no effective_class, no class_basis, no admitted class and no first_attempt_only. candidates is a list of bare strings, and request.class is the class asked, not the one used after floors or review stakes."
  smallest_fix: "Add to outcome/1 (resolution lines) effective_class, role_group and, per candidate, {route, class, basis, first_attempt_only}. Make the fields required per kind with if/then, since today a line with neither route_run nor gate validates as an outcome."
  disconfirming_test: "Write one resolution line and one outcome line for a review task and derive its class from them alone."
  consumed_input: "The ledger lines that ops/routes.py harvest reads."
  target_section: "Contracts (outcome/1); section 7; section 10"

- id: FM-7
  severity: MAJOR
  evidence: "spec.md:923-929 and 735: verify refuses a list older than verify.max_list_age_days and reports candidates 'no longer admitted'. response/1 (spec.md:286-395) has no resolution timestamp (provenance.registry is the registry's date) and does not carry the request, so neither the age nor admission by role group, data or environment can be computed from 'a response'."
  smallest_fix: "Add resolved_at to response/1, outside the id's input and pinned by --now in tests, and echo the measure and context. Alternatively, define verify's input as {request, response}. Say which date the age counts from."
  disconfirming_test: "Give the example at spec.md:576 to verify on paper and state its age."
  target_section: "Contracts (response/1); section 7; Requests to the convoy session, items 1 to 3"

- id: FM-8
  severity: MAJOR
  evidence: "spec.md:648-656 and 444-462. A route holds an array of grants, but no rule says which grant sets the candidate's class, status and basis when several match (for example '*' enumerated operating_default plus code_change bounded qualified). The class of a provisional grant in the gate exception is not constrained, although the schema requires one, so a smoke-tested route could enter at open. second_reader names no class either."
  smallest_fix: "Add a selection order (exact role group before '*', then the lowest class at or above the effective class, then qualified before inherited before provisional). State the class condition for a provisional grant and for a second reader."
  disconfirming_test: "Resolve one route carrying both grants above, by two independent readers of the spec."
  target_section: "The rules of resolve, rule 3"

- id: FM-9
  severity: MAJOR
  evidence: "spec.md:626, 633-639, 664-683, 336-339. (a) Rule 1 can empty the list for two reasons (no_route_in_reach, registry_stale), and under defaults_only with an opencode-only caller, the exact case of review item 9, the reason is undefined. (b) Rule 6 has two (above_ceiling, subscription_exhausted) and the mixed case is undefined. (c) excluded counts routes, but stale and expiry remove GRANTS; the counter for a route whose grants all expired is unnamed. (d) The top-level enum lists escalation_exhausted, which no rule returns, while escalation.empty_reason is a free string holding open_class_returns_to_owner, which is in no closed list, against INV-8."
  smallest_fix: "Add a table with one row per rule outcome (which counter, which reason, precedence when two apply). Make escalation.empty_reason an enum and remove escalation_exhausted from the top level, or give it a rule."
  disconfirming_test: "Two people fill the reason for: stale file, defaults_only, caller accepts opencode only."
  target_section: "The rules of resolve; Contracts (response/1)"

- id: FM-10
  severity: MAJOR
  evidence: "spec.md:685-695 and 260-261. The escalation condition needs 'the class the failed candidate was admitted at', but a caller that sends attempt=escalation supplies only failed_route, which is optional in the schema. The admitted class depends on the first attempt's conditions (gate exception), which the new request no longer states. With failed_route absent the behaviour is undefined."
  smallest_fix: "Require failed_route and add failed_class when attempt is escalation (if/then in request/1). Say whether a real escalation request goes through the same filter as the precomputed one."
  disconfirming_test: "Precompute the escalation of the Haiku candidate in FM-1, then send the escalation request a caller would write, and compare the two routes."
  target_section: "The rules of resolve, Escalation; Contracts (request/1)"

- id: FM-11
  severity: MAJOR
  evidence: "spec.md:633 (only routes of the request's environment), 632 and 900-906 (the factory table answers when there is no file), 639 ('a grant past its own expires never enters, in any mode'), 724 and 942-943 (defaults carry a review date). The factory table's environment is unstated, so a request for 'personal' may match nothing. If a default's review date is rendered as expires, all delegation stops 90 days after the last review, which the design rules out (documento-rev88.md:339)."
  smallest_fix: "State: the factory table matches any environment, has no generated_at staleness and has expires null; a default admission's review date yields a warning or an owner-wait and is never rendered as expires."
  disconfirming_test: "Resolve with no routes file, environment 'personal', at a date 91 days after release."
  target_section: "The rules of resolve, rules 0 and 1; sections 5, 9, 11"

- id: FM-12
  severity: MAJOR
  evidence: "spec.md:403 and 408-410 (generated_at and source_commit required) against 957-962 (--check compares with a fresh render; two renders of one commit identical). With a wall-clock generated_at the check is never green. With a commit date, re-rendering an unchanged registry never clears stale_file.after_days. source_commit as the registry repository's HEAD turns the check red after any unrelated registry repository commit. The precedent carries neither field (registry:work_vocabulary.py:206-215)."
  smallest_fix: "Define source_commit as the last commit touching routes/, and refuse a dirty routes/ folder. Define generated_at and the date staleness counts from. Say which fields --check ignores, if any."
  disconfirming_test: "Render, make an unrelated registry repository commit, run --check."
  consumed_input: "The bytes of routes.json compared by ops/routes.py render --check."
  target_section: "section 11; Contracts (file/1); rule 1"

- id: FM-13
  severity: MAJOR
  evidence: "spec.md:131 and 962, and the registry's decision record, lines 71-76, rest INV-1 on the registry repository's own gate. The registry's precedent for a rendered user-level file, lines 94-96, says the gate does not judge a file under the user's config folder. registry:work_vocabulary.py:29-34 carries the invariant by its own refusal for that reason. registry:ci.yml:83 runs the registry repository's own gate with --no-data-plane. A fixture inside the registry repository is not data plane, so the criterion passes whatever the file says."
  smallest_fix: "Make the enforcement of INV-1 the renderer's own refusal over [invariant].needles and the repository path, plus a test that plants a needle and sees exit 2. Drop 'the registry repository's own gate finds no reference' from section 11 and from ADR decision 4."
  disconfirming_test: "Put the needle in a rendered fixture and run the registry repository's own gate."
  consumed_input: "The gate's scan surface (claude_home paths and tool worktrees), read in registry:configuration-file:75-80."
  target_section: "Enforcement status INV-1; section 11; the draft ADR"

- id: FM-14
  severity: MAJOR
  evidence: "The registry's decision record, line 5, says it reads the rule that no tool depends on the registry at run time 'without changing' it, while its decision 8 (lines 97-101) reinterprets corollary 4 for this artifact; the precedent for a rendered user-level file called the same move an amendment (its line 5). The rule's corollary 2 (its lines 44-46: no agent cooperation, telemetry is mined afterwards) is not mentioned, although record depends on the agent calling it. registry:configuration-file:204 still tells readers that CLAUDE.md keeps the model-tier mirrors."
  smallest_fix: "In the ADR: 'Amends the rule on run-time dependence, corollary 4', plus a paragraph on corollary 2. In section 1: update boundary_note in the registry repository's configuration file and re-render. Replace 'the ADR index lists it' with an existing check; I found no index of decisions/."
  disconfirming_test: "Read the Amends line of that precedent beside this one."
  consumed_input: "the registry repository's render command writes boundary_note into README.md (registry:configuration-file:197-204)."
  target_section: "section 1; the registry's decision record"

- id: FM-15
  severity: MAJOR
  evidence: "spec.md:13-15 and 886-890: on landing, the registry repository's prefix becomes a sibling-repository path. That writes the registry repository's directory name into a tool repository, which the testable form of the rule on run-time dependence forbids (its lines 29-35; needle at registry:configuration-file:73). craft-collection has no such mention today (searched, zero). The landed copy would also cite record.yaml, conferencia-das-classes.md, serie-retida-mapa.md, check_appendix_c.py and qualification_stats.py, which stay in the series folder, while the criterion allows a diff in path prefixes only."
  smallest_fix: "Landed copy: write registry repository paths without a repository name ('the registry repository: routes/catalog.toml'). List which evidence files land beside the spec or become a dated citation, and widen the diff criterion to those edits."
  disconfirming_test: "Search the rewritten copy for each needle of the registry repository's configuration file."
  consumed_input: "The gate's grep over tool worktrees for [invariant].needles."
  target_section: "section 3"

- id: FM-16
  severity: MAJOR
  evidence: "spec.md:83 runs 'python -m pytest' with only jsonschema added, and spec.md:933-934 installs nothing but jsonschema: pytest is absent. The repository's tests run under plain python with an ok:/skip: sentinel (scripts/run_tests.py:4-9, 97-105; railform.toml:10-12). run_tests.py also discovers these new files WITHOUT jsonschema, so they fail, or skip and pass empty. A new script needs a scripts/red_proofs.json row (CONTRIBUTING.md:200-207). The new CI job blocks nothing unless it is in gate.needs, which sits in a railform-owned block (.github/workflows/ci.yml:52-61). gen_agents_md.py --check (ci.yml:29-30) is missing from Gate commands and from the generated-artifacts list, though sections 12, 30 and 33 change the frontmatter it renders."
  smallest_fix: "Write the tests as plain-python modules with the sentinel. Name the exact command and where jsonschema comes from. Require the red_proofs.json rows and the job in gate.needs through railform adopt. Add AGENTS.md freshness, check_gate_claims.py and check_release_discipline.py to the gate list."
  blast_radius: "The whole craft-collection suite and the merge gate."
  disconfirming_test: "Run the command at spec.md:83 in a clean environment."
  consumed_input: "run_tests.py's rglob of test_*.py under plugins/; the needs list of the gate job."
  target_section: "Gate commands; sections 4, 5, 7, 8; Definition of Done"

- id: FM-17
  severity: MAJOR
  evidence: "scripts/check_release_discipline.py:10-33: every PR touching plugins/ must bump the version and log it, or carry 'Changelog: none (<reason>)' for a change an installed copy could not notice. PR04 to PR08 and PR12 to PR14 all touch the plugin and only section 15 releases. Bumping each breaks the bridge list each time; declaring 'none' is false for sections 12 and 14, and it recreates the 'one version, two trees' failure the check names."
  smallest_fix: "Say how phase 2 lands: one integration branch whose merge to main is the section 15 release, with the trailer text the inner PRs carry."
  disconfirming_test: "Run check_release_discipline.py on a branch holding only section 4's files."
  consumed_input: "git diff merge-base..HEAD over plugins/ and the Changelog trailer."
  target_section: "section 15; PR and order tables"

- id: FM-18
  severity: MAJOR
  evidence: "Section 12 retires the model table of models.toml (spec.md:968-969), but emit_lineup.py reads it (plugins/humblepowers/skills/choosing-models/scripts/emit_lineup.py:40) until section 13, and PR12 and PR13 are unordered. /refresh-models and mirror_check.py read it (plugins/humblepowers/skills/refresh-models/SKILL.md:20-21; plugins/humblepowers/skills/refresh-models/scripts/mirror_check.py:60) and are retired only in phase 5, after a stop that may end the series. lineup_check.py also depends on it."
  smallest_fix: "Move the retirement of refresh-models, lineup_check.py and their tests into section 12, and order PR13 before PR12. Alternatively, keep models.toml until section 33. Say what replaces the staleness tripwire if the series stops after phase 2."
  disconfirming_test: "Delete [[models]] from models.toml in a scratch clone and run run_tests.py."
  consumed_input: "models.toml [[models]] rows and [meta].last_reviewed."
  target_section: "sections 12, 13, 33; order table"

- id: FM-19
  severity: MAJOR
  evidence: "Section 14 (spec.md:980-988). (a) plugins/humblepowers/hooks/test_hooks_registration.py:23-33 pins that no PreToolUse Agent hook exists, and the section does not mention it. (b) plugins/humblepowers/CHANGELOG.md:199-207 removed a spawn hook on Agent and Workflow in 0.18.0 for false fires and no recorded effect; the workflow scan repeats the shape that false-fired. (c) An entry in hooks.json is active for every installed copy on update, so 'turning it on is the owner's act' has no switch; no policy key enables it. (d) 'Active once its end-to-end test passes', yet no task and no criterion runs that test. (e) An agent type that pins its own model in its definition is denied; only fork is exempt."
  smallest_fix: "Add hook.mode (off, observe, deny) with a documented default. Name the end-to-end test, its house and its record as part of section 14's criterion. Update test_hooks_registration.py and cite the 0.18.0 removal. State the rule for pinned agent definitions. Move the workflow scan to its own task or drop it."
  blast_radius: "Every user of the public plugin: each Agent launch without effort is refused."
  disconfirming_test: "Install the built plugin in a test house and launch an agent with no effort before any owner act."
  target_section: "section 14; Policy configuration"

- id: FM-20
  severity: MAJOR
  evidence: "The registry's rule on mechanisms, lines 74-77 (Claude Code lets the tool run when a guard crashes, times out or lacks its interpreter unless onFailure is block) and 848-849 (a loss beyond phase 1's list goes to the owner before acceptance). The spec records neither. 'The plugin's parity record' (spec.md:986) lives in toolframe (toolframe:opencode.toml), which has no phase-2 task. The Definition of Done says validate_plugins.py checks the hooks digest (spec.md:1208-1209); that script contains no digest check (searched). The digest is toolframe's."
  smallest_fix: "Section 14: choose onFailure block or write the fail-open as a recorded limit, name the tool type watched, and send the opencode loss to the owner as an owner-wait kind. Sections 14 and 15: name the toolframe change and who makes it. Correct the DoD line."
  disconfirming_test: "Search scripts/validate_plugins.py for a hash."
  consumed_input: "hooks.json plus the launched scripts, digested by toolframe's bridge."
  target_section: "sections 14, 15; Definition of Done; Enforcement status INV-3"

- id: FM-21
  severity: MAJOR
  evidence: "Section 6 (spec.md:912-919) builds requests 'from the readers' answers', but the readers recorded only sid, q1, q2, role, q3 and note (reader-instructions.md:47-54). effort, judge, attempt, reversible and public are required by request/1 and unrecorded, and judge decides the gate exception. Seven launches have two different route classes (analysis.md:22). If the expected first candidate comes from running the command, the fixture tests nothing."
  smallest_fix: "State the source or the fixed value of each missing field, the rule for the launches where the readers differ, and that expected answers are derived by hand from the rules table before the command runs."
  disconfirming_test: "Build the request for S002 from A.json alone."
  target_section: "section 6"

- id: FM-22
  severity: MAJOR
  evidence: "spec.md:813-819. The numerator counts any launch preceded in the session by a resolve whose response holds the same model and effort. One early call therefore marks every later launch with that common pair as routed, and a launch using an alias never matches a full identifier (FM-2). The measure can read near 100 or near 0 percent whatever the behaviour, and section 10's three-launch fixture sees neither case."
  smallest_fix: "Match each launch to at most one resolution (one use per call, or the prediction id carried in the launch's prompt or description). Normalise alias to identifier. Add a fixture with one resolve and three same-model launches expecting one of three."
  disconfirming_test: "Score that fixture by the current definition."
  consumed_input: "Agent tool_use inputs and Bash tool results in session transcripts."
  target_section: "Recording outcomes; section 10"

- id: FM-23
  severity: MAJOR
  evidence: "spec.md:259 and 650-654: judge=independent_gate unlocks cheaper routes, but the spec never defines it. Today's rule is specific (plugins/humblepowers/skills/choosing-models/SKILL.md:70-80: a lint, types and tests gate does not qualify on its own). serie-retida-mapa.md:31 closes row T69e by saying the measure guide defines it; section 12 lists only 'the judge field'."
  smallest_fix: "Put the definition of the three judge values in 'The design in one page' (independent_gate: checks the implementer did not write, covering the task's dominant failure classes) and require it in measure.md."
  disconfirming_test: "Ask two readers whether 'CI runs the repository's suite' is independent_gate."
  target_section: "The design in one page; section 12"

- id: FM-24
  severity: MAJOR
  evidence: "The golden and same-bytes claims (spec.md:761, 933) need a total order and a fixed clock. The order inside a group ends at 'lower list price', but list_usd_per_mtok may be null and has two numbers (spec.md:468-473), with no tie-break. The order when subscription_first is false is undefined. Staleness and expiry read today's date with no injection point. 'Canonical request' is undefined for the hash (spec.md:697)."
  smallest_fix: "Define list-price comparison (which figure, null last), a final tie-break by route id and the order for subscription_first=false. Add a --now option and the UTC day boundary for spend. Define the canonical form (sorted keys, defaults filled or not)."
  disconfirming_test: "Order two routes with equal class and null price by the text alone."
  target_section: "The rules of resolve, rule 6 and Prediction id"

- id: FM-25
  severity: MAJOR
  evidence: "spec.md:707-737 and 413. policy is an untyped object, so a misspelled key or a wrong type has no defined effect. Half the keys change only in the 'registry repository policy file', which a public install does not have, against INV-8 and the owner's requirement. What happens when the local file sets a registry-only key is not stated. The command must validate with the standard library alone (spec.md:757), so its hand-written checks can drift from the JSON Schemas with no test comparing them."
  smallest_fix: "Give policy a schema with additionalProperties false. State the layer rule for every key, including installs with no registry. Add to section 5 a corpus on which the command's validator and jsonschema must agree."
  blast_radius: "file/1; the renderer; both policy files."
  disconfirming_test: "Set gate_exeption.enabled=false in the local file and read what the spec says happens."
  target_section: "Policy configuration; Contracts (file/1); section 5"

- id: FM-26
  severity: MAJOR
  evidence: "Section 16 delivers twenty BOUNDED tasks (spec.md:1005-1008). Section 19 runs enumerated ones 'once sections 16 and 17 have produced them' and section 26 needs them for an enumerated route, yet no section or criterion produces them. In the class check the readers put only 11 and 9 of 112 briefs in bounded (analysis.md:35), and no fallback exists if the rule yields fewer than twenty. The design's saturation rule (documento-rev88.md:390) is absent from the experiment design. The routes of decision 10 are never named in the spec."
  smallest_fix: "Add the enumerated twenty as a named deliverable with an owner check on the measured cost. State what happens when the rule yields fewer than twenty. Copy the saturation rule into Part B. List the first-round routes and their class, with the open choice marked open."
  disconfirming_test: "Count merged PRs of the public repositories that pass the rule before freezing it."
  target_section: "sections 16, 19, 25, 26; Experiment design"

- id: FM-27
  severity: MAJOR
  evidence: "spec.md:1231-1233 says section 23's smoke test SHOWS that the model served is the one asked and that effort has an effect. Section 23's criterion passes against a local stand-in only (spec.md:1056-1058), and section 25's criterion does not include the real smoke results. A stand-in cannot prove either property, so a provider that swaps the model or ignores the effort reaches a qualification record."
  smallest_fix: "Add to section 25's criterion: per route, the real smoke record (model served, effort effect) exists before its first pilot task, and a route that fails it runs no task. Reword Part B accordingly."
  disconfirming_test: "Ask what the stand-in returns as 'model served' and who set it."
  target_section: "sections 23, 25; Experiment design"

- id: FM-28
  severity: MAJOR
  evidence: "spec.md:1042-1044 and 1067-1069: the run stops when recorded spend REACHES the ceiling, and the criterion is 'the ceiling not passed'. Spend is known after a call, so the last call can pass US$ 25, an owner limit. The design also requires suppliers' terms and data retention to be read before any code goes to them (documento-rev88.md:486) and flags the subscription's terms for automated runs (556). Neither read is in sections 19 or 25."
  smallest_fix: "Section 21: refuse a run when recorded spend plus its per-run cap would pass the ceiling. Add as preconditions the dated read of terms and retention (section 25) and of the subscription's terms for automated runs (section 19)."
  disconfirming_test: "Stand-in test: remaining 0.10, next call costs 0.50."
  target_section: "sections 19, 21, 25"

- id: FM-29
  severity: MAJOR
  evidence: "Section 13 (spec.md:975-978) describes today's series file as 'single model and effort per role'. In convoy the model is one per governance or per PR and identical across roles (convoy:governance.py:116-122); only budgets and tools vary by role. The criterion needs convoy's loader inside craft-collection's CI, whose jobs install only pyyaml, and section 8 adds only jsonschema."
  smallest_fix: "Say 'per series or per PR' and state which role's response fills it. Name how the loader is reached (a pinned install in one job, or a recorded fixture judged on convoy's side)."
  disconfirming_test: "Write a per-role model in a series file and load it."
  consumed_input: "convoy's _KNOWN_GOVERNANCE_KEYS (convoy:spec.py:52)."
  target_section: "section 13"

- id: FM-30
  severity: MINOR
  evidence: "Section 31 (spec.md:1107-1108) removes a price fallback that is already gone (fathom:claude_cli.py:390-394; fathom:calibration.py:35-38), and calibration.py holds no prices."
  smallest_fix: "Reduce section 31 to the tier map, or name the file that still estimates cost."
  disconfirming_test: "Search fathom:src for a price table."
  target_section: "section 31"

- id: FM-31
  severity: MINOR
  evidence: "spec.md:45-49 reports only the 21 lowest-class launches. The check's report also shows 34 of 99 agreed launches routed below the audit's expected tier, and 28 of 100 still below it with the explore floor (conferencia-das-classes.md:177-195). The same paragraph says section 4 answers with a floor; the floor is in section 5 and the policy table."
  smallest_fix: "Add the 34 of 99 and 28 of 100 figures and correct the section reference."
  disconfirming_test: "Read the two tables."
  target_section: "Context"

- id: FM-32
  severity: MINOR
  evidence: "spec.md:1220 declares 'eight tests at the floor', but the planned round is nine route-class tests (documento-rev88.md:830-840: Haiku and Sonnet on two classes, five paid routes on one). At 3.55 percent each, nine give about 27.8 percent."
  smallest_fix: "Say which eight tests are counted, or declare the number for the frozen plan's own count."
  disconfirming_test: "Count rows times classes in that table."
  target_section: "Experiment design"

- id: FM-33
  severity: MINOR
  evidence: "spec.md:958-959 and 1206-1207: the vendored schema is tied to the original by the version in $id only, so an edit made under /1 before the first release drifts unseen in the registry repository's CI."
  smallest_fix: "Record the SHA-256 of the craft-collection file and its commit beside the vendored copy, and compare it when vendoring."
  disconfirming_test: "Change one enum under the same $id and run the registry repository's test."
  target_section: "section 11"
```

```yaml
cleared:
  - "Three Claude identifiers are missing from the table and claude-haiku-5-5 is present: plugins/humblepowers/skills/choosing-models/models.toml:39,47,55,63 (observed). The platform reference itself was not opened."
  - "The consumer anchors in Context resolve and say what is claimed: fathom:calibration.py:60, convoy:governance.py:32, keel:series-toml-skeleton.md:23, fathom:opencode_cli.py:628."
  - "8 of 112, interval 3.1 to 13.6, 86 enumerated, and 21 launches with 16 reading tasks: analysis.md:17,36 and a row count of posthoc.md:55-78. The earlier '17' was wrong; the current text is right."
  - "The Agent tool takes effort since Claude Code 2.1.292: plugins/humblepowers/skills/choosing-models/references/emission-and-effort.md:29-30. The hook's premise holds."
  - "The next free ADR numbers are right today: the one planned in the registry repository, craft-collection 0016, fathom 0011 (directory listings)."
  - "The difference table at spec.md:606-618 agrees with EXPECTED in check_appendix_c.py:29-38 (read, not run)."
  - "None of the six ruled-out proposals is adopted; spec.md:105-108 names them."
  - "All fourteen review items have a disposition (spec.md:825-840) and all eleven retained rows are in serie-retida-mapa.md; T69e's promise is not kept by section 12 (FM-23)."
  - "No unverified supplier fact is stated as fact. The paid route and its cost in the examples are marked invented."
  - "No step plans a check on another machine, and no paid call is planned before phase 4."
```

## Prose

**How it most likely fails.** Phase 2 ships a command whose only worked example disagrees with its own rules (FM-1) and whose answer cannot be passed to the launch tool it was written for (FM-2). The implementer resolves each ambiguity in code, the golden files freeze those choices, and the fixture of section 6 confirms them because its expected answers had to come from the command (FM-21).

**Your seven points**

1. **Rules of `resolve`.** They are not yet implementable from the text alone. The gaps are grant selection (FM-8), reason and counter precedence (FM-9), a caller's real escalation (FM-10), the factory table and default expiry (FM-11), and total order and clock (FM-24). The order of the rules itself is clear.
2. **Schemas against rules.** Fields the rules need and no schema carries: the launch alias (FM-2), a per-task key (FM-5), the class used (FM-6), the resolution time and measure for `verify` (FM-7), and the failed class (FM-10). In the reverse direction, `escalation_exhausted` is a top-level value no rule produces (FM-9).
3. **Two-repository contract.** The ownership choice is sound. Its enforcement is not: the registry repository's own gate does not read the file (FM-13), the draft ADR amends more than it admits (FM-14), and landing the spec can itself break the invariant (FM-15).
4. **Sections 16 to 33.** They are mostly honest, and the re-read before each stop is the right device. The exceptions are the enumerated tasks nobody produces (FM-26), a smoke test credited with a proof its criterion cannot give (FM-27), and the impossible search of section 33 (FM-4).
5. **The hook.** The JSON answer at exit 0 and the written loss follow the registry's rule on mechanisms. Failure direction, the owner notice and the home of the parity record do not (FM-20). The larger problem is that nothing separates shipping it from turning it on (FM-19).
6. **Ordering.** The precondition sits on the wrong task (FM-3), and the repository's release check conflicts with releasing once at the end (FM-17).
7. **Ruled-out proposals and supplier facts.** Clean.

**Limits of this pass.** For the registry's rule on mechanisms I read the digest and spot-checked the two passages FM-20 cites in the original. FM-2's claim that a full identifier is rejected is inferred from the skill's reference file. FM-3 rests on the brief's relayed constraint. No folder named `oracles*` was opened.

**Not run, hence unverified-offline:**
- `check_appendix_c.py`
- `qualification_stats.py`
- `keel check-ready`
- the pytest command of the gate section
- the Agent tool's handling of a full identifier

Unverified-offline: 5
PREMORTEM-VERDICT: NEEDS-REVISION pre-mortem-review@0.27.1
