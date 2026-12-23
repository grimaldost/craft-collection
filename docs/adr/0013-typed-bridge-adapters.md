# ADR-0013 - Hooks on other harnesses: a typed bridge, not per-plugin adapters

- **Status:** Accepted
- **Date:** 2026-12-20
- **Supersedes:** ADR-0003

## Context

ADR-0003 split each hook into a pure core and a thin per-harness adapter, and
wrote the adapters on demand. In practice one adapter exists, in
`plugins/engineering-discipline/hooks/harness_adapters.py`, and it serves one
plugin. The hooks of the other plugins (the series guard and the owner-acts gate
of session-workflow, for example) have no adapter, and a second harness would
need one per plugin, each translating a different payload shape and each able to
drift from the hook it wraps.

Meanwhile a separate public project, toolframe (an open-source bridge for
running Claude Code plugins on other harnesses), has built the other half: a
bridge that runs a plugin's hooks on opencode. It loads the plugins as
published, so the hook scripts run unchanged. It hands each script the payload
Claude Code would have sent, with the harness's native tool name kept and the
call's type added (a shell call, a file modification, a read), and it maps the
script's exit code and output back to the harness's own convention. The bridge
also refuses a call it cannot classify, so a tool the bridge does not know is
refused rather than let through unjudged.

## Decision

- **Claude Code runs each plugin's hooks natively**, exactly as before. Nothing
  in a plugin's hook behaviour on Claude Code changes.
- **Another harness runs the same hooks through toolframe's adapter.** The
  adapter owns the translation between the harness's events and Claude Code's
  payload. A plugin does not ship an adapter for each harness it might meet.
- **A script reads a call through the shared reader.** The reader is
  `plugins/session-workflow/hooks/tool_call.py` at this base. From the call's
  native tool name and type it answers which paths the call touches and which
  command it runs. A hook that must act on a file call reads it through the
  reader instead of matching tool names itself; for Claude Code's own names it
  keeps its existing reading. Plugins cannot import one another, so a plugin
  that needs the reader holds a byte-identical copy, and a test fails when the
  copies differ. The engineering-discipline copy and its equality test arrive
  with the hook that first needs them, not before.
- **`hooks/harness_adapters.py` stays as it is and is retired later.** It is not
  extended and gains no adapter. Its `block_message` is still imported by
  harness-kit's uv rule until harness-kit leaves this repository (ADR-0009 to
  ADR-0012 describe that kit), so the file is kept unchanged until then; once
  harness-kit has gone, a release of engineering-discipline removes the module
  and its test, with a changelog entry that names the removal. The enforcement
  ladder of ADR-0003 (block at act time, then at commit time through the
  pre-commit floor, then advisory text) is unchanged, and so is
  the commit-time floor in `adapters/pre-commit/`.
- **Adapter thinness still holds, one level up.** The adapter translates
  payloads and verdicts only; any rule lives in the plugin's script, where its
  tests are.

## Alternatives considered

- **Keep ADR-0003's per-plugin adapters.** Rejected: one adapter in several
  releases, a per-plugin maintenance surface that grows with every plugin and
  harness, and no shared place to refuse a call nobody classified.
- **Move the bridge into this repository.** Rejected: it is a runtime with its
  own launcher, relay and test harness, tied to opencode releases, and it would
  put that release cadence into the plugins' releases.
- **Rewrite each hook to read every harness's native payload.** Rejected: it
  puts harness knowledge in every script and multiplies the tests; the
  translation belongs on the harness side.
- **Delete `harness_adapters.py` now.** Rejected: harness-kit imports its
  `block_message`, and removing it is a breaking change outside this decision's
  reach.

## Consequences

- A plugin gains support for another harness by being read correctly by the
  shared reader, not by growing an adapter. The cost of a new harness falls on
  the bridge, once.
- The hooks' decision logic stays in one place, the published scripts, and the
  bridge's tests check it against the same payloads Claude Code sends.
- A plugin's hook changes can break the bridge, and the bridge's change can
  break a plugin. The two projects keep a parity record per hook entry, and a
  hook's digest changes whenever a script it runs changes, so a drift shows as a
  failed comparison and not as a silent difference in behaviour.
- `harness_adapters.py` is dead weight for a while. It is documented as retired
  in direction, and no new code may depend on it.
- Off-Claude-Code claims keep ADR-0006's rule: they name where they were
  measured.
