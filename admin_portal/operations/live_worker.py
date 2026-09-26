"""Schedule and dispatch daily live captures outside the HTTP process."""

from datetime import datetime, time, timedelta, timezone

from django.db import transaction

from .live_capture import reset_day, run_cycle
from .models import LiveCaptureRequest, LiveCaptureSchedule, LiveObservation
from .notifications import notify


def _alert_pending(day, instant):
    pending = LiveObservation.objects.filter(
        cycle__reset_day=day, status="pending", scheduled_at__lte=instant - timedelta(hours=1),
    )
    for observation in pending:
        notify(f"live.pending:{day}:{observation.source}:{observation.scope_key}",
               f"Datos vivos: {observation.source}/{observation.scope_key} sigue pendiente para {day} tras una hora.",
               "failure")


def tick(instant: datetime | None = None) -> None:
    instant = instant or datetime.now(timezone.utc)
    with transaction.atomic():
        request = LiveCaptureRequest.objects.select_for_update(skip_locked=True).filter(status__in=("queued", "running")).order_by("requested_at").first()
        if request:
            request.status = "running"
            request.save(update_fields=["status"])
    if request:
        try:
            cycle = run_cycle(reset_day(instant), now=lambda: instant, force=True)
        except Exception as exc:
            request.status = "failed"
            request.error = type(exc).__name__[:160]
        else:
            request.status = "partial" if cycle.observations.filter(status="pending").exists() else "succeeded"
        request.processed_at = instant
        request.save(update_fields=["status", "error", "processed_at"])

    schedule, _ = LiveCaptureSchedule.objects.get_or_create(pk="live")
    day = reset_day(instant)
    start = datetime.combine(day, time(17, 1), timezone.utc)
    deadline = datetime.combine(day + timedelta(days=1), time(17), timezone.utc)
    if schedule.enabled and start <= instant < deadline:
        run_cycle(day, now=lambda: instant)
    if start <= instant < deadline:
        _alert_pending(day, instant)
