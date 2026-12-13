import uuid
from datetime import date
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, call, patch

from django.test import SimpleTestCase, override_settings
from django.db.models import Q
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory, force_authenticate

from .serializers import DietPlanSerializer, EquipmentCatalogSerializer
from .starter_plans import WEEK_ONE_MEALS, ensure_week_one_assignments
from .tokens import decode_token, issue_token
from .views import AdminLoginView, AttendanceViewSet, ContactMessageViewSet, ContactView, DietPlanViewSet, GymNotificationViewSet, GymSettingViewSet, LogoutView, MemberNotificationsView, MemberPlanReminderView, MemberProgressView, MemberProgressViewSet, MemberViewSet, MemberWellnessView


class SignedTokenTests(SimpleTestCase):
    def test_access_token_round_trip(self):
        token, claims = issue_token(42, "member", "member@example.test")
        decoded = decode_token(token, "access")
        self.assertEqual(decoded["uid"], 42)
        self.assertEqual(decoded["role"], "member")
        self.assertEqual(decoded["jti"], claims["jti"])

    def test_wrong_token_type_is_rejected(self):
        token, _ = issue_token(7, "admin", "admin@example.test", "refresh")
        with self.assertRaises(AuthenticationFailed):
            decode_token(token, "access")

    def test_modified_signature_is_rejected(self):
        token, _ = issue_token(7, "admin", "admin@example.test")
        parts = token.split(".")
        parts[2] = ("A" if parts[2][0] != "A" else "B") + parts[2][1:]
        with self.assertRaises(AuthenticationFailed):
            decode_token(".".join(parts), "access")


class AdminAuthenticationTests(SimpleTestCase):
    def test_admin_login_issues_tokens_only_for_authenticated_django_staff_user(self):
        admin = SimpleNamespace(pk=41, is_staff=True, get_username=lambda: "sir")
        user_model = SimpleNamespace(objects=SimpleNamespace(filter=MagicMock()))
        user_model.objects.filter.return_value.first.return_value = admin
        pair = {"access": "access-token", "refresh": "refresh-token", "user": {"username": "sir", "role": "admin", "is_staff": True}}
        request = APIRequestFactory().post("/api/auth/admin/login/", {"email": "sir", "password": "secret"}, format="json")

        with patch("gym.views.get_user_model", return_value=user_model), patch("gym.views.authenticate", return_value=admin) as auth, patch("gym.views.issue_pair", return_value=pair), patch("gym.views._save_refresh_pair", return_value=pair):
            response = AdminLoginView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["role"], "admin")
        auth.assert_called_once()

    def test_member_credentials_are_denied_on_admin_login(self):
        member = SimpleNamespace(password_hash="member-hash")
        user_model = SimpleNamespace(objects=SimpleNamespace(filter=MagicMock()))
        user_model.objects.filter.return_value.first.return_value = None
        legacy_query = MagicMock()
        legacy_query.first.return_value = member
        request = APIRequestFactory().post("/api/auth/admin/login/", {"email": "member@example.test", "password": "secret"}, format="json")

        with patch("gym.views.get_user_model", return_value=user_model), patch("gym.views.LegacyUser.objects.filter", return_value=legacy_query), patch("gym.views._legacy_password_matches", return_value=True):
            response = AdminLoginView.as_view()(request)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data["detail"], "Access denied. Only authorized administrators can log in here.")

    def test_non_staff_django_account_is_denied_on_admin_login(self):
        member = SimpleNamespace(pk=42, is_staff=False, get_username=lambda: "member")
        user_model = SimpleNamespace(objects=SimpleNamespace(filter=MagicMock()))
        user_model.objects.filter.return_value.first.return_value = member
        request = APIRequestFactory().post("/api/auth/admin/login/", {"email": "member", "password": "secret"}, format="json")

        with patch("gym.views.get_user_model", return_value=user_model), patch("gym.views.authenticate", return_value=member):
            response = AdminLoginView.as_view()(request)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data["detail"], "Access denied. Only authorized administrators can log in here.")

    def test_invalid_admin_credentials_return_clear_error(self):
        user_model = SimpleNamespace(objects=SimpleNamespace(filter=MagicMock()))
        user_model.objects.filter.return_value.first.return_value = None
        request = APIRequestFactory().post("/api/auth/admin/login/", {"email": "sir", "password": "wrong"}, format="json")

        with patch("gym.views.get_user_model", return_value=user_model), patch("gym.views.LegacyUser.objects.filter") as legacy_lookup:
            legacy_lookup.return_value.first.return_value = None
            response = AdminLoginView.as_view()(request)

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["detail"], "Invalid email or password.")

    def test_django_session_authentication_accepts_an_authenticated_user(self):
        admin = SimpleNamespace(is_authenticated=True, is_active=True, is_staff=True)
        request = APIRequestFactory().get("/api/dashboard/")
        request.user = admin

        authenticated = SessionAuthentication().authenticate(Request(request))

        self.assertIs(authenticated[0], admin)

    def test_logout_clears_a_django_session(self):
        class FakeSession(dict):
            flushed = False

            def flush(self):
                self.clear()
                self.flushed = True

        admin = SimpleNamespace(pk=41, is_authenticated=True, is_staff=True)
        request = APIRequestFactory().post("/api/auth/logout/", {}, format="json")
        request.user = admin
        request.session = FakeSession()
        force_authenticate(request, user=admin)

        response = LogoutView.as_view()(request)

        self.assertEqual(response.status_code, 204)
        self.assertTrue(request.session.flushed)


class MemberProfileAndDietPlanTests(SimpleTestCase):
    def test_member_profile_rejects_admin_only_fields(self):
        request = APIRequestFactory().patch(
            "/api/member/profile-details/",
            {"trainer_id": 42},
            format="json",
        )
        force_authenticate(
            request,
            user=SimpleNamespace(is_authenticated=True, role="member", member_id=7, pk=7),
        )

        response = MemberWellnessView.as_view()(request)

        self.assertEqual(response.status_code, 400)

    def test_daily_calorie_target_is_optional_and_bounded(self):
        serializer = DietPlanSerializer()

        self.assertIsNone(serializer.validate_daily_calories(None))
        self.assertEqual(serializer.validate_daily_calories(2200), 2200)
        for value in (0, 10001):
            with self.subTest(value=value), self.assertRaises(DRFValidationError):
                serializer.validate_daily_calories(value)

    def test_plan_reminders_require_admin_access(self):
        request = APIRequestFactory().get("/api/member-plan-reminders/")

        response = MemberPlanReminderView.as_view()(request)

        self.assertIn(response.status_code, {401, 403})

    def test_starter_week_contains_distinct_menus_and_meal_nutrition(self):
        week = WEEK_ONE_MEALS["week_1"]
        self.assertEqual(set(week), {f"Day {day}" for day in range(1, 8)})
        foods = []
        meal_ids = []
        image_paths = []
        roasted_chana = None
        for menu in week.values():
            self.assertEqual(len(menu), 5)
            for meal in menu.values():
                foods.append(meal["food_name"])
                if meal["food_name"] == "Roasted Chana":
                    roasted_chana = meal
                meal_ids.append(meal["meal_id"])
                image_paths.append(meal["image_url"].split("?")[0])
                self.assertEqual(set(meal["nutrition"]), {"calories_kcal", "protein_g", "carbohydrates_g", "fat_g", "fiber_g"})
                self.assertTrue(meal["image_url"].startswith("https://"))
        self.assertEqual(len(set(foods)), 35)
        self.assertEqual(len(set(meal_ids)), 35)
        self.assertEqual(len(set(image_paths)), 35)
        self.assertIsNotNone(roasted_chana)
        self.assertIn("roasted-chana", roasted_chana["image_url"])
        self.assertIn("healthshots.com", roasted_chana["image_source"])

    def test_diet_serializer_requires_seven_day_week_and_valid_macros(self):
        serializer = DietPlanSerializer()
        self.assertEqual(serializer.validate_meals(WEEK_ONE_MEALS), WEEK_ONE_MEALS)
        incomplete = {"week_1": {"Day 1": {}}}
        with self.assertRaises(DRFValidationError):
            serializer.validate_meals(incomplete)
        invalid = {"week_1": {day: {} for day in (f"Day {index}" for index in range(1, 8))}}
        invalid["week_1"]["Day 1"]["Lunch"] = {"nutrition": {"protein_g": -1}}
        with self.assertRaises(DRFValidationError):
            serializer.validate_meals(invalid)

    def test_member_role_cannot_list_admin_management_endpoints(self):
        for viewset in (MemberViewSet, DietPlanViewSet, AttendanceViewSet, MemberProgressViewSet, GymNotificationViewSet, GymSettingViewSet):
            with self.subTest(viewset=viewset.__name__):
                request = APIRequestFactory().get("/api/")
                force_authenticate(request, user=SimpleNamespace(is_authenticated=True, is_staff=False, role="member", pk=17))
                response = viewset.as_view({"get": "list"})(request)
                self.assertEqual(response.status_code, 403)

    @patch("gym.views.MemberProgressSerializer")
    @patch("gym.views.MemberProgress.objects.filter")
    def test_member_progress_endpoint_filters_by_authenticated_member_id(self, filter_records, serializer_class):
        records = []
        filter_records.return_value = records
        serializer_class.return_value.data = []
        request = APIRequestFactory().get("/api/member/progress/")
        force_authenticate(request, user=SimpleNamespace(is_authenticated=True, role="member", member_id=731, pk=731))

        response = MemberProgressView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        filter_records.assert_called_once_with(member_id=731)

    @patch("gym.views.GymNotificationSerializer")
    @patch("gym.views.GymNotification.objects.filter")
    def test_member_notifications_include_only_their_own_and_gym_wide_items(self, filter_notifications, serializer_class):
        notifications = MagicMock()
        notifications.filter.return_value = notifications
        notifications.select_related.return_value = notifications
        notifications.__iter__.return_value = iter([])
        filter_notifications.return_value = notifications
        serializer_class.return_value.data = []
        request = APIRequestFactory().get("/api/member/notifications/")
        force_authenticate(request, user=SimpleNamespace(is_authenticated=True, role="member", member_id=812, pk=812))

        response = MemberNotificationsView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        self.assertIn(Q(member_id=812) | Q(member__isnull=True), [call.args[0] for call in notifications.filter.call_args_list])


class WeekOneAssignmentTests(SimpleTestCase):
    def setUp(self):
        self.member = SimpleNamespace(join_date=date(2025, 1, 1))
        self.diet_plan = SimpleNamespace(plan_name="Week 1: Balanced Meal Ideas")
        self.workout_plan = SimpleNamespace(title="Week 1: Beginner Workout")
        self.diet_query = MagicMock()
        self.workout_query = MagicMock()
        self.diet_query.filter.return_value = self.diet_query
        self.workout_query.filter.return_value = self.workout_query

    def test_existing_current_plans_are_not_replaced(self):
        self.diet_query.exists.return_value = True
        self.workout_query.exists.return_value = True
        with (
            patch("gym.starter_plans.ensure_week_one_templates", return_value=(self.diet_plan, self.workout_plan)),
            patch("gym.starter_plans.MemberDiet.objects.filter", return_value=self.diet_query),
            patch("gym.starter_plans.MemberWorkoutAssignment.objects.filter", return_value=self.workout_query),
            patch("gym.starter_plans.MemberDiet.objects.create") as create_diet,
            patch("gym.starter_plans.MemberWorkoutAssignment.objects.get_or_create") as assign_workout,
        ):
            ensure_week_one_assignments.__wrapped__(self.member, start_date=date(2025, 1, 8))

        create_diet.assert_not_called()
        assign_workout.assert_not_called()

    def test_missing_plans_are_assigned_with_the_requested_start_date(self):
        start_date = date(2025, 1, 8)
        self.diet_query.exists.return_value = False
        self.workout_query.exists.return_value = False
        with (
            patch("gym.starter_plans.ensure_week_one_templates", return_value=(self.diet_plan, self.workout_plan)),
            patch("gym.starter_plans.MemberDiet.objects.filter", return_value=self.diet_query),
            patch("gym.starter_plans.MemberWorkoutAssignment.objects.filter", return_value=self.workout_query),
            patch("gym.starter_plans.MemberDiet.objects.create") as create_diet,
            patch("gym.starter_plans.MemberWorkoutAssignment.objects.get_or_create", return_value=(SimpleNamespace(end_date=None), True)) as assign_workout,
        ):
            ensure_week_one_assignments.__wrapped__(self.member, start_date=start_date)

        self.assertEqual(create_diet.call_args.kwargs["start_date"], start_date)
        self.assertEqual(assign_workout.call_args.kwargs["defaults"]["start_date"], start_date)


class EquipmentVideoValidationTests(SimpleTestCase):
    def test_video_field_accepts_a_youtube_watch_link(self):
        value = "https://www.youtube.com/watch?v=9ntA3uZhcDw"

        self.assertEqual(EquipmentCatalogSerializer().validate_video_url(value), value)

    def test_video_field_rejects_non_youtube_and_non_video_links(self):
        serializer = EquipmentCatalogSerializer()
        for value in ("https://example.com/video", "https://youtube.com/channel/UC123"):
            with self.subTest(value=value), self.assertRaises(DRFValidationError):
                serializer.validate_video_url(value)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
    EMAIL_HOST="smtp.example.test",
    EMAIL_PORT=587,
    EMAIL_HOST_USER="sender@example.test",
    EMAIL_HOST_PASSWORD="test-secret",
    CONTACT_EMAIL="owner@example.test",
)
class ContactFormTests(SimpleTestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.inquiry = SimpleNamespace(
            pk=42, email_sent_at=None, save=MagicMock(), name="Jamie Member",
            email="jamie@example.test", phone="+1 415 555 0123",
            subject="Membership question", message="I would like to ask about premium membership options.",
        )

    def payload(self):
        return {
            "submission_id": str(uuid.uuid4()),
            "name": "Jamie Member",
            "email": "jamie@example.test",
            "phone": "+1 415 555 0123",
            "subject": "Membership question",
            "message": "I would like to ask about premium membership options.",
            "website": "",
        }

    def request(self, payload):
        request = self.factory.post("/api/contact/", payload, format="json")
        request.META["REMOTE_ADDR"] = f"198.51.100.{uuid.uuid4().int % 200 + 1}"
        return ContactView.as_view()(request)

    @patch("gym.views.ContactInquiry.objects.get_or_create")
    @patch("gym.views.EmailMessage.send", autospec=True, return_value=1)
    def test_contact_is_emailed_with_reply_to(self, send_email, get_or_create):
        get_or_create.return_value = (self.inquiry, True)
        response = self.request(self.payload())
        self.assertEqual(response.status_code, 201)
        message = send_email.call_args.args[0]
        self.assertEqual(message.to, ["owner@example.test"])
        self.assertEqual(message.reply_to, ["jamie@example.test"])
        for expected in ("Jamie Member", "jamie@example.test", "+1 415 555 0123", "Membership question", "premium membership options"):
            self.assertIn(expected, message.body)
        self.inquiry.save.assert_called_once_with(update_fields=["email_sent_at"])

    @patch("gym.views.ContactInquiry.objects.get_or_create")
    @patch("gym.views.EmailMessage.send", autospec=True, side_effect=OSError("SMTP unavailable"))
    def test_failed_delivery_is_an_error(self, send_email, get_or_create):
        get_or_create.return_value = (self.inquiry, True)
        response = self.request(self.payload())
        self.assertEqual(response.status_code, 502)
        self.assertIn("could not be delivered", response.data["detail"])
        self.inquiry.save.assert_not_called()

    @patch("gym.views.ContactInquiry.objects.get_or_create")
    @patch("gym.views.EmailMessage.send", autospec=True)
    def test_duplicate_after_delivery_does_not_send_again(self, send_email, get_or_create):
        self.inquiry.email_sent_at = datetime.now(timezone.utc)
        get_or_create.return_value = (self.inquiry, False)
        response = self.request(self.payload())
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["duplicate"])
        send_email.assert_not_called()

    @patch("gym.views.ContactInquiry.objects.get_or_create")
    def test_validation_and_honeypot_reject_bad_submissions(self, get_or_create):
        invalid = self.payload()
        invalid["phone"] = "12"
        response = self.request(invalid)
        self.assertEqual(response.status_code, 400)
        spam = self.payload()
        spam["website"] = "bot filled this"
        response = self.request(spam)
        self.assertEqual(response.status_code, 400)
        get_or_create.assert_not_called()

    def test_contact_inbox_rejects_anonymous_access(self):
        request = self.factory.get("/api/contact-messages/")
        response = ContactMessageViewSet.as_view({"get": "list"})(request)
        self.assertIn(response.status_code, {401, 403})
