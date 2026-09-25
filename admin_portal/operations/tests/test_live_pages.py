import os
from datetime import date

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "testserver")

import django

django.setup()

from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, SimpleTestCase
from django.template.loader import render_to_string
from django.urls import resolve

from admin_portal.operations.live_preview import PreviewError


ROUTES = (
    "/admin/live/",
    "/admin/live/activities/",
    "/admin/live/vendors/",
    "/admin/live/history/",
)


def request_for(path, user):
    request = RequestFactory().get(path)
    request.user = user
    request.resolver_match = resolve(path)
    return request


class LivePageTests(SimpleTestCase):
    def setUp(self):
        self.live_day = patch("admin_portal.operations.views.live_day", return_value=None)
        self.live_day.start()
        self.addCleanup(self.live_day.stop)

    def test_all_routes_require_staff_and_label_the_sample(self):
        for path in ROUTES:
            view = resolve(path).func
            response = view(request_for(path, AnonymousUser()))
            self.assertEqual(response.status_code, 302)
            with self.assertRaises(PermissionDenied):
                view(request_for(path, SimpleNamespace(is_authenticated=True, is_staff=False)))
            with patch("admin_portal.operations.views.enrich_preview", side_effect=lambda data: data):
                response = view(request_for(path, SimpleNamespace(is_authenticated=True, is_staff=True)))
            self.assertEqual(response.status_code, 200)
            html = response.content.decode()
            self.assertIn("Muestra histórica", html)
            self.assertIn("2026-09-24", html)
            self.assertNotIn("actualizado ahora", html.lower())

    def test_vendor_inventory_and_unknown_location_are_visible(self):
        view = resolve("/admin/live/vendors/").func
        with patch("admin_portal.operations.views.enrich_preview", side_effect=lambda data: data):
            html = view(request_for("/admin/live/vendors/", SimpleNamespace(is_authenticated=True, is_staff=True))).content.decode()
        self.assertIn("19 artículos", html)
        self.assertIn("Ubicación actual desconocida", html)
        self.assertIn("3158812152", html)

    def test_history_escapes_raw_json_and_shows_repeated_observations(self):
        from admin_portal.operations.live_preview import load_preview

        view = resolve("/admin/live/history/").func
        preview = load_preview()
        preview["sources"]["vendors"]["raw_json"] = '<script>alert("sample")</script>'
        with patch("admin_portal.operations.views.load_preview", return_value=preview), patch(
            "admin_portal.operations.views.enrich_preview", side_effect=lambda data: data
        ):
            html = view(request_for("/admin/live/history/", SimpleNamespace(is_authenticated=True, is_staff=True))).content.decode()
        self.assertIn("JSON original", html)
        self.assertIn("SHA-256", html)
        self.assertIn("Sin cambio de contenido", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn('<script>alert("sample")</script>', html)

    def test_failed_fixture_shows_error_not_empty_live_state(self):
        view = resolve("/admin/live/").func
        with patch("admin_portal.operations.views.load_preview", side_effect=PreviewError("SHA-256 incorrecto")):
            html = view(request_for("/admin/live/", SimpleNamespace(is_authenticated=True, is_staff=True))).content.decode()
        self.assertIn("Muestra no disponible", html)
        self.assertNotIn("0 actividades", html)

    def test_overview_and_history_do_not_query_manifest(self):
        for path in ("/admin/live/", "/admin/live/history/"):
            with patch("admin_portal.operations.views.enrich_preview", side_effect=AssertionError("unneeded Manifest lookup")):
                response = resolve(path).func(request_for(path, SimpleNamespace(is_authenticated=True, is_staff=True)))
            self.assertEqual(response.status_code, 200)

    def test_live_tabs_preserve_selected_reset_day(self):
        from admin_portal.operations.live_preview import load_preview

        preview = load_preview()
        preview["sample"] = False
        preview["reset_day"] = date(2026, 9, 24)
        request = RequestFactory().get("/admin/live/?day=2026-09-24")
        request.user = SimpleNamespace(is_authenticated=True, is_staff=True)
        request.resolver_match = resolve("/admin/live/")
        html = render_to_string("operations/_live_heading.html", {
            "preview": preview, "request": request, "live_title": "Datos vivos",
            "schedule": SimpleNamespace(enabled=True),
        })
        for path in ROUTES:
            self.assertIn(f'href="{path}?day=2026-09-24"', html)

    def test_live_tabs_preserve_day_without_a_capture(self):
        request = RequestFactory().get("/admin/live/?day=2026-09-23")
        request.user = SimpleNamespace(is_authenticated=True, is_staff=True)
        request.resolver_match = resolve("/admin/live/")
        html = render_to_string("operations/_live_heading.html", {
            "request": request, "live_title": "Datos vivos", "live_missing": date(2026, 9, 23),
        })
        for path in ROUTES:
            self.assertIn(f'href="{path}?day=2026-09-23"', html)

    def test_real_capture_summary_does_not_describe_old_xur_sample(self):
        from admin_portal.operations.live_preview import load_preview

        preview = load_preview()
        preview["sample"] = False
        preview["reset_day"] = date(2026, 9, 24)
        request = request_for("/admin/live/", SimpleNamespace(is_authenticated=True, is_staff=True))
        html = render_to_string("operations/live_overview.html", {
            "preview": preview, "request": request, "live_title": "Datos vivos",
            "schedule": SimpleNamespace(enabled=True),
        })
        self.assertNotIn("Inventario público de Xûr en la muestra", html)
        self.assertIn("Ofertas observadas", html)

    def test_overview_links_preserve_selected_reset_day(self):
        from admin_portal.operations.live_preview import load_preview

        preview = load_preview()
        preview["sample"] = False
        preview["reset_day"] = date(2026, 9, 24)
        request = RequestFactory().get("/admin/live/?day=2026-09-24")
        request.user = SimpleNamespace(is_authenticated=True, is_staff=True)
        request.resolver_match = resolve("/admin/live/")
        html = render_to_string("operations/live_overview.html", {
            "preview": preview, "request": request, "live_title": "Datos vivos",
            "schedule": SimpleNamespace(enabled=True),
        })
        for path, count in (("/admin/live/activities/", 2), ("/admin/live/vendors/", 2),
                            ("/admin/live/history/", 3)):
            self.assertEqual(html.count(f'href="{path}?day=2026-09-24"'), count)


class ManifestLabelTests(SimpleTestCase):
    def test_names_come_from_matching_capture_and_missing_definitions_keep_hash(self):
        from admin_portal.operations.live_labels import enrich_preview
        from admin_portal.operations.live_preview import load_preview

        class FakeStore:
            def __init__(self):
                self.calls = []
                self.connection = SimpleNamespace(execute=lambda sql, params: SimpleNamespace(fetchone=lambda: {"available": True}))

            def get(self, locale, table, key, capture_id):
                self.calls.append((locale, table, key, capture_id))
                if table == "DestinyInventoryItemDefinition" and key == "3158812152":
                    return {"body": {"displayProperties": {"name": "Objeto de prueba", "icon": "/common/icon.png"}}}
                return None

        store = FakeStore()
        data = enrich_preview(load_preview(), store=store)
        item = data["vendors"][0]["sale_items"][0]
        self.assertEqual(item["name"], "Objeto de prueba")
        self.assertEqual(item["icon"], "https://www.bungie.net/common/icon.png")
        self.assertEqual(data["vendors"][0]["name"], data["vendors"][0]["hash"])
        self.assertTrue(data["vendors"][0]["name_missing"])
        self.assertTrue(all(call[0] == "es" and call[3] == 2 for call in store.calls))

    def test_missing_paired_capture_never_uses_older_open_definitions(self):
        from admin_portal.operations.live_labels import enrich_preview
        from admin_portal.operations.live_preview import load_preview

        class MissingCaptureStore:
            connection = SimpleNamespace(execute=lambda sql, params: SimpleNamespace(fetchone=lambda: {"available": False}))

            def get(self, *args):
                raise AssertionError("A missing capture must not resolve historical presence")

        data = enrich_preview(load_preview(), store=MissingCaptureStore())
        self.assertEqual(data["vendors"][0]["name"], data["vendors"][0]["hash"])
        self.assertTrue(data["vendors"][0]["name_missing"])
        self.assertFalse(data["vendors"][0]["sale_items"][0]["icon"])
