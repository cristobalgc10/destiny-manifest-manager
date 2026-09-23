from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .archive import file_sha256, inspect_archive
from .diff import field_changes
from .runner import capacity, import_pair, poll_once
from .store import Store


def _print(value):
    print(json.dumps(value, indent=2, ensure_ascii=False, default=str))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="manifest-manager")
    parser.add_argument("--data-dir", type=Path, default=Path(os.getenv("DATA_DIR", "/data")))
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="Inspect a Bungie .content archive without PostgreSQL")
    inspect.add_argument("archive", type=Path)
    commands.add_parser("poll", help="Check Bungie once and import a changed version")
    commands.add_parser("run", help="Check now and then hourly at minute 17 UTC")
    ingest = commands.add_parser("import-local", help="Import two existing Bungie archives")
    ingest.add_argument("--version", required=True)
    ingest.add_argument("--es", type=Path, required=True)
    ingest.add_argument("--en", type=Path, required=True)
    commands.add_parser("status")
    commands.add_parser("snapshots")
    commands.add_parser("capacity")
    get = commands.add_parser("get")
    get.add_argument("locale", choices=("es", "en"))
    get.add_argument("type")
    get.add_argument("key")
    get.add_argument("--capture", type=int)
    changes = commands.add_parser("changes")
    changes.add_argument("capture", type=int)
    changes.add_argument("--locale", choices=("es", "en"))
    diff = commands.add_parser("diff")
    diff.add_argument("old_capture", type=int)
    diff.add_argument("new_capture", type=int)
    diff.add_argument("locale", choices=("es", "en"))
    diff.add_argument("type")
    diff.add_argument("key")
    verify = commands.add_parser("verify")
    verify.add_argument("--capture", type=int)
    return parser


def _run_locked(store: Store, action):
    if not store.acquire_lock():
        raise RuntimeError("Another import is running")
    try:
        store.recover_interrupted()
        return action()
    finally:
        store.release_lock()


def _next_hour() -> datetime:
    now = datetime.now(timezone.utc)
    target = now.replace(minute=17, second=0, microsecond=0)
    if target <= now:
        target += timedelta(hours=1)
    return target


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "inspect":
        info = inspect_archive(args.archive)
        _print({"sha256": info.sha256, "size_bytes": info.size_bytes,
                "table_counts": info.table_counts, "schemas": info.schemas})
        return 0

    if args.command == "run":
        while True:
            try:
                with Store(os.getenv("DATABASE_URL", "")) as store:
                    store.initialize()
                    capture_id = _run_locked(
                        store,
                        lambda: poll_once(store, args.data_dir, os.getenv("BUNGIE_API_KEY", "")),
                    )
                    _print({"checked_at": datetime.now(timezone.utc), "new_capture": capture_id})
            except Exception as exc:
                print(f"Manifest poll failed: {exc}", file=sys.stderr, flush=True)
            time.sleep(max(1, (_next_hour() - datetime.now(timezone.utc)).total_seconds()))

    with Store(os.getenv("DATABASE_URL", "")) as store:
        store.initialize()
        if args.command == "poll":
            capture_id = _run_locked(
                store, lambda: poll_once(store, args.data_dir, os.getenv("BUNGIE_API_KEY", "")),
            )
            _print({"new_capture": capture_id})
        elif args.command == "import-local":
            capture_id = _run_locked(
                store,
                lambda: import_pair(
                    store, args.version, {"es": args.es, "en": args.en},
                    {"es": f"local:{args.es.name}", "en": f"local:{args.en.name}"}, args.data_dir,
                ),
            )
            _print({"new_capture": capture_id})
        elif args.command == "status":
            _print({"current_capture": store.current_capture_id(), "recent_runs": store.latest_runs(),
                    "capacity": capacity(store, args.data_dir)})
        elif args.command == "snapshots":
            _print(store.snapshots())
        elif args.command == "capacity":
            _print(capacity(store, args.data_dir))
        elif args.command == "get":
            _print(store.get(args.locale, args.type, args.key, args.capture))
        elif args.command == "changes":
            _print(store.changes(args.capture, args.locale))
        elif args.command == "diff":
            before = store.get(args.locale, args.type, args.key, args.old_capture)
            after = store.get(args.locale, args.type, args.key, args.new_capture)
            if before and after:
                _print({"kind": "modified" if before["digest"] != after["digest"] else "unchanged",
                        "body": field_changes(before["body"], after["body"]),
                        "columns": field_changes(before["columns"], after["columns"])})
            else:
                _print({"kind": "added" if after else "removed" if before else "absent",
                        "old": before, "new": after})
        elif args.command == "verify":
            captures = [args.capture] if args.capture else [row["id"] for row in store.snapshots()]
            failures = []
            checked = 0
            for capture_id in captures:
                for source in store.capture_sources(capture_id):
                    path = Path(source["archive_path"])
                    checked += 1
                    if not path.exists() or file_sha256(path) != source["sha256"]:
                        failures.append({"capture": capture_id, "locale": source["locale"], "path": str(path)})
            _print({"checked": checked, "failures": failures})
            return 1 if failures else 0
    return 0
