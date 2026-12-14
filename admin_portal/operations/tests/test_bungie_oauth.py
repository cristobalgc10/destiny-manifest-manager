from unittest.mock import patch

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.contrib.sessions.backends.db import SessionStore
from django.db import DatabaseError
from django.test import Client, TestCase, override_settings

from admin_portal.operations.models import BungieDiagnosticRun
from admin_portal.operations.bungie_oauth import _consume_pending
from .helpers import login_verified


@override_settings(
    BUNGIE_API_KEY="test-api-key",
    BUNGIE_OAUTH_CLIENT_ID="50182",
    BUNGIE_OAUTH_ENCRYPTION_KEY=Fernet.generate_key().decode(),
)
class BungieOAuthTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_superuser("owner", password="test-password")
        login_verified(self.client, self.owner)

    def _connect(self):
        return self.client.post("/admin/bungie/connect/", {"client_secret": "test-secret"})

    def test_only_administrator_can_start_or_read_report(self):
        visitor = get_user_model().objects.create_user("visitor", password="test-password", is_staff=True)
        login_verified(self.client, visitor)
        self.assertEqual(self.client.get("/admin/bungie/connect/").status_code, 403)
        denied = self.client.get("/admin/bungie/callback/?code=x&state=y")
        self.assertEqual(denied.status_code, 302)
        self.assertEqual(denied["Location"], "/admin/bungie/connect/?error=denied")
        self.assertEqual(self.client.get("/admin/bungie/report/00000000-0000-0000-0000-000000000001/").status_code, 403)

    def test_connect_get_is_private_and_post_requires_csrf(self):
        response = self.client.get("/admin/bungie/connect/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"test-secret", response.content)
        self.assertIn("no-store", response["Cache-Control"])
        csrf_client = Client(enforce_csrf_checks=True)
        login_verified(csrf_client, self.owner)
        self.assertEqual(csrf_client.post("/admin/bungie/connect/", {"client_secret": "x"}).status_code, 403)

    @patch("admin_portal.operations.bungie_oauth.exchange_code")
    def test_invalid_repeated_and_other_session_state_never_exchange(self, exchange):
        self._connect()
        state = self.client.session["bungie_probe_state"]
        invalid = self.client.get("/admin/bungie/callback/?code=abc&state=wrong")
        self.assertEqual(invalid.status_code, 302)
        self.assertEqual(invalid["Location"], "/admin/bungie/connect/?error=expired")
        self.assertNotIn("bungie_probe_secret", self.client.session)
        self.assertEqual(self.client.get(f"/admin/bungie/callback/?code=abc&state={state}").status_code, 302)
        exchange.assert_not_called()
        self._connect()
        other = Client()
        login_verified(other, self.owner)
        state = self.client.session["bungie_probe_state"]
        self.assertEqual(other.get(f"/admin/bungie/callback/?code=abc&state={state}").status_code, 302)
        exchange.assert_not_called()

    @patch("admin_portal.operations.bungie_oauth.exchange_code")
    def test_cancel_clears_transient_session(self, exchange):
        self._connect()
        state = self.client.session["bungie_probe_state"]
        response = self.client.get(f"/admin/bungie/callback/?error=access_denied&state={state}")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/admin/bungie/connect/?error=cancelled")
        self.assertNotIn("bungie_probe_secret", self.client.session)
        exchange.assert_not_called()

    def test_pending_state_is_consumed_against_stale_session_copy(self):
        self._connect()
        key = self.client.session.session_key
        first = SessionStore(session_key=key)
        second = SessionStore(session_key=key)
        self.assertIn("bungie_probe_state", first)
        self.assertIn("bungie_probe_state", second)
        self.assertIsNotNone(_consume_pending(first)[0])
        self.assertEqual(_consume_pending(second), (None, None))

    @patch("admin_portal.operations.bungie_oauth.BungieDiagnosticRun.objects.create", side_effect=DatabaseError("write failed"))
    @patch("admin_portal.operations.bungie_oauth.capture_context", return_value=None)
    @patch("admin_portal.operations.bungie_oauth.run_diagnostic", return_value={"classes": [], "activities": {}, "vendors": {}})
    @patch("admin_portal.operations.bungie_oauth.exchange_code", return_value={"access_token": "test-access"})
    def test_report_write_failure_consumes_state_and_cleans_url(self, exchange, diagnostic, capture, create):
        self._connect()
        state = self.client.session["bungie_probe_state"]
        response = self.client.get(f"/admin/bungie/callback/?code=test-code&state={state}")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/admin/bungie/connect/?error=failed")
        self.assertNotIn("bungie_probe_state", self.client.session)
        self.assertNotIn("bungie_probe_secret", self.client.session)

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
