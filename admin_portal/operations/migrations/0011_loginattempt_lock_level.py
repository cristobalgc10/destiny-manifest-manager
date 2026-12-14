from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('operations', '0010_totpdevice')]
    operations = [migrations.AddField(
        model_name='loginattempt', name='lock_level', field=models.PositiveSmallIntegerField(db_default=0),
    )]
