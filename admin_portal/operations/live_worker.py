"""Schedule and dispatch daily live captures outside the HTTP process."""

from datetime import datetime, time, timedelta, timezone

from django.db import transaction

from .agenda_admin import alert_mismatches
from .live_capture import reset_day, run_cycle
from .models import LiveCaptureRequest, LiveCaptureSchedule, LiveObservation, NotificationDelivery
from .notifications import notify
from .open_data import export_after_capture
from .web_notice import notify_web


PENDING_REASONS = {
    "insufficient_space": "espacio libre por debajo de la reserva configurada",
    "account_unavailable": "cuenta Bungie no disponible; revisa la vinculación",
    "database_error": "error de base de datos al publicar; se reintenta cada minuto",
    "network_error": "fallo de conexión con Bungie",
    "http_error": "Bungie devuelve un error HTTP",
    "bungie_error": "Bungie rechaza la consulta o no ofrece una respuesta válida",
    "old_cycle": "Bungie todavía devuelve datos del ciclo anterior",
    "required_component_unavailable": "Bungie no ofrece un componente requerido",
    "invalid_json": "respuesta de Bungie no utilizable",
    "invalid_envelope": "respuesta de Bungie no utilizable",
    "unexpected_source_shape": "respuesta de Bungie con estructura inesperada",
    "response_too_large": "respuesta de Bungie supera el tamaño permitido",
}


def _alert_pending(day, instant):
    pending = LiveObservation.objects.filter(
        cycle__reset_day=day, scheduled_at__lte=instant - timedelta(hours=1),
    ).exclude(status="published", last_error="")
    for observation in pending:
        reason = PENDING_REASONS.get(observation.last_error, "causa no identificada; revisa el registro administrativo")
        notify(f"live.pending:{day}:{observation.source}:{observation.scope_key}",
               f"Datos vivos: {observation.source}/{observation.scope_key} sigue pendiente para {day} tras una hora. Causa: {reason}.",
               "low_space" if observation.last_error == "insufficient_space" else "failure")


def _alert_recovered(day):
    observations = list(LiveObservation.objects.filter(cycle__reset_day=day).values("source", "scope_key", "status", "last_error"))
    published = [row for row in observations if row["status"] == "published" and not row["last_error"]]
    keys = [f"live.pending:{day}:{row['source']}:{row['scope_key']}" for row in published]
    NotificationDelivery.objects.filter(event_key__in=keys, status__in=("pending", "failed")).update(
        status="cancelled", next_attempt_at=None,
    )
    if not observations or len(published) != len(observations):
        return
    if NotificationDelivery.objects.filter(event_key__in=keys, status="sent").exists():
        notify(f"live.recovered:{day}",
               f"Datos vivos: captura del {day} recuperada. {len(published)} fuentes publicadas.", "success")


# Last completed reading the website was told about. In memory: a restart only repeats one harmless notice.
_noticed = None


def _notice_web(day):
    global _noticed
    rows = list(LiveObservation.objects.filter(cycle__reset_day=day).values_list("status", "last_error", "published_at"))
    if not rows or any(status != "published" or error for status, error, _ in rows):
        return
    completed = max(published for _, _, published in rows)
    if completed != _noticed:
        notify_web()
        _noticed = completed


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
            unfinished = cycle.observations.exclude(status="published", last_error="").exists()
            request.status = "partial" if unfinished else "succeeded"
        request.processed_at = instant
        request.save(update_fields=["status", "error", "processed_at"])

    schedule, _ = LiveCaptureSchedule.objects.get_or_create(pk="live")
    day = reset_day(instant)
    start = datetime.combine(day, time(17, 1), timezone.utc)
    deadline = datetime.combine(day + timedelta(days=1), time(17), timezone.utc)
    if schedule.enabled and start <= instant < deadline:
        run_cycle(day, now=lambda: instant)
    if start <= instant < deadline:
        _notice_web(day)
        _alert_pending(day, instant)
        _alert_recovered(day)
        alert_mismatches(day)
        export_after_capture(day, instant)
