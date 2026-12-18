"""Pages of the brand list: `page` and `page_size`, 12 by default (decision 200.6).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
"""

from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination


class BrandPagination(PageNumberPagination):
    """The framework's page-number pagination, extended to answer 400 for a bad `page_size`.

    The stock class falls back to the default size for a value it cannot read
    and cuts a large one down to the maximum, answering 200 either way
    (finding U). Here `page_size` must be a whole number from 1 to 100. A page
    that does not exist answers 404 with `{"detail": "Invalid page."}`, as the
    stock class does.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u
    """

    page_size = 12
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_page_size(self, request):
        """Return the page size asked for, or the default when none is; raise a 400 for any other value.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
        """
        # `get` would return the last copy only, and a bad first one would pass unseen (decision 200.15).
        values = request.query_params.getlist(self.page_size_query_param)
        if not values:
            return self.page_size
        if len(values) > 1:
            raise ValidationError({self.page_size_query_param: ["Given more than once; send one value."]})
        raw = values[0]
        if not (raw.isascii() and raw.isdigit()) or not 1 <= int(raw) <= self.max_page_size:
            raise ValidationError(
                {self.page_size_query_param: [f"Must be a whole number from 1 to {self.max_page_size}."]}
            )
        return int(raw)
