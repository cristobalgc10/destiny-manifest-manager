import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TransactionTestCase

from manifest_manager.store import Store

from admin_portal.operations.dev_fixtures import DEV_VERSION, live_samples
from admin_portal.operations.models import LiveObservation, LiveVendor

from .helpers import reset_manifest_store
from .test_worker import test_database_url


class LoadDevFixturesTests(TransactionTestCase):
    def setUp(self):
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
            store.connection.execute("TRUNCATE definition_search, public_item_catalog")
            store.connection.commit()

    def _load(self, directory):
        with patch.dict("os.environ", {"MIN_FREE_GB": "0"}):
            call_command("load_dev_fixtures", data_dir=directory, verbosity=0)

    def test_loads_manifest_and_live_sample_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            self._load(directory)
            self._load(directory)
            with Store(test_database_url()) as store:
                self.assertEqual([row["version"] for row in store.snapshots()], [DEV_VERSION])
                capture = store.current_capture_id()
                self.assertEqual({row["locale"] for row in store.capture_sources(capture)}, {"es", "en"})
                self.assertTrue(store.get("en", "DestinyVendorDefinition", "2190858386", capture))
            published = LiveObservation.objects.filter(status="published")
            self.assertEqual({row.source for row in published}, {"milestones", "vendors"})
            self.assertEqual(published.get(source="milestones").freshness, "confirmed_current")
            self.assertEqual(LiveObservation.objects.count(), 2)
            self.assertEqual(LiveVendor.objects.get().sales.count(), 19)
            self.assertTrue(list((Path(directory) / "live-originals").rglob("*.json.gz")))

    def test_refuses_a_database_with_a_real_capture(self):
        from .test_search import import_fixture

        import_fixture("real-1", {"es": {"DestinyInventoryItemDefinition": [(1, {"displayProperties": {"name": "X"}})]}})
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(CommandError):
            self._load(directory)
        self.assertEqual(LiveObservation.objects.count(), 0)

    def test_sample_dates_follow_the_current_reset_cycle(self):
        from datetime import datetime, timezone

        samples = live_samples(datetime(2027, 1, 10, 18, 30, tzinfo=timezone.utc))
        starts = {m["startDate"] for m in samples["milestones"]["Response"].values() if m.get("startDate")}
        self.assertEqual(starts, {"2027-01-10T17:00:00Z"})
        self.assertEqual(json.loads(json.dumps(samples))["vendors"]["ErrorCode"], 1)
