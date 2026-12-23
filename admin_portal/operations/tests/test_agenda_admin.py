"""Acceptance tests for the agenda contrast page and alerts (ADR-0022). Run only against the disposable test database."""

import os
from datetime import timedelta
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model

from admin_portal.operations import agenda, agenda_admin
from admin_portal.operations.live_worker import tick
from admin_portal.operations.models import LiveActivity, LiveCaptureSchedule, LiveObservation, NotificationDelivery
from admin_portal.operations.notifications import save_telegram_settings
from admin_portal.operations.tests.helpers import login_verified
from admin_portal.operations.tests.test_public_agenda import DAY, NOW, UNKNOWN_RAID, AgendaCase


class ContrastCase(AgendaCase):
    def seed_mismatch(self):
        """An unknown raid takes the place of an expected one."""
        hashes = self.seed(extra=(UNKNOWN_RAID,))
        LiveActivity.objects.filter(activity_hash=str(hashes["raids"][0])).delete()
        return hashes


class AgendaAlertTests(ContrastCase):
    def setUp(self):
        super().setUp()
        for change in (patch.dict(os.environ, {"TELEGRAM_ENCRYPTION_KEY": Fernet.generate_key().decode()}),
                       patch("admin_portal.operations.live_worker.export_after_capture"),
                       patch.dict(agenda_admin._last_checked, signature=None, retry_at=0.0)):
            change.start()
            self.addCleanup(change.stop)
        save_telegram_settings("123456:abcDEF_123", "-12345", alert_failure=True)
        LiveCaptureSchedule.objects.create(enabled=False)
        # The fixture marks its rows with an error; here every source is healthy.
        self.healthy = {"last_error": "", "scheduled_at": NOW}

    def ticks(self, times=3, restart=False):
        with patch("admin_portal.operations.notifications._send", return_value=True) as send:
            for n in range(times):
                if restart:
                    agenda_admin._last_checked["signature"] = None
                tick(NOW + timedelta(minutes=n))
        return [call.args[1] for call in send.call_args_list]

    def test_a_mismatch_alerts_once_even_if_the_cycle_repeats(self):
        self.seed_mismatch()
        LiveObservation.objects.update(**self.healthy)
        sent = self.ticks(restart=True)
        LiveObservation.objects.update(published_at=NOW + timedelta(minutes=5))
        sent += self.ticks()
        self.assertEqual(len(sent), 1)
        self.assertIn("Incursiones", sent[0])
        self.assertIn(str(UNKNOWN_RAID), sent[0])
        self.assertNotIn("PRIVATE", sent[0])
        self.assertNotIn("2305843009300000001", sent[0])
        self.assertEqual(NotificationDelivery.objects.get().event_key, f"agenda.mismatch:{DAY}:raids")

    def test_each_differing_block_has_its_own_alert(self):
        self.seed()
        LiveObservation.objects.update(**self.healthy)
        rotation = {**agenda.expected(DAY), "raids": (1, 2), "xur": (int(agenda.XUR),)}
        with patch.object(agenda, "expected", return_value=rotation):
            self.assertEqual(len(self.ticks()), 2)

    def test_an_incomplete_capture_sends_nothing(self):
        self.seed_mismatch()
        LiveObservation.objects.update(**self.healthy)
        LiveObservation.objects.filter(scope_key="class_1").update(status="pending", published_at=None)
        self.assertEqual(self.ticks(), [])

    def test_missing_sources_and_matching_cycles_send_nothing(self):
        self.seed()
        LiveObservation.objects.update(**self.healthy)
        self.assertEqual(self.ticks(), [])
        LiveObservation.objects.filter(source="profile").delete()
        self.assertEqual(self.ticks(), [])

    def test_unchanged_cycle_is_resolved_once_and_a_failure_does_not_stop_the_worker(self):
        self.seed()
        LiveObservation.objects.update(**self.healthy)
        with patch.object(agenda_admin, "agenda_report", side_effect=[RuntimeError, []]) as report, \
                self.assertLogs(agenda_admin.logger, "ERROR"):
            self.ticks(2)
            self.assertEqual(report.call_count, 1)
            agenda_admin._last_checked["retry_at"] = 0.0
            self.ticks(2)
        self.assertEqual(report.call_count, 2)

    def test_a_source_the_agenda_does_not_use_does_not_silence_alerts(self):
        self.seed_mismatch()
        LiveObservation.objects.update(**self.healthy)
        LiveObservation.objects.create(cycle=LiveObservation.objects.first().cycle, source="milestones",
                                       scope_key="public", status="pending", scheduled_at=NOW)
        self.assertEqual(len(self.ticks()), 1)


class AgendaPageTests(ContrastCase):
    def page(self, staff=True):
        login_verified(self.client, get_user_model().objects.create_user("owner", password="test-password", is_staff=staff))
        with patch("admin_portal.operations.views.timezone.now", return_value=NOW):
            return self.client.get("/admin/live/agenda/")

    def test_shows_state_contrast_and_unclassified_hashes(self):
        hashes = self.seed_mismatch()
        response = self.page()
        self.assertContains(response, UNKNOWN_RAID)
        self.assertContains(response, f"es-{hashes['dungeons'][0]}")
        self.assertContains(response, "Difiere", count=1)
        self.assertNotContains(response, "PRIVATE")
        rows = {row["key"]: row for row in response.context["blocks"]}
        self.assertEqual([key for key, row in rows.items() if row["mismatch"]], ["raids"])
        self.assertIsNone(rows["featured"]["expected"])

    def test_no_capture_shows_every_block_without_data(self):
        response = self.page()
        self.assertContains(response, "Sin datos: falta la fuente", count=len(agenda_admin.LABELS))
        self.assertNotContains(response, "Difiere")

    def test_a_block_without_data_never_matches(self):
        blocks = {key: agenda.Block("no_data", reason="unrecognized") for key in agenda_admin.LABELS}
        with patch.object(agenda, "resolve", return_value=blocks), \
                patch.object(agenda, "expected", return_value={"daily": ()}):
            response = self.page()
        self.assertNotContains(response, "Coincide")

    def test_labels_cover_every_block(self):
        blocks = agenda.resolve({}, {}, {}, {}, {})
        self.assertEqual(set(agenda_admin.LABELS), set(blocks))

    def test_requires_staff(self):
        self.assertEqual(self.client.get("/admin/live/agenda/").status_code, 302)
        self.assertEqual(self.page(staff=False).status_code, 403)
