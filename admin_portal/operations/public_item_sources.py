"""Evidence-ranked public acquisition hints for one Manifest item."""

from __future__ import annotations

import json
from datetime import date, datetime
from datetime import timedelta

from django.db.models import Prefetch, Q

from .live_capture import reset_day
from .models import LiveActivity, LiveObservation, LiveSale, LiveVendor
from .public_home import _manifest_label
from .public_vendor_availability import vendor_availability


def direct_reward_item(rewards: object, item_hash: str) -> bool:
    """Match explicit reward item hashes, never names or generic categories."""
    if isinstance(rewards, dict):
        items = rewards.get("rewardItems")
        if isinstance(items, list) and any(isinstance(item, dict) and str(item.get("itemHash")) == item_hash
                                           for item in items):
            return True
        return any(direct_reward_item(value, item_hash) for key, value in rewards.items() if key != "rewardItems")
    if isinstance(rewards, list):
        return any(direct_reward_item(value, item_hash) for value in rewards)
    return False


def visible_reward_item(activity: dict, item_hash: str) -> bool:
    for reward in activity.get("visibleRewards") or []:
        for item in reward.get("rewardItems") or [] if isinstance(reward, dict) else []:
            quantity = item.get("itemQuantity") if isinstance(item, dict) else None
            if (isinstance(quantity, dict) and str(quantity.get("itemHash")) == item_hash
                    and isinstance(quantity.get("quantity"), int) and quantity["quantity"] > 0):
                return True
    return False


def activity_reward_is_public(activity: dict, activity_hash: str,
                              public_hashes: set[str], item_hash: str) -> bool:
    return activity_hash in public_hashes and activity.get("isVisible") is not False and visible_reward_item(activity, item_hash)


def vendor_offer_url(vendor_hash: str, day: date) -> str:
    return f"/vendors/{vendor_hash}?day={day.isoformat()}"


def latest_vendor_sales(sales: list[dict]) -> list[dict]:
    latest = {}
    for sale in sales:
        key = (sale["vendor_hash"], sale["scope"], tuple(sale.get("class_variants") or []))
        latest[key] = max(latest.get(key, ""), sale["reset_day"])
    return [sale for sale in sales if sale["reset_day"] ==
            latest[(sale["vendor_hash"], sale["scope"], tuple(sale.get("class_variants") or []))]]


def project_item_sources(sales: list[dict], catalogs: list[dict], activities: list[dict],
                         collectible_source: str, current_day: date) -> list[dict]:
    result = []
    for sale in sales:
        result.append({"type": "observed_vendor", "certainty": "observed",
                       "current_cycle": sale["reset_day"] == current_day.isoformat(),
                       "source_scope": sale["scope"], "vendor_hash": sale["vendor_hash"],
                       "name": sale["vendor_name"], "url": sale.get("url") or "",
                       "index": sale["index"], "vendor_item_index": sale["vendor_item_index"],
                       "quantity": sale["quantity"], "costs": sale["costs"],
                       "class_variants": sale["class_variants"], "reset_day": sale["reset_day"],
                       "observed_at": sale["observed_at"],
                       "manifest_capture_id": sale["manifest_capture_id"],
                       "availability": sale.get("availability", {"status": "unknown"})})
    for catalog in catalogs:
        result.append({"type": "manifest_vendor_catalog", "certainty": "possible",
                       "vendor_hash": catalog["vendor_hash"], "name": catalog["name"],
                       "url": catalog.get("url") or "", "manifest_capture_id": catalog.get("manifest_capture_id")})
    for activity in activities:
        observed = activity["type"] == "observed_activity_reward"
        result.append({"type": activity["type"], "certainty": "observed_for_class" if observed else "possible",
                       "activity_hash": activity["activity_hash"], "name": activity["name"],
                       "url": activity.get("url") or "", "class_variants": activity.get("class_variants") or [],
                       "observed_at": activity.get("observed_at"), "reset_day": activity.get("reset_day"),
                       "manifest_capture_id": activity.get("manifest_capture_id")})
    if collectible_source:
        result.append({"type": "collectible_hint", "certainty": "hint", "text": collectible_source})
    return result


def _sale_candidates(store, item_hash: str, locale: str, now: datetime) -> list[dict]:
    current_day = reset_day(now)
    rows = (LiveSale.objects.filter(item_hash=item_hash, vendor__enabled=True,
                                    vendor__observation__status="published",
                                    vendor__observation__cycle__reset_day__gte=current_day - timedelta(days=30))
            .filter(Q(vendor__observation__source="vendors", vendor__observation__scope_key="public") |
                    Q(vendor__observation__source="character_vendors",
                      vendor__observation__scope_key__in=[f"class_{i}" for i in range(3)]))
            .select_related("vendor__observation__cycle").order_by("-vendor__observation__cycle__reset_day",
                                                       "vendor__vendor_hash", "vendor_sale_index"))
    candidates = []
    for sale in rows:
        vendor = sale.vendor
        observation = vendor.observation
        scope = "public" if observation.scope_key == "public" else "account"
        vendor_art = _manifest_label(store, observation.manifest_capture_id, locale,
                                     "DestinyVendorDefinition", vendor.vendor_hash)
        costs = []
        for cost in sale.costs if isinstance(sale.costs, list) else []:
            if not isinstance(cost, dict) or not isinstance(cost.get("itemHash"), int):
                continue
            label = _manifest_label(store, observation.manifest_capture_id, locale,
                                    "DestinyInventoryItemDefinition", cost["itemHash"])
            costs.append({"item_hash": str(cost["itemHash"]), "name": label["name"],
                          "icon": label["icon"], "quantity": cost.get("quantity")})
        candidates.append({"vendor_hash": vendor.vendor_hash, "vendor_name": vendor_art["name"],
                           "url": vendor_offer_url(vendor.vendor_hash, observation.cycle.reset_day),
                           "index": sale.vendor_sale_index,
                           "vendor_item_index": sale.vendor_item_index, "quantity": sale.quantity,
                           "costs": costs, "class_variants": ([int(observation.scope_key.removeprefix("class_"))]
                                                         if observation.scope_key.startswith("class_") else []),
                           "scope": scope, "reset_day": observation.cycle.reset_day.isoformat(),
                           "observed_at": observation.published_at.isoformat(),
                           "manifest_capture_id": observation.manifest_capture_id})
    candidates = latest_vendor_sales(candidates)
    if candidates:
        vendor_hashes = {sale['vendor_hash'] for sale in candidates}
        days = {date.fromisoformat(sale['reset_day']) for sale in candidates}
        observations = list(LiveObservation.objects.filter(status='published', cycle__reset_day__in=days)
                            .filter(Q(source='vendors', scope_key='public') |
                                    Q(source='character_vendors', scope_key__in=[f'class_{i}' for i in range(3)]))
                            .select_related('cycle').prefetch_related(Prefetch('vendors',
                                queryset=LiveVendor.objects.filter(vendor_hash__in=vendor_hashes))))
        availability = {(vendor_hash, day): vendor_availability(observations, vendor_hash, day)
                        for vendor_hash in vendor_hashes for day in days}
        for sale in candidates:
            sale['availability'] = availability[(sale['vendor_hash'], date.fromisoformat(sale['reset_day']))]
    return candidates


def _catalog_candidates(store, item_hash: str, locale: str, capture_id: int) -> list[dict]:
    rows = store.connection.execute(
        """SELECT p.key, r.body FROM presence p JOIN revision r ON r.id=p.revision_id
           WHERE p.locale=%s AND p.type='DestinyVendorDefinition'
             AND p.from_capture<=%s AND (p.until_capture IS NULL OR p.until_capture>%s)
             AND r.body->'itemList' @> %s::jsonb""",
        (locale, capture_id, capture_id, json.dumps([{"itemHash": int(item_hash)}])),
    ).fetchall()
    observed = set(LiveVendor.objects.filter(vendor_hash__in=[row["key"] for row in rows],
                                              observation__status="published")
                   .values_list("vendor_hash", flat=True))
    result = []
    for row in rows:
        if not any(isinstance(entry, dict) and str(entry.get("itemHash")) == item_hash
                   for entry in (row["body"].get("itemList") or [])):
            continue
        name = (row["body"].get("displayProperties") or {}).get("name") or row["key"]
        result.append({"vendor_hash": row["key"], "name": name,
                       "url": f"/vendors/{row['key']}" if row["key"] in observed else "",
                       "manifest_capture_id": capture_id})
    return result


def _activity_candidates(store, item_hash: str, locale: str, capture_id: int) -> list[dict]:
    result = []
    profile = (LiveObservation.objects.filter(source="profile", scope_key="profile", status="published")
               .select_related("cycle").order_by("-cycle__reset_day", "-published_at").first())
    if profile is not None:
        public = LiveActivity.objects.filter(observation__source="milestones",
                                             observation__scope_key="public",
                                             observation__status="published",
                                             observation__cycle__reset_day=profile.cycle.reset_day)
        public_hashes = {row.activity_hash: row.milestone_hash or row.activity_hash for row in public}
        public_activity_hashes = set(public_hashes)
        grouped = {}
        for activity in LiveActivity.objects.filter(observation=profile).exclude(activity_hash=""):
            if (not isinstance(activity.data, dict) or
                    not activity_reward_is_public(activity.data, activity.activity_hash,
                                                  public_activity_hashes, item_hash)):
                continue
            key = activity.activity_hash
            if key not in grouped:
                art = _manifest_label(store, profile.manifest_capture_id, locale,
                                      "DestinyActivityDefinition", key)
                grouped[key] = {"type": "observed_activity_reward", "activity_hash": key,
                                "name": art["name"],
                                "url": (f"/activities/{public_hashes[key]}?day={profile.cycle.reset_day.isoformat()}"
                                        if key in public_hashes else ""),
                                "class_variants": [], "observed_at": profile.published_at.isoformat(),
                                "reset_day": profile.cycle.reset_day.isoformat(),
                                "manifest_capture_id": profile.manifest_capture_id}
            if activity.class_type in (0, 1, 2) and activity.class_type not in grouped[key]["class_variants"]:
                grouped[key]["class_variants"].append(activity.class_type)
        result.extend(grouped.values())
    for table in ("DestinyActivityDefinition", "DestinyMilestoneDefinition"):
        rows = store.connection.execute(
            """SELECT p.key, r.body FROM presence p JOIN revision r ON r.id=p.revision_id
               WHERE p.locale=%s AND p.type=%s
                 AND p.from_capture<=%s AND (p.until_capture IS NULL OR p.until_capture>%s)
                 AND jsonb_path_exists(r.body->'rewards', '$.**.itemHash ? (@ == $wanted)',
                                       jsonb_build_object('wanted', %s::bigint))""",
            (locale, table, capture_id, capture_id, int(item_hash)),
        ).fetchall()
        for row in rows:
            if not direct_reward_item(row["body"].get("rewards"), item_hash):
                continue
            name = (row["body"].get("displayProperties") or {}).get("name") or row["key"]
            result.append({"type": "manifest_activity_reward", "activity_hash": row["key"],
                           "name": name, "url": "", "manifest_capture_id": capture_id})
    return result


def item_sources(store, hash: str, locale: str, capture_id: int, now: datetime,
                 collectible_source: str = "") -> list[dict]:
    return project_item_sources(_sale_candidates(store, hash, locale, now),
                                _catalog_candidates(store, hash, locale, capture_id),
                                _activity_candidates(store, hash, locale, capture_id),
                                collectible_source, reset_day(now))
