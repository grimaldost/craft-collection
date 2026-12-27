---
name: reader-reports
description: Keep a reader panel for a long piece of work — one page with its open questions, what is under way, documents and a glossary. Use when a series of changes is planned or a second session joins the same program, or when asked to "open a panel", "add this to the panel", "what is waiting for me on this project" or "I answered that question". Not for a session's own state (compaction-survival), a brief for another session (context-handoff) or capturing what was learned (journaling-sessions).
---

# Reader reports: the panel

A panel is where the reader of long agent work finds what waits for them and what the words
mean, one per program (a long piece of work, in one or several repositories). Wording and
layout are yours. Two rules are fixed: a question leaves the panel only with the reader's own
words or the reason it is no longer asked, and the page is rendered, never edited.

## When a panel is due

- A series is planned (two or more pull requests together) or a second session works on the
  same program, and the reader chose the `step-digest` output style.
- The reader asks for one, whatever the style.

Otherwise open none. A panel that covers the folder is the program's; `open` names it
and refuses.

## Commands

```bash
# Where CLAUDE_PLUGIN_ROOT is unset, use this skill's own folder.
uv run --no-project -- python "${CLAUDE_PLUGIN_ROOT}/skills/reader-reports/scripts/panel.py" <command>
```

| Command | Use |
|---|---|
| `open NAME --title T --folder DIR ... [--lang en\|pt]` | create; `--also` beside a panel that covers the folder |
| `ask NAME --from FILE --by WHO` | record a question; prints its number |
| `answer NAME N --from FILE --by WHO` | close it with the reader's words, in FILE as said |
| `withdraw NAME N --reason R --by WHO` | close one no longer asked |
| `reopen NAME N --reason R --by WHO` | undo a wrong closing |
| `show [NAME]` | open panels, or one and whether its sent page is behind |
| `page NAME` | render; prints path and identifier |
| `sent NAME IDENTIFIER LINK` | record which page was sent, and where |
| `source NAME FILE\|none` | show a register's page, or stop; no question may be open |
| `close NAME` | end it, once no question is open |

Exit 1 means the state refuses; 2 means a bad call or a file that cannot be used.

A question file is JSON, for a reader who may not remember the work. Also optional:
`deadline`, `risk`, `blocks` (what waits for it), `where` (where to answer). An act only the
reader can do may leave out `options`, with `"option": "none"`.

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
(What it is; Under way; What changed; Reports and documents; Glossary, in that order). If
anything changed, run `page` once at the end of the turn. The session that coordinates the
program keeps the sections; when none does, the session that works.

## Who sends it

The session that changed it. When `panel.link` is true (off by default) and the harness has a
tool that sends a page to a private link, one only the reader's account opens, send
`index.html` to the same link as before and run `sent`. Otherwise end the message with the
panel's path.

## What stays elsewhere

- A session's anchor holds the panel's path, not its questions.
- "Under way" is one line per piece of work, never a session's cursor.
- Questions kept in a register (keel writes a page of one) stay there: `open --source FILE`,
  or `source` once each open one is written there and withdrawn for that reason. Leave empty
  the sections its page has and write in `panel.md` those `page` lists as `not shown`.

## When it cannot be written

A sandbox may keep writes inside the project: exit 2 names the folder and `panel.root`, which
moves it. Go on without a panel and say so. A `panel.md` with no `panel.json` is a loss to
tell the reader about, not a panel to create again.

Settings and their defaults: [`references/settings.md`](references/settings.md).
Closing report: [`references/closing-report.md`](references/closing-report.md).
