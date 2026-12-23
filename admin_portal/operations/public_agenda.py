"""Allowlisted public view of the agenda observed in the current cycle (ADR-0022)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

from django.db.models import F, Prefetch
from django.db.models.functions import JSONObject

from . import agenda
from .live_capture import reset_day
from .models import LiveActivity, LiveObservation, LiveVendor
from .public_db import public_orm, public_store
from .public_home import safe_media

ACTIVITY, VENDOR = "DestinyActivityDefinition", "DestinyVendorDefinition"
INTERACTABLE = "DestinyActivityInteractableDefinition"
# Public block name, in response order, and its key in agenda.resolve().
BLOCKS = {
    "raids": "raids", "dungeons": "dungeons", "featured": "featured", "grandmaster": "grandmaster",
    "crucible_weekly": "weekly", "crucible_daily": "daily", "iron_banner": "iron_banner", "trials": "trials",
    "partition": "partition", "simulation": "simulation", "altars": "altars", "wellspring": "wellspring",
    "terminal": "terminal", "nullification": "nullification", "lightfall": "lightfall",
    "witch_queen": "witch_queen", "xur": "xur",
}


def _definitions(store, capture_id, locale, table, keys, value="r.body"):
    """Read many definitions of one capture at once. `value` is a trusted SQL expression."""
    keys = sorted({str(key) for key in keys})
    if not keys or capture_id is None:
        return {}
    return {int(row["key"]): row["value"] for row in store.connection.execute(
        f"""SELECT p.key, {value} AS value FROM presence p JOIN revision r ON r.id=p.revision_id
            WHERE p.locale=%s AND p.type=%s AND p.key=ANY(%s)
              AND p.from_capture<=%s AND (p.until_capture IS NULL OR p.until_capture>%s)""",
        (locale, table, keys, capture_id, capture_id)).fetchall()}


def _item(table, key, body):
    display = body.get("displayProperties") or {}
    image = display.get("largeIcon") if table == VENDOR else body.get("pgcrImage")
    return {"hash": str(key), "name": display.get("name") or str(key), "image": safe_media(image)}


def read_cycle(day: date) -> tuple[dict, dict, dict]:
    """Inputs for resolve(), and the Manifest capture and observation time behind each table."""
    start = datetime.combine(day, time(17), timezone.utc)
    # Only the fields resolve() reads: the full entries are most of the cost of a request.
    fields = JSONObject(**{name: F(f"data__{name}") for name in ("activityHash", "isFocusedActivity", "challenges")})
    with public_orm():
        observations = list(LiveObservation.objects.filter(
            cycle__reset_day=day, status="published", source__in=("profile", "character_vendors"),
            published_at__gte=start, published_at__lt=start + timedelta(days=1),
        ).prefetch_related(
            Prefetch("activities", queryset=LiveActivity.objects.only("observation_id", "class_type").annotate(fields=fields)),
            Prefetch("vendors", queryset=LiveVendor.objects.only("observation_id", "vendor_hash", "enabled"))))
    for row in observations:
        for activity in row.activities.all():
            activity.data = activity.fields
    inputs = agenda.cycle_inputs(day, observations)
    # Each table is read from the Manifest capture its observations were made with.
    origin = {ACTIVITY: [row for row in observations if row.source == "profile"],
              VENDOR: [row for row in observations if row.source == "character_vendors"]}
    capture = {table: max((row.manifest_capture_id for row in rows if row.manifest_capture_id), default=None)
               for table, rows in origin.items()}
    observed = {table: min((row.published_at for row in rows), default=None) for table, rows in origin.items()}
    return inputs, capture, observed


def resolve_cycle(store, inputs: dict, capture: dict, locale: str) -> dict:
    # Malformed entries are kept in the inputs: resolve() counts them as an incomplete capture.
    seen = {entry["activityHash"] for group in inputs["activities"].values() for entry in group
            if type(entry.get("activityHash")) is int}
    types = _definitions(store, capture[ACTIVITY], locale, ACTIVITY, seen, "r.body->'activityTypeHash'")
    links = {int(key) for pairs in inputs["interactables"].values() for key, _ in pairs
             if key == agenda.PARTITION_LINK}
    targets = {(str(key), index): entry.get("activityHash")
               for key, body in _definitions(store, capture[ACTIVITY], locale, INTERACTABLE, links).items()
               for index, entry in enumerate(body.get("entries") or ())}
    return agenda.resolve(**inputs, types=types, targets=targets)


def _updating(block, bodies: dict, captured: bool) -> bool:
    """Whether the block waits for today's capture or for a Manifest that knows its activities."""
    if block.state == "absent":
        return False
    pending = block.hashes if block.state == "confirmed" else block.review
    return not captured or any(key not in bodies for key in pending if key != int(agenda.PARTITION_LINK))


def build_public_agenda(now: datetime, locale: str = "es") -> tuple[dict, datetime]:
    """Return the response body and the instant it stops being valid."""
    day = reset_day(now)
    valid_until = datetime.combine(day + timedelta(days=1), time(17), timezone.utc)
    inputs, capture, observed = read_cycle(day)
    with public_store() as store:
        resolved = resolve_cycle(store, inputs, capture, locale)
        bodies = {table: _definitions(store, capture[table], locale, table, {
            key for name, block in resolved.items() if (name == "xur") == (table == VENDOR)
            for key in (*block.hashes, *block.review)})
            for table in (ACTIVITY, VENDOR)}

    blocks = []
    for name, key in BLOCKS.items():
        block, table = resolved[key], VENDOR if key == "xur" else ACTIVITY
        blocks.append({
            "block": name, "state": block.state,
            "updating": _updating(block, bodies[table], observed[table] is not None),
            "observed_at": None if block.state == "no_data" else observed[table].isoformat(),
            "items": [_item(table, value, bodies[table].get(value, {})) for value in block.hashes]})
    return {"schema_version": 1, "scope": "account", "valid_until": valid_until.isoformat(),
            "blocks": blocks}, valid_until
