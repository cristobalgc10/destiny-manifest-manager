import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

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


class JobRequest(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=16, choices=[("poll", "Poll"), ("verify", "Verify")])
    status = models.CharField(max_length=16, default="queued")
    request_key = models.CharField(max_length=128, unique=True)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    requested_at = models.DateTimeField(auto_now_add=True)
    due_at = models.DateTimeField()
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    result = models.JSONField(default=dict)
    error = models.TextField(blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)

    @property
    def duration(self):
        if self.started_at is None:
            return None
        end = self.finished_at or (timezone.now() if self.status == "running" else None)
        return timedelta(seconds=max(0, int((end - self.started_at).total_seconds()))) if end else None

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["kind"], condition=Q(status__in=["queued", "running"]), name="one_active_job_per_kind")
        ]


class TelegramSettings(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1)
    enabled = models.BooleanField(default=False)
    chat_id = models.CharField(max_length=128, blank=True)
    token_ciphertext = models.TextField(blank=True)
    alert_failure = models.BooleanField(default=True)
    alert_interruption = models.BooleanField(default=True)
    alert_low_space = models.BooleanField(default=True)
    alert_success = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)


class NotificationDelivery(models.Model):
    event_key = models.CharField(max_length=200, primary_key=True)
    kind = models.CharField(max_length=32)
    message = models.TextField()
    status = models.CharField(max_length=16, default="pending")
    attempts = models.PositiveSmallIntegerField(default=0)
    next_attempt_at = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)


class LoginAttempt(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    failures = models.PositiveSmallIntegerField(default=0)
    first_at = models.DateTimeField()
    blocked_until = models.DateTimeField(null=True, blank=True)


class BungieDiagnosticRun(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    report = models.JSONField()
