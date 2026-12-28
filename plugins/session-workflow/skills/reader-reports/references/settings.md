# Settings of the reader reports

One JSON file, read by every script of this skill: the file `$READER_REPORTS_FILE` names, else
`reader-reports.json` in `$CLAUDE_CONFIG_DIR` or, when that is not set, in `~/.claude`. It is
optional, and so is every key in it. A key with a dot is nested: `panel.root` is `root`
inside `panel`.

| Key | Default | What it rules |
|---|---|---|
| `fields` | `["Outcome", "Decisions", "Next", "Ask"]` | the four labels of a closing message, in order |
| `limits.turn` | `900` | characters of a turn reply, the decisions left out; a longer message without the four fields is a fault, whatever it is |
| `limits.notice` | `400` | characters of the reply to a notice, the decisions left out |
| `limits.explanation` | `2000` | characters of an explanation, the decisions left out |
| `limits.program_state` | `1200` | characters of a program state, the decisions left out |
| `limits.new_decision` | `700` | characters of each new decision |
| `limits.open_decision` | `200` | characters of each decision still open |
| `limits.project_report_words` | `1800` | words of a project report, Terms and names and the annexes left out; the first report on a new design takes 200 more |
| `full_decisions` | `3` | how many new decisions a message explains in full when a panel holds the others |
| `away_hours` | `24` | after how many hours without the reader a message of theirs is first answered and then followed by the program state, and each open decision is owed a line again |
| `project_report` | `"due"` | `"due"`: a project report when a series ends, a study is delivered, a line of work stops or changes direction, or it is asked for; `"asked"`: only when asked for |
| `check` | `"on"` | the check of the four fields: `"on"`, which tells the faults of a message to a session whose reader chose the style; `"observe"`, which records them and says nothing; or `"off"` |
| `panel.root` | `$XDG_DATA_HOME/session-workflow/panels`, else `~/.local/share/session-workflow/panels` | the folder of the panels, as an absolute path; `~` is your home folder |
| `panel.link` | `false` | whether a session may send a panel's page, or a project report, to a private link: one that only the reader's account opens; the session sends there and never shares it further |

`limits.project_report_words` counts words and says so in its name: every other key of
`limits` counts characters.

`limits`, `full_decisions` and `project_report` reach the model as text. No check enforces
them but one: `limits.turn`, its fenced code left out, tells a message that should have had the
four fields from one that needed none.

`SESSION_WORKFLOW_REPORT_FORM` takes `on`, `observe` or `0` and wins over `check`; another
value is ignored.

An unknown key, a value of the wrong type or outside the listed ones, `fields` that is not four
different non-blank labels, a `panel.root` that depends on the folder a command runs in, and a file
that is not JSON are each a problem, told at the start of a session with the key or the file and
what the key takes. That key keeps its default and the others still count. A file that
`$READER_REPORTS_FILE` names and that does not exist is a problem too. `$XDG_DATA_HOME` is read only
when it is an absolute path.

Another `panel.root` moves no panel: the ones that exist stay where they are, and are found
again when it points back or when their folders are moved there.

The style decides what a session hears. Without it, faults are recorded and not told, nothing is
said when the reader comes back, and the pending-asks gate reads a message as it did before the
fields, but for the five differences that the changelog of 0.35.0 names. What a panel closed or
opened again is told either way, unless `check` is `"off"`. Whether the style is selected is read
from the harness settings and not from this file: `outputStyle` is `step-digest` or
`session-workflow:step-digest` in the first of the project's `settings.local.json`, the project's
`settings.json` and the user's `settings.json` that has the key.

## Example

Portuguese labels, a panel folder inside the home folder, and leave to send a panel's page, or a
project report, to a private link that the session never shares further:

```json
{
  "fields": ["Resultado", "Decisões", "A seguir", "Pergunta"],
  "away_hours": 48,
  "project_report": "asked",
  "panel": {"root": "~/panels", "link": true}
}
```
