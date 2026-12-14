from django.contrib.auth import get_user_model
from django.test import TestCase

from admin_portal.operations.models import AuditEvent, ManifestSchedule
from .helpers import login_verified


class SchedulePageTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("owner", password="safe-test-password", is_staff=True)

    def test_anonymous_cannot_read_or_change_schedule(self):
        self.assertEqual(self.client.get("/admin/schedule/").status_code, 302)
        self.assertEqual(self.client.post("/admin/schedule/", {"mode": "daily"}).status_code, 302)
        self.assertEqual(ManifestSchedule.objects.get(pk="manifest").mode, "hourly")

    def test_staff_can_set_daily_hours_and_audit_change(self):
        login_verified(self.client, self.owner)
        response = self.client.post("/admin/schedule/", {
            "enabled": "on", "timezone": "Europe/Madrid", "mode": "daily",
            "interval_hours": "1", "minute": "17", "times": "09:00,21:00",
        })
        self.assertEqual(response.status_code, 302)
        schedule = ManifestSchedule.objects.get(pk="manifest")
        self.assertEqual(schedule.timezone, "Europe/Madrid")
        self.assertEqual(schedule.local_times, ["09:00", "21:00"])
        event = AuditEvent.objects.get()
        self.assertEqual(event.actor_id, self.owner.id)
        self.assertEqual(event.details["current"]["mode"], "daily")
        self.assertContains(self.client.get("/admin/schedule/"), "Próxima comprobación")

    def test_invalid_timezone_does_not_replace_schedule(self):
        login_verified(self.client, self.owner)
        response = self.client.post("/admin/schedule/", {
            "enabled": "on", "timezone": "Nowhere/Invalid", "mode": "daily",
            "interval_hours": "1", "minute": "17", "times": "09:00",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ManifestSchedule.objects.get(pk="manifest").timezone, "UTC")
        self.assertEqual(AuditEvent.objects.count(), 0)
