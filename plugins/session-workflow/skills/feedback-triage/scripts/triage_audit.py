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
A routed row is a bullet or table row under `## Routed out` (a bullet that opens
"Nothing" or "None" routes nothing), a cluster heading whose disposition says
ROUTE OUT (with the body up to the next heading), or a row of any id prefix whose
status opens "routed" or "route out". Route-outs used to be recorded in the triage
doc only, where the target's own loop never reads them.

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
the id is read.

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
from collections.abc import Callable, Iterator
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
# A status opens with a letter and is otherwise free. A narrower character class
# dropped every QUALIFIED status -- `watch - pending a second measurement` -- which
# is the exact shape the skill's own `watch` rule asks for ("a row whose sole
# evidence is one measured wave names the replication it is pending"). A reader
# of open rows that silently loses the rows most likely to be forgotten is worse
# than no reader at all.
_ROW_ID = re.compile(r'([A-Z]{1,4})(\d+)([a-z]?)')
_OPENS_WITH_ID = re.compile(rf'[`*\s]*{_ROW_ID.pattern}\b')
# What follows an id in a cell that names several: `, T8`, `/b`, `-T7c`, `-c`, `-12`. A
# letter after a space goes on with the list only when it is later in the alphabet
# (`T1b, a wider change` names one id); after a spaced dash only an id does.
_NEXT_ID = re.compile(rf'\s*[,/+&]\s*({_ROW_ID.pattern})\b')
_NEXT_LETTER = re.compile(r'\s*[,/+&](\s*)([a-z])\b')
_DASH = r'[-\u2013\u2014]'
_RANGE_TO_ID = re.compile(rf'\s*{_DASH}\s*({_ROW_ID.pattern})\b')
_RANGE_TO = re.compile(rf'{_DASH}([a-z]|\d+)\b(?!-)')
_RANGE_LIMIT = 40  # the most ids a range is spelled out into
_LEAD = re.compile(r'[`*]+')
_OPEN_STATUSES = ('proposed', 'watch', 'accepted', 'waiting')
_TABLE_RULE = re.compile(r'^\|[\s:|-]+\|$')
_CELL_BREAK = re.compile(r'(?<!\\)\|')
_SAME = re.compile(r'same\b', re.IGNORECASE)
# `unchanged`, or `carried - watch`: the status is the one after it, else the last one set.
_REPEATS = re.compile(r'(?:unchanged|carried)\b[^\w`*]*', re.IGNORECASE)
# `promoted` is left out: it can also mean a watch row raised to a proposal.
_OPEN_WORD = re.compile(rf'\b(?:{"|".join(_OPEN_STATUSES)})\b', re.IGNORECASE)
_STATUSES = (*_OPEN_STATUSES, 'shipped', 'declined', 'superseded', 'routed', 'closed')
_DATED = re.compile(r'(?:\d{4}-)?\d\d-\d\d\b')  # how a doc is named after a status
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
    status: str  # empty for `unchanged`: the last one set
    promotion: str  # the first cell after the id
    home: str | None  # what the row's own table states; None when it states none
    note: str  # a `same ...` home cell that says more than `same`
    setters: tuple[str, ...]  # the cells after the status: `set by`, `origin`, a note
    restates: bool  # a backlog line: cells follow the status, or nothing comes before it


class Unread(NamedTuple):
    """A table row that opens with an id and cannot be read."""

    ids: tuple[str, ...]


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
            if ref not in text:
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


class _TableReader:
    """Feed it a doc's lines in order; it knows the header a table line sits under."""

    def __init__(self) -> None:
        self.names: list[str] | None = None  # lower-case; None in a table with no header
        self._lines = 0
        self._first = ''

    def feed(self, line: str) -> bool:
        """True when the line is a row: not prose, and not the rule under a header."""
        if not line.startswith('|'):
            self.names, self._lines = None, 0
            return False
        self._lines += 1
        if self._lines == 1:
            self._first = line
        elif self._lines == 2 and _TABLE_RULE.match(line):
            self.names = [_plain(name).lower() for name in _cells(self._first)]
            return False
        return True

    def column(self, name: str) -> int | None:
        return self.names.index(name) if self.names and name in self.names else None

    def status_at(self, cells: list[str]) -> int | None:
        """Where the row's status is: under a `status` header, or one that has the word
        (`new status`); the last cell where the table has no header. None when the
        header names no status: a table of decisions or of evidence, whose last cell
        would otherwise replace the status of the row it cites."""
        if self.names is None:
            return len(cells) - 1
        at = self.column('status')
        if at is None:
            worded = [i for i, name in enumerate(self.names) if re.search(r'\bstatus\b', name)]
            if not worded:
                return None
            at = worded[-1]
        after = len(self.names) - 1 - at
        # An unescaped pipe in an earlier cell shifts the status right, and rows are
        # written one cell short with the status still last: count from the right.
        return len(cells) - 1 - after if after == 0 or len(cells) > len(self.names) else at


def _span(first: str, last: str) -> list[str] | None:
    """The ids from `first` to `last`: `T1a` to `T1c`, `B08` to `B11`. Empty when they
    are more than `_RANGE_LIMIT`; None when the two are not ends of one series."""
    ends = [_ROW_ID.fullmatch(row_id) for row_id in (first, last)]
    (prefix, start, a), (other, end, z) = (m.groups() if m else ('', '0', '') for m in ends)
    if prefix != other:
        return None
    if start == end and a and a <= z:
        return [f'{prefix}{start}{chr(n)}' for n in range(ord(a), ord(z) + 1)]
    if a or z or int(start) > int(end):
        return None
    if int(end) - int(start) >= _RANGE_LIMIT:
        return []
    return [f'{prefix}{n:0{len(start)}}' for n in range(int(start), int(end) + 1)]


def _leading_ids(cell: str) -> tuple[str, ...]:
    """The ids a cell opens with: one, a list (`T7a/b`, `T1a, T2`), a range (`T1a-c`,
    `B8-B11`) or a mix. A range too long to spell out is one entry, as written."""
    text = re.sub(r'[`*]', '', cell).strip()
    match = _ROW_ID.match(text)
    if not match:
        return ()
    last, ids, at = match.group(), [match.group()], match.end()
    while True:
        stem, letter = last.rstrip('abcdefghijklmnopqrstuvwxyz'), last[-1]
        if found := _RANGE_TO_ID.match(text, at) or _RANGE_TO.match(text, at):
            end = found.group(1)
            if end.isdigit():
                end = _id_parts(last)[0] + end
            elif len(end) == 1:
                end = stem + end
            span = _span(last, end)
            if span is None:
                break
            ids[-1:] = span or [last + text[at : found.end()]]
        elif found := _NEXT_ID.match(text, at):
            end = found.group(1)
            ids.append(end)
        elif (found := _NEXT_LETTER.match(text, at)) and (
            not found.group(1) or found.group(2) > letter
        ):
            end = stem + found.group(2)
            ids.append(end)
        else:
            break
        last, at = end, found.end()
    return tuple(ids)


def rows_in(doc: Path) -> list[Row | Unread]:
    """The rows a triage doc declares, in document order, and among them the table rows
    that open with an id and cannot be read: several ids in one cell, a status that
    does not open with a letter, or an open status under no status header.

    `description` is the row's own middle cells (proposed promotion, fix shape,
    home) verbatim -- it is never displayed, only compared, so a row reused under
    the same id can be told apart from a genuine restatement of the same row
    (T94b). `home` is the cell under a `home` header of the row's table, never
    the row's status; a cell that opens with `same` takes the nearest home stated
    above it in that table."""
    out: list[Row | Unread] = []
    table = _TableReader()
    above: str | None = None
    for raw in doc.read_text(encoding='utf-8', errors='replace').splitlines():
        line = raw.strip()
        if not table.feed(line):
            above = None
            continue
        cells = _cells(line)
        at = table.status_at(cells)
        home_at = table.column('home')
        # A row one cell short would otherwise state its status as its home.
        stated = home_at is not None and home_at < len(cells) and home_at != at
        cell = cells[home_at] if stated else ''
        home, note = None, ''
        if _SAME.match(cell):
            home, note = above, cell if cell.lower() != 'same' else ''
        elif cell and cell.lower() != 'unchanged':
            home = above = cell
        if not _OPENS_WITH_ID.match(line[1:]):
            continue
        if at is None:
            if any(_plain(c).lower().startswith(_OPEN_STATUSES) for c in cells[1:]):
                out.append(Unread(_leading_ids(cells[0])))
            continue
        row_id = _plain(cells[0])
        status = _plain(cells[at]) if 0 < at < len(cells) else ''
        if not _ROW_ID.fullmatch(row_id) or not re.match(r'[A-Za-z]', status):
            out.append(Unread(_leading_ids(cells[0])))
            continue
        repeats = _REPEATS.match(status)
        if repeats:
            status = _plain(status[repeats.end() :])
            status = status if status.lower().startswith(_STATUSES) else ''
        middle, setters = cells[1:at], tuple(cells[at + 1 :])
        out.append(
            Row(
                row_id,
                ' | '.join(middle),
                status,
                middle[0] if middle else '',
                home,
                note,
                setters,
                bool(setters) or not middle,
            )
        )
    return out


# Where row ids are known to be unique, by feedback folder and id prefix, and from
# which number. craft-collection's triage passes minted a local `T1a`, `T2a`, ...
# per doc until T67; from T67 on the numbering is shared, so an id is one row
# however a later doc words it. keel's `E`, `Q`, `SW` and `W` ids name one row
# each from the first. Every other pair keeps the (id, description) keying, `T`
# outside craft-collection among them: losing an open row in silence is worse than
# listing one twice. The folder is known by the target registered for it, and by
# its own name where none is (`_unique_ids_from`).
_UNIQUE_IDS_FROM = {
    'craft-collection': {'T': 67},
    'keel': {'E': 0, 'Q': 0, 'SW': 0, 'W': 0},
}


def _id_parts(row_id: str) -> tuple[str, int, str]:
    """(prefix, number, letter) of a row id: how rows are keyed and sorted."""
    match = _ROW_ID.fullmatch(row_id)
    if match is None:  # `rows_in` lets no other through
        raise ValueError(f'not a row id: {row_id}')
    return match.group(1), int(match.group(2)), match.group(3)


def _unique_ids_from(feedback_dir: Path) -> dict[str, int]:
    """The folder's entry of `_UNIQUE_IDS_FROM`: by the target the feedback-targets
    file registers it for, so a `docs/feedback` registered for keel is read as
    keel's; by the folder's own name when it is registered for none."""
    here = feedback_dir.resolve()
    names = [name for name, path in registered_feedback_dirs().items() if path.resolve() == here]
    for name in names or [here.name]:
        if name in _UNIQUE_IDS_FROM:
            return _UNIQUE_IDS_FROM[name]
    return {}


def _repeated(status: str, earlier: str) -> bool:
    """The status says nothing new: it is the earlier one or its beginning. Backlog
    tables cut a long status, with `...` and without."""
    start = status.rstrip('`')
    if start.endswith('...'):
        start = start.rstrip('.').rstrip()
    return earlier.startswith(start)


def _set_by(setters: tuple[str, ...], stem: str, doc: str) -> bool:
    """A cell after the status names the doc `stem`: whole, by its date, without the
    century, or as `this pass` when it is `doc`, the one being read."""
    cells = [_plain(cell) for cell in setters]
    return any(
        (_DATED.match(cell) and (stem.startswith(cell) or stem.endswith(cell)))
        or (cell.lower() == 'this pass' and stem == doc)
        for cell in cells
    )


_Key = tuple[str, str]


def _tied(row: Row, own: _Key, doc: str, lineages: dict[_Key, OpenRow]) -> list[_Key]:
    """The known rows a backlog line names by more than its id: the one of its own key,
    else the ones with its promotion (whole, or as `--table` cuts it), else the ones
    last set by the doc it names."""
    if own in lineages:
        return [own]
    known = [key for key in lineages if key[0] == row.row_id]
    texts = [lineages[key].promotion for key in known]
    told = [k for k, t in zip(known, texts, strict=True) if row.promotion in (t, _cut(t))]
    named = [key for key in known if _set_by(row.setters, lineages[key].doc, doc)]
    return [key for key in told if key in named] or told or named


def _restated(row: Row, own: _Key, doc: str, lineages: dict[_Key, OpenRow]) -> _Key | None:
    """Which row a backlog line restates where ids are not unique: the one it is tied to
    (`_tied`), else, when it states no promotion, the only open one of its id. Its own
    key when it is a new row. None when it could be several, or when the promotion it
    states is that of no known row: closing the only open row of the id would lose
    another row's."""
    known = [key for key in lineages if key[0] == row.row_id]
    if not known:
        return own
    found = _tied(row, own, doc, lineages)
    if not found and row.promotion:
        # Minted here, under an id another doc used, when it names this doc.
        return own if _set_by(row.setters, doc, doc) else None
    found = found or [key for key in known if _is_open(lineages[key])]
    if not found:
        return own
    repeated = [key for key in found if _repeated(row.status, lineages[key].status)]
    if repeated:
        return repeated[0]
    if len(found) > 1:
        found = [key for key in found if _is_open(lineages[key])]
    return found[0] if len(found) == 1 else None


def _is_open(row: OpenRow) -> bool:
    return row.status.lower().startswith(_OPEN_STATUSES)


def _in_order(
    lines: list[Row | Unread],
    doc: str,
    lineages: dict[_Key, OpenRow],
    key_of: Callable[[Row], _Key],
) -> Iterator[Row | Unread]:
    """The lines of a doc in document order, so an addendum has the last word. One
    exception: a backlog line tied to no known row (`_tied`) waits for the row that the
    doc first states, under the same id, further down. The caller adds each row to
    `lineages` before it asks for the next."""
    lines = list(lines)
    moved: set[int] = set()
    for at, line in enumerate(lines):  # grows as lines move down
        below = None
        if isinstance(line, Row) and line.restates and not _tied(line, key_of(line), doc, lineages):
            below = next(
                (
                    i
                    for i, row in enumerate(lines[at + 1 :], start=at + 1)
                    if isinstance(row, Row)
                    and not row.restates
                    and row.row_id == line.row_id
                    and key_of(row) not in lineages
                ),
                None,
            )
        if below is None:
            yield line
            continue
        below += 1
        while below < len(lines) and id(lines[below]) in moved:
            below += 1  # behind the ones that already wait there
        moved.add(id(line))
        lines.insert(below, line)


def _read_open_rows(feedback_dir: Path) -> tuple[list[OpenRow], dict[str, list[tuple[str, ...]]]]:
    """Every row still open, sorted by prefix, then number, then letter; and, by doc,
    the ids of each table row that opens with an id and moved nothing though it may mean
    to: not read (`rows_in`), matched to no row or to several (`_restated`), or stating
    for a row that is not closed a status that opens with no known word. An id that a
    later statement reads is left out, or the few that nobody reads are lost among them.

    A row's identity depends on how its id was minted. In the craft-collection
    namespace, ids are globally unique from T67 on (`_UNIQUE_IDS_FROM`, which
    also lists keel's `E`, `Q`, `SW` and `W`): the id alone names the row, so a
    later doc that restates it under shorter or reworded text, or a doc that
    states it twice, updates that one row and the newest status wins -- the rule
    the delta form states in prose ("a row named in a table below takes the status
    given here"). Keyed by description there, every rewording was a separate
    lineage and the older, open one never closed (T94c; measured: 426 open lineages in a corpus whose real open set is far
    smaller). One exception, id-keyed mode only: a later statement whose status
    begins `superseded` and names no successor id (no id of a prefix keyed by id
    in that folder) does not overwrite an existing lineage, because a row
    superseded for an old wording only is not closed; `superseded by T263a`
    closes it (T309b).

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
    unique_from = _unique_ids_from(feedback_dir)
    successor = re.compile(rf'(?<![A-Za-z])(?:{"|".join(unique_from)})\d+[a-z]?(?![A-Za-z0-9])')
    lineages: dict[_Key, OpenRow] = {}
    homes: dict[_Key, tuple[str, str]] = {}  # (home, note) last stated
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
        for row in _in_order(rows_in(doc), doc.stem, lineages, key_of):
            when += 1
            if isinstance(row, Unread):
                unread.append((when, doc.stem, row.ids))
                continue
            unique = is_unique(row)
            key: _Key | None = key_of(row)
            if row.restates and not unique:
                key = _restated(row, key_of(row), doc.stem, lineages)
            earlier = lineages.get(key) if key else None
            settled = earlier is not None and earlier.status.lower().startswith(_STATUSES)
            missed = (when, doc.stem, (row.row_id,))
            if key is None or (not row.status and not settled):
                unread.append(missed)
                continue
            still_open = earlier is not None and _is_open(earlier)
            stood = before.get(key)
            if row.status and not row.status.lower().startswith(_STATUSES):
                # `partially shipped`, `certain - proposed`: no known word, so not known
                # to close an open row, nor to open a new one.
                # A closed row stays closed, but `certain - proposed` may reopen it.
                if still_open or not settled or _OPEN_WORD.search(row.status):
                    unread.append(missed)
                if still_open:
                    continue
            elif earlier and (
                not row.status
                or (row.restates and _repeated(row.status, earlier.status))
                or (
                    unique
                    and row.status.lower().startswith('superseded')
                    and not successor.search(row.status)
                )
            ):
                read[row.row_id] = when
                continue
            elif earlier and stood and row.restates and _repeated(row.status, stood.status):
                # The status the row had before this doc: a pasted line left as printed,
                # beside the table that moved the row. Named when the row is closed, for
                # the line may as well be there to reopen it.
                if still_open:
                    read[row.row_id] = when
                else:
                    unread.append(missed)
                continue
            else:
                read[row.row_id] = when
            home, note = row.home, row.note
            if home is None and key in homes:
                home, note = homes[key][0], note or homes[key][1]
            if home is not None:
                homes[key] = (home, note)
            shown = f'{home or "-"} ({note})' if note else home or '-'
            promotion = row.promotion or '-'
            if earlier and row.restates and row.promotion in ('', _cut(earlier.promotion)):
                promotion = earlier.promotion
            lineages[key] = OpenRow(row.row_id, row.status, doc.stem, promotion, shown)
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
_TARGET_PATH = re.compile(r'^\s*(repo|feedback_dir)\s*=\s*[\'"](.+?)[\'"]\s*$')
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
# Path candidates in a row: a backticked span, a markdown link target, or a bare
# token ending in `.md`. A finding id or a prose word is never a path (no `.md`,
# no separator), so it is never tried.
_CANDIDATE = re.compile(r'`([^`\n]+)`|\]\(([^)\s]+)\)|(\S+\.md)\b')


def registered_feedback_dirs(targets: Path | None = None) -> dict[str, Path]:
    """{target name: feedback dir} from the feedback-targets file, line-parsed as
    the tool-feedback nudge parses it (no TOML library needed). A relative dir is
    under its target's `repo`."""
    if targets is None:
        override = os.environ.get('FEEDBACK_TARGETS_FILE')
        targets = Path(override) if override else Path.home() / '.claude' / 'feedback-targets.toml'
    out: dict[str, Path] = {}
    repos: dict[str, str] = {}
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
        found = _TARGET_PATH.match(line) if name else None
        if found and found.group(1) == 'repo':
            repos[name] = found.group(2)
        elif found:
            out[name] = Path(found.group(2))
    return {name: Path(repos.get(name, '')) / path for name, path in out.items()}


def _routed(status: str) -> bool:
    return bool(_ROUTED_STATUS.match(_plain(status)))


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


def routed_rows(text: str) -> list[str]:
    """The ROUTE OUT rows of a triage doc, each as its own text (see the module
    docstring for the three shapes). Fence-aware."""
    rows: list[list[str]] = []
    block: list[str] | None = None  # a ROUTE OUT cluster: every line to the next heading
    item: list[str] | None = None  # a Routed-out bullet and its indented continuation
    header: str | None = None
    table = _TableReader()
    in_routed = in_fence = False
    for line in text.splitlines():
        stripped = line.strip()
        fence = bool(_FENCE.match(line))
        in_fence = in_fence != fence
        if in_fence or fence:
            for target in (block, item):
                if target is not None:
                    target.append(stripped)
            continue
        if stripped.startswith('#'):
            block = item = None
            in_routed = bool(_ROUTED_SECTION.match(stripped))
            if _is_route_out_heading(stripped):
                block = [stripped]
                rows.append(block)
            continue
        if block is not None:
            block.append(stripped)
        cells = _cells(stripped) if table.feed(stripped) else []
        # The status, and the last cell whatever its header: a routed row that is
        # missed is a report nobody writes.
        at = (table.status_at(cells), len(cells) - 1)
        if (
            block is None
            and len(cells) > 2
            and _ROW_ID.fullmatch(_plain(cells[0]))
            and any(i is not None and i < len(cells) and _routed(cells[i]) for i in at)
        ):
            rows.append([stripped])
            continue
        if not in_routed:
            continue
        if _TABLE_RULE.match(stripped):
            if rows and rows[-1] == [header]:
                rows.pop()  # the row above a table rule is the table's header
            continue
        if stripped.startswith(('- ', '|')):
            header = stripped
            item = None if _NOTHING_ROUTED.match(stripped[1:]) else [stripped]
            if item is not None:
                rows.append(item)
        elif item is not None and stripped and line[:1].isspace():
            item.append(stripped)
        else:
            item = None
    return ['\n'.join(r) for r in rows]


def _delivered(row: str, dirs: dict[str, Path]) -> bool:
    named = [d for name, d in dirs.items() if re.search(rf'\b{re.escape(name)}\b', row)]
    bases = named or list(dirs.values())
    for m in _CANDIDATE.finditer(row):
        raw = (m.group(1) or m.group(2) or m.group(3) or '').strip()
        if not raw or not (raw.endswith('.md') or '/' in raw or '\\' in raw):
            continue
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


def undelivered_route_outs(doc_text: str, dirs: dict[str, Path] | None = None) -> list[str]:
    """The routed rows of a triage doc none of whose paths names an existing report."""
    dirs = registered_feedback_dirs() if dirs is None else dirs
    return [row for row in routed_rows(doc_text) if not _delivered(row, dirs)]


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
        if (len(head) - len(head.rstrip('\\'))) % 2:
            head = head[:-1]  # half of an escaped pipe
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
