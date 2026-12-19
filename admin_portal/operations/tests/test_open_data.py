import gzip
import hashlib
import io
import json
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from manifest_manager.store import Store

from admin_portal.operations import open_data
from admin_portal.operations.catalog import _database_url
from admin_portal.operations.models import LiveCycle, LiveObservation, LiveSale, LiveVendor
from admin_portal.operations.public_changes import iter_capture_changes, list_update_captures
from admin_portal.operations.public_db import public_store

from .helpers import reset_manifest_store
from .test_public_changes import ChangesDatabaseTests
from .test_worker import test_database_url


def read_gz(path):
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        return json.load(handle)


class ExportViewTests(SimpleTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        patcher = mock.patch.dict('os.environ', {'DATA_DIR': self.tmp.name})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.dir = Path(self.tmp.name) / 'exports'
        self.dir.mkdir()

    def test_index_missing_then_served(self):
        self.assertEqual(self.client.get('/api/public/exports/').status_code, 404)
        (self.dir / 'index.json').write_text(json.dumps({'schema_version': 1, 'files': []}))
        response = self.client.get('/api/public/exports/')
        self.assertEqual(response.json(), {'schema_version': 1, 'files': []})
        self.assertEqual(response['Cache-Control'], 'public, max-age=3600')
        self.assertEqual(response['Access-Control-Allow-Origin'], '*')

    def test_corrupt_index_is_404(self):
        (self.dir / 'index.json').write_text('{broken')
        self.assertEqual(self.client.get('/api/public/exports/').status_code, 404)

    def test_file_download_headers(self):
        payload = gzip.compress(b'{"a":1}')
        (self.dir / 'vendor-history-2026-09.json.gz').write_bytes(payload)
        response = self.client.get('/api/public/exports/vendor-history-2026-09.json.gz')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b''.join(response.streaming_content), payload)
        self.assertEqual(response['Content-Type'], 'application/gzip')
        self.assertEqual(response['Cache-Control'], 'public, max-age=3600')
        self.assertTrue(response['Content-Disposition'].startswith('attachment;'))
        self.assertIn('vendor-history-2026-09.json.gz', response['Content-Disposition'])
        self.assertNotIn('Content-Encoding', response)
        response.close()

    def test_missing_file_is_404(self):
        self.assertEqual(self.client.get('/api/public/exports/manifest-changes-5.json.gz').status_code, 404)

    def test_names_outside_the_allow_list_never_touch_the_disk(self):
        (Path(self.tmp.name) / 'secret.json.gz').write_bytes(b'x')
        (self.dir / 'index.json.gz').write_bytes(b'x')
        (self.dir / '.tmp-abc').write_bytes(b'x')
        for name in ('..', '../secret.json.gz', '..%2Fsecret.json.gz', '%2e%2e%2fsecret.json.gz',
                     '..\\secret.json.gz', 'index.json.gz', '.tmp-abc', 'vendor-history-2026-13.json.gz',
                     'vendor-history-2026-09.json.gz%00', 'vendor-history-2026-09.json.gz.', 'manifest-changes-x.json.gz',
                     'manifest-changes-5.json.gz/', 'VENDOR-HISTORY-2026-09.JSON.GZ', 'index.json'):
            response = self.client.get('/api/public/exports/' + name)
            self.assertIn(response.status_code, (400, 404), name)
            self.assertNotEqual(response.get('Content-Type'), 'application/gzip', name)

    def test_name_regex(self):
        for good in ('vendor-history-2026-01.json.gz', 'manifest-changes-123.json.gz'):
            self.assertTrue(open_data.NAME_RE.fullmatch(good))
        self.assertIsNone(open_data.NAME_RE.fullmatch('manifest-changes-1.json.gz\n'))

    def test_symlink_escaping_the_directory_is_not_served(self):
        outside = Path(self.tmp.name) / 'outside.bin'
        outside.write_bytes(b'x')
        link = self.dir / 'manifest-changes-9.json.gz'
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest('symlinks unavailable')
        self.assertEqual(self.client.get('/api/public/exports/manifest-changes-9.json.gz').status_code, 404)


class AtomicWriteTests(SimpleTestCase):
    def test_failure_leaves_no_partial_or_temp_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'a.json.gz'

            def boom(text):
                text.write('{"x":')
                raise RuntimeError('boom')
            with self.assertRaises(RuntimeError):
                open_data._atomic_write(target, boom, True)
            self.assertEqual(list(Path(tmp).iterdir()), [])
            open_data._atomic_write(target, lambda text: text.write('{"x":1}'), True)
            self.assertEqual(read_gz(target), {'x': 1})
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ['a.json.gz'])

    def test_index_lists_only_export_files_with_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            open_data._atomic_write(directory / 'manifest-changes-7.json.gz', lambda t: t.write('{}'), True)
            (directory / 'notes.txt').write_text('x')
            index = open_data.write_index(directory, datetime(2026, 9, 25, tzinfo=timezone.utc))
            self.assertEqual([entry['name'] for entry in index['files']], ['manifest-changes-7.json.gz'])
            entry = index['files'][0]
            data = (directory / entry['name']).read_bytes()
            self.assertEqual((entry['size'], entry['sha256']), (len(data), hashlib.sha256(data).hexdigest()))
            self.assertEqual(json.loads((directory / 'index.json').read_text()), index)


class VendorHistoryExportTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with Store(_database_url()) as store:
            store.initialize()

    def make_day(self, day, vendor_hash='12', sales=2, status='published', source='vendors', scope='public'):
        cycle, _ = LiveCycle.objects.get_or_create(reset_day=day)
        when = datetime.combine(day, datetime.min.time(), timezone.utc) + timedelta(hours=18)
        row = LiveObservation.objects.create(cycle=cycle, source=source, scope_key=scope, status=status, published_at=when)
        vendor = LiveVendor.objects.create(observation=row, vendor_hash=vendor_hash, enabled=True)
        LiveSale.objects.bulk_create([LiveSale(vendor=vendor, vendor_item_index=i, vendor_sale_index=i,
                                               item_hash=str(100 + i), quantity=1, costs=[]) for i in range(sales)])

    def test_months_and_file_content(self):
        self.make_day(date(2026, 8, 31))
        self.make_day(date(2026, 9, 1))
        self.make_day(date(2026, 9, 2), vendor_hash='13')
        self.make_day(date(2026, 9, 3), status='pending')
        self.assertEqual(open_data.observed_months(), [(2026, 8), (2026, 9)])
        now = datetime(2026, 9, 5, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            written = open_data.export_open_data(now, directory)
            self.assertEqual(written, ['vendor-history-2026-08.json.gz', 'vendor-history-2026-09.json.gz'])
            month = read_gz(directory / 'vendor-history-2026-09.json.gz')
            self.assertEqual((month['schema_version'], month['month']), (1, '2026-09'))
            self.assertEqual([day['reset_day'] for day in month['days']], ['2026-09-01', '2026-09-02'])
            vendor = month['days'][0]['vendors'][0]
            self.assertEqual((vendor['hash'], vendor['sale_count'], vendor['reset_day']), ('12', 2, '2026-09-01'))
            self.assertEqual([sale['item_hash'] for sale in vendor['sales']], ['100', '101'])
            self.assertNotIn('data', vendor['sales'][0])
            self.assertEqual(month['days'][1]['vendors'][0]['hash'], '13')
            index = json.loads((directory / 'index.json').read_text())
            self.assertEqual(len(index['files']), 2)

    def test_older_months_only_when_missing(self):
        self.make_day(date(2026, 5, 10))
        self.make_day(date(2026, 8, 10))
        now = datetime(2026, 9, 5, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            open_data.export_open_data(now, directory)
            old = directory / 'vendor-history-2026-05.json.gz'
            old.write_bytes(gzip.compress(b'{"kept":true}'))
            recent = directory / 'vendor-history-2026-08.json.gz'
            recent.write_bytes(gzip.compress(b'{"stale":true}'))
            written = open_data.export_open_data(now, directory)
            self.assertEqual(written, ['vendor-history-2026-08.json.gz'])
            self.assertEqual(read_gz(old), {'kept': True})
            self.assertEqual(read_gz(recent)['month'], '2026-08')

    def test_january_previous_month_is_december(self):
        self.make_day(date(2025, 12, 10))
        now = datetime(2026, 1, 5, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            open_data.export_open_data(now, Path(tmp))
            (Path(tmp) / 'vendor-history-2025-12.json.gz').write_bytes(gzip.compress(b'{}'))
            self.assertEqual(open_data.export_open_data(now, Path(tmp)), ['vendor-history-2025-12.json.gz'])

    def test_previous_month_is_frozen_once_nothing_in_it_can_change(self):
        self.make_day(date(2026, 8, 30))
        self.make_day(date(2026, 8, 31))
        refresh = datetime(2026, 9, 4, 17, tzinfo=timezone.utc)
        LiveVendor.objects.update(next_refresh_at=refresh)
        name = 'vendor-history-2026-08.json.gz'

        def at(month, day, hour=18):
            return datetime(2026, month, day, hour, tzinfo=timezone.utc)

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            steps = [
                (at(8, 31), [name], 'current month'),
                (at(9, 1, 10), [name], 'last cycle still open'),
                (at(9, 1), [name], 'last cycle has just closed'),
                (at(9, 2), [], 'closed and exported'),
                (at(9, 4), [name], 'a declared refresh has passed'),
                (at(9, 5), [], 'closed and exported'),
                (at(9, 30), [], 'closed and exported'),
            ]
            for now, expected, reason in steps:
                with self.subTest(now=now, reason=reason):
                    self.assertEqual(open_data.export_open_data(now, directory), expected)
                    # Frozen or not, the file must say what a full rewrite would say now.
                    fresh = io.StringIO()
                    open_data.write_vendor_history(fresh, 2026, 8, now)
                    actual, rewritten = read_gz(directory / name), json.loads(fresh.getvalue())
                    actual.pop('generated_at')
                    rewritten.pop('generated_at')
                    self.assertEqual(actual, rewritten)
            index = json.loads((directory / 'index.json').read_text())
            self.assertEqual([entry['name'] for entry in index['files']], [name])

            (directory / name).unlink()
            self.assertEqual(open_data.export_open_data(at(9, 30), directory), [name])
            content = (directory / name).read_bytes()
            header = open_data._history_header(2026, 8).encode()
            for damaged in (content[:15], content[:-4], gzip.compress(header + b'null}')):
                (directory / name).write_bytes(damaged)
                self.assertEqual(open_data.export_open_data(at(9, 30), directory), [name])
            self.assertEqual(open_data.export_open_data(at(9, 30), directory), [])

    def test_current_month_only_recomputes_the_days_that_change(self):
        for number in range(1, 6):
            self.make_day(date(2026, 9, number))
        self.make_day(date(2026, 9, 3), vendor_hash='20', sales=0, source='character_vendors', scope='class_0')
        LiveVendor.objects.filter(observation__cycle__reset_day=date(2026, 9, 2)).update(
            next_refresh_at=datetime(2026, 9, 7, 17, tzinfo=timezone.utc))
        name = 'vendor-history-2026-09.json.gz'

        def export(now, directory):
            with mock.patch.object(open_data, 'project_vendor_snapshot',
                                   wraps=open_data.project_vendor_snapshot) as project:
                self.assertEqual(open_data.export_open_data(now, directory), [name])
            days = sorted({call.args[5].day for call in project.call_args_list})
            full = io.StringIO()
            open_data.write_vendor_history(full, 2026, 9, now)
            with gzip.open(directory / name, 'rt', encoding='utf-8') as handle:
                self.assertEqual(handle.read(), full.getvalue())
            return days

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.assertEqual(export(datetime(2026, 9, 5, 18, tzinfo=timezone.utc), directory), [1, 2, 3, 4, 5])
            self.make_day(date(2026, 9, 6))
            # Day 5 was the open cycle of the previous export.
            self.assertEqual(export(datetime(2026, 9, 6, 18, tzinfo=timezone.utc), directory), [5, 6])
            self.make_day(date(2026, 9, 7))
            self.assertEqual(export(datetime(2026, 9, 7, 18, tzinfo=timezone.utc), directory), [2, 6, 7])
            LiveObservation.objects.filter(cycle__reset_day=date(2026, 9, 1)).update(
                published_at=datetime(2026, 9, 7, 19, tzinfo=timezone.utc))
            self.assertEqual(export(datetime(2026, 9, 7, 20, tzinfo=timezone.utc), directory), [1, 7])
            LiveObservation.objects.filter(cycle__reset_day=date(2026, 9, 2)).update(status='pending')
            self.assertEqual(export(datetime(2026, 9, 7, 21, 30, tzinfo=timezone.utc), directory), [7])
            LiveObservation.objects.filter(cycle__reset_day=date(2026, 9, 2)).update(status='published')
            # A file from the future cannot be trusted: everything is recomputed.
            self.assertEqual(export(datetime(2026, 9, 7, 19, 30, tzinfo=timezone.utc), directory),
                             [1, 2, 3, 4, 5, 6, 7])

    def test_export_has_its_own_statement_timeout(self):
        for limit, expected in ((open_data.EXPORT_TIMEOUT_MS, '1min'), (None, '3s')):
            with public_store(*filter(None, [limit])) as store:
                row = store.connection.execute("SELECT current_setting('statement_timeout') AS value").fetchone()
            self.assertEqual(row['value'], expected)

    def test_previous_month_is_rewritten_when_published_after_the_export(self):
        self.make_day(date(2026, 8, 30))
        name = 'vendor-history-2026-08.json.gz'
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            generated = datetime(2026, 9, 1, 18, tzinfo=timezone.utc)
            open_data.export_open_data(generated, directory)
            self.make_day(date(2026, 8, 31))
            LiveObservation.objects.filter(cycle__reset_day=date(2026, 8, 31)).update(
                published_at=generated + timedelta(minutes=1))
            self.assertEqual(open_data.export_open_data(generated + timedelta(days=1), directory), [name])
            self.assertEqual([day['reset_day'] for day in read_gz(directory / name)['days']],
                             ['2026-08-30', '2026-08-31'])
            LiveObservation.objects.filter(cycle__reset_day=date(2026, 8, 31)).update(status='pending')
            self.assertEqual(open_data.export_open_data(generated + timedelta(days=2), directory), [name])
            self.assertEqual([day['reset_day'] for day in read_gz(directory / name)['days']], ['2026-08-30'])


class WorkerHookTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        patcher = mock.patch.dict('os.environ', {'DATA_DIR': self.tmp.name})
        patcher.start()
        self.addCleanup(patcher.stop)
        open_data._last_attempt['at'] = None
        self.day = date(2026, 9, 25)
        self.instant = datetime(2026, 9, 25, 18, tzinfo=timezone.utc)

    def observation(self, status):
        cycle, _ = LiveCycle.objects.get_or_create(reset_day=self.day)
        LiveObservation.objects.create(cycle=cycle, source='vendors', scope_key=f'k{status}', status=status)

    def test_waits_until_every_source_is_published_then_runs_once_per_day(self):
        with mock.patch.object(open_data, 'export_open_data') as export:
            open_data.export_after_capture(self.day, self.instant)
            self.observation('published')
            self.observation('pending')
            open_data.export_after_capture(self.day, self.instant)
            export.assert_not_called()
            LiveObservation.objects.update(status='published')
            open_data.export_after_capture(self.day, self.instant)
            open_data.export_after_capture(self.day, self.instant)
            export.assert_called_once()
            self.assertEqual((Path(self.tmp.name) / 'exports' / '.last-export-day').read_text(), '2026-09-25')

    def test_failure_is_logged_never_raised_and_retried_later(self):
        self.observation('published')
        with mock.patch.object(open_data, 'export_open_data', side_effect=RuntimeError('db')) as export, \
                self.assertLogs(open_data.logger, 'ERROR'):
            open_data.export_after_capture(self.day, self.instant)
            open_data.export_after_capture(self.day, self.instant)
        self.assertEqual(export.call_count, 1)
        self.assertFalse((Path(self.tmp.name) / 'exports' / '.last-export-day').exists())
        open_data._last_attempt['at'] -= open_data.RETRY_SECONDS + 1
        with mock.patch.object(open_data, 'export_open_data') as export:
            open_data.export_after_capture(self.day, self.instant)
        export.assert_called_once()


class ManifestChangesExportTests(TransactionTestCase):
    seed = ChangesDatabaseTests.seed

    def setUp(self):
        with Store(test_database_url()) as store:
            store.initialize()
            reset_manifest_store(store)
            store.connection.execute('TRUNCATE definition_search')
            store.connection.commit()

    def test_real_updates_only_all_kinds_paginated(self):
        self.seed()
        with public_store() as store:
            captures = list_update_captures(store)
            self.assertEqual([row['id'] for row in captures], [self.c2, self.c3])
            whole = list(iter_capture_changes(store, self.c3, 'en'))
            paged = list(iter_capture_changes(store, self.c3, 'en', batch_size=1))
        self.assertEqual(whole, paged)
        self.assertTrue(whole)
        self.assertEqual([row['hash'] for row in whole], sorted(row['hash'] for row in whole))
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict('os.environ', {'DATA_DIR': tmp}):
            written = open_data.export_open_data(datetime(2026, 9, 25, tzinfo=timezone.utc))
            self.assertEqual(sorted(written), sorted(f'manifest-changes-{c}.json.gz' for c in (self.c2, self.c3)))
            document = read_gz(Path(tmp) / 'exports' / f'manifest-changes-{self.c2}.json.gz')
            self.assertEqual(document['capture']['id'], self.c2)
            kinds = {row['kind'] for row in document['changes']}
            self.assertTrue(kinds <= {'added', 'modified', 'removed', 'reappeared'})
            self.assertEqual(len(document['changes']), sum(document['counts'].values()))
            self.assertNotIn('secretNote', json.dumps(document))
            self.assertEqual(open_data.export_open_data(datetime(2026, 9, 26, tzinfo=timezone.utc)), [])
