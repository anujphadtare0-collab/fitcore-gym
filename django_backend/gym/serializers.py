import uuid
from datetime import datetime, timedelta
import re
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.db import transaction
from django.core.files.storage import default_storage
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import serializers

from .models import (
    Attendance, ContactInquiry, DietPlan, DietPlanContent, Equipment, GymNotification, GymSetting, LegacyUser, Member,
    EquipmentCatalogEntry, MemberDiet, MemberProgress, MemberWellnessProfile, MembershipPlan, Payment,
    Trainer, TrainerSchedule, WorkoutPlan, WorkoutPlanContent,
)


def validate_equipment_upload(upload):
    if upload.size > 8 * 1024 * 1024:
        raise serializers.ValidationError("Images must be 8 MB or smaller.")
    signature = upload.read(12)
    upload.seek(0)
    valid = ((signature.startswith(b"\xff\xd8\xff"), ".jpg"), (signature.startswith(b"\x89PNG\r\n\x1a\n"), ".png"), (signature.startswith(b"RIFF") and signature[8:12] == b"WEBP", ".webp"))
    for is_valid, extension in valid:
        if is_valid:
            upload.equipment_extension = extension
            return upload
    raise serializers.ValidationError("Upload a valid JPEG, PNG, or WebP image.")


class RelatedJSONField(serializers.JSONField):
    def __init__(self, related_name, field_name, default_value=None, **kwargs):
        self.related_name = related_name
        self.field_name = field_name
        self.default_value = default_value
        super().__init__(**kwargs)

    def get_attribute(self, instance):
        related = getattr(instance, self.related_name, None)
        return getattr(related, self.field_name, self.default_value) if related else self.default_value


class MemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = Member
        fields = ["member_id", "full_name", "email", "phone", "gender", "join_date", "membership_type", "membership_end", "status"]
        read_only_fields = ["member_id"]

    def validate_email(self, value):
        qs = Member.objects.filter(email__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A member with this email already exists.")
        return value


class TrainerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Trainer
        fields = ["trainer_id", "trainer_name", "email", "phone", "specialization", "experience", "status"]

    def validate_experience(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Experience cannot be negative.")
        return value


class WorkoutPlanSerializer(serializers.ModelSerializer):
    trainer_id = serializers.PrimaryKeyRelatedField(source="trainer", queryset=Trainer.objects.all(), allow_null=True, required=False)
    trainer_name = serializers.CharField(source="trainer.trainer_name", read_only=True, allow_null=True)
    duration_days = RelatedJSONField("plan_content", "duration_days", default_value=28, required=False)
    weekly_schedule = RelatedJSONField("plan_content", "weekly_schedule", default_value={}, required=False)
    trainer_instructions = RelatedJSONField("plan_content", "trainer_instructions", default_value="", required=False)

    class Meta:
        model = WorkoutPlan
        fields = ["workout_plan_id", "trainer_id", "trainer_name", "title", "goal", "difficulty_level", "description", "duration_days", "weekly_schedule", "trainer_instructions"]

    def validate_duration_days(self, value):
        if not isinstance(value, int) or not 1 <= value <= 365:
            raise serializers.ValidationError("Duration must be between 1 and 365 days.")
        return value

    @transaction.atomic
    def create(self, validated_data):
        content = {key: validated_data.pop(key) for key in ("duration_days", "weekly_schedule", "trainer_instructions") if key in validated_data}
        plan = super().create(validated_data)
        if content:
            WorkoutPlanContent.objects.create(plan=plan, **content)
        return plan

    @transaction.atomic
    def update(self, instance, validated_data):
        content = {key: validated_data.pop(key) for key in ("duration_days", "weekly_schedule", "trainer_instructions") if key in validated_data}
        plan = super().update(instance, validated_data)
        if content:
            record, _ = WorkoutPlanContent.objects.get_or_create(plan=plan)
            for key, value in content.items():
                setattr(record, key, value)
            record.save()
        return plan


class MemberWellnessProfileSerializer(serializers.ModelSerializer):
    member_id = serializers.IntegerField(source="member.member_id", read_only=True)
    full_name = serializers.CharField(source="member.full_name", read_only=True)
    email = serializers.EmailField(source="member.email", read_only=True, allow_null=True)
    trainer_id = serializers.PrimaryKeyRelatedField(source="trainer", queryset=Trainer.objects.all(), allow_null=True, required=False)
    trainer_name = serializers.CharField(source="trainer.trainer_name", read_only=True, allow_null=True)

    class Meta:
        model = MemberWellnessProfile
        fields = ["member_id", "full_name", "email", "age", "height_cm", "body_weight_kg", "food_preferences", "food_allergies", "dietary_restrictions", "fitness_experience", "fitness_goals", "exercise_limitations", "trainer_id", "trainer_name", "updated_at"]
        read_only_fields = ["member_id", "full_name", "email", "updated_at"]

    def validate_age(self, value):
        if value is not None and not 5 <= value <= 120:
            raise serializers.ValidationError("Enter an age between 5 and 120.")
        return value

    def validate_height_cm(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Height must be greater than zero.")
        return value

    def validate_body_weight_kg(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Body weight must be greater than zero.")
        return value


class MemberProgressSerializer(serializers.ModelSerializer):
    member_id = serializers.PrimaryKeyRelatedField(source="member", queryset=Member.objects.all())
    member_name = serializers.CharField(source="member.full_name", read_only=True)

    class Meta:
        model = MemberProgress
        fields = ["member_progress_id", "member_id", "member_name", "recorded_on", "weight_kg", "body_fat_percent", "chest_cm", "waist_cm", "hips_cm", "workout_sessions_completed", "notes", "created_at"]
        read_only_fields = ["member_progress_id", "member_name", "created_at"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        for field in ("weight_kg", "chest_cm", "waist_cm", "hips_cm"):
            value = attrs.get(field)
            if value is not None and value <= 0:
                raise serializers.ValidationError({field: "Enter a value greater than zero."})
        body_fat = attrs.get("body_fat_percent")
        if body_fat is not None and not 0 <= body_fat <= 100:
            raise serializers.ValidationError({"body_fat_percent": "Enter a percentage from 0 to 100."})
        return attrs


class GymNotificationSerializer(serializers.ModelSerializer):
    member_id = serializers.PrimaryKeyRelatedField(source="member", queryset=Member.objects.all(), required=False, allow_null=True)
    member_name = serializers.CharField(source="member.full_name", read_only=True, allow_null=True)

    class Meta:
        model = GymNotification
        fields = ["notification_id", "member_id", "member_name", "title", "message", "category", "published_at", "expires_at", "is_active", "created_at"]
        read_only_fields = ["notification_id", "member_name", "created_at"]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        expires = attrs.get("expires_at", getattr(self.instance, "expires_at", None))
        published = attrs.get("published_at", getattr(self.instance, "published_at", None))
        if expires and published and expires < published:
            raise serializers.ValidationError({"expires_at": "Expiry must be after the publish time."})
        return attrs


class GymSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = GymSetting
        fields = ["setting_id", "key", "value", "description", "updated_at"]
        read_only_fields = ["setting_id", "updated_at"]

class AttendanceSerializer(serializers.ModelSerializer):
    member_id = serializers.PrimaryKeyRelatedField(source="member", queryset=Member.objects.all())
    full_name = serializers.CharField(source="member.full_name", read_only=True)
    email = serializers.EmailField(source="member.email", read_only=True, allow_null=True)
    total_duration_minutes = serializers.SerializerMethodField()
    check_in_at = serializers.SerializerMethodField()
    check_out_at = serializers.SerializerMethodField()

    class Meta:
        model = Attendance
        fields = ["attendance_id", "member_id", "full_name", "email", "visit_date", "in_time", "out_time", "check_in_at", "check_out_at", "total_duration_minutes", "status"]
        read_only_fields = ["attendance_id", "full_name", "email", "check_in_at", "check_out_at", "total_duration_minutes"]

    def update(self, instance, validated_data):
        visit_date = validated_data.get("visit_date", instance.visit_date)
        if "visit_date" in validated_data or "in_time" in validated_data:
            check_in = validated_data.get("in_time", instance.in_time)
            validated_data["check_in_at"] = timezone.make_aware(datetime.combine(visit_date, check_in)) if check_in else None
        if "visit_date" in validated_data or "out_time" in validated_data:
            check_out = validated_data.get("out_time", instance.out_time)
            validated_data["check_out_at"] = timezone.make_aware(datetime.combine(visit_date, check_out)) if check_out else None
        return super().update(instance, validated_data)

    def get_total_duration_minutes(self, item):
        if item.check_in_at and item.check_out_at:
            return max(0, int((item.check_out_at - item.check_in_at).total_seconds() // 60))
        if not item.in_time or not item.out_time:
            return None
        seconds = (item.out_time.hour * 3600 + item.out_time.minute * 60 + item.out_time.second) - (item.in_time.hour * 3600 + item.in_time.minute * 60 + item.in_time.second)
        return max(0, (seconds if seconds >= 0 else seconds + 86400) // 60)

    def get_check_in_at(self, item):
        if item.check_in_at:
            return item.check_in_at.isoformat()
        return f"{item.visit_date.isoformat()}T{item.in_time.isoformat()}" if item.visit_date and item.in_time else None

    def get_check_out_at(self, item):
        if item.check_out_at:
            return item.check_out_at.isoformat()
        return f"{item.visit_date.isoformat()}T{item.out_time.isoformat()}" if item.visit_date and item.out_time else None


class DietPlanSerializer(serializers.ModelSerializer):
    meals = RelatedJSONField("plan_content", "meals", required=False)
    hydration_guidance = RelatedJSONField("plan_content", "hydration_guidance", default_value="", required=False)
    additional_notes = RelatedJSONField("plan_content", "additional_notes", default_value="", required=False)

    class Meta:
        model = DietPlan
        fields = ["diet_plan_id", "plan_name", "goal", "daily_calories", "description", "meals", "hydration_guidance", "additional_notes"]
        extra_kwargs = {"daily_calories": {"required": False, "allow_null": True}}

    def validate_daily_calories(self, value):
        if value is not None and not 1 <= value <= 10000:
            raise serializers.ValidationError("Enter an admin-approved daily calorie value between 1 and 10000, or leave it blank.")
        return value

    def validate_meals(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Meals must be a JSON object organized by day.")
        week = value.get("week_1")
        if week is None:
            return value
        if not isinstance(week, dict):
            raise serializers.ValidationError({"week_1": "Provide Day 1 through Day 7 menus."})
        if set(week) != {f"Day {day}" for day in range(1, 8)}:
            raise serializers.ValidationError({"week_1": "A weekly diet plan must include Day 1 through Day 7."})
        for day, menu in week.items():
            if not isinstance(menu, dict):
                raise serializers.ValidationError({"week_1": {day: "Each day must contain meal entries."}})
            for label, meal in menu.items():
                if isinstance(meal, str):
                    continue
                if not isinstance(meal, dict):
                    raise serializers.ValidationError({"week_1": {day: {label: "Each meal must be text or a meal object."}}})
                for field in ("image_url", "image_path", "image_source"):
                    image_value = meal.get(field)
                    if not image_value:
                        continue
                    if not isinstance(image_value, str):
                        raise serializers.ValidationError({"week_1": {day: {label: {field: "Enter an HTTPS photo URL or a local media/assets path."}}}})
                    if field == "image_source":
                        allowed = urlsplit(image_value).scheme == "https"
                    else:
                        allowed = urlsplit(image_value).scheme == "https" or image_value.startswith(("/media/", "/assets/"))
                    if not allowed:
                        raise serializers.ValidationError({"week_1": {day: {label: {field: "Enter an HTTPS photo URL or a local media/assets path."}}}})
                nutrition = meal.get("nutrition", {})
                if not isinstance(nutrition, dict):
                    raise serializers.ValidationError({"week_1": {day: {label: "Nutrition values must be an object."}}})
                for field in ("calories_kcal", "protein_g", "carbohydrates_g", "fat_g", "fiber_g"):
                    amount = nutrition.get(field)
                    if amount in (None, ""):
                        continue
                    try:
                        numeric = float(amount)
                    except (TypeError, ValueError):
                        raise serializers.ValidationError({"week_1": {day: {label: {field: "Enter a non-negative number."}}}})
                    if numeric < 0 or numeric > 10000:
                        raise serializers.ValidationError({"week_1": {day: {label: {field: "Enter a value from 0 to 10000."}}}})
        return value

    @transaction.atomic
    def create(self, validated_data):
        content = {key: validated_data.pop(key) for key in ("meals", "hydration_guidance", "additional_notes") if key in validated_data}
        plan = super().create(validated_data)
        if content:
            DietPlanContent.objects.create(plan=plan, **content)
        return plan

    @transaction.atomic
    def update(self, instance, validated_data):
        content = {key: validated_data.pop(key) for key in ("meals", "hydration_guidance", "additional_notes") if key in validated_data}
        plan = super().update(instance, validated_data)
        if content:
            record, _ = DietPlanContent.objects.get_or_create(plan=plan)
            for key, value in content.items():
                setattr(record, key, value)
            record.save()
        return plan


class MemberDietSerializer(serializers.ModelSerializer):
    member_id = serializers.PrimaryKeyRelatedField(source="member", queryset=Member.objects.all())
    diet_plan_id = serializers.PrimaryKeyRelatedField(source="diet_plan", queryset=DietPlan.objects.all())
    member_name = serializers.CharField(source="member.full_name", read_only=True)
    plan_name = serializers.CharField(source="diet_plan.plan_name", read_only=True)

    class Meta:
        model = MemberDiet
        fields = ["member_diet_id", "member_id", "member_name", "diet_plan_id", "plan_name", "start_date", "end_date", "notes"]

    def validate(self, attrs):
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": "End date must be on or after the plan start date."})
        return attrs


class MemberProgramUpdateSerializer(serializers.Serializer):
    diet_plan_id = serializers.PrimaryKeyRelatedField(source="diet_plan", queryset=DietPlan.objects.all())
    workout_plan_id = serializers.PrimaryKeyRelatedField(source="workout", queryset=WorkoutPlan.objects.all())
    start_date = serializers.DateField()
    diet_notes = serializers.CharField(required=False, allow_blank=True)
    workout_notes = serializers.CharField(required=False, allow_blank=True)


class EquipmentSerializer(serializers.ModelSerializer):
    image = serializers.FileField(write_only=True, required=False, allow_null=True)
    catalog_guide = serializers.SerializerMethodField()
    is_maintenance_due = serializers.SerializerMethodField()
    is_available = serializers.SerializerMethodField()

    class Meta:
        model = Equipment
        fields = ["equipment_id", "equipment_name", "category", "purchase_date", "last_maintenance_date", "next_maintenance_date", "condition_status", "notes", "image_path", "image", "catalog_guide", "is_maintenance_due", "is_available"]
        read_only_fields = ["equipment_id", "image_path", "catalog_guide", "is_maintenance_due", "is_available"]

    def validate_condition_status(self, value):
        valid = {"Excellent", "Good", "Needs Maintenance", "Under Maintenance", "Out of Service"}
        if value not in valid:
            raise serializers.ValidationError(f"Choose one of: {', '.join(sorted(valid))}.")
        return value

    def validate_image(self, upload):
        return validate_equipment_upload(upload)

    def _save_image(self, upload):
        path = default_storage.save(f"equipment/inventory-{uuid.uuid4().hex}{upload.equipment_extension}", upload)
        return f"{settings.MEDIA_URL.rstrip('/')}/{path}"

    def create(self, validated_data):
        upload = validated_data.pop("image", None)
        if upload:
            validated_data["image_path"] = self._save_image(upload)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        upload = validated_data.pop("image", None)
        previous = instance.image_path or ""
        if upload:
            validated_data["image_path"] = self._save_image(upload)
        updated = super().update(instance, validated_data)
        if upload and previous.startswith(settings.MEDIA_URL):
            default_storage.delete(previous[len(settings.MEDIA_URL):])
        return updated

    def get_catalog_guide(self, item):
        name = (item.equipment_name or "").strip()
        guide_aliases = {
            "bench press": "Bench",
            "cycle": "Exercise Bike",
            "stationary bike": "Exercise Bike",
            "cable machine": "Cable Crossover",
            "mat": "Exercise Mat",
            "gym mat": "Exercise Mat",
        }
        guide = EquipmentCatalogEntry.objects.filter(name__iexact=name).first()
        if not guide:
            guide_name = guide_aliases.get(name.lower())
            if guide_name:
                guide = EquipmentCatalogEntry.objects.filter(name__iexact=guide_name).first()
        if not guide:
            return None
        return {
            "slug": guide.slug, "name": guide.name, "image_path": guide.image_path,
            "purpose": guide.purpose, "how_it_works": guide.how_it_works,
            "usage_instructions": guide.usage_instructions,
            "safety_precautions": guide.safety_precautions, "benefits": guide.benefits,
            "muscles_involved": guide.muscles_involved,
            "video_url": guide.video_url, "video_credit": guide.video_credit,
        }

    def get_is_maintenance_due(self, item):
        status_value = (item.condition_status or "").strip().lower()
        legacy = {"maintenance_due": "needs maintenance", "out_of_service": "out of service", "operational": "good"}.get(status_value, status_value)
        return legacy in {"needs maintenance", "under maintenance", "out of service"} or bool(item.next_maintenance_date and item.next_maintenance_date <= timezone.localdate())

    def get_is_available(self, item):
        status_value = (item.condition_status or "").strip().lower()
        unavailable = {"needs maintenance", "under maintenance", "out of service", "maintenance_due", "out_of_service"}
        return status_value not in unavailable and not (item.next_maintenance_date and item.next_maintenance_date <= timezone.localdate())

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["condition_status"] = {"operational": "Good", "maintenance_due": "Needs Maintenance", "out_of_service": "Out of Service"}.get((instance.condition_status or "").lower(), instance.condition_status or "Good")
        return data


class EquipmentCatalogSerializer(serializers.ModelSerializer):
    image = serializers.FileField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = EquipmentCatalogEntry
        fields = ["id", "slug", "name", "category", "purpose", "muscles_involved", "how_it_works", "usage_instructions", "safety_precautions", "benefits", "trainer_guidance", "image_path", "image_credit", "image_source", "image_license", "video_url", "video_credit", "image", "created_at", "updated_at"]
        read_only_fields = ["id", "slug", "image_path", "created_at", "updated_at"]

    def validate_image(self, upload):
        if upload.size > 8 * 1024 * 1024:
            raise serializers.ValidationError("Images must be 8 MB or smaller.")
        signature = upload.read(12)
        upload.seek(0)
        valid = (
            (signature.startswith(b"\xff\xd8\xff"), ".jpg"),
            (signature.startswith(b"\x89PNG\r\n\x1a\n"), ".png"),
            (signature.startswith(b"RIFF") and signature[8:12] == b"WEBP", ".webp"),
        )
        for is_valid, extension in valid:
            if is_valid:
                upload.equipment_extension = extension
                return upload
        raise serializers.ValidationError("Upload a valid JPEG, PNG, or WebP image.")

    def validate_video_url(self, value):
        if not value:
            return ""
        try:
            parsed = urlsplit(value)
        except ValueError:
            raise serializers.ValidationError("Enter a valid YouTube video URL.")
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or host not in {
            "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be",
        }:
            raise serializers.ValidationError("Use a public HTTPS YouTube watch, short, or embed URL.")
        if host == "youtu.be":
            video_id = parsed.path.strip("/").split("/")[0]
        elif parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif parsed.path.startswith(("/embed/", "/shorts/")):
            video_id = parsed.path.split("/")[2]
        else:
            video_id = ""
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            raise serializers.ValidationError("The YouTube URL must identify a single video.")
        return value

    def _save_upload(self, upload):
        path = default_storage.save(f"equipment/{uuid.uuid4().hex}{upload.equipment_extension}", upload)
        return f"{settings.MEDIA_URL.rstrip('/')}/{path}"

    def create(self, validated_data):
        upload = validated_data.pop("image", None)
        base_slug = slugify(validated_data["name"])[:100] or "equipment"
        validated_data["slug"] = f"{base_slug}-{uuid.uuid4().hex[:8]}"
        if upload:
            validated_data["image_path"] = self._save_upload(upload)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        upload = validated_data.pop("image", None)
        old_path = instance.image_path
        if upload:
            validated_data["image_path"] = self._save_upload(upload)
        instance = super().update(instance, validated_data)
        if upload and old_path.startswith(settings.MEDIA_URL):
            default_storage.delete(old_path[len(settings.MEDIA_URL):])
        return instance


class TrainerScheduleSerializer(serializers.ModelSerializer):
    trainer_id = serializers.PrimaryKeyRelatedField(source="trainer", queryset=Trainer.objects.all())
    trainer_name = serializers.CharField(source="trainer.trainer_name", read_only=True)

    class Meta:
        model = TrainerSchedule
        fields = ["schedule_id", "trainer_id", "trainer_name", "schedule_date", "start_time", "end_time", "activity"]


class MembershipPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = MembershipPlan
        fields = ["id", "name", "duration_days", "price", "description", "is_active"]

    def validate_duration_days(self, value):
        if value <= 0:
            raise serializers.ValidationError("Duration must be at least one day.")
        return value

    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Price cannot be negative.")
        return value


class PaymentSerializer(serializers.ModelSerializer):
    member_id = serializers.PrimaryKeyRelatedField(source="member", queryset=Member.objects.all())
    member_name = serializers.CharField(source="member.full_name", read_only=True)

    class Meta:
        model = Payment
        fields = ["id", "member_id", "member_name", "amount", "payment_date", "method", "reference", "status"]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Payment amount must be greater than zero.")
        return value


class MemberRegistrationSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=100)
    email = serializers.EmailField(max_length=120)
    password = serializers.CharField(min_length=10, write_only=True, trim_whitespace=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    gender = serializers.CharField(max_length=20, required=False, allow_blank=True)

    def validate_email(self, value):
        email = value.strip().lower()
        existing_member = Member.objects.filter(email__iexact=email).first()
        if LegacyUser.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        if existing_member and (existing_member.status or "").lower() != "active":
            raise serializers.ValidationError("This member record is inactive. Contact the gym administrator.")
        return email

    @transaction.atomic
    def create(self, validated_data):
        from django.contrib.auth.hashers import make_password
        from .starter_plans import ensure_week_one_assignments

        email = validated_data["email"]
        member = Member.objects.filter(email__iexact=email).first()
        is_new_member = member is None
        if not member:
            member = Member.objects.create(
                full_name=validated_data["full_name"], email=email,
                phone=validated_data.get("phone", ""), gender=validated_data.get("gender", ""),
                join_date=timezone.localdate(), status="Active",
            )
        assignment_start = member.join_date if is_new_member else timezone.localdate()
        ensure_week_one_assignments(member, assignment_start or timezone.localdate())
        LegacyUser.objects.create(email=email, password_hash=make_password(validated_data["password"]), role="member", member=member)
        return member


class MembershipAssignmentSerializer(serializers.Serializer):
    plan_id = serializers.IntegerField()
    start_date = serializers.DateField(required=False)

    def validate_plan_id(self, value):
        if not MembershipPlan.objects.filter(pk=value, is_active=True).exists():
            raise serializers.ValidationError("Choose an active membership plan.")
        return value

    @transaction.atomic
    def save(self, **kwargs):
        member = self.context["member"]
        plan = MembershipPlan.objects.get(pk=self.validated_data["plan_id"], is_active=True)
        start = self.validated_data.get("start_date", timezone.localdate())
        member.membership_type = plan.name
        member.membership_end = start + timedelta(days=plan.duration_days)
        member.status = "Active"
        member.save(update_fields=["membership_type", "membership_end", "status"])
        return member


class ContactInquirySerializer(serializers.ModelSerializer):
    submission_id = serializers.UUIDField(write_only=True)
    website = serializers.CharField(write_only=True, required=False, allow_blank=True, max_length=200)

    class Meta:
        model = ContactInquiry
        fields = ["id", "name", "email", "phone", "subject", "message", "created_at", "status", "submission_id", "website"]
        read_only_fields = ["id", "created_at", "status"]

    def validate_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Enter your full name.")
        return value

    def validate_phone(self, value):
        value = value.strip()
        digits = sum(character.isdigit() for character in value)
        if digits < 7 or digits > 15:
            raise serializers.ValidationError("Enter a valid phone number with 7 to 15 digits.")
        return value

    def validate_subject(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Please enter a subject.")
        return value

    def validate_message(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Please include at least 10 characters.")
        return value.strip()

    def validate_website(self, value):
        if value.strip():
            raise serializers.ValidationError("Invalid submission.")
        return value


class ContactMessageAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactInquiry
        fields = ["id", "name", "email", "phone", "subject", "message", "created_at", "status", "email_sent_at"]
        read_only_fields = ["id", "name", "email", "phone", "subject", "message", "created_at", "email_sent_at"]

    def validate_status(self, value):
        if value not in {"Unread", "Read", "Replied"}:
            raise serializers.ValidationError("Status must be Unread, Read, or Replied.")
        return value
