import json
import os
from io import BytesIO
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.test import TestCase
from admin_portal.operations.models import AuditEvent

from admin_portal.operations.models import NotificationDelivery, TelegramSettings
from admin_portal.operations.notifications import notify, save_telegram_settings, send_test_message
from .helpers import login_verified


class FakeResponse(BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class TelegramTests(TestCase):
    def setUp(self):
        self.key = Fernet.generate_key().decode()
        self.environment = patch.dict(os.environ, {"TELEGRAM_ENCRYPTION_KEY": self.key})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.owner = get_user_model().objects.create_user("owner", password="test-password", is_staff=True)
        login_verified(self.client, self.owner)

    def _configure(self, **switches):
        save_telegram_settings("123456:abcDEF_123", "-12345", **switches)

    def test_token_is_encrypted_and_hidden_from_html_and_audit(self):
        self._configure(alert_failure=True)
        settings = TelegramSettings.objects.get(pk=1)
        self.assertNotIn("123456:abcDEF_123", settings.token_ciphertext)
        response = self.client.get("/admin/telegram/")
        self.assertContains(response, "Configurado")
        self.assertNotContains(response, "123456:abcDEF_123")

    def test_test_message_uses_fixed_https_endpoint_and_validates_response(self):
        self._configure()
        with patch("urllib.request.urlopen", return_value=FakeResponse(b'{"ok":true,"result":{}}')) as opened:
            self.assertTrue(send_test_message())
        request = opened.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.telegram.org/bot123456:abcDEF_123/sendMessage")
        self.assertEqual(json.loads(request.data)["chat_id"], "-12345")
        self.assertLessEqual(opened.call_args.kwargs["timeout"], 5)

    def test_alert_switches_and_duplicate_suppression(self):
        self._configure(alert_failure=True, alert_success=False)
        with patch("urllib.request.urlopen", return_value=FakeResponse(b'{"ok":true}')) as opened:
            self.assertFalse(notify("success:1", "published", "success"))
            self.assertTrue(notify("failure:1", "failed", "failure"))
            self.assertFalse(notify("failure:1", "failed", "failure"))
        self.assertEqual(opened.call_count, 1)
        self.assertEqual(NotificationDelivery.objects.count(), 1)

    def test_telegram_outage_is_recorded_without_raising_or_exposing_token(self):
        self._configure(alert_failure=True)
        with patch("urllib.request.urlopen", side_effect=OSError("network down 123456:abcDEF_123")):
            self.assertFalse(notify("failure:2", "failed", "failure"))
        event = NotificationDelivery.objects.get(pk="failure:2")
        self.assertEqual(event.status, "failed")
        self.assertNotIn("123456:abcDEF_123", event.last_error)

    def test_bad_token_or_chat_is_rejected(self):
        for token, chat in (("x/y", "123"), ("123:token", "bad chat")):
            with self.assertRaises(ValueError):
                save_telegram_settings(token, chat)

    def test_portal_saves_settings_and_sends_test_without_recording_token_in_audit(self):
        response = self.client.post("/admin/telegram/", {
            "enabled": "on", "chat_id": "-12345", "token": "123456:abcDEF_123",
            "alert_failure": "on", "alert_low_space": "on",
        })
        self.assertEqual(response.status_code, 302)
        with patch("urllib.request.urlopen", return_value=FakeResponse(b'{"ok":true}')):
            self.assertEqual(self.client.post("/admin/telegram/test/").status_code, 302)
        self.assertEqual(AuditEvent.objects.filter(action="telegram.test").count(), 1)
        self.assertNotIn("123456:abcDEF_123", str(list(AuditEvent.objects.values_list("details", flat=True))))
