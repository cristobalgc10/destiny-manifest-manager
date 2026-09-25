"""Resolve observed public hashes against the Manifest capture paired with a sample."""

from __future__ import annotations

from manifest_manager.store import Store

from .catalog import _database_url


def _label(store, capture_id: int, table: str, key: str) -> dict:
    row = store.get("es", table, key, capture_id) if store is not None else None
    display = (row or {}).get("body", {}).get("displayProperties", {})
    name = display.get("name") or key
    icon = display.get("icon") or ""
    if not (icon.startswith("/common/") and not icon.startswith("//")):
        icon = ""
    return {"name": name, "name_missing": name == key, "icon": f"https://www.bungie.net{icon}" if icon else ""}


def enrich_preview(preview: dict, store=None) -> dict:
    """Attach Spanish names and icons; never use a different capture or locale."""
    if store is None:
        with Store(_database_url()) as connected:
            return enrich_preview(preview, connected)
    capture_id = preview["manifest_capture_id"]
    available = store.connection.execute(
        """SELECT EXISTS (
            SELECT 1 FROM capture c JOIN capture_source s ON s.capture_id=c.id
            WHERE c.id=%s AND s.locale=%s
        ) AS available""",
        (capture_id, "es"),
    ).fetchone()["available"]
    resolver = store if available else None
    cache = {}

    def label(table, key):
        cache_key = (table, key)
        if cache_key not in cache:
            cache[cache_key] = _label(resolver, capture_id, table, key)
        return cache[cache_key]

    for milestone in preview["activities"]:
        milestone.update(label(milestone.get("definition_table", "DestinyMilestoneDefinition"), milestone["hash"]))
        milestone["activities"] = [
            {"hash": key, **label("DestinyActivityDefinition", key)}
            for key in milestone["activity_hashes"]
        ]
    for vendor in preview["vendors"]:
        vendor.update(label("DestinyVendorDefinition", vendor["hash"]))
        for item in vendor["sale_items"]:
            item.update(label("DestinyInventoryItemDefinition", item["item_hash"]))
            for cost in item["costs"]:
                cost.update(label("DestinyInventoryItemDefinition", cost["item_hash"]))
    return preview
