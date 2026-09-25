from datetime import datetime, timezone
from unittest.mock import patch

from django.test import TestCase

from admin_portal.operations.models import LiveCaptureRequest, LiveCaptureSchedule


class LiveWorkerTests(TestCase):
    @patch("admin_portal.operations.live_worker.run_cycle")
    def test_paused_schedule_skips_automatic_but_runs_manual_request(self, run_cycle):
        from admin_portal.operations.live_worker import tick

        LiveCaptureSchedule.objects.create(enabled=False)
        instant = datetime(2026, 9, 25, 17, 2, tzinfo=timezone.utc)
        tick(instant)
        run_cycle.assert_not_called()
        request = LiveCaptureRequest.objects.create()
        tick(instant)
        run_cycle.assert_called_once()
        self.assertTrue(run_cycle.call_args.kwargs["force"])
        request.refresh_from_db()
        self.assertEqual(request.status, "succeeded")
