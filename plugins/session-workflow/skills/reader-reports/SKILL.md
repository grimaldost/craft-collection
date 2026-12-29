---
name: reader-reports
description: Write the project report a reader needs after days away, or keep a project's reader panel — one page of open questions, work under way, documents and a glossary. Use when a series of changes is planned, ends, stops or changes direction, a study is delivered, a second session joins the program, or asked to "write me a report on this project", "open a panel", "what is waiting for me on this project" or "I answered that question". Not for a pane in the harness's own interface, a session's own state (compaction-survival), a brief for another session (context-handoff) or capturing learnings (journaling-sessions).
---

# Reader reports

A panel shows a reader what waits for them and what the words mean, one per program (a long
piece of work, in one or several repositories). Fixed rules: a question leaves the panel
only with the reader's words or the reason it is no longer asked, and the page is rendered,
never edited.

## When a panel is due

- A series is planned (two or more pull requests) or a second session joins the program, and the
  reader chose the `step-digest` style.
- The reader asks for one.
- A project report is due on a project that goes on and has no panel of its own, whatever the
  style; if a wider program's panel covers the folder, add `--also`. Not for a study delivered
  once.

Otherwise open none: if `open` names one that covers the folder, use it, only for work on its
program.

## The project report

A document without the four fields, due when a series ends, a study is delivered, work stops or
changes direction, or the reader asks for one (`project_report` `"asked"`: only then). A fresh
agent reads it before the reader does. Template:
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
end.

A question file is JSON, fields plain text, for a reader who forgot the work. `name` repeats the
message's question. Only the session that runs `ask` is told the answer: never move another's.
Optional: `deadline`, `risk`, `blocks` (what waits), `where` (to answer). With no
recommendation, or for an act only the reader can do, `"option": "none"` and why; the act may
omit `options`.

```json
{
  "name": "Should the old index be deleted?",
  "context": "Nothing reads it.",
  "options": [{"label": "delete", "text": "remove it"},
              {"label": "keep", "text": "one month"}],
  "recommendation": {"option": "delete", "reason": "The job is slow."},
  "if_it_waits": "Nights stay slow."
}
```

## How it changes

In the same turn as the fact. Each new decision goes in by `ask` before its message; at opening,
so does each that this session has open. Sections change by editing `panel.md`, then one `page`
at turn's end. Fill What it is and Under way at opening, Glossary when a message first uses an
unfamiliar word. The file takes paragraphs, tables, lists with one inner level, and links to
`https:` or `reports/`. The session that coordinates keeps the sections, else the one that
works.

Asked what waits for them: each open question that `show NAME` lists, another session's without a
number; with no panel, the program state.

What followed a question: an item under `Waiting for you` or `What you already decided`, opening
with its number or code: `- PARSE-D3: carried out at 18:06`.

## Who sends it

The session that changed it. With `panel.link` true (off by default) and a tool for private
links, which only the reader's account opens, send `index.html` to the same link, then run
`sent`; a report needs its own link. Never share it: only the reader may. Without a link, end
the message with the panel's path.

## What stays elsewhere

- A session's anchor holds the panel's path, not its questions; "Under way" is one line per
  piece of work, never a session's cursor.
- A register's questions stay there: `open --source FILE`, or
  `source FILE --moved` once it has each open one. `panel.md` then holds only what the register's
  page lacks.

## When it cannot be written

Do what the message says, else go on without a panel and say so. `panel.md` without
`panel.json` is a loss to report, not to recreate.

Settings: [`references/settings.md`](references/settings.md).
