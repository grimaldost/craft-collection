# ADR-0014 - Eval runners: one runner per harness, behind one interface

- **Status:** Accepted
- **Date:** 2026-12-20
- **Supersedes:** ADR-0006

## Context

ADR-0006 put an `AgentRunner` seam in front of the evaluation scripts, with the
`claude -p` runner (`evaluate-skill/scripts/claude_runner.py`) as its only
backend, and left a second backend as named follow-up work. It also kept
portability claims phrased as measured on Claude Code only.

The toolkit's hooks, skills and rules are now designed to run on opencode
through toolframe's bridge, and are being measured there. The question
ADR-0006 deferred is now concrete: whether a skill's description triggers, and
whether a skill's guidance is followed, on a harness other than Claude Code. The answer cannot come from the Claude Code
runner, because what an evaluation measures is the harness's own behaviour: how
it lists skills to the model, how it loads one, what it puts in context.

## Decision

- **The runner interface stays the seam.** An evaluation asks a runner to
  spawn a prompt in a clean context, with the skills present or absent, and to
  return the parsed run: which skills were activated, and the result.
- **Each harness gets its own runner implementation,** which starts that
  harness's own headless mode, in an isolated home, and parses that harness's
  own event stream. The `claude -p` runner remains the first. A runner reports
  what it could not observe (a harness that does not log skill activation, for
  example) as unobserved, never as a negative.
- **A runner for another harness is built when a measurement needs it,** not
  before, and it is built next to the harness's launcher, whichever project
  owns it, so an evaluation never starts a harness against a real user home. This decision
  states the direction and builds nothing: no runner, no change to the existing
  one, no change to a dataset.
- **Claims keep their measurement scope.** A sentence that says a skill works on
  a harness names the harness and the evaluation that showed it. Until a runner
  for that harness has run the suites, the sentence says it is designed to work
  there and measured on Claude Code.

## Alternatives considered

- **One generic runner that detects the harness.** Rejected: harnesses differ in
  their headless flags, event streams and skill discovery, so a single parser
  would be a table of special cases with no tests that pin any of them.
- **Build the opencode runner now.** Rejected: no evaluation is waiting on it,
  and an unexercised parser ships unverified code, the reason ADR-0006 gave for
  waiting.
- **Measure other harnesses through the bridge's hook records instead.**
  Rejected: those records show that a hook ran, not that a skill was chosen or
  followed, which is what the evaluations ask.
- **Drop the measurement requirement for other harnesses.** Rejected: it
  contradicts the repository's evidence discipline.

## Consequences

- The Claude Code runner and its tests are unchanged, and so are the datasets;
  a second runner can reuse both because they speak only the interface.
- Comparisons across harnesses become possible per skill, with the caveat that a
  harness's different skill listing is part of what is measured.
- Each new runner brings isolation work (a scratch home, no real credentials, a
  stub or a bounded model) that a Claude Code runner did not need to the same
  degree. That cost is paid when the runner is built.
- The sealed holdouts stay sealed: a new runner reads them only through the
  evaluation entry points, as the existing one does.
