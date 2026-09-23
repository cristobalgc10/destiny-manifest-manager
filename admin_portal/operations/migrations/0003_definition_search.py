from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("operations", "0002_jobrequest")]
    operations = [
        migrations.RunSQL(
            sql="""
                CREATE EXTENSION IF NOT EXISTS pg_trgm;
                CREATE TABLE definition_search (
                    revision_id bigint PRIMARY KEY,
                    locale text NOT NULL,
                    type text NOT NULL,
                    key text NOT NULL,
                    name text NOT NULL DEFAULT ''
                );
                CREATE INDEX definition_search_locale_type_key ON definition_search(locale, type, key);
                CREATE INDEX definition_search_name_trgm ON definition_search USING gin(name gin_trgm_ops);
            """,
            reverse_sql="""
                DROP TABLE definition_search;
            """,
        ),
    ]
