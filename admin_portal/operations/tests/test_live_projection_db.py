import json
from datetime import date

from django.test import TestCase

from admin_portal.operations.live_projection import project_source, publish_projection
from admin_portal.operations.models import LiveCycle, LiveInventoryVersion, LiveObservation, LiveSale, LiveVendor


class ProjectionPersistenceTests(TestCase):
    def test_sentinel_vendor_date_does_not_enter_rendered_history(self):
        original = json.dumps({"ErrorCode": 1, "Response": {
            "vendors": {"data": {"42": {"nextRefreshDate": "0001-01-01T00:00:00Z"}}},
            "sales": {"data": {}},
        }}).encode()
        cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        observation = LiveObservation.objects.create(cycle=cycle, source="vendors", scope_key="public")
        publish_projection(observation, project_source("vendors", original, 2, "public", cycle.reset_day))
        self.assertIsNone(LiveVendor.objects.get().next_refresh_at)

    def test_sale_detail_change_creates_new_inventory_version(self):
        for day, roll in ((date(2026, 9, 25), 1), (date(2026, 9, 26), 2)):
            original = json.dumps({"ErrorCode": 1, "Response": {
                "vendors": {"data": {"42": {"enabled": True}}},
                "sales": {"data": {"42": {"saleItems": {
                    "3": {"vendorItemIndex": 3, "itemHash": 7, "quantity": 1, "costs": [], "roll": roll},
                }}}},
            }}).encode()
            cycle = LiveCycle.objects.create(reset_day=day)
            observation = LiveObservation.objects.create(cycle=cycle, source="vendors", scope_key="public")
            publish_projection(observation, project_source("vendors", original, 2, "public", day))
        self.assertEqual(LiveInventoryVersion.objects.count(), 2)

    def test_two_sales_same_item_and_two_days_reuse_inventory_version(self):
        original = json.dumps({"ErrorCode": 1, "Response": {
            "vendors": {"data": {"42": {"vendorHash": 42, "enabled": True}}},
            "sales": {"data": {"42": {"saleItems": {
                "3": {"vendorItemIndex": 3, "itemHash": 7, "quantity": 1, "costs": []},
                "7": {"vendorItemIndex": 7, "itemHash": 7, "quantity": 2, "costs": []},
            }}}},
        }}).encode()
        for day in (date(2026, 9, 25), date(2026, 9, 26)):
            cycle = LiveCycle.objects.create(reset_day=day)
            observation = LiveObservation.objects.create(cycle=cycle, source="vendors", scope_key="public")
            publish_projection(observation, project_source("vendors", original, 2, "public", day))
        self.assertEqual(LiveSale.objects.count(), 4)
        self.assertEqual(LiveInventoryVersion.objects.count(), 1)

    def test_offers_are_read_in_shop_order_whatever_the_order_of_the_answer(self):
        original = json.dumps({"ErrorCode": 1, "Response": {
            "vendors": {"data": {"42": {"enabled": True}, "43": {"enabled": True}}},
            "sales": {"data": {"42": {"saleItems": {
                str(index): {"vendorItemIndex": index, "itemHash": 100 + index, "quantity": 1, "costs": []}
                for index in (7, 10, 3)}}}},
        }}).encode()
        cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        observation = LiveObservation.objects.create(cycle=cycle, source="vendors", scope_key="public")
        publish_projection(observation, project_source("vendors", original, 2, "public", cycle.reset_day))
        self.assertEqual([sale.item_hash for sale in LiveVendor.objects.get(vendor_hash="42").sales.all()],
                         ["103", "107", "110"])
        self.assertEqual(LiveVendor.objects.get(vendor_hash="43").sales.all(), ())

    def test_inventory_digest_is_stable_across_releases(self):
        original = json.dumps({"ErrorCode": 1, "Response": {
            "vendors": {"data": {"1": {"enabled": True}}},
            "sales": {"data": {"1": {"saleItems": {"0": {"itemHash": 5, "vendorItemIndex": 0, "quantity": 1}}}}},
        }}).encode()
        cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        observation = LiveObservation.objects.create(cycle=cycle, source="vendors", scope_key="public")
        publish_projection(observation, project_source("vendors", original, 2, "public", cycle.reset_day))
        self.assertEqual(LiveInventoryVersion.objects.get().digest, "3e6e10c82c068850d4db7b1c60a7f08d9cebcf6a87d150d6059772e0ef8201ab")
