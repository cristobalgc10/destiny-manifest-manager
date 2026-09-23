from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from django.conf import settings
from django.test import TransactionTestCase
from django.utils import timezone

from admin_portal.operations.jobs import enqueue
from admin_portal.operations.models import JobRequest, ManifestSchedule
from manifest_manager.store import Store
from manifest_manager.worker import run_one

from .helpers import reset_manifest_store


def test_database_url():
    database = settings.DATABASES["default"]
    return (f"postgresql://{database['USER']}:{database['PASSWORD']}@"
            f"{database['HOST']}:{database['PORT']}/{database['NAME']}")


class WorkerTests(TransactionTestCase):
    def setUp(self):
        ManifestSchedule.objects.get_or_create(pk="manifest")
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)

    def test_poll_job_uses_existing_store_and_records_success(self):
        job = enqueue("poll", None, request_key="test-poll")
        with patch("manifest_manager.worker.poll_once", return_value=None):
            self.assertTrue(run_one(test_database_url(), Path("/tmp"), "test-key"))
        job.refresh_from_db()
        self.assertEqual(job.status, "succeeded")
        self.assertEqual(job.result, {"new_capture": None})
        self.assertIsNotNone(ManifestSchedule.objects.get(pk="manifest").last_checked_at)

    def test_three_failures_end_job_without_publishing_capture(self):
        job = enqueue("poll", None, request_key="test-failure")
        with patch("manifest_manager.worker.poll_once", side_effect=RuntimeError("Bungie unavailable")):
            for attempt in range(3):
                self.assertTrue(run_one(test_database_url(), Path("/tmp"), "test-key"))
                job.refresh_from_db()
                self.assertEqual(job.attempts, attempt + 1)
                if attempt < 2:
                    self.assertEqual(job.status, "queued")
                    self.assertGreater(job.due_at, timezone.now())
                    job.due_at = timezone.now()
                    job.save(update_fields=["due_at"])
        job.refresh_from_db()
        self.assertEqual(job.status, "failed")
        with Store(test_database_url()) as store:
            self.assertIsNone(store.current_capture_id())

    def test_network_failure_is_retried_after_delay(self):
        job = enqueue("poll", None, request_key="network-failure")
        with patch("manifest_manager.worker.poll_once", side_effect=URLError("offline")):
            self.assertTrue(run_one(test_database_url(), Path("/tmp"), "test-key"))
        job.refresh_from_db()
        self.assertEqual(job.status, "queued")
        self.assertGreater(job.due_at, timezone.now())
