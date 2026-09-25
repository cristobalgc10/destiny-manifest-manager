"""Schedule and dispatch daily live captures outside the HTTP process."""

from datetime import datetime, time, timezone

from django.db import transaction

from .live_capture import reset_day, run_cycle
from .models import LiveCaptureRequest, LiveCaptureSchedule


def tick(instant: datetime | None = None) -> None:
    instant = instant or datetime.now(timezone.utc)
    with transaction.atomic():
        request = LiveCaptureRequest.objects.select_for_update(skip_locked=True).filter(status__in=("queued", "running")).order_by("requested_at").first()
        if request:
            request.status = "running"
            request.save(update_fields=["status"])
    if request:
        try:
            run_cycle(reset_day(instant), now=lambda: instant, force=True)
        except Exception as exc:
            request.status = "failed"
            request.error = type(exc).__name__[:160]
        else:
            request.status = "succeeded"
        request.processed_at = instant
        request.save(update_fields=["status", "error", "processed_at"])

    schedule, _ = LiveCaptureSchedule.objects.get_or_create(pk="live")
    if schedule.enabled and instant.astimezone(timezone.utc).time() >= time(17, 1):
        run_cycle(reset_day(instant), now=lambda: instant)
