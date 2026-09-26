import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")

import django

django.setup()

from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import AnonymousUser
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase


class BrandAssetTests(SimpleTestCase):
    def test_logo_loads_without_session_under_admin_prefix(self):
        response = self.client.get("/admin/brand/universo-destiny-ivory-gold.png")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertIn("public", response["Cache-Control"])
        self.assertTrue(b"".join(response.streaming_content).startswith(b"\x89PNG\r\n\x1a\n"))


class LoginLayoutTests(SimpleTestCase):
    def test_anonymous_login_page_contains_the_form(self):
        request = RequestFactory().get("/admin/login/")
        request.user = AnonymousUser()

        html = render_to_string(
            "operations/login.html", {"form": AuthenticationForm()}, request=request
        )

        self.assertIn("Acceso de administración", html)
        self.assertIn('name="username"', html)
        self.assertIn("/admin/brand/universo-destiny-ivory-gold.png", html)
