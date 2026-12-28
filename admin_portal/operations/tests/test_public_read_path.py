"""Acceptance tests of the public read path (ADR-0023): same answers, bounded work, no copy of the sales.

``public_archive.json`` holds the answers of the code that read ``operations_livesale``. Rewrite it only for
an intended change of the public contract: ``WRITE_PUBLIC_ARCHIVE=1 python manage.py test …test_public_read_path``.
"""

import json
import os
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import psycopg
from django.core.management import call_command
from django.db import connection
from django.test import SimpleTestCase, TransactionTestCase

from admin_portal.operations import public_db
from admin_portal.operations.models import LiveSale
from admin_portal.operations.public_item_sources import MANIFEST_MENTIONS, OBSERVED_SALES
from manifest_manager.store import Store

from . import public_archive as archive
from .test_worker import test_database_url

ANSWERS = Path(__file__).with_name("public_archive.json")
MAX_STATEMENTS = 15
ITEM, XUR, TESS = f"items/{archive.CANNON}/", f"vendors/{archive.XUR}/", f"vendors/{archive.TESS}/"
ROUTES = [
    "home/?lang=es", "home/?lang=en",
    "activities/?lang=es", "activities/?lang=en&page=2",
    "activities/6001/?lang=es", "activities/6001/?lang=en&day=2026-09-24", "activities/6001/?day=2026-09-23",
    "activities/404/",
    "vendors/?lang=es", "vendors/?lang=en&page=2", "vendors/?page=9",
    f"{XUR}?lang=es", f"{XUR}?lang=en", f"{TESS}?lang=es", f"{TESS}?lang=en&day=2026-09-23",
    f"vendors/{archive.ADA}/?lang=en", "vendors/8114/", "vendors/404/",
    f"{XUR}history/?lang=es", f"{TESS}history/?lang=en", f"{TESS}history/?page=2", "vendors/404/history/",
    "calendar/?month=2026-09&lang=es", "calendar/?month=2026-10&lang=en",
    "agenda/?lang=es", "agenda/?lang=en",
    "items/?lang=es", "items/?lang=en&kind=armor&q=hel",
    f"{ITEM}?lang=es", f"{ITEM}?lang=en", f"items/{archive.HELMET}/?lang=en", f"items/{archive.RETIRED}/?lang=es",
    f"items/{archive.GLIMMER}/", "items/3001/?lang=en", "items/404/",
    f"{ITEM}raw/?lang=en&capture=1", f"items/{archive.RETIRED}/raw/",
    f"{ITEM}history/?lang=es", f"items/{archive.RETIRED}/history/?lang=en", "items/404/history/",
    f"{ITEM}compare/?old=1&new=2&lang=es&technical=1", f"{ITEM}compare/?old=2&new=3&lang=en",
    f"{ITEM}compare/?old=1&new=3&lang=en&technical=1", f"items/{archive.RETIRED}/compare/?old=2&new=3",
    "search/?q=ca&lang=es", "search/?q=stand&lang=en&kind=vendor", "search/?q=5001&lang=en", "search/?q=zz",
    "changes/?lang=es", "changes/2/?lang=es", "changes/3/?lang=en&kind=modified", "changes/3/?page=2", "changes/404/",
    "sitemap/items/", "sitemap/vendors/", "sitemap/activities/", "sitemap/changes/",
]


def settle(node):
    """Ties of the acquisition list had no defined order before ADR-0023: compare them as a set."""
    if isinstance(node, list):
        return [settle(value) for value in node]
    if not isinstance(node, dict):
        return node
    return {key: sorted(value, key=lambda row: json.dumps(row, sort_keys=True))
            if key == "sources" and value and isinstance(value[0], dict) and "certainty" in value[0]
            else settle(value) for key, value in node.items()}


@contextmanager
def statements():
    """Every statement sent to PostgreSQL, through the ORM or through the Manifest store."""
    sent, execute = [], psycopg.Cursor.execute

    def counting(cursor, query, *args, **kwargs):
        sent.append(query)
        return execute(cursor, query, *args, **kwargs)

    with patch.object(psycopg.Cursor, "execute", counting):
        yield sent


class Portal:
    """The public API on the day that the archive was written for."""

    maxDiff = None

    def setUp(self):
        clock = patch("django.utils.timezone.now", return_value=archive.NOW)
        clock.start()
        self.addCleanup(clock.stop)

    def get(self, route):
        response = self.client.get("/api/public/" + route)
        return [response.status_code, response.json()]


class PublicAnswerTests(Portal, SimpleTestCase):
    """Checks that only read, so they share one archive. It has no copy of the sales: nothing may need it."""

    databases = {"default"}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(archive.clean)
        cls.addClassCleanup(call_command, "flush", verbosity=0, interactive=False)
        archive.build()
        LiveSale.objects.all().delete()

    def keep_connection(self):
        """Serve like the web process does (wsgi.py) until the end of the test."""
        public_db.keep_connection()

        def close():
            store = getattr(public_db._kept, "store", None)
            public_db._kept = None
            if store:
                store.connection.close()

        self.addCleanup(close)

    def assert_reference(self):
        reference = json.loads(ANSWERS.read_text(encoding="utf-8"))
        self.assertEqual(list(reference), ROUTES)
        for route in ROUTES:
            with self.subTest(route):
                self.assertEqual(settle(self.get(route)), settle(reference[route]))

    def test_answers_do_not_change(self):
        if os.getenv("WRITE_PUBLIC_ARCHIVE"):
            answers = (f" {json.dumps(route)}: {json.dumps(self.get(route), ensure_ascii=False)}" for route in ROUTES)
            ANSWERS.write_text("{\n" + ",\n".join(answers) + "\n}\n", encoding="utf-8", newline="\n")
        self.assert_reference()

    def test_remembered_definitions_do_not_change_the_answers(self):
        self.keep_connection()
        with patch("admin_portal.operations.public_definitions.KEPT_REVISIONS", 3):
            self.assert_reference()  # forgets and reads again all the time
        self.assert_reference()  # fills the memory
        with statements() as sent:
            self.assert_reference()
        self.assertEqual([query for query in sent if "FROM revision r WHERE r.id=ANY" in query], [])

    def test_a_lost_connection_is_replaced(self):
        self.keep_connection()
        first = self.get(ITEM)
        lost = public_db._kept.store.connection
        with psycopg.connect(test_database_url()) as other:
            other.execute("SELECT pg_terminate_backend(%s, 5000)", (lost.info.backend_pid,))
        self.assertEqual(self.get(ITEM), first)
        self.assertIsNot(public_db._kept.store.connection, lost)
        self.assertTrue(lost.closed)

    def test_the_restricted_role_of_the_portal_reads_everything(self):
        role, password = "manifest_portal_read_test", "isolated-test-role-password-12345"
        with patch.dict(os.environ, {"PORTAL_DB_PASSWORD": password}):
            call_command("provision_portal_role", role=role, verbosity=0)
        database = connection.settings_dict
        url = f"postgresql://{role}:{password}@{database['HOST']}:{database['PORT']}/{database['NAME']}"
        with connection.cursor() as cursor, patch.object(public_db, "_database_url", return_value=url):
            cursor.execute(f"SET ROLE {role}")
            try:
                self.assert_reference()
            finally:
                cursor.execute(f"RESET ROLE; DROP OWNED BY {role}; DROP ROLE {role}")

    def test_the_searches_of_an_item_use_their_indexes(self):
        values = {"item": str(archive.CANNON), "since": archive.LAST_DAY, "locale": "es", "capture": 3}
        with Store(test_database_url()) as store:  # never commits
            store.connection.execute("""INSERT INTO revision(locale, type, key, digest, body, columns)
                SELECT 'es', type, 'x' || number, '', '{}', '{}' FROM generate_series(1, 3000) number,
                  unnest(ARRAY['DestinyVendorDefinition', 'DestinyActivityDefinition']) type""")
            store.connection.execute("ANALYZE revision")
            store.connection.execute("SET enable_seqscan = off")  # the other tables are tiny
            plan = "\n".join(row["QUERY PLAN"] for query in (OBSERVED_SALES, MANIFEST_MENTIONS)
                             for row in store.connection.execute("EXPLAIN " + query, values))
        for index in ("live_version_items", "revision_vendor_items", "revision_reward_items"):
            self.assertIn(index, plan)


class PublicGrowthTests(Portal, TransactionTestCase):
    def test_statements_are_bounded_and_do_not_grow_with_the_archive(self):
        self.addCleanup(archive.clean)

        def measure():
            result = {}
            for route in ROUTES:
                with statements() as sent:
                    self.get(route)
                result[route] = len(sent)
            return result

        archive.build()
        small = measure()
        self.assertLessEqual(max(small.values()), MAX_STATEMENTS, small)
        archive.build(days=9, vendors=30, sales=14, options=40)
        self.assertEqual(measure(), small)
