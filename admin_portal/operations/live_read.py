"""Read one persisted reset cycle for the administration portal."""

from datetime import date

from .models import LiveCycle, LiveObservation


def live_day(day: date | None = None) -> dict | None:
    cycles = LiveCycle.objects
    cycle = cycles.filter(reset_day=day).first() if day else cycles.order_by("-reset_day").first()
    if cycle is None:
        return None
    observations = list(LiveObservation.objects.filter(cycle=cycle).prefetch_related(
        "activities", "vendors__sales").order_by("source", "scope_key"))
    activities, vendors, sources = [], [], {}
    for observation in observations:
        key = f"{observation.source}:{observation.scope_key}"
        sources[key] = {
            "sha256": observation.original_sha256, "observed_at": observation.published_at,
            "freshness": observation.freshness, "status": observation.status,
            "scope": observation.scope_key, "observation_id": observation.pk,
            "error": observation.last_error, "attempts": observation.attempts,
        }
        by_milestone = {}
        for row in observation.activities.all():
            milestone = by_milestone.setdefault(row.milestone_hash or row.activity_hash, {
                "hash": row.milestone_hash or row.activity_hash,
                "activity_hashes": [], "start_date": observation.declared_dates.get(row.milestone_hash, {}).get("startDate"),
                "end_date": observation.declared_dates.get(row.milestone_hash, {}).get("endDate"),
                "scope": observation.scope_key, "class_type": row.class_type,
            })
            if row.activity_hash:
                milestone["activity_hashes"].append(row.activity_hash)
        activities.extend(by_milestone.values())
        for vendor in observation.vendors.all():
            vendors.append({
                "hash": vendor.vendor_hash, "enabled": vendor.enabled,
                "next_refresh_date": vendor.next_refresh_at, "location_index": vendor.location_index,
                "scope": observation.scope_key, "source": observation.source,
                "sale_items": [{
                    "index": sale.vendor_sale_index, "item_hash": sale.item_hash,
                    "quantity": sale.quantity,
                    "costs": [{"item_hash": str(cost.get("itemHash", "")), "quantity": cost.get("quantity")}
                              for cost in sale.costs],
                } for sale in vendor.sales.all()],
            })
    latest = max((row.published_at for row in observations if row.published_at), default=None)
    capture_id = next((row.manifest_capture_id for row in observations if row.manifest_capture_id), None)
    return {
        "sample": False, "reset_day": cycle.reset_day, "observed_at": latest,
        "manifest_capture_id": capture_id, "sources": sources,
        "activities": activities, "vendors": vendors,
        "observations": observations,
    }
