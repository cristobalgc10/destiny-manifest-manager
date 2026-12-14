"""Enroll (or replace) the TOTP device of a user; the secret is shown only here, once."""

import base64
import secrets
from urllib.parse import quote

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from admin_portal.operations.models import AuditEvent, LoginAttempt, TOTPDevice
from admin_portal.operations.totp import TOTPKeyError, encrypt_secret, otp_key

ISSUER = "Universo Destiny"


class Command(BaseCommand):
    help = "Create or replace the TOTP device of a user and print its otpauth:// URI."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        username = options["username"]
        user = get_user_model().objects.filter(username=username).first()
        if user is None:
            raise CommandError(f"Unknown user: {username}")
        secret = base64.b32encode(secrets.token_bytes(20)).decode("ascii")  # 160 bits
        try:
            encrypted = encrypt_secret(secret)
        except TOTPKeyError as exc:
            raise CommandError(f"{exc}. Set a dedicated Fernet key in .env (see .env.example).") from exc
        with transaction.atomic():
            # Delete + create gives a new device id, which invalidates sessions verified with the old one.
            TOTPDevice.objects.filter(user=user).delete()
            TOTPDevice.objects.create(user=user, secret_encrypted=encrypted)
            LoginAttempt.objects.filter(pk=otp_key(user.pk)).delete()  # a new device starts with a clean lock state
            AuditEvent.objects.create(actor=None, action="auth.otp.enrolled", details={"username": user.get_username()})
        label = quote(ISSUER, safe="") + ":" + quote(user.get_username(), safe="")
        self.stdout.write(f"otpauth://totp/{label}?secret={secret}&issuer={quote(ISSUER, safe='')}"
                          "&algorithm=SHA1&digits=6&period=30")
        self.stdout.write("Add this URI (or its secret) to an authenticator app; it is not shown again. "
                          "Previous sessions and the old device are now invalid.")
