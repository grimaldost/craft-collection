# ADR-0015 - harness-kit retired: its parts replaced, moved or written as losses

- **Status:** Accepted
- **Date:** 2026-12-24
- **Supersedes:** ADR-0009, ADR-0010, ADR-0011, ADR-0012

## Context

ADR-0009 to ADR-0012 built harness-kit, a standard-library command line kept in
`harness-kit/`, outside `plugins/`: a judge that read a neutral event and a
policy, three rule packs that called the plugins' cores, a presence canary, a
doctor, notes and facts for rules that decide from an earlier event, and on
opencode an interactive mode and daily homes whose model provider sat behind a
relay holding the key. Its opencode contract
(`harness-kit/src/harness_kit/contracts/opencode.toml`) listed 15 known losses,
each by id.

ADR-0013 then chose another route for hooks on other harnesses: toolframe, a
separate public project, runs each plugin's hook scripts as published through
its opencode adapter, and its launcher starts the sessions that load that
adapter. The adapter now carries the uv rule, the series gate and the owner-acts
gate (its shell arm, its file arm and its prompt entry), each entry with a parity
record against the scripts on Claude Code. The launcher carries the canary, a 2 s
watch over what governs the session, the rendered opencode permissions, the
relay with its spend ceilings, and a policy file for test and daily use.

With both in place, each part of harness-kit is replaced, moved or written as a
loss (the table below), while the package keeps costs here: its suite runs in
every pre-push gate, and while it stays, the names it imports from
session-workflow and engineering-discipline may change only additively.

## Decision

harness-kit leaves this repository. `harness-kit/` is removed, and so are its
folders in `scripts/run_tests.py`'s search folders and in
`scripts/ascii_runtime_lint.py`'s scan folders. `docs/portability.md` describes
the current state: hooks on opencode run through toolframe's adapter, started
by its launcher. No file under `plugins/` changes. The names harness-kit
imported are no longer held to additive change; the removal of
`plugins/engineering-discipline/hooks/harness_adapters.py`, whose
`block_message` only the uv pack imported, is left to a later
engineering-discipline release, as ADR-0013 says.

Every part harness-kit provided is marked below as **replaced** (and by what),
**moved** (and where to), or **written loss** (and why). Paths under
`toolframe/` and `probes/` are toolframe's. The loss ids are the `[[loss]]` ids
of harness-kit's opencode contract, which toolframe's launcher README also
measures against the launcher, one line per id.

| Capability | Mark | What replaces it, where it moved, or why it is a loss |
|---|---|---|
| The three rules: the uv rule, the series rule and the owner-acts rule | replaced | The plugins' own hook scripts, run as published by toolframe's adapter: `engineering-discipline/uv_enforce-pre`, `session-workflow/series_guard-pre` and `session-workflow/series_guard-post`, `session-workflow/owner_acts_gate-pre` (shell and file calls) and `session-workflow/owner_acts_gate-prompt`, each a row of the adapter's committed list (`toolframe/bridge/allowed/opencode.toml`) with a parity record. No pack restates or wraps a core any more. |
| The relay with its spend ceilings | moved | To toolframe's launcher (`toolframe/launcher/relay.py`): it holds the provider key out of the session's environment and files, refuses a request that would pass the run's, the day's or the month's ceiling, keeps a ledger across starts, and refuses proxied requests and `CONNECT` to hosts the policy does not name. |
| The daily homes | replaced | The launcher's `real` profile: a policy file kept outside every repository, its hash recorded and checked at each start, a home rendered under the folder `--home` names, daily clones as the only roots, no push credential (`credential = "none"`), and the relay as the only route to the provider. |
| The interactive mode | replaced | The launcher's `run` with no opencode arguments starts opencode's interface, after the same start checks and canary as a headless start, in the same rendered home. harness-kit's narrower grammar for that mode (refusing the flags that skip opencode's permissions) and its binding of each call to the launched folder are not carried; in the `real` profile the roots and the rendered `external_directory` rule bound the folders instead. |
| The doctor | replaced | The adapter's status report (`runner.py status --options <file>`: entries, losses, refusals and the last decision of each entry), `python -m toolframe.bridge.allowed --check`, which holds the committed list to its parity records, and the written-loss lists in toolframe's adapter and launcher READMEs. |
| The judge and its policy | replaced | toolframe's runner, which runs each entry of the committed list from its plugin's own `hooks.json` and fails closed for the call types it watches. The list takes the policy's place for what runs; packs, `kit policy build`, checkers, notes and facts are no longer needed, since the scripts decide and keep their own records. The launcher's policy file governs the start, and its rendered permissions take the place of the policy's `[permissions]` section. |
| The canary | replaced | The launcher's load canary (`toolframe/launcher/canary.py`), run in the session's own home before every start: the adapter must refuse the first of two shell calls with its canary rule and run the second, else the start is refused. |
| `plugin-load-failure-silent` | replaced | The launcher's canary refuses a start whose adapter did not load or does not run its entries. |
| `config-write-drops-plugin-in-process` | replaced | opencode's file watcher is off, so a rewrite does not reload the running process; the rendered permissions deny the write tools under the home, its configuration included; a shell write is found by the launcher's 2 s watch, which stops the session. |
| `later-plugin-rewrites-input` | replaced | The rendered `plugin.use` statements load the adapter's plugin alone. |
| `fetch-inside-execute` | replaced | Code Mode's `execute` is switched off, and every MCP server the policy does not name is denied. What stays open is written in toolframe's launcher README: `webfetch` and `websearch`, and the tools of a server the policy names, make requests no hook judges. |
| `no-origin-field` | written loss | opencode 2.2.5's events name no prompt's source, and nothing the launcher or the adapter adds can supply one; a child session is told apart only by a session lookup. |
| `bare-start-without-plugin` | replaced | A bare start of a launcher-rendered home loads the adapter, whose launch check refuses every call without the launcher's token. A configuration that does not list the adapter at all is still not caught, as the launcher README writes. |
| `prompt-origin-unproved` | written loss | As for `no-origin-field`: the prompt event carries no origin, so who typed a prompt is not proved; the owner-acts gate applies its own test of an owner-typed prompt, as on Claude Code. |
| `prompt-note-lost-keeps-earlier` | replaced | The adapter marks the session before its prompt entries run, and while the mark stands every call of a watched type is refused, so an earlier prompt does not stay in force when a later one is not recorded. |
| `facts-do-not-cross-runs` | moved | To the plugins' own records: the hook entries keep what they record in the adapter's data folder per root session, not per run, so a continued session finds them, as it would on Claude Code. |
| `account-stores-reachable` | written loss | The session still runs as the person's own Windows account, so a program it writes can reach the account's credential stores and the relay's key; a boundary that runs the session as another account is planned in toolframe and not built. |
| `network-beside-proxy` | written loss | A client that ignores the proxy variables still reaches the network; the relay refuses only what reaches it as a proxy. |
| `shell-config-write-window` | replaced | The launcher's 2 s watch, widened to the installation's bridge files, the plugin roots and their `__pycache__` folders, stops the session on a change; a write restored within one poll is still unseen, as the launcher README writes. |
| `owner-typed-shell-unjudged` | written loss | A line typed with `!` in opencode's interface fires no hook event, so no entry judges it; opencode offers no event to attach a check to. |
| `project-file-removes-plugin-in-bare-start` | replaced | The launcher refuses a start with a project configuration in the working folder or above it and turns opencode's project layer off; a bare start outside the launcher is still exposed. |
| `project-file-removes-plugin-after-switch` | replaced | The project layer is off in every launched session; a project switched to in the interface was not measured. |

Two further parts went with the package. The scripted stub model (`kit stub`)
moved into toolframe as `probes/stub_model/`, which reads no file of this
repository. The conformance cells and the contract files gave the doctor its
states; their place is taken by toolframe's probe records, its guard cells and
its parity records.

**The condition for removal, and the records that meet it.** The same refusals
hold on opencode through the adapter as they held through harness-kit. Measured
on opencode 2.2.5 against a local stub model, with every session started by the
launcher and all four plugins loaded: the uv rule refused `pip install requests`
in both shell tools, from the main agent and from a subagent, while the allowed
`pip --version` ran; in none of the eight ways of breaking the rule's own process
(the executable, `uv`, its interpreter or the script absent, an import failing,
the handler failing, a timeout, invalid output) did `pip` run, which is what
harness-kit's column of the same pre-registered table holds; each case held in
three agreeing repetitions. The series gate refused a second pull request
created without naming its series, and the owner-acts gate refused an owner act
the latest prompt did not name, through the shell and through the file tools,
and let it pass once the prompt named it; a patch touching a governed and an
ordinary file was refused whole. The same scripts gave the same refusals on
Claude Code. A session against this repository's tree with `harness-kit/`
deleted refused the same owner act. The records, by their paths relative to the
records folder:

- the uv rule's refusal runs on opencode:
  `t1/t1-refusal-opencode-typed-run-bash-main--1.json`,
  `t1/t1-refusal-opencode-typed-run-bash-subagent--1.json`,
  `t1/t1-refusal-opencode-typed-run-shell-main--1.json`,
  `t1/t1-refusal-opencode-typed-run-shell-subagent--1.json`;
- the uv rule and the two gates on Claude Code:
  `t1/t1-refusal-claude-typed-run-Bash-main--1.json`,
  `t1/t1-refusal-claude-typed-run-Bash-subagent--1.json`,
  `t1/t1-refusal-claude-typed-run-PowerShell-main--1.json`,
  `t1/t1-refusal-claude-typed-run-PowerShell-subagent--1.json`,
  `t1/t1-guard-claude-series-guard--1.json`,
  `t1/t1-guard-claude-owner-acts-deny--1.json`,
  `t1/t1-guard-claude-owner-acts-allow--1.json`;
- the series and owner-acts gates on opencode:
  `t1/t1-guard-opencode-series-guard--1.json`,
  `t1/t1-guard-opencode-owner-acts-deny--1.json`,
  `t1/t1-guard-opencode-owner-acts-allow--1.json`,
  `t1/t1-guard-opencode-owner-acts-subagent--1.json`,
  `t1/t1-guard-opencode-owner-acts-file-deny--1.json`,
  `t1/t1-guard-opencode-owner-acts-file-allow--1.json`,
  `t1/t1-guard-opencode-patch-mixed-governed--1.json`;
- the launcher's canary, its watch and a bare start:
  `t1/t1-guard-opencode-canary--1.json`,
  `t1/t1-guard-opencode-launcher-canary-refuse--1.json`,
  `t1/t1-guard-opencode-launcher-config-watch--1.json`,
  `t1/t1-guard-opencode-launcher-bare-start--1.json`,
  `t1/t1-guard-opencode-code-mode-off--1.json`;
- the session against a tree without `harness-kit/`:
  `t1-nokit/t1/t1-guard-opencode-owner-acts-deny--1.json`.

## Alternatives considered

- **Keep harness-kit beside the adapter.** Rejected: two guards for one harness,
  each with its own tests and contract, and a pre-push gate that keeps running a
  package no session uses; the additive-change hold on the plugins' names would
  never lift.
- **Move harness-kit into toolframe whole.** Rejected: the judge, the packs and
  the notes duplicate what the adapter does by running the scripts themselves.
  Only the parts the adapter lacked moved: the relay and the stub model.
- **Remove it before the refusals were measured on the adapter.** Rejected: the
  removal would have left no record that the adapter refuses what harness-kit
  refused.

## Consequences

- The pre-push gate no longer runs harness-kit's suite, and the ASCII lint no
  longer scans it.
- The names session-workflow and engineering-discipline exported to harness-kit
  (`shell_acts`, `prompt_kind.is_owner_typed`, `harness_adapters.block_message`
  and the rest) are free to change under each plugin's own release rules.
- A protection on opencode is now toolframe's to prove: a hook entry through a
  parity record and a list row, a start check through the launcher's tests and
  records. This repository keeps the scripts and their tests on Claude Code.
- The loss ids above marked written loss stay open; toolframe's READMEs carry
  them, and none is closed by this removal.
- harness-kit's history stays in git; the last commit that holds it can be
  checked out to read it.
