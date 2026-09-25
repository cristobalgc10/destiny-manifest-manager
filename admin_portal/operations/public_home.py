"""Allowlisted public view of published activity and vendor observations."""

from __future__ import annotations

from datetime import datetime

from manifest_manager.store import Store

from .catalog import _database_url
from .live_capture import reset_day
from .models import LiveObservation


SOURCE_SCOPES = (("milestones", "public"), ("vendors", "public"), ("profile", "profile"),
                 *(("character_vendors", f"class_{number}") for number in range(3)))


def _latest_observations():
    observations = []
    for source, scope in SOURCE_SCOPES:
        query = LiveObservation.objects.filter(source=source, scope_key=scope).select_related("cycle").prefetch_related(
            "activities", "vendors__sales")
        latest = query.order_by("-cycle__reset_day", "-published_at").first()
        if latest is not None:
            observations.append(latest)
        if latest is None or latest.status != "published":
            previous = query.filter(status="published").order_by("-cycle__reset_day", "-published_at").first()
            if previous is not None:
                observations.append(previous)
    return observations


def _manifest_label(store, capture_id, locale, table, key):
    row = store.get(locale, table, str(key), capture_id) if capture_id else None
    display = (row or {}).get("body", {}).get("displayProperties", {})
    icon = display.get("icon") or ""
    if not (icon.startswith("/common/") and not icon.startswith("//")):
        icon = ""
    name = display.get("name") or str(key)
    return {"name": name, "name_missing": name == str(key),
            "icon": f"https://www.bungie.net{icon}" if icon else ""}


def project_public_home(observations, now: datetime, locale: str, label) -> dict:
    """Project already-loaded observations; label resolves the paired Manifest capture."""
    current_day = reset_day(now)
    selected = {}
    for row in observations:
        if row.status != "published" or (row.source, row.scope_key) not in SOURCE_SCOPES:
            continue
        key = (row.source, row.scope_key)
        old = selected.get(key)
        if old is None or (row.cycle.reset_day, row.published_at) > (old.cycle.reset_day, old.published_at):
            selected[key] = row

    sources, activities, vendors = [], [], []
    for source, scope in SOURCE_SCOPES:
        row = selected.get((source, scope))
        if row is None:
            sources.append({"source": source, "scope": scope, "status": "missing", "observed_at": None,
                            "current_cycle": False})
            continue
        observed_at = row.published_at.isoformat() if row.published_at else None
        current_cycle = row.cycle.reset_day == current_day
        origin = {"source": source, "scope": "public" if scope == "public" else "account",
                  "observed_at": observed_at, "freshness": row.freshness, "current_cycle": current_cycle,
                  "reset_day": row.cycle.reset_day.isoformat(),
                  "manifest_capture_id": row.manifest_capture_id}
        sources.append({**origin, "status": "published" if current_cycle else "stale"})
        for activity in row.activities.all():
            key = activity.milestone_hash or activity.activity_hash
            if not key:
                continue
            table = "DestinyMilestoneDefinition" if activity.milestone_hash else "DestinyActivityDefinition"
            dates = row.declared_dates.get(key, {}) if isinstance(row.declared_dates, dict) else {}
            activities.append({"hash": key, "activity_hashes": [activity.activity_hash] if activity.activity_hash else [],
                               "class_variants": [activity.class_type] if activity.class_type is not None else [],
                               "start_date": dates.get("startDate"), "end_date": dates.get("endDate"),
                               **label(row.manifest_capture_id, locale, table, key), **origin})
        for vendor in row.vendors.all():
            sales = []
            for sale in vendor.sales.all():
                costs = [{"item_hash": str(cost["itemHash"]), "quantity": cost.get("quantity"),
                          **label(row.manifest_capture_id, locale, "DestinyInventoryItemDefinition", cost["itemHash"])}
                         for cost in sale.costs if isinstance(cost, dict) and isinstance(cost.get("itemHash"), int)]
                sales.append({"index": sale.vendor_sale_index, "item_hash": sale.item_hash,
                              "quantity": sale.quantity, "costs": costs,
                              "class_variants": [int(scope.removeprefix("class_"))] if scope.startswith("class_") else [],
                              "account_observed": scope != "public", **origin,
                              **label(row.manifest_capture_id, locale, "DestinyInventoryItemDefinition", sale.item_hash)})
            vendors.append({"hash": vendor.vendor_hash, "enabled": vendor.enabled,
                            "location_index": vendor.location_index, "sales": sales,
                            **label(row.manifest_capture_id, locale, "DestinyVendorDefinition", vendor.vendor_hash),
                            **origin})
    activity_groups = {}
    for activity in activities:
        key = (activity["hash"], activity["source"], activity["scope"])
        if key not in activity_groups:
            activity_groups[key] = activity
        else:
            group = activity_groups[key]
            group["activity_hashes"] = sorted(set(group["activity_hashes"] + activity["activity_hashes"]))
            group["class_variants"] = sorted(set(group["class_variants"] + activity["class_variants"]))

    vendor_groups = {}
    for vendor in vendors:
        key = vendor["hash"]
        if key not in vendor_groups:
            vendor_groups[key] = vendor
            continue
        group = vendor_groups[key]
        if vendor["scope"] == "public" or (vendor["current_cycle"] and not group["current_cycle"]):
            vendor["sales"] = group["sales"] + vendor["sales"]
            vendor_groups[key] = vendor
        else:
            group["sales"].extend(vendor["sales"])

    for vendor in vendor_groups.values():
        sale_groups = {}
        for sale in vendor["sales"]:
            key = (sale["index"], sale["item_hash"], sale["quantity"],
                   tuple((cost["item_hash"], cost["quantity"]) for cost in sale["costs"]),
                   sale["reset_day"], sale["freshness"])
            if key not in sale_groups:
                sale_groups[key] = sale
            else:
                group = sale_groups[key]
                group["class_variants"] = sorted(set(group["class_variants"] + sale["class_variants"]))
                if sale["scope"] == "public" or (sale["current_cycle"] and not group["current_cycle"]):
                    sale["class_variants"] = group["class_variants"]
                    sale_groups[key] = sale
        vendor["sales"] = sorted(sale_groups.values(), key=lambda sale: (sale["index"] is None, sale["index"] or 0,
                                                                    sale["item_hash"]))
    return {"schema_version": 1, "generated_at": now.isoformat(), "reset_day": current_day.isoformat(),
            "sources": sources, "activities": list(activity_groups.values()), "vendors": list(vendor_groups.values())}


def build_public_home(now: datetime, locale: str = "es") -> dict:
    observations = _latest_observations()
    with Store(_database_url()) as store:
        cache = {}

        def label(capture_id, language, table, key):
            cache_key = (capture_id, language, table, str(key))
            if cache_key not in cache:
                cache[cache_key] = _manifest_label(store, *cache_key)
            return cache[cache_key]

        return project_public_home(observations, now, locale, label)
