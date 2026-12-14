"""Paged public summaries of observed vendor days."""

from datetime import datetime

from django.db.models import Prefetch
from manifest_manager.store import Store

from .catalog import _database_url
from .models import LiveCycle, LiveObservation, LiveSale, LiveVendor
from .public_vendor import VENDOR_SOURCES, definition_reader, project_vendor_snapshot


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


def build_public_vendor_history(vendor_hash: str, page: int, now: datetime, locale: str) -> dict:
    total, days = vendor_history_days(vendor_hash, page)
    results = []
    with Store(_database_url()) as store:
        if days:
            sales = LiveSale.objects.order_by('vendor_sale_index')
            vendors = LiveVendor.objects.filter(vendor_hash=vendor_hash).prefetch_related(Prefetch('sales', queryset=sales))
            rows = list(LiveObservation.objects.filter(status='published', cycle__reset_day__in=days)
                        .select_related('cycle').prefetch_related(Prefetch('vendors', queryset=vendors)))
            definition = definition_reader(store, rows, locale, vendor_hash)
            by_day = {day: [] for day in days}
            for row in rows:
                if (row.source, row.scope_key) in VENDOR_SOURCES:
                    by_day[row.cycle.reset_day].append(row)
            for day in days:
                snapshot = project_vendor_snapshot(by_day[day], vendor_hash, now, locale, definition, day)
                if snapshot is None:
                    continue
                results.append({key: snapshot[key] for key in ('reset_day', 'observed_at', 'sale_count',
                                'enabled', 'location', 'location_scope', 'coverage', 'availability')}
                               | {'sources': [entry['source'] + '/' + entry['scope'] for entry in snapshot['coverage']
                                              if entry['vendor_present']]})
    return {'schema_version': 1, 'hash': vendor_hash, 'page': page, 'page_size': 20,
            'total': total, 'results': results}
