import json
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from django.test import RequestFactory
from django.urls import resolve

from admin_portal.operations.public_home import _manifest_label, project_public_home


UTC = timezone.utc


def related(*rows):
    return SimpleNamespace(all=lambda: rows)


def observation(source, scope, day, status="published", **values):
    return SimpleNamespace(
        source=source, scope_key=scope, cycle=SimpleNamespace(reset_day=day),
        status=status, freshness="observed_unconfirmed",
        published_at=datetime(day.year, day.month, day.day, 17, 3, tzinfo=UTC),
        manifest_capture_id=2, activities=related(), vendors=related(),
        declared_dates={}, coverage={"secret": "PRIVATE-COVERAGE"},
        last_error="PRIVATE-ERROR", **values,
    )


def label(capture_id, locale, table, key):
    return {"name": f"{table}:{key}", "name_missing": False, "icon": ""}


class PublicHomeTests(TestCase):
    def test_failed_current_source_uses_older_publication_without_private_fields(self):
        old = observation("vendors", "public", date(2026, 9, 24))
        sale = SimpleNamespace(item_hash="77", quantity=1, costs=[], data={"secret": "PRIVATE-SALE"},
                               vendor_sale_index=0)
        old.vendors = related(SimpleNamespace(vendor_hash="55", enabled=True, location_index=None,
                                              sales=related(sale)))
        current = observation("vendors", "public", date(2026, 9, 25), status="pending")
        result = project_public_home([current, old], datetime(2026, 9, 25, 18, tzinfo=UTC), "es", label)
        self.assertEqual(result["vendors"][0]["observed_at"], "2026-09-24T17:03:00+00:00")
        self.assertFalse(result["vendors"][0]["current_cycle"])
        self.assertEqual(result["vendors"][0]["manifest_capture_id"], 2)
        self.assertEqual(result["vendors"][0]["sales"][0]["item_hash"], "77")
        serialized = json.dumps(result)
        self.assertNotIn("PRIVATE-", serialized)
        self.assertNotIn("coverage", serialized)
        self.assertNotIn("last_error", serialized)

    def test_character_sales_are_grouped_with_class_variants(self):
        observations = []
        for class_number in (0, 1):
            row = observation("character_vendors", f"class_{class_number}", date(2026, 9, 25))
            sale = SimpleNamespace(item_hash="77", quantity=1, costs=[], vendor_sale_index=5, data={})
            row.vendors = related(SimpleNamespace(vendor_hash="55", enabled=True, location_index=None,
                                                  sales=related(sale)))
            observations.append(row)
        result = project_public_home(observations, datetime(2026, 9, 25, 18, tzinfo=UTC), "es", label)
        self.assertEqual(len(result["vendors"]), 1)
        self.assertEqual(len(result["vendors"][0]["sales"]), 1)
        self.assertEqual(result["vendors"][0]["sales"][0]["class_variants"], [0, 1])
        self.assertTrue(result["vendors"][0]["sales"][0]["account_observed"])

    def test_old_class_variant_is_not_mixed_into_current_inventory(self):
        rows = []
        for class_number, day in ((0, date(2026, 9, 25)), (1, date(2026, 9, 24))):
            row = observation("character_vendors", f"class_{class_number}", day)
            sale = SimpleNamespace(item_hash="77", quantity=1, costs=[], vendor_sale_index=5, data={})
            row.vendors = related(SimpleNamespace(vendor_hash="55", enabled=True, location_index=None,
                                                  sales=related(sale)))
            rows.append(row)
        result = project_public_home(rows, datetime(2026, 9, 25, 18, tzinfo=UTC), "es", label)
        sales = result["vendors"][0]["sales"]
        self.assertEqual(len(sales), 1)
        self.assertEqual([(sale["class_variants"], sale["current_cycle"], sale["observed_at"])
                          for sale in sales],
                         [([0], True, "2026-09-25T17:03:00+00:00")])

    def test_old_account_sale_does_not_join_current_public_vendor(self):
        old = observation("character_vendors", "class_1", date(2026, 9, 24))
        old.vendors = related(SimpleNamespace(vendor_hash="55", enabled=True, location_index=None,
                                              sales=related(SimpleNamespace(item_hash="11", quantity=1,
                                                                          costs=[], vendor_sale_index=0))))
        current = observation("vendors", "public", date(2026, 9, 25))
        current.vendors = related(SimpleNamespace(vendor_hash="55", enabled=True, location_index=None,
                                                  sales=related(SimpleNamespace(item_hash="22", quantity=1,
                                                                              costs=[], vendor_sale_index=1))))
        result = project_public_home([old, current], datetime(2026, 9, 25, 18, tzinfo=UTC), "es", label)
        self.assertEqual([sale["item_hash"] for sale in result["vendors"][0]["sales"]], ["22"])

    def test_public_sale_keeps_public_origin_when_character_also_observes_it(self):
        rows = []
        for source, scope in (("vendors", "public"), ("character_vendors", "class_2")):
            row = observation(source, scope, date(2026, 9, 25))
            sale = SimpleNamespace(item_hash="77", quantity=1, costs=[], vendor_sale_index=5, data={})
            row.vendors = related(SimpleNamespace(vendor_hash="55", enabled=True, location_index=None,
                                                  sales=related(sale)))
            rows.append(row)
        result = project_public_home(rows, datetime(2026, 9, 25, 18, tzinfo=UTC), "es", label)
        self.assertEqual(len(result["vendors"]), 1)
        self.assertFalse(result["vendors"][0]["sales"][0]["account_observed"])
        self.assertEqual(result["vendors"][0]["sales"][0]["class_variants"], [2])

    def test_milestone_activities_form_one_card(self):
        row = observation("milestones", "public", date(2026, 9, 25))
        row.activities = related(
            SimpleNamespace(milestone_hash="12", activity_hash="55", class_type=None),
            SimpleNamespace(milestone_hash="12", activity_hash="56", class_type=None),
        )
        result = project_public_home([row], datetime(2026, 9, 25, 18, tzinfo=UTC), "es", label)
        self.assertEqual(len(result["activities"]), 1)
        self.assertEqual(result["activities"][0]["activity_hashes"], ["55", "56"])

    def test_missing_manifest_name_keeps_hash_and_no_other_capture(self):
        class Store:
            def get(self, locale, table, key, capture_id):
                self.request = (locale, table, key, capture_id)
                return None

        store = Store()
        result = _manifest_label(store, 2, "en", "DestinyVendorDefinition", "55")
        self.assertEqual(result["name"], "55")
        self.assertTrue(result["name_missing"])
        self.assertEqual(store.request, ("en", "DestinyVendorDefinition", "55", 2))


class PublicHomeEndpointTests(TestCase):
    @patch("admin_portal.operations.public_home_view.build_public_home")
    def test_anonymous_get_returns_only_allowlisted_json_with_short_cache(self, build):
        build.return_value = {"schema_version": 1, "activities": [], "vendors": [], "sources": []}
        request = RequestFactory().get("/api/public/home/?lang=en")
        response = resolve(request.path).func(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "public, max-age=60")
        self.assertEqual(json.loads(response.content)["schema_version"], 1)
        self.assertEqual(build.call_args.kwargs["locale"], "en")

    def test_invalid_language_and_post_are_rejected(self):
        view = resolve("/api/public/home/").func
        self.assertEqual(view(RequestFactory().get("/api/public/home/?lang=fr")).status_code, 400)
        self.assertEqual(view(RequestFactory().post("/api/public/home/")).status_code, 405)
