from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AdminLoginView, AttendanceCheckInView, AttendanceCheckOutView, AttendanceCsvExportView, AttendanceReportView, AttendanceViewSet, ContactMessageViewSet, ContactView, DashboardView, DietPlanViewSet, EquipmentCatalogViewSet,
    EquipmentViewSet, GoogleAuthConfigView, GoogleLoginView, GymNotificationViewSet, GymSettingViewSet, HealthView, LoginView, LogoutView, MemberAttendanceView, MemberNotificationsView,
    MemberDietViewSet, MemberPaymentsView, MemberProfileView, MemberRegistrationView,
    MemberDietPlansView, MemberPlanReminderView, MemberProgressView, MemberReportView, MemberViewSet, MemberWellnessProfileViewSet, MemberWellnessView, MemberWorkoutAssignmentView, MemberWorkoutsView, MemberProgressViewSet,
    MembershipPlanViewSet, PasswordResetConfirmView, PasswordResetRequestView,
    PaymentViewSet, RefreshView, RevenueReportView, TrainerScheduleViewSet,
    TrainerViewSet, WorkoutPlanViewSet,
)

router = DefaultRouter()
router.register("members", MemberViewSet, basename="member")
router.register("member-profiles", MemberWellnessProfileViewSet, basename="member-profile-admin")
router.register("member-progress", MemberProgressViewSet, basename="member-progress-admin")
router.register("gym-notifications", GymNotificationViewSet, basename="gym-notification-admin")
router.register("gym-settings", GymSettingViewSet, basename="gym-setting-admin")
router.register("trainers", TrainerViewSet, basename="trainer")
router.register("workouts", WorkoutPlanViewSet, basename="workout")
router.register("attendance", AttendanceViewSet, basename="attendance")
router.register("diets", DietPlanViewSet, basename="diet")
router.register("memberDiets", MemberDietViewSet, basename="member-diet")
router.register("equipment", EquipmentViewSet, basename="equipment")
router.register("equipment-catalog", EquipmentCatalogViewSet, basename="equipment-catalog")
router.register("schedules", TrainerScheduleViewSet, basename="schedule")
router.register("memberships", MembershipPlanViewSet, basename="membership")
router.register("payments", PaymentViewSet, basename="payment")
router.register("contact-messages", ContactMessageViewSet, basename="contact-message")

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("auth/google/config/", GoogleAuthConfigView.as_view(), name="google-auth-config"),
    path("auth/google/", GoogleLoginView.as_view(), name="google-login"),
    path("auth/register/", MemberRegistrationView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/admin/login/", AdminLoginView.as_view(), name="admin-login"),
    path("auth/refresh/", RefreshView.as_view(), name="refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/password-reset/", PasswordResetRequestView.as_view(), name="password-reset"),
    path("auth/password-reset/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
    path("contact/", ContactView.as_view(), name="contact"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("member/me/", MemberProfileView.as_view(), name="member-profile"),
    path("member/profile-details/", MemberWellnessView.as_view(), name="member-wellness-profile"),
    path("member/progress/", MemberProgressView.as_view(), name="member-progress"),
    path("member/notifications/", MemberNotificationsView.as_view(), name="member-notifications"),
    path("member-plan-reminders/", MemberPlanReminderView.as_view(), name="member-plan-reminders"),
    path("member/diet-plans/", MemberDietPlansView.as_view(), name="member-diet-plans"),
    path("member/attendance/", MemberAttendanceView.as_view(), name="member-attendance"),
    path("attendance/check-in/", AttendanceCheckInView.as_view(), name="attendance-check-in"),
    path("attendance/check-out/", AttendanceCheckOutView.as_view(), name="attendance-check-out"),
    path("attendance/export/", AttendanceCsvExportView.as_view(), name="attendance-export"),
    path("member/payments/", MemberPaymentsView.as_view(), name="member-payments"),
    path("member/workouts/", MemberWorkoutsView.as_view(), name="member-workouts"),
    path("workout-assignments/", MemberWorkoutAssignmentView.as_view(), name="workout-assign"),
    path("workout-assignments/<int:pk>/", MemberWorkoutAssignmentView.as_view(), name="workout-unassign"),
    path("reports/revenue/", RevenueReportView.as_view(), name="report-revenue"),
    path("reports/members/", MemberReportView.as_view(), name="report-members"),
    path("reports/attendance/", AttendanceReportView.as_view(), name="report-attendance"),
    path("", include(router.urls)),
]
