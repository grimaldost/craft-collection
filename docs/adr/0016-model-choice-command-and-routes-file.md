# ADR-0016 - Model choice is a command over a routes file

- **Status:** Accepted
- **Date:** 2026-12-25

## Context

The choice of model for delegated work lives in one skill, `choosing-models` of
humblepowers: a score from 0 to 100, three thresholds, and a table of four
Claude models in the skill's `models.toml`. The goal is that the same choice
works on Claude Code and on opencode, for Claude and for other model families,
and that each choice is recorded with what happened after it.

The spec that sets this out lands as `docs/specs/2026-12-25-model-choice.md`
(section 3 of the spec itself); the section numbers and invariant keys below are
its own. It splits the choice into four parts: a measure of the task, a route
registry kept in the registry repository, a command that resolves a measure into
an ordered list of routes, and a qualification test. A route is the whole path:
harness, provider, endpoint, model identifier and native effort value. This
record covers the command, the routes file it reads and the rules they hold to.

## Decision

- **The measure replaces the score.** Whoever writes the brief fills five
  fields: role, class, effort intent, cost of error (reversible, public) and
  judge. The class is `enumerated`, `bounded` or `open`. It comes from two
  questions about the brief (for a review, from the cost of error of the work
  reviewed), and role rules and class floors may raise it. The score rubric and
  the thresholds are retired.
- **The choice is a command over a routes file.** `model_routes.py` reads a
  request (the measure and the caller's context) and a routes file, and writes an
  ordered list of candidate routes, each with its escalation, plus warnings and,
  when the list is empty, one reason. Its subcommands are `resolve`, `check`,
  `record`, `spend` and `verify`. It calls no model, uses no network and does not
  probe a subscription quota. The routes file is rendered by the registry
  repository, one per machine; no tool depends on that repository at run time.
- **The command and its contracts live beside the skill,** under
  `plugins/humblepowers/skills/choosing-models/`: the command in
  `scripts/model_routes.py`, the schemas in
  `contracts/model-routes.schemas.json`, and the shipped policy defaults with a
  factory table of Claude routes in `factory-routes.json`, so that an install
  with no registry still answers. The skill above the command is reduced to:
  fill the measure, run the command, launch with the first candidate's launch
  model and effort, record the outcome.
- **Schemas are versioned and closed lists are fixed.** The request, the
  response, the routes file (which defines the policy), the outcome line and the
  owner-wait record each have a schema with a version in its `$id`. The closed
  lists of warnings and empty reasons are part of the contract, as are the order
  of the resolution steps, the default of `private` when the request does not say
  what data the run can read, the route identifier grammar and the exit codes.
- **Policy is configuration.** Every policy rule is a value with a documented
  default. Later layers win: the defaults shipped with the command, the policy
  block of the routes file, a machine-local policy file, and the request, which
  may only tighten. An unknown policy key or a wrong type is refused.
- **A qualification plan is frozen before it runs.** The tasks, the rule, the
  routes, the limits and the numbers of the plan (by default twenty tasks per
  class and a pass at 18) are committed before the first run, and a change to
  the numbers is a new frozen plan.

## Invariants and their checks

None of these checks exists at the date of this record; each arrives with the
section of the spec named.

| Invariant | Statement | Checks |
|---|---|---|
| INV-6 | The routes file and the command's request and response are versioned contracts; an unknown version is refused | The contract tests of section 4 (`test_model_routes_contracts.py`: the schemas, with a valid and an invalid instance of each) and the refusal tests of section 5 (`test_model_routes_resolve.py`: an unknown file version, a request that does not validate, and a corpus on which the command's own validation and the schemas must agree). |
| INV-8 | Policy is configuration with a documented default; schemas and the closed lists of warnings and empty reasons are fixed in the contract | The policy schema of section 4, and the per-key tests of sections 5, 7, 11 and 14, each with the reader of the keys: `resolve`, `verify`, the renderer and the launch hook. Section 5 also has a case for every warning and empty reason. |
| INV-9 | A qualification plan is frozen in a commit before its first run | `validate.py` of experiment-rigor on each qualification record: first at the Claude baseline of section 20, whose acceptance asks for a freeze commit earlier than the first run, then on the records of sections 26 and 27. |

## Alternatives considered

- **Keep the score and the table in the skill.** Rejected: the table lists Claude
  models only, and the goal is a choice that also covers another harness and
  other families and is recorded with its outcome.
- **Replace the classes by signals counted in the repository.** Not adopted: it
  would change a decision already taken on the design.
- **Consult the command at every launch.** Not adopted, for the same reason. A
  set of tasks is resolved before it is launched, one call per task.
- **A 30-task test passing at 26, or a paired test against Sonnet 5.6, as the
  qualification.** Not adopted, for the same reason.

## Consequences

- A request or a routes file of a version the command does not know is refused,
  not read in part.
- The command is one Python file on the standard library (3.11 or later), so its
  validation of requests, files and policy is its own code; the shared corpus of
  section 5 is what holds that code to the schemas.
- The rows of `models.toml` stay until section 34, because the emitter, the
  lineup check and the refresh skill still read them; the skill no longer routes
  by the table once section 12 lands.
- The command does not rank two qualified routes: the qualification test does not
  separate them.
- The roles review, plan, explore and write_public have no mechanical judge and
  are not tested. They stay on routes admitted by operating default, and their
  evidence comes from production only.
- The command cannot see the subscription limit; the caller observes its own
  limit signal and reports whether headroom is left.
