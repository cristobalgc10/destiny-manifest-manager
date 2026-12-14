"""Grant the HTTP service only the catalog reads and portal writes it needs."""

import os
import re

from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from psycopg import sql


CATALOG = (
    "capture", "capture_source", "revision", "presence", "change_event",
    "catalog_pointer", "import_run", "import_phase", "definition_search", "public_item_catalog",
)
AUTH_READ = (
    "auth_user", "auth_group", "auth_permission", "auth_user_groups",
    "auth_user_user_permissions", "auth_group_permissions", "django_content_type",
)
LIVE_READ = (
    "operations_livecycle", "operations_liveobservation", "operations_livepublicationaudit",
    "operations_liveinventoryversion", "operations_liveactivity", "operations_livevendor", "operations_livesale",
)
PORTAL_WRITE = (
    "operations_manifestschedule", "operations_auditevent", "operations_jobrequest",
    "operations_telegramsettings", "operations_notificationdelivery", "operations_loginattempt",
    "operations_bungiediagnosticrun",
    "operations_bungieaccount", "operations_livecaptureschedule", "operations_livecapturerequest",
    "django_session",
)


class Command(BaseCommand):
    help = "Create/update the restricted PostgreSQL role for the HTTP portal."

    def add_arguments(self, parser):
        parser.add_argument("--role", default="manifest_portal")

    def handle(self, *args, **options):
        password = os.getenv("PORTAL_DB_PASSWORD")
        if not password or len(password) < 24:
            raise CommandError("PORTAL_DB_PASSWORD must contain at least 24 characters")
        role_name = options["role"]
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", role_name):
            raise CommandError("Invalid PostgreSQL role name")
        role = sql.Identifier(role_name)
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", [role_name])
            exists = cursor.fetchone()
            if exists:
                cursor.execute(sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {}").format(role, sql.Literal(password)))
            else:
                cursor.execute(sql.SQL("CREATE ROLE {} WITH LOGIN PASSWORD {}").format(role, sql.Literal(password)))
            cursor.execute("SELECT current_database()")
            database = cursor.fetchone()[0]
            cursor.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(database), role))
            cursor.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role))
            for table in CATALOG + AUTH_READ:
                cursor.execute(sql.SQL("GRANT SELECT ON TABLE {} TO {}").format(sql.Identifier(table), role))
            for table in LIVE_READ:
                cursor.execute(sql.SQL("REVOKE INSERT, UPDATE, DELETE ON TABLE {} FROM {}").format(sql.Identifier(table), role))
                cursor.execute(sql.SQL("GRANT SELECT ON TABLE {} TO {}").format(sql.Identifier(table), role))
            # The portal may verify codes (read, advance last_used_step) but never create or replace devices.
            cursor.execute(sql.SQL("GRANT SELECT ON TABLE {} TO {}").format(sql.Identifier("operations_totpdevice"), role))
            cursor.execute(sql.SQL("GRANT UPDATE (last_used_step) ON TABLE {} TO {}").format(
                sql.Identifier("operations_totpdevice"), role))
            cursor.execute(sql.SQL("GRANT UPDATE (last_login) ON TABLE auth_user TO {}").format(role))
            for table in PORTAL_WRITE:
                cursor.execute(sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE {} TO {}").format(sql.Identifier(table), role))
            for table in ("operations_auditevent",):
                cursor.execute(sql.SQL("GRANT USAGE, SELECT ON SEQUENCE {} TO {}").format(
                    sql.Identifier(table + "_id_seq"), role))
        self.stdout.write("Restricted portal role provisioned")
