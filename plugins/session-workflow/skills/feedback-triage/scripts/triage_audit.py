#!/usr/bin/env python3
"""Audit a triage corpus: assert a doc's coverage, and read the open-row set.

Two readings a triage pass currently performs from memory, and gets wrong.

**coverage** -- every finding of every report a doc names under `## Inputs` must
appear in that doc under some disposition. The section doubles as the input list
and as the coverage claim, so an author who names a report there has closed it;
if the doc never dispositions its findings, they leave the loop by omission. Two
consecutive passes shipped drafts with exactly that defect and both were caught
by luck: once by a step-7 rebuild written to catch the opposite failure, once by
a reader noticing an unrelated line. The most recent pass asserted coverage by
hand across seventeen reports against 1,238 indexed findings.

coverage also fails a ROUTE OUT that was never delivered. A routed finding leaves
this tool's loop, so it is closed only when a report exists in the target's
feedback dir: each routed row names that report's path, absolute or relative to
the registered `feedback_dir` of a target the row names (every registered dir
when it names none; `$FEEDBACK_TARGETS_FILE`, else
`~/.claude/feedback-targets.toml`), and a row none of whose paths exists fails.
A routed row is an entry under `## Routed out` (a list item with its sub-items, a
table row, or a line that opens with an id and holds an arrow; one that opens
"Nothing" or "None" routes nothing), a cluster heading whose disposition says ROUTE
OUT (with the body up to the next heading), or a row of any id prefix whose status
opens "routed" or "route out". A heading or a status row may instead be delivered
by an entry of its cluster. Route-outs used to be recorded in the triage doc only,
where the target's own loop never reads them.

**open-rows** -- every promotion row any triage doc has ever proposed, with the
status the newest doc gives it. Rows orphan: a whole document's rows were never
carried into the next doc and four sat unbuilt for five weeks, and a later pass
DECLINED three findings for want of a home that was already a promoted row it
could not see. Grounding against source answers "is it there?"; it cannot answer
"was this already decided?", and only the row set can. `--table` prints the same
rows as a Markdown table (id, promotion, home, status, set by) to paste into a
triage doc: a pasted row restates its row, so it changes nothing until its status
is edited. A row that opens with an id and cannot be read, or matched to the row it
means, leaves that row as it was, and stderr names its id unless a later statement of
the id is read. In a table with no `status` column only an open status is noticed so.

`coverage --emit` prints the checklist of a doc's Inputs. With `--untriaged` it
prints that checklist for every report no triage doc's Inputs or addendum covers,
so the list exists before the next doc does.

    python triage_audit.py coverage [--emit] <triage-doc> [feedback-dir]
    python triage_audit.py coverage --emit --untriaged <feedback-dir>
    python triage_audit.py open-rows [--table] [feedback-dir]

Exit 0 when clean, 1 on findings (coverage) -- open-rows is a read and exits 0
unless the corpus cannot be read. Stdlib only.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_feedback_index import (
    _is_report,
    _is_triage_doc,
    extract_inputs_coverage,
    extract_proposals,
    extract_section_bullets,
)

# A promotion row in a cluster table: `| T58a | ... | ... | ... | proposed |`.
# A row id is one to four capital letters, digits and an optional lower-case
# letter; report finding ids are a different namespace and are deliberately not
# matched here. An id and a status are read through the backticks and asterisks
# around them.
#
# A status is free text after its first word. A narrower character class
# dropped every QUALIFIED status -- `watch - pending a second measurement` -- which
# is the exact shape the skill's own `watch` rule asks for ("a row whose sole
# evidence is one measured wave names the replication it is pending"). A reader
# of open rows that silently loses the rows most likely to be forgotten is worse
# than no reader at all.
_ROW_ID = re.compile(r'([A-Z]{1,4})(\d+)([a-z]?)')
# One more id of a cell that names several: `, T8`, `/b`, `-T7c`, `-c`.
_NEXT_ID = re.compile(r'\s*([,/+&\u2013\u2014-])(?:\s*([A-Z]{1,4}\d+))?([a-z]?)\b')
_LEAD = re.compile(r'[`*]+')
_OPEN_STATUSES = ('proposed', 'watch', 'accepted', 'waiting')
_TABLE_RULE = re.compile(r'^\|[\s:|-]+\|$')
_CELL_BREAK = re.compile(r'(?<!\\)\|')
_SAME = re.compile(r'same\b', re.IGNORECASE)
# `unchanged`, or `carried - watch`: the status is the one after it, else the last one set.
_REPEATS = re.compile(r'(?:unchanged|carried)\b[^\w`*]*', re.IGNORECASE)
_STATUSES = (*_OPEN_STATUSES, 'shipped', 'declined', 'superseded', 'routed', 'closed')
_CELL_LIMIT = 160  # the most characters a cut cell of `--table` holds
_CUT_MARK = ' ...'
_USAGE = (
    'usage: triage_audit.py {coverage [--emit] <doc> [feedback-dir] | '
    'coverage --emit --untriaged <dir> | open-rows [--table] [feedback-dir]}'
)


class Row(NamedTuple):
    """One statement of a row in one triage doc."""

    row_id: str
    description: str  # the middle cells verbatim; never displayed, only compared
    status: str  # empty for `unchanged`
    promotion: str  # the first cell after the id
    home: str | None  # what the row's own table states; None when it states none
    setters: tuple[str, ...]  # the cells after the status: `set by`, `origin`, a note
    restates: bool  # a backlog line: cells follow the status, or nothing comes before it


class OpenRow(NamedTuple):
    row_id: str
    status: str
    doc: str
    promotion: str
    home: str


def report_stems(feedback_dir: Path) -> list[str]:
    return sorted(p.stem for p in feedback_dir.glob('*.md') if _is_report(p))


def finding_ids(report: Path) -> list[str]:
    """Every finding id a report declares: numbered proposals and the section
    stubs the capture and triage skills sanction as `extends` targets."""
    text = report.read_text(encoding='utf-8', errors='replace')
    ids = [f'{report.stem}#{p.number}' for p in extract_proposals(text)]
    # The section sign is part of the finding-id format the index defines and
    # matches on, so it cannot be substituted; main() forces UTF-8 on stdout for
    # the same reason anchor_inject.py does.
    sep = ' §'  # ascii-ok: index finding-id format
    ids += [f'{report.stem}{sep}{s.section}' for s in extract_section_bullets(text)]
    seen: set[str] = set()
    out = []
    for ref in ids:
        if ref not in seen:
            seen.add(ref)
            out.append(ref)
    return out


def uncovered(doc: Path, feedback_dir: Path) -> tuple[list[str], list[str]]:
    """(stems the doc claims to close, finding ids it never mentions)."""
    text = doc.read_text(encoding='utf-8', errors='replace')
    stems = extract_inputs_coverage(text, report_stems(feedback_dir))
    missing = []
    for stem in stems:
        for ref in finding_ids(feedback_dir / f'{stem}.md'):
            # A doc may write the id with or without backticks, and may compress
            # a section ref. Match the whole id; the coverage claim is exact by
            # design, because a fuzzy match is how a stem fragment reads as
            # covered when nothing dispositioned it.
            if not re.search(rf'{re.escape(ref)}(?!\d)', text):  # `#1` is not in `#10`
                missing.append(ref)
    return stems, missing


def _cells(line: str) -> list[str]:
    """The cells of a table line, split on unescaped pipes; an escaped one stays."""
    cells = _CELL_BREAK.split(line)[1:]
    if cells and not cells[-1]:
        cells.pop()
    return [cell.strip() for cell in cells]


def _plain(cell: str) -> str:
    """A cell without the backticks and asterisks it opens with, nor what closes them."""
    lead = _LEAD.match(cell)
    if not lead:
        return cell
    text = cell[lead.end() :]
    for mark in re.findall(r'`+|\*+', lead.group()):
        text = text.replace(mark, '', 1)
    return text.strip()


def _leading_ids(cell: str) -> tuple[str, ...]:
    """The ids a cell opens with: one, a list (`T7a/b`, `T1a, T2`), a range (`T1a-c`,
    `B8-B11`) or a mix."""
    text = re.sub(r'[`*]', '', cell).strip()
    match = re.match(rf'{_ROW_ID.pattern}\b', text)
    ids = [match.group()] if match else []
    while match and (match := _NEXT_ID.match(text, match.end())):
        mark, stem, letter = match.groups()
        if not stem and not letter:
            break
        prefix, number, first = _id_parts(ids[-1])
        last = (stem or f'{prefix}{number}') + letter
        if mark in ',/+&':
            ids.append(last)
        elif _id_parts(last)[:2] == (prefix, number):
            ids += [
                f'{prefix}{number}{chr(n)}'
                for n in range(ord(first or '`') + 1, ord(letter or '`') + 1)
            ]
        elif _id_parts(last)[0] == prefix and not first and not letter:
            ids += [f'{prefix}{n}' for n in range(number + 1, _id_parts(last)[1] + 1)]
        else:
            break
    return tuple(ids)


def rows_in(doc: Path) -> list[Row | tuple[str, ...]]:
    """The rows a triage doc declares, in document order, and among them the ids of each
    table row that opens with an id and cannot be read: several ids in one cell, an empty
    status, or an open status under no status header.

    The status is the cell under the header that has the word (`status`, `new status`),
    or the last cell of a table with no header. A table whose header names no status is
    one of decisions or of evidence: it declares no row. One that names a promotion or a
    second status after the status is refused aloud: which cell says what is a guess.

    `description` is the row's own middle cells (proposed promotion, fix shape,
    home) verbatim -- it is never displayed, only compared, so a row reused under
    the same id can be told apart from a genuine restatement of the same row
    (T94b). `home` is the cell under a `home` header of the row's table, never
    the row's status; a cell that opens with `same` takes the nearest home stated
    above it in that table."""
    out: list[Row | tuple[str, ...]] = []
    lines = [raw.strip() for raw in doc.read_text(encoding='utf-8', errors='replace').splitlines()]
    size = 0  # table lines so far
    for n, line in enumerate(lines):
        if not line.startswith('|'):
            size = 0
            continue
        size += 1
        if size == 1:
            names, worded, above, refused = None, [], None, False
        elif size == 2 and _TABLE_RULE.match(line):
            names = [_plain(name).lower() for name in _cells(lines[n - 1])]
            worded = [i for i, name in enumerate(names) if 'status' in name]
            refused = bool(worded) and any(
                'promotion' in name or 'status' in name for name in names[worded[0] + 1 :]
            )
            if refused:
                print(
                    f'{doc.stem}: a table was not read: the promotion comes before the status, '
                    'and one column states the status',
                    file=sys.stderr,
                )
            continue
        cells = _cells(line)
        if refused or not cells:  # a line that is only `|` has none
            continue
        # Rows are written one cell short with the status still last.
        last = names is None or worded == [len(names) - 1]
        at = len(cells) - 1 if last else worded[0] if worded else None
        home_at = names.index('home') if names and 'home' in names else len(cells)
        # A row one cell short would otherwise state its status as its home.
        home = cells[home_at] if home_at < len(cells) and home_at != at else ''
        if _SAME.match(home):
            home = above and (above if home.lower() == 'same' else f'{above} ({home})')
        elif home.lower() in ('', 'unchanged'):
            home = None
        else:
            above = home
        ids = _leading_ids(cells[0])
        if not ids:
            continue
        if at is None:
            if any(_plain(c).lower().startswith(_OPEN_STATUSES) for c in cells[1:]):
                out.append(ids)
            continue
        row_id = _plain(cells[0])
        status = _plain(cells[at]) if 0 < at < len(cells) else ''
        if not status or not _ROW_ID.fullmatch(row_id):
            out.append(ids)
            continue
        status = _plain(_REPEATS.sub('', status, count=1)) if _REPEATS.match(status) else status
        middle, setters = cells[1:at], tuple(cells[at + 1 :])
        promotion = middle[0] if middle else ''
        restates = bool(setters) or not middle
        out.append(Row(row_id, ' | '.join(middle), status, promotion, home, setters, restates))
    return out


# Where row ids are known to be unique, by feedback folder and id prefix, and from
# which number. craft-collection's triage passes minted a local `T1a`, `T2a`, ...
# per doc until T67; from T67 on the numbering is shared, so an id is one row
# however a later doc words it. keel's `E`, `Q`, `SW` and `W` ids name one row
# each from the first. Every other pair keeps the (id, description) keying, `T`
# outside craft-collection among them: losing an open row in silence is worse than
# listing one twice.
_UNIQUE_IDS_FROM = {
    'craft-collection': {'T': 67},
    'keel': {'E': 0, 'Q': 0, 'SW': 0, 'W': 0},
}


def _id_parts(row_id: str) -> tuple[str, int, str]:
    """(prefix, number, letter) of a row id: how rows are keyed and sorted."""
    match = _ROW_ID.fullmatch(row_id)
    return match.group(1), int(match.group(2)), match.group(3)


def _repeated(status: str, earlier: str) -> bool:
    """The status says nothing new: it is the earlier one or its beginning. Backlog
    tables cut a long status, with `...` and without."""
    return earlier.startswith(status.rstrip('`').removesuffix('...').rstrip())


_Key = tuple[str, str]


def _tied(row: Row, own: _Key, lineages: dict[_Key, OpenRow]) -> list[_Key]:
    """The known rows a backlog line names by more than its id: the one of its own key,
    else the ones with its promotion (whole, or as `--table` cuts it), else the ones
    last set by the doc that a cell after its status names, whole or by its full date."""
    if own in lineages:
        return [own]
    known = [(key, lineages[key]) for key in lineages if key[0] == row.row_id]
    told = [key for key, r in known if row.promotion in (r.promotion, _cut(r.promotion))]
    cells = map(_plain, row.setters)
    setters = tuple(cell for cell in cells if re.match(r'\d{4}-\d\d-\d\d\b', cell))
    named = [key for key, r in known if r.doc.startswith(setters)]
    return [key for key in told if key in named] or told or named


def _restated(row: Row, own: _Key, lineages: dict[_Key, OpenRow]) -> _Key | None:
    """Which row a backlog line restates where ids are not unique: the one it is tied to
    (`_tied`), else, when it states no promotion, the only open one of its id. Its own
    key when no row of its id is open. None when it could be several, or when the
    promotion it states is that of no known row: closing the only open row of the id
    would lose another row's."""
    known = [key for key in lineages if key[0] == row.row_id]
    found = _tied(row, own, lineages)
    if not found and not (known and row.promotion):
        found = [key for key in known if _is_open(lineages[key])] or [own]
    if len(found) == 1:
        return found[0]
    return next((key for key in found if _repeated(row.status, lineages[key].status)), None)


def _is_open(row: OpenRow) -> bool:
    return row.status.lower().startswith(_OPEN_STATUSES)


def _read_open_rows(feedback_dir: Path) -> tuple[list[OpenRow], dict[str, list[tuple[str, ...]]]]:
    """Every row still open, sorted by prefix, then number, then letter; and, by doc,
    the ids of each table row that opens with an id and moved nothing though it may mean
    to: not read (`rows_in`), matched to no row or to several (`_restated`), or with a
    status that opens with no known word. An id that a later statement reads is left
    out, or the few that nobody reads are lost among them.

    A row's identity depends on how its id was minted. In the craft-collection
    namespace, ids are globally unique from T67 on (`_UNIQUE_IDS_FROM`, which
    also lists keel's `E`, `Q`, `SW` and `W`): the id alone names the row, so a
    later doc that restates it under shorter or reworded text, or a doc that
    states it twice, updates that one row and the newest status wins -- the rule
    the delta form states in prose ("a row named in a table below takes the status
    given here"). Keyed by description there, every rewording was a separate
    lineage and the older, open one never closed (T94c; measured: 426 open lineages in
    a corpus whose real open set is far smaller). One exception, id-keyed mode only: a
    later statement whose status begins `superseded` and names no successor id does not
    overwrite an existing lineage, because a row superseded for an old wording only is
    not closed; `superseded by T263a` closes it (T309b).

    Below that cut, and in every other feedback dir, each triage pass re-minted
    its own local `T1a`, `T2a`, ... -- so the same bare id can name two unrelated
    rows from two unrelated docs, not one row restated. Keying purely by id let a
    later doc's unrelated row silently replace an earlier doc's still-open one
    (T94b; measured: 2026-06-09 and 2026-06-13's distinct, both-`proposed` T1a
    rows were both hidden behind 2026-07-23's T1a). There a row is tracked per
    (id, description): the same id with the same description is one row and the
    later status wins; a changed description under a repeated id is read as a
    distinct row, set by whichever doc most recently stated it, rather than
    assumed to be a reworded carry. That doubt is left for the reconciliation
    read rather than resolved by guessing here. A backlog line -- cells after the
    status, or none before it -- carries a row that has been stated: it goes to that
    row (`_restated`), and changes it only when its status is another.

    A row's home is what the statement that set its status says; where that one
    states none, the newest earlier statement of the row that does; else `-`."""
    unique_from = _UNIQUE_IDS_FROM.get(feedback_dir.resolve().name, {})
    successor = re.compile(rf'\b(?:{"|".join(unique_from)})\d+[a-z]?\b')
    lineages: dict[_Key, OpenRow] = {}
    unread: list[tuple[int, str, tuple[str, ...]]] = []  # (when, doc, ids)
    read: dict[str, int] = {}  # when a statement of each id was last read
    when = 0

    def is_unique(row: Row) -> bool:
        prefix, number, _ = _id_parts(row.row_id)
        return prefix in unique_from and number >= unique_from[prefix]

    def key_of(row: Row) -> _Key:
        return (row.row_id, '' if is_unique(row) else row.description)

    for doc in sorted(p for p in feedback_dir.glob('*.md') if _is_triage_doc(p)):
        before = dict(lineages)
        # Document order, so an addendum has the last word; but an outcome table on top of
        # a doc speaks of the new rows below it, so its lines wait for them.
        lines = list(enumerate(rows_in(doc)))
        minted = {
            row.row_id: at
            for at, row in reversed(lines)
            if isinstance(row, Row) and not row.restates and key_of(row) not in lineages
        }
        placed = []
        for at, row in lines:
            if isinstance(row, Row) and row.restates and not _tied(row, key_of(row), lineages):
                at = max(at, minted.get(row.row_id, 0) + 0.5)
            placed.append((at, row))
        for _, row in sorted(placed, key=lambda item: item[0]):
            when += 1
            if not isinstance(row, Row):
                unread.append((when, doc.stem, row))
                continue
            key: _Key | None = key_of(row)
            if row.restates and not is_unique(row):
                key = _restated(row, key_of(row), lineages)
            earlier = lineages.get(key)
            status = row.status.lower()
            known = status.startswith(_STATUSES)
            # No known word: not known to close an open row, nor to open one.
            if key is None or (not known and (status or not earlier)):
                unread.append((when, doc.stem, (row.row_id,)))
                continue
            read[row.row_id] = when
            # A pasted line left as printed says what the row said, or what it said before
            # this doc: it does not undo the table beside it that moves the row.
            told = [r.status for r in (earlier, before.get(key)) if r]
            if earlier and (
                not known
                or (row.restates and any(_repeated(row.status, was) for was in told))
                or (
                    is_unique(row)
                    and status.startswith('superseded')
                    and not successor.search(row.status)
                )
            ):
                continue
            home = row.home or (earlier.home if earlier else '-')
            promotion = row.promotion or (earlier.promotion if earlier else '-')
            lineages[key] = OpenRow(row.row_id, row.status, doc.stem, promotion, home)
    note: dict[str, list[tuple[str, ...]]] = {}
    for at, stem, ids in unread:
        lost = tuple(row_id for row_id in ids if read.get(row_id, 0) < at)
        if lost:
            note.setdefault(stem, []).append(lost)
    return sorted(
        filter(_is_open, lineages.values()),
        key=lambda r: (_id_parts(r.row_id), r.status, r.doc),
    ), note


def open_rows(feedback_dir: Path) -> list[tuple[str, str, str]]:
    """(row id, latest status, the doc that set it) for every row still open, as
    `_read_open_rows` keys and sorts them."""
    return [(r.row_id, r.status, r.doc) for r in _read_open_rows(feedback_dir)[0]]


def untriaged_stems(feedback_dir: Path) -> list[str]:
    """Stems of the reports no triage doc's Inputs or addendum covers. Read from
    the docs themselves: an INDEX.md on disk may be stale."""
    stems = report_stems(feedback_dir)
    covered: set[str] = set()
    for doc in feedback_dir.glob('*.md'):
        if doc.name.lower() != 'index.md' and _is_triage_doc(doc):
            text = doc.read_text(encoding='utf-8', errors='replace')
            covered.update(extract_inputs_coverage(text, stems))
    return [stem for stem in stems if stem not in covered]


def cmd_emit(doc: Path, feedback_dir: Path) -> int:
    """Print the coverage checklist for a doc's Inputs, ready to annotate.

    The claim has to carry FULL finding ids to be checkable -- `uncovered`
    matches whole ids, so an abbreviated one reads as undispositioned. Sixty-one
    ids is not something to retype from memory, which is how the hand-written
    version came to be unverifiable, so the list is read out of the index
    instead."""
    text = doc.read_text(encoding='utf-8', errors='replace')
    stems = extract_inputs_coverage(text, report_stems(feedback_dir))
    for stem in stems:
        for ref in finding_ids(feedback_dir / f'{stem}.md'):
            print(f'- `{ref}` -> ')
    return 0


def cmd_emit_untriaged(feedback_dir: Path) -> int:
    """The `--emit` checklist for every uncovered report. One that declares no
    finding still gets a line, or it would be left out of the next Inputs."""
    stems = untriaged_stems(feedback_dir)
    if not stems:
        print('No untriaged report: every report is covered by a triage doc.')
        return 0
    for stem in stems:
        lines = [f'- `{ref}` -> ' for ref in finding_ids(feedback_dir / f'{stem}.md')]
        print('\n'.join(lines or [f'- `{stem}` declares no finding -> ']))
    return 0


_TARGET_HEADER = re.compile(r'^\s*\[targets\.([^\]]+)\]\s*$')
_FEEDBACK_DIR = re.compile(r'^\s*feedback_dir\s*=\s*[\'"](.+?)[\'"]\s*$')
_FENCE = re.compile(r'^\s*(```|~~~)')
_ROUTED_SECTION = re.compile(r'^##\s+routed\s+out\b', re.IGNORECASE)
# ROUTE OUT is an item of the heading's parenthesis, alone, first or after `+ ; , &`
# (`(ROUTE OUT -> keel; 1)`, `(ATTACK + ROUTE OUT; 3)`, `(HIGH; **routed out**)`); a cause
# or a section title that says "routed out" in prose is not a routed row (T411b).
# Read by `_is_route_out_heading` in one pass: a single regex over the whole heading
# backtracked exponentially on a run of `*` (CodeQL py/redos).
_CLUSTER_HEADING = re.compile(r'#{3,4}\s')
_ITEM_SEPARATOR = re.compile(r'[+;,&]')
_ITEM_LEAD = re.compile(r'[\s*]+|an?\s', re.IGNORECASE)  # bold markers, spaces, an article
_ROUTE_OUT_ITEM = re.compile(r'route[ds]?[\s-]+out\b', re.IGNORECASE)
_ROUTED_STATUS = re.compile(r'^rout(?:ed|e)[\s-]+out\b|^routed\b', re.IGNORECASE)
_NOTHING_ROUTED = re.compile(r'^[-*\s]*(?:nothing|none)\b', re.IGNORECASE)
_LIST_MARKER = re.compile(r'^(?:[-*+]|\d+[.)])\s+')
_ARROW = re.compile(r'->|\u2192')
# Path candidates in a row: a backticked span, a markdown link target, or a bare
# token ending in `.md`. A finding id or a prose word is never a path (no `.md`,
# no separator), so it is never tried.
_CANDIDATE = re.compile(r'`([^`\n]+)`|\]\(([^)\s]+)\)|(\S+\.md)\b')


def registered_feedback_dirs(targets: Path | None = None) -> dict[str, Path]:
    """{target name: feedback dir} from the feedback-targets file, line-parsed as
    the tool-feedback nudge parses it (no TOML library needed)."""
    if targets is None:
        override = os.environ.get('FEEDBACK_TARGETS_FILE')
        targets = Path(override) if override else Path.home() / '.claude' / 'feedback-targets.toml'
    out: dict[str, Path] = {}
    name = None
    try:
        lines = targets.read_text(encoding='utf-8').splitlines()
    except OSError:
        return {}
    for line in lines:
        header = _TARGET_HEADER.match(line)
        if header:
            name = header.group(1).strip()
            continue
        found = _FEEDBACK_DIR.match(line) if name else None
        if found:
            out[name] = Path(found.group(1))
    return out


def _is_route_out_heading(heading: str) -> bool:
    """A `###`/`####` heading one of whose parenthesis items names a route-out. An
    item is the text after a `(`, up to the next parenthesis, split on `+ ; , &`;
    its leading `*`, spaces and articles are skipped. Linear in the heading."""
    if not _CLUSTER_HEADING.match(heading):
        return False
    for chunk in heading.split('(')[1:]:
        for item in _ITEM_SEPARATOR.split(chunk.split(')', 1)[0]):
            pos = 0
            while lead := _ITEM_LEAD.match(item, pos):
                pos = lead.end()
            if _ROUTE_OUT_ITEM.match(item, pos):
                return True
    return False


def _indent(line: str) -> int:
    wide = line.expandtabs(4)
    return len(wide) - len(wide.lstrip())


def _entry_ids(entry: str) -> tuple[str, ...]:
    """The ids an entry under `## Routed out` opens with."""
    line = entry.split('\n', 1)[0].strip()
    if line.startswith('|'):
        return _leading_ids(next(iter(_cells(line)), ''))
    return _leading_ids(_LIST_MARKER.sub('', line))


def _paths(text: str) -> list[str]:
    found = (next(filter(None, m.groups()), '').strip() for m in _CANDIDATE.finditer(text))
    return [raw for raw in found if raw.endswith('.md') or '/' in raw or '\\' in raw]


def _entries(item: list[str]) -> list[list[str]]:
    """The entries of one item under `## Routed out`. A label (no id, no report) over
    sub-items that open with ids is a group, and each of those is an entry; any other
    item is one entry, its sub-items included."""
    subs = [i for i in range(1, len(item)) if _LIST_MARKER.match(item[i].strip())]
    if not subs or _entry_ids(item[0]) or _paths('\n'.join(item[: subs[0]])):
        return [item]
    depth = min(_indent(item[i]) for i in subs)
    starts = [i for i in subs if _indent(item[i]) == depth]
    parts = [item[a:b] for a, b in zip(starts, [*starts[1:], len(item)], strict=True)]
    return [part for part in parts if _entry_ids(part[0])] or [item]


def _route_outs(text: str) -> list[tuple[str, bool]]:
    """(text, whether it is an entry under `## Routed out`) of each ROUTE OUT row of a
    triage doc, in document order. Fence-aware."""
    rows: list[tuple[list[str], bool]] = []
    block: list[str] | None = None  # a ROUTE OUT cluster: every line to the next heading
    item: list[str] | None = None  # an entry of Routed out, sub-items and wrapped lines too
    depth = 0  # the indentation of `item`'s first line
    gap = False  # a blank line stands between `item` and the line being read
    header: str | None = None
    statuses: list[int] = []  # the status columns of the table being read
    above = ''
    in_routed = in_fence = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith('|'):
            statuses = []
        elif not statuses and _TABLE_RULE.match(stripped):
            statuses = [i for i, name in enumerate(_cells(above)) if 'status' in name.lower()]
        above = stripped
        fence = bool(_FENCE.match(line))
        in_fence = in_fence != fence
        if in_fence or fence:
            for target in (block, item):
                if target is not None:
                    target.append(line)
            continue
        if stripped.startswith('#'):
            block = item = None
            if not stripped.startswith('###'):  # a subheading does not end the section
                in_routed = bool(_ROUTED_SECTION.match(stripped))
            if _is_route_out_heading(stripped):
                block = [stripped]
                rows.append((block, False))
            continue
        if block is not None:
            block.append(stripped)
        cells = [_plain(cell) for cell in _cells(stripped)] if stripped.startswith('|') else []
        # The status, and the last cell whatever its header: a routed row that is missed is
        # a report nobody writes.
        if (
            block is None
            and not in_routed
            and cells
            and _ROW_ID.fullmatch(cells[0])
            and any(_ROUTED_STATUS.match(cells[i]) for i in (*statuses, -1) if i < len(cells))
        ):
            rows.append(([stripped], False))
            continue
        if not in_routed or block is not None:
            continue
        if not stripped:
            gap = True
            continue
        if _TABLE_RULE.match(stripped):
            if rows and rows[-1] == ([header], True):
                rows.pop()  # the row above a table rule is the table's header
            continue
        marker = _LIST_MARKER.match(stripped)
        # A sub-item is indented past the marker above it; wrapped text by any amount.
        nested = item is not None and _indent(line) >= depth + (2 if marker else 1)
        table = stripped.startswith('|')
        plain = _leading_ids(stripped) and _ARROW.search(stripped)  # the template's line
        if not nested and (table or marker or plain):
            header = stripped
            item = None
            rest = stripped[1:] if table else stripped[marker.end() if marker else 0 :]
            if not _NOTHING_ROUTED.match(rest):
                rows.append(([stripped if table else line], True))
                if not table:  # a table row is the whole entry
                    item, depth = rows[-1][0], _indent(line)
        elif nested or (item is not None and not gap):
            item.append(line)
        else:
            item = None
        gap = False
    return [
        ('\n'.join(line.strip() for line in part), entry)
        for lines, entry in rows
        for part in (_entries(lines) if entry else [lines])
    ]


def routed_rows(text: str) -> list[str]:
    """The ROUTE OUT rows of a triage doc, each as its own text (see the module
    docstring for the three shapes). Fence-aware."""
    return [row for row, _ in _route_outs(text)]


def _delivered(row: str, dirs: dict[str, Path]) -> bool:
    named = [d for name, d in dirs.items() if re.search(rf'\b{re.escape(name)}\b', row)]
    bases = named or list(dirs.values())
    for raw in _paths(row):
        path = Path(raw).expanduser()
        try:
            if path.is_absolute():
                if path.is_file():
                    return True
                continue
            if any((base / path).is_file() for base in bases):
                return True
        except OSError:
            continue
    return False


def _first_tool(text: str, dirs: dict[str, Path]) -> str | None:
    """The registered target `text` names first, None when it names none."""
    found = ((re.search(rf'\b{re.escape(name)}\b', text), name) for name in dirs)
    return min(((m.start(), name) for m, name in found if m), default=(0, None))[1]


def _cluster_of(row_id: str) -> str:
    prefix, number, _ = _id_parts(row_id)
    return f'{prefix}{number}'


def _cites(entry: str, cluster: str) -> bool:
    """`(cluster T4)` in the entry. A bare id in the text delivers nothing."""
    plain = re.sub(r'[`*]', '', entry)
    return bool(re.search(rf'\([^()]*\bcluster\s+{cluster}\b[^()]*\)', plain, re.IGNORECASE))


def _goes_to(entry: str, tool: str | None, dirs: dict[str, Path]) -> bool:
    """Whether a cluster's entry delivers a row routed to `tool`. The entry's target is
    named after its arrow, else first; with no target, its report is in `tool`'s dir."""
    if tool is None:
        return True
    target = _first_tool(_ARROW.split(entry, maxsplit=1)[-1], dirs) or _first_tool(entry, dirs)
    return target == tool if target else _delivered(entry, {tool: dirs[tool]})


def _delivered_by_entry(row: str, sent: list[str], dirs: dict[str, Path]) -> bool:
    """Whether one of the delivered entries of `## Routed out` is the delivery of a
    route-out heading, or of a routed table row, written elsewhere in the doc."""
    head = row.split('\n', 1)[0]
    if head.startswith('#'):
        clusters = {_cluster_of(i) for i in _leading_ids(head.lstrip('#'))}
        return any(
            clusters & {_cluster_of(i) for i in _entry_ids(entry)}
            or any(_cites(entry, cluster) for cluster in clusters)
            for entry in sent
        )
    cells = [_plain(cell) for cell in _cells(head)]
    row_id, cluster = cells[0], _cluster_of(cells[0])
    # The row's tool: what its status names, else the cell nearest the end that names one.
    order = [c for c in cells if _ROUTED_STATUS.match(c)] + cells[::-1]
    tool = next(filter(None, (_first_tool(cell, dirs) for cell in order)), None)
    for entry in sent:
        ids = _entry_ids(entry)
        if row_id != cluster and row_id in ids:
            return True
        cited = cluster not in {_cluster_of(i) for i in ids} and _cites(entry, cluster)
        if (cluster in ids or cited) and _goes_to(entry, tool, dirs):
            return True
    return False


def undelivered_route_outs(doc_text: str, dirs: dict[str, Path] | None = None) -> list[str]:
    """The routed rows of a triage doc with no delivered report: none of their paths names
    an existing one and, for a heading or a status row, no entry of theirs does."""
    dirs = registered_feedback_dirs() if dirs is None else dirs
    found = _route_outs(doc_text)
    sent = [row for row, entry in found if entry and _delivered(row, dirs)]
    return [
        row
        for row, entry in found
        if not _delivered(row, dirs) and (entry or not _delivered_by_entry(row, sent, dirs))
    ]


def cmd_coverage(doc: Path, feedback_dir: Path) -> int:
    if not _is_triage_doc(doc):
        print(f'error: {doc.name} has no `# Triage` H1 - not a triage doc', file=sys.stderr)
        return 1
    stems, missing = uncovered(doc, feedback_dir)
    if not stems:
        print(f'error: {doc.name} names no known report under `## Inputs`', file=sys.stderr)
        return 1
    for ref in missing:
        print(f'  uncovered: {ref}')
    undelivered = undelivered_route_outs(doc.read_text(encoding='utf-8', errors='replace'))
    for row in undelivered:
        print(f'  undelivered route-out: {row.splitlines()[0][:160]}')
    if missing:
        print(
            f'FAIL: {len(missing)} finding(s) across {len(stems)} claimed report(s) have no '
            'disposition in the doc. Name each one, or move its report out of `## Inputs`.'
        )
    if undelivered:
        print(
            f'FAIL: {len(undelivered)} route-out(s) name no delivered report. Write a short '
            "report into the target's feedback dir and name its path in the row (absolute, "
            "or relative to the target's registered feedback_dir)."
        )
    if missing or undelivered:
        return 1
    print(f'ok: every finding of the {len(stems)} report(s) claimed under `## Inputs` is named')
    return 0


def _cut(cell: str) -> str:
    """A cell of at most `_CELL_LIMIT` characters: cut at a word boundary, ending
    in ` ...`, then a backtick when the cut left a code span open. The backtick
    counts toward the limit."""
    if len(cell) <= _CELL_LIMIT:
        return cell
    room = _CELL_LIMIT - len(_CUT_MARK)
    for keep in (room, room - 1):  # the second leaves a place for the backtick
        head = cell[: keep + 1]
        head = (head.rsplit(' ', 1)[0] if ' ' in head else head[:keep]).rstrip()
        cut = head + _CUT_MARK + ('`' if head.count('`') % 2 else '')
        if len(cut) <= _CELL_LIMIT:
            break
    return cut


def cmd_open_rows(feedback_dir: Path, table: bool = False) -> int:
    rows, unread = _read_open_rows(feedback_dir)
    for stem, lines in unread.items():
        ids = ', '.join(dict.fromkeys(row_id for line in lines for row_id in line))
        print(f'{stem}: {len(lines)} table row(s) not read; ids: {ids}', file=sys.stderr)
    if not rows:
        print('no open rows')
        return 0
    if table:
        print('| id | promotion | home | status | set by |')
        print('|---|---|---|---|---|')
        for r in rows:
            cells = (f'`{r.row_id}`', _cut(r.promotion), r.home, _cut(r.status), r.doc)
            print(f'| {" | ".join(cells)} |')
        print()  # or the count below reads as one more table row
    else:
        width = max(len(r.row_id) for r in rows)
        for r in rows:
            print(f'  {r.row_id.ljust(width)}  {r.status:<9}  set by {r.doc}')
    print(f'{len(rows)} open row(s)')
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    # Finding ids carry a section sign; a cp1252 console would raise on the way
    # out and lose the whole report.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    flags = {a for a in argv if a in ('--emit', '--table', '--untriaged')}
    argv = [a for a in argv if a not in flags]
    mode = argv[0] if argv else ''
    untriaged = '--untriaged' in flags
    if (
        mode not in ('coverage', 'open-rows')
        or ('--table' in flags and mode != 'open-rows')
        or (untriaged and not (mode == 'coverage' and '--emit' in flags and len(argv) == 2))
    ):
        print(_USAGE, file=sys.stderr)
        return 2
    if mode == 'coverage' and not untriaged:
        if len(argv) < 2:
            print('error: name the triage doc to check', file=sys.stderr)
            return 2
        doc = Path(argv[1])
        feedback_dir = Path(argv[2]) if len(argv) > 2 else doc.parent
        if not doc.is_file():
            print(f'error: no such doc: {doc}', file=sys.stderr)
            return 2
        return cmd_emit(doc, feedback_dir) if '--emit' in flags else cmd_coverage(doc, feedback_dir)
    feedback_dir = Path(argv[1]) if len(argv) > 1 else Path.cwd()
    if not feedback_dir.is_dir():
        print(f'error: no such feedback dir: {feedback_dir}', file=sys.stderr)
        return 2
    if untriaged:
        return cmd_emit_untriaged(feedback_dir)
    return cmd_open_rows(feedback_dir, '--table' in flags)


if __name__ == '__main__':
    sys.exit(main())
