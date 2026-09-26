import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from scripts.probe_daily_live import reset_day, run_day


class DailyProbeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.output = Path(temporary.name)
        self.clock = datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc)
        self.delays = []

    def now(self):
        return self.clock

    def sleep(self, seconds):
        self.delays.append(seconds)
        self.clock += timedelta(seconds=seconds)

    def entry(self):
        return json.loads((self.output / "daily" / "2026-09-25.json").read_text(encoding="utf-8"))

    def test_one_daily_entry_groups_both_sources(self):
        def capture(source, output, save_observation):
            return {"source": source, "requested_at": self.now().isoformat(), "received_at": self.now().isoformat(),
                    "outcome": "succeeded", "sha256": source, "error": "", "retry_after_seconds": None}

        run_day(date(2026, 9, 25), self.output, capture, self.now, self.sleep)

        self.assertEqual(["2026-09-25.json"], [p.name for p in (self.output / "daily").iterdir()])
        self.assertEqual({"milestones", "vendors"}, set(self.entry()["sources"]))
        self.assertEqual(1, self.entry()["sources"]["vendors"]["attempts"])

    def test_failed_source_retries_without_repeating_successful_source(self):
        calls = []

        def capture(source, output, save_observation):
            calls.append(source)
            success = source == "vendors" or calls.count("milestones") == 2
            return {"source": source, "requested_at": self.now().isoformat(), "received_at": self.now().isoformat(),
                    "outcome": "succeeded" if success else "failed", "sha256": source if success else None,
                    "error": "HTTP 503" if not success else "", "retry_after_seconds": None}

        run_day(date(2026, 9, 25), self.output, capture, self.now, self.sleep)

        self.assertEqual(["milestones", "vendors", "milestones"], calls)
        self.assertEqual([60], self.delays)
        self.assertEqual(2, self.entry()["sources"]["milestones"]["attempts"])
        self.assertEqual(1, self.entry()["sources"]["vendors"]["attempts"])

    def test_restart_resumes_daily_entry_without_refetching_success(self):
        calls = []

        def interrupted(source, output, save_observation):
            if source == "vendors":
                raise KeyboardInterrupt
            return {"source": source, "requested_at": self.now().isoformat(), "received_at": self.now().isoformat(),
                    "outcome": "succeeded", "sha256": "first", "error": "", "retry_after_seconds": None}

        with self.assertRaises(KeyboardInterrupt):
            run_day(date(2026, 9, 25), self.output, interrupted, self.now, self.sleep)

        def resumed(source, output, save_observation):
            calls.append(source)
            return {"source": source, "requested_at": self.now().isoformat(), "received_at": self.now().isoformat(),
                    "outcome": "succeeded", "sha256": "second", "error": "", "retry_after_seconds": None}

        run_day(date(2026, 9, 25), self.output, resumed, self.now, self.sleep)
        self.assertEqual(["vendors"], calls)
        self.assertEqual("first", self.entry()["sources"]["milestones"]["sha256"])

    def test_retry_after_extends_dynamic_delay(self):
        attempts = 0

        def capture(source, output, save_observation):
            nonlocal attempts
            if source == "milestones":
                attempts += 1
            success = source == "vendors" or attempts == 2
            return {"source": source, "requested_at": self.now().isoformat(), "received_at": self.now().isoformat(),
                    "outcome": "succeeded" if success else "failed", "sha256": source if success else None,
                    "error": "HTTP 429" if not success else "", "retry_after_seconds": 300 if not success else None}

        run_day(date(2026, 9, 25), self.output, capture, self.now, self.sleep)
        self.assertEqual([300], self.delays)

    def test_previous_cycle_stops_before_next_reset(self):
        self.clock = datetime(2026, 9, 26, 17, tzinfo=timezone.utc)

        def capture(source, output, save_observation):
            self.fail("Previous cycle must not fetch after next reset")

        run_day(date(2026, 9, 25), self.output, capture, self.now, self.sleep)
        self.assertEqual([], list((self.output / "daily").glob("*.json")))

    def test_boot_before_reset_recovers_previous_cycle(self):
        self.assertEqual(date(2026, 9, 24), reset_day(datetime(2026, 9, 25, 16, tzinfo=timezone.utc)))
        self.assertEqual(date(2026, 9, 25), reset_day(datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc)))

    def test_restart_preserves_retry_after_deadline(self):
        def interrupted(source, output, save_observation):
            if source == "vendors":
                raise KeyboardInterrupt
            return {"source": source, "requested_at": self.now().isoformat(), "received_at": self.now().isoformat(),
                    "outcome": "failed", "sha256": None, "error": "HTTP 429", "retry_after_seconds": 300}

        with self.assertRaises(KeyboardInterrupt):
            run_day(date(2026, 9, 25), self.output, interrupted, self.now, self.sleep)

        calls = []

        def resumed(source, output, save_observation):
            calls.append((source, self.now()))
            return {"source": source, "requested_at": self.now().isoformat(), "received_at": self.now().isoformat(),
                    "outcome": "succeeded", "sha256": source, "error": "", "retry_after_seconds": None}

        run_day(date(2026, 9, 25), self.output, resumed, self.now, self.sleep)
        self.assertEqual([300], self.delays)
        self.assertEqual(datetime(2026, 9, 25, 17, 6, tzinfo=timezone.utc), calls[-1][1])

    def test_restart_during_reset_minute_waits_until_1701(self):
        self.clock = datetime(2026, 9, 25, 17, 0, 30, tzinfo=timezone.utc)
        self.assertEqual(date(2026, 9, 25), reset_day(self.clock))
        calls = []

        def capture(source, output, save_observation):
            calls.append(self.now())
            return {"source": source, "requested_at": self.now().isoformat(), "received_at": self.now().isoformat(),
                    "outcome": "succeeded", "sha256": source, "error": "", "retry_after_seconds": None}

        run_day(date(2026, 9, 25), self.output, capture, self.now, self.sleep)
        self.assertEqual([30], self.delays)
        self.assertEqual(datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc), calls[0])

    def test_response_crossing_next_reset_is_not_published_for_previous_day(self):
        self.clock = datetime(2026, 9, 26, 16, 59, 59, tzinfo=timezone.utc)

        def capture(source, output, save_observation):
            requested = self.now().isoformat()
            self.clock += timedelta(seconds=21)
            return {"source": source, "requested_at": requested, "received_at": self.now().isoformat(),
                    "outcome": "succeeded", "sha256": "new-cycle", "error": "", "retry_after_seconds": None}

        run_day(date(2026, 9, 25), self.output, capture, self.now, self.sleep)
        self.assertEqual("failed", self.entry()["sources"]["milestones"]["outcome"])
        self.assertIsNone(self.entry()["sources"]["milestones"]["sha256"])


if __name__ == "__main__":
    unittest.main()
