from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def create_default_schedule(apps, schema_editor):
    apps.get_model("operations", "ManifestSchedule").objects.create(id="manifest")


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="ManifestSchedule",
            fields=[
                ("id", models.CharField(default="manifest", max_length=32, primary_key=True, serialize=False)),
                ("enabled", models.BooleanField(default=True)),
                ("timezone", models.CharField(default="UTC", max_length=64)),
                ("mode", models.CharField(default="hourly", max_length=16)),
                ("interval_hours", models.PositiveSmallIntegerField(default=1)),
                ("minute", models.PositiveSmallIntegerField(default=17)),
                ("local_times", models.JSONField(default=list)),
                ("weekdays", models.JSONField(default=list)),
                ("last_checked_at", models.DateTimeField(blank=True, null=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.CreateModel(
            name="AuditEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(max_length=64)),
                ("details", models.JSONField(default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.RunPython(create_default_schedule, migrations.RunPython.noop),
    ]
