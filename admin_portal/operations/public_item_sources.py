"""Evidence-ranked public acquisition hints for one Manifest item."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from django.db.models import Prefetch
from manifest_manager.store import REWARD_ITEMS, VENDOR_ITEMS

from .live_capture import reset_day
from .models import LiveObservation, LiveVendor
from .public_definitions import Definitions
from .public_home import _manifest_label
from .public_vendor import IN_VENDOR_SOURCES, UNUSED_FIELDS
from .public_vendor_availability import vendor_availability

# Each vendor and class counts on the last day that it sold the item. The index live_version_items (migration
# 0013) finds the versions that sell it, and only the versions of those days are unfolded.
OBSERVED_SALES = """WITH shop AS (
      SELECT v.vendor_hash, v.inventory_version_id, o.scope_key, o.manifest_capture_id, o.published_at, c.reset_day,
        rank() OVER (PARTITION BY v.vendor_hash, o.scope_key ORDER BY c.reset_day DESC) AS age
      FROM operations_livevendor v
      JOIN operations_liveobservation o ON o.id=v.observation_id
      JOIN operations_livecycle c ON c.id=o.cycle_id
      WHERE v.inventory_version_id=ANY(ARRAY(SELECT id FROM operations_liveinventoryversion WHERE string_to_array(
          translate(jsonb_path_query_array(entries, '$[*].item_hash')::text, '[]" ', ''), ',') @> ARRAY[%(item)s]))
        AND v.enabled AND o.status='published' AND c.reset_day>=%(since)s
        AND (o.source='vendors' AND o.scope_key='public'
             OR o.source='character_vendors' AND o.scope_key IN ('class_0', 'class_1', 'class_2')))
    SELECT shop.*, e.vendor_sale_index, e.vendor_item_index, e.quantity, e.costs
    FROM shop JOIN operations_liveinventoryversion i ON i.id=shop.inventory_version_id,
      jsonb_to_recordset(i.entries) AS e(
        vendor_sale_index int, vendor_item_index int, item_hash text, quantity int, costs jsonb)
    WHERE shop.age=1 AND e.item_hash=%(item)s
    ORDER BY shop.reset_day DESC, shop.vendor_hash, e.vendor_sale_index, shop.scope_key<>'public', shop.scope_key"""

# What the account saw in the latest profile, only for the activities that were public that day.
OBSERVED_ACTIVITIES = """WITH profile AS (
      SELECT o.id, o.cycle_id, o.manifest_capture_id, o.published_at, c.reset_day
      FROM operations_liveobservation o JOIN operations_livecycle c ON c.id=o.cycle_id
      WHERE o.source='profile' AND o.scope_key='profile' AND o.status='published'
      ORDER BY c.reset_day DESC, o.published_at DESC LIMIT 1),
    today AS (
      SELECT DISTINCT ON (a.activity_hash) a.activity_hash, a.milestone_hash
      FROM profile JOIN operations_liveobservation o ON o.cycle_id=profile.cycle_id
      JOIN operations_liveactivity a ON a.observation_id=o.id
      WHERE o.source='milestones' AND o.scope_key='public' AND o.status='published' AND a.activity_hash<>''
      ORDER BY a.activity_hash, a.id DESC)
    SELECT a.activity_hash, a.class_type, a.data, COALESCE(NULLIF(today.milestone_hash, ''), a.activity_hash) AS page,
      profile.manifest_capture_id, profile.published_at, profile.reset_day
    FROM profile JOIN operations_liveactivity a ON a.observation_id=profile.id
    JOIN today ON today.activity_hash=a.activity_hash
    ORDER BY a.id"""

# Vendors that list the item and activities that reward it, through the two indexes of manifest_manager.store.
MANIFEST_MENTIONS = f"""WITH mention AS (
      SELECT id, type, key, body FROM revision
      WHERE type='DestinyVendorDefinition' AND locale IN ('es', 'en') AND locale=%(locale)s
        AND {VENDOR_ITEMS} @> ARRAY[%(item)s]
      UNION ALL
      SELECT id, type, key, body FROM revision
      WHERE type IN ('DestinyActivityDefinition', 'DestinyMilestoneDefinition') AND locale IN ('es', 'en')
        AND locale=%(locale)s AND {REWARD_ITEMS} @> ARRAY[%(item)s])
    SELECT m.type, m.key, m.body#>>'{{displayProperties,name}}' AS name, EXISTS (
        SELECT 1 FROM operations_livevendor v JOIN operations_liveobservation o ON o.id=v.observation_id
        WHERE v.vendor_hash=m.key AND o.status='published') AS observed
    FROM mention m JOIN presence p ON p.revision_id=m.id
    WHERE p.from_capture<=%(capture)s AND (p.until_capture IS NULL OR p.until_capture>%(capture)s)
    ORDER BY m.type, m.key"""


def visible_reward_item(activity: object, item_hash: str) -> bool:
    if not isinstance(activity, dict) or activity.get("isVisible") is False:
        return False
    for reward in activity.get("visibleRewards") or []:
        for item in reward.get("rewardItems") or [] if isinstance(reward, dict) else []:
            quantity = item.get("itemQuantity") if isinstance(item, dict) else None
            if (isinstance(quantity, dict) and str(quantity.get("itemHash")) == item_hash
                    and isinstance(quantity.get("quantity"), int) and quantity["quantity"] > 0):
                return True
    return False


def vendor_offer_url(vendor_hash: str, day: date) -> str:
    return f"/vendors/{vendor_hash}?day={day.isoformat()}"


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


def _observed_sales(store, item_hash: str, now: datetime) -> list[dict]:
    sales = store.connection.execute(
        OBSERVED_SALES, {"item": item_hash, "since": reset_day(now) - timedelta(days=30)}).fetchall()
    if sales:
        vendors = LiveVendor.objects.filter(vendor_hash__in={sale["vendor_hash"] for sale in sales})
        observations = list(LiveObservation.objects.filter(IN_VENDOR_SOURCES, status="published",
                                                           cycle__reset_day__in={sale["reset_day"] for sale in sales})
                            .select_related("cycle").defer(*UNUSED_FIELDS)
                            .prefetch_related(Prefetch("vendors", queryset=vendors)))
        for sale in sales:
            sale["availability"] = vendor_availability(observations, sale["vendor_hash"], sale["reset_day"])
    return sales


def _sale_candidates(sales: list[dict], label) -> list[dict]:
    candidates = []
    for sale in sales:
        capture_id, scope = sale["manifest_capture_id"], sale["scope_key"]
        costs = []
        for cost in sale["costs"] if isinstance(sale["costs"], list) else []:
            if not isinstance(cost, dict) or not isinstance(cost.get("itemHash"), int):
                continue
            art = label(capture_id, "DestinyInventoryItemDefinition", cost["itemHash"])
            costs.append({"item_hash": str(cost["itemHash"]), "name": art["name"],
                          "icon": art["icon"], "quantity": cost.get("quantity")})
        candidates.append({"vendor_hash": sale["vendor_hash"],
                           "vendor_name": label(capture_id, "DestinyVendorDefinition", sale["vendor_hash"])["name"],
                           "url": vendor_offer_url(sale["vendor_hash"], sale["reset_day"]),
                           "index": sale["vendor_sale_index"], "vendor_item_index": sale["vendor_item_index"],
                           "quantity": sale["quantity"], "costs": costs,
                           "class_variants": [int(scope.removeprefix("class_"))] if scope.startswith("class_") else [],
                           "scope": "public" if scope == "public" else "account",
                           "reset_day": sale["reset_day"].isoformat(),
                           "observed_at": sale["published_at"].isoformat(),
                           "manifest_capture_id": capture_id, "availability": sale["availability"]})
    return candidates


def _observed_rewards(store, item_hash: str) -> list[dict]:
    return [row for row in store.connection.execute(OBSERVED_ACTIVITIES).fetchall()
            if visible_reward_item(row["data"], item_hash)]


def _activity_candidates(rewards: list[dict], label) -> list[dict]:
    grouped = {}
    for row in rewards:
        key, day = row["activity_hash"], row["reset_day"].isoformat()
        if key not in grouped:
            grouped[key] = {"type": "observed_activity_reward", "activity_hash": key,
                            "name": label(row["manifest_capture_id"], "DestinyActivityDefinition", key)["name"],
                            "url": f"/activities/{row['page']}?day={day}", "class_variants": [],
                            "observed_at": row["published_at"].isoformat(), "reset_day": day,
                            "manifest_capture_id": row["manifest_capture_id"]}
        if row["class_type"] in (0, 1, 2) and row["class_type"] not in grouped[key]["class_variants"]:
            grouped[key]["class_variants"].append(row["class_type"])
    return list(grouped.values())


def _manifest_mentions(store, item_hash: str, locale: str, capture_id: int) -> tuple[list[dict], list[dict]]:
    vendors, activities = [], []
    for row in store.connection.execute(
            MANIFEST_MENTIONS, {"item": item_hash, "locale": locale, "capture": capture_id}).fetchall():
        key, name = row["key"], row["name"] or row["key"]
        if row["type"] == "DestinyVendorDefinition":
            vendors.append({"vendor_hash": key, "name": name, "url": f"/vendors/{key}" if row["observed"] else "",
                            "manifest_capture_id": capture_id})
        else:
            activities.append({"type": "manifest_activity_reward", "activity_hash": key, "name": name, "url": "",
                               "manifest_capture_id": capture_id})
    return vendors, activities


def item_sources(store, hash: str, locale: str, capture_id: int, now: datetime,
                 collectible_source: str = "") -> list[dict]:
    sales, rewards = _observed_sales(store, hash, now), _observed_rewards(store, hash)
    catalogs, possible = _manifest_mentions(store, hash, locale, capture_id)
    definitions = Definitions(store)

    def label(observed_capture_id, table, key):
        return _manifest_label(definitions, observed_capture_id, locale, table, key)

    return definitions.resolve(lambda: project_item_sources(
        _sale_candidates(sales, label), catalogs, _activity_candidates(rewards, label) + possible,
        collectible_source, reset_day(now)))
