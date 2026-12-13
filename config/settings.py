import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_domain_name

BASE = Path(__file__).resolve().parent.parent
LOCAL = os.environ.get("DIARY_LOCAL") == "1"
TESTING = os.environ.get("DJANGO_SETTINGS_MODULE") == "config.test_settings"
KEYS = Path(os.environ.get("DIARY_KEYS", BASE / ".local/keys"))
DATA = Path(os.environ.get("DIARY_DATA", BASE / ".local/data"))
DEBUG = False
if TESTING:
    SECRET_KEY = "test-only"
else:
    SECRET_KEY = (KEYS / "signing.key").read_text().strip()
    if len(SECRET_KEY) < 64:
        raise ImproperlyConfigured("Invalid signing key")
if LOCAL or TESTING:
    ALLOWED_HOSTS = ["localhost", "127.0.0.1"] + (["testserver"] if TESTING else [])
else:
    HOST = os.environ.get("DIARY_HOST", "").lower()
    try:
        validate_domain_name(HOST)
        if not HOST.isascii() or HOST.endswith("."):
            raise ValidationError("Invalid hostname")
    except ValidationError:
        raise ImproperlyConfigured(
            "Set DIARY_HOST to a single DNS hostname, e.g. diary.example.org"
        ) from None
    ALLOWED_HOSTS = [HOST]
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 86400

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "diary",
]
MIDDLEWARE = [
    "diary.middleware.Privacy",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.contrib.auth.context_processors.auth",
                "django.template.context_processors.request",
            ]
        },
    }
]
STATIC_URL = "/static/"
STATIC_ROOT = BASE / "diary/static"
WHITENOISE_MAX_AGE = 0
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA / "diary.sqlite3",
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 8},
    }
}
LANGUAGE_CODE = "pl"
TIME_ZONE = "Europe/Warsaw"
USE_TZ = True
LOGIN_URL = "/odblokuj/"
SESSION_COOKIE_NAME = "diary_session" if LOCAL or TESTING else "__Host-diary"
CSRF_COOKIE_NAME = "diary_csrf" if LOCAL or TESTING else "__Host-diary-csrf"
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not (LOCAL or TESTING)
SESSION_COOKIE_HTTPONLY = CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = CSRF_COOKIE_SAMESITE = "Strict"
SESSION_COOKIE_AGE = 900
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_SAVE_EVERY_REQUEST = True
SECURE_REFERRER_POLICY = "same-origin"
CSRF_FAILURE_VIEW = "diary.views.csrf_failure"
DATA_UPLOAD_MAX_MEMORY_SIZE = 524288
DATA_UPLOAD_MAX_NUMBER_FIELDS = 32
DATA_UPLOAD_MAX_NUMBER_FILES = 0
PASSWORD_HASHERS = ["django.contrib.auth.hashers.Argon2PasswordHasher"]
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
# Suppress URLs and exception context in framework request logging.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"null": {"class": "logging.NullHandler"}},
    "loggers": {"django": {"handlers": ["null"], "propagate": False}},
}
