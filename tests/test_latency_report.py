import json
import os
import re
import unittest
from datetime import timedelta
from pathlib import Path

from scripts.latency_report import report


class LatencyReportTests(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "gunicorn only runs on Unix")
    def test_portal_log_has_times_but_nothing_about_the_visitor(self):
        """Render the log of compose.yaml with gunicorn itself, and check that the report understands it."""
        from gunicorn.config import Config
        from gunicorn.util import load_class

        compose = (Path(__file__).parents[1] / "compose.yaml").read_text(encoding="utf-8")
        command = json.loads(re.search(r'command: (\["admin_portal\.wsgi.*?\])', compose, re.DOTALL)[1])
        self.assertEqual(command[command.index("--access-logfile") + 1], "-")
        response = type("Response", (), {"status": "200 OK", "sent": 512, "headers": []})()
        logger = load_class(command[command.index("--logger-class") + 1])(Config())

        def line(path):
            environ = {"REQUEST_METHOD": "GET", "RAW_URI": f"{path}?q=private", "SERVER_PROTOCOL": "HTTP/1.1",
                       "PATH_INFO": path, "QUERY_STRING": "q=private", "REMOTE_ADDR": "203.0.113.9",
                       "HTTP_X_FORWARDED_FOR": "203.0.113.9", "HTTP_USER_AGENT": "Private/1.0",
                       "HTTP_REFERER": "https://private/"}
            atoms = logger.atoms(response, type("Request", (), {"headers": []})(), environ, timedelta(milliseconds=1234))
            return command[command.index("--access-logformat") + 1] % logger.atoms_wrapper_class(atoms)

        self.assertRegex(line("/api/public/items/77/"), r"^\[[^]]+\] GET /api/public/items/77/ 200 512 1234000$")
        self.assertIn("| `/api/public/items/<n>/` | 1 | 1234 | 1234 | 1234 | 0.00% |",
                      report([line("/api/public/items/77/") + "\n"]))
        # The path arrives decoded. A visitor must not be able to write lines of the log.
        self.assertRegex(line("/x\n[1] GET /ñ".encode().decode("latin-1")),
                         r"\A\[[^]]+\] GET /x%0A%5B1%5D%20GET%20/%C3%B1 200 512 1234000\Z")

    def test_groups_routes_and_the_first_minute_of_each_hour(self):
        def line(end, path, seconds, status=200):
            return f"[28/Dec/2026:18:{end} +0100] GET {path} {status} 10 {round(seconds * 1e6)}"

        text = report([line("00:30", "/api/public/items/2/", 1),
                       line("01:02", "/api/public/items/1/", 6),  # it began in the first minute
                       *(line(f"{minute:02}:30", "/api/public/home/", .1) for minute in range(1, 20)),
                       line("20:30", "/api/public/vendors/7/history/", 3, 503), line("21:28", "/admin/login/", 9),
                       "[2026-12-28 18:00:46 +0100] [7] [CRITICAL] WORKER TIMEOUT (pid:9)", "noise"])
        rows = {cells[1].strip(): [cell.strip() for cell in cells[2:-1]]
                for cells in (row.split("|") for row in text.splitlines() if row.startswith("|"))}
        self.assertEqual(rows["all"], ["22", "100", "3000", "6000", "4.55%"])
        self.assertEqual(rows["first minute of each hour"], ["2", "1000", "6000", "6000", "50.00%"])
        self.assertEqual(rows["rest of the hour"], ["20", "100", "100", "3000", "0.00%"])
        self.assertEqual(rows["`/api/public/items/<n>/`"], ["2", "1000", "6000", "6000", "50.00%"])
        self.assertIn("`/api/public/vendors/<n>/history/`", rows)
        self.assertNotIn("/admin", text)
        self.assertIn("5xx answers: 1. Workers killed by timeout: 1. Workers busy 0.8% of the time.", text)

    def test_empty_log(self):
        self.assertEqual(report([]), "No public requests in the log.")


if __name__ == "__main__":
    unittest.main()
