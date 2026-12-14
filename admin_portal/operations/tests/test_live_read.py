from datetime import date, datetime, timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from admin_portal.operations.models import LiveActivity, LiveCaptureSchedule, LiveCycle, LiveObservation, LiveVendor
from .helpers import login_verified


class LiveReadTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser("live-admin", "live@example.test", "test")
        login_verified(self.client, self.user)
        self.cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        self.observation = LiveObservation.objects.create(
            cycle=self.cycle, source="milestones", scope_key="public", status="published",
            freshness="observed_unconfirmed", original_sha256="a" * 64,
            published_at=datetime(2026, 9, 25, 17, 3, tzinfo=timezone.utc), manifest_capture_id=2,
        )
        LiveActivity.objects.create(observation=self.observation, milestone_hash="12", activity_hash="55")

    @patch("admin_portal.operations.views.enrich_preview", side_effect=lambda data: data)
    def test_persisted_day_is_shown_without_claiming_reset_confirmation(self, _):
        response = self.client.get("/admin/live/activities/?day=2026-09-25")
        self.assertContains(response, "2026-09-25")
        self.assertContains(response, "Observado sin confirmar")
        self.assertContains(response, "55")
        self.assertNotContains(response, "Muestra histórica")

    def test_manual_request_and_pause_are_persisted(self):
        from admin_portal.operations.models import LiveCaptureRequest

        self.client.post("/admin/live/capture/")
        self.assertEqual(LiveCaptureRequest.objects.count(), 1)
        self.client.post("/admin/live/schedule/", {"enabled": "0"})
        self.assertFalse(LiveCaptureSchedule.objects.get(pk="live").enabled)

    def test_pending_day_shows_previous_valid_capture_age(self):
        next_cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 26))
        LiveObservation.objects.create(cycle=next_cycle, source="milestones", scope_key="public", status="pending")
        response = self.client.get("/admin/live/?day=2026-09-26")
        self.assertContains(response, "Último dato válido")
        self.assertContains(response, "1 día(s) de antigüedad")

    @patch("admin_portal.operations.views.enrich_preview", side_effect=lambda data: data)
    def test_vendors_are_paginated_and_sentinel_date_is_hidden(self, _):
        for index in range(7):
            LiveVendor.objects.create(observation=self.observation, vendor_hash=str(index),
                                      next_refresh_at=datetime(1, 1, 1, tzinfo=timezone.utc))
        response = self.client.get("/admin/live/vendors/?day=2026-09-25")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Página 1 de 2")
        self.assertNotContains(response, "0001")

    def test_raw_original_requires_superuser(self):
        response = self.client.get(f"/admin/live/original/{self.observation.pk}/")
        self.assertEqual(response.status_code, 404)
        staff = get_user_model().objects.create_user("staff", password="test", is_staff=True)
        login_verified(self.client, staff)
        self.assertEqual(self.client.get(f"/admin/live/original/{self.observation.pk}/").status_code, 403)
