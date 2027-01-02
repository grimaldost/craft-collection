# session-workflow

Manage the work *around* the work: capture session knowledge and distill it into
durable guidance, hand work off to a fresh context, convene fresh-eyes review
panels, behaviorally evaluate your skills, stay aware of your toolkit, sign
agent-assisted work with machine-generated provenance trailers, and run the
tool-dogfooding feedback loop (capture + triage).

## Output style

- **step-digest** — lean narration while working, then a closing message in four bold
  fields, always in this order: **Outcome**, **Decisions**, **Next**, **Ask**. Off by
  default; select it under `/config` or set
  `"outputStyle": "session-workflow:step-digest"` in your user or project settings.
  Without it no reply changes.
  - **The forms:** a turn reply (up to 900 characters), a notice that something ended and
    nothing changes for you (400), an explanation, which is any answer of more than 400
    characters (2,000), and the program state, when you ask how things stand or are back
    after more than a day (1,200), all in the four fields and with the decisions left out of
    the limit; then the project report and the panel, pages of their own, and the hand-back
    between agents. Only a direct answer or question of up to 400 characters has no fields,
    while no numbered decision is open.
  - **Decisions:** a numbered list, or `None`. A new one is explained once, in up to 700
    characters: the question, its context, the options, the recommendation and what happens
    if it waits. Every later message gives it one line,
    `Still open (since <date>): <the ask>? <recommendation>`, until
    `Answered (<the ask>): "<the reader's words>"` or `Withdrawn (<the ask>): <reason>`
    closes it. **Ask** then puts the choice of one of them in a few words and says how many
    others wait, `Decision 1: now or next week? (one more waits)`, also when the host shows the
    question in a next-step box. A number holds only in its message.
  - **With a panel** (the `reader-reports` skill, below), every new decision goes to the
    panel, a message explains the first three and gives the others a line each, and each
    message of a session that works on that program ends with the panel's link or path.
    Without one, all are explained in the message.
  - **The check of the fields:** a hook reads each closing message and keeps what it finds
    wrong: a label missing, repeated or out of order, an `Ask` missing beside a new decision,
    a panel's link that earlier messages carried and this one does not, or a message of more
    than 900 characters, code blocks apart, with no fields at all. It says so once, at the next
    prompt, for the next message; the one you already have is not written again.
  - The labels, the limits and the number of decisions explained in full are settings:
    `skills/reader-reports/references/settings.md`.

## Skills

- **reader-reports** — the project report and a panel per program. The project report is a
  document that places a reader who comes back after days (what the project is, where it
  stands, how it works, what the cycle did, what to decide) when a series ends, a study is
  delivered, a line of work stops or changes direction, or you ask for one (only then with
  `project_report` set to `"asked"`). The panel is for a program (a long piece of work, in
  one repository or several): one page with its open questions, what is under way, documents
  and a glossary, rendered by `scripts/panel.py` from `panel.json` and `panel.md` after
  every command. A question closes only with the reader's words or a reason, the session
  that put it is the one told, and nothing is sent anywhere unless `panel.link` is on. A
  panel is due when a series is planned or a second session joins the program, for a reader
  who chose the `step-digest` style (`"outputStyle": "session-workflow:step-digest"` in your
  user or project settings), when asked for, or when a project report is due on a project
  that goes on and has no panel of its own. Settings in `references/settings.md`.
- **journaling-sessions** — capture a work or reference-reading session into
  structured, separable, retrieval-ready entries for a long-term memory store.
  Runs an automatic internal multi-pass (capture → coverage self-check → fill
  gaps), so a single invocation produces thorough output — no need to ask for
  "multiple passes." Generic core + on-demand references (output format,
  reference-ingestion taxonomy, coverage check, writing-for-retrieval).
- **consolidate-knowledge** (`/consolidate-knowledge`, manual-only) — the downstream pass that
  distills many `journaling-sessions` entries across sessions into durable,
  higher-level guidance: cluster related entries → synthesize one generalization
  each → a strict promotion gate (reinforced · specific · non-reconstructable ·
  actionable) → reconcile supersession. Under-promotes by design.
- **context-handoff** — author a paste-ready, self-contained brief for a fresh
  context: a new Claude Code session, a spawned task, a teammate, or an issue.
  Auto-triggers on phrasing like "spin this off", "hand this off", or "new session
  for this". SUBTASK mode (an artifact comes back) and FORK mode (continues
  independently). For in-session parallel work, prefer the Task tool / subagents.
  `references/phase-briefs.md` lists, per phase of work, the disciplines a brief
  names and their load order, and the closing block every brief carries.
- **review-panel** (`/review-panel`) — convene fresh reviewer subagents that are
  blind to the conversation and to each other, pointed at an artifact you've
  anchored on from adversarial angles. Neutral brief, structured comparable
  output, synthesis over averaging, a stakes-scaled ladder that starts at one
  reviewer. Needs fresh-context reviewer spawning (sequential clean contexts as
  the fallback); shows the plan + cost and asks before firing.
- **evaluate-skill** (`/evaluate-skill`, manual-only) — behaviorally evaluate a skill by running
  it headless many times: triggering (recall / specificity), correct-usage (rubric
  judge), and a with/without baseline, each with Wilson 95% CIs. Ships the eval
  engine in `scripts/`. Spawn backend: headless Claude Code today; cost-gated.
- **toolkit-awareness** — `scripts/scan_toolkit.py` produces a live inventory of
  installed skills / commands / agents / hooks (no hand-maintained list); the
  skill adds durable guidance on referencing the toolkit in prompts and specs.
- **llm-signature** — sign agent-assisted work with a machine-generated
  provenance signature: an `Assisted-By` git trailer naming the exact model that
  wrote and orchestrated the change (its only appearance — never a commit
  co-author), and an `Agent-Stack` trailer naming the harness and enabled plugin
  versions, each with its marketplace as a lookup key. Rendered by
  `scripts/render_signature.py` from live sources (session transcript,
  `claude plugin list`, `claude --version`) — never typed from memory; `--apply`
  doubles as a `prepare-commit-msg` hook that also scrubs
  `Co-Authored-By: Claude` / "Generated with Claude Code" boilerplate. Trailer
  grammar in `references/spec.md` (`llm-signature/v1`).
- **tool-feedback** — write a per-session dogfooding feedback report for each
  registered in-development tool the session exercised, into that tool's own
  feedback directory: what worked, severity-tagged friction, misses with the
  phase that should have caught them, vacuous gates, and proposals with stable
  finding IDs (`<file-stem>#<n>`). Targets come from a user-supplied
  `feedback-targets` table — the skill never hunts the filesystem. Offer-first
  when self-activated. Its recurrence check rebuilds the index and runs
  `build_feedback_index.py --grep` on the candidate's key terms, which prints each
  matching finding whole.
- **feedback-triage** (`/feedback-triage`, manual-only) — the downstream pass: cluster a
  tool's accumulated feedback reports by underlying cause, reconcile what
  already shipped, assign dispositions (ATTACK / ROUTE OUT / DECLINE), apply a
  promotion gate (reinforced · specific · actionable), and emit a
  leverage-ordered, status-tracked backlog doc. Defers to a tool-registered
  triage template (e.g. keel's reflection-triage) when one exists. A ROUTE OUT
  row names the report it delivered to the other tool's feedback directory, and
  `triage_audit.py coverage` fails a routed row whose report does not exist.
- **compaction-survival** — maintain a persisted, re-readable control anchor
  (mission, plan pointer, live cursor, invariants, exact resume steps) so a
  long autonomous run survives context compaction without losing the plot —
  updated after each step, re-read at the start of each turn. The anchor's
  Invariants name the disciplines in force, and its Resume steps load each one
  before the first action.

## Command

- **/anchor** (`close` | `close --stale`; manual-only) — snapshot the run's control anchor to
  `.claude/anchors/` right now; a one-off backstop before a manual `/compact`,
  usable whether or not the `compaction-survival` protocol is armed.

Entries marked manual-only set `disable-model-invocation: true`: the owner runs
them as slash commands, and the model does not invoke them on its own.

## Hooks

The rule across this collection: **a hook ships on with a documented opt-out, or
in observe mode, or it does not ship.** A hook whose gate nobody sets has never
run, which is worse than an honest line of prose — it looks like enforcement in
the manifest and is absent in the session. Observe mode is for a heuristic
trigger: by default it records what it would have done and prints nothing (the
pending-asks gate and the leading-`cd` rule below). Opt-outs, and the value that makes an
observe-mode hook act (`=on`, or `=deny` for the leading-`cd` rule), go in the `env` block of your settings file
(`~/.claude/settings.json` for every project, `<repo>/.claude/settings.json` for
one):

```json
{ "env": { "SESSION_WORKFLOW_ANCHOR_HOOKS": "0" } }
```

There is no toolkit-inventory SessionStart inject. It was retired in 0.21.0: the
harness already places skill names and descriptions in the system prompt in
progressive-disclosure shape, and dropping the inject removed the fingerprint
cache layer that existed only to make it affordable. The serving-snapshot diff it
carried survives as the on-demand `scan_toolkit.py --check-serving <transcript>`.

- **SessionStart (compact/resume/clear/startup)** — re-inject the newest open
  control anchor's HEAD (`.claude/anchors/*.md`; content above the
  `<!-- anchor:tail -->` marker, whole file when marker-less) so a run survives
  compaction and process restarts; warns and names the others when several
  anchors are open in one directory. In a linked git worktree it leaves out an untouched
  copy of an anchor that was then closed in the main checkout, unless the session owns
  it; the sweeps do too. On `compact`, `resume` and `clear` it looks
  in both the directory the session started in (the first `cwd` in its
  transcript) and the current one, uses the better-ranked anchor (a live track
  beats a stale, parked, finished or non-anchor file; the start directory wins a
  tie), and names both when they differ. Among live anchors, one the starting
  session last wrote (`.claude/anchors/.owners.json`, kept by the PostToolUse arm
  below) ranks first even when another is newer; a session with a session id that wrote
  none of them gets a pointer instead of the HEAD (path, title, the session that did,
  the cursor's newest line, read-it-if-resuming, the close command), so a crash restart,
  which has a new session id, reads the file the pointer names; a stale or parked anchor
  keeps its tier plus one line naming the session. `--list-dormant` ends such an
  anchor's line with `owner: <session id>`. When the
  anchors directory exists it creates `.claude/anchors/.gitignore` (content `*`) if
  that file is missing, so the anchors and the hook's log never show as untracked; an
  existing `.gitignore` is never touched, and a missing anchors directory is never
  created. Every run past the opt-out leaves exactly one record (`v: 2`) naming its
  `outcome` (`full`, `pointer-stale`, `pointer-owner`, `parked`, `no-anchors`,
  `startup-too-old`, `bad-payload`, `error`, `emit-failed`), the payload's session and
  source, the anchor's recorded owner and whether the session owns an open anchor, in
  `anchor-hooks/log.ndjson` under `CLAUDE_PLUGIN_DATA` (the temporary folder when
  unset) and, when the anchors directory exists, in its `log.ndjson`. The outcomes
  that inject log `event: anchor-inject`, `emit-failed` logs `anchor-inject-failed`,
  and the rest log `anchor-inject-skipped` with `tier` and `stale` null. The records
  are written after the output; a failed write changes neither the output nor the exit
  code.
  Lifecycle gates: an anchor untouched for
  >24h degrades to a one-paragraph pointer (path + title + age +
  confirm-to-expand + close command) instead of the full body, unless the starting
  session is the one that last wrote it: that session gets the HEAD with a line giving
  the anchor's age (its record still reads `stale: true`); `startup`
  (fresh process — the crash-restart path) injects only when the anchor was
  updated in the last 6h, so ordinary new sessions in a cwd with an old anchor
  pay nothing. **On by default**; opt out with
  `SESSION_WORKFLOW_ANCHOR_HOOKS=0`.
  Enabling it in a session whose plugin snapshot predates the hook (or in a
  harness without the plugin surface):
  `skills/compaction-survival/references/cold-start.md` has the manual recipe.
- **SessionStart (resume/compact)** — stale skill-body check: a skill body stays
  in context after the plugin that served it is updated, so a resumed or
  compacted session can keep working from a release-old copy without knowing
  it. The hook reads the transcript's skill loads (the `Base directory for this
  skill:` line in front of each served body, the last load per skill winning)
  and compares each body served from a plugin cache directory with the versions
  `installed_plugins.json` beside that cache lists. For each plugin with an
  older body it adds one line naming the plugin, its installed version and every
  stale skill, and asking to invoke one again before its next use, which loads the
  current body. The version a body was loaded from is in the path on the `Base
  directory for this skill:` line in front of it.
  Decisions already taken stand unless the newer body's CHANGELOG
  entry changes them; if a skill still loads the old body, restart and resume from
  the anchor.
  Silent when every body is current, for a body served from outside a cache (a
  `--plugin-dir` checkout), for a plugin the registry does not list, and when
  the transcript or the registry cannot be read. **On by default**; opt out
  with `SESSION_WORKFLOW_STALE_BODY_CHECK=0`.
- **PostToolUse (Write/Edit/MultiEdit)** — anchor size warning: after a write to an
  open anchor (`.claude/anchors/*.md`, not `*.closed.md`) whose HEAD is over the
  8000-character injection budget or within 10% of it (7,200 characters and up), adds
  the head's size (characters, budget, `OVER by X` or `headroom Y`), each section's size
  with the Cursor's longest entry, and the Cursor's oldest entries as candidates to fold
  below `<!-- anchor:tail -->`, so the overrun is seen at the write rather than at the
  next injection. Only over the budget does it also name the sections that would drop and
  repeat the candidates' text; near it they are named by id. It is silent for every other path and for a HEAD with room, and it
  creates `.claude/anchors/.gitignore` (content `*`) when that file is missing, the
  write-time half of the SessionStart behaviour above. Every write to an open anchor
  also records the writing session as its owner in `.claude/anchors/.owners.json`,
  replaced atomically; `--step` and `--set-cursor` leave the record alone, and an entry whose anchor was
  renamed to `*.closed.md` is dropped, and each write appends an `anchor-write` record
  (session, file, HEAD size, whether it warned) to the same central log. It costs one
  Python start per
  Write, Edit or MultiEdit, with the path filter first. **On by default**; opt out with
  `SESSION_WORKFLOW_ANCHOR_HOOKS=0` (the same switch as the SessionStart hook).
- **UserPromptSubmit** — feedback-debt nudge: once per session, when the
  transcript shows registered plugin tools were exercised, no tool-feedback
  invocation is on record, and it holds at least
  `SESSION_WORKFLOW_NUDGE_MIN_TURNS` (default 8) owner turns, the next
  owner-typed prompt carries one line of additional context asking the model to
  apply the tool-feedback skill at a natural stopping point (or carry on if
  nothing is worth recording). It never blocks: until 0.29.0 it was a Stop block, which
  forced one more turn out of every session that owed a report. A hand-back,
  task notification or peer message gets nothing and does not use up the
  session's one nudge (`hooks/prompt_kind.py` is the rule), and skill bodies and
  compaction summaries are not owner turns. The cheap exits come before the
  transcript is opened, and the read resumes from where the previous prompt
  stopped. **On by default**; opt out with `SESSION_WORKFLOW_FEEDBACK_NUDGE=0`.
  What makes default-on safe is the binding check: it stays silent unless a
  feedback-targets file resolves (`$FEEDBACK_TARGETS_FILE`, else
  `~/.claude/feedback-targets.toml`), so an install with no registered tools
  never sees it.
  There is no skill-exercise ledger hook. It wrote one JSONL entry per `Skill` or
  plugin-MCP call so this nudge had something to read; the transcript already
  carried that, so the nudge reads it directly and the second write path is
  gone.
- **SessionStart (startup/resume/clear/compact)** — the reader reports: a problem in their
  settings file, with what the key takes, for the session to tell you; the settings that
  differ from the defaults, the labels first; each panel whose `panel.json` is lost or
  cannot be read; and each open panel that covers the session's folder, with its title,
  page, link and number of open questions, for a session that works on that program and no
  other. It stops at 600 characters and names what it left out. With nothing to say it
  prints nothing. The switch of the field check, set to `0`, turns it off too.
- **UserPromptSubmit / Stop** — the field check, in the two entries of the pending-asks
  gate. At a stop it stores what the message got wrong in its four fields (one missing,
  repeated or out of order), in place of what the message before did, and prints nothing. A
  message that leaves out the panel's page or link, after an earlier message gave it, is a
  fault too, and so is, with the style, a message of more than `limits.turn` characters,
  fenced code apart, that does not have the form. At the next prompt, whoever wrote it, the
  session is told once, when you chose the `step-digest` style: the faults and, when you
  typed after more than `away_hours`, to answer you first and then give the program state.
  Without the style nothing is said about fields; a fault is recorded when a message carries
  three of the labels. With or without it, the session is told once of each question it had
  put on a panel that was closed since, with your words or the reason, even if the panel
  itself was closed right after, and of each that moved to a register. A question is of the
  session whose identifier the panel kept with it (`CLAUDE_CODE_SESSION_ID`, which Claude
  Code gives to every command). One that was closed and then opened again by another session
  is told too, so that nothing is done on the earlier answer. Another session whose messages
  had the same words is told only that the question was closed, by whom it was put and
  where, and what follows from it: a line that only repeated that question goes, and a
  question about some other thing in the same words is still open. A session whose own
  closing line gave the same answer to the same question after the closing, for the first
  time, is not told again. Without the style and without a panel over the folder, no text of
  an ask is kept. The length of each message is recorded and never named. State in
  `CLAUDE_PLUGIN_DATA/report-form/`, or where `SESSION_WORKFLOW_REPORT_FORM_DIR` says. On by
  default: `SESSION_WORKFLOW_REPORT_FORM=observe` records the faults and does not tell them,
  and `SESSION_WORKFLOW_REPORT_FORM=0` turns the check off; both win over the `check` of the
  settings file.
- **UserPromptSubmit / Stop** — pending-asks gate: an open ask is owed a line once a round,
  until a line closes it. At every stop the hook reads `last_assistant_message` (never the
  transcript, which may lag) and records the sentences that ask the operator for a decision,
  approval, answer or action in a per-session ledger under
  `CLAUDE_PLUGIN_DATA/final-block-gate/`. The list outlives the turn. An owner-typed prompt
  starts a new round, in which each ask is owed a line again; a task notification, a
  subagent hand-back or a peer message does not, because it wakes the session inside the
  same turn (`hooks/prompt_kind.py` is the rule). An ask is carried by the same ask put
  again, by a `Still open (since <date>): <the ask>?` line, or, in the turn that raised it,
  by two of its words. Only `Answered (<the ask>): "<words>"` and `Withdrawn (<the ask>):
  <reason>` take an ask off; one that fits two asks equally, even one already closed, or
  none, closes nothing, and the ask is owed again in the next round. The labels are also
  read in Portuguese (`Em aberto`, `Respondida`, `Retirada`). A list heading above its items
  and a courtesy ("let me know if you want ...") are not asks; "let me know if we should
  ..." is one. When you chose the `step-digest` style and the message carries its fields,
  each numbered new decision of the second field is one ask too, whatever its words, with
  the lines that explain it, and a sentence of the last field that only repeats one, new or
  still open, by `Decision N` or by its words, puts the choice between its options or only
  asks for a yes, adds none. When that field has a numbered item or opens by saying that
  there is none, its lines without a number put no ask: that is where a question that waits
  in another session is named. Every other line, and every message without the style, is
  read as before 0.35.0, but for the differences its changelog names. An ask that this
  session also put on a panel, word for word, is open or closed as the panel says: `panel.py
  answer` or `withdraw` takes it off, no closing line does while the panel holds it, and
  `reopen` returns it; another session's question with the same words changes nothing. A
  panel is followed after it is closed too; a question moved to a register (`source FILE
  --moved`) stays on the list. Elsewhere the detector guesses, and in a doubt it keeps the
  sentence, since a lost request costs more than a line. So one that asks nothing can enter
  the list: a `Withdrawn` line takes it off, as it does any ask. After `away_hours` (24 by
  default) without an owner-typed prompt, each ask is owed a line again. At a stop with
  nothing in flight (`background_tasks` empty or absent), the asks the message left out are
  recorded, once per ask and round, as an `observed` event; with
  `SESSION_WORKFLOW_FINAL_BLOCK_GATE=on` they are also returned as `additionalContext`
  (UTF-8, whatever the console codepage) with the lines that carry or close each, and an ask
  counts as advised only once that advice was written; it never blocks. Measured cause
  (2026-10-25, 499 turns): 36% of the asks first raised before the final block were absent
  from it. **Observe by default** since 0.29.0 (it records and prints nothing): the ask
  detector is a heuristic, and a heuristic trigger ships in observe mode.
  `SESSION_WORKFLOW_FINAL_BLOCK_GATE=on` turns the advice on and
  `SESSION_WORKFLOW_FINAL_BLOCK_GATE=0` turns the hook off; `python
  hooks/final_block_gate.py --health` prints the counts and each ask that left the list,
  with why: answered or withdrawn, by a line or on the panel, joined to a longer text of the
  same ask, or cut by the cap of 40. The quotation and the reason of a closing line are not
  stored; a line that lacks them is no closing line, and is read, and may be stored, as any
  other sentence. Since 0.29.0 there is no hook on the desktop next-step box
  (`mcp__ccd_turn__wrap_up`): the collection hooks none of the desktop app's own tools, so a
  question shown only in the box does not count as carried, and the style keeps it in the
  message.
- **PostToolUse / PreToolUse (Bash/PowerShell)** — series guard: the owner's rule that a
  series of two or more PR-sized changes goes through keel's Definition of Ready and runs
  with convoy's gate as the judge of each change, enforced at the moment a session turns
  into a series, its second pull request in one repository. `gh pr create` is matched at
  program position (heredoc bodies, comments and quoted arguments are data). The
  PostToolUse arm records, per session, the repository of each PR whose
  `github.com/<owner>/<repo>/pull/<n>` URL is on the command's stdout; a failed or
  backgrounded command is not recorded. The PreToolUse arm keys each create by lowercase
  `owner/repo`, from `-R`/`--repo`, else from the `origin` URL in the git config of the
  command's working directory (the payload's `cwd`, or the directory of an opening `cd` or
  `Set-Location`, also inside a `bash -c` or `powershell`/`pwsh -Command` wrapper), and
  denies a create in a repository that already holds a recorded PR of the session unless
  the command carries `KEEL_SERIES=<path>` naming an existing series file or spec, or
  `KEEL_SERIES=none:<reason>`: in Bash as a prefix (`KEEL_SERIES=v gh pr create ...`), in
  PowerShell as `$env:KEEL_SERIES='v'; gh pr create ...`. Each decision appends one line,
  without the command text, to `series-guard/log.ndjson` in `CLAUDE_PLUGIN_DATA`. A
  subagent counts with its parent session; a separate `claude -p` process counts on its
  own. **On by default**; opt out with `SESSION_WORKFLOW_SERIES_GUARD=0`, which turns off
  the leading-`cd` rule below too; `SESSION_WORKFLOW_SERIES_GUARD=observe` logs the would-be
  deny and prints nothing, for both rules.
- **PreToolUse (Bash), in the series guard's script** — a leading `cd` out of the start
  folder. In the Bash tool a `cd` outside parentheses can become the folder of the session's
  later commands, so the rule matches a command that opens with `cd <folder>` when the folder
  is outside the one the session started in (the first `cwd` of its transcript, else the
  payload's `cwd`). **Observes by default**: each match appends one line, without the folder,
  to the series guard's log (`rule` is `leading-cd`, `decision` is `observe-deny`), and
  nothing is printed. `SESSION_WORKFLOW_LEADING_CD_GUARD=deny` makes it refuse the call,
  naming the two forms that do the same work and move nothing: `git -C "<folder>" ...`, and
  `( cd "<folder>" && <command> )` with the whole command inside the parentheses, and with the
  closing parenthesis on its own line when the command ends in a heredoc or a comment.
  `SESSION_WORKFLOW_LEADING_CD_GUARD=0` turns this rule off alone. It observes because, over
  253 recorded sessions, it matched 3,480 of 31,335 Bash calls and only 999 of those had moved
  the session's folder. A `cd` that stays inside the start folder or the session's current one
  passes, and so do one that is not the first command, one in a pipeline, `cd <folder> &`, a
  call with `run_in_background`, one whose folder the text does not give (`cd "$DIR"`), `cd`
  alone, a call made inside a subagent, and every PowerShell call. `pushd` is not noted, and a
  drive letter mapped to the network is still resolved. Known false match:
  `cd <folder> && server &`, which moves nothing because `&` runs the whole list in a subshell.
- **SessionStart / UserPromptSubmit** — governance-change notice: a running session
  hears once that the owner's global `CLAUDE.md` changed. A session reads that file at
  its start, and the supervising session edits it while others keep running, many of
  them woken only by task notifications and hand-backs. At SessionStart, only when
  the session has no baseline yet, the hook records the file's SHA-256 and
  modification time (the governed home: `$SESSION_WORKFLOW_GOVERNED_HOME`, else
  `$CLAUDE_CONFIG_DIR`, else `~/.claude`, resolved by `hooks/governed_home.py`), so a
  compact or resume cannot absorb a change silently. On every prompt, owner-typed or
  synthetic, it hashes the file again and, when the hash changed, adds one line of
  `additionalContext` naming the file, the time it changed and the instruction to
  re-read it before the next act; the new hash is recorded once that line was
  written, so each change is announced once. A created or removed file counts; a
  touch that leaves the content alone does not. Baselines live under
  `CLAUDE_PLUGIN_DATA/governance-notice/`. **On by default** (an exact trigger: a
  resolved path and its hash); opt out with `SESSION_WORKFLOW_GOVERNANCE_NOTICE=0`.
- **UserPromptSubmit / PreToolUse (Bash/PowerShell/Edit/Write/MultiEdit/NotebookEdit)** —
  owner-acts gate: an act only the owner may authorize needs a sentence of the owner
  that names it. The UserPromptSubmit arm records, per session, the first 20,000 characters
  of the latest owner-typed prompt (`hooks/prompt_kind.py`; a task notification, subagent
  hand-back or peer message leaves it). The PreToolUse arm finds four families of act: (1) a write to
  the governed `CLAUDE.md`, `settings.json` or `settings.local.json` (the governed home is
  `$SESSION_WORKFLOW_GOVERNED_HOME`, else `$CLAUDE_CONFIG_DIR`, else `~/.claude`;
  `hooks/governed_home.py`); (2) `claude plugin` install, update, uninstall, enable,
  disable, or marketplace add, remove or update; (3) setting a user or machine
  environment variable (`setx`, `[Environment]::SetEnvironmentVariable` with a User or
  Machine target, or a `reg` or `*-ItemProperty` write to the registry key that holds
  it); (4) `git config --global` with a value. A program counts only at program position,
  outside quotes, heredoc bodies and comments, after assignments, prefix words (`sudo`,
  `env`, `timeout 5`, `if`, `!` and their kin) and redirections; a redirection's target is
  never read as an argument, wherever it stands. Read-only forms (`--get`, `--list`,
  `marketplace list`, `cat`, `type`, `Get-Content`) are not acts; a `bash -c`,
  `powershell`/`pwsh -Command`, `cmd /c` (or `//c`), `eval` or `Start-Process` wrapper is
  read as the command it runs. The gate also counts every act that the 0.31.0 reader
  finds, through a frozen copy of it (`hooks/owner_acts_gate_0_31_0.py`), so it denies
  what 0.31.0 would deny. It decides in that order. The 0.31.0 reader's acts come first,
  read and decided as 0.31.0 did, with no new limit; if one of them is denied, the gate
  denies at once and the new reader does not run. Only when the 0.31.0 reader would allow
  does the new reader run, for 2 s and only until 7 s after the hook started, and its own
  acts are decided within that time. It checks that deadline between units of work, so it
  can run past it by one unit, whose time grows with the input and, for a word that
  expands the home path many times, with that path's length. When it fails or does not
  finish in time, the gate keeps the 0.31.0 reader's allow and logs why. So the new
  reader's time can only end in the verdict 0.31.0 gives (hooks.json gives the hook 10 s,
  and a hook that runs out of time decides nothing). If the copy is missing or does not
  load, the gate goes on with the new reader alone and logs that. The act is allowed only
  when one sentence of the recorded prompt names its object (the file's name; `claude
  plugin` or the `plugin@marketplace` id; "variavel de ambiente", "environment variable",
  "env var" or the variable's name; `git config`) with an act verb from that family's
  closed list (edit, update, install, set, editar, atualizar, instalar, definir and their
  kin), with no negation and no conditional or purpose marker before the verb, and the
  sentence not a question: "pode seguir com as recomendacoes" allows none of them, "pode
  editar o CLAUDE.md" allows that edit. Otherwise it denies, and the reason tells the
  agent to put the act to the owner in the final block, framed, with its side effects. A
  shell command that writes a governed file (a redirect, `Set-Content`, `sed -i`) is
  logged as `observe` and never denied: telling a write from a read in arbitrary shell
  text is a guess. Both readers compare a UNC or device path (`//server/share/...`,
  `\\?\...`) in such a command by its text and never resolve it on disk, which can open a
  network connection: on a server that does not answer, resolving one kept the hook past
  its 10 s (about 21 s measured), where it decides nothing. The 0.31.0 copy keeps its bytes;
  the gate replaces its path comparison when it loads it. What stays open, so a command can
  still keep the hook past its 10 s: the 0.31.0 copy still takes time in the square of a
  long word's length, of which a 1 MB double-quoted string after a governed act, which it
  does not finish, is the measured case, and, by inference, in the square of a deep path's
  depth; and a path not in UNC or device form whose resolution reaches a network, such as a
  mapped drive letter, is still resolved (inferred, not measured). Every decision appends
  one line to `CLAUDE_PLUGIN_DATA/owner-acts-gate/log.ndjson` (family, key, decision and,
  when allowed, only the words of the sentence that name the object), and so does a reader
  that fails or runs out of time (`reader-failed` or `reader-timeout`: the reader and the
  exception's type). A line never holds a value, except an option's value that the reader
  takes for the name (`setx /p <password> ...`); the session's record, in `prompts/` beside the
  log, holds the prompt itself, values included, because the gate reads it. A prompt that
  cannot be stored leaves no earlier authorization behind: the record is made unreadable in
  place and one line says so (`prompt-not-stored`). So does a prompt that quotes another
  session's message, a hand-back or a notice in its first 500 characters (`prompt-discarded`):
  it authorizes nothing, and the refusal asks for the authorization in a prompt without the
  quote. A marker of such a message inside a reminder block has the same effect. An earlier
  authorization still stands after a newer prompt when every way to change the file fails
  (`cleared` false in the line) and, with no line, when the prompt hook does not start, is
  killed at its 10 s or gets an input it cannot decode, when the prompt opens with such a
  quote, or when two prompt hooks of one session finish out of order.
  **On by default** (an exact trigger); `SESSION_WORKFLOW_OWNER_ACTS_GATE=0` turns it off,
  and `SESSION_WORKFLOW_OWNER_ACTS_GATE=observe` logs without denying. Measured cause
  (2026-10-25): the global CLAUDE.md and settings.json were edited, `claude plugin update`
  run and a user environment variable set on a generic go-on.

## On other harnesses

The hooks are written for Claude Code. An adapter that runs them as published on another
harness (such as toolframe's opencode adapter) gives each payload the harness's own tool
names, a `tool_profile` (the portable view of a call that the Agent Plugins draft defines)
and an extension object, `toolframe`. What each hook does with such a payload:

- **The session's folder** is the payload's `cwd`, and a relative path in the payload is
  read from it. Without one, the anchor hooks, the owner-acts gate and the pending-asks
  gate take `CLAUDE_PROJECT_DIR`, and the folder of the process only without both. Started
  as `hooks.json` writes them the scripts run in the plugin's folder, so an adapter gives
  the `cwd`.
- **The owner-typed rule** (`hooks/prompt_kind.py`) has a payload form,
  `is_owner_typed_payload`: a prompt the adapter sent itself (`toolframe.prompt_origin`
  `adapter`) is never the owner's, and neither is one with any other origin, no origin, or a
  `toolframe` that is not an object; a `harness` or `command` prompt, and a Claude Code
  payload, are read by the text rule as before. Origins compare exactly (`Harness` is not
  `harness`). `harness` means the harness delivered the prompt, not that a person typed it:
  opencode does not tell a typed prompt from one an API client sent, a loss written in
  ADR-0015 (`prompt-origin-unproved`). The owner-acts gate records no prompt the
  adapter sent, so such a prompt neither authorizes an act nor replaces the owner's
  sentence; the pending-asks gate starts no new round of lines on it, as on a task
  notification; the feedback nudge does not ride it and keeps its once-per-session slot.
  A prompt with an unrecognized origin (none of `harness`, `command` and `adapter`), or a
  `harness` or `command` prompt that is missing or not text, drops the previous
  authorization: the owner-acts gate clears its record for the session and logs the origin
  received (never the prompt), with `cleared` false when the record could not be changed and
  the authorization still stands. The refusal that follows an unrecognized origin names it.
- **The anchor hooks**: the post-write arm reads a call under any tool name other than
  Claude Code's through the shared call reader (`hooks/tool_call.py`), so a `file.modify`
  write, edit or patch to an open anchor gets the size warning and records the anchor's
  owner; a deleted anchor and a move's source count as no write. A call with a profile is
  read by the profile alone, even beside a `tool_input.file_path`. The adapter supplies no
  `transcript_path`, so a continuing session takes the folder it started in from
  `toolframe.start_folder` (an absolute path; a relative one is ignored).
- **The series guard** judges a leading `cd` only in a call named `Bash`: whether a `cd`
  outlives the call on another harness is not measured. Its series rule reads such calls.
- **The feedback nudge and the stale skill-body check** read Claude Code's transcript and
  plugin cache. With no readable transcript, which is every payload from a harness that
  keeps none, both print nothing and spend nothing, and the adapter lists them as not
  carried on that harness.
- **The governance notice and the owner-acts gate** watch the governed home that
  `hooks/governed_home.py` resolves, the same Claude Code home as in Claude Code, unless
  the session sets `SESSION_WORKFLOW_GOVERNED_HOME` or `CLAUDE_CONFIG_DIR`.
