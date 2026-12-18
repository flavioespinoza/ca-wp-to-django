"""Acceptance tests for module 410, the server-rendered pages (issue #30).

Each test checks one criterion, I30-AC1 to I30-AC26, from outside: it empties
the catalog with `manage.py flush`, plants its rows with
`manage.py loaddata --format=json -` inside the `web` container, fetches `/`,
`/brand/<slug>/`, or `/review/<slug>/` over HTTP, and parses the HTML with the
standard library's `HTMLParser`. Nothing here imports a template or a view
(build rule A).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
"""

import http.client
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
REPO_ROOT = Path(__file__).resolve().parents[3]
STAMP = "2026-01-01T00:00:00Z"

# The theme's class names from module spec 400's Class Map, and the app layer's names these pages use (issue #111).
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-class-map
CLASS_MAP_ALLOWED = {
    "container",
    "site-header",
    "site-title",
    "site-nav",
    "hero",
    "section",
    "section-header",
    "grid",
    "card",
    "meta",
    "excerpt",
    "stars",
    "star-full",
    "star-empty",
    "rating-value",
    "badge",
    "brand-hero",
    "brand-meta",
    "brand-body",
    "content",
    "reviews-section",
    "review-item",
    "review-head",
    "review-byline",
    "review-body",
    "review-hero",
    "brand-link",
    "site-footer",
    "page-body",
    "pagination",
    "page-numbers",
    "current",
    "section--surface",
    "brand-hero__count",
    "review-hero__byline",
    "env-watermark",
    "env-watermark__label",
    "env-watermark__label--on-hero",
    # The watermark's top band and its content, from module spec 400's app layer (issue #116).
    # See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-app-layer
    # See: https://github.com/flavioespinoza/ca-wp-to-django/issues/116
    "env-watermark__band",
    "env-watermark__content",
}


@dataclass
class Reply:
    """One HTTP response: status, lower-cased headers, raw body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """

    status: int
    headers: dict
    body: bytes

    @property
    def text(self):
        """Decode the response body as UTF-8.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
        """
        return self.body.decode("utf-8", errors="replace")


@dataclass
class Node:
    """Minimal HTML element node built by `HTMLParser`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
    """

    tag: str
    attrs: dict
    children: list = field(default_factory=list)
    texts: list = field(default_factory=list)

    @property
    def classes(self):
        """Return the set of CSS class names on this element.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        raw = self.attrs.get("class") or ""
        return set(raw.split())

    def text_content(self):
        """Return all descendant text joined together.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        parts = list(self.texts)
        for child in self.children:
            parts.append(child.text_content())
        return "".join(parts)

    def find_all(self, *, tag=None, cls=None):
        """Return all descendant nodes (and self) matching `tag` and/or `cls`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        out = []
        if (tag is None or self.tag == tag) and (cls is None or cls in self.classes):
            out.append(self)
        for child in self.children:
            out.extend(child.find_all(tag=tag, cls=cls))
        return out


class TreeBuilder(HTMLParser):
    """Build a `Node` tree from HTML using Python's standard library parser.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
    """

    VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        """Initialize the HTML tree builder.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        super().__init__(convert_charrefs=True)
        self.root = Node("document", {})
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        """Push a new element onto the open stack (unless void).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        node = Node(tag.lower(), attr_map)
        self.stack[-1].children.append(node)
        if tag.lower() not in self.VOID_TAGS:
            self.stack.append(node)

    def handle_endtag(self, tag):
        """Pop back to the matching open element.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        target = tag.lower()
        for idx in range(len(self.stack) - 1, 0, -1):
            if self.stack[idx].tag == target:
                del self.stack[idx:]
                break

    def handle_data(self, data):
        """Attach character data to the current open element.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        self.stack[-1].texts.append(data)


def parse_html(text):
    """Parse an HTML string into a root `Node`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
    """
    builder = TreeBuilder()
    builder.feed(text)
    builder.close()
    return builder.root


def request(method, path, *, timeout=15.0):
    """Send one HTTP request without following redirects.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    parts = urlsplit(BASE_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=timeout)
    try:
        conn.request(method, path)
        resp = conn.getresponse()
        return Reply(resp.status, {k.lower(): v for k, v in resp.getheaders()}, resp.read())
    except (OSError, http.client.HTTPException) as exc:
        pytest.fail(f"no HTTP answer from {BASE_URL}{path}: {exc}")
    finally:
        conn.close()


def manage(*args, stdin=""):
    """Run one `manage.py` command inside the `web` container.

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
    """Flush the catalog and load the fixture rows into `web-db`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    flushed = manage("flush", "--noinput")
    assert flushed.returncode == 0, f"flush failed: {flushed.stderr[-800:]}"
    if rows:
        loaded = manage("loaddata", "--format=json", "-", stdin=json.dumps(rows))
        assert loaded.returncode == 0, f"loaddata failed: {loaded.stderr[-800:]}"


def industry(pk, slug="insurance", name=None):
    """Build one `catalog.industry` fixture row.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    return {
        "model": "catalog.industry",
        "pk": pk,
        "fields": {"wp_term_id": 1000 + pk, "name": name or slug.title(), "slug": slug},
    }


def reviewer(pk, display_name=None):
    """Build one `catalog.reviewer` fixture row.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    return {
        "model": "catalog.reviewer",
        "pk": pk,
        "fields": {"wp_user_id": 2000 + pk, "display_name": display_name or f"Reviewer {pk}"},
    }


def brand(
    pk,
    *,
    industry_pk=1,
    name=None,
    slug=None,
    body_html="<p>Brand body.</p>",
    body_text="Brand body.",
    short_description="Short brand summary.",
    website_url="",
    founded_year=None,
    headquarters="",
    wp_average_rating=None,
    seo_title="",
    seo_description="",
):
    """Build one `catalog.brand` fixture row.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    fields = {
        "wp_post_id": 3000 + pk,
        "name": name or f"Brand {pk:02d}",
        "slug": slug or f"brand-{pk:02d}",
        "industry": industry_pk,
        "body_html": body_html,
        "body_text": body_text,
        "short_description": short_description,
        "website_url": website_url,
        "founded_year": founded_year,
        "headquarters": headquarters,
        "wp_average_rating": wp_average_rating,
        "seo_title": seo_title,
        "seo_description": seo_description,
        "published_at": STAMP,
        "created_at": STAMP,
        "updated_at": STAMP,
    }
    return {"model": "catalog.brand", "pk": pk, "fields": fields}


def review(
    pk,
    *,
    brand_pk=1,
    reviewer_pk=1,
    rating=5,
    title=None,
    slug=None,
    body_html="<p>Review body.</p>",
    body_text="Review body.",
    reviewer_name=None,
    reviewer_location="",
    published_at=STAMP,
):
    """Build one `catalog.review` fixture row.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    fields = {
        "wp_post_id": 4000 + pk,
        "brand": brand_pk,
        "reviewer": reviewer_pk,
        "title": title or f"Review {pk:02d}",
        "slug": slug or f"review-{pk:02d}",
        "body_html": body_html,
        "body_text": body_text,
        "rating": rating,
        "reviewer_name": reviewer_name or f"Reviewer {reviewer_pk}",
        "reviewer_location": reviewer_location,
        "published_at": published_at,
        "created_at": STAMP,
        "updated_at": STAMP,
    }
    return {"model": "catalog.review", "pk": pk, "fields": fields}


def test_i30_ac1_homepage_has_one_h1():
    """I30-AC1: `/` answers 200 with exactly one `h1` holding "Honest reviews of consumer brands".

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant([industry(1), reviewer(1), brand(1), review(1)])
    resp = request("GET", "/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    h1s = doc.find_all(tag="h1")
    assert len(h1s) == 1
    assert h1s[0].text_content().strip() == "Honest reviews of consumer brands"


def test_i30_ac2_featured_brands_sorted_by_computed_average():
    """I30-AC2: Featured Brands sorts by computed average, ignoring stored `wp_average_rating`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(
        [
            industry(1),
            reviewer(1),
            brand(1, name="Low Computed", slug="low-computed", wp_average_rating="4.9"),
            brand(2, name="High Computed", slug="high-computed", wp_average_rating="3.1"),
            review(1, brand_pk=1, rating=3),
            review(2, brand_pk=2, rating=4),
        ]
    )
    resp = request("GET", "/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    sections = [s for s in doc.find_all(cls="section") if "Featured Brands" in s.text_content()]
    assert len(sections) == 1
    titles = [t.text_content().strip() for t in sections[0].find_all(tag="h3")]
    assert titles[0] == "High Computed"


def test_i30_ac3_featured_brands_includes_unrated_last():
    """I30-AC3: Featured Brands includes unrated brands and places them last.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(
        [
            industry(1),
            reviewer(1),
            brand(1, name="Rated Four", slug="rated-four"),
            brand(2, name="Unrated", slug="unrated"),
            brand(3, name="Rated Three", slug="rated-three"),
            review(1, brand_pk=1, rating=4),
            review(2, brand_pk=3, rating=3),
        ]
    )
    resp = request("GET", "/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    sections = [s for s in doc.find_all(cls="section") if "Featured Brands" in s.text_content()]
    assert len(sections) == 1
    titles = [t.text_content().strip() for t in sections[0].find_all(tag="h3")]
    assert len(titles) == 3
    assert titles[-1] == "Unrated"


def test_i30_ac4_featured_brands_capped_at_six():
    """I30-AC4: Given seven brands, Featured Brands holds six cards.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    rows = [industry(1)] + [brand(i) for i in range(1, 8)]
    plant(rows)
    resp = request("GET", "/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    sections = [s for s in doc.find_all(cls="section") if "Featured Brands" in s.text_content()]
    assert len(sections) == 1
    assert len(sections[0].find_all(cls="card")) == 6


def test_i30_ac5_recent_reviews_six_newest_with_links():
    """I30-AC5: Given seven reviews loaded newest to oldest, Recent Reviews holds six newest with links.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    rows = [industry(1), reviewer(1), brand(1, slug="acme")]
    for idx, day in enumerate(range(17, 10, -1), start=1):
        rows.append(
            review(
                idx,
                brand_pk=1,
                title=f"Day {day}",
                slug=f"day-{day}",
                published_at=f"2026-01-{day:02d}T00:00:00Z",
            )
        )
    plant(rows)
    resp = request("GET", "/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    sections = [s for s in doc.find_all(cls="section") if "Recent Reviews" in s.text_content()]
    assert len(sections) == 1
    cards = sections[0].find_all(cls="card")
    assert len(cards) == 6
    titles = [c.find_all(tag="h3")[0].text_content().strip() for c in cards]
    assert titles == ["Day 17", "Day 16", "Day 15", "Day 14", "Day 13", "Day 12"]
    for card, day in zip(cards, range(17, 11, -1), strict=True):
        hrefs = [a.attrs.get("href", "") for a in card.find_all(tag="a")]
        assert f"/review/day-{day}/" in hrefs
        assert "/brand/acme/" in hrefs


def test_i30_ac6_recent_review_excerpt_24_words_plain():
    """I30-AC6: Recent Reviews card excerpt holds the first 24 plain-text words and no `<`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    words = [f"word{i}" for i in range(1, 31)]
    plain = " ".join(words)
    html = "<p><strong>" + "</strong> <strong>".join(words) + "</strong></p>"
    plant([industry(1), reviewer(1), brand(1), review(1, body_html=html, body_text=plain)])
    resp = request("GET", "/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    sections = [s for s in doc.find_all(cls="section") if "Recent Reviews" in s.text_content()]
    assert len(sections) == 1
    excerpt = sections[0].find_all(cls="excerpt")[0].text_content().strip()
    assert "<" not in excerpt
    assert excerpt == " ".join(words[:24]) + "\u2026"


def test_i30_ac7_brand_page_url_and_h1():
    """I30-AC7: `/brand/acme-insurance/` answers 200 with `h1` "Acme Insurance Co.".

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant([industry(1), brand(1, name="Acme Insurance Co.", slug="acme-insurance")])
    resp = request("GET", "/brand/acme-insurance/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    h1s = doc.find_all(tag="h1")
    assert len(h1s) == 1
    assert h1s[0].text_content().strip() == "Acme Insurance Co."


def test_i30_ac8_brand_page_computed_rating_and_count():
    """I30-AC8: Brand page shows computed average `3.9` and `(12 reviews)`, ignoring `wp_average_rating`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    ratings = [4] * 11 + [3]
    rows = [industry(1), reviewer(1), brand(1, slug="acme", wp_average_rating="4.2")]
    rows += [review(i, brand_pk=1, rating=r) for i, r in enumerate(ratings, start=1)]
    plant(rows)
    resp = request("GET", "/brand/acme/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    stars = doc.find_all(cls="stars")[0]
    assert stars.attrs.get("aria-label") == "Rating: 3.9 out of 5"
    assert doc.find_all(cls="rating-value")[0].text_content().strip() == "3.9"
    assert "(12 reviews)" in doc.find_all(cls="brand-hero")[0].text_content()


def test_i30_ac9_brand_page_stars_floor_not_round():
    """I30-AC9: Average `4.8` renders four full stars and one empty star, not five full stars.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    rows = [industry(1), reviewer(1), brand(1, slug="acme")]
    rows += [review(i, brand_pk=1, rating=r) for i, r in enumerate([5, 5, 5, 4], start=1)]
    plant(rows)
    resp = request("GET", "/brand/acme/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    stars = doc.find_all(cls="stars")[0]
    assert doc.find_all(cls="rating-value")[0].text_content().strip() == "4.8"
    assert len(stars.find_all(cls="star-full")) == 4
    assert len(stars.find_all(cls="star-empty")) == 1


def test_i30_ac10_unrated_brand_page():
    """I30-AC10: Unrated brand shows five empty stars, "Not yet rated", `(0 reviews)`, and "No reviews yet.".

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant([industry(1), brand(1, slug="acme")])
    resp = request("GET", "/brand/acme/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    stars = doc.find_all(cls="stars")[0]
    assert len(stars.find_all(cls="star-full")) == 0
    assert len(stars.find_all(cls="star-empty")) == 5
    assert "Not yet rated" in stars.text_content()
    assert "(0 reviews)" in doc.find_all(cls="brand-hero")[0].text_content()
    assert "No reviews yet." in doc.find_all(cls="reviews-section")[0].text_content()


def test_i30_ac11_brand_page_pagination_20_per_page():
    """I30-AC11: Brand with 25 reviews shows `(25 reviews)`, 20 review items, and a pagination block.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    rows = [industry(1), reviewer(1), brand(1, slug="acme")]
    rows += [review(i, brand_pk=1) for i in range(1, 26)]
    plant(rows)
    resp = request("GET", "/brand/acme/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    assert "(25 reviews)" in doc.find_all(cls="brand-hero")[0].text_content()
    assert len(doc.find_all(cls="review-item")) == 20
    assert len(doc.find_all(cls="pagination")) == 1
    # Issue #129: the theme styles its page buttons by class, and a screen reader is told which page it is on.
    pagination = doc.find_all(cls="pagination")[0]
    current = [n for n in pagination.find_all(cls="page-numbers") if n.attrs.get("aria-current") == "page"]
    others = [n for n in pagination.find_all(tag="a") if n.attrs.get("aria-current") is None]
    assert [n.text_content().strip() for n in current] == ["1"], "page 1 is not the one page marked aria-current"
    assert [n.text_content().strip() for n in others] == ["2"], "page 2 is not the one other page link"
    assert all("page-numbers" in n.classes for n in others), "a page link has lost the class page-numbers"


def test_i30_ac12_brand_page_past_end_404():
    """I30-AC12: Requesting `?page=3` on a brand with 25 reviews answers 404.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    rows = [industry(1), reviewer(1), brand(1, slug="acme")]
    rows += [review(i, brand_pk=1) for i in range(1, 26)]
    plant(rows)
    assert request("GET", "/brand/acme/?page=2").status == 200
    resp = request("GET", "/brand/acme/?page=3")
    assert resp.status == 404


def test_i30_ac13_brand_page_reviews_newest_first():
    """I30-AC13: Brand reviews loaded oldest to newest appear newest first.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(
        [
            industry(1),
            reviewer(1),
            brand(1, slug="acme"),
            review(1, brand_pk=1, title="Oldest", published_at="2026-01-01T00:00:00Z"),
            review(2, brand_pk=1, title="Middle", published_at="2026-01-02T00:00:00Z"),
            review(3, brand_pk=1, title="Newest", published_at="2026-01-03T00:00:00Z"),
        ]
    )
    resp = request("GET", "/brand/acme/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    titles = [t.text_content().strip() for item in doc.find_all(cls="review-item") for t in item.find_all(tag="h3")]
    assert titles == ["Newest", "Middle", "Oldest"]


def test_i30_ac14_brand_body_sanitized():
    """I30-AC14: Brand body keeps `<p>Good</p>` and strips `<script>alert(1)</script>`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant([industry(1), brand(1, slug="acme", body_html="<p>Good</p><script>alert(1)</script>", body_text="Good")])
    resp = request("GET", "/brand/acme/")
    assert resp.status == 200
    assert "alert(1)" not in resp.text
    doc = parse_html(resp.text)
    assert len(doc.find_all(tag="script")) == 0
    body = doc.find_all(cls="content")[0]
    assert any(p.text_content().strip() == "Good" for p in body.find_all(tag="p"))


def test_i30_ac15_review_body_on_brand_page_sanitized():
    """I30-AC15: Review body on brand page keeps `<p>Good</p>` and strips `<script>alert(1)</script>`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(
        [
            industry(1),
            reviewer(1),
            brand(1, slug="acme"),
            review(1, brand_pk=1, body_html="<p>Good</p><script>alert(1)</script>", body_text="Good"),
        ]
    )
    resp = request("GET", "/brand/acme/")
    assert resp.status == 200
    assert "alert(1)" not in resp.text
    doc = parse_html(resp.text)
    assert len(doc.find_all(tag="script")) == 0
    item_body = doc.find_all(cls="review-body")[0]
    assert any(p.text_content().strip() == "Good" for p in item_body.find_all(tag="p"))


def test_i30_ac16_review_body_on_review_page_sanitized():
    """I30-AC16: Review body on review page keeps `<p>Good</p>` and strips `<script>alert(1)</script>`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(
        [
            industry(1),
            reviewer(1),
            brand(1, slug="acme"),
            review(1, brand_pk=1, slug="rev-1", body_html="<p>Good</p><script>alert(1)</script>", body_text="Good"),
        ]
    )
    resp = request("GET", "/review/rev-1/")
    assert resp.status == 200
    assert "alert(1)" not in resp.text
    doc = parse_html(resp.text)
    assert len(doc.find_all(tag="script")) == 0
    body = doc.find_all(cls="content")[0]
    assert any(p.text_content().strip() == "Good" for p in body.find_all(tag="p"))


def test_i30_ac17_hostile_attributes_and_javascript_href_stripped():
    """I30-AC17: `onclick` and `javascript:` hrefs are stripped while `https://example.com/` is kept.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    hostile = '<p onclick="x()">Hi <a href="javascript:x()">one</a> <a href="https://example.com/">two</a></p>'
    plant([industry(1), reviewer(1), brand(1), review(1, slug="rev-1", body_html=hostile, body_text="Hi one two")])
    resp = request("GET", "/review/rev-1/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    all_nodes = doc.find_all()
    assert not any("onclick" in n.attrs for n in all_nodes)
    hrefs = [a.attrs.get("href", "") for a in doc.find_all(tag="a")]
    assert not any(h.lower().startswith("javascript:") for h in hrefs)
    assert "https://example.com/" in hrefs


def test_i30_ac18_title_escaped_once():
    """I30-AC18: Review title `Tom & "Jerry" <b>` is escaped once in `h1` with no `&amp;amp;` and no `<b>`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant([industry(1), reviewer(1), brand(1), review(1, slug="rev-1", title='Tom & "Jerry" <b>')])
    resp = request("GET", "/review/rev-1/")
    assert resp.status == 200
    assert "&amp;amp;" not in resp.text
    assert re.search(r"<h1[^>]*>\s*Tom &amp; &quot;Jerry&quot; &lt;b&gt;\s*</h1>", resp.text)
    doc = parse_html(resp.text)
    assert len(doc.find_all(tag="b")) == 0


def test_i30_ac19_website_link_scheme_and_rel():
    """I30-AC19: `javascript:` website is omitted; `https://acme.example.com/about` renders host text and `noopener`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(
        [
            industry(1),
            brand(1, slug="bad-site", website_url="javascript:alert(1)"),
            brand(2, slug="good-site", website_url="https://acme.example.com/about"),
        ]
    )
    bad_resp = request("GET", "/brand/bad-site/")
    assert bad_resp.status == 200
    bad_doc = parse_html(bad_resp.text)
    assert not any(a.attrs.get("href", "").startswith("javascript:") for a in bad_doc.find_all(tag="a"))

    good_resp = request("GET", "/brand/good-site/")
    assert good_resp.status == 200
    good_doc = parse_html(good_resp.text)
    links = [a for a in good_doc.find_all(tag="a") if a.attrs.get("href") == "https://acme.example.com/about"]
    assert len(links) == 1
    assert links[0].text_content().strip() == "acme.example.com"
    assert "noopener" in (links[0].attrs.get("rel") or "").split()


def test_i30_ac20_review_page_51_char_slug():
    """I30-AC20: `/review/<51-char-slug>/` answers 200 with review `h1` and link back to brand page.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    long_slug = "a" * 51
    plant([industry(1), reviewer(1), brand(1, slug="acme"), review(1, brand_pk=1, title="Long Slug", slug=long_slug)])
    resp = request("GET", f"/review/{long_slug}/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    assert doc.find_all(tag="h1")[0].text_content().strip() == "Long Slug"
    brand_links = [a for box in doc.find_all(cls="brand-link") for a in box.find_all(tag="a")]
    assert len(brand_links) == 1
    assert brand_links[0].attrs.get("href") == "/brand/acme/"


def test_i30_ac21_uppercase_slug_301_lowercase():
    """I30-AC21: `/brand/Acme-Insurance/` answers 301 with `Location` ending in `/brand/acme-insurance/`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant([industry(1), brand(1, slug="acme-insurance")])
    resp = request("GET", "/brand/Acme-Insurance/")
    assert resp.status == 301
    assert resp.headers.get("location", "").endswith("/brand/acme-insurance/")


def test_i30_ac22_missing_brand_404_with_header():
    """I30-AC22: `/brand/no-such-brand/` answers 404 with `.site-header` and no `DEBUG = True`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant([])
    resp = request("GET", "/brand/no-such-brand/")
    assert resp.status == 404
    assert "DEBUG = True" not in resp.text
    doc = parse_html(resp.text)
    assert len(doc.find_all(cls="site-header")) == 1


def test_i30_ac23_seo_title_and_meta_description():
    """I30-AC23: Brand `seo_title` and `seo_description` populate `<title>` and `<meta name="description">`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(
        [
            industry(1),
            brand(
                1,
                name="Acme Insurance Co.",
                slug="acme",
                seo_title="Acme Insurance Reviews",
                seo_description="Read 12 reviews.",
            ),
        ]
    )
    resp = request("GET", "/brand/acme/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    assert doc.find_all(tag="title")[0].text_content().strip() == "Acme Insurance Reviews"
    metas = [m for m in doc.find_all(tag="meta") if m.attrs.get("name") == "description"]
    assert len(metas) == 1
    assert metas[0].attrs.get("content") == "Read 12 reviews."


def test_i30_ac24_stylesheet_served_by_whitenoise():
    """I30-AC24: Stylesheet link on `/` fetches 200 `text/css` containing `.site-header`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant([])
    resp = request("GET", "/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    links = [el for el in doc.find_all(tag="link") if "stylesheet" in (el.attrs.get("rel") or "").split()]
    assert len(links) == 1
    href = links[0].attrs.get("href", "")
    assert href
    css_resp = request("GET", href)
    assert css_resp.status == 200
    assert css_resp.headers.get("content-type", "").startswith("text/css")
    assert ".site-header" in css_resp.text


def test_i30_ac25_only_class_map_classes_and_no_style_attr():
    """I30-AC25: All classes on `/`, `/brand/<slug>/`, `/review/<slug>/` belong to the Class Map; no `style` attr.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant([industry(1), reviewer(1), brand(1, slug="acme"), review(1, brand_pk=1, slug="rev-1")])
    for path in ("/", "/brand/acme/", "/review/rev-1/"):
        resp = request("GET", path)
        assert resp.status == 200
        doc = parse_html(resp.text)
        for node in doc.find_all():
            assert "style" not in node.attrs, f"{path} had style attr on <{node.tag}>"
            unknown = node.classes - CLASS_MAP_ALLOWED
            assert not unknown, f"{path} had unknown classes {unknown} on <{node.tag}>"


def test_i30_ac26_byline_without_location_has_no_comma():
    """I30-AC26: Review with "Sarah K." and no location renders "Sarah K." without a trailing comma.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(
        [
            industry(1),
            reviewer(1, display_name="Sarah K."),
            brand(1),
            review(1, slug="rev-1", reviewer_name="Sarah K.", reviewer_location=""),
        ]
    )
    resp = request("GET", "/review/rev-1/")
    assert resp.status == 200
    doc = parse_html(resp.text)
    byline = doc.find_all(cls="review-byline")[0].text_content()
    assert "Sarah K." in byline
    assert "Sarah K.," not in byline
