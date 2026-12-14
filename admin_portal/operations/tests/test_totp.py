"""Acceptance tests for TOTP two-factor authentication on the admin portal.

Contract (written before the implementation):
- After a valid password, every /admin/ page except login, the OTP step and
  logout redirects to /admin/login/otp/ until a valid TOTP code is entered.
- A staff user without an enrolled device can never reach the portal (fail closed).
- Devices are enrolled only from the server: `manage.py enroll_totp <username>`
  prints an otpauth:// URI; the secret is stored encrypted, never in plain text.
- Codes are RFC 6238 (SHA1, 6 digits, 30 s); a code can be used only once.
- Five wrong codes within 15 minutes block the OTP step (HTTP 429).
"""

import base64
import hashlib
import hmac
import io
import os
import struct
import time
from urllib.parse import parse_qs, urlparse

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")

import django

django.setup()

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test import TransactionTestCase
from manifest_manager.store import Store
from admin_portal.operations.models import AuditEvent, ManifestSchedule

from .helpers import reset_manifest_store
from .test_worker import test_database_url

PASSWORD = "safe-test-password-for-totp"
OTP_URL = "/admin/login/otp/"


def totp(secret: str, at: float | None = None) -> str:
    key = base64.b32decode(secret.upper() + "=" * (-len(secret) % 8))
    counter = int((time.time() if at is None else at) // 30)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return f"{value % 1_000_000:06d}"


def wrong(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


class TotpTests(TransactionTestCase):
    def setUp(self):
        ManifestSchedule.objects.get_or_create(pk="manifest")
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
        self.user = get_user_model().objects.create_user("owner", password=PASSWORD, is_staff=True)

    def enroll(self, username="owner") -> str:
        out = io.StringIO()
        call_command("enroll_totp", username, stdout=out)
        uris = [line.strip() for line in out.getvalue().splitlines() if line.strip().startswith("otpauth://")]
        self.assertEqual(len(uris), 1, "enroll_totp must print exactly one otpauth:// URI")
        uri = urlparse(uris[0])
        self.assertEqual(uri.scheme, "otpauth")
        self.assertEqual(uri.netloc, "totp")
        return parse_qs(uri.query)["secret"][0]

    def password_login(self):
        return self.client.post("/admin/login/", {"username": "owner", "password": PASSWORD})

    # --- flow -------------------------------------------------------------

    def test_password_alone_does_not_open_the_portal(self):
        self.enroll()
        response = self.password_login()
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith(OTP_URL))
        for path in ("/admin/", "/admin/runs/", "/admin/telegram/", "/admin/live/", "/admin/bungie/"):
            page = self.client.get(path)
            self.assertEqual(page.status_code, 302, path)
            self.assertTrue(page["Location"].startswith(OTP_URL), path)

    def test_valid_code_opens_the_portal(self):
        secret = self.enroll()
        self.password_login()
        self.assertEqual(self.client.get(OTP_URL).status_code, 200)
        response = self.client.post(OTP_URL, {"token": totp(secret)})
        self.assertEqual(response.status_code, 302)
        self.assertContains(self.client.get("/admin/"), "Manifest")
        self.assertTrue(AuditEvent.objects.filter(action="auth.otp.success", actor=self.user).exists())

    def test_wrong_code_is_rejected_and_audited(self):
        secret = self.enroll()
        self.password_login()
        response = self.client.post(OTP_URL, {"token": wrong(totp(secret))})
        self.assertIn(response.status_code, (200, 400))
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.assertTrue(AuditEvent.objects.filter(action="auth.otp.failed").exists())

    def test_code_cannot_be_reused(self):
        secret = self.enroll()
        code = totp(secret)
        self.password_login()
        self.assertEqual(self.client.post(OTP_URL, {"token": code}).status_code, 302)
        self.client.post("/admin/logout/")
        self.password_login()
        self.client.post(OTP_URL, {"token": code})
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_non_numeric_or_malformed_codes_are_rejected(self):
        self.enroll()
        self.password_login()
        for token in ("", "abcdef", "12345", "1234567", "12 34 56", "١٢٣٤٥٦"):
            self.client.post(OTP_URL, {"token": token})
            self.assertEqual(self.client.get("/admin/").status_code, 302, token)

    def test_five_wrong_codes_block_the_otp_step(self):
        secret = self.enroll()
        self.password_login()
        for _ in range(5):
            self.client.post(OTP_URL, {"token": wrong(totp(secret))})
        blocked = self.client.post(OTP_URL, {"token": totp(secret)})
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_otp_step_requires_a_password_login_first(self):
        secret = self.enroll()
        response = self.client.post(OTP_URL, {"token": totp(secret)})
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_verification_is_lost_on_logout(self):
        secret = self.enroll()
        self.password_login()
        self.client.post(OTP_URL, {"token": totp(secret)})
        self.client.post("/admin/logout/")
        self.password_login()
        self.assertTrue(self.client.get("/admin/")["Location"].startswith(OTP_URL))

    # --- fail closed ---------------------------------------------------------

    def test_staff_without_device_never_reaches_the_portal(self):
        self.password_login()
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        page = self.client.get(OTP_URL)
        self.assertEqual(page.status_code, 403)
        self.assertContains(page, "enroll_totp", status_code=403)
        self.assertEqual(self.client.post(OTP_URL, {"token": "123456"}).status_code, 403)

    def test_force_login_without_otp_is_not_enough(self):
        self.enroll()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_public_api_and_site_are_not_affected(self):
        response = self.client.get("/api/public/items/?kind=nope")
        self.assertNotEqual(response.status_code, 302)

    # --- enrollment --------------------------------------------------------------

    def test_secret_is_stored_encrypted(self):
        secret = self.enroll()
        with connection.cursor() as cursor:
            cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
            tables = [row[0] for row in cursor.fetchall()]
            for table in tables:
                cursor.execute(f'SELECT * FROM "{table}"')
                for row in cursor.fetchall():
                    for value in row:
                        if isinstance(value, (str, bytes, memoryview)):
                            text = bytes(value).decode("latin-1") if not isinstance(value, str) else value
                            self.assertNotIn(secret, text, f"plain TOTP secret found in table {table}")

    def test_re_enrolling_replaces_the_previous_secret(self):
        old = self.enroll()
        new = self.enroll()
        self.assertNotEqual(old, new)
        self.password_login()
        self.client.post(OTP_URL, {"token": totp(old)})
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.client.post(OTP_URL, {"token": totp(new)})
        self.assertContains(self.client.get("/admin/"), "Manifest")

    def test_enroll_unknown_user_fails(self):
        with self.assertRaises(Exception):
            call_command("enroll_totp", "nobody", stdout=io.StringIO())
