from __future__ import annotations

import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from .archive import inspect_archive, rows_from_archive
from .metrics import PhaseMetric
from .source import download_original, fetch_metadata, keep_original, require_space, validate_locale
from .store import Store


def reserve_bytes(store: Store, data_dir: Path) -> int:
    minimum = int(float(os.getenv("MIN_FREE_GB", "25")) * 1024**3)
    current = store.current_capture_id()
    previous = sum(row["size_bytes"] for row in store.capture_sources(current)) if current else 0
    return max(minimum, previous * 3)


def import_files(
    store: Store,
    version: str,
    files: dict[str, Path],
    paths: dict[str, str],
    data_dir: Path,
    detected_at: datetime | None = None,
) -> int:
    if not files or set(files) != set(paths):
        raise ValueError("Every imported language requires a file and source path")
    for locale in files:
        validate_locale(locale)
    reserve = reserve_bytes(store, data_dir)
    require_space(data_dir, reserve)
    run_id = store.start_run(version)
    try:
        sources = {}
        for locale in sorted(files):
            with PhaseMetric(str(run_id), locale, "keep_original") as metric:
                original = keep_original(files[locale], data_dir / "archives" / locale, reserve)
                metric.bytes_count = original.stat().st_size
            with PhaseMetric(str(run_id), locale, "inspect"):
                info = inspect_archive(original)
            sources[locale] = (original, info, paths[locale])
            with PhaseMetric(str(run_id), locale, "copy") as metric:
                metric.rows = store.stage_rows(run_id, locale, rows_from_archive(original))
            require_space(data_dir, reserve)
        require_space(data_dir, reserve)
        with PhaseMetric(str(run_id), None, "publish"):
            return store.publish(run_id, version, sources, set(paths), detected_at)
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
        for locale in sorted(metadata.paths):
            with PhaseMetric(str(run_id), locale, "download") as metric:
                original = download_original(metadata.paths[locale], data_dir / "archives" / locale, reserve)
                metric.bytes_count = original.stat().st_size
            with PhaseMetric(str(run_id), locale, "inspect"):
                info = inspect_archive(original)
            sources[locale] = (original, info, metadata.paths[locale])
            with PhaseMetric(str(run_id), locale, "copy") as metric:
                metric.rows = store.stage_rows(run_id, locale, rows_from_archive(original))
            require_space(data_dir, reserve)
        require_space(data_dir, reserve)
        with PhaseMetric(str(run_id), None, "publish"):
            return store.publish(run_id, metadata.version, sources, set(metadata.paths), metadata.detected_at)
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
