"""Acceptance tests for module 200, the catalog models and `GET /api/brands/` (issue #26).

Each test checks one criterion, I26-AC1 to I26-AC22, from outside: it empties
the catalog with `manage.py flush` and plants its rows with
`manage.py loaddata --format=json -` inside the `web` container (decision
200.14), then reads the running endpoint over HTTP. Nothing here imports from
`backend/catalog/` or `backend/config/`, so a test cannot pass by reading the
code it is meant to check.

Where an audit probe was usable, the test is a port of it: the same check,
with this spec's URL and field names. Each test's doc comment names its source.

Every test empties the catalog first: never run this suite against a database
whose rows matter (build rule E).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#acceptance-criteria
"""

import http.client
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode, urlsplit

import pytest

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
REPO_ROOT = Path(__file__).resolve().parents[3]
LIST_PATH = "/api/brands/"
STAMP = "2026-01-01T00:00:00Z"
ROW_KEYS = {"name", "slug", "industry", "average_rating", "review_count", "headquarters", "short_description"}


@dataclass
class Reply:
    """One HTTP answer: status, lower-cased headers, raw body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """

    status: int
    headers: dict
    body: bytes

    def json(self):
        """Decode the body as JSON, failing the test when it is not JSON.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
        """
        try:
            return json.loads(self.body)
        except ValueError:
            pytest.fail(f"body is not JSON: {self.body[:200]!r}")


def request(method, path, *, params=None, body=None, headers=None, timeout=15.0):
    """Send one request with no redirect following, and fail the test when nothing answers.

    `params` is a list of pairs, so a parameter can repeat (`industry` twice).
    The standard library is used on purpose, as in module 100's tests.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
    """
    if params:
        path = f"{path}?{urlencode(params)}"
    parts = urlsplit(BASE_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=timeout)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        return Reply(resp.status, {k.lower(): v for k, v in resp.getheaders()}, resp.read())
    except (OSError, http.client.HTTPException) as exc:
        pytest.fail(f"no HTTP answer from {BASE_URL}{path}: {exc}")
    finally:
        conn.close()


def manage(*args, stdin=""):
    """Run one `manage.py` command inside the `web` container and return the finished process.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "web", "python", "manage.py", *args],
        cwd=REPO_ROOT,
        input=stdin,
        capture_output=True,
        text=True,
        timeout=120,
    )


def empty_catalog():
    """Empty the catalog with `manage.py flush`, failing the test when the command fails.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    done = manage("flush", "--noinput")
    assert done.returncode == 0, f"Given failed: flush exited {done.returncode}: {done.stderr[-800:]}"


def try_load(rows):
    """Send rows to `manage.py loaddata --format=json -` on standard input; return the finished process.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    return manage("loaddata", "--format=json", "-", stdin=json.dumps(rows))


def plant(rows):
    """Empty the catalog, then load the rows a Given needs, failing the test when they do not load.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    empty_catalog()
    done = try_load(rows)
    assert done.returncode == 0, f"Given failed: loaddata exited {done.returncode}: {done.stderr[-800:]}"


def industry(pk, slug):
    """Build one `catalog.industry` row, its name taken from its slug.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
    """
    fields = {"wp_term_id": 1000 + pk, "name": slug.title(), "slug": slug}
    return {"model": "catalog.industry", "pk": pk, "fields": fields}


def reviewer(pk):
    """Build one `catalog.reviewer` row.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
    """
    fields = {"wp_user_id": 2000 + pk, "display_name": f"Reviewer {pk}"}
    return {"model": "catalog.reviewer", "pk": pk, "fields": fields}


def brand(pk, industry_pk=1, slug=None, wp_average_rating=None):
    """Build one `catalog.brand` row; its slug defaults to `brand-NN`, so a row's id can be read back from it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
    """
    fields = {
        "wp_post_id": 3000 + pk,
        "name": f"Brand {pk:02d}",
        "slug": slug or f"brand-{pk:02d}",
        "industry": industry_pk,
        "body_html": f"<p>Brand {pk:02d} body.</p>",
        "body_text": f"Brand {pk:02d} body.",
        "short_description": f"Brand {pk:02d} short description.",
        "website_url": "",
        "founded_year": None,
        "headquarters": "",
        "wp_average_rating": wp_average_rating,
        "seo_title": "",
        "seo_description": "",
        "published_at": STAMP,
        "created_at": STAMP,
        "updated_at": STAMP,
    }
    return {"model": "catalog.brand", "pk": pk, "fields": fields}


def review(pk, brand_pk, rating, reviewer_pk=1):
    """Build one `catalog.review` row.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
    """
    fields = {
        "wp_post_id": 5000 + pk,
        "brand": brand_pk,
        "reviewer": reviewer_pk,
        "title": f"Review {pk}",
        "slug": f"review-{pk}",
        "body_html": f"<p>Review {pk} body.</p>",
        "body_text": f"Review {pk} body.",
        "rating": rating,
        "reviewer_name": f"Reviewer {reviewer_pk}",
        "reviewer_location": "",
        "published_at": STAMP,
        "created_at": STAMP,
        "updated_at": STAMP,
    }
    return {"model": "catalog.review", "pk": pk, "fields": fields}


def base_rows():
    """Return the rows most Givens share: one industry, `insurance`, and one reviewer.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#acceptance-criteria
    """
    return [industry(1, "insurance"), reviewer(1)]


def rated(brand_pk, ratings, first_review_pk):
    """Build one review per rating for one brand, with ids counting up from `first_review_pk`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#acceptance-criteria
    """
    return [review(first_review_pk + i, brand_pk, r) for i, r in enumerate(ratings)]


def read_list(*params, status=200):
    """Read `GET /api/brands/` with the given parameter pairs and check its status; return the reply.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    reply = request("GET", LIST_PATH, params=list(params))
    assert reply.status == status, f"status {reply.status}, body {reply.body[:300]!r}"
    return reply


def slugs(reply):
    """Return the slugs of a list reply's rows, in order.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    return [row["slug"] for row in reply.json()["results"]]


def only_row(reply):
    """Return the one row of a list reply, failing the test when there is not exactly one.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    results = reply.json()["results"]
    assert len(results) == 1, f"expected one row, got {len(results)}: {results!r}"
    return results[0]


def thirteen_brands():
    """Plant thirteen brands with no reviews, the Given of I26-AC15 to I26-AC17.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#acceptance-criteria
    """
    plant(base_rows() + [brand(pk) for pk in range(1, 14)])


def three_industries():
    """Plant one brand in each of `insurance`, `telecom`, and `finance`, the Given of I26-AC12 and I26-AC13.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#acceptance-criteria
    """
    rows = [industry(1, "insurance"), industry(2, "telecom"), industry(3, "finance")]
    plant(rows + [brand(1, industry_pk=1), brand(2, industry_pk=2), brand(3, industry_pk=3)])


def test_i26_ac1_empty_catalog_answers_the_paged_envelope():
    """I26-AC1: an empty catalog answers 200 and `{"count": 0, "next": null, "previous": null, "results": []}`.

    Planted fault: no pagination class is set, so the body is a bare list.
    Source: ported from run 5 F40 and run 9 B14 and N01 (the envelope keys, against a bare list).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-t
    """
    empty_catalog()
    reply = read_list()
    assert reply.json() == {"count": 0, "next": None, "previous": None, "results": []}


def test_i26_ac2_average_is_derived_from_the_reviews_not_the_stored_value():
    """I26-AC2: a brand stored at 4.2 whose twelve reviews add up to 47 reads `3.9` with `review_count` 12.

    Planted fault: the row returns the stored `wp_average_rating`.
    Source: ported from run 1 N01 (Acme Insurance: stored 4.2 against 47 over 12 reviews).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-a
    """
    ratings = [4] * 11 + [3]
    assert sum(ratings) == 47 and len(ratings) == 12
    plant(base_rows() + [brand(1, wp_average_rating="4.2")] + rated(1, ratings, 1))
    row = only_row(read_list())
    assert row["average_rating"] == 3.9, row
    assert row["review_count"] == 12, row


def test_i26_ac3_a_row_holds_the_seven_keys_and_no_other():
    """I26-AC3: a row holds the seven keys, no other key but `top_review`, and `industry` is `{name, slug}`.

    Planted fault: the serializer exposes every model field.
    Source: new; the run 4 F52 and run 9 B11 records hold no command text to port.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ab
    """
    plant(base_rows() + [brand(1)] + rated(1, [4], 1))
    row = only_row(read_list())
    keys = set(row)
    assert ROW_KEYS <= keys, f"missing keys: {sorted(ROW_KEYS - keys)}"
    assert keys - ROW_KEYS <= {"top_review"}, f"extra keys: {sorted(keys - ROW_KEYS - {'top_review'})}"
    assert isinstance(row["industry"], dict), row["industry"]
    assert set(row["industry"]) == {"name", "slug"}, row["industry"]


def test_i26_ac4_average_is_a_json_number_not_a_string():
    """I26-AC4: one review rated 4 gives `average_rating` as the JSON number `4.0` in the raw body.

    Planted fault: the average is rendered as a decimal string, the framework's default.
    Source: ported from run 6 F30 (the type of each value in a row, where the average came back as a string).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ac
    """
    plant(base_rows() + [brand(1)] + rated(1, [4], 1))
    reply = read_list()
    assert re.search(rb'"average_rating"\s*:\s*4\.0(?![0-9])', reply.body), reply.body[:300]
    row = only_row(reply)
    assert type(row["average_rating"]) is float, type(row["average_rating"]).__name__
    assert type(row["review_count"]) is int, type(row["review_count"]).__name__


def test_i26_ac5_brand_with_no_reviews_reads_null_and_zero():
    """I26-AC5: a brand with no reviews reads `average_rating` null and `review_count` 0.

    Planted fault: a missing average is replaced with zero.
    Source: ported from run 6 F29 and run 9 B03 (no reviews: average null, count zero).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-x
    """
    plant(base_rows() + [brand(1)])
    row = only_row(read_list())
    assert row["average_rating"] is None, row
    assert row["review_count"] == 0, row


def test_i26_ac6_average_rounds_half_away_from_zero():
    """I26-AC6: reviews rated 3, 3, 3, and 4 (3.25) read `3.3`.

    Planted fault: the average is rounded in Python with `round()`, which gives `3.2`.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-a
    """
    plant(base_rows() + [brand(1)] + rated(1, [3, 3, 3, 4], 1))
    row = only_row(read_list())
    assert row["average_rating"] == 3.3, row


def test_i26_ac7_default_order_is_best_rated_first():
    """I26-AC7: with no `ordering`, a brand rated 4.0 (id 2) comes before one rated 3.0 (id 1).

    Planted fault: the view sets no default ordering.
    Source: ported from run 5 F40 (the list read with no ordering, its order checked).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-t
    """
    plant(base_rows() + [brand(1), brand(2)] + rated(1, [3], 1) + rated(2, [4], 2))
    assert slugs(read_list()) == ["brand-02", "brand-01"]


def test_i26_ac8_unrated_brand_sorts_last_on_best_first():
    """I26-AC8: `ordering=-average_rating` lists 4.0, then 3.0, then the brand with no reviews.

    Planted fault: the sort does not put nulls last, so the unrated brand comes first.
    Source: ported from run 5 F41 and run 7 D24 (an unrated brand under `-average_rating`).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-x
    """
    plant(base_rows() + [brand(1), brand(2), brand(3)] + rated(1, [4], 1) + rated(2, [3], 2))
    assert slugs(read_list(("ordering", "-average_rating"))) == ["brand-01", "brand-02", "brand-03"]


def test_i26_ac9_ordering_by_review_count_is_honored():
    """I26-AC9: `ordering=-review_count` puts the brand with three reviews (id 2) before the one with one (id 1).

    Planted fault: the `ordering` parameter is not wired to the view, so the default order is returned.
    Source: ported from run 5 F40 (an `ordering` value sent and the order checked).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-t
    """
    plant(base_rows() + [brand(1), brand(2)] + rated(1, [5], 1) + rated(2, [3, 3, 3], 2))
    assert slugs(read_list(("ordering", "-review_count"))) == ["brand-02", "brand-01"]


def test_i26_ac10_ties_break_on_id_ascending():
    """I26-AC10: twenty tied brands, loaded from the highest id down, list by id ascending on two reads.

    Planted fault: the id tie-breaker is removed.
    Source: ported from run 9 B10 and run 4 F54a (two identical requests over tied rows).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-w
    """
    ids = list(range(20, 0, -1))
    plant(base_rows() + [brand(pk) for pk in ids] + [review(100 + pk, pk, 4) for pk in ids])
    expected = [f"brand-{pk:02d}" for pk in range(1, 21)]
    params = (("ordering", "-review_count"), ("page_size", "20"))
    first = slugs(read_list(*params))
    second = slugs(read_list(*params))
    assert first == expected, first
    assert second == expected, second


def test_i26_ac11_unknown_ordering_answers_400():
    """I26-AC11: `ordering=name` answers 400 with the key `ordering`.

    Planted fault: the framework's default, which drops an unknown sort field and answers 200.
    Source: ported from run 5 F40 and run 6 F28 (`ordering=name` sent; the stock filter answered 200).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u
    """
    plant(base_rows() + [brand(1)])
    reply = read_list(("ordering", "name"), status=400)
    assert "ordering" in reply.json(), reply.body[:300]


def test_i26_ac12_industry_filter_by_slug():
    """I26-AC12: `industry=insurance` gives `count` 1 and that row's industry slug is `insurance`.

    Planted fault: no filter is wired to the view, so all three come back.
    Source: ported from run 6 F27 (`?industry=insurance` by slug gave one row).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aa
    """
    three_industries()
    reply = read_list(("industry", "insurance"))
    assert reply.json()["count"] == 1, reply.json()
    assert only_row(reply)["industry"]["slug"] == "insurance"


def test_i26_ac13_repeated_industry_matches_any():
    """I26-AC13: `industry=insurance&industry=telecom` gives `count` 2 and no `finance` row.

    Planted fault: only the last repeated value is used.
    Source: ported from run 6 F27 and run 9 N06 (two `industry` values, where the last one won).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aa
    """
    three_industries()
    reply = read_list(("industry", "insurance"), ("industry", "telecom"))
    body = reply.json()
    assert body["count"] == 2, body
    assert all(row["industry"]["slug"] != "finance" for row in body["results"]), body


def test_i26_ac14_unknown_industry_answers_400():
    """I26-AC14: `industry=no-such-industry` answers 400 with the key `industry`.

    Planted fault: an unknown slug answers 200 with no rows.
    Source: ported from run 6 F27 and run 5 F40 (an unknown slug sent; the answer's status checked).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aa
    """
    plant(base_rows() + [brand(1)])
    reply = read_list(("industry", "no-such-industry"), status=400)
    assert "industry" in reply.json(), reply.body[:300]


def test_i26_ac15_default_page_is_twelve_rows():
    """I26-AC15: thirteen brands and no parameters give `count` 13, 12 rows, `previous` null, `next` with `page=2`.

    Planted fault: the page size is set to 20, so all thirteen come back.
    Source: ported from run 6 F26 (the envelope and the first page's `next`).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u
    """
    thirteen_brands()
    body = read_list().json()
    assert body["count"] == 13, body["count"]
    assert len(body["results"]) == 12, len(body["results"])
    assert body["previous"] is None, body["previous"]
    assert body["next"] is not None and "page=2" in body["next"], body["next"]


def test_i26_ac16_missing_page_answers_404_invalid_page():
    """I26-AC16: with thirteen brands, `page=3` answers 404 and `{"detail": "Invalid page."}`.

    Planted fault: limit and offset paging is used, which ignores `page` and answers 200.
    Source: ported from run 6 F26 and run 9 N02 (a page past the end gave 404 and `Invalid page.`).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u
    """
    thirteen_brands()
    reply = read_list(("page", "3"), status=404)
    assert reply.json() == {"detail": "Invalid page."}


def test_i26_ac17_page_size_is_honored():
    """I26-AC17: with thirteen brands, `page_size=5` gives 5 rows and `count` 13.

    Planted fault: `page_size` is not wired, so 12 rows come back.
    Source: ported from run 6 F26 (`page_size` sent; the stock class ignored it).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u
    """
    thirteen_brands()
    body = read_list(("page_size", "5")).json()
    assert len(body["results"]) == 5, len(body["results"])
    assert body["count"] == 13, body["count"]


def test_i26_ac18_bad_page_size_answers_400():
    """I26-AC18: `page_size=abc` answers 400 with the key `page_size`.

    Planted fault: the framework's default, which falls back to the default size and answers 200.
    Source: ported from run 9 N02 (a size that is not a number fell back to the default with 200).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u
    """
    plant(base_rows() + [brand(1)])
    reply = read_list(("page_size", "abc"), status=400)
    assert "page_size" in reply.json(), reply.body[:300]


def test_i26_ac19_a_51_character_slug_loads_whole():
    """I26-AC19: a brand whose slug is 51 characters long reads back with those same 51 characters.

    Planted fault: the slug field keeps the framework's default length of 50, so the brand cannot be loaded.
    Source: ported from run 1 N03 (the real 51-character slug of review 12, used here as a brand slug).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-d
    """
    long_slug = "smooth-auto-claim-after-a-parking-lot-fender-bender"
    assert len(long_slug) == 51
    plant(base_rows() + [brand(1, slug=long_slug)])
    assert only_row(read_list())["slug"] == long_slug


def test_i26_ac20_a_rating_of_9_does_not_load():
    """I26-AC20: after a review rated 9 is tried for a brand with no reviews, its `review_count` is 0.

    Planted fault: the check on `rating` is left out, so the review loads.
    Source: ported from run 7 S09 and D12 (a rating of 9, refused by a check constraint).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    plant(base_rows() + [brand(1)])
    try_load([review(1, 1, 9)])
    row = only_row(read_list())
    assert row["review_count"] == 0, row


def test_i26_ac21_one_reviewer_may_review_a_brand_twice():
    """I26-AC21: two reviews of one brand by one reviewer both load, so `review_count` is 2.

    Planted fault: a uniqueness rule on brand and reviewer together, so the second review cannot be loaded.
    Source: ported from run 1 N06 and run 7 D17 (one author's two reviews of one brand).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-b
    """
    plant(base_rows() + [brand(1)] + rated(1, [5, 2], 1))
    row = only_row(read_list())
    assert row["review_count"] == 2, row


def test_i26_ac22_post_answers_405():
    """I26-AC22: `POST /api/brands/` with a JSON body answers 405.

    Planted fault: the view also allows creating a brand.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    plant(base_rows() + [brand(1)])
    body = json.dumps({"name": "New Brand", "slug": "new-brand"})
    reply = request("POST", LIST_PATH, body=body, headers={"Content-Type": "application/json"})
    assert reply.status == 405, f"status {reply.status}, body {reply.body[:300]!r}"
