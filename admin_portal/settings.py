from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import unquote, urlsplit


BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = False
ALLOWED_HOSTS = [host.strip() for host in os.getenv("DJANGO_ALLOWED_HOSTS", "").split(",") if host.strip()]
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if origin.strip()]

database_url = os.getenv("DATABASE_URL")
if database_url:
    database = urlsplit(database_url)
    if database.scheme not in ("postgres", "postgresql") or not database.hostname or not database.path.strip("/"):
        raise ValueError("DATABASE_URL must be a PostgreSQL URL with host and database")
    database_config = {
        "NAME": unquote(database.path.lstrip("/")), "USER": unquote(database.username or ""),
        "PASSWORD": unquote(database.password or ""), "HOST": database.hostname,
        "PORT": database.port or 5432,
    }
else:
    required = ("PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD")
    if any(not os.getenv(name) for name in required):
        raise ValueError("Set DATABASE_URL or all PGHOST, PGDATABASE, PGUSER and PGPASSWORD")
    database_config = {
        "NAME": os.environ["PGDATABASE"], "USER": os.environ["PGUSER"],
        "PASSWORD": os.environ["PGPASSWORD"], "HOST": os.environ["PGHOST"],
        "PORT": int(os.getenv("PGPORT", "5432")),
    }
DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", **database_config, "CONN_MAX_AGE": 60}}

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "admin_portal.operations",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "admin_portal.operations.totp.OTPRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "admin_portal.operations.public_db.PublicGuardMiddleware",
]
ROOT_URLCONF = "admin_portal.urls"
LANGUAGE_CODE = "es"
TIME_ZONE = "Europe/Madrid"
USE_TZ = True
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]
WSGI_APPLICATION = "admin_portal.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "/static/"
LOGIN_URL = "/admin/login/"
LOGIN_REDIRECT_URL = "/admin/"
LOGOUT_REDIRECT_URL = "/admin/login/"
SESSION_COOKIE_AGE = 3600
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
_https = os.getenv("PORTAL_HTTPS", "0") == "1"
SESSION_COOKIE_SECURE = _https
CSRF_COOKIE_SECURE = _https
SECURE_SSL_REDIRECT = _https
SECURE_HSTS_SECONDS = int(os.getenv("PORTAL_HSTS_SECONDS", "31536000")) if _https else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = _https and os.getenv("PORTAL_HSTS_SUBDOMAINS", "0") == "1"
SECURE_HSTS_PRELOAD = _https and os.getenv("PORTAL_HSTS_PRELOAD", "0") == "1"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if os.getenv("PORTAL_TRUST_PROXY_HTTPS", "0") == "1" else None
PORTAL_TRUST_PROXY_CLIENT_IP = os.getenv("PORTAL_TRUST_PROXY_CLIENT_IP", "0") == "1"
BUNGIE_API_KEY = os.getenv("BUNGIE_API_KEY", "")
BUNGIE_OAUTH_CLIENT_ID = os.getenv("BUNGIE_OAUTH_CLIENT_ID", "50182")
PORTAL_TOTP_ENCRYPTION_KEY = os.getenv("PORTAL_TOTP_ENCRYPTION_KEY", "")  # dedicated Fernet key, no fallback
BUNGIE_OAUTH_ENCRYPTION_KEY = os.getenv("BUNGIE_OAUTH_ENCRYPTION_KEY", os.getenv("TELEGRAM_ENCRYPTION_KEY", ""))
