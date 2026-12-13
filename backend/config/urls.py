"""URL routes for the main app: one route, `healthz/` (decision 100.10).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#contract
"""

from django.urls import path

from config.health import healthz

urlpatterns = [
    path("healthz/", healthz, name="healthz"),
]
