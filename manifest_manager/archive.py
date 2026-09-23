from __future__ import annotations

import base64
import hashlib
import json
import os
import sqlite3
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


class ArchiveError(ValueError):
    pass


@dataclass(frozen=True)
class ArchiveInfo:
    sha256: str
    size_bytes: int
    table_counts: dict[str, int]
    schemas: dict[str, list[dict]]


@dataclass(frozen=True)
class ManifestRow:
    table: str
    key: str
    body: object
    columns: dict
    digest: str


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _json_value(value: object) -> object:
    if isinstance(value, bytes):
        return {"base64": base64.b64encode(value).decode("ascii")}
    return value


def _key_value(value: object) -> object:
    if isinstance(value, int) and value < 0 and value >= -(2**31):
        return value + 2**32
    return value


def _open_sqlite(archive: Path):
    try:
        zf = zipfile.ZipFile(archive)
    except (OSError, zipfile.BadZipFile) as exc:
        raise ArchiveError(f"Invalid archive: {archive}") from exc
    members = [entry for entry in zf.infolist() if not entry.is_dir()]
    if len(members) != 1:
        zf.close()
        raise ArchiveError("Expected exactly one SQLite file in Bungie archive")
    temp_root = os.getenv("SQLITE_TMP_DIR")
    if temp_root:
        Path(temp_root).mkdir(parents=True, exist_ok=True)
    temporary = tempfile.TemporaryDirectory(dir=temp_root)
    db_path = Path(temporary.name) / "world.sqlite"
    try:
        with zf.open(members[0]) as source, db_path.open("wb") as target:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                target.write(chunk)
        db = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ArchiveError("SQLite integrity check failed")
        return zf, temporary, db
    except Exception:
        zf.close()
        temporary.cleanup()
        raise


def _schema(db: sqlite3.Connection) -> dict[str, list[dict]]:
    tables = [
        row[0]
        for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]
    if not tables:
        raise ArchiveError("Manifest contains no tables")
    result = {}
    for table in tables:
        columns = [dict(row) for row in db.execute(f"PRAGMA table_info({_quote(table)})")]
        names = {column["name"] for column in columns}
        primary = sorted((column for column in columns if column["pk"]), key=lambda col: col["pk"])
        if "json" not in names or not (primary or "id" in names):
            raise ArchiveError(f"Table {table!r} has no JSON or stable key")
        result[table] = columns
    return result


def inspect_archive(archive: Path) -> ArchiveInfo:
    zf, temporary, db = _open_sqlite(archive)
    try:
        schemas = _schema(db)
        counts = {table: db.execute(f"SELECT count(*) FROM {_quote(table)}").fetchone()[0] for table in schemas}
        return ArchiveInfo(file_sha256(archive), archive.stat().st_size, counts, schemas)
    finally:
        db.close()
        zf.close()
        temporary.cleanup()


def rows_from_archive(archive: Path) -> Iterator[ManifestRow]:
    zf, temporary, db = _open_sqlite(archive)
    try:
        for table, schema in _schema(db).items():
            primary = sorted((column for column in schema if column["pk"]), key=lambda col: col["pk"])
            key_columns = [column["name"] for column in primary] or ["id"]
            cursor = db.execute(f"SELECT * FROM {_quote(table)}")
            while batch := cursor.fetchmany(1000):
                for row in batch:
                    try:
                        body = json.loads(row["json"])
                    except (TypeError, ValueError) as exc:
                        raise ArchiveError(f"Invalid JSON in {table}") from exc
                    keys = [_key_value(row[column]) for column in key_columns]
                    if any(value is None for value in keys):
                        raise ArchiveError(f"Null key in {table}")
                    key = str(keys[0]) if len(keys) == 1 else json.dumps(keys, separators=(",", ":"))
                    columns = {name: _json_value(row[name]) for name in row.keys() if name != "json"}
                    canonical = json.dumps({"body": body, "columns": columns}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
                    yield ManifestRow(table, key, body, columns, digest)
    finally:
        db.close()
        zf.close()
        temporary.cleanup()
