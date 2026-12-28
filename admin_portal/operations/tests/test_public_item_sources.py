import os
from datetime import date, datetime, time, timezone
from unittest import TestCase
from unittest.mock import patch

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
import django
django.setup()

from django.test import TransactionTestCase
from admin_portal.operations.models import LiveCycle, LiveObservation, LiveVendor, Sale
from admin_portal.operations.public_db import public_store
from admin_portal.operations.public_item_sources import (
    project_item_sources, visible_reward_item, item_sources, vendor_offer_url,
)
from manifest_manager.store import Store

from .helpers import inventory
from .test_worker import test_database_url


class ObservedSaleTests(TransactionTestCase):
    """Which offers count, and in which order, is decided by the database."""

    now = datetime(2026, 9, 28, 19, tzinfo=timezone.utc)

    def setUp(self):
        with Store(test_database_url()) as store:
            store.initialize()

    def observe(self, day, scope, vendor_hash, items, **vendor):
        cycle, _ = LiveCycle.objects.get_or_create(reset_day=day)
        row, _ = LiveObservation.objects.get_or_create(
            cycle=cycle, scope_key=scope, source="vendors" if scope == "public" else "character_vendors",
            defaults={"status": "published", "published_at": datetime.combine(day, time(17, 5), timezone.utc)})
        LiveVendor.objects.create(observation=row, vendor_hash=vendor_hash, **{"enabled": True} | vendor,
                                  inventory_version=inventory([Sale(index + 5, index, str(item), 1, [])
                                                               for index, item in items]))

    def offers(self):
        with public_store() as store:
            return [(row["reset_day"][-2:], row["vendor_hash"], row["index"], row["class_variants"] or row["source_scope"])
                    for row in item_sources(store, "77", "es", 2, self.now)]

    def test_latest_day_of_each_vendor_and_class_in_a_fixed_order(self):
        today, yesterday = date(2026, 9, 28), date(2026, 9, 27)
        # Inserted backwards: the order of the answer must not depend on the order of the rows.
        self.observe(today, "class_1", "7", [(1, 77)])
        self.observe(today, "public", "7", [(4, 77), (3, 5), (1, 77)])
        self.observe(yesterday, "class_2", "7", [(0, 77)])
        self.observe(yesterday, "public", "7", [(2, 77)])
        self.observe(today, "class_2", "7", [(0, 5)])
        self.observe(today, "class_0", "7", [(1, 77)])
        self.observe(today, "public", "12", [(9, 77)])
        self.assertEqual(self.offers(), [("28", "12", 9, "public"), ("28", "7", 1, "public"), ("28", "7", 1, [0]),
                                         ("28", "7", 1, [1]), ("28", "7", 4, "public"), ("27", "7", 0, [2])])

    def test_only_exact_hashes_of_enabled_vendors_in_the_last_thirty_days(self):
        self.observe(date(2026, 9, 28), "public", "7", [(0, 770), (1, 177)])
        self.observe(date(2026, 9, 28), "public", "8", [(0, 77)], enabled=False)
        self.observe(date(2026, 8, 28), "public", "9", [(0, 77)])
        self.assertEqual(self.offers(), [])
        self.observe(date(2026, 8, 29), "public", "9", [(0, 77)])
        self.assertEqual(self.offers(), [("29", "9", 0, "public")])


class PublicItemSourceTests(TestCase):
    @patch("admin_portal.operations.public_item_sources._manifest_mentions", return_value=([], []))
    @patch("admin_portal.operations.public_item_sources._observed_rewards", return_value=[])
    @patch("admin_portal.operations.public_item_sources._observed_sales", return_value=[])
    def test_item_sources_uses_collectible_hint_without_claiming_current_sale(self, *_):
        result = item_sources(object(), "77", "es", 2, datetime(2026, 9, 28, 19, tzinfo=timezone.utc),
                              "Fuente: Pase")
        self.assertEqual(result, [{"type": "collectible_hint", "certainty": "hint", "text": "Fuente: Pase"}])

    def test_visible_reward_requires_positive_quantity(self):
        data = {"visibleRewards": [{"rewardItems": [
            {"itemQuantity": {"itemHash": 900, "quantity": 0}},
            {"itemQuantity": {"itemHash": 901, "quantity": 1}}]}]}
        self.assertFalse(visible_reward_item(data, "900"))
        self.assertTrue(visible_reward_item(data, "901"))
        self.assertFalse(visible_reward_item({**data, "isVisible": False}, "901"))
        self.assertFalse(visible_reward_item(None, "901"))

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
