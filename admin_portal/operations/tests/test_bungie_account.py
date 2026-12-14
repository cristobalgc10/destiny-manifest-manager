from datetime import timedelta
import json
from types import SimpleNamespace
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import resolve
from django.utils import timezone

from admin_portal.operations.models import BungieAccount
from admin_portal.operations.bungie_diagnostic import BungieDiagnosticError
from .helpers import login_verified


@override_settings(BUNGIE_OAUTH_ENCRYPTION_KEY=Fernet.generate_key().decode(), BUNGIE_OAUTH_CLIENT_ID="50182")
class LinkedAccountTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_superuser("owner", password="test-password")
        login_verified(self.client, self.owner)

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


@override_settings(BUNGIE_OAUTH_ENCRYPTION_KEY=Fernet.generate_key().decode())
class LinkedAccountPageTests(SimpleTestCase):
    def setUp(self):
        self.account = SimpleNamespace(
            status="connected", display_name="Cristobalgc", membership_type=3,
            membership_id="123", characters={"0": "10", "1": "20", "2": "30"},
            scopes=[], last_error="", refreshed_at=timezone.now(),
            access_expires_at=timezone.now() + timedelta(minutes=45),
            refresh_expires_at=timezone.now() + timedelta(days=89),
        )
        self.observation = SimpleNamespace(
            source="profile", scope_key="profile", original_sha256="a" * 64,
            published_at=timezone.now(), coverage={"characters": "ok", "characterActivities": "ok"},
        )
        self.original = json.dumps({"Response": {"characters": {"data": {
            "10": {"membershipId": "123", "classType": 0, "dateLastPlayed": "2022-10-17T21:28:56Z",
                   "light": 10, "emblemBackgroundPath": "/common/destiny2_content/icons/titan.jpg"},
            "20": {"membershipId": "123", "classType": 1, "dateLastPlayed": "2021-04-27T21:31:50Z"},
            "30": {"membershipId": "123", "classType": 2, "dateLastPlayed": "2023-04-11T21:35:19Z"},
        }}}}).encode()

    def _page(self, method="GET"):
        from admin_portal.operations.bungie_oauth import account_page

        request = (RequestFactory().post("/admin/bungie/account/", {"action": "connect"}) if method == "POST"
                   else RequestFactory().get("/admin/bungie/account/"))
        request.user = SimpleNamespace(is_authenticated=True, is_staff=True, is_superuser=True)
        request.resolver_match = resolve(request.path)
        with patch("admin_portal.operations.models.BungieAccount.objects.filter") as accounts, patch(
            "admin_portal.operations.models.LiveObservation.objects.filter"
        ) as observations, patch("admin_portal.operations.live_archive.read_original", return_value=self.original):
            accounts.return_value.first.return_value = self.account
            observations.return_value.order_by.return_value.first.return_value = self.observation
            return account_page(request)

    def test_connected_page_shows_account_characters_and_capture_provenance(self):
        html = self._page().content.decode()
        self.assertIn("Cristobalgc", html)
        self.assertIn("Steam", html)
        self.assertIn("Titán", html)
        self.assertIn("Cazador", html)
        self.assertIn("Hechicero", html)
        self.assertIn("https://www.bungie.net/common/destiny2_content/icons/titan.jpg", html)
        self.assertIn("Última captura", html)
        self.assertIn("Renovación automática", html)
        self.assertNotIn("Poder 10", html)
        self.assertNotIn("membershipId", html)
        self.assertLess(html.index("Configuración"), html.index('href="/admin/bungie/account/"'))
        self.assertEqual(html.count('href="/admin/bungie/connect/"'), 1)

    def test_profile_from_another_account_is_not_shown(self):
        self.original = self.original.replace(b'"membershipId": "123"', b'"membershipId": "999"')
        html = self._page().content.decode()
        self.assertNotIn("titan.jpg", html)
        self.assertNotIn("2022", html)
        self.assertIn("Titán", html)

    def test_corrupt_original_keeps_account_page_available(self):
        self.original = b"not json"
        response = self._page()
        self.assertEqual(response.status_code, 200)
        self.assertIn("Titán", response.content.decode())

    def test_invalid_reconnect_expands_form_to_show_error(self):
        html = self._page("POST").content.decode()
        self.assertIn("<details open>", html)
        self.assertIn("errorlist", html)

    def test_expired_refresh_prompts_reconnection_without_internal_error_code(self):
        self.account.status = "requires_reconnect"
        self.account.last_error = "refresh_expired"
        html = self._page().content.decode()
        self.assertIn("Requiere reconexión", html)
        self.assertIn("Conectar con Bungie", html)
        self.assertNotIn("refresh_expired", html)
