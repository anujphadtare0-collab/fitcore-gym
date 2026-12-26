import os
from datetime import timedelta
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured  # pyright: ignore[reportMissingModuleSource]

from dotenv import load_dotenv  # pyright: ignore[reportMissingImports]

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR.parent / ".env")
load_dotenv(BASE_DIR / ".env", override=False)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-change-this-before-deploying")
DEBUG = os.environ.get("DJANGO_DEBUG", "true").lower() == "true"
if not DEBUG and SECRET_KEY == "dev-only-change-this-before-deploying":
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY before running with DJANGO_DEBUG=false.")
ALLOWED_HOSTS = [host.strip() for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if host.strip()]
render_hostname = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
vercel_hostnames = [
    os.environ.get("VERCEL_URL", "").strip(),
    os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", "").strip(),
]
for hostname in [render_hostname, *vercel_hostnames]:
    hostname = hostname.removeprefix("https://").removeprefix("http://").split("/", 1)[0]
    if hostname and hostname not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(hostname)
if render_hostname or os.environ.get("VERCEL"):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SESSION_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SAMESITE = "Lax"

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "gym.apps.GymConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

import pymysql  # pyright: ignore[reportMissingImports, reportMissingModuleSource]
pymysql.install_as_MySQLdb()

db_host = os.environ.get("DB_HOST", "localhost" if DEBUG else "").strip()
if not db_host:
    raise ImproperlyConfigured("Set DB_HOST to the reachable production MySQL hostname.")
if not DEBUG and db_host.lower() in {"localhost", "127.0.0.1", "::1"}:
    raise ImproperlyConfigured("DB_HOST must be a remote MySQL hostname when DJANGO_DEBUG=false.")

DATABASES = {"default": {
    "ENGINE": "django.db.backends.mysql",
    "NAME": os.environ.get("DB_NAME", "railway"),
    "USER": os.environ.get("DB_USER", "root"),
    "PASSWORD": os.environ.get("DB_PASSWORD", ""),
    "HOST": db_host,
    "PORT": int(os.environ.get("DB_PORT", "3306")),
    "OPTIONS": {"charset": "utf8mb4"},
    # Avoid accumulating one persistent MySQL connection per request thread on
    # local/dev databases with a low max_connections limit. Deployments can opt
    # into persistent connections explicitly with DB_CONN_MAX_AGE.
    "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "0")),
    "CONN_HEALTH_CHECKS": True,
}}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "en-us"
TIME_ZONE = os.environ.get("TIME_ZONE", "Asia/Kolkata")
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = os.environ.get("MEDIA_URL", "/media/")
if not MEDIA_URL.startswith("/"):
    MEDIA_URL = f"/{MEDIA_URL}"
if not MEDIA_URL.endswith("/"):
    MEDIA_URL = f"{MEDIA_URL}/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))

AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME", "").strip()
if AWS_STORAGE_BUCKET_NAME:
    if not DEBUG and not (os.environ.get("AWS_ACCESS_KEY_ID") and os.environ.get("AWS_SECRET_ACCESS_KEY")):
        raise ImproperlyConfigured("Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY for persistent Vercel media storage.")
    INSTALLED_APPS.append("storages")
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                "bucket_name": AWS_STORAGE_BUCKET_NAME,
                "access_key": os.environ.get("AWS_ACCESS_KEY_ID"),
                "secret_key": os.environ.get("AWS_SECRET_ACCESS_KEY"),
                "region_name": os.environ.get("AWS_S3_REGION_NAME") or None,
                "endpoint_url": os.environ.get("AWS_S3_ENDPOINT_URL") or None,
                "file_overwrite": False,
                "default_acl": None,
            },
        },
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
elif not DEBUG:
    raise ImproperlyConfigured("Set AWS_STORAGE_BUCKET_NAME and S3 credentials for persistent media uploads on Vercel.")
if not DEBUG and not MEDIA_URL.startswith("https://"):
    raise ImproperlyConfigured("Set MEDIA_URL to the public HTTPS base URL for equipment and diet images in production.")

if "VERCEL" in os.environ:
    CORS_ALLOWED_ORIGINS = [origin.strip() for origin in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",") if origin.strip()]
    for hostname in vercel_hostnames:
        hostname = hostname.removeprefix("https://").removeprefix("http://").split("/", 1)[0]
        if hostname:
            origin = f"https://{hostname}"
            if origin not in CORS_ALLOWED_ORIGINS:
                CORS_ALLOWED_ORIGINS.append(origin)
else:
    CORS_ALLOWED_ORIGINS = [origin.strip() for origin in os.environ.get("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if origin.strip()]
CSRF_TRUSTED_ORIGINS = list(dict.fromkeys([
    *CORS_ALLOWED_ORIGINS,
    *(f"https://{host.removeprefix('https://').removeprefix('http://').split('/', 1)[0]}" for host in vercel_hostnames if host),
]))
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
CONTACT_EMAIL = os.environ.get("CONTACT_RECEIVER_EMAIL", os.environ.get("CONTACT_EMAIL", ""))
EMAIL_HOST = os.environ.get("SMTP_HOST", os.environ.get("EMAIL_HOST", ""))
EMAIL_PORT = int(os.environ.get("SMTP_PORT", os.environ.get("EMAIL_PORT", "587")))
EMAIL_HOST_USER = os.environ.get("SMTP_USER", os.environ.get("EMAIL_HOST_USER", ""))
EMAIL_HOST_PASSWORD = os.environ.get("SMTP_PASS", os.environ.get("EMAIL_HOST_PASSWORD", ""))
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "").strip()
if not DEFAULT_FROM_EMAIL or "your-" in DEFAULT_FROM_EMAIL.lower():
    DEFAULT_FROM_EMAIL = f"FitCore <{EMAIL_HOST_USER}>" if EMAIL_HOST_USER and "your-" not in EMAIL_HOST_USER.lower() else "FitCore <noreply@fitcore.local>"
EMAIL_USE_TLS = os.environ.get("SMTP_USE_TLS", os.environ.get("EMAIL_USE_TLS", "true")).lower() == "true"
EMAIL_USE_SSL = os.environ.get("SMTP_USE_SSL", os.environ.get("EMAIL_USE_SSL", "false")).lower() == "true"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "gym.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_FILTER_BACKENDS": ["rest_framework.filters.SearchFilter", "rest_framework.filters.OrderingFilter"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 100,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle", "rest_framework.throttling.UserRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"anon": "120/hour", "user": "1200/hour", "auth": "20/hour", "contact": "5/hour"},
}
JWT_ACCESS_TTL = timedelta(minutes=int(os.environ.get("JWT_ACCESS_MINUTES", "15")))
JWT_REFRESH_TTL = timedelta(days=int(os.environ.get("JWT_REFRESH_DAYS", "7")))
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
