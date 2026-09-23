"""Read-only presentation queries over the existing Manifest Manager schema."""

from __future__ import annotations

from pathlib import Path
import os
from urllib.parse import quote
from uuid import UUID

from django.conf import settings
from manifest_manager.runner import capacity
from manifest_manager.store import Store


def _database_url() -> str:
    database = settings.DATABASES["default"]
    user = quote(database["USER"], safe="")
    password = quote(database["PASSWORD"], safe="")
    name = quote(database["NAME"], safe="")
    return f"postgresql://{user}:{password}@{database['HOST']}:{database['PORT']}/{name}"


def dashboard_data() -> dict:
    with Store(_database_url()) as store:
        current_id = store.current_capture_id()
        capture = None
        sources = []
        if current_id is not None:
            capture = store.connection.execute(
                "SELECT id, version, detected_at, published_at FROM capture WHERE id=%s", (current_id,),
            ).fetchone()
            store.connection.commit()
            sources = store.capture_sources(current_id)
        runs = store.latest_runs(10)
        progress = store.run_progress(runs[0]["id"]) if runs else None
        disk = capacity(store, Path(os.getenv("DATA_DIR", "/data")))
    return {"capture": capture, "sources": sources, "runs": runs, "progress": progress, "capacity": disk}


def capture_list() -> list[dict]:
    with Store(_database_url()) as store:
        return store.snapshots()


def run_detail(run_id: UUID) -> dict | None:
    with Store(_database_url()) as store:
        return store.run_progress(run_id)


def run_history(page: int, page_size: int = 10) -> tuple[list[dict], bool]:
    with Store(_database_url()) as store:
        rows = store.connection.execute(
            """SELECT id, version, status, error, started_at, finished_at
               FROM import_run ORDER BY started_at DESC, id DESC LIMIT %s OFFSET %s""",
            (page_size + 1, (page - 1) * page_size),
        ).fetchall()
    return rows[:page_size], len(rows) > page_size
