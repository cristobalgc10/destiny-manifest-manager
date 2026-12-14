"""Bounded, allowlisted equipment browsing at one published Manifest capture."""

from manifest_manager.store import Store
from .catalog import _database_url
from .public_home import safe_media


WEAPON_TYPES = {6, 7, 8, 9, 10, 11, 12, 13, 14, 17, 18, 22, 23, 24, 25, 31, 33}
ARMOR_TYPES = {26, 27, 28, 29, 30}
WEAPON_SLOTS = {'1498876634', '2465295065', '953998645'}
ARMOR_SLOTS = {'3448274439', '3551918588', '14239492', '20886954', '1585787867'}
PAGE_SIZE = 24


def validate_catalog(locale, params):
    if locale not in {'es', 'en'}:
        raise ValueError('invalid locale')
    result = {'kind': params.get('kind', 'weapons'), 'q': params.get('q', '').strip(),
              'sort': params.get('sort', 'name')}
    page = params.get('page', '1')
    if not page.isascii() or not page.isdecimal() or len(page) > 4 or not 1 <= int(page) <= 1000:
        raise ValueError('invalid page')
    result['page'] = int(page)
    if result['kind'] not in {'weapons', 'armor'} or len(result['q']) > 120 or result['sort'] not in {'name', 'name_desc', 'rarity'}:
        raise ValueError('invalid filter')
    allowed = {'subtype': WEAPON_TYPES if result['kind'] == 'weapons' else ARMOR_TYPES,
               'tier': {2, 3, 4, 5, 6}, 'damage': {1, 2, 3, 4, 6, 7}, 'class': {0, 1, 2, 3}}
    for key, values in allowed.items():
        value = params.get(key, '')
        if value:
            if not value.isascii() or not value.isdecimal() or len(value) > 2 or int(value) not in values:
                raise ValueError('invalid filter')
            result[key] = int(value)
    slot = params.get('slot', '')
    if slot and slot not in (WEAPON_SLOTS if result['kind'] == 'weapons' else ARMOR_SLOTS):
        raise ValueError('invalid slot')
    if slot:
        result['slot'] = slot
    return result


def build_item_catalog(locale, params):
    filters = validate_catalog(locale, params)
    result = {'schema_version': 1, 'capture_id': None, 'total': 0, 'page': filters['page'],
              'page_size': PAGE_SIZE, 'results': []}
    with Store(_database_url()) as store:
        store.connection.read_only = True
        store.connection.execute("SET statement_timeout='3000ms'")
        capture = store.current_capture_id()
        result['capture_id'] = capture
        if capture is None:
            return result
        conditions = ["c.locale=%s", "c.item_type=%s", "p.locale=c.locale", "p.key=c.key",
                      "p.type='DestinyInventoryItemDefinition'", "p.from_capture<=%s",
                      '(p.until_capture IS NULL OR p.until_capture>%s)']
        values = [locale, 3 if filters['kind'] == 'weapons' else 2, capture, capture]
        for key, column in [('subtype', 'subtype'), ('tier', 'tier'), ('damage', 'damage_type'), ('class', 'class_type'), ('slot', 'slot')]:
            if key in filters:
                conditions.append(f'c.{column}=%s')
                values.append(filters[key])
        if filters['q']:
            escaped = filters['q'].replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
            conditions.append("(c.key=%s OR c.name ILIKE %s ESCAPE '\\')")
            values += [filters['q'], f'%{escaped}%']
        source = ' FROM public_item_catalog c JOIN presence p ON p.revision_id=c.revision_id WHERE ' + ' AND '.join(conditions)
        result['total'] = store.connection.execute('SELECT count(*) AS total' + source, values).fetchone()['total']
        order = {'name': 'c.name,c.key', 'name_desc': 'c.name DESC,c.key', 'rarity': 'c.tier DESC,c.name,c.key'}[filters['sort']]
        rows = store.connection.execute('SELECT c.*' + source + ' ORDER BY ' + order + ' LIMIT %s OFFSET %s',
            [*values, PAGE_SIZE, (filters['page'] - 1) * PAGE_SIZE]).fetchall()
        result['results'] = [{'hash': row['key'], 'name': row['name'], 'icon': safe_media(row['icon']),
            'image': safe_media(row['image']), 'kind': 'weapons' if row['item_type'] == 3 else 'armor',
            'subtype': row['subtype'], 'type_name': row['type_name'], 'tier': row['tier'],
            'tier_name': row['tier_name'], 'class_type': row['class_type'], 'damage_type': row['damage_type'],
            'slot': row['slot']} for row in rows]
    return result
