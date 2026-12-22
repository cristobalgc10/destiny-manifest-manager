import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import TestCase, override_settings

from admin_portal.operations.live_source import LiveResponse
from admin_portal.operations.models import BungieAccount, LiveCycle, LiveObservation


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

    def test_profile_interactables_are_stored_and_replaced_on_recapture(self):
        from admin_portal.operations.live_capture import run_cycle

        BungieAccount.objects.create(pk=1, membership_type=3, membership_id="1", characters={})
        instant = datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc)
        character = {"availableActivities": [{"activityHash": 55}], "availableActivityInteractables": [
            {"activityInteractableHash": 2913103485, "activityInteractableElementIndex": 2}]}
        sources = {
            "milestones": {}, "vendors": {"vendors": {"data": {}}, "sales": {"data": {}}},
            "profile": {"characters": {"data": {"10": {"classType": 1}}},
                        "characterActivities": {"data": {"10": character}}},
        }

        def capture():
            with TemporaryDirectory() as directory, \
                    patch("admin_portal.operations.live_capture.get_access_token", return_value="token"):
                run_cycle(date(2026, 9, 25), now=lambda: instant,
                          fetch=lambda name, *_args: response(sources[name], instant),
                          archive_root=Path(directory), manifest_capture_id=2, force=True)
            return LiveObservation.objects.get(source="profile")

        for _ in range(2):
            row = capture()
            self.assertEqual((row.status, row.interactables), ("published", {"1": [["2913103485", 2]]}))
        self.assertIsNone(LiveObservation.objects.get(source="milestones").interactables)
        del character["availableActivityInteractables"]
        row = capture()
        self.assertEqual((row.status, row.interactables, row.activities.count()), ("published", None, 1))


@override_settings(BUNGIE_API_KEY="test-key")
class DailyCaptureRobustnessTests(TestCase):
    def test_database_error_on_publication_is_recorded_and_retried_with_backoff(self):
        from django.db import DatabaseError
        from admin_portal.operations.live_capture import run_cycle

        instant = datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc)
        sources = {"milestones": {}, "vendors": {"vendors": {"data": {}}, "sales": {"data": {}}}}
        with TemporaryDirectory() as directory, \
                patch("admin_portal.operations.live_capture.publish_projection", side_effect=DatabaseError("boom")):
            cycle = run_cycle(date(2026, 9, 25), now=lambda: instant,
                              fetch=lambda name, *_args: response(sources[name], instant),
                              archive_root=Path(directory), manifest_capture_id=2)
        rows = LiveObservation.objects.filter(cycle=cycle)
        self.assertEqual(rows.count(), 2)
        for row in rows:
            self.assertEqual(row.status, "pending")
            self.assertEqual(row.last_error, "database_error")
            self.assertEqual(row.next_attempt_at, instant + timedelta(seconds=60))

    def test_throttle_is_capped_for_retry_and_sleep(self):
        from admin_portal.operations.live_capture import MAX_THROTTLE_SECONDS, run_cycle

        instant = datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc)
        payload = {"vendors": {"data": {}}, "sales": {"data": {}}}
        huge = LiveResponse(json.dumps({"ErrorCode": 1, "Response": payload}).encode(), instant, 86400, {})
        with TemporaryDirectory() as directory, patch("admin_portal.operations.live_capture.time.sleep") as sleep, \
                self.assertLogs("admin_portal.operations.live_capture", "WARNING"):
            run_cycle(date(2026, 9, 25), now=lambda: instant, fetch=lambda *_args: huge,
                      archive_root=Path(directory), manifest_capture_id=2)
        sleep.assert_called_with(MAX_THROTTLE_SECONDS)

    def test_retry_after_from_source_error_is_capped(self):
        from admin_portal.operations.live_capture import MAX_THROTTLE_SECONDS, run_cycle
        from admin_portal.operations.live_source import LiveSourceError

        instant = datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc)

        def fetch(*_args):
            raise LiveSourceError("bungie_error", 86400)

        with TemporaryDirectory() as directory, self.assertLogs("admin_portal.operations.live_capture", "WARNING"):
            cycle = run_cycle(date(2026, 9, 25), now=lambda: instant, fetch=fetch,
                              archive_root=Path(directory), manifest_capture_id=2)
        row = LiveObservation.objects.filter(cycle=cycle).first()
        self.assertEqual(row.next_attempt_at, instant + timedelta(seconds=MAX_THROTTLE_SECONDS))


class CaptureLiveBackoffTests(TestCase):
    def test_delay_grows_and_is_capped_at_fifteen_minutes(self):
        from admin_portal.operations.management.commands.capture_live import next_delay

        self.assertEqual(next_delay(0), 15)
        self.assertEqual([next_delay(n) for n in (1, 2, 3)], [30, 60, 120])
        self.assertEqual(next_delay(50), 900)

    def test_loop_backs_off_after_errors_and_resets_after_success(self):
        from django.core.management import call_command
        from io import StringIO

        sleeps = []
        calls = {"n": 0}

        def tick(_instant):
            calls["n"] += 1
            if calls["n"] in (1, 2, 4):
                raise RuntimeError("x")
            if calls["n"] == 5:
                raise KeyboardInterrupt

        module = "admin_portal.operations.management.commands.capture_live"
        with patch(module + ".tick", tick), patch(module + ".time.sleep", sleeps.append), \
                patch(module + ".connection"):
            from unittest.mock import MagicMock
            with patch(module + ".connection.cursor") as cursor:
                cursor.return_value.__enter__.return_value.fetchone.return_value = (True,)
                with self.assertRaises(KeyboardInterrupt):
                    call_command("capture_live", stderr=StringIO())
        self.assertEqual(sleeps, [30, 60, 15, 30])
