---
name: choosing-models
description: >-
  Choose the model and effort a task should run on, a capacity-dispatch step
  when work is about to be delegated or priced. Use when spawning subagents or
  workflow agents (where the harness has them), when authoring a governed
  multi-PR series file (e.g. a convoy series.toml governance block, and per-PR
  tiers where the engine supports them), when a planning tool asks for a
  per-task tier (a route-and-budget phase, per-role picks in an execution
  plan), when sizing a review panel's model ladder, or when deciding "which
  Claude model should this agent use?" / "is the cheapest model enough for this
  task?" / "which tier should this PR run at?". Describes the task in a few
  fields, runs a bundled script that lists the admitted models and efforts in
  order, launches on the first, and records the outcome. Model facts — ids,
  prices, context windows, API mechanics — belong to the platform's model
  reference (e.g. the claude-api skill); this skill owns only which of them a
  task gets. Not for choosing which skill owns a task (that is choosing-tools),
  not for toolkit inventory (that is toolkit-awareness), and not an in-run
  auto-escalation mechanism — escalation is an authoring or retry decision.
---

# Choosing Models

Capacity dispatch: which model and effort a task runs on, settled while its
brief is written. You describe the task (its *measure*); a script answers with
an ordered list of *routes*, each a harness, model and effort admitted for such a
task; you launch on the first and record what came of it.

This is a **flexible** skill: the measure is your judgment; the order of the
list is not.

## Resolve

**Each launch gets its own call, and a set of launches is resolved before the
first one starts.** One answer accounts for one launch, however alike two tasks
look. Launches paid in money go one at a time instead, each resolved after the
last is recorded. A fork, or an agent whose definition names its model, keeps
that model and is not resolved.

```bash
uv run --no-project --python ">=3.11" -- python \
  "${CLAUDE_PLUGIN_ROOT}/skills/choosing-models/scripts/model_routes.py" resolve <<'EOF'
{"measure": {"role": "implement", "class": "bounded", "effort": "standard",
             "reversible": true, "public": false,
             "judge": "independent_gate", "attempt": "first"},
 "context": {"environment": "personal", "harnesses": ["claude-code"],
             "data": "private", "task_ref": "billing-export/PR03"}}
EOF
```

If the variable is not set, the script is `scripts/model_routes.py` beside this
file; without `uv`, any Python 3.11 or later runs it. A shell with no
here-document takes `--request FILE`. Let the answer print to the screen;
`| tee FILE` keeps a copy.

| Field | Value |
|---|---|
| `role` | `implement`, `fix`, `mechanical`, `review`, `explore` (read and report), `plan`, `write_public` (text outsiders read, even when the task has other work) |
| `class` | `open` when the brief leaves the agent a design or domain decision; else `enumerated` when it lists, item by item, every place to change and every other that must stay in step; else `bounded` |
| `effort` | `standard`; `economy` for rote steps; `careful` when a mistake is likely and hard to see |
| `reversible`, `public` | can a wrong result be undone; do outsiders see it. For a review, answer for the work reviewed |
| `judge` | `independent_gate` for checks the agent neither writes nor edits and that cover the likely failures; `agent_review`; `none` |
| `environment` | the one your routes file names (`check` prints its path); any name when none is installed |
| `harnesses` | those you can launch on |
| `data` | `public` only when everything the run can read is public |
| `task_ref` | your name for this piece of work, unique in the environment: a reviewer has its own, a repair keeps it |

A value in doubt, or an optional field: [references/measure.md](references/measure.md).

## Launch

Launch on the first candidate's `harness`, with its `launch_model` as the model
and its `effort` as the effort, both passed explicitly.

- **Workflow script:** resolve first; pass the pairs in as its argument.
- **Series file:** resolve with `attempt` `repair`, as a series runs a task and its
  repairs on one model; `scripts/emit_lineup.py --format task --response FILE`
  prints the two keys. Whole series, other surfaces, tier words:
  [references/emission-and-effort.md](references/emission-and-effort.md).
- **No spawn tool, or none that takes a model:** write `model` and `effort` into
  the brief for whoever starts the work. A run that cannot be told its model
  gets the session's; say so, and do not record it as the route's.

## When the answer needs care

| In the answer | Do |
|---|---|
| `incomplete_measure` | correct what `empty_detail` names; resolve again |
| `no_route_for_effort` | resolve again with one of `empty_detail.available_intents` |
| `subscription_exhausted` | launch nothing: the routes in `waiting` can run once the usage limit resets; tell the user |
| `no_route_in_reach` | check `environment` and `harnesses` against the routes file; resolve again |
| any other `empty_reason` | launch nothing on a guess; give the user the reason |
| `second_reader` on a candidate | an extra reading of a review, never its only judge |
| `currency` `usd` on the first candidate | it costs money: launch only under a spending limit the runner enforces, or with the user's yes |
| warning `daily_spend_unknown` | run `spend` on the same script, add its `spent_today_usd` to `context`, resolve again; if it prints no sum, launch no paid route |

Once the harness reports its usage limit reached, resolve again with
`"subscription_headroom": false` in `context`; leave it out when you cannot tell.
No other warning changes what you launch.

## Record

One line per attempt: the same command with `record` in place of `resolve` (from
a file, `--input FILE`), and the values of the answer the attempt ran on.

```json
{"prediction_id": "<prediction_id>", "environment": "personal",
 "task_ref": "billing-export/PR03", "route_run": "<route>",
 "attempt": "first", "gate": {"verdict": "fail", "failure_class": "content"}}
```

`verdict` is `pass`, `fail` or `none` (not judged); `failure_class` is null
unless it failed. Add `cost_usd` only for a run billed in money. After a
failure:

- `infrastructure` (the service failed: an error, a rate limit): run the next
  candidate, or the same one again when it was the last.
- `model_limit` (the agent ran out of turns, tokens or time): narrow the brief or
  split the task; do not rerun it as it is.
- `content` (the result is wrong): resolve again with `attempt` `repair`; or, once
  per task, in a clean context and only if the failed candidate's
  `escalation.route` is not null, with `attempt` `escalation` and, in `measure`,
  `failed_route` and `failed_class` copied from its `route` and `class`.
- `content` again, from an escalation or from the repair of a candidate whose
  `escalation.route` is null: the task goes back to the user.

A repair or an escalation keeps the `task_ref`, sends `spent_usd` if the task
spent money, and is recorded under its own `prediction_id`.
