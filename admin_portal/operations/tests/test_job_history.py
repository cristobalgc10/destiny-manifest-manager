import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_portal.settings")

import django

django.setup()

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch
from uuid import UUID

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, SimpleTestCase
from django.urls import resolve

from admin_portal.operations.models import JobRequest
from admin_portal.operations.views import dashboard


UTC = timezone.utc


def staff_request(path):
    request = RequestFactory().get(path)
    request.user = SimpleNamespace(is_authenticated=True, is_staff=True)
    request.resolver_match = resolve(request.path_info)
    return request


def job(number):
    return JobRequest(
        id=UUID(int=number), kind="verify", status="succeeded",
        requested_at=datetime(2026, 9, 24, 12, number, tzinfo=UTC),
        due_at=datetime(2026, 9, 24, 12, number, tzinfo=UTC),
        started_at=datetime(2026, 9, 24, 12, number, tzinfo=UTC),
        finished_at=datetime(2026, 9, 24, 12, number, 45, tzinfo=UTC),
        result={"checked": number, "failures": []}, attempts=1,
        request_key=f"test-{number}",
    )


class JobHistoryTests(SimpleTestCase):
    def test_home_shows_five_recent_jobs_and_link_to_full_history(self):
        jobs = [job(number) for number in range(6, 0, -1)]
        context = {
            "capture": None, "capacity": {"disk_free_bytes": 0, "reserve_bytes": 0,
            "originals_bytes": 0, "database_bytes": 0},
            "progress": None, "runs": [], "sources": [],
        }
        schedule = SimpleNamespace(as_spec=lambda: None, last_checked_at=None)
        ordered = SimpleNamespace(order_by=lambda _: jobs)
        with patch("admin_portal.operations.views.dashboard_data", return_value=context), \
             patch("admin_portal.operations.views.ManifestSchedule.objects.get", return_value=schedule), \
             patch("admin_portal.operations.views.next_occurrence", return_value=None), \
             patch("admin_portal.operations.models.JobRequest.objects.select_related", return_value=ordered):
            html = dashboard(staff_request("/admin/")).content.decode()

        self.assertIn("/admin/jobs/", html)
        self.assertIn("14:06", html)
        self.assertIn("14:02", html)
        self.assertNotIn("14:01", html)

    def test_history_paginates_and_shows_operational_details(self):
        jobs = [job(number) for number in range(21, 0, -1)]
        jobs[0].finished_at = jobs[0].started_at
        ordered = SimpleNamespace(order_by=lambda _: jobs)
        with patch("admin_portal.operations.models.JobRequest.objects.select_related", return_value=ordered):
            first = resolve("/admin/jobs/").func(staff_request("/admin/jobs/")).content.decode()
            second = resolve("/admin/jobs/").func(staff_request("/admin/jobs/?page=2")).content.decode()

        self.assertIn(str(jobs[0].id), first)
        self.assertIn("0:00:00", first)
        self.assertIn("Completada", first)
        self.assertNotIn(str(jobs[-1].id), first)
        self.assertIn(str(jobs[-1].id), second)
        for value in ("Solicitada", "Programada", "Inicio", "Fin", "Duración", "Intentos", "Resultado"):
            self.assertIn(value, first)

    def test_history_requires_staff(self):
        view = resolve("/admin/jobs/").func
        anonymous = RequestFactory().get("/admin/jobs/")
        anonymous.user = AnonymousUser()
        self.assertEqual(view(anonymous).status_code, 302)

        nonstaff = RequestFactory().get("/admin/jobs/")
        nonstaff.user = SimpleNamespace(is_authenticated=True, is_staff=False)
        with self.assertRaises(PermissionDenied):
            view(nonstaff)

    def test_duration_uses_current_attempt_and_handles_queued_job(self):
        finished = job(1)
        finished.finished_at += timedelta(microseconds=123456)
        self.assertEqual(finished.duration, timedelta(seconds=45))
        finished.started_at = None
        self.assertIsNone(finished.duration)
