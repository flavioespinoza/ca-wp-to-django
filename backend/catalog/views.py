"""The brand list endpoint, `GET /api/brands/` (decisions 200.5 to 200.13).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
"""

from django.db.models import Avg, Count
from django.db.models.functions import Round
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.generics import ListAPIView

from catalog.filters import BrandFilter, StrictOrderingFilter
from catalog.models import Brand
from catalog.pagination import BrandPagination
from catalog.serializers import BrandRowSerializer


def brand_list_queryset():
    """Return the brands with their industry, unrounded and rounded average, and review count.

    All three come from one query with the page (decision 200.13). The average
    is rounded to one decimal in PostgreSQL, which rounds a numeric half away
    from zero, so 3.25 reads 3.3 (decision 200.12). A brand with no reviews has
    a null average and a count of 0 (finding X).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-a
    """
    return (
        Brand.objects.select_related("industry")
        .annotate(average_raw=Avg("reviews__rating"), review_count=Count("reviews"))
        .annotate(average_rating=Round("average_raw", 1))
    )


class BrandListView(ListAPIView):
    """List brands, a page at a time, with an industry filter and two sorts; GET, HEAD, and OPTIONS only.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """

    serializer_class = BrandRowSerializer
    pagination_class = BrandPagination
    filter_backends = [DjangoFilterBackend, StrictOrderingFilter]
    filterset_class = BrandFilter
    ordering_fields = ["average_rating", "review_count"]
    ordering = "-average_rating"

    def get_queryset(self):
        """Return the annotated brands; the filters and the sort are applied after.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
        """
        return brand_list_queryset()
