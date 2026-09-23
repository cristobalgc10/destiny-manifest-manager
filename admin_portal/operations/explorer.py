"""Validated read-only queries for the administrative definition explorer."""

from __future__ import annotations

import json

from manifest_manager.diff import field_changes
from manifest_manager.store import Store

from .catalog import _database_url


def capture_context(capture_id: int | None = None) -> dict | None:
    with Store(_database_url()) as store:
        if capture_id is None:
            capture_id = store.current_capture_id()
        if capture_id is None:
            return None
        capture = store.connection.execute(
            "SELECT id, version, detected_at, published_at FROM capture WHERE id=%s", (capture_id,)
        ).fetchone()
        if capture is None:
            return None
        locales = [row["locale"] for row in store.connection.execute(
            "SELECT locale FROM capture_source WHERE capture_id=%s ORDER BY locale", (capture_id,)
        ).fetchall()]
        previous = store.connection.execute(
            "SELECT max(id) AS id FROM capture WHERE id<%s", (capture_id,)
        ).fetchone()["id"]
    return {"capture": capture, "locales": locales, "previous_capture_id": previous}


def definition(locale: str, capture_id: int, type_name: str, key: str) -> dict | None:
    with Store(_database_url()) as store:
        return store.get(locale, type_name, key, capture_id)


def comparison(locale: str, old_capture: int, new_capture: int, type_name: str, key: str) -> dict:
    old = definition(locale, old_capture, type_name, key)
    new = definition(locale, new_capture, type_name, key)
    if old is None and new is None:
        return {"old": None, "new": None, "fields": []}
    old_content = {"body": old["body"], "columns": old["columns"]} if old else None
    new_content = {"body": new["body"], "columns": new["columns"]} if new else None
    return {"old": old, "new": new, "fields": [
        {"path": field["path"], "old": json.dumps(field.get("old"), ensure_ascii=False),
         "new": json.dumps(field.get("new"), ensure_ascii=False),
         "old_missing": field.get("old_missing", False), "new_missing": field.get("new_missing", False)}
        for field in field_changes(old_content, new_content)
    ]}


def capture_changes(capture_id: int, locale: str = "", kind: str = "", page: int = 1, page_size: int = 50) -> tuple[list[dict], bool]:
    with Store(_database_url()) as store:
        rows = store.connection.execute(
            """SELECT locale, type, key, kind, old_revision, new_revision
               FROM change_event WHERE capture_id=%s
                 AND (%s='' OR locale=%s) AND (%s='' OR kind=%s)
               ORDER BY locale, type, key LIMIT %s OFFSET %s""",
            (capture_id, locale, locale, kind, kind, page_size + 1, (page - 1) * page_size),
        ).fetchall()
    return rows[:page_size], len(rows) > page_size
