"""Acceptance tests for issue #177: non-Latin permalinks, the homepage's order, a NUL in an address, the list's columns.

Rows are planted, pages fetched, tokens made, and the import run with the
helpers of the modules' own tests. The stored slugs are the ones WordPress
writes for these titles: lower case, each non-ASCII byte as `%` and two lower
case hex digits.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
"""

import json
import re
import subprocess
from urllib.parse import quote

import pytest
from test_i26_module_200 import REPO_ROOT, base_rows, brand, industry, plant, rated, read_list, request, review, slugs
from test_i30_module_410 import parse_html
from test_i32_module_330 import patch, tokens
from test_i36_module_220 import flush, imported, scratch

# The words Brand Test, Excellent Service, and Energy in Russian, and the word Japan before a Latin one.
BRAND_WORDS, JAPAN_WORDS = "бренд-тест", "日本-telecom"
REVIEW_WORDS, INDUSTRY_WORDS = "отличный-сервис", "энергетика"


def stored(words):
    """Return the slug WordPress stores for `words`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return quote(words).lower()


def plant_non_latin():
    """Plant two non-Latin brands, one with a non-Latin review, in a non-Latin industry, and one Latin brand.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    energy, opinion = industry(2, stored(INDUSTRY_WORDS)), review(1, 1, 5)
    opinion["fields"]["slug"] = stored(REVIEW_WORDS)
    brands = [brand(1, 2, stored(BRAND_WORDS)), brand(2, 2, stored(JAPAN_WORDS)), brand(3)]
    plant(base_rows() + [energy, *brands, opinion])


def heading(reply):
    """Return the text of a page's `h1`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#every-page
    """
    return parse_html(reply.body.decode()).find_all(tag="h1")[0].text_content()


def test_i177_non_latin_permalinks_answer():
    """Hole 9: brand and review pages answer at WordPress's address, with the hex digits in either case.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    plant_non_latin()
    for kind, words, title in (
        ("brand", BRAND_WORDS, "Brand 01"),
        ("brand", JAPAN_WORDS, "Brand 02"),
        ("review", REVIEW_WORDS, "Review 1"),
    ):
        for slug in (stored(words), quote(words)):
            reply = request("GET", f"/{kind}/{slug}/")
            assert reply.status == 200, f"/{kind}/{slug}/ answered {reply.status}"
            assert heading(reply) == title
    for kind in ("brand", "review"):
        assert request("GET", f"/{kind}/{stored('нет-такого')}/").status == 404


def test_i177_every_card_link_answers():
    """Hole 9: every brand and review link on the homepage and on the pages, and every slug a React card links, is 200.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#the-homepage
    """
    plant_non_latin()
    rows = read_list().json()["results"]
    assert {row["slug"] for row in rows} == {stored(BRAND_WORDS), stored(JAPAN_WORDS), "brand-03"}
    links = {f"/brand/{row['slug']}/" for row in rows}
    links |= {f"/review/{row['top_review']['slug']}/" for row in rows if row["top_review"]}
    for page in ("/", f"/brand/{stored(BRAND_WORDS)}/", f"/review/{stored(REVIEW_WORDS)}/"):
        anchors = parse_html(request("GET", page).body.decode()).find_all(tag="a")
        links |= {a.attrs["href"] for a in anchors if re.match(r"/(brand|review)/.", a.attrs.get("href", ""))}
    assert len(links) == 4, links
    assert {link: request("GET", link).status for link in links} == dict.fromkeys(links, 200)


def test_i177_a_non_latin_capital_redirects_to_the_stored_address():
    """Hole 9: a capital letter outside Latin is a 301 to the address exactly as WordPress stores it, and that is 200.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    plant_non_latin()
    for kind, words in (("brand", BRAND_WORDS), ("review", REVIEW_WORDS)):
        reply = request("GET", f"/{kind}/{quote(words.capitalize())}/?page=1")
        assert reply.status == 301, reply.status
        assert reply.headers["location"] == f"/{kind}/{stored(words)}/?page=1"
        assert request("GET", reply.headers["location"]).status == 200


def test_i177_the_industry_filter_takes_a_non_latin_slug():
    """Hole 9: `industry` matches as the word in an address and as the API's own slug; an unknown word is still 400.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    plant_non_latin()
    expected = [stored(BRAND_WORDS), stored(JAPAN_WORDS)]
    assert slugs(read_list(("industry", INDUSTRY_WORDS))) == expected
    assert slugs(read_list(("industry", stored(INDUSTRY_WORDS)))) == expected
    assert read_list(("industry", INDUSTRY_WORDS), ("industry", "insurance")).json()["count"] == 3
    for unknown in ("нет", "нет\x00", "\x00", INDUSTRY_WORDS.capitalize()):
        assert set(read_list(("industry", unknown), status=400).json()) == {"industry"}


def test_i177_an_editor_can_patch_a_non_latin_brand():
    """Hole 9: `PATCH` answers 200 at the address WordPress serves, hex in either case, with or without the slash.

    The refusals come first, as for any brand: no token is 401, and an unknown or impossible slug is 404.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    plant_non_latin()
    token, _ = tokens("editor")
    address = f"/api/brands/{stored(BRAND_WORDS)}"
    assert patch(f"{address}/").status == 401
    ends = [f"{address}/", address, f"/api/brands/{quote(BRAND_WORDS)}/", f"/api/brands/{quote(stored(BRAND_WORDS))}/"]
    for number, path in enumerate(ends):
        text = f"Edit number {number}."
        reply = patch(path, token=token, payload={"short_description": text})
        assert reply.status == 200, f"{path} answered {reply.status}"
        assert (reply.json()["slug"], reply.json()["short_description"]) == (stored(BRAND_WORDS), text)
    for path in (f"/api/brands/{stored('нет')}/", "/api/brands/%00/", "/api/brands/a%00b"):
        assert patch(path, token=token).status == 404, path


def test_i177_an_imported_non_latin_brand_answers_and_keeps_its_slug():
    """Hole 9: a brand whose WordPress slug is non-Latin imports with that slug, byte for byte, and its page is 200.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    slug = stored(BRAND_WORDS)
    flush()
    with scratch(f"UPDATE wp_posts SET post_name = '{slug}' WHERE post_name = 'acme-insurance';") as source:
        imported(database=source)
    assert slug in slugs(read_list())
    assert request("GET", f"/brand/{slug}/").status == 200


def test_i177_a_django_row_with_a_plain_unicode_slug_still_answers():
    """A brand saved in Django with the letters themselves as its slug answers, as it did before hole 9 was closed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#decisions
    """
    plant([industry(1, INDUSTRY_WORDS), brand(1, slug=JAPAN_WORDS)])
    assert request("GET", f"/brand/{quote(JAPAN_WORDS)}/").status == 200
    assert slugs(read_list(("industry", INDUSTRY_WORDS))) == [JAPAN_WORDS]


def test_i177_the_homepage_orders_near_ties_as_the_api_does():
    """Hole 3: six brands at 4.25 and a seventh at 4.33 all read 4.3; the seventh is first on the homepage too.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    rows = base_rows() + [brand(pk) for pk in range(1, 8)]
    for pk in range(1, 7):
        rows += rated(pk, [5, 4, 4, 4], pk * 10)
    plant(rows + rated(7, [5, 4, 4], 70))
    listed = read_list().json()["results"]
    assert {row["average_rating"] for row in listed} == {4.3}, listed
    grid = parse_html(request("GET", "/").body.decode()).find_all(cls="grid")[0]
    featured = [heading.find_all(tag="a")[0].attrs["href"] for heading in grid.find_all(tag="h3")]
    assert featured == [f"/brand/{row['slug']}/" for row in listed[:6]]


@pytest.mark.parametrize("path", ["/brand/%00/", "/brand/a%00b/", "/review/%00/", "/review/a%00b/"])
def test_i177_a_nul_in_a_page_address_is_404(path):
    """Hole 18: a NUL byte in a page's slug is the site's own 404 page, not a 500.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    reply = request("GET", path)
    assert reply.status == 404, reply.status
    assert b"site-header" in reply.body


def test_i177_the_list_does_not_read_the_brand_bodies():
    """Hole 7: no query of `GET /api/brands/` names a brand's body columns, and there are still only two queries.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    plant(base_rows() + [brand(1), brand(2)] + rated(1, [5], 1))
    probe = """
import json, os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
with CaptureQueriesContext(connection) as seen:
    reply = Client().get("/api/brands/", HTTP_HOST="localhost")
print(json.dumps({"status": reply.status_code, "sql": [query["sql"] for query in seen]}))
"""
    done = subprocess.run(
        ["docker", "compose", "exec", "-T", "web", "python", "-c", probe],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr[-800:]
    seen = json.loads(done.stdout.strip().splitlines()[-1])
    assert (seen["status"], len(seen["sql"])) == (200, 2), seen
    assert '"catalog_brand"."short_description"' in seen["sql"][1], seen["sql"][1]
    read = re.findall(r'"catalog_brand"\."(body_\w+)"', " ".join(seen["sql"]))
    assert read == [], f"the list reads {sorted(set(read))}"
