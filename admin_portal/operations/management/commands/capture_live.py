"""Run the live capture scheduler with a PostgreSQL singleton lock."""

import time
from datetime import datetime, timezone

from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from admin_portal.operations.live_worker import tick


LOCK_KEY = 772804915
BASE_INTERVAL = 15
MAX_BACKOFF = 900


def next_delay(failures: int) -> int:
    """Seconds to wait before the next tick after `failures` consecutive errors."""
    if failures <= 0:
        return BASE_INTERVAL
    return min(BASE_INTERVAL * 2 ** failures, MAX_BACKOFF)


class Command(BaseCommand):
    help = "Capture Bungie live sources after the daily UTC reset."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process one scheduler tick and exit")

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(%s)", [LOCK_KEY])
            if not cursor.fetchone()[0]:
                raise CommandError("A live capture worker is already running")
        failures = 0
        try:
            while True:
                try:
                    tick(datetime.now(timezone.utc))
                    failures = 0
                except Exception as exc:
                    failures += 1
                    self.stderr.write(f"Live capture tick failed: {type(exc).__name__}")
                if options["once"]:
                    break
                time.sleep(next_delay(failures))
        finally:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [LOCK_KEY])
