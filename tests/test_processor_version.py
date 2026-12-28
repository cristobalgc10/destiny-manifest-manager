"""Acceptance tests for recording the processor version of each capture (#6, ADR-0021)."""

import json
import os
import tempfile
import unittest
from importlib.metadata import version as package_version
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from manifest_manager.cli import main
from manifest_manager.runner import import_files
from manifest_manager.store import Store
from test_manifest import make_archive

PACKAGE = package_version("destiny-manifest-manager")
TABLES = "capture, import_run, stage_row, revision, presence, change_event, catalog_pointer, import_phase"


class ProcessorVersionValueTests(unittest.TestCase):
    def test_defaults_to_installed_package_version(self):
        from manifest_manager.version import processor_version

        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PROCESSOR_REVISION", None)
            self.assertEqual(processor_version(), PACKAGE)

    def test_appends_build_revision_when_given(self):
        from manifest_manager.version import processor_version

        with patch.dict(os.environ, {"PROCESSOR_REVISION": " 4c8de85 "}):
            self.assertEqual(processor_version(), f"{PACKAGE}+4c8de85")

    def test_blank_revision_is_ignored(self):
        from manifest_manager.version import processor_version

        with patch.dict(os.environ, {"PROCESSOR_REVISION": "  "}):
            self.assertEqual(processor_version(), PACKAGE)


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "set TEST_DATABASE_URL for PostgreSQL integration")
class ProcessorVersionStoreTests(unittest.TestCase):
    def _fresh(self, store: Store) -> None:
        store.initialize()
        store.connection.execute(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE")
        store.connection.commit()

    def test_import_records_processor_version_on_run_and_capture(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict(os.environ, {"MIN_FREE_GB": "0", "PROCESSOR_REVISION": "abc1234"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                self._fresh(store)
                capture = import_files(store, "v1", {"es": archive}, {"es": "/es"}, root / "data")
                expected = f"{PACKAGE}+abc1234"
                row = store.connection.execute(
                    "SELECT processor_version FROM capture WHERE id=%s", (capture,)
                ).fetchone()
                self.assertEqual(row["processor_version"], expected)
                self.assertEqual(store.latest_runs(1)[0]["processor_version"], expected)
                self.assertEqual(store.snapshots()[0]["processor_version"], expected)

    def test_failed_runs_keep_processor_version(self):
        with patch.dict(os.environ, {"PROCESSOR_REVISION": "deadbee"}):
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                self._fresh(store)
                run = store.start_run("broken")
                store.fail_run(run, "boom")
                store.record_failure("unreachable", "no metadata")
                runs = store.latest_runs(2)
                self.assertEqual({r["status"] for r in runs}, {"failed"})
                self.assertEqual({r["processor_version"] for r in runs}, {f"{PACKAGE}+deadbee"})

    def test_legacy_database_gains_nullable_column_and_keeps_history_unknown(self):
        with Store(os.environ["TEST_DATABASE_URL"]) as store:
            self._fresh(store)
            store.connection.execute("ALTER TABLE capture DROP COLUMN IF EXISTS processor_version")
            store.connection.execute("ALTER TABLE import_run DROP COLUMN IF EXISTS processor_version")
            legacy = store.connection.execute(
                "INSERT INTO capture (version, detected_at) VALUES ('old', now()) RETURNING id"
            ).fetchone()["id"]
            store.connection.execute(
                "INSERT INTO import_run (id, version, status) VALUES (gen_random_uuid(), 'old', 'published')"
            )
            store.connection.commit()
            store.initialize()
            capture = store.connection.execute(
                "SELECT processor_version FROM capture WHERE id=%s", (legacy,)
            ).fetchone()
            self.assertIsNone(capture["processor_version"])
            self.assertIsNone(store.latest_runs(1)[0]["processor_version"])
            store.connection.commit()

    def test_initialize_on_current_schema_does_not_wait_for_table_locks(self):
        """`status` runs initialize(); it must not queue behind an open publication."""
        import psycopg

        with Store(os.environ["TEST_DATABASE_URL"]) as store:
            self._fresh(store)
            with psycopg.connect(os.environ["TEST_DATABASE_URL"]) as publisher:
                publisher.execute("LOCK TABLE capture, import_run, revision IN ROW EXCLUSIVE MODE")
                store.connection.execute("SET lock_timeout = '500ms'")
                store.connection.commit()
                store.initialize()
                publisher.rollback()

    def test_publication_for_unknown_run_fails_without_publishing(self):
        import uuid

        from manifest_manager.archive import inspect_archive

        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                self._fresh(store)
                current = import_files(store, "v1", {"es": archive}, {"es": "/es"}, root / "data")
                info = inspect_archive(archive)
                with self.assertRaisesRegex(ValueError, "Unknown import run"):
                    store.publish(uuid.uuid4(), "v2", {"es": (archive, info, "/es")}, {"es"},
                                  reused_locales={"es"})
                store.connection.rollback()
                self.assertEqual(store.current_capture_id(), current)
                self.assertEqual(len(store.snapshots()), 1)

    def test_status_and_snapshots_cli_show_processor_version(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch.dict(os.environ, {"MIN_FREE_GB": "0", "PROCESSOR_REVISION": "cafe123",
                                     "DATABASE_URL": os.environ["TEST_DATABASE_URL"]}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                self._fresh(store)
                import_files(store, "v1", {"es": archive}, {"es": "/es"}, root / "data")
            expected = f"{PACKAGE}+cafe123"
            output = StringIO()
            with patch("sys.stdout", output):
                self.assertEqual(main(["--data-dir", str(root / "data"), "status"]), 0)
            status = json.loads(output.getvalue())
            self.assertEqual(status["current_processor_version"], expected)
            self.assertEqual(status["recent_runs"][0]["processor_version"], expected)
            output = StringIO()
            with patch("sys.stdout", output):
                self.assertEqual(main(["snapshots"]), 0)
            self.assertEqual(json.loads(output.getvalue())[0]["processor_version"], expected)


if __name__ == "__main__":
    unittest.main()
