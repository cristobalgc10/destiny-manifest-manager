import json
from datetime import date
from pathlib import Path
from unittest import TestCase

from admin_portal.operations.live_projection import project_source


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "live_preview"


class LiveProjectionTests(TestCase):
    def test_public_sample_keeps_all_milestones_and_sales(self):
        # Recorded on 24 September at 18:56 UTC, so it belongs to that day's cycle.
        milestones = project_source("milestones", (FIXTURES / "milestones.json").read_bytes(), 2,
                                    "public", date(2026, 9, 24))
        vendors = project_source("vendors", (FIXTURES / "vendors.json").read_bytes(), 2,
                                 "public", date(2026, 9, 24))
        self.assertEqual(len({row["milestone_hash"] for row in milestones.activities}), 12)
        self.assertEqual(sum(len(row["sales"]) for row in vendors.vendors), 19)
        self.assertEqual(milestones.freshness, "observed_unconfirmed")
        self.assertEqual(vendors.freshness, "observed_unconfirmed")
        self.assertEqual(vendors.manifest_capture_id, 2)

    def test_duplicate_item_hash_remains_two_sales_with_distinct_indexes(self):
        document = {"ErrorCode": 1, "Response": {
            "vendors": {"data": {"42": {"vendorHash": 42, "enabled": True, "nextRefreshDate": "2026-09-26T17:00:00Z"}}},
            "sales": {"data": {"42": {"saleItems": {
                "3": {"vendorItemIndex": 3, "itemHash": 7, "quantity": 1, "costs": []},
                "7": {"vendorItemIndex": 7, "itemHash": 7, "quantity": 2, "costs": []},
            }}}},
        }}
        result = project_source("vendors", json.dumps(document).encode(), 9, "public", date(2026, 9, 25))
        self.assertEqual({sale["vendor_item_index"] for sale in result.vendors[0]["sales"]}, {3, 7})
        self.assertEqual(result.freshness, "observed_unconfirmed")

    def test_explicitly_expired_milestones_are_old(self):
        document = {"ErrorCode": 1, "Response": {"12": {
            "milestoneHash": 12, "startDate": "2026-09-23T17:00:00Z", "endDate": "2026-09-24T17:00:00Z",
            "activities": [{"activityHash": 55}],
        }}}
        result = project_source("milestones", json.dumps(document).encode(), 9, "public", date(2026, 9, 25))
        self.assertEqual(result.freshness, "confirmed_old")

    def test_future_milestone_does_not_confirm_current_reset(self):
        document = {"ErrorCode": 1, "Response": {"12": {
            "startDate": "2026-09-27T17:00:00Z", "endDate": "2026-10-01T17:00:00Z",
            "activities": [],
        }}}
        result = project_source("milestones", json.dumps(document).encode(), 9, "public", date(2026, 9, 25))
        self.assertEqual(result.freshness, "observed_unconfirmed")

    def test_sentinel_vendor_date_is_unknown(self):
        document = {"ErrorCode": 1, "Response": {
            "vendors": {"data": {"42": {"nextRefreshDate": "0001-01-01T00:00:00Z"}}},
            "sales": {"data": {}},
        }}
        result = project_source("vendors", json.dumps(document).encode(), 2, "public", date(2026, 9, 25))
        self.assertEqual(result.vendors[0]["next_refresh_at"], "0001-01-01T00:00:00Z")

    def test_profile_activities_keep_character_class(self):
        document = {"ErrorCode": 1, "Response": {
            "characters": {"data": {"10": {"classType": 0}, "20": {"classType": 1}}},
            "characterActivities": {"data": {
                "10": {"availableActivities": [{"activityHash": 55}]},
                "20": {"availableActivities": [{"activityHash": 66}]},
            }},
        }}
        result = project_source("profile", json.dumps(document).encode(), 9, "profile", date(2026, 9, 25))
        self.assertEqual([(row["activity_hash"], row["class_type"]) for row in result.activities],
                         [("55", 0), ("66", 1)])

    def test_profile_interactables_are_unique_pairs_by_class(self):
        def link(key, index):
            return {"activityInteractableHash": key, "activityInteractableElementIndex": index}

        document = {"ErrorCode": 1, "Response": {
            "characters": {"data": {"10": {"classType": 0}, "20": {"classType": 1}, "30": {"classType": 2}}},
            "characterActivities": {"data": {
                "10": {"availableActivities": [],
                       "availableActivityInteractables": [link(9, 2), link(9, 0), link(9, 2)]},
                "20": {"availableActivities": [], "availableActivityInteractables": []},
                "30": {"availableActivities": []},
            }},
        }}
        result = project_source("profile", json.dumps(document).encode(), 9, "profile", date(2026, 9, 25))
        self.assertEqual(result.interactables, {"0": [["9", 0], ["9", 2]], "1": []})

    def test_missing_or_malformed_interactables_do_not_block_the_profile(self):
        for extra in ({}, {"availableActivityInteractables": None}, {"availableActivityInteractables": {"0": 1}}):
            with self.subTest(extra=extra):
                document = {"ErrorCode": 1, "Response": {
                    "characters": {"data": {"10": {"classType": 0}}},
                    "characterActivities": {"data": {"10": {"availableActivities": [{"activityHash": 55}], **extra}}},
                }}
                result = project_source("profile", json.dumps(document).encode(), 9, "profile", date(2026, 9, 25))
                self.assertIsNone(result.interactables)
                self.assertEqual([row["activity_hash"] for row in result.activities], ["55"])

    def interactables(self, *characters):
        document = {"ErrorCode": 1, "Response": {
            "characters": {"data": {str(n): {"classType": kind} for n, (kind, _) in enumerate(characters)}},
            "characterActivities": {"data": {
                str(n): {"availableActivities": [], "availableActivityInteractables": links}
                for n, (_, links) in enumerate(characters)}},
        }}
        return project_source("profile", json.dumps(document).encode(), 9, "profile", date(2026, 9, 25)).interactables

    def test_characters_of_one_class_are_merged(self):
        link = {"activityInteractableHash": 9, "activityInteractableElementIndex": 2}
        self.assertEqual(self.interactables((1, [link]), (1, [])), {"1": [["9", 2]]})
        self.assertIsNone(self.interactables((1, [link]), (1, None)))

    def test_unreadable_entry_marks_the_class_as_not_extracted(self):
        good = {"activityInteractableHash": 9, "activityInteractableElementIndex": 2}
        for bad in ("bad", {}, {**good, "activityInteractableElementIndex": None},
                    {**good, "activityInteractableElementIndex": 2.9},
                    {**good, "activityInteractableElementIndex": True},
                    {**good, "activityInteractableElementIndex": -1},
                    {**good, "activityInteractableHash": float("inf")},
                    {**good, "activityInteractableHash": 2 ** 32}):
            with self.subTest(bad=bad):
                self.assertEqual(self.interactables((0, [good, bad]), (1, [good])), {"1": [["9", 2]]})
