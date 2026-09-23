import os
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from manifest_manager.runner import import_files, poll_once
from manifest_manager.metrics import PhaseMetric
from manifest_manager.source import ManifestMetadata, keep_original
from datetime import datetime, timezone
from test_manifest import make_archive


class RecordingStore:
    def __init__(self):
        self.published = None
        self.failed = False
        self.snapshots_value = []
        self.latest_paths = {}

    def phase_metric(self, run_id, locale, phase):
        return PhaseMetric(str(run_id), locale, phase)

    def current_capture_id(self):
        return None

    def start_run(self, version):
        return "run-1"

    def stage_rows(self, run_id, locale, rows):
        return len(list(rows))

    def publish(self, run_id, version, sources, expected_locales, detected_at, reused_locales=None):
        assert set(sources) == expected_locales
        self.published = sources
        return 7

    def fail_run(self, run_id, error):
        self.failed = True

    def snapshots(self):
        return self.snapshots_value

    def latest_sources(self):
        return self.latest_paths

    def current_sources(self):
        return {}

    def current_locales_with_presence(self):
        return set()

    def record_failure(self, version, error):
        self.failed = True


class RunnerTests(unittest.TestCase):
    def test_import_opens_each_sqlite_once(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            from manifest_manager.archive import _open_sqlite
            with patch("manifest_manager.archive._open_sqlite", wraps=_open_sqlite) as opened:
                import_files(RecordingStore(), "v1", {"es": archive}, {"es": "/es"}, root / "data")
            self.assertEqual(opened.call_count, 1)

    def test_import_reports_copy_and_publication_phases(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "A"})]})
            output = StringIO()
            with redirect_stderr(output):
                import_files(RecordingStore(), "v1", {"es": archive}, {"es": "/es"}, root / "data")
            events = [json.loads(line) for line in output.getvalue().splitlines()]
            self.assertIn(("es", "copy"), [(event["locale"], event["phase"]) for event in events])
            self.assertIn((None, "publish"), [(event["locale"], event["phase"]) for event in events])
            self.assertTrue(all(event["run_id"] == "run-1" for event in events))

    def test_every_language_keeps_an_independent_original(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "Same"})]})
            store = RecordingStore()
            files = {locale: archive for locale in ("es", "en", "fr")}
            paths = {locale: f"/{locale}" for locale in files}
            capture = import_files(store, "v1", files, paths, root / "data")
            self.assertEqual(capture, 7)
            self.assertEqual(set(store.published), set(files))
            self.assertEqual(len({source[0] for source in store.published.values()}), 3)
            for source in store.published.values():
                self.assertEqual(source[0].read_bytes(), archive.read_bytes())

    def test_bad_new_language_never_publishes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            good = make_archive(root, {"Items": [(1, {"name": "A"})]})
            bad = root / "bad.content"
            bad.write_bytes(b"broken")
            store = RecordingStore()
            with self.assertRaises(ValueError):
                import_files(store, "v1", {"es": good, "en": good, "fr": bad},
                             {"es": "/es", "en": "/en", "fr": "/fr"}, root / "data")
            self.assertIsNone(store.published)
            self.assertTrue(store.failed)

    def test_same_version_with_new_language_triggers_full_capture(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "Same"})]})
            store = RecordingStore()
            store.snapshots_value = [{"version": "v1"}]
            store.latest_paths = {"es": "/es", "en": "/en"}
            metadata = ManifestMetadata("v1", {"es": "/es", "en": "/en", "fr": "/fr"}, datetime.now(timezone.utc))
            with patch("manifest_manager.runner.fetch_metadata", return_value=metadata), \
                 patch("manifest_manager.runner.download_original", side_effect=lambda path, directory, reserve: keep_original(archive, directory, reserve)):
                self.assertEqual(poll_once(store, root / "data", "key"), 7)
            self.assertEqual(set(store.published), {"es", "en", "fr"})


if __name__ == "__main__":
    unittest.main()
