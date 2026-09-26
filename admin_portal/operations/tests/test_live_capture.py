import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import TestCase, override_settings

from admin_portal.operations.live_source import LiveResponse
from admin_portal.operations.models import LiveCycle, LiveObservation


def response(payload, instant):
    return LiveResponse(json.dumps({"ErrorCode": 1, "Response": payload}).encode(), instant, 0, {})


@override_settings(BUNGIE_API_KEY="test-key")
class DailyCaptureTests(TestCase):
    def test_one_cycle_publishes_public_sources_without_account(self):
        from admin_portal.operations.live_capture import run_cycle

        instant = datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc)
        sources = {
            "milestones": {"12": {"milestoneHash": 12, "startDate": "2026-09-25T17:00:00Z",
                                    "endDate": "2026-09-26T17:00:00Z", "activities": [{"activityHash": 55}]}},
            "vendors": {"vendors": {"data": {}}, "sales": {"data": {}}},
        }
        with TemporaryDirectory() as directory:
            cycle = run_cycle(date(2026, 9, 25), now=lambda: instant,
                              fetch=lambda name, *_args: response(sources[name], instant),
                              archive_root=Path(directory), manifest_capture_id=2)
            self.assertEqual(LiveCycle.objects.filter(reset_day=cycle.reset_day).count(), 1)
            self.assertEqual(LiveObservation.objects.filter(cycle=cycle, status="published").count(), 2)
            self.assertEqual(LiveObservation.objects.get(cycle=cycle, source="milestones").freshness, "confirmed_current")

    def test_old_source_retries_without_recapturing_successful_source(self):
        from admin_portal.operations.live_capture import run_cycle

        instant = datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc)
        called = []
        old = {"12": {"milestoneHash": 12, "endDate": "2026-09-24T17:00:00Z", "activities": []}}
        new = {"12": {"milestoneHash": 12, "startDate": "2026-09-25T17:00:00Z",
                       "endDate": "2026-09-26T17:00:00Z", "activities": []}}

        def fetch(name, *_args):
            called.append(name)
            return response((old if len(called) == 1 else new) if name == "milestones" else
                            {"vendors": {"data": {}}, "sales": {"data": {}}}, instant)

        with TemporaryDirectory() as directory:
            run_cycle(date(2026, 9, 25), now=lambda: instant, fetch=fetch,
                      archive_root=Path(directory), manifest_capture_id=2)
            self.assertEqual(LiveObservation.objects.get(source="milestones").status, "pending")
            instant += timedelta(seconds=61)
            run_cycle(date(2026, 9, 25), now=lambda: instant, fetch=fetch,
                      archive_root=Path(directory), manifest_capture_id=2)
            self.assertEqual(called, ["milestones", "vendors", "milestones"])
            self.assertEqual(LiveObservation.objects.get(source="milestones").status, "published")
