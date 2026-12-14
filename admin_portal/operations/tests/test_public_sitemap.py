from unittest import TestCase as UnitTestCase
from unittest.mock import patch

from django.test import SimpleTestCase, TransactionTestCase

from manifest_manager.store import Store

from admin_portal.operations.public_sitemap import PAGE_SIZE, build_sitemap, validate_sitemap

from .helpers import reset_manifest_store
from .test_public_item_catalog import armor, weapon
from .test_search import import_fixture
from .test_worker import test_database_url


class SitemapValidationTests(UnitTestCase):
    def test_sections_and_pages(self):
        self.assertEqual(validate_sitemap('items', {}), 1)
        self.assertEqual(validate_sitemap('changes', {'page': '1000'}), 1000)
        for section in ('Items', 'users', '', 'items/../x'):
            with self.assertRaises(ValueError, msg=section):
                validate_sitemap(section, {})
        for page in ('0', '1001', 'x', '', '-1', '١'):
            with self.assertRaises(ValueError, msg=page):
                validate_sitemap('items', {'page': page})


class SitemapViewTests(SimpleTestCase):
    def test_invalid_input_is_400_without_database(self):
        with patch('admin_portal.operations.public_db.Store') as store:
            for url in ('/api/public/sitemap/nope/', '/api/public/sitemap/items/?page=0', '/api/public/sitemap/items/?page=x'):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 400, url)
            store.assert_not_called()

    @patch('admin_portal.operations.public_sitemap_view.build_sitemap')
    def test_cache_header_is_one_hour(self, build):
        build.return_value = {'results': []}
        response = self.client.get('/api/public/sitemap/vendors/')
        self.assertEqual(response['Cache-Control'], 'public, max-age=3600')
        self.assertEqual(self.client.post('/api/public/sitemap/vendors/').status_code, 405)


class SitemapDatabaseTests(TransactionTestCase):
    def setUp(self):
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
            store.connection.execute('TRUNCATE public_item_catalog')
            store.connection.commit()

    def test_empty_store(self):
        for section in ('items', 'changes', 'vendors', 'activities'):
            result = build_sitemap(section, {})
            self.assertEqual((result['total'], result['results']), (0, []), section)

    def test_items_list_hashes_and_lastmod_only(self):
        import_fixture('v1', {'es': {'DestinyInventoryItemDefinition': [
            (20, weapon('Arma')), (3, armor('Casco')), (100, {'displayProperties': {'name': 'Otro'}})]}})
        result = build_sitemap('items', {})
        self.assertEqual(set(result), {'schema_version', 'section', 'page', 'page_size', 'total', 'results'})
        self.assertEqual(result['page_size'], PAGE_SIZE)
        self.assertEqual([row['hash'] for row in result['results']], ['3', '20'])
        self.assertEqual(result['total'], 2)
        self.assertEqual(set(result['results'][0]), {'hash', 'lastmod'})
        self.assertRegex(result['results'][0]['lastmod'], r'^\d{4}-\d{2}-\d{2}$')
        self.assertEqual(build_sitemap('items', {'page': '2'})['results'], [])

    def test_changes_section_excludes_baseline_and_reimports(self):
        first = import_fixture('v1', {'es': {'DestinyInventoryItemDefinition': [(1, weapon('A'))]}})
        second = import_fixture('v2', {'es': {'DestinyInventoryItemDefinition': [(1, weapon('B'))]}})
        import_fixture('v2', {'es': {'DestinyInventoryItemDefinition': [(1, weapon('B'))]}})
        third = import_fixture('v3', {'es': {'DestinyInventoryItemDefinition': [(1, weapon('C'))]}})
        result = build_sitemap('changes', {})
        self.assertEqual([row['hash'] for row in result['results']], [str(third), str(second)])
        self.assertEqual(result['total'], 2)
        self.assertNotIn(str(first), [row['hash'] for row in result['results']])
