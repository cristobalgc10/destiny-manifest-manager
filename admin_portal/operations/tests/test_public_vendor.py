import os
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest import TestCase

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'admin_portal.settings')
os.environ.setdefault('DJANGO_SECRET_KEY', 'test-only-secret')
os.environ.setdefault('DATABASE_URL', 'postgresql://test:test@localhost/test')
import django
django.setup()

from admin_portal.operations.public_vendor import project_vendor_snapshot


def related(*items):
    return SimpleNamespace(all=lambda: items)


def row(capture, source='character_vendors', scope='class_0', item='44', price=None):
    sale = SimpleNamespace(vendor_sale_index=3, vendor_item_index=7, item_hash=item,
                           quantity=None, costs=[{'itemHash': 9, 'quantity': price},
                                                 {'itemHash': 10, 'quantity': 2}], data={'accountId': 'secret-token'})
    vendor = SimpleNamespace(vendor_hash='12', enabled=False, location_index=None,
                             next_refresh_at=None, sales=related(sale))
    return SimpleNamespace(source=source, scope_key=scope, status='published', freshness='confirmed',
                           cycle=SimpleNamespace(reset_day=date(2026, 9, 25)),
                           published_at=datetime(2026, 9, 25, 17, tzinfo=timezone.utc),
                           manifest_capture_id=capture, vendors=related(vendor))


def definition(capture, locale, table, key):
    if table == 'DestinyVendorDefinition':
        return {'body': {'displayProperties': {'name': 'Vendor', 'description': 'Known description'},
                         'factionHash': 77,
                         'itemList': [{'itemHash': 99, 'vendorItemIndex': 0},
                                      {'itemHash': 44, 'vendorItemIndex': 7, 'displayCategoryIndex': 2}],
                         'displayCategories': [{'displayProperties': {'name': 'First'}},
                                               {}, {'displayProperties': {'name': f'Category {capture}'}}]}}
    if table == 'DestinyFactionDefinition':
        return {'body': {'displayProperties': {'name': f'Faction {capture}',
                                              'description': 'Recorded faction text',
                                              'icon': '/common/faction.png'}}}
    if table == 'DestinyInventoryItemDefinition':
        return {'body': {'displayProperties': {'name': f'Item {key}'}, 'itemType': 2,
                         'itemTypeDisplayName': 'Armor', 'classType': 1,
                         'inventory': {'tierType': 6, 'tierTypeName': 'Exotic'}}}
    return None


class VendorProjectionTests(TestCase):
    def test_item_class_and_manifest_versions_and_private_fields(self):
        result = project_vendor_snapshot([row(1), row(2, scope='class_1')], '12',
                                         datetime(2026, 9, 25, 18, tzinfo=timezone.utc), 'es', definition)
        self.assertEqual(len(result['sales']), 2)
        self.assertEqual({sale['category']['name'] for sale in result['sales']}, {'Category 1', 'Category 2'})
        self.assertEqual(result['sales'][0]['item_class_type'], 1)
        self.assertEqual(result['faction']['name'], 'Faction 1')
        self.assertEqual(result['faction']['description'], 'Recorded faction text')
        self.assertEqual(result['sales'][0]['origins'][0]['class_type'], 0)
        self.assertIsNone(result['sales'][0]['costs'][0]['quantity'])
        self.assertEqual(len(result['sales'][0]['costs']), 2)
        self.assertNotIn('secret-token', str(result))

    def test_disabled_vendor_without_sales_is_a_snapshot(self):
        observed = row(1)
        observed.vendors = related(SimpleNamespace(vendor_hash='12', enabled=False, location_index=None,
                                                   next_refresh_at=None, sales=related()))
        result = project_vendor_snapshot([observed], '12', datetime(2026, 9, 25, tzinfo=timezone.utc),
                                         'es', definition)
        self.assertEqual(result['sales'], [])
        self.assertFalse(result['enabled'])

    def test_published_source_without_vendor_is_not_a_snapshot(self):
        observed = row(1)
        observed.vendors = related()
        self.assertIsNone(project_vendor_snapshot([observed], '12',
                          datetime(2026, 9, 25, tzinfo=timezone.utc), 'es', definition))

    def test_current_cycle_uses_reset_hour(self):
        observed = row(1)
        observed.cycle.reset_day = date(2026, 9, 25)
        result = project_vendor_snapshot([observed], '12', datetime(2026, 9, 26, 16, tzinfo=timezone.utc),
                                         'es', definition)
        self.assertTrue(result['current_cycle'])
