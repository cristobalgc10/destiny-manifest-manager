from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .archive import file_sha256


class SourceError(ValueError):
    pass


class InsufficientSpaceError(SourceError):
    pass


def validate_locale(locale: str) -> str:
    if not isinstance(locale, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", locale):
        raise SourceError(f"Invalid Manifest locale: {locale!r}")
    return locale


@dataclass(frozen=True)
class ManifestMetadata:
    version: str
    paths: dict[str, str]
    detected_at: datetime


def source_url(path: str) -> str:
    url = urllib.parse.urljoin("https://www.bungie.net", path)
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.hostname != "www.bungie.net" or parts.username or parts.password:
        raise SourceError(f"Unexpected Bungie archive URL: {path}")
    return url


def parse_metadata(payload: dict) -> ManifestMetadata:
    if payload.get("ErrorCode") != 1:
        raise SourceError(f"Bungie API error: {payload.get('ErrorStatus', 'unknown')}")
    response = payload.get("Response") or {}
    paths = response.get("mobileWorldContentPaths")
    if not response.get("version") or not isinstance(paths, dict) or not paths:
        raise SourceError("Manifest metadata lacks version or language archives")
    for locale, path in paths.items():
        validate_locale(locale)
        if not isinstance(path, str) or not path:
            raise SourceError(f"Manifest metadata lacks an archive for {locale}")
        source_url(path)
    return ManifestMetadata(str(response["version"]), dict(sorted(paths.items())), datetime.now(timezone.utc))


def fetch_metadata(api_key: str) -> ManifestMetadata:
    if not api_key:
        raise SourceError("BUNGIE_API_KEY is required")
    request = urllib.request.Request(
        "https://www.bungie.net/Platform/Destiny2/Manifest/",
        headers={"X-API-Key": api_key, "User-Agent": "universodestiny-manifest-manager/0.1"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return parse_metadata(json.load(response))


def _check_space(directory: Path, reserve_bytes: int) -> None:
    free = shutil.disk_usage(directory).free
    if free < reserve_bytes:
        raise InsufficientSpaceError(f"Insufficient free disk: {free} bytes, reserve {reserve_bytes} bytes")


def _write_original(source, archive_dir: Path, reserve_bytes: int) -> Path:
    archive_dir.mkdir(parents=True, exist_ok=True)
    _check_space(archive_dir, reserve_bytes)
    fd, temporary_name = tempfile.mkstemp(prefix="download-", suffix=".partial", dir=archive_dir)
    temporary = Path(temporary_name)
    digest = hashlib.sha256()
    try:
        with os.fdopen(fd, "wb") as target:
            while chunk := source.read(1024 * 1024):
                target.write(chunk)
                digest.update(chunk)
                _check_space(archive_dir, reserve_bytes)
            target.flush()
            os.fsync(target.fileno())
        if temporary.stat().st_size == 0:
            raise SourceError("Empty archive")
        destination = archive_dir / f"{digest.hexdigest()}.content"
        if destination.exists():
            if file_sha256(destination) != digest.hexdigest():
                raise SourceError(f"Existing archive has invalid checksum: {destination}")
            temporary.unlink()
        else:
            os.replace(temporary, destination)
        return destination
    finally:
        if temporary.exists():
            temporary.unlink()


def keep_original(source_path: Path, archive_dir: Path, reserve_bytes: int) -> Path:
    with source_path.open("rb") as source:
        return _write_original(source, archive_dir, reserve_bytes)


def download_original(path: str, archive_dir: Path, reserve_bytes: int) -> Path:
    request = urllib.request.Request(
        source_url(path), headers={"User-Agent": "universodestiny-manifest-manager/0.1"}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return _write_original(response, archive_dir, reserve_bytes)


def require_space(directory: Path, reserve_bytes: int) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    _check_space(directory, reserve_bytes)
