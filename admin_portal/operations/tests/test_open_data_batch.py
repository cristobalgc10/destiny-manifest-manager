import tempfile
from datetime import datetime, timezone
from unittest.mock import patch

from django.core.management import call_command
from django.test import TransactionTestCase

from manifest_manager.store import Store

from admin_portal.operations import open_data
from admin_portal.operations.models import LiveObservation, LiveSale, LiveVendor
from admin_portal.operations.public_db import public_store
from admin_portal.operations.public_vendor import (definition_reader, definitions_for_vendors,
                                                    project_vendor_snapshot)

from .helpers import reset_manifest_store
from .test_worker import test_database_url


class BatchedDefinitionsTests(TransactionTestCase):
    """Issue #20: resolving every vendor of a day at once must not change the export."""

    def setUp(self):
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
            store.connection.execute("TRUNCATE definition_search, public_item_catalog")
            store.connection.commit()
        with tempfile.TemporaryDirectory() as directory, patch.dict("os.environ", {"MIN_FREE_GB": "0"}):
            call_command("load_dev_fixtures", data_dir=directory, verbosity=0)
        xur = LiveVendor.objects.get()
        # A second vendor that sells part of Xûr's stock and one with no Manifest definition.
        for vendor_hash, count in (("3361454721", 5), ("4242", 2)):
            clone = LiveVendor.objects.create(observation=xur.observation, vendor_hash=vendor_hash,
                                              enabled=True, location_index=0)
            LiveSale.objects.bulk_create([
                LiveSale(vendor=clone, vendor_item_index=sale.vendor_item_index,
                         vendor_sale_index=sale.vendor_sale_index, item_hash=sale.item_hash,
                         quantity=sale.quantity, costs=sale.costs)
                for sale in xur.sales.order_by("vendor_sale_index")[:count]])
        self.day = LiveObservation.objects.get(source="vendors").cycle.reset_day
        self.now = datetime(2030, 1, 1, tzinfo=timezone.utc)

    def test_batched_projection_is_identical_to_per_vendor(self):
        rows = open_data._day_rows(self.day)
        hashes = sorted({v.vendor_hash for r in rows for v in r.vendors.all() if v.sales.all()})
        self.assertEqual(len(hashes), 3)
        with public_store() as store:
            batched = definitions_for_vendors(store, rows, open_data.LOCALE, hashes)
            for vendor_hash in hashes:
                single = definition_reader(store, rows, open_data.LOCALE, vendor_hash)
                expected = project_vendor_snapshot(rows, vendor_hash, self.now, open_data.LOCALE, single, self.day)
                actual = project_vendor_snapshot(rows, vendor_hash, self.now, open_data.LOCALE, batched, self.day)
                self.assertEqual(actual, expected, vendor_hash)
                if vendor_hash == "2190858386":
                    # Guard against a vacuous pass: Xûr's definitions really are resolved.
                    self.assertFalse(actual["name_missing"])
                    self.assertTrue(any(not sale["name_missing"] for sale in actual["sales"]))

    def test_query_count_does_not_grow_with_vendors(self):
        rows = open_data._day_rows(self.day)
        hashes = sorted({v.vendor_hash for r in rows for v in r.vendors.all() if v.sales.all()})
        with public_store() as store:
            real = store.connection.execute
            calls = []

            def counting(*args, **kwargs):
                calls.append(args[0])
                return real(*args, **kwargs)

            with patch.object(store.connection, "execute", side_effect=counting):
                definitions_for_vendors(store, rows, open_data.LOCALE, hashes)
        self.assertLessEqual(len(calls), 4)

    def test_shared_cache_skips_definitions_already_looked_up(self):
        rows = open_data._day_rows(self.day)
        hashes = sorted({v.vendor_hash for r in rows for v in r.vendors.all() if v.sales.all()})
        shared = {}
        with public_store() as store:
            first = definitions_for_vendors(store, rows, open_data.LOCALE, hashes, shared)
            expected = {h: project_vendor_snapshot(rows, h, self.now, open_data.LOCALE, first, self.day)
                        for h in hashes}
            with patch.object(store.connection, "execute") as execute:
                again = definitions_for_vendors(store, rows, open_data.LOCALE, hashes, shared)
            execute.assert_not_called()
            for vendor_hash in hashes:
                self.assertEqual(project_vendor_snapshot(rows, vendor_hash, self.now, open_data.LOCALE,
                                                         again, self.day), expected[vendor_hash])

    def test_month_file_uses_the_batched_reader(self):
        import io

        with patch.object(open_data, "definitions_for_vendors", wraps=open_data.definitions_for_vendors) as spy:
            text = io.StringIO()
            written = open_data.write_vendor_history(text, self.day.year, self.day.month, self.now)
        self.assertEqual(written, 3)
        self.assertEqual(spy.call_count, 1)
