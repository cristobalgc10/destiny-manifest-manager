import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")

import django

django.setup()

from django.contrib.auth import get_user_model
from django.test import TransactionTestCase
from manifest_manager.store import Store
from admin_portal.operations.models import ManifestSchedule

from .helpers import reset_manifest_store, login_verified
from .test_worker import test_database_url


class AdminAccessTests(TransactionTestCase):
    def setUp(self):
        ManifestSchedule.objects.get_or_create(pk="manifest")
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)

    def test_anonymous_dashboard_redirects_to_login(self):
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response["Location"])

    def test_only_staff_can_see_dashboard(self):
        user = get_user_model().objects.create_user("visitor", password="safe-test-password")
        login_verified(self.client, user)
        self.assertEqual(self.client.get("/admin/").status_code, 403)
        user.is_staff = True
        user.save()
        self.assertContains(self.client.get("/admin/"), "Manifest")

    def test_logout_ends_session(self):
        user = get_user_model().objects.create_user("owner", password="safe-test-password", is_staff=True)
        login_verified(self.client, user)
        self.assertEqual(self.client.post("/admin/logout/").status_code, 302)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
