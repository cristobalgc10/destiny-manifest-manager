"""Execute persisted portal jobs outside HTTP requests."""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.error import URLError

from .archive import file_sha256
from .cli import ImportBusyError, _run_locked
from .runner import is_current, poll_once
from .store import Store
from .source import InsufficientSpaceError, fetch_metadata

logger = logging.getLogger(__name__)

WATCH_SECONDS = 60
# Last check that found nothing new. In memory: a restart only costs one more check.
_last_watch: dict[str, datetime | None] = {"at": None}


def _safe_notify(event_key: str, message: str, kind: str) -> None:
    try:
        from admin_portal.operations.notifications import notify
        notify(event_key, message, kind)
    except Exception:
        # A notification failure cannot alter an already committed job or capture.
        pass


def _verify(store: Store) -> dict:
    checked = 0
    failures = []
    for capture in store.snapshots():
        for source in store.capture_sources(capture["id"]):
            checked += 1
            path = Path(source["archive_path"])
            if not path.exists() or file_sha256(path) != source["sha256"]:
                failures.append({"capture": capture["id"], "locale": source["locale"]})
    return {"checked": checked, "failures": failures}


def watch_release(database_url: str, api_key: str, now_utc: datetime) -> None:
    """Queue an import as soon as Bungie publishes a new version.

    Each day opens five minutes before the 17:00 UTC reset. It closes when that day's activities are in and
    a later check finds no newer Manifest. Until then every call asks Bungie. Never raises."""
    from admin_portal.operations.jobs import enqueue
    from admin_portal.operations.models import LiveObservation, ManifestSchedule

    try:
        if not ManifestSchedule.objects.filter(pk="manifest", enabled=True).exists():
            return
        opens = now_utc.replace(hour=16, minute=55, second=0, microsecond=0)
        if now_utc < opens:
            opens -= timedelta(days=1)
        rows = list(LiveObservation.objects.filter(cycle__reset_day=opens.date()).values_list("status", "published_at"))
        if rows and all(status == "published" for status, _ in rows):
            if _last_watch["at"] and _last_watch["at"] >= max(published for _, published in rows):
                return
        metadata = fetch_metadata(api_key)
        with Store(database_url) as store:
            current = is_current(store, metadata)
        if current:
            _last_watch["at"] = now_utc
        else:
            # One job per version: if it fails, the regular schedule retries it, not every minute.
            enqueue("poll", None, request_key=f"manifest:release:{metadata.version}")
    except Exception as exc:
        logger.warning("release watch failed: %s", type(exc).__name__)


def run_one(database_url: str, data_dir: Path, api_key: str) -> bool:
    """Claim and run at most one due job; return whether one was claimed."""
    from django.utils import timezone
    from admin_portal.operations.jobs import claim_next, finish, reschedule
    from admin_portal.operations.models import ManifestSchedule
    from admin_portal.operations.web_notice import notify_web

    job = claim_next()
    if job is None:
        return False
    if job.kind == "poll":
        ManifestSchedule.objects.filter(pk="manifest").update(last_checked_at=job.started_at)
    try:
        with Store(database_url) as store:
            store.initialize()
            if job.kind == "poll":
                capture_id = _run_locked(store, lambda: poll_once(store, data_dir, api_key))
                result = {"new_capture": capture_id}
            elif job.kind == "verify":
                result = _verify(store)
            else:
                raise ValueError("Unknown job kind")
        if job.kind == "verify" and result["failures"]:
            finish(job.id, "failed", result=result, error=f"{len(result['failures'])} originales no verificables")
            _safe_notify(f"manifest:verify-failed:{job.id}", f"Manifest: {len(result['failures'])} originales no verificables.", "failure")
        else:
            finish(job.id, "succeeded", result=result)
            if job.kind == "poll" and result["new_capture"] is not None:
                notify_web()
                _safe_notify(f"manifest:published:{job.id}", f"Manifest: publicada captura {result['new_capture']}.", "success")
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        if isinstance(exc, ImportBusyError):
            finish(job.id, "skipped", error=error)
            return True
        retryable = isinstance(exc, (URLError, TimeoutError, ConnectionError)) or not isinstance(exc, (ValueError, OSError))
        if job.kind == "poll" and job.attempts < 3 and retryable:
            delay = (5, 15)[job.attempts - 1]
            reschedule(job.id, timezone.now() + timedelta(minutes=delay), error)
        else:
            finish(job.id, "failed", error=error)
            kind = "low_space" if isinstance(exc, InsufficientSpaceError) else "failure"
            _safe_notify(f"manifest:{kind}:{job.id}", f"Manifest: tarea {job.id} falló ({type(exc).__name__}).", kind)
    return True


def main() -> None:
    import django
    import psycopg
    from django.utils import timezone

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
    django.setup()
    from admin_portal.operations.jobs import queue_due_manifest, recover_running
    from admin_portal.operations.catalog import _database_url
    from admin_portal.operations.models import JobRequest
    from admin_portal.operations.notifications import retry_due_notifications

    database_url = _database_url()
    data_dir = Path(os.getenv("DATA_DIR", "/data"))
    api_key = os.environ["BUNGIE_API_KEY"]
    with psycopg.connect(database_url, autocommit=True) as singleton:
        locked = singleton.execute("SELECT pg_try_advisory_lock(615038747)").fetchone()[0]
        if not locked:
            raise RuntimeError("Another portal worker is running")
        interrupted = list(JobRequest.objects.filter(status="running").values_list("id", flat=True))
        recover_running()
        for job_id in interrupted:
            _safe_notify(f"manifest:interrupted:{job_id}", f"Manifest: tarea {job_id} interrumpida.", "interruption")
        watched = None
        while True:
            queue_due_manifest()
            if watched is None or time.monotonic() - watched >= WATCH_SECONDS:
                watched = time.monotonic()
                watch_release(database_url, api_key, timezone.now())
            try:
                retry_due_notifications()
            except Exception:
                pass
            if not run_one(database_url, data_dir, api_key):
                time.sleep(15)
