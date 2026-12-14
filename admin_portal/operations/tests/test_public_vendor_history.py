import os
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'admin_portal.settings')
os.environ.setdefault('DJANGO_SECRET_KEY', 'test-only-secret')
os.environ.setdefault('DATABASE_URL', 'postgresql://test:test@localhost/test')
import django
django.setup()

from django.test import RequestFactory
from django.urls import resolve
from admin_portal.operations.public_vendor_history import build_public_vendor_history


class VendorHistoryTests(TestCase):
    @patch('admin_portal.operations.public_vendor_history.project_vendor_snapshot')
    @patch('admin_portal.operations.public_vendor_history.vendor_history_days')
    @patch('admin_portal.operations.public_vendor_history.LiveObservation')
    @patch('admin_portal.operations.public_vendor_history.Store')
    def test_history_pages_days_not_sources(self, store, rows, days, project):
        values = [date(2026, 9, 25) - timedelta(days=i) for i in range(21)]
        days.return_value = (21, values[:20])
        project.side_effect = lambda records, vendor_hash, now, locale, get_definition, requested_day: {
            'reset_day': requested_day.isoformat(), 'observed_at': '2026-09-25T17:00:00+00:00',
            'sale_count': 0, 'enabled': False, 'location': '', 'location_scope': '',
            'coverage': [], 'sales': [], 'hash': vendor_hash,
            'availability': {'status': 'unknown', 'reason': 'incomplete_character_sources',
                             'scope': 'account', 'reset_day': requested_day.isoformat()}}
        result = build_public_vendor_history('12', 1, datetime.now(timezone.utc), 'es')
        self.assertEqual(result['total'], 21)
        self.assertEqual(len(result['results']), 20)
        self.assertEqual(result['results'][0]['reset_day'], '2026-09-25')
        self.assertEqual(result['results'][0]['availability']['status'], 'unknown')

    @patch('admin_portal.operations.public_detail_view.build_public_vendor')
    def test_missing_day_returns_404_without_fallback(self, build):
        build.return_value = None
        request = RequestFactory().get('/api/public/vendors/12/?day=2026-09-24')
        route = resolve(request.path)
        self.assertEqual(route.func(request, **route.kwargs).status_code, 404)
        self.assertEqual(build.call_args.kwargs['day'], date(2026, 9, 24))

    def test_invalid_day_and_hash(self):
        for path in ('/api/public/vendors/12/?day=2026-9-24',
                     '/api/public/vendors/12/?day=2026-02-30',
                     '/api/public/vendors/4294967296/',
                     '/api/public/vendors/12/history/?page=10001'):
            request = RequestFactory().get(path)
            route = resolve(request.path)
            self.assertEqual(route.func(request, **route.kwargs).status_code, 400)
