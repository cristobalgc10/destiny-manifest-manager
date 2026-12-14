from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest import TestCase

from admin_portal.operations.public_vendor_availability import vendor_availability

DAY = date(2026, 10, 1)
VENDOR = '12'


def observation(source, scope, vendors, *, day=DAY, status='published', minute=0):
    return SimpleNamespace(
        source=source, scope_key=scope, status=status,
        cycle=SimpleNamespace(reset_day=day),
        published_at=datetime(2026, 10, 1, 17, minute, tzinfo=timezone.utc),
        vendors=SimpleNamespace(all=lambda: [SimpleNamespace(vendor_hash=h, enabled=e) for h, e in vendors]))


def classes(*states):
    rows = []
    for index, state in enumerate(states):
        if state == 'missing':
            continue
        rows.append(observation('character_vendors', f'class_{index}', [] if state is None else [(VENDOR, state)]))
    return rows


class VendorAvailabilityTests(TestCase):
    def test_enabled_for_any_class_is_available(self):
        result = vendor_availability(classes(False, True, None), VENDOR, DAY)
        self.assertEqual((result['status'], result['reason'], result['scope']),
                         ('available', 'character_vendor_enabled', 'account'))
        self.assertEqual(result['reset_day'], '2026-10-01')

    def test_absent_or_disabled_for_all_classes_is_unavailable(self):
        result = vendor_availability(classes(False, None, False), VENDOR, DAY)
        self.assertEqual(result['status'], 'unavailable')
        self.assertEqual(result['reason'], 'all_classes_absent_or_disabled')

    def test_missing_class_falls_back_to_disabled_public_vendor(self):
        rows = classes(False, 'missing', False) + [observation('vendors', 'public', [(VENDOR, False)])]
        result = vendor_availability(rows, VENDOR, DAY)
        self.assertEqual((result['status'], result['scope']), ('unavailable', 'public'))

    def test_missing_class_without_public_evidence_is_unknown(self):
        result = vendor_availability(classes('missing', False, False), VENDOR, DAY)
        self.assertEqual(result['status'], 'unknown')

    def test_ignores_other_days_and_unpublished_rows(self):
        rows = [observation('character_vendors', 'class_0', [(VENDOR, True)], day=date(2026, 9, 30)),
                observation('character_vendors', 'class_1', [(VENDOR, True)], status='failed')]
        rows += classes('missing', 'missing', False)
        self.assertEqual(vendor_availability(rows, VENDOR, DAY)['status'], 'unknown')

    def test_latest_publication_per_source_wins(self):
        rows = [observation('character_vendors', f'class_{i}', [(VENDOR, False)], minute=1) for i in range(3)]
        rows.append(observation('character_vendors', 'class_2', [(VENDOR, True)], minute=5))
        self.assertEqual(vendor_availability(rows, VENDOR, DAY)['status'], 'available')
