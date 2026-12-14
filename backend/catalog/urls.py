"""Routes of the catalog app: the brand list, mounted at `api/brands/` (decision 200.1).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
"""

from django.urls import path

from catalog.views import BrandListView

urlpatterns = [
    path("", BrandListView.as_view(), name="brand-list"),
]
