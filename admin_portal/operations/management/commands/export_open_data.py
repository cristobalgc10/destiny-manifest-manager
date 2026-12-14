"""Write the gzip JSON open data exports under DATA_DIR/exports."""

from django.core.management.base import BaseCommand

from admin_portal.operations.open_data import export_open_data, exports_dir


class Command(BaseCommand):
    help = "Export vendor history and Manifest changes as gzip JSON files with an index."

    def handle(self, *args, **options):
        written = export_open_data()
        self.stdout.write(f"{len(written)} files written to {exports_dir()}")
