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
from admin_portal.operations.public_item import project_item_definition, build_public_item


class PublicItemTests(TestCase):
    @patch("admin_portal.operations.public_item.item_sources", return_value=[{"type": "collectible_hint", "text": "Fuente: Pase"}])
    @patch("admin_portal.operations.public_item.Store")
    def test_build_item_uses_published_manifest_and_sources(self, store_class, _):
        store = store_class.return_value.__enter__.return_value
        store.current_capture_id.return_value = 2
        store.get.return_value = {"body": {"displayProperties": {"name": "Arma"}}}
        result = build_public_item("77", "es")
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["sources"], [{"type": "collectible_hint", "text": "Fuente: Pase"}])
        self.assertNotIn("offers", result)

    def test_weapon_projection_resolves_stats_and_preserves_socket_order(self):
        definitions = {
            ("DestinyStatDefinition", "11"): {"displayProperties": {"name": "Impacto"}},
            ("DestinyInventoryItemDefinition", "101"): {"displayProperties": {"name": "Ventaja", "icon": "/common/p.png"}},
            ("DestinyInventoryItemDefinition", "102"): {"displayProperties": {"name": "Otra"}},
            ("DestinyPlugSetDefinition", "303"): {"reusablePlugItems": [{"plugItemHash": 102}]},
            ("DestinyCollectibleDefinition", "404"): {"sourceString": "Fuente: Pase"},
            ("DestinyLoreDefinition", "405"): {"displayProperties": {"name": "Historia", "description": "Texto"}},
        }
        row = {"body": {"hash": 77, "itemType": 3, "displayProperties": {"name": "Arma", "icon": "/common/a.png"},
                        "screenshot": "/img/a.jpg", "displaySource": "No se readquiere", "collectibleHash": 404,
                        "loreHash": 405, "stats": {"stats": {"11": {"value": 42, "displayMaximum": 100}}},
                        "sockets": {"socketEntries": [
                            {"singleInitialItemHash": 101, "reusablePlugSetHash": 303},
                            {"singleInitialItemHash": 102}]}}}
        result = project_item_definition("77", 2, row, lambda kind, key: definitions.get((kind, str(key))))
        self.assertEqual(result["schema_version"], 2)
        self.assertEqual(result["stats"][0]["name"], "Impacto")
        self.assertEqual(result["stats"][0]["value"], 42)
        self.assertEqual([slot["index"] for slot in result["sockets"]], [0, 1])
        self.assertEqual(result["sockets"][0]["initial"]["name"], "Ventaja")
        self.assertEqual(result["sockets"][0]["possible"][0]["hash"], "102")
        self.assertEqual(result["context"]["note"], "No se readquiere")
        self.assertEqual(result["context"]["collectible_source"], "Fuente: Pase")
        self.assertEqual(result["context"]["lore"], "Texto")
        self.assertNotIn("sources", result)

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
        build.return_value = {"schema_version": 1, "hash": "77", "name": "Espina", "offers": []}
        request = RequestFactory().get("/api/public/items/77/?lang=es")
        route = resolve(request.path)
        response = route.func(request, **route.kwargs)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "public, max-age=60")
        self.assertEqual(json.loads(response.content)["offers"], [])
