"""The two query filters of the brand list: `industry` and `ordering`.

A known parameter with a value the API cannot honor answers 400; it is never
quietly dropped (decisions 200.7 to 200.9).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
"""

from django.db.models import F
from django_filters import rest_framework as df
from django_filters.fields import ModelMultipleChoiceField
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter

from catalog.models import Brand, Industry
from catalog.slugs import slug_forms

# What each allowed sort name sorts on. The average sorts unrounded (decision 200.12).
SORT_COLUMNS = {"average_rating": "average_raw", "review_count": "review_count"}


class IndustrySlugsField(ModelMultipleChoiceField):
    """The `industry` values: every one must be a stored slug, and an empty value means no filter.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aa
    """

    def clean(self, value):
        """Drop empty values, then check each slug that is left against the stored ones.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
        """
        value = [self.stored_slug(item) for item in (value or []) if item != ""]
        return super().clean(value)

    def stored_slug(self, item):
        """Return the stored slug a non-Latin value names, or the value itself, to be refused by its own name.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
        """
        if item.isascii():
            return item
        return self.queryset.filter(slug__in=slug_forms(item)).values_list("slug", flat=True).first() or item


class IndustryFilter(df.ModelMultipleChoiceFilter):
    """A repeatable `industry=<slug>`: a brand matches when its industry is any of them.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aa
    """

    field_class = IndustrySlugsField


class BrandFilter(df.FilterSet):
    """The filter set of the brand list: one parameter, `industry`.

    It filters on `industry__slug`, not on `industry` with a slug as the value,
    which compares the slug with the primary key and fails (run 9 N04).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aa
    """

    industry = IndustryFilter(
        field_name="industry__slug",
        to_field_name="slug",
        queryset=Industry.objects.all(),
        distinct=False,
    )

    class Meta:
        """Only the declared filter; no filter is built from the model's fields.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
        """

        model = Brand
        fields = []


class StrictOrderingFilter(OrderingFilter):
    """The framework's ordering filter, extended to answer 400 for a value it cannot honor.

    The stock filter drops an unknown sort field and answers 200 in some other
    order (decision 200.9). This one takes exactly one of the view's allowed
    names, with or without a leading minus; an empty value means the default.
    Every sort puts a null average last and ends in the id (decision 200.8).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u
    """

    def get_ordering(self, request, queryset, view):
        """Return the one sort term asked for, the view's default when none is, or raise a 400.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
        """
        # `get` would return the last copy only, and a bad first one would pass unseen (decision 200.15).
        values = request.query_params.getlist(self.ordering_param)
        if len(values) > 1:
            raise ValidationError({self.ordering_param: ["Given more than once; send one value."]})
        param = "".join(values).strip()
        if not param:
            return self.get_default_ordering(view)
        fields = [term.strip() for term in param.split(",")]
        valid = self.remove_invalid_fields(queryset, fields, view, request)
        if len(fields) != 1 or valid != fields:
            allowed = [name for field in self.get_valid_fields(queryset, view) for name in (field[0], f"-{field[0]}")]
            raise ValidationError(
                {self.ordering_param: [f"Unknown ordering {param!r}; use one of: {', '.join(allowed)}."]}
            )
        return fields

    def filter_queryset(self, request, queryset, view):
        """Sort on the column behind the term, nulls last, then on the id ascending.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-w
        """
        terms = self.get_ordering(request, queryset, view) or ()
        if isinstance(terms, str):
            terms = (terms,)
        expressions = []
        for term in terms:
            column = F(SORT_COLUMNS[term.lstrip("-")])
            expressions.append(column.desc(nulls_last=True) if term.startswith("-") else column.asc(nulls_last=True))
        return queryset.order_by(*expressions, "id")
