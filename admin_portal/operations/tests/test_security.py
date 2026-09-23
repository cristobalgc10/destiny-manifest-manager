from django.contrib.auth import get_user_model
from django.test import TestCase

from admin_portal.operations.models import AuditEvent, LoginAttempt


class LoginSecurityTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("owner", password="correct-password", is_staff=True)

    def test_five_failures_block_same_account_and_ip(self):
        for _ in range(5):
            self.assertEqual(self.client.post("/admin/login/", {"username": "owner", "password": "wrong"}).status_code, 200)
        self.assertEqual(self.client.post("/admin/login/", {"username": "owner", "password": "correct-password"}).status_code, 429)
        self.assertEqual(LoginAttempt.objects.count(), 1)

    def test_successful_login_and_logout_are_audited(self):
        self.assertEqual(self.client.post("/admin/login/", {"username": "owner", "password": "correct-password"}).status_code, 302)
        self.assertEqual(self.client.post("/admin/logout/").status_code, 302)
        self.assertEqual(set(AuditEvent.objects.values_list("action", flat=True)), {"auth.login", "auth.logout"})

    def test_unprivileged_user_cannot_access_telegram_settings(self):
        visitor = get_user_model().objects.create_user("visitor", password="test-password")
        self.client.force_login(visitor)
        self.assertEqual(self.client.get("/admin/telegram/").status_code, 403)
