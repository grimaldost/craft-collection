# Using craft-collection from any agent

The skills are plain Agent Skills (`SKILL.md` + `references/` + `scripts/`);
Claude Code is one consumer, not a requirement. This page is the map for every
other harness. Decisions behind it: `docs/adr/0001`–`0006`, and their
successors `0013`–`0015`.

## Installation matrix

| Harness | Install | Discovery | Updates |
|---|---|---|---|
| Claude Code | `/plugin marketplace add grimaldost/craft-collection` + `/plugin install <plugin>` | plugin skill dispatch | version bump per `plugin.json` |
| Any agents.md-reading harness (Codex CLI, Gemini CLI, Cursor, Copilot, custom agents) | `git clone https://github.com/grimaldost/craft-collection` | repo-root `AGENTS.md` (generated index: name + trigger + path per skill) | `git pull` |
| Harness with its own skills directory | clone, then point/symlink `plugins/*/skills/*` into its skills location | its native dispatch + `AGENTS.md` | `git pull` |
| Any repo's pre-commit (no agent at all) | reference this repo in `.pre-commit-config.yaml` | n/a | bump the pinned `rev` |

`AGENTS.md` is generated (`scripts/gen_agents_md.py`) and freshness-gated —
never hand-edit it. Off Claude Code there is no per-plugin update granularity:
you track the repo (pin a SHA if you need reproducibility).

## Enforcement ladder

The mechanical layer degrades explicitly; each tier states what it does and
does not guarantee.

| Tier | Mechanism | Guarantees | Does NOT guarantee |
|---|---|---|---|
| Act-time | Claude Code hooks (`ruff_format` PostToolBatch, `uv_enforce` PreToolUse); on opencode, the hooks toolframe's adapter runs (below) | a bad command is blocked before it runs; every `.py` file edited in a turn is formatted at the end of that turn, when its project declares ruff (a `ruff.toml`, a `.ruff.toml`, or a `[tool.ruff]` table in `pyproject.toml`); a file in any other project is left as written | anything on a harness without hooks |
| Commit-time | the pre-commit floor: `adapters/pre-commit/craft-floor.yaml` (ruff + the `check-uv-hygiene` hook this repo exports via `.pre-commit-hooks.yaml`), plus `experiment-rigor-validate` / `experiment-rigor-render-check` from the same file for projects keeping experiment records | residue and format drift cannot be committed; an experiment record cannot be committed out of sync with its report or its frozen pre-registration | that the mistake never happened — it is caught after the fact |
| Advisory | the rules stated in `AGENTS.md` and the skill bodies | the agent read the rule | that the agent followed it |

The floor pins this repository by `rev` (a full SHA, since the repository tags
plugins rather than the repository as a whole). Re-pin it when a hook the
floor relies on changes: a new export, or a fix to one of the exported hooks. The
`rev` must be a commit on `main` at or after the export a consumer needs, so a
consumer adopting an experiment-rigor gate takes a `rev` that already carries it.

On opencode, the hooks run through toolframe, a separate public project
(ADR-0013): its adapter runs each plugin's hook scripts as published, with the
payload Claude Code would send, and refuses a call of a watched type when it
cannot decide. An entry runs only when it is a row of the adapter's committed
list with a parity record against the scripts on Claude Code; so far those are
the uv rule, the series gate and the owner-acts gate (its shell arm, its file
arm and its prompt entry). The other entries are written losses on opencode,
listed in the adapter's README. The skills, the `anchor` command and the output
style reach an opencode session through the adapter as well. Sessions that load
the adapter start through toolframe's launcher, which proves the adapter is
loaded with a canary before each start, stops a session whose configuration,
bridge files or plugin roots change, and reaches the model provider only through
a local relay that holds the key and keeps spend ceilings. A refusal there is
feedback to the model inside one turn, not prevention: the session runs as the
user's own account. The launcher's README says what it holds and what it does
not. ADR-0015 records how each part of the earlier command line that judged
events outside the harness was replaced, moved or written as a loss when it left
this repository.

## Commands and output styles, by hand

Both are plain markdown an agent can be pointed at — no command/output-style
runtime needed:

- **anchor** (`plugins/session-workflow/commands/anchor.md`) — say "follow the
  instructions in that file" (optionally with `close` / `close --stale` as the
  argument). It snapshots the run's control anchor to `.claude/anchors/`.
- **step-digest** (`plugins/session-workflow/output-styles/step-digest.md`) —
  paste or reference it as a standing instruction ("communicate per this file");
  it defines the lean narration, the forms of a closing message in its four
  fields (Outcome, Decisions, Next, Ask) and the lines that keep a decision open
  or close it. The project report, a document that places a reader who comes
  back after days (what the project is, where it stands, how it works, what the
  cycle did, what to decide) when a series ends, a study is delivered, work
  stops or changes direction, or one is asked for, reaches any harness too, as
  text: its template is
  `plugins/session-workflow/skills/reader-reports/references/project-report.md`.
  The hook that checks the fields on Claude Code does not come with the text:
  another harness needs a bridge for it.

## Measurement scope (read before claiming parity)

The toolkit is designed for any agents.md-reading harness; **trigger behavior
is measured on Claude Code only** (trigger datasets, sealed holdouts, and
correct-usage suites under `evals/`, spawned through the `AgentRunner` seam's
single backend, headless `claude -p`). Until a second runner backend exists
and the suites have run on it, "works on harness X" is a design claim, not a
measured one — phrase it that way.

## MCP (deferred, with a named trigger)

An MCP server exposing the utility scripts as tools and the skills as
resources is deliberately not built (ADR-0004). Revisit when a concrete
consumer that cannot read files — or a user request — demands it; nothing in
the current layout blocks adding it as a complement.
