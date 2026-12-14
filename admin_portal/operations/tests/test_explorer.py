from django.contrib.auth import get_user_model
from django.test import TransactionTestCase

from manifest_manager.store import Store

from .helpers import reset_manifest_store, login_verified
from .test_search import import_fixture
from .test_worker import test_database_url


class ExplorerTests(TransactionTestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("owner", password="test-password", is_staff=True)
        login_verified(self.client, self.owner)
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
            store.connection.execute("TRUNCATE definition_search")
            store.connection.commit()

    def _import(self, version, tables):
        return import_fixture(version, tables)

    def test_search_locale_type_key_and_historical_name(self):
        first = self._import("v1", {
            "es": {"NewType": [(1, {"name": "Luna"})]},
            "en": {"NewType": [(1, {"name": "Moon"})]},
        })
        second = self._import("v2", {
            "es": {"NewType": [(1, {"name": "Sol"})]},
            "en": {"NewType": [(1, {"name": "Sun"})]},
        })
        historic = self.client.get("/admin/explore/", {"capture": first, "locale": "es", "q": "Luna"})
        self.assertContains(historic, "Luna")
        self.assertNotContains(historic, "Moon")
        self.assertContains(self.client.get("/admin/explore/", {"capture": second, "locale": "es", "q": "Luna"}), "Sin resultados.")
        self.assertContains(self.client.get("/admin/explore/", {"locale": "en", "type": "NewType", "q": "1"}), "Sun")
        self.assertEqual(self.client.get("/admin/explore/", {"locale": "fr"}).status_code, 404)

    def test_detail_escapes_html_and_comparison_shows_field_paths(self):
        first = self._import("v1", {"es": {"Items": [(1, {"name": "Old", "x": {"y": 1}})]}})
        second = self._import("v2", {"es": {"Items": [(1, {"name": "<script>alert(1)</script>", "x": {"y": 2}})]}})
        detail = self.client.get("/admin/definition/", {"locale": "es", "capture": second, "type": "Items", "key": "1"})
        self.assertContains(detail, "&lt;script&gt;")
        self.assertNotContains(detail, "<script>alert(1)</script>")
        self.assertContains(detail, "es")
        compare = self.client.get("/admin/compare/", {"locale": "es", "type": "Items", "key": "1", "old": first, "new": second})
        self.assertContains(compare, "/x/y")
        self.assertContains(compare, "/name")
        self.assertEqual(self.client.get("/admin/definition/", {"locale": "es", "capture": 9999, "type": "Items", "key": "1"}).status_code, 404)

    def test_changes_show_all_kinds_and_are_paginated(self):
        first = self._import("v1", {"es": {"Items": [(1, {"name": "A"}), (2, {"name": "B"})]}})
        second = self._import("v2", {"es": {"Items": [(1, {"name": "A2"}), (3, {"name": "C"})]}})
        third = self._import("v3", {"es": {"Items": [(1, {"name": "A2"}), (2, {"name": "B"})]}})
        page = self.client.get("/admin/changes/", {"capture": second, "locale": "es"})
        for kind in ("modified", "removed", "added"):
            self.assertContains(page, kind)
        self.assertContains(self.client.get("/admin/changes/", {"capture": third, "kind": "reappeared"}), "reappeared")
        self.assertEqual(self.client.get("/admin/changes/", {"capture": first, "kind": "invalid"}).status_code, 404)

    def test_anonymous_cannot_browse(self):
        self.client.logout()
        for path in ("/admin/explore/", "/admin/definition/", "/admin/compare/", "/admin/changes/"):
            self.assertEqual(self.client.get(path).status_code, 302)
