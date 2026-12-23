"""Idempotent daily acquisition and per-source publication after UTC reset."""

import logging
import os
import shutil
import time
from datetime import date, datetime, time as clock_time, timedelta, timezone
from pathlib import Path

from django.conf import settings
from django.db import DatabaseError, transaction

from .bungie_account import get_access_token
from .explorer import capture_context
from .live_archive import write_original
from .live_projection import PROCESSOR_VERSION, project_source, publish_projection
from .live_source import LiveSourceError, fetch_source
from .models import BungieAccount, LiveCycle, LiveObservation, LivePublicationAudit


logger = logging.getLogger(__name__)
MAX_THROTTLE_SECONDS = 300
MIN_FREE_BYTES = int(float(os.getenv("MIN_FREE_GB", "15")) * 1024**3)


def reset_day(instant: datetime) -> date:
    utc = instant.astimezone(timezone.utc)
    return utc.date() if utc.time() >= clock_time(17) else utc.date() - timedelta(days=1)


def _sources(account):
    sources = [
        ("milestones", "public", "Destiny2/Milestones/", False),
        ("vendors", "public", "Destiny2/Vendors/?components=400,401,402", False),
    ]
    if account and account.membership_id and account.membership_type is not None:
        base = f"Destiny2/{account.membership_type}/Profile/{account.membership_id}/"
        sources.append(("profile", "profile", base + "?components=100,200,204", True))
        for class_type, character_id in sorted(account.characters.items()):
            sources.append(("character_vendors", f"class_{class_type}",
                            base + f"Character/{character_id}/Vendors/?components=400,401,402", True))
    return sources


def _cap_throttle(seconds, what):
    if seconds > MAX_THROTTLE_SECONDS:
        logger.warning("Bungie throttle of %ss capped to %ss (%s)", seconds, MAX_THROTTLE_SECONDS, what)
        return MAX_THROTTLE_SECONDS
    return seconds


def _retry(observation, instant, reason, retry_after=0):
    retry_after = _cap_throttle(retry_after, reason)
    delay = max(60, retry_after)
    # A failed refresh never withdraws what this cycle already published. Ask the database: after a
    # rolled back publication the instance still carries the values that were not saved.
    stored = LiveObservation.objects.filter(pk=observation.pk, published_at__isnull=False).exists()
    observation.status = "published" if stored else "pending"
    observation.last_error = reason[:160]
    observation.next_attempt_at = instant + timedelta(seconds=delay)
    observation.save(update_fields=["status", "last_error", "next_attempt_at"])


def run_cycle(day: date, now=lambda: datetime.now(timezone.utc), fetch=fetch_source,
              archive_root: Path | None = None, manifest_capture_id: int | None = None,
              min_free_bytes: int = MIN_FREE_BYTES, force: bool = False) -> LiveCycle:
    instant = now().astimezone(timezone.utc)
    start = datetime.combine(day, clock_time(17, 1), timezone.utc)
    deadline = datetime.combine(day + timedelta(days=1), clock_time(17), timezone.utc)
    if instant < start or instant >= deadline:
        raise ValueError("Capture outside reset cycle")
    root = Path(archive_root or Path(os.getenv("DATA_DIR", "/data")) / "live-originals")
    if manifest_capture_id is None:
        context = capture_context()
        if not context:
            raise ValueError("Manifest capture unavailable")
        manifest_capture_id = context["capture"]["id"]
    cycle, _ = LiveCycle.objects.get_or_create(reset_day=day)
    account = BungieAccount.objects.filter(pk=1).first()
    access_token = None
    account_error = ""
    if account and account.membership_id:
        try:
            access_token = get_access_token(account, instant)
        except Exception:
            account_error = "account_unavailable"
    for source, scope_key, path, authenticated in _sources(account):
        observation, _ = LiveObservation.objects.get_or_create(
            cycle=cycle, source=source, scope_key=scope_key, defaults={"scheduled_at": start})
        # A new Manifest reads the day again: what it names was unknown to the previous one.
        if observation.status == "published" and not observation.next_attempt_at and not force:
            if observation.manifest_capture_id == manifest_capture_id:
                continue
            observation.scheduled_at = instant  # the pending alert counts its hour from here
        if observation.next_attempt_at and observation.next_attempt_at > instant and not force:
            continue
        observation.attempts += 1
        observation.first_attempt_at = observation.first_attempt_at or instant
        observation.last_attempt_at = instant
        observation.save(update_fields=["scheduled_at", "attempts", "first_attempt_at", "last_attempt_at"])
        if authenticated and account_error:
            _retry(observation, instant, account_error)
            continue
        try:
            result = fetch(source, settings.BUNGIE_API_KEY, access_token if authenticated else None, path)
            if shutil.disk_usage(root if root.exists() else root.parent).free < min_free_bytes:
                raise ValueError("insufficient_space")
            digest = write_original(root, source, scope_key, result.body)
            projection = project_source(source, result.body, manifest_capture_id, scope_key, day)
            if projection.freshness == "confirmed_old":
                if observation.published_at is None:
                    observation.first_valid_at = observation.first_valid_at or result.received_at
                    observation.freshness = "confirmed_old"
                    observation.freshness_reason = projection.freshness_reason
                    observation.save(update_fields=["first_valid_at", "freshness", "freshness_reason"])
                _retry(observation, instant, "old_cycle", result.retry_after_seconds)
                continue
            with transaction.atomic():
                if observation.original_sha256:
                    LivePublicationAudit.objects.create(
                        observation=observation, original_sha256=observation.original_sha256,
                        published_at=observation.published_at, freshness=observation.freshness,
                        manifest_capture_id=observation.manifest_capture_id,
                    )
                publish_projection(observation, projection)
                observation.status = "published"
                observation.freshness = projection.freshness
                observation.freshness_reason = projection.freshness_reason
                observation.first_valid_at = observation.first_valid_at or result.received_at
                observation.published_at = result.received_at
                observation.next_attempt_at = None
                observation.last_error = ""
                observation.original_sha256 = digest
                observation.processor_version = PROCESSOR_VERSION
                observation.manifest_capture_id = manifest_capture_id
                observation.declared_dates = projection.declared_dates
                observation.interactables = projection.interactables
                observation.coverage = result.coverage
                observation.save()
            if result.retry_after_seconds:
                time.sleep(_cap_throttle(result.retry_after_seconds, "sleep"))
        except LiveSourceError as exc:
            _retry(observation, instant, str(exc), exc.retry_after_seconds)
        except DatabaseError:
            logger.exception("Database error publishing live source %s/%s", source, scope_key)
            _retry(observation, instant, "database_error")
        except (OSError, ValueError) as exc:
            _retry(observation, instant, str(exc))
        except (AttributeError, KeyError, TypeError):
            _retry(observation, instant, "unexpected_source_shape")
    return cycle
