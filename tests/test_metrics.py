import json
import unittest
from contextlib import redirect_stderr
from io import StringIO

from manifest_manager.metrics import PhaseMetric


class MetricTests(unittest.TestCase):
    def test_phase_emits_safe_duration_and_counts(self):
        output = StringIO()
        with redirect_stderr(output):
            with PhaseMetric("run-1", "es", "copy", rows=3, bytes_count=12):
                pass
        event = json.loads(output.getvalue())
        self.assertEqual(
            (event["run_id"], event["locale"], event["phase"], event["rows"], event["bytes"]),
            ("run-1", "es", "copy", 3, 12),
        )
        self.assertGreaterEqual(event["duration_seconds"], 0)
        self.assertEqual(event["result"], "ok")

    def test_failed_phase_does_not_log_exception_content(self):
        output = StringIO()
        with redirect_stderr(output):
            with self.assertRaisesRegex(ValueError, "secret-token"):
                with PhaseMetric("run-1", None, "validate"):
                    raise ValueError("secret-token")
        event = json.loads(output.getvalue())
        self.assertEqual(event["result"], "failed")
        self.assertNotIn("secret-token", output.getvalue())
