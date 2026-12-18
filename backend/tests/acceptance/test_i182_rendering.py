"""Acceptance tests for issue #182: what a stored name, SEO text, or body looks like when it is printed.

Five holes. Text WordPress stores entity-encoded (`AT&amp;T`) was escaped a
second time, so a visitor read `AT&amp;T` (decision 410.9). Yoast's variables in
a stored title or description were printed raw (decision 410.11). A body from
the classic editor, which stores blank lines and no `p` tags, ran together as
one paragraph (decision 410.8). A review with no reviewer name had a byline with
no name in it (decision 410.7), and a brand page printed a link for every page
of its reviews (decision 410.6).

Nothing stored changes, and decoding must never make markup: an encoded
`script` tag still prints as text. The rows are planted as module 410's tests
plant theirs; nothing here imports from `backend/catalog/`.

Every test empties the catalog first: never run this suite against a database
whose rows matter.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
"""

import json

import pytest
from test_i30_module_410 import brand, industry, manage, parse_html, plant, request, review, reviewer
from test_i118_titles_and_snippets import parse_html as parse_in_order

SITE = "Brand Reviews Challenge"
PAGES = ("/", "/brand/", "/brand/acme/", "/review/rev-1/")


def page(path):
    """Read one page, check for `200`, and return its raw text and its document, parsed for its attributes.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
    """
    resp = request("GET", path)
    assert resp.status == 200, f"{path} answered {resp.status}"
    return resp.text, parse_html(resp.text)


def texts(text, *, tag=None, cls=None):
    """Return the text of each matching element of a page, in the order a visitor reads it, white space as one space.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
    """
    return [" ".join(node.text_content().split()) for node in parse_in_order(text).find_all(tag=tag, cls=cls)]


def head(path="/brand/acme/"):
    """Return a page's `title` text and its meta description, or None when it has none.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    text, doc = page(path)
    metas = [node.attrs["content"] for node in doc.find_all(tag="meta") if node.attrs.get("name") == "description"]
    return texts(text, tag="title")[0], metas[0] if metas else None


def plant_named(text, **brand_fields):
    """Plant one industry, brand, and review whose every name, title, and place is `text`, as WordPress stored it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    plant(
        [
            industry(1, name=text),
            reviewer(1),
            brand(1, slug="acme", name=text, headquarters=text, **brand_fields),
            review(1, slug="rev-1", title=text, reviewer_name=text, reviewer_location=text),
        ]
    )


def assert_reads(want):
    """Check that every place the pages and the API print a planted text reads `want`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    home, listing, brand_page, review_page = (page(path) for path in PAGES)
    home, brand_page, review_page = home[0], brand_page[0], review_page[0]
    assert texts(brand_page, tag="h1") == [want], "the brand page's h1"
    assert texts(review_page, tag="h1") == [want], "the review page's h1"
    assert texts(brand_page, tag="title") == [f"{want} - {SITE}"]
    assert texts(review_page, tag="title") == [f"{want} - {SITE}"]
    assert texts(home, cls="badge") == texts(brand_page, cls="badge") == [want], "an industry badge"
    assert texts(home, tag="h3") == [want, want], "the homepage cards"
    assert texts(home, cls="meta") == [want, want, f"— {want}, {want}"], "the homepage cards' small lines"
    assert texts(brand_page, tag="h3") == [want], "the review's title on the brand page"
    assert f"HQ: {want}" in texts(brand_page, cls="brand-meta")[0]
    for text in (brand_page, review_page):
        assert texts(text, cls="review-byline")[0].startswith(f"{want}, {want} ·"), texts(text, cls="review-byline")
    assert texts(review_page, cls="brand-link") == [f"← {want}"]
    industries = [node for node in listing[1].find_all(tag="script") if node.attrs.get("id") == "brand-list-industries"]
    assert json.loads(industries[0].text_content()) == [{"slug": "insurance", "name": want}], "the industry filter"

    answer = request("GET", "/api/brands/")
    assert answer.headers["content-type"].startswith("application/json"), answer.headers
    row = json.loads(answer.text)["results"][0]
    got = [row["name"], row["industry"]["name"], row["headquarters"]]
    got += [row["top_review"]["title"], row["top_review"]["reviewer_name"]]
    assert got == [want] * 5, f"the API row: {got}"


def test_i182_hole11_a_name_stored_encoded_is_escaped_once_everywhere_and_stays_as_stored():
    """Hole 11: `AT&amp;T &#8211; &quot;Support&quot;` reads as its author wrote it on every page and in the API.

    The rows are read back after: the stored text is still the encoded one.

    Planted fault: one place prints the stored text without decoding it, or the stored text itself is decoded.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    stored = "AT&amp;T &#8211; &quot;Support&quot;"
    plant_named(stored)
    assert_reads('AT&T – "Support"')
    for path in PAGES:
        assert "&amp;amp;" not in page(path)[0], path
    dumped = manage("dumpdata", "catalog.industry", "catalog.brand", "catalog.review")
    assert dumped.returncode == 0, dumped.stderr[-400:]
    fields = [row["fields"] for row in json.loads(dumped.stdout)]
    assert [row.get("name", row.get("title")) for row in fields] == [stored] * 3, "a stored value changed"


def test_i182_hole11_an_encoded_script_tag_prints_as_text_and_never_as_markup():
    """Hole 11: decoding makes text, not markup: an encoded `script` tag reads as a tag and is never one.

    The text also closes an attribute, for the meta description, and a `script`
    element, for the industries handed over as JSON.

    Planted fault: the decoded text is marked safe, so the tag runs.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    stored = "&quot;&gt;&lt;/script&gt;&lt;script&gt;alert(1)&lt;/script&gt;"
    want = '"></script><script>alert(1)</script>'
    plant_named(stored, seo_description=stored)
    assert_reads(want)
    assert head()[1] == want, "the meta description"
    for path in PAGES:
        text, doc = page(path)
        assert "<script>alert" not in text, f"{path} holds a live script tag"
        allowed = {"brand-list-industries", "/static/"}
        for node in doc.find_all(tag="script"):
            known = node.attrs.get("id") or node.attrs.get("src", "")[:8]
            assert known in allowed, f"{path} holds a script element that is not ours: {node.attrs}"


@pytest.mark.parametrize(
    ("stored", "want"),
    [
        ("How to write &amp;lt;b&amp;gt; &amp; more", "How to write &lt;b&gt; & more"),
        ("R&D &copy x &nothing; &amp; a&lt=2", "R&D &copy x &nothing; & a&lt=2"),
    ],
)
def test_i182_hole11_only_a_complete_reference_is_decoded_and_only_once(stored, want):
    """Hole 11: one pass, and only a reference that HTML knows and that ends in `;`, as WordPress prints it.

    Planted fault: the text is decoded twice, or `&copy` and `&lt` are decoded with no `;` after them.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    plant_named(stored)
    assert_reads(want)


def test_i182_hole30_yoast_variables_are_filled_in_the_title_and_the_description():
    """Hole 30: `%%title%%`, `%%sep%%`, and `%%sitename%%` are filled, the rest dropped, as the old site shows them.

    A title left empty falls back to the brand's name and the site's. A literal text is printed as stored.

    Planted fault: the stored text is printed as it is, or a dropped variable leaves two separators side by side.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    cases = [
        ("%%title%% Reviews %%sep%% %%sitename%%", f"AT&T Reviews - {SITE}"),
        ("%%title%% %%page%% %%sep%% %%sitename%%", f"AT&T - {SITE}"),
        ("%%title%% %%sep%% %%primary_category%% %%sep%% %%sitename%%", f"AT&T - {SITE}"),
        ("%%Title%% &amp; friends %%ct_color%%single%%", "AT&T & friends"),
        ("Save 50% &amp; more -- at AT&amp;T", "Save 50% & more -- at AT&T"),
        ("%%focuskw%%", None),
    ]
    rows = [industry(1), reviewer(1)]
    for pk, (stored, _) in enumerate(cases, start=1):
        rows.append(brand(pk, slug=f"brand-{pk}", name="AT&amp;T", seo_title=stored, seo_description=stored))
    plant(rows)
    got = [head(f"/brand/brand-{pk}/") for pk in range(1, len(cases) + 1)]
    assert got == [(want or f"AT&T - {SITE}", want) for _, want in cases], got


def test_i182_hole30_a_name_put_in_for_a_variable_is_text_not_markup_and_not_a_variable():
    """Hole 30: the name that replaces `%%title%%` is escaped like any text, and is not searched for variables.

    Planted fault: the filled title is marked safe, or variables are replaced one after another.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    name = "</title><script>alert(1)</script> %%sitename%%"
    plant([industry(1), reviewer(1), brand(1, slug="acme", name=name, seo_title="%%title%% Reviews")])
    text, _ = page("/brand/acme/")
    assert "<script>alert" not in text
    assert "&lt;/title&gt;&lt;script&gt;alert(1)&lt;/script&gt; %%sitename%% Reviews</title>" in text


def test_i182_hole32_a_classic_editor_body_gets_its_paragraphs_in_all_three_places():
    """Hole 32: parts between blank lines are paragraphs, a single line break is a break, and a list is left whole.

    Planted fault: the body is printed as stored, so a browser shows it as one paragraph.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    body = (
        "First <strong>part</strong>.\r\nSame part.\r\n\r\nSecond part, a < b.\n\n"
        "<ul>\n<li>one</li>\n<li>two</li>\n</ul>\n\n<script>alert(1)\n\nalert(2)\n\nalert(3)</script>\n\n"
        'Last <a\nhref="https://example.com/" onclick="x()">link</a>.'
    )
    plant(
        [
            industry(1),
            reviewer(1),
            brand(1, slug="acme", body_html=body),
            review(1, slug="rev-1", body_html=body),
        ]
    )
    for path, cls in (("/brand/acme/", "content"), ("/brand/acme/", "review-body"), ("/review/rev-1/", "content")):
        text, doc = page(path)
        assert "alert(" not in text and "onclick" not in text, f"{path} .{cls} printed what the cleaner drops"
        printed = doc.find_all(cls=cls)[0]
        inside = text[text.index(f'class="{cls}"') :]
        paragraphs = ["First part.Same part.", "Second part, a < b.", "Last link."]
        assert texts(inside, tag="p")[:3] == paragraphs and len(printed.find_all(tag="p")) == 3, f"{path} .{cls}"
        assert len(printed.find_all(tag="br")) == 1, f"{path} .{cls}"
        assert [node.text_content() for node in printed.find_all(tag="li")] == ["one", "two"], f"{path} .{cls}"
        assert [node.attrs["href"] for node in printed.find_all(tag="a")] == ["https://example.com/"], f"{path} .{cls}"


def test_i182_hole32_a_body_with_paragraphs_is_printed_as_before():
    """Hole 32: a body that has `p` tags, or that the block editor wrote, gets no paragraph and no break added.

    This guards the fix: it passed before it too.

    Planted fault: every body is split at its blank lines, so a block-editor body gains empty paragraphs.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    cases = [
        ("<p>One\n\nstill one</p>\n\n<p>Two</p>", "<p>One\n\nstill one</p>\n\n<p>Two</p>"),
        ("<!-- wp:list -->\n<ul><li>x</li></ul>\n<!-- /wp:list -->\n\nloose", "<ul><li>x</li></ul>\n\n\nloose"),
    ]
    reviews = [review(pk, slug=f"rev-{pk}", body_html=body) for pk, (body, _) in enumerate(cases, start=1)]
    plant([industry(1), reviewer(1), brand(1, slug="acme"), *reviews])
    for pk, (_, want) in enumerate(cases, start=1):
        text, _ = page(f"/review/rev-{pk}/")
        printed = text.split('<div class="content">', 1)[1].split("</div>", 1)[0]
        assert printed.strip() == want, printed


@pytest.mark.parametrize("stored", ["", "   ", "&nbsp;"])
def test_i182_hole41_a_review_with_no_reviewer_name_says_anonymous_in_every_byline(stored):
    """Hole 41: a name that is missing, or only white space, reads `Anonymous` in all three bylines.

    The stored name stays as it is, so the API still sends it empty or blank.

    Planted fault: the name is printed as stored, so the byline starts with a comma or a dot.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    nameless = review(1, slug="rev-1", reviewer_location="Austin, TX")
    nameless["fields"]["reviewer_name"] = stored
    plant([industry(1), reviewer(1, display_name="Login Name"), brand(1, slug="acme"), nameless])
    assert texts(page("/")[0], cls="meta")[-1] == "— Anonymous, Austin, TX"
    for path in ("/brand/acme/", "/review/rev-1/"):
        text = page(path)[0]
        byline = texts(text, cls="review-byline")[0]
        assert byline.startswith("Anonymous, Austin, TX · "), f"{path}: {byline!r}"
        assert "Login Name" not in text, f"{path} shows the account's name, which the review does not"
    row = json.loads(request("GET", "/api/brands/").text)["results"][0]
    assert row["top_review"]["reviewer_name"].strip() == "", row["top_review"]


def test_i182_hole46_a_brand_page_links_a_few_pages_of_reviews_not_every_one():
    """Hole 46: with 30 pages of reviews a page links the first, the last, and two on each side of its own.

    Each gap is one `…` that is not a link, the current page is marked, and the last page answers.

    Planted fault: the template loops over every page number, so 30 pages are 29 links.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#the-brand-page
    """
    plant([industry(1), reviewer(1), brand(1, slug="acme"), *(review(pk) for pk in range(1, 582))])
    for number, want in (
        (1, "1 2 3 … 30"),
        (4, "1 2 3 4 5 6 … 30"),
        (15, "1 … 13 14 15 16 17 … 30"),
        (30, "1 … 28 29 30"),
    ):
        text, doc = page(f"/brand/acme/?page={number}")
        assert texts(text, cls="pagination") == [want], f"page {number}"
        block = doc.find_all(cls="pagination")[0]
        links = {node.text_content(): node.attrs["href"] for node in block.find_all(tag="a")}
        numbers = [word for word in want.split() if word not in ("…", str(number))]
        assert links == {word: f"?page={word}" for word in numbers}, f"page {number}"
        current = [node.text_content() for node in block.find_all() if node.attrs.get("aria-current") == "page"]
        assert current == [str(number)], f"page {number}"
        assert len(doc.find_all(cls="review-item")) == (1 if number == 30 else 20), f"page {number}"
