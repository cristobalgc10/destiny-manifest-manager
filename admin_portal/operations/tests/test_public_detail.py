import json
import os
from datetime import date, datetime, timezone
from unittest import TestCase
from unittest.mock import patch

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
import django
django.setup()

from django.test import RequestFactory
from django.urls import resolve

from admin_portal.operations.public_home import project_public_home
from admin_portal.operations.tests.test_public_discovery import label, observation, related
from types import SimpleNamespace


class DetailProjectionTests(TestCase):
    def test_detail_keeps_full_inventory_while_home_limits_it(self):
        sales = [SimpleNamespace(item_hash=str(i), quantity=1, costs=[], vendor_sale_index=i)
                 for i in range(15)]
        vendor = SimpleNamespace(vendor_hash="2190858386", enabled=True, location_index=0,
                                 sales=related(*sales))
        rows = [observation("character_vendors", "class_0", vendors=(vendor,))]
        now = datetime(2026, 9, 25, 18, tzinfo=timezone.utc)
        home = project_public_home(rows, now, "es", label)
        detail = project_public_home(rows, now, "es", label, sale_limit=None)
        self.assertEqual(len(home["vendors"][0]["sales"]), 8)
        self.assertEqual(len(detail["vendors"][0]["sales"]), 15)


class DetailEndpointTests(TestCase):
    @patch("admin_portal.operations.public_detail_view.build_public_vendor")
    def test_vendor_detail_is_public_and_cached(self, build):
        build.return_value = {"schema_version": 1, "hash": "2190858386", "sales": []}
        request = RequestFactory().get("/api/public/vendors/2190858386/?lang=es")
        route = resolve(request.path)
        response = route.func(request, **route.kwargs)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "public, max-age=60")
        self.assertEqual(json.loads(response.content)["hash"], "2190858386")

    def test_non_decimal_hash_is_rejected(self):
        request = RequestFactory().get("/api/public/vendors/abc/")
        route = resolve(request.path)
        response = route.func(request, **route.kwargs)
        self.assertEqual(response.status_code, 400)

    @patch("admin_portal.operations.public_detail_view.build_public_detail")
    def test_historical_activity_day_is_forwarded_and_validated(self, build):
        build.return_value = {"schema_version": 1, "hash": "12", "reset_day": "2026-09-24"}
        request = RequestFactory().get("/api/public/activities/12/?day=2026-09-24")
        route = resolve(request.path)
        response = route.func(request, **route.kwargs)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(build.call_args.kwargs["day"], date(2026, 9, 24))
        for path in ("/api/public/activities/12/?day=2026-9-24",
                     "/api/public/vendors/12/?day=2026-9-24"):
            request = RequestFactory().get(path)
            route = resolve(request.path)
            self.assertEqual(route.func(request, **route.kwargs).status_code, 400)

    @patch("admin_portal.operations.public_detail._project")
    @patch("admin_portal.operations.public_detail.LiveObservation")
    def test_historical_detail_reads_published_milestone_from_requested_day(self, observation_model, project):
        from admin_portal.operations.public_detail import build_public_detail
        milestone = SimpleNamespace()
        profile = SimpleNamespace()
        def lookup(**kwargs):
            query = observation_model.objects.filter.return_value
            query.order_by.return_value.first.return_value = milestone if kwargs["source"] == "milestones" else profile
            return query
        observation_model.objects.filter.side_effect = lookup
        project.return_value = {"activities": [{"hash": "12", "reset_day": "2026-09-24"}]}
        result = build_public_detail("activities", "12", datetime(2026, 9, 26, tzinfo=timezone.utc),
                                     "es", day=date(2026, 9, 24))
        self.assertEqual(result["reset_day"], "2026-09-24")
        self.assertEqual(observation_model.objects.filter.call_count, 2)
        self.assertEqual(observation_model.objects.filter.call_args.kwargs["cycle__reset_day"], date(2026, 9, 24))
        self.assertEqual(project.call_args.args[0], [milestone, profile])

    def test_historical_projection_keeps_visible_reward_from_matching_profile(self):
        milestone = SimpleNamespace(milestone_hash="12", activity_hash="55", class_type=None, data={})
        profile_activity = SimpleNamespace(milestone_hash="", activity_hash="55", class_type=0,
            data={"visibleRewards": [{"rewardItems": [{"itemQuantity": {"itemHash": 77, "quantity": 1}}]}]})
        result = project_public_home([observation("milestones", "public", activities=(milestone,)),
                                      observation("profile", "profile", activities=(profile_activity,))],
                                     datetime(2026, 9, 25, 18, tzinfo=timezone.utc), "es", label)
        self.assertEqual(result["activities"][0]["visible_rewards"][0]["item_hash"], "77")
