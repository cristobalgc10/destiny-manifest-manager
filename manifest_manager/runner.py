from __future__ import annotations

import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from .archive import inspect_archive, rows_from_archive
from .source import download_original, fetch_metadata, keep_original, require_space
from .store import Store


def reserve_bytes(store: Store, data_dir: Path) -> int:
    minimum = int(float(os.getenv("MIN_FREE_GB", "10")) * 1024**3)
    current = store.current_capture_id()
    previous = sum(row["size_bytes"] for row in store.capture_sources(current)) if current else 0
    return max(minimum, previous * 3)


def import_pair(
    store: Store,
    version: str,
    files: dict[str, Path],
    paths: dict[str, str],
    data_dir: Path,
    detected_at: datetime | None = None,
) -> int:
    if set(files) != {"es", "en"} or set(paths) != {"es", "en"}:
        raise ValueError("Both es and en archives are required")
    reserve = reserve_bytes(store, data_dir)
    require_space(data_dir, reserve)
    run_id = store.start_run(version)
    try:
        sources = {}
        for locale in ("es", "en"):
            original = keep_original(files[locale], data_dir / "archives" / locale, reserve)
            info = inspect_archive(original)
            sources[locale] = (original, info, paths[locale])
            store.stage_rows(run_id, locale, rows_from_archive(original))
        require_space(data_dir, reserve)
        return store.publish(run_id, version, sources, detected_at)
    except Exception as exc:
        store.fail_run(run_id, str(exc))
        raise


def poll_once(store: Store, data_dir: Path, api_key: str) -> int | None:
    version = "unknown"
    try:
        metadata = fetch_metadata(api_key)
        version = metadata.version
        captures = store.snapshots()
        if captures and captures[0]["version"] == metadata.version and store.latest_sources() == metadata.paths:
            return None
        reserve = reserve_bytes(store, data_dir)
        require_space(data_dir, reserve)
    except Exception as exc:
        store.record_failure(version, str(exc))
        raise
    run_id = store.start_run(metadata.version)
    try:
        sources = {}
        for locale in ("es", "en"):
            original = download_original(metadata.paths[locale], data_dir / "archives" / locale, reserve)
            info = inspect_archive(original)
            sources[locale] = (original, info, metadata.paths[locale])
            store.stage_rows(run_id, locale, rows_from_archive(original))
        require_space(data_dir, reserve)
        return store.publish(run_id, metadata.version, sources, metadata.detected_at)
    except Exception as exc:
        store.fail_run(run_id, str(exc))
        raise


def capacity(store: Store, data_dir: Path) -> dict:
    data_dir.mkdir(parents=True, exist_ok=True)
    disk = shutil.disk_usage(data_dir)
    archive_dir = data_dir / "archives"
    originals_bytes = sum(path.stat().st_size for path in archive_dir.rglob("*.content")) if archive_dir.exists() else 0
    database_bytes = store.connection.execute("SELECT pg_database_size(current_database()) AS size").fetchone()["size"]
    store.connection.commit()
    return {
        "disk_total_bytes": disk.total,
        "disk_free_bytes": disk.free,
        "originals_bytes": originals_bytes,
        "database_bytes": database_bytes,
        "reserve_bytes": reserve_bytes(store, data_dir),
        "capture_count": len(store.snapshots()),
    }
