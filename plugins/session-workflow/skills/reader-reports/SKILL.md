---
name: reader-reports
description: Write the project report a reader needs after days away, or keep a project's reader panel — one page of open questions, work under way, documents and a glossary. Use when a series of changes is planned, ends, stops or changes direction, a study is delivered, a second session joins the program, or asked to "write me a report on this project", "open a panel", "what is waiting for me on this project" or "I answered that question". Not for a pane in the harness's own interface, a session's own state (compaction-survival), a brief for another session (context-handoff) or capturing learnings (journaling-sessions).
---

# Reader reports

A panel shows a reader what waits for them and what the words mean, one per program (long
work, in one or several repositories). Two fixed rules: a question leaves the panel only with
the reader's words or the reason it is no longer asked, and the page is rendered, never edited.

## When a panel is due

- A series is planned (two or more pull requests together) or a second session joins the
  program, and the reader chose the `step-digest` style.
- The reader asks for one, whatever the style.
- A project report is due on a project that goes on and has no panel of its own, whatever the
  style, also under a wider program's (`--also`). Not for a study delivered once.

Otherwise open none. A panel covering the folder is the program's: `open` names it and refuses.
Other work leaves it alone.

## The project report

A document without the four fields, due when a series ends, a study is delivered, work stops
or changes direction, or on request (`project_report` `"asked"`: only then). A fresh agent
reads it before the reader does. Template:
[`references/project-report.md`](references/project-report.md).

## Commands

```bash
# Without CLAUDE_PLUGIN_ROOT, use this skill's folder.
uv run --no-project -- python "${CLAUDE_PLUGIN_ROOT}/skills/reader-reports/scripts/panel.py" <command>
```

```text
open NAME --title T --folder DIR ... [--lang en|pt] [--source FILE] [--also]
ask NAME --from FILE --by WHO
answer NAME N --from FILE --by WHO
withdraw NAME N --reason R --by WHO
reopen NAME [N] --reason R --by WHO
folder NAME add|remove DIR [--also]
source NAME FILE|none [--moved | --reason R] [--by WHO]
show [NAME]    page NAME    close NAME    sent NAME IDENTIFIER LINK
```

`--help` explains each. WHO: the session's name as the reader knows it. FILE for `answer`: the
reader's words as said. `show NAME` gives N, for commands only. Close the panel at the program's
end. Exit 1: the state refuses; 2: bad call or unusable file.

A question file is JSON, fields plain text, for a reader who may have forgotten the work.
`name` repeats the message's question. Only the session that runs `ask` is told the answer.
Optional: `deadline`, `risk`, `blocks` (what waits), `where` (to answer). No recommendation:
`"option": "none"` and why; an act only the reader can do is the same and may omit `options`.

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

In the same turn as the fact. Commands change questions and render the page; sections by
editing `panel.md`, then one `page` at turn's end. Fill What it is and Under way at opening,
Glossary at a message's first unfamiliar word. The file takes paragraphs, lists with one inner
level, tables, and links only to `https:` or files in the panel's `reports/`. The coordinating
session keeps the sections, else the working one.

What followed a question: an item of `panel.md` under `Waiting for you` or
`What you already decided`, opening with its number or code, shown beside it:
`- PARSE-D3: carried out at 18:06`.

## Who sends it

The session that changed it. With `panel.link` true (off by default) and a tool for private
links (only the reader's account opens one), send `index.html` to the same link, then run
`sent`; a report needs its own link. Otherwise end the message with the panel's path.

## What stays elsewhere

- A session's anchor holds the panel's path, not its questions; "Under way" is one line per
  piece of work, never a session's cursor.
- A register's questions (as keel's) stay there: `open --source FILE`, or `source FILE --moved`
  once it has each open one. `panel.md` then holds only what its page lacks, such as parts
  listed as `not shown`.

## When it cannot be written

Do what the message says (in a sandbox, `panel.root` moves the folder), else go on without a
panel and say so. `panel.md` without `panel.json` is a loss to report, not a panel to recreate.

Settings: [`references/settings.md`](references/settings.md).
