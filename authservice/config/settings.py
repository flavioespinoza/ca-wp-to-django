"""Settings for the auth service, read from the environment (decision 310.12).

The service refuses to start without a secret key and refuses `*` as an
allowed host. Debug is off unless `AUTH_DEBUG` is exactly `1`. Tokens are
issued with `djangorestframework-simplejwt`, set to the spec: RS256 with the
service's own key pair, rotation on, the used refresh token blacklisted, the
subject taken from the account's `uuid` (decision 310.14).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
"""

import os
import re
from datetime import timedelta

from django.core.exceptions import ImproperlyConfigured


def _required(name):
    """Return an environment variable, refusing to start when it is missing or empty.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    value = os.environ.get(name, "")
    if not value:
        raise ImproperlyConfigured(f"{name} must be set")
    return value


def _allowed_hosts(raw):
    """Split a comma-separated host list, refusing an empty list and the `*` wildcard.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    hosts = [host.strip() for host in raw.split(",") if host.strip()]
    if not hosts:
        raise ImproperlyConfigured("AUTH_ALLOWED_HOSTS must name at least one host")
    if "*" in hosts:
        raise ImproperlyConfigured("AUTH_ALLOWED_HOSTS must not be *")
    return hosts


def _env_bool(name):
    """Return a boolean environment variable (`0` or unset is False, `1` is True); refuse any other value.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    raw = os.environ.get(name, "").strip()
    if raw in ("", "0"):
        return False
    if raw == "1":
        return True
    raise ImproperlyConfigured(f"{name} must be 0 or 1")


def _env_non_negative_int(name):
    """Return a non-negative integer environment variable (unset is `0`); refuse non-integers or negatives.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    raw = os.environ.get(name, "").strip()
    if not raw:
        return 0
    if not (raw.isascii() and raw.isdigit()):
        raise ImproperlyConfigured(f"{name} must be a non-negative integer")
    return int(raw)


def _env_proxy_ssl_header(name):
    """Return a `(header, value)` tuple from `HEADER,value` (unset is None); refuse malformed values.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    parts = [part.strip() for part in raw.split(",")]
    if len(parts) != 2 or not re.fullmatch(r"HTTP_[A-Z0-9_]+", parts[0]) or not parts[1]:
        raise ImproperlyConfigured(f"{name} must be HEADER,value (for example HTTP_X_FORWARDED_PROTO,https)")
    return (parts[0], parts[1])


SECRET_KEY = _required("AUTH_SECRET_KEY")

DEBUG = os.environ.get("AUTH_DEBUG", "") == "1"

ALLOWED_HOSTS = _allowed_hosts(os.environ.get("AUTH_ALLOWED_HOSTS", ""))

# The account and the token package. django.contrib.auth gives the password
# hashers and the login check (rule E); the blacklist app holds used refresh
# tokens (decision 310.6). The admin site is not installed (Non-Goal F).
INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "accounts",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": _required("AUTH_DB_HOST"),
        "PORT": os.environ.get("AUTH_DB_PORT", "5432"),
        "NAME": _required("AUTH_DB_NAME"),
        "USER": _required("AUTH_DB_USER"),
        "PASSWORD": _required("AUTH_DB_PASSWORD"),
        # A database that does not answer must fail fast, so /healthz/ can say 503.
        "OPTIONS": {"connect_timeout": 3},
    }
}

AUTH_USER_MODEL = "accounts.Account"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

USE_TZ = True
TIME_ZONE = "UTC"
# Only the three routes answer; any other path, with or without a slash, is 404 (Contract E).
APPEND_SLASH = False

AUTH_TOKEN_ISSUER = _required("AUTH_TOKEN_ISSUER")
AUTH_TOKEN_AUDIENCE = _required("AUTH_TOKEN_AUDIENCE")

# Django REST Framework, with nothing left to a default: no authentication on
# the two token endpoints, JSON in and out only, no throttles (Non-Goal D). Our
# parser answers 400 to JSON nested too deeply, and our handler answers 503 when
# the database is down (Contract A, decision 310.15).
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "UNAUTHENTICATED_USER": None,
    "UNAUTHENTICATED_TOKEN": None,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["config.parsers.DepthSafeJSONParser"],
    "DEFAULT_THROTTLE_CLASSES": [],
    "EXCEPTION_HANDLER": "config.responses.exception_handler",
}

# With debug off, Django only mails an error to the admins, and there are none, so
# it is also written here, without its message, which can repeat what the caller
# sent (decision 310.15). Every other logger keeps Django's defaults.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"debug_is_off": {"()": "django.utils.log.RequireDebugFalse"}},
    "formatters": {"no_message": {"()": "config.logs.NoMessageFormatter"}},
    "handlers": {
        "errors": {
            "class": "logging.StreamHandler",
            "level": "ERROR",
            "filters": ["debug_is_off"],
            "formatter": "no_message",
        },
    },
    "loggers": {"django.request": {"handlers": ["errors"]}},
}

# The token package, set to decision 310.14 (findings AJ, AK, AM). The keys are
# not settings: accounts.tokens reads the key files on every use, so a
# rotate_keys takes effect at once (decision 310.9). SIGNING_KEY is None so the
# package's default, the project's secret key, is never a signing key.
SIMPLE_JWT = {
    "ALGORITHM": "RS256",
    "SIGNING_KEY": None,
    "VERIFYING_KEY": "",
    "ISSUER": AUTH_TOKEN_ISSUER,
    "AUDIENCE": AUTH_TOKEN_AUDIENCE,
    "LEEWAY": 0,
    "ACCESS_TOKEN_LIFETIME": timedelta(seconds=300),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": False,
    "USER_ID_FIELD": "uuid",
    "USER_ID_CLAIM": "sub",
    "TOKEN_TYPE_CLAIM": "token_type",
    "JTI_CLAIM": "jti",
    "AUTH_TOKEN_CLASSES": ("accounts.tokens.ServiceAccessToken",),
}

# The WordPress source of `manage.py import_wp_users` (module 320), read the way
# the main app's content import reads it. The import runs only when
# WP_IMPORT_ENABLED is exactly 1; compose leaves it unset (decision 320.3, D11).
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
WP_IMPORT_ENABLED = os.environ.get("WP_IMPORT_ENABLED", "") == "1"
WP_SOURCE = {
    "HOST": os.environ.get("WP_DB_HOST", "db"),
    "PORT": os.environ.get("WP_DB_PORT", "3306"),
    "NAME": os.environ.get("WP_DB_NAME", "wp"),
    "USER": os.environ.get("WP_DB_USER", "wp"),
    "PASSWORD": os.environ.get("WP_DB_PASSWORD", ""),
    "TABLE_PREFIX": os.environ.get("WP_TABLE_PREFIX", "wp_"),
}

# Opt-in HTTPS and deploy security settings (spec 010): default to off for local HTTP,
# turned on in production behind TLS. The auth service sets no cookies (no sessions, no
# CSRF middleware, JSON and bearer tokens only), so no cookie settings are configured and
# security.W003 is silenced with this reason. /healthz/ is exempt from HTTPS redirects.
SECURE_SSL_REDIRECT = _env_bool("AUTH_SECURE_SSL_REDIRECT")
SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]
SECURE_HSTS_SECONDS = _env_non_negative_int("AUTH_SECURE_HSTS_SECONDS")
SECURE_HSTS_INCLUDE_SUBDOMAINS = _env_bool("AUTH_SECURE_HSTS_INCLUDE_SUBDOMAINS")
SECURE_HSTS_PRELOAD = _env_bool("AUTH_SECURE_HSTS_PRELOAD")
SECURE_PROXY_SSL_HEADER = _env_proxy_ssl_header("AUTH_SECURE_PROXY_SSL_HEADER")
SILENCED_SYSTEM_CHECKS = ["security.W003"]
