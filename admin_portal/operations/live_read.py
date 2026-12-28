"""Read one persisted reset cycle for the administration portal."""

from datetime import date

from .models import LiveCycle, LiveObservation


def live_day(day: date | None = None) -> dict | None:
    cycles = LiveCycle.objects
    cycle = cycles.filter(reset_day=day).first() if day else cycles.order_by("-reset_day").first()
    if cycle is None:
        return None
    observations = list(LiveObservation.objects.filter(cycle=cycle).prefetch_related(
        "activities", "vendors__inventory_version").order_by("source", "scope_key"))
    activities, vendors, sources = [], [], {}
    for observation in observations:
        key = f"{observation.source}:{observation.scope_key}"
        previous = None
        if observation.status != "published":
            previous = LiveObservation.objects.filter(
                source=observation.source, scope_key=observation.scope_key, status="published",
                cycle__reset_day__lt=cycle.reset_day,
            ).select_related("cycle").order_by("-cycle__reset_day").first()
        sources[key] = {
            "sha256": observation.original_sha256, "observed_at": observation.published_at,
            "freshness": observation.freshness, "status": observation.status,
            "scope": observation.scope_key, "observation_id": observation.pk,
            "error": observation.last_error, "attempts": observation.attempts,
            "last_valid_at": previous.published_at if previous else None,
            "last_valid_day": previous.cycle.reset_day if previous else None,
            "last_valid_age_days": (cycle.reset_day - previous.cycle.reset_day).days if previous else None,
        }
        by_milestone = {}
        for row in observation.activities.all():
            milestone = by_milestone.setdefault(row.milestone_hash or row.activity_hash, {
                "hash": row.milestone_hash or row.activity_hash,
                "name": row.milestone_hash or row.activity_hash, "name_missing": True,
                "activity_hashes": [], "activities": [],
                "start_date": observation.declared_dates.get(row.milestone_hash, {}).get("startDate"),
                "end_date": observation.declared_dates.get(row.milestone_hash, {}).get("endDate"),
                "scope": observation.scope_key, "class_type": row.class_type,
                "definition_table": "DestinyMilestoneDefinition" if row.milestone_hash else "DestinyActivityDefinition",
            })
            if row.activity_hash:
                milestone["activity_hashes"].append(row.activity_hash)
                milestone["activities"].append({"hash": row.activity_hash, "name": row.activity_hash, "name_missing": True})
        activities.extend(by_milestone.values())
        for vendor in observation.vendors.all():
            vendors.append({
                "hash": vendor.vendor_hash, "enabled": vendor.enabled,
                "next_refresh_date": vendor.next_refresh_at if vendor.next_refresh_at and vendor.next_refresh_at.year >= 1970 else None,
                "location_index": vendor.location_index,
                "scope": observation.scope_key, "source": observation.source,
                "sale_items": [{
                    "index": sale.vendor_sale_index, "item_hash": sale.item_hash,
                    "quantity": sale.quantity,
                    "costs": [{"item_hash": str(cost.get("itemHash", "")), "quantity": cost.get("quantity")}
                              for cost in sale.costs],
                } for sale in vendor.sales.all()],
            })
    for source in ("milestones", "vendors"):
        key = f"{source}:public"
        if key not in sources:
            previous = LiveObservation.objects.filter(
                source=source, scope_key="public", status="published",
                cycle__reset_day__lt=cycle.reset_day,
            ).select_related("cycle").order_by("-cycle__reset_day").first()
            sources[key] = {
                "status": "missing", "scope": "public", "sha256": "", "observed_at": None,
                "last_valid_at": previous.published_at if previous else None,
                "last_valid_age_days": (cycle.reset_day - previous.cycle.reset_day).days if previous else None,
            }
    latest = max((row.published_at for row in observations if row.published_at), default=None)
    capture_id = next((row.manifest_capture_id for row in observations if row.manifest_capture_id), None)
    return {
        "sample": False, "reset_day": cycle.reset_day, "observed_at": latest,
        "manifest_capture_id": capture_id, "sources": sources,
        "activities": activities, "vendors": vendors,
        "observations": observations,
        "any_confirmed": any(row.freshness == "confirmed_current" for row in observations if row.status == "published"),
    }
