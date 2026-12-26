# Calibration history of the retired score

Dated 2026-12-25 and not maintained. Until that date this skill scored a task
from 0 to 100, cut the score into tiers and read the model of the tier from
`models.toml`. The measure and the script replaced all of it. This note keeps
what the score was, what was measured about it, and where each of its rules
went. Nothing here routes a task today. The original wording is in the history of
`models.toml` and `references/scoring-rubric.md`, up to humblepowers 0.19.0.

Model names below are the ones that ran. "Fathom" is the evaluation runner, and
"the task bank" is the set of tasks a run was made on, which was not the same set
in every run. Costs are list-equivalent.

## What the score was

A base of 30, or 15 for a change with no logic, plus five axes (task structure 0
to 25, reasoning depth 0 to 25, domain specificity 0 to 15, context dependency 0
to 10, output size 0 to 5) and adjustments of -15 to +15. The cuts were weak 0 to
25, mid 26 to 55, strong 56 to 100. The frontier tier was never assigned by
score. The cuts were ported defaults: no run ever moved one.

| Retired rule | What holds it now |
|---|---|
| Score and cuts | the two class questions of `measure.md` and the grants of the routes table |
| Cross-shape floor: a fix site, a caller or a second implementation the brief does not name lifts the task to mid | the second class question of `measure.md`, which names the three cases: such a brief is not itemised, so it is `bounded` |
| Role floors: a fix round, and prose read in public, at mid or above | the policy keys `class_floor.fix`, `class_floor.repair` and `class_floor.write_public` |
| Oracle-coverage discount: one tier down under independent checks | the policy keys `gate_exception.*`, for a first attempt at reversible work |
| Review and design judgment routed by stakes; verifiers always strong | the class of role `review` comes from the cost of error of the work reviewed; `class_floor.review` set to `open` restores the old rule |
| A strong session skips the score for a single task; batches are scored at the weak tier | nothing: the script costs no model call |
| Low confidence lifts a task one tier | `measure.md`: in doubt between two classes, take the higher one |
| The score written as a comment in the series file | the prediction id, in the ledger and in the block `emit_lineup.py` prints |
| Typical cost per tier and budget guidance per role | the measured cost per accepted task of a route, where there is one; the policy keys `ceilings.*` |
| A batch is shown as a table with the cost of each task and an all-strong comparison row | nothing: a subscription route has no cost to show |
| An agent whose model a declared default pins is not scored | the skill body: a fork, or an agent whose definition names its model, is not resolved. A default declared elsewhere no longer exempts an agent |
| A series on one model runs at the modal tier of its tasks | the pair of the task with the highest class (`emission-and-effort.md`), so that no task runs below its class; the cost is overpaying for the others |
| The frontier tier only by choice, never by score | the routes marked `main_session_only`, which a subagent request never lists |
| A project copy of `models.toml` overrides the shipped one | the `policy` and `routes` of the machine's routes file; a project copy routes nothing |

The floors by role rest on the maintenance runs of 2026-10-06 and 2026-10-07:
fix rounds on the weak tier (scored 8 to 23) left defects, and a release task on
the weak tier wrote notes about its own process into a public changelog. They are
observations, not a calibrated threshold.

## Whether the score predicted the right tier

Runs of 2026-06-16, 2026-07-01 and 2026-08-11 on the first model-tier task bank;
the last had 5 arms, 7 tasks and 5 repeats. The tier that sufficed was the tier
scored for 1 task in 7, in all three runs. That does not refute the score: 6 of 7
tasks were at 100 percent for every arm, no task resolved to mid or strong, and a
cell of 10/10 carries a Wilson 95% interval of [0.72, 1.00]. The direction seen
was over-provisioning: the weak tier served 5 of 7 tasks, and Opus 5 was level in
quality with Opus 4.8 at about 1.4 times the cost per task.

The second task bank was built to separate tiers. In August its positive control
did (Haiku 4.5 1/10 against Opus 5 10/10, one-sided Fisher p = 5.95e-05).

The run of 2026-10-25 had 450 scored trials of Haiku 5.5, Sonnet 5.5 and Opus 5.5
at effort high, as single-session implementers with no gate, on a plan frozen
before the run. It moved no cut.

- *Cut verdict: inconclusive.* The deciding task (score 40) read 17/30 for Haiku,
  1/15 for Sonnet and 0/5 for Opus. The pass rate fell with model size there, on
  one criterion.
- *Floor verdict: LIFT.* Setting a default model for unrouted spawns was not
  needed for these implementers: Haiku 5.5 passed 15/15 on every task scored up
  to 25 and on two scored 26 and 38. The verdict covers that model, at that
  effort, in that shape. Gated implementers, gate runners and exploration agents
  were not measured.
- *Saturation.* 13 of 15 tasks were at 100 percent on every arm that ran them,
  and the positive control no longer separated (10/10 against 10/10, one-sided
  Fisher p = 1.0), so that task bank cannot move a cut.

## What taking the decision cost

2026-08-12: 54 trials ($14.04) read beside 89 trials ($27.60) of the second task
bank. The premium per task over deciding unaided was $0.0021 for a weak decider
over a batch of nine, $0.0748 for a mid decider on one task and $0.2026 for a
strong decider on one task. Agreement with the same session's unaided choice, over
9 briefs, was 5/9, 8/9 and 9/9. A strong decider on one task paid the most and
changed nothing: its break-even was a correction rate of 77.6%, 93.8% or 104.7% at
a weak-tier pass rate of 1.0, 0.8 or 0.7. This is the reading behind a choice that
calls no model and pays no such premium.

The error did not run one way. On one task (weak 0/5, mid 0/5, strong 5/5) the
score escalated and still fell short. Whether the score routed better than
unaided judgment was never measured. Of 9 arms, 6 routed one shared brief
differently alone than inside a batch of nine (3 repeats on one brief).

## What a gate caught

- *2026-08-12, 89 trials:* 63 passes and 26 failures. The project's own suite
  caught 0 of the 26. That task bank is rich in tasks whose fix lies outside what
  the suite covers, so the figure belongs to those shapes.
- *2026-08-11, 30 trials per arm:* one model wrote a regression test in 70% of
  its trials, four others in 0 to 3%.
- *2026-09-03, one task bank, 16 trials per arm, one task shape and one defect
  class.* The endpoint was that all six held-out checks pass. Weak implementers
  under a per-change independent gate: 16/16, Wilson 95% [0.81, 1.00]. Mid
  implementers on the project's own suite alone: 2/16, [0.03, 0.36]. Mid
  implementers with the gate: 14/16. On an earlier version whose prompts spelled
  the rule out, every cell was clean (3/3 in all eight), so the effect needs a
  brief that leaves something to infer.

## Effort and fix rounds

Six tasks of one programme, 2026-09-20. "Agreement" means the task's correctness
was agreement between two independent statements of one rule.

| Task | Score | Model and effort | Fix rounds | Agreement |
|---|---|---|---|---|
| A | 50 | Sonnet, medium | 2 | not classed; a stale copy was among its findings |
| B | 73 | Opus, medium | 3 | yes |
| C | 88 | Opus, high | 1 | yes |
| D1 | 60 | Opus, medium | 0 | no |
| D2 | 96 | Opus, high | 1 | yes |
| E | small diff, not scored | Sonnet, medium | 2 | yes |

Observations, not a calibrated threshold. They are why `measure.md` keeps
agreement work out of `economy`.

Haiku 4.5 accepted the effort setting and ignored it (measured 2026-09-13).
Whether effort changes a run on Haiku 5.5 was not measured. On 2026-09-26, before
the launch tool took an effort, 110 of 127 agent launches inherited `xhigh` or
`max` from their session.

## Strong verifiers

Strong verifiers that were given the finder's evidence acted as second finders,
not only as filters of false positives. On 2026-10-06, Opus verifiers over 8
auditors and 4 gap checkers found 2 defects the auditors had missed and refuted
or downgraded 4 overstatements. The same day an Opus challenger separated a
confounded cause in another strong model's diagnosis, and stakes-routed Opus
reviewers found the 2 substantive defects of a batch of public diffs. On
2026-09-20, blind Opus verifiers found all 16 major defects of the day with every
automated check green. These readings supported "verifiers always strong". The
review class now follows the cost of error, and `class_floor.review` is the key
to change if that proves too low.

## Cost per trial

Mean cost of a trial on 2026-10-25 at effort high: Haiku 5.5 $0.010, Sonnet 5.5
$0.095, Opus 5.5 $0.21. A small-prompt baseline on a Fable model was $0.29 and is
not comparable. A large prompt at effort max ran 5 to 10 times that.

## Lineup changes

| Date | Change |
|---|---|
| 2026-08-11 | strong was pinned to a model no longer served; corrected |
| 2026-09-05 | frontier to Fable 5.1. Two price copies outside this skill had carried the price of an older Sonnet since 2026-08-11, so mid-tier estimates were 50% high |
| 2026-09-26 | strong to Opus 5.5, at a lower price than Opus 5. The launch alias had already been serving it: an alias follows the harness, not the table |
| 2026-10-08 | weak to Haiku 5.5 and mid to Sonnet 5.5; both aliases measured that day |
| 2026-12-25 | mid to `claude-sonnet-5-6`, strong to `claude-opus-5-6` and frontier to `claude-fable-5-2`, as the platform's model overview lists them; weak stays. Fable 5.2 lists at four fifths of the price of Fable 5.1, so a price copy keyed by family is 25% high for it; the other two kept their price. What each alias resolves to was not measured for the three, and the copies elsewhere were not walked: `last_reviewed` moves with the release that carries these rows |
