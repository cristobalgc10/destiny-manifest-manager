"""Allowlisted vendor inventory views over published daily observations."""

from datetime import date, datetime
from collections import defaultdict

from django.db.models import Prefetch

from .public_db import public_store
from .live_capture import reset_day
from .models import LiveObservation, LiveSale, LiveVendor
from .public_home import _manifest_label, safe_media
from .public_vendor_availability import vendor_availability


VENDOR_SOURCES = (("vendors", "public"), *(('character_vendors', f'class_{i}') for i in range(3)))


def vendor_rows(vendor_hash: str, day: date | None = None):
    """Load only requested vendor and its sales; leave other vendors untouched."""
    sales = LiveSale.objects.order_by('vendor_sale_index')
    vendors = LiveVendor.objects.filter(vendor_hash=vendor_hash).prefetch_related(Prefetch('sales', queryset=sales))
    query = LiveObservation.objects.filter(status='published').select_related('cycle').prefetch_related(
        Prefetch('vendors', queryset=vendors))
    if day is not None:
        query = query.filter(cycle__reset_day=day)
    else:
        latest = (LiveObservation.objects.filter(status='published', vendors__vendor_hash=vendor_hash)
                  .filter(source='vendors', scope_key='public')
                  .order_by('-cycle__reset_day').values_list('cycle__reset_day', flat=True).first())
        for class_type in range(3):
            candidate = (LiveObservation.objects.filter(status='published', vendors__vendor_hash=vendor_hash,
                         source='character_vendors', scope_key=f'class_{class_type}')
                         .order_by('-cycle__reset_day').values_list('cycle__reset_day', flat=True).first())
            if candidate and (latest is None or candidate > latest):
                latest = candidate
        if latest is None:
            return []
        query = query.filter(cycle__reset_day=latest)
    return list(query.filter(source='vendors', scope_key='public') | query.filter(
        source='character_vendors', scope_key__in=[f'class_{i}' for i in range(3)]))


def _body(get_definition, capture_id, locale, table, key):
    record = get_definition(capture_id, locale, table, str(key))
    return (record or {}).get('body') or {}


def definition_reader(store, rows, locale, vendor_hash):
    """Resolve required Manifest definitions in bounded queries per capture."""
    return definitions_for_vendors(store, rows, locale, [vendor_hash])


def definitions_for_vendors(store, rows, locale, vendor_hashes, cache=None):
    """Resolve the definitions of several vendors at once: one query per table and capture.

    Pass the same ``cache`` dict across calls (for example, every day of a month) to skip
    definitions that were already loaded, or already known to be missing."""
    wanted = {str(value) for value in vendor_hashes}
    cache = {} if cache is None else cache
    looked_up = cache.setdefault('__looked_up__', set())

    def fetch(capture, table, keys):
        keys = sorted({str(key) for key in keys if key is not None
                       and (capture, locale, table, str(key)) not in looked_up})
        if not capture or not keys:
            return
        looked_up.update((capture, locale, table, key) for key in keys)
        records = store.connection.execute(
            """SELECT p.key, r.body FROM presence p JOIN revision r ON r.id=p.revision_id
               WHERE p.locale=%s AND p.type=%s AND p.key=ANY(%s)
                 AND p.from_capture<=%s AND (p.until_capture IS NULL OR p.until_capture>%s)""",
            (locale, table, keys, capture, capture)).fetchall()
        for record in records:
            cache[(capture, locale, table, record['key'])] = {'body': record['body']}

    by_capture = defaultdict(list)
    for row in rows:
        if row.status == 'published' and (row.source, row.scope_key) in VENDOR_SOURCES:
            by_capture[row.manifest_capture_id].append(row)
    for capture, group in by_capture.items():
        fetch(capture, 'DestinyVendorDefinition', wanted)
        item_keys = set()
        destination_keys = set()
        faction_keys = set()
        for vendor_hash in wanted:
            body = cache.get((capture, locale, 'DestinyVendorDefinition', vendor_hash), {}).get('body', {})
            if isinstance(body.get('factionHash'), int) and body['factionHash'] > 0:
                faction_keys.add(body['factionHash'])
        for row in group:
            for vendor in row.vendors.all():
                if vendor.vendor_hash not in wanted:
                    continue
                body = cache.get((capture, locale, 'DestinyVendorDefinition', vendor.vendor_hash), {}).get('body', {})
                locations = body.get('locations') or []
                index = vendor.location_index
                if isinstance(index, int) and 0 <= index < len(locations):
                    place = locations[index]
                    if isinstance(place, dict):
                        destination_keys.add(place.get('destinationHash'))
                for sale in vendor.sales.all():
                    item_keys.add(sale.item_hash)
                    item_keys.update(cost['itemHash'] for cost in sale.costs if isinstance(cost, dict)
                                     and isinstance(cost.get('itemHash'), int))
        fetch(capture, 'DestinyFactionDefinition', faction_keys)
        fetch(capture, 'DestinyInventoryItemDefinition', item_keys)
        fetch(capture, 'DestinyDestinationDefinition', destination_keys)
    store.connection.commit()

    def get_definition(capture, language, table, key):
        return cache.get((capture, language, table, str(key)))

    return get_definition


def _category(vendor_body, sale, capture_id):
    item_list = vendor_body.get('itemList') or []
    matches = [entry for entry in item_list if isinstance(entry, dict) and
               entry.get('vendorItemIndex') == sale.vendor_item_index and
               str(entry.get('itemHash')) == sale.item_hash]
    if len(matches) != 1:
        return None
    index = matches[0].get('displayCategoryIndex')
    categories = vendor_body.get('displayCategories') or []
    if not isinstance(index, int) or not 0 <= index < len(categories):
        return None
    name = (categories[index].get('displayProperties') or {}).get('name')
    return {'key': f'{capture_id}:{index}', 'name': name, 'order': index} if name else None


def project_vendor_snapshot(rows: list, vendor_hash: str, now: datetime, locale: str,
                            get_definition, requested_day: date | None = None) -> dict | None:
    days = sorted({row.cycle.reset_day for row in rows if row.status == 'published' and
                   (row.source, row.scope_key) in VENDOR_SOURCES}, reverse=True)
    selected_day = requested_day or (days[0] if days else None)
    if selected_day is None:
        return None
    selected = {}
    for row in rows:
        key = (row.source, row.scope_key)
        if row.status != 'published' or key not in VENDOR_SOURCES or row.cycle.reset_day != selected_day:
            continue
        if key not in selected or row.published_at > selected[key].published_at:
            selected[key] = row
    coverage = []
    for source, scope in VENDOR_SOURCES:
        row = selected.get((source, scope))
        present = bool(row and any(v.vendor_hash == vendor_hash for v in row.vendors.all()))
        coverage.append({'source': source, 'scope': scope, 'published': bool(row), 'vendor_present': present})
    entries = [(row, vendor) for row in selected.values() for vendor in row.vendors.all()
               if vendor.vendor_hash == vendor_hash]
    if not entries:
        return None
    entries.sort(key=lambda pair: (pair[0].source != 'vendors', pair[0].scope_key))
    primary_row, primary_vendor = entries[0]
    capture_id = primary_row.manifest_capture_id
    vendor_body = _body(get_definition, capture_id, locale, 'DestinyVendorDefinition', vendor_hash)
    vendor_label = _manifest_label_from_definition(vendor_body, vendor_hash)
    faction_body = _body(get_definition, capture_id, locale, 'DestinyFactionDefinition',
                         vendor_body.get('factionHash')) if vendor_body.get('factionHash') else {}
    faction_display = faction_body.get('displayProperties') or {}
    faction = ({'name': faction_display.get('name') or '',
                'description': faction_display.get('description') or '',
                'icon': safe_media(faction_display.get('icon'))} if faction_display.get('name') else None)
    location = ''
    background = ''
    location_scope = ''
    for row, vendor in entries:
        body = _body(get_definition, row.manifest_capture_id, locale, 'DestinyVendorDefinition', vendor_hash)
        locations = body.get('locations') or []
        index = vendor.location_index
        if isinstance(index, int) and 0 <= index < len(locations):
            place = locations[index]
            destination = place.get('destinationHash') if isinstance(place, dict) else None
            if destination is not None:
                destination_body = _body(get_definition, row.manifest_capture_id, locale,
                                         'DestinyDestinationDefinition', destination)
                name = (destination_body.get('displayProperties') or {}).get('name')
                if name:
                    location = name
                    background = safe_media(place.get('backgroundImagePath'))
                    location_scope = 'public' if row.scope_key == 'public' else 'account'
                    break
    refreshes = [{'at': vendor.next_refresh_at.isoformat(), 'source': row.source,
                  'scope': row.scope_key, 'observed_at': row.published_at.isoformat()}
                 for row, vendor in entries if vendor.next_refresh_at]
    future = [vendor.next_refresh_at for _, vendor in entries
              if vendor.next_refresh_at and vendor.next_refresh_at > now]
    sales = {}
    for row, vendor in entries:
        capture = row.manifest_capture_id
        body = _body(get_definition, capture, locale, 'DestinyVendorDefinition', vendor_hash)
        for sale in vendor.sales.all():
            item_body = _body(get_definition, capture, locale, 'DestinyInventoryItemDefinition', sale.item_hash)
            display = item_body.get('displayProperties') or {}
            inventory = item_body.get('inventory') or {}
            costs = []
            for cost in sale.costs if isinstance(sale.costs, list) else []:
                if not isinstance(cost, dict) or not isinstance(cost.get('itemHash'), int):
                    continue
                cost_hash = cost['itemHash']
                cost_body = _body(get_definition, capture, locale, 'DestinyInventoryItemDefinition', cost_hash)
                cost_display = cost_body.get('displayProperties') or {}
                costs.append({'item_hash': str(cost_hash), 'quantity': cost.get('quantity'),
                              'name': cost_display.get('name') or str(cost_hash),
                              'icon': safe_media(cost_display.get('icon'))})
            category = _category(body, sale, capture)
            origin = {'source': row.source, 'scope': 'public' if row.scope_key == 'public' else 'account',
                      'class_type': int(row.scope_key[-1]) if row.scope_key.startswith('class_') else None,
                      'observed_at': row.published_at.isoformat(), 'freshness': row.freshness,
                      'manifest_capture_id': capture}
            entry = {'index': sale.vendor_sale_index, 'item_hash': sale.item_hash, 'quantity': sale.quantity,
                     'costs': costs, 'name': display.get('name') or sale.item_hash,
                     'name_missing': not bool(display.get('name')),
                     'icon': safe_media(display.get('icon')), 'image': safe_media(item_body.get('screenshot')),
                     'item_type': item_body.get('itemTypeDisplayName') or '',
                     'item_type_id': item_body.get('itemType'), 'tier': inventory.get('tierTypeName') or '',
                     'tier_type': inventory.get('tierType'), 'item_class_type': item_body.get('classType'),
                     'category': category, 'origins': [origin]}
            key = (capture, sale.vendor_sale_index, sale.item_hash, sale.quantity,
                   tuple((c['item_hash'], c['quantity']) for c in costs),
                   entry['name'], entry['icon'], entry['image'], entry['item_type_id'],
                   entry['tier_type'], entry['item_class_type'], category['key'] if category else None)
            if key in sales:
                sales[key]['origins'].append(origin)
            else:
                sales[key] = entry
    ordered = sorted(sales.values(), key=lambda sale: (sale['index'] is None, sale['index'] or 0, sale['item_hash']))
    return {'schema_version': 2, 'hash': vendor_hash, **vendor_label,
            'description': (vendor_body.get('displayProperties') or {}).get('description') or '',
            'faction': faction,
            'enabled': primary_vendor.enabled, 'location_index': primary_vendor.location_index,
            'location': location, 'background': background, 'location_scope': location_scope,
            'sale_count': len(ordered), 'sales': ordered, 'source': primary_row.source,
            'scope': 'public' if primary_row.scope_key == 'public' else 'account',
            'freshness': primary_row.freshness, 'observed_at': primary_row.published_at.isoformat(),
            'reset_day': selected_day.isoformat(), 'requested_day': requested_day.isoformat() if requested_day else None,
            'current_cycle': selected_day == reset_day(now), 'manifest_capture_id': capture_id,
            'availability': vendor_availability(selected.values(), vendor_hash, selected_day),
            'coverage': coverage, 'refreshes': refreshes,
            'next_refresh_at': min(future).isoformat() if future else None}


def _manifest_label_from_definition(body, key):
    display = body.get('displayProperties') or {}
    name = display.get('name') or str(key)
    return {'name': name, 'name_missing': name == str(key), 'subtitle': display.get('subtitle') or '',
            'icon': safe_media(display.get('smallTransparentIcon') or display.get('icon')),
            'image': safe_media(display.get('largeIcon'))}


def build_public_vendor(vendor_hash: str, now: datetime, locale: str, day: date | None = None) -> dict | None:
    rows = vendor_rows(vendor_hash, day)
    with public_store() as store:
        definition = definition_reader(store, rows, locale, vendor_hash)
        return project_vendor_snapshot(rows, vendor_hash, now, locale, definition, day)
