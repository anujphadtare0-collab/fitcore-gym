from django.conf import settings
from django.db import models
from django.utils import timezone


class Member(models.Model):
    member_id = models.AutoField(primary_key=True)
    full_name = models.CharField(max_length=100)
    email = models.EmailField(max_length=120, null=True, blank=True, unique=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    gender = models.CharField(max_length=20, null=True, blank=True)
    join_date = models.DateField(null=True, blank=True)
    membership_type = models.CharField(max_length=40, null=True, blank=True)
    membership_end = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, null=True, blank=True, default="Active")

    class Meta:
        managed = False
        db_table = "members"
        ordering = ["-member_id"]


class MemberWellnessProfile(models.Model):
    member = models.OneToOneField(Member, primary_key=True, db_column="member_id", db_constraint=False, related_name="wellness_profile", on_delete=models.CASCADE)
    age = models.PositiveSmallIntegerField(null=True, blank=True)
    height_cm = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    body_weight_kg = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    food_preferences = models.TextField(blank=True, default="")
    food_allergies = models.TextField(blank=True, default="")
    dietary_restrictions = models.TextField(blank=True, default="")
    fitness_experience = models.CharField(max_length=40, blank=True, default="")
    fitness_goals = models.TextField(blank=True, default="")
    exercise_limitations = models.TextField(blank=True, default="")
    trainer = models.ForeignKey("Trainer", null=True, blank=True, db_constraint=False, on_delete=models.SET_NULL)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "gym_member_wellness_profiles"


class MemberProgress(models.Model):
    member_progress_id = models.AutoField(primary_key=True)
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="progress_records")
    recorded_on = models.DateField(default=timezone.localdate)
    weight_kg = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    body_fat_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    chest_cm = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    waist_cm = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    hips_cm = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    workout_sessions_completed = models.PositiveSmallIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gym_member_progress"
        ordering = ["-recorded_on", "-member_progress_id"]


class GymNotification(models.Model):
    class Category(models.TextChoices):
        GENERAL = "General", "General"
        MEMBERSHIP = "Membership", "Membership"
        TRAINING = "Training", "Training"
        SCHEDULE = "Schedule", "Schedule"

    notification_id = models.AutoField(primary_key=True)
    member = models.ForeignKey(Member, null=True, blank=True, on_delete=models.CASCADE, related_name="gym_notifications")
    title = models.CharField(max_length=120)
    message = models.TextField()
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.GENERAL)
    published_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "gym_notifications"
        ordering = ["-published_at", "-notification_id"]


class GymSetting(models.Model):
    setting_id = models.AutoField(primary_key=True)
    key = models.SlugField(max_length=80, unique=True)
    value = models.TextField(blank=True, default="")
    description = models.CharField(max_length=240, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "gym_settings"
        ordering = ["key"]


class Trainer(models.Model):
    trainer_id = models.AutoField(primary_key=True)
    trainer_name = models.CharField(max_length=100)
    email = models.EmailField(max_length=120, null=True, blank=True, unique=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    specialization = models.CharField(max_length=100, null=True, blank=True)
    experience = models.IntegerField(null=True, blank=True, default=0)
    status = models.CharField(max_length=20, null=True, blank=True, default="Active")

    class Meta:
        managed = False
        db_table = "trainers"
        ordering = ["-trainer_id"]


class WorkoutPlan(models.Model):
    workout_plan_id = models.AutoField(primary_key=True)
    trainer = models.ForeignKey(Trainer, db_column="trainer_id", null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=100)
    goal = models.CharField(max_length=100, null=True, blank=True)
    difficulty_level = models.CharField(max_length=30, null=True, blank=True)
    description = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "workout_plans"
        ordering = ["-workout_plan_id"]


class WorkoutPlanContent(models.Model):
    plan = models.OneToOneField(WorkoutPlan, primary_key=True, db_column="workout_plan_id", db_constraint=False, related_name="plan_content", on_delete=models.CASCADE)
    duration_days = models.PositiveSmallIntegerField(default=28)
    weekly_schedule = models.JSONField(default=dict)
    trainer_instructions = models.TextField(blank=True, default="")

    class Meta:
        db_table = "gym_workout_plan_content"


class Attendance(models.Model):
    attendance_id = models.AutoField(primary_key=True)
    member = models.ForeignKey(Member, db_column="member_id", on_delete=models.CASCADE)
    visit_date = models.DateField()
    in_time = models.TimeField(null=True, blank=True)
    out_time = models.TimeField(null=True, blank=True)
    check_in_at = models.DateTimeField(null=True, blank=True)
    check_out_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=30, null=True, blank=True, default="Present")

    class Meta:
        managed = False
        db_table = "attendance"
        ordering = ["-visit_date", "-attendance_id"]


class DietPlan(models.Model):
    diet_plan_id = models.AutoField(primary_key=True)
    plan_name = models.CharField(max_length=100)
    goal = models.CharField(max_length=100, null=True, blank=True)
    daily_calories = models.IntegerField(null=True, blank=True)
    description = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "diet_plans"
        ordering = ["-diet_plan_id"]


class DietPlanContent(models.Model):
    plan = models.OneToOneField(DietPlan, primary_key=True, db_column="diet_plan_id", db_constraint=False, related_name="plan_content", on_delete=models.CASCADE)
    meals = models.JSONField(default=dict)
    hydration_guidance = models.TextField(blank=True, default="")
    additional_notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "gym_diet_plan_content"


class MemberDiet(models.Model):
    member_diet_id = models.AutoField(primary_key=True)
    member = models.ForeignKey(Member, db_column="member_id", on_delete=models.CASCADE)
    diet_plan = models.ForeignKey(DietPlan, db_column="diet_plan_id", on_delete=models.CASCADE)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    notes = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "member_diet"
        ordering = ["-member_diet_id"]


class Equipment(models.Model):
    equipment_id = models.AutoField(primary_key=True)
    equipment_name = models.CharField(max_length=100)
    category = models.CharField(max_length=40, null=True, blank=True)
    purchase_date = models.DateField(null=True, blank=True)
    last_maintenance_date = models.DateField(null=True, blank=True)
    next_maintenance_date = models.DateField(null=True, blank=True)
    condition_status = models.CharField(max_length=30, null=True, blank=True, default="operational")
    notes = models.TextField(null=True, blank=True)
    image_path = models.CharField(max_length=500, null=True, blank=True, default="")

    class Meta:
        managed = False
        db_table = "equipment"
        ordering = ["-equipment_id"]


class EquipmentCatalogEntry(models.Model):
    class Category(models.TextChoices):
        CARDIO = "Cardio", "Cardio"
        STRENGTH = "Strength", "Strength"
        FREE_WEIGHTS = "Free Weights", "Free Weights"
        ACCESSORIES = "Accessories", "Accessories"

    slug = models.SlugField(max_length=120, unique=True)
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=24, choices=Category.choices)
    purpose = models.CharField(max_length=240)
    muscles_involved = models.TextField()
    how_it_works = models.TextField()
    usage_instructions = models.TextField()
    safety_precautions = models.TextField()
    benefits = models.TextField()
    trainer_guidance = models.TextField()
    image_path = models.CharField(max_length=500, blank=True, default="")
    image_credit = models.CharField(max_length=180, blank=True, default="")
    image_source = models.URLField(max_length=500, blank=True, default="")
    image_license = models.CharField(max_length=120, blank=True, default="")
    video_url = models.URLField(max_length=500, blank=True, default="")
    video_credit = models.CharField(max_length=180, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "gym_equipment_catalog"
        ordering = ["category", "name"]

    def __str__(self):
        return self.name


class TrainerSchedule(models.Model):
    schedule_id = models.AutoField(primary_key=True)
    trainer = models.ForeignKey(Trainer, db_column="trainer_id", on_delete=models.CASCADE)
    schedule_date = models.DateField()
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    activity = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "trainer_schedule"
        ordering = ["-schedule_date", "-schedule_id"]


class LegacyUser(models.Model):
    user_id = models.AutoField(primary_key=True)
    email = models.EmailField(max_length=120, unique=True)
    password_hash = models.CharField(max_length=100)
    role = models.CharField(max_length=10, default="member")
    member = models.ForeignKey(Member, db_column="member_id", null=True, blank=True, on_delete=models.CASCADE)

    class Meta:
        managed = False
        db_table = "users"


class MembershipPlan(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100, unique=True)
    duration_days = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        managed = False
        db_table = "membership_plans"
        ordering = ["name"]


class Payment(models.Model):
    id = models.BigAutoField(primary_key=True)
    member = models.ForeignKey(Member, db_column="member_id", db_constraint=False, related_name="payments", on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateField()
    method = models.CharField(max_length=40)
    reference = models.CharField(max_length=100)
    status = models.CharField(max_length=20)

    class Meta:
        managed = False
        db_table = "payments"
        ordering = ["-payment_date", "-id"]


class MemberWorkoutAssignment(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="workout_assignments")
    workout = models.ForeignKey(WorkoutPlan, on_delete=models.CASCADE, related_name="member_assignments")
    assigned_at = models.DateField(auto_now_add=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "gym_member_workout_assignments"
        constraints = [models.UniqueConstraint(fields=["member", "workout"], name="unique_member_workout")]


class ContactInquiry(models.Model):
    class Status(models.TextChoices):
        UNREAD = "Unread", "Unread"
        READ = "Read", "Read"
        REPLIED = "Replied", "Replied"

    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=32, blank=True, default="")
    subject = models.CharField(max_length=80)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.UNREAD)
    submission_id = models.UUIDField(unique=True, null=True, editable=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "contact_messages"
        ordering = ["-created_at"]


class PasswordResetToken(models.Model):
    user = models.ForeignKey(LegacyUser, db_constraint=False, on_delete=models.CASCADE, related_name="reset_tokens")
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["token_hash", "expires_at"])]


class AuthRefreshToken(models.Model):
    jti = models.CharField(max_length=36, unique=True)
    user_id = models.PositiveIntegerField()
    role = models.CharField(max_length=10)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "gym_auth_refresh_tokens"
        indexes = [models.Index(fields=["expires_at"])]


class GoogleIdentity(models.Model):
    user = models.OneToOneField(LegacyUser, db_constraint=False, on_delete=models.CASCADE, related_name="google_identity")
    google_sub = models.CharField(max_length=255, unique=True)
    email = models.EmailField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "gym_google_identities"
        indexes = [models.Index(fields=["email"])]
