"""Allowlisted name search at the published Manifest capture."""

from __future__ import annotations


from .public_db import public_store, reject_control_chars
from .public_definitions import Definitions
from .public_home import _manifest_label


TABLES = {
    "DestinyInventoryItemDefinition": ("item", "items"),
    "DestinyActivityDefinition": ("activity", "activities"),
    "DestinyVendorDefinition": ("vendor", "vendors"),
}


def validate_search(locale: str, query: str, kind: str) -> tuple[str, str]:
    reject_control_chars(locale, query, kind)
    query = query.strip()
    if locale not in {"es", "en"} or kind not in {"", "item", "activity", "vendor"}:
        raise ValueError("invalid filter")
    if not 2 <= len(query) <= 120 and not (query.isdecimal() and 1 <= len(query) <= 20):
        raise ValueError("invalid query")
    return query, kind


def search_public_definitions(locale: str, query: str, kind: str = "") -> dict:
    query, kind = validate_search(locale, query, kind)
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    table = next((name for name, (key, _) in TABLES.items() if key == kind), "")
    with public_store() as store:
        capture_id = store.current_capture_id()
        if capture_id is None:
            return {"schema_version": 1, "capture_id": None, "results": []}
        rows = store.connection.execute(
            """SELECT s.type, s.key, s.name FROM definition_search s
               JOIN presence p ON p.revision_id=s.revision_id
               WHERE s.locale=%s AND p.locale=%s AND p.from_capture<=%s
                 AND (p.until_capture IS NULL OR p.until_capture>%s)
                 AND s.type = ANY(%s)
                 AND (%s='' OR s.type=%s)
                 AND (s.key=%s OR s.name ILIKE %s ESCAPE '\\')
               ORDER BY CASE WHEN lower(s.name)=lower(%s) THEN 0 WHEN s.key=%s THEN 1
                             WHEN s.name ILIKE %s ESCAPE '\\' THEN 2 ELSE 3 END,
                        s.name, s.key LIMIT 30""",
            (locale, locale, capture_id, capture_id, list(TABLES), table, table,
             query, f"%{escaped}%", query, query, f"{escaped}%"),
        ).fetchall()
        definitions = Definitions(store)
        definitions.load((locale, row["type"], row["key"], capture_id) for row in rows)
        results = []
        for row in rows:
            public_kind, segment = TABLES[row["type"]]
            art = _manifest_label(definitions, capture_id, locale, row["type"], row["key"])
            results.append({"kind": public_kind, "hash": row["key"], "name": row["name"],
                            "icon": art["icon"], "url": f"/{segment}/{row['key']}"})
    return {"schema_version": 1, "capture_id": capture_id, "results": results}
