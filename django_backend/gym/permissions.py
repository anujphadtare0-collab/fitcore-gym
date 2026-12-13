from rest_framework.permissions import BasePermission, IsAdminUser


class AdminOnly(IsAdminUser):
    message = "Administrator access is required."


class MemberOnly(BasePermission):
    message = "Member access is required."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and getattr(request.user, "role", None) == "member")
