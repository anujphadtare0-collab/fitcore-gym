from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .tokens import decode_token


class MemberPrincipal:
    is_authenticated = True
    is_anonymous = False
    is_staff = False
    is_superuser = False

    def __init__(self, user_id, email):
        self.pk = user_id
        self.user_id = user_id
        self.email = email
        self.username = email
        self.role = "member"


class JWTAuthentication(BaseAuthentication):
    keyword = b"bearer"

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if len(parts) != 2 or parts[0].lower() != self.keyword:
            raise AuthenticationFailed("Use the Bearer authorization scheme.")
        try:
            token = parts[1].decode("ascii")
        except UnicodeDecodeError:
            raise AuthenticationFailed("Invalid authentication token.")
        claims = decode_token(token, "access")
        if claims.get("role") == "admin":
            user = get_user_model().objects.filter(pk=claims.get("uid"), is_active=True, is_staff=True, username=claims.get("sub")).first()
            if user:
                return user, claims
            raise AuthenticationFailed("This administrator account is inactive.")
        if claims.get("role") == "member":
            from .models import LegacyUser
            try:
                user = LegacyUser.objects.select_related("member").get(pk=claims["uid"], role="member", member__status__iexact="active")
            except (LegacyUser.DoesNotExist, KeyError, ValueError):
                raise AuthenticationFailed("This member account is inactive.")
            principal = MemberPrincipal(user.user_id, user.email)
            principal.member_id = user.member_id
            return principal, claims
        raise AuthenticationFailed("This account does not have application access.")

    def authenticate_header(self, request):
        return "Bearer"
