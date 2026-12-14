"""Generic, allowlisted Manifest item and observed offers."""

from __future__ import annotations

from typing import Callable

from django.utils import timezone
from manifest_manager.store import Store

from .catalog import _database_url
from .public_home import safe_media
from .public_item_sources import item_sources


def load_related(store: Store, locale: str, capture_id: int, body: dict,
                 extra_references=()) -> dict[tuple[str, str], dict]:
    """Read direct references, then plug-set options, in two bounded batches."""
    wanted = set()

    def add(kind, key):
        if isinstance(key, int) and key > 0:
            wanted.add((kind, str(key)))

    for key in ((body.get("stats") or {}).get("stats") or {}):
        if str(key).isdecimal():
            add("DestinyStatDefinition", int(key))
    add("DestinyStatGroupDefinition", (body.get("stats") or {}).get("statGroupHash"))
    for perk in body.get("perks") or []:
        if isinstance(perk, dict):
            add("DestinySandboxPerkDefinition", perk.get("perkHash"))
    for category in (body.get("sockets") or {}).get("socketCategories") or []:
        if isinstance(category, dict):
            add("DestinySocketCategoryDefinition", category.get("socketCategoryHash"))
    for entry in (body.get("sockets") or {}).get("socketEntries") or []:
        if not isinstance(entry, dict):
            continue
        add("DestinySocketTypeDefinition", entry.get("socketTypeHash"))
        add("DestinyInventoryItemDefinition", entry.get("singleInitialItemHash"))
        for option in entry.get("reusablePlugItems") or []:
            if isinstance(option, dict):
                add("DestinyInventoryItemDefinition", option.get("plugItemHash"))
        for field in ("reusablePlugSetHash", "randomizedPlugSetHash"):
            add("DestinyPlugSetDefinition", entry.get(field))
    add("DestinyCollectibleDefinition", body.get("collectibleHash"))
    add("DestinyLoreDefinition", body.get("loreHash"))
    add("DestinyDamageTypeDefinition", body.get("defaultDamageTypeHash"))

    def fetch(addresses):
        if not addresses:
            return {}
        ordered = sorted(addresses)
        records = store.connection.execute(
            """WITH wanted(type, key) AS (SELECT * FROM unnest(%s::text[], %s::text[]))
               SELECT p.type, p.key, r.body FROM wanted w
               JOIN presence p ON p.type=w.type AND p.key=w.key AND p.locale=%s
               JOIN revision r ON r.id=p.revision_id
               WHERE p.from_capture<=%s AND (p.until_capture IS NULL OR p.until_capture>%s)""",
            ([kind for kind, _ in ordered], [key for _, key in ordered], locale, capture_id, capture_id),
        ).fetchall()
        return {(record["type"], record["key"]): record["body"] for record in records}

    result = fetch(wanted | set(extra_references))
    options = set()
    for address, plug_set in result.items():
        if address not in wanted or address[0] != "DestinyPlugSetDefinition":
            continue
        for item in plug_set.get("reusablePlugItems") or []:
            if isinstance(item, dict):
                key = item.get("plugItemHash")
                if isinstance(key, int) and key > 0:
                    options.add(("DestinyInventoryItemDefinition", str(key)))
    result.update(fetch(options - result.keys()))
    return result


def project_item_definition(hash: str, capture_id: int, row: dict,
                            resolve: Callable[[str, str], dict | None] | None = None) -> dict:
    """Allowlisted definition view; every related row belongs to the same capture."""
    resolve = resolve or (lambda *_: None)
    body = row.get("body") or {}
    display = body.get("displayProperties") or {}

    def related(kind, key):
        return resolve(kind, str(key)) if isinstance(key, int) and key > 0 else None

    def label(kind, key):
        record = related(kind, key)
        data = (record or {}).get("displayProperties") or {}
        result = {"hash": str(key), "name": data.get("name") or str(key),
                "description": data.get("description") or "", "icon": safe_media(data.get("icon")),
                "unresolved": record is None}
        if kind == "DestinyInventoryItemDefinition":
            result["investment_stats"] = investment_stats(record)
        return result

    def investment_stats(record):
        return [
            {"stat_hash": str(stat["statTypeHash"]), "value": stat["value"],
             "conditional": bool(stat.get("isConditionallyActive"))}
            for stat in (record or {}).get("investmentStats") or []
            if isinstance(stat, dict) and isinstance(stat.get("statTypeHash"), int)
            and isinstance(stat.get("value"), int) and not isinstance(stat["value"], bool)
        ]

    stats = []
    for stat_hash, entry in ((body.get("stats") or {}).get("stats") or {}).items():
        if not isinstance(entry, dict):
            continue
        definition = label("DestinyStatDefinition", int(stat_hash)) if str(stat_hash).isdecimal() else None
        stats.append({"hash": str(stat_hash), "name": definition["name"] if definition else str(stat_hash),
                      "value": entry.get("value"), "display_maximum": entry.get("displayMaximum"),
                      "unresolved": definition["unresolved"] if definition else True})

    group_hash = (body.get("stats") or {}).get("statGroupHash")
    group = related("DestinyStatGroupDefinition", group_hash) or {}
    scaled_stats = []
    for scaled in group.get("scaledStats") or []:
        if not isinstance(scaled, dict) or not isinstance(scaled.get("statHash"), int):
            continue
        points = [{"value": point["value"], "weight": point["weight"]}
                  for point in scaled.get("displayInterpolation") or []
                  if isinstance(point, dict) and isinstance(point.get("value"), (int, float))
                  and isinstance(point.get("weight"), (int, float))]
        if len(points) >= 2:
            scaled_stats.append({"stat_hash": str(scaled["statHash"]), "points": points,
                                 "maximum_value": scaled.get("maximumValue"),
                                 "display_as_numeric": bool(scaled.get("displayAsNumeric"))})
    stat_group = {"hash": str(group_hash), "scaled_stats": scaled_stats} if group else None

    perks = []
    for perk in body.get("perks") or []:
        if not isinstance(perk, dict) or not isinstance(perk.get("perkHash"), int):
            continue
        perks.append(label("DestinySandboxPerkDefinition", perk["perkHash"]))

    socket_categories = []
    category_by_index = {}
    for category in (body.get("sockets") or {}).get("socketCategories") or []:
        if not isinstance(category, dict) or not isinstance(category.get("socketCategoryHash"), int):
            continue
        key = category["socketCategoryHash"]
        definition = related("DestinySocketCategoryDefinition", key) or {}
        data = definition.get("displayProperties") or {}
        indexes = [index for index in category.get("socketIndexes") or []
                   if isinstance(index, int) and index >= 0]
        socket_categories.append({"hash": str(key), "name": data.get("name") or "",
                                  "description": data.get("description") or "",
                                  "style": definition.get("categoryStyle"), "socket_indexes": indexes})
        for index in indexes:
            category_by_index.setdefault(index, str(key))

    sockets = []
    for index, entry in enumerate((body.get("sockets") or {}).get("socketEntries") or []):
        if not isinstance(entry, dict):
            continue
        initial_hash = entry.get("singleInitialItemHash")
        socket_type = related("DestinySocketTypeDefinition", entry.get("socketTypeHash")) or {}
        def option_labels(groups):
            options, seen = [], set()
            for group in groups:
                for option in group:
                    option_hash = option.get("plugItemHash") if isinstance(option, dict) else None
                    if isinstance(option_hash, int) and option_hash > 0 and option_hash not in seen:
                        seen.add(option_hash)
                        options.append(label("DestinyInventoryItemDefinition", option_hash))
            return options
        reusable_set = related("DestinyPlugSetDefinition", entry.get("reusablePlugSetHash")) or {}
        randomized_set = related("DestinyPlugSetDefinition", entry.get("randomizedPlugSetHash")) or {}
        reusable = option_labels((entry.get("reusablePlugItems") or [],
                                  reusable_set.get("reusablePlugItems") or []))
        randomized = option_labels((randomized_set.get("reusablePlugItems") or [],))
        sockets.append({"index": index, "socket_type_hash": str(entry.get("socketTypeHash") or ""),
                        "category_hash": category_by_index.get(index, ""),
                        "default_visible": entry.get("defaultVisible") is not False,
                        "socket_type_name": (socket_type.get("displayProperties") or {}).get("name") or "",
                        "plug_category_identifiers": [plug["categoryIdentifier"]
                            for plug in socket_type.get("plugWhitelist") or []
                            if isinstance(plug, dict) and isinstance(plug.get("categoryIdentifier"), str)],
                        "initial": label("DestinyInventoryItemDefinition", initial_hash)
                        if isinstance(initial_hash, int) and initial_hash > 0 else None,
                        "reusable": reusable, "randomized": randomized,
                        "possible_count": len({option["hash"] for option in reusable + randomized})})

    collectible = related("DestinyCollectibleDefinition", body.get("collectibleHash")) or {}
    lore = related("DestinyLoreDefinition", body.get("loreHash")) or {}
    plug = body.get("plug") or {}
    cost = plug.get("energyCost") or {}
    context = {"note": body.get("displaySource") or "",
               "collectible_source": collectible.get("sourceString") or "",
               "lore": (lore.get("displayProperties") or {}).get("description") or "",
               "plug_category_hash": str(plug.get("plugCategoryHash") or ""),
               "energy_cost": cost.get("energyCost") if isinstance(cost, dict) else None}
    damage = body.get("defaultDamageTypeHash")
    damage_label = label("DestinyDamageTypeDefinition", damage) if isinstance(damage, int) and damage > 0 else None
    return {"schema_version": 2, "hash": hash, "manifest_capture_id": capture_id,
            "name": display.get("name") or hash, "description": display.get("description") or "",
            "flavor_text": body.get("flavorText") or "", "redacted": bool(body.get("redacted")),
            "icon": safe_media(display.get("icon")), "image": safe_media(body.get("screenshot")),
            "item_type": body.get("itemTypeDisplayName") or "",
            "item_type_code": body.get("itemType"), "class_type": body.get("classType"),
            "tier": (body.get("inventory") or {}).get("tierTypeName") or "",
            "traits": {"damage": damage_label, "ammo_type": (body.get("equippingBlock") or {}).get("ammoType")},
            "stats": stats, "investment_stats": investment_stats(body), "stat_group": stat_group,
            "perks": perks, "sockets": sockets, "socket_categories": socket_categories,
            "context": context}


def build_public_item(hash: str, locale: str) -> dict | None:
    with Store(_database_url()) as store:
        capture_id = store.current_capture_id()
        if capture_id is None:
            return None
        row = store.get(locale, "DestinyInventoryItemDefinition", hash, capture_id)
        is_current = row is not None
        if row is None:
            prior = store.connection.execute(
                """SELECT c.id FROM presence p JOIN capture c
                     ON c.id>=p.from_capture AND (p.until_capture IS NULL OR c.id<p.until_capture)
                   JOIN capture_source s ON s.capture_id=c.id AND s.locale=p.locale
                   WHERE p.locale=%s AND p.type='DestinyInventoryItemDefinition' AND p.key=%s
                     AND c.id<=%s
                   ORDER BY c.id DESC LIMIT 1""",
                (locale, hash, capture_id),
            ).fetchone()
            if prior is None:
                return None
            capture_id = prior["id"]
            row = store.get(locale, "DestinyInventoryItemDefinition", hash, capture_id)
            if row is None:
                return None
        related = load_related(store, locale, capture_id, row.get("body") or {})
        def resolve(kind, key):
            return related.get((kind, str(key)))
        item = project_item_definition(hash, capture_id, row, resolve)
        item["is_current"] = is_current
        item["sources"] = (item_sources(store, hash, locale, capture_id, timezone.now(),
                                        item["context"]["collectible_source"])
                           if is_current else [])
        return item


def read_raw_item(hash: str, locale: str, capture_id: int | None = None) -> tuple[dict, int] | None:
    with Store(_database_url()) as store:
        selected = capture_id if capture_id is not None else store.current_capture_id()
        if selected is None:
            return None
        exists = store.connection.execute(
            "SELECT 1 FROM capture_source WHERE capture_id=%s AND locale=%s",
            (selected, locale),
        ).fetchone()
        if exists is None:
            return None
        record = store.get(locale, "DestinyInventoryItemDefinition", hash, selected)
        return (record["body"], selected) if record else None
