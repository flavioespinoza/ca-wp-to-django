"""Settings for the main app, read from the environment (decision 100.7).

The app refuses to start without a secret key and refuses `*` as an allowed
host. Debug is off unless `DJANGO_DEBUG` is exactly `1`. Time and URL
behavior is written out, not left to a default (decision 100.8).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
"""

import os
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured


def _required(name):
    """Return an environment variable, refusing to start when it is missing or empty.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    value = os.environ.get(name, "")
    if not value:
        raise ImproperlyConfigured(f"{name} must be set")
    return value


ALLOWED_ENVIRONMENTS = ("development", "preview", "production")


def _environment():
    """Return ENVIRONMENT, refusing to start unless it is development, preview, or production.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    value = os.environ.get("ENVIRONMENT", "")
    if value not in ALLOWED_ENVIRONMENTS:
        allowed = ", ".join(ALLOWED_ENVIRONMENTS)
        raise ImproperlyConfigured(f"ENVIRONMENT must be one of: {allowed}")
    return value


def _allowed_hosts(raw):
    """Split a comma-separated host list, refusing an empty list and the `*` wildcard.

    A wildcard would let any Host header through; with an empty list and
    debug off every request answers 400 (finding BB).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    hosts = [host.strip() for host in raw.split(",") if host.strip()]
    if not hosts:
        raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must name at least one host")
    if "*" in hosts:
        raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must not be *")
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


# The app's own folder, and the front end's beside it: backend/ and frontend/ in the repository,
# /app and /frontend in the image's build (decision 400.2).
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"

SECRET_KEY = _required("DJANGO_SECRET_KEY")

# ENVIRONMENT is strictly a deployment label and turns no behavior on or off (D44, issue #116).
ENVIRONMENT = _environment()

DEBUG = os.environ.get("DJANGO_DEBUG", "") == "1"

ALLOWED_HOSTS = _allowed_hosts(os.environ.get("DJANGO_ALLOWED_HOSTS", ""))

# The catalog and the framework that serves its list (decisions 200.1 and 200.2).
# django.contrib.auth is not installed: the main app holds no accounts (decision 200.3).
# sites and redirects record an old address when the import renames a slug (decision 220.15).
INSTALLED_APPS = [
    "django.contrib.sites",
    "django.contrib.redirects",
    "django.contrib.staticfiles",
    "django_filters",
    "rest_framework",
    "catalog",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Answers an old address with 301 when nothing else matched it (decisions 220.15 and 220.19).
    "config.responses.OldAddressMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "catalog.context_processors.environment",
            ],
        },
    }
]

ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": _required("WEB_DB_HOST"),
        "PORT": os.environ.get("WEB_DB_PORT", "5432"),
        "NAME": _required("WEB_DB_NAME"),
        "USER": _required("WEB_DB_USER"),
        "PASSWORD": _required("WEB_DB_PASSWORD"),
        # A database that does not answer must fail fast, so /healthz/ can say 503 within 5 seconds.
        "OPTIONS": {"connect_timeout": 3},
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

USE_TZ = True
TIME_ZONE = "UTC"
APPEND_SLASH = True

# Django REST Framework, with nothing left to a default (decisions 200.3 and 200.5):
# no authentication and no user class, since django.contrib.auth is not
# installed; JSON in and out only, since the browsable page needs static files
# this app does not serve; no throttles; and `format` in the query string is an
# unknown name like any other (decision 200.10).
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "UNAUTHENTICATED_USER": None,
    "UNAUTHENTICATED_TOKEN": None,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    # The framework's JSON parser, with a 400 for a body nested too deeply (decision 330.18).
    "DEFAULT_PARSER_CLASSES": ["config.parsers.DepthSafeJSONParser"],
    "DEFAULT_THROTTLE_CLASSES": [],
    "URL_FORMAT_OVERRIDE": None,
}

# Static files served by WhiteNoise with content-hashed filenames (decision 410.13).
STATIC_URL = "/static/"
STATIC_ROOT = "/app/staticfiles"
STATICFILES_DIRS = ["/app/static"] if os.path.isdir("/app/static") else []
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# Site title shown in the header and fallback <title> (decision 410.17).
SITE_NAME = os.environ.get("SITE_NAME", "Brand Reviews Challenge")

# The redirects app keeps its old addresses under one site (decision 220.15).
SITE_ID = 1

# The WordPress source of manage.py import_wordpress (decisions 220.2 and 220.3).
# The import runs only when WP_IMPORT_ENABLED is exactly 1; compose leaves it unset.
WP_IMPORT_ENABLED = os.environ.get("WP_IMPORT_ENABLED", "") == "1"
WP_SOURCE = {
    "HOST": os.environ.get("WP_DB_HOST", "db"),
    "PORT": os.environ.get("WP_DB_PORT", "3306"),
    "NAME": os.environ.get("WP_DB_NAME", "wp"),
    "USER": os.environ.get("WP_DB_USER", "wp"),
    "PASSWORD": os.environ.get("WP_DB_PASSWORD", ""),
    "TABLE_PREFIX": os.environ.get("WP_TABLE_PREFIX", "wp_"),
}


def _public_key():
    """Return the auth service's public key, read again whenever its file changes (decision 330.6).

    The shared library's adapter calls this for every token it checks.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    from catalog.public_key import current_public_key

    return current_public_key()


# The protected write endpoint (module 330). The main app checks a token itself,
# with the shared library and the auth service's public key, read from the file
# the auth service writes to the shared key volume, which web mounts read-only.
# The issuer and the audience are the auth service's own settings and defaults.
AUTH_PUBLIC_KEY_FILE = os.environ.get("AUTH_PUBLIC_KEY_FILE", "/keys/public/public.pem")
SERVICE_AUTH = {
    "PUBLIC_KEY": _public_key,
    "ISSUER": _required("AUTH_TOKEN_ISSUER"),
    "AUDIENCE": _required("AUTH_TOKEN_AUDIENCE"),
}

# One line for each accepted edit (decision 330.15). With debug off, Django only mails
# a 500 to the admins, and there are none, so it is also written here, without the
# error's message (decision 100.13). Every other logger keeps Django's defaults.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"debug_is_off": {"()": "django.utils.log.RequireDebugFalse"}},
    "formatters": {"no_message": {"()": "config.logs.NoMessageFormatter"}},
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
        "errors": {
            "class": "logging.StreamHandler",
            "level": "ERROR",
            "filters": ["debug_is_off"],
            "formatter": "no_message",
        },
    },
    "loggers": {
        "catalog.write": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.request": {"handlers": ["errors"]},
    },
}

# Opt-in HTTPS and deploy security settings (spec 010): default to off for local HTTP,
# turned on in production behind TLS. /healthz/ is exempt from HTTPS redirects so container
# health checks over plain HTTP continue to answer 200.
SECURE_SSL_REDIRECT = _env_bool("DJANGO_SECURE_SSL_REDIRECT")
SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]
SECURE_HSTS_SECONDS = _env_non_negative_int("DJANGO_SECURE_HSTS_SECONDS")
SECURE_HSTS_INCLUDE_SUBDOMAINS = _env_bool("DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS")
SECURE_HSTS_PRELOAD = _env_bool("DJANGO_SECURE_HSTS_PRELOAD")
SECURE_PROXY_SSL_HEADER = _env_proxy_ssl_header("DJANGO_SECURE_PROXY_SSL_HEADER")
CSRF_COOKIE_SECURE = _env_bool("DJANGO_CSRF_COOKIE_SECURE")
