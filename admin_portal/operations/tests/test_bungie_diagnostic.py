import json
from unittest import TestCase
from unittest.mock import patch

from admin_portal.operations.bungie_diagnostic import run_diagnostic


MEMBERSHIPS = {
    "primaryMembershipId": "123456789012345678",
    "destinyMemberships": [
        {"membershipId": "123456789012345678", "membershipType": 3,
         "displayName": "Private Guardian"},
    ],
}
PROFILE = {
    "characters": {"data": {
        "111111111111111111": {"classType": 0},
        "222222222222222222": {"classType": 1},
        "333333333333333333": {"classType": 2},
    }},
    "characterActivities": {"data": {
        character: {"availableActivities": [
            {"activityHash": 123, "modifierHashes": [456],
             "visibleRewards": [{"itemHash": 789}]},
        ]}
        for character in ("111111111111111111", "222222222222222222", "333333333333333333")
    }},
}
VENDOR = {
    "vendors": {"data": {"99": {"vendorHash": 99, "vendorLocationIndex": 2}}},
    "categories": {"data": {}},
    "sales": {"data": {"99": {"saleItems": {
        "0": {"itemHash": 1234, "quantity": 1, "costs": []},
    }}}},
}


class BungieDiagnosticTests(TestCase):
    def fake_get(self, path, *_):
        if path.startswith("User/GetMembershipsForCurrentUser/"):
            return MEMBERSHIPS
        if path.startswith("Destiny2/3/Profile/123456789012345678/Character/"):
            return VENDOR
        if path.startswith("Destiny2/3/Profile/123456789012345678/"):
            return PROFILE
        self.fail(f"Unexpected request: {path}")

    @patch("admin_portal.operations.bungie_diagnostic._get_json")
    def test_three_classes_and_private_values_omitted(self, get_json):
        get_json.side_effect = self.fake_get
        report = run_diagnostic("test-key", "test-token")
        self.assertEqual(report["profile_status"], "selected")
        self.assertEqual(set(report["classes"]), {"Titan", "Hunter", "Warlock"})
        self.assertEqual(report["activities"]["Titan"]["activity_hashes"], [123])
        self.assertEqual(report["vendors"]["Hunter"]["sale_count"], 1)
        self.assertEqual(get_json.call_count, 5)
        serialized = json.dumps(report)
        for secret in ("123456789012345678", "111111111111111111", "222222222222222222",
                       "333333333333333333", "Private Guardian", "test-token"):
            self.assertNotIn(secret, serialized)

    @patch("admin_portal.operations.bungie_diagnostic._get_json")
    def test_ambiguous_linked_profiles_stop_before_character_calls(self, get_json):
        get_json.return_value = {
            "primaryMembershipId": None,
            "destinyMemberships": [
                {"membershipId": "123", "membershipType": 1},
                {"membershipId": "456", "membershipType": 3},
            ],
        }
        report = run_diagnostic("test-key", "test-token")
        self.assertEqual(report["profile_status"], "ambiguous_profile")
        self.assertEqual(get_json.call_count, 1)

    @patch("admin_portal.operations.bungie_diagnostic._get_json")
    def test_denied_activities_are_not_empty_success(self, get_json):
        denied = dict(PROFILE)
        denied["characterActivities"] = {"errorCode": 1665, "data": {}}

        def fetch(path, *args):
            if "/Profile/123456789012345678/?" in path:
                return denied
            return self.fake_get(path, *args)

        get_json.side_effect = fetch
        report = run_diagnostic("test-key", "test-token")
        self.assertEqual(report["activities"]["Titan"]["status"], "denied")
        self.assertNotIn("activity_count", report["activities"]["Titan"])

    @patch("admin_portal.operations.bungie_diagnostic._get_json")
    def test_one_vendor_timeout_preserves_other_classes(self, get_json):
        def fetch(path, *args):
            if "/Character/222222222222222222/" in path:
                raise TimeoutError("private upstream detail")
            return self.fake_get(path, *args)

        get_json.side_effect = fetch
        report = run_diagnostic("test-key", "test-token")
        self.assertEqual(report["vendors"]["Hunter"]["status"], "partial")
        self.assertEqual(report["vendors"]["Titan"]["sale_count"], 1)
        self.assertNotIn("private upstream detail", json.dumps(report))
