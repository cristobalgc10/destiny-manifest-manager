"""Capture public Destiny data once after each UTC reset, retrying failures."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
import time
from datetime import date, datetime, time as clock_time, timedelta, timezone
from pathlib import Path

from scripts.probe_public_live import SOURCES, capture, utc_now


def reset_day(instant: datetime) -> date:
    utc = instant.astimezone(timezone.utc)
    return utc.date() if utc.time() >= clock_time(17) else utc.date() - timedelta(days=1)


def _save(path: Path, entry: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix="daily-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(entry, stream, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def run_day(day: date, output_dir: Path, capture_source=capture, now=utc_now, sleep=time.sleep) -> dict:
    path = output_dir / "daily" / f"{day.isoformat()}.json"
    entry = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"date": day.isoformat(), "sources": {}}
    if entry.get("date") != day.isoformat() or not isinstance(entry.get("sources"), dict):
        raise ValueError("Invalid daily entry")
    start = datetime.combine(day, clock_time(17, 1), tzinfo=timezone.utc)
    deadline = datetime.combine(day + timedelta(days=1), clock_time(17), tzinfo=timezone.utc)
    delay = {source: entry["sources"].get(source, {}).get("next_backoff_seconds") or 60 for source in SOURCES}
    due = {
        source: datetime.fromisoformat(entry["sources"][source]["next_attempt_at"])
        if entry["sources"].get(source, {}).get("next_attempt_at") else max(now(), start)
        for source in SOURCES
    }

    while now() < deadline:
        if now() < start:
            sleep((start - now()).total_seconds())
            continue
        pending = [source for source in SOURCES if entry["sources"].get(source, {}).get("outcome") != "succeeded"]
        if not pending:
            break
        ready = [source for source in pending if due[source] <= now()]
        if not ready:
            sleep(min((min(due[source] for source in pending) - now()).total_seconds(), (deadline - now()).total_seconds()))
            continue
        for source in ready:
            if now() >= deadline:
                break
            result = capture_source(source, output_dir, save_observation=False)
            if now() >= deadline:
                result = {**result, "outcome": "failed", "sha256": None, "error": "Response crossed next reset"}
            previous = entry["sources"].get(source, {})
            state = {
                "outcome": result["outcome"],
                "attempts": previous.get("attempts", 0) + 1,
                "first_attempt_at": previous.get("first_attempt_at", result["requested_at"]),
                "last_attempt_at": result["received_at"],
                "first_valid_at": previous.get("first_valid_at"),
                "sha256": previous.get("sha256"),
                "last_error": result["error"] or previous.get("last_error", ""),
                "next_attempt_at": None,
                "next_backoff_seconds": None,
            }
            if result["outcome"] == "succeeded":
                state["first_valid_at"] = result["received_at"]
                state["sha256"] = result["sha256"]
            else:
                wait = max(delay[source], result.get("retry_after_seconds") or 0)
                due[source] = now() + timedelta(seconds=wait)
                delay[source] = min(delay[source] * 2, 900)
                state["next_attempt_at"] = due[source].isoformat()
                state["next_backoff_seconds"] = delay[source]
            entry["sources"][source] = state
            _save(path, entry)
    return entry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    entry = run_day(reset_day(utc_now()), args.output)
    print(json.dumps({"date": entry["date"], "sources": {name: row["outcome"] for name, row in entry["sources"].items()}}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
