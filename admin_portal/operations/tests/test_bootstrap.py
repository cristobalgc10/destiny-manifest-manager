import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase


class BootstrapAdminTests(TestCase):
    def test_creates_one_administrator_and_private_password_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "admin-password.txt"
            call_command("bootstrap_admin", password_file=str(path), verbosity=0)
            password = path.read_text(encoding="utf-8").strip()
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            user = get_user_model().objects.get(username="admin")
            self.assertTrue(user.is_staff)
            self.assertTrue(user.check_password(password))
            call_command("bootstrap_admin", password_file=str(path), verbosity=0)
            self.assertEqual(get_user_model().objects.filter(is_staff=True).count(), 1)
