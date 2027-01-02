# feedback-triage mechanics — folded detail

Edge-case mechanics behind the SKILL.md pipeline. The body carries the rules;
this file carries the why and the rare-path detail.

## Triage-doc detection — why H1-only, never the filename

A doc counts as a triage doc (a loop OUTPUT, excluded from inputs) only if its
first heading starts with `# Triage` — the same rule `build_feedback_index.py`
applies. A filename test misclassifies in both directions:

- legitimate INPUT reports whose slug mentions triage: a tool-feedback report
  *about* the `feedback-triage` tool itself, or a `<date>-triage-round-<tool>`
  wave slug — both open with a `# <tool> feedback` H1 and must be indexed
  (observed: 7 `triage-round-*` reports plus `2026-06-14-feedback-triage-batch-run.md`
  silently dropped by the old filename filter);
- house variants that ARE triage docs without the standard slug: keel's
  `<date>-backlog-triage.md` still counts because its H1 opens `# Triage —`.

A digest-for-handoff (step 8) is another loop OUTPUT and is detected the same way:
its H1 opens `# Digest` or `# New-findings digest` (at most two words before
`digest`). The filename test it replaced dropped every report whose slug contained
`digest`, a real report whose slug ended `-structural-digestion` among them.

## Route-outs are delivered, not recorded

A ROUTE OUT used to be a line in this tool's triage doc, which the target tool's
own loop never reads, so a routed finding left one loop without entering the
other. A route-out now ships with its report: a short tool-feedback-format file
written into the target's registered feedback dir (the finding, its evidence ids,
and the triage doc it came from), and the routed row names that file's path,
absolute or relative to the target's `feedback_dir`. `triage_audit.py coverage`
reads three shapes as routed rows: an entry under `## Routed out` (a list item
with its sub-items, a table row, or a line opening with an id and holding an
arrow; `###` subheadings stay inside the section, and one opening "Nothing" or
"None" routes nothing), a cluster heading whose disposition says ROUTE OUT, with
its body to the next heading, and a row of any id prefix whose status opens
"routed". A relative path is tried against the feedback dir of each registered
target the row names, or of every registered target when it names none. A heading
or a status row that names no existing report is delivered by an entry that does:
one opening with its cluster's id (`T4`) or citing `(cluster T4)`; for a row, its
own id too, and a cluster's entry delivers only the rows of the tool it goes to.
A heading also takes an entry opening with a row's id (`T4a`). A row with no
delivery fails coverage.

## Later passes — the delta form

A pass over a corpus that already has a baseline triage doc emits a NEW doc,
never an edit of the baseline — two sessions editing one status table clobber
each other, and an edited baseline erases the audit trail. The delta doc:

- lists only the new reports under **Inputs**;
- states that it supersedes the prior promotion table as the status of record;
- carries a consolidated current-backlog table — every open row, its current
  status, and which pass set it; paste the output of `triage_audit.py open-rows
  --table <dir>` rather than write the table by hand, and edit the status of each
  row this pass moves (the next section says how it is read back);
- continues the baseline's cluster-ID namespace (a baseline ending at T4 makes
  the next new cluster T5), so statuses track across passes.

One new report over a baseline is a valid delta pass — statuses move and watch
rows get their corroboration. "Nothing to cluster" prohibits only a corpus of
one with no baseline.

## How `open-rows` reads a row

A row's status is the cell under the table's `status` header, or under a header that
has the word (`new status`); a table with no header line is read by its last cell. A
table whose header names no status column declares no row, so a table of decisions or
of evidence can cite a row id without moving the row. A table of decisions with a
`status` column is read as rows, and `accepted` is an open status: head that column
`outcome`. Ids and statuses are read through backticks and bold.

The promotion comes before the status, and one column states the status. A table with a
`promotion` or a second status column (`status` and `new status`) after the status is
refused: stderr names the doc, and the rows of that table neither open nor close
anything. A status that comes first is refused only when a later column is named
`promotion`. Put the columns in that order, or keep the new status alone, and run again.

Where an id names one row for good, a later statement of the id moves that row however
it is worded: `T` from 67 on in craft-collection's folder, and `E`, `Q`, `SW` and `W`
in keel's. The folder is known by its own name, `craft-collection` or `keel`.
Everywhere else an id can be minted twice, so a row is its id with its wording, and a
reworded row is a second row.

A backlog line, one with cells after its status or none before it, is matched to the
row it carries by its promotion (whole, or as `--table` cuts it), then by the doc its
`set by` names, whole or by its full date (`2026-10-06`), then, when it states no promotion, by being the only open row of that
id. It changes that row when its status is another; a bare `unchanged` or `carried`, or
the beginning of the status already there changes nothing, and neither does the status
the row had before this doc: a pasted line left as printed never undoes a row that
another table of the doc moves, and stderr does not name it; to reopen a row in the
doc that closed it, qualify its status (`proposed - reopened`). Rows are read in
document order, so an addendum has the last word. The one exception is a backlog line
tied to no known row by its promotion or its `set by`, above a table that states a new row of the same id: it waits for that
row, since an outcome table on top of a doc speaks of the rows below it.

`shipped`, `declined`, `superseded`, `routed` and `closed` close a row. An open row
whose new status opens with none of these and with no open status (`partially shipped`,
`passed`, `promoted`) stays open with its earlier status, and the line is not read. A row
first stated with such a status is not listed, and its line is not read either.

stderr counts by doc the table rows that were not read and prints their ids, each once,
with a list or a range in one cell (`T7a/b`, `T1a-c`, `B18-B26`) spelled out: those with
an unknown status or none, several ids in one cell, an open status in a table that names
no status column (a closing one there is not noted), and a backlog line that could be
more than one row or whose promotion is that of no known row. An id that a later
statement reads, in the same doc or a later one, is left out. What remains is read by eye. One limit is kept: where an
id can be minted twice, any later row of that id takes the line out of the note, even
when it is another row.

## Why step 2 checks the checkout, and step 5 checks the row set

Both are readings a pass used to perform from memory and got wrong.

**A stale checkout.** Three passes in one month reconciled against trees 4, 29
and 2 commits behind their remotes. The 29-commit one was a full release behind
with a remote-tracking ref 16 days stale, so even `git log origin/main` lied
until a fetch; the 4-commit one sat at 0.2.0 while the field-exercised version
was 0.3.0, and it was caught only because a report named a version the manifest
did not have. Every shipped-or-absent verdict taken against such a tree is wrong
in the same direction, and the doc that results becomes the status of record for
passes that follow.

**An unbuilt promoted row reads as an absent home.** Grounding against source
answers "is the mechanism there?" and cannot answer "was this already decided?"
A pass verified — correctly — that a skill had no environment-traps section and
DECLINED three findings for want of a home, when that note had been a promoted
row for five weeks and a prior baseline had already re-verified it absent. The
same corpus had a whole document's rows never carried into the next doc at all.
The row set is the only thing that answers the second question, so it is read,
not recalled.

## Concurrent sessions on one corpus

If another session may be triaging the same corpus: at scope, note any triage
doc already dated today; at emit, re-list the dir — if a triage doc covering the
same corpus appeared since scope, reconcile with it (fold or extend) instead of
emitting a competing duplicate. Two same-day triage docs over one corpus split
the status ledger and both go stale.

## Fan-out digest subagents — the owner taxonomy

When a multi-tool corpus is digested by per-tool subagents, the brief's owner
taxonomy must enumerate **each registered tool's own skills/components**, not
just describe the tools. A finding about tool X's own skill is otherwise
misrouted to whichever tool the brief described in most detail (observed: a
retired-engine skill finding mistagged as craft-collection's because the brief
detailed craft and only named the retired engine).

## A corpus split across several passes in one round

A large backlog is sometimes triaged by scope rather than all at once — a
cross-cutting pass first, then one pass per component. The delta form above
assumes one pass per baseline and misfires here in two ways.

**The consolidated backlog belongs to the LAST pass of the round.** If every
partial pass carries "every open row, its current status, and which pass set it",
the round ends with three competing status ledgers over one backlog — the
orphaning failure the consolidated table exists to prevent, in a new form. An
earlier partial pass reconciles only the rows it touches and says so; it names
the pass that owes the consolidation.

**A forwarded report stays un-triaged.** `## Inputs` doubles as the pass's input
list and as its coverage claim, and those separate the moment a pass forwards.
The coverage parser credits every known stem named anywhere in that section,
prose included, so naming a report there closes it — and a report closed by a
pass that did not disposition its findings vanishes from the next pass's input
list. Name only what the pass closes; a report with any forwarded finding is
named under a different heading and reappears as un-triaged, which is correct
even though it means the later pass re-reads a report this one partly used.
Prefer that overlap: it costs a re-read, where the alternative costs a finding.

**Observed.** A cross-cutting pass over 6 of 29 reports named two
un-dispositioned reports inside `## Inputs` while explaining why they were out of
scope. Both were credited as covered and left `### Untriaged`. The step-7 rebuild
caught it — the just-triaged check reads the same list from the other direction.
