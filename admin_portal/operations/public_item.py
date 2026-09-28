"""Generic, allowlisted Manifest item and observed offers."""

from __future__ import annotations

from typing import Callable

from django.utils import timezone
from manifest_manager.store import Store

from .catalog import _database_url
from .live_capture import reset_day
from .models import LiveSale
from .public_home import _manifest_label, safe_media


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
        return {"hash": str(key), "name": data.get("name") or str(key),
                "description": data.get("description") or "", "icon": safe_media(data.get("icon")),
                "unresolved": record is None}

    stats = []
    for stat_hash, entry in ((body.get("stats") or {}).get("stats") or {}).items():
        if not isinstance(entry, dict):
            continue
        definition = label("DestinyStatDefinition", int(stat_hash)) if str(stat_hash).isdecimal() else None
        stats.append({"hash": str(stat_hash), "name": definition["name"] if definition else str(stat_hash),
                      "value": entry.get("value"), "display_maximum": entry.get("displayMaximum"),
                      "unresolved": definition["unresolved"] if definition else True})

    perks = []
    for perk in body.get("perks") or []:
        if not isinstance(perk, dict) or not isinstance(perk.get("perkHash"), int):
            continue
        perks.append(label("DestinySandboxPerkDefinition", perk["perkHash"]))

    sockets = []
    for index, entry in enumerate((body.get("sockets") or {}).get("socketEntries") or []):
        if not isinstance(entry, dict):
            continue
        initial_hash = entry.get("singleInitialItemHash")
        options = []
        seen = set()
        for option in entry.get("reusablePlugItems") or []:
            option_hash = option.get("plugItemHash") if isinstance(option, dict) else None
            if isinstance(option_hash, int) and option_hash not in seen:
                seen.add(option_hash)
                options.append(label("DestinyInventoryItemDefinition", option_hash))
        for set_field in ("reusablePlugSetHash", "randomizedPlugSetHash"):
            plug_set = related("DestinyPlugSetDefinition", entry.get(set_field)) or {}
            for option in plug_set.get("reusablePlugItems") or []:
                option_hash = option.get("plugItemHash") if isinstance(option, dict) else None
                if isinstance(option_hash, int) and option_hash not in seen:
                    seen.add(option_hash)
                    options.append(label("DestinyInventoryItemDefinition", option_hash))
        sockets.append({"index": index, "socket_type_hash": str(entry.get("socketTypeHash") or ""),
                        "initial": label("DestinyInventoryItemDefinition", initial_hash)
                        if isinstance(initial_hash, int) and initial_hash > 0 else None,
                        "possible": options, "possible_count": len(options)})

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
            "stats": stats, "perks": perks, "sockets": sockets, "context": context}


def build_public_item(hash: str, locale: str) -> dict | None:
    with Store(_database_url()) as store:
        capture_id = store.current_capture_id()
        if capture_id is None:
            return None
        row = store.get(locale, "DestinyInventoryItemDefinition", hash, capture_id)
        if row is None:
            return None
        item = project_item_definition(hash, capture_id, row)
        sales = (LiveSale.objects.filter(item_hash=hash, vendor__enabled=True,
                                         vendor__observation__status="published",
                                         vendor__observation__cycle__reset_day=reset_day(timezone.now()))
                 .select_related("vendor__observation").order_by("vendor__vendor_hash", "vendor_sale_index")[:30])
        offers = []
        seen = set()
        for sale in sales:
            vendor = sale.vendor
            if vendor.vendor_hash in seen:
                continue
            seen.add(vendor.vendor_hash)
            source = vendor.observation
            art = _manifest_label(store, source.manifest_capture_id, locale,
                                  "DestinyVendorDefinition", vendor.vendor_hash)
            offers.append({"vendor_hash": vendor.vendor_hash, "vendor_name": art["name"],
                           "observed_at": source.published_at.isoformat(),
                           "scope": "public" if source.scope_key == "public" else "account"})
        item["offers"] = offers
        return item
