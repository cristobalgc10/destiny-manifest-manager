"""Compact, hash-only listings that feed the site's sitemaps."""

from .public_changes import TIMELINE
from .public_db import public_store
from .public_home import _latest_observations
from .models import LiveActivity, LiveVendor

SECTIONS = ('items', 'vendors', 'activities', 'changes')
PAGE_SIZE = 40_000
MAX_PAGE = 1000


def validate_sitemap(section, params):
    if section not in SECTIONS:
        raise ValueError('invalid section')
    page = params.get('page', '1')
    if not page.isascii() or not page.isdecimal() or len(page) > 4 or not 1 <= int(page) <= MAX_PAGE:
        raise ValueError('invalid page')
    return int(page)


def _date(value):
    return value.date().isoformat() if value else None


def _live_hashes(section):
    observations = _latest_observations(vendor_hashes=set())
    if section == 'vendors':
        return sorted(set(LiveVendor.objects.filter(observation__in=observations, observation__status='published',
                                                    enabled=True, sales__isnull=False)
                          .values_list('vendor_hash', flat=True)))
    found = set()
    for hashes in LiveActivity.objects.filter(observation__in=observations, observation__status='published') \
            .exclude(observation__source='profile').values_list('milestone_hash', 'activity_hash'):
        key = hashes[0] or hashes[1]
        if key:
            found.add(key)
    return sorted(found)


def build_sitemap(section, params):
    page = validate_sitemap(section, params)
    offset = (page - 1) * PAGE_SIZE
    result = {'schema_version': 1, 'section': section, 'page': page, 'page_size': PAGE_SIZE, 'total': 0, 'results': []}
    if section in {'vendors', 'activities'}:
        hashes = _live_hashes(section)
        result['total'] = len(hashes)
        result['results'] = [{'hash': value, 'lastmod': None} for value in hashes[offset:offset + PAGE_SIZE]]
        return result
    with public_store() as store:
        if section == 'changes':
            result['total'] = store.connection.execute(
                f'SELECT count(*) AS total FROM {TIMELINE} WHERE NOT baseline AND NOT reimport').fetchone()['total']
            rows = store.connection.execute(f'SELECT id::text AS hash, detected_at AS lastmod FROM {TIMELINE} '
                                            'WHERE NOT baseline AND NOT reimport '
                                            'ORDER BY id DESC LIMIT %s OFFSET %s', (PAGE_SIZE, offset)).fetchall()
        else:
            capture = store.current_capture_id()
            if capture is None:
                return result
            source = (" FROM public_item_catalog c JOIN presence p ON p.revision_id=c.revision_id "
                      "JOIN capture k ON k.id=p.from_capture "
                      "WHERE c.locale='es' AND p.locale='es' AND p.type='DestinyInventoryItemDefinition' "
                      "AND p.from_capture<=%s AND (p.until_capture IS NULL OR p.until_capture>%s)")
            result['total'] = store.connection.execute('SELECT count(*) AS total' + source,
                                                       (capture, capture)).fetchone()['total']
            rows = store.connection.execute('SELECT c.key AS hash, k.detected_at AS lastmod' + source +
                                            ' ORDER BY length(c.key), c.key LIMIT %s OFFSET %s',
                                            (capture, capture, PAGE_SIZE, offset)).fetchall()
    result['results'] = [{'hash': row['hash'], 'lastmod': _date(row['lastmod'])} for row in rows]
    return result
