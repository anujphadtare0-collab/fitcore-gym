import hashlib
import csv
import logging
import secrets
import uuid
from functools import lru_cache
from datetime import datetime, timedelta, timezone as datetime_timezone

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth import logout as django_logout
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.core.mail import EmailMessage
from django.http import HttpResponse
from django.db import connection, transaction, DatabaseError
from django.db.models.deletion import ProtectedError
from django.db.models import Count, Exists, OuterRef, Q, Sum
from django.db.models.functions import TruncMonth, TruncDate
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.db import IntegrityError
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.exceptions import APIException, AuthenticationFailed, PermissionDenied, ValidationError as DRFValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser

from .models import (
    Attendance, AuthRefreshToken, ContactInquiry, DietPlan, DietPlanContent, Equipment, EquipmentCatalogEntry, GoogleIdentity, GymNotification, GymSetting, LegacyUser, Member,
    MemberDiet, MemberProgress, MemberWellnessProfile, MemberWorkoutAssignment, MembershipPlan, PasswordResetToken, Payment,
    Trainer, TrainerSchedule, WorkoutPlan, WorkoutPlanContent,
)
from .permissions import AdminOnly, MemberOnly
from .authentication import JWTAuthentication
from .serializers import (
    AttendanceSerializer, ContactInquirySerializer, ContactMessageAdminSerializer, DietPlanSerializer, EquipmentCatalogSerializer, EquipmentSerializer, GymNotificationSerializer, GymSettingSerializer,
    MemberDietSerializer, MemberProgramUpdateSerializer, MemberProgressSerializer, MemberRegistrationSerializer, MemberSerializer, MemberWellnessProfileSerializer,
    MembershipAssignmentSerializer, MembershipPlanSerializer, PaymentSerializer,
    TrainerScheduleSerializer, TrainerSerializer, WorkoutPlanSerializer, validate_equipment_upload,
)
from .starter_plans import WEEK_ONE_DIET_NAME, WEEK_ONE_WORKOUT_TITLE, ensure_week_one_assignments
from .tokens import decode_token, issue_pair

logger = logging.getLogger(__name__)


def _save_refresh_pair(pair, user_id, role):
    claims = decode_token(pair["refresh"], "refresh")
    AuthRefreshToken.objects.create(
        jti=claims["jti"], user_id=user_id, role=role,
        expires_at=datetime.fromtimestamp(claims["exp"], tz=datetime_timezone.utc),
    )
    return pair


def _legacy_password_matches(raw_password, encoded):
    if encoded.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            import bcrypt
        except ImportError:
            raise AuthenticationFailed("Legacy member password support is not installed. Install backend requirements.")
        try:
            return bcrypt.checkpw(raw_password.encode("utf-8"), encoded.encode("ascii"))
        except (ValueError, UnicodeError):
            return False
    return check_password(raw_password, encoded)


class AuthThrottle(ScopedRateThrottle):
    scope = "auth"


class GoogleAuthConfigView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"client_id": settings.GOOGLE_CLIENT_ID})


@lru_cache(maxsize=1)
def _google_jwk_client():
    from jwt import PyJWKClient

    return PyJWKClient(
        "https://www.googleapis.com/oauth2/v3/certs",
        cache_jwk_set=True,
        lifespan=3600,
        timeout=5,
    )


class GoogleLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    @transaction.atomic
    def post(self, request):
        credential = request.data.get("credential") or request.data.get("id_token")
        if not isinstance(credential, str) or not credential or len(credential) > 16000:
            raise DRFValidationError({"detail": "A Google ID token is required."})
        if not settings.GOOGLE_CLIENT_ID:
            return Response({"detail": "Google sign-in is not configured on the server."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        try:
            import jwt
            signing_key = _google_jwk_client().get_signing_key_from_jwt(credential)
            claims = jwt.decode(
                credential,
                signing_key.key,
                algorithms=["RS256"],
                audience=settings.GOOGLE_CLIENT_ID,
                issuer=["https://accounts.google.com", "accounts.google.com"],
                options={"require": ["exp", "iat", "sub", "aud", "iss"]},
            )
        except jwt.PyJWKClientConnectionError as error:
            logger.warning("Google signing keys could not be fetched (%s).", type(error).__name__)
            return Response(
                {"detail": "Google sign-in verification is temporarily unavailable. Check the backend's outbound connection to www.googleapis.com and try again."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed("The Google sign-in token expired. Please try again.")
        except jwt.InvalidAudienceError:
            logger.info("Google sign-in token audience does not match the configured client ID.")
            raise AuthenticationFailed("This Google token was issued for a different OAuth client. Verify GOOGLE_CLIENT_ID matches the frontend's Google web client.")
        except jwt.InvalidIssuerError:
            logger.info("Google sign-in token has an unrecognized issuer.")
            raise AuthenticationFailed("Google returned a token with an unrecognized issuer. Please retry sign-in.")
        except (jwt.PyJWKClientError, jwt.InvalidTokenError) as error:
            logger.info("Google sign-in token verification failed (%s).", type(error).__name__)
            raise AuthenticationFailed("Google could not verify this sign-in. Please try again.")

        if claims.get("azp") not in (None, settings.GOOGLE_CLIENT_ID):
            logger.info("Google sign-in token authorized party does not match the configured client ID.")
            raise AuthenticationFailed("This Google token was issued for a different OAuth client. Verify GOOGLE_CLIENT_ID matches the frontend's Google web client.")

        email = str(claims.get("email", "")).strip().lower()
        email_verified = claims.get("email_verified") is True or str(claims.get("email_verified", "")).lower() == "true"
        google_sub = str(claims.get("sub", ""))
        if not email or not email_verified or not google_sub:
            raise AuthenticationFailed("Use a Google account with a verified email address.")

        identity = GoogleIdentity.objects.select_related("user__member").filter(google_sub=google_sub).first()
        if identity:
            legacy = identity.user
            identity.email = email
            identity.save(update_fields=["email", "updated_at"])
        else:
            legacy = LegacyUser.objects.select_related("member").filter(email__iexact=email).first()
            if legacy and legacy.role.lower() != "member":
                raise PermissionDenied("Google sign-in is available for member accounts only.")

            if legacy is None:
                member = Member.objects.filter(email__iexact=email).first()
                if member and (member.status or "").lower() != "active":
                    raise PermissionDenied("This member account is inactive. Contact the gym administrator.")
                if member is None:
                    member = Member.objects.create(
                        full_name=str(claims.get("name", "Google member")).strip()[:100] or "Google member",
                        email=email,
                        join_date=timezone.localdate(),
                        status="Active",
                    )
                    ensure_week_one_assignments(member, member.join_date or timezone.localdate())
                legacy = LegacyUser.objects.create(
                    email=email, password_hash=make_password(None), role="member", member=member,
                )
            elif not legacy.member_id:
                raise PermissionDenied("This account is not enabled for member access.")

            if not legacy.member_id or (legacy.member.status or "").lower() != "active":
                raise PermissionDenied("This member account is inactive. Contact the gym administrator.")
            try:
                with transaction.atomic():
                    GoogleIdentity.objects.create(user=legacy, google_sub=google_sub, email=email)
            except IntegrityError:
                identity = GoogleIdentity.objects.select_related("user__member").filter(google_sub=google_sub).first()
                if not identity or identity.user_id != legacy.user_id:
                    raise AuthenticationFailed("This Google account could not be linked safely. Contact the gym administrator.")

        if legacy.role.lower() != "member" or not legacy.member_id or (legacy.member.status or "").lower() != "active":
            raise PermissionDenied("This member account is inactive. Contact the gym administrator.")
        pair = _save_refresh_pair(issue_pair(legacy.user_id, "member", legacy.email), legacy.user_id, "member")
        return Response({**pair, "member_id": legacy.member_id})


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "This record is referenced by a payment and cannot be deleted."


class MemberRegistrationView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        serializer = MemberRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            validate_password(serializer.validated_data["password"])
        except ValidationError as error:
            raise DRFValidationError({"password": list(error.messages)})
        member = serializer.save()
        user = LegacyUser.objects.get(email__iexact=member.email)
        pair = _save_refresh_pair(issue_pair(user.user_id, "member", user.email), user.user_id, "member")
        return Response({**pair, "member_id": member.member_id}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        password = request.data.get("password", "")
        if not email or not isinstance(password, str) or not password:
            raise DRFValidationError({"detail": "Email and password are required."})

        legacy = LegacyUser.objects.select_related("member").filter(email__iexact=email).first()
        if legacy and legacy.role.lower() == "member":
            if not _legacy_password_matches(password, legacy.password_hash):
                raise AuthenticationFailed("Invalid email or password.")
            if not legacy.member_id:
                raise AuthenticationFailed("This account is not enabled for member access.")
            if (legacy.member.status or "").lower() != "active":
                raise PermissionDenied("This member account is inactive. Contact the gym administrator.")
            if not legacy.password_hash.startswith("pbkdf2_sha256$"):
                legacy.password_hash = make_password(password)
                legacy.save(update_fields=["password_hash"])
            pair = _save_refresh_pair(issue_pair(legacy.user_id, "member", legacy.email), legacy.user_id, "member")
            return Response({**pair, "member_id": legacy.member_id})

        raise AuthenticationFailed("Invalid email or password.")


class AdminLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def get_authenticate_header(self, request):
        return "Bearer"

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        password = request.data.get("password", "")
        if not email or not isinstance(password, str) or not password:
            raise DRFValidationError({"detail": "Email and password are required."})

        User = get_user_model()
        user = User.objects.filter(Q(username__iexact=email) | Q(email__iexact=email), is_active=True).first()
        if user:
            authenticated = authenticate(request, username=user.get_username(), password=password)
            if authenticated:
                if not authenticated.is_staff:
                    raise PermissionDenied("Access denied. Only authorized administrators can log in here.")
                pair = _save_refresh_pair(issue_pair(authenticated.pk, "admin", authenticated.get_username()), authenticated.pk, "admin")
                return Response(pair)

        member = LegacyUser.objects.filter(email__iexact=email, role__iexact="member").first()
        if member and _legacy_password_matches(password, member.password_hash):
            raise PermissionDenied("Access denied. Only authorized administrators can log in here.")
        raise AuthenticationFailed("Invalid email or password.")


class RefreshView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    @transaction.atomic
    def post(self, request):
        try:
            claims = decode_token(str(request.data.get("refresh", "")), "refresh")
            record = AuthRefreshToken.objects.select_for_update().get(jti=claims["jti"], revoked_at__isnull=True)
        except AuthRefreshToken.DoesNotExist:
            raise AuthenticationFailed("Refresh token is invalid or has been used.")
        if record.expires_at <= timezone.now() or record.user_id != claims["uid"] or record.role != claims["role"]:
            raise AuthenticationFailed("Refresh token is invalid or expired.")
        if record.role == "admin":
            user = get_user_model().objects.filter(pk=record.user_id, is_active=True, is_staff=True, username=claims.get("sub")).first()
            if not user:
                raise AuthenticationFailed("Administrator account is inactive.")
            subject = user.username
        else:
            user = LegacyUser.objects.select_related("member").filter(pk=record.user_id, role="member", member__status__iexact="active").first()
            if not user:
                raise AuthenticationFailed("Member account is inactive.")
            subject = user.email
        record.revoked_at = timezone.now()
        record.save(update_fields=["revoked_at"])
        pair = issue_pair(record.user_id, record.role, subject)
        return Response(_save_refresh_pair(pair, record.user_id, record.role))


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh = request.data.get("refresh")
        if refresh:
            try:
                claims = decode_token(str(refresh), "refresh")
                AuthRefreshToken.objects.filter(jti=claims["jti"], user_id=claims["uid"], revoked_at__isnull=True).update(revoked_at=timezone.now())
            except AuthenticationFailed:
                pass
        if hasattr(request._request, "session"):
            django_logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetRequestView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        account = LegacyUser.objects.filter(email__iexact=email, role="member").first()
        if account:
            raw_token = secrets.token_urlsafe(40)
            PasswordResetToken.objects.filter(user_id=account.user_id, used_at__isnull=True).update(used_at=timezone.now())
            PasswordResetToken.objects.create(
                user_id=account.user_id,
                token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
                expires_at=timezone.now() + timedelta(minutes=30),
            )
            frontend = settings.CORS_ALLOWED_ORIGINS[0] if settings.CORS_ALLOWED_ORIGINS else "http://localhost:5173"
            reset_url = f"{frontend.rstrip('/')}/reset-password?token={raw_token}"
            send_mail("Reset your FitCore password", f"Use this one-time link within 30 minutes: {reset_url}", settings.DEFAULT_FROM_EMAIL, [account.email], fail_silently=True)
        return Response({"detail": "If an active member account exists for that email, password reset instructions have been sent."})


class PasswordResetConfirmView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    @transaction.atomic
    def post(self, request):
        token = str(request.data.get("token", ""))
        password = request.data.get("password", "")
        if len(token) < 20 or not isinstance(password, str):
            raise DRFValidationError({"detail": "A valid reset token and new password are required."})
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        record = PasswordResetToken.objects.select_for_update().filter(token_hash=token_hash, used_at__isnull=True, expires_at__gt=timezone.now()).first()
        if not record:
            raise DRFValidationError({"detail": "This password reset link is invalid or expired."})
        try:
            validate_password(password)
        except ValidationError as error:
            raise DRFValidationError({"password": list(error.messages)})
        account = LegacyUser.objects.select_for_update().get(pk=record.user_id, role="member")
        account.password_hash = make_password(password)
        account.save(update_fields=["password_hash"])
        record.used_at = timezone.now()
        record.save(update_fields=["used_at"])
        return Response({"detail": "Password updated. You can sign in now."})


class AdminModelViewSet(viewsets.ModelViewSet):
    permission_classes = [AdminOnly]

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        for field in getattr(self, "filterset_fields", ()):
            value = self.request.query_params.get(field)
            if value is None or value == "":
                continue
            if field == "is_active":
                if value.lower() not in {"true", "false"}:
                    continue
                value = value.lower() == "true"
            queryset = queryset.filter(**{field: value})
        return queryset


class MemberViewSet(AdminModelViewSet):
    queryset = Member.objects.all()
    serializer_class = MemberSerializer
    search_fields = ["full_name", "email", "phone", "membership_type", "status"]
    ordering_fields = ["member_id", "full_name", "join_date", "membership_end", "status"]

    @transaction.atomic
    def perform_create(self, serializer):
        member = serializer.save()
        ensure_week_one_assignments(member, member.join_date or timezone.localdate())

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise Conflict()

    @action(detail=True, methods=["post"], url_path="assign-membership")
    def assign_membership(self, request, pk=None):
        member = self.get_object()
        serializer = MembershipAssignmentSerializer(data=request.data, context={"member": member})
        serializer.is_valid(raise_exception=True)
        member = serializer.save()
        return Response(MemberSerializer(member).data)

    @action(detail=True, methods=["get", "put"], url_path="plans")
    def manage_plans(self, request, pk=None):
        member = self.get_object()
        today = timezone.localdate()
        if request.method in {"GET", "HEAD"}:
            diet_assignment = MemberDiet.objects.filter(member=member).filter(
                Q(start_date__isnull=True) | Q(start_date__lte=today)
            ).filter(
                Q(end_date__isnull=True) | Q(end_date__gte=today)
            ).select_related("diet_plan").order_by("-start_date", "-member_diet_id").first()
            workout_assignment = MemberWorkoutAssignment.objects.filter(member=member).filter(
                Q(start_date__lte=today) | Q(start_date__isnull=True, assigned_at__lte=today)
            ).filter(
                Q(end_date__isnull=True) | Q(end_date__gte=today)
            ).select_related("workout").order_by("-start_date", "-assigned_at", "-pk").first()
            return Response({
                "member_id": member.member_id,
                "full_name": member.full_name,
                "diet": None if diet_assignment is None else {
                    "assignment_id": diet_assignment.member_diet_id,
                    "plan_id": diet_assignment.diet_plan_id,
                    "plan_name": diet_assignment.diet_plan.plan_name,
                    "start_date": diet_assignment.start_date,
                    "notes": diet_assignment.notes or "",
                },
                "workout": None if workout_assignment is None else {
                    "assignment_id": workout_assignment.pk,
                    "plan_id": workout_assignment.workout_id,
                    "plan_name": workout_assignment.workout.title,
                    "start_date": workout_assignment.start_date or workout_assignment.assigned_at,
                    "notes": workout_assignment.notes,
                },
            })

        serializer = MemberProgramUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        start_date = values["start_date"]
        end_previous_day = start_date - timedelta(days=1)
        diet_plan = values["diet_plan"]
        workout_plan = values["workout"]
        diet_notes = values.get("diet_notes", "")
        workout_notes = values.get("workout_notes", "")

        with transaction.atomic():
            active_diets = MemberDiet.objects.select_for_update().filter(member=member).filter(
                Q(start_date__isnull=True) | Q(start_date__lte=start_date)
            ).filter(
                Q(end_date__isnull=True) | Q(end_date__gte=start_date)
            )
            current_diet = active_diets.order_by("-start_date", "-member_diet_id").first()
            if current_diet and current_diet.diet_plan_id == diet_plan.pk:
                current_diet.start_date = start_date
                current_diet.end_date = None
                current_diet.notes = diet_notes
                current_diet.save(update_fields=["start_date", "end_date", "notes"])
            else:
                for assignment in active_diets:
                    prior_start = assignment.start_date or end_previous_day
                    assignment.end_date = max(prior_start, end_previous_day)
                    assignment.save(update_fields=["end_date"])
                MemberDiet.objects.create(
                    member=member,
                    diet_plan=diet_plan,
                    start_date=start_date,
                    notes=diet_notes,
                )

            active_workouts = MemberWorkoutAssignment.objects.select_for_update().filter(member=member).filter(
                Q(start_date__lte=start_date) | Q(start_date__isnull=True, assigned_at__lte=start_date)
            ).filter(
                Q(end_date__isnull=True) | Q(end_date__gte=start_date)
            )
            current_workout = active_workouts.order_by("-start_date", "-assigned_at", "-pk").first()
            if current_workout and current_workout.workout_id == workout_plan.pk:
                current_workout.start_date = start_date
                current_workout.end_date = None
                current_workout.notes = workout_notes
                current_workout.save(update_fields=["start_date", "end_date", "notes"])
            else:
                for assignment in active_workouts:
                    prior_start = assignment.start_date or assignment.assigned_at
                    assignment.end_date = max(prior_start, end_previous_day)
                    assignment.save(update_fields=["end_date"])
                workout_assignment = MemberWorkoutAssignment.objects.filter(
                    member=member, workout=workout_plan
                ).first()
                if workout_assignment:
                    workout_assignment.start_date = start_date
                    workout_assignment.end_date = None
                    workout_assignment.notes = workout_notes
                    workout_assignment.save(update_fields=["start_date", "end_date", "notes"])
                else:
                    MemberWorkoutAssignment.objects.create(
                        member=member,
                        workout=workout_plan,
                        start_date=start_date,
                        notes=workout_notes,
                    )

        return Response({"detail": "Member plans updated."})


class TrainerViewSet(AdminModelViewSet):
    queryset = Trainer.objects.all()
    serializer_class = TrainerSerializer
    search_fields = ["trainer_name", "email", "specialization", "phone"]
    ordering_fields = ["trainer_id", "trainer_name", "experience", "status"]


class WorkoutPlanViewSet(AdminModelViewSet):
    queryset = WorkoutPlan.objects.select_related("trainer").all()
    serializer_class = WorkoutPlanSerializer
    search_fields = ["title", "goal", "difficulty_level"]
    ordering_fields = ["workout_plan_id", "title"]
    filterset_fields = ["trainer_id", "difficulty_level"]

    def perform_destroy(self, instance):
        if MemberWorkoutAssignment.objects.filter(workout=instance).exists():
            raise Conflict("This plan has member assignment history. Remove or reassign its members before deleting it.")
        instance.delete()


class AttendanceViewSet(AdminModelViewSet):
    queryset = Attendance.objects.select_related("member").all()
    serializer_class = AttendanceSerializer
    search_fields = ["member__full_name", "member__email", "status"]
    ordering_fields = ["visit_date", "attendance_id"]
    filterset_fields = ["member_id", "visit_date", "status"]
    def get_queryset(self):
        queryset = super().get_queryset()
        month_value = self.request.query_params.get("month")
        if month_value:
            try:
                year, month = [int(value) for value in month_value.split("-")]
                if not 1 <= month <= 12:
                    raise ValueError
            except (ValueError, TypeError):
                raise DRFValidationError({"month": "Use YYYY-MM."})
            queryset = queryset.filter(visit_date__year=year, visit_date__month=month)
        return queryset


class DietPlanViewSet(AdminModelViewSet):
    queryset = DietPlan.objects.all()
    serializer_class = DietPlanSerializer
    search_fields = ["plan_name", "goal"]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    @action(detail=True, methods=["post"], url_path="meal-image")
    def meal_image(self, request, pk=None):
        """Store an admin-uploaded photo on its exact stable meal record."""
        plan = self.get_object()
        upload = request.FILES.get("image")
        day, meal_id, meal_label = request.data.get("day"), request.data.get("meal_id"), request.data.get("meal_label")
        if not upload or not day or not meal_label:
            raise DRFValidationError("Image, day and meal label are required.")
        validate_equipment_upload(upload)
        content, _ = DietPlanContent.objects.get_or_create(plan=plan, defaults={"meals": {}})
        meals = content.meals or {}
        week = meals.get("week_1", {})
        entry = week.get(day)
        meal = next((item for item in entry.values() if isinstance(item, dict) and item.get("meal_id") == meal_id), None) if isinstance(entry, dict) and meal_id else None
        if meal is None and isinstance(entry, dict):
            meal = entry.get(meal_label)
        if not isinstance(meal, dict):
            raise DRFValidationError("That meal ID was not found in the selected day.")
        if meal_id and meal.get("meal_id") and meal["meal_id"] != meal_id:
            raise DRFValidationError("That meal ID does not match the selected meal.")
        if not meal.get("meal_id"):
            from django.utils.text import slugify
            meal["meal_id"] = f"{slugify(day)}-{slugify(meal_label)}-{slugify(meal.get('food_name') or 'meal')}"
        stored_path = default_storage.save(f"diet/meals/{uuid.uuid4().hex}{upload.equipment_extension}", upload)
        new_url = f"{settings.MEDIA_URL.rstrip('/')}/{stored_path}"
        old_url = meal.get("image_url") or meal.get("image_path") or ""
        meal["image_url"] = new_url
        meal.pop("image_path", None)
        content.meals = meals
        content.save(update_fields=["meals"])
        if old_url.startswith(settings.MEDIA_URL):
            default_storage.delete(old_url[len(settings.MEDIA_URL):])
        return Response({"meal_id": meal["meal_id"], "image_url": new_url})

    def perform_destroy(self, instance):
        if MemberDiet.objects.filter(diet_plan=instance).exists():
            raise Conflict("This plan has member assignment history. Remove or reassign its members before deleting it.")
        instance.delete()


class MemberDietViewSet(AdminModelViewSet):
    queryset = MemberDiet.objects.select_related("member", "diet_plan").all()
    serializer_class = MemberDietSerializer
    search_fields = ["member__full_name", "diet_plan__plan_name"]
    filterset_fields = ["member_id", "diet_plan_id"]


class EquipmentViewSet(AdminModelViewSet):
    queryset = Equipment.objects.all()
    serializer_class = EquipmentSerializer
    search_fields = ["equipment_name", "category", "condition_status"]
    filterset_fields = ["category", "condition_status"]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def get_permissions(self):
        if self.request.method in {"GET", "HEAD", "OPTIONS"}:
            return [AllowAny()]
        return [AdminOnly()]

    def perform_destroy(self, instance):
        path = instance.image_path or ""
        if path.startswith(settings.MEDIA_URL):
            default_storage.delete(path[len(settings.MEDIA_URL):])
        instance.delete()

    def get_queryset(self):
        queryset = super().get_queryset()
        status_filter = self.request.query_params.get("status")
        if status_filter == "available":
            queryset = queryset.exclude(condition_status__in=["Under Maintenance", "Out of Service", "maintenance_due", "out_of_service"])
        elif status_filter == "maintenance":
            today = timezone.localdate()
            queryset = queryset.filter(Q(condition_status__in=["Needs Maintenance", "Under Maintenance", "Out of Service", "maintenance_due", "out_of_service"]) | Q(next_maintenance_date__lte=today))
        return queryset


class MemberWellnessProfileViewSet(viewsets.ViewSet):
    permission_classes = [AdminOnly]
    lookup_value_regex = r"\d+"

    def list(self, request):
        profiles = {item.member_id: item for item in MemberWellnessProfile.objects.select_related("trainer")}
        results = []
        for member in Member.objects.all().order_by("full_name"):
            profile = profiles.get(member.member_id)
            row = {"member_id": member.member_id, "full_name": member.full_name, "email": member.email}
            row.update(MemberWellnessProfileSerializer(profile).data if profile else {
                "age": None, "height_cm": None, "body_weight_kg": None, "food_preferences": "",
                "food_allergies": "", "dietary_restrictions": "", "fitness_experience": "",
                "fitness_goals": "", "exercise_limitations": "", "trainer_id": None, "trainer_name": None,
            })
            results.append(row)
        return Response(results)

    def retrieve(self, request, pk=None):
        member = Member.objects.get(pk=pk)
        profile, _ = MemberWellnessProfile.objects.get_or_create(member=member)
        return Response(MemberWellnessProfileSerializer(profile).data)

    def update(self, request, pk=None):
        member = Member.objects.get(pk=pk)
        profile, _ = MemberWellnessProfile.objects.get_or_create(member=member)
        serializer = MemberWellnessProfileSerializer(profile, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def partial_update(self, request, pk=None):
        member = Member.objects.get(pk=pk)
        profile, _ = MemberWellnessProfile.objects.get_or_create(member=member)
        serializer = MemberWellnessProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class MemberProgressViewSet(AdminModelViewSet):
    queryset = MemberProgress.objects.select_related("member").all()
    serializer_class = MemberProgressSerializer
    search_fields = ["member__full_name", "member__email", "notes"]
    filterset_fields = ["member_id", "recorded_on"]


class GymNotificationViewSet(AdminModelViewSet):
    queryset = GymNotification.objects.select_related("member").all()
    serializer_class = GymNotificationSerializer
    search_fields = ["title", "message", "category", "member__full_name"]
    filterset_fields = ["member_id", "category", "is_active"]


class GymSettingViewSet(AdminModelViewSet):
    queryset = GymSetting.objects.all()
    serializer_class = GymSettingSerializer
    search_fields = ["key", "value", "description"]

class EquipmentCatalogViewSet(viewsets.ModelViewSet):
    queryset = EquipmentCatalogEntry.objects.all()
    serializer_class = EquipmentCatalogSerializer
    parser_classes = [JSONParser, FormParser, MultiPartParser]
    lookup_field = "slug"
    search_fields = ["name", "category", "purpose", "muscles_involved"]

    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get("category")
        if category in {choice.value for choice in EquipmentCatalogEntry.Category}:
            queryset = queryset.filter(category=category)
        return queryset

    def get_permissions(self):
        if self.request.method in {"GET", "HEAD", "OPTIONS"}:
            return [AllowAny()]
        return [AdminOnly()]

    def perform_destroy(self, instance):
        path = instance.image_path
        if path.startswith(settings.MEDIA_URL):
            default_storage.delete(path[len(settings.MEDIA_URL):])
        instance.delete()


class TrainerScheduleViewSet(AdminModelViewSet):
    queryset = TrainerSchedule.objects.select_related("trainer").all()
    serializer_class = TrainerScheduleSerializer
    search_fields = ["trainer__trainer_name", "activity"]
    filterset_fields = ["trainer_id", "schedule_date"]


class MembershipPlanViewSet(AdminModelViewSet):
    queryset = MembershipPlan.objects.all()
    serializer_class = MembershipPlanSerializer
    search_fields = ["name"]
    filterset_fields = ["is_active"]

    def get_permissions(self):
        if self.request.method in {"GET", "HEAD", "OPTIONS"}:
            return [AllowAny()]
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        if not (self.request.user.is_authenticated and self.request.user.is_staff):
            queryset = queryset.filter(is_active=True)
        return queryset

    def perform_destroy(self, instance):
        if Member.objects.filter(membership_type__iexact=instance.name).exists():
            raise Conflict("This plan is assigned to members. Reassign those memberships before deleting it.")
        instance.delete()


class ContactMessageViewSet(viewsets.ModelViewSet):
    queryset = ContactInquiry.objects.all()
    serializer_class = ContactMessageAdminSerializer
    permission_classes = [AdminOnly]
    http_method_names = ["get", "patch", "delete", "head", "options"]
    search_fields = ["name", "email", "phone", "subject", "message", "status"]
    ordering_fields = ["created_at", "status"]

    def get_queryset(self):
        return ContactInquiry.objects.all().order_by("-created_at")


class PaymentViewSet(AdminModelViewSet):
    queryset = Payment.objects.select_related("member").all()
    serializer_class = PaymentSerializer
    search_fields = ["member__full_name", "member__email", "reference", "method", "status"]
    ordering_fields = ["payment_date", "amount", "status"]
    filterset_fields = ["member_id", "status", "method"]


class MemberProfileView(APIView):
    permission_classes = [MemberOnly]

    def get(self, request):
        member = Member.objects.get(pk=request.user.member_id)
        plan = MembershipPlan.objects.filter(name__iexact=member.membership_type).first() if member.membership_type else None
        return Response({**MemberSerializer(member).data, "membership_plan": MembershipPlanSerializer(plan).data if plan else None})


class MemberWellnessView(APIView):
    permission_classes = [MemberOnly]
    member_editable_fields = {
        "age", "height_cm", "body_weight_kg", "food_preferences",
        "food_allergies", "dietary_restrictions", "fitness_experience",
        "fitness_goals", "exercise_limitations",
    }

    def get(self, request):
        member = Member.objects.get(pk=request.user.member_id)
        profile = MemberWellnessProfile.objects.select_related("trainer").filter(member=member).first()
        if profile:
            return Response(MemberWellnessProfileSerializer(profile).data)
        return Response({"member_id": member.member_id, "full_name": member.full_name, "email": member.email, "age": None, "height_cm": None, "body_weight_kg": None, "food_preferences": "", "food_allergies": "", "dietary_restrictions": "", "fitness_experience": "", "fitness_goals": "", "exercise_limitations": "", "trainer_id": None, "trainer_name": None})

    def patch(self, request):
        unsupported_fields = set(request.data) - self.member_editable_fields
        if unsupported_fields:
            raise DRFValidationError({"detail": "Members may only update their own wellness information."})
        member = Member.objects.get(pk=request.user.member_id)
        profile, _ = MemberWellnessProfile.objects.get_or_create(member=member)
        serializer = MemberWellnessProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class MemberAttendanceView(APIView):
    permission_classes = [MemberOnly]

    def get(self, request):
        qs = Attendance.objects.filter(member_id=request.user.member_id)
        return Response(AttendanceSerializer(qs, many=True).data)


class MemberProgressView(APIView):
    permission_classes = [MemberOnly]

    def get(self, request):
        records = MemberProgress.objects.filter(member_id=request.user.member_id)
        return Response(MemberProgressSerializer(records, many=True).data)


class MemberNotificationsView(APIView):
    permission_classes = [MemberOnly]

    def get(self, request):
        now = timezone.now()
        messages = GymNotification.objects.filter(is_active=True, published_at__lte=now).filter(
            Q(member_id=request.user.member_id) | Q(member__isnull=True)
        ).filter(Q(expires_at__isnull=True) | Q(expires_at__gte=now)).select_related("member")
        return Response(GymNotificationSerializer(messages, many=True).data)


class AttendanceCheckInView(APIView):
    permission_classes = [MemberOnly]

    def post(self, request):
        member_id = request.user.member_id
        current = timezone.localtime()
        with transaction.atomic():
            Member.objects.select_for_update().get(pk=member_id)
            if Attendance.objects.filter(member_id=member_id, visit_date=current.date(), status__iexact="Checked In", out_time__isnull=True).exists():
                return Response({"detail": "You are already checked in."}, status=status.HTTP_409_CONFLICT)
            record = Attendance.objects.create(member_id=member_id, visit_date=current.date(), in_time=current.time().replace(microsecond=0), check_in_at=current.replace(microsecond=0), status="Checked In")
        return Response(AttendanceSerializer(record).data, status=status.HTTP_201_CREATED)


class AttendanceCheckOutView(APIView):
    permission_classes = [MemberOnly]

    def post(self, request):
        member_id = request.user.member_id
        current = timezone.localtime()
        with transaction.atomic():
            Member.objects.select_for_update().get(pk=member_id)
            record = Attendance.objects.select_for_update().filter(member_id=member_id, status__iexact="Checked In", out_time__isnull=True).order_by("-visit_date", "-attendance_id").first()
            if not record:
                return Response({"detail": "There is no open check-in to check out."}, status=status.HTTP_409_CONFLICT)
            record.out_time = current.time().replace(microsecond=0)
            record.check_out_at = current.replace(microsecond=0)
            record.status = "Checked Out"
            record.save(update_fields=["out_time", "check_out_at", "status"])
        return Response(AttendanceSerializer(record).data)


class AttendanceCsvExportView(APIView):
    permission_classes = [AdminOnly]

    def get(self, request):
        queryset = Attendance.objects.select_related("member").all()
        member_id = request.query_params.get("member_id")
        date_value = request.query_params.get("date")
        month_value = request.query_params.get("month")
        if member_id:
            queryset = queryset.filter(member_id=member_id)
        if date_value:
            parsed = parse_date(date_value)
            if not parsed:
                raise DRFValidationError({"date": "Use YYYY-MM-DD."})
            queryset = queryset.filter(visit_date=parsed)
        if month_value:
            try:
                year, month = [int(value) for value in month_value.split("-")]
                if not 1 <= month <= 12:
                    raise ValueError
            except (ValueError, TypeError):
                raise DRFValidationError({"month": "Use YYYY-MM."})
            queryset = queryset.filter(visit_date__year=year, visit_date__month=month)
        queryset = queryset.order_by("-visit_date", "-attendance_id")
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="fitcore-attendance.csv"'
        writer = csv.writer(response)
        writer.writerow(["Member ID", "Member Name", "Email", "Attendance Date", "Check-in", "Check-out", "Duration (minutes)", "Status"])
        for row in queryset:
            values = AttendanceSerializer(row).data
            writer.writerow([row.member_id, row.member.full_name, row.member.email or "", row.visit_date, row.in_time or "", row.out_time or "", values["total_duration_minutes"] or "", row.status or ""])
        return response


class MemberDietPlansView(APIView):
    permission_classes = [MemberOnly]

    def get(self, request):
        today = timezone.localdate()
        assignments = MemberDiet.objects.filter(member_id=request.user.member_id).filter(
            Q(start_date__isnull=True) | Q(start_date__lte=today)
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=today)
        ).select_related("diet_plan").order_by("-start_date", "-member_diet_id")
        return Response([{
            "assignment_id": item.member_diet_id, "start_date": item.start_date, "end_date": item.end_date, "notes": item.notes,
            "plan": DietPlanSerializer(item.diet_plan).data,
        } for item in assignments])


class MemberPaymentsView(APIView):
    permission_classes = [MemberOnly]

    def get(self, request):
        qs = Payment.objects.filter(member_id=request.user.member_id)
        return Response(PaymentSerializer(qs, many=True).data)


class MemberWorkoutsView(APIView):
    permission_classes = [MemberOnly]

    def get(self, request):
        today = timezone.localdate()
        assignments = MemberWorkoutAssignment.objects.filter(member_id=request.user.member_id).filter(
            Q(start_date__lte=today) | Q(start_date__isnull=True, assigned_at__lte=today)
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=today)
        ).select_related("workout", "workout__trainer")
        return Response([{
            **WorkoutPlanSerializer(item.workout).data,
            "assigned_at": item.assigned_at,
            "start_date": item.start_date or item.assigned_at,
            "end_date": item.end_date,
            "notes": item.notes,
        } for item in assignments])


class MemberWorkoutAssignmentView(APIView):
    permission_classes = [AdminOnly]

    def post(self, request):
        member_id = request.data.get("member_id")
        workout_id = request.data.get("workout_plan_id")
        start_value = request.data.get("start_date")
        start_date = parse_date(str(start_value)) if start_value else timezone.localdate()
        if start_date is None:
            raise DRFValidationError({"start_date": "Use YYYY-MM-DD."})
        try:
            assignment, created = MemberWorkoutAssignment.objects.get_or_create(
                member_id=member_id, workout_id=workout_id,
                defaults={
                    "start_date": start_date,
                    "notes": str(request.data.get("notes", "")),
                },
            )
        except (ValueError, TypeError):
            raise DRFValidationError({"detail": "Provide valid member_id and workout_plan_id values."})
        if not created and assignment.end_date is not None:
            assignment.start_date = start_date
            assignment.end_date = None
            assignment.notes = str(request.data.get("notes", assignment.notes))
            assignment.save(update_fields=["start_date", "end_date", "notes"])
        return Response({
            "id": assignment.pk, "member_id": assignment.member_id,
            "workout_plan_id": assignment.workout_id, "start_date": assignment.start_date,
            "end_date": assignment.end_date, "notes": assignment.notes,
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    def delete(self, request, pk):
        deleted, _ = MemberWorkoutAssignment.objects.filter(pk=pk).delete()
        if not deleted:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MemberPlanReminderView(APIView):
    permission_classes = [AdminOnly]

    def get(self, request):
        today = timezone.localdate()
        review_due_before = today - timedelta(days=7)
        members = Member.objects.filter(
            status__iexact="active",
        ).annotate(
            diet_review_due=Exists(MemberDiet.objects.filter(
                member_id=OuterRef("pk"),
                diet_plan__plan_name=WEEK_ONE_DIET_NAME,
                start_date__lte=review_due_before,
                end_date__isnull=True,
            )),
            workout_review_due=Exists(MemberWorkoutAssignment.objects.filter(
                member_id=OuterRef("pk"),
                workout__title=WEEK_ONE_WORKOUT_TITLE,
                start_date__lte=review_due_before,
                end_date__isnull=True,
            )),
        ).filter(
            Q(diet_review_due=True) | Q(workout_review_due=True)
        ).order_by("full_name")

        return Response([{
            "member_id": member.member_id,
            "full_name": member.full_name,
            "join_date": member.join_date,
            "days_since_joined": (today - member.join_date).days if member.join_date else None,
            "needs_diet_review": member.diet_review_due,
            "needs_workout_review": member.workout_review_due,
        } for member in members])


class DashboardView(APIView):
    permission_classes = [AdminOnly]

    def get(self, request):
        today = timezone.localdate()
        soon = today + timedelta(days=30)
        payment_totals = Payment.objects.aggregate(
            revenue=Sum("amount", filter=Q(status__iexact="paid")),
            pending=Sum("amount", filter=Q(status__iexact="pending")),
        )
        recent = Attendance.objects.select_related("member").order_by("-visit_date", "-attendance_id")[:6]
        recent_members = Member.objects.order_by("-join_date", "-member_id")[:6]
        recent_data = [{
            "attendance_id": item.attendance_id, "member_id": item.member_id,
            "full_name": item.member.full_name, "visit_date": item.visit_date,
            "in_time": item.in_time, "out_time": item.out_time, "status": item.status,
        } for item in recent]
        trend = Attendance.objects.filter(visit_date__gte=today - timedelta(days=6)).values("visit_date").annotate(total=Count("attendance_id")).order_by("visit_date")
        open_checkins = Attendance.objects.filter(visit_date=today, status__iexact="Checked In", out_time__isnull=True)
        maintenance_due = Equipment.objects.filter(Q(condition_status__in=["Needs Maintenance", "Under Maintenance", "Out of Service", "maintenance_due", "out_of_service"]) | Q(next_maintenance_date__lte=today)).count()
        diet_assigned = MemberDiet.objects.values("member_id").distinct().count()
        workout_assigned = MemberWorkoutAssignment.objects.values("member_id").distinct().count()
        return Response({
            "totalMembers": Member.objects.count(),
            "activeMembers": Member.objects.filter(status__iexact="active").count(),
            "inactiveMembers": Member.objects.exclude(status__iexact="active").count(),
            "totalTrainers": Trainer.objects.count(),
            "totalRevenue": payment_totals["revenue"] or 0,
            "pendingPayments": payment_totals["pending"] or 0,
            "expiringSoon": Member.objects.filter(membership_end__gte=today, membership_end__lte=soon, status__iexact="active").count(),
            "todayAttendance": Attendance.objects.filter(visit_date=today).count(),
            "recentMembers": [{"member_id": item.member_id, "full_name": item.full_name, "email": item.email, "join_date": item.join_date, "status": item.status} for item in recent_members],
            "membersCurrentlyCheckedIn": open_checkins.count(),
            "equipmentRequiringMaintenance": maintenance_due,
            "membersWithDietPlans": diet_assigned,
            "membersWithWorkoutPlans": workout_assigned,
            "currentlyCheckedIn": list(open_checkins.select_related("member").values("member_id", "member__full_name", "member__email", "in_time")),
            "operationalEquipment": Equipment.objects.filter(condition_status__iexact="operational").count(),
            "recentAttendance": recent_data,
            "attendanceOverview": [{"date": row["visit_date"], "total": row["total"]} for row in trend],
        })


class RevenueReportView(APIView):
    permission_classes = [AdminOnly]

    def get(self, request):
        start = timezone.localdate().replace(day=1) - timedelta(days=365)
        report = Payment.objects.filter(status__iexact="paid", payment_date__gte=start).annotate(month=TruncMonth("payment_date")).values("month").annotate(total=Sum("amount"), payments=Count("id")).order_by("month")
        return Response([{"month": item["month"], "revenue": item["total"], "payments": item["payments"]} for item in report])


class MemberReportView(APIView):
    permission_classes = [AdminOnly]

    def get(self, request):
        rows = Member.objects.annotate(attendance_count=Count("attendance"), paid_total=Sum("payments__amount", filter=Q(payments__status__iexact="paid"))).order_by("-join_date")
        return Response([{**MemberSerializer(item).data, "attendance_count": item.attendance_count, "paid_total": item.paid_total or 0} for item in rows])


class AttendanceReportView(APIView):
    permission_classes = [AdminOnly]

    def get(self, request):
        start = request.query_params.get("start")
        end = request.query_params.get("end")
        qs = Attendance.objects.all()
        if start:
            qs = qs.filter(visit_date__gte=start)
        if end:
            qs = qs.filter(visit_date__lte=end)
        rows = qs.values("visit_date", "status").annotate(total=Count("attendance_id")).order_by("visit_date", "status")
        return Response(list(rows))


class HealthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except DatabaseError:
            logger.exception("Database health check failed")
            return Response(
                {"status": "error", "database": "unavailable", "detail": "Database connection is unavailable."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"status": "ok", "database": "connected"})


class ContactView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "contact"

    def post(self, request):
        serializer = ContactInquirySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = {key: value for key, value in serializer.validated_data.items() if key not in {"submission_id", "website"}}
        inquiry, created = ContactInquiry.objects.get_or_create(
            submission_id=serializer.validated_data["submission_id"],
            defaults=values,
        )
        if inquiry.email_sent_at:
            return Response({"detail": "Your message has already been delivered.", "duplicate": True}, status=status.HTTP_200_OK)

        recipient = settings.CONTACT_EMAIL
        smtp_values = (settings.EMAIL_HOST, str(settings.EMAIL_HOST_USER), str(settings.EMAIL_HOST_PASSWORD), str(recipient))
        email_configured = (
            settings.EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend"
            and settings.EMAIL_PORT
            and all(value.strip() and "your-" not in value.lower() and "replace-with" not in value.lower() for value in smtp_values)
        )
        if not email_configured:
            return Response(
                {"detail": "Your message was saved, but email delivery is not configured. Please contact the gym by phone."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        body = (
            "A new FitCore contact request was submitted.\n\n"
            f"Name: {inquiry.name}\nEmail: {inquiry.email}\nPhone: {inquiry.phone}\n"
            f"Subject: {inquiry.subject}\n\nMessage:\n{inquiry.message}\n"
        )
        email = EmailMessage(
            subject=f"FitCore contact request: {inquiry.subject}",
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
            reply_to=[inquiry.email],
        )
        try:
            delivered = email.send(fail_silently=False)
        except Exception:
            logger.exception("Contact notification delivery failed for inquiry %s", inquiry.pk)
            return Response(
                {"detail": "Your message was saved, but the email could not be delivered. Please try again or contact the gym by phone."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        if delivered != 1:
            return Response(
                {"detail": "Your message was saved, but the email could not be delivered. Please try again or contact the gym by phone."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        inquiry.email_sent_at = timezone.now()
        inquiry.save(update_fields=["email_sent_at"])
        return Response({"detail": "Your message was emailed to the gym.", "id": inquiry.pk}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
