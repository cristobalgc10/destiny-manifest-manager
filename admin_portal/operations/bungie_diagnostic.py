"""One-shot, deliberately bounded summary of authenticated Bungie data."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class BungieDiagnosticError(Exception):
    """A Bungie response cannot be used for this diagnostic."""


CLASSES = {0: "Titan", 1: "Hunter", 2: "Warlock"}
MAX_RESPONSE_BYTES = 8 * 1024 * 1024


def _get_json(path: str, api_key: str, token: str) -> dict:
    request = Request(
        "https://www.bungie.net/Platform/" + path,
        headers={
            "X-API-Key": api_key,
            "Authorization": f"Bearer {token}",
            "User-Agent": "UniversoDestiny-Diagnostic/1",
        },
    )
    try:
        with urlopen(request, timeout=5) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise BungieDiagnosticError("upstream_unavailable") from exc
    if len(raw) > MAX_RESPONSE_BYTES:
        raise BungieDiagnosticError("response_too_large")
    try:
        body = json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise BungieDiagnosticError("invalid_json") from exc
    if not isinstance(body, dict) or body.get("ErrorCode") != 1:
        if isinstance(body, dict) and body.get("ThrottleSeconds", 0):
            raise BungieDiagnosticError("throttled")
        raise BungieDiagnosticError("api_error")
    if not isinstance(body.get("Response"), dict):
        raise BungieDiagnosticError("missing_response")
    return body["Response"]


def _component_data(response: dict, name: str) -> tuple[str, dict | None]:
    component = response.get(name)
    if not isinstance(component, dict):
        return "unavailable", None
    if component.get("errorCode") not in (None, 1):
        return "denied", None
    data = component.get("data")
    if not isinstance(data, dict):
        return "unavailable", None
    return "ok", data


def _choose_profile(memberships: dict) -> tuple[str, dict | None]:
    candidates = memberships.get("destinyMemberships")
    if not isinstance(candidates, list) or not candidates:
        return "no_profile", None
    primary = memberships.get("primaryMembershipId")
    if primary is not None:
        selected = [item for item in candidates if item.get("membershipId") == primary]
        if len(selected) == 1:
            return "selected", selected[0]
    if len(candidates) == 1:
        return "selected", candidates[0]
    return "ambiguous_profile", None


def _activity_summary(response: dict, character_id: str) -> dict:
    status, data = _component_data(response, "characterActivities")
    if status != "ok":
        return {"status": status}
    entry = data.get(character_id)
    if not isinstance(entry, dict) or not isinstance(entry.get("availableActivities"), list):
        return {"status": "unavailable"}
    activities = entry["availableActivities"]
    return {
        "status": "ok",
        "activity_count": len(activities),
        "activity_hashes": sorted({item["activityHash"] for item in activities
                                   if isinstance(item, dict) and isinstance(item.get("activityHash"), int)}),
        "modifier_hashes": sorted({value for item in activities if isinstance(item, dict)
                                   for value in item.get("modifierHashes", []) if isinstance(value, int)}),
        "visible_reward_count": sum(len(item.get("visibleRewards", [])) for item in activities
                                    if isinstance(item, dict) and isinstance(item.get("visibleRewards"), list)),
    }


def _vendor_summary(response: dict) -> dict:
    vendor_status, vendors = _component_data(response, "vendors")
    sales_status, sales = _component_data(response, "sales")
    categories_status, _ = _component_data(response, "categories")
    if vendor_status != "ok":
        return {"status": vendor_status, "sales_status": sales_status,
                "categories_status": categories_status}
    rows = []
    total_sales = 0
    for key, vendor in vendors.items():
        if not isinstance(vendor, dict):
            continue
        items = ((sales or {}).get(key) or {}).get("saleItems", {})
        if not isinstance(items, dict):
            items = {}
        total_sales += len(items)
        rows.append({
            "hash": vendor.get("vendorHash") if isinstance(vendor.get("vendorHash"), int) else int(key),
            "location_index": vendor.get("vendorLocationIndex"),
            "sale_count": len(items) if sales_status == "ok" else None,
            "item_hashes": sorted({item["itemHash"] for item in items.values()
                                   if isinstance(item, dict) and isinstance(item.get("itemHash"), int)}),
        })
    return {
        "status": "ok" if sales_status == "ok" and categories_status == "ok" else "partial",
        "sales_status": sales_status,
        "categories_status": categories_status,
        "vendor_count": len(rows),
        "sale_count": total_sales if sales_status == "ok" else None,
        "vendors": sorted(rows, key=lambda row: row["hash"]),
    }


def run_diagnostic(api_key: str, access_token: str) -> dict:
    """Fetch one profile and at most three character vendor responses."""
    report = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "manifest_capture": None,
        "profile_status": "unavailable",
        "classes": [],
        "activities": {},
        "vendors": {},
    }
    memberships = _get_json("User/GetMembershipsForCurrentUser/", api_key, access_token)
    status, selected = _choose_profile(memberships)
    report["profile_status"] = status
    if selected is None:
        return report
    membership_type = selected.get("membershipType")
    membership_id = selected.get("membershipId")
    if not isinstance(membership_type, int) or not str(membership_id).isdigit():
        report["profile_status"] = "invalid_profile"
        return report
    base = f"Destiny2/{membership_type}/Profile/{membership_id}/"
    profile = _get_json(base + "?components=100,200,204", api_key, access_token)
    character_status, characters = _component_data(profile, "characters")
    if character_status != "ok":
        report["profile_status"] = "characters_" + character_status
        return report
    for character_id, character in list(characters.items())[:3]:
        if not isinstance(character, dict):
            continue
        class_name = CLASSES.get(character.get("classType"))
        if class_name is None or class_name in report["classes"] or not str(character_id).isdigit():
            continue
        report["classes"].append(class_name)
        report["activities"][class_name] = _activity_summary(profile, character_id)
        try:
            response = _get_json(base + f"Character/{character_id}/Vendors/?components=400,401,402",
                                 api_key, access_token)
            report["vendors"][class_name] = _vendor_summary(response)
        except (BungieDiagnosticError, TimeoutError, OSError):
            report["vendors"][class_name] = {"status": "partial", "reason": "upstream_unavailable"}
    return report
