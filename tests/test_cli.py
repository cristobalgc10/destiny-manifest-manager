import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from manifest_manager.cli import _parser, _files_from_args, main
from test_manifest import make_archive


class CliTests(unittest.TestCase):
    def test_arbitrary_locales_are_accepted_for_queries_and_local_import(self):
        parser = _parser()
        self.assertEqual(parser.parse_args(["get", "fr", "Items", "1"]).locale, "fr")
        self.assertEqual(parser.parse_args(["changes", "1", "--locale", "pt-br"]).locale, "pt-br")
        args = parser.parse_args(["import-local", "--version", "v1", "--file", "fr=/tmp/fr.content", "--file", "ja=/tmp/ja.content"])
        self.assertEqual(_files_from_args(args.files), {"fr": Path("/tmp/fr.content"), "ja": Path("/tmp/ja.content")})
        with self.assertRaises(ValueError):
            _files_from_args(["fr=/tmp/a", "fr=/tmp/b"])

    def test_inspect_reports_discovered_table_counts_without_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = make_archive(Path(tmp), {"NewDefinition": [(1, {"new": True})]})
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["inspect", str(archive)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.getvalue())["table_counts"], {"NewDefinition": 1})


if __name__ == "__main__":
    unittest.main()
