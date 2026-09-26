"""Configuration pages keep operational context beside editable controls."""

import os
from datetime import datetime, timezone
from types import SimpleNamespace

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost/test")
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "testserver")

import django

django.setup()

from django.test import RequestFactory, SimpleTestCase
from django.template.loader import render_to_string
from django.urls import resolve

from admin_portal.operations.forms import ScheduleForm, TelegramForm


def render_page(name, context):
    request = RequestFactory().get(f"/admin/{name}/")
    request.user = SimpleNamespace(is_authenticated=True, is_staff=True, is_superuser=True)
    request.resolver_match = resolve(request.path)
    return render_to_string(f"operations/{name}.html", {**context, "request": request})


class SettingsPageTests(SimpleTestCase):
    def test_schedule_shows_both_processes_and_preserves_manifest_fields(self):
        html = render_page("schedule", {
            "form": ScheduleForm(),
            "next_run": datetime(2026, 9, 26, 10, tzinfo=timezone.utc),
            "schedule_enabled": True,
            "live_schedule": SimpleNamespace(enabled=True),
            "live_latest": SimpleNamespace(published_at=datetime(2026, 9, 25, 17, 2, tzinfo=timezone.utc)),
        })
        for text in ("Configuración / Horario", "Manifest", "Datos vivos", "17:01 UTC",
                     "Última captura", "Frecuencia", "Zona horaria", "Días de la semana"):
            self.assertIn(text, html)
        self.assertIn('href="/admin/live/"', html)
        for field in ("enabled", "timezone", "mode", "interval_hours", "minute", "times", "weekdays"):
            self.assertIn(f'name="{field}"', html)
        self.assertEqual(html.count('name="enabled"'), 1)

    def test_telegram_shows_status_destination_alerts_and_secondary_test(self):
        html = render_page("telegram", {
            "form": TelegramForm(initial={"chat_id": "@universo_destiny"}),
            "configured": True, "notifications_enabled": True,
            "destination": "@universo_destiny",
        })
        for text in ("Configuración / Telegram", "@universo_destiny", "Tipos de aviso",
                     "Fallos persistentes", "Ejecuciones interrumpidas", "Espacio insuficiente",
                     "Publicaciones correctas", "Enviar mensaje de prueba"):
            self.assertIn(text, html)
        self.assertIn('action="/admin/telegram/test/"', html)
        self.assertIn('type="password"', html)
        self.assertNotIn("123456:secret", html)

    def test_telegram_unconfigured_state_hides_test_action(self):
        html = render_page("telegram", {
            "form": TelegramForm(), "configured": False,
            "notifications_enabled": False, "destination": "",
        })
        self.assertIn("Sin configurar", html)
        self.assertNotIn('action="/admin/telegram/test/"', html)
