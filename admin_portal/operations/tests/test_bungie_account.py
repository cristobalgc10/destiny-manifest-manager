from datetime import timedelta
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from admin_portal.operations.models import BungieAccount
from admin_portal.operations.bungie_diagnostic import BungieDiagnosticError


@override_settings(BUNGIE_OAUTH_ENCRYPTION_KEY=Fernet.generate_key().decode(), BUNGIE_OAUTH_CLIENT_ID="50182")
class LinkedAccountTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_superuser("owner", password="test-password")
        self.client.force_login(self.owner)

    @patch("admin_portal.operations.bungie_account._get_json")
    def test_incomplete_three_class_profile_is_rejected(self, get_json):
        from admin_portal.operations.bungie_account import link_account

        get_json.side_effect = [
            {"primaryMembershipId": "123", "destinyMemberships": [{"membershipType": 3, "membershipId": "123"}]},
            {"characters": {"data": {"1": {"classType": 0}}}},
        ]
        with self.assertRaisesRegex(BungieDiagnosticError, "three_classes_required"):
            link_account("api-key", "client-secret", {"access_token": "token"})

    def test_account_page_starts_distinct_oauth_flow_without_plaintext_secret(self):
        response = self.client.post("/admin/bungie/account/", {"action": "connect", "client_secret": "secret-value"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("bungie.net", response["Location"])
        self.assertEqual(self.client.session["bungie_oauth_purpose"], "link")
        self.assertNotIn("secret-value", str(dict(self.client.session)))

    @patch("admin_portal.operations.bungie_oauth.link_account")
    @patch("admin_portal.operations.bungie_oauth.exchange_code")
    def test_callback_persists_link_and_leaves_diagnostic_untouched(self, exchange, link):
        exchange.return_value = {"access_token": "access-value", "refresh_token": "refresh-value", "expires_in": 3600, "refresh_expires_in": 7776000}
        self.client.post("/admin/bungie/account/", {"action": "connect", "client_secret": "secret-value"})
        state = self.client.session["bungie_probe_state"]
        response = self.client.get(f"/admin/bungie/callback/?code=one-use&state={state}")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/admin/bungie/account/")
        self.assertNotIn("bungie_oauth_purpose", self.client.session)
        link.assert_called_once()

    @patch("admin_portal.operations.bungie_account._refresh_token")
    def test_rotated_refresh_token_replaces_old_pair(self, refresh):
        from admin_portal.operations.bungie_account import encrypt_secret, get_access_token

        account = BungieAccount.objects.create(
            access_ciphertext=encrypt_secret("old-access"),
            refresh_ciphertext=encrypt_secret("old-refresh"),
            client_secret_ciphertext=encrypt_secret("client-secret"),
            access_expires_at=timezone.now() - timedelta(minutes=1),
            refresh_expires_at=timezone.now() + timedelta(days=10),
            status="connected",
        )
        refresh.return_value = {"access_token": "new-access", "refresh_token": "new-refresh", "expires_in": 3600, "refresh_expires_in": 7776000}
        self.assertEqual(get_access_token(account, timezone.now()), "new-access")
        account.refresh_from_db()
        self.assertNotIn("new-refresh", account.refresh_ciphertext)
        self.assertEqual(account.status, "connected")

    def test_expired_refresh_token_requires_reconnection(self):
        from admin_portal.operations.bungie_account import encrypt_secret, get_access_token

        account = BungieAccount.objects.create(
            access_ciphertext=encrypt_secret("old-access"),
            refresh_ciphertext=encrypt_secret("old-refresh"),
            client_secret_ciphertext=encrypt_secret("client-secret"),
            access_expires_at=timezone.now() - timedelta(minutes=1),
            refresh_expires_at=timezone.now() - timedelta(minutes=1),
            status="connected",
        )
        with self.assertRaises(BungieDiagnosticError):
            get_access_token(account, timezone.now())
        account.refresh_from_db()
        self.assertEqual(account.status, "requires_reconnect")
