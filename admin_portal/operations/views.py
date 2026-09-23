from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.shortcuts import redirect
from django.utils import timezone

from .forms import ScheduleForm
from .models import AuditEvent, ManifestSchedule
from .scheduling import next_occurrence


@login_required
def dashboard(request):
    if not request.user.is_staff:
        raise PermissionDenied
    return render(request, "operations/dashboard.html")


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
