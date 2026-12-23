from __future__ import annotations

import os
import shutil
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .archive import ArchiveInfo, ArchiveReader, file_sha256
from .metrics import PhaseMetric, emit_metric
from .source import ManifestMetadata, download_original, fetch_metadata, keep_original, require_space, validate_locale
from .store import Store


def reserve_bytes(store: Store, data_dir: Path) -> int:
    minimum = int(float(os.getenv("MIN_FREE_GB", "15")) * 1024**3)
    current = store.current_capture_id()
    previous = sum(row["size_bytes"] for row in store.capture_sources(current)) if current else 0
    return max(minimum, previous * 3)


def _stage_original(store: Store, run_id, locale: str, original: Path) -> ArchiveInfo:
    phase_seconds: dict[str, float] = {}

    def phase_done(phase: str, seconds: float) -> None:
        phase_seconds[phase] = phase_seconds.get(phase, 0.0) + seconds

    try:
        with ExitStack() as stack:
            with store.phase_metric(run_id, locale, "inspect"):
                reader = stack.enter_context(ArchiveReader(original, phase_done))
            with store.phase_metric(run_id, locale, "copy") as metric:
                metric.rows = store.stage_rows(run_id, locale, reader.rows())
            return reader.info
    finally:
        ended = datetime.now(timezone.utc)
        for phase, seconds in phase_seconds.items():
            emit_metric({
                "run_id": str(run_id), "locale": locale, "phase": phase,
                "started_at": (ended - timedelta(seconds=seconds)).isoformat(),
                "duration_seconds": seconds, "rows": None, "bytes": None,
                "result": "ok",
            })


def _prepare_original(
    store: Store,
    run_id,
    locale: str,
    original: Path,
    current_sources: dict[str, tuple[ArchiveInfo, Path]],
    current_presence: set[str],
) -> tuple[ArchiveInfo, bool]:
    previous = current_sources.get(locale)
    if previous and locale in current_presence and file_sha256(original) == previous[0].sha256:
        return previous[0], True
    return _stage_original(store, run_id, locale, original), False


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
        reused_locales = set()
        current_sources = store.current_sources()
        current_presence = store.current_locales_with_presence()
        for locale in sorted(files):
            with store.phase_metric(run_id, locale, "keep_original") as metric:
                original = keep_original(files[locale], data_dir / "archives" / locale, reserve)
                metric.bytes_count = original.stat().st_size
            info, reused = _prepare_original(store, run_id, locale, original, current_sources, current_presence)
            if reused:
                reused_locales.add(locale)
            sources[locale] = (original, info, paths[locale])
            require_space(data_dir, reserve)
        require_space(data_dir, reserve)
        with store.phase_metric(run_id, None, "publish"):
            return store.publish(run_id, version, sources, set(paths), detected_at, reused_locales)
    except Exception as exc:
        store.fail_run(run_id, str(exc))
        raise


def is_current(store: Store, metadata: ManifestMetadata) -> bool:
    captures = store.snapshots()
    return bool(captures) and captures[0]["version"] == metadata.version and store.latest_sources() == metadata.paths


def poll_once(store: Store, data_dir: Path, api_key: str) -> int | None:
    version = "unknown"
    try:
        metadata = fetch_metadata(api_key)
        version = metadata.version
        if is_current(store, metadata):
            return None
        reserve = reserve_bytes(store, data_dir)
        require_space(data_dir, reserve)
    except Exception as exc:
        store.record_failure(version, str(exc))
        raise
    run_id = store.start_run(metadata.version)
    try:
        sources = {}
        reused_locales = set()
        current_sources = store.current_sources()
        current_presence = store.current_locales_with_presence()
        for locale in sorted(metadata.paths):
            with store.phase_metric(run_id, locale, "download") as metric:
                original = download_original(metadata.paths[locale], data_dir / "archives" / locale, reserve)
                metric.bytes_count = original.stat().st_size
            info, reused = _prepare_original(store, run_id, locale, original, current_sources, current_presence)
            if reused:
                reused_locales.add(locale)
            sources[locale] = (original, info, metadata.paths[locale])
            require_space(data_dir, reserve)
        require_space(data_dir, reserve)
        with store.phase_metric(run_id, None, "publish"):
            return store.publish(run_id, metadata.version, sources, set(metadata.paths), metadata.detected_at, reused_locales)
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
