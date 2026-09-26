import json
import os
from datetime import datetime, timezone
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
    @patch("admin_portal.operations.public_detail_view.build_public_detail")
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
