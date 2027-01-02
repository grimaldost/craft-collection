# Changelog — humblepowers

Notable changes to this plugin. Bump the `version` in `.claude-plugin/plugin.json`
with each release. History before 0.3.2 lives in git (`git log -- plugins/humblepowers`):
0.1.0–0.3.1 covered the initial five-skill port, the `planned-execution` skill (0.3.0),
and the honest-cross-tool-references + MIT-license pass (0.3.1).

Tags start at 0.13.0; earlier versions were released before this plugin's releases were
tagged.

## [0.20.2] - 2027-01-02

### Security

- **No file of the folder that is open chooses the Python, or the uv settings, of the dispatch
  hook**: not a `.venv`, a `.python-version`, a `uv.toml` or a `pyproject.toml`. Its command in
  `hooks.json` now names the plugin's folder to uv, with `--directory`, and the script starts
  there. Update the plugin and restart the session. If you registered the hook by hand, add
  `"--directory", "<path of the plugin>", "--no-env-file"` right after `"run"` in its `args`.
- **For callers:** the variables of your session still count: an activated environment
  (`VIRTUAL_ENV`) and the `UV_*` ones. The hooks read no environment file, so `UV_ENV_FILE` has
  no effect on them. A relative path in `UV_PYTHON`, `UV_CONFIG_FILE`, `UV_PROJECT`,
  `CLAUDE_PLUGIN_DATA` or `HUMBLEPOWERS_DISPATCH_STATE_DIR` now starts at the folder of the
  plugin: write it whole. In the first three, a path that uv does not find there makes the hook
  fail, and that blocks prompts.

### Fixed

- **An event that names no folder is read in `CLAUDE_PROJECT_DIR`**, and only without it in
  the folder of the process, when the router leaves the names of the folders out of a
  prompt. The event's `cwd` still wins.

## [0.20.1] - 2026-12-27

### Fixed

- **choosing-models:** `models.toml` names the models now served: Sonnet 5.6 in the mid
  tier, Opus 5.6 in the strong one and Fable 5.2 in the frontier one, in place of Sonnet
  5.5, Opus 5.5 and Fable 5.1. Haiku 5.5 stays in the weak tier. Names, prices and default
  efforts were read from the platform models overview on 2026-12-27; the harness aliases
  `opus`, `sonnet` and `haiku` were read from the model id recorded for spawned agents, and
  `fable` was not measured. No threshold moves. The calibration runs and the cost rows are
  still of the 5.5 models, and the rows say so. The effort reference now says that the mid
  tier's model, like the strong tier's, takes `medium` when a direct request omits the
  effort. The Sonnet 5.6 and Opus 5.6 notes say that a forced `tool_choice` returns a 400.

## [0.20.0] - 2026-12-25

### Changed

- **brainstorming:** step 1 now reads the source of everything the design asserts or
  asks about: ADRs and invariants, the code of each repository it will change, and the
  current text of any rule it says exists (T296a). Taken out to pay for it, the body
  being at its 560-word baseline: "Explore the current structure before proposing
  changes" at the start of "In existing codebases", which step 1 now covers (following
  the existing patterns stays), and the asides "stated once", "rather than forcing
  strict serialization" and "reasoning and edits are more reliable when files are
  focused". No step or gate is removed.
- **verification-before-completion:** the "Delegated work done" row and section now
  cover another actor's report by any channel (a subagent, a peer session, a
  workflow's summary), and a new row covers a claim handed on or recorded, a
  recommendation about existing work included (T395a). A new row covers an operation
  applied, read back on each target the request named, and "Requirements met" is
  checked against the request in the user's words and the plan (T331a). "Artifact
  ships right" covers generated output (SQL, a script, a query or infrastructure plan)
  that is new or changed in behavior, so an edited comment asks for no run: it is run
  once, on its real target only if it is read-only or the user asked for that run,
  else on a throwaway copy or as a dry run, and the claim says which (T109a). Because
  the request decides, a run the user asked for may go straight to the real target:
  the row does not ask for a copy or a dry run first, even when the run cannot be
  undone. Nothing in the whole skill authorizes an operation: unless the user asked
  for that run, it stays a proposal, and asking for a script is not asking to run it.
  A production backfill nobody asked for is proposed even when a snapshot could undo
  it, as in "Irreversible operations" of `data-engineering-discipline`, and a release
  the user asked for is not sent back as a proposal. Step 4 of the gate has a third
  outcome beside confirmed and refuted, for every row: a check that was not run is
  stated as not run, with the reason, which is neither "done" nor leave to skip a
  check that could run. A report with no diff is checked at its artifact, its raw
  output or the source it cites, not at the report itself.
- **Not measured:** no row this release adds or widens has a false-positive reading:
  neither the two new ones ("Claim handed on or recorded", "Operation applied") nor
  the three widened ones ("Delegated work done", "Requirements met", "Artifact ships
  right"). "Artifact ships right" weighs most, because it gained an obligation to run
  something. They rest on field reports. The experimental arm,
  `evals/arms/verification-vnext/`, asks for that reading of its own rows, because
  "requires" rows on a rigid skill over-triggered once before; the same reason applies
  to these five. The arm's README names them, and now marks the arm stale: it was
  built from an earlier body and has to be rebuilt from this one before it is run.
- **Left out of T395a:** the row also asks for a wider description. The description
  does not change here, because a trigger change needs a trigger measurement and none
  was run; until then the skill may not load where someone only records a figure or
  hands on a command.
- **verification-before-completion, `references/evidence-fabrication.md`:** a
  delegation that expects a proof asks for the exact command that produced it (T95a),
  and a pipe into `tail`, which hides the command's exit code unless `pipefail` is
  set, is replaced by the whole output saved to a file (T71b).
- Taken out of the `verification-before-completion` body to pay for the rows, the body
  staying within its 800-word baseline: the section "Wording that signals an
  unverified claim" moved to the evidence reference, which the body names for it; the
  end of "Boundaries" that repeated the bug-fix rule; the three examples of a check
  that tests nothing, now in the reference beside the detection signals for a
  fail-open gate; stated reasons and restatements ("mechanism outlasts intention",
  "is how a fixed bug comes back later", "however 'obvious' the fix", beside "even a
  one-line fix", which stays, "Evidence before claims", "not a remembered result or
  partial check", which the table's rows say, a true "still failing" against a false
  "done", "it may never build it", a regression test never seen failing, which the
  next section says of any verifier, "A check seen only green is indistinguishable
  from testing nothing", the reason behind the heading of that section, the list of
  channels in "Delegated work", which its row keeps, "not absolute zero" beside "zero
  net regression", that the requirements are re-read, which their row says as a
  line-by-line check, and, in "Boundaries", what the description
  already says: that designing what to verify is test-strategy work and that this
  skill governs the moment of claiming); and tighter wording of rules that stay, the
  bug-fix paragraph included. The three procedures that
  `evals/arms/verification-vnext/` displaces stay in the body.

## [0.19.0] - 2026-12-23

The dispatch hook reads the prompt-origin marker of a harness bridge. Minor bump: a payload
field the hook did not read before now changes what it does.

### Changed

- **choosing-tools:** `inject_dispatch.py` injects nothing and logs nothing for a payload
  whose `toolframe.prompt_origin` is `adapter`, a prompt the bridge sent itself. A payload
  marked `harness`, and one with no marker, as on Claude Code, is handled as before. A
  command a person ran (`command`) carries its command line as the prompt, which the hook
  already skips because it starts with `/`.

## [0.18.5] - 2026-12-20

Each harness-bound capability in the skills now states what the skill does where the
capability is absent. Patch bump: no routing rule, rubric axis or script changes, and
`skills/choosing-tools/scripts/` is unchanged.

### Changed

- **choosing-models:** where the harness has no spawn tool or per-spawn model setting, the
  (model, effort) pair goes into the brief or plan, and a run that cannot be told its model
  counts as inheriting the session's; the emission table says its Agent-tool and workflow
  rows apply only where those tools exist; `/refresh-models` names the skill to load where
  there are no slash commands.
- **planned-execution:** the implementer dispatch points to "Without subagents", which now
  runs each review as its own pass over the task text and the diff; plan mode is "where it
  exists"; the dispatch hazards name Claude Code for the worktree path and the background
  notification, and say what holds elsewhere.
- **choosing-models:** the description gained the parenthetical "(where the harness has them)"
  after "subagents or workflow agents", so `AGENTS.md` is regenerated.
- **choosing-tools:** the dispatch hook section says a harness with no prompt hook injects
  nothing and the procedure still runs.
- **refresh-models:** the manual-only flag is explained with its degradation (run it only on
  the user's request where the flag is ignored), and the models page is read through a
  web-fetch tool or a page the user pastes.

### Budgets

`scripts/word_budget.json` rises by the words added, a pure addition with nothing
displaced: choosing-models 786 to 833, choosing-tools 771 to 788, planned-execution 1029 to
1065, refresh-models 549 to 601. No reference budget changes.

## [0.18.4] - 2026-12-07

Two corrections and a removal in the `choosing-models` and `test-driven-development`
skills. Patch bump: no new routing procedure, and no rubric axis or rule moves.

### Fixed

- **choosing-models: Example 5 scores its structure under the coverage rule.** The worked
  example scored the structure line +10 against a rule that scores it under coverage. The
  line now ends at +0 and cites coverage, and the total and the axis points are both 13;
  the tier and the floor reading are unchanged. `test_scoring_rubric.py` now fails on a copy
  that puts the old +10/23 back.
- **choosing-models: an agent routed by stakes is not scored.** An agent in a review,
  verify, refute or design-judgment role, or one whose tier a declared default pins, is not
  scored. Its role, tier and reason are recorded in place of a score. The rule is per agent:
  in a mixed batch the implementers are scored. The word it costs is paid by the evidence
  clause of the single-task bullet in "Where the decision is taken", which is removed; the
  figures it carried (twenty un-routed dispatches that ran in lots of 4, 5, 6, 13 and 34)
  are recorded here. `test_stakes_exemption.py` guards
  the bullet.

### Changed

- **test-driven-development: the "retries failed operations" example moved out of the
  skill body.** The fenced Red-step example now sits whole in `testing-anti-patterns.md`,
  before the quick reference, and the step-1 section points at it. Step 3 no longer refers
  to the example. The body's word count falls and the ceiling in `scripts/word_budget.json`
  is lowered to match.

## [0.18.3] - 2026-10-27

Two documentation and data-text corrections. Patch bump: no behaviour changes, and no
router pattern or rubric threshold moves.

### Changed

- **choosing-tools: the router rules comment and the README say the router's recall figures
  are English-only.** The lexicon and the recall figures are English-only, and recall on
  prompts in another language is near zero by construction. No pattern changed.
- **choosing-models: the calibration note in `models.toml` describes
  `CLAUDE_CODE_SUBAGENT_MODEL` as the default model of unrouted spawns.** The floor verdict
  now names the variable by its mechanism instead of calling it a session-wide Sonnet floor
  on subagents; the verdict itself is unchanged.

## [0.18.2] - 2026-10-25

The `choosing-models` calibration record covers the 5.5 lineup. Patch bump: data and
documentation in `models.toml`, no change to the rubric or any threshold.

### Changed

- **choosing-models: `models.toml` records the 2026-10-25 calibration run on the 5.5
  lineup.** The run was 450 scored trials of Haiku 5.5, Sonnet 5.5 and Opus 5.5 at effort
  `high` as single-session ungated implementers, over the fathom banks `model-tier-v2` (Opus
  on it too) and `model-tier-v1`, under a plan frozen before it. No threshold moves. The cut
  verdict is inconclusive: the deciding rung, `fix-strip-unicode` (score 40), reads I for
  Haiku at 17/30, with Sonnet 1/15 and Opus 0/5 there. The floor verdict (whether a session-wide
  Sonnet floor on subagents, `CLAUDE_CODE_SUBAGENT_MODEL=sonnet`, is needed for these
  implementers) is LIFT: Haiku 5.5 read A (15/15) on every routed rung at the cut of 25 and
  on the near rungs. The plan limits it to Haiku 5.5 at effort `high` on that shape; it
  changes no setting by itself, the rubric's cross-shape and role floors are unaffected,
  gated PR implementers, gate runners and exploration agents stay unmeasured, and verifier
  and challenger roles stay strong. The bank is saturated (13 of 15 tasks at 100% on every arm
  that ran them) and its positive control no longer separates (Haiku 5.5 10/10 against Opus 5.5
  10/10, where Haiku 4.5 scored 1/10 in August), so it cannot move a cut.
- **choosing-models: the note that all recorded calibration predates the 5.5 lineup, and the
  "unmeasured" marks on the 5.5 rows' per-task cost, are replaced by this run's record.**
  `[meta].calibration` now says the three earlier runs predate the lineup and records the
  new one; the weak and mid rows' notes drop "per-task cost" from what is unmeasured (effort
  behaviour and context window stay unmeasured); `[typical_cost]` for the weak, mid and strong
  tiers becomes the per-trial list-equivalent cost measured on the model-tier banks, about
  $0.010, $0.095 and $0.21. `test_shipped_lineup.py` pins the new record in place of the old
  note.

## [0.18.1] - 2026-10-24

### Fixed

- **choosing-models: the emission reference no longer says an unrouted `agent()` inherits the
  session model with no engine-level cap** (2026-10-19 triage: T290a). It states the harness
  order a spawn's model follows (the call's `model`, the agent definition's `model` field,
  `CLAUDE_CODE_SUBAGENT_MODEL`, the session model) and that
  `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` is the engine-level cap, and keeps the rule that every
  routed call carries an explicit `model`.
- **refresh-models: `mirror_check.py` refuses a canonical older than the lineup shipped with
  it** (2026-10-19 triage: T291a). A canonical `models.toml` whose `last_reviewed` is older
  than the sibling `choosing-models/models.toml` prints `mirror walk CANNOT ANSWER` and exits
  2, where it used to hold every stamp to the stale date and report no findings. An equal or
  newer canonical, or an unreadable sibling, walks as before; the closing line names both dates.
- **choosing-tools: the dispatch hook skips wrapped subagent hand-backs and cross-session
  messages** (2026-10-19 triage: T292a). The synthetic-turn guard tested only two prefixes;
  it now also matches the hand-back, agent-message and cross-session markers in the first 500
  characters of the prompt, so these turns draw no hint and write no telemetry record. Records
  written before this release cannot be separated from human prompts.

## [0.18.0] - 2026-10-08

Minor bump: the weak and mid tiers move to Haiku 5.5 and Sonnet 5.5, the scoring rubric
gains two role floors, and the SubagentStop verification gate and the PreToolUse
spawn-routing hint are removed.

### Changed

- **choosing-models: the weak tier is Haiku 5.5 (`claude-haiku-5-5`) and the mid tier is
  Sonnet 5.5 (`claude-sonnet-5-5`).** Haiku 5.5 was released on 2026-10-07 and Sonnet 5.5 on
  2026-09-28; the platform model page lists Haiku 4.5 and Sonnet 5 as legacy (2026-10-07).
  The harness aliases were measured on 2026-10-08 by asking spawned agents for the model id
  their system prompt names: `haiku` resolves to `claude-haiku-5-5` and `sonnet` to
  `claude-sonnet-5-5`. The two rows' notes state only those facts, mark effort behaviour,
  context window and per-task cost as unmeasured, and point at the platform model reference
  for prices and limits. Haiku 4.5's accepted-and-ignored effort reading, its 200K context
  window and Sonnet 5's price and tokenizer note are no longer stated as facts about the
  current models; `references/emission-and-effort.md` keeps the Haiku 4.5 effort reading as
  dated history and says the weak tier's response to effort is unmeasured on Haiku 5.5.
  `[typical_cost]` says the weak and mid baselines were observed on Haiku 4.5 and Sonnet 5.
  `last_reviewed` 2026-10-08, `review_by` 2027-01-08. No threshold moves. A new
  `scripts/test_shipped_lineup.py` pins the model per tier.
- **choosing-models: the calibration record is marked as predating the 5.5 lineup.**
  `[meta].calibration` gains a note that all calibration recorded in `models.toml` predates
  the 5.5 models: the weak and mid rows now name models no bank has measured, and Opus 5.5
  was already uncalibrated. A note, not a re-measurement. `lineup_reconciled` gains the
  2026-10-08 entry.
- **choosing-models: an Agent-tool spawn passes `effort`.** Claude Code 2.1.292 (published
  2026-10-06) added an `effort` parameter to the Agent tool. `references/emission-and-effort.md`
  no longer says the Agent tool has no effort control or sends effort-sensitive batches
  through workflow `agent()` instead; it says to pass `effort` with `model`, and still counts
  the effort of a spawn that omits it as inherited. The emission table's Agent-tool row now
  emits `model` + `effort`.
- **choosing-models: two role floors in the scoring rubric.** A new section after the
  cross-shape floor in `references/scoring-rubric.md`: a fix round answering a review's
  findings, and a task that writes prose other people read in public (README, CHANGELOG,
  docs, PR or issue bodies), run at the mid tier or above whatever the score. The evidence
  is observations from the 2026-10-06/07 maintenance runs, where weak-tier fix rounds
  (scored 8 to 23) left defects and a weak-tier release task wrote process narration into a
  public CHANGELOG. Because they are observations, not calibration, the floors sit outside
  the score: like the context modifiers in `SKILL.md`, they act on the tier after scoring
  and change no points, base or floor of the score, which still never moves without
  calibration evidence. `SKILL.md` is unchanged (786 of 786 words), so the floors reach a
  decider who reads the rubric; a strong-tier session routing a single task skips the rubric
  and does not see them. The keyword shortcuts no longer list "update docs" as likely weak
  and open with a line saying they are a first guess the role floors still apply to. The
  rubric does not grow (1946 to 1940 words): the additions displace the provenance
  paragraph, the base-15 rationale sentence, a cross-shape paragraph and the last sentence
  of example 5's cross-shape bullet (both restated the trigger rule), the old lead-ins to
  the shortcuts and the scoring signals, the opening's "no external tool needed" clause, and
  part of the frontier note. `scripts/test_scoring_rubric.py` pins both floors, that they
  sit outside the score while `SKILL.md` keeps its calibration rule, and that the
  likely-weak shortcuts name none of the public surfaces the floor lists.

### Removed

- **The SubagentStop verification gate** (`verification-before-completion/scripts/subagent_gate.py`,
  off by default). In a placebo-controlled run of 2026-08-11 it scored 7/10 against a
  placebo's 7/10. Its variables `HUMBLEPOWERS_VERIFICATION_SUBAGENT_GATE`,
  `HUMBLEPOWERS_VERIFICATION_GATE_STATE_DIR` and `HUMBLEPOWERS_VERIFICATION_GATE_SKIP_MODELS`
  go with it, and so does its plugin README section, including that section's claim that no
  gate or placebo trial existed.
- **The PreToolUse spawn-routing hint** (`choosing-models/scripts/inject_spawn_routing.py`, on
  `Agent` and `Workflow`). There is no recorded instance of it changing a route. It
  false-fired on routed spawns: on every `Workflow` call until the 0.15.1 fix, on a spread of
  a routing helper until the 0.16.1 fix, and on two-level routing helpers after that (a
  2026-10-07 maintenance-run observation). Since Claude Code 2.1.292 (2026-10-06) the Agent
  tool takes `effort` natively, which removes the hint's reason to exist.
  `HUMBLEPOWERS_SPAWN_ROUTING_HINT` and `HUMBLEPOWERS_SPAWN_HINT_STATE_DIR` go with it, as do
  its plugin README section and the spawn-hint paragraph in
  `references/emission-and-effort.md`.
- **Both hooks' registrations.** `hooks/hooks.json` now registers the UserPromptSubmit
  dispatch router alone, and its description says so; `hooks/test_hooks_registration.py`
  pins that no SubagentStop and no PreToolUse `Agent` hook is registered. The root README's
  Hooks table loses both rows. An installed copy keeps running the old hooks until it
  updates to 0.18.0.

Not edited here, for another session: the legacy ids `claude-haiku-4-5` and
`claude-sonnet-5` are still live, among other places, in convoy (`src/convoy/core/governance.py`
`DEFAULT_TIER_MODELS`, `src/convoy/interface/scaffold.py`, `skills/convoy/SKILL.md`,
`README.md`, `docs/design/02-formats.md`) and in fathom (`src/fathom/smoke.py`,
`src/fathom/armingprobe.py`, `skills/fathom-eval/reference/arming.md` and
`recipe-guardrail-tiers.md`, `examples/data-root/scenarios/*.toml`,
`examples/data-root/README.md`, `docs/ledger-contract.md`). The mirror walk
(`refresh-models/scripts/mirror_check.py`), run against this release's `models.toml`, reports
one finding: convoy's `src/convoy/core/governance.py` does not carry the
`lineup synced 2026-10-08` stamp. The family-keyed price rows for haiku and sonnet in the
registered mirrors were not checked.

## [0.17.2] - 2026-10-07

Patch bump from the 2026-10-07 read-only review: one wrong script path, one stale hook
description, and `--help` on a check script.

### Fixed

- **`refresh-models` names `choosing-models/scripts/emit_lineup.py`** (review P7). The step
  said `scripts/emit_lineup.py`, which resolves to nothing under `refresh-models`; the script
  lives in `choosing-models`. The word count is unchanged.
- **`hooks/hooks.json` describes the dispatch and spawn-routing hooks as on by default**
  (review P1). The description said the dispatch hint was "silent unless
  HUMBLEPOWERS_DISPATCH_PROMPT_INJECT=1"; the guard in `inject_dispatch.py` returns early on
  `== '0'`, so the hook ships on and `=0` is the opt-out, as the README says. The verification
  gate's description is unchanged: it ships off.
- **`check_red_exception.py --help` prints usage and exits 0** (review P9). It read the flag as
  a skill directory and reported `--help\SKILL.md: not found`.

## [0.17.1] - 2026-10-07

Patch bump: the `planned-execution` reviewer prompts gain the APPROVE evidence bar (T43a).

### Changed

- **planned-execution/subagent-prompts.md carries the APPROVE evidence bar** (2026-08-11
  triage: T43a). A new section above the reviewer templates, applying to both, lists what a
  reviewer runs and shows before APPROVE: the gate's own invocation, an adversarial mutation
  that turns a test red, an independent recompute of any stated number, and a reproduction
  (with its cost) of any reported defect. The orchestrator adds it to each reviewer prompt.
  The bar ships in the plugin because the installed plugin does not carry the repository's
  `CONTRIBUTING.md`, which holds the fuller text under "Reviewing a pull request". The file
  is a reference, not a `SKILL.md` body, so no word budget moves; the reviewer templates
  themselves are unchanged.

## [0.17.0] - 2026-10-07

Minor bump: brainstorming gains a sanctioned branch for autonomous sessions and a required decision-log read, and the mirror walk gains a `sweep_roots` registry field (T21a, T21c, T101a).

### Added

- **refresh-models: the mirror walk sweeps every repository that holds a site, and its
  closing line names the roots it swept** (2026-10-06 delta triage: T101a). A new
  top-level `sweep_roots` list in the mirrors file adds roots that every `[[retired]]`
  pattern searches besides its own `roots`. When the key is absent, the default is the
  repository root of every registered site (the nearest directory above it holding
  `.git`). `sweep_roots = []` opts out, and a sweep root that does not exist is a finding.
  A file under two overlapping roots is read and reported once, and the
  excluded-by-glob count now counts each file once instead of once per pattern and root.
  The walk lists each root once with `os.walk`, pruning `.git`, `node_modules` and the
  other skipped directories before descending. The per-pattern `rglob` listed them in
  full first: on one real registry, a naive repository-wide sweep took 89 s, and this
  walk takes 3.6 s (the previous narrow walk took under 1 s).
  **Consumer impact:** on that registry (10 sites, 4 retired patterns, 3 excludes, 4
  default repository roots) the walk goes from 0 findings to 24, all in historical
  records: CHANGELOGs, an ADR, a backlog, dated reports and test fixtures. A registry
  like it needs `[[exclude]]` globs for those, or an explicit `sweep_roots`, after this
  release. `references/mirrors-file.md` documents the field, its default and that
  trade-off. Seven new tests in `scripts/test_mirror_check.py`. Six were watched red
  against the previous script, and the seventh pins that a site in no repository adds
  no root. Review of the change found that a `sweep_roots` written as a bare string was
  iterated one character at a time, naming `/` and `C:` and sweeping a whole drive, and
  that a relative entry resolved against the working directory. The walk now exits 2
  with `CANNOT ANSWER` unless `sweep_roots`, and each `[[retired]]` `roots`, is a list of
  absolute paths; three further tests pin it (the string case was watched red by hanging
  until killed). A blind re-review then found that resolving each root before the walk
  changed behaviour even with `sweep_roots = []`: a `[[retired]]` root reached through a
  symlink, junction or mapped drive was listed, matched against `[[exclude]]` globs and
  reported under its target path, so an absolute exclude written against the registered
  path stopped matching. Each root is now walked and reported under its registered
  spelling, and the resolved path only keys the overlap check; a test with a link as the
  `[[retired]]` root, `sweep_roots = []` and an absolute exclude was watched red first.

### Changed

- **brainstorming: step 1 reads the area's decision log, and step 3 has a branch for
  autonomous sessions** (2026-10-06 delta triage: T21a, T21c). Step 1 now names the area's
  ADRs and invariants as part of exploring context, and says a conflict with an
  Accepted invariant is raised, never softened. Step 3 says what to do with no user
  mid-task: fold the questions and the section confirmations of step 5 into the proposal
  awaiting approval (options, recommendation, open questions), so step 5's "confirm each
  section" does not stall an autonomous run. The branch is stated once and leaves the gate
  as it was: implementation still starts after the user approves, and the recorded
  proposal is what they approve. Paid for by removing `## Working principles` (44 words), whose items
  restated steps 3 to 5 except two; those two now close step 5 as one 10-word sentence,
  "Cut unneeded features; go back when it stops making sense." The new clauses and that
  sentence fit in the freed words, so the body stays at 560 words against its 560
  baseline, with no budget bump.
- **choosing-models: agreement work keeps the `high` effort default, and the evidence for it
  is recorded** (T96a). The effort reference now says the "mechanical, tightly scoped" row
  does not cover work whose correctness is agreement between two independent statements of
  one rule (two readers of one domain rule, a pin and its vocabulary, a docstring promise and
  its binding, a mirror and its source): that work keeps `high` at any tier and any diff
  size. `models.toml` gains one `[meta]` key, `effort_observations`, holding the six-task
  table behind it (2-3 fix rounds at `medium` on both tiers where the obligation applied,
  1 at `high`) and a later directional note; no threshold or rubric point moves. The key is
  above the first `[[models]]` block, so `emit_lineup.py` and `lineup_check.py` do not read it.
- **choosing-models: an Agent-tool spawn's effort is counted as inherited, and effort-sensitive
  batches go through workflow `agent()`** (T106a). The no-knob paragraph of the effort
  reference now says an effort read from an Agent-tool spawn is the session's, not a chosen
  value, citing the 2026-09-26 measure (110 of 127 spawns inherited `xhigh` or `max`, 46 of
  them sonnet), and sends mappers, verifiers and triage batches through `agent()`, which
  carries effort. Reference prose only; no body words change.
- **choosing-models: `models.toml` records the first measured point against the oracle
  discount, and that strong-tier verifiers act as second finders** (2026-10-06 delta triage:
  T69b, T105a). `[meta].oracle_discount` gains the 2026-09-03 reading, re-derived from the
  bank's ledger rows: on bank multiagent-composition-v2 (n = 16 per arm), weak-tier
  implementers under a per-PR independent gate were 16/16 held-out-clean, Wilson 95%
  [0.81, 1.00], against 2/16, [0.03, 0.36], for mid-tier implementers on their own suite
  (14/16 for mid with the gate). It also records that the effect vanished on bank v1, whose
  prompts spelled the rule out, and names the test that decides it: the tier x oracle
  crossing on iteration 2's harder bank. A new `[meta]` key, `verifier_observations`,
  records that strong-tier verifiers and challengers handed the finder's evidence found
  defects the finders missed (2 in one audit, which also refuted or downgraded 4 mid-tier
  overstatements) and separated a confounded cause, citing the reports by stem with their
  counts. Both are evidence, not calibration: no threshold, tier or rubric point moves, and
  this change touches neither `[thresholds]` nor any `[[models]]` block. The new
  `scripts/test_meta_evidence.py` pins both records and recomputes the two Wilson intervals
  from their counts; watched red against the previous file, green on the new one.
- **skill-authoring: the shipping-gate reference says when to stop tuning and how to read a
  resealed holdout** (2026-10-06 delta triage: T18c, T20d). Zero movement at an A/B design
  able to detect it points at the dataset or selection context, so tuning the description
  stops and the layer escalates; it sits beside the existing worked example of a design that
  could not detect movement. A reseal A/B's two reads taken after the fix comply with "never
  consulted while tuning", and a read that feeds a further edit turns the holdout into dev
  data. The content landed in `references/shipping-gate.md` with no body words.

### Fixed

- **choosing-models: the weak tier's effort flag is accepted and ignored, not rejected**
  (T81a). `models.toml` said Haiku 4.5 errors if an effort parameter is set; measured on
  2026-09-13, `claude -p --model claude-haiku-4-5 --effort low` exits 0 and so do two
  governed spawns at `effort=low`. The note now says so, scoped to those surfaces (direct API
  behaviour is unmeasured), and the effort reference says the weak tier has no effort
  dimension instead of "no effort knob at all". The new
  `scripts/test_effort_guidance.py` pins the three corrections and the `[meta]` key; watched
  red against the previous files, green on the fixed ones.
- **choosing-models: the scoring rubric's adjustment range is stated correctly, and the
  clamp is stated** (T117a). The heading read "-15 to +10", but the table's three negatives
  and three positives give -15 to +15. A sentence under the tier table now says an additive
  total above 100 is read as 100 and one below 0 as 0, which changes no tier; the maximum is
  125 and the minimum 0, so only the upper clamp can bind. The new
  `scripts/test_scoring_rubric.py` recomputes each axis heading's range from its table and
  checks the clamp sentence and its two totals. Watched red against the previous file (the
  adjustment heading and the missing clamp), green on the fixed one. No body words change.
- **choosing-models: the workflow spawn hint no longer says that agents it cannot read
  inherit the session tier** (T93c). The hint counts `agent()` calls whose model the hook
  cannot see, and that includes calls routed at run time through a lookup table
  (`{ ...R(id) }` where `R` indexes a table) or a ternary (`{ ...(fast ? A : B) }`). The
  lead said "so those agents inherit this session tier", which was false for them; it now
  states the inheritance as a condition: any of them that passes no model inherits it. Only
  the message changed. Counting, firing, the cooldown, the Agent-tool lead and the
  fail-open paths are as they were. A new test pins the count on both shapes and rejects
  the old claim; watched red against the previous wording, green on the new one.

## [0.16.2] - 2026-10-06

### Changed

- **refresh-models: the calibration bullet no longer names a document an installed copy
  cannot reach.** The guidance-affecting bullet cited fathom's recalibration playbook as its
  example, and that playbook now lives in the maintainer's private data repository. The
  example is dropped; the rule it illustrated is unchanged.

## [0.16.1] - 2026-09-26

### Changed

- **choosing-models: the strong tier is Opus 5.5 (`claude-opus-5-5`).** A lineup-only
  refresh: the successor in the same line, at a lower price ($4/$20 against $5/$25), so the
  tier's cost only falls and no threshold moves. The harness aliases were measured by asking
  a spawned agent for its model id: `opus` already resolved to Opus 5.5, so strong-tier spawns
  had been running it while the table still named Opus 5 — the table is what a series-file or
  direct-API author reads. `models.toml` also records that the platform reference still marks
  Opus 5.5 as launching, that it defaults to `medium` effort (one level below Opus 5),
  cannot disable thinking, and rejects forced `tool_choice`;
  that `haiku` resolves to the dated `claude-haiku-4-5-20251001`; and that family-keyed price
  fallbacks now meet a family with two live prices. `last_reviewed` 2026-09-26, `review_by`
  2026-12-26. `references/emission-and-effort.md` says where an omitted `effort` now lands:
  the model's default (`medium` on the strong tier) for a series file or direct API request,
  the session's effort for a workflow `agent()`.

### Fixed

- **choosing-models: the spawn hint no longer reports routed workflow agents as unrouted**
  (T93b). An `agent()` call whose options spread the result of a call — `{ ...route(id) }`,
  the shape a scored batch emits — counted as naming no model, and the hint said those agents
  "inherit this session tier", which was false. A spread of a call now counts as routed when
  the callee is defined in the same script (an arrow or a `function`) and the object it
  returns names a model; a helper the hook cannot see, a factory that sets no model, or an
  expression that is not a single call keeps the hint, as the file's rule "unsure must not
  become silent" requires. Also: a later empty `model` (`{ ...routed, model: undefined }`)
  now undoes an earlier routed spread, since the last key wins in an object literal.
  Measured: over 272 real workflow scripts, 270 read the same as before and the 2 that
  changed are the motivating shape; of 31 adversarial cases, the only changes are that one
  (fixed) and the `model: undefined` override (now hinted).

## [0.16.0] - 2026-09-19

`test-driven-development` sanctions one recovery path the Red step previously
left unaddressed: for a **non-executable** artifact whose change preceded its
test, restoring the artifact's previous version, watching the new assertions
fail against it, and restoring the change now counts as a watched red. Code
is unaffected — running new tests against old code is still not a substitute,
and code that preceded its test is still deleted and redone test-first. Minor
bump: new sanctioned behavior in the skill body, no removal.

### Added

- **Red-step exception for non-executable artifacts.** Documentation,
  templates, prompt or directive text, and configuration read as data can
  reach a watched red by restoring the artifact's prior version from version
  control instead of a delete-and-redo rewrite. A triage owner decision
  (2026-09-19) drew the boundary after a session recovered a red for a
  documentation change by running new tests against the artifact's committed
  history, which the skill's bright line had not distinguished from doing the
  same to code. A new docs-truth check
  (`test-driven-development/scripts/check_red_exception.py`) guards the
  wording and the code boundary against a later edit dropping either half.

## [0.15.1] - 2026-09-19

The spawn-routing hint stops firing on every `Workflow` call. Patch bump: a
fix to a hook that shipped in 0.15.0. (A 2026-09-17 feedback report from a
batch dispatch: one Workflow with eight `agent()` calls, each passing `model`
and `effort`, still drew "This spawn names no model".)

### Fixed

- **`inject_spawn_routing.py` reads the Workflow script.** The predicate read a
  top-level `model` field, which the Workflow tool never has — routing lives in
  the script, per `agent()` call — so it fired on every workflow, routed or not.
  A signal that fires on every script trains the reader to ignore it, which
  removes the protection for the unrouted script it exists for. On `Workflow`
  the hook now reads the script (inline `script`, or the file at `scriptPath`,
  resolved against the session's `cwd`) and fires only when at least one
  `agent()` call names no model; the hint then says how many of how many. The
  scan blanks strings, template text, comments and regex literals before
  matching, so a prompt that mentions `agent(` or a comment that mentions
  `model:` changes nothing; only a top-level `model` key counts, so a schema
  property named `model` or a `meta.phases` entry routes nothing; and shared
  options passed as a `const` or through a spread are followed. Unsure stays
  loud: a script it cannot read or parse, a saved workflow launched by name, a
  nested `workflow()` call, and options it cannot resolve all keep the hint.
  The `Agent` path is unchanged. Over 240 workflow scripts persisted by past
  sessions on the maintainer's machine, every one parsed; 170 name a model on
  every call and now pass silently, where the old predicate fired on all 240.

## [0.15.0] - 2026-09-13

`choosing-models` gets a trigger at the moment it governs. Minor bump: a new
hook ships on, the dispatch router gains a routed skill, and a skill body's
reference material moves out from under it. (2026-09-13 consolidating triage:
cluster T68, and the T84a consolidation it rides on.)

The failure this answers is the most expensive in that corpus by an order of
magnitude. `choosing-models` took **zero** invocations across a 40-hour,
139-subagent programme, against a written owner instruction transcribed verbatim
three times and repeated in the anchor's every cursor block — 198 textual
mentions, zero loads — with 65% of output and 81% of uncached input left at the
top tier. Twenty frontier-tier subagents in one day ($14.48, ten of them
mechanical rewriters); 23 more the next, killed by the owner mid-run. The
content of the routing policy was confirmed correct wherever it was applied.
Prose had already failed against the strongest instruction channel available, so
this round is the rung below it.

### Added

- **`choosing-models/scripts/inject_spawn_routing.py`** — a `PreToolUse` hook on
  the spawn surface (`Agent`, and `Workflow` where the harness has one). It
  fires only when a spawn names **no** model: that field is present in
  `tool_input` only when the caller passed one, so its absence is exactly the
  inheritance the hook exists to interrupt, and a routed spawn is left alone. It
  emits at most once per session per ten minutes, so a 54-item fan-out costs one
  reminder instead of one per agent — the only shape that scales with a batch.
  Advisory by construction: `additionalContext` with no `permissionDecision`, so
  it never changes whether a tool call is allowed. The block names the
  activation test and the batch counter-rule and points at the skill; it does
  not restate the tier thresholds, because `models.toml` owns those and a second
  copy inside a hook is the drift this pack pays for elsewhere. Ships **on**;
  `HUMBLEPOWERS_SPAWN_ROUTING_HINT=0` is the opt-out. Worth knowing: context
  added during a turn reaches the model's next turn, so the hint does not stop
  the spawn that triggered it — it stands in front of the rest of the batch.
- **`choosing-models/references/emission-and-effort.md`** — the effort-defaults
  table, the emission-surfaces table and the staleness-tripwire mechanics,
  moved out of the body. Reference rather than decision: read when writing a
  tier out, not while deciding one.

### Changed

- **`router_rules.json` v4 routes `choosing-models`.** The skill had no row at
  all, so the one lexical mechanism this plugin ships could not name it — while
  `\bsubagents?\b` appeared in the file exactly once, as a *denial* on
  `context-handoff`: the spawn vocabulary removed a candidate and added none.
  The new row keys on spawn and tier vocabulary and deliberately not on bare
  model names, which belong to the platform's model reference and appear in
  every price and context-window question. Dev recall 7/8 with zero false fires;
  held-out precision 4/4 positives, zero near-miss fires. Both sealed sets are
  unmoved — adversarial 2/20 and recall-holdout nulls 2/28 are the same cases —
  and no existing skill's dev recall changed, so the row crowds nothing out of
  `max_candidates`. The `context-handoff` denial is untouched and still tested.
  Three denials drafted beside the surviving one were dropped after measuring
  that they bought nothing; a cost/price denial in particular would have
  silenced the batch-pricing prompts procedure step 5 exists for.
- **The single-task exception gains its boundary**: two or more agents
  dispatched in one decision are a batch, and the exception does not reach a
  batch. Twenty un-routed dispatches took their alibi from that bullet's
  unqualified breadth while the work ran in lots of 4, 5, 6, 13 and 34. The
  clause displaces that breadth rather than adding a second sentence beneath it,
  and the three reference blocks moved out above pay for it: body 1002 → 786
  words, with the baseline ratcheted down to match.

## [0.14.0] - 2026-09-05

The mirror walk stops being an instruction a reader performs. Minor bump: a
skill's step 6 changes what the operator must do, and two scripts join the
plugin's surface.

### Added

- **`refresh-models/scripts/mirror_check.py`** — the mirror walk as a command.
  Two arms: per registered site it checks the path still exists, that a
  `backlog` row or a `status` accounts for it, and that its freshness `stamp`
  equals the canonical `[meta].last_reviewed`; across the registered roots it
  greps for `[[retired]]` patterns, which is the arm that finds a copy nobody
  wrote down. Exit 0 clean, 1 on findings, 2 when the registry cannot be read.
  An absent registry stays correct behaviour and is now *reported* (`mirror walk
  SKIPPED`, naming the path it looked for) instead of leaving "nothing to walk"
  indistinguishable from "no registry" — the state that let two sibling
  estimators carry a superseded price for three weeks.
- **`choosing-models/scripts/emit_lineup.py`** — prints the resolved lineup for
  pasting into an execution artefact: a `model` line, a harness alias, or a
  `[governance.tier_models]` block. Every emission carries two dates, so a fresh
  emission off a stale table can be aged by the older one, and the stamp it
  writes is the one `mirror_check.py` verifies. Thresholds are never emitted:
  they are calibratable routing policy, not lineup.

### Changed

- **`refresh-models/SKILL.md` step 6 is an invocation**, and requires the
  script's closing line in the changeset verbatim, the SKIPPED case included.
  The skill keeps the half only it can do: deciding what each finding means in
  its own repository. Growth is 14 words, displacing the first half of the
  *source of truth is observable* guardrail, which restated steps 1 and 2 as a
  rule; step 1's list of reference sources is shortened to two.
- **`refresh-models/references/mirrors-file.md`** documents the fields the
  script enforces: top-level `canonical`, per-site `role`
  (`resolution-path` | `fallback` | `example` | `prose`, where
  `resolution-path` is reported as a finding by design) and `stamp`, plus
  `[[retired]]` and `[[exclude]]`. Records why the stamp is checked for equality
  rather than age: two clocks let a copy certify itself fresh.

## [0.13.1] - 2026-09-05

The 2026-09-05 lineup refresh: the frontier row moves to Fable 5.1, two model
facts land in `models.toml`, and the environment tripwire stops reading a dotted
successor as a snapshot of its predecessor.

### Fixed

- **`choosing-models/scripts/lineup_check.py` no longer accepts a bare api-string
  prefix as "the same model".** Only a dated snapshot (`-YYYYMMDD`) and a
  bracketed context-window variant (`[1m]`) count; `claude-fable-5-1` next to
  `claude-fable-5` now exits 1. The prefix rule kept the tripwire green through a
  lineup change, which is the one job it has. Regression test added.

### Changed

- **`choosing-models/models.toml`**: frontier `claude-fable-5` -> `claude-fable-5-1`
  (`Fable 5.1`; same tier, same price, Fable 5 noted as legacy); the Haiku row
  gains its two model facts (no `effort` parameter; 200K context against 1M on
  the other tiers); the Sonnet note records the $2/$10 price as confirmed
  permanent on 2026-08-31 instead of an intro window; `lineup_reconciled` stops
  claiming the family-keyed price copies are correct (they carried Sonnet 4.6's
  $3/$15 for three weeks - a price row is a mirror the walk has to check);
  `deciding_context` records that no frontier decider arm was measured.
  `last_reviewed` 2026-09-05, `review_by` 2026-12-05.
- **`choosing-models/SKILL.md` § Effort defaults**: `xhigh` is no longer described
  as a strong-tier knob (Sonnet 5 exposes it), and the weak tier is named as
  having no effort knob at all.

## [0.13.0] - 2026-08-28

`planned-execution` takes ownership of what an in-session subagent is told, and
`skill-authoring` gains the two rules a wave of failed evidence asked for. Minor
bump: one skill's boundaries move and two shipping requirements change what an
author must do. (2026-08-28 cross-cutting triage: T55a/T55b/T55c, T56a, T46c.)

### Added

- **`planned-execution/references/dispatch-hazards.md`** — the environment
  traps that bite a delegated step, moved out of a body that was one word from
  its ceiling and grown from two entries to four.
- **`skill-authoring/references/shipping-gate.md`** — the two harness-ungateable
  skill classes, the worked example of a threshold that could not move, and the
  measured record behind the register rules.

### Changed

- **In-session subagent doctrine belongs to this skill, not `context-handoff`
  (T55a).** A field report proposed landing it in `context-handoff`, whose own
  description routes in-session parallel work to the Task tool and scopes itself
  to briefs crossing a boundary the harness will not bridge — the one sibling
  whose negative space excludes the case. `planned-execution` already ships the
  implementer template a spawn brief inherits and a section of hazards of exactly
  this genre. Boundaries now says so in a line.
- **The implementer template says to run gates synchronously (T55a).** A
  subagent that backgrounds a long gate and ends its turn waiting is never woken:
  the completion notice wakes whoever spawned it. Five occurrences in one session
  on 5-15 minute suites, about six manual resumes; zero recurrences once the
  instruction was in the prompt. The rule sits in the template, where it binds
  the agent that executes, rather than in the body, which is read by whoever
  plans. Replaces "Run the commands; show their output" — no new bullet.
- **The strip-on-save note was describing a hazard this stack cannot produce
  (T55c).** It warned about a format-on-save hook that strips unused imports,
  while `engineering-discipline`'s hook deliberately excludes the import-removing
  autofix and a test guards that exclusion. The hazard it *does* create —
  rewriting the file's bytes, so a patch keyed to remembered text misses — was
  unnamed. Now stated as one cause with both consequences. A correction, not an
  append.
- **The isolated-worktree sibling trap (T55b)**, folded into the existing
  worktree note rather than added beside it: a per-agent worktree nests at
  `repo/.claude/worktrees/<agent>/`, so `../sibling-repo` resolves inside it.
  Declare it in the brief; do not reach for a junction or a bulk copy — observed
  once as a classifier refusal followed by the same thing done another way.
- **A step whose executor is not the reader says so (T56a).** "Write each
  reviewer's output to disk as it lands" reads as operator advice; a reader
  building an automated panel implements the surrounding structure and drops the
  step, and the evidence it existed to preserve is gone. Judgment-bound, no
  mechanism reaches it, so this is prose — sharper prose, in the section that
  already separates the layers.
- **A registered threshold states what the design can detect (T46c)** — the
  maximum movement attainable at the planned repeat count, and its p, computed
  before the run. A description edit shipped against a bar it could not reach:
  the target query moved 1/3 to 1/3 while the maximum at 3 repeats carries p
  about 0.4, so a failed edit and a design incapable of succeeding left the same
  record and $9.97 bought a result that answers nothing. Now requirement 5.
- Ceilings ratcheted to measured counts: planned-execution 1069 -> 1029,
  skill-authoring 1307 -> 1277.

### What paid for the new prose

`planned-execution`: two hazard notes became a one-line pointer, which is what
funded the ownership line in Boundaries and the folded worktree clause.
`skill-authoring`: the two harness-ungateable classes and the whole Evidence
section moved to `references/` — provenance and rare-path detail, read by
everyone and operative for almost no one.

## [0.12.0] - 2026-08-12

`choosing-models` learns where a routing decision belongs. Three calibration
cycles asked whether the rubric's score predicts the right tier; the 2026-08-12
fathom wave asked what *asking* costs, and found that the cost of consulting the
rubric and the usefulness of consulting it both track the deciding context and
run in opposite directions. The skill now settles that before any scoring
happens. Minor bump rather than the 0.9.1 patch precedent: this changes what the
skill tells you to do, not only how it says it. No threshold moved, no scoring
mechanic changed, no lineup edit — see below for why the same wave does **not**
license those.

### Changed

- **A deciding-context rule, ahead of the procedure (`choosing-models`).** A
  strong-tier session routing a single task skips the rubric — it lands on the
  tier it would have chosen unaided, at the highest price of any deciding
  context. Scoring is for batches, taken at the weak tier, where the fixed cost
  amortises and where the scoring is the only thing that changed a decision at
  all; and because that is also where the rubric was seen misapplied, an emitted
  tier is checked against the thresholds rather than taken as given.
- **The oracle-coverage discount asks whether a gate sees the failure at all**,
  not only whether the failure is diagnosable at the discounted tier. Where the
  fix site sits outside the shipped suite's coverage, that suite caught none of
  26 measured failures — so on exactly the task shapes the rubric's cross-shape
  floor fires on, a discount presuming the failure will be caught buys nothing.
- **`models.toml` provenance** carries the wave as `[meta] deciding_context`,
  with the measured premiums and agreement rates, an explicit record of what the
  evidence did *not* license, and the four questions it leaves open. The
  `oracle_discount` entry takes the silent-failure count; the `calibration` entry
  drops its stale "designed and unrun" reading of the tier-separating bank, which
  has since run in part.

### Removed

- **The cost-caveats bullet from the skill body.** Two of its three clauses were
  already in `models.toml` verbatim (the tokenizer caveat on the `mid` row, the
  5–10× large-prompt multiplier in `[typical_cost]`); the third — cheaper is not
  faster wall-clock — moved there to sit with them. Restating the data file in
  the body is what the body has least room for.

### What paid for the new prose

The body is a ratchet, so the deciding-context rule and the sharpened oracle
clause displaced rather than appended (1006 → 997 words). Beyond the
cost-caveats bullet: the "Data and overrides" section stopped restating
`models.toml`'s own header and now points at it; the intro's rubric-lineage
sentence went, since step 1 and the rubric file both already say evidence moves
the rubric; step 1's claim that scoring is **zero cost** went because this wave
refutes it; steps 5 and 6, the staleness tripwire and the `choosing-tools`
boundary shed clauses each duplicated elsewhere on the page; and the
"silently pinning the top tier is the failure mode this skill ends" line went,
its work already done by step 5's all-top-tier comparison row.

### Measured — and, as much, what it does not license

**The wave.** fathom `routing-decision-v1` (54 trials, $14.04) read beside
`model-tier-v2`'s positive control and discordant slice (89 trials, $27.60).

Rubric premium per task over deciding unaided: **$0.0021** at the weak deciding
tier over a batch of nine, **$0.0748** at mid deciding one task, **$0.2026** at
strong deciding one task. Agreement with the same session's unaided choice
(modal route over 3 repeats, 9 briefs): **9/9 at strong, 8/9 at mid, 5/9 at
weak**. So the rubric is pure overhead exactly where it is dearest to run: at
strong on one task its break-even is 77.6% / 93.8% / 104.7% at a weak-tier pass
rate of 1.0 / 0.8 / 0.7 — above 100%, it cannot pay at any correction rate. At
mid on one task the bar is 28.6–38.6% against one disagreement in nine as the
ceiling.

**Not licensed, and not done.** No threshold moved: the only robust adequacy
readings in the wave are one brief's `weak` and `mid` arms, and the
pre-registration requires robust readings plus a cross-distribution rule. The
points system stays: of the two escalations off `mid` that proved unnecessary,
only one implicates the formula — on the other the formula said `mid` at score
45 and a weak model *applying* it emitted `strong`, which is a decider error,
not a design error. And no general over-provisioning claim: the four discordant
briefs split **2–2 by tier pair**, right to escalate off `weak` and wrong off
`mid`. The direction of error is not uniform either — every disagreement in the
routing programme was the rubric routing *up*, which reads as conservative bias,
but on one brief (a robust `weak` 0/5, `mid` 0/5, `strong` 5/5) it escalated in
the right direction and **under**-escalated, so routing by it would still have
shipped a silent failure.

**Held open.** Whether the rubric routes *better* anywhere was never measured.
The weak decider's four upgrades cost **+$0.0580/task** in extra execution — 28×
its own decision premium — and only two of four were shown necessary. One brief
sits at 0.62 against a 0.70 bar and needs n ≈ 200 on one arm, so it is
permanently borderline at buyable n. And presentation moves the route: six of
nine arms routed the one shared brief differently alone than inside a batch of
nine, mechanism-independently — so batch and per-spawn routing are not
interchangeable. That last one is n=3 on one brief; it is recorded here and in
`models.toml`, and not leaned on.

The `description` is **unchanged**, deliberately. It is under a spent holdout
seal, the measurement says nothing about when the skill should be selected — it
measured the price of injecting the body once selected — and the rule that
landed is a judgment the body can carry with the nuance a trigger surface
cannot.

## [0.11.0] - 2026-08-11

> Renumbered from 0.10.0 before release. That number belongs to the
> `data-engineering-discipline` vNext entry directly below, which ships
> first; this entry is stacked above it so the file reads in release order
> once both are in. The 0.10.0 section is a **forward reference** until that
> release lands — it cites `references/evidence-fabrication.md`, which arrives
> with it. If that release is dropped rather than merged, delete the 0.10.0
> section and renumber this entry back to 0.10.0.

`verification-before-completion` gets the two delivery mechanisms it never had.
The skill body is **unchanged**, and that is the finding, not an omission: an
audit of the program behind it found that the body has never been an
experimental arm — no trial in the lineage carried the skill body at all — so
nothing measured to date speaks to the prose. What was measured is a stop-stage
gate that was not shipped. Minor bump: one new hook event and a tenth routed
row, no removals.

> **Correction to this entry, same day.** It first said "every trial in the
> lineage mounted the plugin identically in every arm, bare included". That is
> **false**, and the fact it got wrong matters for how the gate's own numbers
> read. Checked against the primary scenario files: the lineage's **main-agent**
> arms mounted `humblepowers` (plus two sibling plugins); every **delegated**
> arm — `bare-sub`, `gated-sub`, `disc-sub` — mounted **nothing**, or the gate
> plugin alone. Mount was confounded with the delegation split. Two consequences,
> both kept below: the conclusion "nothing speaks to the prose" survives and is
> in fact stronger (no arm carried the body, rather than all of them carrying
> it); and no main-agent-vs-delegated comparison in that program is
> interpretable, so the claim "delegation degrades verification" is withdrawn as
> **untested** — not reversed.

### Added

- **A `SubagentStop` gate, off by default**
  (`skills/verification-before-completion/scripts/subagent_gate.py`;
  `HUMBLEPOWERS_VERIFICATION_SUBAGENT_GATE=1` arms it). It blocks a subagent's
  first stop once with a discipline reconsideration and lets every later stop
  through. Mechanics come from the measured fixture unchanged — one shot per
  `(session_id, agent_id)` so the block cannot loop and concurrent subagents do
  not share a counter, and it fails open on any exception, because a hook that
  cannot decide must never be the reason a subagent cannot stop. The wording is
  byte-identical to the arm that was measured and is pinned by a test: a
  prescriptively-worded sibling on the same bank wrote a test on **every**
  trivial code edit and was rejected on that alone, so the words are the
  treatment rather than packaging. One deliberate divergence from the fixture:
  counters past a 24-hour window are pruned, so an opt-in hook does not
  accumulate files for the life of the machine.
- **A router row for the skill** — the tenth. It had **zero** rows, so the
  plugin's one shipped mechanism could not fire for it and the entire delivery
  surface was the skill description competing on its own. Dev-set recall 8/8 and
  specificity 8/8; cross-fire 2/176. The gated held-out number is precision on
  near-misses (2/2 clean), because a hint at a claim moment is cheap and one
  during a status question is the class that gets hooks turned off.

### Measured, and what it does not cover

The gate's evidence is **one bank**: two tasks, nine repeats per cell, three
tiers. On the rate at which delegated work leaves a regression check behind it
moved **+0.22 (haiku) / +0.56 (sonnet) / +0.44 (opus, 90% CI [+0.11, +0.78])**,
with **0/12** false positives on trivial edits where verification work would
have been over-scope. Four cautions ride every one of those numbers, and a
fifth — the sharpest — follows them. They are
the *discipline*-worded arm; a widely-quoted "+0.56 for the skill" is the
rejected prescriptive arm's figure and should not be repeated. The ladder is
non-monotone across one bank with overlapping intervals, which is why no
tier-conditional guidance appears anywhere in the skill. The contrast is
**gate-vs-no-gate with no skill body on either side** — both arms mounted no
plugins — so it says nothing about the gate's value *in addition to* the body
this plugin ships. And the default stays off until a replication on a different
task family, because a stop-blocking hook in every subagent is a larger bet than
one bank funds.

**A fifth caution, and it is the one to read before quoting the ladder: the
+0.44 is not known to be the gate firing.** A companion pass over the raw
streams found that at the strong tier the gate arm was mounted and **never
delivered its treatment** — the gate's own sentence appears in **0 of 15** opus
streams, against **16 of 21** haiku streams on the *same* plugin directory. The
+0.44 is real in the ledger (9/9 against 5/9) and the delivery gap is not a
formatting difference: the sentence is absent in any form. So the strong-tier
figure's **cause is unexplained** — not refuted, and not the gate firing.
Anyone citing a three-tier ladder is citing one number whose mechanism is open.
Two provenance limits on that check itself: the stream files it reads are
gitignored and exist in a single working directory rather than in any git
history, and the p-value quoted for it elsewhere is one-sided and computed on a
pooled table rather than on the 0/15-versus-16/21 pair — so the counts above are
the claim, and the p-value is not repeated here.

**This gate ships with its own proof obligation undischarged, and that is stated
rather than glossed.** The program commissioned to re-measure it pre-registered a
full gate — a lift of ≥ +0.15 on at least one tier, **and** a false-positive rate
≤ +0.05, **and** beating a shape-matched placebo by ≥ +0.10 — before this
mechanism was allowed to ship. **Not one gate trial and not one placebo trial was
ever bought.** All three conditions are therefore *unmeasured in this codebase*,
not merely unmet, and the figures above are inherited from a prior program on a
different contrast at n=9.

Two things follow, and neither is the other. Nothing here justifies **deleting**
the gate: an unmeasured mechanism is not a refuted one. And nothing here
justifies presenting it as **validated**: it is opt-in, it fails open, and those
are safety properties, not evidence. Anyone enabling
`HUMBLEPOWERS_VERIFICATION_SUBAGENT_GATE=1` is enabling a mechanism whose local
evidence is a wording-fidelity test and a fires-and-blocks fixture — not a
measured lift.

`HUMBLEPOWERS_VERIFICATION_GATE_SKIP_MODELS` is marked **provisional** in the
module, the README and its tests. No measurement licenses any value for it, the
payload key it reads is unconfirmed across harness versions, and an absent model
gates rather than skips. It exists because the hook is the only place a tier fact
is implementable at all — the harness cannot condition a skill's activation on a
subagent's model, so the same claim written into a description would name a
decision nothing can act on.

### Not changed, deliberately

The skill body did not move. A candidate body — three procedures displaced to a
reference, three new rows in *What claims require*, and a pristine-output clause
extended to warnings and a jumped runtime — lives under
`evals/arms/verification-vnext/` as an experimental arm with its obligations
written down, and a test fails if any of it reaches the plugin before its
evidence does. Also declined and recorded there rather than left implicit: a
tier clause, a config protocol row, an adversarial-re-read section, and any
growth of the failure-mode catalog.

## [0.10.0] - 2026-08-11

### Added

- **`verification-before-completion` gains
  `references/evidence-fabrication.md`** — four tool-general modes re-homed
  from `engineering-discipline:data-engineering-discipline`, where they were
  Modes 9, 10, 12 and 13 of a data-engineering taxonomy: fabricated telemetry,
  confabulated anchors, silence read as status on an unattended run, and
  fail-open tooling. None is about data. The clearest recorded instance of the
  fail-open mode diagnosed a defect in an eval harness, and that report's own
  promotion asked for a tool-general statement. Roughly 1,900 words of evidence
  discipline stop being reachable only by someone doing data work. The mode
  numbers are kept so older citations still resolve.

### Changed

- That skill's body points at the new reference and drops the empty-scan
  clause the reference now states at length: 790 -> 787 words, no budget bump.
- **The dispatch router accepts several rule groups per skill.** The data
  discipline's three ambient nouns (`pipeline`, `dataset`,
  `dashboard`/`warehouse`) name things that exist in build automation, CRM, HR,
  front-end and logistics prose, and each fired the rule on its own. They move
  into their own group at `min_hits: 2`: one is a lexical coincidence, two are
  a signal. Groups merge by skill id, and a denial on any group denies the
  skill, so the activation test and the negative patterns are stated once.
  Tuned on a dev set authored first
  (`evals/trigger/fixtures/router-ambient-noun-dev.json`), then the two sealed
  router holdouts were read once: recall unchanged on every register, null
  false-fires 2/28 -> 1/28, adversarial unchanged at its 2/20 budget.
- **The ambient-noun move cost true positives, and the fixture could not see
  it.** `dashboard`/`warehouse` shipped as ONE alternation, so a prompt naming
  both scored one hit and could never reach `min_hits: 2` — the group's own
  comment described a property its patterns could not express. Split into two.
  Separately, eight prompts squarely inside the skill's enumerated triggers went
  FIRE -> silent (column add/rename/drop on a dataset, duplicate rows, a
  partitioned write, reworking a transform, dashboard-versus-warehouse); the dev
  fixture's four must-survive positives all routed via other patterns, so it was
  structurally incapable of sampling the class, and the sealed set lacks the
  resolution — which is why "recall unchanged" was true and uninformative. All
  eight are now positives in the fixture (17 negatives / 12 positives) and five
  corroborating patterns, each worthless alone, recover them. Sealed pair
  re-read once, unchanged: overall 0.50, direct 0.94, 1/28 nulls.
- **The recovered null is now banked.** `test_recall_holdout_floors` still
  asserted `null_fires <= 3` after the measurement moved to 1/28, so nothing in
  the suite could fail if it regressed. Ratcheted to `<= 1`.
- `verification-before-completion` points back at the non-vacuity matrix. The
  re-homing replaced that pointer with one to the new reference, but the matrix
  itself stayed in `data-engineering-discipline` and was audit-classed
  keep-worthy, so its one external pointer had simply been deleted.

## [0.9.1] - 2026-08-11

Calibration pass on `choosing-models`, on evidence from the 2026-08-11 fathom
`model-tier-v1` recalibration (5 arms x 7 tasks x 5 repeats, adding
`claude-opus-5`). Doctrine prose and provenance only — no threshold moved, no
scoring mechanic changed, no lineup edit. Patch bump on the 0.7.3 precedent.

### Changed

- **`choosing-models` oracle-coverage discount, two clauses (CRAF-B12 / T37a).**
  The bullet now asks what oracle will exist for *this* task in *this* run —
  including one about to be authored — instead of reading the oracle off the
  environment as it already stands; and it states that the discount presumes
  the gated failure is diagnosable at the discounted tier, since a red gate the
  cheaper model cannot read buys a repair loop rather than a saving. The
  calibration-provenance preamble moved out to `models.toml`, where provenance
  already lives; the body came out 6 words shorter than it went in.
- **The scoring rubric reads the brief, not the problem (CRAF-B11, partial).**
  Coverage governs in both directions: where the prompt enumerates the edit
  sites, the decomposition or the acceptance cases, the structure and reasoning
  axes fall with it. A reading rule for the axes that exist — not a new axis and
  not an adjustment row. Displaces the paragraph restating the cross-shape
  floor's own table, and Example 5's duplicated contrast.
- **`models.toml` provenance** carries the third calibration run and the
  decision taken, plus a new `oracle_discount` entry holding the evidence
  displaced from the skill body.

### Measured (the honest headline)

**The bank could not answer the question CRAF-B11 asks, so no scoring mechanic
moved.** On-diagonal is 1/7 for the third run running, but 6 of 7 tasks sit at
100% for every arm, no task resolves empirically to `mid` or `strong`, and a
10/10 cell carries a Wilson 95% CI of [0.72, 1.00] — a true shortfall under ~28
points is invisible. With the outcome a near-constant, no predictor can be shown
to separate it, so the review's "delete the point system if the score does not
separate tiers" is not licensed: that null is manufactured by saturation, not
observed. T36a's second dimension is not landed either. The tier-separating bank
that would settle it is designed and unrun.

Two directional observations recorded rather than acted on: over-provisioning
persists (5 of 7 tasks were served by the weak tier), and the newest strong model
was quality-flat against its predecessor at ~1.4x the per-task cost. Separately,
the executing model authored a regression test in 70% of trials where four other
models did so in 0–3% — first evidence for the authored-oracle clause above, from
a bank not designed to test it.

## [0.9.0] - 2026-08-11

Backlog wave 1. The dispatch hook ships on, the hint became a decidable check,
and the tier data caught up with the lineup the machines are actually served.

### Changed

- **The dispatch-router hook ships ON** (`HUMBLEPOWERS_DISPATCH_PROMPT_INJECT=0`
  opts out). It was inert behind an unset variable; the one environment where
  that gate happened to be set produced 85 logged prompts of real dispatch signal
  no in-session inspection could have found. The no-match path returns zero with
  no output, so a default-on hook costs a subprocess. (CRAF-B02)
- **The hint names each candidate by its activation test**, not by the words that
  matched — the matched skill's own description explicitly does not rest on that
  token, so a reader had nothing to decide against. Nine routed rows, nine
  one-line questions. (CRAF-B05 / T35a)
- **A candidate whose skill is not installed is dropped.** Five of the nine rows
  name skills in sibling plugins and the hint emitted the raw id regardless, so a
  single-plugin install recommended skills that were not there. Checked against
  disk with stat calls, no CLI on the prompt path; the drop is still logged,
  since that count is the evidence for whether this router belongs at
  marketplace level. (CRAF-B05)
- **Directory names are no longer trigger vocabulary.** A project called
  `something-pipeline` fired the data rule on every prompt that named it, for the
  life of that project. (CRAF-B05 / T35b)
- **`models.toml`: the strong tier moves `claude-opus-4-8` → `claude-opus-5`.**
  Checked against the platform model reference; same price, same tier position —
  a lineup edit, not a threshold move. The file records the direction settled
  before any mirror walk: sibling price mirrors are keyed by family substring and
  are correct today, so the walk propagates a corrected lineup rather than a
  stale one over correct mirrors. (CRAF-B06 / T38b)
- **`verification-before-completion`:** the seen-red section asks for both halves
  now — that a check can fail, and that it read the input you think it did. A
  green over an empty scan is worse than a red one because it gets quoted.
  Carries the restore rule: remove a planted violation by the inverse edit, not a
  checkout. Equal-mass swap; the budget is unchanged at 800.
  (CRAF-B03 / T41a, CRAF-B26 / T50d)

### Added

- **`choosing-models/scripts/lineup_check.py`** turns the environment tripwire
  from prose the reader performs by hand into a command: exit 1 naming the absent
  model and `/refresh-models`. Dated snapshots and context-window variants of a
  known api_string pass, because a check that fires every session gets muted.
  `/refresh-models` step 1 runs it. (CRAF-B06 / T38a)
- **`refresh-models/references/mirrors-file.md`** — the mirror walk reads a
  bindings file (`$MODEL_MIRRORS_FILE`, else `~/.claude/model-mirrors.toml`)
  instead of a table in the operator's private instructions, with per-site
  `vocabulary` so a family-named copy is translated rather than substituted, and
  the rule the file enforces: a registered mirror with no row in its own
  repository's backlog. Absent, ask once. (CRAF-B13)

### Fixed

- The router's cost bound is relative, not wall-clock: growth of an 8x longer
  prompt over the short one, min over repeats. An absolute ceiling reddens under
  machine load, and a suite that is sometimes noise stops being a stop signal.
  The guard is proven against the exact unbounded pattern 0.7.0 shipped (~456x
  growth against a 32x bound, versus ~8.7x for the shipped rules).
  (CRAF-B26 / T50c)

### Changed earlier, first released here

This change reached `main` on 2026-07-26 under an `Unreleased` heading while the
version stayed at 0.8.0, so no installed copy could receive it until this bump; it
ships in 0.9.0. The heading sat below 0.9.0 until 2026-09, which read as work
still pending.

The `experiment-rigor` skill shipped on this branch as 0.9.0 and 0.10.0 and is
extracted into its own plugin before either was released
(`docs/adr/0008-experiment-discipline-plugin.md`); both entries moved with it to
`plugins/experiment-discipline/CHANGELOG.md` as that plugin's 0.1.0 birth entry,
and this plugin's version rolls back to **0.8.0**. What remains here is the one
change humblepowers actually owns.

- **The dispatch router row for `experiment-rigor` is now cross-plugin**:
  `humblepowers:experiment-rigor` -> `experiment-discipline:experiment-rigor` in
  `skills/choosing-tools/scripts/router_rules.json`. Router ids are opaque
  `plugin:skill` strings and the dataset lookup splits the prefix off, so a routed
  skill living in another plugin is supported by construction; the patterns are
  byte-unchanged and both sealed router holdouts are unmoved (they contain no
  experiment-rigor case). This row doubles as the pointer to the new plugin.

## [0.8.0] - 2026-07-23

Dispatch retirement (redesign step R1). A 2026-07 content A/B (fathom
`inject-content-v1`, 30 sonnet-5 trials) measured the generic 8-step dispatch
protocol block as no better than no injection at all, and the per-prompt tiered
cadence (wall-clock / prompt-count re-escalation) was never validated. Both are
retired here as a standalone release, justified independently of any
replacement: reverting to a mechanism that equals bare cannot help. Only the
concrete-candidate lexical router — the injection shape the same A/B favored —
survives. The redesign (design doc + blind review panel) plans the semantic and
action-stream layers as measured, gated follow-ups.

### Removed

- **The session-start full-protocol inject** (`HUMBLEPOWERS_DISPATCH_INJECT`)
  and its SessionStart hook.
- **The per-prompt tiered cadence** — full/micro tiers and the
  `HUMBLEPOWERS_DISPATCH_FULL_EVERY` (default 10) / `HUMBLEPOWERS_DISPATCH_FULL_MINUTES`
  (default 30) knobs, plus the per-session cadence state file and the
  compact|clear `--reset-state` reset that served it. With no cadence state,
  the four stress regressions that pinned its corruption-resilience (bad field
  types, future-dated cursors, zero/negative knobs) are removed with it.

### Changed

- **The UserPromptSubmit hook is now the lexical router alone**: gate a
  substantive human prompt, route it, inject a `<toolkit-dispatch>` block naming
  candidate skills on a match, else stay silent. `HUMBLEPOWERS_DISPATCH_PROMPT_INJECT=1`
  still gates it; `HUMBLEPOWERS_DISPATCH_ROUTER=0` now silences the hook
  outright (nothing else is left to inject). Telemetry records router hits and
  whether a hint shipped (cadence-tier fields dropped).

### Added

- **`inject_dispatch.py --health`** — a human-invoked audit surface over the
  telemetry NDJSON (prompts seen, hints injected, most-matched skills, last
  record age). A fail-open-silent hook needs a way to prove it is alive; this is
  it.

## [0.7.4] - 2026-07-23

Router recall recalibration (backlog item 4), run seal-first: a fresh blind
recall holdout was authored (by a subagent forbidden from reading the router,
its rules, or the dev sets), baselined against the committed rules, and SEALED
before the post-tune measurement. Both sealed sets are regression-only.

### Changed

- **Two dev-evidenced router widenings** (frozen before the holdout was seen):
  the test-driven-development noun-phrase now allows up to three bounded words
  between article and head noun ("implement the new discount feature" fires);
  systematic-debugging gains a plain `debug(ging)` pattern with a lookahead
  excluding tooling nouns (debug log/build/mode/symbols/level/flag/print).
  Both reported real-session misses now route; dev bars unchanged (recall
  1.00/spec 1.00 on both skills), adversarial false-fire budget unchanged at
  2/20.

### Added

- **Sealed recall holdout + regression floors.**
  `evals/trigger/holdout/dispatch-router-recall.json` (76 cases: 8 skills x 6
  positives across direct/embedded/paraphrase registers, 16 hard negatives,
  12 silence) with its baseline row in `holdout/BASELINES.md`;
  `test_router.py::test_recall_holdout_floors` pins overall >= 0.45, direct
  >= 0.85, null false-fires <= 3.

### Measured (the honest headline)

The tuned rules move ZERO holdout cases — baseline and post-tune are
identical: overall 0.50, by register **direct 0.94 / embedded 0.44 /
paraphrase 0.12**, nulls 26/28 clean. This is the trigger-lexical-ceiling
measured on the router: direct phrasings are nearly solved, oblique phrasings
are structurally out of a lexical instrument's reach. Consequence, recorded
in the rules comment: further recall work on embedded/paraphrase registers
goes to the semantic layer (cadence-vs-content A/B; the 0.18.0
exercise-ledger activation telemetry), not to more patterns. The PT-BR arm
still requires its own labeled dev set before any PT tuning.

## [0.7.3] - 2026-07-23

Two doctrine one-liners from the 2026-07-23 triage, each reinforced across two
report arcs; both SKILL.md bodies held under their word budgets by trimming
existing prose (the displaced words are the flabbier phrasings, not content).

### Added

- **choosing-models (T5b):** after the emission-surfaces table — a workflow
  `agent()` with no `model` inherits the session model (possibly frontier);
  no engine-level cap exists, so under a tier cap every call carries an
  explicit `model`. Evidence: the stress and hooks-verify fan-outs both hit
  the inherit-Fable gotcha; the engine-side guardrail is routed upstream.
- **verification-before-completion (T8a):** the gate's Read step names the
  pipe-exit idiom — `$?` is the LAST command's exit code; read it right after
  the bare command, never after a pipe; capture output to a file instead.
  Evidence: recurred in the himed campaign past a written handoff warning
  (extends the convoy-backlog claims-over-unread-signals miss).

## [0.7.2] - 2026-07-23

### Fixed

- **Subagent completion counted as a human turn.** Headless probes confirmed
  subagent completion is delivered to the parent session as a synthetic prompt
  (starting `[SYSTEM NOTIFICATION` or `<task-notification>`) that passes through
  UserPromptSubmit like a real one; `--prompt-submit` now recognizes both
  prefixes and skips them silently before any state read or cadence increment,
  the same treatment as a slash command.

## [0.7.1] - 2026-07-22

### Fixed

Hardening from a 9-agent adversarial stress pass on 0.7.0 (attack cells + deep
review + blind holdouts + headless E2E). E2E confirmed the hook fires correctly
in a real `claude -p` process; these close the failure modes the attacks found.

- **ReDoS in the router (must-fix).** The data-engineering pattern's two chained
  unbounded `[\w\s]*` spans backtracked cubically — a crafted 4000-char prompt
  cost ~3.5s of the 10s UserPromptSubmit budget. Every span in `router_rules.json`
  is now bounded to `{0,40}`; the same bound also caps a matched span so an
  attacker sentence can no longer be echoed whole into the hint. Adversarial
  latency test added (~0.007s now).
- **ASCII output not enforced end-to-end.** The router echoed matched prompt text
  (Unicode `\w`) into the hint; a span capturing a non-cp1252 char (CJK/Cyrillic/
  emoji) made `print()` raise on a codepage-limited console, and the outer
  fail-open swallowed it — losing the whole injection *after* cadence state had
  already recorded it as delivered, suppressing the next full tier. Now: matched
  text is ASCII-sanitized, the body is ASCII-encoded before print, and **the print
  happens before state/telemetry persist** (best-effort, suppressed) so a delivery
  failure never burns a cadence slot. Latin accents (Portuguese) were always
  cp1252-safe; this closes the non-Latin-script path and honors the documented
  ASCII-only invariant.
- **Silent total loss on a failed state write.** `_write_state` was unwrapped and
  ran before the print, so an unwritable state dir (plausible under the machine's
  Application-Control history) disabled the injection 100% with exit 0 and no
  signal. Now best-effort and after the print.
- **Corrupt state degrades, not crashes.** `_read_state` validated dict-ness but
  not field types; a valid-JSON state with a wrong-typed `n` raised and produced
  permanent sticky silence. Fields are now coerced individually, and
  `last_full_n`/`last_full_ts` are clamped to reality so out-of-range values
  cannot starve the full tier.
- **Cadence env vars clamped.** `HUMBLEPOWERS_DISPATCH_FULL_EVERY`/`_FULL_MINUTES`
  of 0 or negative inverted the throttle into full-protocol-every-prompt; now
  treated as garbage → default.
- **Input robustness.** stdin is read as UTF-8 (utf-8-sig, so a BOM parses) rather
  than the host codepage — defense-in-depth, since the uv-managed interpreter
  already decoded UTF-8, but this makes it guaranteed across interpreters.
  Non-string and oversized `session_id` are coerced/truncated instead of dropping
  the turn. Zero-width/format chars are stripped before matching so an invisible
  character cannot defeat a negative pattern.
- **Router precision (calibration, not a code bug).** Blind adversarial holdouts
  measured 42–87% false-fire on baited out-of-context trigger words (vs the
  dev-set CI's 0.90 specificity — the datasets are the calibration corpus).
  Recall-safe negative patterns for the concrete non-technical senses (sales/
  warehouse/car/construction/physical/diary uses) cut it to 10% (2/20), and both
  residual fires are defensible (a genuinely-failing test → debugging; a column
  added to a fact table a report reads → a schema change with consumers). The
  holdout is sealed as `evals/trigger/holdout/dispatch-router-adversarial.json`
  with a `test_router.py` false-fire budget; dev recall is unchanged. A full
  semantic recalibration against a fresh sealed holdout remains owed
  (`docs/design/2026-07-22-hooks-program.md`). Documented: the router is
  monolingual-English (Portuguese-intent prompts degrade to silence, the safe
  default) and `planned-execution` is intentionally unrouted.
- **hooks.json:** the SessionStart inject entry gains `timeout: 10` for
  consistency with the two prompt entries.

## [0.7.0] - 2026-07-22

### Added

- **Per-prompt dispatch injection (UserPromptSubmit), env-gated inert.**
  `inject_dispatch.py --prompt-submit` (gate `HUMBLEPOWERS_DISPATCH_PROMPT_INJECT=1`)
  injects the dispatch protocol with tiered cadence — full 8-step protocol on
  the first prompt and on re-escalation (every `HUMBLEPOWERS_DISPATCH_FULL_EVERY`
  prompts, default 10, or `HUMBLEPOWERS_DISPATCH_FULL_MINUTES` minutes, default
  30), a two-line micro-reminder otherwise; slash-commands and short follow-ups
  are silent. Escalates the layer on triage cluster T18 (2026-07-22): dispatch
  never fires under momentum, SessionStart injection alone decays, and the
  description-tuning lever was A/B-refuted (b02adbf). Fails open on every path —
  a UserPromptSubmit error or timeout would otherwise block the user's prompt —
  and logs tier decisions to a size-capped local NDJSON for later
  cadence-vs-content A/Bs.
- **Lexical dispatch router** (`router.py` + `router_rules.json`): deterministic
  word-boundary regexes over the prompt name at most two candidate skills
  (matched words shown, hedged phrasing, silence on no match), for eight
  chronically under-firing skills. Calibrated against `evals/trigger/*.json`
  with CI bars in `test_router.py` (dev recall >= 0.60, own-negative
  specificity >= 0.90, cross-fire budget <= 0.15); dev-set numbers by
  construction — the datasets are the calibration corpus. Opt out with
  `HUMBLEPOWERS_DISPATCH_ROUTER=0`.
- **Cadence-state reset** on SessionStart `compact|clear` (`--reset-state`), so
  the first post-compaction/post-clear prompt re-escalates to the full protocol.

### Changed

- `--session-start` now stays silent when the per-prompt gate is on (the
  first-prompt full injection subsumes it); behavior under the old gate alone is
  unchanged. `inject_dispatch.py` gains its missing test sibling
  (`test_inject_dispatch.py`).

## [0.6.0] - 2026-07-16

### Changed

- **Capability-conditional inventory fallback (multi-agent portability).**
  choosing-tools' dispatch and boundary steps name the full inventory ladder:
  an inventory skill when installed, else the harness's skill listing, else a
  repo's `AGENTS.md` index — the skill no longer assumes a harness-provided
  in-context listing. planned-execution already carried its "Without
  subagents" ladder; choosing-models was already harness-neutral. Word-budget
  baseline bumped for choosing-tools (+9 words): the growth displaces nothing —
  it widens the fallback source list.

## [0.5.0] - 2026-07-14

The capacity-dispatch pair: choosing-models + /refresh-models, per the accepted
design `docs/design/2026-07-14-choosing-models-skill.md` (successor to
the retired engine's tier-table skill + its prompt-scorer skill, whose doctrine was orphaned by the
retired engine → convoy migration; design revised once after a blind review). Minor
bump: two new skills.

### Added

- **choosing-models** (flexible): task → (model, effort) dispatch at
  delegation/pricing moments. Ships the ported scoring rubric
  (`references/scoring-rubric.md` — trivial-task override, cross-shape floor,
  verification discount, worked examples, carried near-verbatim for its
  observed-run calibration) and a thin `models.toml` (thresholds, tier
  assignments, aliases, provenance, `review_by` age tripwire, typical-cost
  observations and budget guidance — no sticker prices; the platform's model
  reference owns those; project-level override documented). Doctrine keeps the
  ancestry's invariants (frontier never score-assigned; no in-run
  auto-escalation) and ships the oracle-coverage downshift as a labeled
  hypothesis pending a crossed calibration. Trigger dev set (8+/8−, absorbing
  choosing-tools' model-choice near-miss as its canonical positive; adversarial
  negatives against claude-api model-facts and toolkit-awareness inventory) and
  sealed holdout (4+/3−) authored at the same sitting; birth baseline recorded
  as pending (cost-gated) in `evals/trigger/holdout/BASELINES.md` per the
  data-engineering-discipline precedent.
- **refresh-models** (manual-only command, `/refresh-models`): the update leg —
  detect lineup drift against the platform's model reference, read release
  notes, classify lineup-only vs guidance-affecting vs needs-human, apply
  mechanical edits on approval, stamp `last_reviewed`/`review_by`. Downstream
  mirror sites come from a user-supplied binding (rule 4, bindings over
  assumptions — a plugin cannot know a stack's mirrors) with a closing grep for
  the outgoing model string as the catch-all. Threshold changes without
  calibration evidence are needs-human by definition.

### Changed

- **planned-execution:** the model-selection deference line now names the
  same-plugin sibling (choosing-models owns the call when present; the inline
  per-role heuristics stay as the standalone-install fallback). Net −1 word.
- **skill-authoring:** the cross-tool-reference rule's worked example
  re-pointed to a live cross-plugin instance (a capacity-dispatch policy, e.g.
  humblepowers' choosing-models — as now cited from session-workflow's
  review-panel), replacing "convoy's tier table", whose referent existed
  nowhere after the engine was retired. Net 0 words.
- **choosing-tools trigger eval:** the model-choice near-miss note now names
  its owner (`— choosing-models`); the case stays a negative for
  choosing-tools and is the new skill's first positive.

## [0.4.10] - 2026-07-09

Two red-shape clarifications in test-driven-development, from the 2026-07-09
craft triage (T9a/T9b; evidence `convoy-backlog-build#2`,
`triage-build-round#1` — both live builds where the bright line's letter
collided with an honest red).

### Changed

- **"Fails rather than errors" names its exception (T9a):** a reproducing test
  for a crash bug fails by the very exception under repair — that IS the right
  reason; "errors" means accidental ones (typos, wrong fixtures). Displaces the
  over-broad reading that pushed reporters to contort exception-shaped repro
  reds.
- **Self-discovering runners get a named route (T9b),** as a "When stuck" row:
  red against a fixture tree, never the real one — the root/target seam is
  itself built test-first, then the defect red runs through it. A naive red
  re-runs the runner inside itself (observed as a near fork-bomb red-testing
  `run_tests.py`). The review round reworded an earlier draft that sequenced
  "seam first, then red" — which self-granted a production-code-before-red
  exception the skill's own bright line forbids; the fixture-tree route stays
  inside it.
- Word budget re-seeded: test-driven-development 927→999 (the two rows above;
  no clause retired — both sharpen existing bright-line scope).

## [0.4.9] - 2026-07-05

The retired engine → convoy rename completion (PRs #75, #81 from the 2026-07-05 polish
session's corpus review) plus a marketplace-description sync.

### Changed

- **Body sweep (#75):** planned-execution (the below/above-lane pointer, the
  model-tier example, the Boundaries owner line), skill-authoring (the rule-2
  role-generic cross-tool example), and the README dedup table now name convoy —
  the retired engine's replacement as the governed multi-PR engine. Form unchanged; only
  the stale example name swapped.
- **Description completion (#81) — reseal note:** planned-execution's
  frontmatter `description` named the retired engine twice (once beside keel in
  the not-warranted clause, once in the ownership clause) — now convoy. This is a `description`
  edit made with maintainer sign-off: the skill's sealed trigger holdout
  predates it and should be re-baselined before the next description-tuning
  round (the edit is a factual example-name swap, not trigger tuning, so a
  recall shift is unlikely).
- **marketplace.json (repo-level):** the humblepowers entry's description now
  names midweight planned execution, syncing it to plugin.json — the clause had
  been missing since planned-execution shipped in 0.3.0 (the release updated
  plugin.json but not the marketplace copy).

## [0.4.8] - 2026-07-05

First humblepowers round of the 2026-07-05 craft triage (rows N25a, N28b, N29a,
N30a). Body/script edits only — no skill `description` changed, no holdout
implications.

### Changed

- **choosing-tools**: the dispatch procedure gains a required step — before
  settling the shortlist, read the newest feedback report's Misses/Friction for
  a tool the task will exercise (when a dogfooding intake is registered; skip
  otherwise, the step costs nothing). The escalation-ladder response to the
  review-panel under-dispatch recurring across six arcs, twice past shipped
  prose fixes and once the day after being written down: a recorded miss must
  resurface at dispatch time, not at the next feedback pass. The inert
  SessionStart frame (`inject_dispatch.py`) carries the same step.
- **skill-authoring** (Shipping requirement): a sealed holdout now requires a
  **birth baseline** — run once at seal time, result recorded next to the seal;
  a sealed-but-never-run holdout hid a dev-0.95/holdout-0.33 overfit for four
  days (the 0.6.5 context-handoff retune practiced this; now doctrine). And a
  **harness-ungateable branch**: cwd-dependent and heavy orchestration skills
  gate on manual-observation activation evidence + clean specificity, with the
  harness-fixture follow-up recorded (the corpus-review precedent) — not
  blocked on a 0.00 recall artifact. Offset: the YAML colon-trap paragraph
  tightened.
- **planned-execution** (authoring/dispatch notes): per-phase commits in a
  multi-phase worktree stage the phase's full file set and commit with no
  unrelated tracked-dirty files — pre-commit's stash of unstaged changes
  collides with a format hook's auto-fix of a staged file and aborts the
  commit (file left `MM`); recovery is re-`git add`. Second arc of the
  strip-on-save family.

## [0.4.7] - 2026-07-03

Doc accuracy: the register linter went marketplace-wide (repo-tooling change,
`scripts/lint_register.py`), so the README's "gates this plugin's markdown"
became an understatement.

### Changed

- README register-linter section: the linter now gates **every plugin's**
  markdown (the register doctrine governs the shared selection pool — a coercive
  description distorts selection whichever plugin ships it), not only
  humblepowers. Notes the one scoped exception: `non-negotiable` is flagged only
  in a frontmatter description, allowed as domain terminology in body prose.

## [0.4.6] - 2026-07-02

README-honesty fixes from the second (post-fix) stress-review panel. Docs only —
no skill `description` changed, no holdout re-seal.

### Fixed

- **Dead evidence citation.** The register-ablation section cited
  `report/grading.json` keys `<skill>@superpowers` — that file is gitignored
  local eval output and has since been overwritten by later runs, so the
  citation pointed at data that no longer exists anywhere. The README now says
  exactly that: the summary tables are the surviving record, with re-run
  instructions instead of a dead pointer. The Measured-behavior section gained
  the same provenance note.
- **Register-linter overclaim.** "The linter is the mechanical enforcement of
  the skill-authoring doctrine" promised more than a regex linter can deliver
  (0.4.5 had already fixed the same claim inside skill-authoring but missed the
  README). It now claims the *detectable subset* of the register rules, with
  the rest named as judgment.
- **"No dev→holdout collapse" contradicted the adjacent table.** Three cells
  drop (choosing-tools specificity 1.00 → 0.75, skill-authoring recall
  0.38 → 0.25, planned-execution recall 0.25 → 0.12). The claim is now
  qualified with the drops, the small-n context (holdout n = 4 positives / 2
  negatives — one query moves recall by 0.25), and a direction-not-points
  reading.

## [0.4.5] - 2026-07-02

Reference-doctrine correctness from a stress-review pass. The only `description`
edit is a factual scope correction to `skill-authoring`'s trailing linter clause
(no trigger phrasing or negative space changed), so no holdout re-seal.

### Changed

- `skill-authoring`: the "References between tools" section now states the
  missing tier explicitly — a reference to a **different plugin in the same
  marketplace is a cross-tool reference (rule 2 applies)**, because plugins
  install individually (`/plugin install humblepowers@craft-collection`) and a
  sibling plugin is therefore not guaranteed present. Rule 1's "same-plugin is
  free" scope is bounded to the same *plugin*, not the same marketplace.
- `skill-authoring`: the register-linter claim is made honest. Body and the
  description's trailing clause no longer say the linter "enforces the register
  rules" (which reads as all of them); both now say it enforces the detectable
  subset — banners, all-caps runs, and a fixed obedience/priority phrase list —
  with review holding obedience framing that dodges those literal patterns.
- `systematic-debugging`, `verification-before-completion`: the four
  unconditional references to the separately-installed `data-engineering-discipline`
  sibling are rewritten into rule-2 form. Each canonical rule is now **stated
  inline** so the skill stands alone on a humblepowers-only install (module
  `__file__`/version resolution; an edit's diff is its scope; prove a gate can
  fail before trusting it green; diff the failure set against a stashed or
  base-commit baseline), and the sibling pointer is made conditional and
  role-generic ("a data-engineering skill, when one is installed — e.g.
  `data-engineering-discipline` …"). Closes the plugin's own degradation-test
  failure (dead pointers on a solo install).

## [0.4.4] - 2026-06-28

From the 2026-06-28 structural review. Body / doc only — no `description`
changed, so no holdout re-seal.

### Changed

- `verification-before-completion`: names the general principle **a verifier is
  trusted green only after it has been seen red** (plant a violation, watch the
  check catch it, remove the plant) — the form that `test-driven-development`'s
  "verify red" and `data-engineering-discipline`'s prove-the-gate-can-fail are
  both instances of, unifying a principle that had been maintained as two
  uncross-linked lineages across two plugins. Also gains a pointer to
  `data-engineering-discipline`'s differential-baseline recipe for proving
  net-zero regression in a suite with pre-existing failures.
- `test-driven-development`: a one-line cross-link from its "verify red" step to
  the general form above.
- `systematic-debugging`: Phase 4's "no while-I'm-here" now cross-links
  `data-engineering-discipline` Principle 17 as the canonical scope-bounding rule.

## [0.4.3] - 2026-06-19

Hook `python`-invocation portability: the SessionStart dispatch hook
(`choosing-tools/scripts/inject_dispatch.py`) ran via a bare `python`, which hits the
Microsoft-Store app-execution stub on a Windows machine without Python on PATH. Now
`uv run --no-project -- python …`. Inert-by-default and once-per-session, so the uv
startup cost is negligible. Hook-manifest only — no skill `description` changed.

## [0.4.2] - 2026-06-17

The debugging facet of the 2026-06-17 triage's reinforced "observe, don't infer"
cluster (4 reports / 2 arcs), plus the choosing-tools re-dispatch refinement. Body
only — no `description` changed, so no holdout re-seal. Factored, not triplicated: the
principle's canonical statement stays in `data-engineering-discipline` Axiom 2; these
skills state their own facet and cross-link by name.

### Changed

- `systematic-debugging`: Phase 1's "reproduce" step now makes **dynamic observation
  precede static theory** — for a behavior/regression question, run the failing path and
  read real output before hypothesizing from source — with an explicit exception for
  destructive / irreversible / not-yet-buildable paths (read and instrument first), so
  the rigid skill doesn't mandate "run it" where running is the wrong move. Same step
  adds **confirm the code that ran is the code you read** (resolve `module.__file__` +
  version; editable vs installed diverge silently), cross-linking
  `data-engineering-discipline` Axiom 2. Two new "Common shortcuts" rows — "I read the
  code, so I know what it does" and "I'm pretty sure it's X" (no run yet) — keep the
  inference tripwire descriptive rather than adding a second bright line. (From the
  `2026-06-17-di-incremental-debug-systematic-debugging` and
  `2026-06-17-v1-publish-wheel-fix-systematic-debugging` arcs.)
- `verification-before-completion`: a claims-table row — **an artifact ships right only
  when the built artifact is inspected directly**; a green editable/CI run may never
  build the wheel/image/bundle it stands in for (per
  `2026-06-17-v1-publish-wheel-fix-verification-before-completion#1`).
- `choosing-tools`: "When this runs" now states that **inside a long autonomous task the
  internal phase shifts (design→build→run→report) are direction changes too** — a cheap
  re-dispatch and a one-line naming of the active discipline, rather than riding the
  opening choice for hours (per `2026-06-16-model-tier-calibration#1`,
  `2026-06-16-context-size-calibration#1`).

## [0.4.1] - 2026-06-15

A `skill-authoring` correctness note (the prior triage's `#T8a` watch item); body
only, no description changed.

### Added

- `skill-authoring`: the description contract now warns that a plain-scalar
  `description` must not contain `: ` (colon-space) — YAML reads it as a nested
  mapping and the frontmatter silently breaks, collapsing the skill's recall to zero,
  caught only by `validate_plugins`. Quote it, use a `>` folded block, or an em-dash.
  Shifts the catch left from `evaluate-skill`'s measurement-side pitfall to authoring
  time (per `2026-06-10-humblepowers-build#5`). (`#T8b`, an Edit-tool anchor-hygiene
  note, was declined as a niche, single-report workflow item.)

## [0.4.0] - 2026-06-15

Close the regression-test gap the humblepowers-vs-superpowers eval found (N4): on a
small bug fix the worth-loading bar declines the full `test-driven-development` skill,
and the regression test gets skipped ~half the time (50–60% vs superpowers' ~90–100%).
This is a calibration **refinement, not a reversal** — the bar still gates skill
*ceremony*, but a bug fix's cheap, durable core (leave a red-green regression test) now
applies even when the full skill isn't loaded. Body/doctrine + the inert dispatch
injection only; no `description` changed, so no holdout re-seal. **Validated by the
dyno `humble-vs-super-v1` outcome eval (2026-06-15, n=10/arm on the two bug-fix
tasks):** `regression_test_present` rose from **50% (humble-only) / 60%
(stack-humble)** to **100% / 100%** — matching superpowers (90% / 100%) — while
`fix_correct` and `no_regression` held at 100%. With the economy lead already
established (smaller corpus, ~30–40% cheaper per trial), humblepowers now
Pareto-dominates superpowers on these tasks.

### Changed

- `verification-before-completion`: a bug fix is **not done without a regression test
  that red-greens against the bug** — the "Bug fixed" completion gate now requires the
  test, not just symptom-gone. A fix's durability is a claim like any other; the
  evidence is a test that fails without the fix.
- `choosing-tools` (the loading bar): a third rule of thumb — **declining a skill is
  not declining its cheapest core**; after a bug fix leave the regression test even
  when the full `test-driven-development` skill isn't worth loading. The bar gates
  ceremony, not cheap insurance.
- `choosing-tools` dispatch injection (`inject_dispatch.py`): the always-on protocol
  gains the regression-test-after-fix line (interactive sessions with
  `HUMBLEPOWERS_DISPATCH_INJECT=1`).

## [0.3.2] - 2026-06-14

`planned-execution` hardening from its first real-feature dogfood
(`2026-06-13-dyno-skilleval-design-build-run`, craft-collection feedback): a
design-locked build whose two-stage review caught two real defects but let a
dead-config runtime bug — a declared `max_turns` never plumbed to its consumer —
pass all three review layers and truncate 8/9 eval trials.

`brainstorming` picks up two refinements from the same dogfood batch
(`humble-vs-super-design`, `dyno-skilleval`).

### Changed

- `planned-execution`: the final review now includes an **integration trace** —
  every config field, limit, flag, or option the plan introduces is followed to a
  consumer and confirmed read end-to-end, not merely declared. Plan-fidelity review
  is blind by construction to wiring the plan itself omitted; this closes that gap.
  The pre-execution self-review gains the matching check (every introduced
  config/limit/flag is consumed by a task).
- `planned-execution`: added authoring/dispatch notes — a **strip-on-save** rule
  (author each import in the same step that first references it, or a format-on-save
  hook removes it before the later step uses it) and a **unit-batching** blessing
  (bite-sized means one action per step, not one subagent per step; batch tightly
  coupled small steps into one coherent unit that still runs the full review loop).
- `brainstorming`: design risk-surfacing now includes **resource-budget adequacy**
  — for work an agent or capped spawn will execute, sanity-check the turn/time/cost
  budget suffices (the exact gap behind the dyno `max_turns` truncation); and the
  question-flow principle softens to **one focused question per turn, batching
  orthogonal decisions for an expert user** via the host's question UI, rather than
  strict one-at-a-time. Both are body-only; the `description` is unchanged.

### Added

- `CHANGELOG.md` (this file) — prior history was git-only, which a CHANGELOG-based
  feedback reconciliation reads as never-shipped (per
  `2026-06-13-feedback-loop-multitool-run#1`).
