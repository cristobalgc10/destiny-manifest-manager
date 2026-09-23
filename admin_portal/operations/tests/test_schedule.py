from datetime import datetime, timezone
from unittest import TestCase

from admin_portal.operations.scheduling import ScheduleSpec, missed_once, next_occurrence


UTC = timezone.utc


class ScheduleCalculationTests(TestCase):
    def test_default_hourly_minute_is_17_utc(self):
        schedule = ScheduleSpec()
        self.assertEqual(
            next_occurrence(schedule, datetime(2026, 9, 23, 10, 20, tzinfo=UTC)),
            datetime(2026, 9, 23, 11, 17, tzinfo=UTC),
        )

    def test_daily_multiple_times_use_selected_zone(self):
        schedule = ScheduleSpec(mode="daily", timezone="Europe/Madrid", times=("09:00", "21:00"))
        self.assertEqual(
            next_occurrence(schedule, datetime(2026, 1, 10, 8, 30, tzinfo=UTC)),
            datetime(2026, 1, 10, 20, 0, tzinfo=UTC),
        )

    def test_weekly_uses_selected_weekday(self):
        schedule = ScheduleSpec(mode="weekly", timezone="UTC", times=("10:00",), weekdays=(0,))
        self.assertEqual(
            next_occurrence(schedule, datetime(2026, 9, 23, 12, tzinfo=UTC)),
            datetime(2026, 9, 28, 10, tzinfo=UTC),
        )

    def test_spring_nonexistent_local_time_is_skipped(self):
        schedule = ScheduleSpec(mode="daily", timezone="Europe/Madrid", times=("02:30",))
        self.assertEqual(
            next_occurrence(schedule, datetime(2026, 3, 29, 0, 0, tzinfo=UTC)),
            datetime(2026, 3, 30, 0, 30, tzinfo=UTC),
        )

    def test_autumn_repeated_local_time_occurs_once(self):
        schedule = ScheduleSpec(mode="daily", timezone="Europe/Madrid", times=("02:30",))
        self.assertEqual(
            next_occurrence(schedule, datetime(2026, 10, 25, 0, 0, tzinfo=UTC)),
            datetime(2026, 10, 25, 0, 30, tzinfo=UTC),
        )
        self.assertEqual(
            next_occurrence(schedule, datetime(2026, 10, 25, 0, 31, tzinfo=UTC)),
            datetime(2026, 10, 26, 1, 30, tzinfo=UTC),
        )

    def test_missed_windows_catch_up_once_and_paused_does_not(self):
        schedule = ScheduleSpec()
        last = datetime(2026, 9, 23, 8, 20, tzinfo=UTC)
        now = datetime(2026, 9, 23, 12, 30, tzinfo=UTC)
        self.assertTrue(missed_once(schedule, last, now))
        self.assertFalse(missed_once(ScheduleSpec(enabled=False), last, now))
        self.assertFalse(missed_once(schedule, datetime(2026, 9, 23, 12, 20, tzinfo=UTC), now))

    def test_invalid_zone_and_interval_are_rejected(self):
        with self.assertRaises(ValueError):
            next_occurrence(ScheduleSpec(timezone="Nowhere/Invalid"), datetime.now(UTC))
        with self.assertRaises(ValueError):
            next_occurrence(ScheduleSpec(interval_hours=0), datetime.now(UTC))
