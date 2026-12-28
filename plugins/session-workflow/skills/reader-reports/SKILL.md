---
name: reader-reports
description: Keep a reader panel for a long piece of work — one page with its open questions, what is under way, documents and a glossary. Use when a series of changes is planned or a second session joins the same program, or when asked to "open a panel", "add this to the panel", "what is waiting for me on this project" or "I answered that question". Not for a session's own state (compaction-survival), a brief for another session (context-handoff) or capturing what was learned (journaling-sessions).
---

# Reader reports: the panel

A panel shows the reader of long agent work what waits for them and what the words mean, one per program (a long piece of work, in one or several repositories). Wording and
layout are yours. Two rules are fixed: a question leaves the panel only with the reader's own
words or the reason it is no longer asked, and the page is rendered, never edited.

## When a panel is due

- A series is planned (two or more pull requests together) or a second session works on the
  same program, and the reader chose the `step-digest` output style.
- The reader asks for one, whatever the style.

Otherwise open none. A panel that already covers the folder is the program's; `open` names it
and refuses.

## Commands

```bash
# Where CLAUDE_PLUGIN_ROOT is unset, use this skill's own folder.
uv run --no-project -- python "${CLAUDE_PLUGIN_ROOT}/skills/reader-reports/scripts/panel.py" <command>
```

```text
open NAME --title T --folder DIR ... [--lang en|pt] [--source FILE] [--also]
ask NAME --from FILE --by WHO
answer NAME N --from FILE --by WHO
withdraw|reopen NAME N --reason R --by WHO
show [NAME]    page NAME    close NAME
sent NAME IDENTIFIER LINK    source NAME FILE|none
```

`--help` explains each. WHO: a name the reader knows the session by. FILE for
`answer` holds the reader's words as said; `show NAME` gives the numbers N. Close the panel
when the program ends. Exit 1: the state refuses; 2: a bad call or an unusable file.

A question file is JSON, written for a reader who may not remember the work. `name` repeats
the question of the message word for word, or the session is not told of the answer. Optional:
`deadline`, `risk`, `blocks` (what waits for it), `where` (where to answer). With no
recommendation, `"option": "none"` and the reason; an act only the reader can do has it too,
and may leave out `options`.

```json
{
  "name": "Should the old index be deleted?",
  "context": "Nothing has read it since the move; it is rebuilt every night.",
  "options": [{"label": "delete", "text": "remove it and its job"},
              {"label": "keep", "text": "leave it for a month"}],
  "recommendation": {"option": "delete", "reason": "The job is a third of the night."},
  "if_it_waits": "The nightly run stays slow."
}
```

## How it changes

In the same turn as the fact: a question by its command, a section by an edit of `panel.md`
(What it is; Under way; What changed; Reports and documents; Glossary, in that order). It
holds paragraphs, lists with one inner level, tables, and links only to `https:` or to files
under the panel's `reports/`. If anything changed, run `page` once, at the end of the
turn. The session that coordinates the program keeps the sections; when none does, the one
that works.

What followed a question (where to answer, carried out or not) goes in `panel.md` under
`Waiting for you` or `What you already decided`, as an item opening with its number or code,
and is shown beside it: `- PARSE-D3: carried out at 18:06`.

## Who sends it

The session that changed it. When `panel.link` is true (off by default) and the harness has a
tool that sends a page to a private link, one only the reader's account opens, send
`index.html` to the same link and run `sent`. A page sent alone cannot open
`reports/`, so a report there needs its own link. Otherwise end the message with the panel's path.

## What stays elsewhere

- A session's anchor holds the panel's path, not its questions.
- "Under way" is one line per piece of work, never a session's cursor.
- Questions kept in a register (as keel's) stay there: `open --source FILE`, or `source`
  once each open one is written there and withdrawn for that reason. In `panel.md`
  write only what its page lacks: the parts listed as `not shown`, work outside its series.

## When it cannot be written

A sandbox may keep writes inside the project: exit 2 names the folder and `panel.root`, which
moves it. Go on without a panel and say so. A `panel.md` with no `panel.json` is a loss to
report, not a panel to create again.

Settings: [`references/settings.md`](references/settings.md).
Closing report: [`references/closing-report.md`](references/closing-report.md).
