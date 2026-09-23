from django.conf import settings
from django.db import models

from .scheduling import ScheduleSpec


class ManifestSchedule(models.Model):
    id = models.CharField(primary_key=True, max_length=32, default="manifest")
    enabled = models.BooleanField(default=True)
    timezone = models.CharField(max_length=64, default="UTC")
    mode = models.CharField(max_length=16, default="hourly")
    interval_hours = models.PositiveSmallIntegerField(default=1)
    minute = models.PositiveSmallIntegerField(default=17)
    local_times = models.JSONField(default=list)
    weekdays = models.JSONField(default=list)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def as_spec(self) -> ScheduleSpec:
        return ScheduleSpec(
            enabled=self.enabled,
            timezone=self.timezone,
            mode=self.mode,
            interval_hours=self.interval_hours,
            minute=self.minute,
            times=tuple(self.local_times),
            weekdays=tuple(self.weekdays),
        )


class AuditEvent(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=64)
    details = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
