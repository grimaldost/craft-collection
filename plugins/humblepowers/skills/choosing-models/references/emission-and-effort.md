# Writing the pair out: surfaces, tier words and staleness

Lookup material for the moment a resolved route is written somewhere. The skill
body says how to resolve it, and [measure.md](measure.md) how to describe the
task, the effort intent included.

## Emission surfaces

A candidate names its model twice: `launch_model` is the word the harness's
launch surface takes, and `model` is the identifier a configuration file or an
API call takes. Tier words are not shared across surfaces, so each one gets its
own vocabulary:

| Surface | Emits | Vocabulary |
|---|---|---|
| series-file governance (e.g. convoy) | `model` or `tier`, plus `effort` | `model` of the candidate, or `weak/mid/strong/frontier` |
| Agent-tool spawn | `model` + `effort` | `launch_model` (a family alias, `haiku/sonnet/opus/fable`) + effort level |
| workflow `agent()` | `model` + `effort` | `launch_model` + effort level |
| planning-tool per-PR tier (e.g. keel) | tier per task | family names: translate, don't assume |
| direct API tooling | model id | `model`, an undated API string |

A surface that takes only a tier word gets the `tier` of the row of
[models.toml](../models.toml) whose `api_string` is the candidate's `model`.
`models.toml` is a dictionary for that translation; nothing is routed by it.

The Agent-tool and workflow rows apply where the harness has those tools. Without
them, the pair goes into whatever delegation the harness offers (a task, a session
started with a chosen model); where it takes no model setting, say the spawn
inherits the session's.

## `emit_lineup.py`

| Form | Prints |
|---|---|
| `--format task --response FILE` | `model` and `effort` of the first candidate, to paste inside one task's table |
| `--format governance --response FILE` | the same under a `[governance]` header, for a whole series |
| `--format model --tier T`, `--format alias --tier T`, `--format table` | the rows of `models.toml`, for an engine that takes tiers |

FILE is the answer of `resolve` (`-` reads standard input). The first two start
with a comment that names the prediction id, the role, the attempt, the task
reference and the time of the resolution. They take none of the tier options, and
they refuse, with the reason, an empty answer and a first candidate a series file
cannot hold: one marked `first_attempt_only` or `second_reader`, or one on
another harness. An engine that uses one model for a task and its repairs needs a
route that may run both: resolve with `attempt` `repair`, which lists no
`first_attempt_only` route and applies the repair floor.

Before a run that starts days after the file was written,
`model_routes.py verify FILE` says whether the recorded lists still hold. It exits
0 when they do, 2 when it cannot read FILE, and 1 with the problems it found, each
under a `code`. FILE is again a saved answer, so keep one per task (`| tee FILE`):
the block pasted in the series file does not hold it.

| Code | What it means |
|---|---|
| `not_admitted` | the candidate is no longer admitted for the recorded request, or only for a first attempt or as a second reader now |
| `list_too_old` | the list is older than `verify.max_list_age_days` of the policy |
| `resolved_in_the_future` | the list is dated more than one day ahead of this clock |
| `no_routes_file` | the list came from a routes file, and this machine has none |
| `invalid_file` | the routes file or the policy here cannot be used, so the candidates were not checked |

Resolve again for the first three; for the other two, tell the user which file is
missing or broken. `verify` does not check the escalation recorded with a
candidate (resolve again before escalating), nor the routes the list held in
`waiting`, nor whether a route is now paid in another currency.

While an engine takes one model for the whole series: resolve every task anyway,
give the series the pair of the task with the highest `effective_class` (among
equals, the highest effort), and consider splitting the series when its tasks
span from `enumerated` to `open`. Splitting costs coordination, and accepting the
overpay is sometimes right.

## A model or effort left out

Pass `model` and `effort` on every launch that was resolved. What an omitted one
becomes depends on the surface:

- **Agent-tool spawn.** The tool takes an `effort` since Claude Code 2.1.292
  (2026-10-06). A spawn that omits it, or runs on an older harness, inherits the
  session's setting: say so, and count that effort as inherited, not chosen.
- **Workflow `agent()`.** The same: an omitted effort is the session's.
- **A request to the platform** (a series file, direct API tooling). An omitted
  `effort` takes the model's own default, which can be lower than the route's.

A spawn's model, a workflow `agent()` included, comes from the first of these
that is set (Claude Code docs, read 2026-10-19): the call's `model`; the agent
definition's `model` field (`inherit` selects the session model); the
`CLAUDE_CODE_SUBAGENT_MODEL` environment variable; the session model, possibly
the most expensive one. `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` (Claude Code
2.1.257 and later) is the engine-level cap: while it is on, a call's `model` and
a definition's `model` are ignored, and every spawn runs on the variable's model,
or on the session model when the variable is unset. The model of a spawn that
names none therefore depends on the machine's environment, which a series file or
a brief cannot see, so every launch still carries an explicit `model`. The
exceptions are a fork, which ignores it, and an agent whose definition names its
model, which a call's `model` would override. Where the plugin's launch check is
set to refuse, its `exempt_agent_types` has to name that agent.

## Staleness

- **The routes.** The answer says it: `registry_stale` when the routes file is
  older than `stale_file.after_days` of the policy, `defaults_review_due` when the
  date to review its default admissions has passed. Both leave the list usable
  unless the policy says otherwise. Tell the user the file is due for an update.
  A recorded answer ages too: `verify` reports it as `list_too_old`.
- **The tier rows.** `models.toml` carries `review_by`. Past that date, offer
  `/refresh-models` (without slash commands, the refresh-models skill by name)
  before trusting a tier word. `scripts/lineup_check.py <model id>` exits 1 when
  the session's own model is not in the table; it cannot see a model the session
  is not running on.
