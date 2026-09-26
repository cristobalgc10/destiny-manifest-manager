import json
import os
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
import django
django.setup()

from django.test import RequestFactory
from django.urls import resolve
from admin_portal.operations.public_calendar import project_calendar_month, validate_month
from admin_portal.operations.tests.test_public_discovery import related


class PublicCalendarTests(TestCase):
    def test_one_month_has_daily_and_tuesday_weekly_resets(self):
        result = project_calendar_month("2026-09", [], datetime(2026, 9, 26, tzinfo=timezone.utc), lambda *args: {})
        daily = [row for row in result["events"] if row["kind"] == "daily_reset"]
        weekly = [row for row in result["events"] if row["kind"] == "weekly_reset"]
        self.assertEqual(len(daily), 30)
        self.assertEqual(weekly[0]["at"], "2026-09-01T17:00:00+00:00")
        self.assertEqual(len(weekly), 5)

    def test_past_observation_has_activity_and_missing_day_is_not_empty_activity(self):
        activity = SimpleNamespace(milestone_hash="12", activity_hash="55")
        row = SimpleNamespace(source="milestones", scope_key="public", status="published",
                              cycle=SimpleNamespace(reset_day=date(2026, 9, 25)),
                              published_at=datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc),
                              manifest_capture_id=2, freshness="observed_unconfirmed",
                              declared_dates={"12": {"endDate": "2026-09-29T17:00:00Z"}},
                              activities=related(activity))
        result = project_calendar_month("2026-09", [row], datetime(2026, 9, 26, tzinfo=timezone.utc),
                                        lambda *args: {"name": "Último deseo"})
        self.assertEqual(result["days"]["2026-09-25"]["status"], "observed")
        self.assertEqual(result["days"]["2026-09-24"]["status"], "missing")
        self.assertEqual(result["days"]["2026-09-25"]["activities"][0]["name"], "Último deseo")
        self.assertFalse(any(event["kind"] == "vendor" for event in result["events"]))

    def test_month_limits_reject_invalid_or_distant_month(self):
        now = datetime(2026, 9, 26, tzinfo=timezone.utc)
        for month in ("2026-13", "2026-9", "2027-10", "2026-07"):
            with self.assertRaises(ValueError):
                validate_month(month, now, "2026-08")

    @patch("admin_portal.operations.public_calendar_view.build_public_calendar")
    def test_calendar_endpoint_is_cached(self, build):
        build.return_value = {"schema_version": 1, "month": "2026-09", "events": [], "days": {}}
        request = RequestFactory().get("/api/public/calendar/?month=2026-09&lang=es")
        route = resolve(request.path)
        response = route.func(request, **route.kwargs)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "public, max-age=60")
        self.assertEqual(json.loads(response.content)["month"], "2026-09")
