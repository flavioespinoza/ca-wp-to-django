"""The brand list endpoint, `GET /api/brands/` (decisions 200.5 to 200.13).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
"""

from django.db.models import Avg, Case, Count, IntegerField, JSONField, OuterRef, Subquery, Value, When
from django.db.models.functions import JSONObject, Length, Round, Trim
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.generics import ListAPIView

from catalog.filters import BrandFilter, StrictOrderingFilter
from catalog.models import Brand, Review
from catalog.pagination import BrandPagination
from catalog.serializers import BrandRowSerializer

# A review is detailed when its trimmed plain text is at least this long (decision 210.2).
DETAILED_MIN_CHARS = 200


def top_review_subquery():
    """Return the top review of the outer brand as one JSON object, or null when it has no reviews.

    Detailed reviews sort first, so the pick falls back to all of a brand's
    reviews only when none is detailed (decision 210.1). Then: newest, longest
    trimmed plain text, highest rating, title A to Z, reviewer name A to Z,
    lowest id (decision 210.3). It runs inside the page query, tied to the
    row's brand, and never joins the reviews a second time, so the average and
    the count are untouched (decision 210.6).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-y
    """
    reviews = (
        Review.objects.filter(brand=OuterRef("pk"))
        .annotate(plain_length=Length(Trim("body_text")))
        .annotate(
            detailed=Case(
                When(plain_length__gte=DETAILED_MIN_CHARS, then=Value(1)),
                default=Value(0),
                output_field=IntegerField(),
            )
        )
        .order_by("-detailed", "-published_at", "-plain_length", "-rating", "title", "reviewer_name", "id")
        .values(
            top=JSONObject(
                title="title",
                body_text="body_text",
                rating="rating",
                reviewer_name="reviewer_name",
                published_at="published_at",
                slug="slug",
            )
        )[:1]
    )
    return Subquery(reviews, output_field=JSONField())


def brand_list_queryset():
    """Return the brands with their industry, unrounded and rounded average, review count, and top review.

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
        .annotate(top_review=top_review_subquery())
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
        """Return the annotated brands without their bodies, which no row shows (decision 200.17).

        The filters and the sort are applied after.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
        """
        return brand_list_queryset().defer("body_html", "body_text")
