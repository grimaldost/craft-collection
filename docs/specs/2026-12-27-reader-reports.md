# Spec — the forms of a report to the reader, with a panel and a closing report

- **Date:** 2026-12-27
- **Kit:** 0.28.0
- **Status:** draft
- **Audience:** the implementing agents of the series `reader-reports-2026-12-27` and their reviewers
- **Output artifact(s):** five pull requests to session-workflow, then its release 0.35.0, which stays a draft until the maintainer says otherwise

## Context

Release 0.34.0 replaced the block of four labelled fields (Outcome, Decisions, Next, Ask) with five
short forms without labels (`docs/specs/2026-12-25-feedback-rows.md`, §9). The maintainer uses the
block to find his way in a message and asked for it back, with two things the five forms never had: a
page that says what a long piece of work is and what its words mean, cited in every message, and a
report when a series ends. The change had been approved from one line of a design; what it took away
was not listed.

This spec keeps what 0.34.0 got right: a decision is explained once and then takes one line, and an
open one is closed only by an answer or a reason.

Three measurements on the maintainer's sessions, 2026-12-20 to 2026-12-27, stand behind it:

- Of 2,614 closing messages, 1,721 carry at least one of the four fields. In 1,576 of these Outcome,
  Decisions and Next are all there, each once and in order. The check of §1 would name 143 of the other 145;
  the last two carry a single label, which the check takes for ordinary prose.
- 546 closing messages without any field are longer than 400 characters. Some are direct answers and
  some are reports that lost their form, and no exact rule tells them apart.
- Writing the first panel by hand took 14,288 characters.

A reader with no other tool of the collection, no page connector and no coordinating session read the
design as a newcomer. What was missing for that reader is specified here: "Without the other parts",
below.

## Goal

A reader of long agent work gets the same four fields in every report, one page per program with the
open decisions and a glossary, and a closing report for each series, and each of the three works when
session-workflow is the only plugin installed.

## Gate commands

Run from the repository root, with Python pinned to 3.14.3:

- `python scripts/run_tests.py` with PyYAML available: every `test_*.py` under `plugins/`, `evals/` and `scripts/`
- `validate_plugins.py`, `check_gate_claims.py`, `gen_agents_md.py --check`, `lint_register.py`, `word_budget.py`, `ascii_runtime_lint.py` and `subprocess_encoding_lint.py`, all under `scripts/`
- `ruff check .` and `ruff format --check .` at 0.16.8
- the held-out judge of each section, kept outside the repository and run by `convoy gate`

## Non-goals

- A hook that judges the wording of a report, or its length. Lengths are recorded and never named.
- Sending the page. A script renders it; a session sends it with the tool its harness has.
- Reading keel's register entry by entry, or calling `keel`. §2 copies one Markdown page.
- Another harness. On opencode the forms, the panel and the report are text and files and work as
  they are; the checks of §3 need a bridge in toolframe and do not arrive with this change.
- Running the trigger evaluation of the new skill. Its dataset and sealed holdout ship unmeasured, and
  the CHANGELOG says so.
- Any merge, tag or install.

## Invariants touched

- **One portable source** (ADR-0001) and **a generated index** (ADR-0002): `AGENTS.md` is rendered again.
- **Capability-conditional language** (ADR-0005): the skill names the capability (a tool that sends a
  page to a private link) and what happens without it.
- **Hooks run natively on Claude Code and through a bridge elsewhere** (ADR-0013): the new hook arm is
  one more entry of `hooks.json`, with no harness adapter.
- **A heuristic trigger ships in observe mode; an exact one ships on.** The field check compares labels
  and is exact. The pending-asks gate stays in observe mode.
- **A documented default matches its guard** (`scripts/check_gate_claims.py`).
- **Where the panel lives, who may close a question and what leaves the machine:** new,
  `docs/adr/0016-reader-panel.md`, written in §2.

## Enforcement status

| Invariant | Status | Gate/mechanism |
|---|---|---|
| Generated index | enforced | `scripts/gen_agents_md.py --check` |
| Documented defaults | enforced | `scripts/check_gate_claims.py` |
| A question leaves the panel only with the reader's words or a reason | planned | `panel.py` refuses, `test_panel.py` (§2) |
| Nothing is sent unless the settings say so | review-only | the skill text; no script of this change opens a connection |

## Concept → module map

| Concept introduced/changed | Module / file it lives in |
|---|---|
| Settings, the fields of a message, its faults, its numbered decisions | `plugins/session-workflow/hooks/report_form.py` (to be created) |
| The panel: its files, its commands, its page | `plugins/session-workflow/skills/reader-reports/scripts/panel.py` (to be created) |
| When a panel exists, who writes it and who sends it | `plugins/session-workflow/skills/reader-reports/SKILL.md` (to be created) |
| Every setting and its default | `plugins/session-workflow/skills/reader-reports/references/settings.md` (to be created) |
| The closing report | `plugins/session-workflow/skills/reader-reports/references/closing-report.md` (to be created) |
| Where the panel lives and what leaves the machine | `docs/adr/0016-reader-panel.md` (to be created) |
| Trigger dataset and sealed holdout of the skill | `evals/trigger/reader-reports.json` (to be created), `evals/trigger/holdout/reader-reports.json` (to be created) |
| The checks at Stop, at the next prompt and at session start | `plugins/session-workflow/hooks/final_block_gate.py`, `plugins/session-workflow/hooks/hooks.json` |
| The forms of a report to the reader | `plugins/session-workflow/output-styles/step-digest.md` |
| What a design lists before approval, and the report's place in a hand-back | `plugins/session-workflow/skills/context-handoff/references/phase-briefs.md` |

## Without the other parts

The behaviour each section keeps when a part is missing. No row may fail in silence.

| Missing | What happens |
|---|---|
| The output style is not selected | Replies do not change, and every check stays quiet, because a message without field labels has no form to check. Both READMEs give the exact setting in their first mention of the forms |
| A tool that sends a page to a private link | The page and the report are local files. The message ends with the panel's path instead of a link |
| Settings that allow sending | The same: sending is off by default, whatever tools exist |
| keel, or a register in use | The panel keeps the questions itself |
| A session that coordinates | The session that works keeps the whole panel |
| The settings file | The defaults of §1 |
| The panel's own files, after they existed | The command and the session-start line say which file is missing; neither creates an empty one |

## Numbered sections

Rules for every section. Each change starts from the base the manifest gives, with a test in the
repository that was watched failing first. A CHANGELOG entry goes under `## [Unreleased]` and says what
the change took away. Runtime text of a script is ASCII, except content written to a UTF-8 file or
emitted as UTF-8 JSON. No text or commit names a private path, machine, person or repository.

### §1 The settings and the fields of a message

`plugins/session-workflow/hooks/report_form.py` is a library with no side effect at import and no
dependency outside the standard library. It holds three things.

**Settings.** `load_settings()` reads `$READER_REPORTS_FILE`, else `~/.claude/reader-reports.json`, and
returns the defaults merged with it, plus a list of problems. The file is JSON, since the hooks avoid
`tomllib`:

| Key | Default | What it rules |
|---|---|---|
| `fields` | `["Outcome", "Decisions", "Next", "Ask"]` | the four labels, in order |
| `limits` | `turn` 900, `notice` 400, `explanation` 2000, `program_state` 1200, `new_decision` 700, `open_decision` 200 | characters; the first four leave the decisions out |
| `full_decisions` | 3 | how many new decisions a message explains in full |
| `away_hours` | 24 | after how long the next message is the program state |
| `closing_report` | `"series"` | `"series"`: when a series ends, a study is delivered or it is asked for; `"asked"`: only when asked for |
| `check` | `"on"` | `"on"`, `"observe"` or `"off"` for the checks of §3; `SESSION_WORKFLOW_REPORT_FORM` wins over it |
| `panel.root` | `$XDG_DATA_HOME/session-workflow/panels`, else `~/.local/share/session-workflow/panels` | the folder of the panels |
| `panel.link` | `false` | whether a session may send the page to a private link |
| `panel.stale_hours` | 24 | after how long the page says that it may be behind |
| `panel.labels` | `{}` | replaces a fixed string of the page, by key |

An unknown key, a value of the wrong type or a file that is not JSON is a problem with the key named;
that key keeps its default and the others still count. The loader never raises.

**Fields.** `read_fields(text, settings)` returns the fields of a message in the order found. A field
starts at a line whose first words are the label, in bold or as a heading, or followed by a colon or a
dash, outside fenced code and quoted lines. `faults(text, settings)` returns, for a message with at
least two different fields: each of the first three labels that is missing; a label that appears twice; labels out
of order; the last label missing while an item of the second field is a question of this message (not
one of the three exact lines of the gate). A message with fewer than two of the
labels has no form, and no fault: a line such as `Next: run the tests` is ordinary prose for a reader who
did not choose the style.

**Decisions.** `numbered_decisions(text, settings)` returns the items of the second field: for each
numbered item, its title, which is the text up to its first question mark without the number and the
bold, or its first sentence when it has none. An item that starts with a `Still open` or `Em aberto`
label is returned as carried, not as new.

**Measured before it ships on.** The implementer runs `faults` over the closing messages of a local
transcript folder with a script kept out of the repository, and reads every message named among the
first 50. The check ships on when each of the 50 breaks the rule as written. If one does not, `check`
ships as `"observe"` and the CHANGELOG says why.

**Acceptance criterion:** `test_report_form.py` covers each fault, a message without fields, renamed
fields, a field label inside a quotation and inside code, an item without a question mark, and a
settings file that is absent, broken or half wrong; each case was red before the code.

### §2 The panel

One panel per **program**: a long piece of work, in one repository or several. It is a folder
`<panel.root>/<name>/` with three files and a `reports/` folder:

| File | Who writes it | What it holds |
|---|---|---|
| `panel.json` | only the commands, under a lock | title, language, the folders it covers, the link, the questions, what was rendered and sent |
| `panel.md` | the sessions, with their own edit tool | any sections: what it is, what is under way, documents and reports, glossary |
| `index.html` | only `panel.py page` | the page |

The two kinds of writing never meet in one file. The lock is the operating system's lock on a file
beside `panel.json` (released when the process dies), waited for up to 5 s; the write goes to a
temporary file that replaces the old one. A file that cannot be read or parsed stops the command with
exit 2 and the file named, and is never replaced.

**The commands** of `panel.py`, each printing one line that says what it did and where:

| Command | What it does |
|---|---|
| `open NAME --title T --folder DIR ... [--lang en\|pt] [--source FILE]` | creates the panel with a `panel.md` that has the four sections above, empty. When an open panel already covers one of the folders it names that panel and exits 1; `--also` creates it anyway |
| `ask NAME --from FILE --by WHO` | records a question and prints its number |
| `answer NAME N --from FILE --by WHO` | closes a question with the reader's words, which may not be blank |
| `withdraw NAME N --reason R --by WHO` | closes a question that is no longer asked; the reason may not be blank |
| `reopen NAME N --reason R --by WHO` | undoes a wrong closing, and keeps the record of it |
| `show [NAME]` | without a name, the open panels; with one, its paths, link, open questions with their numbers, and whether the page is behind |
| `page NAME` | renders `index.html`; when `panel.link` is true it also prints that the page has to be sent, and to which link |
| `sent NAME LINK` | records the link and that the last page rendered was sent |
| `close NAME` | ends the panel; refused while a question is open |

Any session may answer, withdraw or reopen any question, so the question of a session that ended does
not stay forever. `--by` says who recorded it. That the words are the reader's is not checked.

**A question** is a JSON object with `name` (the question itself, up to 160 characters), `context`,
`options` (two or more, each with a `label` and a `text`), `recommendation` (an `option`, which is a
label or `none`, and a `reason`) and `if_it_waits`; optional `risk`, `blocks` (a sentence: what waits
for it) and `where` (the session or link where the reader answers). An act that only the reader can do
may leave out `options`. The names are those of a decision in keel's `work-register/v1`, so a question
can move to a register without being written again.

**One home for a question.** A panel opened with `--source FILE` keeps no questions: FILE is the page of
a register, such as the `STATUS.md` that keel writes. `page` copies the level-2 sections of that file
in their order, and `ask`, `answer`, `withdraw` and `reopen` exit 2 and name the file that holds them.
A source that is missing stops `page` with exit 2, and the old page stays.

**The page** shows, in order: the title and when it was rendered; the first section of `panel.md`; the
open questions in full, those with `blocks` first, then those with `risk`, then the oldest; the other
sections of `panel.md`; the answered questions, newest first, with the reader's words and the date; the
withdrawn ones with their reason. With a source, its sections take the place of the questions. All text
is escaped; only `https:` links and relative links into `reports/` are links. A short script in the page
compares the time of rendering with the reader's clock and, past `panel.stale_hours`, says beside the
date how old the page is and that it may be behind. The fixed strings exist in English and Portuguese.
The page needs no network, fits a 375-pixel screen without sideways scrolling, and follows the light or
dark scheme.

**The skill** `reader-reports` (`plugins/session-workflow/skills/reader-reports/SKILL.md`) says when a panel is due (a series is planned, a second session works on
the same program, or the reader asks), how to fill it, and the round of a change: change the question
by its command or the section by an edit, in the same turn as the fact; run `page` once, at the end of
the turn, if anything changed; when `panel.link` is true and the harness has a tool that sends a page to
a private link, send `index.html` to the same link and run `sent`; otherwise give the path. The session
that changed the panel sends it. The session that coordinates keeps the sections; when none does, the
session that works does. Its body stays under 700 words and its description under 500 characters.
`plugins/session-workflow/skills/reader-reports/references/settings.md` holds the table of §1 with one
example file, and a test compares its keys and defaults with the loader's. The skill ships with
`evals/trigger/reader-reports.json` and `evals/trigger/holdout/reader-reports.json`, the second written by
a context that did not see the first; neither is run in this change.

`docs/adr/0016-reader-panel.md` records the three choices that outlive this change: a question has one
home, and a register wins over the panel; nothing leaves the machine unless the settings say so; and
the page is generated, never edited.

**Acceptance criterion:** `test_panel.py` covers every command and refusal of the table, a question
answered by a session that did not ask it, two processes that write at once twenty times with no entry
lost, a broken `panel.json` left as it was, a panel with a source, HTML in every field shown as text,
and the age line past `stale_hours`; `validate_plugins.py` accepts the skill with its word budget entry.

### §3 The checks around a message

`final_block_gate.py` keeps its two arms and gains one, `--session-start`. The field check is on unless
`SESSION_WORKFLOW_REPORT_FORM` or the settings say otherwise; the pending-asks gate keeps its own switch
and its default, observe. Turning one off leaves the other as it is.

**At Stop.** The hook reads `last_assistant_message` with §1 and stores, per session, the faults of the
message, plus one more: a panel covers the session and the message has fields but neither the panel's
link nor its path. It prints nothing about them, because anything a Stop hook says makes the model
write a second message. It also records the length of the message with and without its decisions, and
whether it had fields, for a later measurement.

**At the next prompt,** whoever wrote it, the hook gives the stored faults once as
`additionalContext`: what was missing, that the reader already has that message and it is not sent
again, and that the next one carries the full form. When `panel.link` is true and a panel that covers the
session changed since its page was last sent, the same text says so. With nothing to say it prints
nothing.

**At session start** (all four sources) the hook prints at most 600 characters, and only when there is
something to say: the settings that differ from the defaults; a problem in the settings file; and each
open panel that covers the session's folder, with its title, path, link and number of open questions. A
panel covers a session when the session's working folder is one of the panel's folders or lies below one.
Paths are compared after normalisation, without case where the system ignores it.

**The pending-asks gate.** Three changes, all in what counts as an ask and when it leaves:

- In a message with the second field, the asks are its numbered decisions and nothing else. A message
  without that field is read as today.
- An ask that a covering panel also holds, by the gate's own rule for the same ask, is open or closed as
  the panel says: closed there, it leaves the list; open there, a closing line in a message does not
  remove it, and the event says that the panel still has it open.
- After `away_hours` without an owner-typed prompt every ask is owed a line again. That each is owed in
  full goes away, because the program state explains at most `full_decisions` of them.

A ledger written by 0.34.0 is read as it is.

**Acceptance criterion:** the three gate test modules pass, with the cases that pin the text owed in full
rewritten; new cases show a fault given once at the next prompt and never at Stop, a quiet hook for a
message without fields, for `SESSION_WORKFLOW_REPORT_FORM=0` and for `check: "off"`, a decision without
"you" or "should I" kept as an ask, an ask closed in the panel leaving the list, and the session-start
line for a covered and an uncovered folder; `check_gate_claims.py` passes with the new row.

### §4 The closing report, and what a design lists

`plugins/session-workflow/skills/reader-reports/references/closing-report.md` is the template. Its first screen has the four fields. The
sections after it, in order, each left out when empty:

1. what changes for the reader, one row per change, with an example;
2. what went wrong, and what prevents it from happening again;
3. how it was checked, and what was not;
4. what was left out;
5. what was chosen without the reader, the choices against something they had said first and in full;
6. a glossary of every name the report uses.

It is written for a reader who saw nothing of the work. Where the harness has a tool that makes private
documents and `panel.link` is true, the report is a document there; otherwise it is a Markdown file in
the panel's `reports/` folder, or in `<panel.root>/reports/` when there is no panel. The panel lists it
either way. A series, where the project has no word for it, is two or more pull requests planned
together.

`phase-briefs.md` changes in two places. Under Design: a design that takes away or moves something its
reader sees lists it apart, in plain words, before it asks for approval, and someone who did not write
the design compares before with after. In the closing block, `artifacts` names the closing report and
the panel when the work has them.

**Acceptance criterion:** a text test pins the six sections, the two places a report may live and the two
lines of `phase-briefs.md`; the skill's body names the template.

### §5 The style, and the pages that describe it

`step-digest` keeps its name, path, `keep-coding-instructions: true` and "While working". It holds this
table, word for word:

| form | when | what it holds | limit |
|---|---|---|---|
| turn reply | a turn that did work | the four fields | 900 characters |
| notice | something ended and nothing changes for the reader | the four fields, one sentence in Outcome | 400 characters |
| explanation | the reader asks what, why or how | the four fields; after Outcome, what it is and is for, how it works, one example | 2,000 characters |
| program state | asked for; the reader is back after more than a day | the four fields, one line per piece of work | 1,200 characters |
| closing report | a series ends; a study is delivered; asked for | its own document, by `reader-reports` | first screen |
| hand-back | between agents | `context-handoff` | as there |

**Rules of the style.**

- The fields are bold labels, always in this order: **Outcome**, **Decisions**, **Next**, **Ask**. The
  labels stay in English; the text is in the reader's language.
- **Outcome** says first what changed for the reader, then in one sentence whether it was tested and what is
  not done. Counts, pull request numbers and reviewers go to the pull request or the report; without
  either, into that sentence.
- **Decisions** is a numbered list, or `None`. A new decision is explained once: the question in bold, two to four
  sentences of context, then options, recommendation and what happens if it waits, in up to 700
  characters. An approval, or an act only the reader can do, needs no options.
- Later messages give it one line, `Still open (since <date>): <the ask>? <recommendation>`, up to 200
  characters. It is closed once, by `Answered (<the ask>): "<the reader's words>"` or
  `Withdrawn (<the ask>): <reason>`, in the same field. The Portuguese labels stay.
- At most three new decisions are explained in one message: those that hold work or leave a risk open.
  Each other one takes a line with its recommendation, and its full text is on the panel; without a panel
  it is explained in the next message.
- A decision that waits in another session takes one line, without a number: the ask, the recommendation
  and where to answer. `None` is not written while one waits.
- A decision whose yes takes away or moves something the reader sees says so in the decision itself.
- A technical choice takes one line, `I chose ...`, once. It is never used for money, privacy, a public act, a
  deletion, a standing rule of the reader, or anything against what they had decided: these are decisions.
- **Next** says what happens now. **Ask** appears only when a decision is open, names it and puts one question.
  It appears even when a next-step box shows the question.
- A direct answer of up to about 400 characters, a clarifying question or a trivial step has no fields
  unless a decision is open. A longer answer to what, why or how is an explanation.
- What passes the limit goes to a document, and the message says what is there.
- With a panel, the message ends with its link, or its path when it has none. Without one, a word the
  reader may not know is explained where it is used.
- After more than a day without the reader, the next message is the program state.
- Settings given at session start replace these names and numbers.

Two examples close the style: a turn reply with one new decision, and a notice in Portuguese.

**What it takes away from 0.34.0,** listed in the CHANGELOG in these words: replies without labels; the
700-character limit of a turn reply, now 900, and the 900 of a decision, now 700; every open decision in
full after a day away; the numbers and names of a check in the message when a pull request or a report
holds them.

**What changes together:** the style's description, so `AGENTS.md`; the root README (the session-workflow
paragraph, the Hooks table, "Optional output style"), the plugin README ("Output style", placed before
the list of skills, and the pending-asks entry), `docs/portability.md`, the `description` of
`hooks.json`; `scripts/test_step_digest_text.py` and the style's cases in
`test_final_block_gate_report_forms.py`, where `test_the_style_has_no_field_labels` is replaced by a
test that the four labels are there in order.

**Acceptance criterion:** the style holds the table and each rule, in at most 850 words (751 today); its two
examples pass `faults` of §1 with none; no text of the plugin still describes the five forms of 0.34.0
as current.

## PR ↔ section manifest

| PR | Implements section | One concern? |
|---|---|---|
| PR01 | §1 | yes |
| PR02 | §2 | yes |
| PR03 | §3 | yes |
| PR04 | §4 | yes |
| PR05 | §5 | yes |

PR02 starts from PR01, for the settings. PR03 starts from PR02, for the panel's files. PR04 starts from
PR02, for the skill's folder. PR05 starts from PR03 and PR04 together, because its text describes both. The
release commit goes on PR05's head.

## Definition of Done (this spec)

- Each PR is green under `convoy gate` with its phase, run by the session that supervises the build and
  not by the implementer, and a reviewer who did not write it has read its diff and run one mutation.
- The whole suite and the repository gates pass in the CI of each pull request on its final head.
- **The first day of a newcomer,** on the release head: a fresh agent, in a test home that holds
  session-workflow and nothing else (no page tool, no settings file, no instruction file, English
  prompts), runs these steps through the hooks and commands themselves, and all pass:
  1. without the style, the check is quiet, and the README's first mention of the forms gives the exact setting;
  2. with it, a small fix and "what is X?" come in the right form, in English, with no panel and no word
     about keel, convoy or a coordinating session;
  3. session A starts two days of work with four decisions, one of them without "you" or "should I": the
     panel is at the documented path, the message ends with that path, and the four are on the panel and
     on the gate's list;
  4. A ends; B answers one of A's questions while C records another: both are kept, there is one panel, and
     the question is closed with the reader's words;
  5. with the clock 25 hours ahead, the message is the program state and the gate asks for nothing the
     style does not;
  6. the work ends: the report is a local file, its path is in the message and on the page;
  7. without the settings file the defaults hold; without `panel.json` the loss is said and no empty
     panel appears.
- Generated / mirrored / snapshot artifacts downstream of touched surfaces: `AGENTS.md`
  (`scripts/gen_agents_md.py --check`); `scripts/red_proofs.json` (two new scripts and any renamed test;
  `evals/harness/test_red_proofs.py`); `scripts/word_budget.json` (one new entry); `evals/config.json`
  (`plugin_of_skill`); the bridge in toolframe that lists this plugin's hooks by digest, which its own
  repository renews after the release.

## Pre-mortem certification

- **Reviewer:**
- **Verdict:** not yet certified
- **Certification artifact:**
- **Date:**
- **Reviewed against:**
- **Post-fold coherence:**
- **Failure modes considered & folded in:**

### Fold ledger

| Finding | Target section | artifact:line | Confirmed |
|---|---|---|---|
