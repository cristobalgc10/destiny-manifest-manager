"""Verified historical Bungie sample for reviewing admin layouts."""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "live_preview"
DIGESTS = {
    "milestones": "5af9a22faa0029d71c6757b8d52fec4bb791127c9520e7b3bdb275b00d4a504b",
    "vendors": "4f55123632a975db57a9fcd2d29ad7f7b1591cee64cec9fe9e9ab1870e90c23f",
}


class PreviewError(ValueError):
    """The frozen sample is missing or cannot be trusted."""


def _source(root: Path, name: str) -> tuple[dict, str]:
    try:
        raw = (root / f"{name}.json").read_bytes()
        digest = sha256(raw).hexdigest()
        if digest != DIGESTS[name]:
            raise PreviewError(f"SHA-256 incorrecto para {name}")
        document = json.loads(raw)
        if document["ErrorCode"] != 1 or not isinstance(document["Response"], dict):
            raise PreviewError(f"Respuesta no válida para {name}")
        return document["Response"], raw.decode("utf-8")
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise PreviewError(f"Muestra no disponible: {name}") from exc


def load_preview(root: Path = FIXTURES) -> dict:
    """Parse only fields present in the recorded public responses."""
    root = Path(root)
    milestones, milestones_raw = _source(root, "milestones")
    vendors_response, vendors_raw = _source(root, "vendors")
    try:
        observations = json.loads((root / "observations.json").read_text(encoding="utf-8"))
        if not isinstance(observations, list) or not observations:
            raise PreviewError("No hay observaciones de la muestra")
        if any(row["sha256"] != DIGESTS[row["source"]] for row in observations):
            raise PreviewError("La observación no coincide con el original")
        activities = []
        for key, value in milestones.items():
            activities.append({
                "hash": key,
                "activity_hashes": [str(item["activityHash"]) for item in value.get("activities", [])],
                "start_date": value.get("startDate"),
                "end_date": value.get("endDate"),
                "date_known": bool(value.get("startDate") and value.get("endDate")),
            })
        vendors = []
        for key, value in vendors_response["vendors"]["data"].items():
            sale_items = vendors_response.get("sales", {}).get("data", {}).get(key, {}).get("saleItems", {})
            vendors.append({
                "hash": key,
                "enabled": value.get("enabled"),
                "next_refresh_date": value.get("nextRefreshDate"),
                "location_known": False,
                "sale_items": [{
                    "index": index,
                    "item_hash": str(item["itemHash"]),
                    "quantity": item.get("quantity"),
                    "costs": [{"item_hash": str(cost["itemHash"]), "quantity": cost.get("quantity")}
                              for cost in item.get("costs", [])],
                } for index, item in sale_items.items()],
            })
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise PreviewError("Estructura incompleta de la muestra") from exc
    observations.sort(key=lambda row: row["received_at"], reverse=True)
    by_source = {
        name: {
            "sha256": digest,
            "observed_at": next((row["received_at"] for row in observations if row["source"] == name), None),
            "path": next((row["path"] for row in observations if row["source"] == name), ""),
            "raw_json": raw,
        }
        for name, digest, raw in (("milestones", DIGESTS["milestones"], milestones_raw),
                                  ("vendors", DIGESTS["vendors"], vendors_raw))
    }
    return {
        "sample": True,
        "manifest_capture_id": 2,
        "observed_at": observations[0]["received_at"],
        "sources": by_source,
        "activities": activities,
        "vendors": vendors,
        "observations": observations,
    }
