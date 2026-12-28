"""Allowlisted public view of published activity and vendor observations."""

from __future__ import annotations

from datetime import date, datetime

from django.db.models import Func, IntegerField, Prefetch, prefetch_related_objects

from .public_db import public_store
from .live_capture import reset_day
from .models import LiveActivity, LiveObservation, LiveVendor
from .public_definitions import Definitions
from .public_vendor_availability import vendor_availability


SOURCE_SCOPES = (("milestones", "public"), ("vendors", "public"), ("profile", "profile"),
                 *(("character_vendors", f"class_{number}") for number in range(3)))
EDITORIAL_VENDORS = {"2190858386", "69482069", "307884248", "1990023985", "3361454721", "2255782930"}


def safe_media(path):
    if not isinstance(path, str) or not path.startswith(("/common/", "/img/")):
        return ""
    if ".." in path.split("/") or "\\" in path or "?" in path or "#" in path:
        return ""
    return f"https://www.bungie.net{path}"


def _latest_observations():
    """Latest published observation of each source, in SOURCE_SCOPES order and without its rows."""
    latest = (LiveObservation.objects.filter(status="published").select_related("cycle")
              .defer("coverage", "interactables").distinct("source", "scope_key")
              .order_by("source", "scope_key", "-cycle__reset_day", "-published_at"))
    found = {(row.source, row.scope_key): row for row in latest}
    return [found[pair] for pair in SOURCE_SCOPES if pair in found]


def _load_rows(observations, vendor_hashes=(), activities=True):
    """Attach the rows the projection reads, in a fixed order; what is left out is attached empty."""
    public = [row for row in observations if row.source != "profile"]
    account = [row for row in observations if row.source == "profile"]
    rows = LiveActivity.objects.order_by("pk") if activities else LiveActivity.objects.none()
    prefetch_related_objects(public, Prefetch("activities", rows.defer("data")))
    # The account sees every activity of the game, but only those that are public today are shown.
    hashes = {activity.activity_hash for row in public for activity in row.activities.all()} - {""}
    prefetch_related_objects(account, Prefetch("activities", rows.filter(activity_hash__in=hashes)))
    prefetch_related_objects(observations, Prefetch("vendors", LiveVendor.objects.filter(
        vendor_hash__in=vendor_hashes).order_by("pk").prefetch_related("inventory_version")))


def _vendors_with_sales(observations):
    # An empty list takes 8 bytes at most. Its stored size tells without decompressing the offers of every vendor.
    size = Func("inventory_version__entries", function="pg_column_size", output_field=IntegerField())
    return LiveVendor.objects.alias(size=size).filter(observation__in=observations, enabled=True, size__gt=8)


def _manifest_label(store, capture_id, locale, table, key):
    row = store.get(locale, table, str(key), capture_id) if capture_id else None
    display = (row or {}).get("body", {}).get("displayProperties", {})
    body = (row or {}).get("body", {})
    image = body.get("image") if table == "DestinyMilestoneDefinition" else body.get("pgcrImage")
    if table == "DestinyVendorDefinition":
        image = display.get("largeIcon") or body.get("displayProperties", {}).get("largeIcon")
    if table == "DestinyInventoryItemDefinition":
        image = body.get("screenshot")
    name = display.get("name") or str(key)
    locations = body.get("locations") if table == "DestinyVendorDefinition" else None
    mode_types = body.get("activityModeTypes") if table == "DestinyActivityDefinition" else None
    mode = ("pvp" if body.get("isPvP") is True or isinstance(mode_types, list) and 5 in mode_types and 7 not in mode_types
            else "pve" if isinstance(mode_types, list) and 7 in mode_types and 5 not in mode_types else "")
    return {"name": name, "name_missing": name == str(key),
            "icon": safe_media(display.get("icon")), "image": safe_media(image),
            "mode": mode,
            "subtitle": display.get("subtitle", "") if table == "DestinyVendorDefinition" else "",
            "location_options": [{"destination_hash": str(place.get("destinationHash", "")),
                                  "background": safe_media(place.get("backgroundImagePath"))}
                                 for place in locations if isinstance(place, dict)]
            if isinstance(locations, list) else []}


def project_public_home(observations, now: datetime, locale: str, label, counts=None,
                        sale_limit=8, row_limit=24) -> dict:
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
    profile_by_hash = {}
    for row in selected.values():
        if row.source == "profile":
            for activity in row.activities.all():
                if activity.activity_hash:
                    profile_by_hash.setdefault(activity.activity_hash, []).append((row, activity))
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
            if source == "profile":
                continue
            key = activity.milestone_hash or activity.activity_hash
            if not key:
                continue
            table = "DestinyMilestoneDefinition" if activity.milestone_hash else "DestinyActivityDefinition"
            dates = row.declared_dates.get(key, {}) if isinstance(row.declared_dates, dict) else {}
            decoration = label(row.manifest_capture_id, locale, table, key)
            if activity.milestone_hash and activity.activity_hash:
                activity_art = label(row.manifest_capture_id, locale, "DestinyActivityDefinition", activity.activity_hash)
                decoration["image"] = decoration.get("image") or activity_art.get("image", "")
                decoration["mode"] = activity_art.get("mode", "")
            visible_rewards = []
            modifiers = []
            for profile_row, profile_activity in profile_by_hash.get(activity.activity_hash, []):
                if profile_row.cycle.reset_day != row.cycle.reset_day:
                    continue
                payload = profile_activity.data if isinstance(profile_activity.data, dict) else {}
                if payload.get("isVisible") is False:
                    continue
                for reward in payload.get("visibleRewards", []):
                    for item in reward.get("rewardItems", []) if isinstance(reward, dict) else []:
                        quantity = item.get("itemQuantity", {}) if isinstance(item, dict) else {}
                        item_hash = quantity.get("itemHash") if isinstance(quantity, dict) else None
                        if isinstance(item_hash, int) and quantity.get("quantity", 0) > 0 and str(item_hash) not in {x["item_hash"] for x in visible_rewards}:
                            visible_rewards.append({"item_hash": str(item_hash), "scope": "account",
                                                    "class_variants": [profile_activity.class_type],
                                                    **label(profile_row.manifest_capture_id, locale,
                                                            "DestinyInventoryItemDefinition", item_hash)})
                modifiers.extend(str(value) for value in payload.get("modifierHashes", []) if isinstance(value, int))
            active_modifiers = []
            for modifier_hash in sorted(set(modifiers))[:12]:
                modifier_art = label(row.manifest_capture_id, locale, "DestinyActivityModifierDefinition", modifier_hash)
                if not modifier_art.get("name_missing"):
                    active_modifiers.append({"hash": modifier_hash, "name": modifier_art["name"],
                                             "icon": modifier_art.get("icon", "")})
            activities.append({"hash": key, "activity_hashes": [activity.activity_hash] if activity.activity_hash else [],
                               "class_variants": [activity.class_type] if activity.class_type is not None else [],
                               "start_date": dates.get("startDate"), "end_date": dates.get("endDate"),
                               "visible_rewards": visible_rewards[:8], "modifiers": active_modifiers,
                               **decoration, **origin})
        for vendor in row.vendors.all():
            sales = []
            all_sales = list(vendor.sales.all())
            for sale in all_sales[:sale_limit]:
                costs = [{"item_hash": str(cost["itemHash"]), "quantity": cost.get("quantity"),
                          **label(row.manifest_capture_id, locale, "DestinyInventoryItemDefinition", cost["itemHash"])}
                         for cost in sale.costs if isinstance(cost, dict) and isinstance(cost.get("itemHash"), int)]
                sales.append({"index": sale.vendor_sale_index, "item_hash": sale.item_hash,
                              "quantity": sale.quantity, "costs": costs,
                              "class_variants": [int(scope.removeprefix("class_"))] if scope.startswith("class_") else [],
                              "account_observed": scope != "public", **origin,
                              **label(row.manifest_capture_id, locale, "DestinyInventoryItemDefinition", sale.item_hash)})
            vendor_label = label(row.manifest_capture_id, locale, "DestinyVendorDefinition", vendor.vendor_hash)
            location_options = vendor_label.get("location_options", [])
            location = (location_options[vendor.location_index]
                        if isinstance(vendor.location_index, int) and 0 <= vendor.location_index < len(location_options)
                        else {})
            destination = location.get("destination_hash")
            location_name = (label(row.manifest_capture_id, locale, "DestinyDestinationDefinition", destination)
                             .get("name", "") if destination else "")
            vendors.append({"hash": vendor.vendor_hash, "enabled": vendor.enabled,
                            "location_index": vendor.location_index, "sale_count": len(all_sales), "sales": sales,
                            **{key: value for key, value in vendor_label.items() if key != "location_options"},
                            "background": location.get("background", ""), "location": location_name,
                            "location_scope": origin["scope"] if location_name else "",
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
            group["visible_rewards"] = list({reward["item_hash"]: reward for reward in
                                             group["visible_rewards"] + activity["visible_rewards"]}.values())[:8]
            group["modifiers"] = list({modifier["hash"]: modifier for modifier in
                                       group["modifiers"] + activity["modifiers"]}.values())[:12]
            group["image"] = group.get("image") or activity.get("image", "")
            group["mode"] = group.get("mode") or activity.get("mode", "")

    vendor_groups = {}
    for vendor in vendors:
        key = vendor["hash"]
        if key not in vendor_groups:
            vendor_groups[key] = vendor
            continue
        group = vendor_groups[key]
        if vendor["reset_day"] != group["reset_day"]:
            if vendor["reset_day"] > group["reset_day"]:
                vendor_groups[key] = vendor
            continue
        if vendor["scope"] == "public" or (vendor["current_cycle"] and not group["current_cycle"]):
            vendor["sales"] = group["sales"] + vendor["sales"]
            if not vendor["location"] and group["location"] and vendor["reset_day"] == group["reset_day"]:
                for field in ("location", "background", "location_index", "location_scope"):
                    vendor[field] = group[field]
            vendor_groups[key] = vendor
        else:
            group["sales"].extend(vendor["sales"])
            if not group["location"] and vendor["location"] and vendor["reset_day"] == group["reset_day"]:
                for field in ("location", "background", "location_index", "location_scope"):
                    group[field] = vendor[field]

    for vendor in vendor_groups.values():
        vendor['availability'] = vendor_availability(selected.values(), vendor['hash'],
                                                      date.fromisoformat(vendor['reset_day']))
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
                                                                    sale["item_hash"]))[:sale_limit]
    totals = counts or {"activities": len(activity_groups), "vendors": len(vendor_groups)}
    return {"schema_version": 2, "generated_at": now.isoformat(), "reset_day": current_day.isoformat(),
            "counts": totals, "sources": sources, "activities": list(activity_groups.values())[:row_limit],
            "vendors": list(vendor_groups.values())[:row_limit]}


def _project_loaded(observations, now, locale, **options):
    with public_store() as store:
        definitions = Definitions(store)

        def label(capture_id, language, table, key):
            return _manifest_label(definitions, capture_id, language, table, key)

        return definitions.resolve(lambda: project_public_home(observations, now, locale, label, **options))


def build_public_home(now: datetime, locale: str = "es") -> dict:
    observations = _latest_observations()
    _load_rows(observations, EDITORIAL_VENDORS)
    counts = {
        "activities": len({activity.milestone_hash for row in observations for activity in row.activities.all()} - {""}),
        "vendors": _vendors_with_sales(observations).values("vendor_hash").distinct().count(),
    }
    return _project_loaded(observations, now, locale, counts=counts)
