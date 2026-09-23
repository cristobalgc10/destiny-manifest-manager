import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from manifest_manager.runner import import_pair
from test_manifest import make_archive


class RecordingStore:
    def __init__(self):
        self.published = None
        self.failed = False

    def current_capture_id(self):
        return None

    def start_run(self, version):
        return "run-1"

    def stage_rows(self, run_id, locale, rows):
        return len(list(rows))

    def publish(self, run_id, version, sources, detected_at):
        self.published = sources
        return 7

    def fail_run(self, run_id, error):
        self.failed = True


class RunnerTests(unittest.TestCase):
    def test_two_languages_keep_independent_original_paths(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            archive = make_archive(root, {"Items": [(1, {"name": "Same"})]})
            store = RecordingStore()
            capture = import_pair(store, "v1", {"es": archive, "en": archive},
                                  {"es": "/es", "en": "/en"}, root / "data")
            self.assertEqual(capture, 7)
            self.assertNotEqual(store.published["es"][0], store.published["en"][0])
            self.assertEqual(store.published["es"][0].read_bytes(), archive.read_bytes())
            self.assertEqual(store.published["en"][0].read_bytes(), archive.read_bytes())

    def test_bad_second_language_never_publishes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"MIN_FREE_GB": "0"}):
            root = Path(tmp)
            good = make_archive(root, {"Items": [(1, {"name": "A"})]})
            bad = root / "bad.content"
            bad.write_bytes(b"broken")
            store = RecordingStore()
            with self.assertRaises(ValueError):
                import_pair(store, "v1", {"es": good, "en": bad},
                            {"es": "/es", "en": "/en"}, root / "data")
            self.assertIsNone(store.published)
            self.assertTrue(store.failed)


if __name__ == "__main__":
    unittest.main()
