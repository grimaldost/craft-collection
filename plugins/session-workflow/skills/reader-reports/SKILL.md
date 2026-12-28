---
name: reader-reports
description: Keep a reader panel for a long piece of work — one page with its open questions, what is under way, documents and a glossary. Use when a series of changes is planned or a second session joins the same program, or when asked to "open a panel", "add this to the panel", "what is waiting for me on this project" or "I answered that question". Not for a session's own state (compaction-survival), a brief for another session (context-handoff) or capturing what was learned (journaling-sessions).
---

# Reader reports: the panel

A panel shows the reader of long agent work what waits for them and what the words mean, one per
program (a long piece of work, in one or several repositories). Two rules are fixed: a question
leaves the panel only with the reader's words or the reason it is no longer asked, and the page
is rendered, never edited.

## When a panel is due

- A series is planned (two or more pull requests together) or a second session works on the
  same program, and the reader chose the `step-digest` style.
- The reader asks for one, whatever the style.

Otherwise open none. A panel that already covers the folder is the program's; `open` names it
and refuses. Sessions on other work leave it alone.

## Commands

```bash
# Where CLAUDE_PLUGIN_ROOT is unset, use this skill's own folder.
uv run --no-project -- python "${CLAUDE_PLUGIN_ROOT}/skills/reader-reports/scripts/panel.py" <command>
```

```text
open NAME --title T --folder DIR ... [--lang en|pt] [--source FILE] [--also]
ask NAME --from FILE --by WHO
answer NAME N --from FILE --by WHO
withdraw NAME N --reason R --by WHO
reopen NAME [N] --reason R --by WHO
folder NAME add|remove DIR [--also]
source NAME FILE|none [--reason R --by WHO]
show [NAME]    page NAME    close NAME    sent NAME IDENTIFIER LINK
```

`--help` explains each. WHO: a name the reader knows the session by. FILE for `answer` holds the
reader's words as said; `show NAME` gives the numbers N, for commands only. Close the panel when
the program ends. Exit 1: the state refuses; 2: a bad call or unusable file.

A question file is JSON, its fields plain text, for a reader who may not remember the work.
`name` repeats the question of the message. The session that runs `ask` is the one told of the
answer. Optional: `deadline`, `risk`, `blocks` (what waits for it), `where` (to answer). With no
recommendation, `"option": "none"` and the reason; an act only the reader can do has it too and
may omit `options`.

```json
{
  "name": "Should the old index be deleted?",
  "context": "Nothing reads it; it is rebuilt every night.",
  "options": [{"label": "delete", "text": "remove it and its job"},
              {"label": "keep", "text": "leave it for a month"}],
  "recommendation": {"option": "delete", "reason": "The job is a third of the night."},
  "if_it_waits": "The nightly run stays slow."
}
```

## How it changes

In the same turn as the fact. A question changes by its command, which renders the page; a
section by an edit of `panel.md`, then one `page` as the turn ends. Fill What it is and
Under way when the panel opens, Glossary when a message first uses a word the reader may not
know. The file takes paragraphs, lists with one inner level, tables, and links only to `https:`
or to files in the panel's `reports/`. The session that coordinates keeps the sections, else
the one that works.

What followed a question is an item of `panel.md` under `Waiting for you` or
`What you already decided` that opens with its number or code, and is shown beside it:
`- PARSE-D3: carried out at 18:06`.

## Who sends it

The session that changed it. When `panel.link` is true (off by default) and the harness has a
tool that sends a page to a private link, one only the reader's account opens, send
`index.html` to the same link and run `sent`; a report in `reports/` needs its own link.
Otherwise the message ends with the panel's path.

## What stays elsewhere

- A session's anchor holds the panel's path, not its questions; "Under way" is one line per
  piece of work, never a session's cursor.
- Questions kept in a register (as keel's) stay there: `open --source FILE`, or `source` once
  each open one is written there and withdrawn for that reason. `panel.md` then holds only what
  its page lacks, such as the parts listed as `not shown`.

## When it cannot be written

Do what the message says; in a sandbox, `panel.root` moves the folder. Else go on without a
panel and say so. A `panel.md` with no `panel.json` is a loss to report, not a panel to create
again.

Settings: [`references/settings.md`](references/settings.md).
Closing report: [`references/closing-report.md`](references/closing-report.md).
