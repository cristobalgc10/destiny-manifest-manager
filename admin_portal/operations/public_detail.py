"""Small, public activity/vendor reads over published observations."""

from __future__ import annotations

from datetime import date, datetime


from .models import LiveObservation
from .public_home import _latest_observations, _load_rows, _project_loaded, _vendors_with_sales


def _project(rows, now, locale, vendor_hashes=(), activities=True, sale_limit=8):
    _load_rows(rows, vendor_hashes, activities)
    return _project_loaded(rows, now, locale, sale_limit=sale_limit, row_limit=None)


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
        rows = _latest_observations()
    projected = _project(rows, now, locale, {hash} if kind == "vendors" else (), sale_limit=None)
    found = next((row for row in projected[kind] if row["hash"] == hash), None)
    return {"schema_version": 1, **found} if found else None


def build_public_directory(kind: str, page: int, now: datetime, locale: str) -> dict:
    page_size = 12
    rows = _latest_observations()
    if kind == "activities":
        items = _project(rows, now, locale)["activities"]
        return {"schema_version": 1, "page": page, "total": len(items),
                "results": items[(page - 1) * page_size:page * page_size]}
    hashes = list(_vendors_with_sales(rows).order_by("vendor_hash").values_list("vendor_hash", flat=True).distinct())
    selected = hashes[(page - 1) * page_size:page * page_size]
    vendors = _project(rows, now, locale, selected, activities=False, sale_limit=4)["vendors"] if selected else []
    by_hash = {row["hash"]: row for row in vendors}
    return {"schema_version": 1, "page": page, "total": len(hashes),
            "results": [by_hash[key] for key in selected if key in by_hash]}
