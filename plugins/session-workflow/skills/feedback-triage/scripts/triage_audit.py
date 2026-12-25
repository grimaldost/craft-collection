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
triage doc; its ids are in backticks, so the paste restates no row.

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
# matched here.
#
# The status cell takes anything but an unescaped pipe. A narrower character class
# dropped every QUALIFIED status -- `watch - pending a second measurement` -- which
# is the exact shape the skill's own `watch` rule asks for ("a row whose sole
# evidence is one measured wave names the replication it is pending"). A reader
# of open rows that silently loses the rows most likely to be forgotten is worse
# than no reader at all.
_ROW = re.compile(
    r'^\|\s*([A-Z]{1,4}\d+[a-z]?)\s*\|(.+)(?<!\\)\|\s*([A-Za-z](?:\\\||[^|])*?)\s*\|\s*$'
)
_ROW_ID = re.compile(r'([A-Z]+)(\d+)([a-z]?)')
_OPEN_STATUSES = ('proposed', 'watch', 'accepted', 'waiting')
_TABLE_RULE = re.compile(r'^\|[\s:|-]+\|$')
_CELL_BREAK = re.compile(r'(?<!\\)\|')
_SAME = re.compile(r'same\b', re.IGNORECASE)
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
    status: str
    promotion: str  # the first cell after the id
    home: str | None  # what the row's own table states; None when it states none
    note: str  # a `same ...` home cell that says more than `same`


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


def rows_in(doc: Path) -> list[Row]:
    """The rows a triage doc declares, in document order.

    `description` is the row's own middle cells (proposed promotion, fix shape,
    home) verbatim -- it is never displayed, only compared, so a row reused under
    the same id can be told apart from a genuine restatement of the same row
    (T94b). `home` is the cell under a `home` header of the row's table, never
    the row's last cell, which is its status; a cell that opens with `same` takes
    the nearest home stated above it in that table."""
    out = []
    table: list[str] = []  # the lines of the table being read
    home_at: int | None = None
    above: str | None = None
    for raw in doc.read_text(encoding='utf-8', errors='replace').splitlines():
        line = raw.strip()
        if not line.startswith('|'):
            table, home_at, above = [], None, None
            continue
        table.append(line)
        if len(table) == 2 and _TABLE_RULE.match(line):
            names = [name.lower() for name in _cells(table[0])]
            home_at = names.index('home') if 'home' in names else None
            continue
        cells = _cells(line)
        # A row one cell short would otherwise state its status as its home.
        cell = cells[home_at] if home_at is not None and home_at < len(cells) - 1 else ''
        home, note = None, ''
        if _SAME.match(cell):
            home, note = above, cell if cell.lower() != 'same' else ''
        elif cell and cell.lower() != 'unchanged':
            home = above = cell
        match = _ROW.match(line)
        if match:
            row_id, description, status = (group.strip() for group in match.groups())
            out.append(Row(row_id, description, status, cells[1], home, note))
    return out


# Where row ids are known to be unique, by feedback folder and id prefix, and from
# which number. craft-collection's triage passes minted a local `T1a`, `T2a`, ...
# per doc until T67; from T67 on the numbering is shared, so an id is one row
# however a later doc words it. keel's `E`, `Q`, `SW` and `W` ids name one row
# each from the first. Every other pair keeps the (id, description) keying: `T`
# outside craft-collection, and convoy's `B`, whose newer tables end in a note
# after the status, so that by id the note would replace the status. Losing an
# open row in silence is worse than listing one twice.
_UNIQUE_IDS_FROM = {
    'craft-collection': {'T': 67},
    'keel': {'E': 0, 'Q': 0, 'SW': 0, 'W': 0},
}


def _id_parts(row_id: str) -> tuple[str, int, str]:
    """(prefix, number, letter) of a row id: how rows are keyed and sorted."""
    match = _ROW_ID.fullmatch(row_id)
    if match is None:  # every id comes out of `_ROW`
        raise ValueError(f'not a row id: {row_id}')
    return match.group(1), int(match.group(2)), match.group(3)


def _read_open_rows(feedback_dir: Path) -> list[OpenRow]:
    """Every row still open, sorted by prefix, then number, then letter.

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
    read rather than resolved by guessing here.

    A row's home is what the statement that set its status says; where that one
    states none, the newest earlier statement of the row that does; else `-`."""
    unique_from = _UNIQUE_IDS_FROM.get(feedback_dir.resolve().name, {})
    successor = re.compile(rf'(?<![A-Za-z])(?:{"|".join(unique_from)})\d+[a-z]?(?![A-Za-z0-9])')
    lineages: dict[tuple[str, str], OpenRow] = {}
    homes: dict[tuple[str, str], tuple[str, str]] = {}  # (home, note) last stated
    for doc in sorted(p for p in feedback_dir.glob('*.md') if _is_triage_doc(p)):
        for row in rows_in(doc):
            prefix, number, _ = _id_parts(row.row_id)
            unique = prefix in unique_from and number >= unique_from[prefix]
            key = (row.row_id, '' if unique else row.description)
            if (
                unique
                and key in lineages
                and row.status.lower().startswith('superseded')
                and not successor.search(row.status)
            ):
                continue
            home, note = row.home, row.note
            if home is None and key in homes:
                home, note = homes[key][0], note or homes[key][1]
            if home is not None:
                homes[key] = (home, note)
            shown = f'{home or "-"} ({note})' if note else home or '-'
            lineages[key] = OpenRow(row.row_id, row.status, doc.stem, row.promotion, shown)
    return sorted(
        (r for r in lineages.values() if r.status.lower().startswith(_OPEN_STATUSES)),
        key=lambda r: (_id_parts(r.row_id), r.status, r.doc),
    )


def open_rows(feedback_dir: Path) -> list[tuple[str, str, str]]:
    """(row id, latest status, the doc that set it) for every row still open, as
    `_read_open_rows` keys and sorts them."""
    return [(r.row_id, r.status, r.doc) for r in _read_open_rows(feedback_dir)]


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


def routed_rows(text: str) -> list[str]:
    """The ROUTE OUT rows of a triage doc, each as its own text (see the module
    docstring for the three shapes). Fence-aware."""
    rows: list[list[str]] = []
    block: list[str] | None = None  # a ROUTE OUT cluster: every line to the next heading
    item: list[str] | None = None  # a Routed-out bullet and its indented continuation
    header: str | None = None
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
        row = _ROW.match(stripped)
        if row and _ROUTED_STATUS.match(row.group(3)) and block is None:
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
    rows = _read_open_rows(feedback_dir)
    if not rows:
        print('no open rows')
        return 0
    if table:
        # The id is in backticks so that a pasted table restates no row.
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
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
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
