"""One-month public reset and observed-activity calendar."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, time, timezone


from django.db.models import Prefetch

from .public_db import public_store
from .models import LiveActivity, LiveObservation
from .public_definitions import Definitions
from .public_home import _manifest_label


def validate_month(month: str, now: datetime, first_month: str) -> tuple[int, int]:
    if len(month) != 7 or month[4] != "-" or not month[:4].isdecimal() or not month[5:].isdecimal():
        raise ValueError("invalid month")
    year, number = int(month[:4]), int(month[5:])
    if not 1 <= number <= 12:
        raise ValueError("invalid month")
    index = year * 12 + number
    if index < int(first_month[:4]) * 12 + int(first_month[5:]) or index > now.year * 12 + now.month + 12:
        raise ValueError("month out of range")
    return year, number


def _parsed(value):
    if not isinstance(value, str):
        return None
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return result if result.tzinfo else None
    except ValueError:
        return None


def project_calendar_month(month: str, observations, now: datetime, label) -> dict:
    year, number = int(month[:4]), int(month[5:])
    days = {}
    events = []
    rows = {row.cycle.reset_day.isoformat(): row for row in observations
            if row.source == "milestones" and row.scope_key == "public" and row.status == "published"}
    for day_number in range(1, monthrange(year, number)[1] + 1):
        day = date(year, number, day_number)
        key = day.isoformat()
        boundary = datetime.combine(day, time(17), timezone.utc)
        events.append({"kind": "daily_reset", "at": boundary.isoformat(), "day": key})
        if day.weekday() == 1:
            events.append({"kind": "weekly_reset", "at": boundary.isoformat(), "day": key})
        row = rows.get(key)
        if row is None:
            days[key] = {"status": "future" if boundary > now else "missing", "activities": []}
            continue
        activities = {}
        for activity in row.activities.all():
            hash = activity.milestone_hash or activity.activity_hash
            if hash and hash not in activities:
                table = "DestinyMilestoneDefinition" if activity.milestone_hash else "DestinyActivityDefinition"
                art = label(row.manifest_capture_id, "es", table, hash)
                activities[hash] = {"hash": hash, "name": art.get("name", hash),
                                    "observed_at": row.published_at.isoformat(),
                                    "freshness": row.freshness, "manifest_capture_id": row.manifest_capture_id}
        days[key] = {"status": "observed", "observed_at": row.published_at.isoformat(),
                     "freshness": row.freshness, "activities": list(activities.values())}
    latest = max(rows.values(), key=lambda row: row.cycle.reset_day, default=None)
    if latest is not None:
        for hash, dates in latest.declared_dates.items():
            if not isinstance(dates, dict):
                continue
            for field, kind in (("startDate", "activity_start"), ("endDate", "activity_end")):
                at = _parsed(dates.get(field))
                if at and at > now and at.strftime("%Y-%m") == month:
                    art = label(latest.manifest_capture_id, "es", "DestinyMilestoneDefinition", hash)
                    events.append({"kind": kind, "at": at.isoformat(), "day": at.date().isoformat(),
                                   "hash": hash, "name": art.get("name", hash),
                                   "observed_at": latest.published_at.isoformat(),
                                   "freshness": latest.freshness})
    return {"schema_version": 1, "month": month, "days": days, "events": events}


def build_public_calendar(month: str, locale: str, now: datetime) -> dict:
    if locale not in {"es", "en"}:
        raise ValueError("invalid locale")
    base = LiveObservation.objects.filter(source="milestones", scope_key="public", status="published")
    oldest = base.order_by("cycle__reset_day").values_list("cycle__reset_day", flat=True).first()
    first_month = oldest.strftime("%Y-%m") if oldest else now.strftime("%Y-%m")
    year, number = validate_month(month, now, first_month)
    first_day = date(year, number, 1)
    last_day = date(year, number, monthrange(year, number)[1])
    base = base.select_related("cycle").defer("coverage", "interactables")
    observations = list(base.filter(cycle__reset_day__range=(first_day, last_day)).prefetch_related(
        Prefetch("activities", LiveActivity.objects.defer("data").order_by("pk"))))
    latest = base.order_by("-cycle__reset_day").first()
    if latest and all(latest.id != row.id for row in observations):
        observations.append(latest)
    with public_store() as store:
        definitions = Definitions(store)

        def label(capture_id, language, table, key):
            return _manifest_label(definitions, capture_id, locale, table, key)

        result = definitions.resolve(lambda: project_calendar_month(month, observations, now, label))
    result["first_month"] = first_month
    max_index = now.year * 12 + now.month + 12
    result["last_month"] = f"{(max_index - 1) // 12:04d}-{(max_index - 1) % 12 + 1:02d}"
    return result
