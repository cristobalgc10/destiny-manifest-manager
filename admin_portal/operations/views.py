from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.shortcuts import redirect
from django.http import Http404
from django.utils import timezone
from django.views.decorators.http import require_POST
from uuid import uuid4

from .catalog import capture_list, dashboard_data, run_detail, run_history
from .forms import ScheduleForm
from .jobs import enqueue
from .models import AuditEvent, JobRequest, ManifestSchedule
from .scheduling import next_occurrence


@login_required
def dashboard(request):
    if not request.user.is_staff:
        raise PermissionDenied
    data = dashboard_data()
    schedule = ManifestSchedule.objects.get(pk="manifest")
    data["next_run"] = next_occurrence(schedule.as_spec(), timezone.now())
    data["last_checked_at"] = schedule.last_checked_at
    data["jobs"] = JobRequest.objects.order_by("-requested_at")[:10]
    return render(request, "operations/dashboard.html", data)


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
    return render(request, "operations/schedule.html", {
        "form": form, "next_run": next_occurrence(schedule.as_spec(), timezone.now()),
    })
