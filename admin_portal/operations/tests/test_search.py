import json
import sqlite3
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import patch

from django.test import TransactionTestCase
from django.core.management import call_command

from admin_portal.operations.search import search_definitions
from manifest_manager.runner import import_files
from manifest_manager.store import Store

from .helpers import reset_manifest_store
from .test_worker import test_database_url


def archive(directory, tables):
    directory.mkdir(parents=True, exist_ok=True)
    database = directory / "world.sqlite"
    with sqlite3.connect(database) as connection:
        for table, rows in tables.items():
            connection.execute(f'CREATE TABLE "{table}" (id INTEGER PRIMARY KEY, json TEXT NOT NULL)')
            connection.executemany(
                f'INSERT INTO "{table}" (id, json) VALUES (?, ?)',
                [(key, json.dumps(body)) for key, body in rows],
            )
    result = directory / "world.content"
    with zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED) as output:
        output.write(database, "world.sqlite")
    return result


def import_fixture(version, locale_tables):
    with tempfile.TemporaryDirectory() as temporary, patch.dict("os.environ", {"MIN_FREE_GB": "0"}):
        root = Path(temporary)
        archives = {locale: archive(root / locale, tables) for locale, tables in locale_tables.items()}
        with Store(test_database_url()) as store:
            return import_files(store, version, archives, {locale: f"/{locale}" for locale in archives}, root / "data")


class SearchTests(TransactionTestCase):
    def setUp(self):
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
            store.connection.execute("TRUNCATE definition_search")
            store.connection.commit()

    def _import(self, version, locale_tables):
        return import_fixture(version, locale_tables)

    def test_all_locales_types_and_names_are_indexed_independently(self):
        capture = self._import("v1", {
            "es": {"FutureType": [(1, {"displayProperties": {"name": "Cañón solar"}})]},
            "en": {"FutureType": [(1, {"displayProperties": {"name": "Solar Cannon"}})]},
            "fr": {"FutureType": [(1, {"name": "Canon solaire"})]},
        })
        self.assertEqual([row["name"] for row in search_definitions("es", capture, "cañón")], ["Cañón solar"])
        self.assertEqual(search_definitions("en", capture, "cañón"), [])
        self.assertEqual(search_definitions("fr", capture, "Canon", "FutureType")[0]["key"], "1")
        self.assertEqual(search_definitions("es", capture, "1", "FutureType")[0]["key"], "1")
        self.assertEqual(search_definitions("es", capture, "solar", "UnknownType"), [])
        self.assertEqual(search_definitions("es", capture, "nonexistent"), [])

    def test_historical_name_and_pagination_use_revision_present_at_capture(self):
        first = self._import("v1", {"es": {"Items": [(1, {"name": "Luna"}), (2, {"name": "Marte"})]}})
        second = self._import("v2", {"es": {"Items": [(1, {"name": "Sol"}), (2, {"name": "Marte"})]}})
        self.assertEqual([row["name"] for row in search_definitions("es", first, "Luna")], ["Luna"])
        self.assertEqual(search_definitions("es", second, "Luna"), [])
        self.assertEqual([row["name"] for row in search_definitions("es", second, "Sol")], ["Sol"])
        page1 = search_definitions("es", first, "", limit=1)
        page2 = search_definitions("es", first, "", limit=1, cursor=(page1[0]["type"], page1[0]["key"]))
        self.assertEqual(len(page1), len(page2))
        self.assertNotEqual(page1[0]["key"], page2[0]["key"])

    def test_failed_import_leaves_index_and_pointer_unchanged(self):
        first = self._import("v1", {"es": {"Items": [(1, {"name": "Original"})]}})
        with patch.object(Store, "publish", side_effect=RuntimeError("synthetic publication failure")):
            with self.assertRaisesRegex(RuntimeError, "synthetic publication failure"):
                self._import("v2", {"es": {"Items": [(1, {"name": "Broken"})]}})
        with Store(test_database_url()) as store:
            self.assertEqual(store.current_capture_id(), first)
        self.assertEqual([row["name"] for row in search_definitions("es", first, "Original")], ["Original"])
        self.assertEqual(search_definitions("es", first, "Broken"), [])

    def test_backfill_is_resumable_and_does_not_replace_existing_names(self):
        capture = self._import("v1", {"es": {"Items": [(1, {"name": "Primero"}), (2, {"name": "Segundo"})]}})
        with Store(test_database_url()) as store:
            store.connection.execute("DELETE FROM definition_search")
            store.connection.commit()
        call_command("backfill_definition_search", batch_size=1, verbosity=0)
        call_command("backfill_definition_search", batch_size=1, verbosity=0)
        self.assertEqual([row["name"] for row in search_definitions("es", capture, "")], ["Primero", "Segundo"])
        with Store(test_database_url()) as store:
            count = store.connection.execute("SELECT count(*) AS count FROM definition_search").fetchone()["count"]
        self.assertEqual(count, 2)

    def test_late_publication_failure_rolls_back_new_search_rows(self):
        first = self._import("v1", {"es": {"Items": [(1, {"name": "Antes"})]}})
        with Store(test_database_url()) as store:
            store.connection.execute(
                """CREATE FUNCTION reject_pointer_for_test() RETURNS trigger LANGUAGE plpgsql AS $$
                   BEGIN RAISE EXCEPTION 'forced pointer failure'; END $$"""
            )
            store.connection.execute(
                """CREATE TRIGGER reject_pointer_for_test BEFORE UPDATE ON catalog_pointer
                   FOR EACH ROW EXECUTE FUNCTION reject_pointer_for_test()"""
            )
            store.connection.commit()
        try:
            with self.assertRaisesRegex(Exception, "forced pointer failure"):
                self._import("v2", {"es": {"Items": [(1, {"name": "Después"})]}})
            with Store(test_database_url()) as store:
                self.assertEqual(store.current_capture_id(), first)
                count = store.connection.execute("SELECT count(*) AS count FROM definition_search").fetchone()["count"]
            self.assertEqual(count, 1)
            self.assertEqual(search_definitions("es", first, "Después"), [])
        finally:
            with Store(test_database_url()) as store:
                store.connection.execute("DROP TRIGGER IF EXISTS reject_pointer_for_test ON catalog_pointer")
                store.connection.execute("DROP FUNCTION IF EXISTS reject_pointer_for_test()")
                store.connection.commit()
