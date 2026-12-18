"""Acceptance tests for issue #181: the text derived from a stored body, and how it is cut.

Three holes. The text inside a `script` or `style` element reached `body_text`,
so it reached the snippet, the homepage excerpt, and the short description
(decision 220.9). A cut text could end in four dots or two ellipses, and a text
without spaces was never cut (decision 210.5).

The stored HTML is never changed: the import test reads `body_html` back and
compares it with the WordPress source. Nothing here imports from
`backend/catalog/`; the helpers are those of module 230's tests.

Every test empties the catalog first: never run this suite against a database
whose rows matter.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
"""

import json
import re
from html import unescape

from test_i125_module_230 import brand_list, flush, get, imported, orm, scratch, sql

ELLIPSIS = "…"
SNIPPET_MAX = 240
STYLE = "<style>.promo-banner{color:#c00}</style>"
SCRIPT = "<script>window.OP_CODE=1;</script>"

# One industry, one reviewer, and `planted(...)`: a brand and its one review, saved through the models.
PLANT = """
industry = Industry.objects.create(name="Insurance", slug="insurance")
reviewer = Reviewer.objects.create(display_name="Jane Doe")


def planted(slug, body, brand_body="<p>Brand body.</p>", age=0):
    brand, _ = Brand.objects.get_or_create(
        slug=slug, defaults={"name": slug, "industry": industry, "body_html": brand_body, "published_at": NOW}
    )
    review = Review.objects.create(
        brand=brand, reviewer=reviewer, title=slug, slug=f"{slug}-review-{age}", body_html=body, rating=5,
        reviewer_name="Jane Doe", published_at=NOW - timedelta(days=age),
    )
    return brand, review


cases = json.loads(CASES)
"""


def with_cases(cases, script):
    """Run `script` through the ORM with `cases` in hand and the `planted` helper defined; return its result.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    flush()
    return orm(f"CASES = {json.dumps(cases)!r}\n" + PLANT + script)


def snippets():
    """Return `{brand slug: top review snippet}` from the list endpoint.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#contract
    """
    return {row["slug"]: row["top_review"]["snippet"] for row in brand_list()[1]["results"]}


def home_excerpts():
    """Return the text of every excerpt on the homepage, as a visitor reads it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#the-homepage
    """
    status, body = get("/")
    assert status == 200, status
    return [unescape(text) for text in re.findall(r'<p class="excerpt">(.*?)</p>', body.decode(), re.S)]


def numbered(n):
    """Return `n` numbered words, `w1 w2 ...`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
    """
    return " ".join(f"w{i}" for i in range(1, n + 1))


def test_i181_hole5_imported_script_and_style_text_is_in_no_derived_text():
    """Hole 5: an imported body with a `style` and a `script` element gives derived text that holds neither's contents.

    Planted fault: the plain-text parser keeps the contents of `script` and `style`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    flush()
    changes = [
        f"UPDATE wp_posts SET post_content = CONCAT('{STYLE}', post_content) WHERE ID = 7;",
        f"UPDATE wp_posts SET post_content = CONCAT('{SCRIPT}', post_content) WHERE post_type = 'review';",
    ]
    with scratch(*changes) as database:
        imported(database=database)
        source = {
            int(wp_id): digest
            for wp_id, digest in sql(
                "SELECT ID, SHA2(post_content, 256) FROM wp_posts"
                " WHERE post_status = 'publish' AND (ID = 7 OR post_type = 'review');",
                database=database,
            )
        }
    rows = orm(
        """
import hashlib
brand = Brand.objects.get(wp_post_id=7)
out([
    [row.wp_post_id, hashlib.sha256(row.body_html.encode()).hexdigest(), row.body_html, row.body_text]
    for row in [brand, *Review.objects.all()]
])
"""
    )
    assert {row[0]: row[1] for row in rows} == source, "a stored body is not the source's, byte for byte"
    assert all(row[2].startswith((STYLE, SCRIPT)) for row in rows), "the Given failed: a body lost its planted element"
    leaked = [row[0] for row in rows if "promo-banner" in row[3] or "OP_CODE" in row[3]]
    assert not leaked, f"body_text holds code in {len(leaked)} of {len(rows)} rows: {rows[0][3][:80]!r}"

    body = brand_list()[1]
    acme = next(row for row in body["results"] if row["slug"] == "acme-insurance")
    assert acme["short_description"].startswith("Acme Insurance is a long-running"), acme["short_description"]
    assert not [text for text in snippets().values() if "OP_CODE" in text]
    excerpts = home_excerpts()
    assert excerpts and not [text for text in excerpts if "OP_CODE" in text or "promo-banner" in text], excerpts


def test_i181_hole5_every_form_of_the_element_and_nothing_else_is_dropped():
    """Hole 5: each way to write the element is dropped with its contents, and the text around it stays, spaced.

    Encoded tags are text an author wrote, not an element, so they stay.

    Planted fault: the rule knows only a lower-case element with a closing tag, or drops the text after it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    cases = [
        ["<p>Before</p><script>bad()</script><p>after</p>", "Before after"],
        ["Before<style>.bad{}</style>after", "Before after"],
        ['Before <SCRIPT type="text/javascript">bad()</SCRIPT > after', "Before after"],
        ["Before <script>if (a < b && c) { bad('<p>bad</p>') }</script> after", "Before after"],
        ["Before <script>bad()</script><style>bad</style> after", "Before after"],
        ["Before <script/>bad()</script> after", "Before after"],
        ["Before <script>bad() with no end", "Before"],
        ["Before <b>bold</b> </script> after", "Before bold after"],
        ["Before &lt;script&gt;shown&lt;/script&gt; after", "Before <script>shown</script> after"],
        ["<scripture>Before</scripture> after", "Before after"],
    ]
    got = with_cases(
        [html for html, _ in cases],
        'out([planted(f"brand-{i}", html)[1].body_text for i, html in enumerate(cases)])',
    )
    wrong = [(html, want, text) for (html, want), text in zip(cases, got, strict=True) if text != want]
    assert not wrong, f"(html, expected, got): {wrong}"


def test_i181_hole5_code_does_not_make_a_short_review_detailed():
    """Hole 5: 400 characters of script do not count toward the 200 that make a review detailed (decision 210.2).

    Planted fault: the script's characters are counted, so the newer, short review is the top one.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
    """
    newer = f"<script>{'x' * 400}</script><p>Short and newer.</p>"
    older = f"<p>{'older ' * 50}</p>"
    with_cases([newer, older], 'planted("brand", cases[0])\nplanted("brand", cases[1], age=1)\nout(True)')
    assert snippets()["brand"].startswith("older older"), snippets()


def test_i181_hole22_a_cut_text_ends_in_one_ellipsis_whatever_it_was_cut_after():
    """Hole 22: after a cut, the dots, the ellipses, and the spaces between them give way to one `…`.

    Planted fault: only trailing ASCII periods are stripped, once, before `…` is added.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
    """
    endings = [
        ["w22 end. ...", "w22 end…"],
        ["w22 U.S.A. ...", "w22 U.S.A…"],
        ["w22 end. …", "w22 end…"],
        ["w22 w23 wait…", "w22 w23 wait…"],
        ["w22 w23 etc.…", "w22 w23 etc…"],
        ["w22 w23 so….", "w22 w23 so…"],
        ["w22 w23 what?", "w22 w23 what?…"],
    ]
    bodies = [f"{numbered(21)} {ending} and more words" for ending, _ in endings]
    with_cases(bodies, 'out([planted(f"brand-{i}", body)[1].pk for i, body in enumerate(cases)])')
    got = snippets()
    wrong = [
        (ending, got[f"brand-{i}"][-16:])
        for i, (ending, want) in enumerate(endings)
        if got[f"brand-{i}"] != f"{numbered(21)} {want}"
    ]
    assert not wrong, f"(the words cut after, the end of the snippet): {wrong}"


def test_i181_hole22_a_whole_text_keeps_its_own_ending_and_a_short_description_follows_the_rule():
    """Hole 22: a text that is not cut keeps its punctuation; a short description is cut by the same rule.

    The last case is cut by characters, not words: 498 characters, a period, and more, with no space.

    Planted fault: the ending is tidied on a whole text too, or the 500-character cut adds `…` after a period.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#derived-plain-text-and-short-description
    """
    whole = f"{numbered(22)} end. ..."
    brands = [f"{numbered(20)} end. ... and more", "中" * 498 + "." + "中" * 100]
    got = with_cases(
        [whole, *brands],
        """
planted("whole", cases[0])
out([planted(f"cut-{i}", "Short.", brand_body=body)[0].short_description for i, body in enumerate(cases[1:])])
""",
    )
    assert got == [f"{numbered(20)} end{ELLIPSIS}", "中" * 498 + ELLIPSIS], [text[-12:] for text in got]
    assert snippets()["whole"] == whole, snippets()["whole"]


def test_i181_hole31_a_text_without_spaces_is_cut_to_a_length_a_card_can_print():
    """Hole 31: a snippet and a homepage excerpt hold at most 240 characters, `…` included.

    Exactly 240 characters without a space are whole. Twenty-four very long words are cut by the same limit.

    Planted fault: only words are counted, so 600 characters with no space are one word and are all returned.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
    """
    bodies = ["とても良い会社です。" * 60, "中" * SNIPPET_MAX, "中" * (SNIPPET_MAX + 1), " ".join(["w" * 40] * 24)]
    with_cases(bodies, 'out([planted(f"brand-{i}", body)[1].pk for i, body in enumerate(cases)])')
    got = snippets()
    lengths = [len(got[f"brand-{i}"]) for i in range(len(bodies))]
    assert max(lengths) <= SNIPPET_MAX, f"snippet lengths: {lengths}"
    assert got["brand-1"] == bodies[1], "a text that fits was changed"
    for i in (0, 2, 3):
        snippet = got[f"brand-{i}"]
        assert snippet.endswith(ELLIPSIS) and bodies[i].startswith(snippet[:-1].rstrip()), snippet
        assert len(snippet) >= SNIPPET_MAX - 1, f"brand-{i} was cut to {len(snippet)} characters"
    excerpts = home_excerpts()
    assert set(got.values()) <= set(excerpts), f"the homepage cuts differently: {[len(text) for text in excerpts]}"


def test_i181_hole5_a_self_closed_style_inside_a_drawing_hides_no_text():
    """Hole 5: `<style/>` inside an `svg` is complete as it stands, so the text after the drawing is kept.

    This guards the fix: it passed before it too.

    Planted fault: the code of a self-closed `style` runs on past the end of the drawing, to the end of the body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    got = with_cases(["Before <svg><style/></svg> after"], 'out(planted("brand", cases[0])[1].body_text)')
    assert got == "Before after", got
