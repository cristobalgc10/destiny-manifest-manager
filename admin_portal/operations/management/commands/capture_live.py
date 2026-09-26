"""Run the live capture scheduler with a PostgreSQL singleton lock."""

import time
from datetime import datetime, timezone

from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from admin_portal.operations.live_worker import tick


LOCK_KEY = 772804915


class Command(BaseCommand):
    help = "Capture Bungie live sources after the daily UTC reset."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process one scheduler tick and exit")

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(%s)", [LOCK_KEY])
            if not cursor.fetchone()[0]:
                raise CommandError("A live capture worker is already running")
        try:
            while True:
                try:
                    tick(datetime.now(timezone.utc))
                except Exception as exc:
                    self.stderr.write(f"Live capture tick failed: {type(exc).__name__}")
                if options["once"]:
                    break
                time.sleep(15)
        finally:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [LOCK_KEY])
