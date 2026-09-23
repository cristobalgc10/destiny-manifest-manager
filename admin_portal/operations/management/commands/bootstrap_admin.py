"""Create the initial sole administrator without echoing a password."""

import os
import secrets
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Create the first administrator and save its one-time password in a private file."

    def add_arguments(self, parser):
        parser.add_argument("--password-file", default="/data/admin-initial-password.txt")

    def handle(self, *args, **options):
        user_model = get_user_model()
        if user_model.objects.filter(is_staff=True).exists():
            self.stdout.write("Administrator already exists; no password generated")
            return
        path = Path(options["password_file"])
        path.parent.mkdir(parents=True, exist_ok=True)
        password = secrets.token_urlsafe(36)
        try:
            descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise CommandError("Password file already exists; refusing to overwrite it") from exc
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as target:
                target.write(password + "\n")
                target.flush()
                os.fsync(target.fileno())
            with transaction.atomic():
                user_model.objects.create_superuser(username="admin", password=password)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        self.stdout.write(f"Administrator created; password saved to {path}")
