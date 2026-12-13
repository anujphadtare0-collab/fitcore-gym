import django.utils.timezone
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("gym", "0011_distinct_weekly_diet_menus")]

    operations = [
        migrations.CreateModel(
            name="MemberProgress",
            fields=[
                ("member_progress_id", models.AutoField(primary_key=True, serialize=False)),
                ("recorded_on", models.DateField(default=django.utils.timezone.localdate)),
                ("weight_kg", models.DecimalField(blank=True, decimal_places=2, max_digits=6, null=True)),
                ("body_fat_percent", models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True)),
                ("chest_cm", models.DecimalField(blank=True, decimal_places=2, max_digits=6, null=True)),
                ("waist_cm", models.DecimalField(blank=True, decimal_places=2, max_digits=6, null=True)),
                ("hips_cm", models.DecimalField(blank=True, decimal_places=2, max_digits=6, null=True)),
                ("workout_sessions_completed", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("notes", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("member", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="progress_records", to="gym.member")),
            ],
            options={"db_table": "gym_member_progress", "ordering": ["-recorded_on", "-member_progress_id"]},
        ),
    ]
