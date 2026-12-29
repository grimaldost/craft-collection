# ADR-0016 - The reader panel: one home for a question, nothing sent by default, a generated page

- **Status:** Accepted
- **Date:** 2026-12-27

## Context

A reader of long agent work loses two things between messages: which questions still wait for
them, and what the words of the work mean. session-workflow's answer is a panel per program (a
long piece of work, in one repository or several): the open questions, what is under way, the
documents and a glossary, on one page. Several sessions write to it, some programs already
keep their questions elsewhere, and the page holds what a project may not want outside the
machine. Three choices about that outlive the change that builds it.

## Decision

1. **A question has one home, and a register wins over the panel.** A program that keeps its
   questions in a register, as keel does, opens its panel with `--source` pointing at the page the
   register writes. That panel shows the page as it is and keeps no questions of its own: the
   commands that record or close a question refuse and name the file. Without a register the panel
   is the home, and a question leaves it only with the reader's words or with the reason it is no
   longer asked. It belongs to the session that put it: only that session is told the words and that
   they are to be acted on, because two sessions can put the same words about two different things.
   A panel can move to a register that arrives later, its open questions with it, and keeps the
   answers it recorded; the register's marks, or else its headings, say which parts of the page it
   has, and a part found nowhere is named, never dropped.
2. **Nothing leaves the machine unless the settings say so.** A panel is local files, in a folder of
   the user's (`panel.root`). `panel.link` is off by default, whatever tools a harness has; when it
   is on, a session may send the page, or a project report, to a link that only the reader's account
   opens, and records which page it sent. No script of the skill opens a connection.
3. **The page is generated, never edited.** `panel.json` is written only by `panel.py`, under a
   lock; `panel.md` is what sessions edit; `index.html` is rendered from the two. The two kinds
   of writing never meet in one file.

## Alternatives considered

- **Copy the register's questions into the panel.** Rejected: two homes for one question drift,
  and a register may leave out its empty parts or rename the others, so a copy that gives a
  part a meaning is wrong sooner or later.
- **One page that sessions edit by hand.** Rejected: the first such page took 14,288
  characters to write, two sessions editing it overwrite each other, and a question can be
  dropped from it without a trace.
- **Match an answer to a question by its words alone.** Rejected: a yes given to one session
  reached another that had asked the same words about something else, and a line about one
  question hid the answer to another that held its words.
- **Send the page whenever a tool to send it exists.** Rejected: what a session may publish
  would then depend on which tools happen to be installed, not on a choice of the user's.

## Consequences

- A reader who wants a link turns `panel.link` on; until then a message ends with the panel's
  path.
- A program with a register has one command less to run and one file more to keep: the
  register's page has to exist when the panel's page is rendered.
- Who recorded a closing is kept (`--by`), and the session, when the harness gives commands its
  identifier; that the words are the reader's is not checked. Without the identifier no session is
  told to act on an answer.
- A panel is per machine and per user. Sharing one is sending its page.
