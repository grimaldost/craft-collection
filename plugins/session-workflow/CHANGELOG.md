# Changelog — session-workflow

All notable changes to this plugin are documented here. Bump the `version` in
`.claude-plugin/plugin.json` with each release.

Tags start at 0.23.0; earlier versions were released before this plugin's releases were
tagged.

## [0.35.2] - 2027-01-02

### Security

- **No file of the folder that is open chooses the Python, or the uv settings, of a hook**: not a
  `.venv`, a `.python-version`, a `uv.toml` or a `pyproject.toml`. Each command in `hooks.json` now
  names the plugin's folder to uv, with `--directory`, and the script starts there. Update the
  plugin and restart the session.
- **If you registered the anchor hook by hand**, add `"--directory", "<path of the plugin>",
  "--no-env-file"` right after `"run"` in its `args`. The recipe in
  `compaction-survival/references/cold-start.md` has it.
- **For callers:** the variables of your session still count: an activated environment
  (`VIRTUAL_ENV`) and the `UV_*` ones. The hooks read no environment file, so `UV_ENV_FILE` has
  no effect on them. A relative path in `UV_PYTHON`, `UV_CONFIG_FILE`, `UV_PROJECT`,
  `CLAUDE_PLUGIN_DATA` or a state folder (`SESSION_WORKFLOW_*_DIR`) now starts at the folder of the
  plugin: write it whole. In the first three, a path that uv does not find there makes every hook
  fail, and that blocks tool calls and prompts.

### Fixed

- **An event that names no folder is read in `CLAUDE_PROJECT_DIR`**, by the anchor hooks, the
  owner-acts gate and the pending-asks gate, and only without it in the folder of the process.
  The event's `cwd` still wins.
- **A relative path in an event is read from the folder of the session**: the file a write to an
  anchor names, and `transcript_path`. A relative `CLAUDE_CONFIG_DIR`, `FEEDBACK_TARGETS_FILE` or
  `READER_REPORTS_FILE` is read from `CLAUDE_PROJECT_DIR`, else from the event's `cwd`. They used
  to follow the folder of the process.

## [0.35.1] - 2027-01-02

### Fixed

- **A cursor written under subheadings survives a cut.** The subsections of the Cursor are
  reserved with it; before, they were dropped as other sections. When the whole does not fit,
  the text below the heading and the next action are kept, then the other subsections, smallest
  first; those left out are named.
- **A section named `Cursor` is the cursor, also below a title or another section that mentions
  one**, for the reserve, the pointer, `--step` and the size report. With no such section, the
  first heading that mentions a cursor still is, a document title last.
- **`--step` numbers past the entries under the cursor's subheadings**, not only those above
  them. The fold candidates of the size warning count them too, the next-action ones aside.
- **A pointer and `--list-dormant` show the next action of a cursor written under subheadings**,
  when nothing stands directly below its heading: the first line of the "Next" or "Próximo"
  subheading, else the highest numbered entry.
- **`triage_audit.py coverage` counts a finding only by its whole id**: `stem#10` no longer
  covers `stem#1`.
- **Coverage reads a sub-item as part of its bullet**, not as a route-out of its own. Sub-items
  with ids under a bare label are still judged one by one.
- **A `###` subheading no longer ends `## Routed out`**, so the entries below it are checked.
- **Coverage checks a route-out under any list marker, or on the template's plain line**
  (`T2 -> keel, ...`); before, only `- ` and table rows were seen.
- **A `(ROUTE OUT)` heading, and a `routed out` row without a path, are delivered by the entry of
  their cluster** under `## Routed out`; a cluster's entry delivers a row only of the tool it
  goes to.
- **`plugin_version.py --tree` with no manifest still prints the checkout-currency line**, and
  still exits 1.

## [0.35.0] - 2026-12-28

### Added

- **The settings of the reader reports, and a reading of the four fields.** The module
  `skills/reader-reports/scripts/report_form.py` reads `$READER_REPORTS_FILE`, else
  `reader-reports.json` in the harness's configuration folder: a JSON file, where every key has a
  default and a wrong one is named and keeps it. `SESSION_WORKFLOW_REPORT_FORM` (`on`, `observe` or
  `0`) wins over the file's `check`, which is `on` when neither says otherwise. In a message it
  finds the Outcome, Decisions, Next and Ask fields, the ones missing, repeated or out of order,
  and the numbered decisions. The check of the fields was run over 4533 closing messages of
  sessions that had not selected the style and named none. With the style, a message of more than
  900 characters without the four fields, fenced code apart, is a fault too: of 50 such messages
  read in sessions that used the labels, all 50 were messages that should have had them. Two labels
  make the form only when one of them is in bold or a heading. Nothing was taken out.
- **A panel per program: `skills/reader-reports/scripts/panel.py`.** A panel is a folder under
  `panel.root` with the open questions of a long piece of work (`panel.json`, written only by the
  commands), its sections (`panel.md`: what it is, under way, what changed, reports and documents,
  glossary) and one page rendered from the two (`index.html`). The commands are `open`, `ask`,
  `answer`, `withdraw`, `reopen`, `folder`, `show`, `page`, `sent`, `source` and `close`. Every one
  that changes the panel renders the page, and says which sections are still empty; `page` is for
  after an edit of `panel.md`. A question is closed only with the reader's words or a reason, is
  refused while one with the same words is open, and keeps the session that put it; `withdraw` of
  one that another session put says that this session will not hear an answer given elsewhere, and
  how to undo it. `reopen` brings
  back a question, whose card then shows the earlier answer, or a panel that had been closed. A
  panel covers its folders and what is below them, a linked git worktree counting as its main
  checkout; `folder` adds and takes off one. A program that keeps its questions in a register opens
  the panel with `--source`, or moves it there later with `source FILE --moved`, which is
  refused while the register lacks one of its questions: the panel then keeps no questions of its
  own, shows the register's page and the answers it had recorded, and
  names at the end each part that neither has. A panel does not leave a register where a question
  waits, for its own list or for another file that lacks it, unless a reason is given. The register
  says which part a heading opens with a comment before it (`<!-- keel:section now -->`), or else by
  the heading's words. What followed a question, written in `panel.md` as an item that opens with
  its number or code (`- PARSE-D3: carried out at 18:06`), is shown beside that question, and each
  part of the page has one heading. Nothing is sent anywhere: `panel.link` is off by default, and a
  session sends the page with its own tool. `references/settings.md` lists every setting;
  `docs/adr/0016-reader-panel.md` records the choices behind the panel. The new `reader-reports`
  skill says when a panel is due, who changes it and who sends it; its trigger dataset was run
  once, as the item on the project report says. Nothing was taken out.
- **The project report has a template: `reader-reports`, `references/project-report.md`.** It is a
  document for a reader who comes back after days, and places them: what the project is, where it
  stands, how it works, what the cycle did and what to decide. It is due when a series ends, a study
  is delivered, a line of work stops or changes direction, or the reader asks for a report or a
  document, and only then with `project_report` set to `"asked"`. Its parts, in order, each with a
  ceiling: a header of
  three lines; In short; The project; Where the project stands, with a table of all the phases; How
  it works, with one real case; This cycle of work; What you need to decide; Risks and what is not
  known; What comes next; Terms and names; and annexes. The whole, without Terms and names and the
  annexes, takes up to 1,800 words (`limits.project_report_words`), and 200 more in the first report
  on a new design. It is without the four fields, which stay in the message that gives its link or
  path. Before it reaches the reader, a fresh agent that has only its text answers nine questions on
  it, a second looks for what the reader asked for and it does not do, a third checks each number,
  date, status and rule against the sources, and the session that coordinates the work, when there
  is one, reads it; where the harness has no agents, the session does the three readings itself and
  says so. A report on a project that goes on brings that project's panel, where only the questions
  that the session itself put move from a wider program's one. It is a private document
  when the harness can make one and `panel.link` is true, and a Markdown file in the panel's
  `reports/` folder, or in one beside the panels, otherwise; never a file of the repository. A study
  that ends there is read for its answer, with its findings in place of the phases, and its
  decisions wait in the message. The
  `reader-reports` skill says when it is due and its description names it. Each visible trigger case
  was run once, on Opus 5.6 in an empty folder: with the style selected, 11 of the 12 requests that
  should call the skill did, and none of the 11 others; without the style, 4 of the 12, and none of
  the 11. In `context-handoff`, the phase briefs now ask a design
  that takes away or moves something its reader sees to list it apart before approval, and the
  closing block's artifacts name the project report and the panel.
- **The checks around a message.** `final_block_gate.py` now also reads the four fields. At a stop
  it stores what a closing message got wrong (a field missing, repeated or out of order, or the
  panel's page left out after an earlier message gave it) and prints nothing; the next prompt tells
  it once to a session whose reader chose the style, and says when that reader is back after
  `away_hours`: answer first what they wrote, then give the state of the work. Without the style
  nothing is said about fields. In every session the prompt also tells once each question of its
  own that a panel closed since, with the reader's words or the reason. A question is of the
  session that ran `panel.py ask`, by `CLAUDE_CODE_SESSION_ID`; another session whose messages had
  the same words is told that the question was closed, without the reader's words, that a line
  which only repeated it goes, and that a question about some other thing is still open. A question
  whose answer the session had heard, and that another session opened again, is told too. This
  check is on by default; `SESSION_WORKFLOW_REPORT_FORM=observe` silences the faults and `=0` all
  of it. A new SessionStart entry, `panel.py session-start`, says in at most 600 characters what is
  wrong in the settings file and what the key takes, which settings differ from the defaults, which
  panels are lost and which open panels cover the folder, for a session that works on that program;
  the same `=0` turns it off. In the pending-asks gate, which still only observes by default, a
  message without the style is read as in 0.34.0 but for the five differences named under Fixed and
  here. With it, each numbered new decision of the second field is an ask whatever its words, and
  the open line of a numbered item is also read as `Open since <date>:` or `Aberta desde <date>:`.
  When that field has a numbered item or opens by saying that there is none, its lines without a
  number put no ask, since that is where a question of another session is named; every other ask of
  the message is kept. The last field repeats a decision of the same message, new or still open,
  and adds none. An ask that the session also put on a panel, word for word, is open or closed as
  the panel says, and a panel is still followed when it is closed. Taken out: after more than a day
  without the reader the gate no longer asks for every open decision in full. Each is owed a line
  again, and the hours are the setting `away_hours`.

### Changed

- **`step-digest` has the four labelled fields again.** A closing message has the four fields,
  Outcome, Decisions, Next and Ask, in bold and in that order, with those four labels in English and
  all else in the reader's language, but for a direct answer or question of up to 400 characters
  while no decision is open; Ask is written only while a numbered decision is open. Outcome says
  what was tested, what
  failed and what is not done or not verified. The forms are a turn reply (900 characters), a notice
  (400), an explanation, which is any answer of more than 400 characters (2,000), the program state
  (1,200), the project report (a document of its own, without the fields, up to 1,800 words, 2,000
  in the first on a new design), the panel and the hand-back; the limits of a message leave the
  decisions out. Decisions is a numbered list. A new one is explained once, with two to four
  sentences of context, and later takes one line of up to 200 characters, which was about 160; with
  a panel every one is written there first, and a message explains the first three.
  A number holds only in its message, and an answer by number alone is read by the last one the
  reader received. A numbered decision brings Ask, which puts the choice in a few words and says how
  many others wait, and gives fields to an answer of any length. A decision that waits in another
  session takes an unnumbered line, after `None here.` when there is no other, only from the session
  that coordinates that one. A decision whose yes installs, publishes, deletes, takes away or moves
  something says so, in its one line too. `I chose ...` is one unnumbered line that the reader may
  veto, never used for money, privacy, a public act, a deletion, a standing rule or anything against
  what the reader had decided. What passes a limit goes to a document, given by its path, or by a
  link when the settings allow one. The settings of `reader-reports` replace the names and the
  numbers. The description changed with the style, which has 999 words, 675 before: 6187 characters
  without the file's header, 4122 before. The description of the new skill adds 615 to what a
  session reads at its start.

  Taken away from 0.34.0: replies without labels; the 700-character limit of a turn reply, now
  900, and the 900 of a decision, now 700; every open decision in full after a day away, now at
  most three when a panel holds the others; the numbers and names of a check in the message when
  a pull request or a report holds them; the fixed question forms (`Should I ...?`); a next-step
  box as the only place of the final question, which Ask now repeats; the lines of the open
  decisions as the end of the message, which now stand in Decisions; a direct answer of any
  length without fields, now only up to 400 characters and only while no decision is open; an
  explanation of any length, now up to 2,000 characters with the rest in a document; the program
  state while the reader is away for more than a day, now only once they are back and write; the
  closing report, whose place the project report takes: it situates the reader first, how the
  work was checked goes to its annexes, and it comes with each series, a study, a stop or a
  change of direction, and no longer when a program closes, since each of its series has its own;
  and the program state when a series closes, which that report replaces.

### Fixed

- **Two ways an open ask left the list of the pending-asks gate**, with the style or without it.
  An ask that a message carried word for word was replaced by a longer sentence of the same
  message that held its words. A closing line repeated in a later message closed another ask
  that held its words. Neither happens now. Three smaller differences come with them, also
  without the style: a short closing line that fits a similar question closed before as well as
  an open one closes neither; one question put as `Decision 1` and later as `Decision 2`, or in
  another spelling, is one ask, while two with links to different addresses stay two; and after
  a day away each ask is owed a line, not its full text.

### Compatibility

- The hooks digest changes. On opencode, 0.35.0 runs only under a toolframe bridge whose list
  names this version. The form of the messages and the project report reach it; the check of
  the fields and the session-start line do not, unless the bridge carries them.
- Sessions of 0.34.0 and 0.35.0 can run side by side: each reads the list of open asks that
  the other wrote.

## [0.34.0] - 2026-12-26

### Added

- **`triage_audit.py open-rows --table` prints the backlog table** (T376a): a Markdown
  table of id, promotion, home, status and set by, over exactly the rows of plain
  `open-rows`, then their count. Pasted into a triage document the table changes no
  row, and a row whose status is then edited moves that row. Promotion and status are cut
  to at most 160 characters. The delta form's bullet in `feedback-triage/references/mechanics.md` says to
  paste it.
- **`triage_audit.py coverage --emit --untriaged <dir>` prints the checklist before a
  triage document exists** (T376e): the finding lines of every report that no triage
  document's Inputs or addendum covers, read from the documents and never from
  `INDEX.md`. A report that declares no finding is still named. Step 1 of the skill
  names it; the sentence is paid for by dropping "capture is tuned for recall; triage is
  tuned for precision" and "nothing makes those meet on its own" from the body, neither of
  them a rule. `--untriaged` without
  `--emit`, or `--table` outside `open-rows`, is a usage error.
- **The design persona pack has a security lens** (T379b). review-panel's
  `references/personas-design.md` frames it as a defensive coverage review: each gap is a
  missing or wrong row (source, asset, missing control, evidence), with no exploitation
  steps, commands or payloads, and for a confinement or boundary design the reviewer builds
  the smallest stand-in and lists what can be reached from inside it. It builds in a new
  temporary folder outside the artifact, the one place where the reviewer brief, which
  still says "Modify nothing", lets a lens write. The table of packs in the skill's body
  names the lens. Nothing was taken out of the pack.
- **`anchor_inject.py --set-cursor <anchor> [id ...]` rewrites the Cursor in one edit**
  (T433a): the text on stdin replaces the section, and the same write moves to the end of
  the TAIL, word for word under a dated heading, each old entry named by id and all old
  text that belongs to no entry and is not in the new text. That text moves in units: a
  bullet with its indented and wrapped lines, a fenced block, a table, or one line of
  prose with the indented lines under it; a unit stays out of the tail only when all of it
  stands in the new text. A bullet
  with the same id keeps an entry and replaces its old text, and the output counts and
  names those entries; an id may be kept and folded at once. It exits 2 with the file
  unchanged on: stdin that is empty or not UTF-8; no Cursor section, more than one heading
  that names a cursor, or a sub-heading in the section; in the new text, a heading, the tail
  marker, an indented first line, a bullet with no id, an id twice or an indented entry under
  a line that is not one; in that text or the present Cursor, an indented or fenced line that
  could be a section's heading, a code fence left open or not written as plain three
  backticks, or a fence in an entry with a line that is not indented; a code fence left open
  below the Cursor; an unknown id to fold; an old entry neither kept nor folded (two old
  entries with one id included); and anything to move with no tail marker.
  Line endings, a byte-order mark and every other byte stay. `/anchor` passes the text as a
  UTF-8 file: a Windows PowerShell 5.1 pipe turns accented letters into `?`.
  The new-feature freeze of 0.26.0 stands; the owner allowed this arm as an
  exception.
- **`final_block_gate.py --health` shows what left the list** (T378a, T547a): the asks
  answered and withdrawn, the shorter text of two joined asks, and the asks cut by the cap
  of 40, from a record outside the cap on events. A character the console cannot encode is
  escaped.
- **The series guard watches for a leading `cd` out of the start folder** (T431a). In the
  Bash tool a `cd` outside parentheses can become the session's folder. A call named `Bash`
  that opens with a `cd` out of the folder the session started in is now logged as
  `observe-deny`, with `rule` set to `leading-cd` and no path, and nothing is printed.
  `SESSION_WORKFLOW_LEADING_CD_GUARD=deny` makes the rule refuse the call and name the two
  forms that work: `git -C "<folder>" ...` and `( cd "<folder>" && <command> )`; `=0` turns it
  off, and any other value observes. It observes by default because, replayed over 253
  recorded sessions, it matched 3,480 of 31,335 Bash calls and only 999 of those (29%) had
  moved the session's folder. `SESSION_WORKFLOW_SERIES_GUARD=0` turns off both rules, and
  `=observe` keeps both from refusing.
  - Each opening `cd` is read in turn, and folders are compared by whole names, as written
    and after links are resolved, a network path only as written (a mapped drive letter is
    still resolved). A `cd` inside the start
    folder or the session's current folder passes, and so do `cd` alone, a target the text
    does not give, a `cd` in parentheses or a pipeline, `cd <folder> &`, and a call with
    `run_in_background`. `cd <folder> && server &` is matched although it moves nothing.
    PowerShell and calls from another harness are not judged.
  - A call made inside a subagent passes and is not logged. All 3,993 foreground subagent
    calls replayed that opened with a `cd` elsewhere left the folder unchanged. The field that
    tells them apart, `agent_id`, is read from the hooks documentation; it was not seen in a
    captured payload.
  - The series rule, its default and its log lines are unchanged; four of its tests, which
    open with a `cd` to another repository, now start in a folder that holds both. Nothing was
    taken out.

### Changed

- **A copy of a closed anchor in a linked worktree is no longer open** (T418b). A tool that
  makes a worktree can copy `.claude/anchors/` into it; when the anchor is then closed in
  the main checkout, the copy went on being counted, warned about and pointed to. The
  hook and both sweeps now leave it out when the same folder of the main checkout holds
  `<name>.closed.md` and no `<name>.md`, nobody has written the copy since the worktree
  was made (its time is at most 10 seconds later), and the closed file is later or has
  the same bytes. A copy that anyone went on working in is live, before the close or
  after it: `--step` records no owner and a restart after a crash has a new session id. A
  copy that the running session owns is always shown to it. The main checkout is found
  from the worktree's `.git` file, with no process; when that cannot be read, in a
  submodule, or on any other doubt, the copy is shown as before. Nothing is renamed or
  written for it. An empty sweep says how many copies it left out. Taken out of the
  reference to make room: a second statement of what a session's own old anchor gets.
- **The size output of an anchor says what to shorten** (T432a). `--head-fit` and the
  warning after a write print one line per HEAD section with its size in characters, a
  long heading cut to 18, and the Cursor's line names its longest entry by id with its
  size. Past 16 sections the Cursor and the largest of the others keep their lines and
  the rest are counted. `/anchor` says to shorten the largest section first, and in the
  Cursor its longest entry. The warning repeats the text of an entry only when the head is
  over the budget. Inside the last 10% it names the entries to fold by id, says where to
  move text when there is none to rank, and no longer prints that the tail is on disk,
  that no section is reserved or that nothing would drop. On the fixtures of its test 401
  characters became 320, 817 became 337 and 346 became 322; with several tracks, where no
  text was repeated, 319 became 353. Over the budget it is longer than before. No size of a section or an entry
  is judged, since nothing measured a limit. Taken out
  of `/anchor`: the anecdote of the head counted by hand; of the reference: the second
  mention of why a restart after a crash gets a pointer.
- **One line shape for a Cursor entry, in any language** (T301a): a top-level bullet that
  opens with its id in brackets, in bold or not, `- [12] text` for a numbered entry and
  `- [parser] state | next action | who acts` for a live track, whose name may hold spaces
  (a check box and a link's text are no id). `--step` writes it, and
  the pointer, the count and the fold ranking read it; a track is never offered for
  folding. An older anchor's `Step N` is read as the number N and the count goes on from
  it. A bullet inside a closed code fence is no entry. `--step` now puts its entry above
  the first top-level bullet, so a nested list in the prose above is not split, and both
  arms flush the new file to the disk before it replaces the old one, and exit 2 without
  writing when the anchor changed after they read it. `anchor-spec.md` and `/anchor` teach
  the one shape. Taken out:
  the `- Step N:` shape and the unnumbered track line from both texts, and from the
  reference six asides: on an anchor that cannot be found, on counting the head by hand,
  on when the file is read, on the plan being a separate document, on what a session with no
  anchor pays, and on the size at which sections drop. The size warning says "no `- [N]`
  entries to rank" where it said "no `Step N` bullets".
- **`step-digest` has five forms in place of the four-field block** (T378a, T422a, T547a):
  turn reply, decision request, program state, closing report and hand-back, each with its
  moment, the questions it answers and its limit. The style describes its reader. A new
  decision goes in full, once, as a question to the reader; every later message gives it one
  line, `Still open (since <date>): <the ask>? <recommendation>`, until
  `Answered (<the ask>): "<the reader's words>"` or `Withdrawn (<the ask>): <reason>` closes
  it, with the labels also in Portuguese. After a notice with nothing new, one or two
  sentences and those lines; after more than a day without the reader, the program state,
  with every open decision in full, its question unchanged. Beside a next-step box the
  message still holds each new decision in full. Taken out: the fields Outcome, Decisions,
  Next and Ask; the rule that every ask is repeated in full in every closing message; the
  rule against pointing to an earlier message; the note that the block has no total word
  cap; the limit of three sentences for Outcome and for Next; the line "Decisions: none";
  the Ask line under a next-step box; the list of what counts as a turn that did real work;
  "Synthesis is saved for the final block"; and the closing test of a good final block. The
  description changed with it. A reader's own instruction file may already define these forms; then two rules
  govern the final message until one of them goes.
- **The pending-asks gate keeps an open ask until a line closes it** (T378a, T422a, T547a).
  The list outlives the turn: an owner-typed prompt starts a round in which each ask is owed
  a line again, and an ask that nothing carries is named once a round. Only an `Answered`
  line with a quotation or a `Withdrawn` line with a reason takes an ask off: the one with
  exactly the words it names, else the only one that holds them all. One that fits two asks
  equally, or none, closes nothing. A question carries one ask: the same text, or one that
  holds all its words, three or more, or is held by it; so two asks of one message stay two.
  Two shared words of four letters or more, or numbers, count only for an ask raised in the
  same turn. More than 24 hours after the last owner-typed prompt, each ask is owed in full,
  once, and the style says to leave its question unchanged. The words compared are those of
  three letters or more and numbers, and bold, list markers and item numbers are not part of
  an ask. A pending-list heading above its items, one that says "none", and a courtesy
  ("se você quiser", or "let me know if" or "me avise se" before a short list of words such
  as "you want", "anything" or "houver") are not asks; any other "let me know" is one. A
  false ask leaves only by a `Withdrawn` line. The gate stays in observe mode by default,
  and a ledger of an earlier version loads without the headings that end in a colon and the
  courtesies it had listed.
  Taken out: the reset of the list at an owner-typed prompt, the limit of ten asks a
  message, and two shared words as proof that two asks are the same.
- **The anchor reference states facts with their source, one line per track and one line
  per item in flight** (T306a, T374a, T311a). In `anchor-spec.md`: a time comes from the
  clock in ISO form, and a fact about external state carries the time and source it was
  read from and is read again before an ask or an act rests on it (T306a); in a run with
  several tracks the Cursor holds one line per track, the next to act first, with no
  `Step N`, so the newest-two-steps rule (there and in the body of
  `compaction-survival`) and `--step` are now scoped to a run with one
  track, and a claim about a peer lives in Parallel tracks, never in the Invariants
  (T374a); In-flight work is one fixed line per item, "running" is unverified until its
  proof command shows a result, and a verdict is quoted from its file (T311a). The
  matching bullets and the `--step` paragraph of `/anchor` follow it in short form, naming
  the reference for the shapes; the Cursor bullet no longer says that the fold-candidate
  warning offers only numbered entries. Taken out of the reference to keep its size:
  rationale and restatements in the introduction, Mission, Cursor, Resume steps, Invariants, In-flight work and the injection section (among them
  the byte-counter anecdote, the cost comparison behind the crash-restart pointer and the
  note that moving a section up demotes another). No rule was removed.
- **The triage scripts read every row id** (T410a): one to four capital letters, digits and
  an optional lower-case letter, where only `T<n>` rows were read. A feedback folder now
  lists more open rows than before. keel's `E`, `Q`, `SW` and `W` rows are keyed by id, as
  craft-collection's `T` rows from 67 are; every other pair is still keyed by id and
  description. A `superseded` status closes an id-keyed row only when it names an id that
  is keyed by id in that folder, and `waiting` is an open status. Rows sort by prefix, number and
  letter. The skill's status vocabulary lists `waiting`. A row of any prefix whose status
  opens "routed" is a routed row, so `coverage` run again on an older document can report route-outs it did not read before.
- **A status is read under the table's `status` header** (T410a), where the last cell was
  read whatever its header. A header that has the word (`new status`) counts, and a table
  with no header line is still read by its last cell. A table that names a promotion, or a
  second status, after its status is refused: stderr names the document and says that the
  promotion comes before the status, and its rows neither open nor close anything.
  A table whose header names no status column declares no row, so a table of evidence that cites an id no longer replaces the
  status of the row. A row with cells after its status, or none before it, is a backlog
  line: it moves the row it carries, found by its promotion, by its `set by` document or,
  when it states no promotion, by being the only open row of its id, and only when its
  status is another. `unchanged` and `carried` keep the last status. `shipped`,
  `declined`, `superseded`, `routed` and `closed` close a row; an open row whose new status
  opens with none of these and with no open status (`partially shipped`, `promoted`) stays
  open with its earlier status, and stderr names the line. A backlog line above a table
  that states a new row of its id waits for that row, unless its promotion or its `set by`
  ties it to an earlier one. Ids and statuses are
  read through backticks and bold. `references/mechanics.md` describes the reading, with
  the condition under which an id alone names a row.
- **A status cell with an escaped pipe is read whole.** It was read as the text after
  that pipe.
- **The reviewer brief asks what could not be checked and hides a recommendation**
  (T316a, T304b, T379a). In review-panel's `references/prompt-template.md` the output
  block gains a "Could not verify" line, and the synthesis starts its check of factual
  claims from those lines. For a design that carries a recommendation, the reviewer gets a
  copy without the recommendation and without its per-option verdicts, the original's path
  is out of bounds (step 5 of the protocol says so too), and a "Candidate
  ranking" line is used when the brief names options. In re-review mode each lens gets the
  difference between the two versions with its prior findings and reads the changed lines
  first, and one fresh reviewer joins the resolution check. The additions are paid for by
  tightening, and no field, rule or warning was taken out. What went: "cite specifics" on
  the two "Strongest reason" fields (the closing instruction still asks it of the whole
  review); the sentence "This is the payload." (the list is already ordered by value); the
  words "the artifact itself", "you have been through", "for the whole panel", "between
  reviewers", "three things" and "into one number" (the rule now reads "Surface the score
  range; never average it."); the reasons "a reviewer with file tools is blind only to what
  it cannot open" and "even when the diff does not" (the body's guard-rail still gives
  both); in step 5 of the body, the routing sentence that the
  guard-rail "Cost is real" repeats; and shorter phrasing and punctuation elsewhere.
- **A phase brief's fixed constraints name their source** (T441a). context-handoff's
  `references/phase-briefs.md`: a fixed constraint quotes the owner's words with their
  date, or cites the file that holds the rule, and the author's own suggestions are
  labelled "the author proposes"; the Design phase points to that rule. The read-only
  reviewer of the Review phase may write in one place, a new temporary folder outside the
  work where a lens builds a stand-in. Nothing was taken out.
- **A brief says what its reader cannot find** (T323a, and the vocabulary line). The
  `feedback-triage` description keeps every clause and adds that a brief cannot start the
  skill: in a delegated pass the owner types `/feedback-triage` in the child session. The
  skill stays manual-only, and the index in `AGENTS.md` follows the
  description. `context-handoff/references/phase-briefs.md` gains two bullets under "How a
  brief uses a phase": a brief cannot start a manual-only skill, so it says that the owner
  types the command in the child session, and the receiver asks for that in its first
  message and works on the rest meanwhile; and when the receiver gets no instruction file,
  the author pastes the output of `keel vocabulary` for the folder into the brief's opening
  context, or nothing when the command is absent or reports `not bound` or an error.
  Nothing was taken out of the description or the reference.
- **The owner-acts gate's docstrings say what the code and its tests do** (T545a). Text only:
  no code changed. `_checkpoint` stated times the tests no longer hold; it now states the bound
  they do hold between two deadline checks (at most 8 * `CHECK_EVERY` loop iterations, one
  window per windowed search, and 0.5 s of CPU time for work inside a call into C) and names
  the test that holds each. The docstrings of the long-word and the unclosed
  `SetEnvironmentVariable(` ratio tests described the new reader; the 0.31.0 reader denies
  those commands first, so it never runs there, and they now say so. Taken out: 0.3 s on
  arguments of 8 MB and on 500,000 words, and every mention of harness-kit's owner-acts pack,
  which left this repository (ADR-0015), in the gate and in its test file.
- **The stale skill-body notice is one short line per plugin** (T421a). It reads `Stale skill
  bodies (installed <plugin> <version>): <skill>, <skill>. Invoke one again before its next
  use.` and still names every stale skill. When it appears, and what it is based on, did not
  change. Taken out of the notice: the version each body was loaded from, that decisions
  already taken stand unless the newer body's CHANGELOG entry changes them, and the restart
  when a reload still serves the old version; the docstring of `stale_body_lines` says where
  to read the first and holds the other two.

### Fixed

- **The owner-acts gate: a prompt it could not store leaves no earlier authorization behind.**
  When the record of the owner's latest prompt could not be written, the earlier prompt stayed
  on record and went on authorizing, on Claude Code too: a lone surrogate in the prompt (it
  does not encode as UTF-8), a full disk, or, on Windows, another process holding the record
  open. Storing a prompt and clearing the record now share one writer, which escapes the
  surrogate and retries the replace; when the replace still fails, it writes an empty record
  over the file, else truncates it, else deletes it. A prompt that was not stored leaves one
  line in the gate's log, when the log can be written: `event` `prompt-not-stored`, with the
  exception's type and never the prompt's text. The earlier authorization still stands when
  all of those fail, and the line has `cleared` false; and, with no line, when the prompt hook
  does not start, is killed at its 10 s or gets an input it cannot decode.
- **The owner-acts gate: a typed prompt that quotes a message of another session clears the
  record.** A marker of such a message in the first 500 characters made the whole prompt read
  as automatic, so a withdrawal beside it did not count; a pasted task notification, system
  notification or side-session event was stored as the owner's words and could authorize. When
  the marker does not open the prompt, past its reminder blocks, the gate now clears the record,
  logs `prompt-discarded`, and says in the refusal to repeat the authorization without the quote.
  A prompt that opens with the quote is still taken for the harness's.
- **The owner-acts gate's log no longer holds the owner's sentence**, where a variable's value
  may stand. An allow line's `sentence` is now only the words that name the act's object, and a
  key loses what follows `=` and a URL's user and password. Lines that earlier versions wrote
  still hold the sentence; delete `log.ndjson` if one held a value.
- **A `harness` or `command` prompt that is missing or is not text** clears the record and is
  logged as `prompt-discarded`, as an unrecognized origin is; before, the earlier authorization
  stayed. The line says why in a new field, `why`. Such a prompt with no `session_id`, or one
  that would have been stored, names no record to change and leaves the same line with
  `cleared` false; an `adapter` prompt and an automatic notice leave none. A Claude Code
  payload of either kind is ignored as before.
- **Two sessions whose ids made the same file name shared a record** (`a/b` and `a_b`, or two
  long ids cut at 80 characters), so one could authorize or clear for the other. An id that has
  to be altered or cut now gets a short hash of the whole id after it, and a record that names
  another session is not read. An id that needs no change, which every Claude Code id is, keeps
  its file name.
- **The origin in the log and in the refusal is ASCII**, so a line separator or a control
  character in it (U+0085, U+2028, U+2029, U+007F and others) is written as its escape.

### Removed

- The `unread_row_counts` function: rows of those ids are now read. The stderr note stays,
  counts by document the table rows that open with an id and change nothing though they may
  mean to, and prints their ids, each once and with lists and ranges such as `T7a/b` and
  `B18-B26` spelled out: several ids in one cell, an unknown status or none, an open status
  in any cell under no status header, and a backlog line that matches several rows or states
  the promotion of none. An id that a later statement reads
  is left out, even when, where ids can repeat, that statement is of another row. In `references/mechanics.md`, the `T<n>`
  limit on routed status rows.
- From the opening of `compaction-survival`'s body, "not only in the context window" and
  "is small", to make room for the one-track limit.

### Compatibility

- The hooks digest changes. On opencode, 0.34.0 runs only under a toolframe bridge whose list
  names this version; a bridge whose list names only an earlier version runs none of its
  entries and refuses the calls it watches.

## [0.33.0] - 2026-12-23

Four hook scripts and the shared owner-typed rule read the payloads an adapter sends when
it runs these hooks on another harness. Minor bump: new behaviour for payloads that carry a
`tool_profile` or the `toolframe` extension object; a Claude Code payload, which carries
neither, gets every decision it got before except from anchor_inject's anchor-path check
(under Fixed), which changes for Claude Code too, and no existing test file changed.

### Added

- **`prompt_kind.is_owner_typed_payload(payload)`**: the owner-typed rule read from the
  whole payload. It fails closed: when the payload has a `toolframe` key, the prompt can be
  the owner's only when `toolframe` is an object whose `prompt_origin` is exactly `harness`
  or `command`, and then by `is_owner_typed` of the payload's `prompt`; `adapter` (a prompt
  the adapter sent itself), any other value, a missing value or a `toolframe` that is not an
  object is not the owner's. Origins compare exactly: `Harness`, `COMMAND`, ` harness `, an
  empty string and `["harness"]` are not recognized. `is_owner_typed` keeps its name and
  meaning.
- **`prompt_kind.read_prompt_origin(payload)`**: the origin itself, `harness`, `command` or
  `adapter`, `UNRECOGNIZED_ORIGIN` for any other value or shape, None without the key.
- **Per-harness notes** in the README, section "On other harnesses".

### Changed

- **The owner-acts gate's prompt arm, the pending-asks gate and the feedback nudge** call
  the payload form. A prompt the adapter sent is not recorded as the owner's latest
  prompt, keeps the pending-asks ledger as a task notification does, and gets no feedback
  nudge, which keeps its slot, and so does a prompt with any origin other than `harness` or
  `command`. A `harness` or `command` prompt is read as before. `harness` means the harness
  delivered the prompt, not that a person typed it: opencode does not tell a typed prompt
  from one an API client sent (ADR-0015, `prompt-origin-unproved`).
- **An unrecognized origin drops the previous authorization.** A prompt whose origin is none
  of `harness`, `command` and `adapter` (absent, null, another type, another string, or a
  `toolframe` that is not an object) clears the owner-acts gate's record for the session, so
  nothing stays authorized until the next recognized prompt; the owner may have been
  withdrawing an authorization. An `adapter` prompt keeps the record. The discarded prompt
  leaves one line in the gate's log, `event` `prompt-discarded`, with the origin received and
  never the prompt's text, and a refusal that follows says the prompt was set aside instead
  of saying it names no act.
- **anchor_inject's post-write arm** reads a call under any tool name other than Claude
  Code's through the shared call reader (`hooks/tool_call.py`): each open anchor among a
  `file.modify` profile's paths that exists after the call gets the size warning (one JSON
  object for all of them) and its owner record; a deleted anchor and a move's source are
  no write. Such a call is read by its profile alone, even beside a `tool_input.file_path`.
  Claude Code's names, and a call with no profile, keep reading `tool_input.file_path`.
- **anchor_inject's SessionStart arm** takes the folder a continuing session started in
  from `toolframe.start_folder` when the payload has no `transcript_path`; a transcript
  path, readable or not, is read as before. Only an absolute start folder counts, compared
  with the payload's cwd, both with their `..` and `.` resolved; a relative one is ignored,
  so no move is reported that did not happen.

### Fixed

- **anchor_inject's anchor-path check** resolves `..` and `.` before it decides, and counts a
  path only when its folder is the `anchors` folder of a `.claude` folder. This also corrects
  0.32.1 and earlier, where a write path with `..` after `.claude/anchors/` could make the
  hook write a `.gitignore` containing `*` and an `.owners.json` into an ordinary folder,
  hiding that folder from git. It changes Claude Code's Write and Edit too: such a path, a
  file in a subfolder of `.claude/anchors/` (which the SessionStart arm never reads) and a
  relative `./.claude/anchors/x.md` are no anchor write now.

### Compatibility

- On opencode, 0.33.0 runs only under a toolframe bridge whose list names this version; a
  bridge whose list names only an earlier version runs none of its entries and refuses the
  calls it watches.

### Unchanged

- feedback_nudge's two arms still read Claude Code's transcript and plugin cache; with no
  readable transcript both stay silent and spend nothing, now tested on harness payloads.
- governance_notice: no code change; it watches the same governed home as before.

## [0.32.1] - 2026-12-20

The plugin's skills now say what each does on a harness that lacks the Claude Code
mechanism it names, and the hook tests no longer read a file outside the plugin. Patch
bump: wording and a test fixture only; no hook, script or name changed, so the hooks'
behaviour and the plugin's hooks digest are unchanged.

### Changed

- **Each harness-bound step names its degradation.** review-panel says to run the lenses
  one after another in clean contexts where there is no subagent primitive, and to use the
  Levels 1-2 mechanism where there is no multi-agent script tool; evaluate-skill says that
  without a headless runner it stops after the layout and datasets, and drops "Claude Code
  only" from its description; llm-signature says to pass `--model` and `--no-harness` where
  the session is not Claude Code; toolkit-awareness says what `--check-serving` needs and
  what to write where there are no slash commands or automatic subagents; compaction-survival,
  context-handoff, tool-feedback and feedback-triage name their fallbacks for an unset
  plugin-root variable, a missing slash form, a missing compaction command and a missing
  home folder; feedback-triage and consolidate-knowledge say how to keep to manual-only use
  where the harness has no `disable-model-invocation` flag. The descriptions of
  evaluate-skill, context-handoff and toolkit-awareness changed in wording, and the
  index in `AGENTS.md` follows them. journaling-sessions names no harness mechanism and is
  unchanged.
- **Word budgets raised by the text added** (`scripts/word_budget.json`, body words):
  compaction-survival 1237 to 1299, consolidate-knowledge 932 to 966, context-handoff 1913
  to 1937, evaluate-skill 850 to 914, feedback-triage 1782 to 1827, llm-signature 412 to
  486, review-panel 1183 to 1221, tool-feedback 1187 to 1211, toolkit-awareness 527 to 566.
  Each raise is new degradation text and nothing was displaced.
  The references carry no ceiling.

### Fixed

- **`hooks/test_tool_call.py` holds the listed rows it checks.** The two tests that check
  the divergences of the two-dialect reading read the rows from two test files in another
  folder of the repository; the rows are now written in the test file (`SERIES_LISTED_ROWS`
  and `OWNER_LISTED_ROWS`), unchanged, so the file runs where that folder is absent. The
  assertions and every other test are as before.

## [0.32.0] - 2026-12-08

The series guard and the owner-acts gate now read a shell call from another harness by its
type. A harness adapter that runs these hooks as published gives the call's own tool name and
a `tool_profile` in the Agent Plugins draft's shape; a shared reader turns either shape into
one call, and each gate decides on it. Minor bump: the gates decide calls they let pass before.
Claude Code's behaviour does not change: its tool names are read as before, and its payloads
carry no profile.

### Added

- **A shared call reader, `hooks/tool_call.py`.** `read_call(payload)` returns no call, or a
  call with its kind (`shell` or `file`), its dialects, its command and its file paths.
  Claude Code's names keep their reading (`Bash` in bash, `PowerShell` in PowerShell, `Edit`,
  `Write` and `MultiEdit` on `file_path`, `NotebookEdit` on `notebook_path`). Any other name
  is read by its `tool_profile` alone: a `shell` profile is a shell call, read in bash when the
  payload's `toolframe.shell` names a `bash` or `sh` program, in PowerShell for `pwsh` or
  `powershell`, and in both for any other value, for `unknown` and when it is absent; a
  `file.modify` profile is a file call on every `path`, `from` and `to` of its operations.
  Standard library only. Each gate imports it in a guarded block of its own, after putting
  its own folder on `sys.path` (the series guard did not before), so it still imports under
  `PYTHONSAFEPATH`; without the file, each gate reads Claude Code's names as before.

- **Two dialects, decided per gate.** When a command is read in both dialects, the series
  guard denies only when the reading in each dialect denies, and records a created pull
  request only when the reading in each dialect finds the create: the series rule is not one
  of the owner's governed acts. The owner-acts gate denies when the reading in either dialect
  denies, the second reading running only when the first allows. On every shell call from
  another harness, whether read in one dialect or two, a reading whose new reader stops before
  it decides, because it ran out of time (its budget or the hook's ceiling) or failed, denies
  the call and logs a `reader-stop` line, with the exception's type when the reader failed; a
  stop ends the reading, so in observe mode the next dialect is not read. On Claude Code's
  names a stopped new reader still leaves the 0.31.0
  reader's allow. A `file.modify` write to a governed file is checked as an editing
  tool's path is, and denied without a naming sentence. The divergences of the two-dialect
  reading are those harness-kit's series and owner-acts packs list; `test_tool_call.py` reads
  them from the pack tests and pins each in its direction.

- `scripts/red_proofs.json` classifies `tool_call.py` as exempt: a pure library of the two
  gates, with no verdict of its own.

## [0.31.3] - 2026-12-06

Five corrections. An installed copy no longer lets a command naming a UNC or device path
hold the owner-acts hook past its limit, and a session that returns to its own anchor after
more than 24 h gets the anchor's HEAD with its age instead of a pointer. The phase briefs'
closing block names the approvals the owner gave and has the receiver confirm a public or
irreversible act once in its own conversation, and the compaction-survival protocol gives
commands that run from any directory and names a background task's completion as a moment
to update the cursor. Patch bump: corrections only, nothing added.

### Fixed

- **The 0.31.0 copy of the owner-acts reader no longer resolves a UNC or device path on
  disk** (T491a). The gate runs that copy first, with no limit of its own, and its
  shell-write arm resolved every path word, so a command naming `//server/share/CLAUDE.md`
  on a server that does not answer opened a network connection that kept the hook past its
  10 s; the hook then decided nothing, and a `git config --global` act in the same command
  ran on a generic go-on. The gate now replaces the copy's path comparison when it loads it:
  a pair holding a UNC or device path is compared by its normalized text, as the new reader
  already did, and every other pair as before. The copy's bytes and their sha256 pin are
  unchanged, and that arm only logs, so no verdict loosens. Still open: the copy's time in
  the square of a long word's length (a 1 MB double-quoted string after a governed act is
  the measured case) and, by inference, of a deep path's depth; and a path not in UNC or
  device form whose resolution reaches a network, such as a mapped drive letter (inferred,
  not measured).

- **A session's own stale anchor injects its HEAD with its age, not the stale pointer**
  (T495a). Staleness decided the tier on age alone, so a session that came back to its own
  anchor after more than 24 h got a pointer and had to re-read the file, as a stranger to
  that track would. When the anchor SessionStart selects has this session as its recorded
  owner, the full HEAD is injected with a line giving the age (`~<N>h ago`), on compact,
  resume and clear. Another session, a payload with no session id and an anchor with no
  owner record keep the stale pointer, as does a session that owns only a finished anchor
  while another session's stale one is selected. The record reads outcome `full`, tier
  `full`, `stale` true. README, the anchor spec and the module docstring state the
  exception.

- **The phase briefs' closing block no longer relays approvals the receiver cannot act on**
  (T434a). A receiving session's permission rules accept a yes only from the user in its own
  conversation, so a relayed approval led either to an unplanned second question or to an act
  on a relayed yes. The closing block of `context-handoff/references/phase-briefs.md` now has
  the brief name, one by one, the owner-only acts the owner approved, each quoted with the
  question it answered, and has the receiver confirm a public or irreversible one once, in its
  own conversation, before the first such act; the work up to that act proceeds.

- **The compaction-survival protocol gives commands that run from any directory**
  (T325a, first part). Protocol steps 1 and 5 named `scripts/anchor_inject.py` with a bare
  relative path, which fails from every directory but the skill's own. Both now read
  `uv run --no-project python "${CLAUDE_PLUGIN_ROOT}/skills/compaction-survival/scripts/anchor_inject.py"`
  followed by `--list-dormant` or `--head-fit`, the form four other skills already use. The
  substitution of `${CLAUDE_PLUGIN_ROOT}` was measured for a slash-command load only; a load
  through the Skill tool was not checked.

- **The compaction-survival protocol names a background task's completion as a moment to
  update the cursor** (T311b). Step 2 listed the launch of a background task but not its end,
  which arrives as a notification, so a cursor could read "in progress" for work that had
  finished. It now reads "background launch or completion (the notice that a task finished)".

## [0.31.2] - 2026-11-21

Four corrections to the owner-acts gate. An installed copy denies governed acts that
0.31.0 and 0.31.1 let through on a generic go-on: an act behind a reserved word (the `do`
of a `for` loop), a prefix word's option value (`env -u X`, `sudo -u u`, `timeout 5`), a
redirection anywhere in the command, `eval`, `cmd //c`, `Start-Process`, a write to the
environment's registry key, or a key holding a lone surrogate. It denies what the 0.31.0
reader would deny, through a frozen copy of that reader that ships beside the hook
(`hooks/owner_acts_gate_0_31_0.py`), which reads and decides first, with no new limit:
where it denies, the gate denies at once, and only where it would allow does the new
reader run, in the time left (2 s, and none past 7 s from the hook's start, each plus at
most one unit of work, and every pass of it checks that deadline); when the new reader
fails or does not finish, the gate keeps that allow and logs it. If the copy is missing or
does not load, the gate goes on with the new reader alone and logs it. A deny names the
0.31.0 reader's acts where that reader denies, and the new reader's own acts otherwise.
Ordinary commands stay allowed. Patch bump: corrections only, nothing added.

### Fixed

- **The owner-acts gate reads a governed act past every redirection, prefix and wrapper
  form** (verification of 0.31.1's leading-redirection fix). Independent checks found the
  same defect class elsewhere on the program-position path, each allowed on a generic go-on
  before this fix: `_args` kept the old rule, so `git &>> f config --global ...` read `f` as
  git's subcommand; the tokenizer read `{v}>f`, `<<< x`, `>&2f` and `0<f` (bash) and `*>`,
  `*>>` and `*>&1` (PowerShell) as words or as the wrong operator; a quoted assignment
  (`VAR="a b" git ...`), a prefix word's option value (`env -u X`, `exec -a n`,
  `sudo -u u`, `timeout 5`) and reserved words (`!`, `if`, `while`, and the `do` of a `for`
  loop) hid the program; `cmd //c` (the Git Bash spelling of `/c`) and `eval` were not read as wrappers;
  and a user environment variable set through `reg add HKCU\Environment`, `Set-ItemProperty
  HKCU:\Environment` or `Start-Process setx` was not family 3. One rule now decides a
  redirection's target before and after the program (a descriptor copy or close takes
  none), and `test_owner_acts_gate.py` pins every form above as a deny, with ordinary
  commands using the same forms (`cat <<< x`, `timeout 5 uv run pytest`,
  `Get-ChildItem *> out.txt`, `reg query HKCU\Environment`) still allowed. A descriptor
  close glued to the next word (`>&-git config ...`, `claude plugin >&-install x@y`) or
  with blanks before the dash (`>& -git config ...`, `2>&<tab>-setx ...`) ends at the dash,
  as bash's lexer ends it, while `>&1-git`, `>&2git` and `>& 2` stay file targets or
  copies; a redirection between a prefix word's option and its value
  (`env -u >f X git ...`, `sudo -u <<< x root ...`) no longer spends that value or the
  timeout's duration; and a number or `{name}` glued before `&>` or `&>>`
  (`timeout 5&>f git ...`) is a word, not a descriptor.
- **The owner-acts gate denies what the 0.31.0 reader denies** (2026-11-21 verification
  against bash's parser). Each round found rare forms that 0.31.0 denied and the rewrite
  above allowed (`env -u \5>f git config ...`, `git config --global user.name \{x}>f`).
  The gate now also counts every act a frozen copy of the 0.31.0 reader finds
  (`hooks/owner_acts_gate_0_31_0.py`, byte for byte the 0.31.0 hook, its sha256 pinned in
  `test_owner_acts_gate.py`), so the gate denies what the 0.31.0 reader would deny. That
  holds when the new reader raises on a command too: the failure is logged and the copy's
  acts stand. A review found the case: a word of more than 4300 digits glued before `>`
  made the new reader's `int()` raise (Python 3.11+ refuses longer conversions), the
  exception left before the copy ran, and the hook let
  `git config --global user.name foo 1...1>f` run; the digits are now compared by length
  first. If the copy is missing or does not load, the gate goes on with the new reader
  alone and logs it once per process; an error inside the copy is logged and leaves the
  new reader's acts in force. A failure line (`"event": "reader-failed"`) names the reader
  and the exception's type, never the command.
- **The 0.31.0 reader runs first, and the new reader only in the time left** (2026-11-21
  verification). hooks.json gives the gate 10 s, and a hook that runs out of time decides
  nothing. Measured through the hook run as a subprocess on one laptop (median of
  interleaved runs; 0.31.0, then the first 0.31.2 draft with both readers unbounded, then
  this release; every run denied): `git config --global user.name foo` followed by a word
  of 24,000 digits before `>` took 0.53 s, 13.5 s and 0.47 s; followed by a plain word of
  16,000 characters, 5.84 s, 11.35 s and 5.79 s. The 0.31.0 reader now runs first, as
  0.31.0 ran it, with no new limit. The new reader then runs until the earlier of 2 s after
  it starts (`NEW_READER_BUDGET`) and 7 s after the hook module was loaded (`HOOK_CEILING`),
  and not at all once that ceiling has passed. It checks the deadline between units of work
  (the next entry says what a unit is and how long one takes), so it stops within one unit
  of work after the deadline, and the gate then decides with the 0.31.0 reader's acts,
  logging `"event": "reader-timeout"`. So the new reader adds at most 2 s plus one unit of
  work to what 0.31.0 takes, and reads nothing past 7 s plus one unit of work after the
  module loaded. The ceiling leaves 3 s of the 10 for what comes before the module and after the
  reading: the hook as hooks.json runs it (`uv run --no-project -- python ...`, a `git
  status` payload) took 0.22 s median and 0.24 s at most over ten runs, 0.07 s of it before
  the module began. The new reader also reads
  a long word in linear time: a word's characters are gathered in place instead of copied
  once per character, and a path word that may name a governed file is found from each
  governed name back to the separator before it, instead of by a lazy pattern that tried
  every start of the word (the same words; `test_owner_acts_gate.py` holds the two forms
  equal). The 0.31.0 reader is unchanged and still takes time in the square of a long
  word's length, as it did in 0.31.0.
- **Every pass of the new reader is linear and checks the deadline** (2026-11-21 review and
  audit). The review found a pass with no deadline check: each
  `[Environment]::SetEnvironmentVariable(` call's arguments were read to the end of the text
  when no `)` closed the call, in time that grew with the square of the text. Through the
  hook, 1,400 such calls (61.6 KB) took the 0.31.0 hook about 5 s and the gate 9.7 to 10.2 s,
  once past its 10 s. An audit of every pass of the new reader over a text, a command or a
  word (each regular-expression search, loop over characters or matches, and recursion),
  timed alone on inputs built to stress it at 1 KB, 10 KB, 100 KB and 1 MB, found six more
  without a bound: a `bash -<letters>` option read by a backtracking pattern (26 s at
  100 KB), a wrapper's quoted argument searched for `git ... config ... --global` (40 s at
  1 MB), every path word naming a governed file resolved on disk within one step per word
  (12.5 s at 100 KB), one deep path word resolved on disk (2 s at 10 KB, 16 s at 32 KB),
  a run of heredocs that read the command before them again each time (22 s at 100 KB), and
  a PowerShell `@'` that copied the rest of the text (6 s at 1 MB). Each pass now takes time
  linear in what it reads and checks the deadline every 4,096 characters, words or matches,
  or per unit of work: a call's arguments are read up to the next call at most (a call that
  a `)` closes before the next, or the last call, gives the act it gave; one that runs into the
  next is an act keyed by its first argument, which over-matches on the deny side); the
  option and the wrapper search are read in one pass (`test_owner_acts_gate.py` holds the
  new search equal to the old patterns); a path word is checked per candidate and resolved
  once instead of once per governed file, and the shell-write arm, which only logs, does not
  resolve a word longer than 1,024 characters once expanded and normalized
  (`MAX_SHELL_PATH`; an editing tool's path has no limit). On 101 inputs of up to 1 MB built
  to stress each pass, the longest interval between two deadline checks is now 0.16 s (a
  program word of 1 MB of slashes, split in one step). It grows with the input (1.47 s at 10
  MB) and, for a word that expands the home path many times, with that path's length (0.46 s
  at 1 MB with a home of 132 characters, 0.08 s with one of 14). `test_owner_acts_gate.py`
  holds the interval under 0.5 s at 256 KB for each pass. Through the hook, four interleaved
  rounds on one laptop, as the median paired ratio to the 0.31.0 hook (an A/A control of that
  hook against itself gave 0.99 to 1.01), before this fix and after: the 1,400 unclosed
  calls, 2.03 and 1.02 (5.54 s against 5.44 s); a wrapper's quoted argument of 220 KB of
  `git config ` repeated, 1.91 and 1.09; a path word of 8 KB naming `CLAUDE.md`, 1.94 and
  1.06; every run denied. Over the 1,651,793 distinct cases and 50,134 plain texts of the
  earlier verification rounds and 44,749 real commands, the new reader's acts (family, arm,
  key) did not change.
- **The 0.31.0 reader decides first, and the new reader runs only where it would allow**
  (2026-11-22 verification). Two checks of the draft found commands that the 0.31.0 hook
  denied in time and that the gate did not decide within its 10 s, because the new
  reader's time came on top of a deny that was already certain:
  `git config --global user.name foo; cat <<<x`, a newline and `ls //192.0.2.1/x/CLAUDE.md`
  (the 0.31.0 reader takes `<<<x` for a heredoc and skips the next line; the new reader
  resolved the UNC path on disk, an SMB connection of 21 s within one unit of work); 18,000
  `setx A<i> 1;` and a long tail (981 KB), where deciding and logging each act took about
  0.5 ms after the reading; and a wrapper's quoted argument of 7 to 10 MB after a governed
  act. The hook now decides the 0.31.0 reader's acts first and, if one is denied, denies at
  once without running the new reader. Only where the 0.31.0 reader would allow (no act, or
  every act authorized or only logged) does the new reader run, and its own acts are
  decided within its deadline; when the deadline passes or the reader raises, that allow
  stands and the log says why. `shell_acts`, which harness-kit's owner-acts pack calls,
  still returns both readers' acts. The log is written in one append per step instead of one
  per act. The new reader's shell-write arm compares a UNC or device path (`//server/share`,
  `\\?\`, `\\.\`) by its text and never resolves one on disk; the 0.31.0 copy still resolves
  such a path, as 0.31.0 did (a governed act followed by `ls` of a UNC path at an unrouted
  address took about 21 s through the 0.31.0 hook and through this release's, past the
  hook's 10 s). And the passes the verification found without a check now check the
  deadline: every 4,096 words of a pass over one command (finding the program, its
  arguments, an act, a wrapper's argument; 500,000 `!` words had taken 0.45 to 0.92 s in
  one pass), every 4,096 matches while a quoted argument's lists are built, and every 1 MiB
  of a regular-expression search over a quoted argument. Through the hook run as a subprocess
  on one laptop, four interleaved rounds, median seconds for the 0.31.0 hook, the previous
  draft and this release, and the median paired ratio of this release to the 0.31.0 hook (an
  A/A control of that hook against itself gave 0.95 to 1.04): the UNC case, 0.17, 21.24 and
  0.18 s (1.07), denied by all three, with a new unrouted address each run; the `setx` flood,
  6.32, 7.57 and 0.87 s (0.14); the quoted argument after a governed act, at 8 MB 2.08, 6.87
  and 2.09 s (1.01), at 10 MB 2.53, 9.19 and 2.55 s (1.01); the 20 real commands that took
  the previous draft longest, 0.16 to 0.18, 0.18 to 0.21 and 0.18 to 0.21 s (1.08 to 1.17,
  about 0.02 s to load the module and the copy). Where the 0.31.0 reader allows, the new
  reader still adds at most its 2 s plus one unit of work: the quoted argument with no
  governed act, 2.09 and 4.15 s at 8 MB, allowed by both, the new reader out of time; `! `
  repeated 500,000 times before `git config --global user.name foo`, which only the new
  reader denies, 0.70 s (allow) and 1.80 s (deny). Over the 1,700,627 distinct texts of the
  earlier verification rounds and the 44,749 real commands, the acts that `shell_acts`
  returns and the new reader's own acts (family, arm, key) did not change, and neither did
  the hook's decision on the real commands and on every 20th corpus text, each with no
  recorded prompt and with two prompts that authorize some families. Its log lines differ in
  content only where the 0.31.0 reader denies (2 real and 1,255 corpus decisions), and there
  they no longer list the new reader's acts; elsewhere they differ at most in order, since
  the 0.31.0 reader's acts are now logged first.
- **The new reader reads descriptor heads, backslash-newlines and `&&` as bash does**
  (2026-11-21 measurement; each form checked with `declare -f`). A word glued before `>`
  or `<` is a descriptor only when its text as written is ASCII digits that fit in
  2147483647, or `{` + an ASCII identifier or array reference + `}`: `env -u \5>f git ...`
  gives `-u` the value `\5`, and `{a[0]}>f git ...` runs git. A backslash-newline outside
  single quotes, comments and heredoc bodies is deleted before any word is read, so
  `sudo -u >& \<newline>-V git ...` is the close `>&-` and `-u V`. `&&` and `|&` are
  separators, so `true&&>& -git config ...` runs git after a close.
- **A deny is written whatever the characters of its key** (2026-11-21 fuzzing; present in
  0.31.0). A key holding a lone surrogate (`git config --global user.\ud800 foo`,
  `setx F\ud800 bar`, from a `\ud800` escape in the payload's JSON) could not be encoded
  as UTF-8: writing the deny raised, `main()` swallowed it, and the act ran (121 such cases
  in 0.31.0). The deny and its log line now write a surrogate as its `\uXXXX` escape.

## [0.31.1] - 2026-11-17

Six corrections from the 2026-11-17 triage and verification round. An installed copy notices a
rebuilt feedback `INDEX.md` whose empty Untriaged section has no list item, an untriaged count
on the line the index builder prints, a triage coverage audit that no longer fails a cluster
heading that only mentions a route-out, an owner-acts gate that no longer takes a leading
redirection's target for the program, and three corrected sentences in skill text (the phase
briefs, the review-panel run notes and tool-feedback). Patch bump: corrections only, nothing
added.

### Fixed

- **An empty Untriaged list is a sentence, and the builder prints its count**
  (2026-11-17 triage: T411a). `build_feedback_index.py` rendered an empty `### Untriaged` as
  `- (none)`, which a list-item count reads as one report. The empty case is now a sentence
  with no list marker under the same heading, and the printed line adds `<n> untriaged`.
- **A cluster heading is a route-out only by its disposition** (2026-11-17 triage: T411b).
  `triage_audit.py coverage` took any `###`/`####` heading mentioning "routed out" as a ROUTE
  OUT row, so a cause written in prose failed as an undelivered route-out. A cluster
  heading counts now when its disposition parenthesis names a route-out, alone or combined
  (`(ROUTE OUT -> keel; 1)`, `(ATTACK + ROUTE OUT; 3 reports)`, `(HIGH; ROUTE OUT ->
  convoy)`).
- **context-handoff's phase briefs say the owner starts evaluate-skill** (2026-11-17 triage:
  T423a). The Measurement phase cited `session-workflow:evaluate-skill` as a skill the
  receiver loads; it is manual-only. The line now says the owner runs `/evaluate-skill`, and
  `scripts/test_phase_briefs_text.py` fails a cited manual-only skill whose line does not
  say the owner runs or starts it.
- **review-panel names the convener as the writer of a script's output** (2026-11-17
  triage: T436a). `references/running-a-panel.md` said the Workflow script writes each
  reviewer's output to disk; a Workflow script has no filesystem access. The convener writes
  the outputs the script returns, and the run's `journal.jsonl` holds them if that return is
  lost.
- **tool-feedback states how a set `$FEEDBACK_TARGETS_FILE` resolves** (2026-11-17 triage:
  T437a). "First hit wins" read as a fall-through, but the scripts stop at a set override
  even when it names a missing file, as `test_feedback_nudge.py` pins. The prose now says
  so; no behaviour changes, and the body stays within its word budget.
- **The owner-acts gate skips every redirection target before the program**
  (`2026-11-17-craft-verificacao-owner-acts-gate#1`). `_program_index` skipped a
  redirection's target only when the operator had at most two characters, so a leading
  `&>> f` made `f` the program and no deny arm ran: `&>> f setx FOO bar`,
  `&>> f claude plugin install x@y` and `&>> f git config --global user.name foo` were
  allowed on a generic go-on. Every operator now takes the next word as its target unless it
  is a descriptor copy (`2>&1`, `<&0`), whose operand is inside the operator; separators and
  descriptor copies or closes are read as before, and `test_owner_acts_gate.py` pins the
  three commands and the `&>`, `>|`, `2>>`, `<>` and `3>` forms as denies.

## [0.31.0] - 2026-11-01

Every anchor hook run now leaves one record naming its session and its outcome, in a log
that does not depend on the session's working directory. Minor bump: new log fields and a
new log file under the plugin's data folder, which an installed copy writes. What the hook
injects into a session is unchanged, byte for byte.

### Added

- **compaction-survival: one record per SessionStart run.** Every exit of the anchor hook
  past the opt-out writes exactly one record (`v: 2`) with its `outcome` (`full`,
  `pointer-stale`, `pointer-owner`, `parked`, `no-anchors`, `startup-too-old`,
  `bad-payload`, `error`, `emit-failed`), the payload's `session` and `source`, the
  anchor's recorded `owner`, `owns_open_anchor`, `anchor_age_s`, `head_chars`, `dropped`,
  `cwd`, `anchors_dir`, `plugin_version` and `ts` in UTC, beside today's `event`, `tier`
  and `stale`. The four outcomes that inject keep `event: anchor-inject`, `emit-failed`
  keeps `anchor-inject-failed`, and the outcomes that inject nothing write
  `anchor-inject-skipped` with `tier` and `stale` null, so a reader of `anchor-inject`
  counts no new record as an injection. Before this, a run that found no open anchor, a
  startup past the six-hour window, a bad payload and an exception left no record at all,
  and the record of an injection dropped the ownership fact.
- **A central log.** Records go to `anchor-hooks/log.ndjson` under `CLAUDE_PLUGIN_DATA`
  (the temporary folder when it is unset, as the plugin's other hooks do), and still to
  `.claude/anchors/log.ndjson` when that directory already exists; the hook never creates
  one. Runs in worktrees, in the home folder and in directories with no anchors are now
  found in one place.
- **compaction-survival: an `anchor-write` record.** The PostToolUse arm appends, on each
  write to an open anchor, the session, the file, the HEAD size, whether it warned and
  `ts` to the central log: the per-session write history `.owners.json` (last writer only)
  cannot give.

### Changed

- **The anchors directory is made self-ignoring on every outcome.** A run that finds the
  anchors directory with no open anchor now writes its record there too, so it creates the
  missing `.gitignore` (content `*`) first, as the inject path already did. An existing
  `.gitignore` is still never touched.

With `SESSION_WORKFLOW_ANCHOR_HOOKS=0` nothing is written. Every record is written after
the output, and a failed central or per-directory write, or an unreadable `plugin.json`,
changes neither the output nor the exit code.
A stdin that cannot be decoded or parsed is recorded as `bad-payload`, a write to an open
anchor that cannot be read back still leaves its `anchor-write` record (`head_chars` null),
and a failure in the per-directory write never adds a second record.

## [0.30.0] - 2026-10-27

Corrections to the 0.29.0 wave from the 2026-10-27 review, released as one cut over the pull
requests #188 to #192. Minor bump: a running session that owns none of the open anchors is
injected a different, shorter block (an owner pointer in place of another track's full
head), and the anchor's frontmatter `step:` field is removed, which an installed copy and
its anchors can notice. The other changes are text and bug fixes.

### Changed

- **compaction-survival: a non-owner session gets an owner pointer.** A session with a
  session id that wrote none of the open anchors now gets a pointer in place of another
  track's full head: the anchor's path, title and owner, the cursor's newest line, an
  instruction to read the file if this session is resuming that track, and the close
  command. A crash restart, which has a new session id, reads the file the pointer names. A
  stale or parked anchor keeps its tier plus the owner line. `--list-dormant` appends
  `owner: <session id>`.
- **Stale skill body notice.** It asks to invoke a listed skill again before its next use,
  and says decisions already taken stand unless the newer body's CHANGELOG entry changes
  them, instead of asking to reload every skill now.
- **review-panel: the fallback names the Workflow tool's opt-in gate.** The reference now
  says the Level 3 fallback to concurrent Agent calls also applies when the user has not
  opted into multi-agent orchestration (the Workflow tool's own gate), not only when the
  tool is unavailable.
- **The `hooks.json` description no longer opens with a count word,** so concurrent
  hook-adding changes stop colliding on it; the release-docs agreement test keeps pinning
  only the root README hook count.

### Fixed

- **Owner-acts gate: the deny message names the object it denied.** It used one fixed
  example per family; it now builds the example from the denied act. A wrapped
  `claude plugin` act without an id is told "pode atualizar o claude plugin", which the gate
  accepts.
- **`anchor_inject.py --help` and `-h`** print usage and exit 0, and an unknown `--`
  argument exits 2 with usage, instead of running the hook (injecting and logging).
- **Toolkit scan counted every component twice** when the working directory is the home
  directory; a root that is the same config tree as one already scanned is now skipped,
  with a caveat.

### Removed

- **The anchor's frontmatter `step:` field.** `--step` numbers its entry from the cursor's
  newest `Step N` and leaves the frontmatter alone; `--head-fit` no longer reports a lagging
  field; `/anchor` no longer writes it. An existing `step:` line is left untouched and
  ignored.

## [0.29.0] - 2026-10-26

Mechanisms for session discipline, after a diagnosis of the owner's sessions of 2026-10-24
and 2026-10-25 found that prose rules lost at the moment of choice: an owner-only act taken
on a generic go-on, a second pull request in one repository outside the method, a running
session that missed an edit of the global `CLAUDE.md`, a hook shipped on the day of its
first test. Released as one cut over the wave pull requests #178 to #185. Minor bump: six
new hook entry points ship on (the owner-acts gate, the series guard and the
governance-change notice, two each), the pending-asks gate moves to observe mode and loses
its next-step box entry, and the feedback-debt nudge moves from Stop to UserPromptSubmit;
the plugin now has twelve hook entry points.

### Added

- **Owner-acts gate** (`hooks/owner_acts_gate.py`, UserPromptSubmit and PreToolUse on
  Bash, PowerShell, Edit, Write, MultiEdit and NotebookEdit). It denies four acts only the
  owner authorizes unless a sentence of the owner's latest typed prompt names the act's
  object with an act verb, with no earlier negation or condition, and is not a question: a
  write to the governed `CLAUDE.md`, `settings.json` or `settings.local.json`; a `claude
  plugin` install, update, uninstall, enable, disable or marketplace change; setting a user
  or machine environment variable; and a `git config --global` write. A shell command that
  writes a governed file is logged, never denied. On by default (an exact trigger);
  `SESSION_WORKFLOW_OWNER_ACTS_GATE=0` turns it off and `=observe` logs without denying.
  Decisions go to `CLAUDE_PLUGIN_DATA/owner-acts-gate/log.ndjson`. Measured cause
  (2026-10-25): the global CLAUDE.md and settings.json were edited, `claude plugin update`
  run and a user environment variable set on a generic go-on.
- **Series guard** (`hooks/series_guard.py`, PostToolUse and PreToolUse on Bash|PowerShell).
  It records, per session, the repository of each pull request a `gh pr create` printed.
  It then denies a second `gh pr create` in that repository unless the command carries
  `KEEL_SERIES=<series file or spec>` or `KEEL_SERIES=none:<reason>`. The value given is
  logged under `CLAUDE_PLUGIN_DATA/series-guard/`. On by default;
  `SESSION_WORKFLOW_SERIES_GUARD=0` disables it, and `=observe` logs the would-be deny
  without output.
- **Governance-change notice** (`hooks/governance_notice.py`, SessionStart and
  UserPromptSubmit). A running session hears once, in one line of context on its next
  prompt (owner-typed or synthetic), that the governed `CLAUDE.md` changed, with the time it
  changed and the instruction to re-read it before the next act. The baseline is recorded
  at SessionStart only when the session has none, so a compact or resume does not absorb a
  change. On by default; opt out with `SESSION_WORKFLOW_GOVERNANCE_NOTICE=0`.
- **Shared hook helpers.** `hooks/prompt_kind.py`: one owner-typed-or-synthetic rule for
  every hook. It is a superset of humblepowers' dispatch rule, adds the desktop side-session
  event and a session's start-session brief, and also reads the head after the leading
  system reminders. `hooks/governed_home.py`: one resolver for the governed home
  (`SESSION_WORKFLOW_GOVERNED_HOME`, then `CLAUDE_CONFIG_DIR`, then `~/.claude`).
- **tool-feedback: whole findings by search.** `build_feedback_index.py --grep TERM [TERM
  ...]` prints every matching finding whole, with its indented body and its `stem#n`, read
  from the reports themselves; tool-feedback's recurrence check uses it after the rebuild.
- **feedback-triage: delivered route-outs.** A ROUTE OUT row names a delivered report in the
  target's feedback dir, and `triage_audit.py coverage` fails a routed row whose report does
  not exist.
- **context-handoff: phase briefs.** New reference `references/phase-briefs.md`. For each
  phase of work (design, specification, implementation, data-contract change, measurement,
  release, review) it lists the disciplines a brief names and the order they load, and it
  gives the closing block every brief carries: the hand-back file with done, artifacts,
  leaves and blocked on, facts marked measured or relayed, and the questions only the owner
  decides. SKILL.md points to it from workflow step 3. A new test,
  `scripts/test_phase_briefs_text.py`, resolves every skill name the reference cites against
  the repository's skills or an explicit external list (keel, convoy), so a misspelled name
  fails the suite.
- **compaction-survival: disciplines in force.** `references/anchor-spec.md` asks
  Invariants for a "Disciplines in force" line (each governing skill and the phase it
  governs) and asks Resume steps to load each of those skills before the first action.

### Changed

- **Pending-asks gate: observe by default** (`hooks/final_block_gate.py`). With the variable
  unset (or set to `observe`), the gate records what it would have advised (the asks, in an
  `observed` ledger event) and prints nothing, because its ask detector is a heuristic.
  `SESSION_WORKFLOW_FINAL_BLOCK_GATE=on` prints the advice and `=0` turns it off. The root
  README's hook rule gains the case: a hook ships on with a documented opt-out, or in
  observe mode, or it does not ship.
- **Feedback-debt nudge: never a Stop block.** The nudge is one line of additional context
  on the next owner-typed prompt (UserPromptSubmit), once per session; a hand-back, task
  notification or peer message neither receives it nor spends it. Owner turns no longer
  count skill bodies or compaction summaries, and the arm takes its cheap exits before
  reading the transcript, which it reads once per prompt, resuming where the previous prompt
  stopped. `--stop-nudge` is kept as an inert arm.
- **Feedback index: a digest is detected by its H1**, not by `digest` in the filename, so a
  report whose slug contains `digest` is indexed; README.md and BACKLOG.md stay excluded.
- **compaction-survival: anchor ownership.** The anchor hook records which session last
  wrote each open anchor in `.claude/anchors/.owners.json`, written atomically from the
  PostToolUse(Write|Edit|MultiEdit) arm; `--step` keeps it, and a rename to `*.closed.md`
  drops the entry. At SessionStart, among anchor-shaped, unfinished, unparked anchors, the
  starting session's own anchor ranks first even when another is newer (ownership is an
  `anchor_rank` key before staleness). A session that owns none of the open anchors gets
  today's injection plus one line naming the owner session. With no owner record the output
  is unchanged.
- **step-digest: one question under a next-step box.** In a host that draws a next-step box
  under the final message (the Claude desktop app), the box carries the question and the
  final block's Ask line is omitted when the box shows the same question; the Decisions
  field still carries every decision in full, which is what the pending-asks gate reads. The
  style previously put the same question in both places. `scripts/test_step_digest_text.py`
  pins the rule.

### Fixed

- **Pending-asks gate: synthetic prompts no longer open a turn.** UserPromptSubmit empties
  the ledger only for an owner-typed prompt. 0.28.0 emptied it on task notifications,
  subagent hand-backs and peer messages too, which erased the asks the gate exists to carry.
- **Pending-asks gate: UTF-8 output, and an ask counts as advised only once its advice was
  written.** Under a cp1252 console, an ask holding a character such as `→` raised on print,
  the hook swallowed the error, and the ask had already been marked advised, so its advice
  was lost.

### Removed

- **The PostToolUse entry on `mcp__ccd_turn__wrap_up`** and the box-recording path. The
  collection hooks none of the desktop app's own tools, and the final block's Decisions
  field carries every ask in text, which is what the gate reads. Measured reason: the 0.28.0
  ledgers could not show whether the entry ran, because each stop cleared `box_asks`.
  Transcript latencies (wrap_up median 30 ms before 0.28.0, 322 ms after, minimum 156 ms;
  update_plan unchanged at 24 ms) indicate that it did run, at the cost of one `uv` start
  per box.

## [0.28.0] - 2026-10-25

A mechanism for the final block, after the 0.27.0 specification: a Stop-hook gate that
names the asks a turn dropped. Minor bump: three new hook entry points ship on.

### Added

- **Pending-asks gate** (`hooks/final_block_gate.py`, three entry points on one switch).
  At every Stop the hook records, from `last_assistant_message`, the sentences that ask the
  operator for a decision, approval, answer or action (question-mark sentences with a
  second-person or permission marker, explicit requests, pending-list markers; Portuguese
  and English) in a per-session ledger under `CLAUDE_PLUGIN_DATA/final-block-gate/`.
  `UserPromptSubmit` empties the ledger (a new turn); `PostToolUse` on the desktop
  next-step box tool (`mcp__ccd_turn__wrap_up`) records the box's question as a carried
  ask. At a stop with nothing in flight (`background_tasks` empty or absent) whose message
  does not restate an earlier ask of the same turn by token overlap, the hook returns
  `hookSpecificOutput.additionalContext` naming the dropped asks verbatim, once per ask,
  so the model restates each with its options and a recommendation or says it is
  resolved. It never returns `decision: block`, reads no transcript (which may lag at
  Stop), does not skip on `stop_hook_active` (each ask is advised once instead), and
  defers while background work is in flight so the ledger survives to the real final
  stop. Every path exits 0. Measured cause (2026-10-25; 30 sessions, 499 turns, every
  turn labeled): 36% of the asks first raised before the final block were absent from it,
  and the author of the 0.27.0 specification dropped the shape in its own closing
  messages the same day; prose does not hold at the sixth stop of a long turn.
  **On by default**; `SESSION_WORKFLOW_FINAL_BLOCK_GATE=0` opts out and `=observe`
  records the would-be advice without output, the paired null for an always-on mechanism;
  `python hooks/final_block_gate.py --health` prints per-session counts.
  `hooks/test_final_block_gate.py` covers the switch, recording, one-time advice,
  restatement, the box channel, background deferral, the missing-key case, the ledger
  reset, observe mode, the empty final message, non-asks (waits on subagents and CI) and
  the CLI. Out-of-sample caveat from the measurement's holdout: the lexical detector
  caught about half of the lost asks there, so the gate is a floor, not the ceiling;
  the model does the judging when it reads the advice.

## [0.27.0] - 2026-10-25

The `step-digest` output style becomes the final-block specification: the digest's fields
now carry every decision the reader owes, with its options and a recommendation, and one
question last. Minor bump: an installed copy that selected the style gets a different block
shape.

### Changed

- **step-digest: the digest is a final block the reader can act on alone.** The fields are
  Outcome, Decisions, Next and Ask. Decisions holds one line per decision, approval or action
  the reader must take: the question, the options for a decision, the recommendation with its
  reason or "no recommendation", and what happens if an approval or an action waits; every
  ask raised anywhere in the turn is repeated there in full, and the block never points to an
  earlier message. Outcome and Next stay within three sentences; Decisions has no cap on items;
  the block has no total word cap. Text between tool calls is named as narration, not a
  channel. A report the reader asked for is an artifact whose first screen holds Outcome and
  Decisions; in a host that draws a next-step box, the Ask also goes there. Measured cause
  (2026-10-25; 30 sessions, 499 turns, every turn labeled with a fixed rubric): in the 341
  turns that asked the operator for a decision, the final block stated the ask in 76% and gave
  its options and a recommendation in 43%; a third of the asks were first raised before the
  final block and 36% of those were absent from it; the loss rose from 2% with no agent stop in
  the turn to 35% with five or more. A fresh reader given only the final block passed 4 of 10
  sampled blocks as written and 7 of 10 after the specification was applied to the same turns.
  Acceptance: the same measurement re-run on the next 30 sessions at least two weeks after the
  style is enabled, with lost early asks at most 10% of early asks, the ask stated in at least
  90% and full context in at least 70% of request turns. `scripts/test_step_digest_text.py`
  pins the field order and the rules an edit could lose.

## [0.26.2] - 2026-10-24

### Fixed

- **`triage_audit.py open-rows` says what it did not read.** A triage doc whose table rows
  use other id prefixes (`SW26`, `E3`, ...) contributed nothing and the T-only count was
  printed as the whole open set. It now writes one stderr line per such doc with the number of
  non-T table rows it skipped; stdout and the exit code are unchanged, and those prefixes are
  still not read as rows (2026-10-19 triage: T309a).
- **A successorless `superseded` restatement no longer closes an open row.** In id-keyed mode
  (craft-collection, T67 on) a later statement whose status begins `superseded` and names no
  successor id leaves the earlier lineage's status alone; `superseded by T263a` still closes
  it (2026-10-19 triage: T309b).
- **feedback-triage no longer points at `keel-triage`.** keel 0.22.0 deleted it; the
  description and the trigger-set note now name the `reflection-triage` template, and a test
  keeps retired skill names out of shipped skills, trigger files and `AGENTS.md`
  (2026-10-19 triage: T309c).
- **review-panel names who persists raw output.** Under a Workflow the producing stage is the
  reviewer subagent, and the harness refuses report-file writes from subagents; the reference
  now has the orchestrator write each reviewer's returned output (2026-10-19 triage: T304a).

## [0.26.1] - 2026-10-24

### Fixed

- **The arming sweep no longer passes vacuously** (2026-10-19 triage: T307a).
  `anchor_inject.py --list-dormant` and `--list-stale` exit 2 with `no anchors directory at
  <path>` on stderr when the path is not a directory, as `--head-fit` already did, and print
  one stderr summary line (`no dormant anchors in <dir> (N closed, M open)`) when the
  directory exists and the list is empty. Stdout stays exactly the list. The hook paths still
  tolerate a missing directory.
- **A dormant anchor's pointer shows its newest step** (2026-10-19 triage: T305b).
  `anchor_cursor()` returns the cursor bullet with the highest `Step N` when the cursor has
  numbered bullets, instead of the first line, which is the oldest step in a chronological
  cursor. It feeds the stale pointer and `--list-dormant`.
- **`SKILL.md` states the cursor order and where the anchor lives** (2026-10-19 triage:
  T305a, T310a). The Cursor item says "newest first", as `references/anchor-spec.md` does and
  `--step` writes; protocol step 1 names `.claude/anchors/` under the directory the session
  started in, and the `anchor_inject.py` mentions carry their `scripts/` path. The body
  stays within its word budget (1225 to 1221).
- **The fold-candidate line no longer claims "none" for a cursor it could not read**
  (2026-10-19 triage: T301b). When the Cursor has bullets and none opens with `Step N`, the
  post-write warning says the Cursor has no `Step N` bullets to rank; the old line stays for
  a cursor with no bullets.

## [0.26.0] - 2026-10-08

The anchor's authority is limited to task position, new anchor features are frozen, three
maintenance skills and `/anchor` become manual-only, review-panel defaults to one reviewer,
and `corpus-review` is retired. Minor bump: what the model can invoke and what the review
skill does by default both change for an installed copy, and a skill is removed.

### Changed

- **The anchor has authority over task position only: the cursor.** Mission now records the
  owner's authorizations and mechanism instructions as dated, literal quotes with a stable
  id (a record of what the owner said and when, never a grant the anchor makes itself), and
  Invariants holds decisions about the task rather than inviolable rules. A rule that must
  never be broken belongs in a hook that enforces it. `SKILL.md`,
  `references/anchor-spec.md` and `commands/anchor.md` carry the same wording, and
  `references/failure-modes.md` gains a row for an undated or paraphrased authorization and
  one for a never-break rule kept only in the anchor. It displaces the "hard constraints"
  that Mission and the `/anchor` snapshot used to ask for. `test_anchor_authority.py` fails
  if a copy drops the rule.
- **New anchor features are frozen as of 0.26.0.** One sentence in `compaction-survival`'s
  body: fixes and documentation still land, and a new capability first needs evidence that
  the existing ones are used. The authority rule, the freeze and the `/anchor` wording below
  are paid for by shortening the "Automatic re-injection" bullet under "Explicit surfaces":
  ranking, the done-in-content de-rank, the 24h pointer and what a cut drops now live in
  `anchor-spec.md`'s injection section. The body goes from 1262 to 1225 words and its
  baseline from 1265 to 1225.
- **`feedback-triage`, `consolidate-knowledge`, `evaluate-skill` and `/anchor` are
  manual-only.** Each sets `disable-model-invocation: true`, as `refresh-stack` and
  `refresh-models` do: the owner runs them as slash commands. Their descriptions are
  unchanged. `compaction-survival` now says the owner runs `/anchor` (the wind-down
  `close --stale` sweep, the one-off backstop) and that the model closes an anchor by the
  step 7 rename; that displaces the wording that had the model run the command. The three
  skills leave `evals/config.json` `plugin_of_skill`, per the harness rule that a skill
  which cannot auto-activate is not measured on triggers; their trigger sets and tasks stay
  on disk. `evals/harness/holdout_check.py` now says a skill is not in `plugin_of_skill`
  and exits 2, where it used to raise a `KeyError` on `feedback-triage`'s held-out set.
  `scripts/test_manual_only_skills.py` checks the four flags and that no `plugin_of_skill`
  key names a manual-only skill.
- **review-panel defaults to one reviewer.** Level 1 is the default rung: one reviewer
  subagent that did not see the session, briefed to refute; Levels 2 and 3 are escalations
  for higher stakes, and the four-lens quartet becomes the Level 3 default. It displaces
  the "Default quartet" as the skill-wide default and the "quick gut-check" framing of
  Level 1. `references/running-a-panel.md` cites the evidence: arXiv:2603.12123 v2
  (2026-10-01) reports cross-context review not significantly ahead of a context-aware
  subagent reviewer (p = 0.057). The design and skill persona packs call the quartet the
  Level 3 quartet, and the correct-usage rubric in `evals/tasks/review-panel/rubric.json`
  grades the rung chosen by stakes (its `right-lenses` item becomes `right-rung`; the
  blind-to-one-another and side-by-side items apply only when more than one reviewer is
  convened), displacing a rubric that required several lenses. The description is
  unchanged, and `scripts/test_review_panel_text.py` pins its hand-off trigger and draft
  negative verbatim along with the body's default-rung sentence, and checks the persona
  packs and the rubric. The body goes from 1163 to 1183 words inside its 1187 baseline,
  which drops to 1183.

### Fixed

- **review-panel no longer says reasoning effort is settable only through the Workflow
  tool.** Claude Code 2.1.292 added an `effort` parameter to the Agent tool, so the body's
  "Effort is only settable on the Workflow path" is removed and `running-a-panel.md` says
  concurrent Agent calls can pass model and effort per lens; the Workflow path is kept for
  Level 3 and schema-forced output.

### Removed

- **`corpus-review` is retired.** The Workflow tool's fan-out (parallel agents with
  per-agent model and effort) covers what it orchestrated, and it had no recorded use. Gone
  with it: its word-budget entry, its trigger and holdout sets, the
  `evals/trigger/fixtures/corpus` fixture, and its `cwd_fixture_of_skill` and
  `plugin_of_skill` entries (the harness's cwd-fixture feature stays). The plugin
  description and keywords, both READMEs and `AGENTS.md` drop it; review-panel's boundary
  bullet points at the Workflow tool's fan-out instead, and `eval-harness.md` names the
  empty-cwd example generically.

## [0.25.1] - 2026-10-07

Patch bump from the 2026-10-07 read-only review: the anchor frontmatter fence is stated where
the CLI needs it, `--step` names the missing fence, the four evaluate-skill drivers answer
`--help`, and eleven changelog citations of private report names are replaced by their role.

### Fixed

- **`--step` says which frontmatter part is missing** (review P2). A file with no `---`
  line at line 1 now fails with "no `---` frontmatter block at line 1", and one whose block
  never closes with "no closing `---` line for the frontmatter block"; both used to say "no
  frontmatter block". Parsing is unchanged: `step:`, the `--head-fit` step warning and
  `parked:` still read only a block fenced by `---` lines, as `/anchor` writes it.
- **The fence is documented where it is needed** (review P2): `references/anchor-spec.md`
  (Frontmatter), `commands/anchor.md` (the snapshot's frontmatter line) and
  `references/cold-start.md` (the minimal contract) each state that the block opens on
  line 1 and closes with a `---` line.
- **`aggregate.py`, `grade_tasks.py`, `run_all.py` and `run_triggers.py` answer `--help`**
  (review P9). They read `evals/config.json` before looking at the arguments, so `--help`
  was a traceback wherever the config is not beside the script. Three print their module
  docstring and exit 0 before touching the config; `run_all.py` parses its arguments first,
  so argparse prints its own usage. Nothing else about how they are called changes.

### Changed

- **Eleven citations of private project report names in the entries below are replaced by
  their role** ("a private refactor session report", "a private project report"), as the
  earlier public-name-hygiene pass did for the others (review, privacy).

## [0.25.0] - 2026-10-07

Twenty-eight feedback rows from the 2026-10-06 craft-collection triage, across the
review-panel skill, the compaction-survival anchor hooks and CLI, the `/anchor` command and the
tool-feedback scripts. Minor bump: an installed copy gains capability (a PostToolUse hook, a
second SessionStart hook, the `--post-write` and `--step` CLI arms, new reference files and
routing rules), not only fixes.

### Added

- **`references/running-a-panel.md` consolidates mechanism and harness rules**
  (2026-10-06 craft-collection triage: T126b). The reference documents Workflow-tool
  routing for per-lens reasoning-effort control, the barrier and its deduplication rule,
  and the harness stage that persists raw output. Snapshot and capacity-dispatch routing
  stay in the SKILL.md body only.
- **Selection rule: findings sorted by severity, round-robin across lenses, then
  capped** (2026-10-06 craft-collection triage: T74a). Dropped finding ids and their
  source lens are logged.
- **Deduplication rule: barrier dedupes by (file, line ±5) or (file, first four title
  words) before verify** (2026-10-06 craft-collection triage: T74b). The barrier
  prevents pipelines from losing real findings to verifier errors.
- **`references/personas-skill.md`: a persona pack for reviewing a skill, plugin or
  prompt pack** (2026-10-06 craft-collection triage: T12b). Five lenses:
  trigger-surface auditor, token-budget minimalist, cold-install end user,
  eval-methodology expert and maintenance-cost skeptic. The SKILL.md persona table
  gains one row naming the file (24 words of headroom left under the 1187-word
  body budget, measured by `word_budget.py --report`).
- **`references/personas-design.md`: Coherence critic and Implementer with the
  repository open** (2026-10-06 craft-collection triage: T86k). The critic reads the
  artifact alone and hunts contradictions, table-versus-prose mismatches and
  "measured" claims with no evidence row. The implementer walks each proposed change
  against the shipped code and prefers a measurement on the target machine over
  inference from the repository. The pack header already allows use with or in place
  of the default quartet, so the SKILL.md table cell is unchanged.
- **compaction-survival failure-modes: two new rows** (2026-10-06 craft-collection
  triage: T120b, T121b). "Run moves or replaces its own project directory": the hook
  looks in a directory that no longer holds the anchor, and a move that carries the
  anchor along leaves two open copies; the row gives a four-step survivable sequence
  and notes that on Windows the session's start directory cannot be renamed while
  the session runs. "Subagent arms in the parent's anchors dir": a compaction of the
  parent injects the subagent's cursor as the parent's own; the remedy is that the
  subagent names its anchor path in its report back and the parent re-reads it by
  hand. The table goes from 13 to 15 data rows (counted with grep).
- **`anchor_inject.py`: a `parked: <waits on>` frontmatter field for a track that is
  waiting on purpose** (2026-10-06 craft-collection triage: T125a). A track parked on an
  outside answer appeared in the arm-time `--list-dormant` sweep as abandoned, and as the
  newest open file it could win selection over a live track at session start. A new pure helper
  `parked_reason(text)` reads the field from the HEAD frontmatter only, with the same
  frontmatter scan `is_anchor_shaped` uses; a `parked:` line in the body or the TAIL
  never parks a file; a value of `false`, `no`, `none` or `0` (any case) reads as not
  parked. Three places honour it: `--list-dormant` lists parked anchors after
  the dormant ones under a `parked:` heading line, with age, the wait and the cursor, at
  any age; `select_anchor` ranks a parked anchor below every live one and above a
  content-terminal one; and when a parked anchor is the primary the hook injects one
  short block (path, `parked: <waits on>`, how to un-park, how to close) in place of the
  HEAD or the stale pointer, with telemetry tier `parked`. Beside a live anchor, the
  live one is injected and the existing concurrent-tracks warning names the parked one
  with its wait. With no `parked:` field, output is unchanged: a golden test captured
  from the previous code pins `build_context`, `build_pointer` and `list_dormant`
  byte for byte. The suite goes from 61 to 70 test functions (counted with grep), each
  new one seen failing first.
- **`anchor-spec.md`: a short Frontmatter section** (2026-10-06 craft-collection triage:
  T125a). Names `format`, `task`, `step` and the new `parked`. The compaction-survival
  SKILL.md step 1 reads "close, adopt or park" instead of "close or adopt" (one word;
  1262 of 1265 body words, measured by `word_budget.py --report`).
- **`anchor_inject.py --step <anchor> "<text>"`: bump `step:` and add the cursor entry
  in one edit** (2026-10-06 craft-collection triage: T78b). The step boundary was two
  hand edits, the frontmatter counter and a new cursor bullet, and nothing kept the two
  in step. The arm sets `step:` to one past the larger of itself and the
  cursor's newest `Step N` (a missing field becomes 1, inserted after `format:`), puts
  `- Step N: <text>` first in the HEAD's cursor section, writes through a temp file in
  the same directory and `os.replace`, and keeps the file's line endings and every other
  byte. It prints one confirmation line plus the `head:` line from `--head-fit`. Exit 2,
  with the path named in the stderr message and the file untouched, for a missing file,
  empty or multi-line text, no frontmatter or no cursor section. It does not fold older
  entries. Tests cover a Windows path and a U+2192 arrow round-tripping byte-exactly, a
  cp1252 stdout, CRLF files, a byte-order mark, a missing field, a `Cursor` heading in the TAIL being
  ignored and a cursor with no bullets; the suite goes from 70 to 84 test functions
  (counted with grep), each new one seen failing first. `commands/anchor.md` and the
  Cursor section of `anchor-spec.md` name the arm.
- **`--head-fit` warns when `step:` is behind the cursor** (2026-10-06 craft-collection
  triage: T78c). `step:` feeds `/anchor`'s telemetry and confirmation line, so the field
  is mechanized rather than dropped. A new pure `newest_step(head)` reads the highest
  `Step N` among the cursor section's bullets; when it exceeds the frontmatter `step:`,
  the report adds `step: frontmatter says 3, cursor's newest is Step 5 - run --step or
  correct the field`. Nothing is printed when they agree, when the field is ahead, or
  when either side is absent. The SessionStart injection is unchanged.
- **PostToolUse hook: a write to an open anchor warns when its HEAD is over the budget or
  within 10% of it** (2026-10-06 craft-collection triage: T122a). The 8000-character
  injection budget was enforced only at the next injection, so an anchor could grow past it
  over a run and the cut (a dropped section, in the worst case a held-back cursor) showed
  up after the fact. A new `PostToolUse` entry in `hooks.json` (matcher
  `Write|Edit|MultiEdit`, timeout 10) runs `anchor_inject.py --post-write`. The arm reads the
  payload's `tool_input.file_path`, normalises backslashes, and exits at once unless the path
  is `*/.claude/anchors/*.md` and not `*.closed.md`. It measures the HEAD (above the tail
  marker) with the existing `split_head` and `fit_head`, stays silent below 7,200
  characters (90% of the budget), and above that prints a `PostToolUse` `additionalContext`
  block: the `--head-fit` lines (`head: N chars / budget 8000 chars`, `OVER by X` or
  `headroom Y`, the sections that would drop; `head_fit_report` now delegates to a new
  `head_fit_lines(text)` so the wording is shared) and the Cursor's older `Step N` bullets,
  ordered by N ascending, as entries to fold below `<!-- anchor:tail -->` (the highest N is
  never offered, and a bullet that does not open with `Step N` never is, since a Done / In
  progress / Next cursor ends with the next action; at most five, each clipped to 100
  characters). It shares the SessionStart gate: **on by
  default**, `SESSION_WORKFLOW_ANCHOR_HOOKS=0` opts out of both. Every path, including a
  forced internal exception, exits 0. The `hooks.json` description and the README Hooks
  list name the new hook. Measured on Windows 11 with a non-anchor payload, the median of 10
  runs of the hook command (`uv run --no-project -- python anchor_inject.py --post-write`)
  was 297 ms. Fourteen new tests feed the arm a synthetic payload through a subprocess: a
  head of 11,397 characters reports `OVER by 3397`, 7,743 warns and reports `headroom 257`,
  5,143 and a short HEAD over a 20,000-character TAIL are silent, 7,199 is silent and 7,200
  warns; closed, non-anchor and non-`.md` paths, malformed or empty stdin, a missing file and
  the opt-out all exit 0 with empty stdout; the module's suite goes from 102 to 116 test
  functions (counted with grep), each new one seen failing first.
- **The same hook makes `.claude/anchors/` ignore itself at write time** (2026-10-06
  craft-collection triage: T123a). The SessionStart half only runs when a session starts,
  so an anchor armed and written mid-session sat untracked in the repository until the next
  start. `--post-write` calls `ensure_gitignore` on the directory of any open anchor it was
  asked about, before the size check, so the file appears on the first write, including
  when the HEAD is small and the arm prints nothing. It stays create-only: a test pins an
  existing `.gitignore` byte-identical across a run, and no file is created for a missing
  anchor, a closed anchor or a path outside `.claude/anchors/`.
- **SessionStart hook on resume and compact: names a skill body in context that is older
  than the installed plugin** (2026-10-06 craft-collection triage: T70f). A skill body stays
  in the session's context after its plugin is updated, and a resumed or compacted session
  kept working from a copy a release or more old with nothing to say so. A second
  `SessionStart` entry in `hooks.json` (matcher `resume|compact`, timeout 10) runs
  `feedback_nudge.py --stale-bodies`, a new fail-open arm beside the Stop nudge. It streams
  the transcript and parses only the lines that carry `Base directory for this skill:`,
  taking a body from the two record shapes that serve one: the meta user record written at
  load and the `invoked_skills` attachment that serves bodies again (214 and 98 records in
  the 281 local transcripts read on 2026-10-07). The marker has to start the text, so the 2
  tool results there that only quoted it count for nothing. The last load per plugin and
  skill wins. A body served from `<root>/plugins/cache/<marketplace>/<plugin>/<version>/skills/<skill>`
  (either separator) is compared by numeric version with every version
  `<root>/plugins/installed_plugins.json` lists for exactly `<plugin>@<marketplace>`; when it
  is older than all of them, the hook adds one line per plugin naming the installed version,
  each stale skill with its version, and the fix: invoke the skill again, and if it still
  loads the old version, restart and resume from the anchor. The registry is the one beside
  the cache the body came from, not a fixed `~/.claude` path, so a relocated config
  directory pairs each cache with its own registry. Silent for a current or newer body, a
  version that does not parse, a body served from outside a cache (a `--plugin-dir`
  checkout, which also replaces an earlier cached load of the same skill), a plugin the
  registry does not list under that marketplace, a missing registry or transcript, malformed
  stdin, and the opt-out. **On by default**; `SESSION_WORKFLOW_STALE_BODY_CHECK=0` opts out.
  `plugin_version.py`'s helpers are imported inside the arm, so an import failure cannot
  reach the Stop nudge: a test runs a copy of the script with no `plugin_version.py` beside
  it and the nudge still fires. The transcript reader is deliberately local, as
  `anchor_inject.py`'s `start_cwd` is: the two session-workflow readers look for different
  records from different skill directories, and the third reader the triage named (T102a)
  is in humblepowers. Run over those 281 transcripts against the current registry, 48 hold
  cached skill bodies and 40 of them would warn, because their plugins have been updated
  since; resuming one of them is the case this check exists for. Measured on Windows 11
  with Python 3.14: a 51,020,768-byte synthetic transcript with four sparse loads took 14 ms
  in process and 148 ms as the hook command (medians of 10), against 165 ms for an empty
  transcript, so process start dominates; the largest local transcript, 96.1 MB, took 149 ms
  in process (median of 5). The
  module's suite goes from 22 to 34 test functions (counted with grep). Six were written
  first and five of them failed for the expected reason (the sixth, same-version silence,
  passed vacuously before the arm existed); each silent and failure path was then shown
  to fail its test under a mutation of the guard it covers (13 mutations).

### Changed

- **anchor_inject: a startup injection states the anchor's authority conditionally**
  (2026-10-06 craft-collection triage: T121a). The full-tier header told every session to
  re-read the anchor, continue from its cursor and treat it as the source of truth, which
  was over-certain for source=startup: a fresh process in the same directory can be a
  subprocess of another tool rather than the interrupted run, and it was handed the run's
  cursor as an order. On startup the header now reads "If this session is that run
  restarting, re-read it and continue from its cursor. If you were started for a different
  task (for example as a subprocess of another tool), ignore it and do not act on its
  cursor." `build_context` takes a `source` parameter that `main()` already computed;
  compact, resume, clear and a missing source keep the old header byte for byte (pinned by a
  golden-string test), and the 6h startup gate and the pointer tier are unchanged. Three new
  tests; the module's suite passes.
- **anchor_inject: on compact, resume and clear, the hook looks for the anchor where the
  session started before where it runs now** (2026-10-06 craft-collection triage: T120a).
  The hook read anchors only under the payload `cwd`, which is where the session is when the
  event fires, not where the run armed its anchor, so a session that had changed directory
  came back from a compaction with no anchor. Of 280 local transcripts that carry a cwd, 77
  record more than one working directory and 34 end in a different one from where they
  started. A new `start_cwd(transcript_path)` streams the transcript (utf-8 with replacement,
  one line at a time) and returns the `cwd` of the first record that has one; the records
  before it are metadata with no cwd (queue operations, titles), and in those 280 transcripts
  the first cwd sat on line 3 to 16. `resolve_anchors` searches `<start>/.claude/anchors`
  and the payload cwd; when only one holds an open anchor it is used. When both do, their
  primaries are compared with the rank `select_anchor` uses (not anchor-shaped, then
  content-terminal, then parked, then older than 24 hours) and the start directory wins
  every tie, so a stale, landed, parked or non-anchor file there cannot hide a live anchor
  in the current directory; the other directory's anchors are named in the warning line
  either way. When the two directories differ, the full, pointer and parked headers name
  both. Telemetry goes to the anchors directory used and records `anchor_dir` (`start` or
  `cwd`). startup, a missing or unreadable transcript and a transcript with no cwd keep the
  payload-cwd lookup unchanged, and the golden-string tests still pass. `start_cwd` took
  about 0.1 ms (median of 20) on synthetic transcripts of 5,000, 50,000 and 500,000 lines
  (4.8 MB to 475 MB) with the cwd on line 2. The reader stays local to this script: the
  stale-skill-body check (T70f) runs standalone from another skill directory and gets its
  own, and the third reader the triage named (T102a) is in humblepowers, so no shared module
  could serve all three. Seven new tests, five seen failing first; the two that pin the
  fallbacks fail under a mutation that reads the transcript on startup or lets a missing
  transcript raise. The suite goes from 87 to 94 test functions (counted with grep).
- **Step 5 fire-and-route prose: snapshot the artifact to an immutable path, point
  all lenses at it** (2026-10-06 craft-collection triage: T86i). The author keeps
  editing the working copy; reviewers read the snapshot taken at fire time.
- **Routing moved to installed capacity-dispatch policy** (2026-10-06
  craft-collection triage: T86l). Before firing, route each lens through
  humblepowers' choosing-models or equivalent, and pass model and effort explicitly
  per lens. Removed the passive "A capacity-dispatch policy, when installed, sets
  reviewer tier by stakes" clause; the action is now active and required when the
  policy is present. Cost remains a guard-rail, and the offer to drop a ladder level
  stands.
- **Prompt template: option premises as refutable claims, 'Claim refuted' in output,
  and fact-check before synthesis** (2026-10-06 craft-collection triage: T126a). When
  the brief lists options, state each option's premise as a claim reviewers may
  refute. The output schema gains a Claim refuted field. Synthesis re-checks each
  lens's load-bearing factual claims against the artifact before the matrix.
- **Prompt template adds 'Verification' field to output schema** (2026-10-06
  craft-collection triage: T75a). Each finding records how it was verified:
  executed, read-source, or recalled. Step 7 adds the rule: a technology-behaviour
  claim adopted from any reviewer needs an executed check or a source read; agreement
  among recalled claims is not evidence.
- **Prompt template: severity is a sort key, not a label** (2026-10-06
  craft-collection triage: T74d). Rank findings against each other, because inflated
  severities sort nothing.
- **Prompt template adds re-review mode with prior findings and stop rule** (2026-10-06
  craft-collection triage: T86j). When re-reviewing a revised artifact, each lens
  receives its prior findings inline and returns a per-finding status (addressed,
  partly, not addressed, or regressed) before attacking afresh. Stop when a round's
  verdicts meet the declared bar and no blocker survives refutation.
- **compaction-survival reference lines: a standalone cursor, a fuller decisions
  log, a fold rule and the `.gitignore` line** (2026-10-06 craft-collection triage:
  T91a, T76c, T24b, T86g). `anchor-spec.md` says the cursor is the one block
  guaranteed to survive a cut, so it names the next action, its inputs and where to
  look without relying on dropped history, and the decisions log also records what
  was rejected with the measurement that rejected it and what the run got wrong.
  The minimal contract in `cold-start.md` gains two bullets: fold each closed phase
  into the TAIL and measure with `anchor_inject.py --head-fit` (in hookless mode
  nothing else bounds the HEAD), and `.claude/anchors/` carries a `.gitignore`
  containing `*`, so a commit after an anchor update correctly reports nothing to
  commit. The compaction-survival SKILL.md body is unchanged by this row (1265 words at that
  point, at its budget).
- **compaction-survival protocol steps 1 and 2 reworded, word-neutral** (2026-10-06
  craft-collection triage: T121b, T78a). Step 1 drops the sentence about what
  `close --stale` cannot reach (the "Track abandoned mid-cursor" row already holds
  it) for a 13-word clause: a subagent anchors in its own work folder, never in
  `<cwd>/.claude/anchors/`. Step 2 now reads "update the cursor whenever durable
  state moves" (a commit, push, deploy step, background launch or write outside the
  repo) instead of "after each step or phase", because a step boundary is not the
  moment the state changes. `commands/anchor.md` takes the same wording in its
  Boundary paragraph. The frontmatter description is untouched. Body words: 1265 to
  1261 (`word_budget.py --report`).
- **anchor_inject: the SessionStart hook makes `.claude/anchors/` ignore itself when it finds
  open anchors** (2026-10-06 craft-collection triage: T123a). `/anchor` step 2 asked for a
  `.gitignore` holding exactly `*` in the anchors directory, but only the manual snapshot
  path ran it: a run armed through the protocol, with no `/anchor` call, left the anchors and
  the hook's own `log.ndjson` showing as untracked in the user's repository. The step now
  also lives in code the protocol path runs: `ensure_gitignore(anchors_dir)` creates the file
  with the content `*` when it is missing, before the telemetry append, so the log written by
  that same run is already ignored. It is create-only (opened in exclusive mode): an existing
  `.gitignore` is never read, rewritten or appended to, and any OSError is swallowed so a
  write failure cannot block the injection or the telemetry. Eight new tests, among them a
  temp-git-repo test (`git check-ignore` exits 0 for the anchor and for `log.ndjson`, and
  `git status --porcelain` lists nothing under `.claude`), byte-identity of an existing
  file, a `.gitignore` that is a directory (exit 0, injection and telemetry still emitted)
  and no file for an anchors directory with only closed anchors; the module's suite passes.
  The helper is a module-level function so a write-time arm can call it too.

### Fixed

- **`/anchor` listed the snapshot sections in the wrong order, with two missing**
  (2026-10-06 craft-collection triage: T34d). The command's snapshot step ran
  Mission, Plan pointer, Cursor, Invariants, Last-known-good, Resume steps ("all
  seven categories", a count that was also wrong) and asked for a 1-3 sentence
  Mission, while the injection spends its budget top-down in the order
  `anchor-spec.md` and the skill body give: Mission, Cursor, Resume steps,
  Invariants, Parallel tracks, In-flight work, Last-known-good, Plan pointer. A
  snapshot written to the old list put the plan pointer above the cursor and had
  no place for peer-track or background-task state. The step now lists all eight
  in the spec's order, states no count, and takes the spec's Mission rule (quote a
  mechanism instruction verbatim with a stable id). The same stale order in the
  by-hand recipe of `cold-start.md` is corrected too.
  `skills/compaction-survival/scripts/test_anchor_section_order.py` parses the section order from the spec,
  the skill body, the command and the cold-start recipe and fails if any differs
  (seen failing on the old command and recipe, passing on the new text).
- **compaction-survival SKILL.md stated a count of failure modes that was wrong**
  (2026-10-06 craft-collection triage: T120b). The Common failure modes line said
  "The seven recurring ones" while `references/failure-modes.md` held 13 data rows
  (and 15 after this release). The line now states no count, so it cannot drift.
- **`plugin_version.py --tree` could not resolve a single-plugin repository**
  (2026-10-06 craft-collection triage: T127a). `tree_version` read only
  `plugins/<name>/.claude-plugin/plugin.json`, so a repository holding one plugin at its
  root (`.claude-plugin/plugin.json`) always failed, and the error told the author to point
  `--tree` at the repository root, which was already where it pointed. `tree_version` now
  tries the marketplace layout first and falls back to the root manifest, accepted only
  when its `name` equals the plugin (a root manifest for another plugin returns None
  rather than that plugin's version). The error names both paths it tried and keeps exit 1
  and ASCII. `test_plugin_version.py` gains 4 test functions (16 to 20): the root
  fallback, the name mismatch, marketplace precedence, and the two-path error text; the
  fallback test failed on the old resolver, and the registered red-proof test passes
  unchanged.

## [0.24.4] - 2026-10-06

One owner-approved row from the 2026-09-26 craft-collection triage: a correction
to the open-row reader shipped in 0.24.3. Patch bump.

### Fixed

- **`feedback-triage`'s `triage_audit.py open-rows` counted a row once per
  wording from T67 on.** 0.24.3 keyed every row by (id, description) because ids
  were re-minted per triage doc before T67. From T67 on the numbering is shared,
  so a row stated twice in one doc, or restated by a later doc under shorter text
  with a closed status, read as two rows and the older, open wording never left
  the open set. In the craft-collection namespace a row at or past T67 is now
  keyed by its id alone and the newest statement wins; below T67, and in every
  other tool's feedback folder, the (id, description) keying is unchanged, since
  those folders re-mint ids per doc and an id past 66 there is not evidence of
  uniqueness. The cut is a table in the script (`_UNIQUE_IDS_FROM`), keyed by the
  folder's name, so another tool whose ids become shared adds one entry. Measured
  on the maintainer's craft-collection folder: 426 open rows before, 424 after
  (two post-T67 rows that were closed under a reworded restatement); the other
  folders' counts are unchanged. Most of the remaining inflation is below T67,
  where a reworded carry cannot be told from a reused id without a reading.

## [0.24.3] - 2026-09-19

Two owner-approved rows from the 2026-09-19 craft-collection triage: an open-row
reader correction, and a trigger-surface fix for the panel that handling a
finished hand-off had been quietly excluding.

### Fixed

- **`feedback-triage`'s `triage_audit.py open-rows` keyed a row by its bare id,
  so an id reused by an unrelated triage doc masked an earlier doc's still-open
  row.** Before ids became globally unique (T67), each triage pass re-minted its
  own local `T1a`, `T2a`, ... A row is now tracked per (id, description): the
  same id with the same description is one row and its newest status still
  wins, but the same id under different description text is read as a distinct
  row, set by whichever doc most recently stated it. `open-rows` now surfaces
  both of two historical `T1a` rows a reconciliation read found genuinely open
  and hidden behind a later, unrelated doc's `T1a`.
- **`review-panel`'s description excluded the one case that cost the most in the
  2026-09-19 triage: handing a finished, self-authored assessment to someone who
  will act on it.** The negative clause "a first-pass review of something just
  created" read literally over a finished artifact about to be delivered, not
  only a draft still being worked. The description now names the hand-off case
  as a positive trigger and narrows the negative clause to a draft still being
  worked.

## [0.24.2] - 2026-09-19

Three reporting fixes: `anchor_inject.py --head-fit` names the cursor it used to
deny and labels its figure in the unit the budget is spent in, and
`build_feedback_index.py` credits a stem a triage doc abbreviates with an
ellipsis. Patch bump. (Two 2026-09-17 feedback reports, and a real triage doc in
another tool's feedback folder whose 21 inputs read as untriaged for three
months.)

### Fixed

- **`--head-fit` said "this HEAD names no cursor" on every head that fits.**
  `fit_head` returns early on a head within budget with nothing reserved, and the
  report read that empty reservation as "no cursor section" — a false statement
  about the anchor on the common case, which sent an author into the hook's
  source to check a heading that was fine. The report now finds the cursor in the
  head itself: `cursor: <name> (no reservation needed - the head fits)`, or `(not
  reserved - no other section to drop)` for a head that is one cursor section
  over budget. "No cursor" is printed only when the head has none.
- **`--head-fit` labelled characters as bytes.** The budget is spent as `len()`
  over a string, so the figure is characters; on a non-ASCII anchor the two
  differ, and near the budget the difference decides whether the author trims.
  The report now reads `head: N chars / budget 8000 chars`, and the skill body,
  `references/anchor-spec.md` and the `/anchor` command say characters too.
- **An abbreviated stem in a triage doc now counts when it names one report.**
  A backticked stem with an explicit `…` at one end — `…c2-authoring` (date
  elided) or `2026-09-05-hand-rolled…` (tail elided) — covers the one report it
  resolves to. An elided date that several stems end in resolves to the stem whose
  slug after the date is exactly the fragment (`…c3-execution` names
  `<date>-c3-execution`, not `<date>-compute-c3-execution`). One that still names
  several reports credits none and gets an `- ambiguous:` line under its triage
  doc in `## Triage coverage`, naming the candidates. Unmarked fragments are still
  not reconstructed, and `triage_audit.py coverage` audits an abbreviation-closed
  report's findings like any other. Measured on a copy of one tool's feedback
  folder with its newest triage doc removed (the state a 2026-09-17 report
  measured): Untriaged 37 before, 1 after; the one left is a report no June pass
  saw. On the full copy, and on copies of every other registered folder,
  Untriaged is unchanged.

## [0.24.1] - 2026-09-19

`build_feedback_index.py`'s coverage parser missed two Inputs shapes real triage docs
use, so reports named only there kept resurfacing as Untriaged. Patch bump, no other
behavior change.

### Fixed

- **`build_feedback_index.py` coverage parsing** — a `## Inputs (N reports)` heading
  (a parenthetical count after the heading word) already matched the existing
  `## Inputs` detection incidentally, but had no regression test pinning it; a
  standalone `- **Inputs:** …` metadata bullet (alongside sibling `- **Date:**` /
  `- **Purpose:**` bullets, with no `## Inputs` heading at all) did not, and its
  reports stayed Untriaged. `_coverage_text` now also recognizes the labeled bullet
  and its indented continuation lines as a coverage source.

## [0.24.0] - 2026-09-13

The injection stops losing the one section it exists to carry, and a version
attribution stops naming one copy out of several. Minor bump: the anchor hook
changes what survives a cut, two scripts gain output an installed copy will see,
and `anchor_inject.py` gains a CLI arm. (2026-09-13 consolidating triage:
clusters T67 and T70, plus the T84b consolidation they ride on.)

### Added

- **`anchor_inject.py --head-fit <anchor>`** — the fit the hook computes on
  every injection, as a command: head bytes against the budget, the cursor
  section it would reserve, and the sections that would drop at the current
  size. The author had no way to ask for this, so a byte counter was
  hand-written three times in one session and a head still went out 118 bytes
  over budget. It reports and exits 0 (2 only when pointed at no file), like the
  two sweep arms beside it. Named from protocol step 5 and from `/anchor` step 4.
- **`compaction-survival/references/anchor-spec.md`** — the per-section prose of
  the anchor spec, moved out of the body. The body keeps the section list,
  because the order *is* the survival order and a reader has to see it whole.

### Changed

- **The anchor injection reserves the cursor before spending the rest of the
  budget.** `fit_head` budgeted in pure document order, so a HEAD whose Cursor
  sat below a standing-directives block lost the cursor to a cut — recorded on
  four separate nights *after* 0.23.0 shipped both the survival-order rule and
  section-aware truncation with a drop manifest. Naming a section in a manifest
  does not return it to the reader. The cursor is now taken off the top of the
  budget and re-inserted in its own document position, so the reserve changes
  what survives and not where it appears; a cursor that alone overruns is kept
  and cut rather than dropped. Document order remains the drop order for
  everything else. `fit_head` returns a named tuple carrying the reserved
  section's name, and the drop line says the reserve happened rather than
  reading identically either way.
- **A file in `anchors/` is ranked by shape before recency.** One with no
  `format: anchor/...` line and no cursor section is de-ranked below every real
  anchor and named as "not an anchor" in the warning, after a 79 KB design
  document was selected as the anchor and spent the whole budget. It is never
  refused outright: zero useful bytes on the recovery path is the protocol's
  cardinal failure, so a lone stray still injects, with a caution line.
- **`plugin_version.py` names every installed copy, not just the registered
  one.** Nine reports record two to four versions of one plugin in one cache
  directory with the oldest serving — one of them ran four unsupervised hours on
  doctrine two releases old. The install path's last segment is the version, so
  its parent holds every copy: `field_line` now renders "N copies installed
  there (...)" into the pasted attribution. It reports nothing when the last
  segment is not the version, because a `--plugin-dir` checkout's parent holds
  sibling plugins and calling those versions would be a confident wrong answer.
- **`scan_toolkit.py` carries the same fact as an ordinary caveat**, beside
  installed-versus-source and stale-checkout. The inventory is read at session
  start; the on-demand `--check-serving` is not.
- **The Cursor bullet owns its own accumulation rule** — the newest two steps,
  older ones folded into the TAIL at each boundary. It displaces protocol step
  5's parenthetical naming the cursor's own done-list, which it absorbs; step 5
  gains the `--head-fit` measurement in its place. Body 1446 → 1265 words, with
  the baseline ratcheted down to match.

## [0.23.2] - 2026-09-05

### Changed

- **`journaling-sessions`: the store-binding example journals into sealore.** The
  worked example walked a reader through "journaling into mantis", with
  `mantis_engineering` as the bound area. The memory project is sealore; mantis is
  not. The example now binds to sealore with an area from sealore's own vocabulary,
  and the envelope schema's second `area` example follows. The skill stays
  store-agnostic: only the illustration changed, and the generic default output is
  byte-for-byte what it was.

## [0.23.1] - 2026-08-29

The two fixes that shipped the evening of the 0.23.0 release under an unchanged
version. Claude Code only re-pulls a plugin when `plugin.json`'s version
changes, so until this cut no installed copy could receive either one.

### Fixed

- **`feedback-triage`: `open-rows` sees qualified statuses.** The status
  pattern accepted only bare words, so `watch - pending a second measurement` —
  the exact shape the 0.22.0 watch rule asks a single-wave row to carry — was
  dropped from the open set instead of reported. The status cell now takes
  anything but a pipe, and the qualification rides through to the reader.
  (`triage_audit.py`; `test_a_qualified_status_is_still_an_open_row` was
  watched to fail against the old pattern.)
- **`compaction-survival`: the sweep arms force UTF-8 before printing anchor
  content.** `--list-stale` and `--list-dormant` exit before `main()`'s
  encoding force runs, so an arrow in a cursor killed `--list-dormant` with a
  traceback on a cp1252 console. The reconfigure is a named helper called from
  both entry points. (`anchor_inject.py`;
  `test_sweeps_survive_a_cp1252_stdout` covers both arms.)

## [0.23.0] - 2026-08-28

Doctrine that a mechanism enforces stopped being stated only in prose. The
anchor's injection order, the triage loop's three preconditions, a panel's
blindness and a fork's recipient were each a rule a reader was asked to keep,
and each failed in the field while the rule sat right there. (2026-08-28
session-workflow-local triage: clusters T58 through T66, plus rows T54b and
T41g, and two promoted 2026-07-22 and never built.)

### Added

- **`compaction-survival`: section-aware injection.** The re-injection hook
  spent its 8K budget with a byte slice, so what a cut took was decided by where
  the bytes ran out — in one production compaction, inside "Resume steps", the
  section a cold start reads first. The budget is now spent top-down on whole
  sections and the dropped ones are named, so document order is the drop order.
  The byte cut survives as the floor for an anchor with no headings and for a
  first section that alone overruns; injecting nothing is worse than a cut, and
  the two signals stay distinct.
- **`compaction-survival`: `--list-dormant`.** Still-active anchors nobody has
  touched in days, with the cursor each still asserts. `--list-stale` provably
  cannot reach them: it keys on content that reads as done, and a track
  abandoned mid-cursor never says so. Read it when arming, which is the one
  moment a human is reliably present.
- **`feedback-triage/scripts/triage_audit.py`** — two readings a pass performed
  from memory. `coverage` fails when a report named under `## Inputs` has a
  finding the doc never names (naming a report there closes it, so an
  un-dispositioned finding leaves the loop by omission — two consecutive passes
  shipped that defect and both were caught by luck); `--emit` prints the
  checklist so the claim is read rather than retyped. `open-rows` lists every row
  a prior doc left `proposed`/`watch` with the doc that set it — 158 over the
  live corpus, the true size of a backlog nobody could enumerate.
- **`toolkit-awareness/references/environment-traps.md`** — the note promoted
  2026-07-22 and never built, at the Glob trap's fourth-plus recurrence, now with
  this window's additions: background-vs-interactive `PATH` resolution (the
  signature is *untouched files going red too*), non-ASCII through a heredoc, and
  a shell `cwd` that is not preserved between calls. What unites them is that
  each returns a plausible answer rather than an error.
- **`scripts/check_gate_claims.py`** (repo tooling, no plugin surface) — reads
  each hook's polarity from its own guard and fails prose that contradicts it.

### Changed

- **The anchor spec's order is its survival order (T58a).** Reordered to Mission,
  Cursor, Resume steps, Invariants, Parallel tracks, In-flight work,
  Last-known-good, Plan pointer, with the rule that a section's position is its
  priority. Worth naming: 0.22.0 put verbatim user orders into Mission, which is
  first and never dropped, so that change pushed the tail closer to the cliff.
  This is what pays for it.
- **The re-injection hook is documented as shipping on (T58c).** The body and
  `cold-start.md` both said "off by default" for a full release after 0.21.0
  shipped it on, while the manifest, the script, the tests, the README and the
  CHANGELOG said otherwise. A reader who believes a mechanism is inert does not
  reason about what it does. `check_gate_claims.py` is what stops it recurring.
- **Anchor rows from the field:** a reversal of a standing rule names what it
  supersedes (T54b); `Last-known-good` covers branches, PRs and tags (T58d);
  resume steps use absolute paths (T63a — one artefact was written into the wrong
  repository by a relative command that succeeded in the wrong place); a
  conditional **Parallel tracks** slot (T62a); the fold rule covers the cursor's
  own done-list, not only a closed phase's spec; closing is on the deliverable,
  not the session, so a session that carries on arms the next anchor in the same
  breath (T60a). The stale pointer carries the cursor it still asserts (T60c).
- **`feedback-triage` step 2 confirms its checkout is current (T66a).** The
  reports come from the installed artifact and the grounding from the checkout;
  nothing made those meet. Three passes in one month ran against trees 4, 29 and
  2 commits behind. `plugin_version.py --tree` now prints a currency line beside
  the version.
- **`plugin_version.py --tree` fails loudly on a path it cannot resolve.** It
  returned `None`, which renders identically to "the tree agrees" — a failure to
  attribute reading as a clean bill of health, in the one script written not to
  do that, over a real release skew.
- **Step 5 states two limits on grounding.** The reinforcement bar governs
  proposed changes; a shipped statement grounding proves false is corrected on
  sight. And source cannot answer "was this already decided?" — a decline for
  want of a home checks the open-row set first, because an unbuilt promoted row
  is a pending home, not a missing one. A pass declined three findings that way.
- **The feedback nudge names only registered targets (T65a).** It matched every
  `Skill` call and rendered the list as "plugin tools", so a personal skill in no
  registry was reported as one. The registry was already loaded and was never
  consulted for the names. Fails open when no repo resolves.
- **The index reports identity, not only counts (T23b).** A rename passed as
  `+0` while a stem was rewritten; a simultaneous arrival and departure read as
  nothing happening.
- **`tool-feedback` mechanics: equal versions license reporting, not editing
  (T64a).** The two copies can differ in bytes at the same version — line
  wrapping, observed — and a literal-match patch then fails in a way that reads
  as a charset fault.
- **`review-panel`: blindness is a filesystem boundary (T59a).** A reviewer with
  file tools is blind only to what it cannot open, so the brief enumerates
  out-of-bounds paths by name, version-control history included. The template
  carries the slot. And step 6 marks its addressee (T59b): when the panel is a
  script, persistence is a stage in the harness, not a step for the operator —
  read as the latter, one script persisted nothing.
- **`context-handoff`: an autonomous executor is a recipient class (T61a/T61b).**
  Fork mode's opening sentence promised "the user will direct next steps", which
  is exactly wrong for a session told to run unattended. The variant replaces it
  with a grant and a stop condition and adds `## Acceptance criteria` and
  `## Stop conditions`, with the wording that worked, so the next author does not
  reinvent it — as three have.
- **`test_red_proofs.py` states what a registry costs (T41g).** It cannot tell a
  true entry from a plausible one; an entry is reviewed as evidence, not
  configuration.

### What paid for the new prose

Every body is a ratchet. `compaction-survival` (1345 -> 1446): the Boundaries
section, which restated the description's negative space three times over; the
"Finding the anchor again" section, folded into Resume steps; Mission's forward
reference to a gate in another tool that does not exist yet — and six new
`references/failure-modes.md` entries carrying the reasons, so the body carries
the rules. `feedback-triage` (1679 -> 1782): the Anti-patterns explanations,
which each restated a rule stated above; the "Relationship to neighbors" section;
and the evidence for steps 2 and 5, moved to `references/mechanics.md`.
`review-panel` (1129 -> 1187): two of the three restatements of brief neutrality,
and the "not a quick factual check" bullet the description already carries.
`context-handoff` (1854 -> 1893): the Fork worked example, which restated the
template above it with domain filler, and the Task-tool section's restatement of
its own description.

## [0.22.0] - 2026-08-28

Three load-bearing facts stopped being things a session remembers. A report's
version field, the user's own words, and a triage doc's coverage claim were each
governed by prose telling the author to be careful, and each failed in the field
while the prose sat right there. (2026-08-28 cross-cutting triage: T53a/T53b,
T54a, T46b, plus the loop-governance findings from that pass's own close-out report.)

### Added

- **`tool-feedback/scripts/plugin_version.py`** — emits the whole
  `Tool/version` line from `installed_plugins.json`: the version, and the
  resolved install path whose last segment *is* that version. The number and its
  evidence are one token, so a line that was pasted was read. A
  cache-vs-checkout skew is rendered into the line rather than left for the
  author to notice and narrate, and an unresolvable plugin exits 1 — a failure
  to attribute is not a clean bill of health. Stdlib only.
- **`compaction-survival/references/failure-modes.md`** — the failure-mode
  table, moved out of the body it was crowding, plus a seventh entry for the one
  this release addresses. The body keeps a one-line pointer.

### Changed

- **The `Tool/version` field carries its own provenance (T53a).** The skill said
  "never guess" three times — in the step, in the template placeholder, and in
  the self-check — and a report still attributed its evidence to
  `engineering-discipline 0.1.3 (installed cache, plugin.json)` on a day when the
  cache had held only `0.5.0` for eleven days and two sibling reports read it
  correctly. A real historical version is exactly the shape that survives a
  self-check, so a fourth sentence was not the fix. The step now names the script
  and says paste its output; the template field is
  `<version> (<install path, or the manifest file read>)`; the self-check asks a
  checkable question — "the version field names the copy it was read from" —
  instead of asserting an unobservable one about memory. Two of the three "never
  guess" statements are gone, and the cache-skew bullet lost the sentence asking
  the author to flag skew by hand, which the script now renders.
- **The anchor's Mission slot takes the user's words, not a summary of them
  (T54a).** Mission read "the goal in a sentence or two, and the hard
  constraints" — an instruction to paraphrase — and the skill's only verbatim
  rule pointed outward, at questions the session will ask. A user instruction
  that fixed a *mechanism* therefore survived compaction as a summary, a later
  substitution read as a design choice, and four blind pre-mortems audited the
  spec against the code because the order existed nowhere a reviewer could read.
  Mission now carries any instruction constraining mechanism rather than
  outcome, quoted, with a stable id. Paid for by moving the failure-mode table to
  `references/`: body 1407 -> 1345, ceiling ratcheted to the measured count.
- **`feedback-triage`: `## Inputs` lists what the pass CLOSES.** The section
  doubles as the input list and as the coverage claim, and the two separate the
  moment a pass forwards or partly handles a report — the index builder credits
  every stem named anywhere in it, prose included. Observed in the pass that
  produced this release: a scope note explaining why two reports were out of
  scope named them inside `## Inputs`, both were credited as covered, and both
  left `### Untriaged`. The step-7 rebuild caught it, which is the check working;
  the contract is now stated where the ambiguity bites.
- **A single-wave promotion says what replication it waits for (T46b).** Folded
  into the existing `watch` definition rather than added as a status: a row whose
  sole evidence is one measured wave names the replication it is pending and
  parks there. The worked case — a plausible, evidenced, single-wave finding that
  was withdrawn by its own pre-registered replication rule — lives in
  experiment-rigor's `references/two-guards.md`, so the loop side does not restate
  it. Displaces step 5's parenthetical gloss on `watch`, which the status
  vocabulary already defines.
- **`feedback-triage` gains a fourth disposition, `FORWARD`.** Route-out crosses
  tools; forward crosses passes over the same tool. A forwarded finding is not
  closed. `references/mechanics.md` carries the multi-pass shape: the last pass
  of a round owes the consolidated backlog, and an earlier partial pass
  reconciles only the rows it touches.
- Ceilings ratcheted to measured counts: feedback-triage 1677 -> 1679 (T46b, displaced),
  tool-feedback 1188 -> 1187, compaction-survival 1409 -> 1345. Slack in a
  ceiling buys a future append that never has to name what it displaces.

### What paid for the new prose

Every body is a ratchet, so all four changes displaced. `feedback-triage`: the
H1-detection aside (already in `references/mechanics.md`), the duplicate
statement of the 1-report-delta rule, the closing aphorism that restated the
sentence above it, the neighbour analogy, and one anti-pattern's back-reference
to the step two lines up. `tool-feedback`: two of the three "never guess"
statements and the hand-flag-the-skew sentence. `compaction-survival`: the
failure-mode table.

## [0.21.0] - 2026-08-11

Backlog wave 1. Four hooks became two, both on by default, and the feedback index
stopped being able to quietly downgrade itself.

### Changed

- **The control-anchor re-injection hook ships ON**
  (`SESSION_WORKFLOW_ANCHOR_HOOKS=0` opts out). It shipped inert behind an unset
  variable, which meant the mechanism carrying this plugin's strongest claim had
  never run anywhere while the claim rested on it. The no-anchor path already
  returned zero with no output. (CRAF-B02)
- **The feedback-debt Stop nudge ships ON** (`SESSION_WORKFLOW_FEEDBACK_NUDGE=0`
  opts out) and is re-founded on the session transcript. What makes defaulting a
  Stop-blocking hook on defensible is a binding check: it stays silent unless a
  feedback-targets file resolves (`$FEEDBACK_TARGETS_FILE`, else
  `~/.claude/feedback-targets.toml`), so an install with no registered tools
  never sees it. (CRAF-B02, CRAF-B46)
- **`exercise_ledger.py` is now `feedback_nudge.py`.** The ledger was a second
  write path for facts the transcript already carried; the nudge reads the
  transcript directly in one pass (human turns and plugin tools together),
  verified against six live transcripts for the record shape it parses.
- **The feedback index refuses to downgrade itself.** It stamped a builder
  version and never read one, so an older cached copy silently overwrote a newer
  index — the hazard its own docstring documented. A newer stamp now refuses the
  write (exit 3, both versions and the path in the message); `--force` is the
  deliberate rollback. Every write prints the report and finding delta, so a
  structural loss is visible even when versions match. (CRAF-B07 / T40a, T40b)
- **The index digest carries its consumer's fields.** Severity, the phase a miss
  names, and the `extends` referent are fields in fixed positions rather than
  prose — stripping the severity tag and burying the referent cost one `extends`
  delta four full report reads. Verified over a real 209-report corpus: 1082
  findings before and after, 504 severity / 150 phase / 140 extends fields
  extracted. (CRAF-B07 / T40c)
- **`tool-feedback` resolves its registry from a file.**
  `$FEEDBACK_TARGETS_FILE` → `~/.claude/feedback-targets.toml` → an in-context
  table → ask once. It bound to "a table in loaded context" while the registry
  had already moved to a file at a known path, so it would ask for a table
  already on disk. (CRAF-B13)

### Removed

- **The toolkit-inventory SessionStart inject** and the fingerprint-cache layer
  that existed only to make it affordable (~120 lines of script, ~180 of test,
  plus two stdin helpers). The harness already places skill names and
  descriptions in the system prompt in progressive-disclosure shape. The
  serving-snapshot diff survives as the on-demand
  `scan_toolkit.py --check-serving <transcript>`. (CRAF-B45)
- **The skill-exercise ledger hook** and its record path (`PostToolUse`,
  `SESSION_WORKFLOW_EXERCISE_LEDGER`). One fewer hook, one fewer write path.
  (CRAF-B46)
- **The two plugin-local trigger datasets** under `evals/`. Invalid against the
  shipped runner's schema, read by nothing, and thinner than the
  `evals/trigger/` sets they shadowed. (CRAF-B49)

## [0.20.0] - 2026-07-24

Triage 2026-07-23 row T2a (Inputs coverage contract), reconciled against what
the parser actually does: `extract_inputs_coverage` was verified ALREADY
tolerant of any format carrying full stems (bullets, numbering, prose,
backticks — token-boundary match anywhere in the Inputs/Addendum sections).
The 2026-07-22 zero-coverage emit failed on stem FRAGMENTATION (a
date-grouped prose list factored the date prefix out, so no full stem
appeared), which no parser can safely reconstruct.

### Changed

- **feedback-triage SKILL.md:** the template's Inputs slot states the real
  contract (full stems, one per line; a factored-out date prefix reads as
  zero coverage), and step 7 closes with the mechanical self-check — re-run
  the index builder and read `### Untriaged`; just-triaged stems still listed
  means the Inputs did not parse. Fix before ending the pass.
- **test_build_feedback_index.py:** regression test pinning the failure class
  boundary — fragmented stems yield zero coverage, full stems parse from any
  surrounding format.

## [0.19.0] - 2026-07-23

Backlog P1-5 (triage T22a): anchor lifecycle hardening in `anchor_inject.py`.
A contract change, deliberate: a stale anchor is no longer injected in full.

### Changed

- **Age-gated injection tiers.** An anchor updated within 24h injects its full
  HEAD as before. Older, it degrades to a POINTER: path + title (first heading
  after frontmatter) + age + a confirm-to-expand line + the exact
  `mv <name> <stem>.closed.md` close command. A dead track now costs a
  paragraph per session start instead of up to 8K chars, and is still never
  silently dropped. The concurrent-tracks warning (other open anchors, rename
  commands for terminal-but-unrenamed ones) rides both tiers. Telemetry gains
  `tier: full|pointer`.
- **Matcher widened to `compact|resume|clear|startup`.** `/clear` wipes
  context in a continuing session — an explicit reset signal, same treatment
  as compact/resume. `startup` (fresh process) is the crash-restart path and
  gets a recency gate: inject only when the anchor was updated within 6h
  (`STARTUP_RECENT_S`), so an ordinary new session in a cwd with an old
  anchor stays untaxed. Mirrored in the cold-start recipe
  (`references/cold-start.md`). Accepted cost, named: when the gate env is on,
  the hook subprocess now spawns on every session start (the matcher cannot
  see mtimes) — only its OUTPUT is gated.

Test contract updated in kind: the old "stale -> full body + warning" case is
replaced by pointer-tier assertions (body withheld, close command present,
bounded size), plus startup-window, clear-source, boundary (23h), and
telemetry-tier cases.

## [0.18.0] - 2026-07-23

Backlog P1-4: mechanize the standing tool-feedback default. Both hooks ship
wired but inert (house rule); enabling is two env vars.

### Added

- **Skill-exercise ledger (async PostToolUse, gate
  `SESSION_WORKFLOW_EXERCISE_LEDGER=1`).** Matcher `^Skill$|^mcp__plugin_.*`;
  appends `{ts, tool, skill, prompt_id}` per invocation to
  `<CLAUDE_PLUGIN_DATA>/exercise-ledger/<session_id>.jsonl`
  (`SESSION_WORKFLOW_LEDGER_DIR` overrides; tempdir fallback). This is the
  substrate for real-session activation telemetry — the observational
  replacement for spent trigger holdouts — and the evidence base the Stop
  nudge reads. Registered `async: true`: a headless probe (2.1.218) verified
  async hooks still receive the full stdin payload, so the append costs the
  turn nothing.
- **Feedback-debt Stop nudge (gate `SESSION_WORKFLOW_FEEDBACK_NUDGE=1`).**
  At Stop, when the ledger shows plugin tools were exercised, no
  `tool-feedback` invocation is on record, and the transcript counts at least
  `SESSION_WORKFLOW_NUDGE_MIN_TURNS` (default 8) real user turns, it emits one
  `decision:"block"` whose reason asks the model to apply the tool-feedback
  skill — or finish if nothing is worth recording. "Real user turns" is
  literal: `type=="user"` transcript records count only when they carry human
  text — tool results (the majority of user-typed records: 64 of 71 in the
  reviewed real transcript, all textless) and synthetic
  `[SYSTEM NOTIFICATION`/`<task-notification>` completions are excluded, a
  defect the adversarial review caught before ship (the gate would otherwise
  have been ~10x too loose and effectively inert). `stop_hook_active` exits
  early (probe-verified loop guard); a marker file caps the nudge at once per
  session; the block prints before the marker persists so a delivery failure
  never burns the slot (regression-tested by forcing the print to fail).
  Known imprecision, accepted and documented: a report written without
  invoking the skill is not detected.

Both paths: stdlib-only, ASCII-only runtime output, every failure exits 0.
Test sibling `test_exercise_ledger.py` covers gates, matcher mirror, hostile
session ids, marker semantics, debt clearing, synthetic-turn exclusion, and
garbage stdin.

## [0.17.0] - 2026-07-23

`toolkit-awareness` / `scan_toolkit.py` gains three related staleness defenses,
all in the SessionStart path. Minor bump: the scan script gained capability, no
skill `description` changed (no holdout implications).

### Added

- **Skill-list skew, beside the version check.** `_merge_skew` compares installed
  vs source *versions*, which sees nothing when an install carries no `plugin.json`
  at all — yet whole skills can still be missing locally. A new `_skill_list_skew`
  diffs the skill *directory* names (subdirs holding a `SKILL.md`) between each
  plugin's marketplace source and its installPath, and emits one caveat per lagging
  plugin: `installed copy lags repo: <plugin> missing skills: a, b -- consider
  claude plugin update <plugin>`. Missing-in-installed only (an extra local skill is
  not the footgun); an unresolvable source is compared against nothing — absence of
  evidence is not skew. Reuses the source-dir resolution the version check uses
  (factored into `_source_plugin_dir`).
- **Serving-snapshot check (frozen-snapshot detector).** The desktop app can serve
  a plugin hooks snapshot frozen weeks behind the installed cache while every disk
  layer reads "current"; the only observable is the session transcript's recorded
  hook-command strings differing from the installed `hooks.json`. On `--session-start`
  the scan reads the hook envelope from stdin (fail-open: non-tty only, any error
  skips), parses `transcript_path` as NDJSON, collects each `attachment.command`
  containing `${CLAUDE_PLUGIN_ROOT}` (settings-level hooks vary legitimately and are
  excluded), and diffs them against the joined `command + args` form every installed
  plugin `hooks.json` declares. A recorded command that no install produces yields a
  caveat (deduped, capped at 2) naming the frozen snapshot and pointing at `claude -p`
  to verify headless. No transcript / no records / all matched -> silence. A new
  `--check-serving <transcript_path>` mode runs the same diff on demand, printing
  either `serving snapshot matches installed hooks` or the caveat lines; always exits 0.
- **Inventory cache for `--session-start`.** The inject shells to the `claude` CLI
  (seconds), which is why it can't default on. The path now fingerprints the settings,
  installed-plugin, and marketplace-manifest files (plus the script itself and the
  scan roots) by mtime/size; a warm hit under 24h prints the cached inventory without
  invoking the CLI. A miss or any error falls back to a full scan, then writes the
  cache atomically (tmp + `os.replace`) — every cache failure path is silent, never
  fatal. `--no-cache` forces a scan; the table and `--json` modes never touch the
  cache. The persisted record carries the plugins' installPaths so the
  serving-snapshot check still works on a cache hit without the CLI. The
  `TOOLKIT_AWARENESS_INJECT` default is deliberately unchanged: cache first, measure,
  then decide whether the inject is cheap enough to enable by default.

Fifteen new fixture/NDJSON tests (skill-list skew, fingerprint sensitivity, cache
hit/miss/TTL/corrupt, transcript parsing, matched-vs-frozen serving diff, and the
`--check-serving` CLI). Existing version-skew and stale-checkout tests unchanged.

## [0.16.2] - 2026-07-22

### Fixed

- **evaluate-skill: ASCII-only runtime output.** `aggregate.py` and
  `run_triggers.py` emitted em dashes in `print()` / list-item strings that reach
  a console at runtime — the same cp1252-mojibake class the 0.16.1 llm-signature
  fix closed, surfaced across the plugins by the 2026-07-22 stress sweep. Runtime
  strings now use ASCII hyphens; docstrings (never encoded to a console) are
  untouched. The recurrence argues for a mechanical lint over per-instance fixes;
  that gate is tracked in `docs/design/2026-07-22-hooks-program.md`.

## [0.16.1] - 2026-07-22

### Fixed

- **llm-signature: ASCII-only CLI error output.** The could-not-resolve stderr
  message carried an em dash; on Windows a child process encodes it as cp1252
  (0x97) while a utf-8-decoding parent's reader thread raises and returns
  `stderr=None` — which made `test_render_signature.py` fail environment-
  dependently and blocked every push from this machine. Same cp1252 trap class
  the hook conventions already ban for hook stdout; runtime-emitted text in
  bundled scripts now follows it too (docstrings/comments unaffected).

## [0.16.0] - 2026-07-17

New capability: provenance signing for agent-assisted work. Minor bump: a new
skill and script. Maintainer-directed design decisions, recorded: the signature
is always machine-generated (a hand-typed one rots, and wrong provenance is
worse than none); it is selective (enabled plugins only, `--plugin` to narrow);
the model listed is the one writing and orchestrating at commit time — the one
responsible for the change; and the model appears only in `Assisted-By`, never
as a commit co-author (`Co-Authored-By: Claude` boilerplate carries no
information and is actively scrubbed).

### Added

- **`llm-signature` skill** — sign agent-assisted work with two machine-readable
  git trailers: `Assisted-By: <exact-model-id>` and
  `Agent-Stack: <name>@<version> (<marketplace>); ...` (harness + enabled
  plugins; the marketplace label is a lookup key, so URLs stay out of commits).
  Spec in `references/spec.md` (`llm-signature/v1`), including read-back
  recipes (`git log --format='%(trailers:key=Assisted-By,valueonly)'`) and an
  optional `prepare-commit-msg` hook recipe.
- **`scripts/render_signature.py`** — renders the trailer block from live
  sources: the model from the session transcript's last main-loop assistant
  message (sidechain/subagent and `<synthetic>` entries never sign; transcript
  auto-discovery matches the munged cwd under `~/.claude/projects/` and is
  gated on a live session so a stale transcript cannot sign the wrong model),
  the stack from `claude plugin list --json` + `claude --version`. Render mode
  fails loud when the model is unresolvable (never guesses); `--apply
  <msg-file>` is the commit-safe mode — refreshes trailers idempotently, scrubs
  `Co-Authored-By: Claude/Anthropic` lines and "Generated with Claude Code"
  badges (human co-authors always survive), and exits 0 on any failure so a
  signing problem never blocks a commit. Stdlib-only, 15 tests
  (`test_render_signature.py`, bare-python runnable), verified live in-session
  (resolved the running model and harness version end-to-end).

### Fixed (review round, same release)

From the four-lens adversarial panel (architect / skeptic / correctness /
adopter) convened on this branch — unanimous REVISE, kernel endorsed, six
defects reproduced by execution and fixed test-first:

- **`--apply` could abort a commit on a non-UTF-8 message** — only `OSError`
  was caught, and `UnicodeDecodeError` is a `ValueError`; legal git
  (`i18n.commitEncoding`) crashed the hook with exit 1. Now reads bytes,
  round-trips via `surrogateescape`, and the whole apply path catches
  `Exception` — no input produces a nonzero exit (non-UTF-8 regression test).
- **`git commit --verbose` silently lost the signature** — the block was
  inserted after the scissors line, inside the diff preview git strips (and the
  scrub mutated diff lines). Everything from the scissors line on is now
  frozen; the block lands before it.
- **The glue heuristic could hide the trailers from git** — checking only the
  last line welded the block onto a prose paragraph ending in a trailer-shaped
  line (`Note: …`), and `git interpret-trailers --parse` returned empty. The
  block now joins an existing paragraph only when EVERY line of it is
  trailer-shaped; a test asserts `git interpret-trailers` actually parses the
  output.
- **A custom `core.commentChar` resurrected aborted commits** — a comment-only
  message under `commentChar=;` was treated as content and signed.
  `apply_to_message` takes the configured comment char (read via
  `git config core.commentChar` in hook mode).
- **The scrubber destroyed content it didn't own** — a human co-author named
  Claude (`<claude.dubois@example.fr>`) was deleted, and `_AI_BADGE.search`
  ate body prose mentioning "generated with … Claude". Scrubs are now anchored
  to the vendor's identity (anthropic.com / claude+noreply addresses), match
  flush-left whole lines only, and never touch indented/quoted examples — the
  "human co-authors never match" claim is now true (tested). A
  `Claude-Session:` trailer is deliberately left untouched (session
  traceability, not attribution marketing) — decision recorded in the spec.
- **Transcript auto-discovery could sign the wrong model** — `CLAUDECODE`
  proves *some* session is live, not that the newest-mtime `.jsonl` is
  *this* session's, and the lossy cwd-munging collides distinct projects
  (`my.repo` ≡ `my-repo`). A candidate now signs only when fresh (30-min
  window) AND the cwd recorded inside the transcript verifies against this one
  by exact path; nothing verifiable → refuse to sign. The residual
  same-cwd-concurrent-sessions race is documented honestly in the spec with
  the deterministic escape (`--transcript`/`--model`). Auto-discovery also
  gained descendant-dir nomination (hook at repo root, session started
  deeper), and unsigned (human) commits no longer pay the claude-CLI calls.
- **The hook recipe could brick a repo** — with `uv` off PATH or a moved
  install path, the verbatim `prepare-commit-msg` recipe exited nonzero and
  aborted every commit, human ones included. The recipe now guards its
  preconditions (`command -v uv || exit 0`, script-exists check, `|| true`).
- Docs honesty from the same round: `Agent-Stack` semantics renamed to
  **environment-at-commit** provenance ("enabled" ≠ "shaped the work"); an
  **Adopting in a repo** section defines the one CLAUDE.md line the trigger's
  "a project that adopts the signature" refers to; real model IDs noted as
  dated (`claude-sonnet-4-5-20250929`-style), so read-back greps match
  history; "provenance record, not cryptographic signature" stated; the
  repeated-`Agent-Stack:`-keys and augment-vs-replace alternatives recorded
  with their rejection rationale. CRLF messages round-trip. Declined, with
  rationale: cutting `--json`/`--plugin` (they implement the owner's
  selectivity constraint) and reducing the stack to harness-only (contradicts
  the owner's requirement to list the tool stack). Test suite 15 → 23.
  SKILL.md word budget 365 → 412 (adoption pointer + honest semantics; no
  clause retired).

### Notes

- Trigger surface: a dev trigger dataset ships
  (`evals/trigger/llm-signature.json`, 7+/6−) and the skill is registered in
  `evals/config.json`; the sealed holdout is deferred to the next calibration
  round so it can be sealed **with a birth baseline**, per the 0.6.5 doctrine —
  no holdout is sealed without a birth number.
- Word budget seeded: llm-signature 365.

## [0.15.0] - 2026-07-16

### Changed

- **Capability-conditional wording (multi-agent portability).** review-panel,
  compaction-survival, toolkit-awareness, and evaluate-skill no longer gate
  load-bearing instructions on the harness name: each states the capability it
  needs and a degradation ladder (fresh-context subagents -> sequential clean
  contexts; CLI plugin enumeration -> AGENTS.md index -> directory scan;
  hook re-injection -> manual anchor re-read). Claude Code mechanics stay as
  mechanism notes. Word-budget baselines bumped for the four bodies: the
  growth displaces nothing — conditional ladders replaced absolute
  harness-gating that read as "skip this skill" off Claude Code.
- **AgentRunner seam.** The evaluate-skill engine routes spawns through an
  AgentRunner protocol with headless Claude Code as its only backend today;
  trigger numbers remain measured on Claude Code (plugin mirror re-synced).

## [0.14.3] - 2026-07-14

### Fixed

- **evaluate-skill: errored-before-activation runs no longer feed a recall
  verdict.** A held-out or dev positive run that errors *before* the skill can
  activate (e.g. `Prompt is too long`, which never executes the query) carries no
  evidence the description failed, yet the scorecard (`aggregate.py`) and
  `holdout_check.py` read the strict recall — which counts those runs as misses —
  into a gate / DROP verdict. `score_skill` already excludes them
  (`recall_excl_errors`); this brings the two report surfaces to parity **without
  changing the gated number**: the scorecard recall cell gains an
  `(err=N; excl=X)` annotation (+ legend), and `holdout_check` prints the
  error-excluded recall and names the infra cause instead of declaring "overfit"
  when excluding the errors would clear the dev bound. Also fixes
  `holdout_check.py`'s docstring, which advertised positional
  `[repeats] [concurrency]` the argparse rejects (`--repeats` / `--concurrency`).
  Resolves the `choosing-models` birth-baseline caveat: 3 identical
  `Prompt is too long` errors on one held-out query read 0.75 / below-gate where,
  excluding them, recall was 1.00. `aggregate.py` is copied to the bundled
  template; `test_scripts_in_sync` guards the pair.

## [0.14.2] - 2026-07-14

### Changed

- **review-panel:** the cost guardrail routes reviewer tier through a
  capacity-dispatch policy when one is installed (e.g. humblepowers'
  choosing-models, per its stakes rule); the ladder and the step-5 "Opus for
  high stakes" default stay as the standalone fallback. Net −1 word.

## [0.14.1] - 2026-07-14

### Fixed

- **toolkit-awareness reads the right repo under a git hook.**
  `_source_behind_upstream` ran `git -C <dir>`, but a hook exports `GIT_DIR`,
  which takes **precedence over `-C`** — so every child git answered about the
  *outer* repo. Two consequences, one cause: the staleness check silently
  reported another checkout's "commits behind" (the exact wrong-repo reading
  the check exists to prevent), and the pre-push suite failed inside `git push`
  while passing standalone, which blocked every push from a hook-installed
  clone. Both git call sites now scrub `GIT_*` from the child environment via a
  shared `_git_env()`. Regression test sets `GIT_DIR` to a decoy repo and
  asserts the real answer; it fails without the fix.

## [0.14.0] - 2026-07-14

Build round for the 2026-07-14 triage. The 0.13.0 anchor wave shipped the close
*mechanism* (rename) without a lifecycle *trigger*, and terminal anchors piled up
(seven stranded across ~8 tracks in three days); this wave escalates that
recurrence from prose to a mechanism, and closes a matching hole in the feedback
loop's own precision (findings and open rows leaving by omission). Minor bump: the
hook and two skills gained capability.

### Added

- **Anchor lifecycle: terminal anchors stop accumulating (T13a/T13b/T13c).**
  `anchor_inject.py` gains `is_content_terminal()` — one predicate, anchored to a
  whole-anchor `status:` line so a folded per-phase "STEP 1 status: done" does not
  match. It drives three behaviors: selection **de-ranks** a content-terminal
  anchor below live tracks (`select_anchor`), so a newer closed-but-unrenamed
  track no longer shadows an older active one; the multi-anchor warning now emits
  the exact `mv <name>.md <name>.closed.md` for each terminal-but-unrenamed
  anchor; and `list_stale()` / `anchor_inject.py --list-stale` backs a new
  `/anchor close --stale` cycle-end sweep. The rename stays the only signal that
  *stops* injection — in-content status only reorders and offers the rename, so
  T5b's bright line holds. compaction-survival SKILL states close-at-cycle-end and
  the wind-down sweep; the failure-mode row for "closed in prose, never renamed"
  now names the mitigation. (`v19-sw#1`, and private project reports on anchor accumulation #1/#2/#3,
  reconciliation #1 and a campaign #3.) **Scope of T13c, stated
  honestly:** de-ranking resolves the *terminal-shadowing* case — a stale
  closed-but-unrenamed track shadowing a live one, which is what the accumulation
  reports evidenced. A genuinely-*active* wrong-track anchor (`context-handoff#2`)
  is not disambiguated by content; it still warns and names the tracks, and a
  track-scoped selection signal (an active-anchor pointer or branch scoping) is
  carried as a **watch row**, not built this wave — de-ranking is not a substitute
  for it. The predicate approach was chosen over a pointer for the shadowing case
  because it needs no new convention.
- **In-flight work as a first-class cursor element (T13d)** + two resume-discipline
  lines: a cursor is eventually-consistent during tool outages — trust the
  version-control log/ledgers over it when they disagree (CS2); a stored recovery
  command is validated against the live artifact before an unattended run (CS1).
  (`staging-runall-sw#2`, and private project reports: a campaign #1, grounding §Friction.)
- **compaction-survival cold-start reachability (T15a).** The by-hand recipe lives
  inside the skill, unreachable exactly when the skill is absent from the menu; the
  doctrine now keeps a compact minimal contract (anchor path, tail marker, cursor,
  `.closed.md` rename) in `references/cold-start.md` for mirroring into the CLAUDE.md
  protocol snippet, where a menu-less session still has it.
  (`dc-deep-review-sw#1`, `mantis-docs §Friction`.)
- **feedback-triage closure invariant (T14a/T14b).** Step 7 asserts **input
  coverage** before emit — every `<stem>#<n>` in the Inputs appears under a
  disposition, so a finding leaves only with one, never by omission; step 2
  reconciles **open rows across every triage doc in the dir** (via the INDEX
  `## Triage coverage` map), not just the latest chain, so an off-chain
  cycle-scoped triage's rows do not orphan. The template's ledger gains the third
  closing assertion. Co-decided with keel's `reflection-triage` P3a.
  (`convoy-governance-sw#1`, `keel-post-0120-sw#1`.)
- **build_feedback_index credits addendum coverage (FT1).** Coverage now reads a
  triage doc's `## Inputs` plus its dated `## Addendum …` sections, so a report
  handled in an addendum stops resurfacing as `### Untriaged`. (`v19-sw#2`.)
- **context-handoff third mode: Backlog (CH1).** A curated slice can become a
  persisted repo document (findings-with-stable-IDs at a named path) that neither
  returns nor continues a thread — modes table, trigger row, workflow branch, and
  a Backlog template. Owner-directed build of a watch-status row (a single report,
  `context-handoff#1`); recorded as such.
- **review-panel: barrier before a verify stage (RW1).** Step 6 notes that when a
  verify stage follows the lenses, findings are collected in a barrier first — a
  pipeline that drops a finding on a verifier's error loses a real finding to a
  coarse failure, not a refutation. (`backlog-build-round#1`.)

### Notes

- **Word budgets re-seeded, growth named:** compaction-survival 1143→1391,
  feedback-triage 1556→1677, context-handoff 1560→1847, review-panel 1082→1120 —
  each the additive doctrine above, no clause retired. Per the "consolidate before
  you grow" check, compaction-survival and context-handoff are the two homes that
  grew most and are flagged for a consolidation pass next round.
- **Not built: FT2** (a tool-feedback note against bare "triage" in report
  filenames). The structural cause it guards — filename misclassification — is
  already fixed by the shipped H1-authoritative rule + the T6a version stamp;
  adding the note would re-prose an already-closed cause.
- **review-panel standing-authorization firing branch** (`dc-deep-review-sw#2`)
  was found already shipped (SKILL.md durable-pre-authorization line) during
  triage grounding — confirmed, not re-built.

## [0.13.0] - 2026-07-09

Build round for the 2026-07-09 triage: the anchor gains machine-readable
structure the hook can honor (the root cause behind the whole truncation
lineage), and the feedback loop's scope/recurrence substrate stops depending
on trust and hand arithmetic. Minor bump: the hook and the index builder
gained capability.

### Added

- **anchor/v1 two-tier structure (T1a) + head-aware injection (T1b).** The
  anchor convention gains a literal `<!-- anchor:tail -->` marker: HEAD above
  (mission, cursor with next-action, invariants, last-known-good, resume
  steps), append-only TAIL below (decisions log, folded history).
  `anchor_inject.py` now injects only the HEAD when the marker is present —
  the live state is never the part the 8K bound cuts — and notes that a tail
  exists on disk. Marker-less anchors keep the whole-file behavior; the 8K
  truncation stays as the final bound. Displaces: the blind whole-file slice
  as the only behavior (5-report truncation lineage:
  `w4-compaction-anchor#1` → `multiwave#1` → `restarts#1` → a private project
  report §Friction → `v18-postcycle#1`).
- **Multi-track warning in the hook (T5a).** With more than one open anchor in
  a cwd, the injection warns and names the others, so a resumed session on a
  concurrent track doesn't silently follow the wrong cursor; telemetry gains
  `open_anchors`. (a private project report, #1.)
- **Close is stub-then-rename (T1c/T5b).** SKILL.md protocol, `/anchor close`,
  and cold-start.md now state: on close, rewrite the anchor to a minimal
  landed stub, then rename to `*.closed.md` — the rename is the only close
  signal the hook honors; a prose "status: CLOSED" line does not stop
  re-injection. Displaces the full-ledger close format and the ambiguous
  "newest non-closed" doctrine line (`v18-postcycle#1/#2`).
- **NEXT-ACTION-ON-RESUME slot + pending-interaction re-ask (T2a/T2b).** The
  cursor's next action is a named, in-place-rewritten slot (one imperative
  step + a precondition to verify); an unanswered question/approval is armed
  there for verbatim re-ask. Displaces the ad-hoc prose "ON RESUME" blocks
  (`multiwave#2 → restarts#2`).
- **INDEX provenance stamp (T6a) + triage coverage (T6c).**
  `build_feedback_index.py` stamps its generator version and detection rule
  into the header (a stale-cache-built INDEX is visibly stale —
  `keel-post-0110-triage#1`, HIGH), and emits a `## Triage coverage` section
  mapping each `# Triage`-H1 doc to the report stems its Inputs cover, plus a
  computed `### Untriaged` remainder — the scope step becomes one Read
  (INDEX-minus-INDEX; the by-hand subtraction lost 6 reports across three
  passes). feedback-triage step 1 consumes it and states the corpus count with
  a thin-corpus branch (T8b).
- **Grounding before the promotion gate (T7a).** feedback-triage step 5 now
  grounds every row against the tool's current source (mechanism absent or
  present, implementable as stated, truthfully named) before gating — wording
  co-decided with keel's reflection-triage step 3, which shipped the same
  discipline (`keel-post-0110-triage#2`, `convoy-backlog-build#1`).
- **Delta-pass form specified (T8a/T8c).** Later passes emit a NEW doc
  (Inputs = new reports only; supersedes the baseline as status of record;
  consolidated backlog table; namespace continuation) — body clause in step 7,
  detail in `references/mechanics.md`; the "single report" negative trigger is
  disambiguated (a 1-report delta over a baseline is valid)
  (`convoy-triage-delta-pass#1/#2`, `v17-reflect-triage-passes#1`).

### Changed

- **tool-feedback step 2 rebuilds the INDEX before the recurrence check
  (T6b)** — an existing index may predate recent reports or an older detection
  rule; rebuild-always displaces the build-only-if-missing branch and the
  false-positive-prone count heuristic (a private refactor session report (#2),
  a private project report (#2)).
- **tool-feedback granularity wording (T4a):** one report per tool per
  distinct concern/surface (a library vs its consumer plugin) — displaces the
  ambiguous "one report per tool" line (`v16-cycle-disciplines#2`,
  a private refactor session report (#3)).
- Word budgets re-seeded for the growth these mechanisms brought:
  compaction-survival 952→1143 (two-tier anchor + close protocol displace the
  flat section list and its "keep it bounded" clause), feedback-triage
  1402→1556 (grounding + delta form displace the hand-subtraction scope
  procedure), tool-feedback 1117→1170 (rebuild-always displaces the
  conditional-build branch).

### Fixed (review round, same release)

From the adversarial review of this branch: `/anchor` stamps `format:
anchor/v1` (the structure it now writes) and its `close` gains the multi-track
guard the snapshot path already had (close the anchor whose `task:` line
matches; never stub-close another track's). `anchor_inject.py`: annotations no
longer evaluate at import (`from __future__ import annotations` — a 3.9 hook
runner would have failed before the exit-0 guard existed), an empty-HEAD
marker falls back to whole-file injection, the multi-track warning names at
most 5 anchors and counts the rest, mtimes are race-safe, and the module
docstring describes the head-aware behavior. `build_feedback_index.py`:
Inputs-coverage stem matching is boundary-aware (the corpus has
prefix-colliding stems — `refresh-on-read` vs `refresh-on-read-execution`).
README's hook bullet describes HEAD-only injection and the multi-track
warning. tool-feedback step 4's flat "one report per tool" (left unedited by
the T4a pass, contradicting the new granularity) now reads "each report (per
tool per distinct concern)", and step 2 restates at the point of action that
the rebuild targets the registered dir (budget 1170→1188).

## [0.12.0] - 2026-07-06

Build round for the 2026-07-06 triage (a private project's v16 campaign reports + the
polish-session residuals): the anchor hook's Windows encoding defect with its
lying telemetry, UTF-8 output across the unicode-printing scripts, the skew
check one layer below installed-vs-source, compaction-survival's cold-start
path, and a second production-validated review-panel pack. Minor bump: the
scripts and the pack library gained capability.

### Fixed

- **`anchor_inject.py` silently no-oped on Windows for any non-ASCII anchor —
  while telemetry logged success (N33a).** The hook runner hands the script a
  cp1252 stdout; campaign anchors essentially always carry non-ASCII (arrows,
  accented prose), so the print raised `UnicodeEncodeError`, the
  never-break-the-session fail-safe swallowed it, and the harness received 0
  bytes — after a success-shaped `anchor-inject` record had already been
  written, so `log.ndjson` pointed the wrong way. The script now forces UTF-8
  at the seam (`sys.stdout.reconfigure`, in-script so manual registrations
  inherit it), writes success telemetry only after the payload reached stdout,
  and emits a distinct `anchor-inject-failed` event (error class included)
  from the except path — still exit 0, never break a session start, never lie
  about it. Regression tests pipe a `→ · ⚠` anchor through a forced cp1252
  stdout and prove a failing emit logs the failure event, not the success.
- UTF-8 stdout in `scan_toolkit.py` and `build_feedback_index.py` (N33b) —
  same cause, cosmetic form: em-dashes mojibake through cp1252 pipes and a
  `→` in a description crashed the scan outright. Both now `reconfigure` to
  UTF-8 (`errors=replace`), matching `run_triggers.py`'s shipped precedent;
  cp1252-pipe regression tests added.

### Added

- **`scan_toolkit.py` flags a source checkout behind its fetched upstream
  (N38a)** — the skew below the 0.10.0 installed-vs-source flag: when the
  local marketplace checkout itself trails origin, installed==source reads
  "no skew" while both lag (a 13-commits-behind main nearly re-ran a whole
  audit). Per marketplace location, `git rev-list --count HEAD..@{u}` now
  yields a "source N commit(s) behind its fetched upstream" caveat; no
  network — it sees fetched-but-not-merged; non-repos, missing upstreams,
  and absent git are silently skipped. Fixture-tested with a real
  origin/clone pair.
- **compaction-survival `references/cold-start.md` (N36a)** — arming the
  protocol without the plugin surface: the anchor file by hand, manual hook
  registration in `settings.local.json` (with the `${CLAUDE_PLUGIN_ROOT}`
  caveat), and a verify-by-piping step naming the non-ASCII fixture. Three
  reports hit this in three distinct degraded contexts (stale plugin
  snapshot, mid-flight enablement, SDK harness without the skill menu) and
  each reverse-engineered the same recipe from source. The body gains one
  pointer bullet, the README's hook section points at the recipe, and the
  frontmatter description gains a final sentence naming `/anchor` and the
  recipe — **reseal note:** the sealed trigger holdout predates this
  description edit and should be re-baselined before the next
  description-tuning round (additive tail edit after the negative-space
  clauses, not trigger tuning; recall shift unlikely).
- **review-panel `references/personas-release.md` (N37a)** — the second
  production-validated lens set, captured as a pack: consumer-upgrade path /
  docs coherence / changelog integrity / cross-change interactions, firing on
  the *assembled* release artifact after per-change review, with the verdict
  and collate-conditions-into-one-work-list conventions from the validated
  run (4/4 verdicts changed what shipped). The pack table gains its row, and
  `personas-design.md` gains a library-vs-service re-grounding line for the
  ops lens (N37b).

Word budgets re-seeded and named: compaction-survival 908→952 (cold-start
pointer bullet), review-panel 1062→1082 (pack table row).

## [0.11.0] - 2026-07-05

Corpus-review round from the 2026-07-05 polish session (PRs #76–#78, #80, #81 +
the post-merge consistency pass): a vacuous-gate fix, two new trigger-harness
capabilities, doc-drift fixes, and one reseal-gated description edit. Minor bump:
the bundled eval-engine scripts gained capability.

### Fixed

- **The anchor hook's tests actually run now (#77).** `test_anchor_inject.py`
  used pytest `tmp_path` fixtures, but `run_tests.py` (the pre-push and CI
  runner) executes each module with bare `python` — the module collected zero
  tests, printed nothing, and exited 0, so the suite reported PASS while running
  none of the anchor re-injection hook's 8 tests. A vacuous gate on a shipped,
  load-bearing feature (since 0.8.0). Converted to the stdlib-runnable pattern
  every sibling uses; bare `python` now runs all 8 and prints `ok:`.
  `build_feedback_index.py` also gained `-h`/`--help` (the flag was swallowed as
  a directory arg → "not a directory: --help", exit 1); regression tests added
  for both.
- Doc drift (#76): the README documents both SessionStart hooks — the anchor
  re-injection hook (`SESSION_WORKFLOW_ANCHOR_HOOKS=1`, shipped 0.8.0) was
  missing and the section header read "Hook" singular; toolkit-awareness's
  example invocation uses the Store-stub-safe `uv run --no-project -- python`
  form its own hooks.json already used; `/anchor` documents all seven anchor
  categories (Decisions log was missing, and it said "all six"); review-panel's
  Level-3 firing step gains a fallback to the Levels-1–2 Agent-tool mechanism
  when the Workflow tool is unavailable, and drops the undefined "max-effort"
  tier conflation.
- Eval docs (#78 + this pass): `action_discipline_skills`, the sealed-holdout
  mechanism (`holdout_check.py` + seal-with-baseline), `pairwise.txt`,
  `disallowed_tools_trigger`, `cwd_fixture_of_skill`, and the auth preflight are
  all documented in `eval-harness.md`'s config sample/prose/gotchas;
  `evals/README.md`'s spawn/cost figure (5× stale) replaced with a
  self-correcting formula; evaluate-skill's outcome-eval pointer names fathom
  instead of the retired dyno; toolkit-awareness's body names its own
  SessionStart hook (doc parity with compaction-survival).

### Added

- **Trigger harness (#80, N28a):** per-skill `cwd_fixture_of_skill` — a
  cwd-dependent skill (corpus-review: fires over the files in front of it) is
  measured in a committed populated fixture (`evals/trigger/fixtures/corpus/`)
  instead of reading a false 0.00 recall in the empty temp cwd — and a deny-list
  preflight (`unknown_deny_tools` vs `KNOWN_CLI_TOOLS`): a stale name like
  `MultiEdit` now fails fast with the offender named instead of silently
  erroring every spawn (~20% sample shrink, 2026-06-28). A regression test locks
  in that a fired-then-errored run still counts as an activation. The bundled
  engine copy under evaluate-skill/scripts/ is re-synced.

### Changed

- **Description edit (#81) — reseal note:** tool-feedback's `description`
  trigger example "keel / <a retired tool>" → "keel / convoy" (with the matching body
  offer-prompt example). Made with maintainer sign-off; the skill's sealed
  holdout predates the edit and should be re-baselined before the next
  description-tuning round.

## [0.10.0] - 2026-07-05

First build round of the 2026-07-05 triage (`docs/feedback/2026-07-05-triage-craft-collection.md`,
clusters N25–N32). Body, reference, and script work only — no skill `description`
changed, no holdout implications.

### Changed

- **review-panel** (N25b + N26a): one firing-mechanics rework absorbing five open
  rows instead of five appends — launch/publish trigger in "When to convene"
  (before an irreversible outward step; fresh eyes found launch-blockers on
  self-verified trees twice); Level-3 Workflow execution variant (per-lens
  reasoning-effort + schema-forced comparable output, which the Agent tool lacks);
  a persist-raw-before-synthesis step with the destination named at plan time (a
  truncated notification or dead orchestrator otherwise loses the corpus);
  durable pre-authorization counts as the go-ahead (autonomous sessions
  deadlocked on the mandatory fresh ask); corpus-audit negative space →
  `corpus-review` (N24b, open since 06-28); copy-skew guard-rail. Cost guard-rail
  tightened to offset.
- **toolkit-awareness / `scan_toolkit.py`** (N27a): flags installed-vs-source
  version skew per plugin — compares each installed version against its
  marketplace source manifest (live working tree for `directory` marketplaces,
  local clone for git), annotates rows with `source_version` + a visible suffix,
  and emits one scan caveat. Third-arc promotion (a stale 0.2.2 cache once hid an
  entire skill); graduates the N18b watch row. Six new fixture tests, no CLI
  required; unresolvable sources are skipped — absence of evidence is not skew.
- **tool-feedback + feedback-triage** (N32a/b): first consolidation pass under
  the 0.9.0 shrink doctrine — eager bodies 1541→1309 (−15%) and 1808→1578 (−13%)
  words, edge-case mechanics folded into each skill's new
  `references/mechanics.md` (copy-skew directions, destination fine print,
  H1-only triage-doc detection rationale, concurrent-session choreography,
  fan-out owner taxonomy). No rule lost; the duplicated index-build command
  deduped. Short of the rows' ≥20% aspiration — the remaining prose is layered
  (contracts, worked examples, fresh doctrine), per the verify-redundancy-first
  contingency the rows carry.

## [0.9.0] - 2026-07-05

The digestion side of the feedback loop gains a structural-fix preference and a
standing shrink path — the direct response to the stress panel's accretion
finding (loop bodies grew one clause per promoted finding, 806→1621 and 907→1491
words in 19 days, with no disposition that ever removes prose; see
`2026-07-02-stress-panel-repo-infra-and-meta` §Misses + proposal #9, plus a user
directive to digest cause-first and prefer structural fixes over appends).
Body-only — no skill `description` changed, no holdout implications.

### Changed

- **feedback-triage**: ATTACK now names a **fix shape derived from the cause**,
  with an explicit preference order — remove/simplify → restructure → mechanize
  → append prose (last, and only naming what it displaces). The promotion table
  gains a `fix shape` column so the choice is visible and auditable per row. New
  pipeline step 6, **"Consolidate before you grow"**: every pass emits shrink
  rows for homes that took appends, carry unexercised clauses, or near the size
  cap — the loop can now shrink a tool, not only grow it. The promotion-gate
  ledger's closing assertion adds "no prose append shipped without a named
  displacement". Offset: the re-prosing anti-pattern tightened to one sentence
  (it duplicated the escalation ladder).
- **tool-feedback**: proposals open with the suspected cause
  (`<cause> → <the change that removes it>`) — the reporter holds the richest
  evidence and triage clusters by cause, so capture now hands the cluster step a
  warm hypothesis instead of a cold symptom. Friction/misses quantify when cheap
  (minutes, $, retries — the corpus's strongest findings are the quantified
  ones), and the self-check verifies cause-before-symptom.

## [0.8.0] - 2026-07-04

The anchor gains its mechanical layer: automatic re-injection after compaction
or resume. Evidence-gated per the memory-suite v2 design — shipped only after
measurement established prevalence (32 real sessions with compaction events in
~30 days of local history; two same-day CC restarts wiped in-session state
while the on-disk anchor survived). No skill `description` changed.

### Added

- **Anchor re-injection hook** (`skills/compaction-survival/scripts/anchor_inject.py`
  + a second SessionStart entry in `hooks/hooks.json`, matcher `compact|resume`):
  re-injects the newest non-closed `.claude/anchors/*.md` as `additionalContext`
  in freshly compacted or resumed sessions. INERT by default — enable with
  `SESSION_WORKFLOW_ANCHOR_HOOKS=1`. Stale anchors (>24h) inject with an
  explicit warning rather than being silently trusted or suppressed; oversized
  anchors truncate at 8K chars; every injection appends an `anchor-inject`
  NDJSON telemetry line; every failure path exits 0 (a broken hook must never
  break a session start). Stdlib-only, TDD'd (8 tests, red-first).

### Changed

- **compaction-survival body**: "Explicit surfaces" documents the env-gated
  re-injection hook alongside `/compaction-survival` and `/anchor`. Body-only;
  the trigger description is untouched (no holdout implications).
- **hooks.json description** now names both inert hooks and their env gates.

### Not shipped, deliberately

- **PreCompact freshness gate**: parked. The measured local incident profile
  justifies re-injection (recovery), not compaction-blocking (gating) — and
  the gate carries a wedge risk at full context that remains unvalidated.
- **Synthetic fidelity matrix** (the 20-trial dyno bank): retired unrun. A
  4/4-unanimous analyst panel scored its value-of-information below cost, and
  retrospective mining of real session history supersedes it as evidence.

## [0.7.0] - 2026-07-04

The anchor gains an explicit command surface. No skill `description` changed —
no holdout implications; the new command has no auto-trigger surface at all
(explicit invocation only).

### Added

- **`/anchor` command** (`commands/anchor.md`): one-off control-anchor snapshot
  on demand — the manual backstop before a deliberate `/compact`, usable with
  or without the compaction-survival protocol armed. Writes the six anchor
  categories to `.claude/anchors/<run>.md` (identity frontmatter with a step
  counter), drops a self-ignoring `.claude/anchors/.gitignore` (`*`), appends
  an `anchor-write` NDJSON telemetry line per use, and supports `/anchor close`
  to archive a finished run's anchor. Telemetry doubles as the measurement
  seed for the dogfood-telemetry path named in the memory-suite v2 design.

### Changed

- **compaction-survival body** gains an "Explicit surfaces" section: direct
  invocation arms the protocol immediately (create/refresh the anchor now, then
  keep the cadence); `/anchor` is named as the one-off backstop and the
  boundary between the two is stated — the backstop replaces the prose ask,
  not the cadence. Body-only edit; the trigger description is untouched.

## [0.6.5] - 2026-07-02

context-handoff trigger-surface retune, closing the 0.6.4 holdout re-validation
flag. **The skill `description` changed again**; the spent 2026-06 holdout is
folded into the dev set and a fresh holdout ships **with a baseline measured at
seal time** — no holdout is "sealed" without a birth number again (a sealed-but-
never-run holdout hid this skill's overfit for four days).

### Changed

- **context-handoff description (v2 of the retune):** names the intent category
  ("packaged so a receiver with zero shared context can take it cold") and adds
  packaging vocabulary ("package this up…", "bundle this…", "standalone brief /
  self-contained handoff") alongside the existing trigger phrases; SUBTASK/FORK
  glosses tightened; the redundant `user-invocable: true` dropped (docs: menu-only,
  default true — an ablation run confirmed no trigger effect).
- **Dev trigger set 8+/8− → 12+/11−:** the spent holdout's 7 queries folded in.
  Two folded positives are marked `expected_hard` on semantic grounds (recorded in
  their notes): "offload… to a **background task**… paste the result back" and
  "carve… into a bounded **sub-task**… hand the result back" carry legitimate
  Task-tool readings in today's Claude Code, and flickered 0–2/3 across four
  same-day runs regardless of description wording. They are reported separately
  (`recall_hard`), not hidden.
- **Fresh holdout sealed with baseline** (4 intent-level positives avoiding all
  description vocabulary + 3 near-misses): dev gated recall **0.80** CI[0.63,0.90],
  specificity **1.00**; held-out baseline **0.08** (1/12 fires) / specificity 1.00.
  Recorded, deliberately NOT tuned against.

### Finding (recorded, not fixable by description tuning)

- Same-day control runs show the June dev number (0.95, r5) does not replicate:
  the pre-0.6.4 description scores 0.69 on today's folded dev set, and four
  description variants land 0.64–0.80 inside overlapping CIs. Combined with the
  0.08 fresh-holdout baseline, the evidence says **auto-triggering is dominated
  by lexical proximity to the description; pure intent-level paraphrases rarely
  trigger under any wording measured.** Routed to the mechanism-level eval
  backlog (competition arm / trigger-mechanics, issue #54) rather than another
  rewording round.

## [0.6.4] - 2026-07-02

Nine fixes from the second (post-fix) stress-review panel — seams of the 0.6.3/
eval-harness fixes plus loop-closing gaps. Code fixes test-first. **One skill
`description` changed (context-handoff — the fake slash-command triggers were
demoted to plain words): its trigger holdout
(`evals/trigger/holdout/context-handoff.json`) must be re-validated, and treated
as spent for the next description-tuning round.**

### Fixed

- **`judge.py` double-counted repeated criterion ids.** A judge verdict repeating
  a criterion id summed its weight twice — the recomputed score could exceed 1.0
  and flip a fail into a pass. Met ids are now deduped before weighing, unknown
  ids score 0, and the score is clamped to [0, 1]. (Synced to the bundled
  evaluate-skill engine.)
- **`run_triggers.py` reported query-level CIs with no matching point estimates.**
  `recall_ci_query` shipped without `recall_query`, so a downstream consumer
  paired the POOLED point with the query-level interval — the point could sit
  outside its own CI. The report now carries `recall_query` /
  `specificity_query` (majority-fire per query, same unit as the CIs). (Synced.)
- **`holdout_check.py` mixed estimator families.** The dev pooled recall point was
  compared against the query-level interval's lower bound, tripping false
  "DROP/overfit" verdicts. `dev_recall_pair()` now picks point + CI from one
  family (query-level when the report has both, pooled otherwise), and the
  held-out point is chosen in the same unit.
- **`scan_toolkit.py` rendered YAML quotes literally.** A quoted frontmatter
  `name`/`description` kept its surrounding quotes in the inventory (6 installed
  skills rendered with a leading `"`). Matched quote pairs are stripped, `\"`
  and doubled `''` unescaped.
- **`build_feedback_index.py` was blind to §Misses/§Friction.** tool-feedback and
  feedback-triage sanction `extends <stem> §Misses` as a recurrence target, but
  the index only listed `## Proposed` items — the affordance pointed at nothing
  greppable. Flush-left bullets under `## Misses` / `## Friction` are now indexed
  as `§`-stub entries (fence-aware, severity tags stripped).
- **tool-feedback / feedback-triage invoked the index builder by a cwd-relative
  path** (`skills/feedback-triage/scripts/…`), which resolves nowhere on an
  installed plugin. Both now use the
  `"${CLAUDE_PLUGIN_ROOT}/skills/feedback-triage/scripts/build_feedback_index.py"` form.
- **feedback-triage's triage-doc rule contradicted its script.** The skill said
  H1 `# Triage —` *or* a `triage` filename; `build_feedback_index.py`
  deliberately uses H1-only (a filename test misclassifies input reports about
  the triage tool itself). The doctrine now states the H1-only rule and why.
- **context-handoff advertised `/subtask` `/fork` `/spinoff`** — none ship as
  commands, so following the skill's own invocation table dead-ends. The
  description, invocation table, and examples now use plain trigger phrases;
  `user-invocable: true` added (the skill itself is `/context-handoff`). This is
  the description change flagged above.
- **consolidate-knowledge had no default write location** — step 1 read "prior
  promoted guidance" and step 7 emitted entries, but no path existed, so each
  run re-promoted the same clusters. The durable layer is now pinned to
  `docs/journal/guidance.md` by default (a store's configured path wins),
  referenced by both steps and the no-store fallback.

### Docs

- Plugin README: added the two shipped-but-unlisted skills
  (`compaction-survival`, `corpus-review`).

## [0.6.3] - 2026-07-02

Five fixes from the #52 stress-review panel. No skill
`description` (the eval-gated trigger surface) changed, so no holdout re-seal.

### Fixed

- **`toolkit-awareness` / `scan_toolkit.py`** — the scan was blind to
  plugin-provided components: `_scan_plugins` parsed `claude plugin list --json`
  for each plugin's `installPath` but never walked the components under it, so a
  machine with ~40 plugin skills and 4 active plugin hooks still reported
  `SKILLS (2)` / `HOOKS (0)`. A new pure `_enumerate_plugin_components(name,
  install_path)` walks each plugin's `skills/*/SKILL.md`, `commands/*.md`,
  `agents/*.md`, and `hooks/hooks.json` events, tags each item with its owning
  plugin, and merges them into the per-kind sections; the table now annotates
  plugin-owned rows `[plugin]`. When the CLI or an `installPath` is unavailable,
  the output degrades to an explicit caveat ("plugin-provided components not
  enumerated") instead of a misleading bare `HOOKS (0)`. Unit-tested against a
  fixture plugin tree (no `claude` CLI required).
- **`feedback-triage` / `build_feedback_index.py`** — two parser defects minted
  phantom finding IDs. `_PROPOSAL` matched any indented numbered line and was
  fence-unaware, so a proposal's nested numbered sub-list and numbered lines
  inside fenced code blocks became extra/duplicate IDs (`stem#1` mapping to two
  titles); it now tracks fenced-code state and accepts a proposal only flush-left
  (`^\d+\.`, no leading whitespace — where the template writes them). And the
  `_SEVERITY` charset widened to `[A-Za-z0-9/-]+` so digit/hyphen tags like
  `**[P1]**` / `**[P2-HIGH]**` are stripped, not left glued to the title.
  Regression tests added.

### Changed

- **`consolidate-knowledge`** — the pipeline gains an input ledger and an
  already-promoted reconciliation, mirroring its sibling `feedback-triage`: Gather
  now reads prior promoted guidance first and records an **Inputs** scope (entry
  count / sessions / date range), and a new step 2 opens the output with an
  **"Already promoted — NOT re-promoted"** reconciliation so an overlapping re-run
  no longer re-promotes the same guidance (the durable-layer pollution the skill
  warns against).
- **`journaling-sessions` + `consolidate-knowledge`** — closed the storage
  contract between the pair: journaling now names a default journal location
  (`docs/journal/<YYYY-MM-DD>-<session>.md`, overridable by a `target_store`
  `path`), and consolidate's Gather step states it reads from there by default —
  previously journaling never said where the file went and consolidate had no
  defined place to gather from.
- **README** — the `context-handoff` line dropped the `/subtask` and `/fork`
  slash-command formatting (no such command files exist — they are only trigger
  phrases in the skill's description, so a cold user typing `/subtask` got an
  unknown-command failure) in favor of naming the trigger phrasing ("spin this
  off", "hand this off", "new session for this").

## [0.6.2] - 2026-07-02

Eval-harness correctness (from the 2026-07-02 adversarial stress panel). Fixes the
bundled `evaluate-skill` engine and `evals/harness/` in lockstep (`#49`).

### Fixed

- **`judge.py` — the LLM judge no longer inherits the user's real `~/.claude`.**
  `judge_pointwise` / `judge_pairwise` now take an isolated, skill-free `config_dir`
  (threaded from `grade_tasks` via a dedicated `config_judge`); without it the judge
  spawn loaded the user's CLAUDE.md, hooks, and installed plugins — including the
  skill under evaluation — contaminating verdicts and making them non-reproducible.
- **`grade_tasks.py` — an infrastructure failure no longer persists a fake score.**
  `main` now runs the `preflight_auth` probe before the fan-out and refuses to write
  a report when every WITH arm errored; `_summarize` excludes errored units from
  `correct_usage` and the pairwise tallies (adds `n_usage_valid` / `n_pairwise_valid`),
  so a 401/timeout no longer overwrites a real `grading.json` entry with `0.00`.
- **`grade_tasks.py` / `run_all.py` — a skill with no `evals/tasks/` suite is skipped,
  not crashed on.** `config.json` maps more skills than have grading suites; the
  grading stage now skips the missing ones cleanly instead of dying with an unhandled
  `FileNotFoundError` after the trigger stage already spent its spawn budget.
- **`run_triggers.py` / `holdout_check.py` — honest, query-level confidence intervals.**
  The pooled `recall_ci` treated correlated `query × repeat` outcomes as independent
  trials (intervals too narrow); `score_skill` now also reports `recall_ci_query` /
  `specificity_ci_query` (unit = the query, majority-fire = pass), and `holdout_check`
  consumes the query-level bound so a within-noise held-out recall no longer trips a
  spurious "overfit" verdict.

## [0.6.1] - 2026-07-01

### Fixed

- **`feedback-triage` / `build_feedback_index.py`** — a consolidated `BACKLOG.md`
  kept beside a feedback dir's reports is a loop OUTPUT (a status digest), not a
  source report; it is now excluded from the generated index by exact name, like
  `INDEX.md` and `README.md`. Previously it was counted as a report, inflating
  the report count and emitting a spurious `## BACKLOG` section. Regression test
  added.

## [0.6.0] - 2026-06-28

Structural-hardening release (from the 2026-06-28 structural review).

### Added

- **`compaction-survival`** skill (flexible) — maintain a persisted, re-readable
  control anchor so a long autonomous run survives context compaction: one file
  with the mission, a plan pointer, a live cursor, invariants, last-known-good
  state, and resume steps, updated each step and re-read each turn. Intra-actor
  state recovery, distinct from `context-handoff`'s inter-actor brief. (The
  blind cross-model panel that reviewed the 2026-06-23 triage re-homed this from
  a proposed `context-handoff` mode to a dedicated skill.)
- **`corpus-review`** skill (flexible) — audit a large file corpus by blind
  fan-out → adversarial-verify → disjoint-partition fix → re-audit to
  convergence, with an execute-the-artifact lens. Ships no engine of its own
  (orchestrates on the harness's parallel/workflow primitives; degrades to
  sequential), deliberately avoiding the bundled-script drift the eval-engine
  fix below addressed.
- Each new skill ships a calibrated description + balanced trigger dataset +
  sealed holdout under `evals/trigger/`, registered in `evals/config.json`. The
  live `run_triggers` recall/specificity gate is cost-gated; run it with
  oversight before merge.
- Sealed trigger holdouts for **`context-handoff`** and **`journaling-sessions`**
  — both auto-trigger surfaces that had a base trigger dataset but no protected
  generalization set.

### Fixed

- The bundled `evaluate-skill/scripts/` engine had drifted behind the tested
  `evals/harness/` source (it is a distribution template users copy into their
  own `evals/harness/`): `run_triggers` was missing `preflight_auth`,
  `expected_hard`/`recall_hard`, and error sampling; `aggregate` lacked
  action-discipline gating; `grade_tasks` / `claude_runner` lagged. Re-synced the
  four drifted files verbatim and added `evals/harness/test_scripts_in_sync.py`
  asserting byte-identity so the template cannot silently regress again (wired
  through `run_tests.py` → pre-push + CI). No existing skill `description`
  changed.

## [0.5.1] - 2026-06-24

Two fixes from a headless + leak-closed validation pass on the `step-digest` style.
(1) **Activation value corrected.** The plugin ships the style under its namespaced
name, so it is selected with `"outputStyle": "session-workflow:step-digest"` (or
picked in `/config`). The bare `step-digest` resolves only for a project-local
`.claude/output-styles/` file — the earlier instruction silently did nothing for
plugin installs. (2) **Doctrine tightened.** When a step produces a deliverable a
later step will reproduce or finalize (a function body, a snippet, an exact
message, a value), the digest now carries it verbatim rather than only describing
the change — a strict digest-only relay (no files crossing between steps) flagged
this as a major gap. No skill `description` changed, so no holdout re-seal.

## [0.5.0] - 2026-06-24

New `step-digest` **output style** (`output-styles/step-digest.md`) — the plugin's first
output style. It installs two communication registers while keeping Claude's coding behaviour
(`keep-coding-instructions: true`): lean working narration (brief action lines, with the
load-bearing reasoning behind a non-obvious decision and anything surprising still surfaced
mid-stream), then a fixed-field digest under a `## Digest` heading at the end of every
substantive turn (`TL;DR` / `Changed` / `Decisions` / `Verified` / `Next` / `Open`, later
fields omitted when they carry nothing). The aim: a long agent-driven run reads back from its
per-step digests instead of its full transcript. Selectable and off by default — enable with
`"outputStyle": "session-workflow:step-digest"` in user/project settings or via `/config`; not
forced over a user's other output-style choices. Design:
`docs/design/2026-06-24-step-digest-design.md` (a `SubagentStop` enforcement hook for subagent
coverage is the deferred Phase 2). New artifact — no skill `description` changed, so no holdout
re-seal.

## [0.4.4] - 2026-06-23

`review-panel` "When to convene" — name the **design/spec-before-build** case explicitly (a
qualifier on the high-stakes trigger, where pre-code defects are cheapest to catch) **with a
maturity gate**: a design is panel-ready only when concrete enough to critique (explicit
interfaces, failure modes, data flow, ≥1 worked example) — panelling a bare sketch yields
bikeshedding and false confidence, not defects. From the 2026-06-23 triage (**N19a**, reinforced
across two design-stage arcs — `2026-06-17-backlog-remediation-design-build#2` +
`2026-06-19-triage-round-review-panel#1`); a blind fresh-eyes review of the proposal added the
maturity guard. Body-only — no `description` change, so no holdout re-seal.

## [0.4.3] - 2026-06-19

`feedback-triage` index-builder (`scripts/build_feedback_index.py`) false-exclusion fix.
`_is_report` dropped any file whose name contained the substring `triage`, treating it as
a loop output — silently excluding legitimate INPUT reports from the generated `INDEX.md`:
a `tool-feedback` report *about* the `feedback-triage` tool, or a
`<date>-triage-round-<tool>` wave slug. With the report invisible to `INDEX.md`, the next
session's recurrence check (`extends`-lookup) could not see it. Observed this round: 7
`triage-round-*` reports plus the pre-existing `2026-06-14-feedback-triage-batch-run.md`,
and the keel `…-craft-triage-design-premortem.md` report, were all dropped. Triage docs are
now detected by their `# Triage` H1 (`_is_triage_doc`), not a filename substring; a report
whose slug merely contains `triage` is indexed. (`digest` stays name-based — no observed
false-exclusion.) Script + test only — no skill `description` changed, so no holdout re-seal.

## [0.4.2] - 2026-06-19

Hook `python`-invocation portability: the SessionStart toolkit-inventory hook
(`toolkit-awareness/scripts/scan_toolkit.py`) ran via a bare `python` (the
Microsoft-Store app-execution stub trap on Windows without Python on PATH). Now `uv run
--no-project -- python …` — completing the portability fix begun in 0.4.1 (the feedback
index-builder invocation). Hook-manifest only — no skill `description` changed.

## [0.4.1] - 2026-06-19

From the 2026-06-19 triage. **N18a** — the `feedback-triage` index-builder
(`scripts/build_feedback_index.py`) docstring and the `tool-feedback` /
`feedback-triage` invocation references now use `uv run --no-project python …`. A bare
`python` (or `python3`) resolves to the Microsoft-Store app-execution stub on a Windows
machine without Python on PATH and aborts — it cost a retry on each index rebuild in
the field. Doc / invocation only — no skill `description` changed, so no holdout re-seal.

Known broader scope (out of this fix, tracked separately): the plugins' `hooks.json` and
the pre-commit `lint_register` / `run_tests` entries invoke a bare `python` and have the
same failure on that setup.

## [0.4.0] - 2026-06-17

Two changes from the 2026-06-17 triage, both shaped by a fresh-eyes review panel.
Body/doctrine only — neither skill's `description` (the eval-gated trigger surface)
changed, so no holdout re-seal.

### Added

- `feedback-triage`: an **escalation rule** in the ATTACK disposition (step 4) plus a
  matching **"Re-prosing a recurrence"** anti-pattern. When a finding recurred *after*
  a fix already shipped at the same enforcement layer (≥2 post-fix reports) and its
  cause is **mechanically reachable** at the next layer, the promotion moves one rung
  down — prose → required structure → script/gate → hook → linter/CI — instead of
  re-prosing the same advice. Gated so it can't over-mechanize a judgment-bound
  recurrence (a dispatch-timing nudge, a naming call), which takes sharper prose or
  DECLINE, not a forced rung. Cross-references the existing `skill-authoring` rule
  ("a constraint that needs caps to hold needs a gate, not louder prose") so the two
  statements don't drift. (The meta-finding from this round: a class of finding that
  recurs despite shipped prose is signalling the wrong enforcement layer, not weak
  prose — e.g. the strip-on-save trap, fixed at last in the hook.)

### Changed

- `tool-feedback`: **destination resolution** folded into Workflow step 1, replacing
  the assumption that a report always lands in the tool's own repo. A report's
  destination, in precedence, is a dir the user named *this session* (a consolidated
  external sink with per-tool subdirs ⇒ `<sink>/<tool>/`) → the registered feedback
  dir → the tool's own repo; only a **named or registered** dir is resolved, never an
  inferred one (per `2026-06-17-datatools-docs-plugin-remediation-tool-feedback#2`,
  `2026-06-17-debt-engine-tool-feedback#2`). A **redirected write does not relocate
  the recurrence baseline** — when a registered binding exists, step 2 still reads
  *its* index, so a one-off sink can't sever recurrence and resurface settled findings
  (the silent-misroute bug the panel caught). Step 2 now **builds a missing `INDEX.md`
  first** rather than degrading to grep (`2026-06-17-debt-engine-tool-feedback#1`), and
  a tool the user *named* but the session never exercised gets an explicit "named but
  not exercised → no report" line, not a silent omission
  (`2026-06-17-datatools-docs-plugin-remediation-tool-feedback#3`,
  `2026-06-17-v1-publish-wheel-fix-tool-feedback#2`). The persistent-binding registry
  (`#N9c`) stays routed to the user's CLAUDE.md — a `TARGETS.md` under the gitignored
  `docs/feedback/` would not travel.

## [0.3.1] - 2026-06-15

Two watch-item refinements from the backlog; body-only, descriptions unchanged (no
holdout re-seal).

### Added

- `tool-feedback`: a proposal carries its **resolution and referents**, not just its
  question — record the clarification the session validated (or the deciding
  precedent) and name any counted objects, so the downstream lander doesn't re-derive
  or hunt (per `2026-06-09-feedback-skills-021-landing#1`, the prior triage's `#T4`).
- `evaluate-skill`: a boundary note — it evaluates one skill's triggering + output,
  not a whole plugin's end-task outcomes; a plugin-vs-plugin comparison is an
  outcome/task-bank harness (dyno-style), not this single-skill behavioral eval (per
  `2026-06-14-humble-vs-super-run#2`, the `#N7a` watch row).

## [0.3.0] - 2026-06-15

Feedback-loop ergonomics from the carried-forward 2026-06-14 triage backlog (`#T3`,
`#T5`, context-handoff `#T7`) plus the owner-tagging fix from
`2026-06-14-feedback-triage-batch-run`. Doctrine + a new stdlib script; the three
skills' `description` blocks (the eval-gated trigger surfaces) are unchanged, so no
holdout re-seal.

### Added

- `feedback-triage/scripts/build_feedback_index.py` — rebuilds a feedback dir's
  `INDEX.md` (one entry per report + its numbered proposals) so an `extends`-lookup
  is one Read instead of N phrasing-fragile greps (`#T5a`). `tool-feedback` rebuilds
  it on write and reads it in the recurrence check; `feedback-triage` rebuilds it at
  scope. Stdlib-only, unit-tested; the `INDEX.md` output is a generated, gitignored
  local artifact.
- `tool-feedback`: a **standing-directive = asked** branch — an autonomous session
  under a CLAUDE.md "run at session close" mandate treats it as asked and writes,
  instead of emitting an offer no one is present to accept (`#T3a`); and
  **maintaining a registered tool's own repo now explicitly counts as use** (`#T3b`).
- `feedback-triage`: a fan-out **owner-tagging** rule — enumerate each registered
  tool's own skills/components in a digest brief's owner taxonomy so a finding about
  tool X's own skill isn't misrouted (`2026-06-14-feedback-triage-batch-run#1`); a
  **digest-for-handoff** middle path for a tool that owns its triage flow (`#2`); and
  a **read-order convention** for same-wave `-execution`/`-authoring` pairs (`#T5c`).
- `context-handoff`: **state the INTENT behind an adaptable step**, not just the
  procedure — strongest in FORK mode, where an executor resolves novel situations in
  a step's spirit only if the spirit is written down (`#T7`).

### Changed

- `tool-feedback` recurrence check (step 2) now reads `INDEX.md` first, with grep as
  the fallback.

Deliberately not done: a committed `docs/feedback/README.md` (`#T5b`) — craft's
`docs/` is gitignored and its binding cites no format README (unlike keel's), so the
skill's own report template stays the format authority; a gitignored README would
only duplicate and drift.

## [0.2.3] - 2026-06-14

Body-only refinements to `tool-feedback` from the 2026-06-14 feedback batch
(`2026-06-13-dyno-skilleval-design-build-run`, `2026-06-14-humble-vs-super-design`
/ `-run`); the `description` (the eval-gated trigger surface) is unchanged, so no
holdout re-seal.

### Added

- `tool-feedback`: the cache-vs-working-tree note now covers **version skew in
  either direction** — the installed/cached copy can run *behind* the working tree
  (a stale install) or *ahead* of it (a newer install over an older manifest), so
  the manifest version and the executed version can disagree; record which copy you
  actually ran and flag the skew (per
  `2026-06-13-dyno-skilleval-design-build-run#5`, extending the 0.2.2
  working-tree-authoritative note).
- `tool-feedback`: a **README-fallback** rule — if a registered tool's `extras`
  cites a format README that doesn't exist in the tree, fall back to this skill's
  template and note the missing README as a maintainer gap (per
  `2026-06-14-humble-vs-super-design` §Friction, reinforced by `-run`).

## [0.2.2] - 2026-06-13

Two strands land together: body/process fixes from the three-tool digest run
(`2026-06-13-feedback-loop-multitool-run`), and trigger-surface calibration from
the feedback-loop eval remediation (`2026-06-09-feedback-loop-live-eval`,
`2026-06-10-feedback-loop-eval-remediation`).

### Added

- `feedback-triage`: reconcile-shipped (step 2) now also reads `git log` and the
  current source for a component that ships without its own CHANGELOG (an eval
  harness, a scripts dir) — its increments land as commits, so a CHANGELOG-only
  pass reads shipped work as still-open (per
  `2026-06-13-feedback-loop-multitool-run#1`; a triage subagent had filed three
  already-committed eval-harness fixes as open).
- `feedback-triage`: scope (step 1) recognizes a triage doc by a `# Triage —`
  first heading or a filename containing `triage`, not only a `*-triage-*.md`
  glob, so a house naming variant (keel's `<date>-backlog-triage.md`) is not
  silently re-triaged; the dir is listed directly rather than globbed (per
  `2026-06-13-feedback-loop-multitool-run#2`).
- `feedback-triage`: a concurrent-triage guard — note any triage doc already
  dated today at scope, and re-list the dir at emit (step 6) before writing, to
  avoid duplicating a concurrent session's triage (per
  `2026-06-13-feedback-loop-multitool-run#4`, extending
  `2026-06-09-cc-gitattributes-hygiene#2`).
- `tool-feedback`: a note that a skill under development is authoritative in its
  working-tree `SKILL.md`, not the installed/cached copy the `Skill` loader serves
  (per `2026-06-13-feedback-loop-multitool-run#3`).

### Changed

- `tool-feedback` `description`: added a clause targeting the canonical imperative
  ("write a dogfooding feedback report for keel") — the trigger measured as a miss
  (per `2026-06-10-feedback-loop-eval-remediation` Miss "canonical imperative
  0/14", `2026-06-09-feedback-loop-live-eval#3`). It is additive and
  specificity-safe, but the 2026-06-13 re-run shows it still fires 0/3 headless —
  see the eval note below; it reads as a triggering-threshold limit, not a
  description gap.
- `feedback-triage` `description`: negative space added — a governed series' own
  reflections go to the method tool's triage skill (e.g. keel's `keel-triage`),
  not this generic pass (specificity, per
  `2026-06-10-feedback-loop-eval-remediation`).
- `evals/trigger/tool-feedback.json`: swapped the journaling near-miss negative
  for a CHANGELOG/release-notes boundary negative — the spec-mandated boundary
  ("does not write CHANGELOG entries") was untested (per
  `2026-06-09-feedback-loop-live-eval#5`, `2026-06-09-pr9-premerge-gap-disposition#2`).

These are trigger-surface (`description`) and trigger-dataset changes.
`evaluate-skill` was re-run 2026-06-13 (132 spawns, ~$9): **specificity 1.00**
across dev + holdout for both skills (the new CHANGELOG-boundary negative is
correctly rejected). **Recall is inconclusive** — the trigger arm's
flail-to-error rate (~55–65%, the unshipped trigger-arm-damping residual) muddies
it; error-excluded recall is 0.89 (`tool-feedback`) / 0.79 (`feedback-triage`),
and the canonical imperative fires 0/3 (a likely triggering-threshold limit, to
flag as expected-hard rather than chase). Treat recall as provisional until the
harness damps flail.

## [0.2.1] - 2026-06-09

Wording promotions from the feedback-loop skills' first dogfood run, recorded
in `2026-06-09-feedback-skills-first-run` (craft-collection's feedback dir).
Body-only edits: both skills' `description` blocks — the eval-gated trigger
surfaces — are untouched.

### Added

- `feedback-triage`: **Promotion-gate ledger** as a first-class template
  section — the gate shows its work per cluster (cleared on reinforcement /
  BLOCKER-exempt / `watch` / raw, and why), closing with the assertion that no
  singleton non-BLOCKER was promoted; pipeline step 5 now requires it
  (per 2026-06-09-feedback-skills-first-run#1).
- `feedback-triage`: `watch` added to the status vocabulary — the middle
  disposition for an anchored-but-singleton row, parked until a second report
  corroborates it — and the BLOCKER exemption's scope clarified to the
  BLOCKER's own row: sibling rows from the same report need their own ledger
  justification or take `watch` (per 2026-06-09-feedback-skills-first-run#4).
- `feedback-triage`: the cluster-**splitting** rule named as the dual of
  collapsing — split one super-cause into separate clusters when its
  corollaries have distinct homes and distinct concrete fixes
  (per 2026-06-09-feedback-skills-first-run#3).
- `feedback-triage`: first-run base cases stated explicitly — no triage doc yet
  ⇒ the whole corpus is un-triaged (step 1); no last triage ⇒ the
  reconciliation window is the whole CHANGELOG to date (step 2); empty
  `extras` ⇒ the fallback template is authoritative (step 7)
  (per 2026-06-09-feedback-skills-first-run#2).
- `feedback-triage`: the disposition tie-breaker — route by where the fix
  lands, not where the artifact lives (step 4) — and the disk-is-authoritative
  scope note: an invocation-vs-directory discrepancy is resolved in the
  directory's favor and noted under Inputs (step 1)
  (per 2026-06-09-feedback-skills-first-run#7).
- `tool-feedback` + `feedback-triage`: the loop's two ID namespaces documented
  on both sides — report finding IDs (`<file-stem>#<n>`) vs triage promotion
  IDs (`T1a`) — and triage now explicitly follows `extends` chains when
  clustering, making capture-time `extends` refs load-bearing
  (per 2026-06-09-feedback-skills-first-run#5).

### Changed

- evals/README ("Reading the feedback-loop skills' numbers"): holdout
  interpretation note — two of `tool-feedback`'s three holdout positives are
  session-framed by design; if holdout recall drops, suspect those two before
  concluding the description fails to generalize
  (per 2026-06-09-feedback-skills-first-run#8).

Deliberately not in this release: per-task rubric support in the
`evaluate-skill` engine (2026-06-09-feedback-skills-first-run#6) — an engine
schema change, left recorded for a separate initiative.

## [0.2.0] - 2026-06-09

### Added

- `tool-feedback` skill — per-session dogfooding feedback capture for registered
  in-development tools: one report per tool used (design-only use counts), into
  that tool's own feedback directory. Unified format: keel's six sections plus
  severity tags (BLOCKER/HIGH/MED/LOW), phase attribution on misses, stable
  finding IDs on proposals (`<file-stem>#<n>`), capture-time recurrence checks
  ("extends" refs instead of restatements), and an optional cost table. Targets
  bind via a user-supplied `feedback-targets` table (ask once, never hunt).
  Offer-first when self-activated.
- `feedback-triage` skill — the downstream pass: reconcile shipped work first,
  cluster reports by underlying cause (not symptom), assign ATTACK / ROUTE OUT /
  DECLINE dispositions, apply a promotion gate (reinforced ≥2 reports — single-
  report BLOCKERs exempt — specific, actionable), and emit a leverage-ordered
  triage doc with a `proposed/accepted/shipped(version)/declined` status table.
  Defers to tool-registered triage templates (e.g. keel's reflection-triage).
  `/feedback-triage`.

## [0.1.3] - 2026-06-07

### Changed

- `toolkit-awareness`: the description now covers ownership resolution — which
  installed skill owns a given concern (a rubric, a schema, project conventions),
  so a prompt references the owner instead of duplicating it — plus narrower
  inventory questions such as which hooks are configured. Triggers eval: recall
  0.79 (FAIL) → 1.00, with 0.92 on held-out unseen paraphrases and specificity
  1.00.

## [0.1.2] - 2026-06-06

Make `journaling-sessions` output faithful to a structured memory store without
losing its store-agnostic default — every addition below is optional, and with no
`target_store` profile the output is unchanged.

### Added

- Optional `validated:` envelope field. A stress-tested DECISION now emits **both**
  the structured field (which a store filters and weights on) and the in-prose
  `VALIDATED:` marker (for the embedder); previously only the marker existed, so
  every ingested entry was `validated=None`.
- Optional `target_store` profile that binds `author` and `area` to a downstream
  store's existing vocabulary, so entries are not silently orphaned by generic
  scope keys. New `references/store-binding.md`.
- `PATTERN` entry type — the positive mirror of `ANTI_PATTERN`.
- `references/envelope-schema.json` — a versioned (`schema_version` 1),
  machine-readable envelope contract (fields, required set, enum sets) a consuming
  store can conformance-test its parser against.

### Changed

- The prose-only (no-envelope) output branch is now gated on an **explicit** "no
  store" opt-in instead of being inferred; a `target_store` profile makes the
  envelope mandatory.
- Documented `area`/`author` as downstream scope/partition keys, with an enum
  subset rule (matching value **and** case) for stores that strict-parse enums.

## [0.1.1] - 2026-06-05

### Added

- `consolidate-knowledge` skill — the downstream pass that distills many
  `journaling-sessions` entries across sessions into durable, promoted guidance
  (cluster → synthesize → promotion gate → reconcile supersession).
  `/consolidate-knowledge`.
- `review-panel` skill — convene fresh, blind, adversarial reviewer subagents on
  an artifact you've anchored on; neutral brief, structured comparable output,
  synthesis over averaging, a stakes-scaled ladder. Claude Code only; asks before
  firing. `/review-panel`.
- `evaluate-skill` skill — behaviorally evaluate a skill by running it headless
  many times: triggering (recall / specificity), correct-usage (rubric judge),
  and a with/without baseline, each with Wilson 95% CIs. Ships the eval engine in
  `scripts/`. Claude Code only; cost-gated. `/evaluate-skill`.

  These three landed on 2026-06-04, after the initial-release docs were written,
  and shipped in the `0.1.1` tag — recorded here to match.

### Fixed

- Corrected the `repository` URL to `grimaldost/craft-collection` (the previous
  `grimaldo-stanzani` owner did not resolve).

## [0.1.0] - 2026-06-04

Initial release.

- `journaling-sessions` skill — generic core + on-demand references, with an
  automatic internal multi-pass loop (replaces the old manual "do another pass").
- `context-handoff` skill — generalized for any fresh context (new session,
  spawned task, teammate, issue); SUBTASK and FORK modes.
- `toolkit-awareness` skill — live `scan_toolkit.py` inventory + durable guidance
  on referencing the toolkit in prompts; optional inert SessionStart inject hook.
