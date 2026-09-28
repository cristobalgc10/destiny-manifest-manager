import os
from datetime import date
from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import patch

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
import django
django.setup()

from admin_portal.operations.public_item_sources import (
    project_item_sources, direct_reward_item, visible_reward_item, latest_vendor_sales, item_sources,
    activity_reward_is_public, vendor_offer_url,
)


class PublicItemSourceTests(TestCase):
    @patch("admin_portal.operations.public_item_sources._activity_candidates", return_value=[])
    @patch("admin_portal.operations.public_item_sources._catalog_candidates", return_value=[])
    @patch("admin_portal.operations.public_item_sources._sale_candidates", return_value=[])
    def test_item_sources_uses_collectible_hint_without_claiming_current_sale(self, *_):
        result = item_sources(object(), "77", "es", 2, datetime(2026, 9, 28, 19, tzinfo=timezone.utc),
                              "Fuente: Pase")
        self.assertEqual(result, [{"type": "collectible_hint", "certainty": "hint", "text": "Fuente: Pase"}])

    def test_latest_vendor_sales_keeps_both_indices_on_latest_day(self):
        sales = [
            {"vendor_hash": "7", "scope": "public", "reset_day": "2026-09-28", "index": 1},
            {"vendor_hash": "7", "scope": "public", "reset_day": "2026-09-28", "index": 2},
            {"vendor_hash": "7", "scope": "public", "reset_day": "2026-09-27", "index": 3},
            {"vendor_hash": "7", "scope": "account", "reset_day": "2026-09-27", "index": 4},
        ]
        self.assertEqual([row["index"] for row in latest_vendor_sales(sales)], [1, 2, 4])

    def test_latest_vendor_sales_keeps_each_class_even_on_different_days(self):
        sales = [{"vendor_hash": "7", "scope": "account", "class_variants": [0],
                  "reset_day": "2026-09-28", "index": 1},
                 {"vendor_hash": "7", "scope": "account", "class_variants": [1],
                  "reset_day": "2026-09-27", "index": 2}]
        self.assertEqual([row["index"] for row in latest_vendor_sales(sales)], [1, 2])

    def test_direct_reward_matches_exact_hash_only(self):
        rewards = {"0": {"rewardItems": [{"itemHash": 900, "quantity": 1}]}}
        self.assertTrue(direct_reward_item(rewards, "900"))
        self.assertFalse(direct_reward_item(rewards, "901"))
        self.assertFalse(direct_reward_item({"description": "900"}, "900"))

    def test_visible_reward_requires_positive_quantity(self):
        data = {"visibleRewards": [{"rewardItems": [
            {"itemQuantity": {"itemHash": 900, "quantity": 0}},
            {"itemQuantity": {"itemHash": 901, "quantity": 1}}]}]}
        self.assertFalse(visible_reward_item(data, "900"))
        self.assertTrue(visible_reward_item(data, "901"))
        self.assertFalse(activity_reward_is_public({**data, "isVisible": False}, "8", {"8"}, "901"))
        self.assertFalse(activity_reward_is_public(data, "8", {"9"}, "901"))
        self.assertTrue(activity_reward_is_public(data, "8", {"8"}, "901"))

    def test_historical_vendor_offer_link_preserves_observed_day(self):
        self.assertEqual(vendor_offer_url("7", date(2026, 9, 27)), "/vendors/7?day=2026-09-27")

    def test_sales_keep_cost_index_class_and_old_cycle_distinct(self):
        sales = [
            {"vendor_hash": "7", "vendor_name": "Xûr", "index": 1, "vendor_item_index": 5,
             "quantity": 1, "costs": [{"item_hash": "610", "name": "Moneda", "quantity": 23}],
             "class_variants": [0], "scope": "account", "reset_day": "2026-09-28",
             "observed_at": "2026-09-28T17:01:00+00:00", "manifest_capture_id": 2},
            {"vendor_hash": "7", "vendor_name": "Xûr", "index": 2, "vendor_item_index": 5,
             "quantity": 1, "costs": [{"item_hash": "610", "name": "Moneda", "quantity": 29}],
             "class_variants": [1], "scope": "public", "reset_day": "2026-09-27",
             "observed_at": "2026-09-27T17:01:00+00:00", "manifest_capture_id": 2},
        ]
        result = project_item_sources(sales, [], [], "", date(2026, 9, 28))
        self.assertEqual(len(result), 2)
        self.assertEqual([r["index"] for r in result], [1, 2])
        self.assertEqual([r["costs"][0]["quantity"] for r in result], [23, 29])
        self.assertEqual([r["current_cycle"] for r in result], [True, False])
        self.assertEqual(result[0]["class_variants"], [0])
        self.assertEqual(result[0]["source_scope"], "account")

    def test_catalog_and_activity_reward_remain_possible(self):
        result = project_item_sources([], [{"vendor_hash": "7", "name": "Xûr", "url": ""}],
                                      [{"type": "manifest_activity_reward", "activity_hash": "8", "name": "Asalto", "url": ""}],
                                      "Fuente: Episodio Ecos", date(2026, 9, 28))
        self.assertEqual([r["type"] for r in result],
                         ["manifest_vendor_catalog", "manifest_activity_reward", "collectible_hint"])
        self.assertTrue(all(r["certainty"] != "observed" for r in result))
        self.assertEqual(result[0]["url"], "")

    def test_visible_reward_keeps_class_and_observation_date(self):
        reward = {"type": "observed_activity_reward", "activity_hash": "8", "name": "Asalto",
                  "class_variants": [2], "observed_at": "2026-09-28T17:01:00+00:00",
                  "reset_day": "2026-09-28", "manifest_capture_id": 2, "url": "/activities/8"}
        result = project_item_sources([], [], [reward], "", date(2026, 9, 28))
        self.assertEqual(result[0]["certainty"], "observed_for_class")
        self.assertEqual(result[0]["class_variants"], [2])
        self.assertEqual(result[0]["url"], "/activities/8")
