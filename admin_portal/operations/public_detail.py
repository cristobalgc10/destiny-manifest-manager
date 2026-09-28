"""Small, public activity/vendor reads over published observations."""

from __future__ import annotations

from datetime import date, datetime

from manifest_manager.store import Store

from .catalog import _database_url
from .models import LiveObservation, LiveVendor
from .public_home import _latest_observations, _manifest_label, project_public_home


def _project(rows, now, locale, sale_limit=8, row_limit=24):
    with Store(_database_url()) as store:
        labels = {}

        def label(capture_id, language, table, key):
            cache_key = (capture_id, language, table, str(key))
            if cache_key not in labels:
                labels[cache_key] = _manifest_label(store, *cache_key)
            return labels[cache_key]

        return project_public_home(rows, now, locale, label, sale_limit=sale_limit, row_limit=row_limit)


def build_public_detail(kind: str, hash: str, now: datetime, locale: str, day: date | None = None) -> dict | None:
    if day is not None:
        rows = []
        for source, scope in (("milestones", "public"), ("profile", "profile")):
            observation = (LiveObservation.objects.filter(source=source, scope_key=scope,
                                                           status="published", cycle__reset_day=day)
                           .order_by("-published_at").first())
            if observation is not None:
                rows.append(observation)
    else:
        rows = _latest_observations(vendor_hashes={hash} if kind == "vendors" else set())
    projected = _project(rows, now, locale, sale_limit=None, row_limit=None)
    found = next((row for row in projected[kind] if row["hash"] == hash), None)
    return {"schema_version": 1, **found} if found else None


def build_public_directory(kind: str, page: int, now: datetime, locale: str) -> dict:
    page_size = 12
    rows = _latest_observations(vendor_hashes=set())
    if kind == "activities":
        projected = _project(rows, now, locale, row_limit=None)
        items = projected["activities"]
        return {"schema_version": 1, "page": page, "total": len(items),
                "results": items[(page - 1) * page_size:page * page_size]}
    hashes = list(LiveVendor.objects.filter(observation__in=rows, observation__status="published",
                                            enabled=True, sales__isnull=False)
                  .order_by("vendor_hash").values_list("vendor_hash", flat=True).distinct())
    selected = hashes[(page - 1) * page_size:page * page_size]
    projected = _project(_latest_observations(vendor_hashes=selected), now, locale,
                         sale_limit=4, row_limit=None) if selected else {"vendors": []}
    by_hash = {row["hash"]: row for row in projected["vendors"]}
    return {"schema_version": 1, "page": page, "total": len(hashes),
            "results": [by_hash[key] for key in selected if key in by_hash]}
