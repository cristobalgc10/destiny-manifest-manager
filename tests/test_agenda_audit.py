import csv
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from scripts import audit_agenda as audit


class AgendaAuditTests(unittest.TestCase):
    def test_archived_days(self):
        path = Path(__file__).parent / "fixtures" / "agenda_2026.csv"
        with path.open(encoding="utf-8") as source:
            rows = list(csv.DictReader(source))
        days = {date.fromisoformat(r["day"]) for r in rows}
        self.assertEqual(len(rows), 87)
        self.assertEqual(days, {audit.START + timedelta(days=i) for i in range(88)} - {date(2026, 10, 25)})
        for r in rows:
            day = date.fromisoformat(r["day"])
            weekly, daily = int(r["weekly_or_iron"]), int(r["daily_or_trials"])
            with self.subTest(day=day):
                expected = audit.expected(day)
                self.assertEqual([int(r["raid1"]), int(r["raid2"])], expected["raids"])
                self.assertEqual([int(r["dungeon1"]), int(r["dungeon2"])], expected["dungeons"])
                self.assertEqual([weekly], expected["weekly"] + expected["iron"])
                self.assertEqual(daily == audit.TRIALS, expected["trials"])
                self.assertIn(daily, audit.DAILY | {audit.TRIALS})
                self.assertEqual(int(r["xur"]), expected["xur"])
        self.assertEqual(sum(r["exotic"] != "0" for r in rows), 67)

    def test_tuesday_prediction_and_inaccessible_variants(self):
        activities = [
            {"activityHash": h, "challenges": [1], "canLead": False, "canJoin": False}
            for h in (1042180643, 1374392663, 3257594522, 1077850348, 4293676253, 2727361621, 1044919065)
        ]
        activities.extend([{"activityHash": 2679233434}, {"activityHash": 2459426953},
                           {"activityHash": 935938264, "isFocusedActivity": True}])
        types = {a["activityHash"]: 1 for a in activities}
        types[935938264] = 1227821118
        row = audit.signals(activities, types)
        self.assertIn("xur", audit.issues(audit.TARGET, row))
        row["xur"] = False
        self.assertEqual(audit.issues(audit.TARGET, row), [])
        self.assertEqual(row["exotic"], [935938264])
        row["raids"].pop()
        self.assertIn("raids", audit.issues(audit.TARGET, row))
        self.assertIn("profile", audit.issues(audit.TARGET, {}))

    def test_truncated_vendors_are_not_absence(self):
        with patch.object(audit, "original", return_value={"vendors": {"data": {"123": {}}}}):
            with self.assertRaises(ValueError):
                audit.inventory(None)

    def test_unknown_pvp_is_flagged(self):
        self.assertEqual(audit.signals([{"activityHash": 99}], {99: 4088006058})["unknown"], [99])

    def test_inventory_order_and_prior_visits_only(self):
        visits = {
            1: [(10, 0), (11, 0), (20, 1)],
            2: [(10, 0), (21, 1), (12, 0)],
            3: [(10, 0), (12, 0), (11, 0), (22, 1)],
        }
        dated = {date(2026, 10, week * 7): items for week, items in visits.items()}
        self.assertEqual([items for _, items in audit.featured(dated)], [[], [21, 12], [22, 11]])
