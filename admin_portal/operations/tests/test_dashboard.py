import uuid
from datetime import datetime, timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TransactionTestCase

from admin_portal.operations.models import AuditEvent, JobRequest, ManifestSchedule
from manifest_manager.store import Store

from .test_worker import test_database_url
from .helpers import reset_manifest_store, login_verified


UTC = timezone.utc


class DashboardTests(TransactionTestCase):
    def setUp(self):
        ManifestSchedule.objects.get_or_create(pk="manifest")
        self.owner = get_user_model().objects.create_user("owner", password="safe-test-password", is_staff=True)
        login_verified(self.client, self.owner)
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)

    def test_empty_catalog_has_clear_status_without_schema_writes(self):
        with patch.object(Store, "initialize", side_effect=AssertionError("GET ran DDL")):
            response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Todavía no hay captura publicada")
        self.assertContains(response, "Próxima comprobación")

    def test_dashboard_shows_published_capture_and_running_phase_separately(self):
        run_id = uuid.uuid4()
        with Store(test_database_url()) as store:
            capture_id = store.connection.execute(
                "INSERT INTO capture(version, detected_at) VALUES (%s, %s) RETURNING id",
                ("bungie-v1", datetime(2026, 9, 23, tzinfo=UTC)),
            ).fetchone()["id"]
            store.connection.execute("INSERT INTO catalog_pointer(id, capture_id) VALUES (1, %s)", (capture_id,))
            store.connection.execute(
                """INSERT INTO capture_source(capture_id, locale, source_path, archive_path, sha256, size_bytes, table_counts, schemas)
                   VALUES (%s, 'es', '/es.content', '/tmp/missing.content', 'abc', 12, '{}'::jsonb, '{}'::jsonb)""",
                (capture_id,),
            )
            store.connection.execute("INSERT INTO import_run(id, version, status) VALUES (%s, 'bungie-v2', 'running')", (run_id,))
            store.connection.execute(
                "INSERT INTO import_phase(run_id, locale, phase, status, started_at) VALUES (%s, 'en', 'copy', 'running', now())",
                (run_id,),
            )
            store.connection.commit()
        response = self.client.get("/admin/")
        self.assertContains(response, "bungie-v1")
        self.assertContains(response, "bungie-v2")
        self.assertContains(response, "es")
        self.assertContains(response, "copy")
        self.assertContains(response, "Publicada")

    def test_manual_actions_queue_jobs_and_record_actor(self):
        poll = self.client.post("/admin/actions/poll/")
        verify = self.client.post("/admin/actions/verify/")
        self.assertEqual(poll.status_code, 302)
        self.assertEqual(verify.status_code, 302)
        self.assertEqual(set(JobRequest.objects.values_list("kind", flat=True)), {"poll", "verify"})
        self.assertEqual(set(AuditEvent.objects.values_list("actor_id", flat=True)), {self.owner.id})

    def test_run_history_is_paginated_and_detail_shows_failure(self):
        with Store(test_database_url()) as store:
            for number in range(12):
                store.connection.execute(
                    "INSERT INTO import_run(id, version, status, error) VALUES (%s, %s, 'failed', 'bad archive')",
                    (uuid.uuid4(), f"run-{number}"),
                )
            store.connection.commit()
            run_id = store.connection.execute("SELECT id FROM import_run WHERE version='run-0'").fetchone()["id"]
        first = self.client.get("/admin/runs/")
        second = self.client.get("/admin/runs/?page=2")
        self.assertEqual(len(first.context["runs"]), 10)
        self.assertEqual(len(second.context["runs"]), 2)
        self.assertContains(self.client.get(f"/admin/runs/{run_id}/"), "bad archive")

    def test_dashboard_displays_last_check_separately_from_publication(self):
        checked = datetime(2026, 9, 23, tzinfo=UTC)
        ManifestSchedule.objects.filter(pk="manifest").update(last_checked_at=checked)
        response = self.client.get("/admin/")
        self.assertContains(response, "Última comprobación")
        self.assertContains(response, "2026-09-23")

    def test_actions_require_login_and_csrf(self):
        anonymous = Client()
        self.assertEqual(anonymous.post("/admin/actions/poll/").status_code, 302)
        csrf_client = Client(enforce_csrf_checks=True)
        login_verified(csrf_client, self.owner)
        self.assertEqual(csrf_client.post("/admin/actions/poll/").status_code, 403)
        self.assertEqual(JobRequest.objects.count(), 0)
