import os
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr
from io import StringIO
from unittest.mock import patch
from pathlib import Path

from manifest_manager.archive import ArchiveInfo, inspect_archive, rows_from_archive
from manifest_manager.runner import import_files
from manifest_manager.cli import main
from manifest_manager.store import Store
from test_manifest import make_archive


@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "set TEST_DATABASE_URL for PostgreSQL integration")
class StoreTests(unittest.TestCase):
    def test_import_does_not_require_a_second_connection_for_progress(self):
        import psycopg

        real_connect = psycopg.connect
        calls = 0

        def one_connection(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls > 1:
                raise OSError("connection limit")
            return real_connect(*args, **kwargs)

        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            with patch("psycopg.connect", side_effect=one_connection):
                with Store(os.environ["TEST_DATABASE_URL"]) as store:
                    store.initialize()
                    store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer, import_phase RESTART IDENTITY CASCADE")
                    store.connection.commit()
                    capture = import_files(store, "v1", {"es": archive}, {"es": "/es"}, root / "data")
                    self.assertEqual(store.current_capture_id(), capture)
                    self.assertEqual(store.latest_runs(1)[0]["status"], "published")

    def test_progress_cli_does_not_run_ddl_during_publication(self):
        with Store(os.environ["TEST_DATABASE_URL"]) as store:
            store.initialize()
            store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer, import_phase RESTART IDENTITY CASCADE")
            store.connection.commit()
            run = store.start_run("progress")
            with patch.dict(os.environ, {"DATABASE_URL": os.environ["TEST_DATABASE_URL"]}), \
                 patch("manifest_manager.cli.Store.initialize", side_effect=AssertionError("read-only progress ran DDL")):
                output = StringIO()
                with patch("sys.stdout", output):
                    self.assertEqual(main(["progress", str(run)]), 0)
                self.assertEqual(json.loads(output.getvalue())["run"]["status"], "running")

    def test_progress_reads_legacy_database_without_phase_table(self):
        with Store(os.environ["TEST_DATABASE_URL"]) as store:
            store.initialize()
            store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer, import_phase RESTART IDENTITY CASCADE")
            store.connection.commit()
            run = store.start_run("legacy")
            store.connection.execute("DROP TABLE import_phase")
            store.connection.commit()
            try:
                with patch.dict(os.environ, {"DATABASE_URL": os.environ["TEST_DATABASE_URL"]}), \
                     patch("manifest_manager.cli.Store.initialize", side_effect=AssertionError("progress ran DDL")):
                    output = StringIO()
                    with patch("sys.stdout", output):
                        self.assertEqual(main(["progress", str(run)]), 0)
                    result = json.loads(output.getvalue())
                    self.assertEqual(result["run"]["status"], "running")
                    self.assertEqual(result["phases"], [])
            finally:
                store.initialize()

    def test_phase_progress_survives_reconnect_and_interruption(self):
        with Store(os.environ["TEST_DATABASE_URL"]) as store:
            store.initialize()
            store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer, import_phase RESTART IDENTITY CASCADE")
            store.connection.commit()
            run = store.start_run("progress")
            phase_id = store.start_phase(run, "es", "download", "2026-09-23T12:00:00+00:00")
            self.assertEqual(store.run_progress(run)["phases"][0]["status"], "running")
        with Store(os.environ["TEST_DATABASE_URL"]) as store:
            store.initialize()
            self.assertEqual(store.run_progress(run)["phases"][0]["id"], phase_id)
            store.recover_interrupted()
            progress = store.run_progress(run)
            self.assertEqual(progress["run"]["status"], "interrupted")
            self.assertEqual(progress["phases"][0]["status"], "interrupted")

    def test_phase_is_visible_while_publication_transaction_is_open(self):
        with Store(os.environ["TEST_DATABASE_URL"]) as store:
            store.initialize()
            store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer, import_phase RESTART IDENTITY CASCADE")
            store.connection.commit()
            run = store.start_run("progress")
            with store.connection.transaction():
                with store.phase_metric(run, None, "compare"):
                    with Store(os.environ["TEST_DATABASE_URL"]) as reader:
                        reader.initialize()
                        self.assertEqual(reader.run_progress(run)["phases"][0]["status"], "running")
            self.assertEqual(store.run_progress(run)["phases"][0]["status"], "ok")

    def test_failed_phase_keeps_error_and_catalog_unpublished(self):
        with Store(os.environ["TEST_DATABASE_URL"]) as store:
            store.initialize()
            store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer, import_phase RESTART IDENTITY CASCADE")
            store.connection.commit()
            run = store.start_run("broken")
            with self.assertRaisesRegex(ValueError, "broken archive"):
                with store.phase_metric(run, "es", "inspect"):
                    raise ValueError("broken archive")
            store.fail_run(run, "broken archive")
            progress = store.run_progress(run)
            self.assertEqual(progress["run"]["status"], "failed")
            self.assertEqual(progress["phases"][0]["status"], "failed")
            self.assertEqual(progress["phases"][0]["error"], "broken archive")
            self.assertIsNone(store.current_capture_id())

    def test_import_records_locale_and_publication_phases(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer, import_phase RESTART IDENTITY CASCADE")
                store.connection.commit()
                import_files(store, "progress", {"es": archive}, {"es": "/es"}, root / "data")
                run = store.latest_runs(1)[0]
                progress = store.run_progress(run["id"])
                self.assertEqual(progress["run"]["status"], "published")
                phases = {(p["locale"], p["phase"]): p for p in progress["phases"]}
                for key in (("es", "keep_original"), ("es", "inspect"), ("es", "copy"), (None, "publish"), (None, "compare"), (None, "commit")):
                    self.assertEqual(phases[key]["status"], "ok")
                self.assertEqual(phases[("es", "copy")]["rows"], 1)
                self.assertGreaterEqual(phases[("es", "keep_original")]["bytes"], 1)

    def test_progress_write_error_after_commit_does_not_fail_publication(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer, import_phase RESTART IDENTITY CASCADE")
                store.connection.commit()
                real_finish = store.finish_phase

                def fail_commit_finish(phase_id, status, duration, rows, bytes_count, error):
                    phase = store.progress_connection.execute(
                        "SELECT phase FROM import_phase WHERE id=%s", (phase_id,),
                    ).fetchone()["phase"]
                    if phase == "commit":
                        raise OSError("progress unavailable")
                    return real_finish(phase_id, status, duration, rows, bytes_count, error)

                with patch.object(store, "finish_phase", side_effect=fail_commit_finish):
                    capture = import_files(store, "v1", {"es": archive}, {"es": "/es"}, root / "data")
                self.assertEqual(store.current_capture_id(), capture)
                self.assertEqual(store.latest_runs(1)[0]["status"], "published")

    def test_metric_write_failure_after_commit_keeps_run_published(self):
        class BrokenMetricStream(StringIO):
            def write(self, value):
                if '"phase":"commit"' in value:
                    raise BrokenPipeError("metric output closed")
                return super().write(value)

        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                with patch("manifest_manager.metrics.sys.stderr", BrokenMetricStream()):
                    capture = import_files(store, "v1", {"es": archive}, {"es": "/first"}, root / "data")
                self.assertEqual(store.current_capture_id(), capture)
                self.assertEqual(store.get("es", "Items", "1")["body"]["name"], "A")
                self.assertEqual(store.latest_runs(1)[0]["status"], "published")

    def test_low_disk_after_staging_preserves_pointer_and_reclaims_space(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            first_dir, second_dir = root / "first", root / "second"
            first_dir.mkdir()
            second_dir.mkdir()
            first_archive = make_archive(first_dir, {"Items": [(1, {"name": "A"})]})
            second_archive = make_archive(second_dir, {"Items": [(1, {"name": "B"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                first = import_files(store, "v1", {"es": first_archive}, {"es": "/first"}, root / "data")
                calls = 0

                def disk_check(*args):
                    nonlocal calls
                    calls += 1
                    if calls == 3:
                        raise OSError("simulated disk full")

                with patch("manifest_manager.runner.require_space", side_effect=disk_check):
                    with self.assertRaisesRegex(OSError, "simulated disk full"):
                        import_files(store, "v2", {"es": second_archive}, {"es": "/second"}, root / "data")
                self.assertEqual(calls, 3)
                self.assertEqual(store.current_capture_id(), first)
                self.assertEqual(store.get("es", "Items", "1")["body"]["name"], "A")
                self.assertEqual(store.connection.execute("SELECT count(*) AS n FROM stage_row").fetchone()["n"], 0)
                self.assertEqual(store.latest_runs(1)[0]["status"], "failed")

    def test_invalid_archive_after_staging_preserves_pointer(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            first_dir, second_dir = root / "first", root / "second"
            first_dir.mkdir()
            second_dir.mkdir()
            first_archive = make_archive(first_dir, {"Items": [(1, {"name": "A"})]})
            second_archive = make_archive(second_dir, {"Items": [(1, {"name": "B"})]})
            bad_archive = root / "bad.content"
            bad_archive.write_bytes(b"invalid zip")
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                first = import_files(store, "v1", {"es": first_archive}, {"es": "/first"}, root / "data")
                with self.assertRaises(ValueError):
                    import_files(store, "v2", {"es": second_archive, "fr": bad_archive},
                                 {"es": "/second", "fr": "/bad"}, root / "data")
                self.assertEqual(store.current_capture_id(), first)
                self.assertEqual(store.get("es", "Items", "1")["body"]["name"], "A")
                self.assertEqual(store.connection.execute("SELECT count(*) AS n FROM stage_row").fetchone()["n"], 0)
                self.assertEqual(store.latest_runs(1)[0]["status"], "failed")

    def test_failed_run_reclaims_staging_storage(self):
        with Store(os.environ["TEST_DATABASE_URL"]) as store:
            store.initialize()
            store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
            store.connection.commit()
            run = store.start_run("bulk")
            store.connection.execute(
                """INSERT INTO stage_row(run_id,locale,type,key,digest,body,columns)
                SELECT %s,'es','Items',g::text,'digest','{}'::jsonb,'{}'::jsonb
                FROM generate_series(1,20000) g""",
                (run,),
            )
            store.connection.commit()
            before = store.connection.execute("SELECT pg_total_relation_size('stage_row') AS bytes").fetchone()["bytes"]
            store.connection.commit()
            self.assertGreater(before, 1024 * 1024)
            store.fail_run(run, "injected")
            after = store.connection.execute("SELECT pg_total_relation_size('stage_row') AS bytes").fetchone()["bytes"]
            self.assertLess(after, 1024 * 1024)
            self.assertEqual(store.connection.execute("SELECT count(*) AS n FROM stage_row").fetchone()["n"], 0)

    def test_stage_cleanup_rolls_back_with_failed_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                first = import_files(store, "v1", {"es": archive}, {"es": "/one"}, root / "data")
                run = store.start_run("v2")
                store.stage_rows(run, "es", rows_from_archive(archive))
                store.connection.execute("""CREATE FUNCTION fail_capture_update_test() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN RAISE EXCEPTION 'injected'; END $$""")
                store.connection.execute("""CREATE TRIGGER fail_capture_update BEFORE UPDATE ON capture
                FOR EACH ROW EXECUTE FUNCTION fail_capture_update_test()""")
                store.connection.commit()
                with self.assertRaisesRegex(Exception, "injected"):
                    store.publish(run, "v2", {"es": (archive, inspect_archive(archive), "/two")}, {"es"})
                store.connection.rollback()
                self.assertEqual(store.current_capture_id(), first)
                self.assertEqual(store.connection.execute("SELECT count(*) AS n FROM stage_row").fetchone()["n"], 1)
                store.fail_run(run, "injected")
                self.assertEqual(store.connection.execute("SELECT count(*) AS n FROM stage_row").fetchone()["n"], 0)
                store.connection.execute("DROP TRIGGER fail_capture_update ON capture")
                store.connection.execute("DROP FUNCTION fail_capture_update_test()")
                store.connection.commit()

    def test_repackaged_archive_is_processed_without_false_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = make_archive(root, {"Items": [(1, {"name": "A"})]})
            repacked = root / "repacked.content"
            with zipfile.ZipFile(repacked, "w", zipfile.ZIP_STORED) as zf:
                zf.write(root / "world.sqlite", "world.sqlite")
            self.assertNotEqual(inspect_archive(original).sha256, inspect_archive(repacked).sha256)
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                import_files(store, "v1", {"es": original}, {"es": "/one"}, root / "data")
                with patch.object(store, "stage_rows", wraps=store.stage_rows) as staged:
                    output = StringIO()
                    with redirect_stderr(output):
                        second = import_files(store, "v2", {"es": repacked}, {"es": "/two"}, root / "data")
                self.assertEqual(staged.call_count, 1)
                self.assertEqual(store.changes(second), [])
                metrics = {row["phase"]: row for row in map(json.loads, output.getvalue().splitlines())}
                self.assertEqual(metrics["revision_insert"]["rows"], 0)
                self.assertEqual(metrics["compare"]["rows"], 0)

    def test_reuse_rejects_spoofed_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer RESTART IDENTITY CASCADE")
                store.connection.commit()
                first = import_files(store, "v1", {"es": archive}, {"es": "/one"}, root / "data")
                info = inspect_archive(archive)
                spoofed = ArchiveInfo(info.sha256, info.size_bytes, {"Items": 999}, info.schemas)
                run = store.start_run("v2")
                with self.assertRaisesRegex(ValueError, "Cannot reuse"):
                    store.publish(run, "v2", {"es": (archive, spoofed, "/two")}, {"es"}, reused_locales={"es"})
                self.assertEqual(store.current_capture_id(), first)

    def test_unchanged_original_reuses_only_current_locale_and_records_new_path(self):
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
                first = import_files(store, "v1", {"es": es, "en": en}, {"es": "/old-es", "en": "/old-en"}, root / "data")
                with patch.object(store, "stage_rows", wraps=store.stage_rows) as staged:
                    second = import_files(store, "v2", {"es": es, "en": en}, {"es": "/new-es", "en": "/new-en"}, root / "data")
                self.assertEqual(staged.call_count, 0)
                self.assertNotEqual(first, second)
                self.assertEqual(store.latest_sources(), {"es": "/new-es", "en": "/new-en"})
                self.assertEqual(store.changes(second), [])
                self.assertEqual(store.get("es", "Items", "1", second)["body"]["name"], "Español")
                self.assertEqual(store.get("en", "Items", "1", second)["body"]["name"], "English")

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

    def test_mentions_match_exact_hashes_and_odd_definitions_do_not_stop_a_publication(self):
        """The indexes evaluate these expressions while the capture is published, over whatever Bungie sends."""
        from manifest_manager.store import REWARD_ITEMS, VENDOR_ITEMS

        odd = [None, 7, True, "900", [], {}, [None, 3, "900", [[]]], [{"itemHash": None}], [{"itemHash": "900"}],
               [{"itemHash": "9" * 5000}], [{"itemHash": {"itemHash": "900"}}], [{"other": 900}]]
        tables = {
            "DestinyVendorDefinition": [{"itemList": [{"itemHash": 900}, {"itemHash": 4294967295}]}]
            + [{"itemList": value} for value in odd] + [{}],
            "DestinyActivityDefinition": [{"rewards": [{"rewardItems": [{"itemHash": 901}, {"itemHash": 900}]}]}]
            + [{"rewards": [{"rewardItems": value}]} for value in odd]
            + [{"rewards": value} for value in odd] + [{"description": "900", "itemHash": 900}],
            "DestinyMilestoneDefinition": [{"rewards": {"1": {"rewardEntries": {"2": {"rewardItems": [{"itemHash": 900}]}}}}}],
        }
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {name: list(enumerate(rows, 1)) for name, rows in tables.items()})
            with Store(os.environ["TEST_DATABASE_URL"]) as store:
                store.initialize()
                store.connection.execute("TRUNCATE capture, import_run, stage_row, revision, presence, change_event, catalog_pointer, import_phase RESTART IDENTITY CASCADE")
                store.connection.commit()
                import_files(store, "v1", {"es": archive, "en": archive}, {"es": "/es", "en": "/en"}, root / "data")

                def mentions(expression, item):
                    return store.connection.execute(
                        f"SELECT type, key FROM revision WHERE locale='es' AND type=ANY(%s) AND {expression} @> ARRAY[%s] "
                        "ORDER BY type, key",
                        ([name for name in tables if ("Vendor" in name) == (expression == VENDOR_ITEMS)], item)).fetchall()

                self.assertEqual(mentions(VENDOR_ITEMS, "900"), [{"type": "DestinyVendorDefinition", "key": "1"}])
                self.assertEqual(mentions(VENDOR_ITEMS, "4294967295"), [{"type": "DestinyVendorDefinition", "key": "1"}])
                self.assertEqual(mentions(VENDOR_ITEMS, "90"), [])
                self.assertEqual(mentions(REWARD_ITEMS, "900"), [{"type": "DestinyActivityDefinition", "key": "1"},
                                                                 {"type": "DestinyMilestoneDefinition", "key": "1"}])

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


class SchemaIndexTests(unittest.TestCase):
    def test_schema_declares_public_lookup_indexes_idempotently(self):
        from manifest_manager.store import SCHEMA_SQL
        self.assertIn("CREATE INDEX IF NOT EXISTS change_event_item_lookup ON change_event(locale, type, key, capture_id)", SCHEMA_SQL)
        self.assertIn("CREATE INDEX IF NOT EXISTS presence_revision_lookup ON presence(revision_id)", SCHEMA_SQL)
        self.assertIn("CREATE INDEX IF NOT EXISTS revision_vendor_items ON revision", SCHEMA_SQL)
        self.assertIn("CREATE INDEX IF NOT EXISTS revision_reward_items ON revision", SCHEMA_SQL)
