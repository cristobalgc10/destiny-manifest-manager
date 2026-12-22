import csv
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from admin_portal.operations import agenda

FIXTURES = Path(__file__).parent / "fixtures"
DAY = date(2026, 12, 22)
VENDORS = {str(n): True for n in range(agenda.MIN_VENDORS)}
RAID, DUNGEON, PVP, IRON_TYPE, TRIALS_TYPE = 2043403989, 608898761, 4088006058, 2371050408, 2112637710


def rows(name):
    with (FIXTURES / name).open(encoding="utf-8") as source:
        return {date.fromisoformat(row.pop("day")): row for row in csv.DictReader(source)}


def activity(key, objective=None, focused=False):
    challenges = [{"objective": {"objectiveHash": objective}}] if objective else []
    return {"activityHash": key, "challenges": challenges, "isFocusedActivity": focused}


def numbers(text):
    return [int(value) for value in text.split()]


def cycle(present=(), challenged=(), grandmaster=(), partition=708242452, xur=False, types=None):
    entries = [activity(h) for h in present] + [activity(h, 1) for h in challenged]
    entries += [activity(h, agenda.GRANDMASTER_OBJECTIVE) for h in grandmaster]
    entries.append(activity(77, focused=True))
    vendors = {**VENDORS, **({agenda.XUR: True} if xur else {})}
    return {
        "activities": {n: list(entries) for n in range(3)},
        "interactables": {n: [(agenda.PARTITION_LINK, 0)] for n in range(3)},
        "vendors": {n: dict(vendors) for n in range(3)},
        "types": {**{a["activityHash"]: 1 for a in entries}, **(types or {})},
        "targets": {(agenda.PARTITION_LINK, 0): partition},
    }


TUESDAY = dict(
    present=[2679233434, 3078484283, 2361093350, 998325554, 998325556, 201280774, 508116160, 1307933814,
             2098315978, 2098315979, 2098315981, 152188954, 152188956, 152188957],
    challenged=[1042180643, 1374392663, 300092127, 1077850348, *agenda.PERMANENT],
    grandmaster=[461602663], partition=1026439577,
)


class ArchivedDaysTests(unittest.TestCase):
    def test_every_archived_day_is_resolved_as_expected(self):
        signals, rotations = rows("agenda_2026.csv"), rows("agenda_rotations_2026.csv")
        self.assertEqual(len(signals), 87)
        self.assertEqual(set(rotations) - set(signals), {date(2026, 12, 21), DAY})
        for day, row in signals.items():
            rotation = rotations[day]
            partition = int(rotation.pop("partition"))
            grandmaster = numbers(rotation.pop("grandmaster"))
            present = [int(row["weekly_or_iron"]), int(row["daily_or_trials"])]
            if present[0] in agenda.BANNER:
                present.append(agenda.IRON)
            present += [h for text in rotation.values() for h in numbers(text)]
            with self.subTest(day=day):
                blocks = agenda.resolve(**cycle(
                    present, [int(row[k]) for k in ("raid1", "raid2", "dungeon1", "dungeon2")],
                    grandmaster, partition, row["xur"] == "1"))
                self.assertEqual({k for k, b in blocks.items() if b.state == "no_data" or b.review}, set())
                self.assertEqual(agenda.mismatches(day, blocks), [])
                self.assertEqual(blocks["raids"].hashes, tuple(sorted((int(row["raid1"]), int(row["raid2"])))))

    def test_rotations_match_the_two_days_checked_live(self):
        for day in (date(2026, 12, 21), DAY):
            row = rows("agenda_rotations_2026.csv")[day]
            expected = agenda.expected(day)
            for key, text in row.items():
                with self.subTest(day=day, key=key):
                    seen = {agenda.CANONICAL.get(h, h) for h in numbers(text)}
                    self.assertEqual(set(expected[key]), seen)

    def test_tuesday_22_december(self):
        blocks = agenda.resolve(**cycle(**TUESDAY))
        self.assertEqual(agenda.mismatches(DAY, blocks), [])
        self.assertEqual({k for k, b in blocks.items() if b.state == "absent"}, {"iron_banner", "trials", "xur"})
        self.assertEqual({k for k, b in blocks.items() if b.state == "no_data"}, set())
        self.assertEqual(blocks["featured"].hashes, (77,))


class ResolutionTests(unittest.TestCase):
    def resolve(self, change=None, **overrides):
        data = cycle(**{**TUESDAY, **overrides})
        if change:
            change(data)
        return agenda.resolve(**data)

    def test_nothing_captured_is_never_an_absence(self):
        blocks = agenda.resolve({}, {}, {}, {}, {})
        self.assertEqual(set(blocks), set(agenda.expected(DAY)) | {"featured"})
        self.assertEqual({(b.state, b.reason, b.hashes) for b in blocks.values()}, {("no_data", "missing_source", ())})
        self.assertEqual(agenda.mismatches(DAY, blocks), [])

    def test_missing_class_keeps_what_was_seen_but_not_absences(self):
        blocks = self.resolve(lambda d: d["activities"].pop(2))
        self.assertEqual(blocks["raids"].state, "confirmed")
        self.assertEqual((blocks["trials"].state, blocks["iron_banner"].state), ("no_data", "no_data"))
        self.assertEqual(blocks["trials"].reason, "missing_source")

    def test_signal_seen_by_a_single_class_is_enough(self):
        altars = {998325554, 998325556}

        def only_warlock(data):
            for n in (0, 1):
                data["activities"][n] = [a for a in data["activities"][n] if a["activityHash"] not in altars]
        self.assertEqual(self.resolve(only_warlock)["altars"].hashes, (998325554, 998325556))

    def test_unavailable_vendors_are_not_an_absent_xur(self):
        self.assertEqual(self.resolve(lambda d: d["vendors"].clear())["xur"].state, "no_data")
        self.assertEqual(self.resolve(lambda d: d["vendors"].pop(1))["xur"].state, "no_data")
        self.assertEqual(self.resolve(lambda d: d["vendors"].update({1: {"5": True}}))["xur"].state, "no_data")

    def test_disabled_xur_is_not_published(self):
        for enabled in (False, None):
            block = self.resolve(lambda d: [v.update({agenda.XUR: enabled}) for v in d["vendors"].values()])["xur"]
            self.assertEqual((block.state, block.reason), ("no_data", "unrecognized"))

    def test_unknown_hash_is_reviewed_and_never_published(self):
        cases = (("raids", RAID, "challenged"), ("dungeons", DUNGEON, "challenged"),
                 ("weekly", PVP, "present"), ("daily", PVP, "present"))
        for key, kind, where in cases:
            with self.subTest(key=key):
                blocks = self.resolve(**{where: [*TUESDAY[where], 99], "types": {99: kind}})
                self.assertEqual((blocks[key].state, blocks[key].review), ("confirmed", (99,)))
                self.assertNotIn(99, blocks[key].hashes)

    def test_unknown_event_mode_blocks_the_absence(self):
        for key, kind in (("iron_banner", IRON_TYPE), ("trials", TRIALS_TYPE)):
            block = self.resolve(present=[*TUESDAY["present"], 99], types={99: kind})[key]
            self.assertEqual((block.state, block.reason, block.review), ("no_data", "unrecognized", (99,)))

    def test_untyped_hash_blocks_event_absences(self):
        blocks = self.resolve(lambda d: d["types"].pop(201280774))
        self.assertEqual((blocks["trials"].state, blocks["iron_banner"].state), ("no_data", "no_data"))
        self.assertEqual(blocks["wellspring"].state, "confirmed")

    def test_rotation_without_a_known_hash_is_not_absent(self):
        present = [h for h in TUESDAY["present"] if h != 201280774]
        block = self.resolve(present=present)["wellspring"]
        self.assertEqual((block.state, block.reason), ("no_data", "unrecognized"))

    def test_unexpected_number_of_hashes_is_not_published(self):
        block = self.resolve(challenged=[*TUESDAY["challenged"], 910380154])["raids"]
        self.assertEqual((block.state, block.hashes), ("no_data", ()))
        self.assertEqual(block.review, (910380154, 1042180643, 1374392663))

    def test_unknown_partition_and_grandmaster(self):
        blocks = self.resolve(partition=99, grandmaster=[98])
        for key, unknown in (("partition", 99), ("grandmaster", 98)):
            self.assertEqual((blocks[key].state, blocks[key].review), ("no_data", (unknown,)))
        self.assertEqual(self.resolve(partition=None)["partition"].state, "no_data")
        self.assertEqual(self.resolve(lambda d: d["interactables"].clear())["partition"].reason, "missing_source")

    def test_variants_share_the_standard_hash(self):
        challenged = [h for h in TUESDAY["challenged"] if h != 1374392663] + [3257594522]
        self.assertEqual(self.resolve(challenged=challenged)["raids"].hashes, (1042180643, 1374392663))

    def test_legacy_playlists_are_never_featured(self):
        def focus(data):
            data["activities"][0] += [activity(h, focused=True) for h in (88, 89, 743628305)]
            data["types"].update({88: 575572995, 743628305: 3652020199})
            data["types"][89] = 575572995
        self.assertEqual(self.resolve(focus)["featured"], agenda.Block("confirmed", (77,)))

    def test_untyped_featured_activity_leaves_the_list_unconfirmed(self):
        block = self.resolve(lambda d: d["activities"][0].append(activity(89, focused=True)))["featured"]
        self.assertEqual(block, agenda.Block("no_data", reason="unrecognized", review=(77, 89)))

    def test_unreadable_activity_only_makes_its_class_incomplete(self):
        for bad in ({}, {"activityHash": None}, {"activityHash": "5"}):
            blocks = self.resolve(lambda d: d["activities"][1].append(bad))
            self.assertEqual((blocks["raids"].state, blocks["xur"].state), ("confirmed", "absent"))
            self.assertEqual((blocks["trials"].state, blocks["trials"].reason), ("no_data", "missing_source"))

    def test_untyped_hash_is_named_for_review(self):
        blocks = self.resolve(present=[*TUESDAY["present"], 99], types={99: None})
        self.assertEqual((blocks["trials"].review, blocks["iron_banner"].review), ((99,), (99,)))
        blocks = self.resolve(challenged=[*TUESDAY["challenged"], 99], types={99: None})
        self.assertEqual((blocks["raids"].state, blocks["raids"].review), ("confirmed", (99,)))
        self.assertEqual(self.resolve(partition=None)["partition"].review, (int(agenda.PARTITION_LINK),))

    def test_partial_lists_are_missing_data(self):
        def one_class(data):
            data["activities"] = {0: [a for a in data["activities"][0] if a["activityHash"] != 1042180643]}
        blocks = self.resolve(one_class)
        for key in ("raids", "featured"):
            self.assertEqual(blocks[key], agenda.Block("no_data", reason="missing_source"))

    def test_mismatch_includes_blocks_that_no_longer_fit(self):
        present = [2375923691 if h == 508116160 else h for h in TUESDAY["present"]]
        blocks = self.resolve(present=present, xur=True, partition=99)
        self.assertEqual(sorted(agenda.mismatches(DAY, blocks)), ["partition", "terminal", "xur"])
        gone = [h for h in TUESDAY["present"] if h != 201280774]
        self.assertEqual(agenda.mismatches(DAY, self.resolve(present=gone)), ["wellspring"])

    def test_mismatch_includes_unrecognized_data_where_nothing_was_expected(self):
        half = self.resolve(present=[*TUESDAY["present"], agenda.IRON])
        self.assertEqual(agenda.mismatches(DAY, half), ["iron_banner"])
        disabled = self.resolve(lambda d: d["vendors"][0].update({agenda.XUR: False}))
        self.assertEqual(agenda.mismatches(DAY, disabled), ["xur"])
        untyped = self.resolve(lambda d: d["activities"][0].append(activity(89, focused=True)))
        self.assertIn("featured", agenda.mismatches(DAY, untyped))

    def test_no_featured_activity_is_not_a_mismatch(self):
        def unfocus(data):
            for group in data["activities"].values():
                for entry in group:
                    entry["isFocusedActivity"] = False
        blocks = self.resolve(unfocus)
        self.assertEqual(blocks["featured"].state, "no_data")
        self.assertNotIn("featured", agenda.mismatches(DAY, blocks))


class CycleInputTests(unittest.TestCase):
    def observation(self, source="profile", scope="profile", at=None, status="published", **extra):
        rows = SimpleNamespace(all=lambda: [SimpleNamespace(class_type=1, data=activity(5))])
        vendors = SimpleNamespace(all=lambda: [SimpleNamespace(vendor_hash="7", enabled=True)])
        return SimpleNamespace(source=source, scope_key=scope, status=status, activities=rows, vendors=vendors,
                               published_at=at or datetime(2026, 12, 22, 17, 1, tzinfo=timezone.utc),
                               **{"interactables": {"1": [["9", 2]]}, **extra})

    def test_reads_profile_and_class_vendors(self):
        result = agenda.cycle_inputs(DAY, [self.observation(), self.observation("character_vendors", "class_2"),
                                           self.observation("vendors", "public"),
                                           self.observation("milestones", "public")])
        self.assertEqual(result, {"activities": {1: [activity(5)]}, "interactables": {1: [("9", 2)]},
                                  "vendors": {2: {"7": True}}})

    def test_rows_before_the_interactables_field(self):
        self.assertEqual(agenda.cycle_inputs(DAY, [self.observation(interactables=None)])["interactables"], {})

    def test_only_the_cycle_window_counts(self):
        # Resets stay at 17:00 UTC on both sides of the October and March clock changes.
        for day in (DAY, date(2026, 10, 24), date(2026, 10, 25), date(2027, 3, 27), date(2027, 3, 28)):
            start = datetime(day.year, day.month, day.day, 17, tzinfo=timezone.utc)
            for offset, valid in ((timedelta(seconds=-1), False), (timedelta(0), True),
                                  (timedelta(hours=24, seconds=-1), True), (timedelta(hours=24), False)):
                with self.subTest(day=day, offset=offset):
                    found = agenda.cycle_inputs(day, [self.observation(at=start + offset)])["activities"]
                    self.assertEqual(bool(found), valid)

    def test_unpublished_observation_is_ignored(self):
        self.assertEqual(agenda.cycle_inputs(DAY, [self.observation(status="pending")])["activities"], {})


if __name__ == "__main__":
    unittest.main()
