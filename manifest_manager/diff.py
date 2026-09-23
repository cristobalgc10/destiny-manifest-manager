from __future__ import annotations


def classify_change(was_present: bool, is_present: bool, ever_seen: bool, changed: bool) -> str | None:
    if not was_present and is_present:
        return "reappeared" if ever_seen else "added"
    if was_present and not is_present:
        return "removed"
    if was_present and is_present and changed:
        return "modified"
    return None


def _path(parent: str, part: object) -> str:
    text = str(part).replace("~", "~0").replace("/", "~1")
    return parent + "/" + text


def field_changes(old: object, new: object, parent: str = "") -> list[dict]:
    result: list[dict] = []
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(old.keys() | new.keys()):
            path = _path(parent, key)
            if key not in old:
                result.append({"path": path, "old_missing": True, "new": new[key]})
            elif key not in new:
                result.append({"path": path, "old": old[key], "new_missing": True})
            else:
                result.extend(field_changes(old[key], new[key], path))
    elif isinstance(old, list) and isinstance(new, list):
        for index in range(max(len(old), len(new))):
            path = _path(parent, index)
            if index >= len(old):
                result.append({"path": path, "old_missing": True, "new": new[index]})
            elif index >= len(new):
                result.append({"path": path, "old": old[index], "new_missing": True})
            else:
                result.extend(field_changes(old[index], new[index], path))
    elif old != new or type(old) is not type(new):
        result.append({"path": parent or "", "old": old, "new": new})
    return result
