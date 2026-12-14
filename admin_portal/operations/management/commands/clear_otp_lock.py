"""Recovery: clear the OTP lock and escalation counter of a user."""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from admin_portal.operations.models import AuditEvent, LoginAttempt
from admin_portal.operations.totp import otp_key


class Command(BaseCommand):
    help = "Remove the TOTP lock and its escalation level for a user."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        user = get_user_model().objects.filter(username=options["username"]).first()
        if user is None:
            raise CommandError(f"Unknown user: {options['username']}")
        removed, _ = LoginAttempt.objects.filter(pk=otp_key(user.pk)).delete()
        AuditEvent.objects.create(actor=None, action="auth.otp.lock_cleared", details={"username": user.get_username()})
        self.stdout.write("OTP lock cleared" if removed else "No OTP lock was set")
