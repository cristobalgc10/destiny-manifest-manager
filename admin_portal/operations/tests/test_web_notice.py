import http.server
import os
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError
from uuid import uuid4

from django.test import SimpleTestCase, TestCase, TransactionTestCase

from admin_portal.operations import live_worker
from admin_portal.operations.jobs import enqueue
from admin_portal.operations.models import JobRequest, LiveCycle, LiveObservation, ManifestSchedule
from admin_portal.operations.web_notice import notify_web
from manifest_manager import worker
from manifest_manager.source import ManifestMetadata
from manifest_manager.store import Store
from manifest_manager.worker import run_one

from .helpers import reset_manifest_store
from .test_worker import test_database_url

INSIDE = datetime(2026, 10, 20, 17, 30, tzinfo=timezone.utc)


class NotifyWebTests(SimpleTestCase):
    def serve(self, status):
        seen = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                seen.append((self.path, self.headers["X-UD-Clave"], self.headers["Content-Type"]))
                self.send_response(status)
                self.end_headers()

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}/avisos/botin", seen

    def test_sends_the_key_in_a_header(self):
        url, seen = self.serve(204)
        with patch.dict(os.environ, {"WEB_NOTICE_URL": url, "WEB_NOTICE_KEY": "secreta"}):
            self.assertTrue(notify_web())
        # A form content type would be rejected by the website as cross-site.
        self.assertEqual(seen, [("/avisos/botin", "secreta", "application/json")])

    def test_rejection_and_outage_are_logged_without_the_key(self):
        url, _ = self.serve(404)
        for target in (url, "http://127.0.0.1:9/", "not a url"):
            with patch.dict(os.environ, {"WEB_NOTICE_URL": target, "WEB_NOTICE_KEY": "secreta"}), \
                    self.assertLogs("admin_portal.operations.web_notice", "WARNING") as logs:
                self.assertFalse(notify_web())
            self.assertNotIn("secreta", "".join(logs.output))

    def test_does_nothing_until_configured(self):
        with patch.dict(os.environ, {"WEB_NOTICE_URL": "", "WEB_NOTICE_KEY": ""}), patch("urllib.request.urlopen") as urlopen:
            notify_web()
        urlopen.assert_not_called()


class ManifestNoticeTests(TransactionTestCase):
    def setUp(self):
        ManifestSchedule.objects.get_or_create(pk="manifest")
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)

    def run_poll(self, **result):
        enqueue("poll", None, request_key=str(uuid4()))
        with patch("manifest_manager.worker.poll_once", **result), \
                patch("admin_portal.operations.web_notice.notify_web") as notice:
            run_one(test_database_url(), Path("/tmp"), "key")
        return notice

    def test_only_a_published_manifest_notifies(self):
        self.run_poll(return_value=None).assert_not_called()
        self.run_poll(side_effect=ValueError("bad")).assert_not_called()
        self.run_poll(return_value=7).assert_called_once_with()

    def test_website_down_leaves_the_job_succeeded(self):
        job = enqueue("poll", None, request_key=str(uuid4()))
        with patch("manifest_manager.worker.poll_once", return_value=7), \
                patch.dict(os.environ, {"WEB_NOTICE_URL": "http://127.0.0.1:9/", "WEB_NOTICE_KEY": "x"}), \
                self.assertLogs("admin_portal.operations.web_notice", "WARNING"):
            run_one(test_database_url(), Path("/tmp"), "key")
        job.refresh_from_db()
        self.assertEqual(job.status, "succeeded")


class DailyNoticeTests(TestCase):
    DAY, AT = date(2026, 9, 25), datetime(2026, 9, 25, 17, 2, tzinfo=timezone.utc)

    def setUp(self):
        cycle = LiveCycle.objects.create(reset_day=self.DAY)
        for source in ("vendors", "profile"):
            LiveObservation.objects.create(cycle=cycle, source=source, scope_key="k", status="pending")
        self.profile = LiveObservation.objects.filter(source="profile")
        for patcher in (patch.object(live_worker, "run_cycle"), patch.object(live_worker, "export_after_capture"),
                        patch.object(live_worker, "_noticed", None)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_notifies_once_per_reading_of_the_activities_without_waiting_for_vendors(self):
        with patch.object(live_worker, "notify_web", return_value=True) as notice:
            live_worker.tick(self.AT)
            notice.assert_not_called()
            self.profile.update(status="published", published_at=self.AT)
            live_worker.tick(self.AT)
            live_worker.tick(self.AT + timedelta(minutes=1))
            notice.assert_called_once_with()
            self.profile.update(published_at=self.AT + timedelta(minutes=12))
            live_worker.tick(self.AT + timedelta(minutes=13))
            self.assertEqual(notice.call_count, 2)

    def test_failed_notice_is_repeated(self):
        self.profile.update(status="published", published_at=self.AT)
        with patch.object(live_worker, "notify_web", side_effect=[False, True]) as notice:
            for _ in range(3):
                live_worker.tick(self.AT)
        self.assertEqual(notice.call_count, 2)


class WatchReleaseTests(TransactionTestCase):
    def setUp(self):
        ManifestSchedule.objects.update_or_create(pk="manifest", defaults={"enabled": True})
        patcher = patch.dict(worker._last_watch, {"at": None})
        patcher.start()
        self.addCleanup(patcher.stop)

    def watch(self, now=INSIDE, version="new", **fetch):
        fetch = fetch or {"return_value": ManifestMetadata(version, {"es": "/es"}, now)}
        with patch.object(Store, "snapshots", return_value=[{"version": "old"}]), \
                patch.object(Store, "latest_sources", return_value={"es": "/es"}), \
                patch("manifest_manager.worker.fetch_metadata", **fetch) as fetched:
            worker.watch_release(test_database_url(), "key", now)
        return fetched.call_count, JobRequest.objects.count()

    def activities(self, day, published_at, status="published"):
        cycle, _ = LiveCycle.objects.get_or_create(reset_day=day)
        LiveObservation.objects.update_or_create(cycle=cycle, source="profile", scope_key="profile",
                                                 defaults={"status": status, "published_at": published_at})

    def test_new_version_queues_one_import_even_if_it_fails(self):
        self.assertEqual(self.watch(), (1, 1))
        self.assertEqual(JobRequest.objects.get().kind, "poll")
        JobRequest.objects.update(status="failed")
        self.assertEqual(self.watch(INSIDE + timedelta(minutes=1)), (1, 1))

    def test_normal_day_closes_with_one_check_after_the_activities(self):
        day = INSIDE.date()
        self.assertEqual(self.watch(INSIDE, "old"), (1, 0))
        self.activities(day, INSIDE + timedelta(seconds=30))
        self.assertEqual(self.watch(INSIDE + timedelta(minutes=1), "old"), (1, 0))
        self.assertEqual(self.watch(INSIDE + timedelta(minutes=2), "old"), (0, 0))
        next_noon = datetime(2026, 10, 21, 12, tzinfo=timezone.utc)
        self.assertEqual(self.watch(next_noon, "old"), (0, 0))
        self.assertEqual(self.watch(next_noon.replace(hour=16, minute=54), "old"), (0, 0))
        self.assertEqual(self.watch(next_noon.replace(hour=16, minute=55), "old"), (1, 0))

    def test_maintenance_keeps_asking_past_midnight(self):
        self.activities(INSIDE.date(), None, "pending")
        for later in (0, 1, 180, 900):
            self.assertEqual(self.watch(INSIDE + timedelta(minutes=later), "old"), (1, 0))

    def test_a_failed_check_does_not_close_the_day(self):
        self.activities(INSIDE.date(), INSIDE - timedelta(minutes=5))
        with self.assertLogs("manifest_manager.worker", "WARNING"):
            self.assertEqual(self.watch(side_effect=URLError("maintenance")), (1, 0))
        self.assertEqual(self.watch(INSIDE + timedelta(minutes=1), "old"), (1, 0))
        self.assertEqual(self.watch(INSIDE + timedelta(minutes=2), "old"), (0, 0))

    def test_respects_a_disabled_schedule(self):
        ManifestSchedule.objects.update(enabled=False)
        self.assertEqual(self.watch(), (0, 0))
