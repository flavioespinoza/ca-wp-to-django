"""URL routes for the auth service: login, refresh, and `healthz/`, and nothing else (Contract E).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
"""

from django.urls import path

from accounts.views import LoginView, RefreshView
from config.health import healthz

urlpatterns = [
    path("api/token/", LoginView.as_view(), name="token"),
    path("api/token/refresh/", RefreshView.as_view(), name="token-refresh"),
    path("healthz/", healthz, name="healthz"),
]
