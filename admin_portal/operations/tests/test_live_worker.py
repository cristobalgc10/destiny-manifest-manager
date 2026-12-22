from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from django.test import TestCase

from admin_portal.operations.models import LiveCaptureRequest, LiveCaptureSchedule, LiveCycle, LiveObservation


class LiveWorkerTests(TestCase):
    @patch("admin_portal.operations.live_worker.notify")
    @patch("admin_portal.operations.live_worker.run_cycle")
    def test_pending_source_after_one_hour_emits_failure_alert(self, run_cycle, notify):
        from admin_portal.operations.live_worker import tick

        instant = datetime(2026, 9, 25, 18, 2, tzinfo=timezone.utc)
        cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        LiveObservation.objects.create(cycle=cycle, source="milestones", scope_key="public",
                                       scheduled_at=instant - timedelta(hours=1, minutes=1))
        tick(instant)
        notify.assert_called_once()
        self.assertIn("milestones", notify.call_args.args[0])

    @patch("admin_portal.operations.live_worker.run_cycle")
    def test_retry_continues_next_morning_before_following_reset(self, run_cycle):
        from admin_portal.operations.live_worker import tick

        instant = datetime(2026, 9, 26, 9, 0, tzinfo=timezone.utc)
        tick(instant)
        self.assertEqual(run_cycle.call_args.args[0].isoformat(), "2026-09-25")

    @patch("admin_portal.operations.live_worker.run_cycle")
    def test_paused_schedule_skips_automatic_but_runs_manual_request(self, run_cycle):
        from admin_portal.operations.live_worker import tick

        LiveCaptureSchedule.objects.create(enabled=False)
        instant = datetime(2026, 9, 25, 17, 2, tzinfo=timezone.utc)
        tick(instant)
        run_cycle.assert_not_called()
        request = LiveCaptureRequest.objects.create()
        run_cycle.return_value = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        tick(instant)
        run_cycle.assert_called_once()
        self.assertTrue(run_cycle.call_args.kwargs["force"])
        request.refresh_from_db()
        self.assertEqual(request.status, "succeeded")

    @patch("admin_portal.operations.live_worker.run_cycle")
    def test_manual_request_reports_partial_when_source_remains_pending(self, run_cycle):
        from admin_portal.operations.live_worker import tick

        LiveCaptureSchedule.objects.create(enabled=False)
        cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        LiveObservation.objects.create(cycle=cycle, source="milestones", scope_key="public", status="pending")
        run_cycle.return_value = cycle
        request = LiveCaptureRequest.objects.create()
        tick(datetime(2026, 9, 25, 17, 2, tzinfo=timezone.utc))
        request.refresh_from_db()
        self.assertEqual(request.status, "partial")

    @patch("admin_portal.operations.live_worker.run_cycle")
    def test_manual_request_reports_partial_when_a_published_source_failed_to_refresh(self, run_cycle):
        from admin_portal.operations.live_worker import tick

        LiveCaptureSchedule.objects.create(enabled=False)
        cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        LiveObservation.objects.create(cycle=cycle, source="milestones", scope_key="public", status="published",
                                       last_error="network_error")
        run_cycle.return_value = cycle
        request = LiveCaptureRequest.objects.create()
        tick(datetime(2026, 9, 25, 17, 2, tzinfo=timezone.utc))
        request.refresh_from_db()
        self.assertEqual(request.status, "partial")

    @patch("admin_portal.operations.live_worker.notify")
    def test_failed_refresh_of_a_published_source_alerts_and_is_not_a_recovery(self, notify):
        from admin_portal.operations.live_worker import _alert_pending, _alert_recovered
        from admin_portal.operations.models import NotificationDelivery
        from admin_portal.operations.notifications import _cancel_obsolete_live_alert

        day = date(2026, 9, 25)
        row = LiveObservation.objects.create(
            cycle=LiveCycle.objects.create(reset_day=day), source="profile", scope_key="profile", status="published",
            scheduled_at=datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc), last_error="account_unavailable")
        _alert_pending(day, datetime(2026, 9, 25, 20, tzinfo=timezone.utc))
        self.assertEqual([call.args[0] for call in notify.call_args_list], [f"live.pending:{day}:profile:profile"])
        event = NotificationDelivery.objects.create(event_key=f"live.pending:{day}:profile:profile", status="sent")
        notify.reset_mock()
        _alert_recovered(day)
        notify.assert_not_called()
        self.assertFalse(_cancel_obsolete_live_alert(event))
        row.last_error = ""
        row.save()
        _alert_recovered(day)
        self.assertEqual(notify.call_args.args[0], f"live.recovered:{day}")
