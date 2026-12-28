"""A small archive written by the real importers, shared by the tests of the public read path (ADR-0023).

Two locales, three Manifest captures and four reset days by default. The larger the arguments of
``build`` the more sales, vendors, plug options and days every page has to go through.
"""

import json
import tempfile
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from django.test import override_settings
from manifest_manager.store import Store

from admin_portal.operations.live_capture import run_cycle
from admin_portal.operations.live_source import LiveResponse, LiveSourceError
from admin_portal.operations.models import BungieAccount

from .helpers import reset_manifest_store
from .test_search import import_fixture
from .test_worker import test_database_url

LAST_DAY = date(2026, 9, 25)  # a Friday: Xûr is here
NOW = datetime(2026, 9, 25, 18, 30, tzinfo=timezone.utc)
XUR, TESS, ADA, SMALL = 2190858386, 3361454721, 69482069, 8100
CANNON, HELMET, RETIRED, NEW, UNNAMED = 1001, 1002, 1003, 1004, 1005
GLIMMER, COIN, UNDEFINED = 2001, 2002, 3999


def _signed(value):
    return value - 2**32 if value >= 2**31 else value


def manifest(locale, capture, vendors, sales, options):
    """Definitions of one locale at one capture. Every branch on ``capture`` is a Manifest update."""
    def show(spanish, english, **extra):
        name = spanish if locale == "es" else english
        return {"name": name, "description": f"{name}.", "icon": "/common/destiny2_content/icons/a.jpg", **extra}

    def option(key):
        return {"plugItemHash": key, "weight": 1}

    def reward(*items):
        return {"rewardItems": [{"itemHash": item, "quantity": 0} for item in items]}

    plugs = {key: {"displayProperties": show(f"Ventaja {key}", f"Perk {key}"), "itemTypeDisplayName": "Perk",
                   "investmentStats": [{"statTypeHash": 21, "value": key % 7, "isConditionallyActive": key % 2 == 0}]}
             for key in range(3001, 3010 + options)}
    if capture >= 2:
        plugs[3004]["displayProperties"]["description"] = "2"
    cannon = {
        "displayProperties": show("Cañón", "Cannon"), "flavorText": "...", "displaySource": "Xûr",
        "itemType": 3, "itemSubType": 9, "itemTypeDisplayName": "Hand Cannon", "classType": 3,
        "itemCategoryHashes": [1], "equippable": True, "screenshot": "/common/destiny2_content/screenshots/a.jpg",
        "inventory": {"tierType": 6, "tierTypeName": "Exotic", "maxStackSize": 1},
        "equippingBlock": {"ammoType": 1, "equipmentSlotTypeHash": 1498876634},
        "defaultDamageType": 3, "defaultDamageTypeHash": 31, "collectibleHash": 91, "loreHash": 101,
        "stats": {"statGroupHash": 41, "stats": {
            "21": {"statTypeHash": 21, "value": 50 if capture < 2 else 55, "displayMaximum": 100},
            "22": {"statTypeHash": 22, "value": 9}}},
        "investmentStats": [{"statTypeHash": 21, "value": 50, "isConditionallyActive": False}],
        "perks": [{"perkHash": 51}, {"perkHash": 52}],
        "sockets": {
            "socketCategories": [{"socketCategoryHash": 61, "socketIndexes": [0, 1]}],
            "socketEntries": [
                {"socketTypeHash": 71, "singleInitialItemHash": 3001, "defaultVisible": True,
                 "reusablePlugItems": [option(3001), option(3002)], "reusablePlugSetHash": 81},
                {"socketTypeHash": 72, "singleInitialItemHash": 3005 if capture < 3 else 3006,
                 "defaultVisible": False, "randomizedPlugSetHash": 82}]},
        "preview": {"derivedItemCategories": [
            {"items": [{"itemHash": 3001 + capture, "itemName": "?"}, {"itemHash": UNDEFINED, "itemName": "?"}]}]},
    }
    items = {
        CANNON: cannon,
        HELMET: {"displayProperties": show("Casco", "Helmet"), "itemType": 2, "itemSubType": 26, "classType": 1,
                 "itemCategoryHashes": [20], "equippable": True, "itemTypeDisplayName": "Helmet",
                 "inventory": {"tierType": 5, "tierTypeName": "Legendary"},
                 "sockets": {"socketEntries": [{"socketTypeHash": 72, "singleInitialItemHash": 0,
                                                "reusablePlugSetHash": 83}]}},
        GLIMMER: {"displayProperties": show("Lumen", "Glimmer")},
        COIN: {"displayProperties": show("Moneda extraña", "Strange Coin")},
        **plugs,
    }
    if capture < 3:
        items[RETIRED] = {"displayProperties": show("Retirado", "Retired"), "itemType": 3}
    if capture >= 2:
        items[NEW] = {"displayProperties": show("Nuevo", "New"), "itemType": 3}
        items[UNNAMED] = {"displayProperties": {"name": ""}}

    def vendor(spanish, english, sold, **extra):
        return {"displayProperties": show(spanish, english, subtitle="Vendor",
                                          largeIcon="/common/destiny2_content/icons/large.png",
                                          smallTransparentIcon="/common/destiny2_content/icons/small.png"),
                "displayCategories": [{"displayProperties": {"name": "Featured"}}, {"displayProperties": {"name": ""}}],
                "itemList": [{"vendorItemIndex": index, "itemHash": item, "displayCategoryIndex": index % 3}
                             for index, item in enumerate(sold)], **extra}

    places = [{"destinationHash": 7001, "backgroundImagePath": "/common/destiny2_content/screenshots/b.jpg"},
              {"destinationHash": 7002, "backgroundImagePath": "../bad"}]
    stock = [CANNON, HELMET, *range(3001, 3001 + sales)]
    vendor_rows = {XUR: vendor("Xûr", "Xur", stock, factionHash=8001, locations=places),
                   TESS: vendor("Tess", "Tess Everis", stock[1:], locations=places[1:]),
                   ADA: vendor("Ada-1", "Ada-1", stock, locations=[]),
                   **{SMALL + index: vendor(f"Puesto {index}", f"Stand {index} v{min(capture, 2)}", [3003])
                      for index in range(1, vendors + 1) if index != 14}}  # that one has no definition
    return {table: [(_signed(key), body) for key, body in rows.items()] for table, rows in {
        "DestinyInventoryItemDefinition": items,
        "DestinyVendorDefinition": vendor_rows,
        "DestinyStatDefinition": {21: {"displayProperties": show("Alcance", "Range")},
                                  22: {"displayProperties": show("Impacto", "Impact")}},
        "DestinyStatGroupDefinition": {41: {"scaledStats": [
            {"statHash": 21, "maximumValue": 100, "displayAsNumeric": False,
             "displayInterpolation": [{"value": 0, "weight": 0}, {"value": 100, "weight": 90}]}]}},
        "DestinySandboxPerkDefinition": {51: {"displayProperties": show("Precisión", "Precision")}},
        "DestinySocketCategoryDefinition": {61: {"displayProperties": show("Ventajas", "Perks"), "categoryStyle": 1}},
        "DestinySocketTypeDefinition": {71: {"displayProperties": show("Cañón", "Barrel"),
                                             "plugWhitelist": [{"categoryIdentifier": "barrels"}]},
                                        72: {"plugWhitelist": []}},
        "DestinyPlugSetDefinition": {
            81: {"reusablePlugItems": [option(3002), option(3003), option(3004)]},
            82: {"reusablePlugItems": [option(key) for key in range(3005, 3005 + options + (capture >= 3))]},
            83: {"reusablePlugItems": [option(UNDEFINED), option(3001)]}},
        "DestinyCollectibleDefinition": {91: {"sourceString": show("Fuente: Xûr", "Source: Xur")["name"]}},
        "DestinyLoreDefinition": {101: {"displayProperties": show("Leyenda", "Legend") | {
            "description": "1" if capture < 3 else "3"}}},
        "DestinyDamageTypeDefinition": {31: {"displayProperties": show("Solar", "Solar")}},
        "DestinyDestinationDefinition": {7001: {"displayProperties": show("La Torre", "The Tower")},
                                         7002: {"displayProperties": show("Nessus", "Nessus")}},
        "DestinyFactionDefinition": {8001: {"displayProperties": show("Los Nueve", "The Nine")}},
        "DestinyActivityDefinition": {
            5001: {"displayProperties": show("Asalto", "Strike"), "pgcrImage": "/img/theme/a.jpg",
                   "activityModeTypes": [7], "isPvP": False, "activityTypeHash": 1, "rewards": [reward(CANNON)]},
            5002: {"displayProperties": show("Crisol", "Crucible"), "activityModeTypes": [5], "isPvP": True},
            5003: {"displayProperties": show("Mazmorra", "Dungeon"), "rewards": [reward(HELMET), reward(GLIMMER)]},
            708242452: {"displayProperties": show("Partición", "Partition"), "pgcrImage": "/img/theme/p.jpg"}},
        "DestinyMilestoneDefinition": {
            6001: {"displayProperties": show("Vanguardia", "Vanguard"), "image": "/img/theme/m.jpg"},
            6002: {"displayProperties": show("Reto", "Challenge"),
                   "rewards": {"1": {"rewardEntries": {"2": reward(CANNON, COIN)}}}},
            6004: {"displayProperties": show("Estandarte", "Banner")}},
        "DestinyActivityModifierDefinition": {9101: {"displayProperties": show("Extra", "Bonus")},
                                              9102: {"displayProperties": {"name": ""}}},
        "DestinyActivityInteractableDefinition": {2913103485: {"entries": [{"activityHash": 708242452}]}},
    }.items()}


def _sale(index, item, *costs):
    return {"vendorItemIndex": index, "itemHash": item, "quantity": 1, "saleStatus": 0,
            "costs": [{"itemHash": key, "quantity": amount} for key, amount in costs]}


def live(source, scope, day, vendors, sales):
    """Bungie's response for one source of one reset day."""
    if source == "milestones":
        if day == LAST_DAY - timedelta(days=2):
            raise LiveSourceError("network_error")
        return {"6001": {"startDate": f"{day}T17:00:00Z", "endDate": f"{day + timedelta(days=1)}T17:00:00Z",
                         "activities": [{"activityHash": 5001}, {"activityHash": 5002}]},
                "6002": {"startDate": "2026-09-22T17:00:00Z", "endDate": "2026-09-29T17:00:00Z"},
                "6003": {"activities": [{"activityHash": 5003}]},
                "6004": {"startDate": "2026-10-06T17:00:00Z", "endDate": "2026-10-13T17:00:00Z"}}
    if source == "profile":
        def rewards(*items):
            return [{"rewardItems": [{"itemQuantity": {"itemHash": item, "quantity": 1}} for item in items]}]
        return {"characters": {"data": {str(10 + number): {"classType": number} for number in range(3)}},
                "characterActivities": {"data": {str(10 + number): {
                    "availableActivities": [
                        {"activityHash": 5001, "isVisible": True, "visibleRewards": rewards(CANNON, 3001 + number),
                         "modifierHashes": [9101, 9102], "isFocusedActivity": True},
                        {"activityHash": 5002, "isVisible": number != 0, "visibleRewards": rewards(HELMET)},
                        {"activityHash": 5999, "visibleRewards": rewards(CANNON)}],
                    "availableActivityInteractables": [{"activityInteractableHash": 2913103485,
                                                        "activityInteractableElementIndex": 0}],
                } for number in range(3)}}}
    if (scope, day) == ("class_2", LAST_DAY):
        raise LiveSourceError("network_error")
    number = 9 if scope == "public" else int(scope[-1])
    age = (LAST_DAY - day).days
    stock = {
        XUR: [_sale(0, CANNON, (COIN, 23)), _sale(1, HELMET, (COIN, 29), (GLIMMER, 5 + number))] if not age else [],
        TESS: [_sale(0, HELMET, (GLIMMER, 100 + age))]
        + [_sale(index, 3000 + index, (GLIMMER, index)) for index in range(1, 1 + sales)],
    }
    if scope != "public":
        stock[ADA] = [_sale(0, CANNON, (GLIMMER, 7))] if number == age - 1 else [_sale(2, 3001)]
        stock |= {SMALL + index: [_sale(0, 3003, (UNDEFINED, index))] for index in range(1, vendors + 1)}
    enabled = {XUR: not age, SMALL + 2: False}
    return {"vendors": {"data": {str(key): {
                "vendorHash": key, "enabled": enabled.get(key, True), "vendorLocationIndex": number % 2,
                "nextRefreshDate": f"{day + timedelta(days=1 + (key == ADA) * 7)}T17:00:00Z"} for key in stock}},
            "sales": {"data": {str(key): {"saleItems": {str(row["vendorItemIndex"]): row for row in rows}}
                               for key, rows in stock.items() if rows}}}


def capture_day(day, capture_id, vendors, sales):
    """Run the real daily capture of one reset day with recorded answers."""
    instant = datetime.combine(day, time(17, 5), timezone.utc)

    def fetch(source, _key, _token, path):
        scope = {"milestones": "public", "vendors": "public", "profile": "profile"}.get(source)
        body = live(source, scope or f"class_{int(path.split('/')[5]) - 10}", day, vendors, sales)
        return LiveResponse(json.dumps({"ErrorCode": 1, "Response": body}).encode(), instant, 0, {"sales": "ok"})

    with tempfile.TemporaryDirectory() as directory, override_settings(BUNGIE_API_KEY="test-key"), \
            patch("admin_portal.operations.live_capture.get_access_token", return_value="token"):
        run_cycle(day, now=lambda: instant, fetch=fetch, archive_root=Path(directory),
                  manifest_capture_id=capture_id, min_free_bytes=0)


def clean():
    with Store(test_database_url()) as store:
        store.initialize()
        reset_manifest_store(store)
        store.connection.execute("TRUNCATE definition_search, public_item_catalog")
        store.connection.commit()


def build(days=4, vendors=14, sales=4, options=4):
    clean()
    captures = [import_fixture(f"v{number}", {locale: manifest(locale, number, vendors, sales, options)
                                              for locale in ("es", "en")}) for number in (1, 2, 3)]
    with Store(test_database_url()) as store:
        store.connection.execute("""UPDATE capture SET detected_at='2026-09-20 17:00+00'::timestamptz + id * interval '1 day',
                                                       published_at='2026-09-20 17:10+00'::timestamptz + id * interval '1 day'""")
        store.connection.commit()
    BungieAccount.objects.update_or_create(pk=1, defaults={
        "membership_type": 3, "membership_id": "1", "characters": {str(number): str(10 + number) for number in range(3)}})
    for age in reversed(range(days)):
        capture_day(LAST_DAY - timedelta(days=age), captures[1 if age > 1 else 2], vendors, sales)
    return captures
