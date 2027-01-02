# The anchor spec, section by section

The skill body carries the section list, because **the order is the survival
order**. This file carries what each section holds and why, read while
authoring.

The HEAD is bounded and rewritten in place. The TAIL, below the literal
`<!-- anchor:tail -->` marker line, is append-only and stays on disk: the
re-injection hook emits the HEAD only.

## Frontmatter

A short block of `key: value` lines above the HEAD sections. `format: anchor/v1` marks
the file as an anchor and `task:` names the work in one line. The block opens on line 1
with a `---` line and closes with a `---` line, as `/anchor` writes it; `--step` and
`parked:` read nothing from frontmatter that is not fenced this way. There is no step
counter in it: the numbered entries of the Cursor are the count, and a `step:` line left
by an older anchor is ignored. `parked: <what it waits on>` is optional and
opt-in: it marks a track that is deliberately waiting, such as on a review or an outside
answer, rather than dormant. A
parked anchor ranks below every live one, is injected as a short block naming the wait
instead of its HEAD, and is listed by `--list-dormant` under a `parked:` heading, so the
arm-time sweep does not offer to close it. Remove the line to resume the track; a value of
`false`, `no`, `none` or `0` also counts as not parked. Only
the frontmatter counts: a `parked:` line in the body or the TAIL is prose.

## HEAD

### Mission

The anchor has authority over task position only: the cursor. The Mission is a
record that helps the run keep its bearings, not a source of permission.

It holds the goal in a sentence or two, and the owner's authorizations and
instructions that constrain *mechanism* rather than outcome, as dated, literal
quotes with a stable id: a record of what the owner said and when, never a grant
the anchor makes itself. A line such as
`M3 (2026-10-08, owner): "push only after the full suite is green"` can be checked
against the conversation it came from; a line such as `M3: pushing is approved`
cannot, and reads as a permission the anchor issued.

Paraphrase is where an order dies: a substituted mechanism then reads as a
design choice. An undated authorization cannot be told apart from one the
owner has since withdrawn. A reversal of a standing rule is quoted the same way
and names what it supersedes.

A rule that must never be broken belongs in a hook that enforces it, not in the
anchor. The anchor is prose that a summary or a later rewrite can lose. When
such a hook exists, the Mission can name it and what it guards, so the run knows
why a step is refused.

### Cursor

Done / in progress / **next action on resume**: one imperative step plus the
precondition to verify before it, rewritten in place as it mutates. An
unanswered question or approval is armed here for verbatim re-ask after the
reset.

The cursor is the one block guaranteed to survive a cut, so write it to stand
alone: name the next action, its inputs and where to look, with no dependence on
history the cut drops.

The cursor is the section named `Cursor`, else the first heading that mentions one,
a document title last; its subheadings are part of it, those below a title are not.
When it shows nothing, the next heading that mentions one is read. A pointer shows
the text directly below the heading; only without any, the first line of the "Next"
(or "Próximo") subheading, else the highest numbered entry. Over budget, a cursor
that does not fit whole leaves its largest subsections out, by name. `--set-cursor`
refuses a cursor with subheadings.

It holds the **newest two steps** in a run with one track. Older ones fold into
the TAIL at each phase boundary.

An entry is a top-level bullet that opens with its id in brackets, bold or not, plus its
indented lines. With one track, entries are numbered, newest first: `- [N] <text>`. With
several, the Cursor holds one line per track,
`- [<track>] <state> | <next action> | <who acts>`, the next to act first, since the
pointer printed for another session shows that line only (the highest numbered entry instead,
if any), cut at 160 characters; the story of each goes to the TAIL. A number is history that
can be folded, a track name is not. A name starts with a letter or digit, may hold spaces and
no square bracket, and is not `x` or a link's text. An older `Step N` is read as N.

`anchor_inject.py --step <anchor> "<text>"`, for a run with one track, puts
`- [N+1] <text>` on top in one atomic edit, and folds nothing.

`anchor_inject.py --set-cursor <anchor> [id ...]` replaces the section with stdin and, in
the same write, moves to the TAIL each old entry named by id and old text with no id that
the new text does not repeat. A bullet with the same id keeps an entry and replaces its
old text: name the id too to save that below the marker. An old entry neither kept nor
named is refused.

A time comes from the clock and is written in ISO form. A fact about external
state, another session's included, carries the time and the source it was read
from, and is read again before an ask or an act rests on it.

### Resume steps

How a cold reader re-orients: read this file, check the real state (version
control log, the artifact on disk), continue from the cursor.

Then load each skill that the Invariants' **Disciplines in force** line names,
before the first action: a compaction dropped their bodies.

They run somewhere they were not authored, so write them in **absolute paths**:
a relative command does not fail after a restart, it succeeds in the wrong
place. Record the anchor's own absolute path where the environment surfaces it
next turn.

### Invariants

Decisions about the task that a post-compaction turn must not relitigate: the
approach chosen, an alternative rejected and why, a scope cut. They are not
inviolable rules; those go in a hook (see Mission).

The section ends with a **Disciplines in force** line: each skill that governs the
work and the phase it governs, for example
`Disciplines in force: humblepowers:test-driven-development (implementation),
humblepowers:verification-before-completion (before any completion claim)`.
Nothing else on disk records which ones were loaded.

### Parallel tracks

Only when a peer run shares these trees: the other track's anchor path and this
track's never-touch surface, written before any work. A claim about a peer lives
here and never in the Invariants, with the peer's anchor path, which is the first
source to read again. Disclose on every commit that touches shared surface, and
route a cross-track lesson into both anchors.

### In-flight work

Background or async tasks the cursor depends on, kept as first-class cursor state
so each async boundary resumes idempotently. One fixed line per item: what it
is (a subagent, a shell task, a session, a terminal card, an action another party
owes) and its id if any, where its output lands, the command that proves its state, and
what happens next. "Running" is unverified until that command shows a result, and
after a restart every proof is run again. A verdict is quoted from its file, with
the path and the commit it judged. Keep a "do not relaunch over the same output"
guard.

### Last-known-good

The concrete recoverable state: commit hashes, branches and PRs opened, tags
pushed, the files written, the checkpoint reached.

### Plan pointer

Where the full plan lives, so the anchor is no second copy of it.

## TAIL

- **Decisions log** — why the non-obvious calls were made, what was rejected with
  the measurement that rejected it, and what the run got wrong and how it was
  settled.
- **Folded history** — closed phases' one-line outcomes, resolved incidents.

## What the injection does with all this

The hook runs at SessionStart and emits the HEAD of the newest **active** anchor.
An anchor marked done in-content, or one that does not read as an anchor at all,
is de-ranked below live tracks, and the injection names any other open anchors;
the rename to `*.closed.md` is the only signal that stops injection entirely. In a
linked worktree, a copy of an anchor later closed in the main checkout counts as closed,
unless edited since or owned by the starting session. An
anchor untouched for 24h injects as a short pointer: path, title, age, close
command, and the cursor it still asserts. The exception is the session that last
wrote that anchor: it comes back to its own track, so it gets the HEAD with a line giving
the anchor's age, and the log record still reads `stale: true`.

Each write of an open anchor through Write, Edit or MultiEdit records the writing
session in `.claude/anchors/.owners.json` (filename to session id; `--step` and
`--set-cursor` leave it as it is, and a rename to `*.closed.md` drops the entry). Among anchors
that are anchor-shaped, not done and not parked, one the starting session wrote
last ranks first, ahead of a newer one, so two tracks sharing a directory each get
their own back. A session with a session id that wrote none of the open anchors, a
new session or a restart after a crash, gets a pointer in place of the HEAD: path,
title, the session that last wrote it, the cursor's newest line, an instruction to
read the file if this session is resuming that track, and the close command. It carries
no age and no STALE word: the anchor is current, only not this session's. A session
whose own anchor is open, a payload with no session id and an anchor with no owner record
get the injection they got before; for another session a stale or parked anchor keeps its
tier plus one line naming the owner. `--list-dormant` ends each line of an anchor with an owner record
with `owner: <session id>`.

Over budget, the hook reserves the cursor section and then spends what is left
top-down on whole sections, naming what it dropped. So a section's position is
its priority for everything except the cursor.

Measure a draft before it ships:

```
python <plugin>/skills/compaction-survival/scripts/anchor_inject.py --head-fit <anchor>
```

It prints, in characters (the unit the hook spends), the head's size against the
budget, each section's size, the Cursor's longest entry by id, and what would be
reserved or dropped.

A file in `anchors/` is treated as an anchor when it carries a
`format: anchor/...` frontmatter line or a cursor section. One with neither is
de-ranked below every real anchor and named as "not an anchor" in the warning
line; it is still injected if nothing else is open.
