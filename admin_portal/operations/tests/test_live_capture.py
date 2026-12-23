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
class CycleGuardTests(TestCase):
    """What is published belongs to the cycle, and a failed refresh never withdraws it."""

    DAY = date(2026, 9, 25)
    RESET = datetime(2026, 9, 25, 17, tzinfo=timezone.utc)

    def setUp(self):
        BungieAccount.objects.create(pk=1, membership_type=3, membership_id="1", characters={"0": "10"})
        self.instant = self.RESET + timedelta(minutes=1)
        self.minted, self.refresh, self.enabled = "2026-09-25T17:00:30Z", "2026-09-26T17:00:00Z", True
        self.broken, self.called = set(), []

    def fetch(self, name, *_args):
        from admin_portal.operations.live_source import LiveSourceError

        self.called.append(name)
        if name in self.broken:
            raise LiveSourceError("network_error")
        vendors = {"vendors": {"data": {"7": {"enabled": self.enabled, "nextRefreshDate": self.refresh},
                                        "8": {"enabled": True, "nextRefreshDate": "2026-09-29T17:00:00Z"}}},
                   "sales": {"data": {}}}
        return response({
            "milestones": {}, "vendors": vendors, "character_vendors": vendors,
            "profile": {"responseMintedTimestamp": self.minted, "characters": {"data": {"10": {"classType": 0}}},
                        "characterActivities": {"data": {"10": {"availableActivities": [{"activityHash": 55}]}}}},
        }[name], self.instant)

    def capture(self, force=False, manifest=2):
        from admin_portal.operations.live_capture import run_cycle

        self.called.clear()
        with TemporaryDirectory() as directory, \
                patch("admin_portal.operations.live_capture.get_access_token", return_value="token"):
            run_cycle(self.DAY, now=lambda: self.instant, fetch=self.fetch, archive_root=Path(directory),
                      manifest_capture_id=manifest, force=force)
        return {row.source: row for row in LiveObservation.objects.all()}

    def test_profile_generated_before_the_reset_is_retried(self):
        self.minted = "2026-09-25T16:59:59Z"
        row = self.capture()["profile"]
        self.assertEqual((row.status, row.last_error, row.freshness), ("pending", "old_cycle", "confirmed_old"))
        self.assertEqual(row.activities.count(), 0)
        self.minted = "2026-09-25T17:00:00Z"
        self.instant += timedelta(seconds=61)
        row = self.capture()["profile"]
        self.assertEqual((row.status, row.last_error, row.freshness), ("published", "", "observed_unconfirmed"))

    def test_vendors_due_exactly_at_the_reset_are_retried(self):
        self.refresh = "2026-09-25T17:00:00Z"
        rows = self.capture()
        for source in ("vendors", "character_vendors"):
            self.assertEqual((rows[source].status, rows[source].last_error), ("pending", "old_cycle"))

    def test_a_retired_vendor_does_not_block_the_others(self):
        for refresh, enabled in (("2026-09-20T17:00:00Z", True), ("2026-09-25T17:00:00Z", False)):
            with self.subTest(refresh=refresh, enabled=enabled):
                self.refresh, self.enabled = refresh, enabled
                rows = self.capture(force=True)
                for source in ("vendors", "character_vendors"):
                    self.assertEqual((rows[source].status, rows[source].last_error), ("published", ""))

    def test_first_publication_that_cannot_be_saved_stays_pending(self):
        from django.db import DatabaseError

        save = LiveObservation.save

        def fail_on_publish(row, *args, **kwargs):
            if row.status == "published" and "update_fields" not in kwargs:
                raise DatabaseError("deadlock")
            return save(row, *args, **kwargs)
        with patch.object(LiveObservation, "save", fail_on_publish), \
                self.assertLogs("admin_portal.operations.live_capture", "ERROR"):
            row = self.capture()["profile"]
        self.assertEqual((row.status, row.published_at, row.last_error), ("pending", None, "database_error"))

    def test_failed_retry_restores_data_withdrawn_by_an_older_version(self):
        self.capture()
        LiveObservation.objects.filter(source="profile").update(status="pending")
        self.broken = {"profile"}
        row = self.capture()["profile"]
        self.assertEqual((row.status, row.last_error), ("published", "network_error"))

    def test_missing_markers_still_publish(self):
        self.minted = self.refresh = None
        self.assertEqual({row.status for row in self.capture().values()}, {"published"})

    def test_new_manifest_reads_the_published_day_again_without_withdrawing_it(self):
        before = self.capture()["profile"]
        self.capture()
        self.assertEqual(self.called, [])
        self.instant += timedelta(minutes=12)
        self.broken = {"profile"}
        rows = self.capture(manifest=3)
        self.assertEqual(sorted(self.called), ["character_vendors", "milestones", "profile", "vendors"])
        self.assertEqual(rows["vendors"].manifest_capture_id, 3)
        self.assertEqual(rows["profile"].scheduled_at, self.instant)
        self.assertEqual((rows["profile"].status, rows["profile"].published_at, rows["profile"].manifest_capture_id),
                         ("published", before.published_at, 2))
        self.capture(manifest=3)
        self.assertEqual(self.called, [])
        self.broken = set()
        self.instant += timedelta(seconds=60)
        self.assertEqual(self.capture(manifest=3)["profile"].manifest_capture_id, 3)
        self.assertEqual(self.called, ["profile"])

    def test_pending_sources_are_retried_every_minute(self):
        self.broken = {"profile"}
        for _ in range(8):
            row = self.capture()["profile"]
            self.assertEqual(row.next_attempt_at, self.instant + timedelta(seconds=60))
            self.instant += timedelta(seconds=60)

    def test_failed_refresh_keeps_the_published_data_and_retries(self):
        before = self.capture()["profile"]
        self.instant += timedelta(hours=3)
        for failure in ("network", "old"):
            with self.subTest(failure=failure):
                self.broken = {"profile"} if failure == "network" else set()
                self.minted = "2026-09-25T16:59:59Z"
                row = self.capture(force=True)["profile"]
                self.assertEqual((row.status, row.published_at, row.freshness, row.original_sha256),
                                 ("published", before.published_at, before.freshness, before.original_sha256))
                self.assertEqual(row.activities.count(), 1)
                self.assertEqual(row.last_error, "network_error" if failure == "network" else "old_cycle")
        self.capture()
        self.assertEqual(self.called, [])
        self.minted = "2026-09-25T20:00:00Z"
        self.instant += timedelta(minutes=16)
        row = self.capture()["profile"]
        self.assertEqual(self.called, ["profile"])
        self.assertEqual((row.last_error, row.next_attempt_at, row.published_at), ("", None, self.instant))


@override_settings(BUNGIE_API_KEY="test-key")
class DailyCaptureRobustnessTests(TestCase):
    def test_database_error_on_publication_is_recorded_and_retried(self):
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
