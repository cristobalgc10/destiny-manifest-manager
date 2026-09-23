from datetime import datetime, timedelta, timezone

from django.contrib.auth import get_user_model
from django.test import TransactionTestCase

from admin_portal.operations.jobs import claim_next, enqueue, finish, queue_due_manifest, recover_running
from admin_portal.operations.models import JobRequest, ManifestSchedule


UTC = timezone.utc


class JobQueueTests(TransactionTestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("owner", password="safe-test-password", is_staff=True)
        ManifestSchedule.objects.get_or_create(pk="manifest")

    def test_duplicate_manual_request_returns_same_pending_job(self):
        first = enqueue("poll", self.owner, request_key="button-123")
        second = enqueue("poll", self.owner, request_key="button-123")
        self.assertEqual(first.id, second.id)
        self.assertEqual(JobRequest.objects.count(), 1)

    def test_claim_is_exclusive_and_finish_records_result(self):
        job = enqueue("poll", self.owner, request_key="button-456")
        claimed = claim_next()
        self.assertEqual(claimed.id, job.id)
        self.assertIsNone(claim_next())
        finish(job.id, "succeeded", result={"new_capture": None})
        job.refresh_from_db()
        self.assertEqual(job.status, "succeeded")
        self.assertEqual(job.result, {"new_capture": None})

    def test_restart_marks_running_job_interrupted_then_catches_up_once(self):
        schedule = ManifestSchedule.objects.get(pk="manifest")
        schedule.last_checked_at = datetime(2026, 9, 23, 8, 17, tzinfo=UTC)
        schedule.save()
        old = enqueue("poll", self.owner, request_key="old-job")
        claim_next()
        recover_running()
        old.refresh_from_db()
        self.assertEqual(old.status, "interrupted")
        now = datetime(2026, 9, 23, 12, 30, tzinfo=UTC)
        queue_due_manifest(now)
        queue_due_manifest(now + timedelta(seconds=1))
        self.assertEqual(JobRequest.objects.filter(status="queued", kind="poll").count(), 1)

    def test_paused_schedule_does_not_queue(self):
        schedule = ManifestSchedule.objects.get(pk="manifest")
        schedule.enabled = False
        schedule.save()
        queue_due_manifest(datetime(2026, 9, 23, 12, 30, tzinfo=UTC))
        self.assertEqual(JobRequest.objects.count(), 0)

    def test_interrupted_job_does_not_consume_catch_up_request_key(self):
        schedule = ManifestSchedule.objects.get(pk="manifest")
        schedule.last_checked_at = datetime(2026, 9, 23, 8, 17, tzinfo=UTC)
        schedule.save()
        old = enqueue("poll", None, request_key="manifest:2026-09-23T09:17:00+00:00")
        claim_next()
        recover_running()
        queue_due_manifest(datetime(2026, 9, 23, 12, 30, tzinfo=UTC))
        self.assertEqual(JobRequest.objects.filter(kind="poll", status="queued").count(), 1)
        self.assertEqual(JobRequest.objects.filter(kind="poll").count(), 2)
