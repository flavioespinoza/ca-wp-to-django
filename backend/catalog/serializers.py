"""The row of the brand list: seven keys and `top_review`, numbers as JSON numbers (decisions 200.11 and 210.4).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
"""

from django.utils.dateparse import parse_datetime
from rest_framework import serializers

from catalog.display_text import decode_entities
from catalog.models import Brand, Industry
from catalog.snippets import cut_words

# Renders a time as ISO 8601 in UTC ending in `Z`, the framework's own format (decision 210.4).
UTC_TIME = serializers.DateTimeField()


class StoredTextField(serializers.CharField):
    """A stored name or title as it reads: `AT&amp;T` in the database is AT&T in the answer (decision 410.9).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """

    def to_representation(self, value):
        """Decode the entities WordPress stored; JSON text is not HTML, so nothing is escaped here.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
        """
        return decode_entities(super().to_representation(value))


class IndustryInRowSerializer(serializers.ModelSerializer):
    """The industry inside a row: exactly `name` and `slug`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ab
    """

    name = StoredTextField(read_only=True)

    class Meta:
        """Only the two keys a caller needs.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ab
        """

        model = Industry
        fields = ["name", "slug"]


class TopReviewField(serializers.Field):
    """The `top_review` of a row: null, or exactly six keys (decision 210.4).

    The view hands over the picked review as one JSON object from the page
    query. The snippet is cut here from the plain text with the one shared
    function; the body, the WordPress id, and the location are never shown.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#contract
    """

    def to_representation(self, value):
        """Return the six keys of the picked review, `rating` as a whole number and `published_at` ending in `Z`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
        """
        return {
            "title": decode_entities(value["title"]),
            "snippet": cut_words(value["body_text"]),
            "rating": int(value["rating"]),
            "reviewer_name": decode_entities(value["reviewer_name"]),
            "published_at": UTC_TIME.to_representation(parse_datetime(value["published_at"])),
            "slug": value["slug"],
        }


class BrandRowSerializer(serializers.ModelSerializer):
    """One row of `GET /api/brands/`: no WordPress id, no stored rating, no timestamps.

    `average_rating` and `review_count` are read from the annotations the view
    adds. The average is a float, so it renders as a JSON number, never as the
    decimal string the framework gives a decimal by default (finding AC).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ac
    """

    name = StoredTextField(read_only=True)
    industry = IndustryInRowSerializer(read_only=True)
    average_rating = serializers.FloatField(read_only=True, allow_null=True)
    review_count = serializers.IntegerField(read_only=True)
    headquarters = StoredTextField(read_only=True)
    top_review = TopReviewField(read_only=True)

    class Meta:
        """The seven keys of decision 200.11, in order, and `top_review` of decision 210.4.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
        """

        model = Brand
        fields = [
            "name",
            "slug",
            "industry",
            "average_rating",
            "review_count",
            "headquarters",
            "short_description",
            "top_review",
        ]
