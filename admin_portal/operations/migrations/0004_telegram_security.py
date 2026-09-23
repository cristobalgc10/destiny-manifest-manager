from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("operations", "0003_definition_search")]
    operations = [
        migrations.CreateModel(
            name="TelegramSettings",
            fields=[
                ("id", models.PositiveSmallIntegerField(default=1, primary_key=True, serialize=False)),
                ("enabled", models.BooleanField(default=False)),
                ("chat_id", models.CharField(blank=True, max_length=128)),
                ("token_ciphertext", models.TextField(blank=True)),
                ("alert_failure", models.BooleanField(default=True)),
                ("alert_interruption", models.BooleanField(default=True)),
                ("alert_low_space", models.BooleanField(default=True)),
                ("alert_success", models.BooleanField(default=False)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.CreateModel(
            name="NotificationDelivery",
            fields=[
                ("event_key", models.CharField(max_length=200, primary_key=True, serialize=False)),
                ("kind", models.CharField(max_length=32)),
                ("message", models.TextField()),
                ("status", models.CharField(default="pending", max_length=16)),
                ("attempts", models.PositiveSmallIntegerField(default=0)),
                ("next_attempt_at", models.DateTimeField(blank=True, null=True)),
                ("last_error", models.CharField(blank=True, max_length=120)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("sent_at", models.DateTimeField(blank=True, null=True)),
            ],
        ),
        migrations.CreateModel(
            name="LoginAttempt",
            fields=[
                ("key", models.CharField(max_length=64, primary_key=True, serialize=False)),
                ("failures", models.PositiveSmallIntegerField(default=0)),
                ("first_at", models.DateTimeField()),
                ("blocked_until", models.DateTimeField(blank=True, null=True)),
            ],
        ),
    ]
