import base64
import binascii
import hashlib
import hmac
import json
import secrets
import time
import uuid

from django.conf import settings
from rest_framework.exceptions import AuthenticationFailed


def _b64encode(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def issue_token(user_id, role, subject, token_type="access"):
    now = int(time.time())
    lifetime = settings.JWT_REFRESH_TTL if token_type == "refresh" else settings.JWT_ACCESS_TTL
    claims = {
        "sub": str(subject), "uid": int(user_id), "role": role, "typ": token_type,
        "iat": now, "exp": now + int(lifetime.total_seconds()), "jti": str(uuid.uuid4()),
        "iss": "fitcore-api",
    }
    header = {"alg": "HS256", "typ": "JWT"}
    signing_input = f"{_b64encode(json.dumps(header, separators=(',', ':')).encode())}.{_b64encode(json.dumps(claims, separators=(',', ':')).encode())}"
    signature = hmac.new(settings.SECRET_KEY.encode(), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{_b64encode(signature)}", claims


def decode_token(token, expected_type="access"):
    try:
        encoded_header, encoded_claims, encoded_signature = token.split(".")
        header = json.loads(_b64decode(encoded_header))
        claims = json.loads(_b64decode(encoded_claims))
        if header != {"alg": "HS256", "typ": "JWT"}:
            raise ValueError
        signing_input = f"{encoded_header}.{encoded_claims}"
        expected = _b64encode(hmac.new(settings.SECRET_KEY.encode(), signing_input.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(expected, encoded_signature):
            raise ValueError
        if claims.get("iss") != "fitcore-api" or claims.get("typ") != expected_type or int(claims.get("exp", 0)) <= int(time.time()):
            raise ValueError
        return claims
    except (ValueError, TypeError, KeyError, json.JSONDecodeError, UnicodeDecodeError, binascii.Error):
        raise AuthenticationFailed("Invalid or expired authentication token.")


def issue_pair(user_id, role, subject):
    access, _ = issue_token(user_id, role, subject, "access")
    refresh, refresh_claims = issue_token(user_id, role, subject, "refresh")
    return {"access": access, "refresh": refresh, "user": {"username": subject, "role": role, "is_staff": role == "admin"}}
