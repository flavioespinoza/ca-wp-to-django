"""Acceptance tests for a real rename: a slug changes in WordPress, the import runs, and the old address is asked for.

They prove three parts together: the import records the old address, the
redirect finds it (issue #183), and the renamed page answers (issue #177).
Each rename is made in a scratch copy of the source, so the shipped `wp`
database is only read (decision 220.17).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
"""

import re
from urllib.parse import quote

from test_i26_module_200 import request
from test_i36_module_220 import change, flush, imported, scratch, sql

BRAND_ID = 7
QUERY = "?utm_source=newsletter&to=%2F%2Fevil.example"


def stored(words):
    """Return `words` as WordPress stores a slug: every non-Latin letter percent-encoded in lower case hex.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return quote(words, safe="-").lower()


def rename(post_id, slug):
    """Give one post of the scratch source a new slug, as an editor does in WordPress.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    change(f"UPDATE wp_posts SET post_name = '{slug}' WHERE ID = {post_id};")


def first_review():
    """Return the id and the slug of one published review of the shipped source.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#acceptance-criteria
    """
    rows = sql(
        "SELECT ID, post_name FROM wp_posts WHERE post_type = 'review' AND post_status = 'publish' ORDER BY ID LIMIT 1;"
    )
    return int(rows[0][0]), rows[0][1]


def assert_page(path):
    """Assert the address itself answers `200`, with no redirect.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    reply = request("GET", path)
    assert reply.status == 200, f"{path} answered {reply.status}, location {reply.headers.get('location')!r}"


def assert_moved(prefix, old, new):
    """Assert every form of the old address answers one `301` to the new one, and that the new one answers `200`.

    The forms: lower and upper case hex, with and without a query string.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    upper_case_hex = re.sub("%[0-9a-f]{2}", lambda byte: byte[0].upper(), old)
    for asked in dict.fromkeys((old, upper_case_hex)):
        for query in ("", QUERY):
            reply = request("GET", f"/{prefix}/{asked}/{query}")
            assert reply.status == 301, f"/{prefix}/{asked}/{query} answered {reply.status}"
            assert reply.headers["location"] == f"/{prefix}/{new}/{query}", reply.headers["location"]
    assert_page(f"/{prefix}/{new}/")
    assert_page(f"/{prefix}/{new}/{QUERY}")


def test_i183_a_renamed_non_latin_slug_redirects_after_a_real_import():
    """A brand and a review renamed from one non-Latin slug to another: the old address is `301`, the new one `200`.

    Planted faults: the redirect is looked up in upper case hex only; the page looks its slug up decoded.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    review_id, _ = first_review()
    brand_old, brand_new = stored("日本の保険"), stored("東京の保険-2")
    review_old, review_new = stored("отличный-сервис"), stored("хороший-сервис")
    flush()
    with scratch() as source:
        rename(BRAND_ID, brand_old)
        rename(review_id, review_old)
        imported(database=source)
        assert_page(f"/brand/{brand_old}/")
        assert_page(f"/review/{review_old}/")
        rename(BRAND_ID, brand_new)
        rename(review_id, review_new)
        imported(database=source)
    assert_moved("brand", brand_old, brand_new)
    assert_moved("review", review_old, review_new)


def test_i183_a_latin_slug_renamed_to_a_non_latin_one_and_back():
    """A Latin slug becomes a non-Latin one, then the Latin one again: each old address redirects to the page.

    Planted fault: the import updates the slug and records no redirect.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    review_id, review_latin = first_review()
    posts = (
        ("brand", BRAND_ID, "acme-insurance", stored("日本の保険")),
        ("review", review_id, review_latin, stored("отличный-сервис")),
    )
    flush()
    with scratch() as source:
        imported(database=source)
        for prefix, _, latin, _ in posts:
            assert_page(f"/{prefix}/{latin}/")
        for _, post_id, _, non_latin in posts:
            rename(post_id, non_latin)
        imported(database=source)
        for prefix, _, latin, non_latin in posts:
            assert_moved(prefix, latin, non_latin)
        for _, post_id, latin, _ in posts:
            rename(post_id, latin)
        imported(database=source)
    for prefix, _, latin, non_latin in posts:
        assert_moved(prefix, non_latin, latin)
