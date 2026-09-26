import os
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest import TestCase

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")

import django
django.setup()

from admin_portal.operations.public_home import project_public_home, safe_media
from admin_portal.operations.public_home import _manifest_label


def related(*rows):
    return SimpleNamespace(all=lambda: rows)


def observation(source, scope, activities=(), vendors=()):
    return SimpleNamespace(
        source=source, scope_key=scope, status="published", freshness="confirmed",
        cycle=SimpleNamespace(reset_day=date(2026, 9, 25)),
        published_at=datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc),
        manifest_capture_id=2, declared_dates={}, activities=related(*activities),
        vendors=related(*vendors),
    )


def label(capture_id, locale, table, key):
    return {"name": f"{table}:{key}", "name_missing": False,
            "icon": "https://www.bungie.net/common/icon.png",
            "image": "https://www.bungie.net/img/scene.jpg"}


class PublicDiscoveryTests(TestCase):
    def test_media_paths_are_restricted_to_bungie_assets(self):
        self.assertEqual(safe_media("/img/a.jpg"), "https://www.bungie.net/img/a.jpg")
        self.assertEqual(safe_media("/common/a.png"), "https://www.bungie.net/common/a.png")
        for path in ("//other.test/a", "https://other.test/a", "/admin/a", "/img/../admin/a", ""):
            self.assertEqual(safe_media(path), "")

    def test_home_v2_limits_sales_but_reports_full_count(self):
        sales = [SimpleNamespace(item_hash=str(i), quantity=1, costs=[], vendor_sale_index=i)
                 for i in range(15)]
        vendor = SimpleNamespace(vendor_hash="2190858386", enabled=True, location_index=0,
                                 sales=related(*sales))
        rows = [observation("character_vendors", "class_0", vendors=(vendor,))]
        result = project_public_home(rows, datetime(2026, 9, 25, 18, tzinfo=timezone.utc), "es", label)
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["vendors"][0]["sale_count"], 15)
        self.assertEqual(len(result["vendors"][0]["sales"]), 8)
        self.assertEqual(result["vendors"][0]["image"], "https://www.bungie.net/img/scene.jpg")
        self.assertNotIn("vendor_sale_index", result["vendors"][0])

    def test_home_keeps_observation_source_on_activity(self):
        activity = SimpleNamespace(milestone_hash="12", activity_hash="55", class_type=None, data={})
        row = observation("milestones", "public", activities=(activity,))
        result = project_public_home([row], datetime(2026, 9, 25, 18, tzinfo=timezone.utc), "es", label)
        self.assertEqual(result["activities"][0]["source"], "milestones")
        self.assertEqual(result["activities"][0]["manifest_capture_id"], 2)
        self.assertEqual(result["activities"][0]["image"], "https://www.bungie.net/img/scene.jpg")

    def test_vendor_location_uses_observed_index(self):
        def vendor_label(capture_id, locale, table, key):
            result = label(capture_id, locale, table, key)
            if table == "DestinyVendorDefinition":
                result["location_options"] = [
                    {"destination_hash": "1", "background": "https://www.bungie.net/img/old.jpg"},
                    {"destination_hash": "2", "background": "https://www.bungie.net/img/current.jpg"},
                ]
            return result

        vendor = SimpleNamespace(vendor_hash="2190858386", enabled=True, location_index=1,
                                 sales=related(SimpleNamespace(item_hash="44", quantity=1, costs=[], vendor_sale_index=0)))
        result = project_public_home([observation("vendors", "public", vendors=(vendor,))],
                                     datetime(2026, 9, 25, 18, tzinfo=timezone.utc), "es", vendor_label)
        self.assertEqual(result["vendors"][0]["background"], "https://www.bungie.net/img/current.jpg")
        self.assertEqual(result["vendors"][0]["location"], "DestinyDestinationDefinition:2")
        self.assertNotIn("location_options", result["vendors"][0])

    def test_activity_mode_uses_bungie_mode_not_name_guess(self):
        class Store:
            def get(self, locale, table, key, capture_id):
                return {"body": {"displayProperties": {"name": "Actividad"},
                                 "activityModeTypes": [4, 7]}}
        self.assertEqual(_manifest_label(Store(), 2, "es", "DestinyActivityDefinition", "55")["mode"], "pve")

    def test_public_vendor_inherits_current_account_location_when_public_index_missing(self):
        def with_place(capture_id, locale, table, key):
            result = label(capture_id, locale, table, key)
            if table == "DestinyVendorDefinition":
                result["location_options"] = [{"destination_hash": "2", "background": "https://www.bungie.net/img/xur.jpg"}]
            return result
        sale = SimpleNamespace(item_hash="44", quantity=1, costs=[], vendor_sale_index=0)
        public = observation("vendors", "public", vendors=(SimpleNamespace(
            vendor_hash="2190858386", enabled=True, location_index=None, sales=related(sale)),))
        account = observation("character_vendors", "class_0", vendors=(SimpleNamespace(
            vendor_hash="2190858386", enabled=True, location_index=0, sales=related(sale)),))
        result = project_public_home([public, account], datetime(2026, 9, 25, 18, tzinfo=timezone.utc), "es", with_place)
        vendor = result["vendors"][0]
        self.assertEqual(vendor["scope"], "public")
        self.assertEqual(vendor["location"], "DestinyDestinationDefinition:2")
        self.assertEqual(vendor["location_scope"], "account")
