from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone


def emit_metric(record: dict) -> None:
    encoded = json.dumps(record, separators=(",", ":"), ensure_ascii=False)
    try:
        print(encoded, file=sys.stderr, flush=True)
    except (OSError, ValueError):
        # Metrics must not change the result of an import, especially after commit.
        pass


class PhaseMetric:
    def __init__(
        self,
        run_id: str,
        locale: str | None,
        phase: str,
        rows: int | None = None,
        bytes_count: int | None = None,
    ) -> None:
        self.run_id = run_id
        self.locale = locale
        self.phase = phase
        self.rows = rows
        self.bytes_count = bytes_count

    def __enter__(self) -> "PhaseMetric":
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, traceback) -> bool:
        emit_metric({
            "run_id": self.run_id,
            "locale": self.locale,
            "phase": self.phase,
            "started_at": self.started_at,
            "duration_seconds": time.perf_counter() - self.start,
            "rows": self.rows,
            "bytes": self.bytes_count,
            "result": "failed" if exc_type else "ok",
        })
        return False
