# Spec — model choice for several harnesses and model families

- **Date:** 2026-12-25
- **Status:** ready: conditionally certified by the round 6 pre-mortem and accepted by the owner as operator on 2026-12-25; amended on 2026-12-25 and 2026-12-26, after both ("Pre-mortem certification"); five choices it rests on are open on 2026-12-26 (the end of "Context")
- **Kit:** 0.27.1
- **Audience:** the sessions that build phases 2 to 5 of this series, their reviewers, and the owner at the two stops
- **Output artifact(s):** a command (`model_routes.py`) and its contracts in craft-collection; a route registry and its renderer in the registry repository; a generated routes file per machine; a reduced `choosing-models` skill; a launch hook; qualification records; consumer changes in convoy, keel, session-workflow, fathom and toolframe

Paths in this landed copy are relative to the root of craft-collection, whose files were read at
`1be3d81`. Paths of convoy, fathom, keel and toolframe are cited in prose with the commit read. The
registry repository is the owner's private repository that holds the route registry; its paths are written
after those words, or in a section whose title names it, and a rule against naming it means its own name.
Evidence called "out of tree" stays outside this repository. §3 says how the prefixes of the draft were
rewritten when the spec landed, and what must not be written into a tool repository.

## Context

Today the choice of model for delegated work lives in one skill, `choosing-models` of the humblepowers
plugin: a 0 to 100 score, three thresholds, and a table of four Claude models in
`plugins/humblepowers/skills/choosing-models/models.toml`. The design document of
2026-12-25 (revision 88, out of tree) proposes to split it into four parts and to
build them in five phases with two stops where the owner decides whether to go on. The owner accepted the
design the same day (decisions 1 to 14 of that document; the answers are in the design session's hand-back).
This spec is phase 1. Later that day the owner answered the seven questions of this phase's hand-back
(2026-12-25, out of tree, section "The owner's answers"), taking each recommendation; where an answer fixes a value,
the policy table and the review items below say so.

What the design rests on, with the evidence read for this spec:

- The table is behind the lineup. `plugins/humblepowers/skills/choosing-models/models.toml`, read at `1be3d81`, names
  `api_string = 'claude-sonnet-5-5'` in line 47, `api_string = 'claude-opus-5-5'` in line 55 and
  `api_string = 'claude-fable-5-1'` in line 63. The platform model reference, read on 2026-12-25, lists
  `claude-sonnet-5-6`, `claude-opus-5-6` and `claude-fable-5-2` as current; those three identifiers are
  missing from the table. `claude-haiku-5-5` is current and present
  (line 39, `api_string = 'claude-haiku-5-5'`).
- The table carries two names per model, because the launch surface of Claude Code takes a family alias and
  not the identifier (line 40 of the same file at that commit,
  `harness_alias = 'haiku'`). The Agent tool of the session that wrote this spec accepts only the four
  aliases as its model value (observed in its schema on 2026-12-25).
- Copies of the table live in other tools: fathom keys tiers by family name
  (fathom at c8c8462, src/fathom/calibration.py line 60, `FAMILY_TIERS`), convoy carries a default tier table
  (convoy at 93aa9df, src/convoy/core/governance.py line 32, `DEFAULT_TIER_MODELS`), and keel's series skeleton
  writes a family name as the tier (keel at 0e4339c, src/keel/templates/series-toml-skeleton.md line 23, `tier = "haiku"`).
- No consumer runs another family today. fathom's opencode adapter accepts loopback providers only
  (fathom at c8c8462, src/fathom/adapters/opencode_cli.py line 628, `_LOOPBACK_HOSTS`).
- The two class questions were checked for this spec on the 112 audited agent launches, with two blind
  readers and a plan frozen before they ran (`record.yaml`, 2026-12-25, out of tree, report in
  `conferencia-das-classes.md`, the same). The readers gave different classes to 8 of 112 launches (7.1 percent; 95
  percent interval 3.1 to 13.6), below the limit of one quarter that decision 2 set. The same check showed
  that 86 of the 112 briefs come out `enumerated`. After the role rules, 21 launches would take the lowest
  class where the September audit expected the middle or the top tier; 16 of those 21 are reading tasks.
  Over the launches where the readers agree, the route class is below the audit's expected tier in 34 of
  99, and in 28 of 100 with a floor of `bounded` on reading tasks. The audit's tiers were never checked
  against outcomes, so neither side is the truth. §5 answers with class floors that are configuration (the
  policy table gives the defaults); the owner confirmed both defaults on 2026-12-25.

Decisions this spec builds on:

- The registry repository's rule on run-time dependence: no tool depends on it at run time, a generated file never
  names the registry repository, and no tool repository names it either. The nearest precedent is its rendered user-level file: an
  operator script renders a user-level file, the path resolves by environment variable, then
  `XDG_CONFIG_HOME`, then `~/.config`, a `--check` compares bytes, and the script's own refusal carries the
  invariant because the registry repository's gate does not read that folder.
- The registry repository's rule on mechanisms: a mechanism is a command-line script with a one-line skill above
  it; a hook entry that is not on the parity-tested list of the opencode bridge does not run there, and a
  loss beyond the recorded list goes to the owner.
- convoy ADR-0010 (the artefact carries the lineup) and ADR-0011 (the runner is frozen). The mixed form the
  owner chose in decision 11 needs an amendment to ADR-0010 that belongs to the convoy session; this spec
  records requests to it (section "Requests to other sessions") and changes nothing in convoy before
  phase 5.
- fathom ADR-0010 (the opencode adapter is loopback-only). Phase 4 opens it under the owner's answer to
  decision 8.

**Five choices wait for the owner, open on 2026-12-26.** The text below is written with the answer proposed
for each, and another answer changes the sections named. (1) Who writes the routes file of a machine, a
script of the registry repository or a verb of its engine: §11, and the freshness check of that file in the
Definition of Done. (2) Whether private names are replaced in the harvested results: "Recording outcomes",
§10, and what §28 takes from the harvest. (3) Whether the policy values, the spending ceilings and
preferences among them, live in the registry: "Policy configuration", §9 and §11. (4) Whether the registry
keeps a measured cost and a gate pass rate, which depend on what callers record: "Recording outcomes", §10,
§11, and the cost that step 7 of the rules reads when production gave it. (5) Whether the two skills
`choosing-models` and `refresh-models` stay in craft-collection: §2, §4 to §8, §12, §13 and §34. The first
four hold back PR10 and PR11 ("Order and repositories").

## Goal

Replace the score and the in-skill table by four separate parts (a measure of the task, a route registry in
the registry repository, a command that resolves a measure into an ordered list of routes, and a qualification test), so
that the same choice works on Claude Code and on opencode, for Claude and for other model families, and
each choice is recorded with what happened after it.

## Gate commands

Each task runs the gate of the repository it changes, as that repository's method bindings name it.

- craft-collection (`docs/method/method-bindings.md` and
  `.github/workflows/ci.yml`): `pre-commit run --all-files`;
  `python scripts/run_tests.py` (it discovers every `test_*.py` and runs each under plain `python`; a module
  that prints no `ok:` or `skip:` line fails); `python scripts/validate_plugins.py`;
  `python scripts/lint_register.py`; `python scripts/gen_agents_md.py --check`;
  `python scripts/check_gate_claims.py`; `python scripts/check_release_discipline.py --base` followed by the
  pull request's base branch; `python scripts/word_budget.py`; the `railform` job of the CI workflow. The
  cross-system job of §8 runs `python scripts/run_tests.py plugins/humblepowers/skills/choosing-models`,
  and each `test_*.py` of `plugins/humblepowers/hooks` directly under plain `python` (the runner searches
  only the `plugins`, `evals` and `scripts` folders under the root it is given, and the hooks folder has
  none), the step failing on a non-zero exit or on output with no `ok:` or `skip:` line; both with
  `jsonschema` and `uv` installed and `MODEL_ROUTES_REQUIRE_JSONSCHEMA=1` set, on `ubuntu-latest` and
  `windows-latest`.
- The registry repository: `uv lock --check`; `uv sync`; `uv run ruff format --check .`; `uv run ruff check .`;
  `uv run python -m pytest -q`; the registry repository's own gate; its changelog gate; zizmor on workflow changes. The registry repository's
  CI already runs on `ubuntu-latest` and `windows-latest`.
- convoy, keel, fathom, the owner's private evaluation repository, toolframe (phases 3 to 5): the gate commands of each repository's own
  method bindings at the commit the task starts from; the task prompt quotes them.
- This spec: `keel check-ready docs/specs/2026-12-25-model-choice.md` from the root of craft-collection.
- No whole suite runs locally: a task runs the tests of
  the files it changes locally and leaves the whole suite to CI.

## Non-goals

- No paid call before phase 4, and in phase 4 only inside the pilot the owner approved (15 runs, a ceiling of
  US$ 25) until the owner answers again with the measured cost. The real smoke calls of §26 are paid calls
  beyond those 15 runs, inside the same ceiling; they wait for the owner's yes.
- No test of the roles review, plan, explore and write_public: they have no mechanical judge. They stay on
  routes admitted by operating default, and their evidence comes from production only.
- No ranking of two qualified routes: the test does not separate them.
- The command calls no model, uses no network, and does not probe a subscription quota.
- No status page: the series writes owner-wait records with a stable path and format (§7); the page that
  reads them belongs to the work-register design of another session.
- No change to convoy's runner, and no convoy file edited before phase 5.
- No scan of workflow scripts by the hook. A hint on `Agent` and `Workflow` launches was removed from the
  plugin in 0.18.0 because it fired falsely on routed launches; launches made by workflows are counted
  afterwards, from transcripts (§10).
- Not adopted, because each would change a decision the owner took (design document, part 7): a 30-task
  test passing at 26; a paired test against Sonnet 5.6; cutting phase 2; replacing the classes by signals
  counted in the repository; one file with three states in place of the three layers; consulting the
  command at every launch.
- Supplier facts that nobody checked (prices of other families, rate limits, data retention, terms) are not
  stated here as facts. Where the design needs one, the task that uses it reads the supplier's page and
  records the date.

## Invariants touched

| Key | Invariant | ADR |
|---|---|---|
| INV-1 | No tool depends on the registry repository at run time; a generated file is self-sufficient and names neither the registry repository nor its generator; no tool repository names the registry repository | the registry repository's rule that no tool depends on it at run time, with its corollaries on self-sufficient files, on independence and on who owns which facts; its precedent for a rendered user-level file; amended by the ADR of §1 |
| INV-2 | A mechanism is a script with a one-line skill above it; script behaviour never becomes prose | the registry repository's rule on mechanisms |
| INV-3 | A hook entry outside the parity-tested list does not run on opencode; the loss is written and goes to the owner | the registry repository's rule on mechanisms |
| INV-4 | A convoy series file carries its lineup; the runner reads no registry | convoy ADR-0010, ADR-0011 |
| INV-5 | fathom's opencode adapter reaches loopback providers only | fathom ADR-0010; amended by the ADR of §22 |
| INV-6 | The routes file and the command's request and response are versioned contracts; an unknown version is refused | the ADR of §2 |
| INV-7 | A credential never reaches a gate command or a model under test | the ADR of §22; reviewed independently in §23 |
| INV-8 | Policy is configuration with a documented default; schemas and the closed lists of warnings and empty reasons are fixed in the contract | the ADR of §2 |
| INV-9 | A qualification plan is frozen in a commit before its first run | experiment-rigor's freeze rule; the ADR of §2 names it for this series |

## Enforcement status

| Invariant | Status | Gate/mechanism |
|---|---|---|
| INV-1 | planned | the renderer's own refusal and its test (§11), as in the registry's precedent for a rendered user-level file, since the registry repository's gate does not read the user's config folder; the scan of the landed spec for the registry repository's names (§3) |
| INV-2 | review-only | review against the registry repository's rule on mechanisms: a script with a one-line skill above it |
| INV-3 | planned | the written loss and its owner-wait record (§14); the bridge list replay requested in "Requests to other sessions" |
| INV-4 | review-only | convoy's own schema rejects an unknown governance key; the amendment belongs to the convoy session |
| INV-5 | planned | §22 keeps the loopback check as the default and adds the remote path behind a ceiling |
| INV-6 | planned | the contract tests of §4 and the refusal tests of §5 |
| INV-7 | planned | §23, with an independent review |
| INV-8 | planned | the policy schema and the per-key tests of §5, §7, §11 and §14 |
| INV-9 | planned | `validate.py` of experiment-rigor on each qualification record (§20, §26, §27) |

## Concept → module map

| Concept introduced/changed | Module / file it lives in |
|---|---|
| Model choice as a command over a routes file (craft-collection ADR) | `docs/adr/0016-model-choice-command-and-routes-file.md` (to be created) |
| This spec, landed | `docs/specs/2026-12-25-model-choice.md` (to be created) |
| Contracts: request, response, routes file and policy, outcome, owner-wait | `plugins/humblepowers/skills/choosing-models/contracts/model-routes.schemas.json` (to be created) |
| Contract examples and the appendix-C cross-check | `plugins/humblepowers/skills/choosing-models/scripts/test_model_routes_contracts.py` (to be created) |
| The command | `plugins/humblepowers/skills/choosing-models/scripts/model_routes.py` (to be created) |
| Shipped policy defaults and the factory table | `plugins/humblepowers/skills/choosing-models/factory-routes.json` (to be created) |
| Decision-table tests of the command | `plugins/humblepowers/skills/choosing-models/scripts/test_model_routes_resolve.py` (to be created) |
| The audited launches as an acceptance fixture | `plugins/humblepowers/skills/choosing-models/scripts/fixtures/audited-launches.jsonl` (to be created) |
| Outcome ledger, owner-wait records, `record`, `spend`, `verify` | `plugins/humblepowers/skills/choosing-models/scripts/test_model_routes_ledger.py` (to be created) |
| How each shipped check was proved able to fail | `scripts/red_proofs.json` |
| Cross-system test job | `.github/workflows/ci.yml` |
| The reduced skill | `plugins/humblepowers/skills/choosing-models/SKILL.md` |
| The measure guide (the two questions, roles, effort, judge) | `plugins/humblepowers/skills/choosing-models/references/measure.md` (to be created) |
| Retired in phase 2: score rubric (`scoring-rubric.md`, line 1 at `1be3d81`) and thresholds; what they were | `plugins/humblepowers/skills/choosing-models/references/2026-12-25-calibration-history.md` |
| Kept until phase 5, then retired: the in-skill table | `plugins/humblepowers/skills/choosing-models/models.toml` |
| Emission to a series file | `plugins/humblepowers/skills/choosing-models/scripts/emit_lineup.py` |
| Launch hook | `plugins/humblepowers/hooks/check_agent_launch.py` (to be created) |
| Hook registration | `plugins/humblepowers/hooks/hooks.json` |
| The test that pins which hooks are registered | `plugins/humblepowers/hooks/test_hooks_registration.py` |
| Release notes | `plugins/humblepowers/CHANGELOG.md` |
| review-panel: reviewer routes | `plugins/session-workflow/skills/review-panel/SKILL.md` |
| Retired in phase 5: the refresh skill | `plugins/humblepowers/skills/refresh-models/SKILL.md` |

In other repositories:

- Home of the route registry (the registry repository's ADR). The registry repository: a record in `decisions/` (to be created)
- Registry: catalog layer. The registry repository: `routes/catalog.toml` (to be created)
- Registry: reach layer, one file per environment. The registry repository: `routes/reach/personal.toml` (to be created)
- Registry: evidence layer. The registry repository: `routes/evidence/README.md` (to be created)
- Registry: policy and default admissions. The registry repository: `routes/policy.toml` (to be created)
- Renderer, lint, harvest, coverage, catalog refresh. The registry repository: `ops/routes.py` (to be created)
- Renderer and lint tests. The registry repository: `tests/test_routes.py` (to be created)
- Harvested outcomes. The registry repository: `routes/outcomes/README.md` (to be created)
- Measured cost per route, computed from the harvest. The registry repository: `routes/evidence/measured-costs.toml` (to be created)
- Selection of qualification tasks. The registry repository: `ops/qualification_tasks.py` (to be created)
- Qualification series folder (tasks, held-out tests, frozen plans). `series.toml` of that folder, out of tree (to be created)
- fathom: a route as an arm. fathom, read at c8c8462: src/fathom/adapters/claude_cli.py
- fathom: remote provider behind a ceiling. fathom, read at c8c8462: src/fathom/adapters/opencode_cli.py
- fathom: decision record for the remote provider. fathom: docs/adr/0011-remote-provider-behind-a-spend-ceiling.md (to be created)
- fathom: tiers from the routes file. fathom, read at c8c8462: src/fathom/calibration.py
- convoy: lineup resolution. convoy, read at 93aa9df: src/convoy/core/governance.py
- keel: series skeleton. keel, read at 0e4339c: src/keel/templates/series-toml-skeleton.md
- toolframe: launcher model and prices. toolframe, read at b573b28: toolframe/launcher/policy.py

## The design in one page

Four parts.

1. **The measure of the task.** Whoever writes the brief fills five fields: role, class, effort intent,
   cost of error (reversible, public) and judge. The request adds the caller's context: harnesses accepted,
   environment, what data the run can read, families excluded or avoided, whether the subscription has
   headroom, a money ceiling, and a reference to the task.
2. **The route registry**, in the registry repository, in three layers kept apart: the catalog (what exists), the reach
   (what this machine and account can call) and the evidence (what was tested). Policy admits a route to a
   role group and a class, on one of three bases: an operating default, a smoke test, or a qualification.
   The registry repository renders one self-sufficient routes file per machine.
3. **The command**, `model-routes`, a single Python file that reads a request and the routes file and
   writes an ordered list of candidate routes, each with its escalation, plus warnings and, when the list is
   empty, one reason from a closed list. It calls no model and uses no network.
4. **The qualification test**: code change under an independent gate, classes enumerated and bounded,
   twenty tasks per class, pass at 18 of 20.

A **route** is the whole path: harness, provider (who is called), endpoint (who serves), the model
identifier, and the native effort value. Its identifier is `harness/provider/model@effort`, with `~endpoint`
appended when the provider can serve the model from more than one endpoint. A route carries three names
for its model: `model`, the identifier a configuration file or an API call takes; `launch_model`, the value
the harness's agent-launch surface takes (on Claude Code the family alias, such as `sonnet`; equal to
`model` wherever the catalog records no other value); and `model_key`, which names the trained model whatever the path, so that an escalation can
avoid the model that just failed.

Roles and role groups:

| Role | Role group | Class comes from |
|---|---|---|
| `implement`, `fix`, `mechanical` | `code_change` | the two questions; `fix` never below `bounded` |
| `review` | `review` | the cost of error of the work reviewed: `open` when it is public or irreversible, `bounded` otherwise |
| `explore` | `explore` | the two questions, never below the configured floor (default `bounded`) |
| `plan` | `plan` | the two questions |
| `write_public` | `write_public` | the two questions, never below `bounded` |

The two class questions, in this order (review item 1 swapped them; the check of 2026-12-25 ran them in
this order):

1. Does the brief leave open a decision of design or of domain that the agent has to take? Then the class
   is `open`. A brief that asks the agent for proposals the owner will decide on leaves the decision with
   the owner; it is `open` only when the agent's own choice is what ships.
2. Otherwise, does the brief list what to change and where, item by item? Then it is `enumerated`.
3. Otherwise it is `bounded`: the goal and the limits are given and the path is not.

A brief that only points at another file (a task prompt, a plan) is classified from that file: five of the
112 audited briefs could not be classified from their own text for that reason.

The judge field has three values:

| Value | Meaning |
|---|---|
| `independent_gate` | checks the implementer did not write and cannot edit, run by something other than the implementer, that cover the task's dominant failure classes. A lint, type and test run over tests the implementer wrote does not qualify by that alone; a convention the brief states in prose and no check reads is not covered |
| `agent_review` | another agent or a person reads the result before it is used |
| `none` | nothing judges the result before it is used |

## Contracts

The schemas below are the contract. They are JSON Schema draft 2020-12. §4 lands them as one file and tests
them; the fences here are what `check_appendix_c.py` (2026-12-25, out of tree) reads for the cross-check with
appendix C of the design document.

```json schema
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "model-routes.request/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["measure", "context"],
  "properties": {
    "schema": {"const": "model-routes.request/1"},
    "measure": {
      "type": "object",
      "additionalProperties": false,
      "required": ["role", "class", "effort", "reversible", "public", "judge", "attempt"],
      "properties": {
        "role": {"enum": ["implement", "fix", "mechanical", "review", "explore", "plan", "write_public"]},
        "class": {"enum": ["enumerated", "bounded", "open"]},
        "answers": {
          "type": "object",
          "additionalProperties": false,
          "required": ["open_decision", "itemised"],
          "properties": {"open_decision": {"type": "boolean"}, "itemised": {"type": "boolean"}}
        },
        "effort": {"enum": ["economy", "standard", "careful"]},
        "reversible": {"type": "boolean"},
        "public": {"type": "boolean"},
        "judge": {"enum": ["independent_gate", "agent_review", "none"]},
        "attempt": {"enum": ["first", "repair", "escalation"]},
        "failed_route": {"type": "string"},
        "failed_class": {"enum": ["enumerated", "bounded", "open"]},
        "failed_model_key": {"type": "string"},
        "second_reader": {"type": "boolean"}
      },
      "if": {"properties": {"attempt": {"const": "escalation"}}, "required": ["attempt"]},
      "then": {"required": ["failed_route", "failed_class"]}
    },
    "context": {
      "type": "object",
      "additionalProperties": false,
      "required": ["environment", "harnesses"],
      "properties": {
        "environment": {"type": "string", "minLength": 1},
        "harnesses": {"type": "array", "minItems": 1, "items": {"type": "string"}},
        "launch": {"enum": ["subagent", "main_session"]},
        "data": {"enum": ["public", "private"]},
        "exclude_families": {"type": "array", "items": {"type": "string"}},
        "avoid_families": {"type": "array", "items": {"type": "string"}},
        "subscription_headroom": {"type": "boolean"},
        "max_usd": {"type": "number", "minimum": 0},
        "spent_usd": {"type": "number", "minimum": 0},
        "spent_today_usd": {"type": "number", "minimum": 0},
        "task_ref": {"type": "string", "pattern": "^[A-Za-z0-9._:/#-]{1,80}$"}
      }
    }
  }
}
```

```json schema
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "model-routes.response/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema", "resolved_at", "request", "candidates", "waiting", "effective_class",
               "class_basis", "excluded", "warnings", "empty_reason", "provenance", "prediction_id"],
  "properties": {
    "schema": {"const": "model-routes.response/1"},
    "resolved_at": {"type": "string", "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$"},
    "request": {"type": "object"},
    "candidates": {"type": "array", "items": {"$ref": "#/$defs/candidate"}},
    "waiting": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["route", "reason"],
        "properties": {"route": {"type": "string"}, "reason": {"enum": ["subscription_exhausted"]}}
      }
    },
    "effective_class": {"enum": ["enumerated", "bounded", "open", null]},
    "class_basis": {"enum": ["measure", "review_stakes", "floor", "escalation", null]},
    "excluded": {
      "type": "object",
      "additionalProperties": false,
      "required": ["reach", "expired", "stale", "data", "role_class", "effort", "families", "ceiling"],
      "properties": {
        "reach": {"type": "integer", "minimum": 0},
        "expired": {"type": "integer", "minimum": 0},
        "stale": {"type": "integer", "minimum": 0},
        "data": {"type": "integer", "minimum": 0},
        "role_class": {"type": "integer", "minimum": 0},
        "effort": {"type": "integer", "minimum": 0},
        "families": {"type": "integer", "minimum": 0},
        "ceiling": {"type": "integer", "minimum": 0}
      }
    },
    "warnings": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["code"],
        "properties": {
          "code": {"enum": ["data_assumed_private", "no_judge", "registry_stale", "cost_unknown",
                            "effort_substituted", "headroom_assumed", "daily_spend_unknown",
                            "factory_table", "class_raised", "subscription_waiting",
                            "defaults_review_due", "failed_route_unknown"]},
          "detail": {"type": "object"}
        }
      }
    },
    "empty_reason": {"enum": [null, "no_route_in_reach", "no_route_for_data", "no_route_for_role_class",
                              "no_route_for_effort", "only_excluded_families", "above_ceiling",
                              "incomplete_measure", "unknown_file_version", "invalid_file",
                              "subscription_exhausted", "registry_stale", "escalation_exhausted"]},
    "empty_detail": {"type": "object"},
    "provenance": {
      "type": "object",
      "additionalProperties": false,
      "required": ["registry", "source_commit", "rules", "file_schema", "policy_digest"],
      "properties": {
        "registry": {"type": ["string", "null"], "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$"},
        "source_commit": {"type": ["string", "null"]},
        "rules": {"type": "string"},
        "file_schema": {"type": ["string", "null"]},
        "policy_digest": {"type": "string"}
      }
    },
    "prediction_id": {"type": "string", "pattern": "^p-[0-9a-z-]{6,40}$"}
  },
  "$defs": {
    "candidate": {
      "type": "object",
      "additionalProperties": false,
      "required": ["route", "harness", "model", "launch_model", "model_key", "family", "effort", "status",
                   "basis", "class", "currency", "expected_cost_usd", "cost_basis", "first_attempt_only",
                   "reason", "escalation"],
      "properties": {
        "route": {"type": "string"},
        "harness": {"type": "string"},
        "provider": {"type": "string"},
        "endpoint": {"type": ["string", "null"]},
        "model": {"type": "string"},
        "launch_model": {"type": "string"},
        "model_key": {"type": "string"},
        "family": {"type": "string"},
        "effort": {"type": "string"},
        "status": {"enum": ["provisional", "inherited", "qualified"]},
        "basis": {"enum": ["operating_default", "smoke", "qualification"]},
        "class": {"enum": ["enumerated", "bounded", "open"]},
        "currency": {"enum": ["subscription", "usd"]},
        "expected_cost_usd": {"type": ["number", "null"]},
        "cost_basis": {"enum": ["measured", "unknown", "subscription"]},
        "first_attempt_only": {"type": "boolean"},
        "avoided": {"type": "boolean"},
        "second_reader": {"type": "boolean"},
        "reason": {"type": "string"},
        "escalation": {
          "type": "object",
          "additionalProperties": false,
          "required": ["route"],
          "properties": {
            "route": {"type": ["string", "null"]},
            "status": {"enum": ["inherited", "qualified"]},
            "class": {"enum": ["bounded", "open"]},
            "currency": {"enum": ["subscription", "usd"]},
            "empty_reason": {"enum": ["open_class", "already_escalated", "no_route_for_role_class",
                                      "no_route_for_effort", "only_excluded_families", "above_ceiling",
                                      "subscription_exhausted"]}
          }
        }
      }
    }
  }
}
```

```json schema
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "model-routes.file/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema", "registry", "source_commit", "environment", "rules", "policy", "routes"],
  "properties": {
    "schema": {"const": "model-routes.file/1"},
    "generated": {"const": true},
    "registry": {"type": "string", "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$"},
    "source_commit": {"type": "string"},
    "environment": {"type": "string"},
    "rules": {"type": "string"},
    "defaults_review_by": {"type": ["string", "null"], "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$"},
    "policy": {"$ref": "#/$defs/policy"},
    "routes": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["id", "harness", "provider", "endpoint", "model", "launch_model", "model_key",
                     "family", "effort", "intent", "currency", "data", "main_session_only", "reach",
                     "grants", "cost"],
        "properties": {
          "id": {"type": "string"},
          "harness": {"type": "string"},
          "provider": {"type": "string"},
          "endpoint": {"type": ["string", "null"]},
          "model": {"type": "string"},
          "launch_model": {"type": "string"},
          "model_key": {"type": "string"},
          "family": {"type": "string"},
          "effort": {"type": "string"},
          "intent": {"enum": ["economy", "standard", "careful"]},
          "currency": {"enum": ["subscription", "usd"]},
          "data": {"type": "array", "items": {"enum": ["public", "private"]}},
          "main_session_only": {"type": "boolean"},
          "reach": {
            "type": "object",
            "additionalProperties": false,
            "required": ["status", "checked", "expires"],
            "properties": {
              "status": {"enum": ["reachable", "unreachable"]},
              "checked": {"type": "string", "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$"},
              "expires": {"type": ["string", "null"], "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$"}
            }
          },
          "grants": {
            "type": "array",
            "items": {
              "type": "object",
              "additionalProperties": false,
              "required": ["roles", "class", "status", "basis", "expires"],
              "properties": {
                "roles": {"enum": ["*", "code_change", "review", "explore", "plan", "write_public"]},
                "class": {"enum": ["enumerated", "bounded", "open"]},
                "status": {"enum": ["candidate", "provisional", "inherited", "qualified", "failed", "retired"]},
                "basis": {"enum": ["operating_default", "smoke", "qualification", null]},
                "tasks": {"type": "integer", "minimum": 0},
                "passed": {"type": "integer", "minimum": 0},
                "record": {"type": "string"},
                "tested": {"type": "string", "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$"},
                "expires": {"type": ["string", "null"], "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$"}
              }
            }
          },
          "cost": {
            "type": "object",
            "additionalProperties": false,
            "required": ["list_usd_per_mtok", "measured"],
            "properties": {
              "list_usd_per_mtok": {
                "type": ["object", "null"],
                "additionalProperties": false,
                "required": ["input", "output", "as_of"],
                "properties": {"input": {"type": "number"}, "output": {"type": "number"}, "as_of": {"type": "string", "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$"}}
              },
              "measured": {
                "type": "array",
                "items": {
                  "type": "object",
                  "additionalProperties": false,
                  "required": ["role_group", "class", "usd_per_accepted_task", "accepted_tasks", "source"],
                  "properties": {
                    "role_group": {"enum": ["code_change", "review", "explore", "plan", "write_public"]},
                    "class": {"enum": ["enumerated", "bounded", "open"]},
                    "usd_per_accepted_task": {"type": "number", "minimum": 0},
                    "accepted_tasks": {"type": "integer", "minimum": 1},
                    "source": {"enum": ["production", "qualification"]}
                  }
                }
              }
            }
          }
        }
      }
    }
  },
  "$defs": {
    "class": {"enum": ["enumerated", "bounded", "open"]},
    "policy": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "ceilings": {
          "type": "object", "additionalProperties": false,
          "properties": {"per_task_usd": {"type": "number", "minimum": 0}, "per_day_usd": {"type": "number", "minimum": 0}}
        },
        "order": {
          "type": "object", "additionalProperties": false,
          "properties": {"subscription_first": {"type": "boolean"}, "unknown_cost": {"enum": ["warn", "exclude"]}}
        },
        "headroom": {
          "type": "object", "additionalProperties": false,
          "properties": {"assume_when_absent": {"type": "boolean"}}
        },
        "families": {
          "type": "object", "additionalProperties": false,
          "properties": {"exclude": {"type": "array", "items": {"type": "string"}}, "avoid": {"type": "array", "items": {"type": "string"}}}
        },
        "stale_file": {
          "type": "object", "additionalProperties": false,
          "properties": {"after_days": {"type": "integer", "minimum": 1}, "mode": {"enum": ["defaults_only", "warn", "refuse"]}}
        },
        "evidence": {
          "type": "object", "additionalProperties": false,
          "properties": {"validity_days": {"type": "integer", "minimum": 1}}
        },
        "defaults": {
          "type": "object", "additionalProperties": false,
          "properties": {"review_days": {"type": "integer", "minimum": 1}}
        },
        "qualification": {
          "type": "object", "additionalProperties": false,
          "properties": {"tasks_per_class": {"type": "integer", "minimum": 1}, "pass_min": {"type": "integer", "minimum": 0},
                         "floor": {"type": "number"}, "confidence": {"type": "number"}}
        },
        "gate_exception": {
          "type": "object", "additionalProperties": false,
          "properties": {"enabled": {"type": "boolean"}, "order": {"enum": ["after", "first"]}}
        },
        "escalation": {
          "type": "object", "additionalProperties": false,
          "properties": {"max": {"enum": [0, 1]}}
        },
        "effort": {
          "type": "object", "additionalProperties": false,
          "properties": {"fallback": {"enum": ["report", "nearest"]}}
        },
        "class_floor": {
          "type": "object", "additionalProperties": false,
          "properties": {"implement": {"$ref": "#/$defs/class"}, "fix": {"$ref": "#/$defs/class"},
                         "mechanical": {"$ref": "#/$defs/class"}, "review": {"$ref": "#/$defs/class"},
                         "explore": {"$ref": "#/$defs/class"}, "plan": {"$ref": "#/$defs/class"},
                         "write_public": {"$ref": "#/$defs/class"}, "repair": {"$ref": "#/$defs/class"}}
        },
        "review": {
          "type": "object", "additionalProperties": false,
          "properties": {"second_reader": {"enum": ["on_request", "never"]}}
        },
        "verify": {
          "type": "object", "additionalProperties": false,
          "properties": {"max_list_age_days": {"type": "integer", "minimum": 1}}
        },
        "hook": {
          "type": "object", "additionalProperties": false,
          "properties": {"mode": {"enum": ["off", "observe", "deny"]},
                         "exempt_agent_types": {"type": "array", "items": {"type": "string"}}}
        }
      }
    }
  }
}
```

```json schema
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "model-routes.outcome/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema", "kind", "prediction_id", "recorded_at", "environment"],
  "properties": {
    "schema": {"const": "model-routes.outcome/1"},
    "kind": {"enum": ["resolution", "outcome"]},
    "prediction_id": {"type": "string"},
    "recorded_at": {"type": "string", "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$"},
    "environment": {"type": "string"},
    "task_ref": {"type": ["string", "null"]},
    "request": {"type": "object"},
    "role_group": {"enum": ["code_change", "review", "explore", "plan", "write_public", null]},
    "effective_class": {"enum": ["enumerated", "bounded", "open", null]},
    "class_basis": {"enum": ["measure", "review_stakes", "floor", "escalation", null]},
    "candidates": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["route", "class", "basis", "first_attempt_only"],
        "properties": {
          "route": {"type": "string"},
          "class": {"enum": ["enumerated", "bounded", "open"]},
          "basis": {"enum": ["operating_default", "smoke", "qualification"]},
          "first_attempt_only": {"type": "boolean"}
        }
      }
    },
    "empty_reason": {"type": ["string", "null"]},
    "route_run": {"type": "string"},
    "model_served": {"type": ["string", "null"]},
    "effort_served": {"type": ["string", "null"]},
    "attempt": {"enum": ["first", "repair", "escalation"]},
    "gate": {
      "type": "object",
      "additionalProperties": false,
      "required": ["verdict", "failure_class"],
      "properties": {
        "verdict": {"enum": ["pass", "fail", "none"]},
        "failure_class": {"enum": [null, "content", "model_limit", "infrastructure"]}
      }
    },
    "repair_rounds": {"type": ["integer", "null"], "minimum": 0},
    "cost_usd": {"type": ["number", "null"], "minimum": 0},
    "tokens": {"type": ["object", "null"]},
    "duration_s": {"type": ["number", "null"], "minimum": 0},
    "caller": {
      "type": "object",
      "additionalProperties": false,
      "properties": {"tool": {"type": "string"}, "version": {"type": "string"}}
    }
  },
  "allOf": [
    {"if": {"properties": {"kind": {"const": "resolution"}}},
     "then": {"required": ["request", "role_group", "effective_class", "class_basis", "candidates", "empty_reason"]}},
    {"if": {"properties": {"kind": {"const": "outcome"}}},
     "then": {"required": ["route_run", "attempt", "gate"]}}
  ]
}
```

```json schema
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "model-routes.owner-wait/1",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema", "id", "kind", "raised_at", "subject", "status"],
  "properties": {
    "schema": {"const": "model-routes.owner-wait/1"},
    "id": {"type": "string"},
    "kind": {"enum": ["phase_stop", "pilot_result", "paid_round", "default_route_below_floor",
                      "open_class_failure", "routes_file_regeneration", "defaults_review",
                      "hook_activation", "harness_loss", "credential_path_review",
                      "data_policy_change", "ceiling_change", "governance_file_edit",
                      "policy_default", "qualification_choice"]},
    "raised_at": {"type": "string", "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$"},
    "subject": {"type": "string"},
    "detail": {"type": "string"},
    "status": {"enum": ["open", "answered"]},
    "answered_at": {"type": ["string", "null"], "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$"},
    "answer": {"type": ["string", "null"]}
  }
}
```

Examples. The first is appendix C's request, unchanged; it validates against the request schema as it is.

```json example request-appendix-c
{"measure": {"role": "implement", "class": "bounded", "effort": "standard",
             "reversible": true, "public": false, "judge": "independent_gate", "attempt": "first"},
 "context": {"environment": "personal", "harnesses": ["claude-code", "opencode"],
             "data": "public", "exclude_families": [], "avoid_families": [],
             "subscription_headroom": true, "max_usd": 5.0}}
```

The second is appendix C's response as the design document printed it. It does not validate against the
response schema; the differences are listed after the third example.

```json example response-appendix-c
{"candidates": [
   {"route": "claude-code/anthropic/claude-sonnet-5-6@high", "status": "inherited",
    "currency": "subscription", "reason": "inherited route for this class"},
   {"route": "opencode/openrouter/openai/gpt-6.2-sol@medium", "status": "qualified",
    "currency": "usd", "expected_cost_usd": 1.10,
    "reason": "qualified for code change, within the ceiling"}],
 "escalation": {"route": "claude-code/anthropic/claude-opus-5-6@high",
                "status": "inherited"},
 "warnings": [], "empty_reason": null,
 "provenance": {"registry": "2027-01-12", "bank_commit": "abc1234", "rules": "v1"},
 "prediction_id": "p-20270112-0042"}
```

The third is what the rules below give for the first example's request, against a routes file that holds
five routes, all of intent `standard`: Haiku 5.5, Sonnet 5.6 and Opus 5.6 on Claude Code, admitted by
operating default at `enumerated`, `bounded` and `open` for every role group; Fable 5.2, the same but
`main_session_only`; and one paid route qualified for `code_change` at `bounded` with a measured cost of
US$ 1.10 per accepted task. The paid route, its names, its cost and the hash values are invented, as in the
appendix. Sonnet comes first and Opus second, both fully admitted on the subscription; Haiku comes third,
admitted by the gate exception for the first attempt only; the paid route is last. The Fable route leaves
at the reach step, and the request gave no spend for the day while a money route is listed.

```json example response
{"schema": "model-routes.response/1",
 "resolved_at": "2027-01-12T14:03:00Z",
 "request": {"measure": {"role": "implement", "class": "bounded", "effort": "standard",
                         "reversible": true, "public": false, "judge": "independent_gate",
                         "attempt": "first"},
             "context": {"environment": "personal", "harnesses": ["claude-code", "opencode"],
                         "launch": "subagent", "data": "public", "exclude_families": [],
                         "avoid_families": [], "subscription_headroom": true, "max_usd": 5.0,
                         "spent_usd": 0}},
 "candidates": [
   {"route": "claude-code/anthropic/claude-sonnet-5-6@high", "harness": "claude-code",
    "provider": "anthropic", "endpoint": null, "model": "claude-sonnet-5-6", "launch_model": "sonnet",
    "model_key": "anthropic/claude-sonnet-5-6", "family": "anthropic", "effort": "high",
    "status": "inherited", "basis": "operating_default", "class": "bounded",
    "currency": "subscription", "expected_cost_usd": null, "cost_basis": "subscription",
    "first_attempt_only": false, "reason": "operating default at the class asked",
    "escalation": {"route": "claude-code/anthropic/claude-opus-5-6@high", "status": "inherited",
                   "class": "open", "currency": "subscription"}},
   {"route": "claude-code/anthropic/claude-opus-5-6@high", "harness": "claude-code",
    "provider": "anthropic", "endpoint": null, "model": "claude-opus-5-6", "launch_model": "opus",
    "model_key": "anthropic/claude-opus-5-6", "family": "anthropic", "effort": "high",
    "status": "inherited", "basis": "operating_default", "class": "open",
    "currency": "subscription", "expected_cost_usd": null, "cost_basis": "subscription",
    "first_attempt_only": false, "reason": "operating default above the class asked",
    "escalation": {"route": null, "empty_reason": "open_class"}},
   {"route": "claude-code/anthropic/claude-haiku-5-5@high", "harness": "claude-code",
    "provider": "anthropic", "endpoint": null, "model": "claude-haiku-5-5", "launch_model": "haiku",
    "model_key": "anthropic/claude-haiku-5-5", "family": "anthropic", "effort": "high",
    "status": "inherited", "basis": "operating_default", "class": "enumerated",
    "currency": "subscription", "expected_cost_usd": null, "cost_basis": "subscription",
    "first_attempt_only": true, "reason": "one class below, first attempt under an independent gate",
    "escalation": {"route": "claude-code/anthropic/claude-sonnet-5-6@high", "status": "inherited",
                   "class": "bounded", "currency": "subscription"}},
   {"route": "opencode/openrouter/openai/gpt-6.2-sol@medium", "harness": "opencode",
    "provider": "openrouter", "endpoint": "openai", "model": "openai/gpt-6.2-sol",
    "launch_model": "openai/gpt-6.2-sol", "model_key": "openai/gpt-6.2-sol",
    "family": "openai", "effort": "medium",
    "status": "qualified", "basis": "qualification", "class": "bounded",
    "currency": "usd", "expected_cost_usd": 1.10, "cost_basis": "measured",
    "first_attempt_only": false, "reason": "qualified for code change, within the ceiling",
    "escalation": {"route": "claude-code/anthropic/claude-opus-5-6@high", "status": "inherited",
                   "class": "open", "currency": "subscription"}}],
 "waiting": [],
 "effective_class": "bounded", "class_basis": "measure",
 "excluded": {"reach": 1, "expired": 0, "stale": 0, "data": 0, "role_class": 0, "effort": 0,
              "families": 0, "ceiling": 0},
 "warnings": [{"code": "daily_spend_unknown"}], "empty_reason": null,
 "provenance": {"registry": "2027-01-12", "source_commit": "abc1234", "rules": "v1",
                "file_schema": "model-routes.file/1", "policy_digest": "sha256:0f3a"},
 "prediction_id": "p-3f9c2a71d04e"}
```

Differences between appendix C's response and this contract, each with its cause:

| Difference | Cause |
|---|---|
| The top-level `escalation` is gone; each candidate carries its own `escalation` | review item 3: the escalation depends on which candidate failed |
| A candidate requires `basis` | review item 10: an operating default is told apart from evidence |
| A candidate requires `expected_cost_usd` (a number or null) and `cost_basis` | review item 5: without a measured cost the answer says the cost is unknown |
| A candidate requires `class` and `first_attempt_only` | review items 2 and 11: the class the route was admitted at, and whether the gate exception admitted it |
| A candidate requires `harness`, `model`, `launch_model`, `model_key`, `family`, `effort` | convoy's interface note asks for the parts of the route; Claude Code's launch surface takes an alias and not the identifier; `model_key` serves review item 3. Not a review item |
| The response requires `waiting` | review item 8 |
| The response requires `excluded` | review item 7 |
| The response requires `resolved_at` and `request` | review item 11: `verify` needs the age of a recorded list and the request it answered |
| The response requires `effective_class` and `class_basis` | the class the rules used can differ from the class asked (role review, floors). Not a review item |
| The response requires `schema` | a versioned contract (INV-6). Not a review item |
| `provenance.bank_commit` becomes `provenance.source_commit`; `file_schema` and `policy_digest` are added | the registry repository's rule that no tool depends on it at run time: a generated file and what reads it never name the registry repository; the policy in force is part of the provenance (INV-8). Not a review item |
| `warnings` holds objects with a `code`, not bare strings | a warning carries detail (the effort substituted, the age of the file). The appendix's empty list validates either way. Not a review item |
| The example's list holds Opus and Haiku too, and one warning | the rules give them for that request: "at the class asked or above" admits Opus, and the gate exception admits Haiku for the first attempt. The appendix example was illustrative |

The registry line of appendix C (a TOML `[[route]]` with one `[route.evidence]` table) maps to one route of
the file with one grant; `status`, `roles`, `class`, `tasks`, `passed`, `record`, `tested`, `expires` keep
their names, and `basis` is new (review item 10).

## The rules of `resolve`

The command applies the steps below in order. Every date is compared as a UTC day. The clock is the
system's, or the value of `--now`, which the tests always pass. A route that a step removes is counted in
`excluded` under that step's counter, and the empty reason is that of the first step after which no route
is left.

| Step | Counter | Empty reason when the step leaves no route |
|---|---|---|
| 0. Request, policy and file | none | `incomplete_measure`; `unknown_file_version`; `invalid_file` |
| 1. Reach | `reach` | `no_route_in_reach` |
| 2. Grants in force | `expired`, `stale` | `registry_stale` when `stale` is above zero, or when the file is stale and the mode is `refuse`; otherwise `no_route_for_role_class` with `empty_detail.cause` `all_grants_expired` |
| 3. Data | `data` | `no_route_for_data` |
| 4. Role and class | `role_class` | `no_route_for_role_class`; for an escalation request whose failed class is `open`, `escalation_exhausted` |
| 5. Effort | `effort` | `no_route_for_effort` |
| 6. Families | `families` | `only_excluded_families` |
| 7. Money and order | `ceiling` | `subscription_exhausted` when a route was moved to `waiting`; otherwise `above_ceiling` |

0. **Request, policy and file.** A request that does not validate gives `incomplete_measure` with the
   validation message in `empty_detail`. When `answers` is present it must agree with `class` (open decision
   gives `open`; otherwise itemised gives `enumerated`; otherwise `bounded`), or the request is incomplete.
   A routes file of an unknown `schema` gives `unknown_file_version`; a routes file or a policy file that
   fails its schema, an unknown policy key included, gives `invalid_file` with `empty_detail.file` naming
   which. With no routes file the command uses the factory table of §5 and warns `factory_table`; the
   factory table matches any environment and is never stale. The **canonical request** is the request
   with the schema's defaults filled (`launch` `subagent`, the two family lists empty, `spent_usd` zero),
   other absent fields left absent, written as JSON with sorted keys and no insignificant whitespace; the
   response echoes it as `request`.
1. **Reach.** Routes of the request's environment, on a harness the caller accepts, with `reach.status`
   `reachable` and `reach.expires` null or not yet passed. A route marked `main_session_only` stays only
   when `launch` is `main_session`.
2. **Grants in force.** A grant whose status is `candidate`, `failed` or `retired` admits nothing. A grant
   past its own `expires` is dropped, in every mode and for every family; a route left with no grant by
   that alone is counted under `expired`. A grant on the basis `operating_default` has `expires` null: a
   default never lapses by date, so that an old file does not stop delegation; when the file's
   `defaults_review_by` has passed, the warning `defaults_review_due` is set. The file is stale when its
   `registry` date is more than `stale_file.after_days` old, and then `stale_file.mode` decides (review
   item 9): `defaults_only` drops every grant whose basis is not `operating_default`, whatever its family,
   counts a route left with none under `stale`, and warns `registry_stale`; `warn` drops nothing and warns;
   `refuse` stops here with an empty list and `registry_stale` as the empty reason, counts every route that
   reached this step under `stale`, and sets no warning, since the reason says it. A file that is not stale
   is treated the same in the three modes.
3. **Data.** `context.data` describes what the run can read: the brief, its attachments, every file of the
   checkout it works in (untracked files and history included) and what its tools reach. It is `public`
   only when all of that is public (review item 4). Without the field the command takes `private` and warns
   `data_assumed_private`; that default is fixed. Only routes whose `data` list holds the value stay.
4. **Role and class.**
   - *Effective class.* For role `review` it starts as `open` when the measure says public or not
     reversible and `bounded` otherwise (`class_basis` `review_stakes`); for the other roles it starts as
     the measure's class (`class_basis` `measure`). It is then raised to the floor that applies:
     `class_floor` for the role, and `class_floor.repair` when `attempt` is `repair` or `escalation`. When a
     floor changed it, `class_basis` is `floor` and the warning `class_raised` is set. For an escalation
     request it is also raised to one class above `failed_class`, and when that changed it `class_basis` is
     `escalation`; when `failed_class` is `open` nothing is above it and the reason is
     `escalation_exhausted`. The effective class depends on the request and the policy alone, so it is
     computed and returned for every request that passed step 0, also when the list emptied at steps 1 to 3.
   - *Full admission.* A route stays when it has a grant in force for the request's role group, or for
     `*`, whose status is `inherited` or `qualified` and whose class is the effective class or above.
   - *The gate exception.* When `gate_exception.enabled` holds, the judge is `independent_gate`, the measure
     says reversible, and the attempt is `first`, a route with no full admission also stays when it has a
     grant with status `provisional` at the effective class or above, or a grant with status `inherited` or
     `qualified` exactly one class below the effective class and not below the floor that applies. Its
     candidate carries `first_attempt_only: true`. With judge `none`, or an error that is not reversible,
     the exception does not apply; judge `none` also sets the warning `no_judge`. For role `review` a
     `provisional` grant never admits a route under this exception: it counts only under the second-reader
     rule below.
   - *Second reader.* When the measure has `second_reader: true`, the role is `review`, the attempt is
     `first` and `review.second_reader` is `on_request` (decision 12, option b), a route with no full admission also
     stays when it has a grant with status `provisional` for `review` or `*` at `bounded` or above. Its
     candidate carries `second_reader: true` and `first_attempt_only: true` and is listed after every other candidate; it is a second
     reading and never the only judge, which is the caller's duty to keep. In a repair or escalation
     request only full admissions count: neither the gate exception nor the second-reader rule applies, so
     an escalation route is always `inherited` or `qualified`.
   - *Which grant counts.* When several grants of one route admit it, the candidate takes its `class`,
     `status` and `basis` from the first of them in this order: a full admission before an exception; the
     exact role group before `*`; the lowest class; `qualified` before `inherited` before `provisional`.
   - For an escalation request, a route whose `model_key` equals the failed route's is removed here. The
     failed route's key is `failed_model_key` when given, otherwise the key of `failed_route` in the file;
     when neither is known the removal is skipped and the warning `failed_route_unknown` is set.
5. **Effort.** Only routes whose `intent` is the measure's effort stay (review item 7). When that would
   leave none, `effort.fallback` decides: `report` (the default) returns `no_route_for_effort` with the
   intents that did have routes in `empty_detail.available_intents`; `nearest` takes the routes of the
   nearest intent (standard before careful before economy) and warns `effort_substituted` with both values.
   The command never substitutes silently.
6. **Families.** Routes of a family in `exclude_families` (the request's, plus `families.exclude` of the
   policy) leave. Avoided families are not removed here. For both lists a family name is compared with no
   regard to letter case or to spaces at its ends. A name excluded that matches no family of the routes
   file changes nothing in the answer and gets one line on standard error, since it may be a typing error
   that lets a route through.
7. **Money and order.**
   - *Subscription.* When `subscription_headroom` is false, subscription routes move to `waiting`, and the
     warning `subscription_waiting` is set when candidates remain (review item 8: the command never returns
     the exhausted route as a candidate, and never returns nothing without saying why). Without the field
     the command applies `headroom.assume_when_absent` and, when a subscription route is listed, warns
     `headroom_assumed`. The command needs no unit for the subscription ceiling: the caller observes its
     own limit signal and reports a boolean.
   - *Money.* The ceiling left for the task is the lower of the request's `max_usd` and
     `ceilings.per_task_usd`, minus `spent_usd`, and it is also capped by `ceilings.per_day_usd` minus
     `spent_today_usd`. When `spent_today_usd` is absent and a money route is listed, zero is taken and the
     warning `daily_spend_unknown` is set. When the ceiling left is zero or below, every money route is
     counted under `ceiling`, whatever its cost basis: spending stops at the first ceiling reached. Otherwise
     a money route is compared with the ceiling only by its measured cost per accepted task; above it, the
     route is counted under `ceiling`. The measured cost of a route for a request is the entry of the
     route's `cost.measured` whose role group and class equal the request's role group and effective
     class; an entry for another role group or class is never used in its place. A money route with no
     such entry has `expected_cost_usd: null` and `cost_basis: unknown`, sets the warning `cost_unknown`, and is
     never compared with the ceiling by its list price, which is per million tokens (review item 5);
     `order.unknown_cost` set to `exclude` removes such routes and counts them under `ceiling`.
   - *Order.* The list is sorted by this key, each part ascending, so the order is total: (1) second-reader
     candidates after all the others, those of an avoided family included: being only a second reader is a
     limit on admission, and avoiding a family is a preference; (2) avoided: a
     family in `avoid_families` or `families.avoid` goes after the other families and its candidate carries
     `avoided: true` (review item 6: the preference applies after the admission rules, so an avoided family
     comes after the others even on the subscription); (3) currency: subscription first
     when `order.subscription_first` holds, money first otherwise; (4) when `gate_exception.order` is
     `after`, candidates with `first_attempt_only` after the fully admitted ones of the same currency; when
     it is `first`, this part is skipped; (5) the class of the grant that counts, lowest first; (6) cost:
     for money routes the measured cost, routes with no measured cost after those with one; then the list
     price of output tokens, a null price last; then the list price of input tokens; (7) the route
     identifier, compared by code point.

**Escalation** (review item 3). Each candidate's `escalation` is the first candidate of resolving the same
request again with `attempt: "escalation"`, `failed_route` and `failed_class` set from that candidate, and
its `model_key` as `failed_model_key`. Every step above runs again (reach, grants, data, effort, families,
and the ceiling left); step 4 raises the class to one above the failed class and removes the failed
model, so the class above is never the model that just failed on another path. The response's `warnings`,
`excluded`, `effective_class` and `class_basis` describe the request as sent; the inner runs that compute
the escalations add nothing to them. A caller that sends an
escalation request of its own goes through the same steps and gets the same route, given the same file,
policy and spend. When the re-resolve leaves no route, `escalation.route` is null and
`escalation.empty_reason` holds the reason, with `open_class` for a candidate admitted at `open`. A request
that already is an escalation gets no further one: its candidates carry `escalation.route: null` and
`empty_reason` `already_escalated`, as do all candidates when `escalation.max` is zero. The caller switches
to the escalation once, in a clean context, and only after a gate failure classified as content. After an
infrastructure failure (timeout, rate limit) the caller tries the next candidate of the same list.

**A request refused at step 0.** The response is still written, with exit 0: `candidates` and `waiting`
empty, `effective_class` and `class_basis` null, every counter of `excluded` zero, and `request` holding the
input as received. Its prediction id digests the input as received, written with sorted keys, in place of
the canonical request. The ledger holds no brief text, so the request in its resolution line keeps, at every
level, only the keys the request contract knows whose value is valid there; the id still digests the whole
input. That line has `role_group` null when the role is missing or
not in the list, `environment` equal to the request's when that is a string and to the empty string
otherwise, and `task_ref` equal to the request's when that is valid and null otherwise. When the file that failed is a policy file, the merged policy is the shipped defaults and
`policy_digest` is theirs. These are the only responses with a null class. Input that is not a JSON object writes no
response and no line (exit 2).

**Prediction id and task reference.** The prediction id is `p-` followed by the first twelve hexadecimal
characters of the SHA-256 of the canonical request, the file's `source_commit` and `registry`, the rules
version and the policy digest. It is a digest of the resolution: the same request against the same file
gives the same id on every system, and `resolved_at` is not part of it. Two tasks with the same measure
would share an id, so a caller that resolves more than one task passes `context.task_ref`, a short
reference of its own to the task, unique within the environment (a series name with its task number, a
repository with its branch name; a bare task number is not enough, since two series would share it), which
is part of the canonical request.
Outcomes are joined to a task by `task_ref` within an environment, and by the prediction id when no
reference was given.

**Exit codes.** For every subcommand, 2 when the command line is wrong and 1 on an internal error. `resolve`
exits 0 when a response was written (a list, or an empty list with its reason) and 2 when the input is not a
JSON object. `check` exits 0 on a valid routes file and 1 otherwise. `record` exits 0 when the line was
written, 2 on an input that makes no valid line, and 1 when the line could not be written. `spend` exits 0
with the sum, a missing ledger counting as an empty one, and 1 with no sum when the ledger is there and
cannot be read. `verify` exits 0 when every recorded candidate is still admitted, 1 when one is not or when
§7 names another problem, and 2 when it cannot read its input.

## Policy configuration

Every policy rule that the command or the hook reads is a value with a default. Later layers win, key by
key: the defaults shipped with the command; the
`policy` block of the routes file, rendered from the registry's `routes/policy.toml`; a machine-local
policy file; and the request, which may only tighten (lower `max_usd`, add excluded or avoided families,
report no headroom). Every key that the command or the hook reads can be set in either policy file, so an
install with no registry changes policy in the machine-local file alone; the keys that only the registry's
own scripts read (the last six rows) live in the registry's policy file, which has to state them, since the
command ships no default for them. A list in one layer replaces the list of the layer below it, and only the
request adds to one: whoever overrides `hook.exempt_agent_types` keeps `fork` in the new list, or a fork is
no longer exempt. The machine-local file, and the `[policy]` table of the registry's
`routes/policy.toml`, validate against the `policy` definition of
`model-routes.file/1`; an unknown key or a wrong type is refused (`invalid_file`), never ignored. The
default admissions and the `reviewed` date sit beside that table in the registry's file and are checked by
the registry's lint (§9), not by that definition. The
response's `policy_digest` identifies the merged policy.

| Key | Default | Reason for the default | Where it changes | Read by |
|---|---|---|---|---|
| `ceilings.per_task_usd` | 5.00 | the owner's answer to decision 13 | either policy file; a request may lower it | `resolve` |
| `ceilings.per_day_usd` | 20.00 | the owner's answer to decision 13 | either policy file | `resolve` |
| `order.subscription_first` | true | decision 13, option a | either policy file | `resolve` |
| `order.unknown_cost` | `warn` | a route with no measured cost is still usable under a runner's own hard cap; `exclude` suits an unattended run | either policy file | `resolve` |
| `headroom.assume_when_absent` | true | a caller that cannot see the limit still gets the subscription route, with a warning | either policy file | `resolve` |
| `families.exclude` | empty | no family is excluded by rule until the owner says so; convoy's judge rule passes its exclusion per request | either policy file; the request adds | `resolve` |
| `families.avoid` | empty | same | either policy file; the request adds | `resolve` |
| `stale_file.after_days` | 30 | the design document's value, accepted with decision 3 | either policy file | `resolve` |
| `stale_file.mode` | `warn` | the owner's answer of 2026-12-25 to hand-back question 4, which replaces the text accepted with decision 3 (`defaults_only`): a stale file warns and drops nothing, and each tested grant lapses by its own date, whatever its family (review item 9) | either policy file | `resolve` |
| `gate_exception.enabled` | true | today's oracle-coverage discount, kept as a rule | either policy file | `resolve` |
| `gate_exception.order` | `after` | appendix C lists the route admitted at the class first, and the class check of 2026-12-25 showed the questions lean to the lowest class; with `first`, every gated, reversible first attempt at `bounded` would go to the `enumerated` default route | either policy file | `resolve` |
| `escalation.max` | 1 | the design document: one switch, then back to the owner | either policy file | `resolve` |
| `effort.fallback` | `report` | the command never substitutes silently | either policy file | `resolve` |
| `class_floor.fix`, `class_floor.repair`, `class_floor.write_public` | `bounded` | today's floors for repair rounds and public text | either policy file | `resolve` |
| `class_floor.explore` | `bounded` | the check of 2026-12-25: all 21 launches that both readers put at the lowest route class were expected at the middle or top tier by the audit, and 16 of them were reading tasks; confirmed by the owner on 2026-12-25 (hand-back question 2) | either policy file | `resolve` |
| `class_floor.review`, `.implement`, `.mechanical`, `.plan` | unset | the accepted design takes the review class from the cost of error; setting `class_floor.review` to `open` restores today's rule that a verifier is always on the top class; on 2026-12-25 the owner kept the accepted design, to be looked at again at the first stop (hand-back question 3) | either policy file | `resolve` |
| `review.second_reader` | `on_request` | decision 12, option b | either policy file | `resolve` |
| `verify.max_list_age_days` | 14 | a recorded candidate list older than this is refused by `verify`; no measurement behind the value | either policy file | `verify` (§7) |
| `hook.mode` | `observe` | the plugin is public: a copy that updates must not start refusing launches by itself; `deny` is set by the owner of the machine | either policy file; the owner's `deny` goes in the machine-local one | the hook (§14) |
| `hook.exempt_agent_types` | `fork` | a fork inherits the session's model and ignores an override | either policy file | the hook (§14) |
| `evidence.validity_days` | 90 | the design document's proposal; no measurement behind it | registry policy file | the renderer (§11), which writes each tested grant's `expires` |
| `defaults.review_days` | 90 | today's table is reviewed on that interval (`plugins/humblepowers/skills/choosing-models/models.toml`, line 19 at `1be3d81`: `review_by = "2027-01-08"`) | registry policy file | the renderer (§11), which writes `defaults_review_by` |
| `qualification.tasks_per_class` | 20 | decision 6, option a | registry policy file; a change is a new frozen plan | the frozen plan (§20) |
| `qualification.pass_min` | 18 | decision 6: the one-sided 95 percent Clopper-Pearson lower bound at 18 of 20 is 0.717 | registry policy file; a change is a new frozen plan | the frozen plan (§20) |
| `qualification.floor` | 0.70 | decision 6 | registry policy file | the frozen plan (§20) |
| `qualification.confidence` | 0.95 | decision 6 | registry policy file | the frozen plan (§20) |

Fixed, not configuration: the schemas and their versions, the closed lists of warnings and empty reasons,
the order of the steps, the default of `private` for missing data, the route identifier grammar and the
exit codes.

Files and where they are found, the same on every system:

| File | Resolution order |
|---|---|
| routes file | `MODEL_ROUTES_FILE`; `$XDG_CONFIG_HOME/model-routes/routes.json`; `~/.config/model-routes/routes.json` |
| machine-local policy | `MODEL_ROUTES_POLICY`; `$XDG_CONFIG_HOME/model-routes/policy.toml`; `~/.config/model-routes/policy.toml` |
| state (outcome ledger, owner-wait records, the hook's log) | `MODEL_ROUTES_STATE`; `$XDG_STATE_HOME/model-routes/`; `~/.local/state/model-routes/` |

`~` is the home directory as `pathlib.Path.home()` gives it. No path uses a Windows-only location.

The first location that is set wins, and a file that is absent there is an absent file: nothing falls through
to the next location. When a variable names an absent file, the command goes on as with no file (the factory
table, or no machine-local policy) and says so on standard error, while the hook counts the file as
unreadable: a launch that needs a key from it is only observed, with a note in the log (§14). For the
command, a state folder whose path is not absolute counts as no state folder, as when no home folder is
known: `resolve` answers and warns, `record` exits 1, and `spend` warns every time and gives a sum of zero.

## How it is checked on Linux and on Windows

No Linux machine is at hand, so no check is planned on one outside CI.

- **The command.** It is one Python file with no dependency outside the standard library (Python 3.11 or
  later, for `tomllib`), so its validation of requests, files and policy is its own code; §5 holds that
  code to the JSON Schemas with a shared corpus. It reads and writes UTF-8 without a byte-order mark,
  writes LF line ends and sorted keys, takes input from standard input or a file, never starts a shell, and
  builds every path with `pathlib`. Its tests run on `ubuntu-latest` and on `windows-latest` in CI (§8). The
  tests that carry the claim: golden responses compared as bytes on both systems, with `--now` fixed (the
  text of `empty_detail.message` stays out of that claim, since for a refused file it carries the words of
  the Python in use); the
  path resolution table, with the environment variables set and unset; a request file with non-ASCII text;
  a home directory with a space in it.
- **The generated file.** The registry repository's renderer writes it with sorted keys, LF and UTF-8, holds no clock
  value, and its `--check` compares bytes; the registry repository's CI runs on both systems already. The same registry at
  the same commit must give the same bytes on both (§11).
- **The hook.** A unit test feeds it recorded launch payloads on both systems. A run inside a real harness
  happens only in a test house, on a stub model, with a marker on disk as the proof (the registry repository's rule on mechanisms); §14
  names that run. Phase 1 runs no harness.
- **What stays unchecked:** a run on a Linux machine outside CI, and any environment other than the
  example's. The reach layer says so per environment.

## Recording outcomes, and how they return to the registry repository

The work-register review of 2026-12-25 found that the design did not say where the caller records each
run's result, how it returns to the registry repository, or what waits for the owner. The answer:

- **Where.** `resolve` appends a `resolution` line and `record` appends an `outcome` line to
  `outcomes/YYYY-MM.jsonl` under the state directory. Both follow `model-routes.outcome/1`. The ledger is
  append-only, local, and holds no brief text: a refused request is written without what the contract does
  not know. A failed write is a warning on standard error: it never
  changes the answer of `resolve`, which `--no-record` keeps from writing at all, and it makes `record` exit 1.
- **What the caller records.** With the prediction id and the task reference: the route that ran, the model
  and effort the service confirmed, the attempt kind, the gate verdict and failure class, repair rounds,
  cost, tokens and duration. A stop at a turn, token or time limit that the model caused is `model_limit`
  and counts as a failure; only `infrastructure` is retried (review item 13).
- **How it returns.** The registry repository collects it; the tools never write to the registry repository (its rule that no tool depends on it at run time; its feedback
  archive, collected afterwards, works the same way). `ops/routes.py harvest` copies new lines from a state directory
  into `routes/outcomes/` of the registry repository, and from a convoy run directory when the convoy events carry the
  prediction id. `harvest` then computes the measured cost of each money route, per role group and class
  (the effective class of the attempt's resolution): the cost of every attempt that ran on the route,
  divided by the tasks (joined by `task_ref`) whose accepted attempt ran on that route. A task is accepted
  when its last outcome line has `gate.verdict` `pass`, and that line's route is the one it was accepted
  on. An attempt on one route of a task accepted on another adds its cost to the first route and nothing
  to the first route's accepted tasks; the task counts as accepted on the second route alone. A task
  whose last outcome line has verdict `none` was not judged: it is left out of every row, cost and count,
  and counted in the harvest's log. Only
  outcome lines with a `cost_usd` enter: a task with an attempt on the route whose cost was not recorded is
  left out of that route's row and counted in the harvest's log, so a subscription route, whose lines carry
  no cost, has no row. It
  writes to `routes/evidence/measured-costs.toml` one row per route, role group and class with at least
  one accepted task (the cost rounded to the cent, and the accepted tasks), and no date; the file is
  rewritten only when a row changes. That file is what the renderer
  reads; the next render puts each row in the route's `cost.measured` with source `production`. A
  qualification record (§27) carries the same two figures for its route, role group and class, and the
  renderer writes them with source `qualification`, from the latest qualification record of that route,
  role group and class; when a production row and a qualification figure both exist for one route, role
  group and class, the one with more accepted tasks is rendered, and production wins a tie. The gate pass rate is computed
  by `coverage` from the harvested lines when asked and is written to no rendered input. The harvested
  lines themselves are not an input of the renderer.
  Production evidence triggers a new test and never qualifies a route by itself.
- **What waits for the owner.** A closed list of kinds, in `model-routes.owner-wait/1`, written to
  `owner-wait.jsonl` under the state directory by `record --owner-wait` and by the registry repository's script:

| Kind | Raised when |
|---|---|
| `phase_stop` | phase 2 ends (raised by §15); phase 4 ends (raised by §28) |
| `pilot_result` | the pilot of §26 ends or hits its ceiling; the record carries the measured cost, the projected cost of the round of §27 and a proposed ceiling for it, and the owner's answer fixes that ceiling |
| `paid_round` | the smoke calls of §26 need the owner's yes |
| `default_route_below_floor` | a route admitted by operating default scores below the floor at the baseline of §20 |
| `open_class_failure` | a candidate admitted at `open` fails its gate (there is no escalation above it) |
| `routes_file_regeneration` | the routes file is older than `stale_file.after_days` |
| `defaults_review` | the date of `defaults_review_by` has passed |
| `hook_activation` | the hook of §14 passed its end-to-end test and waits for the owner to set `hook.mode` to `deny` |
| `harness_loss` | a mechanism of this series does not run on a harness (the hook on opencode) and the loss is beyond the recorded list |
| `credential_path_review` | the review of §23 is ready for the owner's reading |
| `data_policy_change` | a task asks to send private code to a route outside the subscription |
| `ceiling_change` | a task asks for a ceiling above the policy's |
| `governance_file_edit` | a task needs a line changed in a file only the owner edits (the mirrors registry, settings) |
| `policy_default` | a default of the policy table is put to the owner (those named in the hand-back) |
| `qualification_choice` | a choice about the qualification test is the owner's: fewer than twenty tasks under the selection rule (§16), whether to build the enumerated set (§18), subscription terms that forbid the automated baseline (§20) |

  The file has a stable path and a format version so that the work register the owner is choosing can read
  it. This series builds no page.

**Routed launches over launches made** (review item 14). The hook checks that a launch names a model and an
effort, not that the command was consulted, and the command's own ledger cannot be the denominator. The
measure is taken afterwards from the session transcripts, which the registry repository already mines, and it asks nothing
of the agent. `ops/routes.py coverage` counts as the denominator every agent launch recorded there (an
`Agent` tool call, or an agent started by a workflow). A launch is routed when an earlier `resolve` call of
the same session returned a candidate whose `launch_model` or `model` equals the launch's model and whose
`effort` equals the launch's effort; each `resolve` call counts for one launch at most, the earliest
unmatched one. A session that resolves once and launches three agents on that pair has one routed launch
of three. The ledger is a cross-check only.

## Review items

The fourteen items of the design document's second review, each adopted or refused.

| Item | Disposition | Where |
|---|---|---|
| 1. The open-decision question comes first | adopted; swapped before the class check, which ran the swapped order | "The design in one page"; §12; `conferencia-das-classes.md` (2026-12-25, out of tree) |
| 2. Phase-2 acceptance is the right answer with the right refusals and negative cases | adopted | §6 |
| 3. Escalation reapplies reach, data, effort, exclusions and the ceiling left; the class above may be the model that failed | adopted | "The rules of `resolve`", Escalation; §5 |
| 4. The data rule classifies what the run sees | adopted | step 3; §5; §12 |
| 5. List price is per million tokens and the ceiling is per task; without a measured cost the answer says unknown | adopted | step 7; §5 |
| 6. The avoid preference applies after the order | adopted; a second reader still comes last, after an avoided family | step 7; §5 |
| 7. A route qualified at one effort when the request asks another | adopted; `effort.fallback`, default `report` | step 5; §5 |
| 8. No subscription headroom on plan, review or open requests | adopted; `waiting` and `subscription_exhausted` | step 7; §5 |
| 9. A stale file must not advantage Claude | adopted as configuration: a tested grant lapses by its own date for every family, a default never lapses, and `stale_file.mode` decides the rest; its default is `warn`, by the owner's answer of 2026-12-25 | step 2; policy table; §5 |
| 10. "Inherited" is an operating default, not evidence | adopted: reach, evidence and policy admission are separate in the registry repository, and every grant and candidate carries `basis` | contracts; §9; §11 |
| 11. Mixed form: check the registry date, the route status and the repair round at launch | adopted on this side (`verify`, `resolved_at`, the fields the list carries); the launch-side check is a request to the convoy session | §7; "Requests to other sessions" |
| 12. The stop after phase 4 also counts a foreign-family reviewer | adopted in part: the stop's report counts second-reader evidence from production; a dedicated review test would change decision 6 and spend money, and on 2026-12-25 the owner left that choice to the stop after phase 4 | §28; hand-back |
| 13. A model-caused limit is a failure; the plan declares the family-wise numbers; the five-task test is diagnostic; the Sonnet control is a whole-path comparison | adopted, all four | "Experiment design (Part B)"; §20; §27 |
| 14. How "routed launches over launches made" is measured | adopted: from transcripts, one launch per resolution, not from the command's own data | "Recording outcomes"; §10 |

## Requests to other sessions

Recorded here for the supervising session to pass on. This series edits nothing in convoy before phase 5
and nothing in toolframe before phase 5.

To the convoy session:

1. The series file's lineup, in the amended ADR-0010, carries per task the ordered candidates as the
   command returns them (route, harness, model, launch model, effort, family, status, class, currency,
   `first_attempt_only`, `second_reader`, per-candidate escalation), plus the response's `schema`, the
   resolution time, the provenance (the registry date and the rules version among it), the whole request (the
   measure and the context, which holds the task reference) and the prediction id. `verify` cannot resolve a
   list again from less, and §7 gives the form it reads.
2. At launch the runner refuses a list older than a number of days the series states, and drops a candidate
   that the attempt kind does not allow: a `first_attempt_only` candidate never runs a repair round.
3. A route retired or failed after authoring is not visible to the runner, which reads no registry (INV-4).
   The author runs `model_routes.py verify` on the series file before each run; the list age of item 2
   bounds what `verify` can miss.
4. Spawn and gate events carry the prediction id, the task reference, the candidate that ran and the
   attempt kind, so the registry repository's harvest can read a run directory.
5. The four convoy roles map to the measure as follows: implement is role `implement`; fix is role `fix`
   with attempt `repair`; writing the held-out tests is role `implement` with judge `none` and the
   implementer's family in `avoid_families`; the judge is role `review` with the implementer's family in
   `exclude_families` and `second_reader` set.
6. The unit of the subscription ceiling stays convoy's: the command takes a boolean. One money ceiling per
   currency, no conversion; convoy's per-series ceiling and this policy's per-task and per-day ceilings all
   apply, and spending stops at the first one reached. An exclusion by rule and a preference are two
   request fields, and a candidate moved by a preference is marked `avoided`.

To the session that ports the tools to opencode:

7. After the release of §15, replay the bridge list, since its rows carry the plugin version; until then
   the plugin's entries do not run on opencode.
8. Record in the bridge's parity record that the launch hook of §14 has no counterpart on opencode.

To the session that designs the work register:

9. The owner-wait file of this series (`model-routes.owner-wait/1`, a JSON-lines file at a stable path) is
   offered as one source for the page of what waits for the owner; if that design fixes another format,
   §7 follows it.

## Numbered sections

Phase 2 is §1 to §15; the first stop follows it. Phase 3 is §16 to §20. Phase 4 is §21 to §28; the second
stop follows it. Phase 5 is §29 to §35. A task is one section and one pull request. Before a phase that
follows a stop opens, its sections are read again against the repositories as they then are, and the
readiness check and a pre-mortem of the changed sections run again (Definition of Done).

### §1 The registry repository's ADR: the home of the route registry
Land the draft of the registry's decision record (2026-12-25, out of tree) as the next record in the
registry repository's `decisions/`, with the number re-checked against the registry repository's main at that time. It records that the
registry lives in the registry repository in three layers plus policy, that an operator script renders one routes file per
machine, that the file is the fourth artifact rendered into the data plane (it amends the count that
the precedent for a rendered user-level file last updated), and how two corollaries of the rule on run-time dependence, on telemetry mined afterwards and on who owns which facts, are read for it. **Acceptance criterion:**
the ADR is on the registry repository's main under the next free number, its Amends line names that precedent and the corollary on who owns
which facts, and the registry repository's own gate passes.

### §2 craft-collection ADR: model choice is a command over a routes file
Write `0016-model-choice-command-and-routes-file.md` in craft-collection's `docs/adr/` (number re-checked at
that time). It records INV-6, INV-8 and INV-9: the measure replaces the score; the command and its
contracts live beside the skill; schemas are versioned and closed lists are fixed; policy is configuration;
a qualification plan is frozen before it runs. It names no private repository: the registry is "the
registry repository". This is the first craft-collection task, and it carries the precondition of the
whole phase in that repository (section "Order and repositories"). **Acceptance criterion:** the ADR is
merged to the integration branch and names the three invariants with the checks that sections 4, 5 and 20
add.

### §3 Land this spec in craft-collection
Copy this spec to `docs/specs/` as `2026-12-25-model-choice.md` with its pre-mortem files, and run the
readiness check there. The landed copy differs from this draft in five ways and no other: the
prefix of the craft-collection clone drops; paths of the other tool repositories become prose citations with the
commit read; paths of the registry repository are written without any repository name ("the registry
repository: `routes/catalog.toml`"), because a tool repository must not name the registry repository (INV-1); and the
evidence files that stay in the series folder (the class check's record and report, the retained-rows map,
the two scripts under `ops/`) are cited by name and date as out-of-tree evidence, with no path anchor; and
a private name, or a name of the registry repository or of its tool, becomes a generic phrase on the same
line (this fifth kind was added on 2026-12-25: the series review found that without it the search below
cannot return nothing). In the concept map, the rows of other repositories become a list under the table,
because the readiness check reads each cell as a path of the checkout it runs in.
Before the push the copy is searched for the registry repository's names, for the owner's private project names and for
environment names other than the example's. The copy changes no rule and no schema. The saved pre-mortem
passes land beside it, since the certification names them, with two kinds of edit, each keeping the line
count: a path outside the repository is reduced to its file name, and a name is replaced as above; the same
search runs over them, and the hash warning that the
readiness check then prints for an edited pass is expected and quoted in the pull request. **Acceptance
criterion:** `keel check-ready docs/specs/2026-12-25-model-choice.md` exits 0 in the craft-collection
checkout, a diff against this draft shows only the five kinds of edit, and the search for the registry repository's
needles and the private names returns nothing in the spec and in the pre-mortem files.

### §4 Contracts
Add `model-routes.schemas.json` (the five schemas of "Contracts", each under its `$id`; the measure is part
of the request schema and the policy is a definition of the routes-file schema) and
`test_model_routes_contracts.py`. The test is a plain-python module that prints `ok:` like every test of
the repository. It validates the three examples of this spec, a valid and an invalid instance per schema,
and the listed differences from appendix C: the appendix request validates, and the appendix response fails
with exactly the listed set. It needs `jsonschema`: without the package it prints `skip:`, and with
`MODEL_ROUTES_REQUIRE_JSONSCHEMA=1` a missing package is a failure, which is how the job of §8 runs it.
**Acceptance criterion:** the contract test passes on both systems in the job of §8, and the schema file
holds the five `$id` values of this spec.

### §5 The command: `resolve` and `check`
Add `model_routes.py` with `resolve` and `check`, and `factory-routes.json`: the shipped policy defaults and
a factory table that holds Claude routes only, admitted by operating default, so that a plugin installed
with no registry still answers. The factory table names `claude-haiku-5-5` at class `enumerated`,
`claude-sonnet-5-6` at `bounded`, `claude-opus-5-6` at `open`, and `claude-fable-5-2` as
`main_session_only`, each with its launch alias; the last three identifiers are the ones missing today. The
native effort per intent follows today's effort defaults (standard is `high`), and each value is read
against the platform model reference on the day of the pull request. The same pull request updates the
identifier rows of `models.toml` and `test_shipped_lineup.py`, which pins them, and a test holds the rows
equal to the factory table's while both exist.
`test_model_routes_resolve.py` is a decision table: one case or more per step of the rules table, per
empty reason, per warning, per part of the order key, and per policy key that `resolve` reads; among them,
a request refused at step 0, a stale file under `refuse`, an escalation of a second-reader request, a
review request under an independent gate against a route whose only review grant is provisional (it is
not listed unless a second reader was asked), and a
money route of unknown cost when the day's ceiling is already spent. It also
runs a corpus of valid and invalid requests, files and policies through the command's own validation and,
where `jsonschema` is present, through the schemas, and fails when the two disagree. Four things a schema
cannot say are the command's own and stay outside that comparison: `answers` that contradict `class`, a
date that is no day of the calendar, a route or a measured cost given twice, and a grant that admits with
no basis. The first gives `incomplete_measure` and the other three `invalid_file`. The task adds the rows
of `red_proofs.json` for the new scripts. **Acceptance criterion:** every empty reason, every warning and
every policy key marked `resolve` in the policy table has a case that fails when its rule is removed; the
command's validation and the schemas agree on the whole corpus; and the four Claude identifiers match the
platform reference on the pull request's date.

### §6 Phase-2 acceptance: the audited launches and the negative cases
Add `audited-launches.jsonl`: the 112 audited launches, with no brief text and no project name. A row
carries an expected answer when both readers of the class check gave the same role and their answers
derive the same route class, which is the class after the role rules of "The design in one page"; that is
99 launches (`fixture_count.txt`, 2026-12-25, out of tree). The other 13 are rows
marked without an expected answer, with the reason (a reader could not classify, 7; the readers differ on
the role, 2; on the route class, 4). The request of a row is built from reader A's answers and from fixed
values for what they did not record: effort `standard`, judge `agent_review`, attempt `first`, reversible
true, and public false, except for role review, where public is the readers' answer to the third question
of the check (is the work reviewed public or irreversible). The
expected first candidate is not produced by the command: the effective class comes from the derivation
frozen with the class check (`analyze.py`, 2026-12-25, out of tree, commit `8bdb6a5`, plus the floor on `explore`), and
the route from a three-line table in the test (enumerated, bounded and open to the Haiku, Sonnet and Opus
routes of the factory table). Add the negative cases review item 2 names, each with its expected answer
written by hand from the rules table: a stale file under each `stale_file.mode`; an excluded family that
leaves no route; a measured cost above the ceiling; an unknown-cost route; no headroom on a plan request; a
caller that accepts only a harness with no route; an unknown file version. **Acceptance criterion:** the
fixture test passes, the rows with and without an expected answer count 99 and 13 by command, and a stub
that returns one fixed route fails it.

### §7 Outcome ledger, owner-wait records, `record`, `spend`, `verify`
Extend the command: `resolve` appends a resolution line; `record` appends an outcome line or, with
`--owner-wait`, an owner-wait record; `spend` sums the recorded cost of the current UTC day for
`spent_today_usd`, and gives in `outcomes_without_cost` how many outcome lines of that day state no cost,
with a line on standard error when one of them ran on a route the routes file gives in dollars; `verify`
reads a recorded response, or a series file in TOML that holds one or more, and
reports each candidate that the current routes file no longer admits for the recorded request, or admits
only for a first attempt or as a second reader when the list said otherwise, and a list
whose `resolved_at` is older than `verify.max_list_age_days` or more than one day in the future. In a series
file each response is one top-level `[[model_routes]]` table, whose key `response` holds the JSON response as
text. With no routes file `verify`
says on standard error that it compared with the factory table, and when the recorded response came from a
routes file that is a problem of its own; so is a routes file or a policy that cannot be used. It does not
check the recorded escalations: a caller resolves again before it escalates.
`record` fills in `schema`, `kind` and `recorded_at` of an outcome, and `schema`, `raised_at` and `status` of an
owner-wait record, and refuses an input that gives one of them. The names in a line (a route, a family, an
environment, a tool) are free text in the contracts, so whoever records keeps them to names. The command only
opens a matter for the owner and refuses a record that brings an answer: nothing here writes the owner's
answer, and where it is written is decided before the first stop (§15).
`test_model_routes_ledger.py` covers the
formats, the append-only behaviour, a read-only state directory, the join of a task's attempts by
`task_ref`, the line written for a request refused at step 0, and `verify` against a route retired after
authoring. **Acceptance criterion:** each ledger line validates against its schema, the line of a request
with no role included, a failed write leaves the answer unchanged, two tasks with the same
measure and different references get different prediction ids, `spend` counts an outcome with no cost, text
under a key the contract does not know is in no ledger line, and `verify` exits 1 on a retired route, on an
old list and on a list from a routes file that is gone.

### §8 Cross-system test job
Add to `ci.yml` a job that runs the tests of the skill's folder and of the plugin's hooks on
`ubuntu-latest` and `windows-latest`, by the two commands of "Gate commands" (the runner for the skill's
folder; each test file of the hooks folder directly, with the sentinel line required), with `jsonschema`
and `uv` installed (a hook test runs the registered command, which starts with `uv`, and in CI it fails
without it), `MODEL_ROUTES_REQUIRE_JSONSCHEMA=1` set, and the golden responses compared as bytes. The job must block a merge: it joins the `needs` of the `gate`
job, which sits in a block owned by `railform adopt`, so the task adds the job to the file and re-runs
`railform adopt`, which rebuilds `needs` from the jobs it finds, and never edits the block by hand. If
that does not put the job in `needs`, the task stops and reports it as a request to railform's owner; it
does not ship a job that blocks nothing. **Acceptance criterion:** the job is green on both systems, it is in the `needs` of
`gate` with `railform adopt --check` passing, and a golden file written with CRLF line ends makes it red.

### §9 The registry repository: the registry
Add the registry under `routes/`: `catalog.toml` (routes and what is known of each model: the three model
names, family, accepted efforts, the intent each effort stands for, whether the route is for the main
session only, list price with its date and source, retirement date), `reach/` with
`personal.toml` (which routes this environment calls, in which currency, with which data, with the status
`reachable` or `unreachable`, the date it was checked and the date that check expires, or none),
`evidence/`, described by `routes/evidence/README.md`, with one record per test, and `policy.toml` (the `[policy]` table, the default
admissions, which say which route is admitted to which role group and class as an operating default, and
`reviewed`, the date the owner last reviewed the registry; it carries `proposed`, a date, in its place until
the owner has both answered whether the policy values live there and reviewed the registry). The lint checks the `[policy]` table against
the `policy` definition of the vendored schema once §11 has vendored it, and the admissions and the date
by its own rules. Reach, evidence and admission are separate facts in separate
files (review item 10). A route may carry its own price, price date, price source and accepted efforts,
which prevail over those of its model, since one model can cost differently by another path; a price nobody
read is left out, and then renders as a null list price. When the routes of one model use more than one
provider or endpoint, the price is written on the routes and not on the model, so that a price nobody read
for one path never passes for the price of another. The policy keys that only the registry's scripts
read have no default elsewhere, so the lint requires them. The first content is the four Claude routes of §5 per intent.
`ops/routes.py` starts here with its `lint` subcommand, which checks the layers against each
other. **Acceptance criterion:** the lint passes on the registry and fails on a fixture with an admission
that names a route absent from the catalog.

### §10 The registry repository: harvest and coverage
Add `harvest` and `coverage` to `ops/routes.py`, and `routes/outcomes/`, whose format `routes/outcomes/README.md` states. `harvest` copies new ledger lines from a state directory, skipping lines already held, reads a
convoy run directory when its events carry a prediction id, and computes
`routes/evidence/measured-costs.toml` from all the lines held, by the rule of "Recording
outcomes": one row per route, role group and class with at least one accepted task and a recorded cost,
holding the cost per accepted task rounded to the cent and the accepted tasks, with no date; the file is
written only when a row differs. A task reference can name a repository and its branch, so `harvest` replaces
private names by the rule the registry repository applies to its other collections, and compares a line with
those already held in its replaced form. A name has one marker, the same at every harvest and different from
any other name's, so that two tasks never become one in the cost. The line of a request refused with no environment has nothing to
name the file it would go to, so `harvest` leaves it on the machine and says so. `coverage` computes routed launches over
launches made from a transcripts directory, as "Recording outcomes" defines it, and the gate pass rate per
route, role group and class from the harvested lines. **Acceptance criterion:**
harvesting the same directory twice adds nothing the second time and leaves the measured-costs file
byte-identical; a harvest of lines for subscription routes alone leaves it untouched; on a fixture of
three attempts of two tasks, one of them repaired on a second route, plus one task whose last verdict is
`none`, the cost per accepted task of each route matches a figure worked by hand and the unjudged task is
in no row; of two accepted tasks on branches of one name in two repositories with private names, no private
name is in any file of the registry, the measured cost counts two accepted tasks, and a second harvest adds no
line; the line of a request refused with no environment stays on the machine, and the harvest says so;
`coverage` reports one of three on a
fixture with one `resolve` call followed by three launches on the same model and effort, and one of one
when the launch names the alias and the response the identifier.

### §11 The registry repository: the renderer
Add `render` and `--check` to `ops/routes.py`, with `test_routes.py`. `render` writes the routes file for
one environment from its inputs, deriving each grant's status, with sorted keys, LF and UTF-8. Its inputs
are `catalog.toml`, the environment's reach file, the evidence folder (the test records and the
measured-costs file) and `policy.toml`; the harvested lines under `routes/outcomes/` are not an input.
The file holds no clock value: `registry` is the `reviewed` date of `policy.toml`, `source_commit` is the
last commit that touched an input, a tested grant's `expires` is its test date plus
`evidence.validity_days`, a default's `expires` is null, and `defaults_review_by` is the `reviewed` date
plus `defaults.review_days`. The script refuses to render while an input has uncommitted changes, and while the registry says `proposed`
in place of `reviewed`. The optional
`record` of a grant is not written: it is a path that the reader of the file cannot follow. `rules` is `v1`,
the version of the rules of `resolve` that the file is written for; the command reads it as text only, and the
version in a response and in its prediction id is its own.
A route of the catalog with no entry in the environment's reach file is not rendered.
Each grant comes from one fact of the registry, by this rule and no other. (1) A default admission of
`policy.toml` gives a grant `inherited`, basis `operating_default`, `expires` null. (2) A smoke record of
the evidence folder (kind `smoke`: the route, the date, the path of the smoke test's own record, and the
role groups and classes the route is a candidate for, as §27 fixes them) that passed
gives one grant `provisional`, basis `smoke`, per role group and class it names, expiring like a tested
grant, from the smoke record's date. (3) A qualification
record (kind `qualification`) gives a grant for its role group and class, basis `qualification`:
`qualified` when its passes reach the pass mark that the record itself carries, copied from its frozen
plan (18 of 20 by default; a plan frozen at another number of tasks under §16 states its own mark), and
`failed` otherwise; the renderer does not read `qualification.pass_min`. The latest record of a route,
role group and class is the one used, for the grant and for the cost. It replaces the provisional grant
of the same role group and class and no other: a route that failed its `code_change` tasks at a class
has no provisional `code_change` grant left there (an `inherited` grant, or a grant one class below under
the gate exception, still admits it by the rules of `resolve`), and keeps a provisional `review` grant, because decision 12,
option b, ties the second reader to the smoke test and says the qualification test does not cover that
role. (4) A route whose retirement date in the catalog is on or before the `reviewed` date has every
grant `retired`; the comparison uses no clock, and `--check` prints a note, changing no byte, when a
retirement date falls between `reviewed` and the day it runs. (5) A route with a reach entry and none of
these has one grant `candidate`, roles `*`, basis null and
`expires` null, with `enumerated` written as its class; it admits nothing and says only that the route
is known.
`--check` compares the file on disk with a fresh render, as bytes: a commit elsewhere in the registry repository, or a
harvest that changes no row of the measured-costs file, leaves it green; a change to an input (a catalog
refresh, a harvest that changes a measured cost) turns it red, which is the signal to regenerate. Each
row of the measured-costs file, and the cost figures of each qualification record, go to the route's
`cost.measured` by the rule of "Recording outcomes". A file goes stale when nobody has reviewed the registry for
`stale_file.after_days`: a catalog refresh or a harvest does not move `reviewed`, and a review that changes
nothing else still commits the new date, which is what clears it. The output validates against
`model-routes.file/1`, of which the registry repository keeps a vendored copy with the SHA-256 and the commit of the
craft-collection file beside it, compared whenever the copy is refreshed; the task adds `jsonschema` to
the registry repository's development dependencies, with the lock file. The task adds to `OPERATING.md` the ritual line
that runs `render --check`; when the file on disk is older than `stale_file.after_days`, or the date of
`defaults_review_by` has passed, `--check` writes the owner-wait record `routes_file_regeneration` or
`defaults_review`, once per file. The invariant is carried as in the registry's precedent for a rendered user-level file: before writing, the
script searches every value for the needles of the registry repository's configuration file and for the registry repository's absolute path, and stops
with exit 2 on a match; the registry repository's own gate does not read the folder the file lives in. The same change names the
routes file in the boundary note that the registry repository's render command writes, with its parity test. Writing the file on a
machine is the owner's act, or that of a session the owner names. **Acceptance criterion:** two renders of
one commit are identical bytes on both systems; `--check` stays green after a commit outside `routes/` and
after a harvest commit that adds lines for subscription routes only, and turns red after a change to
`catalog.toml` and after a harvest that changes a measured cost; a route with a production row of 30
accepted tasks and a qualification record of 18 renders the production figure; a fixture route with a
passed smoke record naming `code_change` at `bounded` and `review` at `bounded` renders those two
provisional grants, and the same route with a qualification record of 12 of 20 for `code_change` at
`bounded` renders one `failed` grant for `code_change` and keeps the provisional `review` grant; a record
of 14 passes in 14 tasks whose own mark is 14 renders `qualified`; a catalog route with no reach entry is
absent from the output, and one with a reach entry and nothing else renders one `candidate` grant; two
renders of one commit made on either side of a route's retirement date are identical bytes; a route whose
retirement date is on or before `reviewed` renders every grant `retired`, and one retired the day after
`reviewed` does not; `--check` on a file older than
`stale_file.after_days` writes one `routes_file_regeneration` record; a render 40 days after `reviewed`
with a harvest committed the same day still carries the old `registry` date; the output validates; with
`proposed` in `policy.toml` the script refuses and writes no file; the path of a test's record is nowhere in
the rendered file; and a test that plants a needle in a registry value sees exit 2 and no file written.

### §12 The reduced skill
Rewrite `SKILL.md` of `choosing-models` to the one-line shape of the registry repository's rule on mechanisms: fill the measure, run the
command, pass `launch_model` and effort from the first candidate to the launch surface, record the
outcome. A set of tasks is resolved before launching, with one call per task, each with its task
reference, unique within the environment; in a workflow the resolved routes enter as the script's argument. No agent is spent on
choosing. Add `measure.md` under `references/` with the two
questions in the swapped order, the role table, the effort intents, the data rule, and the three values
of the judge field as "The design in one page" defines them. Retire `scoring-rubric.md` and the
thresholds; keep the calibration history as a dated note. The tests that pin what is retired or rewritten
are removed or rewritten in the same task, by name: `test_scoring_rubric.py` (removed),
`test_stakes_exemption.py` (the skill's old text), and `test_meta_evidence.py`,
`test_effort_guidance.py` and `test_shipped_lineup.py` where they pin the parts of `models.toml` that
leave (the last one pins the calibration note, the thresholds and the typical costs beside the rows it
keeps pinning). `models.toml` keeps its
`[[models]]` rows and, in `[meta]`, `last_reviewed` and `review_by` until §34, because `emit_lineup.py`,
`lineup_check.py`, the refresh skill and `mirror_check.py` still read them, and their tests stay green;
the skill no longer routes by it. This section is where the eleven rows of the retained rewrite
series land or close (`serie-retida-mapa.md`, 2026-12-25, out of tree). The reference file on emission keeps each surface's tier
vocabulary until §34, for the formats `emit_lineup.py` still writes. **Acceptance criterion:** `SKILL.md`
and `references/measure.md` name no model identifier and no family alias, `scripts/run_tests.py` passes
with the five named tests removed or rewritten and `test_emit_lineup.py`, `test_lineup_check.py` and the
refresh skill's tests untouched, and the word budget gate passes.

### §13 Emission to a series file
Change `emit_lineup.py` to accept a response and write the governance values a series file takes today: one
`model` and one `effort` for the series or for one task of it, taken from the first candidate of the
response for the task's implementation; convoy uses the same model for every role of a task. Its existing
formats, which read `models.toml`, stay until §34. The ordered candidates of "Requests to other sessions"
are emitted once convoy amends ADR-0010, in §35. This task lands before §12. **Acceptance criterion:** the
block emitted for a fixture response is valid TOML whose keys all belong to the list of governance keys
convoy accepts, recorded in the test with the convoy commit it was read from.

### §14 The launch hook
Add `check_agent_launch.py` and register it in `hooks.json` as a `PreToolUse` entry for the `Agent` tool.
It reads `hook.mode`: `off` does nothing; `observe`, the default, appends a line to a log under the state
directory for a launch with no `model` or no `effort` and lets it run; `deny` refuses such a launch with a
JSON answer at exit 0 whose reason says what to add and how. Agent types in `hook.exempt_agent_types`
pass; an agent type whose own definition pins a model is listed there by the owner of the machine, since
the hook does not read agent definitions. The hook itself fails open: when it crashes or times out,
Claude Code lets the launch run, and that is recorded here as a limit that the coverage
measure of §10 would show. What starts it does not: `uv` exits 2 on an error of its own before Python
starts (measured with no Python of the version asked for, and with a configuration variable that names an
absent file), and Claude Code reads that code as a refusal, so on such a machine every `Agent` launch is
blocked in any mode until the error is repaired or the plugin is turned off. The README states this limit and the oldest `uv` that
knows the options used. A routes file or a policy that an environment variable names and that does not exist
counts as unreadable. The hook reads its two keys without `tomllib`, which the repository's hooks
avoid so that they import on older interpreters: the `policy` block of the routes file by `json`, and the
`[hook]` table of the machine-local policy file by a small line reader of its own that accepts the two
keys in their plain form; a value it cannot read counts as `observe` and is logged. The task updates
`test_hooks_registration.py`, which before the task pins that no `Agent` hook is registered
(`plugins/humblepowers/hooks/test_hooks_registration.py`, line 23 at `1be3d81`:
`test_no_subagent_stop_and_no_agent_pre_tool_use`) and that the only hook event is the prompt one
(line 31: `test_only_the_dispatch_router_remains`), the hook count in the root README, which
`scripts/test_release_docs_agree.py` holds equal to `hooks.json`, and the README's Hooks table, where
`scripts/check_gate_claims.py` requires one row per hook entry. Its changelog entry says how this hook differs from
the hint removed in 0.18.0: the trigger is an absent field, not a reading of the launch's text, and it
does not watch `Workflow`. On opencode the entry does not run; the task raises a `harness_loss`
owner-wait record, since the registry repository's rule on mechanisms sends a loss beyond its recorded list to the owner. An end-to-end run in
a test house, on a stub model, launches one agent with no effort under `observe` and one under `deny`,
with a marker file for each result. Setting `deny` on the owner's machine is the owner's act
(`hook_activation`). **Acceptance criterion:** the recorded payload tests pass on both systems; a launch
with both fields passes in every mode; the end-to-end record shows the launch logged under `observe` and
refused under `deny`; a machine-local file that sets `deny` is honoured; the hook's source parses as Python 3.8, the oldest that its
command line accepts, and imports only modules 3.8 has (a static check, which runs nothing on 3.8); and a
fresh install where `uv` can start Python changes no launch until
`hook.mode` is set.

### §15 Release and the opencode bridge list
Merge the integration branch to craft-collection's main as one humblepowers release holding §2 to §8 and
§12 to §14: the version, `CHANGELOG.md` with a migration note for sessions that score by the rubric, and
`AGENTS.md` regenerated. Until this task, the pull requests of phase 2 in craft-collection target the
integration branch and carry the commit trailer `Changelog: none (lands on the integration branch of the
model-choice series; released by its release task)`, written on one line, which is true there: no
installed copy reads that branch. Those trailers stay in the history the release brings to main, and
`check_release_discipline.py` returns 0 as soon as one commit in its range carries one, so that check
cannot judge the release; this task carries its own. The release pull request is opened from a branch
named `release/humblepowers-` followed by the version, cut from the rebased integration branch, as the
repository's release convention asks. Preconditions, read at that time and not assumed: the prepared releases of the opencode port are
on main (humblepowers 0.19.0, session-workflow 0.33.0 and engineering-discipline 0.7.0 were prepared and
unmerged on 2026-12-25, a relayed fact), the integration branch is rebased on them, and the session that
writes in craft-collection agrees on the day. After the release the bridge list of the opencode port is
replayed (request 7 of "Requests to other sessions"). **Acceptance criterion:** the release pull request
is green; a command shows that the version in the plugin's `plugin.json` is greater than main's and equal
to the top heading of `CHANGELOG.md`; the changelog names every behaviour change of sections 4 to 14; and
toolframe's bridge list on its main carries the new plugin version in every
humblepowers row. The task then raises `phase_stop` for the first stop, once it is decided where the
owner's answer to such a record is written (§7).

### §16 Selection of qualification tasks
Add `qualification_tasks.py` to the registry repository's `ops/`: a mechanical rule picks the most recent merged pull
requests of the owner's public repositories (decision 9, option a) that meet stated criteria (a gate that
fails on the base and passes on the merge, a diff within stated size limits, tests that check behaviour),
and writes each as a task in the qualification series folder, whose `series.toml` this task creates. The
class of each task comes from the two questions, answered before any model runs. Bounded tasks come first,
twenty of them, with the subscription limit spent measured (decision 7, option a). The class check found
few `bounded` briefs among the owner's own (11 and 9 of 112), so the rule may not yield twenty: the script
counts the candidates before the rule is frozen, and when fewer than twenty pass, the task stops and puts
the choice to the owner, as a `qualification_choice` record (widen the repositories, or freeze the plan at the number found, with the pass
mark recomputed for that number) and builds nothing further until the answer; the task stays open and then
writes the tasks under the answer, by the same rule. **Acceptance criterion:** the bounded tasks are
written, twenty of them or the number the owner's recorded answer fixed, each chosen by the rule with no
hand pick, and the script's log gives the candidates read and the reason each rejected one was dropped.

### §17 Validation of each task
Each task is validated before any paid call: it fails on the base commit, passes with the accepted change,
the tests that passed before still pass, and the held-out tests check the behaviour asked and not the shape
of the accepted solution. The held-out tests live in a reserved folder of the series that no agent under
test can read. **Acceptance criterion:** every task has a validation record with the three runs, and a task
that fails any of them is replaced by the next the rule gives.

### §18 The enumerated twenty
After the bounded baseline of §20 has run and its cost in subscription limit is measured, the owner is
asked, with that number and as a `qualification_choice` record, whether to build the enumerated set
(decision 7, option a). On a yes, the rule of
§16 selects twenty enumerated tasks and §17 validates them. When §20 closed without runs, the owner is
not asked and this task closes with it. **Acceptance criterion:** the owner's answer is
recorded; on a yes, twenty enumerated tasks exist with their validation records; on a no, the routes that
decision 10 lists for the enumerated class stay untested, and the stop's report says so; or §20 closed
without runs, which this task's record cites.

### §19 fathom: a route as an arm
Teach fathom to run one route of the routes file as an arm in an isolated test folder: the arm takes the
harness, model and native effort from the route, and the result maps to an experiment-rigor record through
`from_fathom.py`. The Claude adapter exists; this adds the mapping and the limits (turns, tokens, time) the
plan declares. **Acceptance criterion:** a dry run of a two-task plan on a Claude route produces a record
that `validate.py` accepts.

### §20 The Claude baseline
Before the first run, the terms of the subscription are read for automated runs and the reading is
recorded with its date; if they forbid it, the task stops and the owner is asked, as a
`qualification_choice` record; when the owner confirms the reading, the task closes with it recorded, no
run is made, §18 is not asked (the enumerated set is not built), and §28 reports that there is no Claude
baseline. Otherwise freeze the plan
(tasks, rule, routes, one run per task, limits, the numbers of "Experiment design") and run Haiku 5.5 and
Sonnet 5.6 on the bounded tasks, on the subscription; the enumerated tasks follow when §18 has produced
them. The result is reported and is not a condition; a route admitted by operating default that scores
below the floor raises `default_route_below_floor` and does not fall by itself. **Acceptance criterion:**
one valid experiment-rigor record per route for the bounded class, with the freeze commit earlier than the
first run, and the dated reading of the subscription's terms; the records of the enumerated class are added
under the same criterion only when §18 ended in a yes; or the terms forbid the runs, the owner's answer
is recorded and no run was made.

### §21 The registry repository: the catalog refresh
Add `catalog` to `ops/routes.py`: it reads the public model lists the design names (models.dev and the
OpenRouter list), writes dated entries to `catalog.toml`, and never changes reach, evidence or policy. A new
entry is in the catalog and nothing more: with no reach entry it is not rendered. Every supplier fact enters with its source and date. The task's
own run adds the first round's paid routes ("Experiment design") to the catalog, each with its
identifier, endpoint, accepted efforts and list price read at the source on the day; their reach entries
are written by §27, from the real smoke records of §26, after the owner's yes to the pilot. **Acceptance
criterion:** a run against recorded fixtures of both lists gives a deterministic `catalog.toml`, the
lint of §9 still passes, and each paid route of the first round has a catalog entry with a dated source.

### §22 fathom: a remote provider behind a spend ceiling
Write fathom's ADR `0011-remote-provider-behind-a-spend-ceiling.md`, amending its ADR-0010, and change
`opencode_cli.py`: loopback stays the default; a remote provider is accepted only when the operator's file
names it and a spend ceiling and a cap per run are set. A run is refused when the recorded spend plus the
cap per run would pass the ceiling, so the ceiling is never passed by the last call. The owner approved
this for the pilot only (decision 8). **Acceptance criterion:** without the operator's entry a remote host
is refused as today; and against a local stand-in with 0.10 left under the ceiling and a cap of 0.50 per
run, the next run is refused.

### §23 fathom: the credential path
Close the path by which the provider's key could reach a gate command or the model under test: the key is
read by the adapter only, is absent from the environment of every child process but the provider call, and
appears in no log, ledger or transcript. This is a credential boundary: it gets an independent review by a
reviewer who did not write it, and each confirmed finding becomes a test. No session reads, prints or tests
a real key; the tests use a marker value. **Acceptance criterion:** a test plants a marker key and finds it
in no child environment, log or ledger, and the independent review is recorded with its findings closed.

### §24 fathom: the route smoke test
Add the smoke test of a route: the route answers, calls a tool, writes an edit, the model served is the one
asked, and the effort value has an effect. Passing it against the real route is what a smoke record of
the registry states; the provisional grants that follow from it are derived by the rule of §11.
This task builds the test and proves its mechanics against a local stand-in, which cannot show what a
real provider serves; the first real run is inside the pilot's ceiling (§26). **Acceptance criterion:** the
smoke test passes against the stand-in and fails against a stand-in that reports another model, and its
record states, per check, what was observed.

### §25 The owner's private evaluation repository: the engine pin
Move the owner's private evaluation repository from the engine version it pins (v0.13.0 on 2026-12-25, a relayed fact) to the release that
carries §19 and §22 to §24. **Acceptance criterion:** the owner's private evaluation repository's gate passes on the new pin.

### §26 The pilot
Before any call, the supplier's terms of use and data retention are read for each route and recorded with
their date (the design left them unread); a route whose terms forbid the use leaves the plan. Then run the
pilot the owner approved: three tasks per paid route, fifteen runs, a ceiling of US$ 25, routes through
OpenRouter only (no route through another supplier's own plan or a direct supplier key is in scope). The plan is frozen
first; it names the five routes, and for the open-weights place it names both routes of "Experiment
design" and the rule that picks one: the first of the two, in the order written, that passes its smoke
call, the second being called only when the first fails. §27 keeps that choice. Each route runs the real smoke test of §24 before its first task, and a route that fails it runs
no task. Those smoke calls are paid calls beyond the fifteen runs the owner approved, inside the same
ceiling, so the task asks the owner for them before its first call (`paid_round`) and runs nothing paid
without the yes. The route tested on the enumerated class takes its three tasks from §18's set; when §18
ended in a no or was not asked it leaves the pilot, which then has twelve runs. On a no to the smoke calls, the task
closes with the answer recorded, nothing paid is run, and §28 reports what exists. The pilot runs from
its frozen plan and not from the routes file: this task writes no paid route into the reach or evidence
layers, so no rendered file offers one before the owner has answered the pilot. The pilot
stops at the ceiling. Its result raises `pilot_result`, whose record carries the measured cost per task
per route, the cost of the round of §27 projected from it, and a ceiling proposed for that round; the
owner's answer fixes the ceiling, and nothing further is spent until the owner answers. **Acceptance
criterion:** a
valid record with the spend read from the provider's own figures and not above the ceiling; per route, the
dated reading of the terms and the real smoke record, earlier than its first task; and the owner-wait
record raised, with the three figures; or the owner's no to the smoke calls is recorded and nothing paid
was run.

### §27 Qualification of the first round's routes
After the owner's yes to the pilot: first write to the registry, for each paid route that passed its
smoke call in §26, its reach entry in `reach/personal.toml`, with currency `usd` and data `public` only
(decision 9, option a: public repositories only; adding `private` to a paid route is a
`data_policy_change` for the owner), and its smoke record, which names
`code_change` at the class the route is tested on and, for a route of a family other than Claude,
`review` at `bounded` (what lets it be asked as a second reader, decision 12, option b). Then run the
routes of the first round ("Experiment design") on their
class, one run per task, under the frozen plan and the spend ceiling the owner's answer fixed, at which
the round stops, with the open-weights route §26 chose.
On a no to the pilot's result, the task closes with the answer recorded, nothing is written or run, and
§28 reports what exists.
A route that the ceiling stops before its last planned task gets no qualification record and keeps its
provisional grants; its partial count goes to the report of §28, and more spend is a new answer from the
owner.
The route listed for the enumerated class runs only when §18 produced its tasks; otherwise it stays in
the catalog only, untested and not rendered, and the report of §28 says so. A route that passes at the mark of the frozen plan (18 of 20 by default), which its record carries, is
qualified for `code_change` at that class; one that fails is failed for `code_change` at
that class and returns there only as a new route, keeping the provisional `review` grant it holds (§11). The report puts each route's cost per accepted task beside
that of the Claude route that ran the same tasks. Each evidence record of a paid route carries its cost
per accepted task and its accepted tasks, which the renderer writes to the route's `cost.measured` with
source `qualification`. **Acceptance criterion:** one valid record per route that ran every planned
task, and for a route the ceiling stopped, no record and its partial count kept for §28;
each grant in the evidence layer pointing at its record; a request with data `private` lists no paid
route; and the render of §11 showing the new statuses
(a route that failed has no provisional `code_change` grant left at that class) and, for each paid route
that had an accepted task, its measured cost; the spend read from the provider's own figures is not above
the ceiling the owner fixed; or the owner's no is recorded and nothing was written or run.

### §28 The second stop's report
Write the report the owner decides on: which routes qualified and at what cost per accepted task; what the
subscription limit cost; whether the bounded set saturated; and, for the second declared gain, what the
second-reader exception of decision 12 produced in production (reviews run, findings a Claude reviewer had
not raised, cost), stated as production evidence and not as a test (review item 12). The reviews run and
their cost come from the harvested outcome lines; the findings count has no field there and is read from
each review's own report, cited by path. A second reader can be asked only after §27 wrote the grants and
the owner rendered the file, so the count may be zero at this stop: zero reviews is reported as zero, and
the report then says the second gain has no evidence yet. When the owner said
no to the smoke calls of §26 or to the round of §27, the report says so and gives what was measured up
to that point. When the round of §27 stopped at its ceiling, the report names each route left unfinished,
with its passes over the tasks it ran, stated as a partial count and not as a result. It raises
`phase_stop`. **Acceptance criterion:** every rate in the report has a numerator and a denominator, and
each figure names the record or ledger it came from.

### §29 convoy: candidates in the series file
On the convoy side, as the convoy session's own spec defines it once ADR-0010 is amended, `governance.py`
reads the ordered candidates and applies the launch-side checks of "Requests to other sessions"; this
section is the request's counterpart and is built by the session that owns convoy. The craft-collection
side, the format that writes the candidates, is §35. **Acceptance criterion:** a series file that carries the candidates of a fixture response loads, a list
older than its stated age is refused, and a `first_attempt_only` candidate is not used in a repair round.

### §30 keel: the measure in the series skeleton
Change `series-toml-skeleton.md` so the route-and-budget phase writes role, class and effort per task and
no model name, and state in keel's method text that a bound capacity policy resolves them. **Acceptance
criterion:** the skeleton holds no model family name and keel's own gate passes.

### §31 review-panel: reviewer routes
Change the review-panel skill of session-workflow to ask the command for role `review` per reviewer, and to
offer a second reader of another family only when the user asks for one, never as the only judge (decision
12, option b). **Acceptance criterion:** the skill text names no model, and its plan shows the route and
cost of each reviewer before firing.

### §32 fathom: tiers from the routes file
fathom's `calibration.py` takes its tier map from the routes file (the class each route is admitted at) in
place of the family-name table it carries, by the resolution order of this spec and never from the registry repository.
It already reports a cost only when the provider gave one, so no price moves. **Acceptance criterion:**
fathom's tests pass with a fixture routes file, and a model absent from the file gives an error that names
it.

### §33 toolframe: read the routes file
toolframe's launcher `policy.py` takes the model and the price of the route chosen for the session from the
routes file, by the same resolution order; it stays one model per session. **Acceptance criterion:**
the launcher's tests pass with a fixture routes file, and a session whose route is absent from the file
refuses to start with a message that names the route.

### §34 Retire the copies
Remove `models.toml`, `lineup_check.py`, the old formats of `emit_lineup.py`, the `refresh-models` skill
with its `mirror_check.py`, and the copies of the table that the consumers of §29 to §33 no longer read.
The lines of the mirrors registry that pointed at them are removed by the owner, since that file is the
owner's to edit: the task raises `governance_file_edit` with the exact lines, and asks the registry repository, through
the supervising session, to drop the mirrors from its boundary note once the registry is empty. If the
series ends at a stop before this task, the table and the refresh skill keep working as today, held equal
to the factory table by the test of §5. **Acceptance criterion:** no live routing table but
`factory-routes.json` and the registry's `routes/` folder holds a Claude model identifier: a search of the six
repositories finds the four identifiers nowhere else outside changelogs, dated documents and specs, tests
and their fixtures, archived feedback, experiment records, and the defaults of scaffolds, probes and smoke
tests with the worked examples of reference documents (convoy's scaffold, fathom's smoke and arming probe
and the two reference pages of its eval skill, which name a model to start with and route nothing).

### §35 Emission of the ordered candidates
Add to `emit_lineup.py` the format that writes, per task of a series file, the ordered candidates as the
command returned them, in the shape convoy's amended ADR-0010 fixed (§29). That shape and the one `verify`
reads (§7) must be the same one. It is built after §29 and before
§34 removes the old formats. **Acceptance criterion:** the block emitted for a fixture response of two
tasks loads in convoy at the commit that carries §29, and `model_routes.py verify` reads the same block.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR01 | §1 | yes |
| PR02 | §2 | yes |
| PR03 | §3 | yes |
| PR04 | §4 | yes |
| PR05 | §5 | yes |
| PR06 | §6 | yes |
| PR07 | §7 | yes |
| PR08 | §8 | yes |
| PR09 | §9 | yes |
| PR10 | §10 | yes |
| PR11 | §11 | yes |
| PR12 | §12 | yes |
| PR13 | §13 | yes |
| PR14 | §14 | yes |
| PR15 | §15 | yes |
| PR16 | §16 | yes |
| PR17 | §17 | yes |
| PR18 | §18 | yes |
| PR19 | §19 | yes |
| PR20 | §20 | yes |
| PR21 | §21 | yes |
| PR22 | §22 | yes |
| PR23 | §23 | yes |
| PR24 | §24 | yes |
| PR25 | §25 | yes |
| PR26 | §26 | yes |
| PR27 | §27 | yes |
| PR28 | §28 | yes |
| PR29 | §29 | yes |
| PR30 | §30 | yes |
| PR31 | §31 | yes |
| PR32 | §32 | yes |
| PR33 | §33 | yes |
| PR34 | §34 | yes |
| PR35 | §35 | yes |

## Order and repositories

Two rules hold for craft-collection in phase 2. Nothing of this series reaches its main before the
prepared releases of the opencode port are there, a constraint relayed by the supervising session; and a
pull request that touches a plugin must bump its version or declare that no installed copy can notice it
(`check_release_discipline.py`). So the craft-collection tasks of phase 2 land on one integration branch,
`series/model-choice`, cut from main, and reach main once, as the release of §15. The registry repository has neither
constraint: PR01 and PR09 can start at once, and PR10 and PR11 wait for the owner's answers to the open
choices too (the end of "Context").

| Task | Repository | Phase | Depends on |
|---|---|---|---|
| PR01 | registry repository | 2 | none |
| PR09 | registry repository | 2 | PR01 |
| PR10 | registry repository | 2 | PR09, PR04 (the ledger and response contracts it reads); the owner's answers to open choices 2 and 4 |
| PR02 | craft-collection, integration branch | 2 | the agreement of the session that writes in craft-collection |
| PR03 | craft-collection, integration branch | 2 | PR02 |
| PR04 | craft-collection, integration branch | 2 | PR02 |
| PR05 | craft-collection, integration branch | 2 | PR04 |
| PR06, PR07, PR08 | craft-collection, integration branch | 2 | PR05 |
| PR11 | registry repository | 2 | PR09, PR10 (the harvest its criterion runs), PR04 (the schema it vendors); the owner's answers to open choices 1 and 3 |
| PR13 | craft-collection, integration branch | 2 | PR05 |
| PR12 | craft-collection, integration branch | 2 | PR06, PR07, PR13 |
| PR14 | craft-collection, integration branch | 2 | PR07 |
| PR15 | craft-collection, main | 2 | PR02 to PR08, PR12 to PR14; the port's three prepared releases on main; it raises the first stop once PR09 to PR11 are merged too |
| PR16, PR17 | registry repository and the qualification series folder | 3 | the first stop |
| PR19 | fathom | 3 | the first stop |
| PR20 | registry repository (records) | 3 | PR16, PR17, PR19 |
| PR18 | registry repository and the qualification series folder | 3 | PR20's bounded baseline and the owner's answer |
| PR21 | registry repository | 4 | PR09; the first stop |
| PR22, PR23, PR24 | fathom | 4 | PR19 |
| PR25 | the owner's private evaluation repository | 4 | PR22 to PR24 |
| PR26 | registry repository (records) | 4 | PR16, PR17, PR21, PR25; the owner's answer on the smoke calls; for the enumerated route, PR18 |
| PR27 | registry repository (records) | 4 | PR26 and the owner's answer to the pilot; for the enumerated route, PR18 |
| PR28 | registry repository (report) | 4 | PR27, or the owner's no at PR26 or at PR27 |
| PR29 | convoy | 5 | the second stop; the convoy session's amendment |
| PR30 | keel | 5 | the second stop |
| PR31 | craft-collection | 5 | the second stop |
| PR32 | fathom | 5 | the second stop |
| PR33 | toolframe | 5 | the second stop |
| PR35 | craft-collection | 5 | PR29 |
| PR34 | craft-collection | 5 | PR29 to PR33, PR35 |

## Definition of Done (this spec)

- Every section's acceptance criterion holds, shown by the command that checks it.
- Phase 2 closes when §6's fixture passes and the three missing Claude identifiers exist in the factory
  table and in the registry repository's catalog; then the first stop: the owner decides whether phase 3 opens.
- Before a phase that follows a stop opens, its sections are re-read against the repositories as they are
  then, `keel check-ready` runs again on the landed spec, and a pre-mortem of the sections that changed is
  saved beside it.
- No task of this series made a paid call outside §26 and §27, and each of those ran under a frozen plan
  and a ceiling. Production use of a paid route, which begins only after §27 has written it to the
  registry and the owner has rendered the file, falls under the policy ceilings and the data rule, and is
  what §28 reports as production evidence.
- Release notes travel with the release of §15 for humblepowers, and with each task of the other
  repositories under their own changelog gates.
- Generated, mirrored or snapshot artifacts downstream of the touched surfaces, each with its freshness
  check: the routes file on each machine (`ops/routes.py render --check`, bytes compared; regeneration is the
  owner's act); the vendored copy of the routes-file schema in the registry repository (its recorded SHA-256 against the
  craft-collection file, and `model_routes.py check` on every rendered file); the golden responses of §8
  (the cross-system job); craft-collection's `AGENTS.md` (`gen_agents_md.py --check`), which §12, §31 and
  §34 change through skill frontmatter; the rows of `red_proofs.json` for the new scripts (the repository's
  own test of that file); the identifier rows of `models.toml` against the factory table (the test of §5,
  until §34); the opencode bridge list and its digest of the plugin's hooks, which live in toolframe and
  are refreshed by the replay requested after §15; the registry repository's rendered boundary note (its parity test);
  the copies of the model table listed in the owner's mirrors registry (retired by §34).

## Experiment design (Part B)

The qualification test of §16 to §20 and §26 to §27.

The first round's routes, as the design document proposes them. The names of the routes outside Claude are
the design's and are unverified here: §21 reads each identifier and price at its source before a plan
names it. All paid routes go through OpenRouter.

| Route | Class tested | Currency | Function |
|---|---|---|---|
| Claude Code, Haiku 5.5 | both | subscription | baseline |
| Claude Code, Sonnet 5.6 | both | subscription | baseline |
| opencode, GPT-6 Luna | enumerated | money | candidate |
| opencode, GPT-6.2 Sol | bounded | money | candidate |
| opencode, Gemini 4 Neon | bounded | money | candidate of a second family |
| opencode, Kimi K3.1 Pro or DeepSeek V4 Pro | bounded | money | candidate with open weights; the frozen plan of §26 names both and picks the first, in this order, that passes its smoke call, and §27 keeps that choice |
| opencode, Sonnet 5.6 by API key | bounded | money | control: the same model on another harness |

- **Estimand + unit of analysis:** per route and class, the share of tasks whose first attempt passes the
  held-out gate; the unit is one task run once by one route.
- **Reps / power & MEWD:** twenty tasks per class, one run per task; pass at 18 of 20, where the one-sided
  95 percent Clopper-Pearson lower bound is 0.717, against a floor of 0.70. A route whose true rate is 0.70
  passes 3.55 percent of the time. The chance of one false pass or more among tests at the floor is 25.1
  percent for eight tests, the number review item 13 used, and 27.8 percent for the nine route-and-class
  tests of the table above; the frozen plan states the figure for its own count. A route whose true rate
  is 0.85 fails 59.5 percent of the time, and one at 0.90 fails 32.3 percent (computed by
  `qualification_stats.py` and `fixture_count.py`, 2026-12-25, out of tree). The test does not rank
  two routes that pass. If every route passes at the bounded class, the set is saturated: the result
  supports the floor and says nothing about the separation between classes, and the report says so.
- **Blinding + held-constant factors:** the held-out tests are unreadable by the model under test; the
  class of each task is fixed before any run; every route gets the same task text, limits and gate; the
  native effort of each route is written in the plan (for Claude routes today's default, the same in the
  baseline and in the control).
- **Correctness oracle (not "ran green"):** the held-out tests of each task, validated in §17 to fail on the
  base and pass on the accepted change and to check behaviour. A stop at a turn, token or time limit caused
  by the model is a failure in the denominator; only a transport failure is retried, once, and counted apart
  as availability.
- **Measured-unit causal path:** the route under test is the only thing that differs between arms of the
  same harness. That the model served is the one asked and that the effort value has an effect is shown
  per paid route by its real smoke record in §26, before its first task; the stand-in of §24 shows only
  that the test can fail. Harness and family are confounded (Claude on Claude Code, others on opencode);
  the Sonnet 5.6 control on opencode changes the harness and the billing path together, so it is read as a
  whole-path comparison and not as the effect of the harness. The five-task short test after a harness
  update is a compatibility diagnostic: at a true rate of 0.90 five of five pass 59 percent of the time, so
  it never requalifies a route.
- **Enforcement of isolation invariants:** the reserved folder of held-out tests (§17); the credential path
  (§23, INV-7); the spend ceiling (§22); one isolated test folder per arm (§19).
- **Pre-registered analysis plan:** an experiment-rigor record per route and class at the measurement tier,
  frozen in a commit before the first run (INV-9), with the rule, the routes, the limits and the numbers
  above; `validate.py` and `render.py --check` gate it.

## Pre-mortem certification

- **Reviewer:** the `keel:pre-mortem-review` agent (pre-mortem-review@0.27.1), six rounds, a fresh agent each round, on `claude-opus-5-6` at effort high; none of them wrote this spec
- **Verdict:** CONDITIONAL-CERTIFY
- **Verdict source:** blind-round
- **Operator:** Grimaldo Stanzani, the owner; accepted on 2026-12-25 in the session that wrote this spec, by accepting the recommendations of the hand-back (question 7)
- **Certification artifact:** `docs/specs/2026-12-25-model-choice.premortem-r6.md` (round 6; earlier rounds in `docs/specs/2026-12-25-model-choice.premortem.md`, `docs/specs/2026-12-25-model-choice.premortem-r2.md`, `docs/specs/2026-12-25-model-choice.premortem-r3.md`, `docs/specs/2026-12-25-model-choice.premortem-r4.md` and `docs/specs/2026-12-25-model-choice.premortem-r5.md`)
- **Date:** 2026-12-25
- **Reviewed against:** craft-collection at `1be3d81`, the registry repository at `1981dee`, convoy at `93aa9df`, fathom at `c8c8462`, keel at `0e4339c` (0.27.1), toolframe at `b573b28`, and revision 88 of the design document
- **Post-fold coherence:** after the fold of round 6's five findings, `keel check-ready --structure-only` exits 0 and `check_appendix_c.py` (2026-12-25, out of tree) exits 0 (35 errors of 35 expected); no reviewer has read that last fold
- **Failure modes considered & folded in:** 83 findings over six rounds (33, 16, 10, 9, 10 and 5), all folded; rounds 1 to 4 returned NEEDS-REVISION, rounds 5 and 6 CONDITIONAL-CERTIFY with no BLOCKER or MAJOR

The owner accepted the conditional certification after the three conditions below were folded. The same
message answered the other six questions of the hand-back, and those answers changed this spec once
more: `stale_file.mode` now defaults to `warn` (policy table, review item 9), and five rows record that a
default or a choice put to the owner was confirmed. No reviewer has read the fold of round 6 or those
edits; the task that lands the spec reads it whole (§3).

The passes of rounds 2 and 3 carry one Spec-hash and did not read one text: by the audit table of each, round
2 read the text after the fold of round 1, and round 3 the text after the fold of round 2. Neither
the passes nor the fold ledger tell which of the two texts that hash is of.

**Amended on 2026-12-25, after the certification.** An independent read of the first pull requests found gaps
that this spec had caused. The amendments: every date and time of the five schemas carries a pattern; the
recorded cost, duration and repair rounds cannot be negative; §5 names what the command checks beyond the
schemas; §9 lets the registry say `proposed` until the owner reviews it, allows a price and efforts per route, a price left out, and requires the policy keys that only the
registry's scripts read; §10 replaces private names at the harvest; §11 refuses a registry that says `proposed` and leaves `record` out of the rendered
file. No reviewer has read these edits as a pass. On 2026-12-26, references to private records in this spec and in its six passes were replaced by the rule they state, an edit that changed no rule.

**Amended on 2026-12-26, before this copy landed.** Independent reads of the pull requests of §5, §7 and §14
found two rules that contradicted each other and one statement that was wrong. The amendments: in the order
key a second reader comes after every other candidate, a candidate of an avoided family included, as step 4
already said; family names are compared without letter case or outer spaces, which also changes which routes
come out, since a family excluded in another spelling now leaves, and an excluded name that no family has is
said on standard error; the ledger line of a refused request leaves out what the contract does not know and
the values it does not accept, so that "no brief text" holds; `spend` counts the outcomes with no cost;
`verify` names more problems; a line with no environment stays on the machine; the text of a refusal's
message is not compared as bytes; §14 no longer says that a launch runs when no interpreter is found, since
`uv` then blocks it, and has the README state the oldest `uv` it works with; and a file that a variable names
and that does not exist counts as unreadable for the hook.

A second set of the same day followed an independent read of this whole document. It says which five choices
are open and makes PR10 and PR11 wait for four of them; `proposed` now stays until the answer on the policy
values and the review, both; a private name has a marker of its own (§10); §10 and §11 have a criterion for
each rule added on these two days; the form of the series file that `verify` reads is stated, with what
convoy has to carry for it; a state folder with a relative path counts as none; and §15 waits for the place
where the owner's answers are written. The rest states what the command and the hook already did: the exit
codes, the lookup of files, lists across policy layers, what `record` fills in and refuses, the one day that
`verify` allows, `rules`, `uv` in the job of §8, and what the check of the oldest interpreter proves. The
anchors into files that the series has changed are now prose with the commit read. No reviewer has read the
edits of this day as a pass.

### Fold ledger

Each row's anchor is the finding's own line in the saved pass, which does not move when this spec is
edited. The last cell names the round that read the fold, from that round's audit table.

| Finding | Target section | artifact:line | Confirmed |
|---|---|---|---|
| FM-1 | Contracts (example response); The rules of resolve, rules 3 and 6; Policy configuration | `docs/specs/2026-12-25-model-choice.premortem.md:15` | round 1, BLOCKER; folded; round 2 read the fold and judged it folded |
| FM-2 | Contracts; §5, 9, 12, 13 | `docs/specs/2026-12-25-model-choice.premortem.md:23` | round 1, BLOCKER; folded; round 2 read the fold and judged it folded |
| FM-3 | Order and repositories; §15 | `docs/specs/2026-12-25-model-choice.premortem.md:32` | round 1, BLOCKER; folded; round 2 read the fold and judged it folded |
| FM-4 | §5, 12, 33 | `docs/specs/2026-12-25-model-choice.premortem.md:40` | round 1, BLOCKER; folded; round 3 read the fold and judged it folded |
| FM-5 | The rules of resolve, Prediction id; Recording outcomes; Contracts | `docs/specs/2026-12-25-model-choice.premortem.md:47` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-6 | Contracts (outcome/1); §7; §10 | `docs/specs/2026-12-25-model-choice.premortem.md:55` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-7 | Contracts (response/1); §7; Requests to the convoy session, items 1 to 3 | `docs/specs/2026-12-25-model-choice.premortem.md:63` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-8 | The rules of resolve, rule 3 | `docs/specs/2026-12-25-model-choice.premortem.md:70` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-9 | The rules of resolve; Contracts (response/1) | `docs/specs/2026-12-25-model-choice.premortem.md:77` | round 1, MAJOR; folded; round 3 read the fold and judged it folded |
| FM-10 | The rules of resolve, Escalation; Contracts (request/1) | `docs/specs/2026-12-25-model-choice.premortem.md:84` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-11 | The rules of resolve, rules 0 and 1; §5, 9, 11 | `docs/specs/2026-12-25-model-choice.premortem.md:91` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-12 | §11; Contracts (file/1); rule 1 | `docs/specs/2026-12-25-model-choice.premortem.md:98` | round 1, MAJOR; folded; round 3 read the fold and judged it folded |
| FM-13 | Enforcement status INV-1; §11; the draft ADR | `docs/specs/2026-12-25-model-choice.premortem.md:106` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-14 | §1; the registry's decision record | `docs/specs/2026-12-25-model-choice.premortem.md:114` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-15 | §3 | `docs/specs/2026-12-25-model-choice.premortem.md:122` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-16 | Gate commands; §4, 5, 7, 8; Definition of Done | `docs/specs/2026-12-25-model-choice.premortem.md:130` | round 1, MAJOR; folded; round 3 read the fold and judged it folded |
| FM-17 | §15; PR and order tables | `docs/specs/2026-12-25-model-choice.premortem.md:139` | round 1, MAJOR; folded; round 3 read the fold and judged it folded |
| FM-18 | §12, 13, 33; order table | `docs/specs/2026-12-25-model-choice.premortem.md:147` | round 1, MAJOR; folded; round 3 read the fold and judged it folded |
| FM-19 | §14; Policy configuration | `docs/specs/2026-12-25-model-choice.premortem.md:155` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-20 | §14, 15; Definition of Done; Enforcement status INV-3 | `docs/specs/2026-12-25-model-choice.premortem.md:163` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-21 | §6 | `docs/specs/2026-12-25-model-choice.premortem.md:171` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-22 | Recording outcomes; §10 | `docs/specs/2026-12-25-model-choice.premortem.md:178` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-23 | The design in one page; §12 | `docs/specs/2026-12-25-model-choice.premortem.md:186` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-24 | The rules of resolve, rule 6 and Prediction id | `docs/specs/2026-12-25-model-choice.premortem.md:193` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-25 | Policy configuration; Contracts (file/1); §5 | `docs/specs/2026-12-25-model-choice.premortem.md:200` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-26 | §16, 19, 25, 26; Experiment design | `docs/specs/2026-12-25-model-choice.premortem.md:208` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-27 | §23, 25; Experiment design | `docs/specs/2026-12-25-model-choice.premortem.md:215` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-28 | §19, 21, 25 | `docs/specs/2026-12-25-model-choice.premortem.md:222` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-29 | §13 | `docs/specs/2026-12-25-model-choice.premortem.md:229` | round 1, MAJOR; folded; round 2 read the fold and judged it folded |
| FM-30 | §31 | `docs/specs/2026-12-25-model-choice.premortem.md:237` | round 1, MINOR; folded; round 2 read the fold and judged it folded |
| FM-31 | Context | `docs/specs/2026-12-25-model-choice.premortem.md:244` | round 1, MINOR; folded; round 2 read the fold and judged it folded |
| FM-32 | Experiment design | `docs/specs/2026-12-25-model-choice.premortem.md:251` | round 1, MINOR; folded; round 2 read the fold and judged it folded |
| FM-33 | §11 | `docs/specs/2026-12-25-model-choice.premortem.md:258` | round 1, MINOR; folded; round 2 read the fold and judged it folded |
| FM-34 | Gate commands; §8; §14 (its payload tests run in this job) | `docs/specs/2026-12-25-model-choice.premortem-r2.md:15` | round 2, MAJOR; folded; round 3 read the fold and judged it folded |
| FM-35 | §15; Order and repositories | `docs/specs/2026-12-25-model-choice.premortem-r2.md:24` | round 2, MAJOR; folded; round 3 read the fold and judged it folded |
| FM-36 | §9, 10, 11, 21; step 2; the registry's decision record | `docs/specs/2026-12-25-model-choice.premortem-r2.md:32` | round 2, MAJOR; folded; round 4 read the fold and judged it folded |
| FM-37 | The rules of resolve; Contracts (response/1, outcome/1); §7 | `docs/specs/2026-12-25-model-choice.premortem-r2.md:41` | round 2, MAJOR; folded; round 3 read the fold and judged it folded |
| FM-38 | The rules of resolve, step 4 and Escalation | `docs/specs/2026-12-25-model-choice.premortem-r2.md:49` | round 2, MAJOR; folded; round 3 read the fold and judged it folded |
| FM-39 | The rules of resolve, step 7; §5 | `docs/specs/2026-12-25-model-choice.premortem-r2.md:56` | round 2, MAJOR; folded; round 3 read the fold and judged it folded |
| FM-40 | §5, 12, 34 | `docs/specs/2026-12-25-model-choice.premortem-r2.md:63` | round 2, MAJOR; folded; round 4 read the fold and judged it folded |
| FM-41 | The rules of resolve, step 2 | `docs/specs/2026-12-25-model-choice.premortem-r2.md:71` | round 2, MINOR; folded; round 3 read the fold and judged it folded |
| FM-42 | §34 | `docs/specs/2026-12-25-model-choice.premortem-r2.md:78` | round 2, MINOR; folded; round 3 read the fold and judged it folded |
| FM-43 | §29; PR manifest; order table | `docs/specs/2026-12-25-model-choice.premortem-r2.md:85` | round 2, MINOR; folded; round 3 read the fold and judged it folded |
| FM-44 | §18, 20, 26, 27; order table | `docs/specs/2026-12-25-model-choice.premortem-r2.md:92` | round 2, MINOR; folded; round 3 read the fold and judged it folded |
| FM-45 | §26; Non-goals | `docs/specs/2026-12-25-model-choice.premortem-r2.md:99` | round 2, MINOR; folded; round 3 read the fold and judged it folded |
| FM-46 | §14 | `docs/specs/2026-12-25-model-choice.premortem-r2.md:106` | round 2, MINOR; folded; round 3 read the fold and judged it folded |
| FM-47 | §12 | `docs/specs/2026-12-25-model-choice.premortem-r2.md:113` | round 2, MINOR; folded; round 3 read the fold and judged it folded |
| FM-48 | §10, 11; order table | `docs/specs/2026-12-25-model-choice.premortem-r2.md:120` | round 2, MINOR; folded; round 3 read the fold and judged it folded |
| FM-49 | §3 | `docs/specs/2026-12-25-model-choice.premortem-r2.md:127` | round 2, MINOR; folded; round 3 read the fold and judged it folded |
| FM-50 | §10, 11; Recording outcomes; the registry's decision record, decisions 2, 5, 6 | `docs/specs/2026-12-25-model-choice.premortem-r3.md:15` | round 3, MAJOR; folded; round 4 read the fold and judged it folded |
| FM-51 | Contracts (file/1); step 7; Recording outcomes; §9, 10, 11, 27; the registry's decision record, decisions 1 and 6 | `docs/specs/2026-12-25-model-choice.premortem-r3.md:24` | round 3, MAJOR; folded; round 4 read the fold and judged it folded |
| FM-52 | Contracts (owner-wait/1); Recording outcomes; §15, 16, 18, 20 | `docs/specs/2026-12-25-model-choice.premortem-r3.md:33` | round 3, MINOR; folded; round 4 read the fold and judged it folded |
| FM-53 | Order and repositories; §21, 26, 27 | `docs/specs/2026-12-25-model-choice.premortem-r3.md:41` | round 3, MINOR; folded; round 4 read the fold and judged it folded |
| FM-54 | §26, 27, 28; Order and repositories | `docs/specs/2026-12-25-model-choice.premortem-r3.md:48` | round 3, MINOR; folded; round 4 read the fold and judged it folded |
| FM-55 | §12, 14 | `docs/specs/2026-12-25-model-choice.premortem-r3.md:55` | round 3, MINOR; folded; round 4 read the fold and judged it folded |
| FM-56 | The rules of resolve; §7 | `docs/specs/2026-12-25-model-choice.premortem-r3.md:63` | round 3, MINOR; folded; round 4 read the fold and judged it folded |
| FM-57 | Contracts (response/1); §5 | `docs/specs/2026-12-25-model-choice.premortem-r3.md:70` | round 3, MINOR; folded; round 4 read the fold and judged it folded |
| FM-58 | §6 | `docs/specs/2026-12-25-model-choice.premortem-r3.md:78` | round 3, MINOR; folded; round 4 read the fold and judged it folded |
| FM-59 | Policy configuration; §9 | `docs/specs/2026-12-25-model-choice.premortem-r3.md:85` | round 3, MINOR; folded; round 4 read the fold and judged it folded |
| FM-60 | §9, 11, 24, 26; the registry's decision record, decision 1 | `docs/specs/2026-12-25-model-choice.premortem-r4.md:15` | round 4, MAJOR; folded; round 5 read the fold and judged it folded |
| FM-61 | Definition of Done; §26, 28 | `docs/specs/2026-12-25-model-choice.premortem-r4.md:24` | round 4, MINOR; folded; round 5 read the fold and judged it folded |
| FM-62 | Recording outcomes; §10 | `docs/specs/2026-12-25-model-choice.premortem-r4.md:31` | round 4, MINOR; folded; round 5 read the fold and judged it folded |
| FM-63 | Prediction id and task reference; §12 | `docs/specs/2026-12-25-model-choice.premortem-r4.md:38` | round 4, MINOR; folded; round 5 read the fold and judged it folded |
| FM-64 | §16, 18, 20; Order and repositories | `docs/specs/2026-12-25-model-choice.premortem-r4.md:45` | round 4, MINOR; folded; round 5 read the fold and judged it folded |
| FM-65 | Order and repositories; §15 | `docs/specs/2026-12-25-model-choice.premortem-r4.md:52` | round 4, MINOR; folded; round 5 read the fold and judged it folded |
| FM-66 | §11; Recording outcomes | `docs/specs/2026-12-25-model-choice.premortem-r4.md:59` | round 4, MINOR; folded; round 5 read the fold and judged it folded |
| FM-67 | §26, 27; Experiment design | `docs/specs/2026-12-25-model-choice.premortem-r4.md:66` | round 4, MINOR; folded; round 5 read the fold and judged it folded |
| FM-68 | The rules of resolve, A request refused at step 0 | `docs/specs/2026-12-25-model-choice.premortem-r4.md:73` | round 4, MINOR; folded; round 5 read the fold and judged it folded |
| FM-69 | §11; the registry's decision record, decision 1 | `docs/specs/2026-12-25-model-choice.premortem-r5.md:15` | round 5, MINOR; folded; round 6 read the fold and judged it resolved |
| FM-70 | §9, 11, 26; the registry's decision record, decision 1 | `docs/specs/2026-12-25-model-choice.premortem-r5.md:23` | round 5, MINOR; folded; round 6 read the fold and judged it resolved |
| FM-71 | §9, 11, 16, 27; Policy configuration; the registry's decision record, decision 1 | `docs/specs/2026-12-25-model-choice.premortem-r5.md:30` | round 5, MINOR; folded; round 6 read the fold and judged it resolved |
| FM-72 | §11 rule (3); the registry's decision record, decision 1; hand-back | `docs/specs/2026-12-25-model-choice.premortem-r5.md:38` | round 5, MINOR; folded; round 6 read the fold and judged it resolved |
| FM-73 | The rules of resolve, step 4; §5 | `docs/specs/2026-12-25-model-choice.premortem-r5.md:45` | round 5, MINOR; folded; round 6 read the fold and judged it resolved |
| FM-74 | Recording outcomes; §10; the registry's decision record, decision 6 | `docs/specs/2026-12-25-model-choice.premortem-r5.md:52` | round 5, MINOR; folded; round 6 read the fold and judged it resolved |
| FM-75 | §26, 27; Recording outcomes (kind table) | `docs/specs/2026-12-25-model-choice.premortem-r5.md:60` | round 5, MINOR; folded; round 6 read the fold and judged it resolved |
| FM-76 | §18, 26 | `docs/specs/2026-12-25-model-choice.premortem-r5.md:67` | round 5, MINOR; folded; round 6 read the fold and judged it resolved |
| FM-77 | §28; hand-back question 5 | `docs/specs/2026-12-25-model-choice.premortem-r5.md:74` | round 5, MINOR; folded; round 6 read the fold and judged it resolved |
| FM-78 | §34 | `docs/specs/2026-12-25-model-choice.premortem-r5.md:81` | round 5, MINOR; folded; round 6 read the fold and judged it resolved |
| FM-79 | §27 | `docs/specs/2026-12-25-model-choice.premortem-r6.md:13` | round 6, MINOR; folded by the author after the last round; no later round read the fold |
| FM-80 | §27, 28 | `docs/specs/2026-12-25-model-choice.premortem-r6.md:21` | round 6, MINOR; folded by the author after the last round; no later round read the fold |
| FM-81 | §11 rule (3) | `docs/specs/2026-12-25-model-choice.premortem-r6.md:29` | round 6, MINOR; folded by the author after the last round; no later round read the fold |
| FM-82 | §11 | `docs/specs/2026-12-25-model-choice.premortem-r6.md:36` | round 6, MINOR; folded by the author after the last round; no later round read the fold |
| FM-83 | §21, 27 | `docs/specs/2026-12-25-model-choice.premortem-r6.md:43` | round 6, MINOR; folded by the author after the last round; no later round read the fold |

### Conditions

The three conditions of round 6. Its two other findings (FM-82, FM-83) are advisories, folded as well.

| Gates | Condition | Status | Evidence |
|---|---|---|---|
| §27 | FM-79: a paid route's reach entry carries data `public` only (decision 9, option a) | met (the author's fold; no reviewer has read it) | §27, first sentence and acceptance criterion |
| §27, §28 | FM-80: what a round stopped at its ceiling leaves: no qualification record for an unfinished route, partial count reported | met (the author's fold; no reviewer has read it) | §27, the sentence on a route the ceiling stops, and its criterion; §28 |
| §11 | FM-81: rule (3) no longer says a failed route is never returned at that class | met (the author's fold; no reviewer has read it) | §11, rule (3) |
