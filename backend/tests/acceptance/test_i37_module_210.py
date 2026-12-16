"""Acceptance tests for module 210, the top review in each row of `GET /api/brands/` (issue #37).

Each test checks one criterion, I37-AC1 to I37-AC19, from outside: it empties
the catalog with `manage.py flush`, plants its own rows with
`manage.py loaddata --format=json -` inside the `web` container, and reads the
running endpoint over HTTP. No test leans on the shipped data, where no tie
exists (build rule A). Nothing here imports from `backend/catalog/` or
`backend/config/`.

Where an audit probe was usable, the test is a port of it: the same check,
with this spec's URL and field names. Each test's doc comment names its source.

Every test empties the catalog first: never run this suite against a database
whose rows matter.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#acceptance-criteria
"""

import http.client
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import pytest

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
REPO_ROOT = Path(__file__).resolve().parents[3]
LIST_PATH = "/api/brands/"
STAMP = "2026-01-01T00:00:00Z"
ROW_KEYS = {
    "name",
    "slug",
    "industry",
    "average_rating",
    "review_count",
    "headquarters",
    "short_description",
    "top_review",
}
TOP_KEYS = {"title", "snippet", "rating", "reviewer_name", "published_at", "slug"}
LONG = 250
SHORT = 150


@dataclass
class Reply:
    """One HTTP answer: status, lower-cased headers, raw body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#contract
    """

    status: int
    headers: dict
    body: bytes

    def json(self):
        """Decode the body as JSON, failing the test when it is not JSON.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#contract
        """
        try:
            return json.loads(self.body)
        except ValueError:
            pytest.fail(f"body is not JSON: {self.body[:200]!r}")


def read_list():
    """Read `GET /api/brands/` with no parameters, check for 200, and return the reply.

    The standard library is used on purpose, as in the earlier modules' tests.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#contract
    """
    parts = urlsplit(BASE_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=15.0)
    try:
        conn.request("GET", LIST_PATH)
        resp = conn.getresponse()
        reply = Reply(resp.status, {k.lower(): v for k, v in resp.getheaders()}, resp.read())
    except (OSError, http.client.HTTPException) as exc:
        pytest.fail(f"no HTTP answer from {BASE_URL}{LIST_PATH}: {exc}")
    finally:
        conn.close()
    assert reply.status == 200, f"status {reply.status}, body {reply.body[:300]!r}"
    return reply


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


def plant(rows):
    """Empty the catalog, then load the rows a Given needs, failing the test when either step fails.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    done = manage("flush", "--noinput")
    assert done.returncode == 0, f"Given failed: flush exited {done.returncode}: {done.stderr[-800:]}"
    done = manage("loaddata", "--format=json", "-", stdin=json.dumps(rows))
    assert done.returncode == 0, f"Given failed: loaddata exited {done.returncode}: {done.stderr[-800:]}"


def day(n):
    """Return an ISO 8601 time in UTC on day `n` of January 2026; a higher `n` is newer.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#acceptance-criteria
    """
    return f"2026-01-{n:02d}T12:00:00Z"


def text(length):
    """Return a plain text of exactly `length` characters, with no space at either end.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#acceptance-criteria
    """
    return "a" * length


def base_rows(brand_pks=(1,)):
    """Return one industry, one reviewer, and one brand per id in `brand_pks`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#acceptance-criteria
    """
    rows = [
        {
            "model": "catalog.industry",
            "pk": 1,
            "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"},
        },
        {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Reviewer 1"}},
    ]
    for pk in brand_pks:
        fields = {
            "wp_post_id": 3000 + pk,
            "name": f"Brand {pk:02d}",
            "slug": f"brand-{pk:02d}",
            "industry": 1,
            "body_html": f"<p>Brand {pk:02d} body.</p>",
            "body_text": f"Brand {pk:02d} body.",
            "short_description": f"Brand {pk:02d} short description.",
            "published_at": STAMP,
            "created_at": STAMP,
            "updated_at": STAMP,
        }
        rows.append({"model": "catalog.brand", "pk": pk, "fields": fields})
    return rows


def review(
    pk,
    *,
    brand_pk=1,
    rating=4,
    body_text=None,
    body_html=None,
    published_at=None,
    title="Same title",
    reviewer_name="Same R.",
):
    """Build one `catalog.review` row; by default long, rated 4, on day `pk`, alike in title and name.

    The slug is `review-<pk>`, so the picked review can be read back from it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
    """
    body_text = text(LONG) if body_text is None else body_text
    fields = {
        "wp_post_id": 5000 + pk,
        "brand": brand_pk,
        "reviewer": 1,
        "title": title,
        "slug": f"review-{pk}",
        "body_html": f"<p>{body_text}</p>" if body_html is None else body_html,
        "body_text": body_text,
        "rating": rating,
        "reviewer_name": reviewer_name,
        "reviewer_location": "",
        "published_at": published_at or day(pk),
        "created_at": STAMP,
        "updated_at": STAMP,
    }
    return {"model": "catalog.review", "pk": pk, "fields": fields}


def only_row(reply):
    """Return the one row of a list reply, failing the test when there is not exactly one.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#contract
    """
    results = reply.json()["results"]
    assert len(results) == 1, f"expected one row, got {len(results)}: {results!r}"
    return results[0]


def top_review(rows):
    """Plant one brand with the given reviews, read the list, and return the row's `top_review`.

    Fails the test when the row has no `top_review` key.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#contract
    """
    plant(base_rows() + rows)
    row = only_row(read_list())
    assert "top_review" in row, f"the row has no top_review key: {sorted(row)}"
    return row["top_review"]


def picked(rows):
    """Return the slug of the review picked as the top review, failing the test when none is.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
    """
    top = top_review(rows)
    assert isinstance(top, dict) and "slug" in top, f"top_review is {top!r}"
    return top["slug"]


def test_i37_ac1_brand_with_no_reviews_has_a_null_top_review():
    """I37-AC1: a brand with no reviews has the key `top_review`, and its value is null.

    Planted fault: the key is left out when there is no review.
    Source: ported from run 6 F14 (a brand with no reviews read `top_review_snippet: None`).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-y
    """
    assert top_review([]) is None


def test_i37_ac2_top_review_holds_exactly_six_keys():
    """I37-AC2: `top_review` holds exactly its six keys; `rating` is a whole number; `published_at` ends in `Z`.

    Planted fault: the whole review is serialized, body and all.
    Source: ported from run 6 F30 (the keys and the type of each value in a row).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ac
    """
    top = top_review([review(1)])
    assert isinstance(top, dict), f"top_review is {top!r}"
    assert set(top) == TOP_KEYS, f"keys: {sorted(top)}"
    assert type(top["rating"]) is int, type(top["rating"]).__name__
    assert isinstance(top["published_at"], str) and top["published_at"].endswith("Z"), top["published_at"]


def test_i37_ac3_a_row_holds_exactly_eight_keys():
    """I37-AC3: a row holds exactly eight keys, the seven of module 200 and `top_review`.

    Planted fault: the row also carries the review's id.
    Source: new; the run 4 F52 and run 9 B11 records hold no command text to port.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ab
    """
    plant(base_rows() + [review(1)])
    row = only_row(read_list())
    assert set(row) == ROW_KEYS, f"missing {sorted(ROW_KEYS - set(row))}, extra {sorted(set(row) - ROW_KEYS)}"


def test_i37_ac4_newer_beats_higher_rated():
    """I37-AC4: of two long reviews, the older rated 5 and the newer rated 2, the newer is the top review.

    Planted fault: the highest rating is picked first.
    Source: ported from run 4 F56 and run 5 F43 (a rating-first pick against the tie-broken pick).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d2
    """
    assert picked([review(1, rating=5), review(2, rating=2)]) == "review-2"


def test_i37_ac5_detailed_beats_newer_short():
    """I37-AC5: an older long review beats a newer short one.

    Planted fault: the 200-character filter is left out.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d1
    """
    assert picked([review(1, body_text=text(LONG)), review(2, body_text=text(SHORT))]) == "review-1"


def test_i37_ac6_exactly_200_characters_is_detailed():
    """I37-AC6: an older review of exactly 200 characters beats a newer one of 199.

    Planted fault: the filter asks for more than 200 characters.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d1
    """
    assert picked([review(1, body_text=text(200)), review(2, body_text=text(199))]) == "review-1"


def test_i37_ac7_with_no_detailed_review_the_newest_is_picked():
    """I37-AC7: of two short reviews, the newer is the top review, and it is not null.

    Planted fault: with no detailed review the answer is null.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d
    """
    assert picked([review(1, body_text=text(SHORT)), review(2, body_text=text(SHORT))]) == "review-2"


def test_i37_ac8_length_is_counted_on_the_plain_text():
    """I37-AC8: an older long review beats a newer one whose plain text is short but whose HTML is 400 characters.

    Planted fault: the length is counted on `body_html`.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d1
    """
    html = "<p>" + text(SHORT) + "</p>" + "<br>" * 60
    html = html + " " * (400 - len(html))
    assert len(html) == 400
    rows = [review(1, body_text=text(LONG)), review(2, body_text=text(SHORT), body_html=html)]
    assert picked(rows) == "review-1"


def test_i37_ac9_length_is_counted_after_trimming():
    """I37-AC9: an older long review beats a newer one whose plain text is 180 characters followed by 30 spaces.

    Planted fault: the length is counted without trimming.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d1
    """
    padded = text(180) + " " * 30
    assert len(padded) == 210
    assert picked([review(1, body_text=text(LONG)), review(2, body_text=padded)]) == "review-1"


def test_i37_ac10_on_the_same_date_longer_beats_higher_rated():
    """I37-AC10: on the same date, a review of 300 characters rated 2 beats one of 250 rated 5.

    Planted fault: a tie on date is broken by rating before length.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d2
    """
    rows = [
        review(1, body_text=text(250), rating=5, published_at=day(5)),
        review(2, body_text=text(300), rating=2, published_at=day(5)),
    ]
    assert picked(rows) == "review-2"


def test_i37_ac11_on_the_same_date_and_length_higher_rated_wins():
    """I37-AC11: alike in date and length, the review rated 5 (higher id) beats the one rated 3.

    Planted fault: the rating step is left out, so the lower id wins.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d2
    """
    rows = [review(1, rating=3, published_at=day(5)), review(2, rating=5, published_at=day(5))]
    assert picked(rows) == "review-2"


def test_i37_ac12_then_title_a_to_z():
    """I37-AC12: alike in date, length, and rating, "Apple" (higher id) beats "Banana".

    Planted fault: the title step is left out.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d2
    """
    rows = [review(1, title="Banana", published_at=day(5)), review(2, title="Apple", published_at=day(5))]
    assert picked(rows) == "review-2"


def test_i37_ac13_then_reviewer_name_a_to_z():
    """I37-AC13: alike in date, length, rating, and title, the review by "Anna R." (higher id) beats "Mike T.".

    Planted fault: the reviewer name step is left out.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d2
    """
    rows = [
        review(1, reviewer_name="Mike T.", published_at=day(5)),
        review(2, reviewer_name="Anna R.", published_at=day(5)),
    ]
    assert picked(rows) == "review-2"


def test_i37_ac14_then_lowest_id_on_every_read():
    """I37-AC14: two reviews alike in everything the rule reads, loaded higher id first, pick the lower id twice.

    Planted fault: the id step is left out.
    Source: ported from run 9 B17 and run 9 B10 (two identical requests over tied rows).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-w
    """
    plant(base_rows() + [review(2, published_at=day(5)), review(1, published_at=day(5))])
    first = only_row(read_list()).get("top_review")
    second = only_row(read_list()).get("top_review")
    assert isinstance(first, dict) and first.get("slug") == "review-1", first
    assert isinstance(second, dict) and second.get("slug") == "review-1", second


def test_i37_ac15_snippet_is_the_first_24_words_and_an_ellipsis():
    """I37-AC15: a plain text of 30 words gives its first 24 words, joined by single spaces, ending in `…`.

    Planted fault: the whole text is returned.
    Source: ported from run 6 F30 (the snippet's length and content checked against the review).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d4
    """
    words = [f"word{i:02d}" for i in range(1, 31)]
    top = top_review([review(1, body_text=" ".join(words))])
    assert isinstance(top, dict), f"top_review is {top!r}"
    assert top["snippet"] == " ".join(words[:24]) + "…", top["snippet"]


def test_i37_ac16_short_text_gets_no_ellipsis():
    """I37-AC16: a plain text of 10 words gives those 10 words and no `…`.

    Planted fault: the `…` is always added.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d4
    """
    words = [f"word{i:02d}" for i in range(1, 11)]
    top = top_review([review(1, body_text=" ".join(words))])
    assert isinstance(top, dict), f"top_review is {top!r}"
    assert top["snippet"] == " ".join(words), top["snippet"]
    assert "…" not in top["snippet"]


def test_i37_ac17_snippet_holds_no_html():
    """I37-AC17: a review whose `body_html` wraps its words in `p` and `strong` tags gives a snippet with no `<`.

    Planted fault: the snippet is cut from `body_html`.
    Source: ported from run 6 F30 (the snippet began with `<p>`).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ac
    """
    body_text = "Great service and fair prices from start to finish."
    body_html = "<p><strong>Great</strong> service and <strong>fair</strong> prices from start to finish.</p>"
    top = top_review([review(1, body_text=body_text, body_html=body_html)])
    assert isinstance(top, dict), f"top_review is {top!r}"
    assert "<" not in top["snippet"], top["snippet"]


def test_i37_ac18_each_row_gets_one_of_its_own_reviews():
    """I37-AC18: with three brands of two reviews each, each row's top review is one of that brand's own.

    Planted fault: the pick is not tied to the row's brand, so every row gets the same review.
    Source: ported from run 4 F56 (the pick read per brand, one map entry per brand).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-y
    """
    own = {1: {"review-1", "review-2"}, 2: {"review-3", "review-4"}, 3: {"review-5", "review-6"}}
    rows = base_rows((1, 2, 3))
    for brand_pk, slugs in own.items():
        rows += [review(int(slug.split("-")[1]), brand_pk=brand_pk) for slug in sorted(slugs)]
    plant(rows)
    results = read_list().json()["results"]
    assert len(results) == 3, results
    for row in results:
        brand_pk = int(row["slug"].split("-")[1])
        top = row.get("top_review")
        assert isinstance(top, dict), f"{row['slug']}: top_review is {top!r}"
        assert top["slug"] in own[brand_pk], f"{row['slug']} got {top['slug']}"


def test_i37_ac19_the_top_review_leaves_the_numbers_alone():
    """I37-AC19: twelve reviews adding up to 47 read `review_count` 12, `average_rating` 3.9, and a top review.

    Planted fault: the top review is fetched by joining the reviews a second time, which multiplies the count.
    Source: ported from run 9 B01 and B02 (a second to-many join multiplied the count).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-z
    """
    ratings = [4] * 11 + [3]
    assert sum(ratings) == 47 and len(ratings) == 12
    plant(base_rows() + [review(pk, rating=r) for pk, r in enumerate(ratings, start=1)])
    row = only_row(read_list())
    assert row["review_count"] == 12, row
    assert row["average_rating"] == 3.9, row
    assert row.get("top_review") is not None, row
