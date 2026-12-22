"""Versioned, source-aware views derived from archived Bungie JSON."""

import hashlib
import json
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone


PROCESSOR_VERSION = 1


@dataclass(frozen=True)
class Projection:
    source: str
    scope_key: str
    manifest_capture_id: int
    activities: list[dict]
    vendors: list[dict]
    freshness: str
    freshness_reason: str
    declared_dates: dict
    interactables: dict | None = None


def _timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(timezone.utc) if parsed.tzinfo and 1970 <= parsed.year <= 2100 else None


def _milestones(payload: dict, boundary: datetime):
    activities, dates = [], {}
    starts, ends = [], []
    for key, milestone in payload.items():
        if not isinstance(milestone, dict):
            continue
        start, end = _timestamp(milestone.get("startDate")), _timestamp(milestone.get("endDate"))
        dates[str(key)] = {"startDate": milestone.get("startDate"), "endDate": milestone.get("endDate")}
        if start:
            starts.append(start)
        if end:
            ends.append(end)
        entries = milestone.get("activities") if isinstance(milestone.get("activities"), list) else []
        for item in entries or [{}]:
            if isinstance(item, dict):
                activities.append({"milestone_hash": str(key), "activity_hash": str(item.get("activityHash") or ""),
                                   "class_type": None,
                                   "data": item})
    if starts and any(boundary <= start < boundary + timedelta(days=1) for start in starts):
        return activities, "confirmed_current", "milestone_start_after_reset", dates
    if payload and len(ends) == len(payload) and all(end <= boundary for end in ends):
        return activities, "confirmed_old", "all_milestones_expired", dates
    return activities, "observed_unconfirmed", "no_common_cycle_marker", dates


def _vendors(payload: dict):
    vendors = payload.get("vendors", {}).get("data", {})
    sales = payload.get("sales", {}).get("data", {})
    if not isinstance(vendors, dict) or not isinstance(sales, dict):
        raise ValueError("Vendor components unavailable")
    rows, dates = [], {}
    for key, vendor in vendors.items():
        if not isinstance(vendor, dict):
            continue
        sale_component = sales.get(key, {})
        if not isinstance(sale_component, dict):
            raise ValueError("Vendor sales malformed")
        entries = sale_component.get("saleItems", {})
        if not isinstance(entries, dict):
            raise ValueError("Vendor sale items malformed")
        sale_rows = []
        for sale_key, item in entries.items():
            if not isinstance(item, dict) or not isinstance(item.get("itemHash"), int):
                continue
            try:
                sale_index = int(sale_key)
            except ValueError:
                continue
            sale_rows.append({
                "vendor_item_index": item.get("vendorItemIndex") if isinstance(item.get("vendorItemIndex"), int) else sale_index,
                "vendor_sale_index": sale_index,
                "item_hash": str(item["itemHash"]), "quantity": item.get("quantity"),
                "costs": item.get("costs") if isinstance(item.get("costs"), list) else [],
                "override_next_refresh_at": item.get("overrideNextRefreshDate"),
                "data": item,
            })
        rows.append({"vendor_hash": str(key), "enabled": vendor.get("enabled"),
                     "location_index": vendor.get("vendorLocationIndex"),
                     "next_refresh_at": vendor.get("nextRefreshDate"), "sales": sale_rows})
        dates[str(key)] = {"nextRefreshDate": vendor.get("nextRefreshDate")}
    return rows, dates


def _interactable_pairs(links):
    """Unique (hash, index) pairs, or None when the list or any entry is unreadable."""
    if not isinstance(links, list):
        return None
    pairs = set()
    for link in links:
        if not isinstance(link, dict):
            return None
        key, index = link.get("activityInteractableHash"), link.get("activityInteractableElementIndex")
        if type(key) is not int or not 0 < key < 2 ** 32 or type(index) is not int or index < 0:
            return None
        pairs.add((str(key), index))
    return pairs


def _interactables(data: dict, characters: dict):
    """Pairs by class. A class with unreadable data is left out, so it never looks empty."""
    by_class = {}
    for character_id, char in data.items():
        class_type = (characters.get(character_id) or {}).get("classType")
        if class_type is None:
            continue
        links = char.get("availableActivityInteractables") if isinstance(char, dict) else None
        by_class.setdefault(str(class_type), []).append(_interactable_pairs(links))
    return {key: [list(pair) for pair in sorted(set().union(*found))]
            for key, found in by_class.items() if None not in found} or None


def project_source(source: str, body: bytes, manifest_capture_id: int, scope_key: str, reset_day: date) -> Projection:
    document = json.loads(body)
    if document.get("ErrorCode") != 1 or not isinstance(document.get("Response"), dict):
        raise ValueError("Invalid Bungie original")
    payload = document["Response"]
    boundary = datetime.combine(reset_day, time(17), timezone.utc)
    if source == "milestones":
        activities, freshness, reason, dates = _milestones(payload, boundary)
        return Projection(source, scope_key, manifest_capture_id, activities, [], freshness, reason, dates)
    if source == "profile":
        component = payload.get("characterActivities", {})
        data = component.get("data") if isinstance(component, dict) else None
        if not isinstance(data, dict):
            raise ValueError("Character activities unavailable")
        characters = payload.get("characters", {}).get("data", {})
        activities = [{"milestone_hash": "", "activity_hash": str(item.get("activityHash") or ""),
                       "class_type": (characters.get(character_id) or {}).get("classType"), "data": item}
                      for character_id, char in data.items() if isinstance(char, dict)
                      for item in char.get("availableActivities", []) if isinstance(item, dict)]
        minted = _timestamp(payload.get("responseMintedTimestamp"))
        freshness, reason = (("confirmed_old", "generated_before_reset") if minted and minted < boundary
                             else ("observed_unconfirmed", "personal_activity_no_cycle_marker"))
        return Projection(source, scope_key, manifest_capture_id, activities, [], freshness, reason, {},
                          _interactables(data, characters))
    if source in ("vendors", "character_vendors"):
        rows, dates = _vendors(payload)
        # Vendor responses carry no generation time, but before the reset the daily vendors are due exactly at it.
        # Older dates and disabled vendors are ignored: a retired vendor must not block the others.
        due = any(row["enabled"] is not False and _timestamp(row["next_refresh_at"]) == boundary for row in rows)
        freshness, reason = (("confirmed_old", "vendor_refresh_already_due") if due
                             else ("observed_unconfirmed", "vendor_refresh_is_not_presence"))
        return Projection(source, scope_key, manifest_capture_id, [], rows, freshness, reason, dates)
    raise ValueError("Unsupported source")


def publish_projection(observation, projection: Projection) -> None:
    from django.db import transaction
    from .models import LiveActivity, LiveInventoryVersion, LiveSale, LiveVendor

    with transaction.atomic():
        LiveActivity.objects.filter(observation=observation).delete()
        LiveVendor.objects.filter(observation=observation).delete()
        LiveActivity.objects.bulk_create([LiveActivity(observation=observation, **row) for row in projection.activities])
        for row in projection.vendors:
            sales = row["sales"]
            canonical = json.dumps({"source": projection.source, "scope": projection.scope_key,
                                    "vendor": row["vendor_hash"], "sales": [
                                        {key: item[key] for key in ("vendor_item_index", "vendor_sale_index", "item_hash",
                                                               "quantity", "costs", "override_next_refresh_at")}
                                        for item in sales], "full_sale_data": [item["data"] for item in sales]},
                                   sort_keys=True, separators=(",", ":"))
            digest = hashlib.sha256((str(PROCESSOR_VERSION) + canonical).encode()).hexdigest()
            version, _ = LiveInventoryVersion.objects.get_or_create(
                digest=digest, defaults={"processor_version": PROCESSOR_VERSION, "entries": sales})
            vendor = LiveVendor.objects.create(
                observation=observation, vendor_hash=row["vendor_hash"], enabled=row["enabled"],
                location_index=row["location_index"], next_refresh_at=_timestamp(row["next_refresh_at"]),
                inventory_version=version,
            )
            LiveSale.objects.bulk_create([LiveSale(
                vendor=vendor, vendor_item_index=item["vendor_item_index"],
                vendor_sale_index=item["vendor_sale_index"], item_hash=item["item_hash"],
                quantity=item["quantity"], costs=item["costs"],
                override_next_refresh_at=_timestamp(item["override_next_refresh_at"]), data=item["data"],
            ) for item in sales])
