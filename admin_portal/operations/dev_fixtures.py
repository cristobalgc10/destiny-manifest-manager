"""Offline development data: a tiny synthetic Manifest plus a replay of the recorded live sample.

Nothing here talks to Bungie. The Manifest is generated (names are obviously fake) and the live
responses come from the frozen ``fixtures/live_preview`` recording, re-dated to the current reset
cycle so the home page treats them as fresh.
"""

from __future__ import annotations

import json
import sqlite3
import zipfile
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .live_capture import reset_day
from .live_preview import FIXTURES
from .live_source import LiveResponse

DEV_VERSION = "dev-fixture-1"
LOCALES = {"es": "de prueba", "en": "sample"}
RECORDED_RESET = datetime(2026, 9, 22, 17, 0, tzinfo=timezone.utc)  # start of the recorded milestone week
WEAPON_SLOT, ARMOR_SLOT = 1498876634, 3448274439
EXTRA_ITEMS = (880001, 880002, 880003, 880004, 880005)


def _recorded(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def _signed(value: int) -> int:
    return value - 2**32 if value >= 2**31 else value


def _shift_dates(node, delta: timedelta):
    """Move every recorded ISO timestamp by ``delta`` so the sample looks like the current cycle."""
    if isinstance(node, dict):
        return {key: _shift_dates(value, delta) for key, value in node.items()}
    if isinstance(node, list):
        return [_shift_dates(value, delta) for value in node]
    if isinstance(node, str) and len(node) == 20 and node.endswith("Z") and node[:4].isdigit() and node[10] == "T":
        return (datetime.fromisoformat(node.replace("Z", "+00:00")) + delta).strftime("%Y-%m-%dT%H:%M:%SZ")
    return node


def live_samples(now: datetime) -> dict[str, dict]:
    """Recorded Bungie responses shifted to the reset cycle that contains ``now``."""
    start = datetime.combine(reset_day(now), RECORDED_RESET.timetz())
    delta = start - RECORDED_RESET
    return {name: _shift_dates(_recorded(name), delta) for name in ("milestones", "vendors")}


def live_response(source: str, now: datetime) -> LiveResponse:
    body = json.dumps(live_samples(now)[source], sort_keys=True, separators=(",", ":")).encode()
    return LiveResponse(body, now, 0, {})


def fetch_sample(source: str, _api_key, _token, _path, *, now: datetime) -> LiveResponse:
    """Drop-in for ``live_source.fetch_source`` used by ``run_cycle``."""
    if source not in ("milestones", "vendors"):
        raise ValueError("Dev fixtures cover only the public milestone and vendor sources")
    return live_response(source, now)


def _definition(label: str, number: int | str, locale: str, **extra) -> dict:
    return {"displayProperties": {"name": f"{label} {number} ({LOCALES[locale]})"}, "redacted": False, **extra}


def manifest_tables(locale: str) -> dict[str, list[tuple[int, dict]]]:
    """Definitions for every hash the live sample mentions, plus a few extra items."""
    milestones, vendors = _recorded("milestones")["Response"], _recorded("vendors")["Response"]
    items = [int(sale["itemHash"]) for entry in vendors["sales"]["data"].values() for sale in entry["saleItems"].values()]
    items = sorted(set(items) | set(EXTRA_ITEMS))
    activities = sorted({int(a["activityHash"]) for m in milestones.values() for a in m.get("activities", [])})
    item_rows = []
    for index, item in enumerate(items):
        weapon = index % 2 == 0
        item_rows.append((item, _definition(
            "Weapon" if weapon else "Armor", f"{index + 1:02d}", locale, equippable=True, itemType=3 if weapon else 2,
            itemCategoryHashes=[1] if weapon else [20], itemSubType=6 if weapon else 26,
            inventory={"tierType": 6 if weapon else 5, "tierTypeName": "Exotic" if weapon else "Legendary"},
            classType=3 if weapon else index % 3, defaultDamageType=(index % 4) + 2 if weapon else 0,
            equippingBlock={"equipmentSlotTypeHash": WEAPON_SLOT if weapon else ARMOR_SLOT},
            itemTypeDisplayName="Hand Cannon" if weapon else "Helmet")))
    return {
        "DestinyInventoryItemDefinition": [(_signed(key), body) for key, body in item_rows],
        "DestinyActivityDefinition": [(_signed(key), _definition("Activity", key, locale)) for key in activities],
        "DestinyMilestoneDefinition": [(_signed(int(key)), _definition("Milestone", key, locale)) for key in milestones],
        "DestinyVendorDefinition": [(_signed(int(key)), _definition("Vendor", key, locale))
                                    for key in vendors["vendors"]["data"]],
    }


def write_archive(directory: Path, tables: dict[str, list[tuple[int, dict]]]) -> Path:
    """Write a Bungie-style ``.content`` file (ZIP with one SQLite file of id/json tables)."""
    directory.mkdir(parents=True, exist_ok=True)
    database = directory / "world.sqlite"
    database.unlink(missing_ok=True)
    with closing(sqlite3.connect(database)) as db:
        for table, rows in tables.items():
            db.execute(f'CREATE TABLE "{table}" (id INTEGER PRIMARY KEY, json TEXT NOT NULL)')
            db.executemany(f'INSERT INTO "{table}" (id, json) VALUES (?, ?)', [(key, json.dumps(body)) for key, body in rows])
        db.commit()
    archive = directory / "world.content"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        bundle.write(database, "world.sqlite")
    return archive
