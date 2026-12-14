"""Extra TOTP tests: RFC vectors, window, replay, next handling, session binding."""

import base64
import io
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")

import django

django.setup()

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from datetime import timedelta
import time
from unittest.mock import patch

from django.core.management.base import CommandError
from django.test import override_settings
from django.utils import timezone

from admin_portal.operations.models import AuditEvent, LoginAttempt, TOTPDevice
from admin_portal.operations.totp import decrypt_secret, encrypt_secret, otp_key, totp_code, verify_and_consume
from .helpers import login_verified

PASSWORD = "safe-test-password-for-totp"
RFC_SECRET = base64.b32encode(b"12345678901234567890").decode()


class TotpAlgorithmTests(TestCase):
    def test_rfc6238_sha1_vectors(self):
        for at, expected in ((59, "287082"), (1111111109, "081804"), (1234567890, "005924"), (2000000000, "279037")):
            self.assertEqual(totp_code(RFC_SECRET, at // 30), expected)

    def test_window_and_replay(self):
        user = get_user_model().objects.create_user("u", password=PASSWORD, is_staff=True)
        device = TOTPDevice.objects.create(user=user, secret_encrypted=_enc(RFC_SECRET))
        now = 1_000_000 * 30 + 5
        step = now // 30
        self.assertFalse(verify_and_consume(device.pk, totp_code(RFC_SECRET, step + 2), now))
        self.assertFalse(verify_and_consume(device.pk, totp_code(RFC_SECRET, step - 2), now))
        self.assertTrue(verify_and_consume(device.pk, totp_code(RFC_SECRET, step), now))
        # same step and earlier steps are replays; a later step inside the window is fine
        self.assertFalse(verify_and_consume(device.pk, totp_code(RFC_SECRET, step), now))
        self.assertFalse(verify_and_consume(device.pk, totp_code(RFC_SECRET, step - 1), now))
        self.assertTrue(verify_and_consume(device.pk, totp_code(RFC_SECRET, step + 1), now))

    def test_malformed_tokens_never_match(self):
        user = get_user_model().objects.create_user("u", password=PASSWORD)
        device = TOTPDevice.objects.create(user=user, secret_encrypted=_enc(RFC_SECRET))
        for token in ("", "28708", "2870820", "٢٨٧٠٨٢", "287-082", "287082\n"):
            self.assertFalse(verify_and_consume(device.pk, token, 59))


class OtpFlowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("owner", password=PASSWORD, is_staff=True)

    def enroll(self):
        call_command("enroll_totp", "owner", stdout=io.StringIO(), stderr=io.StringIO())
        return decrypt_secret(TOTPDevice.objects.get(user=self.user).secret_encrypted)

    def test_next_is_preserved_only_when_safe(self):
        secret = self.enroll()
        response = self.client.post("/admin/login/?next=/admin/runs/", {"username": "owner", "password": PASSWORD})
        self.assertEqual(response["Location"], "/admin/login/otp/?next=%2Fadmin%2Fruns%2F")
        import time
        done = self.client.post("/admin/login/otp/", {"token": totp_code(secret, int(time.time() // 30)),
                                                       "next": "https://evil.example/"})
        self.assertEqual(done["Location"], "/admin/")

    def test_safe_next_is_followed(self):
        secret = self.enroll()
        self.client.post("/admin/login/", {"username": "owner", "password": PASSWORD})
        import time
        done = self.client.post("/admin/login/otp/", {"token": totp_code(secret, int(time.time() // 30)),
                                                       "next": "/admin/runs/"})
        self.assertEqual(done["Location"], "/admin/runs/")

    def test_re_enrollment_invalidates_verified_sessions(self):
        login_verified(self.client, self.user)
        self.assertEqual(self.client.get("/admin/telegram/").status_code, 200)
        self.enroll()
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith("/admin/login/otp/"))

    def test_verification_does_not_transfer_between_users(self):
        other = get_user_model().objects.create_user("other", password=PASSWORD, is_staff=True)
        login_verified(self.client, self.user)
        session = self.client.session
        session["_auth_user_id"] = str(other.pk)
        session.save()
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_login_page_and_logout_stay_reachable_without_otp(self):
        self.enroll()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/admin/login/").status_code, 200)
        self.assertEqual(self.client.post("/admin/logout/").status_code, 302)


def _enc(secret):
    return encrypt_secret(secret)


def _wrong(code):
    return f"{(int(code) + 1) % 1_000_000:06d}"


class OtpHardeningTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("owner", password=PASSWORD, is_staff=True)
        call_command("enroll_totp", "owner", stdout=io.StringIO())
        self.secret = decrypt_secret(TOTPDevice.objects.get(user=self.user).secret_encrypted)
        self.key = otp_key(self.user.pk)

    def code(self, offset=0):
        return totp_code(self.secret, int(time.time() // 30) + offset)

    def bad(self):
        return _wrong(self.code())

    def login(self):
        self.client.post("/admin/login/", {"username": "owner", "password": PASSWORD})

    def fail(self, times):
        for _ in range(times):
            self.client.post("/admin/login/otp/", {"token": self.bad()})

    def test_lock_kills_the_session_path_and_requires_password_again(self):
        self.login()
        self.fail(5)
        attempt = LoginAttempt.objects.get(pk=self.key)
        self.assertEqual(attempt.lock_level, 1)
        # during the lock even a valid code is refused (blocked check precedes verification)
        self.assertEqual(self.client.post("/admin/login/otp/", {"token": self.code()}).status_code, 429)
        self.assertIsNone(TOTPDevice.objects.get(user=self.user).last_used_step)
        # after the lock, the old session cannot continue: it is logged out
        LoginAttempt.objects.filter(pk=self.key).update(blocked_until=timezone.now() - timedelta(seconds=1))
        response = self.client.post("/admin/login/otp/", {"token": self.code()})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/admin/login/")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(self.client.get("/admin/")["Location"].split("?")[0], "/admin/login/")

    def test_blocked_state_is_enforced_before_verification(self):
        LoginAttempt.objects.create(pk=self.key, first_at=timezone.now(), blocked_until=timezone.now() + timedelta(minutes=5))
        self.login()
        with patch("admin_portal.operations.totp.verify_and_consume") as verify:
            self.assertEqual(self.client.post("/admin/login/otp/", {"token": self.code()}).status_code, 429)
            verify.assert_not_called()

    def test_locks_escalate_and_only_success_resets(self):
        durations = []
        for _ in range(4):
            self.login()
            self.fail(5)
            attempt = LoginAttempt.objects.get(pk=self.key)
            durations.append(attempt.blocked_until - timezone.now())
            # window expiry must not reset the level
            LoginAttempt.objects.filter(pk=self.key).update(
                blocked_until=timezone.now() - timedelta(seconds=1), first_at=timezone.now() - timedelta(hours=2))
            self.client.get("/admin/login/otp/")  # flagged session is logged out
        minutes = [round(d.total_seconds() / 60) for d in durations]
        self.assertEqual(minutes, [15, 30, 60, 120])
        self.assertEqual(LoginAttempt.objects.get(pk=self.key).lock_level, 4)
        LoginAttempt.objects.filter(pk=self.key).update(lock_level=20, blocked_until=None)
        self.login()
        self.fail(5)
        capped = LoginAttempt.objects.get(pk=self.key).blocked_until - timezone.now()
        self.assertLessEqual(capped, timedelta(hours=24))
        self.assertGreater(capped, timedelta(hours=23, minutes=59))
        LoginAttempt.objects.filter(pk=self.key).update(blocked_until=None)
        self.client.get("/admin/login/otp/")
        self.login()
        self.assertEqual(self.client.post("/admin/login/otp/", {"token": self.code()}).status_code, 302)
        self.assertFalse(LoginAttempt.objects.filter(pk=self.key).exists())

    def test_lock_is_audited_and_alert_is_best_effort(self):
        self.login()
        with patch("admin_portal.operations.totp.notify", side_effect=RuntimeError("telegram down")) as notify:
            self.fail(5)
            notify.assert_called_once()
        event = AuditEvent.objects.get(action="auth.otp.locked")
        self.assertEqual(event.details["seconds"], 900)
        self.assertEqual(AuditEvent.objects.filter(action="auth.otp.failed").count(), 5)

    def test_failed_audit_has_ip_hash_and_no_device_is_audited(self):
        self.login()
        self.client.post("/admin/login/otp/", {"token": self.bad()})
        failed = AuditEvent.objects.get(action="auth.otp.failed")
        self.assertEqual(len(failed.details["ip_hash"]), 64)
        get_user_model().objects.create_user("nodev", password=PASSWORD, is_staff=True)
        other = self.client_class()
        other.post("/admin/login/", {"username": "nodev", "password": PASSWORD})
        self.assertEqual(other.get("/admin/login/otp/").status_code, 403)
        self.assertTrue(AuditEvent.objects.filter(action="auth.otp.no_device").exists())

    def test_clear_otp_lock_command(self):
        self.login()
        self.fail(5)
        call_command("clear_otp_lock", "owner", stdout=io.StringIO())
        self.assertFalse(LoginAttempt.objects.filter(pk=self.key).exists())
        with self.assertRaises(CommandError):
            call_command("clear_otp_lock", "nobody", stdout=io.StringIO())

    def test_middleware_uses_path_info_and_exempts_only_exact_brand_path(self):
        self.client.force_login(self.user)
        brand = "/admin/brand/universo-destiny-ivory-gold.png"
        self.assertEqual(self.client.get(brand).status_code, 200)
        self.assertEqual(self.client.get("/admin/brand/other.png").status_code, 302)
        # a script prefix must not hide /admin/ paths from the middleware
        response = self.client.get("/admin/", SCRIPT_NAME="/portal")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get("/api/public/items/?kind=nope").status_code // 100, 4)

    @override_settings(PORTAL_TOTP_ENCRYPTION_KEY="")
    def test_missing_totp_key_fails_closed(self):
        with self.assertRaises(CommandError):
            call_command("enroll_totp", "owner", stdout=io.StringIO())
        self.login()
        self.assertEqual(self.client.post("/admin/login/otp/", {"token": self.code()}).status_code, 200)
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    @override_settings(PORTAL_TOTP_ENCRYPTION_KEY="", BUNGIE_OAUTH_ENCRYPTION_KEY="x", )
    def test_no_fallback_to_other_keys(self):
        with self.assertRaises(CommandError):
            call_command("enroll_totp", "owner", stdout=io.StringIO())

    def test_spaces_are_ignored_but_unicode_digits_are_not(self):
        self.login()
        code = self.code()
        spaced = f"{code[:3]} {code[3:]}"
        self.assertEqual(self.client.post("/admin/login/otp/", {"token": "١٢٣٤٥٦"}).status_code, 200)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.assertEqual(self.client.post("/admin/login/otp/", {"token": spaced}).status_code, 302)
        self.assertEqual(self.client.get("/admin/telegram/").status_code, 200)
