"""Acceptance tests for issue #172: `ordering` or `page_size` given more than once answers 400.

Rows are planted with the helpers of module 200's own tests, through
`manage.py loaddata` in the `web` container (decision 200.14), and the running
endpoint is read over HTTP.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
"""

import pytest
from test_i26_module_200 import base_rows, brand, plant, rated, read_list, slugs, three_industries


def two_brands():
    """Plant brand 1 with one review rated 5, and brand 2 with two reviews rated 3.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    plant(base_rows() + [brand(1), brand(2)] + rated(1, [5], 1) + rated(2, [3, 3], 2))


@pytest.mark.parametrize(
    "params",
    [
        [("ordering", "bogus"), ("ordering", "review_count")],
        [("ordering", "review_count"), ("ordering", "review_count")],
        [("ordering", ""), ("ordering", "review_count")],
        [("page_size", "999"), ("page_size", "5")],
        [("page_size", "5"), ("page_size", "5")],
    ],
    ids=["ordering-bad-first", "ordering-same-twice", "ordering-empty-first", "size-bad-first", "size-same-twice"],
)
def test_i172_a_repeated_parameter_is_refused_by_name(params):
    """Two copies of `ordering` or of `page_size` answer 400 with that one key, even when every copy is valid.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    two_brands()
    body = read_list(*params, status=400).json()
    assert set(body) == {params[0][0]}, body


def test_i172_everything_else_answers_as_before():
    """One valid value is honored, one bad value is 400, `industry` repeats, and a repeated `page` still answers 200.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    two_brands()
    assert slugs(read_list(("ordering", "review_count"))) == ["brand-01", "brand-02"]
    assert slugs(read_list(("ordering", "-review_count"))) == ["brand-02", "brand-01"]
    assert slugs(read_list(("ordering", ""))) == ["brand-01", "brand-02"]
    assert slugs(read_list(("page_size", "5"))) == ["brand-01", "brand-02"]
    assert len(slugs(read_list(("page_size", "1")))) == 1
    assert set(read_list(("ordering", "bogus"), status=400).json()) == {"ordering"}
    assert set(read_list(("page_size", "999"), status=400).json()) == {"page_size"}
    assert slugs(read_list(("page", "9"), ("page", "1"))) == ["brand-01", "brand-02"]

    three_industries()
    assert read_list(("industry", "insurance"), ("industry", "telecom")).json()["count"] == 2
