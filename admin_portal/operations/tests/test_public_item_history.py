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
from admin_portal.operations.public_item_history import (timeline_rows, compare_definitions,
                                                          plug_set_option_refs, build_item_history)


class ItemHistoryTests(TestCase):
    def test_first_addition_is_baseline_not_indirect_change(self):
        now = datetime(2026, 9, 23, tzinfo=timezone.utc)
        rows = [{"id": 1, "version": "v1", "detected_at": now, "published_at": now,
                 "kind": "added", "revision_id": 9, "related_count": 1058}]
        event = timeline_rows(rows)[0]
        self.assertEqual(event["kind"], "added")
        self.assertEqual(event["related_count"], 0)

    def test_capture_rows_keep_repeated_version_and_unchanged_capture(self):
        now = datetime(2026, 9, 28, tzinfo=timezone.utc)
        rows = [
            {"id": 3, "version": "v1", "detected_at": now, "published_at": now,
             "kind": None, "revision_id": 10, "related_count": 1},
            {"id": 2, "version": "v1", "detected_at": now, "published_at": now,
             "kind": "modified", "revision_id": 10},
            {"id": 1, "version": "v0", "detected_at": now, "published_at": now,
             "kind": "added", "revision_id": 9},
        ]
        events = timeline_rows(rows)
        self.assertEqual([e["capture_id"] for e in events], [3, 2, 1])
        self.assertEqual([e["kind"] for e in events], ["related_modified", "modified", "added"])
        self.assertEqual(events[0]["version"], events[1]["version"])

    def test_removed_reappeared_and_unchanged_are_distinct(self):
        now = datetime(2026, 9, 28, tzinfo=timezone.utc)
        rows = [{"id": 4, "version": "v2", "detected_at": now, "published_at": now,
                 "kind": "reappeared", "revision_id": 10},
                {"id": 3, "version": "v2", "detected_at": now, "published_at": now,
                 "kind": "removed", "revision_id": None},
                {"id": 2, "version": "v1", "detected_at": now, "published_at": now,
                 "kind": None, "revision_id": 9}]
        events = timeline_rows(rows)
        self.assertEqual([e["kind"] for e in events], ["reappeared", "removed", "unchanged"])
        self.assertEqual([e["present"] for e in events], [True, False, True])

    def test_plug_set_options_contribute_indirect_references(self):
        definition = {"reusablePlugItems": [{"plugItemHash": 11}, {"plugItemHash": 12},
                                            {"plugItemHash": 11}, {"plugItemHash": "bad"}]}
        self.assertEqual(plug_set_option_refs(definition),
                         {("DestinyInventoryItemDefinition", "11"),
                          ("DestinyInventoryItemDefinition", "12")})

    @patch("admin_portal.operations.public_db.Store")
    def test_timeline_counts_change_in_option_of_referenced_plug_set(self, store_class):
        now = datetime(2026, 9, 28, tzinfo=timezone.utc)
        rows = [{"id": 2, "version": "v1", "detected_at": now, "published_at": now,
                 "kind": None, "revision_id": 9,
                 "body": {"sockets": {"socketEntries": [{"reusablePlugSetHash": 30}]}}},
                {"id": 1, "version": "v1", "detected_at": now, "published_at": now,
                 "kind": "added", "revision_id": 9,
                 "body": {"sockets": {"socketEntries": [{"reusablePlugSetHash": 30}]}}}]
        class Cursor:
            def __init__(self, value):
                self.value = value
            def fetchone(self):
                return self.value
            def fetchall(self):
                return self.value
        class Connection:
            def execute(self, query, params):
                if "statement_timeout" in query:
                    return Cursor(None)
                if "MIN(capture_id)" in query:
                    return Cursor({"id": 1})
                if "count(*)" in query:
                    return Cursor({"n": 2})
                if "SELECT c.id, c.version" in query:
                    return Cursor(rows)
                if "WITH wanted(locale, type, key, capture_id)" in query:
                    return Cursor([{"locale": "es", "type": "DestinyPlugSetDefinition", "key": "30",
                                    "capture_id": 2, "revision_id": 5}])
                if "FROM revision r WHERE r.id=ANY" in query:
                    return Cursor([{"id": 5, "body": '{"reusablePlugItems": [{"plugItemHash": 11}]}'}])
                if "SELECT e.capture_id" in query:
                    return Cursor([{"capture_id": 2, "type": "DestinyInventoryItemDefinition", "key": "11"}])
                raise AssertionError(query)
        store_class.return_value.__enter__.return_value.connection = Connection()
        store_class.return_value.__enter__.return_value.revisions = {}
        history = build_item_history("77", "es")
        self.assertEqual(history["events"][0]["kind"], "related_modified")
        self.assertEqual(history["events"][0]["related_count"], 1)

    def test_direct_and_indirect_changes_are_separate(self):
        old = {"displayProperties": {"name": "Arma"}, "stats": {"stats": {"11": {"value": 30}}},
               "sockets": {"socketEntries": [{"singleInitialItemHash": 123}]}}
        new = {"displayProperties": {"name": "Arma"}, "stats": {"stats": {"11": {"value": 40}}},
               "sockets": {"socketEntries": [{"singleInitialItemHash": 123}]}}
        address = ("DestinyInventoryItemDefinition", "123")
        result = compare_definitions("77", 1, 2, old, new,
                                     {address: {"displayProperties": {"name": "Vieja"}}},
                                     {address: {"displayProperties": {"name": "Nueva"}}}, True)
        self.assertEqual(result["summary"]["stats"][0]["old"], 30)
        self.assertEqual(result["summary"]["stats"][0]["new"], 40)
        self.assertEqual(result["direct_changes"][0]["path"], "/stats/stats/11/value")
        self.assertEqual(result["related_changes"][0]["key"], "123")
        self.assertEqual(result["related_changes"][0]["changes"][0]["path"], "/displayProperties/name")

    def test_unresolved_reference_is_not_reported_as_confirmed_removal(self):
        body = {"displayProperties": {"name": "Arma"},
                "sockets": {"socketEntries": [{"singleInitialItemHash": 123}]}}
        address = ("DestinyInventoryItemDefinition", "123")
        result = compare_definitions("77", 1, 2, body, body,
                                     {address: {"displayProperties": {"name": "Ventaja"}}}, {}, False)
        self.assertEqual(result["direct_count"], 0)
        self.assertEqual(result["related_count"], 0)
        self.assertEqual(result["unresolved_references"][0]["capture_id"], 2)

    def test_summary_shows_socket_and_perk_values_from_each_capture(self):
        old = {"displayProperties": {"name": "Antes"}, "perks": [{"perkHash": 21}],
               "sockets": {"socketEntries": [{"singleInitialItemHash": 123}]}}
        new = {"displayProperties": {"name": "Después"}, "perks": [{"perkHash": 22}],
               "sockets": {"socketEntries": [{"singleInitialItemHash": 124}]}}
        old_related = {("DestinySandboxPerkDefinition", "21"): {"displayProperties": {"name": "Vieja ventaja"}},
                       ("DestinyInventoryItemDefinition", "123"): {"displayProperties": {"name": "Viejo plug"}}}
        new_related = {("DestinySandboxPerkDefinition", "22"): {"displayProperties": {"name": "Nueva ventaja"}},
                       ("DestinyInventoryItemDefinition", "124"): {"displayProperties": {"name": "Nuevo plug"}}}
        result = compare_definitions("77", 1, 2, old, new, old_related, new_related)
        self.assertEqual(result["summary"]["name"], {"old": "Antes", "new": "Después"})
        self.assertEqual(result["summary"]["sockets"][0]["old_initial"], "Viejo plug")
        self.assertEqual(result["summary"]["sockets"][0]["new_initial"], "Nuevo plug")
        self.assertEqual(result["summary"]["perks"], {"old": ["Vieja ventaja"], "new": ["Nueva ventaja"]})

    def test_item_presence_can_change_without_using_current_definition(self):
        new = {"displayProperties": {"name": "Regresa"}}
        result = compare_definitions("77", 1, 2, None, new, {}, {})
        self.assertFalse(result["old_present"])
        self.assertTrue(result["new_present"])
        self.assertGreater(result["direct_count"], 0)

    def test_visible_text_changes_have_visual_summary(self):
        old = {"displayProperties": {"name": "Arma", "description": "Antes"}, "flavorText": "Cita vieja"}
        new = {"displayProperties": {"name": "Arma", "description": "Después"}, "flavorText": "Cita nueva"}
        result = compare_definitions("77", 1, 2, old, new, {}, {})
        self.assertEqual(result["summary"]["description"], {"old": "Antes", "new": "Después"})
        self.assertEqual(result["summary"]["flavor_text"], {"old": "Cita vieja", "new": "Cita nueva"})

    def test_absent_item_endpoint_input_and_pair_validation(self):
        with patch("admin_portal.operations.public_item_view.build_item_history", return_value=None):
            for path, status in [
                ("/api/public/items/77/history/?page=0", 400),
                ("/api/public/items/77/history/?lang=fr", 400),
                ("/api/public/items/77/history/", 404),
                ("/api/public/items/77/compare/?old=3&new=2", 400),
                ("/api/public/items/77/compare/?old=1&new=1", 400),
            ]:
                request = RequestFactory().get(path)
                route = resolve(request.path)
                self.assertEqual(route.func(request, **route.kwargs).status_code, status)

    @patch("admin_portal.operations.public_item_view.build_item_history")
    def test_history_route_returns_paginated_public_metadata(self, build):
        build.return_value = {"schema_version": 1, "page": 2, "page_size": 20,
                              "total": 21, "events": []}
        request = RequestFactory().get("/api/public/items/77/history/?lang=en&page=2")
        route = resolve(request.path)
        response = route.func(request, **route.kwargs)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "public, max-age=60")
        build.assert_called_once_with("77", "en", 2)

    @patch("admin_portal.operations.public_item_view.compare_item_captures")
    def test_comparison_route_requests_technical_only_when_explicit(self, compare):
        compare.return_value = {"schema_version": 1, "direct_count": 0, "related_count": 0}
        for technical in ("0", "1"):
            request = RequestFactory().get(f"/api/public/items/77/compare/?old=1&new=2&technical={technical}")
            route = resolve(request.path)
            self.assertEqual(route.func(request, **route.kwargs).status_code, 200)
            compare.assert_called_with("77", "es", 1, 2, technical == "1")
        compare.return_value = None
        request = RequestFactory().get("/api/public/items/77/compare/?old=1&new=2&lang=en")
        route = resolve(request.path)
        self.assertEqual(route.func(request, **route.kwargs).status_code, 404)
