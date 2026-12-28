"""Paged public summaries of observed vendor days."""

from datetime import datetime

from django.db.models import Prefetch

from .public_db import public_store
from .models import LiveCycle, LiveObservation, LiveVendor, SaleList
from .public_definitions import Definitions
from .public_vendor import IN_VENDOR_SOURCES, UNUSED_FIELDS, project_vendor_snapshot, reader

# Offers are the same when project_vendor_snapshot() would show them once. It also compares their category, which
# follows from vendor_item_index: Bungie has always sent there the same number as vendor_sale_index.
SALE_COUNTS = """WITH seen AS (
      SELECT * FROM unnest(%s::bigint[], %s::bigint[], %s::bigint[]) AS s(version_id, cycle_id, capture_id)),
    offer AS MATERIALIZED (
      SELECT v.id AS version_id, e.vendor_sale_index, e.item_hash, e.quantity,
        jsonb_path_query_array(e.costs, '$[*].itemHash') AS items,
        jsonb_path_query_array(e.costs, '$[*].quantity') AS amounts
      FROM operations_liveinventoryversion v, jsonb_to_recordset(v.entries)
        AS e(vendor_sale_index int, item_hash text, quantity int, costs jsonb)
      WHERE v.id IN (SELECT version_id FROM seen))
    SELECT cycle_id, count(*) AS total FROM (
      SELECT DISTINCT cycle_id, capture_id, vendor_sale_index, item_hash, quantity, items, amounts
      FROM seen JOIN offer USING (version_id)) AS shown
    GROUP BY cycle_id"""


def vendor_history_days(vendor_hash, page):
    days = LiveCycle.objects.filter(observations__status='published',
                                    observations__vendors__vendor_hash=vendor_hash,
                                    observations__source='vendors', observations__scope_key='public')
    account = LiveCycle.objects.filter(observations__status='published',
                                       observations__vendors__vendor_hash=vendor_hash,
                                       observations__source='character_vendors',
                                       observations__scope_key__in=[f'class_{i}' for i in range(3)])
    ids = days.values_list('id', flat=True).union(account.values_list('id', flat=True))
    query = LiveCycle.objects.filter(id__in=ids).order_by('-reset_day')
    return query.count(), list(query.values_list('reset_day', flat=True)[(page - 1) * 20:page * 20])


def _count_sales(store, rows) -> dict:
    """Offers of each reset day, counted in the database: a page covers thousands of them."""
    seen = [(vendor.inventory_version_id, row.cycle_id, row.manifest_capture_id)
            for row in rows for vendor in row.vendors.all()]
    if not seen:
        return {}
    totals = store.connection.execute(SALE_COUNTS, [list(column) for column in zip(*seen)]).fetchall()
    days = {row.cycle_id: row.cycle.reset_day for row in rows}
    return {days[row['cycle_id']]: row['total'] for row in totals}


def build_public_vendor_history(vendor_hash: str, page: int, now: datetime, locale: str) -> dict:
    total, days = vendor_history_days(vendor_hash, page)
    results = []
    with public_store() as store:
        if days:
            vendors = LiveVendor.objects.filter(vendor_hash=vendor_hash)
            rows = list(LiveObservation.objects.filter(IN_VENDOR_SOURCES, status='published', cycle__reset_day__in=days)
                        .select_related('cycle').defer(*UNUSED_FIELDS)
                        .prefetch_related(Prefetch('vendors', queryset=vendors)))
            by_day = {day: [] for day in days}
            for row in rows:
                by_day[row.cycle.reset_day].append(row)
                for vendor in row.vendors.all():
                    vendor.sales = SaleList()  # the summary only needs how many: see _count_sales()
            sale_counts = _count_sales(store, rows)
            definitions = Definitions(store)
            get_definition = reader(definitions)
            snapshots = definitions.resolve(lambda: [
                project_vendor_snapshot(by_day[day], vendor_hash, now, locale, get_definition, day) for day in days])
            for day, snapshot in zip(days, snapshots):
                if snapshot is None:
                    continue
                results.append({key: snapshot[key] for key in ('reset_day', 'observed_at', 'sale_count',
                                'enabled', 'location', 'location_scope', 'coverage', 'availability')}
                               | {'sale_count': sale_counts.get(day, 0),
                                  'sources': [entry['source'] + '/' + entry['scope'] for entry in snapshot['coverage']
                                              if entry['vendor_present']]})
    return {'schema_version': 1, 'hash': vendor_hash, 'page': page, 'page_size': 20,
            'total': total, 'results': results}
