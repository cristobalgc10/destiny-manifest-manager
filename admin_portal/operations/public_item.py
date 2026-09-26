"""Generic, allowlisted Manifest item and observed offers."""

from __future__ import annotations

from django.utils import timezone
from manifest_manager.store import Store

from .catalog import _database_url
from .live_capture import reset_day
from .models import LiveSale
from .public_home import _manifest_label, safe_media


def project_item_definition(hash: str, capture_id: int, row: dict) -> dict:
    body = row.get("body", {})
    display = body.get("displayProperties", {})
    return {"schema_version": 1, "hash": hash, "manifest_capture_id": capture_id,
            "name": display.get("name") or hash, "description": display.get("description") or "",
            "icon": safe_media(display.get("icon")), "image": safe_media(body.get("screenshot")),
            "item_type": body.get("itemTypeDisplayName") or "",
            "tier": body.get("inventory", {}).get("tierTypeName") or ""}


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
