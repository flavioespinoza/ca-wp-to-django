"""URL routes for the main app: `healthz/` (100.10), `api/brands/` (200.1), and pages (410.2).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
"""

from django.urls import include, path

from catalog.page_views import brand_detail, brand_list, home, review_detail
from config.health import healthz

urlpatterns = [
    path("", home, name="home"),
    path("brand/", brand_list, name="brand-list-page"),
    path("brand/<str:slug>/", brand_detail, name="brand-detail"),
    path("review/<str:slug>/", review_detail, name="review-detail"),
    path("healthz/", healthz, name="healthz"),
    path("api/brands/", include("catalog.urls")),
]

handler404 = "catalog.page_views.page_not_found"
# JSON under /api/, HTML elsewhere (decision 200.15).
handler400 = "config.responses.bad_request"
handler500 = "config.responses.server_error"
