import io
from unittest import TestCase as UnitTestCase
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TransactionTestCase
from django.urls import resolve, reverse

from manifest_manager.store import Store

from admin_portal.operations.public_item_catalog import (ARMOR_SLOTS, PAGE_SIZE, WEAPON_SLOTS,
                                                         WEAPON_TYPES, build_item_catalog, validate_catalog)
from admin_portal.operations.public_item_catalog_view import public_item_catalog_view
from admin_portal.operations.public_item_view import public_item_view

from .helpers import reset_manifest_store
from .test_search import import_fixture
from .test_worker import test_database_url

WEAPON_SLOT = '1498876634'
ARMOR_SLOT = '3448274439'


def weapon(name, tier=5, subtype=6, damage=3, slot=WEAPON_SLOT, **extra):
    body = {'displayProperties': {'name': name, 'icon': '/common/destiny2_content/icons/a.jpg'},
            'equippable': True, 'itemType': 3, 'itemCategoryHashes': [1], 'itemSubType': subtype,
            'inventory': {'tierType': tier, 'tierTypeName': 'Exotic'}, 'defaultDamageType': damage,
            'equippingBlock': {'equipmentSlotTypeHash': int(slot)}, 'itemTypeDisplayName': 'Hand Cannon',
            'screenshot': '/common/destiny2_content/screenshots/a.jpg', 'classType': 3}
    body.update(extra)
    return body


def armor(name, class_type=1, tier=5, subtype=26, **extra):
    body = {'displayProperties': {'name': name, 'icon': '/img/destiny_content/a.png'},
            'equippable': True, 'itemType': 2, 'itemCategoryHashes': [20], 'itemSubType': subtype,
            'inventory': {'tierType': tier, 'tierTypeName': 'Legendary'}, 'classType': class_type,
            'equippingBlock': {'equipmentSlotTypeHash': int(ARMOR_SLOT)}, 'itemTypeDisplayName': 'Helmet'}
    body.update(extra)
    return body


class CatalogRoutingTests(SimpleTestCase):
    def test_collection_route_resolves_before_item_detail(self):
        self.assertIs(resolve('/api/public/items/').func, public_item_catalog_view)
        self.assertEqual(reverse('public_item_catalog'), '/api/public/items/')
        match = resolve('/api/public/items/123/')
        self.assertIs(match.func, public_item_view)
        self.assertEqual(match.kwargs, {'hash': '123'})

    def test_only_get_is_allowed(self):
        self.assertEqual(self.client.post('/api/public/items/').status_code, 405)


class ValidateCatalogTests(UnitTestCase):
    def test_defaults(self):
        self.assertEqual(validate_catalog('es', {}), {'kind': 'weapons', 'q': '', 'sort': 'name', 'page': 1})

    def test_accepts_every_documented_filter(self):
        result = validate_catalog('en', {'kind': 'weapons', 'q': '  Ace ', 'sort': 'rarity', 'page': '3',
                                         'subtype': '6', 'tier': '6', 'damage': '7', 'class': '3', 'slot': WEAPON_SLOT})
        self.assertEqual(result, {'kind': 'weapons', 'q': 'Ace', 'sort': 'rarity', 'page': 3, 'subtype': 6,
                                  'tier': 6, 'damage': 7, 'class': 3, 'slot': WEAPON_SLOT})

    def test_every_allowed_value_validates(self):
        for subtype in WEAPON_TYPES:
            self.assertEqual(validate_catalog('es', {'subtype': str(subtype)})['subtype'], subtype)
        for subtype in (26, 27, 28, 29, 30):
            self.assertEqual(validate_catalog('es', {'kind': 'armor', 'subtype': str(subtype)})['subtype'], subtype)
        for slot in ARMOR_SLOTS:
            self.assertEqual(validate_catalog('es', {'kind': 'armor', 'slot': slot})['slot'], slot)

    def test_rejects_unknown_locale_kind_sort(self):
        for locale, params in [('fr', {}), ('', {}), ('ES', {}), ('es', {'kind': 'ghosts'}), ('es', {'sort': 'price'}),
                               ('es', {'kind': ''})]:
            with self.assertRaises(ValueError, msg=(locale, params)):
                validate_catalog(locale, params)

    def test_page_bounds(self):
        self.assertEqual(validate_catalog('es', {'page': '1000'})['page'], 1000)
        for page in ('0', '1001', '-1', '', '1.5', 'x', '00000', '١٢', '１２', ' 1'):
            with self.assertRaises(ValueError, msg=page):
                validate_catalog('es', {'page': page})

    def test_query_length_limit(self):
        self.assertEqual(len(validate_catalog('es', {'q': 'a' * 120})['q']), 120)
        with self.assertRaises(ValueError):
            validate_catalog('es', {'q': 'a' * 121})

    def test_numeric_filters_reject_out_of_set_and_malformed_values(self):
        bad = [('tier', '1'), ('tier', '7'), ('tier', 'x'), ('tier', '-2'), ('tier', '005'), ('damage', '5'),
               ('damage', '0'), ('class', '4'), ('class', '٣'), ('subtype', '26'), ('subtype', '5'), ('subtype', '999')]
        for key, value in bad:
            with self.assertRaises(ValueError, msg=(key, value)):
                validate_catalog('es', {key: value})
        with self.assertRaises(ValueError):
            validate_catalog('es', {'kind': 'armor', 'subtype': '6'})

    def test_slot_must_match_kind(self):
        with self.assertRaises(ValueError):
            validate_catalog('es', {'slot': ARMOR_SLOT})
        with self.assertRaises(ValueError):
            validate_catalog('es', {'kind': 'armor', 'slot': WEAPON_SLOT})
        with self.assertRaises(ValueError):
            validate_catalog('es', {'slot': "1498876634' OR 1=1"})

    def test_empty_filter_values_are_ignored(self):
        result = validate_catalog('es', {'tier': '', 'damage': '', 'class': '', 'subtype': '', 'slot': ''})
        self.assertEqual(set(result), {'kind', 'q', 'sort', 'page'})

    def test_unknown_parameters_are_ignored(self):
        self.assertEqual(validate_catalog('es', {'evil': '1', 'order': 'x; DROP TABLE y'}),
                         validate_catalog('es', {}))


class CatalogViewTests(SimpleTestCase):
    @patch('admin_portal.operations.public_item_catalog_view.build_item_catalog')
    def test_view_passes_locale_and_params_and_sets_cache(self, build):
        build.return_value = {'schema_version': 1, 'results': []}
        response = self.client.get('/api/public/items/', {'lang': 'en', 'kind': 'armor'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Cache-Control'], 'public, max-age=60')
        self.assertEqual(response.json(), {'schema_version': 1, 'results': []})
        locale, params = build.call_args.args
        self.assertEqual(locale, 'en')
        self.assertEqual(params['kind'], 'armor')

    @patch('admin_portal.operations.public_item_catalog_view.build_item_catalog')
    def test_default_locale_is_spanish(self, build):
        build.return_value = {}
        self.client.get('/api/public/items/')
        self.assertEqual(build.call_args.args[0], 'es')

    def test_invalid_input_is_400_without_touching_the_database(self):
        with patch('admin_portal.operations.public_db.Store') as store:
            for query in ('lang=fr', 'page=0', 'kind=x', 'tier=9', 'sort=x', 'kind=armor&slot=' + WEAPON_SLOT):
                response = self.client.get('/api/public/items/?' + query)
                self.assertEqual(response.status_code, 400, query)
                self.assertEqual(response.json(), {'error': 'invalid_input'})
                self.assertNotIn('Cache-Control', response)
            store.assert_not_called()


class CatalogDatabaseTests(TransactionTestCase):
    def setUp(self):
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
            store.connection.execute('TRUNCATE public_item_catalog')
            store.connection.commit()

    def import_items(self, version='v1', es=None, en=None):
        tables = {'es': {'DestinyInventoryItemDefinition': es or []}}
        if en is not None:
            tables['en'] = {'DestinyInventoryItemDefinition': en}
        return import_fixture(version, tables)

    def seed(self):
        self.import_items(es=[
            (1, weapon('Zeta', tier=5)), (2, weapon('Alfa', tier=6)), (3, weapon('Beta', tier=5, damage=4)),
            (4, weapon('Gamma', tier=4, subtype=7, slot='2465295065')),
            (5, armor('Casco Titan', class_type=0)), (6, armor('Casco Cazador', class_type=1)),
            (7, armor('Pecho Mago', class_type=2, subtype=27)),
        ])

    def names(self, **params):
        result = build_item_catalog(params.pop('lang', 'es'), params)
        return [row['name'] for row in result['results']]

    def test_empty_store_returns_empty_envelope(self):
        result = build_item_catalog('es', {})
        self.assertEqual(result, {'schema_version': 1, 'capture_id': None, 'total': 0, 'page': 1,
                                  'page_size': PAGE_SIZE, 'results': []})

    def test_response_shape_is_allowlisted(self):
        self.import_items(es=[(1, weapon('Arma', secretNote='private', sockets={'x': 1}, stats={'y': 2},
                                         displayProperties={'name': 'Arma', 'description': 'long', 'icon': '/common/i.jpg'}))])
        result = build_item_catalog('es', {})
        self.assertEqual(set(result), {'schema_version', 'capture_id', 'total', 'page', 'page_size', 'results'})
        self.assertEqual(result['total'], 1)
        self.assertIsNotNone(result['capture_id'])
        row = result['results'][0]
        self.assertEqual(set(row), {'hash', 'name', 'icon', 'image', 'kind', 'subtype', 'type_name', 'tier', 'tier_name',
                                    'class_type', 'damage_type', 'slot'})
        self.assertEqual(row, {'hash': '1', 'name': 'Arma', 'icon': 'https://www.bungie.net/common/i.jpg',
                               'image': 'https://www.bungie.net/common/destiny2_content/screenshots/a.jpg',
                               'kind': 'weapons', 'subtype': 6, 'type_name': 'Hand Cannon', 'tier': 5,
                               'tier_name': 'Exotic', 'class_type': 3, 'damage_type': 3, 'slot': WEAPON_SLOT})
        self.assertNotIn('private', str(result))

    def test_unsafe_media_is_blanked(self):
        self.import_items(es=[(1, weapon('Arma', screenshot='https://evil.example/x.jpg',
                                         displayProperties={'name': 'Arma', 'icon': '/common/../secret.jpg'}))])
        row = build_item_catalog('es', {})['results'][0]
        self.assertEqual((row['icon'], row['image']), ('', ''))

    def test_kind_and_default_sort(self):
        self.seed()
        self.assertEqual(self.names(), ['Alfa', 'Beta', 'Gamma', 'Zeta'])
        self.assertEqual(self.names(kind='armor'), ['Casco Cazador', 'Casco Titan', 'Pecho Mago'])
        self.assertEqual({r['kind'] for r in build_item_catalog('es', {'kind': 'armor'})['results']}, {'armor'})

    def test_sorting(self):
        self.seed()
        self.assertEqual(self.names(sort='name_desc'), ['Zeta', 'Gamma', 'Beta', 'Alfa'])
        self.assertEqual(self.names(sort='rarity'), ['Alfa', 'Beta', 'Zeta', 'Gamma'])

    def test_filters(self):
        self.seed()
        self.assertEqual(self.names(tier='5'), ['Beta', 'Zeta'])
        self.assertEqual(self.names(damage='4'), ['Beta'])
        self.assertEqual(self.names(subtype='7'), ['Gamma'])
        self.assertEqual(self.names(slot='2465295065'), ['Gamma'])
        self.assertEqual(self.names(**{'class': '0', 'kind': 'armor'}), ['Casco Titan'])
        self.assertEqual(self.names(kind='armor', subtype='27'), ['Pecho Mago'])
        self.assertEqual(self.names(kind='armor', slot=ARMOR_SLOT), ['Casco Cazador', 'Casco Titan', 'Pecho Mago'])
        self.assertEqual(self.names(tier='5', damage='3', subtype='6'), ['Zeta'])
        self.assertEqual(self.names(tier='2'), [])

    def test_text_search_name_key_and_wildcard_escaping(self):
        self.import_items(es=[(11, weapon('Cien%')), (12, weapon('Guión_bajo')), (13, weapon('Ordinaria')),
                              (14, weapon('Back\\slash'))])
        self.assertEqual(self.names(q='ORDIN'), ['Ordinaria'])
        self.assertEqual(self.names(q='%'), ['Cien%'])
        self.assertEqual(self.names(q='_'), ['Guión_bajo'])
        self.assertEqual(self.names(q='\\'), ['Back\\slash'])
        self.assertEqual(self.names(q='13'), ['Ordinaria'])
        self.assertEqual(self.names(q="'; DROP TABLE revision;--"), [])
        self.assertEqual(len(self.names()), 4)

    def test_paging(self):
        self.import_items(es=[(i, weapon(f'Arma {i:03d}')) for i in range(1, PAGE_SIZE * 2 + 6)])
        first = build_item_catalog('es', {})
        second = build_item_catalog('es', {'page': '2'})
        third = build_item_catalog('es', {'page': '3'})
        beyond = build_item_catalog('es', {'page': '4'})
        self.assertEqual((first['total'], first['page_size']), (PAGE_SIZE * 2 + 5, PAGE_SIZE))
        self.assertEqual([len(p['results']) for p in (first, second, third, beyond)], [PAGE_SIZE, PAGE_SIZE, 5, 0])
        self.assertEqual((second['page'], beyond['total']), (2, PAGE_SIZE * 2 + 5))
        keys = [r['hash'] for p in (first, second, third) for r in p['results']]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(first['results'][0]['name'], 'Arma 001')
        self.assertEqual(third['results'][-1]['name'], f'Arma {PAGE_SIZE * 2 + 5:03d}')

    def test_ties_are_ordered_by_key_for_stable_paging(self):
        self.import_items(es=[(30, weapon('Igual')), (3, weapon('Igual')), (20, weapon('Igual'))])
        self.assertEqual([r['hash'] for r in build_item_catalog('es', {})['results']], ['20', '3', '30'])

    def test_locales_are_independent(self):
        self.import_items(es=[(1, weapon('Luna'))], en=[(1, weapon('Moon')), (2, weapon('Sun'))])
        self.assertEqual(self.names(), ['Luna'])
        self.assertEqual(self.names(lang='en'), ['Moon', 'Sun'])

    def test_only_current_capture_is_listed(self):
        self.import_items('v1', es=[(1, weapon('Vieja')), (2, weapon('Se queda'))])
        self.import_items('v2', es=[(2, weapon('Se queda renombrada'))])
        result = build_item_catalog('es', {})
        self.assertEqual([r['name'] for r in result['results']], ['Se queda renombrada'])
        self.assertEqual(result['total'], 1)

    def test_every_request_uses_a_read_only_connection(self):
        self.seed()
        with patch('admin_portal.operations.public_db.Store', wraps=Store) as store:
            build_item_catalog('es', {})
        store.assert_called_once()


class ItemCatalogExtractionTests(TransactionTestCase):
    def setUp(self):
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
            store.connection.execute('TRUNCATE public_item_catalog')
            store.connection.commit()

    def index(self, items, version='v1', extra_tables=None):
        tables = {'DestinyInventoryItemDefinition': items, **(extra_tables or {})}
        import_fixture(version, {'es': tables})
        with Store(test_database_url()) as store:
            rows = store.connection.execute('SELECT * FROM public_item_catalog ORDER BY key::int').fetchall()
            store.connection.commit()
        return {row['key']: row for row in rows}

    def test_projection_columns(self):
        rows = self.index([(1, weapon('Arma')), (2, armor('Casco', class_type=2))])
        self.assertEqual(set(rows), {'1', '2'})
        w, a = rows['1'], rows['2']
        self.assertEqual((w['name'], w['item_type'], w['subtype'], w['tier'], w['tier_name'], w['class_type'],
                          w['damage_type'], w['slot'], w['type_name'], w['locale']),
                         ('Arma', 3, 6, 5, 'Exotic', 3, 3, WEAPON_SLOT, 'Hand Cannon', 'es'))
        self.assertEqual((a['item_type'], a['class_type'], a['damage_type'], a['slot'], a['image']),
                         (2, 2, 0, ARMOR_SLOT, ''))
        self.assertEqual(w['icon'], '/common/destiny2_content/icons/a.jpg')

    def test_exclusions(self):
        rows = self.index([
            (1, weapon('Ok')),
            (2, weapon('No equipable', equippable=False)),
            (3, weapon('Redactada', redacted=True)),
            (4, weapon('   ', )),
            (5, {'equippable': True, 'itemType': 3, 'itemCategoryHashes': [1]}),
            (6, {'displayProperties': {'name': 'Mascota'}, 'equippable': True, 'itemType': 24, 'itemCategoryHashes': [54]}),
            (7, {'displayProperties': {'name': 'Moneda'}, 'itemType': 0}),
        ])
        self.assertEqual(set(rows), {'1'})

    def test_redacted_false_is_kept(self):
        self.assertEqual(set(self.index([(1, weapon('Ok', redacted=False))])), {'1'})

    def test_item_type_comes_from_category_hash_first_then_item_type(self):
        rows = self.index([
            (1, {**weapon('Por categoria arma'), 'itemType': 0}),
            (2, {**armor('Por categoria armadura'), 'itemType': 0}),
            (3, {**weapon('Solo tipo arma'), 'itemCategoryHashes': []}),
            (4, {**armor('Solo tipo armadura'), 'itemCategoryHashes': []}),
            (5, {**weapon('Gana arma'), 'itemCategoryHashes': [20, 1]}),
        ])
        self.assertEqual({k: r['item_type'] for k, r in rows.items()}, {'1': 3, '2': 2, '3': 3, '4': 2, '5': 3})

    def test_numeric_fields_fall_back_to_safe_defaults(self):
        rows = self.index([(1, {**weapon('Rara'), 'itemSubType': 99999, 'classType': 7, 'defaultDamageType': 5,
                                'inventory': {'tierType': 'high'},
                                'equippingBlock': {'equipmentSlotTypeHash': -5}}),
                           (2, {**weapon('Sin nada'), 'itemSubType': None, 'classType': None,
                                'defaultDamageType': None, 'inventory': {}, 'equippingBlock': {},
                                'itemTypeDisplayName': None, 'screenshot': None})])
        for key in ('1', '2'):
            r = rows[key]
            self.assertEqual((r['subtype'], r['tier'], r['class_type'], r['damage_type'], r['slot']), (0, 0, 3, 0, ''))
        self.assertEqual((rows['2']['type_name'], rows['2']['image']), ('', ''))

    def test_modified_item_gets_a_new_row_and_unchanged_item_is_not_duplicated(self):
        self.index([(1, weapon('Arma')), (2, weapon('Otra'))])
        self.index([(1, weapon('Arma v2')), (2, weapon('Otra'))], version='v2')
        with Store(test_database_url()) as store:
            names = [r['name'] for r in store.connection.execute(
                'SELECT name FROM public_item_catalog ORDER BY name').fetchall()]
            store.connection.commit()
        self.assertEqual(names, ['Arma', 'Arma v2', 'Otra'])

    def test_only_inventory_item_definitions_are_indexed(self):
        rows = self.index([(1, weapon('Arma'))], extra_tables={'DestinyOtherDefinition': [(2, weapon('Impostora'))]})
        self.assertEqual(set(rows), {'1'})


class BackfillCommandTests(TransactionTestCase):
    def setUp(self):
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
            store.connection.execute('TRUNCATE public_item_catalog')
            store.connection.commit()

    def rows(self):
        with Store(test_database_url()) as store:
            result = store.connection.execute('SELECT key, name FROM public_item_catalog ORDER BY key::int, name').fetchall()
            store.connection.commit()
        return [(r['key'], r['name']) for r in result]

    def clear(self):
        with Store(test_database_url()) as store:
            store.connection.execute('TRUNCATE public_item_catalog')
            store.connection.commit()

    def run_command(self, **options):
        out = io.StringIO()
        call_command('backfill_item_catalog', stdout=out, **options)
        return out.getvalue()

    def test_backfill_rebuilds_in_batches_and_is_idempotent(self):
        import_fixture('v1', {'es': {'DestinyInventoryItemDefinition': [
            (1, weapon('Uno')), (2, armor('Dos')), (3, {'displayProperties': {'name': 'Nada'}}), (4, weapon('Cuatro'))]},
            'en': {'DestinyInventoryItemDefinition': [(1, weapon('One'))]}})
        expected = self.rows()
        self.assertEqual(len(expected), 4)
        self.clear()
        output = self.run_command(batch_size=2)
        self.assertEqual(self.rows(), expected)
        self.assertIn('Indexed 4 equipment revisions', output)
        again = self.run_command(batch_size=3)
        self.assertEqual(self.rows(), expected)
        self.assertIn('Indexed 0 equipment revisions', again)

    def test_backfill_on_empty_store(self):
        self.assertIn('Indexed 0 equipment revisions through id 0', self.run_command())

    def test_batch_size_is_validated(self):
        for size in (0, 50001, -1):
            with self.assertRaises(CommandError):
                self.run_command(batch_size=size)


class ControlCharacterTests(SimpleTestCase):
    def test_validate_catalog_rejects_nul_and_control_chars(self):
        for bad in ('\x00', 'a\x00b', '\x1f', '\n', '\x7f'):
            with self.assertRaises(ValueError):
                validate_catalog('es', {'q': bad})
        with self.assertRaises(ValueError):
            validate_catalog('es', {'kind': 'weapons\x00'})

    def test_catalog_endpoint_nul_is_400_invalid_input(self):
        response = self.client.get('/api/public/items/?q=a%00b')
        self.assertEqual((response.status_code, response.json()), (400, {'error': 'invalid_input'}))

    def test_search_endpoint_nul_is_400_invalid_input(self):
        response = self.client.get('/api/public/search/?q=ab%00cd')
        self.assertEqual((response.status_code, response.json()), (400, {'error': 'invalid_input'}))

    def test_validate_search_rejects_control_chars(self):
        from admin_portal.operations.public_search import validate_search
        with self.assertRaises(ValueError):
            validate_search('es', 'ab\x00', '')

    def test_other_public_routes_reject_nul(self):
        for path in ('/api/public/calendar/?month=2026-09%00', '/api/public/home/?lang=es%00',
                     '/api/public/items/123/history/?page=1%00'):
            response = self.client.get(path)
            self.assertEqual((response.status_code, response.json()), (400, {'error': 'invalid_input'}), path)


class StatementTimeoutTests(SimpleTestCase):
    def test_timeout_returns_503_json_on_public_routes(self):
        from psycopg.errors import QueryCanceled
        for path, target in (('/api/public/items/', 'admin_portal.operations.public_item_catalog_view.build_item_catalog'),
                             ('/api/public/search/?q=abcd', 'admin_portal.operations.public_search_view.search_public_definitions')):
            with patch(target, side_effect=QueryCanceled('canceling statement due to statement timeout')):
                response = self.client.get(path)
            self.assertEqual((response.status_code, response.json()), (503, {'error': 'timeout'}), path)

    def test_non_timeout_errors_are_not_masked(self):
        with patch('admin_portal.operations.public_item_catalog_view.build_item_catalog', side_effect=RuntimeError):
            self.client.raise_request_exception = False
            self.assertEqual(self.client.get('/api/public/items/').status_code, 500)

    def test_public_store_sets_read_only_and_configured_timeout(self):
        from admin_portal.operations import public_db
        calls = []

        class Conn:
            read_only = False
            def execute(self, sql, params=None):
                calls.append((sql, params))

        class Fake:
            def __init__(self, url): self.connection = Conn()
            def __enter__(self): return self
            def __exit__(self, *a): return False

        with patch.object(public_db, 'Store', Fake), patch.object(public_db, '_database_url', return_value='x'), \
                patch.dict('os.environ', {'PUBLIC_STATEMENT_TIMEOUT_MS': '1234'}):
            with public_db.public_store() as store:
                self.assertTrue(store.connection.read_only)
        self.assertIn(('1234ms',), [c[1] for c in calls])
        with patch.dict('os.environ', {'PUBLIC_STATEMENT_TIMEOUT_MS': 'junk'}):
            self.assertEqual(public_db.statement_timeout_ms(), 3000)
