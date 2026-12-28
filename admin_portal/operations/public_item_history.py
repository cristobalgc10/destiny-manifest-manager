"""History of one public Manifest definition, keyed by capture and locale."""

from __future__ import annotations

from manifest_manager.diff import field_changes

from .public_db import public_store
from .public_definitions import Definitions
from .public_item import load_related, project_item_definition
from .public_home import safe_media

ITEM_TYPE = "DestinyInventoryItemDefinition"
PAGE_SIZE = 20


def plug_set_option_refs(definition: dict) -> set[tuple[str, str]]:
    return {(ITEM_TYPE, str(item["plugItemHash"]))
            for item in definition.get("reusablePlugItems") or []
            if isinstance(item, dict) and isinstance(item.get("plugItemHash"), int)
            and item["plugItemHash"] > 0}


def timeline_rows(rows: list[dict]) -> list[dict]:
    return [{"capture_id": row["id"], "version": row["version"],
             "detected_at": row["detected_at"], "published_at": row["published_at"],
             "kind": row["kind"] or ("related_modified" if row.get("related_count") else "unchanged"),
             "direct": row["kind"] is not None,
             "related_count": 0 if row["kind"] == "added" else row.get("related_count", 0),
             "present": row["revision_id"] is not None} for row in rows]


def build_item_history(hash: str, locale: str, page: int = 1) -> dict | None:
    with public_store() as store:
        first = store.connection.execute(
            """SELECT MIN(capture_id) AS id FROM change_event
               WHERE locale=%s AND type=%s AND key=%s""", (locale, ITEM_TYPE, hash)
        ).fetchone()["id"]
        if first is None:
            return None
        base = """FROM capture c
            LEFT JOIN change_event e ON e.capture_id=c.id AND e.locale=%s AND e.type=%s AND e.key=%s
            LEFT JOIN presence p ON p.locale=%s AND p.type=%s AND p.key=%s
              AND p.from_capture<=c.id AND (p.until_capture IS NULL OR p.until_capture>c.id)
            LEFT JOIN revision r ON r.id=p.revision_id
            WHERE c.id >= %s AND (e.kind IS NOT NULL OR EXISTS (
              SELECT 1 FROM capture_source s WHERE s.capture_id=c.id AND s.locale=%s))"""
        params = (locale, ITEM_TYPE, hash, locale, ITEM_TYPE, hash, first, locale)
        total = store.connection.execute("SELECT count(*) AS n " + base, params).fetchone()["n"]
        rows = store.connection.execute(
            "SELECT c.id, c.version, c.detected_at, c.published_at, e.kind, p.revision_id, r.body "
            + base + " ORDER BY c.id DESC LIMIT %s OFFSET %s",
            (*params, PAGE_SIZE, (page - 1) * PAGE_SIZE),
        ).fetchall()
        refs = {row["id"]: _references(row["body"] or {}) for row in rows}
        plug_sets = Definitions(store)
        plug_sets.load((locale, kind, key, capture) for capture, addresses in refs.items()
                       for kind, key in addresses if kind == "DestinyPlugSetDefinition")
        for (_, _, _, capture), plug_set in plug_sets.found.items():
            if plug_set:
                refs[capture].update(plug_set_option_refs(plug_set["body"]))
        wanted = set().union(*refs.values()) if refs else set()
        if wanted:
            ordered = sorted(wanted)
            related_events = store.connection.execute(
                """WITH wanted(type, key) AS (SELECT * FROM unnest(%s::text[], %s::text[]))
                   SELECT e.capture_id, e.type, e.key FROM wanted w
                   JOIN change_event e ON e.type=w.type AND e.key=w.key
                   WHERE e.locale=%s AND e.capture_id=ANY(%s)""",
                ([kind for kind, _ in ordered], [key for _, key in ordered], locale, list(refs)),
            ).fetchall()
            counts = {}
            for event in related_events:
                capture = event["capture_id"]
                if (event["type"], event["key"]) in refs[capture]:
                    counts[capture] = counts.get(capture, 0) + 1
            for row in rows:
                row["related_count"] = counts.get(row["id"], 0)
        return {"schema_version": 1, "hash": hash, "locale": locale, "page": page,
                "page_size": PAGE_SIZE, "total": total, "events": timeline_rows(rows)}


def _references(body: dict) -> set[tuple[str, str]]:
    result = set()
    def add(kind, key):
        if isinstance(key, int) and key > 0:
            result.add((kind, str(key)))
    for key in ((body.get("stats") or {}).get("stats") or {}):
        if str(key).isdecimal():
            add("DestinyStatDefinition", int(key))
    for perk in body.get("perks") or []:
        if isinstance(perk, dict):
            add("DestinySandboxPerkDefinition", perk.get("perkHash"))
    for socket in (body.get("sockets") or {}).get("socketEntries") or []:
        if not isinstance(socket, dict):
            continue
        add(ITEM_TYPE, socket.get("singleInitialItemHash"))
        for option in socket.get("reusablePlugItems") or []:
            if isinstance(option, dict):
                add(ITEM_TYPE, option.get("plugItemHash"))
        for field in ("reusablePlugSetHash", "randomizedPlugSetHash"):
            add("DestinyPlugSetDefinition", socket.get(field))
    for field, kind in (("collectibleHash", "DestinyCollectibleDefinition"),
                        ("loreHash", "DestinyLoreDefinition"),
                        ("defaultDamageTypeHash", "DestinyDamageTypeDefinition")):
        add(kind, body.get(field))
    return result


def _stat_values(body: dict) -> dict[str, object]:
    return {str(key): entry.get("value") for key, entry in ((body.get("stats") or {}).get("stats") or {}).items()
            if isinstance(entry, dict)}


def _preview_items(body: dict) -> dict[str, dict]:
    items = {}
    for category in (body.get("preview") or {}).get("derivedItemCategories") or []:
        if not isinstance(category, dict):
            continue
        for item in category.get("items") or []:
            if not isinstance(item, dict):
                continue
            key = item.get("itemHash")
            if isinstance(key, int) and not isinstance(key, bool) and 0 < key <= 4294967295:
                items.setdefault(str(key), item)
    return items


def _preview_changes(old: dict | None, new: dict | None) -> tuple[dict, dict]:
    if old is None or new is None:
        return {}, {}
    before, after = _preview_items(old), _preview_items(new)
    return ({key: item for key, item in before.items() if key not in after},
            {key: item for key, item in after.items() if key not in before})


def _preview_labels(items: dict, definitions: dict) -> list[dict]:
    result = []
    for key, item in items.items():
        definition = definitions.get((ITEM_TYPE, key))
        display = (definition or {}).get("displayProperties") or {}
        result.append({"hash": key, "name": display.get("name") or item.get("itemName") or key,
                       "icon": safe_media(display.get("icon")) or safe_media(item.get("iconPath")),
                       "unresolved": definition is None})
    return result


def compare_definitions(hash: str, old_capture: int, new_capture: int,
                        old: dict | None, new: dict | None,
                        old_related: dict, new_related: dict,
                        technical: bool = False) -> dict:
    direct = field_changes(old, new)
    related = []
    related_summary = []
    unresolved = []
    old_refs, new_refs = _references(old or {}), _references(new or {})
    refs = old_refs | new_refs | old_related.keys() | new_related.keys()
    removed, added = _preview_changes(old, new)
    # Labels alone are not indirect dependencies. Keep real socket/plug-set references.
    dependencies = old_refs | new_refs
    for direct_refs, definitions in ((old_refs, old_related), (new_refs, new_related)):
        for address in direct_refs:
            if address[0] == "DestinyPlugSetDefinition":
                dependencies.update(plug_set_option_refs(definitions.get(address) or {}))
    refs -= {(ITEM_TYPE, key) for key in removed.keys() | added.keys()} - dependencies
    for kind, key in sorted(refs):
        for capture, direct_refs, definitions in ((old_capture, old_refs, old_related),
                                                  (new_capture, new_refs, new_related)):
            if (kind, key) in direct_refs and (kind, key) not in definitions:
                unresolved.append({"capture_id": capture, "type": kind, "key": key})
        before = old_related.get((kind, key))
        after = new_related.get((kind, key))
        if before is not None and after is not None and before is not after:
            changes = field_changes(before, after)
            if changes:
                entry = {"type": kind, "key": key, "count": len(changes)}
                if technical:
                    entry["changes"] = changes
                related.append(entry)
                old_display = before.get("displayProperties") or {}
                new_display = after.get("displayProperties") or {}
                related_summary.append({"type": kind, "key": key,
                                        "old_name": old_display.get("name") or key,
                                        "new_name": new_display.get("name") or key,
                                        "old_description": old_display.get("description") or "",
                                        "new_description": new_display.get("description") or ""})
    old_stats, new_stats = _stat_values(old or {}), _stat_values(new or {})
    def stat_name(key):
        definition = new_related.get(("DestinyStatDefinition", key)) or old_related.get(("DestinyStatDefinition", key)) or {}
        return (definition.get("displayProperties") or {}).get("name") or key
    stats = [{"hash": key,
              "name": stat_name(key),
              "old": old_stats.get(key), "new": new_stats.get(key)}
             for key in sorted(old_stats.keys() | new_stats.keys()) if old_stats.get(key) != new_stats.get(key)]
    old_name = ((old or {}).get("displayProperties") or {}).get("name")
    new_name = ((new or {}).get("displayProperties") or {}).get("name")
    old_description = ((old or {}).get("displayProperties") or {}).get("description")
    new_description = ((new or {}).get("displayProperties") or {}).get("description")
    old_flavor = (old or {}).get("flavorText")
    new_flavor = (new or {}).get("flavorText")
    def projected(body, capture, definitions):
        return (project_item_definition(hash, capture, {"body": body},
                                        lambda kind, key: definitions.get((kind, key)))
                if body is not None else None)
    old_view = projected(old, old_capture, old_related)
    new_view = projected(new, new_capture, new_related)
    old_sockets = {socket["index"]: socket for socket in (old_view or {}).get("sockets", [])}
    new_sockets = {socket["index"]: socket for socket in (new_view or {}).get("sockets", [])}
    sockets = []
    for index in sorted(old_sockets.keys() | new_sockets.keys()):
        before = old_sockets.get(index) or {}
        after = new_sockets.get(index) or {}
        if before != after:
            sockets.append({"index": index,
                            "old_initial": (before.get("initial") or {}).get("name"),
                            "new_initial": (after.get("initial") or {}).get("name"),
                            "old_possible_count": before.get("possible_count"),
                            "new_possible_count": after.get("possible_count")})
    old_perks = [perk["name"] for perk in (old_view or {}).get("perks", [])]
    new_perks = [perk["name"] for perk in (new_view or {}).get("perks", [])]
    summary = {"name": {"old": old_name, "new": new_name} if old_name != new_name else None,
               "description": {"old": old_description, "new": new_description}
               if old_description != new_description else None,
               "flavor_text": {"old": old_flavor, "new": new_flavor}
               if old_flavor != new_flavor else None,
               "stats": stats,
               "sockets": sockets,
               "perks": {"old": old_perks, "new": new_perks} if old_perks != new_perks else None,
               "related": related_summary,
               "preview_items": {"added": _preview_labels(added, new_related),
                                 "removed": _preview_labels(removed, old_related)}}
    result = {"schema_version": 1, "hash": hash, "old_capture": old_capture,
              "new_capture": new_capture, "old_present": old is not None,
              "new_present": new is not None, "summary": summary,
              "direct_count": len(direct), "related_count": len(related),
              "related_changes": related, "unresolved_references": unresolved}
    if technical:
        result["direct_changes"] = direct
    return result


def _read_changed_whole(definitions, locale, old_capture, old_related, new_capture, new_related):
    """Share the body of each definition that is the same revision and read the others whole: any field may differ."""
    def record(address, capture):
        return definitions.get(locale, *address, capture)

    changed = []
    for address in old_related.keys() & new_related.keys():
        if record(address, old_capture)["revision_id"] == record(address, new_capture)["revision_id"]:
            new_related[address] = old_related[address]
        else:
            changed.append(address)
    definitions.load([(locale, *address, capture) for address in changed
                      for capture in (old_capture, new_capture)], whole=True)
    for capture, related in ((old_capture, old_related), (new_capture, new_related)):
        related.update((address, record(address, capture)["body"]) for address in changed)


def compare_item_captures(hash: str, locale: str, old_capture: int,
                          new_capture: int, include_technical: bool = False) -> dict | None:
    with public_store() as store:
        metadata = store.connection.execute(
            """SELECT c.id, c.version, c.detected_at, c.published_at,
                 EXISTS(SELECT 1 FROM capture_source s WHERE s.capture_id=c.id AND s.locale=%s) AS has_locale,
                 EXISTS(SELECT 1 FROM change_event e WHERE e.capture_id=c.id AND e.locale=%s
                   AND e.type=%s AND e.key=%s) AS item_event
               FROM capture c WHERE c.id IN (%s, %s)""",
            (locale, locale, ITEM_TYPE, hash, old_capture, new_capture),
        ).fetchall()
        by_id = {row["id"]: row for row in metadata}
        if any(id not in by_id or not (by_id[id]["has_locale"] or by_id[id]["item_event"])
               for id in (old_capture, new_capture)):
            return None
        old_row = store.get(locale, ITEM_TYPE, hash, old_capture)
        new_row = store.get(locale, ITEM_TYPE, hash, new_capture)
        if old_row is None and new_row is None:
            return None
        old_body = old_row["body"] if old_row else None
        new_body = new_row["body"] if new_row else None
        removed, added = _preview_changes(old_body, new_body)
        definitions = Definitions(store)
        old_related = load_related(definitions, locale, old_capture, old_body,
                                   extra_references=((ITEM_TYPE, key) for key in removed)) if old_body is not None else {}
        new_related = load_related(definitions, locale, new_capture, new_body,
                                   extra_references=((ITEM_TYPE, key) for key in added)) if new_body is not None else {}
        _read_changed_whole(definitions, locale, old_capture, old_related, new_capture, new_related)
        result = compare_definitions(hash, old_capture, new_capture, old_body, new_body,
                                     old_related, new_related, include_technical)
        result["locale"] = locale
        result["old"] = {key: by_id[old_capture][key] for key in ("id", "version", "detected_at", "published_at")}
        result["new"] = {key: by_id[new_capture][key] for key in ("id", "version", "detected_at", "published_at")}
        return result
