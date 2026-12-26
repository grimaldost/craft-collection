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
an ordered list of *routes*, each a harness, a model and an effort that policy
admits for such a task; you launch on the first and record what came of it. The
script calls no model, so no agent is spent on choosing.

This is a **flexible** skill: the measure is your judgment; the order of the
list is not.

## Resolve

**Each launch gets its own call, and a set of launches is resolved before the
first one starts.** One answer accounts for one launch, however alike two tasks
look.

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
file; a shell with no here-document takes `--request FILE`. Let the answer print
to the screen, with `| tee FILE` when a file is needed too.

| Field | Value |
|---|---|
| `role` | `implement`, `fix`, `mechanical`, `review`, `explore` (read and report), `plan`, `write_public` (text outsiders read) |
| `class` | `open` when the brief leaves the agent a design or domain decision; else `enumerated` when it lists what to change and where, item by item; else `bounded` |
| `effort` | `standard`; `economy` for rote steps; `careful` when a mistake is likely and hard to see |
| `reversible`, `public` | can a wrong result be undone; do outsiders see it. For a review, answer for the work reviewed |
| `judge` | `independent_gate` for checks the agent neither writes nor edits and that cover the likely failures; `agent_review`; `none` |
| `environment` | the one your routes file names (`check` prints its path); any name when none is installed |
| `harnesses` | those you can launch on |
| `data` | `public` only when everything the run can read is public |
| `task_ref` | your name for the task, unique in the environment |

A value in doubt, or an optional field: [references/measure.md](references/measure.md).

## Launch

Launch on the first candidate's `harness`, with its `launch_model` as the model
and its `effort` as the effort, both passed explicitly.

- **Workflow script:** resolve first; pass the pairs in as its argument.
- **Series file:** `scripts/emit_lineup.py --format task --response FILE` prints
  one task's two keys. Whole series, other surfaces, tier words:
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
| any other `empty_reason` | launch nothing on a guess; give the user the reason |
| `second_reader` on a candidate | an extra reading of a review, never its only judge |
| warning `daily_spend_unknown` | run `spend` on the same script, add its `spent_today_usd` to `context`, resolve again |

Set `"subscription_headroom": false` in `context` once the harness reports its
usage limit reached; leave it out when you cannot tell. The warnings
`factory_table` (the shipped defaults answered) and `headroom_assumed` need no
action.

## Record

One line per attempt: the same command with `record` in place of `resolve`, and
the values of the answer the attempt ran on.

```json
{"prediction_id": "<prediction_id>", "environment": "personal",
 "task_ref": "billing-export/PR03", "route_run": "<route>",
 "attempt": "first", "gate": {"verdict": "fail", "failure_class": "content"}}
```

`verdict` is `pass`, `fail` or `none` (not judged); `failure_class` is null
unless it failed. Add `cost_usd` when the run cost money. After a failure:

- `infrastructure` (a timeout, a rate limit): run the next candidate.
- `content` (the result is wrong): resolve again with `attempt` `repair`; or,
  once per task and in a clean context, `escalation`, with `failed_route` and
  `failed_class` copied from the failed candidate's `route` and `class`. Keep
  the `task_ref`; record under the new `prediction_id`.
- `model_limit` (out of turns, tokens or time): narrow the brief or split the
  task; do not rerun it as it is.
- An `open` candidate or an escalation failed: the task goes back to the user.

## Boundaries

**choosing-tools** owns which skill or tool runs, **toolkit-awareness** what is
installed, and the platform's model reference the facts about each model.
