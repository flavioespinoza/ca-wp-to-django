"""Acceptance tests for module 410 addition, safe uppercase slug redirects (issue #131).

Checks criterion I131-AC6 from outside: empties the catalog with `manage.py flush`,
plants rows with `manage.py loaddata --format=json -` inside `web`, sends
plain HTTP GET requests without following redirects, and inspects status and
`Location` headers. Nothing here imports a template or a view.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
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
STAMP = "2026-01-01T00:00:00Z"


@dataclass
class Reply:
    """One HTTP response: status and lower-cased headers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """

    status: int
    headers: dict


def request(method, path):
    """Send one HTTP request without following redirects; fail if nothing answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    parts = urlsplit(BASE_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=15.0)
    try:
        conn.request(method, path)
        resp = conn.getresponse()
        resp.read()
        return Reply(resp.status, {k.lower(): v for k, v in resp.getheaders()})
    except (OSError, http.client.HTTPException) as exc:
        pytest.fail(f"no HTTP answer from {BASE_URL}{path}: {exc}")
    finally:
        conn.close()


def run_manage(*args, stdin=None):
    """Run `manage.py` inside the `web` container and return the finished process.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "web", "python", "manage.py", *args],
        cwd=REPO_ROOT,
        input=stdin,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def plant(rows):
    """Empty the catalog and load fixture rows through `manage.py loaddata`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    flushed = run_manage("flush", "--noinput")
    assert flushed.returncode == 0, f"Given failed: flush exited {flushed.returncode}: {flushed.stderr[-400:]}"
    if not rows:
        return
    loaded = run_manage("loaddata", "--format=json", "-", stdin=json.dumps(rows))
    assert loaded.returncode == 0, f"Given failed: loaddata exited {loaded.returncode}: {loaded.stderr[-400:]}"


def seed_brand_and_review():
    """Plant one industry, one reviewer, brand `acme-insurance`, and review `great-service`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    plant(
        [
            {
                "model": "catalog.industry",
                "pk": 1,
                "fields": {"wp_term_id": 1, "name": "Insurance", "slug": "insurance"},
            },
            {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 1, "display_name": "Sarah K."}},
            {
                "model": "catalog.brand",
                "pk": 1,
                "fields": {
                    "wp_post_id": 1,
                    "name": "Acme Insurance Co.",
                    "slug": "acme-insurance",
                    "industry": 1,
                    "body_html": "<p>Brand body</p>",
                    "body_text": "Brand body",
                    "short_description": "Brand body",
                    "published_at": STAMP,
                    "created_at": STAMP,
                    "updated_at": STAMP,
                },
            },
            {
                "model": "catalog.review",
                "pk": 1,
                "fields": {
                    "wp_post_id": 1,
                    "brand": 1,
                    "reviewer": 1,
                    "title": "Great Service",
                    "slug": "great-service",
                    "body_html": "<p>Review body</p>",
                    "body_text": "Review body",
                    "rating": 5,
                    "reviewer_name": "Sarah K.",
                    "published_at": STAMP,
                    "created_at": STAMP,
                    "updated_at": STAMP,
                },
            },
        ]
    )


def test_i131_ac6_uppercase_brand_and_review_redirects_preserve_query_string():
    """I131-AC6: uppercase brand and review slugs answer `301` with lowercase `Location` and intact query string.

    Planted fault: `brand_detail` and `review_detail` redirect without preserving the query string.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    seed_brand_and_review()
    cases = (
        ("/brand/Acme-Insurance/?page=2&sort=newest", "/brand/acme-insurance/?page=2&sort=newest"),
        ("/review/Great-Service/?ref=home", "/review/great-service/?ref=home"),
    )
    for requested, expected_location in cases:
        resp = request("GET", requested)
        assert resp.status == 301, f"{requested} returned {resp.status}"
        location = resp.headers.get("location", "")
        parsed = urlsplit(location)
        assert parsed.scheme == "" and parsed.netloc == "", f"{requested} redirected off-site: {location!r}"
        assert location == expected_location, f"{requested}: got {location!r}, expected {expected_location!r}"


def test_i131_ac6_crafted_uppercase_slug_cannot_redirect_off_site():
    """I131-AC6: crafted uppercase slugs never produce a `Location` with a host, scheme, or leading `//`.

    Planted fault: unescaped slug interpolation in `Location` allows an off-site or scheme-relative redirect.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
    """
    seed_brand_and_review()
    crafted = (
        "/brand//Evil.example/?next=1",
        "/brand/Acme%2F%2Fevil.example/?page=2",
        "/brand/Acme%5C%5Cevil.example/",
        "/brand/HTTPS:%2F%2FEvil.example/",
        "/review//Evil.example/?ref=home",
        "/review/Great%2F%2Fevil.example/?ref=home",
        "/review/Great%5C%5Cevil.example/",
    )
    for path in crafted:
        resp = request("GET", path)
        assert resp.status in (301, 404), f"{path} returned unexpected status {resp.status}"
        if resp.status == 301:
            location = resp.headers.get("location", "")
            parsed = urlsplit(location)
            assert parsed.scheme == "" and parsed.netloc == "", f"{path} leaked host/scheme: {location!r}"
            assert not location.startswith("//"), f"{path} produced scheme-relative redirect: {location!r}"
            assert location.startswith(("/brand/", "/review/")), f"{path} left expected prefix: {location!r}"
