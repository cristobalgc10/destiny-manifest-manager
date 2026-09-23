"""Search names stored per revision, then intersect with presence at a capture."""

from __future__ import annotations

from .catalog import _database_url
from manifest_manager.store import Store
from manifest_manager.source import validate_locale


def search_definitions(
    locale: str, capture_id: int, query: str = "", type_filter: str = "",
    limit: int = 50, cursor: tuple[str, str] | None = None,
) -> list[dict]:
    validate_locale(locale)
    if not isinstance(capture_id, int) or capture_id < 1:
        raise ValueError("capture_id must be positive")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    query = query.strip()
    if len(query) > 200 or len(type_filter) > 200:
        raise ValueError("search filters are too long")
    if cursor is not None and (len(cursor[0]) > 200 or len(cursor[1]) > 512):
        raise ValueError("cursor is too long")
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    with Store(_database_url()) as store:
        rows = store.connection.execute(
            """SELECT s.locale, s.type, s.key, s.name, s.revision_id
               FROM definition_search s
               JOIN presence p ON p.revision_id=s.revision_id
               WHERE s.locale=%s AND p.locale=%s AND p.from_capture<=%s
                 AND (p.until_capture IS NULL OR p.until_capture>%s)
                 AND (%s='' OR s.type=%s)
                 AND (%s='' OR s.key=%s OR s.name ILIKE %s ESCAPE '\\')
                 AND (%s::text IS NULL OR (s.type, s.key) > (%s, %s))
               ORDER BY s.type, s.key LIMIT %s""",
            (locale, locale, capture_id, capture_id, type_filter, type_filter,
             query, query, f"%{escaped}%", cursor[0] if cursor else None,
             cursor[0] if cursor else "", cursor[1] if cursor else "", limit),
        ).fetchall()
    return rows
