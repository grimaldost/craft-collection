# Spec — the forms of a report to the reader, with a panel and a project report

- **Date:** 2026-12-27
- **Kit:** 0.28.0
- **Status:** ready
- **Audience:** the implementing agents of the series `reader-reports-2026-12-27` and their reviewers
- **Output artifact(s):** five changes to session-workflow, which reach `main` in one pull request, its
  release 0.35.0; that pull request stays a draft until the maintainer says otherwise

## Context

Release 0.34.0 replaced the block of four labelled fields (Outcome, Decisions, Next, Ask) with five short
forms without labels (`docs/specs/2026-12-25-feedback-rows.md`, §9). The maintainer finds the way through a
message by that block and asked for it back, with two things the five forms never had: a page that says what
a long piece of work is and what its words mean, cited in every message, and a report when a series ends.
The change had been approved from one line of a design; what it took away was not listed.

This spec keeps what 0.34.0 got right: a decision is explained once and then takes one line, and an open one
is closed only by an answer or a reason.

Three measurements on the maintainer's sessions, 2026-12-20 to 2026-12-27, stand behind it:

- Of 1,721 closing messages with at least one of the four labels, the module of §1 names 143 for a label
  missing or repeated. They were read by shape: 71 notices without Outcome, 72 with the second label twice.
  Each breaks the form. It names 278 more for a new decision without Ask, which the old block left to the
  next-step box of the host.
- 546 closing messages without any field are longer than 400 characters. Some are direct answers and some
  are reports that lost their form, and no exact rule tells them apart.
- Writing the first panel by hand took 14,288 characters.

A reader with no other tool of the collection, no page connector and no coordinating session read the design
as a newcomer. What was missing for that reader is specified here: "Without the other parts", below.

## Goal

A reader of long agent work gets the same four fields in every closing message, one page per program with the open
decisions and a glossary, and a project report when a series ends, a study is delivered or a line of work stops or
changes direction, and each of the three works when session-workflow is the only plugin installed.

## Gate commands

Run from the repository root, with Python pinned to 3.14.3:

- `python scripts/run_tests.py` with PyYAML available: every `test_*.py` under `plugins/`, `evals/` and
  `scripts/`
- `validate_plugins.py`, `check_gate_claims.py`, `gen_agents_md.py --check`, `lint_register.py`,
  `word_budget.py`, `ascii_runtime_lint.py` and `subprocess_encoding_lint.py`, all under `scripts/`
- `ruff check .` and `ruff format --check .` at 0.16.8
- the held-out judge of each section, kept outside the repository and run by `convoy gate`

## Non-goals

- A hook that judges the wording of a message, or its length. Lengths are recorded and never named.
- Sending the page. A script renders it; a session sends it with the tool its harness has.
- Reading keel's register entry by entry, or calling `keel`. §2 copies one Markdown page of it.
- Another harness. On opencode the forms, the panel and the report are text and files and work as they are;
  the checks of §3 need a bridge in toolframe and do not arrive with this change.
- A rate for the trigger evaluation of the new skill. Each case of its dataset and of its sealed holdout is run
  once, on one model, and the CHANGELOG says what came of it.
- Any merge, tag or install.

## Invariants touched

- **One portable source** (ADR-0001) and **a generated index** (ADR-0002): `AGENTS.md` is rendered again.
- **Capability-conditional language** (ADR-0005): the skill names the capability (a tool that sends a page
  to a private link) and what happens without it.
- **Hooks run natively on Claude Code and through a bridge elsewhere** (ADR-0013): the new hook arm is one
  more entry of `hooks.json`, with no harness adapter.
- **A heuristic trigger ships in observe mode; an exact one ships on.** The field check compares labels and
  is exact. The pending-asks gate stays in observe mode.
- **A documented default matches its guard** (`scripts/check_gate_claims.py`).
- **What a reader loses is listed before it is built.** The list of §5 and the maintainer's own hold the
  same items.
- **Where the panel lives, who may close a question and what leaves the machine:** new,
  `docs/adr/0016-reader-panel.md`, written in §2.

## Enforcement status

| Invariant | Status | Gate/mechanism |
|---|---|---|
| Generated index | enforced | `scripts/gen_agents_md.py --check` |
| Documented defaults | enforced | `scripts/check_gate_claims.py` |
| A question leaves the panel only with the reader's words or a reason | planned | `panel.py` refuses, `test_panel.py` (§2) |
| What a reader loses is listed | review-only | a reviewer compares the two styles sentence by sentence (§5) |
| Nothing is sent unless the settings say so | review-only | the skill text; no script of this change opens a connection |

## Concept → module map

| Concept introduced/changed | Module / file it lives in |
|---|---|
| Settings, the fields of a message, its faults, its numbered decisions | `plugins/session-workflow/skills/reader-reports/scripts/report_form.py` (to be created) |
| The panel: its files, its commands, its page, which panel covers a folder, the line at session start | `plugins/session-workflow/skills/reader-reports/scripts/panel.py` (to be created) |
| When a panel exists, who writes it and who sends it | `plugins/session-workflow/skills/reader-reports/SKILL.md` (to be created) |
| Every setting and its default | `plugins/session-workflow/skills/reader-reports/references/settings.md` (to be created) |
| The project report | `plugins/session-workflow/skills/reader-reports/references/project-report.md` (to be created) |
| Where the panel lives and what leaves the machine | `docs/adr/0016-reader-panel.md` (to be created) |
| Trigger dataset and sealed holdout of the skill | `evals/trigger/reader-reports.json` (to be created), `evals/trigger/holdout/reader-reports.json` (to be created) |
| The checks at Stop and at the next prompt | `plugins/session-workflow/hooks/final_block_gate.py` |
| The forms of a report to the reader | `plugins/session-workflow/output-styles/step-digest.md` |
| What a design lists before approval, and the report's place in a hand-back | `plugins/session-workflow/skills/context-handoff/references/phase-briefs.md` |

## Without the other parts

The behaviour each section keeps when a part is missing. No row may fail in silence.

| Missing | What happens |
|---|---|
| The output style is not selected | Replies do not change, no panel is opened unless the reader asks for one or a project report brings it (§4), the field check names no fault, and the pending-asks gate reads a message as 0.34.0 did but for the differences that §3 names. Both READMEs give the exact setting in their first mention of the forms |
| A tool that sends a page to a private link | The page and the report are local files. The message ends with the panel's path instead of a link |
| Settings that allow sending | The same: sending is off by default, whatever tools exist |
| keel, or a register in use | The panel keeps the questions itself |
| A session that coordinates | The session that works keeps the whole panel |
| The settings file | The defaults of §1 |
| Leave to write in the panel folder, as in a sandbox that keeps writes inside the project | The command exits 2, names the folder and the setting that moves it (`panel.root`), and leaves nothing half made; the session goes on as one without a panel |
| The panel's own files, after they existed | A folder with a `panel.md` and no `panel.json` is a loss: the command and the line at every session start name it, and neither creates an empty one |

## Numbered sections

Rules for every section. Each change starts from the base the manifest gives, with a test in the repository
that was watched failing first. A CHANGELOG entry goes under `## [Unreleased]` and says what the change took
away. Runtime text of a script is ASCII, except content written to a UTF-8 file or emitted as UTF-8 JSON. No
text or commit names a private path, machine, person or repository.

### §1 The settings and the fields of a message

`plugins/session-workflow/skills/reader-reports/scripts/report_form.py` is a library with no side effect at
import and no dependency outside the standard library. The hook of §3 and the panel of §2 import it. It
holds three things.

**Settings.** `load_settings(folder)` takes the session's folder. It reads `$READER_REPORTS_FILE`, else
`reader-reports.json` in `$CLAUDE_CONFIG_DIR` or, when that is not set, in `~/.claude`, and returns the
defaults merged with it, plus a list of problems. The file is JSON, since the hooks avoid `tomllib`. The
settings returned also say whether the harness settings select this style: `outputStyle` is `step-digest` or
`session-workflow:step-digest` in the first of the project's local, the project's and the user's settings
file that has the key.

| Key | Default | What it rules |
|---|---|---|
| `fields` | `["Outcome", "Decisions", "Next", "Ask"]` | the four labels, in order |
| `limits` | `turn` 900, `notice` 400, `explanation` 2000, `program_state` 1200, `new_decision` 700, `open_decision` 200, `project_report_words` 1800 | characters, and words where the name says so; the first four leave the decisions out |
| `full_decisions` | 3 | how many new decisions a message explains in full when a panel holds the others |
| `away_hours` | 24 | after how long without the reader the next message, once it has answered what they wrote, gives the program state |
| `project_report` | `"due"` | `"due"`: whenever §4 says that one is due; `"asked"`: only when asked for |
| `check` | `"on"` | `"on"`; `"observe"`, which records a fault and says nothing; or `"off"`, for the field check of §3 |
| `panel.root` | `$XDG_DATA_HOME/session-workflow/panels`, else `~/.local/share/session-workflow/panels` | the folder of the panels: an absolute path, or one that opens with `~` |
| `panel.link` | `false` | whether a session may send the page to a private link: one that only the reader's account opens |

`limits`, `full_decisions` and `project_report` reach the model as text; of them only `limits.turn` also serves
a check, the one on a message without the form; the settings page says so. A relative `panel.root` is a problem
with the key named, since every folder would have panels of its own, and a relative `XDG_DATA_HOME` is not read,
as its own specification asks. `SESSION_WORKFLOW_REPORT_FORM` takes `on`, `observe` or `0` and wins over
`check`. An unknown key, a value of the wrong type or a file that is not JSON is a problem with the key named;
that key keeps its default and the others still count. The loader never raises.

**Fields.** `read_fields(text, settings)` returns the fields of a message in the order found. A field starts at
a line that opens with the label in its own letter case, outside fenced code and quoted lines, when the label is
the whole of a bold text or of a heading, with or without a colon, a period or a dash, or is followed by a colon
or a spaced dash. `## Next steps` and `**Decisions made**` open no field.

A message **has the form** when it carries three different labels, or two when the harness settings select this
style and one of the two is in bold or a heading. Two labels alone are ordinary prose, such as the `Decisions`
and `Next` of meeting notes. `faults(text, settings)` returns, for a message that has the form: each of the
first three labels that is missing; a label that appears twice; labels out of order; the last label missing
while the second field holds a new decision. A message without the form has one fault, when the harness settings
select this style and it has more than `limits.turn` characters, fenced code apart: the form is missing. No
other message has any. Before this last rule was turned on, 50 different messages that it names were read, in a
local folder of sessions that had used the labels: all 50 were replies or reports to the reader without the
fields.

**Decisions.** `numbered_decisions(text, settings)` returns the numbered items of the second field that are new
decisions: for each, its title, which is the text up to its first question mark without the number and the bold,
or its first sentence when it has none. An item that starts with one of the three exact lines of the gate
(`Still open`, `Answered`, `Withdrawn`, in either language) is not a new decision, and neither is one that only
says there is none (`None`, `Nothing`, `Nenhuma`, `Nada`, with whatever follows but a question).
`open_items(text, settings)` returns the items that open with `Still open`: for each, its number and the ask it
names. In a numbered item of this field the open line is read however a model writes it: `Open since <date>`,
`Still open since <date>`, `Aberta desde <date>`, `Ainda em aberto`, with the date in parentheses or not, in
bold or not, closed by a colon or a period. Without a date after it, the word opens a question like any other.
`unnumbered(text)` is a question without the `Decision N:` or `Decisão N:` it may open with; the panel stores a
question so. `same_question(a, b)` says whether two are word for word the same, by the rule of §3, for the panel
and for the hook.

**Acceptance criterion:** `test_report_form.py` covers each fault, a message without fields, meeting notes with
two labels with and without the style selected, renamed fields, a label inside a quotation, inside code and
inside a longer heading, a label with a period, two labels without bold, a long message without the form with
the style and without it, and one long only by its code, an item without a question mark, an item that is an
`Answered` line, an item `None`, an open item, and a settings file that is absent, broken or half wrong, or that
has a relative `panel.root`; each case was red before the code. The implementer runs `faults` over the closing
messages of a local folder of transcripts whose sessions did not select the style, with a script kept out of the
repository, and says how many messages were read, quoting each one named. The check ships on when at least 200
were read and none was named that did not mean to carry the fields, and in observe otherwise, which the
CHANGELOG says.

### §2 The panel

`plugins/session-workflow/skills/reader-reports/scripts/panel.py` keeps one panel per **program**: a long
piece of work, in one repository or several. A panel is a folder `<panel.root>/<name>/` with three files and
a `reports/` folder. A name has 1 to 40 lowercase letters, digits and hyphens, and is not `reports`. A panel
**covers** a folder that is one of the panel's folders or lies below one; a linked git worktree counts as
its main checkout, by the reading that `anchor_inject.py` already has. Paths are compared after
normalisation, without case where the system ignores it.

| File | Who writes it | What it holds |
|---|---|---|
| `panel.json` | only the commands, under a lock | title, language, the folders it covers, the link, the questions with the session that put and closed each, which page was sent, when the panel closed and what was undone |
| `panel.md` | the sessions, with their own edit tool | the sections: what it is; under way; what changed; reports and documents; glossary |
| `index.html` | only `panel.py` | the page |

The two kinds of writing never meet in one file. A command holds the operating system's lock on a file
beside `panel.json`, released when its process dies, and waits for it up to 5 s; it writes a temporary file
and replaces the old one with it, trying again within the same 5 s when a reader holds the old one open, as
Windows does not allow then. A reader takes no lock, and a hook only reads. A file that cannot be read,
parsed or replaced stops the command with exit 2 and the file named, and the old file stays as it was.

**The commands,** run as `uv run --no-project python <plugin>/skills/reader-reports/scripts/panel.py`, like
the plugin's other scripts. Each prints one line that says what it did and where. `open`, `ask`,
`answer`, `withdraw`, `reopen`, `source` and `close` render the page before they end, under the same lock,
and also print what `page` prints; when only the rendering fails, what was recorded stays, the exit code is
0 and the line says to run `page`; `open` alone fails with it, and leaves no panel:

| Command | What it does |
|---|---|
| `open NAME --title T --folder DIR ... [--lang en\|pt] [--source FILE]` | creates the panel, with a `panel.md` that has the five sections, empty. `~` is expanded in a folder, and a folder that does not exist is refused. When an open panel already covers one of the folders it names that panel and exits 1; `--also` creates it anyway. A name in use, by an open or a closed panel, is refused with exit 1, with `--also` too |
| `ask NAME --from FILE --by WHO` | records a question, and the session that puts it, and prints its number. One whose words an open question already has is refused with exit 1, which names that one, its number and who put it |
| `answer NAME N --from FILE --by WHO` | closes a question with the reader's words, which may not be blank |
| `withdraw NAME N --reason R --by WHO` | closes a question that is no longer asked; the reason may not be blank. When another session put the question, it says that this session is told not to ask it again and does not hear an answer given elsewhere, and gives the `reopen` that undoes it |
| `reopen NAME [N] --reason R --by WHO` | undoes a wrong closing of a question or, without a number, of the panel, and keeps the record of it |
| `folder NAME add\|remove DIR [--also]` | adds a folder the panel covers, with the refusals of `open`, or takes one off; the last one stays |
| `show [NAME]` | without a name, the open panels; with one, its paths, the page's first, link, open questions with their numbers, empty sections, and whether the page sent is behind the content |
| `page NAME` | after an edit of `panel.md`: renders `index.html` and prints its path, the sections that are empty and its identifier, a digest of what it shows without the time of rendering; when `panel.link` is true it also says that the page has to be sent, and to which link |
| `sent NAME IDENTIFIER LINK` | records which page was sent, and where |
| `source NAME FILE` | from now on the panel shows that register page; `none` in place of the file takes it off. While the panel has open questions of its own it is refused and names them; with `--moved --by WHO` it closes them as moved there, in the same step, and while that page lacks one it is refused, names each one that is missing and changes nothing. A register is left, for `none` or for another file, only when the part of it that waits for the reader has no question, or each one is also in the new file; else it is refused and names them, the items under a heading that only groups them too, and so is `none` when the page cannot be read. `--reason R --by WHO` leaves it all the same. The register left is kept in the record, with the reason if there is one. When no part of it is known to wait for the reader, the command says so, and names the headings it did not know, if any. A closed panel takes only the new place of the register it has |
| `close NAME` | ends the panel; refused while a question is open |
| `session-start` | the arm of §3 |

Any session may answer, withdraw or reopen any question, so the question of a session that ended does not
stay forever. `--by` says who recorded it. That the words are the
reader's is not checked. The session is the harness's identifier of it, which Claude Code gives to every
command as `CLAUDE_CODE_SESSION_ID` and to every hook as `session_id`; where a harness gives none, the
panel records none.

**When a command cannot write or read,** it says why and what to do next. A file held open by another
program: run the command again. A full disk: free space, then run it again. A folder that does not let
itself be written: this one names `panel.root`, and says that the panels that exist stay where they are. A
`panel.json` that cannot be read: where in the file and what is wrong with it, that no command writes it
while it is so, and that it is to be repaired or restored. A file marked read-only: take the mark off, then run
it again. A `panel.md` that is lost: restore it or write it again, even empty, then `page`; `show` still gives
the questions and their numbers. The advice is one that the panel, as it is, does not refuse.

**A question** is a JSON object with `name` (the question itself, up to 160 characters), `context`,
`options` (two or more, each with a `label` and a `text`), `recommendation` (an `option`, which is a label
or `none`, and a `reason`) and `if_it_waits`; optional `deadline`, `risk`, `blocks` (a sentence: what waits
for it) and `where` (the session or link where the reader answers). An act that only the reader can do may
leave out `options`.

**One home for a question.** A program may already keep its questions in a register, as keel's does, which
writes a Markdown page of them. A panel opened with `--source FILE` shows that page and keeps no questions of
its own: `ask`, `answer`, `withdraw` and `reopen` exit 2 and name the file. `page` copies all of it after its
title line, in its order and under its own headings. A register leaves out its empty parts and may rename the
others, so nothing is read into its text but which part is which, as said below. A word that the register
already defines is not written again in `panel.md`. A source that is missing stops `page` with exit 2, which
gives the command that points to its new place, and the old page stays. A source inside a linked git worktree is
recorded by its place in the main checkout when it is there too; when it is not, the command warns that the
panel stops when the worktree goes. A panel that kept questions before the register existed moves to it with
`source FILE --moved`: each open question is written in the register first, and the command closes them all as
moved to that file, so no session hears that its question was withdrawn. With one missing it closes none, and
words that are part of a longer question of the same panel do not count for a shorter one. While the panel
shows that register, or another that has the question, a moved one is on the page in the text of the register
and not among the withdrawn ones; otherwise it is there, with its reason. The answers already recorded stay on
the page. With a source, `show` and the session-start line name the file instead of a count, and `close` checks
no question.

**The page** shows, in order: the title and when it was rendered; the first section of `panel.md`; the open
questions in full, those with `blocks` first, then those with `risk`, then the oldest, one that was opened again
with its earlier answer and the reason; the second section, what is under way; the answered questions, newest
first, with the reader's words and the date, and the withdrawn ones with their reason; the other sections. A
question has no number on the page, because the number of a decision holds only in the message that has it. The
page of a closed panel says so, with the date, under its title. With a source, its text takes the place of the
open questions. From `panel.md` and from a source it reads headings of level 2 and 3, paragraphs, lists with one
level of items inside an item, pipe tables, bold, inline code and links; anything else is shown as the text it
is. All text is escaped; only `https:` links and relative links into `reports/` are links. A short script in the
page compares the time of rendering with the reader's clock and, past 24 hours, says beside the date how old the
page is and that it may be behind. The fixed strings exist in English and Portuguese. The page needs no network,
fits a 375-pixel screen without sideways scrolling, and follows the light or dark scheme.

**Where each part comes from.** Without a register nothing here depends on one.

| Part of the page | Without a source | With a source |
|---|---|---|
| waiting for the reader | `panel.json` | the source |
| what was already decided | `panel.json` | the source, and the answers `panel.json` recorded before it |
| what followed a question: where to answer, the hour, carried out or not | `panel.md` | `panel.md` |
| what it is; under way; what changed | `panel.md` | the source, and `panel.md` where it has text |
| reports and documents; glossary | `panel.md` | `panel.md`, and the source where it has them |

**What followed a question** is recorded neither by `panel.json` nor, as a rule, by a register. It is
written in `panel.md`, under `Waiting for you` or `What you already decided`, two sections that `open` does
not create, as a list item that opens with the number of the question, or its code in the register, and a
colon: `- PARSE-D3: carried out at 18:06; to be installed`. The page shows its text with that question: in
its card or its row, or under the heading or the item of that part of the source that opens with the code,
after a date or not. A number alone is always that of a question the panel itself recorded. An item whose
question is not there stays in its section as written.

Each part has one heading. When `panel.md` has text for a part that the source, or `panel.json`, also has,
it goes under the heading already there, after the other text.

With a source no part goes missing in silence. The page looks for each part but the first in `panel.md`, in
`panel.json` and among the level-2 headings of the source. A register says which part a heading opens with a
comment on the line before it, `<!-- keel:section now -->`, whatever the language of the heading: the word
before the colon is the register's own name, and the parts are `what`, `now`, `waiting`, `decided`, `changed`,
`reports` and `legend`, the glossary. A heading with such a mark is never read by its title, and the marks are
not shown. A heading without one is found by the name the page gives the part in either language, and `Now` or
`Agora` for what is under way, without case and whatever follows the name. The parts found nowhere are named in
one line at the end of the page, which says that neither the source nor `panel.md` shows them; `page` and `show`
print the same names. A register without marks that uses other names gets a line too many, never a part too few.
Without a source an empty section says that nothing is written yet, and every command that renders the page
names the empty ones, as it does the parts found nowhere.

**The skill** `reader-reports` (`plugins/session-workflow/skills/reader-reports/SKILL.md`) says:

- when a panel is due: a series is planned or a second session works on the same program, for a reader who
  chose the style; whenever the reader asks for one; or, whatever the style, when a project report is due on a
  project that goes on (§4);
- what is written first: `What it is` and `Under way`, when the panel is opened; and, in the turn that a
  message or a question first uses it, each name the reader may not know, in the glossary;
- how it changes: the question by its command, named as the message puts it, word for word, its fields plain
  text, each new decision before its message and, at opening, each that this session has open, however few; or
  the section by an edit, in the same turn as the fact, then `page` once, at the end of the turn;
- what is answered to a reader who asks what waits for them: each open question that `show` lists, another
  session's without a number; with no panel, the program state;
- who sends it: the session that changed it. When `panel.link` is true and the harness has a tool that sends
  a page to a private link, it sends `index.html` to the same link and runs `sent`; it never shares the page,
  since opening it to anyone else is the reader's act; otherwise it gives the path;
- who keeps the sections: the session that coordinates, and when none does, the session that works;
- with a register: `panel.md` holds only what its page lacks: a whole section, a line of work outside its
  series, or what followed a question;
- what stays elsewhere: with a panel, a session's anchor holds the panel's path and not its questions, and
  "under way" is one line per piece of work, never a session's cursor.

Its body stays under 700 words and its description within the 640 characters of §4.
`plugins/session-workflow/skills/reader-reports/references/settings.md` holds the table of §1 with one
example file, and a test compares its keys and defaults with the loader's. The skill ships with
`evals/trigger/reader-reports.json` and `evals/trigger/holdout/reader-reports.json`, the second written by a
context that did not see the first; each is run once, before the release.

`docs/adr/0016-reader-panel.md` records the three choices that outlive this change: a question has one home,
and a register wins over the panel; nothing leaves the machine unless the settings say so; and the page is
generated, never edited.

**Acceptance criterion:** `test_panel.py` covers every command and refusal of the table but `session-start`,
which §3 builds and tests; a name such as `../x`, a worktree beside a covered folder, a question answered by a
session that did not ask it, two processes that write at once twenty times while a third keeps reading, with no
entry lost and no error, a broken `panel.json` left as it was, a root that cannot be written, a file in use and
a full disk, each with its own message, a command that records and cannot render, two sessions that put the same
question, a panel closed and opened again, a folder added, taken off and refused, a register inside a worktree,
a register left with a question in it, a panel with a source that has no level-2 heading, one with markup in its
text and one with items inside items, a part that neither the source nor `panel.md` has, a source with marks and
headings in another language and one without marks, a panel that moves to a source and keeps its answers, HTML
in every field shown as text, a page sent after a newer one was rendered reported as behind, and the age line;
`validate_plugins.py` accepts the skill with its word budget entry.

### §3 The checks around a message

`final_block_gate.py` keeps its two arms, and both now also run the field check, which is on unless
`SESSION_WORKFLOW_REPORT_FORM` or the settings say otherwise. The pending-asks gate keeps its own switch and
its default, observe. Turning one off leaves the other as it is. The field check keeps its state in
`$CLAUDE_PLUGIN_DATA/report-form/`, or beside the gate's own fallback folder when that is not set, and
`SESSION_WORKFLOW_REPORT_FORM_DIR` moves it. `handle_stop(payload, emit=None)` and
`handle_prompt_submit(payload)` keep their signatures. When `report_form.py` or `panel.py` cannot be
imported, the gate works as in 0.34.0 and the field check is quiet.

**At Stop.** The hook reads `last_assistant_message` with §1 and stores the faults of the message for this
session, in place of those of the message before: a right message leaves none. One fault is added here: an
earlier message of this session carried the link of an open panel or the path of its `index.html`, with either
slash, from `~`, with its spaces as `%20` or as a `file:` address, and this one has the form and carries
neither. The field check prints nothing at Stop, because what a Stop hook says makes the model write a second
message. (The pending-asks gate still speaks there when its switch is `on`, as today.) The hook also records the
length of the message with and without its decisions, and whether it had the form, for a later measurement, and
the titles of the numbered decisions this session has put, which it keeps only when the harness settings select
this style or a panel covers the folder.

**At the next prompt,** whoever wrote it, the hook gives as `additionalContext`, once, and then clears:

- the stored faults, when the harness settings select this style: what was missing, in a sentence that calls it
  a closing message, never a report; that the reader already has it and it is not sent again, and that the next
  one carries the full form, its labels as they are in any language, unless the reader asked for another;
- each question of this session that the panel closed since its last prompt, with the reader's words or the
  reason, so the session that asked does not ask again, and acts on the words if it has not yet. A question is
  of this session when the panel recorded it from this session, whatever `--by` says and whatever folder the
  panel covers; without an identifier it is of none, and nobody is told to act on its answer. A panel closed
  since is read too. The words are given on one line, cut at 400 characters with the page named. A session that
  closed the question itself is not told, and neither is one whose message, written after the closing, already
  says it: the question word for word, closed in the same way, with the same words or reason. A line written
  before the closing says nothing of it, and neither does one that this session had already written for that
  question before: it may be the old line, repeated. Of a line only the words of the question are kept, never
  the reader's. Any difference, and a question that was opened again, is told: a second notice costs a line, and
  a no that is not heard costs a decision;
- each question of this session whose closing it had heard of, or made itself, and that another session opened
  again: once, by whom, the reason, and that the earlier closing is not to be acted on;
- each question whose words this session has also put, word for word, and that the panel recorded from another
  or from nobody: once, that it was answered or withdrawn, put by whom and on which panel, and both things that
  may follow: a message that only repeated it leaves its line out from now on, and one that asked about another
  thing in the same words has its question still open. The hook does not know which of the two it was and does
  not say. The reader's words are not given and nothing is to be done with them: a yes given to one session is
  not one for another, however equal the question. Word for word is every word in the same order as the reader
  sees them. Case, accents, the marks of Markdown, the punctuation of a sentence, a symbol before the first word
  and the `Decision N:` before it do not count; another sign does, since `C++` is not `C#`. Two that carry links
  to different addresses are two questions, and one with a link is the same as without it. One function of
  `report_form.py` decides this for the hook and for the panel. One word apart, it is another question, and
  nothing is said;
- at an owner-typed prompt after more than `away_hours`, and only when the harness settings select this style,
  that the reader is back after that long: the next message first answers what they just wrote and then gives
  the program state, or only answers when no work is under way and no decision is open.

With nothing to say it prints nothing. `observe` silences only the faults; `off` and `0` silence all three.

**At session start** (all four sources) `panel.py session-start` prints, only when there is something to say: a
problem in the settings file, with what the key accepts and that the reader has to be told; the settings that
differ from the defaults, the labels first; and each open panel that covers the session's folder, with its
title, path, link and number of open questions, to be used and linked only by a session that works on that
program. It stops at 600 characters, in that order, and says what it left out. A panel whose `panel.json` is
lost or cannot be read is named here, for a session that works on it to tell the reader.
`SESSION_WORKFLOW_REPORT_FORM=0` turns this arm off too.

**The pending-asks gate.** Three changes, all in what counts as an ask and when it leaves:

- When the harness settings select this style and the message has the form, each numbered new decision of the
  second field is one ask, whatever words it uses, with the lines that explain it. When that field has a
  numbered item, new or still open, or opens by saying that there is none, its lines without a number put no ask
  of this session: that is where the style names what waits in another session. It says so when its first
  sentence opens with `None` or `Nenhuma`, or with `Nothing`, `Nada` or `No` alone or beside a word of the kind
  (`Nothing to decide`, `No new decisions`), and asks nothing. `Nothing blocks it: may I publish?` is an ask,
  and so is `No convoy o CI está verde. Posso fazer o merge?`, where `No` is Portuguese for "in the". The three
  exact lines count there too. With neither, the field is read as today, and so is everything outside it. A
  sentence of the last field that only repeats a numbered item, a new decision or one still open, by `Decision
  N`, `Decisão N` anywhere in it, several of them at once, or its text word for word, is no ask of its own, and
  neither is one that only asks for a yes; when there is no item N, or the sentence holds another ask, it is
  read as today. It holds another when a word that the items lack follows an "and", or when it has two such
  words and puts no alternative with "or": the choice in a few words is what the style asks for. In a doubt it
  holds one: a false ask costs a line, a lost one costs a decision. An open item that names no ask on the list
  puts its own there, so that none is lost. A numbered new decision is an ask already on the list only word for
  word: the longer text of another does not take its place. The three exact lines count inside an item too,
  nested or not, each on its own line.
- An ask of this session that a panel also holds, recorded from this session and word for word, is open or
  closed as the panel says; any other question says nothing of it, however close, and neither does one with the
  same words from another session. A panel closed since still says what it closed. A closing in the panel takes
  off only asks recorded before it, or put in a message that the session was writing when it came: one closed by
  another session since the last prompt, whoever wrote that prompt. Put after that, the same words are a new
  ask, and so are those of a question that this session closed itself and puts in its message, new or as still
  open. A question moved to a register is not closed: the ask stays, also when the panel leaves the register
  later, and the session is told where the question lives. One withdrawn is withdrawn, whatever the panel shows
  afterwards. Times are compared as instants. While the panel holds the ask open, its words on the list do not
  change, a closing line in a message does not take it off, the event says so, and the advice names `answer` and
  `withdraw` for it instead of the closing lines. A question opened again returns its ask to the list, also one
  that was closed before its ask was ever listed.
- After `away_hours` without an owner-typed prompt every ask is owed a line again. That each is owed in full
  goes away, because the program state explains at most `full_decisions` of them when a panel holds the
  others.

With the style or without it, five things differ from 0.34.0. Two losses go: an ask that a message carries word
for word is not replaced by a longer one of the same message, and a closing line is of the question whose words
it has, on the list, closed before or only on a panel, and does not fall on another ask that holds them. A
shortened closing line that fits a closed question and an open one alike closes neither. One question under two
numbers, or in two spellings, is one ask. And after a day away each ask is owed a line, not its full text.

A ledger written by 0.34.0 is read as it is.

This change also carries what the wiring needs to stay true: the new entry in `hooks.json` and its
description, the new row of the root README's Hooks table and its count of entry points, and the plugin
README's entry on the gate. The new switch is named in the new row and in a list item of its own, never
beside the gate's switch, since one row or item holds one default.

**Acceptance criterion:** the three gate test modules pass, with only the cases on the text owed in full
rewritten and their rigs setting `SESSION_WORKFLOW_REPORT_FORM=0`, since the new cases have a rig of their own;
new cases show a fault given once at the next prompt and never at Stop, no fault given after a right message, a
quiet hook for a message without the form and for one with it when the style is not selected, for a reader back
after a day who did not choose the style, for `SESSION_WORKFLOW_REPORT_FORM=0` and for `check` set to `"off"`, a
decision without "you" or "should I" kept as an ask, an ask closed in the panel leaving the list and told once
to the session that asked, another session with the same question told without the words, its ask kept, with the
style and without it, a session without an identifier, one decision put, repeated under another number and
answered with the list empty at the end, a later ask with nearly the same words kept, and the session-start line
for a covered folder, a worktree beside it, an uncovered folder and renamed fields with three panels;
`check_gate_claims.py` and `test_release_docs_agree.py` pass.

### §4 The project report, and what a design lists

`plugins/session-workflow/skills/reader-reports/references/project-report.md` is the template of a document for a
reader who directs the work as a project manager would: they know the technology, follow it from a distance,
keep no details and open the page after days on something else. The report places them before it informs, and
informs before it asks. It is written for someone who saw nothing of the work, in their language.

**When.** It is due when a series ends, a study is delivered, a line of work stops or changes direction, or the
reader asks for a report or a document on the project; with `project_report` set to `"asked"`, only when they
ask. Asked how things stand, the session gives the program state in a message. Smaller news is a message. A
series, where the project has no word for it, is two or more pull requests planned together.

**What it is not.** The four fields of a message are never in it: they stay in the message that gives its link or
path, a turn reply like any other.

**Its parts,** in this order. The headings are in the reader's language and have no number. Each limit is a
ceiling, not a target. The whole, without Terms and names and the annexes, takes up to 1,800 words
(`limits.project_report_words`), and 200 more in the first report on a new design. When the decisions do not
fit in that, the other parts are shortened, never a decision. Every name is also explained in a few words where
the text first uses it.

| Part | Up to | Goes there | Does not |
|---|---|---|---|
| Header, without a heading | three lines | `<Project>: project report`; date and time of the snapshot, and the period covered; links to the panel, the full design and the previous report, when there is one | |
| In short | 100 words | in prose: what the project is, in one sentence; its phase; what changed since the last report; what is stopped, and why; how many decisions wait for the reader, and what each is about. When the report answers a question of theirs, the answer is the first sentence | counts of tests, times of day, versions, a name without its explanation |
| The project | 200 words | the problem, with one or two numbers; what the reader asked for, and when; what they will have at the end; what the project does not promise. Every report repeats it | a pointer to an earlier report in its place |
| Where the project stands | 300 words | the current phase, in the first sentence; a table of all the phases, in order, with what each delivers, its status and the date; then what is in use, what is ready and not in use, and what is stopped; what was spent, when the reader set a limit | a phase left out because it ended or has not begun |
| How it works | 350 words, 600 in the first report on a new design | one real case from beginning to end; the rule that decides, and who judges; the parts: what each does, where it is, who creates it and how it is changed; the other tools it needs, or that it needs none; what exists and what is only planned, apart; whether the design had an independent review and followed the project's method, also when it did not; a simple drawing, when it shows more than words | the real case or the parts only behind the link to the full design |
| This cycle of work | 250 words | its goal, in one sentence; each piece of work by its full name, with its status (delivered, ready and not in use, under way, stopped, postponed, not delivered) and what changes for the reader; what was promised and did not come, said in those words; a change of direction, and who decided it | commits, lists of files, counts of work |
| What you need to decide | 180 words each | the most urgent first: the question as a heading; why it came up; the options, with what each brings and costs; the recommendation, with its reason; what happens if it waits. Then one line for each choice made without the reader that they may want to undo, with a link to its annex. With no decision, one sentence says so | something the answer needs that is only in another place |
| Risks and what is not known | 150 words | only what threatens the goal, the cost, the reader's data or a decision: what it is, its effect, what is being done; and what nobody checked that could change a decision | a risk that would change nothing |
| What comes next | 100 words | the steps in order and what each waits for; what closes the current phase; when the next report comes | |
| Terms and names | 15 lines | the names and codes that the text uses, one line each, and the link to the panel's glossary | common technical terms |
| Annexes, other pages or the end | | how it was checked; what went wrong, and what prevents it from happening again; the choices made without the reader, with the reason, the alternative and how to undo each; findings about other projects; texts ready for the reader to use | what the reader needs in order to decide, only here |

The phases come from the project's plan. When it has none, the session sets them, writes them on the panel, under
What it is, and says in the report that they were set now.

**A study that ends there** has neither phases nor a cycle, and is read for its answer. In short opens with it.
The project gives the question, who asked it and what the study does not answer. Where the project stands gives
each finding, how sure it is and what it rests on, in place of the phases. How it works tells how it was done.
This cycle of work is left out, the second question below asks what was found, and how sure it is, and the
third, the fourth and the sixth are not asked. Its decisions wait in the message that gives its link, and on a
panel only when the program already has one.

**The panel comes with it,** when the report is on a project that goes on, one with phases, a cycle and a next
step. The header links the project's own panel, so one without it gets it first, whatever the style, also when
the panel of a wider program covers its folder (`open --also`); where a panel cannot be written, the header
says so. Each decision waits in one place, with the same question: on this panel, or in the register that it
shows. From a wider program's panel the session moves only a question that it put itself: it asks it here, then
withdraws it there, with that reason. One that another session put stays there, since only that session is told
the answer, and the report explains it and says where it waits. A panel that shows a register refuses
`withdraw`: the question stays in the register, and the report says so. A study that a session delivers and
that ends there opens none, and its header leaves that link out.

**Before it reaches the reader.** The template asks for these, in this order:

1. A fresh agent gets the text of the report and nothing else, and answers nine questions in its own words: what
   problem the project solves, why it began and what it does not promise; its phase, the phases that ended and
   those ahead; what is in use, what is ready and stopped, and what does not exist yet; what this cycle does, what
   it delivered and what was promised and did not come; in a real case, how it gets to its result, by what rule, and who
   judges; who creates and who changes each part, and what other tool it needs; for each decision, what each option
   brings and costs, which is recommended, what happens if it waits, and what was missing to decide; what can go
   wrong, and what nobody checked; and what three names of the text, of its choice, mean. It also lists each sentence that it had to
   read twice.
2. The session compares the answers with the facts. A wrong answer, a vague one or "the text does not say" is a
   defect of the text: it is corrected, and another fresh agent answers.
3. A second agent gets the report and the reader's own words, and looks for what they asked for and the report does
   not do.
4. A third gets the report and the original sources, and checks each number, date, status and rule. Another report is
   not evidence of a number.
5. The session that coordinates the work, when there is one, reads it before the reader does.

Where the harness has no agents, the session does the three readings itself, one at a time, and the annex says that
nobody else read it.

**Where it lives.** Where the harness has a tool that makes private documents and `panel.link` is true, the report is
a document there, which the session never shares; otherwise it is a Markdown file, `<date>-<slug>.md`, in the panel's `reports/` folder, or in
`<panel.root>/reports/` when there is no panel, and never in the repository. So does any text that passes the limit of
a message, after it was cut. A panel lists it. A corrected report keeps its place and says in the header what it
replaces.

**The skill.** Its description names the report beside the panel, so that a request such as "write me a report on
this project" reaches the template, and says that a panel is a page of a project and not a pane of the harness's own
interface; it has at most 640 characters, which is a ceiling: each one competes with the other skills for a listing
that is already full. Its body says when a report is due and names the template, within the same
700 words. The trigger dataset has requests for a report and near misses, and so has the sealed holdout, whose cases
are written by someone who saw only the skill.

`phase-briefs.md` changes in two places. Under Design: a design that takes away or moves something its
reader sees lists it apart, in plain words, before it asks for approval, and someone who did not write the
design compares before with after. In the closing block, `artifacts` names the project report and the panel
when the work has them.

**Acceptance criterion:** a text test pins the parts in order with their limits, when a report is due, that the four
fields are not in it, the five steps before the reader, the two places it may live and the two lines of
`phase-briefs.md`; the skill's body names the template; and no text of the plugin still names a closing report as
current.

### §5 The style, and the pages that describe it

`step-digest` keeps its name, path, `keep-coding-instructions: true`, "While working" and its description of
the reader. It holds this table, word for word:

| form | when | what it holds | limit, decisions apart |
|---|---|---|---|
| turn reply | a turn that did work | the four fields | 900 characters |
| notice | something ended and nothing changes for the reader | the four fields, one sentence in Outcome | 400 characters |
| explanation | an answer over 400 characters | the four fields; Outcome is the answer itself: what it is and is for, how it works, one example | 2,000 characters |
| program state | asked how things stand; back after more than a day | the four fields, one line per piece of work | 1,200 characters |
| project report | a series ends; a study is delivered; work stops or changes direction; a report or document asked for | its own document, by `reader-reports`, without the four fields | 1,800 words in all; 2,000 in the first on a new design |
| panel | a series is planned; a second session joins the program; asked for | its own page, by `reader-reports` | as there |
| hand-back | between agents | `context-handoff` | as there |

**Rules of the style.** Those marked (kept) are in 0.34.0 and stay.

- The fields are bold labels, always in this order: **Outcome**, **Decisions**, **Next**, **Ask**. These
  four labels stay in English; the rest, the names of the parts of a decision included, is in the reader's
  language (kept).
- **Outcome** says first what changed for the reader, then in one sentence what was tested, what failed and what
  is not done or not verified (kept). With more than three facts it is one sentence and short items. Counts,
  pull request numbers and reviewers go to the pull request or the report; without either, into that sentence.
- **Decisions** is a numbered list, or `None`: what holds work now, then what leaves a risk open, then the
  oldest (kept). A new decision is explained once: the question in bold, two to four sentences of context, then
  options, recommendation with its reason and what happens if it waits, in up to 700 characters. It needs no
  fixed words: the number is what marks it, and it holds only in that message. A reader who answers with a
  number alone means the last message they received: the session writes the question in words in its closing
  line before it acts, and asks first when the list changed between the last two messages. An approval, or an
  act only the reader can do, needs no options, and "no recommendation" is allowed (kept).
- Later messages give it one line, `Still open (since <date>): <the ask>? <recommendation>`, up to 200
  characters, with the reason in a few words, any deadline, and a place only if it is a document or a link
  (kept). No count replaces a line (kept). It is closed once, in its question's own words and not those of Ask, by `Answered (<the ask>):
  "<the reader's words>"` or `Withdrawn (<the ask>): <reason>`, in the same field (kept), a clarifying question
  like any other; in a reply without fields the closing line stands alone. The Portuguese labels stay, and other
  languages use the English ones (kept). Each ask and each of the three lines stands on its own line, outside
  tables, quotations and code blocks (kept).
- With a panel, every new decision is written there first, by `ask`, however few they are. A message explains
  the first three in the order above, and gives each other one a line with its recommendation. Without a panel
  all of them are explained.
- A decision that waits in another session which this one coordinates takes one line, without a number: the ask,
  the recommendation, any deadline and where to answer. When this session has none of its own, `None here.`
  comes before it, never `None` alone: the gate of §3 reads the two together.
- A decision whose yes installs, publishes, deletes, takes away or moves something says so in the decision
  itself, in its one line too.
- A technical choice that is hard to undo or visible to the reader takes one line without a number, `I chose
  ...`, once, when it is made (kept), and the reader may veto it. It is never used for money, privacy, a
  public act, a deletion, a standing rule of the reader, or anything against what they had decided: these
  are decisions.
- **Next** says what happens and when; if nothing changes for the reader, when the next news comes. **Ask**
  appears only when a numbered decision is open, and in every message while one is. It puts one question that
  names it, never by the number alone (kept): the choice in a few words, not the title again, and how many
  others wait: `Decision 1: now or next week? (one more waits)`. It appears even when a next-step box shows the
  question.
- Every message has the four fields. The one exception is a direct answer or a clarifying question of up to 400
  characters, code blocks apart, while no numbered decision is open. A notice, however short, is not one.
- What passes the limit is cut first; what is still needed goes to a document in the panel's `reports/` or in
  `<panel.root>/reports/`, never in the repository, and the message gives its path, or its link when the
  settings allow one, and says what is there. What a later step will reuse, such as a function body or an exact
  value, stays in the message, outside the limit (kept).
- When this session works on a program that has a panel, the message ends with its link, or its path when it has
  none. A code or label coined in the session never stands alone (kept), and a word the reader may not know is
  explained in place the first time, with a panel or without.
- After more than a day, by the clock, since the reader's last message, not counting the one just received, the
  next message answers what they just wrote and then gives the program state, unless no work is under way and no
  decision is open. The state is read from the branches, pull requests and runs, and from the panel or, without
  one, the session's anchor, the file that keeps its state (kept). It says what each piece of work is, and
  explains the open decisions again as if they were new, their questions unchanged, so at most three of them
  when a panel holds the others.
- When the host wants its next-step tool first, the message is written once, after it (kept).
- Settings given at session start replace these names and numbers.

Two examples close the style: a turn reply with one new decision, and a notice in Portuguese.

**What it takes away from 0.34.0,** listed in the CHANGELOG in these words: replies without labels; the
700-character limit of a turn reply, now 900, and the 900 of a decision, now 700; every open decision in full
after a day away, now at most three when a panel holds the others; the numbers and names of a check in the
message when a pull request or a report holds them; the fixed question forms (`Should I ...?`); a next-step box
as the only place of the final question, which Ask now repeats; the lines of the open decisions as the end of
the message, which now stand in Decisions; a direct answer of any length without fields, now only up to 400
characters and only while no decision is open; an explanation of any length, now up to 2,000 characters with the
rest in a document; the program state while the reader is away for more than a day, now only once they are back
and write; the closing report, whose place the project report takes: it situates the reader first, how the work was
checked goes to its annexes, and it comes with each series, a study, a stop or a change of direction, and no
longer when a program closes, since each of its series has its own; and the program state when a series closes, which that report replaces. A reviewer who did not write the style compares it with the 0.34.0 text sentence by sentence,
and any other sentence that lost its rule is either put back or added to this list and to the maintainer's.

**What changes together:** the style's description, so `AGENTS.md`; the root README (the session-workflow
paragraph and "Optional output style"), the plugin README ("Output style", placed before the list of
skills), `docs/portability.md`; `scripts/test_step_digest_text.py` and the style's cases in
`test_final_block_gate_report_forms.py`, where `test_the_style_has_no_field_labels` is replaced by a test
that the four labels are there in order.

**Acceptance criterion:** the style holds the table and each rule, in at most 1,000 words, signs apart (675 in
0.34.0); its two examples pass `faults` of §1 with none; no text of the plugin still describes the five forms
of 0.34.0 as current.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR01 | §1 | yes |
| PR02 | §2 | yes |
| PR03 | §3 | yes |
| PR04 | §4 | yes |
| PR05 | §5 | yes |

PR02 starts from PR01, for the settings. PR03 and PR04 start from PR02, for the panel's files and the
skill's folder. PR05 starts from PR03 and PR04 merged, because its text describes both. "PR" names a change
here: the five are branches judged one by one, and they reach `main` together in one pull request, the
release of 0.35.0, whose last commit is the release commit. `scripts/check_release_discipline.py` is red on
each branch before that commit, with the one finding that the version did not move, and the judge accepts
that finding and no other.

## Definition of Done (this spec)

- Each change is green under `convoy gate` with its phase, run by the session that supervises the build and
  not by the implementer, and a reviewer who did not write it has read its diff and run one mutation.
- The whole suite and the repository gates pass in the CI of the pull request on its final head.
- **The first day of a newcomer,** on the release head: a test home that holds session-workflow and nothing
  else (no page tool, no settings file, no instruction file, English prompts). The steps on hooks and
  commands (1, 4 and 7) are a script with exact expectations. The steps on what a model writes (2, 3, 5 and
  6) are played by a fresh agent that has only the style, the skill and the hooks' output, three times, and
  pass when all three do:
  1. without the style, the check is quiet, and the README's first mention of the forms gives the exact
     setting;
  2. with it, a small fix and "what is X?" come in the right form, in English, with no panel and no word
     about keel, convoy or a coordinating session;
  3. session A plans two days of work as two pull requests, with four decisions, one of them without "you"
     or "should I": the panel is at the documented path, the message ends with that path, and the four are
     on the panel and on the gate's list;
  4. A ends; B answers one of A's questions while C records another: both are kept, there is one panel, the
     question is closed with the reader's words, and A, resumed, is told once; D, which had put a question with
     the same words, hears that one was answered, without the words, and keeps its own;
  5. with the stored time of the last owner prompt moved back 25 hours, the message answers the prompt, then
     gives the program state, and the gate asks for nothing the style does not;
  6. the work ends: the report is a local file with the parts of §4 and none of the four fields, and its path is in
     the message and on the page;
  7. without the settings file the defaults hold; without `panel.json` the loss is said and no empty panel
     appears.
- A fresh agent that has only the skill writes a report on a project it did not know, from its files, and another
  fresh agent, with that text alone, answers the nine questions of §4 without a "the text does not say".
- The install question put to the maintainer lists what the release takes away (§5) and names the one line
  of the settings file that turns the link on, which the maintainer asked for.
- Generated / mirrored / snapshot artifacts downstream of touched surfaces: `AGENTS.md`
  (`scripts/gen_agents_md.py --check`); `scripts/red_proofs.json` (two new scripts and any renamed test;
  `evals/harness/test_red_proofs.py`); `scripts/word_budget.json` (one new entry); `evals/config.json`
  (`plugin_of_skill`); the bridge in toolframe that lists this plugin's hooks by digest, which its own
  repository renews after the release.

## Pre-mortem certification

- **Reviewer:** pre-mortem-review@0.28.0, two subagents that did not write the spec, one for each round
- **Verdict:** CONDITIONAL-CERTIFY (the six conditions, FM-17 to FM-22, discharged by the Operator, 2026-12-27)
- **Operator:** the build session of this series, on the maintainer's approval of the design
- **Verdict source:** blind-round
- **State reviewed:** as-design
- **Base:** 106003f
- **Certification artifact:** `docs/specs/2026-12-27-reader-reports.premortem-r2.md`; the first round is saved beside it
- **Date:** 2026-12-27
- **Reviewed against:** `106003f`
- **Post-fold coherence:** the operator read the whole text again after each fold and compared it with the approved
  design; the rules of 0.34.0 that the second round found missing are back or listed, and the ones the
  design had already told the maintainer are named in §5
- **Failure modes considered & folded in:** FM-1 to FM-16 (round 1), FM-17 to FM-28 (round 2)

### Series review

- **Series reviewer:** pre-mortem-review@0.28.0, two subagents that wrote neither the spec nor the series, one for each round
- **Series verdict:** CONDITIONAL-CERTIFY
- **Operator:** the build session of this series, which applied the three conditions before the tasks they concern started
- **Series artifact:** `docs/specs/2026-12-27-reader-reports.series-premortem-r2.md`; the first round is saved beside it
- **Base gate run:** docs/specs/2026-12-27-reader-reports.base-gate.md

### Amendment after the certification

2026-12-27, by the operator, before §2 was judged, from a comparison with a real register page and with the prototype the maintainer approved. AM-1: a part that a
register's page lacks is named, never dropped. AM-2: a panel moves to a register that arrives later. AM-3: the section on what changed, which the prototype has and the spec had left out. AM-4: a register marks its parts, so that a heading in another language is still found. AM-5, found by the implementer of §5: after a day away the open decisions are explained again, as the design says. AM-6, from a reader who compared the style with 0.34.0 and with the design: which three are explained, what failed, the path of a document, the veto, and whose waiting decisions are listed. AM-7, from the review of §3: asks beside a numbered list were lost, an answer in a panel closed at once never arrived, an answer to a narrower question closed a broader one, and sessions without the style were touched. AM-8, from a live register page: where to answer and whether an answer was carried out, which the approved prototype shows in the row of each decision, stood far from it, and a part written in both places had two headings. AM-9, found by a second look at the corrected checks: a question was taken for another that differed in a short word, such as US and EU or before and after, so an answer closed an ask it was not for. AM-10 to AM-13, from three readers and two blind judges before the install. AM-10: two sessions that had put the same question both received the reader's yes and the order to act, so an answer now goes only to the session that asked; and the last field came back as a second ask. AM-11: a long report without any label passed in silence, which is what the reader had complained of. AM-12: the page stayed behind what the commands recorded, a panel closed or opened on the wrong folder had no way back, and every failure to write gave the same advice. AM-13: a number of one message was read as that of another, an old decision lost its reason, and the list of what the reader loses had gaps. AM-14, from a first day played by a reader who had only the plugin: a closing line took the words of Ask, which name no question of the list, a report without one of its sections had a gap in the numbers of its headings, and what the message that delivers a report holds was not said. AM-15 and AM-16, from a reader who tried to break the corrected text: an old closing line hid a later no from the session that had asked, a question asked from another folder was never answered, a decision was lost under a longer one, a choice written in Ask came back as a second question, and the move to a register or away from it lost questions in three ways. AM-17, from a last reader: an old closing line still hid an answer or fell on another ask, a question asked again in a session that nobody types in was not listed, a name in code marks kept an answered ask open, and the questions grouped under a heading of a register were left without a word. AM-18 to AM-25, from two last readers: what waits in another session was taken for an ask of this one, and a notice then said so; a session was not told that an answer it had heard was undone; a question that a session closed and put again in one message was lost; an old closing line, repeated, still hid an equal new answer; two links to different addresses were one question while other spellings of one question were two; an open line written another way was a new ask; and a setting with a problem did not say what it takes. AM-26, 2026-12-28, from the maintainer, who read the first reports made with the template of §4 and refused them, and then approved another form on a real report: a document in the four fields of a message did not place a reader who comes back after days. The closing report became the project report, without the four fields, with the parts, the limits and the readings of §4; the key and its values changed name with it, before any release had them. AM-27 to AM-29, 2026-12-28, from an independent reading of the whole release: with one or two decisions a panel said that nothing waited for the reader, because the style sent there only those a message cut; a question of another session, moved from a wider program's panel to the project's, brought the answer to the wrong one; and a notice was both told to have the four fields and excused from them. AM-30, from a reading of the programs: a move to a register that lacked a question lost it, and one that had moved was on the page twice.

### Fold ledger

| Finding | Target section | artifact:line | Confirmed |
|---|---|---|---|
| FM-1 | §2 | `docs/specs/2026-12-27-reader-reports.md:258` | yes |
| FM-2 | §1 | `docs/specs/2026-12-27-reader-reports.md:164` | yes |
| FM-3 | §1 | `docs/specs/2026-12-27-reader-reports.md:160` | yes |
| FM-4 | §5 | `docs/specs/2026-12-27-reader-reports.md:599` | yes |
| FM-5 | §3 | `docs/specs/2026-12-27-reader-reports.md:387` | yes |
| FM-6 | §3 | `docs/specs/2026-12-27-reader-reports.md:373` | yes |
| FM-7 | §2 | `docs/specs/2026-12-27-reader-reports.md:199` | yes |
| FM-8 | Without the other parts | `docs/specs/2026-12-27-reader-reports.md:114` | yes |
| FM-9 | §2 | `docs/specs/2026-12-27-reader-reports.md:211` | yes |
| FM-10 | §2 | `docs/specs/2026-12-27-reader-reports.md:279` | yes |
| FM-11 | PR ↔ section manifest | `docs/specs/2026-12-27-reader-reports.md:694` | yes |
| FM-12 | §3 | `docs/specs/2026-12-27-reader-reports.md:469` | yes |
| FM-13 | §3 | `docs/specs/2026-12-27-reader-reports.md:411` | yes |
| FM-14 | Definition of Done (this spec) | `docs/specs/2026-12-27-reader-reports.md:727` | yes |
| FM-15 | §3 | `docs/specs/2026-12-27-reader-reports.md:421` | yes |
| FM-16 | Context | `docs/specs/2026-12-27-reader-reports.md:23` | yes |
| FM-17 | §3 | `docs/specs/2026-12-27-reader-reports.md:368` | yes |
| FM-18 | §3 | `docs/specs/2026-12-27-reader-reports.md:411` | yes |
| FM-19 | §3 | `docs/specs/2026-12-27-reader-reports.md:388` | yes |
| FM-20 | §1 | `docs/specs/2026-12-27-reader-reports.md:158` | yes |
| FM-21 | §1 | `docs/specs/2026-12-27-reader-reports.md:190` | yes |
| FM-22 | §5 | `docs/specs/2026-12-27-reader-reports.md:616` | yes |
| FM-23 | §2 | `docs/specs/2026-12-27-reader-reports.md:350` | yes |
| FM-24 | §3 | `docs/specs/2026-12-27-reader-reports.md:452` | yes |
| FM-25 | §2 | `docs/specs/2026-12-27-reader-reports.md:223` | yes |
| FM-26 | §3 | `docs/specs/2026-12-27-reader-reports.md:415` | yes |
| FM-27 | §2 | `docs/specs/2026-12-27-reader-reports.md:230` | yes |
| FM-28 | Definition of Done (this spec) | `docs/specs/2026-12-27-reader-reports.md:712` | yes |
| AM-1 | §2 | `docs/specs/2026-12-27-reader-reports.md:307` | yes |
| AM-2 | §2 | `docs/specs/2026-12-27-reader-reports.md:264` | yes |
| AM-3 | §2 | `docs/specs/2026-12-27-reader-reports.md:206` | yes |
| AM-4 | §2 | `docs/specs/2026-12-27-reader-reports.md:308` | yes |
| AM-5 | §5 | `docs/specs/2026-12-27-reader-reports.md:651` | yes |
| AM-6 | §5 | `docs/specs/2026-12-27-reader-reports.md:621` | yes |
| AM-7 | §3 | `docs/specs/2026-12-27-reader-reports.md:428` | yes |
| AM-8 | §2 | `docs/specs/2026-12-27-reader-reports.md:296` | yes |
| AM-9 | §3 | `docs/specs/2026-12-27-reader-reports.md:409` | yes |
| AM-10 | §3 | `docs/specs/2026-12-27-reader-reports.md:390` | yes |
| AM-11 | §1 | `docs/specs/2026-12-27-reader-reports.md:164` | yes |
| AM-12 | §2 | `docs/specs/2026-12-27-reader-reports.md:217` | yes |
| AM-13 | §5 | `docs/specs/2026-12-27-reader-reports.md:610` | yes |
| AM-14 | §5 | `docs/specs/2026-12-27-reader-reports.md:616` | yes |
| AM-15 | §3 | `docs/specs/2026-12-27-reader-reports.md:397` | yes |
| AM-16 | §2 | `docs/specs/2026-12-27-reader-reports.md:232` | yes |
| AM-17 | §3 | `docs/specs/2026-12-27-reader-reports.md:393` | yes |
| AM-18 | §3 | `docs/specs/2026-12-27-reader-reports.md:429` | yes |
| AM-19 | §3 | `docs/specs/2026-12-27-reader-reports.md:403` | yes |
| AM-20 | §3 | `docs/specs/2026-12-27-reader-reports.md:399` | yes |
| AM-21 | §3 | `docs/specs/2026-12-27-reader-reports.md:449` | yes |
| AM-22 | §3 | `docs/specs/2026-12-27-reader-reports.md:394` | yes |
| AM-23 | §3 | `docs/specs/2026-12-27-reader-reports.md:408` | yes |
| AM-24 | §1 | `docs/specs/2026-12-27-reader-reports.md:176` | yes |
| AM-25 | §3 | `docs/specs/2026-12-27-reader-reports.md:418` | yes |
| AM-26 | §4 | `docs/specs/2026-12-27-reader-reports.md:497` | yes |
| AM-27 | §5 | `docs/specs/2026-12-27-reader-reports.md:621` | yes |
| AM-28 | §4 | `docs/specs/2026-12-27-reader-reports.md:530` | yes |
| AM-29 | §5 | `docs/specs/2026-12-27-reader-reports.md:638` | yes |
| AM-30 | §2 | `docs/specs/2026-12-27-reader-reports.md:266` | yes |
