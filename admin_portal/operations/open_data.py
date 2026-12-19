"""Open data exports: gzip JSON files under DATA_DIR/exports, built once a day by the live worker.

The files only contain what the public API already exposes (same allow-lists). Writes are atomic
(temporary file, then rename) so the read-only portal never serves a half-written file.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import logging
import os
import re
import tempfile
import time
import zlib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from django.db.models import Prefetch, Q

from .live_capture import reset_day
from .models import LiveCycle, LiveObservation, LiveSale, LiveVendor
from .public_changes import KINDS, _counts, iter_capture_changes, list_update_captures
from .public_db import public_store
from .public_vendor import VENDOR_SOURCES, definitions_for_vendors, project_vendor_snapshot

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1
LOCALE = 'en'
INDEX_NAME = 'index.json'
MARKER_NAME = '.last-export-day'
RETRY_SECONDS = 3600
NAME_RE = re.compile(r'^(vendor-history-\d{4}-(0[1-9]|1[0-2])|manifest-changes-\d{1,18})\.json\.gz$')
# Quotes inside JSON strings are escaped, so this only matches the start of a day.
DAY_RE = re.compile(r'\{"reset_day":"(\d{4}-\d\d-\d\d)","vendors":\[')
EXPORT_TIMEOUT_MS = 60_000  # the 3 s limit of public requests cancels the export on a busy host
_last_attempt = {'at': None}


def exports_dir() -> Path:
    return Path(os.getenv('DATA_DIR', '/data')) / 'exports'


def _dump(value) -> str:
    return json.dumps(value, separators=(',', ':'), ensure_ascii=False)


def _atomic_write(path: Path, writer, gzipped: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(dir=path.parent, prefix='.tmp-')
    temp = Path(temp_name)
    try:
        with os.fdopen(handle, 'wb') as raw:
            if gzipped:
                with gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=6, mtime=0) as packed, \
                        io.TextIOWrapper(packed, encoding='utf-8', newline='') as text:
                    writer(text)
            else:
                with io.TextIOWrapper(raw, encoding='utf-8', newline='') as text:
                    writer(text)
        os.replace(temp, path)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def month_days(year: int, month: int) -> list[date]:
    first = date(year, month, 1)
    last = date(year + (month == 12), month % 12 + 1, 1)
    return list(LiveCycle.objects.filter(reset_day__gte=first, reset_day__lt=last,
                                         observations__status='published',
                                         observations__source__in=['vendors', 'character_vendors'])
                .order_by('reset_day').values_list('reset_day', flat=True).distinct())


def observed_months() -> list[tuple[int, int]]:
    days = (LiveCycle.objects.filter(observations__status='published',
                                     observations__source__in=['vendors', 'character_vendors'])
            .dates('reset_day', 'month'))
    return [(day.year, day.month) for day in days]


def _day_rows(day: date):
    sales = LiveSale.objects.order_by('vendor_sale_index')
    vendors = LiveVendor.objects.prefetch_related(Prefetch('sales', queryset=sales))
    query = LiveObservation.objects.filter(status='published', cycle__reset_day=day).filter(
        Q(source='vendors', scope_key='public') | Q(source='character_vendors', scope_key__in=[
            scope for source, scope in VENDOR_SOURCES if source == 'character_vendors']))
    return list(query.select_related('cycle').prefetch_related(Prefetch('vendors', queryset=vendors)))


def _history_header(year: int, month: int) -> str:
    return ('{"schema_version":%d,"month":"%04d-%02d","locale":"%s","generated_at":'
            % (SCHEMA_VERSION, year, month, LOCALE))


def _load_history(path: Path, year: int, month: int, now: datetime):
    """Read an exported month: its text, the slice of each day and the days that must be recomputed.

    Every other day would come out identical. The projection depends on the clock (``current_cycle``,
    ``next_refresh_at``), so a day changes if its cycle was still open when the file was generated,
    it was published later, or one of its refreshes has fallen due since. None: unusable file."""
    header = _history_header(year, month)
    try:
        # shortcut: holds the whole month (~135M characters) in memory, stream it if that ever hurts
        with gzip.open(path, 'rt', encoding='utf-8') as handle:
            body = handle.read()
        if not body.startswith(header) or not body.endswith(']}'):
            return None
        generated = datetime.fromisoformat(json.JSONDecoder().raw_decode(body, len(header))[0])
    except (OSError, EOFError, zlib.error, TypeError, ValueError):
        return None
    if generated > now:
        return None
    starts = list(DAY_RE.finditer(body))
    ends = [match.start() - 1 for match in starts[1:]] + [len(body) - 2]
    slices = {date.fromisoformat(match[1]): slice(match.start(), end) for match, end in zip(starts, ends)}
    changed = set(LiveObservation.objects.filter(
        Q(cycle__reset_day__gte=reset_day(generated))
        # published_at is the reception time: the hour covers rows committed while the export ran
        | Q(published_at__gt=generated - timedelta(hours=1))
        | Q(vendors__next_refresh_at__gt=generated, vendors__next_refresh_at__lte=now),
        status='published', source__in=['vendors', 'character_vendors'],
        cycle__reset_day__year=year, cycle__reset_day__month=month).values_list('cycle__reset_day', flat=True))
    changed |= slices.keys() - set(month_days(year, month))  # days that are no longer published
    return body, slices, changed


def write_vendor_history(text, year: int, month: int, now: datetime, stored=None) -> int:
    """Stream one month of observed vendor sales; returns the number of vendor-days computed.

    ``stored`` is the result of ``_load_history``: its unchanged days are copied as they are."""
    written = 0
    body, slices, changed = stored or ('', {}, None)
    text.write(_history_header(year, month) + _dump(now.isoformat()) + ',"days":[')
    first = True
    definitions = {}  # shared by every day of the month: most items repeat from day to day
    with public_store(EXPORT_TIMEOUT_MS) as store:
        for day in month_days(year, month):
            if changed is not None and day not in changed:
                if day in slices:  # otherwise the day had no vendors to write
                    text.write(('' if first else ',') + body[slices[day]])
                    first = False
                continue
            rows = _day_rows(day)
            hashes = sorted({vendor.vendor_hash for row in rows for vendor in row.vendors.all()
                             if vendor.sales.all()}, key=lambda value: (len(value), value))
            vendors = []
            definition = definitions_for_vendors(store, rows, LOCALE, hashes, definitions)
            for vendor_hash in hashes:
                snapshot = project_vendor_snapshot(rows, vendor_hash, now, LOCALE, definition, day)
                if snapshot is not None:
                    vendors.append(snapshot)
            if not vendors:
                continue
            text.write(('' if first else ',') + _dump({'reset_day': day.isoformat(), 'vendors': vendors}))
            first = False
            written += len(vendors)
    text.write(']}')
    return written


def write_manifest_changes(text, capture: dict) -> int:
    """Stream every item change of one Manifest update (all kinds); returns the number of changes."""
    count = 0
    with public_store(EXPORT_TIMEOUT_MS) as store:
        counts = _counts(store, [capture['id']], LOCALE)[capture['id']]
        text.write('{"schema_version":%d,"locale":"%s","capture":%s,"counts":%s,"changes":['
                   % (SCHEMA_VERSION, LOCALE,
                      _dump({'id': capture['id'], 'version': capture['version'],
                             'detected_at': capture['detected_at'].isoformat()}), _dump(counts)))
        for change in iter_capture_changes(store, capture['id'], LOCALE):
            text.write(('' if not count else ',') + _dump(change))
            count += 1
    text.write(']}')
    return count


def _describe(name: str) -> str:
    if name.startswith('vendor-history-'):
        return (f'Observed sales of every vendor for each reset day of {name[15:22]} '
                f'(UTC reset at 17:00), names in {LOCALE}. Same fields as /api/public/vendors/<hash>/.')
    return (f'Item definitions that were added, modified, removed or reappeared in Manifest update '
            f'{name[17:-8]}, names in {LOCALE}. Same fields as /api/public/changes/<id>/.')


def write_index(directory: Path, now: datetime) -> dict:
    files = []
    for path in sorted(directory.iterdir()):
        if not NAME_RE.match(path.name) or not path.is_file():
            continue
        digest = hashlib.sha256()
        with path.open('rb') as handle:
            for block in iter(lambda: handle.read(1 << 20), b''):
                digest.update(block)
        stat = path.stat()
        files.append({'name': path.name, 'size': stat.st_size, 'sha256': digest.hexdigest(),
                      'generated_at': datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
                      'schema_version': SCHEMA_VERSION, 'description': _describe(path.name)})
    index = {'schema_version': SCHEMA_VERSION, 'generated_at': now.isoformat(), 'files': files}
    _atomic_write(directory / INDEX_NAME, lambda text: text.write(json.dumps(index, indent=1, ensure_ascii=False)), False)
    return index


def export_open_data(now: datetime | None = None, directory: Path | None = None) -> list[str]:
    """Write missing/current exports and the index; returns the names (re)generated."""
    now = now or datetime.now(timezone.utc)
    directory = directory or exports_dir()
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    recent = {(now.year, now.month), (now.year - (now.month == 1), (now.month - 2) % 12 + 1)}
    for year, month in observed_months():
        name = f'vendor-history-{year:04d}-{month:02d}.json.gz'
        path = directory / name
        stored = None
        if path.exists():
            if (year, month) not in recent:
                continue
            stored = _load_history(path, year, month, now)
            if stored and not stored[2]:
                continue  # frozen: a rewrite would only change generated_at
        _atomic_write(path, lambda text, y=year, m=month, s=stored: write_vendor_history(text, y, m, now, s), True)
        written.append(name)
    with public_store(EXPORT_TIMEOUT_MS) as store:
        captures = list_update_captures(store)
    for capture in captures:
        name = f'manifest-changes-{capture["id"]}.json.gz'
        if (directory / name).exists():
            continue
        _atomic_write(directory / name, lambda text, c=capture: write_manifest_changes(text, c), True)
        written.append(name)
    write_index(directory, now)
    return written


def export_after_capture(day: date, instant: datetime) -> None:
    """Worker hook: export once per reset day after every observation of that day is published.

    Never raises; a failure is logged and retried at most once an hour."""
    try:
        directory = exports_dir()
        marker = directory / MARKER_NAME
        if marker.exists() and marker.read_text(encoding='utf-8').strip() == day.isoformat():
            return
        observations = LiveObservation.objects.filter(cycle__reset_day=day)
        if not observations.exists() or observations.exclude(status='published').exists():
            return
        clock = time.monotonic()
        if _last_attempt['at'] is not None and clock - _last_attempt['at'] < RETRY_SECONDS:
            return
        _last_attempt['at'] = clock
        export_open_data(instant, directory)
        _atomic_write(marker, lambda text: text.write(day.isoformat()), False)
        _last_attempt['at'] = None
    except Exception:
        logger.exception('open data export failed')
