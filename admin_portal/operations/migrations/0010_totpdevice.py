from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('operations', '0009_item_catalog'),
    ]
    operations = [migrations.CreateModel(
        name='TOTPDevice',
        fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('secret_encrypted', models.TextField()),
            ('last_used_step', models.BigIntegerField(blank=True, null=True)),
            ('created_at', models.DateTimeField(auto_now_add=True)),
            ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='totp_device',
                                          to=settings.AUTH_USER_MODEL)),
        ],
    )]
