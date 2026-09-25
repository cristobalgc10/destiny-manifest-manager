import os
from unittest.mock import patch

import psycopg
from django.core.management import call_command
from django.db import connection
from django.test import TransactionTestCase

from manifest_manager.store import Store
from .test_worker import test_database_url


class PortalDatabaseRoleTests(TransactionTestCase):
    def test_portal_can_read_catalog_and_write_own_tables_but_cannot_publish(self):
        with Store(test_database_url()) as store:
            store.initialize()
        password = "isolated-test-role-password-12345"
        role = "manifest_portal_unit_test"
        with patch.dict(os.environ, {"PORTAL_DB_PASSWORD": password}):
            call_command("provision_portal_role", role=role, verbosity=0)
        database = connection.settings_dict
        url = (f"postgresql://{role}:{password}@{database['HOST']}:{database['PORT']}/"
               f"{database['NAME']}")
        try:
            with psycopg.connect(url) as portal:
                portal.execute("SELECT count(*) FROM capture").fetchone()
                portal.execute("INSERT INTO operations_loginattempt(key, failures, first_at) VALUES ('probe', 1, now())")
                portal.execute(
                    "INSERT INTO operations_bungiediagnosticrun(id, actor_id, created_at, report) "
                    "VALUES ('00000000-0000-0000-0000-000000000001', NULL, now(), '{}'::jsonb)"
                )
                self.assertEqual(portal.execute("SELECT count(*) FROM operations_bungiediagnosticrun").fetchone()[0], 1)
                cycle_id = portal.execute(
                    "INSERT INTO operations_livecycle(reset_day, created_at) VALUES ('2026-09-25', now()) RETURNING id"
                ).fetchone()[0]
                portal.execute(
                    "INSERT INTO operations_liveobservation(cycle_id, source, scope_key, status, freshness, "
                    "freshness_reason, attempts, last_error, original_sha256, processor_version, "
                    "declared_dates, coverage) VALUES (%s, 'milestones', 'public', 'pending', "
                    "'observed_unconfirmed', '', 0, '', '', 1, '{}'::jsonb, '{}'::jsonb)",
                    (cycle_id,),
                )
                portal.commit()
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    portal.execute("UPDATE catalog_pointer SET capture_id=1 WHERE id=1")
                portal.rollback()
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    portal.execute("CREATE TABLE portal_must_not_create (id int)")
                portal.rollback()
        finally:
            with connection.cursor() as cursor:
                cursor.execute("DROP OWNED BY manifest_portal_unit_test")
                cursor.execute("DROP ROLE manifest_portal_unit_test")
