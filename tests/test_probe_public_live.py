import hashlib
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from email.message import Message
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from scripts.probe_public_live import capture


class FakeResponse(BytesIO):
    status = 200


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.now = lambda: datetime(2026, 9, 24, 12, tzinfo=timezone.utc)
        self.key_patch = patch.dict(os.environ, {"BUNGIE_API_KEY": "secret-probe-key"})
        self.key_patch.start()
        self.addCleanup(self.key_patch.stop)

    def observations(self):
        return [json.loads(p.read_text(encoding="utf-8")) for p in (self.directory / "observations").glob("*.json")]

    def test_valid_response_preserves_exact_bytes_and_safe_metadata(self):
        body = b'{"ErrorCode":1,"Response":{"123":{"milestoneHash":123}}}'
        result = capture("milestones", self.directory, opener=lambda request, timeout: FakeResponse(body), now=self.now)
        digest = hashlib.sha256(body).hexdigest()
        self.assertEqual("succeeded", result["outcome"])
        self.assertEqual(body, (self.directory / f"{digest}.json").read_bytes())
        self.assertEqual(1, len(self.observations()))
        observation = self.observations()[0]
        self.assertEqual("/Platform/Destiny2/Milestones/", observation["path"])
        self.assertEqual(1, observation["bungie_error_code"])
        self.assertEqual(digest, observation["sha256"])
        self.assertNotIn("secret-probe-key", json.dumps(observation))

    def test_identical_responses_keep_two_observation_times(self):
        body = b'{"ErrorCode":1,"Response":{}}'
        opener = lambda request, timeout: FakeResponse(body)
        capture("milestones", self.directory, opener=opener, now=self.now)
        later = lambda: datetime(2026, 9, 24, 13, tzinfo=timezone.utc)
        capture("milestones", self.directory, opener=opener, now=later)
        self.assertEqual(1, len(list(self.directory.glob("*.json"))))
        self.assertEqual(2, len(self.observations()))
        self.assertEqual(2, len({row["requested_at"] for row in self.observations()}))

    def test_vendor_request_uses_public_components(self):
        seen = []

        def opener(request, timeout):
            seen.append(request.full_url)
            return FakeResponse(b'{"ErrorCode":1,"Response":{}}')

        capture("vendors", self.directory, opener=opener, now=self.now)
        self.assertEqual(["https://www.bungie.net/Platform/Destiny2/Vendors/?components=400,401,402"], seen)

    def test_bungie_error_is_not_a_valid_snapshot(self):
        body = b'{"ErrorCode":5,"ErrorStatus":"SystemDisabled","Response":null}'
        result = capture("milestones", self.directory, opener=lambda request, timeout: FakeResponse(body), now=self.now)
        self.assertEqual("failed", result["outcome"])
        self.assertEqual(5, result["bungie_error_code"])
        self.assertEqual([], list(self.directory.glob("*.json")))
        self.assertEqual(1, len(self.observations()))
        self.assertEqual(body, (self.directory / "failed" / f"{hashlib.sha256(body).hexdigest()}.body").read_bytes())

    def test_malformed_response_does_not_publish_snapshot(self):
        body = b"not json"
        result = capture("milestones", self.directory, opener=lambda request, timeout: FakeResponse(body), now=self.now)
        self.assertEqual("failed", result["outcome"])
        self.assertEqual([], list(self.directory.glob("*.json")))
        self.assertEqual(1, len(self.observations()))
        self.assertEqual(body, (self.directory / "failed" / f"{hashlib.sha256(body).hexdigest()}.body").read_bytes())

    def test_oversize_response_does_not_publish_snapshot(self):
        body = b"x" * (16 * 1024 * 1024 + 1)
        result = capture("milestones", self.directory, opener=lambda request, timeout: FakeResponse(body), now=self.now)
        self.assertEqual("failed", result["outcome"])
        self.assertEqual([], list(self.directory.glob("*.json")))
        self.assertEqual(1, len(self.observations()))

    def test_transport_failure_does_not_expose_key(self):
        def opener(request, timeout):
            raise RuntimeError("failure for secret-probe-key")

        result = capture("milestones", self.directory, opener=opener, now=self.now)
        self.assertEqual("failed", result["outcome"])
        self.assertNotIn("secret-probe-key", json.dumps(self.observations()[0]))

    def test_daily_capture_does_not_create_per_attempt_observation(self):
        body = b'{"ErrorCode":1,"Response":{}}'
        result = capture("milestones", self.directory, opener=lambda request, timeout: FakeResponse(body),
                         now=self.now, save_observation=False)
        self.assertEqual("succeeded", result["outcome"])
        self.assertEqual([], list((self.directory / "observations").glob("*.json")))
        self.assertEqual(1, len(list(self.directory.glob("*.json"))))

    def test_http_retry_after_is_reported_without_publishing_failure_body(self):
        headers = Message()
        headers["Retry-After"] = "300"

        def opener(request, timeout):
            raise HTTPError(request.full_url, 429, "Too Many Requests", headers, BytesIO(b"busy"))

        result = capture("milestones", self.directory, opener=opener, now=self.now, save_observation=False)
        self.assertEqual("failed", result["outcome"])
        self.assertEqual(300, result["retry_after_seconds"])
        self.assertEqual([], list((self.directory / "failed").glob("*")))


if __name__ == "__main__":
    unittest.main()
