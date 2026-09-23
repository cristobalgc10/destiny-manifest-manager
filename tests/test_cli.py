import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from manifest_manager.cli import main
from test_manifest import make_archive


class CliTests(unittest.TestCase):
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
