"""Durable, single-worker operational queue for the Manifest Manager."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import JobRequest, ManifestSchedule
from .scheduling import missed_once


def enqueue(kind: str, actor, requested_for: datetime | None = None, request_key: str | None = None) -> JobRequest:
    if kind not in {"poll", "verify"}:
        raise ValueError("Unknown job kind")
    if not request_key:
        raise ValueError("A request key is required")
    due_at = requested_for or timezone.now()
    if due_at.tzinfo is None:
        raise ValueError("Due time must be timezone-aware")
    existing = JobRequest.objects.filter(request_key=request_key).first()
    if existing:
        return existing
    pending = JobRequest.objects.filter(kind=kind, status__in=["queued", "running"]).first()
    if pending:
        return pending
    try:
        with transaction.atomic():
            return JobRequest.objects.create(kind=kind, requested_by=actor, due_at=due_at, request_key=request_key)
    except IntegrityError:
        existing = JobRequest.objects.filter(request_key=request_key).first()
        if existing:
            return existing
        pending = JobRequest.objects.filter(kind=kind, status__in=["queued", "running"]).first()
        if pending:
            return pending
        raise


def claim_next() -> JobRequest | None:
    with transaction.atomic():
        job = (JobRequest.objects.select_for_update(skip_locked=True)
               .filter(status="queued", due_at__lte=timezone.now())
               .order_by("due_at", "requested_at").first())
        if job is None:
            return None
        job.status = "running"
        job.started_at = timezone.now()
        job.attempts += 1
        job.save(update_fields=["status", "started_at", "attempts"])
        return job


def finish(job_id: UUID, status: str, result: dict | None = None, error: str = "") -> None:
    if status not in {"succeeded", "failed", "skipped"}:
        raise ValueError("Invalid final job status")
    updated = JobRequest.objects.filter(pk=job_id, status="running").update(
        status=status, result=result or {}, error=error, finished_at=timezone.now(),
    )
    if updated != 1:
        raise ValueError("Job is not running")


def recover_running() -> int:
    return JobRequest.objects.filter(status="running").update(
        status="interrupted", error="worker stopped before completion", finished_at=timezone.now(),
    )


def reschedule(job_id: UUID, due_at: datetime, error: str) -> None:
    updated = JobRequest.objects.filter(pk=job_id, status="running").update(
        status="queued", due_at=due_at, error=error, started_at=None,
    )
    if updated != 1:
        raise ValueError("Job is not running")


def queue_due_manifest(now_utc: datetime | None = None) -> JobRequest | None:
    now_utc = now_utc or timezone.now()
    with transaction.atomic():
        schedule, _ = ManifestSchedule.objects.select_for_update().get_or_create(pk="manifest")
        if not missed_once(schedule.as_spec(), schedule.last_checked_at, now_utc):
            return None
        pending = JobRequest.objects.filter(kind="poll", status__in=["queued", "running"]).first()
        if pending:
            return pending
        return enqueue("poll", None, requested_for=now_utc, request_key=f"manifest:{now_utc.isoformat()}")
