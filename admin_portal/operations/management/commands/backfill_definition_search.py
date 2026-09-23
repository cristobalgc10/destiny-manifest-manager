from django.core.management.base import BaseCommand

from admin_portal.operations.catalog import _database_url
from manifest_manager.store import Store


class Command(BaseCommand):
    help = "Backfill the per-revision name index, safely resumable."

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=5000)

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        if not 1 <= batch_size <= 50000:
            raise ValueError("batch size must be between 1 and 50000")
        cursor = 0
        indexed = 0
        with Store(_database_url()) as store:
            while True:
                ids = store.connection.execute(
                    "SELECT id FROM revision WHERE id>%s ORDER BY id LIMIT %s", (cursor, batch_size),
                ).fetchall()
                if not ids:
                    break
                upper = ids[-1]["id"]
                indexed += store.connection.execute(
                    """INSERT INTO definition_search(revision_id, locale, type, key, name)
                       SELECT id, locale, type, key,
                         COALESCE(NULLIF(body #>> '{displayProperties,name}', ''),
                                  NULLIF(body ->> 'name', ''), '')
                       FROM revision WHERE id>%s AND id<=%s
                       ON CONFLICT (revision_id) DO NOTHING""",
                    (cursor, upper),
                ).rowcount
                store.connection.commit()
                cursor = upper
            store.connection.execute("ANALYZE definition_search")
            store.connection.commit()
        self.stdout.write(f"Indexed {indexed} revisions through id {cursor}")
