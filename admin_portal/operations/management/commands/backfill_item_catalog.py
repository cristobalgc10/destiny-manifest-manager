from django.core.management.base import BaseCommand, CommandError

from admin_portal.operations.catalog import _database_url
from manifest_manager.item_catalog import index_item_catalog
from manifest_manager.store import Store


class Command(BaseCommand):
    help = 'Rebuild equipment metadata for every locale, in resumable batches.'

    def add_arguments(self, parser):
        parser.add_argument('--batch-size', type=int, default=10000)

    def handle(self, *args, **options):
        size = options['batch_size']
        if not 1 <= size <= 50000:
            raise CommandError('batch size must be between 1 and 50000')
        cursor = indexed = 0
        with Store(_database_url()) as store:
            if not store.connection.execute("SELECT to_regclass('public_item_catalog') AS name").fetchone()['name']:
                raise CommandError('Apply the item catalog migration first')
            while True:
                rows = store.connection.execute('SELECT id FROM revision WHERE id>%s ORDER BY id LIMIT %s', (cursor, size)).fetchall()
                if not rows:
                    break
                upper = rows[-1]['id']
                indexed += index_item_catalog(store.connection, cursor, upper)
                store.connection.commit()
                cursor = upper
            store.connection.execute('ANALYZE public_item_catalog')
            store.connection.commit()
        self.stdout.write(f'Indexed {indexed} equipment revisions through id {cursor}')
