from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('operations', '0011_loginattempt_lock_level')]
    operations = [migrations.AddField(
        model_name='liveobservation', name='interactables', field=models.JSONField(null=True),
    )]
