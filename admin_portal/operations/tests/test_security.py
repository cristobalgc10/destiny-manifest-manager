from django.contrib.auth import get_user_model
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from admin_portal.operations.models import AuditEvent, LoginAttempt
from admin_portal.operations.security import _key
from .helpers import login_verified


class ProxyClientIpTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def _request(self, client_ip):
        return self.factory.post(
            "/admin/login/", {"username": "owner"},
            REMOTE_ADDR="172.18.0.1", HTTP_X_REAL_IP=client_ip,
        )

    def test_trusted_proxy_separates_login_attempts_by_client_ip(self):
        first = self._request("198.51.100.1")
        second = self._request("198.51.100.2")
        with override_settings(PORTAL_TRUST_PROXY_CLIENT_IP=True):
            self.assertNotEqual(_key(first), _key(second))
        with override_settings(PORTAL_TRUST_PROXY_CLIENT_IP=False):
            self.assertEqual(_key(first), _key(second))

    def test_invalid_proxy_ip_uses_peer_address(self):
        invalid = self._request("198.51.100.1, 192.0.2.1")
        direct = self._request("")
        with override_settings(PORTAL_TRUST_PROXY_CLIENT_IP=True):
            self.assertEqual(_key(invalid), _key(direct))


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
        login_verified(self.client, visitor)
        self.assertEqual(self.client.get("/admin/telegram/").status_code, 403)
