#!/usr/bin/env python3
"""Emit the resolved lineup for pasting into an execution artefact.

    emit_lineup.py --format model --tier strong    # a [governance] line
    emit_lineup.py --format alias --tier weak      # the Agent / agent() word
    emit_lineup.py --format table                  # a [governance.tier_models] block
    emit_lineup.py --format governance --response r.json   # a [governance] block
    emit_lineup.py --format task --response -      # its two keys, for one task's table

The first three formats read the tier data beside this script. The last two read
a `model-routes.response/1` object, from a file or from stdin, and write its first
candidate's model and effort.

The tier data lives here and the engines that run the work live in other
repositories, which cannot import it and should not: an engine has to install
and run for a stranger who never heard of this collection. So the coupling goes
through the only object that already crosses the boundary -- the artefact of the
run. Authoring resolves the tier against this file and writes the ANSWER into
the series file; the engine reads its own artefact and consults no mirror.

That is why a lineup change stops being a synchronisation problem: the copy
inside an engine is a dated floor that announces itself when consulted, not the
thing that decides a run.

Two dates travel with every emission of the tier data. ``resolved`` is when this block was made;
``last_reviewed`` is how old the SOURCE was at that moment. A consumer ages the
artefact by the OLDER of the two -- a fresh emission off a stale table is stale,
and reporting only the first would hide exactly that.

Thresholds are never emitted. They are calibratable routing policy, not lineup:
a run carrying a cut nobody calibrated for it would be worse than a run that
carries none.

Stdlib only, ASCII out, no default date baked in beyond today -- so a test can
pin one and the output stays reproducible.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path
from typing import Any

MODELS_TOML = Path(__file__).resolve().parent.parent / 'models.toml'
STAMP = 'lineup synced'
TIER_FORMATS = ('model', 'alias', 'table')
RESPONSE_FORMATS = ('governance', 'task')
FORMATS = TIER_FORMATS + RESPONSE_FORMATS
RESPONSE_SCHEMA = 'model-routes.response/1'
SERIES_HARNESS = 'claude-code'
PREDICTION_ID = re.compile(r'p-[0-9a-z-]{6,40}')

_BLOCK = re.compile(r"^(tier|api_string|harness_alias|available)\s*=\s*(?:'([^']*)'|(\S+))", re.M)
_REVIEWED = re.compile(r'^last_reviewed\s*=\s*"([^"]+)"', re.M)


def read_lineup(models_toml: Path = MODELS_TOML) -> tuple[dict[str, tuple[str, str]], str]:
    """``({tier: (api_string, harness_alias)}, last_reviewed)`` from the tier data.

    Regex rather than ``tomllib``, matching the sibling ``lineup_check.py``: the
    rows are flat, and this has to run wherever the skill is installed.
    """
    text = models_toml.read_text(encoding='utf-8')
    lineup: dict[str, tuple[str, str]] = {}
    for chunk in text.split('[[models]]')[1:]:
        fields = {k: (q or bare) for k, q, bare in _BLOCK.findall(chunk)}
        if fields.get('available') == 'false':
            continue
        tier, api, alias = fields.get('tier'), fields.get('api_string'), fields.get('harness_alias')
        if tier and api and alias:
            lineup[tier] = (api, alias)
    reviewed = _REVIEWED.search(text)
    return lineup, reviewed.group(1) if reviewed else 'unknown'


def provenance(reviewed: str, resolved_on: str) -> str:
    """The one comment line every emission carries, in both directions."""
    return (
        f'# choosing-models: {STAMP} {reviewed} '
        f'(resolved {resolved_on} from models.toml last_reviewed {reviewed}). '
        'Age this by the older date.'
    )


def render(
    fmt: str, tier: str | None, lineup: dict[str, tuple[str, str]], reviewed: str, resolved_on: str
) -> list[str]:
    """The lines to print, provenance first."""
    head = provenance(reviewed, resolved_on)
    if fmt == 'table':
        rows = [f'{t} = "{api}"' for t, (api, _) in lineup.items()]
        return [head, '[governance.tier_models]', *rows]
    api, alias = lineup[str(tier)]
    if fmt == 'alias':
        return [head, alias]
    return [head, f'model = "{api}"']


class ResponseError(ValueError):
    """The input is not a response a series file can take."""


def read_response(source: str) -> str:
    """The text at ``source``, a path or ``-`` for stdin, as UTF-8 on every system."""
    if source != '-':
        return Path(source).read_text(encoding='utf-8')
    if hasattr(sys.stdin, 'reconfigure'):
        sys.stdin.reconfigure(encoding='utf-8')
    return sys.stdin.read()


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """An object, refused when a key repeats: ``json`` alone keeps the last value."""
    table: dict[str, Any] = {}
    for key, value in pairs:
        if key in table:
            raise ResponseError(f'the key {key!a} is given twice in one object')
        table[key] = value
    return table


def _plain(table: Any, key: str) -> str:
    """``table[key]``, refused unless it is safe inside a TOML string and a comment line."""
    value = table.get(key) if isinstance(table, dict) else None
    if not isinstance(value, str) or not re.fullmatch(r'[ !#-\[\]-~]+', value):
        raise ResponseError(
            f'{key} is {value!a}; it must be printable ASCII with no quote or backslash'
        )
    return value


def first_candidate(response: Any) -> dict[str, Any]:
    """The candidate a series file can take, or a ``ResponseError`` with the reason.

    A series file holds one model for the whole of a task and its runner launches Claude
    Code, so a first candidate that does not fit is refused. The next one is not taken in
    its place: that would change the order the response states. ``first_attempt_only`` must
    be there and false: a response that lost it is refused like one that sets it.
    """
    schema = response.get('schema') if isinstance(response, dict) else None
    if schema != RESPONSE_SCHEMA:
        raise ResponseError(f'schema is {schema!a}, not {RESPONSE_SCHEMA!a}')
    candidates = response.get('candidates')
    if not isinstance(candidates, list):
        raise ResponseError('candidates is not a list')
    if not candidates:
        raise ResponseError(f'the list is empty; empty_reason {response.get("empty_reason")!a}')
    first = candidates[0]
    if not isinstance(first, dict):
        raise ResponseError('the first candidate is not an object')
    route, harness = first.get('route'), first.get('harness')
    second_reader = first.get('second_reader', False)
    if second_reader is not False:
        raise ResponseError(
            f'the first candidate, {route!a}, has second_reader {second_reader!a}, not false; '
            'a second reading is never the model of a task'
        )
    first_attempt_only = first.get('first_attempt_only', 'absent')
    if first_attempt_only is not False:
        raise ResponseError(
            f'the first candidate, {route!a}, has first_attempt_only {first_attempt_only!a}, '
            'not false; a series file uses the model for every role of a task, repair included'
        )
    if harness != SERIES_HARNESS:
        raise ResponseError(
            f'the first candidate, {route!a}, runs on {harness!a}; '
            f'a series file takes {SERIES_HARNESS} only'
        )
    return first


def render_response(fmt: str, response: Any) -> list[str]:
    """The lines for the first candidate of ``response``, comment first."""
    first = first_candidate(response)
    request = response.get('request')
    if not isinstance(request, dict):
        raise ResponseError('request is not an object')
    prediction = response.get('prediction_id')
    if not isinstance(prediction, str) or not PREDICTION_ID.fullmatch(prediction):
        raise ResponseError(f'prediction_id is {prediction!a}, not {PREDICTION_ID.pattern}')
    measure, context = request.get('measure'), request.get('context')
    has_ref = isinstance(context, dict) and 'task_ref' in context
    task = f'task {_plain(context, "task_ref")}, ' if has_ref else ''
    asked = f'role {_plain(measure, "role")}, attempt {_plain(measure, "attempt")}'
    return [
        f'# choosing-models: prediction {prediction}, {asked}, '
        f'{task}resolved at {_plain(response, "resolved_at")}',
        *(['[governance]'] if fmt == 'governance' else []),
        f'model = "{_plain(first, "model")}"',
        f'effort = "{_plain(first, "effort")}"',
    ]


def emit_response(fmt: str, source: str | None) -> int:
    """Print the block for the response at ``source``; a refusal goes to stderr, exit 1."""
    if source is None:
        print(f'emit-lineup: --format {fmt} needs --response PATH or -', file=sys.stderr)
        return 1
    try:
        response = json.loads(read_response(source), object_pairs_hook=_unique_keys)
        lines = render_response(fmt, response)
    except OSError as exc:
        print(f'emit-lineup: could not read {source!a}: {type(exc).__name__}', file=sys.stderr)
        return 1
    except ValueError as exc:  # ResponseError, JSONDecodeError and UnicodeDecodeError
        print(f'emit-lineup: response refused: {exc}', file=sys.stderr)
        return 1
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(newline='\n')
    print('\n'.join(lines))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='Emit the resolved lineup for an artefact')
    ap.add_argument('--format', default='model', choices=FORMATS)
    ap.add_argument('--tier', default=None, help='required for --format model and alias')
    ap.add_argument('--resolved-on', default=None, help='emission date (default: today)')
    ap.add_argument('--models-toml', default=None, help='override the tier data path')
    ap.add_argument(
        '--response',
        default=None,
        metavar='PATH|-',
        help='the response to read; required for --format governance and task',
    )
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)

    if args.format in RESPONSE_FORMATS:
        tier_flags = {
            '--tier': args.tier,
            '--resolved-on': args.resolved_on,
            '--models-toml': args.models_toml,
        }
        given = [flag for flag, value in tier_flags.items() if value is not None]
        if given:
            print(
                f'emit-lineup: --format {args.format} reads a response, not {", ".join(given)}',
                file=sys.stderr,
            )
            return 1
        return emit_response(args.format, args.response)
    if args.response is not None:
        print(
            f'emit-lineup: --format {args.format} reads the tier data, not --response; '
            f'use --format {" or ".join(RESPONSE_FORMATS)}',
            file=sys.stderr,
        )
        return 1

    path = Path(args.models_toml) if args.models_toml else MODELS_TOML
    try:
        lineup, reviewed = read_lineup(path)
    except OSError:
        print(f'emit-lineup: could not read the tier data at {path}')
        return 1
    if not lineup:
        print(f'emit-lineup: no available models parsed from {path}')
        return 1

    if args.format != 'table':
        if not args.tier:
            print(f'emit-lineup: --format {args.format} needs --tier; known: {", ".join(lineup)}')
            return 1
        if args.tier not in lineup:
            print(f'emit-lineup: unknown tier {args.tier!r}; known tiers: {", ".join(lineup)}')
            return 1

    resolved_on = args.resolved_on or datetime.date.today().isoformat()
    for line in render(args.format, args.tier, lineup, reviewed, resolved_on):
        print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main())
