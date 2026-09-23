import hashlib
import tempfile
import unittest
from pathlib import Path

from manifest_manager.source import SourceError, keep_original, parse_metadata, source_url


class SourceTests(unittest.TestCase):
    def test_metadata_keeps_every_advertised_locale(self):
        metadata = parse_metadata({"ErrorCode": 1, "Response": {
            "version": "2026.09", "mobileWorldContentPaths": {
                "es": "/es.content", "en": "/en.content", "fr": "/fr.content",
                "pt-br": "/pt-br.content",
            }
        }})
        self.assertEqual(metadata.paths, {
            "es": "/es.content", "en": "/en.content", "fr": "/fr.content",
            "pt-br": "/pt-br.content",
        })

    def test_metadata_rejects_empty_or_invalid_language_map(self):
        with self.assertRaises(SourceError):
            parse_metadata({"ErrorCode": 1, "Response": {
                "version": "2026.09", "mobileWorldContentPaths": {}
            }})
        with self.assertRaises(SourceError):
            parse_metadata({"ErrorCode": 1, "Response": {
                "version": "2026.09", "mobileWorldContentPaths": {
                    "en": "/en.content", "fr": ""
                }
            }})
        with self.assertRaises(SourceError):
            parse_metadata({"ErrorCode": 1, "Response": {
                "version": "2026.09", "mobileWorldContentPaths": {
                    "en": "/en.content", "../fr": "/fr.content"
                }
            }})

    def test_source_url_rejects_external_host(self):
        self.assertEqual(source_url("/common/world.content"), "https://www.bungie.net/common/world.content")
        with self.assertRaises(SourceError):
            source_url("https://example.com/stolen")

    def test_original_is_content_addressed_and_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.content"
            source.write_bytes(b"original bytes")
            saved = keep_original(source, root / "archives", 0)
            self.assertEqual(saved.read_bytes(), b"original bytes")
            self.assertEqual(saved.stem, hashlib.sha256(b"original bytes").hexdigest())
            self.assertEqual(keep_original(source, root / "archives", 0), saved)


if __name__ == "__main__":
    unittest.main()
