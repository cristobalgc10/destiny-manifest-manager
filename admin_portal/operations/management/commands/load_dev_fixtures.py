"""Load a tiny offline Manifest and the recorded live sample so a fresh checkout shows real pages."""

import os
import tempfile
from datetime import datetime, time, timezone
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from admin_portal.operations.catalog import _database_url
from admin_portal.operations.dev_fixtures import DEV_VERSION, LOCALES, fetch_sample, manifest_tables, write_archive
from admin_portal.operations.live_capture import reset_day, run_cycle
from manifest_manager.runner import import_files
from manifest_manager.store import Store


class Command(BaseCommand):
    help = ("Import a tiny synthetic Manifest (es, en) and replay the recorded live sample into the current "
            "reset cycle. Offline; safe to run again. Refuses to touch a database that already holds a real capture.")

    def add_arguments(self, parser):
        parser.add_argument("--data-dir", default=os.getenv("DATA_DIR", "/data"))

    def handle(self, *args, **options):
        data_dir = Path(options["data_dir"])
        with Store(_database_url()) as store:
            store.initialize()
            captures = store.snapshots()
            ours = [row for row in captures if row["version"] == DEV_VERSION]
            if captures and not ours:
                raise CommandError("This database already has a real Manifest capture; dev fixtures not loaded")
            if ours:
                capture_id = store.current_capture_id()
                self.stdout.write(f"Dev Manifest already imported (capture {capture_id})")
            else:
                if not store.acquire_lock():
                    raise CommandError("Another import is running")
                try:
                    with tempfile.TemporaryDirectory() as scratch:
                        files = {locale: write_archive(Path(scratch) / locale, manifest_tables(locale)) for locale in LOCALES}
                        capture_id = import_files(store, DEV_VERSION, files,
                                                  {locale: f"dev-fixture:{locale}" for locale in files}, data_dir)
                finally:
                    store.release_lock()
                self.stdout.write(f"Imported dev Manifest as capture {capture_id}")
        now = datetime.now(timezone.utc)
        day = reset_day(now)
        cycle = run_cycle(day, now=lambda: max(now, datetime.combine(day, time(17, 1), timezone.utc)),
                          fetch=lambda source, *rest: fetch_sample(source, *rest, now=now),
                          archive_root=data_dir / "live-originals", manifest_capture_id=capture_id,
                          min_free_bytes=0, force=False)
        published = cycle.observations.filter(status="published").count()
        self.stdout.write(f"Live sample for reset day {day}: {published} published observations")
