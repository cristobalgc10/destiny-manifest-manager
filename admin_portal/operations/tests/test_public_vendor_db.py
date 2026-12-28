"""Run only against Django's disposable test database."""

from datetime import date, datetime, timedelta, timezone

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from manifest_manager.store import Store

from admin_portal.operations.catalog import _database_url
from admin_portal.operations.models import LiveCycle, LiveObservation, LiveVendor, Sale
from admin_portal.operations.public_home import _vendors_with_sales
from admin_portal.operations.public_vendor import build_public_vendor
from admin_portal.operations.public_vendor_history import build_public_vendor_history

from .helpers import inventory


class PublicVendorDatabaseTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with Store(_database_url()) as store:
            store.initialize()

    def make_day(self, day, sale_count=1):
        cycle = LiveCycle.objects.create(reset_day=day)
        when = datetime.combine(day, datetime.min.time(), timezone.utc) + timedelta(hours=18)
        row = LiveObservation.objects.create(cycle=cycle, source='vendors', scope_key='public',
                                             status='published', published_at=when,
                                             manifest_capture_id=None)
        LiveVendor.objects.create(observation=row, vendor_hash='12', enabled=True, inventory_version=inventory(
            [Sale(i, i, str(100 + i), 1, []) for i in range(sale_count)]))
        return cycle

    def test_history_pages_days_and_exact_day(self):
        for i in range(21):
            cycle = self.make_day(date(2026, 9, 25) - timedelta(days=i), 0)
            LiveObservation.objects.create(cycle=cycle, source='character_vendors', scope_key='class_0',
                                           status='published', published_at=datetime(2026, 9, 25, tzinfo=timezone.utc))
        now = datetime(2026, 9, 26, tzinfo=timezone.utc)
        first = build_public_vendor_history('12', 1, now, 'es')
        second = build_public_vendor_history('12', 2, now, 'es')
        self.assertEqual((first['total'], len(first['results']), len(second['results'])), (21, 20, 1))
        self.assertEqual(first['results'][0]['reset_day'], '2026-09-25')
        self.assertEqual(build_public_vendor('12', now, 'es', date(2026, 9, 25))['sales'], [])
        self.assertIsNone(build_public_vendor('12', now, 'es', date(2026, 9, 26)))

    def test_only_enabled_vendors_that_sell_something_are_listed(self):
        cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        row = LiveObservation.objects.create(cycle=cycle, source='vendors', scope_key='public', status='published')
        sale = Sale(0, 0, '1', None, [])
        for vendor_hash, enabled, version in (('1', True, inventory([sale])), ('2', True, inventory([])),
                                              ('3', False, inventory([sale])), ('4', True, None)):
            LiveVendor.objects.create(observation=row, vendor_hash=vendor_hash, enabled=enabled,
                                      inventory_version=version)
        self.assertEqual([vendor.vendor_hash for vendor in _vendors_with_sales([row])], ['1'])

    def test_other_source_does_not_add_history_day(self):
        cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        row = LiveObservation.objects.create(cycle=cycle, source='profile', scope_key='profile',
                                             status='published', published_at=datetime(2026, 9, 25, tzinfo=timezone.utc))
        LiveVendor.objects.create(observation=row, vendor_hash='12')
        LiveObservation.objects.create(cycle=cycle, source='vendors', scope_key='public',
                                       status='published', published_at=datetime(2026, 9, 25, tzinfo=timezone.utc))
        unpublished = LiveCycle.objects.create(reset_day=date(2026, 9, 24))
        pending = LiveObservation.objects.create(cycle=unpublished, source='vendors', scope_key='public',
                                                 status='pending')
        LiveVendor.objects.create(observation=pending, vendor_hash='12')
        result = build_public_vendor_history('12', 1, datetime(2026, 9, 26, tzinfo=timezone.utc), 'es')
        self.assertEqual(result['total'], 0)

    def test_django_query_count_does_not_grow_with_sales(self):
        self.make_day(date(2026, 9, 25))
        now = datetime(2026, 9, 26, tzinfo=timezone.utc)
        with CaptureQueriesContext(connection) as small:
            build_public_vendor('12', now, 'es')
        LiveVendor.objects.filter(vendor_hash='12').update(inventory_version=inventory(
            [Sale(i, i, str(100 + i), 1, []) for i in range(100)]))
        with CaptureQueriesContext(connection) as large:
            result = build_public_vendor('12', now, 'es')
        self.assertEqual(len(result['sales']), 100)
        self.assertLessEqual(len(large), len(small) + 1)
