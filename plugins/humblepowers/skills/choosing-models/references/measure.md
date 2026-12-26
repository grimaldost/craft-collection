# Filling the measure

The measure is what a model-choice request says about a task: its role, its
class, the effort it wants, the cost of a wrong result and who judges it. The
request adds the context: where the run happens and what it may read or spend.
The skill body has the short form of the usual fields. This file is for a value
in doubt and for the fields a common request leaves out.

Fill it from the brief as written, while writing it. The session that writes the
briefs of a set of tasks fills their measures too; no other agent is needed. A
brief that only points at another file (a task prompt, a plan) is measured from
that file.

## Class: two questions, in this order

1. Does the brief leave open a decision of design or of domain that the agent has
   to take? Then the class is `open`.
2. Otherwise, does the brief list what to change and where, item by item? Then it
   is `enumerated`. If not, it is `bounded`: the goal and the limits are given
   and the path is not.

| Class | Example of a brief |
|---|---|
| `open` | "Add an audit trail to document approvals. Decide where entries are stored and what one entry holds." |
| `enumerated` | "Rename `retry_max` to `max_retries` in `config.py` and in its three readers, `fetch.py`, `sync.py` and `cli.py`. Change nothing else." |
| `bounded` | "The CSV export drops the last row when the input has no final newline. Find the cause and fix it. The columns stay as they are." |

Three cases that are easy to misplace:

- A brief that asks for proposals the owner will decide on leaves the decision
  with the owner. It is `open` only when the agent's own choice is what ships.
- A brief that names the symptom and not the place of the fix is not a list of
  what to change, however short the fix may be. The same holds when it names a
  shared function and not every caller that has to stay correct, or one of two
  implementations that must agree and not the other.
- The size of the change does not matter. Six files named one by one are
  `enumerated`; one file with an unknown cause is `bounded`.

In doubt between two classes after both questions, take the higher one: a failed
run usually costs more than the dearer model.

The two answers can go in the request, as `"answers": {"open_decision": false,
"itemised": false}` inside `measure`. The script then refuses a `class` that does
not follow from them.

## Role

| Role | Use it for | Group | The class comes from |
|---|---|---|---|
| `implement` | writing or changing code | `code_change` | the two questions |
| `fix` | correcting a reported defect or answering a review's findings | `code_change` | the two questions, with a floor |
| `mechanical` | steps that need no judgment: a clean merge, a version bump, running a gate | `code_change` | the two questions |
| `review` | reviewing, verifying or trying to refute someone's work, and judging a design | `review` | the cost of error of the work reviewed: `open` when it is public or cannot be undone, `bounded` otherwise |
| `explore` | reading and reporting: a search, an audit, an extraction | `explore` | the two questions, with a floor |
| `plan` | a design, a spec, a decomposition that others will build from | `plan` | the two questions |
| `write_public` | text that people outside the work read: a README, a changelog, documentation, a pull request's body. Also a task that writes such text beside other work, as a release does; or make the text a task of its own | `write_public` | the two questions, with a floor |

A route is admitted per group and class, so a route good enough to write code is
not thereby good enough to review it.

A floor raises a class that is too low for the role and never lowers one. Floors
are policy, not rules of this page: the keys `class_floor.fix`,
`class_floor.write_public`, `class_floor.explore` and `class_floor.repair` (for
any repair or escalation) hold the values, and `class_floor.review`,
`class_floor.implement`, `class_floor.mechanical` and `class_floor.plan` can be
set too, and have no shipped value. The script applies them: `effective_class` in
the answer is the class it used, `class_basis` says where that came from, and the
warning `class_raised` says that a floor acted. Give the class the two questions
give, and let the floor do its work.

The review class does not depend on which model did the work: a cheaper
implementer does not by itself call for a stronger reviewer. For a second
opinion on a review, add `"second_reader": true` to `measure`. It may add routes
still on trial, marked `second_reader` and listed after every other candidate, one
of an avoided family included; a review never rests on one of those alone.

## Effort

The effort is an intent. Each route turns it into its own model's native value,
which is what `effort` in a candidate holds.

| Intent | When |
|---|---|
| `economy` | the steps are given and a slip shows at once: a move, a format change, a run of listed commands |
| `standard` | the usual choice |
| `careful` | a mistake is likely and hard to see, or a wrong result costs far more than the run |

Work whose correctness is agreement between two statements of one rule (two
readers of one format, a docstring and the code it describes, a copy and its
source) is never `economy`, however small the diff.

If no admitted route has the intent, `effort.fallback` in the policy decides
between an empty answer and the nearest intent. A substitution is always
announced with the warning `effort_substituted`.

## Cost of error

- `reversible` is false when a wrong result cannot be taken back: a release, a
  deletion, a message sent, a migration of live data. A change on a branch that
  is reviewed before it merges is reversible.
- `public` is true when people outside the work see the result.

For role `review`, both describe the work under review, not the review itself.

## Judge

| Value | Meaning |
|---|---|
| `independent_gate` | checks the implementer did not write and cannot edit, run by something other than the implementer, that cover the ways this task is likely to fail |
| `agent_review` | another agent or a person reads the result before it is used |
| `none` | nothing judges the result before it is used |

Two things do not make an independent gate: a lint, type and test run over tests
the implementer wrote; and a convention the brief states in prose and no check
reads. Example: for a parser change, acceptance tests written beforehand and run
by the launching session are an independent gate. The same task with "please add
tests" is `agent_review` if someone reads the diff, and `none` if no one does.

Under an independent gate, on a first attempt at reversible work, policy may also
list routes that are one class below or still on trial (`gate_exception.enabled`;
`gate_exception.order` says where they stand in the list). Such a candidate
carries `first_attempt_only`: it never runs the repair.

## Context

| Field | Meaning |
|---|---|
| `environment` | the machine and account, by the name the routes file has in its own `environment`. Another name than that finds no route |
| `harnesses` | the harnesses you can launch on, by their names in the routes file |
| `launch` | `subagent` when absent; `main_session` when the pair is for a session a person starts, which some routes require |
| `data` | what the run can read: the brief, its attachments, every file of the checkout (untracked files and history included) and what its tools reach. `public` only when all of that is; when absent, taken as `private` |
| `exclude_families`, `avoid_families` | model families that may not be used, and families to use only after the rest. Example: exclude the implementer's family for a reviewer that has to be of another. Letter case and surrounding space do not matter; an excluded name that no family of the routes file has gets a line on standard error, and then excludes nothing |
| `subscription_headroom` | false once the harness has reported its usage limit, true when you have seen there is room; absent, `headroom.assume_when_absent` applies. When false, subscription routes move to `waiting` and only paid routes stay candidates |
| `max_usd`, `spent_usd` | a ceiling for this task, and what the task has spent. A request can lower the policy's ceilings, never raise them |
| `spent_today_usd` | the field of that name in what the `spend` subcommand prints, for a list that may hold paid routes. Its `outcomes_without_cost` counts the outcomes of the day recorded without `cost_usd`; when a line on standard error says some were on paid routes, the sum is too low. With exit 1 there is no sum, because the ledger is there and cannot be read: do not take it as zero, and launch no paid route |
| `task_ref` | your reference for the task, unique in the environment: a series name with the task number, or a repository with a branch. A bare task number is not enough. Each piece of work launched has its own, since requests that are alike get the same `prediction_id`: `billing-export/PR03` for the implementer, `billing-export/PR03/review-2` for its second reader. Letters, digits and `._:/#-`, at most 80 |

## Repairs and escalations

`attempt` is `first` for the first run of a task. A repair or an escalation sends
a request of its own, with the same `task_ref`, and its outcome is recorded with
the `prediction_id` of that request. The class of an attempt is
read later from the answer its id names, so an outcome filed under the first
request's id would be counted at the wrong class.

- **Repair:** `attempt` `repair`, with `spent_usd` if the task spent money: when
  it is absent the ceiling of the task starts from zero, and no warning says so.
  The role is `fix` when the work is a review's findings or a reported defect.
  The first attempt's route may be gone from the list: `first_attempt_only`
  routes leave, and the repair floor applies.
- **Escalation:** `attempt` `escalation`, with `failed_route` and `failed_class`
  in `measure`, from the candidate that failed. It asks for one class above, on
  another model. The `escalation` field of each candidate shows in advance which
  route that is; when its `route` is null, do not escalate. Before escalating to
  a route paid in money, resolve again with `spent_usd` updated: the announced
  escalation was resolved with the spend of the first request. A task escalates
  once, and only after a failure of content.
- **Nothing above:** a candidate admitted at `open` has no escalation: repair
  once, then give the task back to the user. An escalation has no second one, and
  a repair after it would start again from the weaker routes: give the task back
  at once. To leave a record of it, run `record --owner-wait` with
  `{"kind": "open_class_failure", "subject": "<task_ref>"}`.

## The ledger

`resolve` and `record` each append a line to a ledger on this machine. It is no
place for the text of a task: in what you record, and in names such as
`task_ref`, write names only. Of a request that is refused, the line keeps only
the valid part.

An outcome also takes what the harness reports of the run: `model_served`,
`effort_served`, `repair_rounds`, `tokens` (numbers by name) and `duration_s`.
Leave out what it does not report.

`MODEL_ROUTES_STATE` moves the ledger, and takes an absolute path. With any other
there is no ledger: `resolve` answers with a warning, `record` exits 1, and
`spend` prints zero with a warning, a zero that says nothing of the day.

`resolve` prints its answer first and may then wait up to 5 seconds for the lock
of the ledger. A caller with a shorter limit passes `--no-record`, which leaves
no line of that resolution.

## Policy and files

The shipped values of the policy keys are in `../factory-routes.json`, under
`policy`; a floor that is not there is not set. The `policy` block of the
machine's routes file overrides that, and a machine-local `policy.toml` overrides
both. The head of `../scripts/model_routes.py` says where the three files are
looked for; its `check` subcommand says whether a routes file can be used. With
no routes file the shipped table answers and warns `factory_table`.
