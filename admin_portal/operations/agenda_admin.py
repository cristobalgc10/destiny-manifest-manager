"""Administrative contrast between the hypothetical rotation and the observed agenda (ADR-0022)."""

from __future__ import annotations

import logging
import time
from datetime import date

from . import agenda
from .models import LiveObservation
from .notifications import notify
from .public_agenda import ACTIVITY, VENDOR, _definitions, read_cycle, resolve_cycle
from .public_db import public_store

logger = logging.getLogger(__name__)
# Every key of agenda.resolve(), in page order.
LABELS = {
    "raids": "Incursiones", "dungeons": "Mazmorras", "featured": "Operaciones destacadas",
    "grandmaster": "Alerta de gran maestro", "weekly": "Crisol semanal", "daily": "Crisol diario",
    "iron_banner": "Estandarte de Hierro", "trials": "Pruebas de Osiris", "partition": "Partición",
    "simulation": "Simulación", "altars": "Altares de Reflexión", "wellspring": "Manantial",
    "terminal": "Sobrecarga de terminal", "nullification": "Anulación", "lightfall": "Misión de Eclipse",
    "witch_queen": "Misión de La Reina Bruja", "xur": "Xûr",
}
RETRY_SECONDS = 300
_last_checked = {"signature": None, "retry_at": 0.0}


def agenda_report(day: date) -> list[dict]:
    """One row per block: state, expected and observed hashes, and hashes to review."""
    inputs, capture, _ = read_cycle(day)
    rotation = agenda.expected(day)
    with public_store() as store:
        blocks = resolve_cycle(store, inputs, capture, "es")
        names = {}
        for table in (ACTIVITY, VENDOR):
            keys = {value for key, block in blocks.items() if (key == "xur") == (table == VENDOR)
                    for value in (*rotation.get(key, ()), *block.hashes, *block.review)}
            names.update(_definitions(store, capture[table], "es", table, keys,
                                      "r.body->'displayProperties'->'name'"))
    differing = set(agenda.mismatches(day, blocks))

    def items(hashes):
        return [{"hash": str(value), "name": names.get(value) or ""} for value in hashes]

    return [{"key": key, "label": label, "state": blocks[key].state, "reason": blocks[key].reason,
             # None: the block has no rotation to compare with.
             "expected": items(rotation[key]) if key in rotation else None,
             "observed": items(blocks[key].hashes), "review": items(blocks[key].review),
             "mismatch": key in differing} for key, label in LABELS.items()]


def _text(items):
    return ", ".join(f"{item['name']} ({item['hash']})" if item["name"] else item["hash"] for item in items) or "nada"


def alert_mismatches(day: date) -> None:
    """Send one alert per block and cycle. It never interrupts the capture."""
    if time.monotonic() < _last_checked["retry_at"]:
        return
    try:
        rows = list(LiveObservation.objects.filter(cycle__reset_day=day, source__in=("profile", "character_vendors"))
                    .order_by("pk").values_list("pk", "status", "published_at"))
        # A pending source already has its own alert.
        if not rows or any(status != "published" for _, status, _ in rows):
            return
        # The worker ticks every few seconds: resolve again only after something is republished.
        # shortcut: enabling Telegram later in the cycle does not send its alerts, persist the check if that matters
        if _last_checked["signature"] == (day, rows):
            return
        for row in agenda_report(day):
            if row["mismatch"]:
                expected = "sin rotación" if row["expected"] is None else _text(row["expected"])
                review = f" Por revisar: {_text(row['review'])}." if row["review"] else ""
                notify(f"agenda.mismatch:{day}:{row['key']}",
                       f"Agenda del {day}: {row['label']} no coincide con lo previsto. "
                       f"Previsto: {expected}. Observado: {_text(row['observed'])}.{review}", "failure")
        _last_checked["signature"] = (day, rows)
    except Exception:
        _last_checked["retry_at"] = time.monotonic() + RETRY_SECONDS
        logger.exception("agenda contrast failed")
