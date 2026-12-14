"""The row of the brand list: six keys, numbers as JSON numbers (decision 200.11).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
"""

from rest_framework import serializers

from catalog.models import Brand, Industry


class IndustryInRowSerializer(serializers.ModelSerializer):
    """The industry inside a row: exactly `name` and `slug`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ab
    """

    class Meta:
        """Only the two keys a caller needs.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ab
        """

        model = Industry
        fields = ["name", "slug"]


class BrandRowSerializer(serializers.ModelSerializer):
    """One row of `GET /api/brands/`: no WordPress id, no stored rating, no timestamps.

    `average_rating` and `review_count` are read from the annotations the view
    adds. The average is a float, so it renders as a JSON number, never as the
    decimal string the framework gives a decimal by default (finding AC).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ac
    """

    industry = IndustryInRowSerializer(read_only=True)
    average_rating = serializers.FloatField(read_only=True, allow_null=True)
    review_count = serializers.IntegerField(read_only=True)

    class Meta:
        """The six keys of decision 200.11, in order.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
        """

        model = Brand
        fields = ["name", "slug", "industry", "average_rating", "review_count", "short_description"]
