from unittest import TestCase as UnitTestCase
from unittest.mock import patch

from django.test import SimpleTestCase, TransactionTestCase
from django.urls import resolve

from manifest_manager.store import Store

from admin_portal.operations.public_changes import (DETAIL_PAGE_SIZE, build_changes_detail, build_changes_list,
                                                    validate_changes_detail, validate_changes_list)
from admin_portal.operations.public_changes_view import public_changes_detail_view, public_changes_view

from .helpers import reset_manifest_store
from .test_search import import_fixture
from .test_worker import test_database_url

ITEM = 'DestinyInventoryItemDefinition'


def item(name, tier=5, **extra):
    body = {'displayProperties': {'name': name, 'icon': '/common/destiny2_content/icons/a.jpg',
                                  'description': 'secret description'},
            'itemTypeDisplayName': 'Hand Cannon', 'inventory': {'tierType': tier, 'tierTypeName': 'Legendary'},
            'secretNote': 'private'}
    body.update(extra)
    return body


class ChangesRoutingTests(SimpleTestCase):
    def test_routes_resolve_and_only_get_is_allowed(self):
        self.assertIs(resolve('/api/public/changes/').func, public_changes_view)
        match = resolve('/api/public/changes/7/')
        self.assertIs(match.func, public_changes_detail_view)
        self.assertEqual(match.kwargs, {'capture_id': '7'})
        self.assertEqual(self.client.post('/api/public/changes/').status_code, 405)


class ChangesValidationTests(UnitTestCase):
    def test_defaults_and_bounds(self):
        self.assertEqual(validate_changes_list('es', {}), 1)
        self.assertEqual(validate_changes_detail('en', {'kind': 'added', 'page': '1000'}), (1000, 'added'))
        for page in ('0', '1001', '-1', '', 'x', '١٢', ' 1'):
            with self.assertRaises(ValueError, msg=page):
                validate_changes_list('es', {'page': page})

    def test_rejects_bad_locale_and_kind(self):
        for locale in ('fr', '', 'ES'):
            with self.assertRaises(ValueError):
                validate_changes_list(locale, {})
        for kind in ('Added', 'all', "added' OR 1=1"):
            with self.assertRaises(ValueError):
                validate_changes_detail('es', {'kind': kind})


class ChangesViewTests(SimpleTestCase):
    def test_invalid_input_is_400_without_touching_the_database(self):
        with patch('admin_portal.operations.public_db.Store') as store:
            for url in ('/api/public/changes/?lang=fr', '/api/public/changes/?page=0',
                        '/api/public/changes/1/?kind=x', '/api/public/changes/1/?page=abc',
                        '/api/public/changes/abc/', '/api/public/changes/0/', '/api/public/changes/1/?lang=de'):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 400, url)
                self.assertEqual(response.json(), {'error': 'invalid_input'})
                self.assertNotIn('Cache-Control', response)
            store.assert_not_called()

    @patch('admin_portal.operations.public_changes_view.build_changes_detail')
    def test_detail_cache_header_and_args(self, build):
        build.return_value = {'schema_version': 1}
        response = self.client.get('/api/public/changes/5/', {'lang': 'en', 'kind': 'added'})
        self.assertEqual(response['Cache-Control'], 'public, max-age=60')
        capture_id, locale, params = build.call_args.args
        self.assertEqual((capture_id, locale, params['kind']), (5, 'en', 'added'))


class ChangesDatabaseTests(TransactionTestCase):
    def setUp(self):
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
            store.connection.execute('TRUNCATE definition_search')
            store.connection.commit()

    def seed(self):
        vendor = {'es': {'DestinyVendorDefinition': [(90, item('Vendedor'))]},
                  'en': {'DestinyVendorDefinition': [(90, item('Vendor'))]}}
        vendor2 = {'es': {'DestinyVendorDefinition': [(90, item('Vendedor Nuevo'))]},
                   'en': {'DestinyVendorDefinition': [(90, item('New Vendor'))]}}

        def tables(rows_es, rows_en, extra=None):
            extra = extra or vendor
            return {'es': {ITEM: rows_es, **extra['es']}, 'en': {ITEM: rows_en, **extra['en']}}
        self.c1 = import_fixture('v1', tables(
            [(1, item('Arma Uno')), (2, item('Arma Dos')), (3, item('Arma Tres')), (4, {'redacted': True})],
            [(1, item('Gun One')), (2, item('Gun Two')), (3, item('Gun Three')), (4, {'redacted': True})]))
        self.c2 = import_fixture('v2', tables(
            [(1, item('Arma Uno Renovada', tier=6)), (3, item('Arma Tres')), (4, {'redacted': True}), (5, item('Arma Cinco'))],
            [(1, item('Gun One Renewed', tier=6)), (3, item('Gun Three')), (4, {'redacted': True}), (5, item('Gun Five'))],
            vendor2))
        self.c3 = import_fixture('v3', tables(
            [(1, item('Arma Uno Renovada', tier=6)), (2, item('Arma Dos')), (3, item('Arma Tres')),
             (4, {'redacted': True}), (5, item('Arma Cinco'))],
            [(1, item('Gun One Renewed', tier=6)), (2, item('Gun Two')), (3, item('Gun Three')),
             (4, {'redacted': True}), (5, item('Gun Five'))], vendor2))
        self.c4 = import_fixture('v3', tables(
            [(1, item('Arma Uno Renovada', tier=6)), (2, item('Arma Dos')), (3, item('Arma Tres')),
             (4, {'redacted': True}), (5, item('Arma Cinco'))],
            [(1, item('Gun One Renewed', tier=6)), (2, item('Gun Two')), (3, item('Gun Three')),
             (4, {'redacted': True}), (5, item('Gun Five'))], vendor2))

    def test_empty_store(self):
        self.assertEqual(build_changes_list('es', {})['results'], [])
        self.assertIsNone(build_changes_detail(1, 'es', {}))

    def test_list_has_only_real_updates_with_item_and_vendor_counts(self):
        self.seed()
        result = build_changes_list('es', {})
        self.assertEqual(set(result), {'schema_version', 'page', 'page_size', 'total', 'archive_started_at',
                                       'archive_version', 'archive_capture_id', 'results'})
        self.assertEqual([row['id'] for row in result['results']], [self.c3, self.c2])
        self.assertEqual(result['total'], 2)
        self.assertEqual((result['archive_version'], result['archive_capture_id']), ('v1', self.c1))
        self.assertTrue(result['archive_started_at'])
        by_id = {row['id']: row for row in result['results']}
        self.assertEqual(by_id[self.c2]['counts'], {'added': 1, 'modified': 1, 'removed': 1, 'reappeared': 0})
        self.assertEqual(by_id[self.c2]['vendor_counts'], {'added': 0, 'modified': 1, 'removed': 0, 'reappeared': 0})
        self.assertEqual(by_id[self.c3]['counts'], {'added': 0, 'modified': 0, 'removed': 0, 'reappeared': 1})
        self.assertEqual(sum(by_id[self.c3]['vendor_counts'].values()), 0)
        self.assertEqual(set(by_id[self.c2]), {'id', 'version', 'detected_at', 'counts', 'vendor_counts'})

    def test_baseline_and_reimport_flags_on_detail(self):
        self.seed()
        base = build_changes_detail(self.c1, 'es', {})
        self.assertEqual((base['capture']['baseline'], base['capture']['reimport']), (True, False))
        self.assertEqual(base['counts']['added'], 3)
        self.assertEqual(build_changes_detail(self.c2, 'es', {})['capture']['baseline'], False)
        reimport = build_changes_detail(self.c4, 'es', {})
        self.assertEqual((reimport['capture']['baseline'], reimport['capture']['reimport']), (False, True))
        self.assertEqual(sum(reimport['counts'].values()), 0)
        self.assertEqual(build_changes_detail(self.c2, 'es', {})['vendor_counts']['modified'], 1)
        self.assertEqual(build_changes_detail(self.c1, 'es', {})['vendor_counts']['added'], 1)

    def test_list_paging_and_locale(self):
        self.seed()
        with patch('admin_portal.operations.public_changes.LIST_PAGE_SIZE', 1):
            self.assertEqual([row['id'] for row in build_changes_list('es', {})['results']], [self.c3])
            second = build_changes_list('es', {'page': '2'})
            self.assertEqual([row['id'] for row in second['results']], [self.c2])
        self.assertEqual(build_changes_list('en', {})['results'][1]['counts']['modified'], 1)

    def test_detail_shape_is_allowlisted_and_localized(self):
        self.seed()
        result = build_changes_detail(self.c2, 'es', {})
        self.assertEqual(set(result), {'schema_version', 'capture', 'counts', 'vendor_counts', 'kind', 'page', 'page_size', 'total', 'results'})
        self.assertEqual(result['capture']['version'], 'v2')
        self.assertEqual(result['total'], 3)
        self.assertEqual(result['page_size'], DETAIL_PAGE_SIZE)
        rows = {row['hash']: row for row in result['results']}
        self.assertEqual(set(rows), {'1', '2', '5'})
        self.assertEqual(rows['1'], {'hash': '1', 'kind': 'modified', 'type': ITEM, 'name': 'Arma Uno Renovada',
                                     'icon': 'https://www.bungie.net/common/destiny2_content/icons/a.jpg',
                                     'item_type': 'Hand Cannon', 'tier': 6, 'tier_name': 'Legendary'})
        self.assertEqual(rows['2']['kind'], 'removed')
        self.assertEqual(rows['2']['name'], 'Arma Dos')
        self.assertEqual(rows['5']['kind'], 'added')
        self.assertNotIn('secret', str(result))
        self.assertEqual({row['name'] for row in build_changes_detail(self.c2, 'en', {})['results']},
                         {'Gun One Renewed', 'Gun Two', 'Gun Five'})

    def test_kind_filter_total_and_paging(self):
        self.seed()
        added = build_changes_detail(self.c1, 'es', {'kind': 'added'})
        self.assertEqual((added['total'], added['kind']), (3, 'added'))
        self.assertEqual(build_changes_detail(self.c1, 'es', {'kind': 'removed'})['results'], [])
        reappeared = build_changes_detail(self.c3, 'es', {'kind': 'reappeared'})
        self.assertEqual([row['hash'] for row in reappeared['results']], ['2'])
        with patch('admin_portal.operations.public_changes.DETAIL_PAGE_SIZE', 2):
            first = build_changes_detail(self.c1, 'es', {'kind': 'added'})
            second = build_changes_detail(self.c1, 'es', {'kind': 'added', 'page': '2'})
        self.assertEqual([row['hash'] for row in first['results']], ['1', '2'])
        self.assertEqual([row['hash'] for row in second['results']], ['3'])

    def test_unknown_capture_is_404_over_http(self):
        self.seed()
        self.assertEqual(self.client.get('/api/public/changes/999999/').status_code, 404)
        response = self.client.get(f'/api/public/changes/{self.c2}/?kind=modified&lang=en')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['results'][0]['name'], 'Gun One Renewed')
        self.assertEqual(self.client.get('/api/public/changes/').json()['total'], 2)
