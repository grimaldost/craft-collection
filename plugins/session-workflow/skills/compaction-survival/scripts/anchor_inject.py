"""SessionStart(compact|resume|clear|startup) anchor re-injection hook.

Reads the hook input JSON on stdin, finds the newest open control anchor under
<cwd>/.claude/anchors/ (open = not renamed *.closed.md), and emits it as
SessionStart additionalContext, warning when other anchors are open in the
same directory (concurrent tracks). A freshly compacted or resumed session
thus re-reads its own live state mechanically — never relying on the
compaction summary to carry constraints and decisions (evidence base:
docs/design/2026-07-04-memory-suite-research.md).

Lifecycle gates (T22a hardening):
- FULL tier (anchor updated within STALE_AFTER_S, or the session's own anchor at any
  age, which then names its age): the HEAD — content above
  the `<!-- anchor:tail -->` marker; whole file when marker-less. Over budget,
  the cursor section, its subsections included, is reserved first (its largest subsections
  left out when the whole does not fit) and the rest of the HEAD is spent top-down on whole
  sections, with the dropped ones named: document order is the drop order for everything
  except the one section a resuming session cannot do without. Measure a draft against that
  budget with `--head-fit <anchor>`.
- POINTER tier (older, and not the session's own): path + title + age + the cursor the anchor still
  asserts + a confirm-to-expand line + the close command. A dead track costs a
  paragraph, never 8K chars, until a session confirms it — and it is never
  silently dropped either.
- source=startup (fresh process, the crash-restart path) proceeds only when
  the anchor was updated within STARTUP_RECENT_S; an ordinary new session in
  a cwd with an old anchor stays untaxed. compact/resume/clear — explicit
  continuation or reset signals — always evaluate.
- compact/resume/clear look under both the directory the session started in
  (the first `cwd` record of `transcript_path`) and the payload cwd, use the
  better-ranked anchor (the start directory wins a tie), and name both when
  they differ: a run that changed directory armed its
  anchor in the first. startup, and an unreadable transcript, use the payload
  cwd alone. A payload with no `transcript_path`, as an adapter on another
  harness sends, takes the start directory from `toolframe.start_folder` when it
  carries one.

In a linked git worktree, a copy of an anchor that is closed in the main checkout is not
open while nobody has written it since the worktree was made (`is_closed_copy`): every
arm that lists or selects anchors leaves it out, unless the payload's session owns it.
Nothing is renamed or written for it.

When the anchors directory exists it also creates `<anchors>/.gitignore` containing `*`
if that file is missing (never touching one that exists), so anchors and this hook's
own log stay out of the repository's status.

Records (v: 2): every exit of the SessionStart arm past the opt-out writes exactly one
record, with its `outcome` (full, pointer-stale, pointer-owner, parked, no-anchors,
startup-too-old, bad-payload, error, emit-failed) and the payload's session and source,
to the central log `anchor-hooks/log.ndjson` under CLAUDE_PLUGIN_DATA (the temporary
folder when unset), and to `<anchors>/log.ndjson` only when that directory already
exists. The four injecting outcomes log `event: anchor-inject`, emit-failed
`anchor-inject-failed`, the rest `anchor-inject-skipped` with `tier` and `stale` null.
Records are written after the print; a failed write changes neither stdout nor the exit
code.

`--post-write` is the PostToolUse(Write|Edit|MultiEdit) arm of the same script: after a
write to an open anchor it warns when the HEAD is over the budget or within 10% of it,
creates the same `.gitignore`, and appends an `anchor-write` record to the central log.
It shares the opt-out below and exits 0 on every path. Claude Code's tool names, and a
payload with no `tool_profile` whose `tool_input.file_path` names an open anchor, are read
by that field. Any other call, a profile under another name even beside a `file_path`, is
read through the plugin's shared call reader (`hooks/tool_call.py`), which
gives the paths of a `file.modify` profile's operations, the shape an adapter on another
harness sends; each open anchor among them that exists after the call counts as written
(a deleted anchor and a move's source do not), and one JSON object carries the warnings.

Ownership: the same arm records the payload's `session_id` as the last writer of the
anchor in `<anchors>/.owners.json` (filename to session id, replaced atomically);
`--step` and `--set-cursor` take no payload and leave the record alone, and an entry whose
file is gone (renamed to `*.closed.md`) is dropped at the next anchor write or session start. At
SessionStart an anchor the payload's session owns ranks first among anchors that pass
the shape, content-terminal and parked keys, ahead of staleness. When the session owns
none of the open anchors (a non-empty `session_id`) and the selected one carries another
session's record, a fresh anchor is not injected: the session gets an owner pointer (path,
title, owner, the cursor's newest line, read it if resuming, the close command). A stale
or parked anchor keeps its tier plus one line naming the owner, except that the session's
own stale anchor injects its HEAD with its age. A crash restart has a new
session id, so it gets the pointer too and reads the file it names.
With no `.owners.json` the output is what it was before ownership existed.

Ships ON. `SESSION_WORKFLOW_ANCHOR_HOOKS=0` is the documented opt-out. It shipped
inert behind an unset variable until 2026-08, which meant the mechanism carrying
this plugin's strongest claim had never run anywhere while the claim rested on
it — and the no-anchor path already returns zero with no output, so a default-on
hook costs a subprocess and nothing else. Hot-path discipline: stdlib only, no
LLM, no network, append-only telemetry, and every failure path exits 0 — a broken
hook must never break a session start.

Evidence that motivated shipping this (2026-07-04): 32 real sessions with
compaction events in ~30 days of this user's history, plus two same-day CC
restarts that wiped in-session state while the on-disk anchor survived.
"""

# Annotations must not be evaluated at import time: this hook can run under any
# python a hook runner resolves, and a def-time `X | Y` union on 3.9 would fail
# the import itself — before the exit-0 guard exists.
from __future__ import annotations

import json
import os
import posixpath
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

ENV_GATE = 'SESSION_WORKFLOW_ANCHOR_HOOKS'
MAX_CONTEXT_CHARS = 8_000
STALE_AFTER_S = (
    24 * 3600
)  # older than this -> pointer tier (the session's own anchor: full body + age)
STARTUP_RECENT_S = 6 * 3600  # source=startup injects only within this window
DORMANT_AFTER_S = 72 * 3600  # --list-dormant threshold: still active, long untouched
# A worktree's copy of an anchor is untouched when its time is at most this long after the
# worktree was made. On the seven real ones measured the copying ended within 6 s, and a
# session next wrote an open anchor hours later.
COPY_SLACK_S = 10
MAX_NAMED_OPEN = 5  # cap the multi-track warning's name list; count the rest
MAX_NAMED_DROPPED = 6  # cap the dropped-section name list the same way
MAX_SECTION_NAME_CHARS = 18  # clip a long heading in the size lines, the dots included
# Size lines printed. Of 172 real files, the 168 with a HEAD under 30,000 characters had
# at most 16 sections; the other four had 36 to 280, in 98,000 characters and more.
MAX_SECTION_LINES = 16
# A HEAD section boundary. Order is priority: the budget is spent top-down and
# the first section that does not fit ends the injection, so what an author
# writes first is what survives a cut — the cursor excepted, which `fit_head`
# reserves before spending the rest.
HEADING_RE = re.compile(r'^#{1,6}\s+(\S.*)$')
# anchor/v1 two-tier structure: content above this marker line is the live HEAD
# (mission, cursor, invariants, last-known-good, resume steps) and is injected;
# the TAIL below (append-only decisions log, resolved history) stays on disk.
# Marker-less anchors keep the whole-file behavior.
TAIL_MARKER = '<!-- anchor:tail -->'


def _mtime(f: Path) -> float:
    """Race-safe mtime: a file renamed/deleted between glob and stat must not
    raise on this hot path (it would cost the whole injection)."""
    try:
        return f.stat().st_mtime
    except OSError:
        return 0.0


def _read(f: Path) -> str:
    """Race-safe read for classification: a file renamed/deleted between glob and
    read must not raise on this hot path."""
    try:
        return f.read_text(encoding='utf-8', errors='ignore')
    except OSError:
        return ''


# A track declares itself finished in-content with a whole-anchor status line whose
# VALUE is a terminal marker — `**Status:** CLOSED`, `status: landed on main` — (bold
# and heading markers stripped first). The terminal word must be the whole value
# (plus an optional "on/to <where>"), so an imperative or progress note that merely
# starts with the word — `Status: complete the migration`, `Status: landed X, now Y` —
# stays live. This never *stops* injection (the rename to *.closed.md is the only
# close signal); it only de-ranks the anchor below live tracks and drives the rename
# offer, so a terminal-but-unrenamed anchor stops shadowing active work.
_TERMINAL_STATUS = re.compile(
    r'^status\s*:?\s*(?:closed|done|complete|completed|landed|shipped|merged)'
    r'(?:\s+(?:on|to)\s+\w+)?[.\s]*$'
)
# The frontmatter line `/anchor` writes on every snapshot; one of the two signals
# that a `*.md` in anchors/ is an anchor rather than a document parked there.
_FORMAT_LINE = re.compile(r'^\s*format\s*:\s*anchor/', re.I)
# `parked: <what it waits on>`: the opt-in frontmatter field that marks a track as
# deliberately waiting rather than dormant. Read from the HEAD frontmatter only.
_PARKED_LINE = re.compile(r'^\s*parked\s*:\s*(.*?)\s*$', re.I)
# Values that say "not parked": writing one is the obvious way to resume a track, so
# it must not be read as the name of a wait.
_NOT_PARKED = frozenset({'false', 'no', 'none', '0'})
# A cursor entry is a top-level bullet that opens with its id in brackets: `- [12] text`
# is the numbered entry 12, `- [parser] text` the line of a live track. A name may hold
# spaces, and the id may be in bold. A link's text (`[12](...)`) is no id; `entry_id` leaves
# out the checkbox.
_BRACKET_ID = re.compile(r'^[-*]\s+\**\[(\w[^\[\]]*)\](?!\()')
# The label of an older anchor, `Step N` (optionally bolded), read as the number N.
_CURSOR_STEP = re.compile(r'^\s*[-*]\s+\**step\s+(\d+)', re.I)
_BULLET = re.compile(r'^\s*[-*]\s')
_LIST_ITEM = re.compile(r'^(?:[-*+]|\d+[.)])(?:\s|$)')
# A fence that Markdown and this script's readers, which know only a line that opens with
# three backticks, would pair differently: tildes, four backticks, an inline span.
_ODD_FENCE = re.compile(r'^\s*(?:~~~|```.*`)')
# The indent under which Markdown still reads a heading; the readers want it at column 0.
_FEW_SPACES = re.compile(r'^ {1,3}(?! )')
_TOP_BULLET = re.compile(r'^[-*]\s')
_BOM = '﻿'  # ascii-ok: a byte-order mark in file content, never printed


def is_content_terminal(text: str) -> bool:
    """True when an anchor's HEAD marks the whole track done but the file was never
    renamed (the accumulation root cause: seven such anchors stranded across ~8
    tracks). Scans only the HEAD (above the tail marker) — a folded per-phase status
    line in the append-only TAIL must not mark a live anchor terminal."""
    head, _ = split_head(text)
    for line in head.splitlines():
        if _TERMINAL_STATUS.match(line.replace('*', '').replace('#', '').strip().lower()):
            return True
    return False


def _first_line(f: Path) -> str:
    return f.read_text(encoding='utf-8').partition('\n')[0].strip()


class LinkedFolder(NamedTuple):
    """What the anchors folder of a linked worktree is compared with: the same relative
    folder of the main checkout, and the time at which git made the worktree."""

    main_dir: Path
    made: float


def linked_folder(anchors_dir: Path) -> LinkedFolder | None:
    """The `LinkedFolder` of `anchors_dir` when it lies in a linked git worktree, else None.
    Read from the files git keeps, with no process: the worktree's `.git` file names its
    own git folder, whose `commondir` leads to the repository's `.git`, and the main
    checkout is the folder that holds it. git writes both files as it makes the worktree;
    the earlier time counts, since a repair can write `.git` again. A submodule has a
    `.git` file and no `commondir`; a worktree of a submodule or of a bare repository has
    a common folder that is not named `.git`. Those, and anything missing or unreadable,
    are None."""
    try:
        here = Path(os.path.abspath(anchors_dir))
        root = next((p for p in here.parents if os.path.lexists(p / '.git')), None)
        if root is None or not (root / '.git').is_file():
            return None
        key, _, gitdir = _first_line(root / '.git').partition(':')
        if key != 'gitdir' or not gitdir.strip():
            return None
        admin = root / gitdir.strip()
        back = _first_line(admin / 'commondir')
        common = Path(os.path.normpath(admin / back))
        if not back or common.name != '.git' or not common.is_dir():
            return None
        made = min((root / '.git').stat().st_mtime, (admin / 'commondir').stat().st_mtime)
        return LinkedFolder(common.parent / here.relative_to(root), made)
    except (OSError, ValueError):
        return None


def is_closed_copy(anchor: Path, linked: LinkedFolder) -> bool:
    """True when `anchor`, in a linked worktree, is an untouched copy of an anchor that is
    closed in the main checkout: `<name>.closed.md` is there and `<name>.md` is not,
    nobody has written the copy since the worktree was made, and the closed file is later
    or has the same bytes (a rename keeps the time of the last write, which can be before
    the copy).

    Untouched is told by time alone, up to COPY_SLACK_S after the worktree. The owner
    record cannot tell it: `--step` leaves none, it travels with a copied folder, and a
    restart after a crash has a new session id. Any doubt is False: hiding a live anchor
    costs more than showing a dead one."""
    try:
        if os.path.lexists(linked.main_dir / anchor.name):
            return False
        written = anchor.stat().st_mtime
        if written > linked.made + COPY_SLACK_S:
            return False
        twin = linked.main_dir / f'{anchor.stem}.closed.md'
        same = twin.read_bytes() == anchor.read_bytes()
        return same or written < twin.stat().st_mtime
    except (OSError, ValueError):
        return False


def split_closed_copies(anchors_dir: Path, session_id: str = '') -> tuple[list[Path], list[Path]]:
    """(open anchors, untouched copies of closed ones) of a directory, newest first. An
    anchor `session_id` last wrote is always open: hiding the running session's own anchor
    after a compaction would lose its state, and one old copy shown costs little. The
    sweeps know no session, so there `is_closed_copy` decides alone."""
    if not anchors_dir.is_dir():
        return [], []
    candidates = [f for f in anchors_dir.glob('*.md') if not f.name.endswith('.closed.md')]
    candidates.sort(key=_mtime, reverse=True)
    linked = linked_folder(anchors_dir) if candidates else None
    if linked is None:
        return candidates, []
    # By normcase: a write can have named the same file in another letter case.
    owners = read_owners(anchors_dir) if session_id else {}
    own = {os.path.normcase(name) for name, sid in owners.items() if sid == session_id}
    copies = [
        f for f in candidates if os.path.normcase(f.name) not in own and is_closed_copy(f, linked)
    ]
    return [f for f in candidates if f not in copies], copies


def find_open_anchors(anchors_dir: Path, session_id: str = '') -> list[Path]:
    """All open (not renamed *.closed.md) anchors, newest first, without the copies of
    anchors closed in the main checkout (`split_closed_copies`). The rename, here or there,
    is the only close signal honored — a prose "status: CLOSED" line does not stop
    injection."""
    return split_closed_copies(anchors_dir, session_id)[0]


def start_cwd(transcript_path: object) -> Path | None:
    """The directory the session started in: the `cwd` of the first transcript
    record that carries one. None for a missing, unreadable or cwd-less
    transcript, and for anything but a string path.

    Streams line by line and returns at the first match, so the cost does not
    grow with the transcript. The first records of a real transcript are
    metadata (queue operations, titles) with no cwd, and a line that is not
    JSON is skipped rather than ending the search."""
    if not isinstance(transcript_path, str) or not transcript_path:
        return None
    try:
        with open(transcript_path, encoding='utf-8', errors='replace') as fh:
            for line in fh:
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                cwd = record.get('cwd') if isinstance(record, dict) else None
                if isinstance(cwd, str) and cwd:
                    return Path(cwd)
    except Exception:
        return None
    return None


class CwdMove(NamedTuple):
    """The session's working directory is not the one it started in. `start` and
    `cwd` are both named in the injected header; `elsewhere` holds the open
    anchors of the directory the injection did not come from (empty unless both
    directories held anchors); `chose_start` says which directory that is."""

    start: Path
    cwd: Path
    elsewhere: list[Path]
    chose_start: bool = True


# Sources that continue an existing session, whose transcript names where it
# started. A startup is a fresh process and keeps the payload-cwd lookup alone.
CONTINUING_SOURCES = ('compact', 'resume', 'clear')


def start_directory(transcript_path: object, start_folder: object = None) -> Path | None:
    """The directory a continuing session started in. With a `transcript_path` (a
    non-empty string), its first `cwd` record, as `start_cwd` reads it, even when it
    cannot be read; without one, `start_folder` when it is an absolute path: the
    folder an adapter on another harness names in `toolframe.start_folder`, since that
    harness keeps no Claude Code transcript, with its `..` and `.` resolved lexically so
    `<cwd>/sub/..` compares equal to `<cwd>`. A relative value says nothing about where
    the session started and is ignored. None otherwise."""
    if isinstance(transcript_path, str) and transcript_path:
        return start_cwd(transcript_path)
    if isinstance(start_folder, str) and start_folder and Path(start_folder).is_absolute():
        return Path(os.path.normpath(start_folder))
    return None


def resolve_anchors(
    cwd: Path,
    source: str,
    transcript_path: object,
    session_id: str = '',
    start_folder: object = None,
) -> tuple[Path, list[Path], CwdMove | None]:
    """(anchors dir used, its open anchors, the move or None). On a continuing
    source whose transcript names a start directory other than `cwd`, both
    directories are searched. When only one holds an open anchor it is used; when
    both do, their primaries are compared by `anchor_rank` and the start
    directory wins unless the current one is strictly better, so a stale, landed,
    parked or non-anchor file there cannot hide a live track here, and an anchor
    `session_id` owns ranks above one it does not, in either directory. Every other
    case is the payload-cwd lookup alone. The start directory comes from
    `start_directory`: the transcript, else `start_folder`."""
    here = cwd / '.claude' / 'anchors'
    open_here = find_open_anchors(here, session_id)
    start = start_directory(transcript_path, start_folder) if source in CONTINUING_SOURCES else None
    # A start folder is compared with its `..` and `.` resolved, so the cwd is too; a
    # transcript's start is compared with the cwd as given, as before.
    from_transcript = isinstance(transcript_path, str) and bool(transcript_path)
    same = start == cwd or (
        start is not None and not from_transcript and start == Path(os.path.normpath(cwd))
    )
    if start is None or same:
        return here, open_here, None
    there = start / '.claude' / 'anchors'
    open_there = find_open_anchors(there, session_id)
    if not open_there:
        return here, open_here, CwdMove(start, cwd, [])

    def best(open_anchors: list[Path]) -> tuple[bool, ...]:
        return anchor_rank(select_anchor(open_anchors, session_id)[0], session_id)

    if open_here and best(open_here) < best(open_there):
        return here, open_here, CwdMove(start, cwd, open_there, chose_start=False)
    return there, open_there, CwdMove(start, cwd, open_here)


def is_anchor_shaped(text: str) -> bool:
    """True when a file in `anchors/` actually looks like one: the
    `format: anchor/...` frontmatter `/anchor` writes, or a cursor section.

    A 79 KB design document dropped into the directory was selected purely
    because it was the newest `*.md`, and the whole injection budget went to a
    file with no cursor in it. Two signals rather than one because the v0
    anchors in the wild carry no `format:` line, and a predicate that silenced
    them would silence exactly the long-running tracks this protocol is for."""
    head, _ = split_head(text)
    if any(_FORMAT_LINE.match(line) for line in _frontmatter_lines(head)):
        return True
    return bool(cursor_indexes(split_sections(head)))


def _frontmatter_lines(head: str) -> list[str]:
    """The lines between the opening `---` and the next `---` of a HEAD; empty
    when the HEAD does not open with a frontmatter block."""
    lines = head.splitlines()
    if not lines or lines[0].strip() != '---':
        return []
    out = []
    for line in lines[1:]:
        if line.strip() == '---':
            break
        out.append(line)
    return out


def parked_reason(text: str) -> str:
    """What a parked anchor waits on: the value of `parked:` in the HEAD
    frontmatter, '' when the field is absent or blank. A `parked:` line in the
    body or the TAIL is prose (a decision, a note about another track) and never
    parks the file."""
    head, _ = split_head(text)
    for line in _frontmatter_lines(head):
        m = _PARKED_LINE.match(line)
        if m:
            value = m.group(1).strip('"\'').strip()
            return '' if value.lower() in _NOT_PARKED else value
    return ''


def anchor_rank(a: Path, session_id: str = '') -> tuple[bool, bool, bool, bool, bool]:
    """Sort key for choosing among anchors, lowest first: not anchor-shaped, then
    content-terminal, then parked, then not last written by `session_id`, then older
    than STALE_AFTER_S. Ownership comes after the three liveness keys, so an owned
    file that is not a live track never beats one that is, and before staleness, so
    the session's own track beats a newer one of another session. With no session id,
    or no owner record, the ownership key is equal for every anchor and today's order
    stands. Staleness comes last, so it only separates anchors that are otherwise
    equally ranked."""
    text = _read(a)
    return (
        not is_anchor_shaped(text),
        is_content_terminal(text),
        bool(parked_reason(text)),
        not (bool(session_id) and owner_of(a) == session_id),
        time.time() - _mtime(a) > STALE_AFTER_S,
    )


def select_anchor(open_anchors: list[Path], session_id: str = '') -> tuple[Path, list[Path]]:
    """Choose the anchor to inject plus the others to warn about. The primary is the
    newest genuinely-active anchor; a file that is not shaped like an anchor at all,
    and a content-terminal-but-unrenamed anchor, are de-ranked and become primary
    only when nothing better remains (the recovery path never drops to zero bytes).
    `open_anchors` is newest-first; the sort is stable, so recency still decides
    within a rank, and `others` keeps that order minus the primary. A parked anchor
    ranks below every live track and above a content-terminal one. An anchor
    `session_id` last wrote ranks above the other live ones (see `anchor_rank`)."""
    primary = sorted(open_anchors, key=lambda a: anchor_rank(a, session_id))[0]
    return primary, [a for a in open_anchors if a != primary]


def list_stale(anchors_dir: Path) -> list[str]:
    """Rename commands for content-terminal-but-unrenamed anchors — the mechanical
    core of the /anchor close --stale cycle-end sweep. Returns the exact `mv` lines;
    it never runs them (the rename is the operator's deliberate close action)."""
    return [
        f'mv {f.name} {f.stem}.closed.md'
        for f in find_open_anchors(anchors_dir)
        if is_content_terminal(_read(f))
    ]


def split_head(text: str) -> tuple[str, bool]:
    """Return (head, has_tail): the content above the first TAIL_MARKER line,
    or the whole text when no marker exists. A marker with an empty HEAD is a
    malformed v1 anchor — fall back to whole-file rather than inject nothing
    (0 useful bytes on the recovery path is the protocol's cardinal failure)."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == TAIL_MARKER:
            head = '\n'.join(lines[:i])
            if not head.strip():
                return text, False
            return head, True
    return text, False


def split_sections(head: str) -> list[tuple[str, str]]:
    """(name, block) pairs in document order, lossless: joining the blocks with
    newlines reproduces `head`. Content before the first heading is the preamble
    and is named ''. Headings inside fenced code are not boundaries — an anchor
    that pastes a shell transcript would otherwise be shredded at every `#`."""
    sections: list[tuple[str, str]] = []
    name = ''
    block: list[str] = []
    in_fence = False
    for line in head.splitlines():
        if line.lstrip().startswith('```'):
            in_fence = not in_fence
        match = None if in_fence else HEADING_RE.match(line)
        if match:
            if block:
                sections.append((name, '\n'.join(block)))
            name = match.group(1).strip()
            block = [line]
        else:
            block.append(line)
    if block:
        sections.append((name, '\n'.join(block)))
    return sections


class HeadFit(NamedTuple):
    """What `fit_head` decided: the text to inject, the sections it could not
    afford, whether it had to cut inside one, and the cursor section it reserved
    ('' when the HEAD names none). A named tuple rather than a bare triple
    because the drop line has to SAY the cursor was held back: a manifest that
    reads the same whether or not the reserve happened is the manifest the
    operator already learned to distrust."""

    text: str
    dropped: list[str]
    byte_cut: bool
    cursor_reserved: str


# A heading that opens with the word, not with a longer one (`Nextcloud`, `Next.js`).
_NEXT_ACTION = re.compile(r'[*_` ]*(?:next|pr[o\u00f3]xim[oa]s?)(?![^\W_]|-|\.\w)', re.IGNORECASE)


def _names_cursor(name: str) -> bool:
    return 'cursor' in name.lower()


def _cursor_order(
    headings: list[tuple[int, str]], preface: int = 0
) -> tuple[list[int], int | None]:
    """(indexes of the (level, name) headings that name a cursor, in the order the readers
    try them; the index of the document title or None). A heading named `Cursor` comes
    first, then the others in document order, the title last. The title is the first
    heading after the frontmatter's `preface` of them, of level 1, over deeper ones only."""
    below = [level for level, _ in headings[preface + 1 :]]
    title = preface if below and min(below) > 1 and headings[preface][0] == 1 else None
    order = sorted(
        (i for i, (_, name) in enumerate(headings) if _names_cursor(name)),
        key=lambda i: (i == title, headings[i][1].strip(' *_`#').lower() != 'cursor', i),
    )
    return order, title


def _cursor_spans(sections: list[tuple[str, str]]) -> list[range]:
    """The sections of each cursor, in the order of `_cursor_order`: its heading's and those
    of its subheadings. What stands below a title is not part of it."""
    headed = [
        (i, _heading_level(block.split('\n', 1)[0]), name)
        for i, (name, block) in enumerate(sections)
        if name
    ]
    frontmatter = _frontmatter_lines('\n'.join(block for _, block in sections))
    preface = sum(1 for line in frontmatter if HEADING_RE.match(line))
    order, title = _cursor_order([(level, name) for _, level, name in headed], preface)
    spans = []
    for k in order:
        start, level, _ = headed[k]
        stop = start + 1
        if k != title:
            # Indexed, not sliced: a slice per cursor is quadratic in a file of many.
            later = (headed[j] for j in range(k + 1, len(headed)))
            stop = next((i for i, depth, _ in later if depth <= level), len(sections))
        spans.append(range(start, stop))
    return spans


def _body(sections: list[tuple[str, str]], i: int) -> list[str]:
    """The lines below a section's heading."""
    return sections[i][1].splitlines()[1:]


def cursor_indexes(sections: list[tuple[str, str]]) -> range:
    """Which of `sections` are the cursor that is kept and measured: the first of
    `_cursor_spans` with any text, else the first. Empty when the HEAD names no cursor."""
    spans = _cursor_spans(sections)
    written = (s for s in spans if any(line.strip() for i in s for line in _body(sections, i)))
    return next(written, spans[0] if spans else range(0))


def _cursor_lines(head: str) -> list[str]:
    sections = split_sections(head)
    return [line for i in cursor_indexes(sections) for line in _body(sections, i)]


def _is_next_action(name: str) -> bool:
    return bool(_NEXT_ACTION.match(name))


def _size(sections: list[tuple[str, str]], indexes) -> int:
    return sum(len(sections[i][1]) + 1 for i in indexes)


def _trim_cursor(sections: list[tuple[str, str]], cursor: range) -> list[int]:
    """What is reserved of a cursor that does not fit whole: what stands directly below its
    heading and the next action, then its other subsections, smallest first, while they
    fit. A deeper heading goes with the one above it."""
    groups: list[list[int]] = []
    top = 0  # the level of the last group's own heading
    for i in cursor[1:]:
        level = _heading_level(sections[i][1].split('\n', 1)[0])
        if groups and level > top:
            groups[-1].append(i)
        else:
            groups.append([i])
            top = level
    kept = [cursor.start]
    others = []
    for group in groups:
        if any(_is_next_action(sections[i][0]) for i in group):
            kept += group
        else:
            others.append(group)
    used = _size(sections, kept)
    for group in sorted(others, key=lambda g: _size(sections, g)):
        used += _size(sections, group)
        if used > MAX_CONTEXT_CHARS:
            break
        kept += group
    return sorted(kept)


def fit_head(head: str) -> HeadFit:
    """Reserve the cursor, then spend the rest of the injection budget top-down
    on whole sections.

    Document order is still the drop order for everything else: the first
    section that does not fit ends the injection and everything after it is
    dropped, so a HEAD written worst-loss-first degrades predictably instead of
    being cut mid-sentence.

    The cursor is the exception, and it is the reason this function changed. Pure
    document order lost the cursor on four separate nights AFTER the survival-order
    doctrine and the drop manifest shipped, because the natural anchor grows
    chronologically and an author who obeys the order still writes a standing-
    directives block above the cursor. Naming a section in a manifest does not
    return it to the reader; the cursor is the one section a resuming session
    cannot do without, so it is taken off the top of the budget and re-inserted in
    its own document position — the reserve changes what survives, not where it
    appears.

    The subsections of the cursor are the cursor: they are reserved with it, and when
    the whole does not fit, `_trim_cursor` says which of them are.

    The byte cut survives as the floor, for the cases sections cannot help: an
    anchor with no headings to cut on, a first section that alone overruns, and a
    cursor that alone overruns (kept and cut, because a bloated cursor still beats
    no cursor). Injecting nothing on the recovery path is the protocol's cardinal
    failure, so a cut always beats silence — and the signals stay distinct, because
    "I dropped History", "I held the cursor back" and "I cut you off mid-word" are
    different things to tell a reader."""
    if len(head) <= MAX_CONTEXT_CHARS:
        return HeadFit(head, [], False, '')
    sections = split_sections(head)
    if len(sections) < 2:
        return HeadFit(head[:MAX_CONTEXT_CHARS], [], True, '')
    cursor = cursor_indexes(sections)
    kept = list(cursor)
    if _size(sections, kept) > MAX_CONTEXT_CHARS:
        kept = _trim_cursor(sections, cursor)
    if _size(sections, kept) <= MAX_CONTEXT_CHARS:
        return _spend_budget(head, sections, cursor, kept)
    block = '\n'.join(sections[i][1] for i in kept)
    at, whole = 0, set()  # the reserved sections that begin before the cut
    for i in kept:
        if at < MAX_CONTEXT_CHARS:
            whole.add(i)
        at += len(sections[i][1]) + 1
    lost = [n or '(preamble)' for i, (n, _) in enumerate(sections) if i not in whole]
    return HeadFit(block[:MAX_CONTEXT_CHARS], lost, True, sections[cursor.start][0])


def _spend_budget(
    head: str, sections: list[tuple[str, str]], cursor: range, reserved: list[int]
) -> HeadFit:
    """Fill the budget in document order, with the `reserved` sections of the cursor
    already paid for. Kept sections are re-joined in document order, so the injected HEAD
    still reads as the file it came from."""
    kept: set[int] = set(reserved)
    used = _size(sections, reserved)
    overran = False
    for i, (_name, block) in enumerate(sections):
        if i in cursor:
            continue
        cost = len(block) + 1
        if overran or used + cost > MAX_CONTEXT_CHARS:
            overran = True  # order is a priority, not a packing problem
            continue
        kept.add(i)
        used += cost
    dropped = [name or '(preamble)' for i, (name, _) in enumerate(sections) if i not in kept]
    if not kept:
        # No cursor to reserve and the first section alone overruns. Cut inside
        # it, and still name the sections beyond it that were lost whole.
        return HeadFit(head[:MAX_CONTEXT_CHARS], dropped[1:], True, '')
    text = '\n'.join(sections[i][1] for i in sorted(kept))
    return HeadFit(text, dropped, False, sections[cursor.start][0] if cursor else '')


def entry_id(line: str) -> str:
    """The id a cursor bullet opens with, '' when it has none: a number in its plain
    decimal form (`[07]` and an older anchor's `Step 7` are both '7'), or a track's name.
    A checkbox (`[x]`, `[ ]`) and a link are not ids."""
    m = _BRACKET_ID.match(line)
    name = m.group(1).rstrip() if m else ''
    if name not in ('', 'x', 'X'):
        return _plain_id(name)
    m = _CURSOR_STEP.match(line)
    return str(int(m.group(1))) if m else ''


def _is_number(raw: str) -> bool:
    return raw.isascii() and raw.isdigit()


def _plain_id(raw: str) -> str:
    return str(int(raw)) if _is_number(raw) else raw


def _is_fence(line: str) -> bool:
    return line.lstrip().startswith('```')


def _fenced(lines: list[str]) -> list[bool]:
    """For each line, whether it is part of a code fence that these lines also close. An
    open fence covers nothing, so it hides no entry from a reader."""
    mask = [False] * len(lines)
    opened = None
    for i, line in enumerate(lines):
        if _is_fence(line):
            if opened is None:
                opened = i
            else:
                mask[opened : i + 1] = [True] * (i + 1 - opened)
                opened = None
    return mask


def numbered_entries(lines: list[str]) -> list[tuple[int, str]]:
    """(N, line) for each numbered entry among a cursor section's lines, in document
    order. An older anchor's indented `Step N` bullet counts, except below a bracketed
    entry, where it is that entry's own text. A bullet inside a code fence is no entry."""
    out = []
    bracketed = False
    fenced = _fenced(lines)
    for i, line in enumerate(lines):
        if fenced[i]:
            continue
        found = entry_id(line)
        if line[:1] not in (' ', '\t') and line.strip():
            bracketed = bool(found and _BRACKET_ID.match(line))
        elif bracketed:
            continue
        if _is_number(found):
            out.append((int(found), line))
    return out


def anchor_cursor(text: str) -> str:
    """The cursor entry a reader needs to judge whether a dormant anchor's claim is
    still true. A pointer that shows only path, title and age cannot be acted on; one
    that shows "Phase 1 IN PROGRESS" against a four-day-old file can. The first cursor
    of `_cursor_spans` that shows something. '' when none does."""
    head, _ = split_head(text)
    sections = split_sections(head)
    shown = (_span_shown(sections, span) for span in _cursor_spans(sections))
    return next(filter(None, shown), '')


def _span_shown(sections: list[tuple[str, str]], span: range) -> str:
    """What one cursor shows: the text directly below its heading and, only without any,
    the first line of the next action, else the highest numbered entry of its
    subsections. Never a finished item because it came first."""
    direct = _entry_shown(_body(sections, span.start))
    if direct:
        return direct
    named = next((i for i in span[1:] if _is_next_action(sections[i][0])), None)
    if named is not None:
        return _first_text(_body(sections, named))
    entries = [e for i in span[1:] for e in numbered_entries(_body(sections, i))]
    return _first_text([max(entries, key=lambda e: e[0])[1]]) if entries else ''


def _entry_shown(lines: list[str]) -> str:
    """The numbered entry with the highest N (a chronological cursor ends with the newest,
    so its first line is the oldest), else the first content line, which in a cursor of
    tracks is the one that acts next."""
    numbered = numbered_entries(lines)
    return _first_text([max(numbered, key=lambda e: e[0])[1]] if numbered else lines)


def _first_text(lines: list[str]) -> str:
    return next(filter(None, (line.strip().lstrip('-*').strip()[:160] for line in lines)), '')


def newest_step(head: str) -> int | None:
    """The highest number among the numbered entries of the cursor, its subsections
    included, and of the other sections that name one, None when there is none. Bullets
    only: a `[3]` in prose, or elsewhere, is not a cursor entry. Pure, so the report and
    the writer share one reading."""
    sections = split_sections(head)
    counted = {*cursor_indexes(sections), *(span.start for span in _cursor_spans(sections))}
    numbers = (n for i in counted for n, _ in numbered_entries(_body(sections, i)))
    return max(numbers, default=None)


def _file_lines(text: str) -> tuple[str, list[str], str]:
    """(byte-order mark or '', the lines with their terminators, the line ending for a
    new line): what an edit needs to keep every byte it does not mean to change."""
    bom = _BOM if text.startswith(_BOM) else ''
    body = text[len(bom) :]
    return bom, body.splitlines(keepends=True), '\r\n' if '\r\n' in body else '\n'


def _head_end(lines: list[str]) -> int:
    """The index of the tail marker's line, or the line count when there is none. A
    marker over an empty HEAD is malformed: whole file, as `split_head` reads it."""
    for i, line in enumerate(lines):
        if line.strip() == TAIL_MARKER:
            return i if ''.join(lines[:i]).strip() else len(lines)
    return len(lines)


def _frontmatter_close(lines: list[str], end: int) -> int:
    """The index of the `---` line that closes the frontmatter; ValueError names the
    fence that is missing."""
    if not lines or lines[0].strip() != '---':
        raise ValueError('no `---` frontmatter block at line 1')
    close = next((j for j in range(1, end) if lines[j].strip() == '---'), None)
    if close is None:
        raise ValueError('no closing `---` line for the frontmatter block')
    return close


def _cursor_span(lines: list[str], start: int, end: int) -> tuple[int, int]:
    """(index of the cursor's heading, index of the next heading) within start..end,
    read as `split_sections` does. ValueError when the HEAD has no cursor."""
    headings = []  # (index, level, name)
    in_fence = False
    for j in range(start, end):
        raw = lines[j].rstrip('\r\n')
        if _is_fence(raw):
            in_fence = not in_fence
        match = None if in_fence else HEADING_RE.match(raw)
        if match:
            headings.append((j, _heading_level(raw), match.group(1).strip()))
    order, _ = _cursor_order([(level, name) for _, level, name in headings])
    if not order:
        raise ValueError('no Cursor section in the HEAD')
    at = order[0]
    stop = headings[at + 1][0] if at + 1 < len(headings) else end
    return headings[at][0], stop


def bump_step(text: str, entry: str) -> tuple[str, int]:
    """Return (new text, new number): `- [<new>] entry` inserted above the first entry
    of the HEAD's cursor section, numbered one past the cursor's newest. The frontmatter
    is never touched (a `step:` line there is ignored). Line endings and every other
    byte are kept: the text is edited as a list of lines that still carry their
    terminators. Raises ValueError, naming what is missing (the frontmatter fences, the
    cursor), before anything is changed."""
    bom, lines, eol = _file_lines(text)
    end = _head_end(lines)
    heading, stop = _cursor_span(lines, _frontmatter_close(lines, end) + 1, end)
    new = (newest_step(''.join(lines[:end])) or 0) + 1

    fenced = _fenced(lines[heading + 1 : stop])
    section = [j for j in range(heading + 1, stop) if not fenced[j - heading - 1]]
    at = next((j for j in section if _TOP_BULLET.match(lines[j])), None)
    if at is None:
        at = next((j for j in section if _BULLET.match(lines[j])), None)
    if at is None:
        at = heading + 1
        while at < stop and not lines[at].strip():
            at += 1
    if not lines[heading].endswith('\n'):
        lines[heading] += eol
    lines.insert(at, f'- [{new}] {entry}{eol}')
    return bom + ''.join(lines), new


class CursorUnit(NamedTuple):
    """A piece of a cursor section that is kept, replaced or moved as one, with the blank
    lines inside and below it. `kind` is 'item' (a list item), 'fence', 'table' or
    'line'; `id` is '' for all but an entry."""

    id: str
    kind: str
    lines: list[str]


def _heading_level(line: str) -> int:
    """The number of `#` of a heading line, 0 for any other line."""
    return len(line) - len(line.lstrip('#')) if HEADING_RE.match(line.rstrip('\r\n')) else 0


def _is_indented(line: str) -> bool:
    return line[0] in ' \t'


def _shown(line: str) -> str:
    return line.strip()[:MAX_CANDIDATE_CHARS]


def cursor_units(lines: list[str], level: int, where: str) -> list[CursorUnit]:
    """The lines of a cursor's body cut into units, lossless and in document order. An
    indented line belongs to the unit above it. A list item with no id also holds the
    lines wrapped below it, and rows of a table stay together; an entry holds only its
    indented lines, and any other line stands alone. Raises ValueError, naming `where`,
    for a shape the readers of the anchor could take for another: a heading outside a
    fence, or one indented or in a fence when it could be a section's (`level` is the
    Cursor's own), a fence they pair differently than Markdown, one left open, and a fence of an entry with a
    line that is not indented."""
    units: list[CursorUnit] = []
    in_fence = False
    gap = True  # nothing, or a blank line, stands right above
    for line in lines:
        blank = not line.strip()
        if in_fence:
            depth = _heading_level(line)
            if depth > 1 or depth == level:
                raise ValueError(
                    f'{where} has what may be a section heading inside a code fence: {_shown(line)}'
                )
            if units[-1].id and not blank and not _is_indented(line):
                raise ValueError(
                    f'{where} has a code fence in the entry {units[-1].id} with a line that is '
                    f'not indented: {_shown(line)}'
                )
            if _is_fence(line):
                if line.strip() != '```':
                    raise ValueError(
                        f'{where} has a code fence that does not close plainly: {_shown(line)}'
                    )
                in_fence = False
            units[-1].lines.append(line)
            gap = False
            continue
        if blank:
            if units:
                units[-1].lines.append(line)
            gap = True
            continue
        if _ODD_FENCE.match(line):
            raise ValueError(
                f'{where} has a code fence that is not a plain ``` line, and the readers of the '
                f'anchor do not see its end: {_shown(line)}'
            )
        if _heading_level(line):
            raise ValueError(f'{where} holds a heading, which ends the section: {_shown(line)}')
        depth = _heading_level(line.lstrip(' ')) if _FEW_SPACES.match(line) else 0
        if depth > 1 or depth == level:
            raise ValueError(
                f'{where} has an indented line that Markdown reads as a heading: {_shown(line)}'
            )
        in_fence = _is_fence(line)
        if _is_indented(line) and units:
            units[-1].lines.append(line)
        else:
            if in_fence:
                kind = 'fence'
            elif _LIST_ITEM.match(line):
                kind = 'item'
            else:
                kind = 'table' if '|' in line else 'line'
            above = units[-1] if units and not gap else None
            wrapped = kind in ('table', 'line') and above is not None and not above.id
            if wrapped and (above.kind == 'item' or above.kind == kind == 'table'):
                above.lines.append(line)
            else:
                units.append(CursorUnit(entry_id(line) if kind == 'item' else '', kind, [line]))
        gap = False
    if in_fence:
        raise ValueError(f'{where} leaves a ``` code fence open')
    return units


def _trim_blank(lines: list[str]) -> list[str]:
    """`lines` without its leading and trailing blank lines."""
    filled = [i for i, line in enumerate(lines) if line.strip()]
    return lines[filled[0] : filled[-1] + 1] if filled else []


def _wording(lines: list[str]) -> list[str]:
    """What two units are compared by: the lines, less trailing space and outer blanks."""
    return [line.rstrip() for line in _trim_blank(lines)]


def check_cursor_text(lines: list[str], level: int) -> list[CursorUnit]:
    """The units of a new Cursor text. ValueError when it cannot be the body of a Cursor:
    nothing in it, the tail marker, a shape `cursor_units` refuses, a top-level bullet
    with no id, an id twice, or an entry that is indented, which no reader would see."""
    if not lines:
        raise ValueError('needs the new Cursor text on stdin, and it is empty')
    if any(line.strip() == TAIL_MARKER for line in lines):
        raise ValueError(f'the new text holds the tail marker {TAIL_MARKER}')
    if lines[0][0].isspace():
        raise ValueError(
            'the new text starts with an indented line, and an entry starts at the first '
            f'column: {_shown(lines[0])}'
        )
    units = cursor_units(lines, level, 'the new text')
    seen = set()
    for unit in units:
        if unit.id:
            if unit.id in seen:
                raise ValueError(f'the new text uses the id {unit.id} twice')
            seen.add(unit.id)
            continue
        if unit.kind == 'item' and unit.lines[0][0] in '-*+':
            raise ValueError(
                'a bullet of the new text opens with no id (`- [N] ` or `- [track] `): '
                + _shown(unit.lines[0])
            )
        fenced = _fenced(unit.lines)
        for i, line in enumerate(unit.lines):
            nested = line.strip()
            if fenced[i] or not _is_indented(line):
                continue
            if _BRACKET_ID.match(nested) and entry_id(nested):
                raise ValueError(
                    'the new text has an indented entry under a line that is not one; an entry '
                    f'starts at the first column: {_shown(line)}'
                )
    return units


def _take(wanted: list[str], text: list[str], taken: set[int]) -> bool:
    """Whether `wanted` stands in `text` as consecutive lines that no earlier call took;
    if so they are taken. A line of the new text stands for one old line, not for two."""
    for at in range(len(text) - len(wanted) + 1):
        span = range(at, at + len(wanted))
        if text[at : at + len(wanted)] == wanted and taken.isdisjoint(span):
            taken.update(span)
            return True
    return False


def _only_cursor(lines: list[str], start: int, end: int) -> tuple[int, int]:
    """`_cursor_span`, for an edit that replaces the section: ValueError also when more
    than one heading of the HEAD names a cursor, when a deeper heading cuts the section
    short, and when a fence is left open below it, since the end is then a guess."""
    heading, stop = _cursor_span(lines, start, end)
    fenced = _fenced(lines[:end])
    named = [
        _shown(line)
        for i, line in enumerate(lines[:end])
        if not fenced[i] and _heading_level(line) and _names_cursor(line.lstrip('#'))
    ]
    if len(named) > 1:
        raise ValueError(
            f'{len(named)} headings of the HEAD name a cursor, and the readers would take any of '
            f'them: {"; ".join(named)}; rename all but one'
        )
    if stop < end and _heading_level(lines[stop]) > _heading_level(lines[heading]):
        raise ValueError(
            f'the present Cursor has a sub-heading, {_shown(lines[stop])}, and the text below it '
            'would stay; fold that text by hand, or make the heading a line'
        )
    if sum(map(_is_fence, lines[heading + 1 : end])) % 2:
        raise ValueError(
            'the HEAD leaves a ``` code fence open in or below the Cursor, so the end of the '
            'section cannot be told; close it'
        )
    return heading, stop


class CursorEdit(NamedTuple):
    """What `set_cursor` made: the anchor's new text, how many lines it moved to the
    TAIL, and the ids of the entries kept with another wording, whose old text is gone."""

    text: str
    moved: int
    replaced: list[str]


def set_cursor(text: str, body: str, fold: list[str], stamp: str) -> CursorEdit:
    """Put `body` in place of the cursor section's text and move to the end of the TAIL,
    under a heading dated `stamp`, word for word, each old entry whose id is in `fold`
    and each old unit with no id that does not stand whole in `body`. An entry of `body`
    with an old entry's id replaces its text. The blank lines around the section's text
    and every byte outside it are kept; the new lines take the file's line ending. Raises
    ValueError, before anything is changed, when the section cannot be told apart
    (`_only_cursor`, `cursor_units`), when the text cannot be a Cursor
    (`check_cursor_text`) or when an old line would be lost: an entry neither in `body`
    nor in `fold`, two old entries of which `body` keeps one, or something to move and no
    tail marker."""
    bom, lines, eol = _file_lines(text)
    end = _head_end(lines)
    try:
        start = _frontmatter_close(lines, end) + 1
    except ValueError:
        start = 0  # nothing here reads the frontmatter
    heading, stop = _only_cursor(lines, start, end)
    level = _heading_level(lines[heading])

    new = _trim_blank(body.replace('\r\n', '\n').replace('\r', '\n').splitlines(keepends=True))
    new_units = check_cursor_text(new, level)
    entries = {unit.id: unit for unit in new_units if unit.id}

    first, last = heading + 1, stop
    while first < last and not lines[first].strip():
        first += 1
    while last > first and not lines[last - 1].strip():
        last -= 1
    try:
        old = cursor_units(lines[first:last], level, 'the present Cursor')
    except ValueError as e:
        raise ValueError(f'{e}; edit that line in the anchor by hand first') from None
    old_ids = [unit.id for unit in old if unit.id]
    folded = {_plain_id(i) for i in fold}
    unknown = [i for i in fold if _plain_id(i) not in old_ids]
    if unknown:
        raise ValueError(
            f'no entry of the present Cursor has the id {", ".join(unknown)} '
            f'(its ids: {", ".join(old_ids) or "none"})'
        )
    lost = [i for i in old_ids if i not in folded and i not in entries]
    if lost:
        raise ValueError(
            f'old entries neither kept nor folded: {", ".join(lost)}; keep each in the new '
            'text, or name its id after the anchor to move it below the tail marker'
        )
    twice = sorted({i for i in old_ids if i not in folded and old_ids.count(i) > 1})
    if twice:
        raise ValueError(
            f'more than one old entry has the id {", ".join(twice)}; name it after the anchor '
            'to move them below the tail marker'
        )

    wording = _wording(new)
    taken: set[int] = set()
    at = 0
    for unit in new_units:  # the lines of an entry the old text has stand for that entry
        if unit.id in old_ids:
            taken.update(range(at, at + len(unit.lines)))
        at += len(unit.lines)
    moved = []
    replaced = []
    for unit in old:
        if unit.id in folded:
            moved += unit.lines
        elif unit.id:
            if _wording(unit.lines) != _wording(entries[unit.id].lines):
                replaced.append(unit.id)
        elif not _take(_wording(unit.lines), wording, taken):
            moved += unit.lines
    moved = _trim_blank(moved)
    tail = lines[end:]
    if moved:
        if not tail:
            raise ValueError(
                f'the anchor has no {TAIL_MARKER} line, so there is nowhere to move old lines; '
                'add that line after the HEAD'
            )
        if not tail[-1].endswith('\n'):
            tail[-1] += eol
        if tail[-1].strip():
            tail.append(eol)
        tail += [f'## Folded from the Cursor, {stamp}{eol}', eol, *moved]

    replacement = ''.join(new)
    if not replacement.endswith('\n'):
        replacement += '\n'
    before = lines[:first]
    if not before[-1].endswith('\n'):
        before[-1] += eol
    text = ''.join(before) + replacement.replace('\n', eol) + ''.join(lines[last:end] + tail)
    return CursorEdit(bom + text, sum(1 for line in moved if line.strip()), replaced)


def longest_entry(cursor_lines: list[str]) -> tuple[str, int] | None:
    """(id, characters) of the longest entry with an id among a cursor section's lines,
    counted without the blank lines around it; the first of equals, None when no entry
    has an id. An entry is its bullet and the indented lines under it, as in
    `cursor_units`, which is not called here because it refuses text that this report
    must still measure."""
    runs: list[tuple[str, list[str]]] = []
    fenced = _fenced(cursor_lines)
    for i, line in enumerate(cursor_lines):
        if line.strip() and not _is_indented(line):
            runs.append(('' if fenced[i] else entry_id(line), [line]))
        elif runs:
            runs[-1][1].append(line)
    entries = [(found, len('\n'.join(_trim_blank(run)))) for found, run in runs if found]
    return max(entries, key=lambda e: e[1], default=None)


def _is_blank_or_frontmatter(block: str) -> bool:
    """True for a blank block, and for a closed frontmatter block with nothing but blank
    lines after it."""
    if not block.strip():
        return True
    lines = block.splitlines()
    close = len(_frontmatter_lines(block)) + 1
    closed = lines[0].strip() == '---' and len(lines) > close
    return closed and not ''.join(lines[close + 1 :]).strip()


def section_lines(head: str) -> list[str]:
    """One line per HEAD section, in document order: its heading and its size in
    characters, the heading included. The first cursor section's line also names its
    longest entry by id. The text above the first heading gets a line only when it holds
    more than the frontmatter. Past MAX_SECTION_LINES the cursor and the largest of the
    others keep their lines and the rest are counted: a document parked in the folder can
    have hundreds of headings. No size is judged here: nothing measured a limit for a
    section or an entry."""
    out = []
    weights = []  # what a line is kept by: the size, the cursor above all
    sections = split_sections(head)
    cursor = cursor_indexes(sections)
    for i, (name, block) in enumerate(sections):
        if not name and _is_blank_or_frontmatter(block):
            continue
        weights.append(len(block))
        shown = name or '(preamble)'
        if len(shown) > MAX_SECTION_NAME_CHARS:
            shown = shown[: MAX_SECTION_NAME_CHARS - 3] + '...'
        line = f'{shown}: {len(block)}'
        if i in cursor:
            weights[-1] = len(head) + 1
        if cursor and i == cursor.start:
            longest = longest_entry(_cursor_lines(head))
            if longest:
                line += f' (longest [{longest[0]}]: {longest[1]})'
        out.append(line)
    if len(out) <= MAX_SECTION_LINES:
        return out
    by_weight = sorted(range(len(out)), key=lambda i: weights[i], reverse=True)
    kept = sorted(by_weight[:MAX_SECTION_LINES])
    return [out[i] for i in kept] + [f'and {len(out) - len(kept)} more']


def head_fit_lines(text: str) -> list[str]:
    """What the injection would do to this anchor at its current size: head
    characters, the budget, the size of each section (`section_lines`), the cursor
    section reserved, and the sections that would drop.

    The hook computes exactly this on every injection and the author had no way to
    ask for it — so the byte counter was hand-written three times in one session
    and a head still went out 118 bytes over budget. Measuring the HEAD, not the
    file, is the point: the TAIL stays on disk and shrinking it buys nothing.

    The unit is characters because that is what `fit_head` spends: `len()` over a
    str. A figure labelled bytes differs from it on any non-ASCII anchor, and near
    the budget that difference decides whether the author trims.

    The cursor line reads the HEAD itself rather than `fit.cursor_reserved`: a head
    within budget returns early with nothing reserved, and reading that empty
    reservation as "no cursor" told an author a false thing about the anchor on
    the common case."""
    head, has_tail = split_head(text)
    fit = fit_head(head)
    over = len(head) - MAX_CONTEXT_CHARS
    verdict = f'OVER by {over}' if over > 0 else f'headroom {-over}'
    lines = [f'head: {len(head)} chars / budget {MAX_CONTEXT_CHARS} chars  {verdict}']
    lines.extend(section_lines(head))
    if has_tail:
        lines.append('tail: below the marker, on disk, not injected')
    sections = split_sections(head)
    cursor = next((sections[i][0] for i in cursor_indexes(sections)), '')
    if fit.cursor_reserved:
        lines.append(f'cursor reserved: {fit.cursor_reserved}')
    elif not cursor:
        lines.append('cursor reserved: (none - this HEAD names no cursor)')
    elif over <= 0:
        lines.append(f'cursor: {cursor} (no reservation needed - the head fits)')
    else:
        lines.append(f'cursor: {cursor} (not reserved - no other section to drop)')
    lines.append(f'would drop: {", ".join(fit.dropped) if fit.dropped else "(nothing)"}')
    if fit.byte_cut:
        lines.append('and would still be cut mid-section: one section alone overruns the budget')
    return lines


def head_fit_report(anchor: Path) -> list[str]:
    """`head_fit_lines` for an anchor file on disk."""
    return head_fit_lines(_read(anchor))


def list_dormant(anchors_dir: Path, min_age_s: float = DORMANT_AFTER_S) -> list[str]:
    """Open, still-ACTIVE anchors untouched beyond min_age_s: name, age, title and
    the cursor each still asserts. `list_stale` cannot reach these — it keys on
    content that reads as done, and an anchor abandoned mid-cursor never says so.
    Read at the moment a new anchor is armed, which is the one moment a human is
    reliably present to answer close-or-adopt. Anchors carrying a `parked:` field
    are listed after the dormant ones, under a `parked:` heading line. An anchor with
    an owner record ends with `| owner: <session id>`."""
    now = time.time()
    out = []
    parked = []
    for f in find_open_anchors(anchors_dir):
        age_s = now - _mtime(f)
        text = _read(f)
        waits = parked_reason(text)
        if age_s < min_age_s and not waits:
            continue
        if is_content_terminal(text):
            continue  # list_stale owns the closed-but-unrenamed ones
        line = f'{f.name}  {int(age_s // 3600)}h  {anchor_title(text)}'
        if waits:
            # Deliberately waiting, so not dormant: listed apart, at any age, with
            # what it waits on, and never offered for close-or-adopt.
            line += f'  | parked: {waits}'
        cursor = anchor_cursor(text)
        if cursor:
            line += f'  | cursor: {cursor}'
        recorded = owner_of(f)
        if recorded:
            line += f'  | owner: {recorded}'
        (parked if waits else out).append(line)
    if parked:
        out.append('parked:')
        out.extend('  ' + line for line in parked)
    return out


def _other_open_warning(other_open: list[Path] | None) -> str:
    """The concurrent-tracks warning block, shared by both tiers; '' when alone."""
    if not other_open:
        return ''
    names = ', '.join(f.name for f in other_open[:MAX_NAMED_OPEN])
    if len(other_open) > MAX_NAMED_OPEN:
        names += f' and {len(other_open) - MAX_NAMED_OPEN} more'
    warn = (
        f'WARNING - {len(other_open)} other open anchor(s) in this dir: {names}. '
        'Concurrent tracks share this cwd; if this anchor is not your '
        "track's, read the right one before acting."
    )
    strays = [f for f in other_open if not is_anchor_shaped(_read(f))]
    if strays:
        names = ', '.join(f.name for f in strays[:MAX_NAMED_OPEN])
        more = len(strays) - MAX_NAMED_OPEN
        warn += (
            f' {len(strays)} of them read as "not an anchor" (no format: anchor/... line and '
            f'no cursor section): {names}' + (f' (+{more} more)' if more > 0 else '') + '.'
        )
    waiting = [(f, parked_reason(_read(f))) for f in other_open]
    waiting = [(f, why) for f, why in waiting if why]
    if waiting:
        listed = '; '.join(f'{f.name} (parked: {why})' for f, why in waiting[:MAX_NAMED_OPEN])
        more = len(waiting) - MAX_NAMED_OPEN
        warn += (
            f' {len(waiting)} of them are parked, not live: {listed}'
            + (f' (+{more} more)' if more > 0 else '')
            + '.'
        )
    terminal = [f for f in other_open if is_content_terminal(_read(f))]
    if terminal:
        cmds = '; '.join(f'mv {f.name} {f.stem}.closed.md' for f in terminal[:MAX_NAMED_OPEN])
        more = len(terminal) - MAX_NAMED_OPEN
        warn += (
            f' {len(terminal)} read as closed in-content but were never renamed; '
            f'close each: {cmds}' + (f' (+{more} more)' if more > 0 else '')
        )
    return warn


def _moved_line(moved: CwdMove) -> str:
    """The header line naming both directories of a session that moved."""
    return (
        f'This session started in {moved.start} and now runs in {moved.cwd}; anchors '
        'are looked up in both; the better-ranked anchor is used, and the start '
        'directory wins a tie.'
    )


def _warning(other_open: list[Path] | None, moved: CwdMove | None = None) -> str:
    """The one warning line: concurrent tracks in this directory, then the open
    anchors of whichever directory lost (the current one when the start
    directory won, the start one when the current directory won)."""
    warn = _other_open_warning(other_open)
    if moved is None or not moved.elsewhere:
        return warn
    names = ', '.join(f.name for f in moved.elsewhere[:MAX_NAMED_OPEN])
    if len(moved.elsewhere) > MAX_NAMED_OPEN:
        names += f' and {len(moved.elsewhere) - MAX_NAMED_OPEN} more'
    if moved.chose_start:
        also = (
            f'WARNING - {len(moved.elsewhere)} open anchor(s) also in the current directory '
            f"{moved.elsewhere[0].parent}: {names}. The start directory's anchor was chosen; "
            'if your track is one of those, read it before acting.'
        )
    else:
        also = (
            f'WARNING - {len(moved.elsewhere)} open anchor(s) also in the start directory '
            f"{moved.elsewhere[0].parent}: {names}. The current directory's anchor was chosen "
            "because the start directory's was not a live track (stale, parked, finished or "
            'not an anchor); if your track is one of those, read it before acting.'
        )
    return f'{warn} {also}' if warn else also


def anchor_title(text: str) -> str:
    """First markdown heading (or first non-empty line) of the HEAD, minus any
    leading frontmatter block — the one-line identity the pointer tier shows."""
    head, _ = split_head(text)
    lines = head.splitlines()
    start = 0
    if lines and lines[0].strip() == '---':
        for j in range(1, len(lines)):
            if lines[j].strip() == '---':
                start = j + 1
                break
    for line in lines[start:]:
        s = line.strip()
        if s.startswith('#'):
            title = s.lstrip('#').strip()
            if title:
                return title[:120]
    for line in lines[start:]:
        s = line.strip()
        if s and s.lstrip('#').strip():
            return s[:120]
    return '(untitled)'


def build_context(
    anchor: Path,
    other_open: list[Path] | None = None,
    source: str = '',
    moved: CwdMove | None = None,
    owner: str = '',
    age_h: int | None = None,
) -> str:
    """FULL tier: the anchor HEAD (bounded), plus the concurrent-tracks warning.
    source=startup gets a conditional header: a fresh process may be the run
    restarting or an unrelated start (a subprocess of another tool) in the same
    directory, so the anchor's authority is stated as conditional. Every other
    source keeps the unconditional header. `moved` adds the line naming both
    directories and the current directory's anchors to the warning; `owner` adds
    the line naming the other session that last wrote it; `age_h` (hours, set only for
    a session's own stale anchor) adds a line giving the anchor's age.
    Race-safe read: an anchor renamed/deleted after selection (a concurrent
    session closing it) degrades to a path-only context — never a raise that
    would skip both the injection AND the failure telemetry."""
    raw = _read(anchor)
    text, has_tail = split_head(raw)
    fit = fit_head(text)
    text = fit.text

    if source == 'startup':
        rule = (
            'If this session is that run restarting, re-read it and continue from '
            'its cursor. If you were started for a different task (for example as a '
            'subprocess of another tool), ignore it and do not act on its cursor.'
        )
    else:
        rule = (
            'Re-read it before acting: verify the real state (git log, files on '
            'disk), then continue from its cursor. Treat it as the source of truth '
            'for run state over any summary above.'
        )
    header = [
        '<control-anchor>',
        f'A control anchor for this project exists at {anchor} (compaction-survival protocol). '
        + rule,
    ]
    if moved is not None:
        header.append(_moved_line(moved))
    if age_h is not None:
        header.append(
            f'This is your own anchor, last updated ~{age_h}h ago: check it against the '
            'real state before acting on its cursor.'
        )
    if owner:
        header.append(owner_line(owner))
    if not is_anchor_shaped(raw):
        # It was the best candidate in the directory, so it is injected - but say
        # that it does not read as an anchor, rather than letting a design document
        # arrive wearing the anchor's authority.
        header.append(
            'CAUTION - this file reads as "not an anchor" (no format: anchor/... '
            'line and no cursor section); it was injected because nothing better '
            'was open in that directory.'
        )
    warn = _warning(other_open, moved)
    if warn:
        header.append(warn)
    body = [text]
    if has_tail:
        body.append(
            '[anchor tail (decisions log / resolved history) on disk - read the file if needed]'
        )
    if fit.dropped:
        names = ', '.join(fit.dropped[:MAX_NAMED_DROPPED])
        if len(fit.dropped) > MAX_NAMED_DROPPED:
            names += f' and {len(fit.dropped) - MAX_NAMED_DROPPED} more'
        note = f'[dropped from injection, in HEAD order: {names}'
        if fit.cursor_reserved:
            # Say the reserve happened. A manifest that reads identically whether
            # or not the cursor was held back cannot tell the reader which of the
            # two worlds they are in, and the cursor is the whole question.
            note += f' - cursor reserved ahead of them ("{fit.cursor_reserved}")'
        body.append(note + ' - read the file for them]')
    if fit.byte_cut:
        body.append('[anchor truncated for injection - read the file for the rest]')
    return '\n'.join(header) + '\n---\n' + '\n'.join(body) + '\n</control-anchor>'


def build_parked(
    anchor: Path,
    waits_on: str,
    other_open: list[Path] | None = None,
    moved: CwdMove | None = None,
    owner: str = '',
) -> str:
    """PARKED tier: the one short block a parked anchor gets in place of the full
    or pointer tier: path, what it waits on, and the two ways out. Its body stays
    on disk - a track that is waiting is not the run being resumed."""
    lines = [
        '<control-anchor>',
        f'A control anchor exists at {anchor} but is PARKED: it waits on {waits_on}.',
        f'parked: {waits_on}',
        'Its body is withheld; this is not a live track. To resume it, remove the '
        '`parked:` line from its frontmatter and re-read the file. To close it: '
        f'mv {anchor.name} {anchor.stem}.closed.md',
    ]
    if moved is not None:
        lines.insert(2, _moved_line(moved))
    if owner:
        lines.append(owner_line(owner))
    warn = _warning(other_open, moved)
    if warn:
        lines.append(warn)
    lines.append('</control-anchor>')
    return '\n'.join(lines)


def build_pointer(
    anchor: Path,
    stale_s: float,
    other_open: list[Path] | None = None,
    moved: CwdMove | None = None,
    owner: str = '',
) -> str:
    """POINTER tier for a stale anchor: identity + age + confirm-to-expand +
    the close command — a short pointer, never the 8K body, and never silence.
    (The title is capped; the shared concurrent-tracks warning can extend the
    total when many terminal anchors accumulate — still far under the bound.)"""
    hours = int(stale_s // 3600)
    lines = [
        '<control-anchor>',
        f'A control anchor exists at {anchor} but is STALE: last updated '
        f'~{hours}h ago, so its body is withheld to spare context.',
        f'Title: {anchor_title(_read(anchor))}',
        'If you are continuing that track, read the file now - it is the source '
        'of truth for its run state. If the track is finished, close it: '
        f'mv {anchor.name} {anchor.stem}.closed.md',
    ]
    # The cursor is what makes a stale pointer actionable: path/title/age cannot be
    # checked against reality, but "Phase 1 IN PROGRESS - workflow wf_..." on a
    # four-day-old file can be, and was once wrong while the durable state said so.
    cursor = anchor_cursor(_read(anchor))
    if cursor:
        lines.append(f'Cursor it still asserts: {cursor}')
    if moved is not None:
        lines.insert(2, _moved_line(moved))
    if owner:
        lines.append(owner_line(owner))
    warn = _warning(other_open, moved)
    if warn:
        lines.append(warn)
    lines.append('</control-anchor>')
    return '\n'.join(lines)


def build_owner_pointer(
    anchor: Path,
    owner: str,
    other_open: list[Path] | None = None,
    moved: CwdMove | None = None,
) -> str:
    """OWNER POINTER tier: what a fresh anchor becomes for a session that wrote none of
    the open anchors while the selected one carries another session's record. Path,
    title, the owner, the cursor's newest line, the instruction to read the file when
    this session is resuming that track, and the close command; the body stays on disk.
    No STALE word and no age: the anchor is current, it is just not this session's."""
    text = _read(anchor)
    lines = [
        '<control-anchor>',
        f'A control anchor exists at {anchor}, last written by session {owner}; this '
        'session wrote none of the open anchors, so its body is withheld.',
        f'Title: {anchor_title(text)}',
    ]
    cursor = anchor_cursor(text)
    if cursor:
        lines.append(f'Cursor it asserts: {cursor}')
    lines.append(
        'If this session is resuming that track (for example after a crash restart), read '
        'the file now - it is the source of truth for its run state. Otherwise ignore it '
        'and do not act on its cursor. If the track is finished, close it: '
        f'mv {anchor.name} {anchor.stem}.closed.md'
    )
    if moved is not None:
        lines.insert(2, _moved_line(moved))
    warn = _warning(other_open, moved)
    if warn:
        lines.append(warn)
    lines.append('</control-anchor>')
    return '\n'.join(lines)


def ensure_gitignore(anchors_dir: Path) -> None:
    """Make the anchors directory ignore itself: a `.gitignore` holding exactly `*`
    (the content `/anchor` step 2 specifies), so anchors and the hook's own
    `log.ndjson` never show up as untracked in the user's repository. Create-only:
    an existing `.gitignore` (a file, or anything else at that path) is never
    opened, rewritten or appended to. Best-effort like the telemetry: a failure
    must not block the injection."""
    try:
        with (anchors_dir / '.gitignore').open('x', encoding='utf-8', newline='') as fh:
            fh.write('*')
    except OSError:
        pass  # exists already (the common case), unwritable, or the dir is gone


def append_telemetry(anchors_dir: Path, record: dict) -> None:
    try:
        log = anchors_dir / 'log.ndjson'
        with log.open('a', encoding='utf-8') as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + '\n')
    except Exception:
        return  # telemetry is best-effort, never load-bearing


# The central log: one line per SessionStart outcome and per anchor write, in the
# plugin's data folder, so a measurement finds every run whatever directory the
# session ran in. The per-directory log alone missed worktrees, the home folder and
# every run that found no anchor (the anchors directory it would go to may not exist).
CENTRAL_LOG_SUBDIR = 'anchor-hooks'
RECORD_VERSION = 2
# The outcomes that inject keep today's `anchor-inject` event, so a reader of that
# event counts no new record as an injection. Tier as today's record names it.
INJECTED_TIER = {
    'full': 'full',
    'pointer-stale': 'pointer',
    'pointer-owner': 'pointer',
    'parked': 'parked',
}


def central_log() -> Path:
    """`anchor-hooks/log.ndjson` under CLAUDE_PLUGIN_DATA, else the temporary folder:
    the rule the plugin's other hooks follow."""
    import tempfile

    base = os.environ.get('CLAUDE_PLUGIN_DATA') or tempfile.gettempdir()
    return Path(base) / CENTRAL_LOG_SUBDIR / 'log.ndjson'


def append_central(record: dict) -> None:
    """Best-effort like the per-directory log: an unwritable data folder costs the
    line, never the hook's output or exit code."""
    try:
        log = central_log()
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open('a', encoding='utf-8') as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + '\n')
    except Exception:
        return  # the line is lost, never the hook's output


def plugin_version() -> str | None:
    """The `version` of this plugin's `.claude-plugin/plugin.json`; None when it
    cannot be read."""
    try:
        manifest = Path(__file__).resolve().parents[3] / '.claude-plugin' / 'plugin.json'
        version = json.loads(manifest.read_text(encoding='utf-8')).get('version')
    except Exception:
        return None
    return version if isinstance(version, str) else None


def _guarded(compute):
    """A record field that cannot be computed is null, never a raise."""
    try:
        return compute()
    except Exception:
        return None


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def outcome_record(outcome: str, run: dict) -> dict:
    """The one record a SessionStart run leaves, from what `main` learned before it
    exited (`run`). Fields not learned yet are null. Every field is computed here,
    after the print or in place of it, and each under a guard."""
    payload = run.get('payload') if isinstance(run.get('payload'), dict) else {}
    anchor = run.get('anchor')
    anchors_dir = run.get('anchors_dir')
    cwd = run.get('cwd')
    attempted = run.get('attempted')  # the tier outcome an emit was tried for
    injecting = outcome in INJECTED_TIER or outcome == 'emit-failed'
    if outcome in INJECTED_TIER:
        event = 'anchor-inject'
    elif outcome == 'emit-failed':
        event = 'anchor-inject-failed'
    else:
        event = 'anchor-inject-skipped'

    def dropped():
        if attempted != 'full':
            return 0  # the pointer and parked tiers inject no HEAD, so drop nothing
        return len(fit_head(split_head(_read(anchor))[0]).dropped)

    return {
        'event': event,
        'source': payload.get('source', 'unknown'),
        'session': payload.get('session_id', ''),
        'file': _guarded(lambda: anchor.name),
        'stale': run.get('stale') if injecting else None,
        'tier': INJECTED_TIER.get(attempted) if injecting else None,
        'open_anchors': _guarded(lambda: len(run['open_anchors'])),
        'anchor_dir': None
        if anchors_dir is None
        else _guarded(lambda: 'cwd' if anchors_dir == cwd / '.claude' / 'anchors' else 'start'),
        'ts': _guarded(_utc_now),
        'v': RECORD_VERSION,
        'outcome': outcome,
        'owner': run.get('owner', ''),
        'owns_open_anchor': run.get('owns_open_anchor'),
        'anchor_age_s': _guarded(lambda: round(run['stale_s'])),
        'head_chars': _guarded(lambda: len(split_head(_read(anchor))[0])),
        'dropped': _guarded(dropped) if injecting else None,
        'cwd': None if cwd is None else _guarded(lambda: str(cwd)),
        'anchors_dir': None if anchors_dir is None else _guarded(lambda: str(anchors_dir)),
        'plugin_version': plugin_version(),
    }


def log_outcome(outcome: str, run: dict, error: str = '') -> None:
    """Write the run's one record: to the central log always, and to the anchors
    directory's own log only when that directory already exists (the hook never
    creates one), after making it self-ignoring. Each write carries its own guard,
    so a failed central write never costs the per-directory one, and a raise in the
    per-directory step never reaches `main`'s error path (a second record)."""
    try:
        record = outcome_record(outcome, run)
        if error:
            record['error'] = error
        anchors_dir = run.get('anchors_dir')
        per_dir = anchors_dir is not None and anchors_dir.is_dir()
    except Exception:
        return
    append_central(record)
    if per_dir:
        try:
            ensure_gitignore(anchors_dir)
            append_telemetry(anchors_dir, record)
        except Exception:
            return  # the per-directory line is lost, never a second record


# Ownership: which session last wrote each open anchor. With recency as the only
# tiebreak, a session sharing a directory with another track resumed whichever
# anchor was written last; the record lets a session find its own.
OWNERS_FILE = '.owners.json'


def read_owners(anchors_dir: Path) -> dict[str, str]:
    """The owner record of a directory: anchor filename to the session id that last
    wrote it. Empty when the file is missing, unreadable or not a JSON object, and
    any entry that is not a pair of non-empty strings is left out: a broken record
    is no record."""
    try:
        data = json.loads((anchors_dir / OWNERS_FILE).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items() if isinstance(k, str) and isinstance(v, str) and v}


def owner_of(anchor: Path) -> str:
    """The session id that last wrote `anchor`, '' when there is no record."""
    return read_owners(anchor.parent).get(anchor.name, '')


def _live_entries(anchors_dir: Path, owners: dict[str, str]) -> dict[str, str]:
    """The entries whose file is still an open anchor: a rename to `*.closed.md`
    (or a deletion) drops the entry."""
    return {
        name: sid
        for name, sid in owners.items()
        if not name.endswith('.closed.md') and (anchors_dir / name).is_file()
    }


def _write_owners(anchors_dir: Path, owners: dict[str, str]) -> None:
    """Replace the owner record atomically: a temp file in the same directory, then
    os.replace, so a reader never sees a half-written file. Two sessions writing at
    once can lose one entry (the last replace wins), never corrupt the file.
    Best-effort: every OSError is swallowed and the temp file removed."""
    import tempfile

    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(dir=anchors_dir, prefix='.owners.', suffix='.tmp')
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(json.dumps(owners, indent=2, sort_keys=True) + '\n')
        os.replace(tmp, anchors_dir / OWNERS_FILE)
        tmp = None
    except OSError:
        pass
    finally:
        if tmp is not None:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def record_owner(anchor: Path, session_id: str) -> None:
    """Record `session_id` as the last writer of `anchor`, dropping the entries of
    anchors that are no longer open. Writes only when something changed. Never
    raises: a failed record must not cost the size warning that follows it."""
    try:
        anchors_dir = anchor.parent
        current = read_owners(anchors_dir)
        updated = {**_live_entries(anchors_dir, current), anchor.name: session_id}
        if updated != current or not (anchors_dir / OWNERS_FILE).is_file():
            _write_owners(anchors_dir, updated)
    except Exception:
        return  # bookkeeping only: the hook goes on without it


def prune_owners(anchors_dir: Path) -> None:
    """Drop the entries of anchors that are no longer open. Never creates the file:
    a directory with no record keeps none. Never raises: housekeeping must not
    cost the injection."""
    try:
        if not (anchors_dir / OWNERS_FILE).is_file():
            return
        current = read_owners(anchors_dir)
        live = _live_entries(anchors_dir, current)
        if live != current:
            _write_owners(anchors_dir, live)
    except Exception:
        return  # bookkeeping only: the hook goes on without it


def owner_line(owner: str) -> str:
    """The line an injection carries when the anchor was last written by another
    session and this one owns none of the open anchors."""
    return (
        f'OWNER - this anchor was last written by session {owner}, and this session '
        'wrote none of the open anchors. If this session is not resuming that track, '
        'ignore this anchor and do not act on its cursor.'
    )


# PostToolUse: the anchor is written many times a session, and the HEAD budget is only
# enforced at injection, long after the write that broke it. Warn from the write.
POST_WRITE_WARN_FRACTION = 0.9  # warn from 90% of the budget up (the last 10% is the margin)
MAX_FOLD_CANDIDATES = 5
MAX_CANDIDATE_CHARS = 100


def _session_folder(payload: dict) -> str:
    """The payload's `cwd`, else the project's folder, else the one this process is in,
    which for a hook is its plugin's. What the payload names by a relative path is there."""
    return payload.get('cwd') or os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd()


def _is_open_anchor_path(raw: object, folder: str) -> Path | None:
    """The anchor path a write touched, or None when it is not an open anchor:
    `*/.claude/anchors/*.md` and not `*.closed.md`. Backslashes are normalised first,
    because a Windows tool payload carries them whatever the host is; a relative path is
    read from `folder`, the session's; and `..` and `.` are then resolved lexically, so
    the file's parent must itself be the `anchors` folder of a `.claude` folder:
    `.claude/anchors/../../note.md` names `note.md`, not an anchor, and its folder never
    gets the anchors' `.gitignore`."""
    if not isinstance(raw, str) or not raw:
        return None
    path = os.path.join(folder, raw.replace('\\', '/'))
    path = posixpath.normpath(path.replace('\\', '/'))
    if '/.claude/anchors/' not in path or not path.endswith('.md') or path.endswith('.closed.md'):
        return None
    parts = path.split('/')
    if len(parts) < 3 or parts[-2] != 'anchors' or parts[-3] != '.claude':
        return None
    return Path(path)


def fold_candidates(head: str) -> list[str]:
    """The cursor's numbered entries that could move below the tail marker, oldest
    first by N. Only top-level bullets that open with a number are offered: the position
    of a bullet says nothing about its age (a Done / In progress / Next cursor ends with
    the next action), and a track's line is live. The highest N is never offered, it is
    the line a resuming session needs, nor is one below a next-action subheading.
    Each is clipped to MAX_CANDIDATE_CHARS, and at most MAX_FOLD_CANDIDATES are
    returned."""
    sections = split_sections(head)
    cursor = cursor_indexes(sections)
    entries = numbered_entries(
        [
            line
            for i in cursor
            if i == cursor.start or not _is_next_action(sections[i][0])
            for line in _body(sections, i)
        ]
    )
    numbered = sorted((e for e in entries if _TOP_BULLET.match(e[1])), key=lambda e: e[0])
    older = [line.rstrip() for _, line in numbered[:-1][:MAX_FOLD_CANDIDATES]]
    return [b if len(b) <= MAX_CANDIDATE_CHARS else b[:MAX_CANDIDATE_CHARS] + '...' for b in older]


def _cursor_has_only_bullets_without_id(head: str) -> bool:
    """True when the cursor section holds bullets and none opens with an id: the one
    case where "nothing to fold" would be a claim about entries the ranking could not
    read."""
    bullets = [line for line in _cursor_lines(head) if _BULLET.match(line)]
    return bool(bullets) and not any(entry_id(line) for line in bullets)


def build_post_write_warning(anchor: Path, text: str) -> str:
    """The additionalContext for an anchor write whose HEAD is over budget or inside
    the last 10% of it. Over it: every head-fit line, then the text of the entries to
    fold below the tail marker. Inside it nothing would drop yet, so the warning stays
    short: the head's size, each section's, and the entries to fold by id alone."""
    head, _ = split_head(text)
    over = len(head) > MAX_CONTEXT_CHARS
    report = head_fit_lines(text)
    lines = [f'<anchor-size-warning file="{anchor.name}">']
    lines.extend(report if over else [report[0], *section_lines(head)])
    candidates = fold_candidates(head)
    if candidates and over:
        lines.append(f'Fold candidates, oldest first (move below {TAIL_MARKER}):')
        lines.extend(candidates)
    elif candidates:
        ids = ', '.join(f'[{entry_id(line)}]' for line in candidates)
        lines.append(f'Fold candidates, oldest first (move below {TAIL_MARKER}): {ids}')
    elif not over:
        older = '' if newest_step(head) is None else 'older '
        lines.append(
            f'No {older}`- [N]` entries to rank; move finished text below `{TAIL_MARKER}`.'
        )
    elif _cursor_has_only_bullets_without_id(head):
        lines.append(
            'Fold candidates: the Cursor has no `- [N]` entries to rank; '
            f'move its finished entries below {TAIL_MARKER}.'
        )
    else:
        lines.append(
            f'Fold candidates: none in the Cursor; move resolved history below {TAIL_MARKER}.'
        )
    lines.append('</anchor-size-warning>')
    return '\n'.join(lines)


def post_write_main() -> int:
    """PostToolUse(Write|Edit|MultiEdit) arm. Silent unless the write touched an open
    anchor whose HEAD is at or past 90% of the budget; it also makes the anchors
    directory self-ignoring (create-only), as the SessionStart hook does."""
    if os.environ.get(ENV_GATE) == '0':
        return 0
    try:
        payload = json.loads(sys.stdin.read() or '{}')
    except json.JSONDecodeError:
        return 0
    if not isinstance(payload, dict):
        return 0
    anchors = written_anchors(payload)
    if not anchors:
        return 0
    session_id = payload.get('session_id')
    # One row per anchor: [anchor, HEAD size or None when unreadable, warning or None].
    rows: list[list] = []
    warned = False
    try:
        for anchor in anchors:
            try:
                text = anchor.read_text(encoding='utf-8', errors='ignore')
            except OSError:
                # Still a write to an open anchor: its record says so, with no HEAD size.
                rows.append([anchor, None, None])
                continue
            ensure_gitignore(anchor.parent)
            if isinstance(session_id, str) and session_id:
                record_owner(anchor, session_id)
            head, _ = split_head(text)
            rows.append([anchor, len(head), None])
            if len(head) >= POST_WRITE_WARN_FRACTION * MAX_CONTEXT_CHARS:
                rows[-1][2] = build_post_write_warning(anchor, text)
        warnings = [row[2] for row in rows if row[2]]
        if not warnings:
            return 0
        print(
            json.dumps(
                {
                    'hookSpecificOutput': {
                        'hookEventName': 'PostToolUse',
                        'additionalContext': '\n\n'.join(warnings),
                    }
                },
                ensure_ascii=False,
            )
        )
        warned = True
        return 0
    finally:
        # After the print, so `warned` says whether the warning reached stdout.
        for anchor, head_chars, warning in rows:
            append_central(_write_record(payload, anchor, head_chars, warned and bool(warning)))


# Claude Code's file tools: read by their `tool_input` field, never by a profile.
CLAUDE_CODE_FILE_TOOLS = ('Write', 'Edit', 'MultiEdit', 'NotebookEdit')


def _call_reader():
    """`tool_call.read_call` from the plugin's hooks/ folder, or None when it does not
    import (a copy of this script outside its plugin): Claude Code's reading still works."""
    hooks = str(Path(__file__).resolve().parents[3] / 'hooks')
    if hooks not in sys.path:
        sys.path.append(hooks)
    try:
        from tool_call import read_call
    except Exception:
        return None
    return read_call


def written_anchors(payload: dict) -> list[Path]:
    """The open anchors a PostToolUse payload's call wrote, in the call's order.

    A call under one of Claude Code's names, or with no `tool_profile`, reads
    `tool_input.file_path` first, as it always did: when it names an open anchor, that anchor
    alone. Claude Code's file tools stop there. Any other call, a call with a profile under
    another name included, is read through the shared call reader alone: of the paths of a
    `file` call, the open anchors that exist after the call, without repeats."""
    name = payload.get('tool_name')
    folder = _session_folder(payload)
    if name in CLAUDE_CODE_FILE_TOOLS or 'tool_profile' not in payload:
        tool_input = payload.get('tool_input')
        named = _is_open_anchor_path(
            tool_input.get('file_path') if isinstance(tool_input, dict) else None, folder
        )
        if named is not None:
            return [named]
    if name in CLAUDE_CODE_FILE_TOOLS:
        return []
    read_call = _call_reader()
    call = read_call(payload) if read_call is not None else None
    if call is None or call.kind != 'file':
        return []
    anchors: list[Path] = []
    for raw in call.paths:
        anchor = _is_open_anchor_path(raw, folder)
        if anchor is not None and anchor not in anchors and anchor.is_file():
            anchors.append(anchor)
    return anchors


def _write_record(payload: dict, anchor: Path, head_chars: int | None, warned: bool) -> dict:
    """The `anchor-write` record: the write history per session, which `.owners.json`
    (last writer only) lacks. `head_chars` is None when the anchor cannot be read."""
    return {
        'event': 'anchor-write',
        'v': RECORD_VERSION,
        'session': payload.get('session_id', ''),
        'file': anchor.name,
        'anchors_dir': str(anchor.parent),
        'head_chars': head_chars,
        'warned': warned,
        'plugin_version': plugin_version(),
        'ts': _guarded(_utc_now),
    }


def post_write_entry() -> int:
    """Every path out of the PostToolUse arm is exit 0: a broken size warning must
    never fail a Write."""
    try:
        _force_utf8_stdout()
        return post_write_main()
    except Exception:
        return 0


def _force_utf8_stdout() -> None:
    """Hook runners on Windows hand this script a cp1252 stdout; campaign anchors
    essentially always carry non-ASCII (arrows, accented prose), so any print of
    anchor content would raise. Force UTF-8 at the seam instead of trusting the
    platform default."""
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')


def _read_exact(path: Path) -> str:
    """The file's text with its line endings and byte-order mark; raises when it cannot
    be read as UTF-8, since an edit would then not give every byte back."""
    with open(path, encoding='utf-8', newline='') as fh:
        return fh.read()


def _replace_file(path: Path, was: str, text: str) -> None:
    """Write `text` over `path` in one replace: a complete temporary file in the same
    folder, flushed to the disk, then os.replace. A stop at any point leaves the old file
    or the new one, never a part, and a failure removes the temporary file and raises, as
    it does when the file no longer holds `was`, the text the edit was made from."""
    # Imported here, not at module top: the SessionStart hook never writes an anchor.
    import shutil
    import tempfile

    data = text.encode('utf-8')
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f'.{path.name}.', suffix='.tmp')
    try:
        with os.fdopen(fd, 'wb') as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        shutil.copymode(path, tmp)
        if path.read_bytes() != was.encode('utf-8'):
            raise OSError('it changed after it was read; run the command again')
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def step_main(argv: list[str]) -> int:
    """`--step <anchor> "<text>"`: prepend the next numbered entry to the cursor in
    one atomic edit. Exit 2 for a usage error, with the file untouched and the path in
    the message; the same contract as `--head-fit`. It does not fold older entries."""

    def usage(why: str) -> int:
        print(f'error: --step {why}', file=sys.stderr)
        return 2

    if len(argv) != 2:
        return usage('needs two arguments: the path to one anchor file and the entry text')
    path, entry = Path(argv[0]), argv[1].strip()
    if not path.is_file():
        return usage(f'needs the path to one anchor file (got: {path})')
    if not entry:
        return usage(f'needs non-empty entry text (anchor: {path})')
    if '\n' in entry or '\r' in entry:
        return usage(f'takes a one-line entry: it becomes one bullet (anchor: {path})')
    try:
        new_text, new = bump_step(was := _read_exact(path), entry)
    except (OSError, ValueError) as e:
        return usage(f'cannot edit {path}: {e}')
    try:
        _replace_file(path, was, new_text)
    except (OSError, ValueError) as e:
        return usage(f'cannot write {path}: {e}')
    print(f'Step {new} added to {path}')
    print(head_fit_report(path)[0])
    return 0


def set_cursor_main(argv: list[str]) -> int:
    """`--set-cursor <anchor> [id ...]`: replace the Cursor's text with stdin and move
    what it no longer holds below the tail marker, in one atomic edit (`set_cursor`).
    Exit 2 for a usage error or a refusal, with the file untouched and its path in the
    message."""

    def usage(why: str) -> int:
        print(f'error: --set-cursor {why}', file=sys.stderr)
        return 2

    if not argv:
        return usage('needs the path to one anchor file, and the new Cursor text on stdin')
    path, fold = Path(argv[0]), argv[1:]
    if not path.is_file():
        return usage(f'needs the path to one anchor file (got: {path})')
    try:
        # The bytes, not sys.stdin's text: the console's encoding is not the anchor's.
        body = sys.stdin.buffer.read().decode('utf-8-sig')
    except UnicodeDecodeError as e:
        return usage(f'needs stdin in UTF-8 (anchor: {path}): {e}')
    try:
        edit = set_cursor(was := _read_exact(path), body, fold, _utc_now())
    except (OSError, ValueError) as e:
        return usage(f'left {path} unchanged: {e}')
    try:
        _replace_file(path, was, edit.text)
    except (OSError, ValueError) as e:
        return usage(f'cannot write {path}: {e}')
    named = f' ({", ".join(edit.replaced)})' if edit.replaced else ''
    print(
        f'Cursor replaced in {path}; lines moved below the tail marker: {edit.moved}; '
        f'entries replaced: {len(edit.replaced)}{named}'
    )
    print(head_fit_report(path)[0])
    return 0


def main() -> int:
    """The SessionStart arm. Every exit past the opt-out leaves exactly one record
    (`log_outcome`); with the opt-out set nothing is written."""
    if os.environ.get(ENV_GATE) == '0':
        return 0
    run: dict = {}
    try:
        return _session_start(run)
    except Exception as e:
        # Nothing was printed (the print is the last step and catches its own
        # failure), so stdout and the exit code are what the outer guard gave.
        log_outcome('error', run, error=type(e).__name__)
        return 0


def _session_start(run: dict) -> int:
    """`main` body. `run` collects what the record needs as it is learned, so an
    exception at any point still leaves a record with what was known."""
    _force_utf8_stdout()

    try:
        payload = json.loads(sys.stdin.read() or '{}')
    except (UnicodeDecodeError, ValueError):
        # Undecodable bytes, malformed JSON (JSONDecodeError is a ValueError) and a
        # number json cannot convert are all a payload the hook cannot read.
        log_outcome('bad-payload', run)
        return 0
    if not isinstance(payload, dict):
        log_outcome('bad-payload', run)
        return 0
    run['payload'] = payload

    cwd = Path(_session_folder(payload))
    run['cwd'] = cwd
    transcript = payload.get('transcript_path')
    if isinstance(transcript, str) and transcript:
        transcript = os.path.join(cwd, transcript)
    source = payload.get('source')
    source = source if isinstance(source, str) else ''
    # A continuing session looks where it started before where it is now: a run
    # that changed directory armed its anchor under the first, and the payload
    # cwd is the second. Telemetry goes to whichever anchors dir was used.
    session_id = payload.get('session_id')
    session_id = session_id if isinstance(session_id, str) else ''
    extension = payload.get('toolframe')
    anchors_dir, open_anchors, moved = resolve_anchors(
        cwd,
        source,
        transcript,
        session_id,
        start_folder=extension.get('start_folder') if isinstance(extension, dict) else None,
    )
    run.update(anchors_dir=anchors_dir, open_anchors=open_anchors)
    prune_owners(anchors_dir)
    if not open_anchors:
        run['owns_open_anchor'] = False
        log_outcome('no-anchors', run)
        return 0
    # Before the telemetry append below, so the log this hook writes is already ignored.
    ensure_gitignore(anchors_dir)
    anchor, other_open = select_anchor(open_anchors, session_id)
    run['anchor'] = anchor
    # The owner line goes out only when this session owns none of the open anchors
    # and the injected one carries another session's record; with no record the
    # injection is today's, byte for byte.
    owner = owner_of(anchor)
    # The selected anchor's own record, kept before `owner` is cleared below: it is what
    # lets a session's own stale anchor take the full tier. `owns` would not do, it is
    # true for any open anchor of the session, the selected one or not.
    own_selected = bool(session_id) and owner == session_id
    searched = open_anchors + (moved.elsewhere if moved is not None else [])
    owns = bool(session_id) and any(owner_of(a) == session_id for a in searched)
    run.update(owner=owner, owns_open_anchor=owns)
    if owner == session_id or owns:
        owner = ''

    stale_s = max(0.0, time.time() - _mtime(anchor))
    run['stale_s'] = stale_s
    # Crash-restart branch: a fresh process only gets the anchor when it was
    # updated recently enough to plausibly be the interrupted run. Explicit
    # continuation/reset signals (compact/resume/clear) always evaluate.
    if source == 'startup' and stale_s > STARTUP_RECENT_S:
        log_outcome('startup-too-old', run)
        return 0
    stale = stale_s > STALE_AFTER_S
    # A session's own stale anchor injects its HEAD with its age; `stale` stays the age
    # fact the record carries, `pointer` is the tier choice.
    pointer = stale and not own_selected
    waits_on = parked_reason(_read(anchor))
    # A fresh anchor another session wrote, for a session that owns none: a pointer, not
    # the full HEAD. Needs a session id: without one there is no "this session" to say.
    owner_pointer = bool(owner and session_id) and not waits_on and not pointer
    if waits_on:
        context = build_parked(anchor, waits_on, other_open, moved, owner)
        outcome = 'parked'
    elif pointer:
        context = build_pointer(anchor, stale_s, other_open, moved, owner)
        outcome = 'pointer-stale'
    elif owner_pointer:
        context = build_owner_pointer(anchor, owner, other_open, moved)
        outcome = 'pointer-owner'
    else:
        age_h = int(stale_s // 3600) if stale else None
        context = build_context(anchor, other_open, source, moved, owner, age_h)
        outcome = 'full'
    run.update(stale=stale, attempted=outcome)
    try:
        print(
            json.dumps(
                {
                    'hookSpecificOutput': {
                        'hookEventName': 'SessionStart',
                        'additionalContext': context,
                    }
                },
                ensure_ascii=False,
            )
        )
    except Exception as e:
        # Never break a session start, but never log success for an injection
        # that emitted nothing: a distinct failure event is the difference
        # between a 5-minute fix and a state-loss postmortem.
        log_outcome('emit-failed', run, error=type(e).__name__)
        return 0
    # Success telemetry only after the payload actually reached stdout.
    log_outcome(outcome, run)
    return 0


def _require_anchors_dir(base: Path) -> None:
    """CLI sweeps only: a path that is not a directory exits 2, so a typo cannot
    render as a clean sweep. The hook paths never call this; they must not error on
    a missing directory."""
    if not base.is_dir():
        print(f'no anchors directory at {base}', file=sys.stderr)
        sys.exit(2)


def _say_empty_sweep(kind: str, base: Path) -> None:
    """One stderr line for a sweep that listed nothing, with what it looked at, so an
    empty directory and a clean one read differently. Stdout stays the list."""
    closed = sum(1 for f in base.glob('*.closed.md'))
    opened, copies = split_closed_copies(base)
    counts = f'{closed} closed, {len(opened)} open'
    if copies:
        counts += f', {len(copies)} left out: closed in the main checkout'
    print(f'no {kind} anchors in {base} ({counts})', file=sys.stderr)


CLI_ARMS = (
    '--list-stale',
    '--list-dormant',
    '--head-fit',
    '--step',
    '--set-cursor',
    '--post-write',
)
USAGE = """usage: anchor_inject.py [ARM]

With no argument: the SessionStart hook; reads the hook payload on stdin.
Arms:
  --post-write                 PostToolUse hook; reads the hook payload on stdin
  --list-stale [ANCHORS_DIR]   print the rename commands for anchors marked done
  --list-dormant [ANCHORS_DIR] print the open anchors untouched for 72 hours
  --head-fit ANCHOR            print what the injection would do to this anchor
  --step ANCHOR "TEXT"         add the next numbered entry, `- [N] TEXT`, to the cursor
  --set-cursor ANCHOR [ID ...] replace the cursor with the text on stdin; move the old
                               entries named by ID, and old text with no id that the
                               new does not repeat, below the tail marker; each
                               top-level bullet of the text needs an id; a bullet with
                               the same id keeps an entry and replaces its old text, so
                               name the id too to save that below the marker
  -h, --help                   print this usage
An unknown argument starting with -- prints this usage to stderr and exits 2."""


if __name__ == '__main__':
    # Before any CLI arm prints: both sweeps emit anchor CONTENT (titles, cursors),
    # and campaign anchors essentially always carry non-ASCII. On a cp1252 console
    # an arrow in a cursor raised UnicodeEncodeError and the sweep died with a
    # traceback -- the same seam main() already forces, applied one scope out.
    _force_utf8_stdout()
    # The argument check lives here, before any stdin read: `main()` and
    # `post_write_main()` are called in-process by tests with the runner's own
    # arguments. `-h` and `--help` are usage; any other `--` argument that is not an
    # arm below is a mistake, and must not run the hook body (it would inject and log).
    if len(sys.argv) > 1 and sys.argv[1] in ('-h', '--help'):
        print(USAGE)
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1].startswith('--') and sys.argv[1] not in CLI_ARMS:
        print(f'error: unknown argument {sys.argv[1]}', file=sys.stderr)
        print(USAGE, file=sys.stderr)
        sys.exit(2)
    # Explicit sweep entry: `python anchor_inject.py --list-stale [anchors_dir]` prints
    # the rename commands for the cycle-end /anchor close --stale sweep and exits.
    if len(sys.argv) > 1 and sys.argv[1] == '--list-stale':
        base = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd() / '.claude' / 'anchors'
        _require_anchors_dir(base)
        out = list_stale(base)
        for cmd in out:
            print(cmd)
        if not out:
            _say_empty_sweep('stale', base)
        sys.exit(0)
    # Arm-time sweep entry: `python anchor_inject.py --list-dormant [anchors_dir]`
    # prints the still-ACTIVE anchors nobody has touched in DORMANT_AFTER_S, with
    # the cursor each still asserts, so arming a new track can offer close-or-adopt.
    if len(sys.argv) > 1 and sys.argv[1] == '--list-dormant':
        base = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd() / '.claude' / 'anchors'
        _require_anchors_dir(base)
        out = list_dormant(base)
        for line in out:
            print(line)
        if not out:
            _say_empty_sweep('dormant', base)
        sys.exit(0)
    # Authoring entry: `python anchor_inject.py --head-fit <anchor>` prints the fit
    # the hook would compute, so a head is measured before it ships rather than
    # after a night's cursor is named in a drop line. A reporter, not a gate: it
    # exits 0 whatever the verdict, and 2 only when it was pointed at nothing (a
    # path typo must not render as a clean measurement).
    if len(sys.argv) > 1 and sys.argv[1] == '--head-fit':
        target = Path(sys.argv[2]) if len(sys.argv) > 2 else None
        if target is None or not target.is_file():
            print(
                f'error: --head-fit needs the path to one anchor file (got: {target})',
                file=sys.stderr,
            )
            sys.exit(2)
        for line in head_fit_report(target):
            print(line)
        sys.exit(0)
    # Authoring entry: `python anchor_inject.py --step <anchor> "<text>"` is the one
    # edit a step boundary needs: a new first cursor entry, numbered from the cursor's
    # own newest, with the frontmatter left alone.
    if len(sys.argv) > 1 and sys.argv[1] == '--step':
        sys.exit(step_main(sys.argv[2:]))
    # Authoring entry: `python anchor_inject.py --set-cursor <anchor> [id ...]` rewrites
    # the whole Cursor from stdin and folds what the new text leaves out.
    if len(sys.argv) > 1 and sys.argv[1] == '--set-cursor':
        sys.exit(set_cursor_main(sys.argv[2:]))
    # PostToolUse entry: `python anchor_inject.py --post-write` reads the hook payload on
    # stdin and warns when the anchor just written has a HEAD over budget or within 10% of it.
    if len(sys.argv) > 1 and sys.argv[1] == '--post-write':
        sys.exit(post_write_entry())
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)  # never break a session start
