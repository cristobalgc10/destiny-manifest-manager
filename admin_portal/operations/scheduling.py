"""Pure schedule calculations. Persisted times are UTC; daily slots use local wall time."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


UTC = timezone.utc


@dataclass(frozen=True)
class ScheduleSpec:
    enabled: bool = True
    timezone: str = "UTC"
    mode: str = "hourly"
    interval_hours: int = 1
    minute: int = 17
    times: tuple[str, ...] = ()
    weekdays: tuple[int, ...] = ()


def _validated(schedule: ScheduleSpec) -> tuple[ZoneInfo, tuple[time, ...]]:
    try:
        zone = ZoneInfo(schedule.timezone)
    except ZoneInfoNotFoundError as exc:
        raise ValueError("Unknown time zone") from exc
    if schedule.mode not in {"hourly", "daily", "weekly"}:
        raise ValueError("Unknown schedule mode")
    if not 1 <= schedule.interval_hours <= 24 or not 0 <= schedule.minute <= 59:
        raise ValueError("Invalid hourly interval or minute")
    times = []
    for value in schedule.times:
        try:
            parsed = time.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Invalid local time") from exc
        if len(value) != 5 or parsed.second or parsed.microsecond:
            raise ValueError("Local time must be HH:MM")
        times.append(parsed)
    if schedule.mode in {"daily", "weekly"} and not times:
        raise ValueError("At least one local time is required")
    if schedule.mode == "weekly" and (not schedule.weekdays or any(day not in range(7) for day in schedule.weekdays)):
        raise ValueError("At least one weekday from 0 to 6 is required")
    return zone, tuple(sorted(set(times)))


def next_occurrence(schedule: ScheduleSpec, after_utc: datetime) -> datetime | None:
    """Return the first slot strictly after ``after_utc``; skip missing DST times."""
    if after_utc.tzinfo is None:
        raise ValueError("after_utc must be timezone-aware")
    after_utc = after_utc.astimezone(UTC)
    zone, times = _validated(schedule)
    if not schedule.enabled:
        return None
    if schedule.mode == "hourly":
        origin = datetime(1970, 1, 1, 0, schedule.minute, tzinfo=UTC)
        interval = timedelta(hours=schedule.interval_hours)
        steps = (after_utc - origin) // interval + 1
        return origin + steps * interval

    first_local_day = after_utc.astimezone(zone).date()
    candidates = []
    for offset in range(8):
        day = first_local_day + timedelta(days=offset)
        if schedule.mode == "weekly" and day.weekday() not in schedule.weekdays:
            continue
        for slot in times:
            local = datetime.combine(day, slot, tzinfo=zone).replace(fold=0)
            candidate = local.astimezone(UTC)
            round_trip = candidate.astimezone(zone)
            if round_trip.date() != day or round_trip.time().replace(tzinfo=None) != slot:
                continue
            if candidate > after_utc:
                candidates.append(candidate)
    return min(candidates) if candidates else None


def missed_once(schedule: ScheduleSpec, last_checked_at: datetime | None, now_utc: datetime) -> bool:
    """A restart queues at most one catch-up check, regardless of missed slots."""
    if not schedule.enabled:
        return False
    if last_checked_at is None:
        return True
    due = next_occurrence(schedule, last_checked_at)
    return due is not None and due <= now_utc.astimezone(UTC)
