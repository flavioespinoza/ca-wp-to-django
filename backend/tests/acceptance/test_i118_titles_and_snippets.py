"""Acceptance tests for issue #118 server-side criteria: cut text punctuation and page tab titles.

Checks `I118-AC6` (trailing ASCII periods stripped before `…` when cutting at 24
words, untouched when 24 words or fewer) on both `GET /api/brands/` and `/`, and
`I118-AC7` (`{title} - Brand Reviews Challenge` suffix on all pages except brand
pages with `seo_title`, which use `seo_title` verbatim). Nothing here imports
from `backend/catalog/` or `backend/config/`.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
"""

import http.client
import json
import os
import subprocess
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
REPO_ROOT = Path(__file__).resolve().parents[3]
STAMP = "2026-01-01T00:00:00Z"
TITLE_SUFFIX = " - Brand Reviews Challenge"


@dataclass
class Reply:
    """One HTTP response: status, lower-cased headers, and raw bytes.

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

    def json(self):
        """Decode the response body as JSON, failing the test if invalid.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#contract
        """
        try:
            return json.loads(self.body)
        except ValueError:
            pytest.fail(f"body is not JSON: {self.body[:200]!r}")


@dataclass
class Node:
    """One parsed HTML element with its tag, class set, and child nodes.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
    """

    tag: str
    classes: set = field(default_factory=set)
    children: list = field(default_factory=list)

    def text_content(self):
        """Return concatenated text inside this element and its descendants.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        parts = []
        for child in self.children:
            parts.append(child if isinstance(child, str) else child.text_content())
        return "".join(parts)

    def find_all(self, *, tag=None, cls=None):
        """Return all descendant nodes matching `tag` and/or `cls`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        out = []
        for child in self.children:
            if not isinstance(child, Node):
                continue
            if (tag is None or child.tag == tag) and (cls is None or cls in child.classes):
                out.append(child)
            out.extend(child.find_all(tag=tag, cls=cls))
        return out


class TreeBuilder(HTMLParser):
    """Build a minimal DOM tree using the standard library parser (build rule A).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
    """

    VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "wbr"})

    def __init__(self):
        """Initialize the root node and open-element stack.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        super().__init__(convert_charrefs=True)
        self.root = Node("document")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        """Push a newly opened element onto the stack unless it is a void tag.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        attr_map = dict(attrs)
        classes = set((attr_map.get("class") or "").split())
        node = Node(tag, classes=classes)
        self.stack[-1].children.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        """Pop elements back to the matching start tag.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        for idx in range(len(self.stack) - 1, 0, -1):
            if self.stack[idx].tag == tag:
                del self.stack[idx:]
                break

    def handle_data(self, data):
        """Append text content to the current open element.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
        """
        self.stack[-1].children.append(data)


def parse_html(html_text):
    """Parse an HTML string into a `Node` tree.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
    """
    builder = TreeBuilder()
    builder.feed(html_text)
    builder.close()
    return builder.root


def request(method, path):
    """Send one HTTP request to `BASE_URL` without following redirects.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#rules-for-the-build
    """
    parts = urlsplit(BASE_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=15.0)
    try:
        conn.request(method, path)
        resp = conn.getresponse()
        return Reply(resp.status, {k.lower(): v for k, v in resp.getheaders()}, resp.read())
    except (OSError, http.client.HTTPException) as exc:
        pytest.fail(f"no HTTP answer from {BASE_URL}{path}: {exc}")
    finally:
        conn.close()


def plant(rows):
    """Flush the catalog and load the given Django fixture rows in the `web` container.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    for args, stdin in ((("flush", "--noinput"), ""), (("loaddata", "--format=json", "-"), json.dumps(rows))):
        done = subprocess.run(
            ["docker", "compose", "exec", "-T", "web", "python", "manage.py", *args],
            cwd=REPO_ROOT,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert done.returncode == 0, f"manage.py {' '.join(args)} failed: {done.stderr[-600:]}"


def fixture_rows(*, body_text, seo_title=""):
    """Build one industry, one reviewer, one brand, and one review with `body_text`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
    """
    return [
        {
            "model": "catalog.industry",
            "pk": 1,
            "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"},
        },
        {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Jane Doe"}},
        {
            "model": "catalog.brand",
            "pk": 1,
            "fields": {
                "wp_post_id": 3001,
                "name": "Acme Insurance",
                "slug": "acme-insurance",
                "industry": 1,
                "body_html": "<p>Acme body.</p>",
                "body_text": "Acme body.",
                "short_description": "Acme short description.",
                "seo_title": seo_title,
                "published_at": STAMP,
                "created_at": STAMP,
                "updated_at": STAMP,
            },
        },
        {
            "model": "catalog.review",
            "pk": 1,
            "fields": {
                "wp_post_id": 4001,
                "brand": 1,
                "reviewer": 1,
                "title": "Helpful Support",
                "slug": "helpful-support",
                "body_html": f"<p>{body_text}</p>",
                "body_text": body_text,
                "rating": 5,
                "reviewer_name": "Jane Doe",
                "reviewer_location": "Austin, TX",
                "published_at": STAMP,
                "created_at": STAMP,
                "updated_at": STAMP,
            },
        },
    ]


def page_title(path, expected_status=200):
    """Fetch `path`, assert `expected_status`, and return its trimmed `<title>` text.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    resp = request("GET", path)
    assert resp.status == expected_status, f"{path} returned {resp.status}"
    titles = parse_html(resp.text).find_all(tag="title")
    assert len(titles) == 1, f"{path} had {len(titles)} <title> tags"
    return titles[0].text_content().strip()


def test_i118_ac6_trailing_period_stripped_on_24_word_cut_in_api_and_homepage():
    """I118-AC6: 24th word ending in a period is stripped before `…` in both API and homepage excerpt.

    Planted fault: `cut_words` appends `…` without stripping a trailing full stop.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#acceptance-criteria
    """
    prefix = [f"w{i}" for i in range(1, 23)]
    body = " ".join([*prefix, "Great", "service.", "Extra"])
    plant(fixture_rows(body_text=body))

    api_resp = request("GET", "/api/brands/")
    assert api_resp.status == 200
    snippet = api_resp.json()["results"][0]["top_review"]["snippet"]
    assert snippet.endswith("Great service…"), f"API snippet kept trailing period: {snippet!r}"
    assert not snippet.endswith("service.…"), f"API snippet has four dots: {snippet!r}"

    home_resp = request("GET", "/")
    assert home_resp.status == 200
    excerpts = [el.text_content().strip() for el in parse_html(home_resp.text).find_all(cls="excerpt")]
    assert any(text.endswith("Great service…") and not text.endswith("service.…") for text in excerpts), (
        f"homepage review excerpt did not strip trailing period: {excerpts!r}"
    )


@pytest.mark.parametrize(
    ("word24", "expected_ending"),
    [
        ("wait...", "wait…"),
        ("e.g.", "e.g…"),
    ],
)
def test_i118_ac6_trailing_period_runs_stripped_on_24_word_cut(word24, expected_ending):
    """I118-AC6: any run of trailing ASCII periods on the 24th word is stripped before `…`.

    Planted fault: `cut_words` strips only a single period or none, leaving four or more dots.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
    """
    words = [f"w{i}" for i in range(1, 24)] + [word24, "extra"]
    plant(fixture_rows(body_text=" ".join(words)))
    api_resp = request("GET", "/api/brands/")
    assert api_resp.status == 200
    snippet = api_resp.json()["results"][0]["top_review"]["snippet"]
    assert snippet.endswith(expected_ending), f"expected ending {expected_ending!r}, got {snippet!r}"
    assert ".…" not in snippet, f"unexpected period before ellipsis: {snippet!r}"


def test_i118_ac6_24th_word_of_only_dots_leaves_no_space_before_ellipsis():
    """I118-AC6: when the 24th kept word is only dots, the snippet ends in the word before it and then `…`, with no space.

    Planted fault: `cut_words` strips the dots after the join, so a space is left before `…`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#acceptance-criteria
    """
    words = [f"w{i}" for i in range(1, 24)] + ["...", "extra"]
    plant(fixture_rows(body_text=" ".join(words)))
    api_resp = request("GET", "/api/brands/")
    assert api_resp.status == 200
    snippet = api_resp.json()["results"][0]["top_review"]["snippet"]
    assert snippet.endswith("w23…"), f"expected the snippet to end in 'w23…', got {snippet!r}"
    assert " …" not in snippet, f"a space was left before the ellipsis: {snippet!r}"


def test_i118_ac6_short_text_keeps_trailing_period_intact():
    """I118-AC6: text of 24 words or fewer keeps its trailing punctuation unchanged with no `…`.

    Planted fault: `cut_words` strips trailing periods even when the text is not truncated.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
    """
    body = " ".join([f"w{i}" for i in range(1, 23)] + ["Great", "service."])
    plant(fixture_rows(body_text=body))
    api_resp = request("GET", "/api/brands/")
    assert api_resp.status == 200
    snippet = api_resp.json()["results"][0]["top_review"]["snippet"]
    assert snippet == body, f"24-word text was altered: {snippet!r}"
    assert "…" not in snippet


def test_i118_ac7_all_standard_pages_end_with_site_name_suffix():
    """I118-AC7: `/`, `/brand/`, `/brand/<slug>/` (no `seo_title`), `/review/<slug>/`, and 404 end with site suffix.

    Planted fault: templates omit ` - Brand Reviews Challenge` from `<title>`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(fixture_rows(body_text="Short review body.", seo_title=""))
    for path, status in (
        ("/", 200),
        ("/brand/", 200),
        ("/brand/acme-insurance/", 200),
        ("/review/helpful-support/", 200),
        ("/no-such-page/", 404),
    ):
        title = page_title(path, expected_status=status)
        assert title.endswith(TITLE_SUFFIX), f"{path} title {title!r} does not end with {TITLE_SUFFIX!r}"
        assert len(title) > len(TITLE_SUFFIX), f"{path} title {title!r} has nothing before the suffix"


def test_i118_ac7_brand_seo_title_used_verbatim_without_suffix():
    """I118-AC7: a brand page with `seo_title` uses `seo_title` verbatim without appending the site suffix.

    Planted fault: `brand.html` appends ` - {{ site_name }}` even when `brand.seo_title` is set.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(fixture_rows(body_text="Short review body.", seo_title="Acme Insurance Reviews"))
    title = page_title("/brand/acme-insurance/", expected_status=200)
    assert title == "Acme Insurance Reviews", f"expected verbatim seo_title, got {title!r}"
    assert not title.endswith(TITLE_SUFFIX)
