from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from admin_portal.operations.live_preview import PreviewError, load_preview


class LivePreviewTests(TestCase):
    def test_verified_sample_preserves_observed_data_and_unknowns(self):
        preview = load_preview()
        self.assertTrue(preview["sample"])
        self.assertEqual(preview["manifest_capture_id"], 2)
        self.assertEqual(len(preview["activities"]), 12)
        self.assertEqual(len(preview["vendors"]), 1)
        self.assertEqual(len(preview["vendors"][0]["sale_items"]), 19)
        self.assertFalse(preview["vendors"][0]["location_known"])
        self.assertTrue(any(not row["date_known"] for row in preview["activities"]))
        self.assertFalse(any("guaranteed_reward" in row for row in preview["activities"]))
        self.assertGreaterEqual(len(preview["observations"]), 4)

    def test_changed_source_bytes_are_rejected(self):
        source = Path(__file__).resolve().parents[1] / "fixtures" / "live_preview"
        with TemporaryDirectory() as directory:
            target = Path(directory)
            for name in ("milestones.json", "vendors.json", "observations.json"):
                (target / name).write_bytes((source / name).read_bytes())
            (target / "vendors.json").write_bytes((target / "vendors.json").read_bytes() + b" ")
            with self.assertRaisesRegex(PreviewError, "SHA-256"):
                load_preview(target)
