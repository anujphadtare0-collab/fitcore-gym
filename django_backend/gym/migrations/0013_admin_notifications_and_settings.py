import django.utils.timezone
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("gym", "0012_member_progress")]

    operations = [
        migrations.CreateModel(
            name="GymNotification",
            fields=[
                ("notification_id", models.AutoField(primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=120)),
                ("message", models.TextField()),
                ("category", models.CharField(choices=[("General", "General"), ("Membership", "Membership"), ("Training", "Training"), ("Schedule", "Schedule")], default="General", max_length=20)),
                ("published_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("expires_at", models.DateTimeField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("member", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="gym_notifications", to="gym.member")),
            ],
            options={"db_table": "gym_notifications", "ordering": ["-published_at", "-notification_id"]},
        ),
        migrations.CreateModel(
            name="GymSetting",
            fields=[
                ("setting_id", models.AutoField(primary_key=True, serialize=False)),
                ("key", models.SlugField(max_length=80, unique=True)),
                ("value", models.TextField(blank=True, default="")),
                ("description", models.CharField(blank=True, default="", max_length=240)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"db_table": "gym_settings", "ordering": ["key"]},
        ),
    ]
