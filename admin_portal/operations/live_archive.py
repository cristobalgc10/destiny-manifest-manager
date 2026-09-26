"""Private content-addressed archive of original Bungie responses."""

import gzip
import hashlib
import os
import re
import tempfile
from pathlib import Path


MAX_BYTES = 32 * 1024 * 1024


def _path(root: Path, source: str, scope_key: str, digest: str) -> Path:
    if not re.fullmatch(r"[a-z_]+", source) or not re.fullmatch(r"[a-z0-9_]+", scope_key):
        raise ValueError("Invalid archive key")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid digest")
    return Path(root) / source / scope_key / f"{digest}.json.gz"


def write_original(root: Path, source: str, scope_key: str, body: bytes) -> str:
    if len(body) > MAX_BYTES:
        raise ValueError("Original too large")
    digest = hashlib.sha256(body).hexdigest()
    path = _path(root, source, scope_key, digest)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path.parent, 0o700)
    if path.exists():
        if read_original(root, source, scope_key, digest) != body:
            raise ValueError("Archived original differs")
        return digest
    descriptor, name = tempfile.mkstemp(prefix="original-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(gzip.compress(body, mtime=0))
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return digest


def read_original(root: Path, source: str, scope_key: str, digest: str) -> bytes:
    path = _path(root, source, scope_key, digest)
    try:
        body = gzip.decompress(path.read_bytes())
    except (OSError, EOFError) as exc:
        raise ValueError("Archived original is corrupt") from exc
    if len(body) > MAX_BYTES or hashlib.sha256(body).hexdigest() != digest:
        raise ValueError("Archived original hash mismatch")
    return body
