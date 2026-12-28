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
from admin_portal.operations.public_definitions import Definitions
from admin_portal.operations.public_item import project_item_definition, build_public_item, load_related, read_raw_item


class PublicItemTests(TestCase):
    def test_related_definitions_are_loaded_in_two_batches(self):
        def present(kind, key, revision_id):
            return {"locale": "es", "type": kind, "key": key, "capture_id": 2, "revision_id": revision_id}

        # Each batch asks which revisions are present and then reads the bodies that it has not read before.
        answers = [[present("DestinyPlugSetDefinition", "30", 1)], [{"id": 1, "body": '{"reusablePlugItems": [{"plugItemHash": 101}]}'}],
                   [present("DestinyInventoryItemDefinition", "101", 2)],
                   [{"id": 2, "body": '{"displayProperties": {"name": "Ventaja"}}'}]]

        class Cursor:
            def __init__(self, rows):
                self.rows = rows
            def fetchall(self):
                return self.rows
        class Connection:
            def __init__(self):
                self.calls = []
            def execute(self, query, params):
                self.calls.append(params)
                return Cursor(answers[len(self.calls) - 1])
        store = type("StoreDouble", (), {"revisions": {}})()
        store.connection = Connection()
        body = {"stats": {"stats": {"11": {"value": 5}}},
                "sockets": {"socketCategories": [{"socketCategoryHash": 40, "socketIndexes": [0]}],
                            "socketEntries": [{"singleInitialItemHash": 100, "reusablePlugSetHash": 30,
                                               "socketTypeHash": 50}]}}
        related = load_related(Definitions(store), "es", 2, body)
        self.assertEqual(len(store.connection.calls), 4)
        self.assertIn("40", store.connection.calls[0][2])
        self.assertIn("50", store.connection.calls[0][2])
        self.assertEqual(related[("DestinyInventoryItemDefinition", "101")]["displayProperties"]["name"], "Ventaja")

    @patch("admin_portal.operations.public_item.item_sources", return_value=[{"type": "collectible_hint", "text": "Fuente: Pase"}])
    @patch("admin_portal.operations.public_db.Store")
    def test_build_item_uses_published_manifest_and_sources(self, store_class, _):
        store = store_class.return_value.__enter__.return_value
        store.current_capture_id.return_value = 2
        store.get.return_value = {"body": {"displayProperties": {"name": "Arma"}}}
        result = build_public_item("77", "es")
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["sources"], [{"type": "collectible_hint", "text": "Fuente: Pase"}])
        self.assertNotIn("offers", result)

    @patch("admin_portal.operations.public_item.item_sources")
    @patch("admin_portal.operations.public_db.Store")
    def test_retired_item_uses_last_presence_without_claiming_current_sources(self, store_class, sources):
        store = store_class.return_value.__enter__.return_value
        store.current_capture_id.return_value = 5
        store.get.side_effect = [None, {"body": {"displayProperties": {"name": "Antiguo"}}}]
        store.connection.execute.return_value.fetchone.return_value = {"id": 4}
        result = build_public_item("77", "es")
        self.assertEqual(result["manifest_capture_id"], 4)
        self.assertFalse(result["is_current"])
        self.assertEqual(result["sources"], [])
        sources.assert_not_called()

    @patch("admin_portal.operations.public_db.Store")
    def test_raw_item_rejects_nonexistent_capture_before_presence_lookup(self, store_class):
        store = store_class.return_value.__enter__.return_value
        store.connection.execute.return_value.fetchone.return_value = None
        self.assertIsNone(read_raw_item("77", "es", 999999))
        store.get.assert_not_called()

    def test_weapon_projection_resolves_stats_and_preserves_socket_order(self):
        definitions = {
            ("DestinyStatDefinition", "11"): {"displayProperties": {"name": "Impacto"}},
            ("DestinyStatGroupDefinition", "22"): {"scaledStats": [
                {"statHash": 11, "maximumValue": 100, "displayAsNumeric": False,
                 "displayInterpolation": [{"value": 0, "weight": 18}, {"value": 100, "weight": 33}]}]},
            ("DestinyInventoryItemDefinition", "101"): {"displayProperties": {"name": "Ventaja", "icon": "/common/p.png"},
                "investmentStats": [{"statTypeHash": 11, "value": 15}, {"statTypeHash": 12, "value": -5, "isConditionallyActive": True}]},
            ("DestinyInventoryItemDefinition", "102"): {"displayProperties": {"name": "Otra"}},
            ("DestinyPlugSetDefinition", "303"): {"reusablePlugItems": [{"plugItemHash": 102}]},
            ("DestinyCollectibleDefinition", "404"): {"sourceString": "Fuente: Pase"},
            ("DestinyLoreDefinition", "405"): {"displayProperties": {"name": "Historia", "description": "Texto"}},
        }
        row = {"body": {"hash": 77, "itemType": 3, "displayProperties": {"name": "Arma", "icon": "/common/a.png"},
                        "screenshot": "/img/a.jpg", "displaySource": "No se readquiere", "collectibleHash": 404,
                        "loreHash": 405, "stats": {"statGroupHash": 22,
                            "stats": {"11": {"value": 42, "displayMaximum": 100}}},
                        "investmentStats": [{"statTypeHash": 11, "value": 30}],
                        "sockets": {"socketEntries": [
                            {"singleInitialItemHash": 101, "reusablePlugSetHash": 303},
                            {"singleInitialItemHash": 102}]}}}
        result = project_item_definition("77", 2, row, lambda kind, key: definitions.get((kind, str(key))))
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["stats"][0]["name"], "Impacto")
        self.assertEqual(result["stats"][0]["value"], 42)
        self.assertEqual(result["investment_stats"], [{"stat_hash": "11", "value": 30, "conditional": False}])
        self.assertEqual(result["stat_group"]["scaled_stats"][0]["points"], [
            {"value": 0, "weight": 18}, {"value": 100, "weight": 33}])
        self.assertEqual([slot["index"] for slot in result["sockets"]], [0, 1])
        self.assertEqual(result["sockets"][0]["initial"]["name"], "Ventaja")
        self.assertEqual(result["sockets"][0]["initial"]["investment_stats"], [
            {"stat_hash": "11", "value": 15, "conditional": False},
            {"stat_hash": "12", "value": -5, "conditional": True}])
        self.assertEqual(result["sockets"][0]["reusable"][0]["hash"], "102")
        self.assertEqual(result["context"]["note"], "No se readquiere")
        self.assertEqual(result["context"]["collectible_source"], "Fuente: Pase")
        self.assertEqual(result["context"]["lore"], "Texto")
        self.assertNotIn("sources", result)

    def test_socket_keeps_reusable_and_randomized_options_distinct(self):
        definitions = {
            ("DestinyPlugSetDefinition", "30"): {"reusablePlugItems": [{"plugItemHash": 101}]},
            ("DestinyPlugSetDefinition", "31"): {"reusablePlugItems": [{"plugItemHash": 101}, {"plugItemHash": 102}]},
        }
        body = {"sockets": {"socketEntries": [{"reusablePlugSetHash": 30,
                                                "randomizedPlugSetHash": 31}]}}
        item = project_item_definition("77", 2, {"body": body},
                                       lambda kind, key: definitions.get((kind, key)))
        socket = item["sockets"][0]
        self.assertEqual([entry["hash"] for entry in socket["reusable"]], ["101"])
        self.assertEqual([entry["hash"] for entry in socket["randomized"]], ["101", "102"])
        self.assertEqual(socket["possible_count"], 2)

    def test_socket_categories_keep_manifest_order_and_type_hints(self):
        definitions = {
            ("DestinySocketCategoryDefinition", "40"): {
                "categoryStyle": 1, "displayProperties": {"name": "Ventajas de arma"}},
            ("DestinySocketCategoryDefinition", "41"): {
                "categoryStyle": 2, "displayProperties": {"name": "Cosméticos de arma"}},
            ("DestinySocketTypeDefinition", "50"): {
                "displayProperties": {"name": ""},
                "plugWhitelist": [{"categoryIdentifier": "barrels"}]},
        }
        body = {"sockets": {"socketCategories": [
            {"socketCategoryHash": 41, "socketIndexes": [1]},
            {"socketCategoryHash": 40, "socketIndexes": [0]}],
            "socketEntries": [{"socketTypeHash": 50, "singleInitialItemHash": 101},
                              {"singleInitialItemHash": 102}]}}
        item = project_item_definition("77", 2, {"body": body},
                                       lambda kind, key: definitions.get((kind, key)))
        self.assertEqual([group["hash"] for group in item["socket_categories"]], ["41", "40"])
        self.assertEqual(item["socket_categories"][1]["name"], "Ventajas de arma")
        self.assertEqual(item["sockets"][0]["category_hash"], "40")
        self.assertEqual(item["sockets"][0]["plug_category_identifiers"], ["barrels"])

    def test_mod_and_material_without_art_keep_useful_identity(self):
        perk = {"displayProperties": {"description": "Aumenta daño solar"}}
        mod = {"body": {"itemType": 19, "displayProperties": {"name": "Oleada solar"},
                        "plug": {"plugCategoryHash": 211, "energyCost": {"energyCost": 1}},
                        "perks": [{"perkHash": 663}]}}
        result = project_item_definition("228", 2, mod, lambda kind, key: perk if (kind, str(key)) == ("DestinySandboxPerkDefinition", "663") else None)
        self.assertEqual(result["name"], "Oleada solar")
        self.assertEqual(result["image"], "")
        self.assertEqual(result["context"]["plug_category_hash"], "211")
        self.assertEqual(result["context"]["energy_cost"], 1)
        self.assertEqual(result["perks"][0]["description"], "Aumenta daño solar")
        material = project_item_definition("610", 2, {"body": {"displayProperties": {"name": "Moneda extraña"}}}, lambda *_: None)
        self.assertEqual(material["name"], "Moneda extraña")
        self.assertEqual(material["stats"], [])
        self.assertEqual(material["sockets"], [])

    def test_broken_reference_and_duplicate_name_do_not_merge_hashes(self):
        body = {"displayProperties": {"name": "Máscara"}, "sockets": {"socketEntries": [{"singleInitialItemHash": 999}]}}
        first = project_item_definition("1", 2, {"body": body}, lambda *_: None)
        second = project_item_definition("2", 2, {"body": body}, lambda *_: None)
        self.assertEqual(first["hash"], "1")
        self.assertEqual(second["hash"], "2")
        self.assertEqual(first["sockets"][0]["initial"]["hash"], "999")
        self.assertTrue(first["sockets"][0]["initial"]["unresolved"])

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
        build.return_value = {"schema_version": 2, "hash": "77", "name": "Espina", "sources": []}
        request = RequestFactory().get("/api/public/items/77/?lang=es")
        route = resolve(request.path)
        response = route.func(request, **route.kwargs)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "public, max-age=60")
        self.assertEqual(json.loads(response.content)["sources"], [])

    @patch("admin_portal.operations.public_item_view.read_raw_item")
    def test_raw_endpoint_returns_only_selected_body_and_download(self, read_raw):
        body = {"hash": 77, "displayProperties": {"name": "Arma"}}
        read_raw.return_value = (body, 2)
        request = RequestFactory().get("/api/public/items/77/raw/?lang=es&capture=2&download=1")
        route = resolve(request.path)
        response = route.func(request, **route.kwargs)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.content), body)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(response["X-Manifest-Capture"], "2")

    def test_item_and_raw_routes_reject_invalid_hash_and_capture(self):
        for path in ("/api/public/items/4294967296/?lang=es", "/api/public/items/77/raw/?capture=oops",
                     "/api/public/items/77/raw/?lang=fr"):
            request = RequestFactory().get(path)
            route = resolve(request.path)
            response = route.func(request, **route.kwargs)
            self.assertEqual(response.status_code, 400)
