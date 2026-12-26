---
name: refresh-models
description: Review and update the model rows choosing-models ships. Run /refresh-models to detect lineup drift against the platform's current model list, read the release notes, and produce a reviewable changeset (models.toml and factory-routes.json lineup edits plus any guidance edits) for approval. Mechanical lineup changes are applied on approval; admission and doctrine edits are never auto-applied without measured evidence. Manual-only.
disable-model-invocation: true
user-invocable: true
allowed-tools: Bash, Read, Edit, Grep, Glob, WebFetch
---

# Refresh Models

The update leg of the choosing-models freshness loop. Detection compares data
sources already in the session; **this command does the reasoning** — reading
release notes and deciding what, if anything, the model rows should say
differently. Never auto-apply admission or doctrine edits; propose, then let
the user approve. The skill is manual-only: `disable-model-invocation` keeps a
harness that reads it from loading the skill unprompted, and where the harness
ignores the flag, run it only when the user asks for it by name or as
`/refresh-models`.

The data is in the sibling `choosing-models` skill of this plugin:
`${CLAUDE_PLUGIN_ROOT}/skills/choosing-models/models.toml`, which translates tier
words, and `factory-routes.json` beside it, which routes when a machine has no
routes file. A test holds the two equal. Where `model_routes.py check` finds a
routes file, that file routes and this table does not: tell the user to update it
at its source. These paths, and the script paths below, are relative to this file
if the variable isn't set.

## Workflow

1. **Detect.** Run the check:

   ```bash
   uv run --no-project -- python \
     "${CLAUDE_PLUGIN_ROOT}/skills/choosing-models/scripts/lineup_check.py" <session model id>
   ```

   It exits 1 and names the absent model when the session is running on something
   the tier data does not list. Then compare `models.toml` against the platform's
   model reference (the claude-api skill's table, or the published models page
   via a web-fetch tool, or a page the user pastes where there is none) for the
   drift a single id cannot show: a current model missing from the table, a
   listed model no longer current, a list price in `factory-routes.json` that
   changed, or `review_by` in the past. No drift and not past `review_by` →
   report "lineup current" and stop.

2. **Read the changes.** For each drifted entry, read the vendor's release
   notes or model documentation for what actually changed — capability tier,
   pricing shape, tokenizer, knobs. Do not guess from the model name alone.

3. **Classify each delta:**
   - **lineup-only** — a new model takes an existing tier's place, an alias or
     availability changed. Action: edit the `[[models]]` rows and that model's
     routes in `factory-routes.json`.
   - **guidance-affecting** — the class a model is admitted at should move.
     Action: propose the edit *plus* the measurement it needs, from a registered
     eval harness when one is installed, never a release note alone.
   - **needs-human** — a judgment call (a new tier, a pricing regime change).
     Flag it; do not decide.

4. **Present a reviewable changeset**, grouped: the mechanical lineup
   diff, the proposed guidance edits with cited rationale, the needs-human
   list.

5. **On approval:** apply the mechanical edits (and only explicitly approved
   guidance edits). Stamp `last_reviewed`, advance `review_by` (quarterly by
   default) and date the prices and reach you checked in `factory-routes.json`.
   `choosing-models/scripts/emit_lineup.py` then prints the block authoring
   pastes into an artefact, carrying that stamp.

6. **Walk the mirror sites** — run it, do not perform it:

   ```bash
   uv run --no-project -- python \
     "${CLAUDE_PLUGIN_ROOT}/skills/refresh-models/scripts/mirror_check.py"
   ```

   It reads the bindings file (`$MODEL_MIRRORS_FILE`, else
   `~/.claude/model-mirrors.toml`), holds each site's stamp against
   `[meta].last_reviewed`, and greps the registered roots for `[[retired]]`
   strings — the catch-all for a mirror nobody wrote down.

   **Report its closing line verbatim, the SKIPPED case included**: an absent
   registry is fine, but then nothing was checked, and that must never read as
   all-clean. Then do the part only you can — decide what each finding means in
   its own repository, honour its `vocabulary` (a family-named copy is
   translated, not substituted), and propose the edit in that repo's process.
   Fields and the rule the registry enforces: `references/mirrors-file.md`.

## Guardrails

- *All change is intentional and traceable*: a reviewed diff with cited
  rationale, never a silent edit.
- Admission and tier-assignment changes without measured evidence are
  needs-human by definition.
- Leave the plugin `version` bump and commit to the user.
