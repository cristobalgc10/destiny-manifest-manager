from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('operations', '0008_live_capture_request')]
    operations = [migrations.CreateModel(
        name='ItemCatalogEntry',
        fields=[('revision_id', models.BigIntegerField(primary_key=True, serialize=False)),
                *[(name, models.TextField()) for name in ('locale', 'key', 'name')],
                *[(name, models.PositiveSmallIntegerField()) for name in ('item_type', 'subtype', 'tier')],
                ('tier_name', models.TextField()),
                *[(name, models.PositiveSmallIntegerField()) for name in ('class_type', 'damage_type')],
                *[(name, models.TextField()) for name in ('slot', 'type_name', 'icon', 'image')]],
        options={'db_table': 'public_item_catalog', 'indexes': [models.Index(fields=['locale', 'item_type', 'name', 'key'], name='item_catalog_browse')]},
    )]
