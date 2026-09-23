"""Execute persisted portal jobs outside HTTP requests."""

from __future__ import annotations

import os
import time
from datetime import timedelta
from pathlib import Path
from urllib.error import URLError

from .archive import file_sha256
from .cli import _run_locked
from .runner import poll_once
from .store import Store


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


def run_one(database_url: str, data_dir: Path, api_key: str) -> bool:
    """Claim and run at most one due job; return whether one was claimed."""
    from django.utils import timezone
    from admin_portal.operations.jobs import claim_next, finish, reschedule
    from admin_portal.operations.models import ManifestSchedule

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
        finish(job.id, "succeeded", result=result)
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        retryable = isinstance(exc, (URLError, TimeoutError, ConnectionError)) or not isinstance(exc, (ValueError, OSError))
        if job.kind == "poll" and job.attempts < 3 and retryable:
            delay = (5, 15)[job.attempts - 1]
            reschedule(job.id, timezone.now() + timedelta(minutes=delay), error)
        else:
            finish(job.id, "failed", error=error)
    return True


def main() -> None:
    import django
    import psycopg

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
    django.setup()
    from admin_portal.operations.jobs import queue_due_manifest, recover_running

    database_url = os.environ["DATABASE_URL"]
    data_dir = Path(os.getenv("DATA_DIR", "/data"))
    api_key = os.environ["BUNGIE_API_KEY"]
    with psycopg.connect(database_url, autocommit=True) as singleton:
        locked = singleton.execute("SELECT pg_try_advisory_lock(615038747)").fetchone()[0]
        if not locked:
            raise RuntimeError("Another portal worker is running")
        recover_running()
        while True:
            queue_due_manifest()
            if not run_one(database_url, data_dir, api_key):
                time.sleep(15)
