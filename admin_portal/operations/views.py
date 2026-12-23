from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.shortcuts import redirect
from django.http import FileResponse, Http404, HttpResponse
from django.core.paginator import Paginator
from django.utils import timezone
from django.views.decorators.http import require_POST
from pathlib import Path
from uuid import uuid4
import json
import os
import re
from datetime import date, datetime, time, timedelta, timezone as utc_timezone

from .agenda_admin import agenda_report
from .catalog import capture_list, dashboard_data, run_detail, run_history
from .explorer import capture_context, capture_changes, comparison, definition
from .search import search_definitions
from .forms import ScheduleForm, TelegramForm
from .jobs import enqueue
from .live_capture import reset_day
from .live_labels import enrich_preview
from .live_preview import PreviewError, load_preview
from .live_read import live_day
from .live_archive import read_original
from .models import AuditEvent, JobRequest, LiveCaptureRequest, LiveCaptureSchedule, LiveObservation, ManifestSchedule, TelegramSettings
from .notifications import save_telegram_settings, send_test_message
from .scheduling import next_occurrence


def brand_image(request):
    image = Path(__file__).resolve().parent / "assets" / "universo-destiny-ivory-gold.png"
    response = FileResponse(image.open("rb"), content_type="image/png")
    response["Cache-Control"] = "public, max-age=86400"
    return response


@login_required
def dashboard(request):
    if not request.user.is_staff:
        raise PermissionDenied
    data = dashboard_data()
    schedule = ManifestSchedule.objects.get(pk="manifest")
    data["next_run"] = next_occurrence(schedule.as_spec(), timezone.now())
    data["last_checked_at"] = schedule.last_checked_at
    data["jobs"] = JobRequest.objects.select_related("requested_by").order_by("-requested_at")[:5]
    return render(request, "operations/dashboard.html", data)


@login_required
def jobs_page(request):
    if not request.user.is_staff:
        raise PermissionDenied
    jobs = JobRequest.objects.select_related("requested_by").order_by("-requested_at")
    page = Paginator(jobs, 20).get_page(request.GET.get("page"))
    return render(request, "operations/jobs.html", {"page": page})


def _live_page(request, template, with_labels=False):
    if not request.user.is_staff:
        raise PermissionDenied
    day = None
    if request.GET.get("day"):
        try:
            day = date.fromisoformat(request.GET["day"])
        except ValueError:
            raise Http404
    preview = live_day(day)
    if preview is None and day is not None:
        return render(request, template, {"live_missing": day, "schedule": LiveCaptureSchedule.objects.filter(pk="live").first()})
    listing_page = None
    vendor_filter = ""
    try:
        preview = preview or load_preview()
        if not preview["sample"]:
            if template.endswith("live_vendors.html"):
                vendor_filter = request.GET.get("vendor", "").strip()
                if vendor_filter and not re.fullmatch(r"[0-9]{1,20}", vendor_filter):
                    raise Http404
                preview["vendors_total"] = len(preview["vendors"])
                rows = [row for row in preview["vendors"] if row["hash"] == vendor_filter] if vendor_filter else preview["vendors"]
                listing_page = Paginator(rows, 5).get_page(request.GET.get("page"))
                preview["vendors"] = list(listing_page.object_list)
            elif template.endswith("live_activities.html"):
                preview["activities_total"] = len(preview["activities"])
                listing_page = Paginator(preview["activities"], 40).get_page(request.GET.get("page"))
                preview["activities"] = list(listing_page.object_list)
        if with_labels:
            preview = enrich_preview(preview)
    except PreviewError as exc:
        return render(request, template, {"preview_error": str(exc)})
    if preview["sample"]:
        seen = {}
        for observation in reversed(preview["observations"]):
            source = observation["source"]
            observation["content_changed"] = (seen[source] != observation["sha256"]) if source in seen else None
            seen[source] = observation["sha256"]
    return render(request, template, {"preview": preview, "listing_page": listing_page, "vendor_filter": vendor_filter,
                                      "schedule": LiveCaptureSchedule.objects.filter(pk="live").first() if not preview["sample"] else None})


@login_required
@require_POST
def live_capture_request(request):
    if not request.user.is_staff:
        raise PermissionDenied
    capture = LiveCaptureRequest.objects.create(requested_by=request.user)
    AuditEvent.objects.create(actor=request.user, action="live.capture.requested", details={"id": str(capture.id)})
    return redirect("portal_live")


@login_required
@require_POST
def live_schedule_update(request):
    if not request.user.is_staff:
        raise PermissionDenied
    schedule, _ = LiveCaptureSchedule.objects.get_or_create(pk="live")
    schedule.enabled = request.POST.get("enabled") == "1"
    schedule.save(update_fields=["enabled", "updated_at"])
    AuditEvent.objects.create(actor=request.user, action="live.schedule.updated", details={"enabled": schedule.enabled})
    return redirect("portal_live")


@login_required
def live_original(request, observation_id):
    if not request.user.is_superuser:
        raise PermissionDenied
    observation = LiveObservation.objects.filter(pk=observation_id, status="published").first()
    if observation is None or not observation.original_sha256:
        raise Http404
    root = Path(os.getenv("DATA_DIR", "/data")) / "live-originals"
    try:
        body = read_original(root, observation.source, observation.scope_key, observation.original_sha256)
    except (OSError, ValueError):
        raise Http404
    response = HttpResponse(body, content_type="application/json; charset=utf-8")
    response["Cache-Control"] = "no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@login_required
def live_overview_page(request):
    return _live_page(request, "operations/live_overview.html")


@login_required
def live_activities_page(request):
    return _live_page(request, "operations/live_activities.html", with_labels=True)


@login_required
def live_vendors_page(request):
    return _live_page(request, "operations/live_vendors.html", with_labels=True)


@login_required
def live_agenda_page(request):
    if not request.user.is_staff:
        raise PermissionDenied
    day = reset_day(timezone.now())
    return render(request, "operations/live_agenda.html", {"day": day, "blocks": agenda_report(day)})


@login_required
def live_history_page(request):
    return _live_page(request, "operations/live_history.html")


@login_required
@require_POST
def request_action(request, kind):
    if not request.user.is_staff:
        raise PermissionDenied
    if kind not in {"poll", "verify"}:
        raise Http404
    key = request.POST.get("request_key") or str(uuid4())
    job = enqueue(kind, request.user, request_key=key)
    AuditEvent.objects.create(actor=request.user, action=f"job.{kind}.requested", details={"job_id": str(job.id)})
    return redirect("portal_dashboard")


@login_required
def captures_page(request):
    if not request.user.is_staff:
        raise PermissionDenied
    return render(request, "operations/captures.html", {"captures": capture_list()})


@login_required
def run_page(request, run_id):
    if not request.user.is_staff:
        raise PermissionDenied
    detail = run_detail(run_id)
    if detail is None:
        raise Http404
    return render(request, "operations/run.html", detail)


@login_required
def runs_page(request):
    if not request.user.is_staff:
        raise PermissionDenied
    try:
        page = max(1, int(request.GET.get("page", "1")))
    except ValueError:
        raise Http404
    runs, has_next = run_history(page)
    return render(request, "operations/runs.html", {
        "runs": runs, "page": page, "previous_page": page - 1,
        "next_page": page + 1, "has_next": has_next,
    })


def _positive_id(value):
    try:
        number = int(value)
        if number > 0:
            return number
    except (TypeError, ValueError):
        pass
    raise Http404


def _capture(request, parameter="capture"):
    requested = request.GET.get(parameter)
    context = capture_context(_positive_id(requested) if requested else None)
    if requested and context is None:
        raise Http404
    return context


def _locale(request, context):
    requested = request.GET.get("locale")
    locales = context["locales"]
    locale = requested or ("es" if "es" in locales else locales[0] if locales else "")
    if requested and requested not in locales:
        raise Http404
    return locale


@login_required
def explore_page(request):
    if not request.user.is_staff:
        raise PermissionDenied
    context = _capture(request)
    if context is None:
        return render(request, "operations/explore.html", {"captures": capture_list(), "rows": []})
    locale = _locale(request, context)
    type_name = request.GET.get("type", "")
    query = request.GET.get("q", "")
    cursor_type = request.GET.get("cursor_type")
    cursor_key = request.GET.get("cursor_key")
    cursor = (cursor_type, cursor_key) if cursor_type is not None and cursor_key is not None else None
    try:
        rows = search_definitions(locale, context["capture"]["id"], query, type_name, 51, cursor) if locale else []
    except ValueError:
        raise Http404
    has_next = len(rows) > 50
    rows = rows[:50]
    next_cursor = (rows[-1]["type"], rows[-1]["key"]) if has_next else None
    return render(request, "operations/explore.html", {
        **context, "captures": capture_list(), "locale": locale, "type_filter": type_name,
        "query": query, "rows": rows, "next_cursor": next_cursor,
    })


@login_required
def definition_page(request):
    if not request.user.is_staff:
        raise PermissionDenied
    context = _capture(request)
    if context is None:
        raise Http404
    locale = _locale(request, context)
    type_name, key = request.GET.get("type", ""), request.GET.get("key", "")
    if not locale or not type_name or not key:
        raise Http404
    row = definition(locale, context["capture"]["id"], type_name, key)
    if row is None:
        raise Http404
    return render(request, "operations/definition.html", {
        **context, "locale": locale, "type_name": type_name, "key": key,
        "body_json": json.dumps(row["body"], ensure_ascii=False, indent=2),
        "columns_json": json.dumps(row["columns"], ensure_ascii=False, indent=2),
        "digest": row["digest"],
    })


@login_required
def compare_page(request):
    if not request.user.is_staff:
        raise PermissionDenied
    if not request.GET.get("old") or not request.GET.get("new"):
        raise Http404
    old_context = _capture(request, "old")
    new_context = _capture(request, "new")
    if old_context is None or new_context is None:
        raise Http404
    locale = request.GET.get("locale", "")
    type_name, key = request.GET.get("type", ""), request.GET.get("key", "")
    if not locale or not type_name or not key or locale not in (set(old_context["locales"]) | set(new_context["locales"])):
        raise Http404
    result = comparison(locale, old_context["capture"]["id"], new_context["capture"]["id"], type_name, key)
    if result["old"] is None and result["new"] is None:
        raise Http404
    return render(request, "operations/compare.html", {
        **result, "locale": locale, "type_name": type_name, "key": key,
        "old_capture": old_context["capture"], "new_capture": new_context["capture"],
    })


@login_required
def changes_page(request):
    if not request.user.is_staff:
        raise PermissionDenied
    context = _capture(request)
    if context is None:
        raise Http404
    locale = request.GET.get("locale", "")
    kind = request.GET.get("kind", "")
    if locale and locale not in context["locales"]:
        raise Http404
    if kind not in {"", "added", "modified", "removed", "reappeared"}:
        raise Http404
    page = _positive_id(request.GET.get("page", "1"))
    rows, has_next = capture_changes(context["capture"]["id"], locale, kind, page)
    return render(request, "operations/changes.html", {
        **context, "rows": rows, "locale": locale, "kind": kind,
        "page": page, "previous_page": page - 1, "next_page": page + 1, "has_next": has_next,
    })


@login_required
def schedule_page(request):
    if not request.user.is_staff:
        raise PermissionDenied
    schedule = ManifestSchedule.objects.get(pk="manifest")
    if request.method == "POST":
        form = ScheduleForm(request.POST)
        if form.is_valid():
            values = form.cleaned_data
            previous = {"enabled": schedule.enabled, "timezone": schedule.timezone, "mode": schedule.mode,
                        "interval_hours": schedule.interval_hours, "minute": schedule.minute,
                        "times": schedule.local_times, "weekdays": schedule.weekdays}
            schedule.enabled = values["enabled"]
            schedule.timezone = values["timezone"]
            schedule.mode = values["mode"]
            schedule.interval_hours = values["interval_hours"]
            schedule.minute = values["minute"]
            schedule.local_times = values["times_list"]
            schedule.weekdays = values["weekdays_list"]
            schedule.save()
            AuditEvent.objects.create(actor=request.user, action="schedule.changed", details={
                "previous": previous,
                "current": {"enabled": schedule.enabled, "timezone": schedule.timezone, "mode": schedule.mode,
                            "interval_hours": schedule.interval_hours, "minute": schedule.minute,
                            "times": schedule.local_times, "weekdays": schedule.weekdays},
            })
            return redirect("portal_schedule")
    else:
        form = ScheduleForm(initial={
            "enabled": schedule.enabled, "timezone": schedule.timezone, "mode": schedule.mode,
            "interval_hours": schedule.interval_hours, "minute": schedule.minute,
            "times": ",".join(schedule.local_times), "weekdays": [str(day) for day in schedule.weekdays],
        })
    live_schedule = LiveCaptureSchedule.objects.filter(pk="live").first()
    now = timezone.now().astimezone(utc_timezone.utc)
    live_next = datetime.combine(now.date(), time(17, 1), utc_timezone.utc)
    if live_next <= now:
        live_next += timedelta(days=1)
    return render(request, "operations/schedule.html", {
        "form": form, "next_run": next_occurrence(schedule.as_spec(), now),
        "schedule_enabled": schedule.enabled, "live_schedule": live_schedule,
        "live_next": live_next if live_schedule and live_schedule.enabled else None,
        "live_latest": LiveObservation.objects.filter(status="published").order_by("-published_at").first(),
    })


@login_required
def telegram_page(request):
    if not request.user.is_staff:
        raise PermissionDenied
    config = TelegramSettings.objects.filter(pk=1).first()
    if request.method == "POST":
        form = TelegramForm(request.POST)
        if form.is_valid():
            values = form.cleaned_data
            try:
                save_telegram_settings(**values)
            except (ValueError, KeyError) as exc:
                form.add_error(None, str(exc) if isinstance(exc, ValueError) else "Falta clave de cifrado")
            else:
                AuditEvent.objects.create(actor=request.user, action="telegram.changed", details={
                    "enabled": values["enabled"], "chat_id": values["chat_id"],
                    "alert_failure": values["alert_failure"],
                    "alert_interruption": values["alert_interruption"],
                    "alert_low_space": values["alert_low_space"],
                    "alert_success": values["alert_success"],
                })
                return redirect("portal_telegram")
    else:
        form = TelegramForm(initial={
            "enabled": config.enabled if config else False,
            "chat_id": config.chat_id if config else "",
            "alert_failure": config.alert_failure if config else True,
            "alert_interruption": config.alert_interruption if config else True,
            "alert_low_space": config.alert_low_space if config else True,
            "alert_success": config.alert_success if config else False,
        })
    return render(request, "operations/telegram.html", {
        "form": form, "configured": bool(config and config.token_ciphertext),
        "notifications_enabled": bool(config and config.enabled),
        "destination": config.chat_id if config else "",
    })


@login_required
@require_POST
def telegram_test(request):
    if not request.user.is_staff:
        raise PermissionDenied
    success = send_test_message()
    AuditEvent.objects.create(actor=request.user, action="telegram.test", details={"success": success})
    messages.success(request, "Mensaje enviado.") if success else messages.error(request, "No se pudo enviar el mensaje.")
    return redirect("portal_telegram")
