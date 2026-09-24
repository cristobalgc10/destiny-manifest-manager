from unittest.mock import patch

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings

from admin_portal.operations.models import BungieDiagnosticRun


@override_settings(
    BUNGIE_API_KEY="test-api-key",
    BUNGIE_OAUTH_CLIENT_ID="50182",
    BUNGIE_OAUTH_ENCRYPTION_KEY=Fernet.generate_key().decode(),
)
class BungieOAuthTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_superuser("owner", password="test-password")
        self.client.force_login(self.owner)

    def _connect(self):
        return self.client.post("/admin/bungie/connect/", {"client_secret": "test-secret"})

    def test_only_administrator_can_start_or_read_report(self):
        visitor = get_user_model().objects.create_user("visitor", password="test-password", is_staff=True)
        self.client.force_login(visitor)
        self.assertEqual(self.client.get("/admin/bungie/connect/").status_code, 403)
        self.assertEqual(self.client.get("/admin/bungie/callback/?code=x&state=y").status_code, 403)
        self.assertEqual(self.client.get("/admin/bungie/report/00000000-0000-0000-0000-000000000001/").status_code, 403)

    def test_connect_get_is_private_and_post_requires_csrf(self):
        response = self.client.get("/admin/bungie/connect/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"test-secret", response.content)
        self.assertIn("no-store", response["Cache-Control"])
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.owner)
        self.assertEqual(csrf_client.post("/admin/bungie/connect/", {"client_secret": "x"}).status_code, 403)

    @patch("admin_portal.operations.bungie_oauth.exchange_code")
    def test_invalid_repeated_and_other_session_state_never_exchange(self, exchange):
        self._connect()
        state = self.client.session["bungie_probe_state"]
        self.assertEqual(self.client.get("/admin/bungie/callback/?code=abc&state=wrong").status_code, 400)
        self.assertNotIn("bungie_probe_secret", self.client.session)
        self.assertEqual(self.client.get(f"/admin/bungie/callback/?code=abc&state={state}").status_code, 400)
        exchange.assert_not_called()
        self._connect()
        other = Client()
        other.force_login(self.owner)
        state = self.client.session["bungie_probe_state"]
        self.assertEqual(other.get(f"/admin/bungie/callback/?code=abc&state={state}").status_code, 400)
        exchange.assert_not_called()

    @patch("admin_portal.operations.bungie_oauth.exchange_code")
    def test_cancel_clears_transient_session(self, exchange):
        self._connect()
        state = self.client.session["bungie_probe_state"]
        response = self.client.get(f"/admin/bungie/callback/?error=access_denied&state={state}")
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("bungie_probe_secret", self.client.session)
        exchange.assert_not_called()

    @patch("admin_portal.operations.bungie_oauth.capture_context", return_value={"capture": {"id": 4, "version": "2026.09"}})
    @patch("admin_portal.operations.bungie_oauth.run_diagnostic")
    @patch("admin_portal.operations.bungie_oauth.exchange_code")
    def test_success_saves_only_sanitized_report(self, exchange, diagnostic, capture):
        exchange.return_value = {"access_token": "test-access", "refresh_token": "test-refresh"}
        diagnostic.return_value = {"classes": ["Titan", "Hunter", "Warlock"], "activities": {}, "vendors": {}}
        start = self._connect()
        self.assertEqual(start.status_code, 302)
        self.assertIn("www.bungie.net", start["Location"])
        state = self.client.session["bungie_probe_state"]
        self.assertNotIn("test-secret", str(dict(self.client.session)))
        response = self.client.get(f"/admin/bungie/callback/?code=test-code&state={state}")
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("code=", response["Location"])
        self.assertNotIn("bungie_probe_secret", self.client.session)
        self.assertNotIn("bungie_probe_state", self.client.session)
        row = BungieDiagnosticRun.objects.get()
        self.assertEqual(row.report["manifest_capture"], {"id": 4, "version": "2026.09"})
        self.assertNotIn("test-access", str(row.report))
        self.assertNotIn("test-refresh", str(row.report))
        self.assertNotIn("test-secret", str(row.report))
        report = self.client.get(response["Location"])
        self.assertEqual(report.status_code, 200)
        self.assertIn("no-store", report["Cache-Control"])
        self.assertContains(report, "sin datos suficientes")
        diagnostic.assert_called_once_with("test-api-key", "test-access")
