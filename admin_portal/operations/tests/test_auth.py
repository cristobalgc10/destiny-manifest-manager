import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")

import django

django.setup()

from django.contrib.auth import get_user_model
from django.test import TestCase


class AdminAccessTests(TestCase):
    def test_anonymous_dashboard_redirects_to_login(self):
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])

    def test_only_staff_can_see_dashboard(self):
        user = get_user_model().objects.create_user("visitor", password="safe-test-password")
        self.client.force_login(user)
        self.assertEqual(self.client.get("/admin/").status_code, 403)
        user.is_staff = True
        user.save()
        self.assertContains(self.client.get("/admin/"), "Manifest")

    def test_logout_ends_session(self):
        user = get_user_model().objects.create_user("owner", password="safe-test-password", is_staff=True)
        self.client.force_login(user)
        self.assertEqual(self.client.post("/admin/logout/").status_code, 302)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
