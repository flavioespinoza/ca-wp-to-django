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

# JSON like every other answer of this service (decision 310.15).
handler400 = "config.responses.bad_request"
handler404 = "config.responses.not_found"
handler500 = "config.responses.server_error"
