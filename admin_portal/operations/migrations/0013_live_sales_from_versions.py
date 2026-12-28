import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('operations', '0012_liveobservation_interactables')]
    operations = [
        migrations.AlterField(model_name='livesale', name='vendor', field=models.ForeignKey(
            on_delete=django.db.models.deletion.CASCADE, related_name='+', to='operations.livevendor')),
        # Which versions sell an item. public_item_sources must use this same expression.
        migrations.RunSQL(
            """CREATE INDEX live_version_items ON operations_liveinventoryversion USING gin (
                 string_to_array(translate(jsonb_path_query_array(entries, '$[*].item_hash')::text, '[]" ', ''), ','))""",
            'DROP INDEX live_version_items'),
    ]
