"""Routes of the catalog app, mounted at `api/brands/`: the brand list and the one write endpoint.

The write route matches its address with or without the final slash, so a
write is never answered with a redirect (decision 330.10).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-av
"""

from django.urls import path

from catalog.views import BrandListView
from catalog.write_views import BrandWriteView

urlpatterns = [
    path("", BrandListView.as_view(), name="brand-list"),
    path("<slug:slug>/", BrandWriteView.as_view(), name="brand-write"),
    path("<slug:slug>", BrandWriteView.as_view(), name="brand-write-no-slash"),
]
