from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from admin_portal.operations.live_archive import read_original, write_original


class LiveArchiveTests(TestCase):
    def test_original_is_reusable_and_verified(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            body = b'{"Response":{"x":1},"ErrorCode":1}'
            digest = write_original(root, "milestones", "public", body)
            self.assertEqual(read_original(root, "milestones", "public", digest), body)
            self.assertEqual(write_original(root, "milestones", "public", body), digest)
            path = root / "milestones" / "public" / f"{digest}.json.gz"
            path.write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                read_original(root, "milestones", "public", digest)
