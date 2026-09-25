"""Bounded HTTP access to the Bungie live-data sources."""

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MAX_BYTES = 32 * 1024 * 1024
REQUIRED = {
    "milestones": (),
    "vendors": ("vendors", "sales"),
    "profile": ("characters", "characterActivities"),
    "character_vendors": ("vendors", "sales"),
}
OPTIONAL = {"vendors": ("categories",), "character_vendors": ("categories",)}


class LiveSourceError(ValueError):
    def __init__(self, reason: str, retry_after_seconds: int = 0):
        super().__init__(reason)
        self.retry_after_seconds = retry_after_seconds


@dataclass(frozen=True)
class LiveResponse:
    body: bytes
    received_at: datetime
    retry_after_seconds: int
    coverage: dict


def _retry_after(value, received_at: datetime) -> int:
    if not value:
        return 0
    try:
        return max(0, int(value))
    except (ValueError, TypeError):
        try:
            return max(0, int((parsedate_to_datetime(value) - received_at).total_seconds()))
        except (ValueError, TypeError, OverflowError):
            return 0


def fetch_source(name: str, api_key: str, access_token: str | None, path: str,
                 opener=urlopen, now=lambda: datetime.now(timezone.utc)) -> LiveResponse:
    if name not in REQUIRED or not (path.startswith("Destiny2/") or path.startswith("User/")):
        raise ValueError("Unsupported live source")
    headers = {"X-API-Key": api_key, "User-Agent": "UniversoDestiny-Live/1"}
    if access_token:
        headers["Authorization"] = "Bearer " + access_token
    request = Request("https://www.bungie.net/Platform/" + path, headers=headers)
    try:
        with opener(request, timeout=30) as response:
            status = response.status
            raw = response.read(MAX_BYTES + 1)
            retry_after = _retry_after(response.headers.get("Retry-After"), now())
    except HTTPError as exc:
        raise LiveSourceError("http_error", _retry_after(exc.headers.get("Retry-After") if exc.headers else None, now())) from None
    except (URLError, TimeoutError, OSError) as exc:
        raise LiveSourceError("network_error") from exc
    if len(raw) > MAX_BYTES:
        raise LiveSourceError("response_too_large", retry_after)
    try:
        document = json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise LiveSourceError("invalid_json", retry_after) from exc
    if not isinstance(document, dict):
        raise LiveSourceError("invalid_envelope", retry_after)
    throttle = document.get("ThrottleSeconds")
    if isinstance(throttle, (int, float)):
        retry_after = max(retry_after, int(throttle))
    if status != 200 or document.get("ErrorCode") != 1 or not isinstance(document.get("Response"), dict):
        raise LiveSourceError("bungie_error", retry_after)
    payload = document["Response"]
    coverage = {}
    for component in REQUIRED[name] + OPTIONAL.get(name, ()):
        entry = payload.get(component)
        valid = isinstance(entry, dict) and entry.get("errorCode") in (None, 1) and isinstance(entry.get("data"), dict)
        coverage[component] = "ok" if valid else "denied" if isinstance(entry, dict) and entry.get("errorCode") not in (None, 1) else "unavailable"
        if component in REQUIRED[name] and not valid:
            raise LiveSourceError("required_component_unavailable", retry_after)
    return LiveResponse(raw, now(), retry_after, coverage)
