"""Public, allowlisted view of Manifest change events for item definitions."""

from .public_db import public_store, reject_control_chars
from .public_home import safe_media

ITEM_TYPE = 'DestinyInventoryItemDefinition'
VENDOR_TYPE = 'DestinyVendorDefinition'
# The first capture is the archive's initial import (not a game update); a capture that repeats
# the previous capture's version is a re-import. Neither is a real update.
TIMELINE = ("(SELECT id, version, detected_at, id=min(id) OVER () AS baseline, "
            "coalesce(version=lag(version) OVER (ORDER BY id), false) AS reimport FROM capture) c")
KINDS = ('added', 'modified', 'removed', 'reappeared')
LIST_PAGE_SIZE = 20
DETAIL_PAGE_SIZE = 50
MAX_PAGE = 1000
# Only definitions with a searchable name are public; definition_search is a small
# name projection keyed by revision, so counting never has to read revision JSON.
NAMED = ("JOIN definition_search ds ON ds.revision_id=COALESCE(e.new_revision, e.old_revision) "
         "AND ds.locale=e.locale AND ds.type=e.type AND ds.name<>''")


def _positive_int(value, maximum, label):
    if not value.isascii() or not value.isdecimal() or len(value) > 16 or not 1 <= int(value) <= maximum:
        raise ValueError(f'invalid {label}')
    return int(value)


def _validate(locale, params):
    reject_control_chars(locale, *(str(value) for value in params.values()))
    if locale not in {'es', 'en'}:
        raise ValueError('invalid locale')
    return _positive_int(params.get('page', '1'), MAX_PAGE, 'page')


def validate_changes_list(locale, params):
    return _validate(locale, params)


def validate_capture_id(raw):
    return _positive_int(raw, 9_000_000_000_000_000, 'capture')


def validate_changes_detail(locale, params):
    page = _validate(locale, params)
    kind = params.get('kind', '')
    if kind and kind not in KINDS:
        raise ValueError('invalid kind')
    return page, kind


def _counts(store, capture_ids, locale):
    """Named items, and named vendors, that each capture changed in each way."""
    result = {type_name: {capture_id: dict.fromkeys(KINDS, 0) for capture_id in capture_ids}
              for type_name in (ITEM_TYPE, VENDOR_TYPE)}
    rows = store.connection.execute(
        f"""SELECT e.type, e.capture_id, e.kind, count(*) AS total FROM change_event e {NAMED}
            WHERE e.capture_id=ANY(%s) AND e.locale=%s AND e.type=ANY(%s) GROUP BY e.type, e.capture_id, e.kind""",
        (list(capture_ids), locale, list(result))).fetchall()
    for row in rows:
        if row['kind'] in KINDS:
            result[row['type']][row['capture_id']][row['kind']] = row['total']
    return result[ITEM_TYPE], result[VENDOR_TYPE]


def build_changes_list(locale, params):
    page = validate_changes_list(locale, params)
    with public_store() as store:
        start = store.connection.execute(
            f'SELECT id, version, detected_at FROM {TIMELINE} WHERE baseline').fetchone()
        total = store.connection.execute(
            f'SELECT count(*) AS total FROM {TIMELINE} WHERE NOT baseline AND NOT reimport').fetchone()['total']
        captures = store.connection.execute(
            f'SELECT id, version, detected_at FROM {TIMELINE} WHERE NOT baseline AND NOT reimport '
            'ORDER BY id DESC LIMIT %s OFFSET %s', (LIST_PAGE_SIZE, (page - 1) * LIST_PAGE_SIZE)).fetchall()
        ids = [row['id'] for row in captures]
        counts, vendors = _counts(store, ids, locale) if ids else ({}, {})
    return {'schema_version': 1, 'page': page, 'page_size': LIST_PAGE_SIZE, 'total': total,
            'archive_started_at': start['detected_at'].isoformat() if start else None,
            'archive_version': start['version'] if start else None,
            'archive_capture_id': start['id'] if start else None,
            'results': [{'id': row['id'], 'version': row['version'], 'detected_at': row['detected_at'].isoformat(),
                         'counts': counts[row['id']], 'vendor_counts': vendors[row['id']]} for row in captures]}


def build_changes_detail(capture_id, locale, params):
    """Return None for an unknown capture."""
    page, kind = validate_changes_detail(locale, params)
    with public_store() as store:
        capture = store.connection.execute(
            f'SELECT id, version, detected_at, baseline, reimport FROM {TIMELINE} WHERE id=%s', (capture_id,)).fetchone()
        if capture is None:
            return None
        counts, vendor_counts = (found[capture_id] for found in _counts(store, [capture_id], locale))
        # The page is chosen before revision is read: the first capture alone has tens of thousands of changes.
        rows = store.connection.execute(
            f"""WITH page AS MATERIALIZED (
                  SELECT e.key, e.kind, ds.revision_id FROM change_event e {NAMED}
                  WHERE e.capture_id=%s AND e.locale=%s AND e.type=%s AND (%s='' OR e.kind=%s)
                  ORDER BY e.key LIMIT %s OFFSET %s)
                SELECT page.key, page.kind, r.body#>>'{{displayProperties,name}}' AS name,
                       r.body#>>'{{displayProperties,icon}}' AS icon,
                       r.body->>'itemTypeDisplayName' AS item_type,
                       r.body#>>'{{inventory,tierType}}' AS tier,
                       r.body#>>'{{inventory,tierTypeName}}' AS tier_name
                FROM page JOIN revision r ON r.id=page.revision_id ORDER BY page.key""",
            (capture_id, locale, ITEM_TYPE, kind, kind, DETAIL_PAGE_SIZE, (page - 1) * DETAIL_PAGE_SIZE)).fetchall()
    return {'schema_version': 1, 'capture': {'id': capture['id'], 'version': capture['version'],
                                             'detected_at': capture['detected_at'].isoformat(),
                                             'baseline': capture['baseline'], 'reimport': capture['reimport']},
            'counts': counts, 'vendor_counts': vendor_counts, 'kind': kind, 'page': page, 'page_size': DETAIL_PAGE_SIZE,
            'total': counts[kind] if kind else sum(counts.values()),
            'results': [{'hash': row['key'], 'kind': row['kind'], 'type': ITEM_TYPE,
                         'name': row['name'] or '', 'icon': safe_media(row['icon']),
                         'item_type': row['item_type'] or '',
                         'tier': int(row['tier']) if (row['tier'] or '').isdecimal() else 0,
                         'tier_name': row['tier_name'] or ''} for row in rows]}


def list_update_captures(store):
    """Every real Manifest update (no baseline, no re-import), oldest first."""
    return store.connection.execute(
        f'SELECT id, version, detected_at FROM {TIMELINE} WHERE NOT baseline AND NOT reimport ORDER BY id').fetchall()


def iter_capture_changes(store, capture_id, locale, batch_size=500):
    """Yield every named item change of one capture, all kinds, in keyset-paginated batches."""
    last = ('', '')
    while True:
        rows = store.connection.execute(
            f"""SELECT e.key, e.kind, r.body#>>'{{displayProperties,name}}' AS name,
                       r.body#>>'{{displayProperties,icon}}' AS icon,
                       r.body->>'itemTypeDisplayName' AS item_type,
                       r.body#>>'{{inventory,tierType}}' AS tier,
                       r.body#>>'{{inventory,tierTypeName}}' AS tier_name
                FROM change_event e {NAMED}
                JOIN revision r ON r.id=ds.revision_id
                WHERE e.capture_id=%s AND e.locale=%s AND e.type=%s AND (e.key, e.kind) > (%s, %s)
                ORDER BY e.key, e.kind LIMIT %s""",
            (capture_id, locale, ITEM_TYPE, last[0], last[1], batch_size)).fetchall()
        for row in rows:
            yield {'hash': row['key'], 'kind': row['kind'], 'type': ITEM_TYPE, 'name': row['name'] or '',
                   'icon': safe_media(row['icon']), 'item_type': row['item_type'] or '',
                   'tier': int(row['tier']) if (row['tier'] or '').isdecimal() else 0,
                   'tier_name': row['tier_name'] or ''}
        if len(rows) < batch_size:
            return
        last = (rows[-1]['key'], rows[-1]['kind'])
