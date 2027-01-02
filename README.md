<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/craft-hero-dark.svg">
  <img alt="craft" src="assets/craft-hero-light.svg" width="100%">
</picture>

[![ci](https://img.shields.io/github/actions/workflow/status/grimaldost/craft-collection/ci.yml?branch=main&style=flat-square&labelColor=2A3238&label=ci)](https://github.com/grimaldost/craft-collection/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-MIT-39621C?style=flat-square&labelColor=2A3238)](LICENSE)

craft-collection is a Claude Code plugin marketplace with four plugins:

- **[engineering-discipline](plugins/engineering-discipline/README.md)** — modern
  Python engineering standards + stack-agnostic data-engineering discipline, with
  mechanical enforcement (ruff/uv hooks), runnable scripts, and a self-refreshing
  toolchain.
- **[experiment-discipline](plugins/experiment-discipline/README.md)** — discipline
  for evaluation acts: a typed `record.yaml` across a probe / measurement /
  decision tier ladder, with a validator, a derived report, small-n statistics
  that refuse the CLT, and a pre-registration freeze.
- **[session-workflow](plugins/session-workflow/README.md)** — capture session
  knowledge and distill it into durable guidance, author paste-ready hand-off
  briefs, convene fresh-eyes review panels, behaviorally evaluate skills, keep a
  live inventory of the installed toolkit, sign agent-assisted work with
  machine-generated provenance trailers, and run a tool-dogfooding feedback loop
  (capture + triage).
- **[humblepowers](plugins/humblepowers/README.md)** — superpowers-derived process
  disciplines in a calibrated register (fit-ranked dispatch, calibration-first
  skill authoring, TDD, root-cause debugging, brainstorming, verification, review
  reception, midweight planned execution, model/effort dispatch) — eval-gated,
  with a register linter. **Replaces superpowers; never install both.**

## Install

**Prerequisites:** [`uv`](https://docs.astral.sh/uv/) must be on your `PATH`. The
plugins' hooks launch via `uv run`, so without uv every Write/Edit/Bash/Stop and
session-start hook fails to spawn.

```text
/plugin marketplace add grimaldost/craft-collection
/plugin install engineering-discipline@craft-collection
/plugin install experiment-discipline@craft-collection
/plugin install session-workflow@craft-collection
/plugin install humblepowers@craft-collection
```

Local development (no marketplace needed):

```text
claude --plugin-dir ./plugins/engineering-discipline --plugin-dir ./plugins/experiment-discipline --plugin-dir ./plugins/session-workflow --plugin-dir ./plugins/humblepowers
```

**Other agents (Codex, Gemini CLI, Cursor, any agents.md reader):** clone this
repo and point the agent at the generated `AGENTS.md` index — see
[`docs/portability.md`](docs/portability.md) for the installation matrix, the
enforcement ladder, and what is (and is not) measured off Claude Code.

## What's inside

**engineering-discipline** — skills `python-engineering`,
`data-engineering-discipline`, and `/refresh-stack`; scripts for scaffolding,
auditing, version-checking, schema-diffing, parity, and contract validation;
hooks for ruff-format and uv enforcement; a `stack.toml`-based freshness loop.

**experiment-discipline** — skill `experiment-rigor` (rigid); the mechanism spine
in `skills/experiment-rigor/scripts/` (`validate.py` central gate with stable
`ER-*` codes, `render.py` report/schema generator and drift gate, `stats.py`
small-n intervals, `from_fathom.py` ledger adapter); tier templates plus a
machine-readable `schema.json` and its generated field guide; the founding RG-2x2
dogfood record and its freeze choreography. Two repo pre-commit hooks gate every
travelling `record.yaml` / `report.md` pair.

**session-workflow** — skills `journaling-sessions`, `consolidate-knowledge`,
`context-handoff`, `review-panel`, `evaluate-skill`, `toolkit-awareness`,
`llm-signature`, `tool-feedback`, `feedback-triage`, `compaction-survival`, and
`reader-reports`; the `/anchor` command; a live `scan_toolkit.py` inventory; the
headless skill-eval engine in `scripts/`; the `step-digest` output style, which
gives a closing message the same four fields, but for a direct answer of up to
400 characters while no decision is open, and is off until you set
`"outputStyle": "session-workflow:step-digest"` in your user or project settings;
and thirteen hook entry points (see the Hooks table and the plugin README):
control-anchor re-injection, a stale skill-body check, an anchor-size warning
that also records each anchor's owner session, a feedback-debt nudge, the series
guard, the governance-change notice, the owner-acts gate and the session-start
line of the reader reports, and the pending-asks gate, which runs in observe
mode.

**humblepowers** — skills `choosing-tools`, `skill-authoring`, `brainstorming`,
`test-driven-development`, `systematic-debugging`,
`verification-before-completion`, `receiving-code-review`,
`planned-execution`, `choosing-models`, and `/refresh-models`; every
auto-triggering skill carries a trigger dataset and a sealed holdout under
`evals/`, and four of them — `test-driven-development`, `systematic-debugging`,
`verification-before-completion`, `planned-execution` — additionally carry
correct-usage suites; register linter wired into pre-commit;
one hook (a per-prompt dispatch-router hint, on by default). Derived from
[obra/superpowers](https://github.com/obra/superpowers) (MIT) — see the
plugin's LICENSE for third-party notices.

## Hooks

The Hooks table below has one row per hook entry point in the plugins'
`hooks.json` files; `scripts/check_gate_claims.py` fails when the row
count and the entry-point count differ, and when a documented default contradicts
the guard in the hook's script. The two engineering-discipline hooks are **always
on** once that plugin is installed, with no environment gate: they are its
mechanical layer, not options. `ruff_format` formats, once at the end of the turn,
the `.py` files edited in that turn whose project declares ruff (`ruff.toml`,
`.ruff.toml`, or a `[tool.ruff]` table); it is non-blocking and needs Claude Code
>= 2.1.218. `uv_enforce` blocks pip/poetry/virtualenv inside uv-managed projects;
`CLAUDE_ALLOW_PIP=1` overrides one command. Both append one line per firing to a
local `hook-log.ndjson` with no command text; nothing is sent over the network
(the plugin README gives the fields and where the file lives).

Every hook starts as `uv run --directory "${CLAUDE_PLUGIN_ROOT}" --no-env-file ...`, in the
folder of its plugin: no file of the folder that is open (`.venv`, `.python-version`, `uv.toml`,
`pyproject.toml`) chooses the Python or the uv settings of a hook, unless the plugin itself is
loaded from inside that folder. The variables of your session still count: an activated
environment (`VIRTUAL_ENV`) and the `UV_*` ones, where a relative path starts at the folder of
the plugin. A hook you registered by hand needs the same two options, with the path of the
plugin, right after `run`. The hooks do trust your own uv cache: whoever can write there can
already write to the rest of your files.

The rule for every other hook here: **it ships on with a documented opt-out, or
it ships in observe mode, or it does not ship.** A hook behind a variable nobody
sets has never run, which reads as enforcement in the manifest and is absent in
the session. Observe mode is for a heuristic trigger (one that guesses, like the
pending-asks gate's ask detector): by default it records what it would have done
and prints nothing, `=on` turns it on (`=deny` for the series guard's leading-`cd` rule), and
`=0` turns it off. An exact trigger (a
command at program position, a resolved path, a tool name) ships on once its
end-to-end test passes.

Opt-outs (and `=on` or `=deny` for an observe-mode hook) go in the `env` block of `~/.claude/settings.json` (every project) or
`<repo>/.claude/settings.json` (one), e.g.
`{ "env": { "SESSION_WORKFLOW_ANCHOR_HOOKS": "0" } }`.

| Plugin | Hook (event) | Default | Control |
|--------|--------------|---------|---------|
| engineering-discipline | `ruff_format`: format the edited `.py` files at end of turn (PostToolBatch) | always on | no gate |
| engineering-discipline | `uv_enforce`: block pip/poetry/virtualenv in uv projects (PreToolUse) | always on | no gate; `CLAUDE_ALLOW_PIP=1` overrides one command |
| session-workflow | Control-anchor re-injection on compact, resume, clear and startup; the starting session's own anchor ranks first (SessionStart) | on | `SESSION_WORKFLOW_ANCHOR_HOOKS=0` |
| session-workflow | Stale skill-body check on resume and compact (SessionStart) | on | `SESSION_WORKFLOW_STALE_BODY_CHECK=0` |
| session-workflow | Anchor size warning after a write to an open anchor, and the record of the session that wrote it (PostToolUse) | on | `SESSION_WORKFLOW_ANCHOR_HOOKS=0`, the same switch as re-injection |
| session-workflow | Feedback-debt nudge: one line of context on the next owner-typed prompt, never a block (UserPromptSubmit; silent unless a feedback-targets file resolves) | on | `SESSION_WORKFLOW_FEEDBACK_NUDGE=0` |
| session-workflow | Pending-asks gate: keeps the open asks and starts a new round on an owner-typed prompt (UserPromptSubmit) | observe by default | `SESSION_WORKFLOW_FINAL_BLOCK_GATE=on` advises, `=0` turns it off |
| session-workflow | Pending-asks gate: records the open asks the final message left out, until an `Answered` or `Withdrawn` line closes each; with `=on`, names them as additionalContext (Stop) | observe by default | `SESSION_WORKFLOW_FINAL_BLOCK_GATE=on` advises, `=0` turns it off, the same switch |
| session-workflow | Reader reports: names a problem in their settings, the settings that differ from the defaults and each open panel that covers the folder, in at most 600 characters (SessionStart). The same switch rules the check of a closing message's four fields, which has no entry of its own | on | `SESSION_WORKFLOW_REPORT_FORM=0` |
| session-workflow | Series guard: records the repository of a PR a `gh pr create` printed (PostToolUse on Bash/PowerShell) | on | `SESSION_WORKFLOW_SERIES_GUARD=0`; `=observe` logs without denying |
| session-workflow | Series guard: denies a second `gh pr create` in one repository and session unless it carries `KEEL_SERIES=<series file or spec>` or `KEEL_SERIES=none:<reason>`; a Bash command that opens with a `cd` out of the session's start folder is only logged, because most of the calls it matched had not moved the folder (PreToolUse on Bash/PowerShell) | on; the `cd` rule observes | `SESSION_WORKFLOW_SERIES_GUARD=0`, the same switch, for both rules; `SESSION_WORKFLOW_LEADING_CD_GUARD=deny` makes the `cd` rule refuse, `=0` turns it off alone |
| session-workflow | Governance-change notice: records the hash of the governed `CLAUDE.md` once per session, so a compact or resume keeps the old baseline (SessionStart) | on | `SESSION_WORKFLOW_GOVERNANCE_NOTICE=0` |
| session-workflow | Governance-change notice: one line of context naming the changed governed `CLAUDE.md` and to re-read it, once per change, on owner-typed and synthetic prompts (UserPromptSubmit) | on | `SESSION_WORKFLOW_GOVERNANCE_NOTICE=0`, the same switch |
| session-workflow | Owner-acts gate: records the latest owner-typed prompt per session (UserPromptSubmit) | on | `SESSION_WORKFLOW_OWNER_ACTS_GATE=0`; `=observe` logs without denying |
| session-workflow | Owner-acts gate: denies a governed CLAUDE.md or settings write, a `claude plugin` change, a user or machine environment variable, or a `git config --global` write unless an owner sentence names it (PreToolUse) | on | `SESSION_WORKFLOW_OWNER_ACTS_GATE=0`, the same switch; `=observe` logs without denying |
| humblepowers | Dispatch router hint injected on each substantive prompt (UserPromptSubmit) | on | `HUMBLEPOWERS_DISPATCH_PROMPT_INJECT=0`, or `HUMBLEPOWERS_DISPATCH_ROUTER=0` to disable the router itself |

Three hooks were retired rather than defaulted on: the toolkit-inventory session
start inject (the harness already lists skills and descriptions in the system
prompt), the data pre-shipping checklist Stop nudge (exhortation through a hook,
against seven runnable data checks that reject rather than remind, which a
project wires into its own CI), and the skill-exercise ledger (a second write path for a fact the
session transcript already carried — the feedback-debt nudge reads the transcript).
humblepowers 0.18.0 removed two more, the subagent verification gate and the
spawn-routing hint; its CHANGELOG gives the evidence. session-workflow 0.29.0
removed the pending-asks gate's PostToolUse entry on the desktop next-step box
tool: the collection hooks none of the desktop app's own tools.

## Optional output style

`step-digest` (session-workflow) keeps working narration lean and ends each turn that
did work with the same four bold fields, always in this order: **Outcome** (what changed
for you), **Decisions** (a numbered list, or `None`), **Next** and **Ask**. A new decision
is explained once, with its options, a recommendation and what happens if it waits; an
open one takes one line until it is answered or withdrawn. A notice, an explanation and
the state of a program use the same fields, each with its own limit, and a series of
changes ends with a project report; a short answer keeps no fields. A long agent-driven run
then reads back from its closing messages instead of its full transcript. Off by default — pick it under
`/config`, or set `"outputStyle": "session-workflow:step-digest"` in your user or
project settings. (The plugin ships it under that namespaced name; the bare
`step-digest` resolves only for a project-local `.claude/output-styles/` file.)

The style works on its own. For long work, the `reader-reports` skill keeps a panel, one
page with the open decisions and a glossary. It also holds the template of the project report,
a document that places a reader who comes back after days (what the project is, where it
stands, how it works, what the cycle did, what to decide) when a series ends, a study is
delivered, a line of work stops or changes direction, or you ask for one. Both are local files
unless its settings allow a private link. The labels, the limits and the rest are optional
settings, in
`plugins/session-workflow/skills/reader-reports/references/settings.md`.

## Versioning

Each plugin pins a semantic `version` in its `plugin.json`. **Bump it on every
release** — Claude Code only pulls an update when the version changes. Do not set
`version` in both the manifest and a marketplace entry (the manifest wins).

## Development

```text
git config core.hooksPath .githooks   # arm the tracked hook wrappers (or: railform arm)
uvx --from pre-commit==4.6.2 python -m pre_commit run --all-files  # run every commit gate now
uv run --no-project --with pyyaml -- python scripts/run_tests.py    # run every test_*.py (no pytest needed)
uv run --no-project --with pyyaml -- python scripts/validate_plugins.py  # structural marketplace checks (PyYAML catches the frontmatter colon-space trap)
```

`AGENTS.md` is generated by `scripts/gen_agents_md.py` and is freshness-gated in
pre-commit and CI — never hand-edit it. Its entries come from skill / command /
output-style frontmatter; change the frontmatter and re-run
`uv run --no-project -- python scripts/gen_agents_md.py`. Its opening text,
with [keel](https://github.com/grimaldost/keel)'s block of work-unit nouns for work
in this repository, is kept in the generator; `CONTRIBUTING.md` says how that
block is renewed.

Formatting and lint are governed by `ruff.toml` (100-column, single quotes). CI
(`.github/workflows/ci.yml`) calls [railform](https://github.com/grimaldost/railform)'s
reusable workflow at a pinned commit (ruff lint + format, the full test suite,
the commit lane, the changelog gate over each plugin's `CHANGELOG.md`, hook and
adoption checks, zizmor) beside this repository's own
jobs (the register linter, the structural validator, the `AGENTS.md` freshness
gate, the env-gate claims check and the release-discipline gate), and its `gate`
job is the one required status. `railform.toml` holds this repository's
railform settings. `tag-watch.yml` checks daily that every released version is
tagged and `railform-tag-watch.yml` runs railform's release check (annotated
tags on the release pull request's merge commit) on every tag push and daily;
`currency.yml` runs a monthly toolchain drift check.

## Layout

```text
.claude-plugin/marketplace.json
plugins/
  engineering-discipline/   .claude-plugin/  skills/  hooks/
  experiment-discipline/    .claude-plugin/  skills/
  session-workflow/         .claude-plugin/  skills/  hooks/  commands/  output-styles/
  humblepowers/             .claude-plugin/  skills/  hooks/
scripts/                    repo gates (see CONTRIBUTING)
evals/                      harness/  tasks/  trigger/  config.json
assets/                     brand assets (see assets/README.md)
```

## License

MIT
