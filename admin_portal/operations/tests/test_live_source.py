import io
import json
from datetime import datetime, timezone
from unittest import TestCase

from admin_portal.operations.live_source import LiveSourceError, fetch_source


class FakeResponse:
    status = 200
    headers = {}

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, _size):
        return self.payload


class LiveSourceTests(TestCase):
    def test_accepts_public_milestones_and_records_bytes(self):
        payload = {"ErrorCode": 1, "ThrottleSeconds": 0, "Response": {"123": {"activities": []}}}
        observed = fetch_source("milestones", "key", None, "Destiny2/Milestones/",
                                opener=lambda request, timeout: FakeResponse(payload),
                                now=lambda: datetime(2026, 9, 25, 17, 1, tzinfo=timezone.utc))
        self.assertEqual(json.loads(observed.body)["Response"]["123"]["activities"], [])
        self.assertEqual(observed.retry_after_seconds, 0)

    def test_denied_required_component_is_not_empty_success(self):
        payload = {"ErrorCode": 1, "Response": {"vendors": {"errorCode": 99}}}
        with self.assertRaises(LiveSourceError):
            fetch_source("vendors", "key", None, "Destiny2/Vendors/?components=400,401,402",
                         opener=lambda request, timeout: FakeResponse(payload))

    def test_bungie_error_is_not_published(self):
        payload = {"ErrorCode": 5, "ThrottleSeconds": 20, "Response": {}}
        with self.assertRaises(LiveSourceError) as raised:
            fetch_source("milestones", "key", None, "Destiny2/Milestones/",
                         opener=lambda request, timeout: FakeResponse(payload))
        self.assertEqual(raised.exception.retry_after_seconds, 20)
