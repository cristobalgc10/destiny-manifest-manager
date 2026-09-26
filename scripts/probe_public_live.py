"""Save verifiable samples of Bungie's public live Destiny endpoints."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Callable


SOURCES = {
    "milestones": "/Platform/Destiny2/Milestones/",
    "vendors": "/Platform/Destiny2/Vendors/?components=400,401,402",
}
MAX_RESPONSE_BYTES = 16 * 1024 * 1024


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _write_once(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != body:
            raise ValueError("Existing sample differs from its SHA-256 name")
        return
    descriptor, temporary_name = tempfile.mkstemp(prefix="sample-", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def capture(
    source: str,
    output_dir: Path,
    opener=urllib.request.urlopen,
    now: Callable[[], datetime] = utc_now,
    save_observation: bool = True,
) -> dict:
    if source not in SOURCES:
        raise ValueError("Unknown public source")
    path = SOURCES[source]
    requested_at = now()
    outcome = "failed"
    error = ""
    status = None
    bungie_error_code = None
    retry_after_seconds = None
    retry_after = None
    body = b""
    request = urllib.request.Request(
        "https://www.bungie.net" + path,
        headers={"X-API-Key": os.environ["BUNGIE_API_KEY"], "User-Agent": "universodestiny-live-probe/0.1"},
    )
    try:
        with opener(request, timeout=30) as response:
            status = response.status
            body = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = exc.read(MAX_RESPONSE_BYTES + 1)
        error = f"HTTP {status}"
        retry_after = exc.headers.get("Retry-After") if exc.headers else None
    except Exception as exc:
        error = type(exc).__name__

    received_at = now()
    if retry_after:
        try:
            retry_after_seconds = max(0, int(retry_after))
        except ValueError:
            try:
                retry_after_seconds = max(0, int((parsedate_to_datetime(retry_after) - received_at).total_seconds()))
            except (TypeError, ValueError, OverflowError):
                pass
    digest = None
    if len(body) > MAX_RESPONSE_BYTES:
        error = "Response exceeds 16 MiB"
    elif body:
        digest = hashlib.sha256(body).hexdigest()
        try:
            payload = json.loads(body)
            if not isinstance(payload, dict):
                raise ValueError("Response is not an object")
            bungie_error_code = payload.get("ErrorCode")
            if isinstance(payload.get("ThrottleSeconds"), (int, float)):
                retry_after_seconds = max(retry_after_seconds or 0, int(payload["ThrottleSeconds"]))
            if status == 200 and bungie_error_code == 1 and isinstance(payload.get("Response"), dict):
                outcome = "succeeded"
            elif not error:
                error = "Invalid Bungie response"
        except (UnicodeError, ValueError):
            if not error:
                error = "Invalid JSON"
        if outcome == "succeeded" or save_observation:
            destination = output_dir / (f"{digest}.json" if outcome == "succeeded" else f"failed/{digest}.body")
            _write_once(destination, body)
    elif not error:
        error = "Empty response"

    observation = {
        "source": source,
        "path": path,
        "requested_at": requested_at.isoformat(),
        "received_at": received_at.isoformat(),
        "http_status": status,
        "bungie_error_code": bungie_error_code,
        "sha256": digest,
        "bytes": len(body),
        "outcome": outcome,
        "error": error,
        "retry_after_seconds": retry_after_seconds,
    }
    if save_observation:
        name = f"{received_at.strftime('%Y%m%dT%H%M%S%fZ')}-{source}-{uuid.uuid4().hex}.json"
        _write_once(output_dir / "observations" / name, json.dumps(observation, sort_keys=True).encode("utf-8"))
    return observation


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, choices=sorted(SOURCES))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = capture(args.source, args.output)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["outcome"] == "succeeded" else 1


if __name__ == "__main__":
    raise SystemExit(main())
