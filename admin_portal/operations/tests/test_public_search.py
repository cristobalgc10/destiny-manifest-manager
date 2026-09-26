import json
import os
from unittest import TestCase
from unittest.mock import patch

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
import django
django.setup()

from django.test import RequestFactory
from django.urls import resolve

from admin_portal.operations.public_search import validate_search


class PublicSearchTests(TestCase):
    def test_query_validation_keeps_wildcards_literal(self):
        self.assertEqual(validate_search("es", "  Xûr_ ", "vendor"), ("Xûr_", "vendor"))
        for query in ("", "a", "x" * 121):
            with self.assertRaises(ValueError):
                validate_search("es", query, "")
        with self.assertRaises(ValueError):
            validate_search("de", "Espina", "")

    @patch("admin_portal.operations.public_search_view.search_public_definitions")
    def test_public_endpoint_returns_allowlisted_results_and_cache(self, search):
        search.return_value = {"schema_version": 1, "capture_id": 2, "results": [
            {"kind": "item", "hash": "77", "name": "Espina", "icon": "", "url": "/items/77"}]}
        request = RequestFactory().get("/api/public/search/?q=Espina&lang=es")
        route = resolve(request.path)
        response = route.func(request, **route.kwargs)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "public, max-age=60")
        self.assertEqual(json.loads(response.content)["results"][0]["url"], "/items/77")

    def test_one_character_query_returns_400(self):
        request = RequestFactory().get("/api/public/search/?q=x")
        route = resolve(request.path)
        self.assertEqual(route.func(request, **route.kwargs).status_code, 400)
