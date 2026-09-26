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
from admin_portal.operations.public_item import project_item_definition


class PublicItemTests(TestCase):
    def test_generic_item_exposes_only_named_definition_fields(self):
        definition = {"body": {"displayProperties": {"name": "Espina", "description": "Arma", "icon": "/common/a.png"},
                               "screenshot": "/img/a.jpg", "itemTypeDisplayName": "Cañón de mano",
                               "secret": "PRIVATE"}}
        result = project_item_definition("77", 2, definition)
        self.assertEqual(result["name"], "Espina")
        self.assertEqual(result["image"], "https://www.bungie.net/img/a.jpg")
        self.assertNotIn("PRIVATE", json.dumps(result))

    @patch("admin_portal.operations.public_item_view.build_public_item")
    def test_item_endpoint_returns_generic_page(self, build):
        build.return_value = {"schema_version": 1, "hash": "77", "name": "Espina", "offers": []}
        request = RequestFactory().get("/api/public/items/77/?lang=es")
        route = resolve(request.path)
        response = route.func(request, **route.kwargs)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "public, max-age=60")
        self.assertEqual(json.loads(response.content)["offers"], [])
