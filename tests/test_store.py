import os
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

from manifest_manager.archive import inspect_archive, rows_from_archive
from manifest_manager.runner import import_files
from manifest_manager.store import Store
from test_manifest import make_archive


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "set TEST_DATABASE_URL for PostgreSQL integration")
class StoreTests(unittest.TestCase):
    def test_publication_reports_validation_revision_compare_and_cleanup_phases(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = make_archive(Path(tmp), {"Items": [(1, {"name": "A"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                run = store.start_run("v1")
                store.stage_rows(run, "es", rows_from_archive(archive))
                output = StringIO()
                with redirect_stderr(output):
                    store.publish(run, "v1", {"es": (archive, inspect_archive(archive), "/es")}, {"es"})
                phases = {json.loads(line)["phase"] for line in output.getvalue().splitlines()}
                self.assertGreaterEqual(phases, {"validate", "revision_insert", "compare", "cleanup", "commit"})

    def test_atomic_snapshots_history_and_reappearance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "first"
            second = root / "second"
            third = root / "third"
            for directory in (first, second, third):
                directory.mkdir()
            a = make_archive(first, {"Items": [(1, {"name": "A"}), (2, {"name": "B"})]})
            b = make_archive(second, {"Items": [(1, {"name": "A2"})]})
            c = make_archive(third, {"Items": [(1, {"name": "A2"}), (2, {"name": "B"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                snapshots = []
                for version, archive in (("a", a), ("b", b), ("c", c)):
                    run = store.start_run(version)
                    for locale in ("es", "en"):
                        store.stage_rows(run, locale, rows_from_archive(archive))
                    snapshots.append(
                        store.publish(
                            run,
                            version,
                            {locale: (archive, inspect_archive(archive), f"/{locale}/{version}") for locale in ("es", "en")},
                            {"es", "en"},
                        )
                    )
                self.assertEqual(store.get("es", "Items", "1", snapshots[0])["body"]["name"], "A")
                self.assertIsNone(store.get("es", "Items", "2", snapshots[1]))
                self.assertEqual(store.get("es", "Items", "2", snapshots[2])["body"]["name"], "B")
                self.assertEqual(
                    [event["kind"] for event in store.changes(snapshots[0], "es")],
                    ["added", "added"],
                )
                self.assertEqual(
                    [event["kind"] for event in store.changes(snapshots[1], "es")],
                    ["modified", "removed"],
                )
                self.assertEqual(
                    [event["kind"] for event in store.changes(snapshots[2], "es")],
                    ["reappeared"],
                )
                self.assertEqual(store.current_capture_id(), snapshots[2])

    def test_rejects_incomplete_language_without_publishing(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = make_archive(Path(tmp), {"Items": [(1, {"name": "A"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                run = store.start_run("partial")
                store.stage_rows(run, "es", rows_from_archive(archive))
                with self.assertRaises(ValueError):
                    store.publish(run, "partial", {"es": (archive, inspect_archive(archive), "/es")}, {"es", "en"})
                self.assertIsNone(store.current_capture_id())

    def test_rebuilds_from_preserved_originals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            es_dir, en_dir = root / "es", root / "en"
            es_dir.mkdir()
            en_dir.mkdir()
            es = make_archive(es_dir, {"Items": [(1, {"name": "Español"})]})
            en = make_archive(en_dir, {"Items": [(1, {"name": "English"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                first = import_files(store, "sample", {"es": es, "en": en}, {"es": "/es", "en": "/en"}, root)
                originals = {row["locale"]: Path(row["archive_path"]) for row in store.capture_sources(first)}
                expected = {locale: store.get(locale, "Items", "1", first)["body"] for locale in ("es", "en")}
                self.assertNotEqual(expected["es"], expected["en"])
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                rebuilt = import_files(store, "sample", originals, {"es": "/es", "en": "/en"}, root)
                self.assertEqual(
                    {locale: store.get(locale, "Items", "1", rebuilt)["body"] for locale in ("es", "en")},
                    expected,
                )

    def test_accepts_discovered_empty_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = make_archive(Path(tmp), {"Items": [(1, {"name": "A"})], "EmptyFutureType": []})
            info = inspect_archive(archive)
            self.assertEqual(info.table_counts["EmptyFutureType"], 0)
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                run = store.start_run("empty-table")
                for locale in ("es", "en"):
                    store.stage_rows(run, locale, rows_from_archive(archive))
                capture = store.publish(
                    run, "empty-table",
                    {locale: (archive, info, f"/{locale}") for locale in ("es", "en")},
                    {"es", "en"},
                )
                self.assertEqual(store.capture_sources(capture)[0]["table_counts"]["EmptyFutureType"], 0)

    def test_new_language_is_published_and_history_keeps_old_language_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            locale_files = {}
            for locale, name in (("es", "Español"), ("en", "English"), ("fr", "Français")):
                directory = root / locale
                directory.mkdir()
                locale_files[locale] = make_archive(directory, {"Items": [(1, {"name": name})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                first = import_files(store, "same-version", {locale: locale_files[locale] for locale in ("es", "en")},
                                     {locale: f"/{locale}" for locale in ("es", "en")}, root / "data")
                second = import_files(store, "same-version", locale_files,
                                      {locale: f"/{locale}" for locale in locale_files}, root / "data")
                self.assertEqual({row["locale"] for row in store.capture_sources(first)}, {"es", "en"})
                self.assertEqual({row["locale"] for row in store.capture_sources(second)}, {"es", "en", "fr"})
                self.assertEqual(store.get("fr", "Items", "1", second)["body"]["name"], "Français")
                self.assertIsNone(store.get("fr", "Items", "1", first))
                self.assertEqual([(event["locale"], event["kind"]) for event in store.changes(second)], [("fr", "added")])
                self.assertEqual(store.snapshots()[0]["locales"], ["en", "es", "fr"])
                third = import_files(store, "same-version", {locale: locale_files[locale] for locale in ("es", "en")},
                                     {locale: f"/{locale}" for locale in ("es", "en")}, root / "data")
                self.assertEqual([(event["locale"], event["kind"]) for event in store.changes(third)], [("fr", "removed")])
                fourth = import_files(store, "same-version", locale_files,
                                      {locale: f"/{locale}" for locale in locale_files}, root / "data")
                self.assertEqual([(event["locale"], event["kind"]) for event in store.changes(fourth)], [("fr", "reappeared")])
                self.assertEqual(store.get("fr", "Items", "1", fourth)["body"],
                                 store.get("fr", "Items", "1", second)["body"])


if __name__ == "__main__":
    unittest.main()
