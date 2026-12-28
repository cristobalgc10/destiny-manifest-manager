import uuid
from datetime import timedelta
from typing import NamedTuple

from django.conf import settings
from django.db import models
from django.utils.functional import cached_property


class ItemCatalogEntry(models.Model):
    revision_id = models.BigIntegerField(primary_key=True)
    locale = models.TextField()
    key = models.TextField()
    name = models.TextField()
    item_type = models.PositiveSmallIntegerField()
    subtype = models.PositiveSmallIntegerField()
    tier = models.PositiveSmallIntegerField()
    tier_name = models.TextField()
    class_type = models.PositiveSmallIntegerField()
    damage_type = models.PositiveSmallIntegerField()
    slot = models.TextField()
    type_name = models.TextField()
    icon = models.TextField()
    image = models.TextField()

    class Meta:
        db_table = 'public_item_catalog'
        indexes = [models.Index(fields=['locale', 'item_type', 'name', 'key'], name='item_catalog_browse')]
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
    lock_level = models.PositiveSmallIntegerField(db_default=0)  # consecutive OTP locks; reset only by a valid code


class TOTPDevice(models.Model):
    """One TOTP authenticator per user; the secret is Fernet-encrypted at rest."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="totp_device")
    secret_encrypted = models.TextField()
    last_used_step = models.BigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class BungieDiagnosticRun(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
    report = models.JSONField()


class BungieAccount(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1)
    display_name = models.CharField(max_length=120, blank=True)
    membership_type = models.PositiveSmallIntegerField(null=True)
    membership_id = models.CharField(max_length=32, blank=True)
    characters = models.JSONField(default=dict)
    scopes = models.JSONField(default=list)
    client_secret_ciphertext = models.TextField(blank=True)
    access_ciphertext = models.TextField(blank=True)
    refresh_ciphertext = models.TextField(blank=True)
    access_expires_at = models.DateTimeField(null=True)
    refresh_expires_at = models.DateTimeField(null=True)
    refreshed_at = models.DateTimeField(null=True)
    status = models.CharField(max_length=24, default="disconnected")
    last_error = models.CharField(max_length=120, blank=True)


class LiveCaptureSchedule(models.Model):
    id = models.CharField(max_length=16, primary_key=True, default="live")
    enabled = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)


class LiveCaptureRequest(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    requested_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True)
    status = models.CharField(max_length=16, default="queued")
    error = models.CharField(max_length=160, blank=True)


class LiveCycle(models.Model):
    reset_day = models.DateField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)


class LiveObservation(models.Model):
    cycle = models.ForeignKey(LiveCycle, on_delete=models.PROTECT, related_name="observations")
    source = models.CharField(max_length=32)
    scope_key = models.CharField(max_length=32)
    status = models.CharField(max_length=24, default="pending")
    freshness = models.CharField(max_length=24, default="observed_unconfirmed")
    freshness_reason = models.CharField(max_length=160, blank=True)
    scheduled_at = models.DateTimeField(null=True)
    first_attempt_at = models.DateTimeField(null=True)
    last_attempt_at = models.DateTimeField(null=True)
    first_valid_at = models.DateTimeField(null=True)
    published_at = models.DateTimeField(null=True)
    next_attempt_at = models.DateTimeField(null=True)
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.CharField(max_length=160, blank=True)
    original_sha256 = models.CharField(max_length=64, blank=True)
    processor_version = models.PositiveSmallIntegerField(default=1)
    manifest_capture_id = models.PositiveBigIntegerField(null=True)
    declared_dates = models.JSONField(default=dict)
    coverage = models.JSONField(default=dict)
    # {class: [[hash, index], ...]} from the profile; NULL means not extracted.
    interactables = models.JSONField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["cycle", "source", "scope_key"], name="one_live_source_scope_per_day")]
        indexes = [models.Index(fields=["source", "scope_key", "-published_at"])]


class LivePublicationAudit(models.Model):
    observation = models.ForeignKey(LiveObservation, on_delete=models.PROTECT, related_name="publications")
    original_sha256 = models.CharField(max_length=64)
    published_at = models.DateTimeField()
    freshness = models.CharField(max_length=24)
    manifest_capture_id = models.PositiveBigIntegerField(null=True)


class Sale(NamedTuple):
    """One offer, as every reader sees it."""

    vendor_item_index: int
    vendor_sale_index: int
    item_hash: str
    quantity: int | None
    costs: list


class SaleList(tuple):
    """Offers in shop order. ``all()`` reads like the other relations of an observation."""

    def all(self):
        return self


class LiveInventoryVersion(models.Model):
    """The offers of a vendor, stored once for all the days that repeat them (ADR-0023)."""

    digest = models.CharField(max_length=64, unique=True)
    processor_version = models.PositiveSmallIntegerField()
    entries = models.JSONField(default=list)

    @cached_property
    def sales(self):
        return SaleList(sorted((Sale(*(entry[field] for field in Sale._fields)) for entry in self.entries),
                               key=lambda sale: sale.vendor_sale_index))


class LiveActivity(models.Model):
    observation = models.ForeignKey(LiveObservation, on_delete=models.CASCADE, related_name="activities")
    activity_hash = models.CharField(max_length=20)
    milestone_hash = models.CharField(max_length=20, blank=True)
    class_type = models.PositiveSmallIntegerField(null=True)
    data = models.JSONField(default=dict)

    class Meta:
        indexes = [models.Index(fields=["activity_hash", "observation"])]


class LiveVendor(models.Model):
    observation = models.ForeignKey(LiveObservation, on_delete=models.CASCADE, related_name="vendors")
    vendor_hash = models.CharField(max_length=20)
    enabled = models.BooleanField(null=True)
    location_index = models.IntegerField(null=True)
    next_refresh_at = models.DateTimeField(null=True)
    inventory_version = models.ForeignKey(LiveInventoryVersion, null=True, on_delete=models.PROTECT)

    @cached_property
    def sales(self):
        """Load many with prefetch_related("inventory_version")."""
        return self.inventory_version.sales if self.inventory_version else SaleList()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["observation", "vendor_hash"], name="one_live_vendor_per_observation")]
        indexes = [models.Index(fields=["vendor_hash", "observation"])]


class LiveSale(models.Model):
    """Copy of LiveInventoryVersion that nothing reads: it only allows going back to the previous release (ADR-0023)."""

    vendor = models.ForeignKey(LiveVendor, on_delete=models.CASCADE, related_name="+")
    vendor_item_index = models.IntegerField()
    vendor_sale_index = models.IntegerField(null=True)
    item_hash = models.CharField(max_length=20)
    quantity = models.IntegerField(null=True)
    costs = models.JSONField(default=list)
    override_next_refresh_at = models.DateTimeField(null=True)
    data = models.JSONField(default=dict)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["vendor", "vendor_sale_index"], name="one_live_vendor_sale_index")]
        indexes = [models.Index(fields=["item_hash", "vendor"]), models.Index(fields=["vendor_item_index", "vendor"])]
