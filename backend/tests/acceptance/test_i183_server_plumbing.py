"""Acceptance tests for issue #183, the main app's server plumbing (I183-AC1 to I183-AC10).

An old address keeps its query string and never leads off the site, a `500` is
logged without anything the caller sent, the API's `400` and `500` are JSON,
`?format=` is ignored like any other unknown parameter name, and a body nested
too deeply to read is the caller's mistake, a `400`.

The answers with no database come from a throwaway `web` container whose
database address refuses connections, so the stack's own database keeps running.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
"""

import http.client
import json
import secrets
import subprocess
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from test_i26_module_200 import LIST_PATH, base_rows, brand, plant, rated, request
from test_i32_module_330 import WRITE_PATH, assert_unchanged, plant_brand, tokens

REPO_ROOT = Path(__file__).resolve().parents[3]
START_LIMIT_SECONDS = 60


def run(*args, timeout=180):
    """Run one command from the repository root and return the finished process.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    return subprocess.run(args, cwd=REPO_ROOT, capture_output=True, text=True, timeout=timeout)


def redirect_row(pk, old_path, new_path):
    """Build one row of the redirects table, as the import records it (decision 220.15).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    return {
        "model": "redirects.redirect",
        "pk": pk,
        "fields": {"site": 1, "old_path": old_path, "new_path": new_path},
    }


def plant_redirects(*pairs):
    """Plant one brand, `new-name`, with one review, and one redirect for each `(old, new)` pair.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    rows = base_rows() + [brand(1, slug="new-name")] + rated(1, [5], 1)
    plant(rows + [redirect_row(pk, old, new) for pk, (old, new) in enumerate(pairs, 1)])


class DeadDatabaseApp:
    """A throwaway `web` container with no database behind it: its address and its log.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """

    def __init__(self, name, port):
        """Keep the container's name and the host port it is published on.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
        """
        self.name = name
        self.port = port

    def ask(self, method, path, *, body=None, headers=None):
        """Send one request and return status, content type, and body text.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
        """
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15.0)
        try:
            conn.request(method, path, body=body, headers={"Host": "localhost", **(headers or {})})
            resp = conn.getresponse()
            return resp.status, resp.getheader("Content-Type", ""), resp.read().decode()
        finally:
            conn.close()

    def log(self):
        """Return everything the container has written so far.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
        """
        done = run("docker", "logs", self.name)
        return done.stdout + done.stderr


@pytest.fixture(scope="module")
def dead_database_app():
    """Serve the app with a database address that refuses connections; remove the container after.

    The entrypoint is skipped because it migrates first, which needs a database.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    name = f"ca183-t-web-{uuid.uuid4().hex[:8]}"
    command = ["docker", "compose", "run", "-d", "--no-deps", "--name", name, "-p", "127.0.0.1::8000"]
    command += ["-e", "WEB_DB_HOST=127.0.0.1", "--entrypoint", "gunicorn", "web"]
    command += ["config.wsgi:application", "--bind", "0.0.0.0:8000", "--no-control-socket"]
    started = run(*command)
    try:
        assert started.returncode == 0, f"the container did not start: {started.stderr[-800:]}"
        published = run("docker", "port", name, "8000/tcp").stdout.split()
        assert published, "the container publishes no port"
        app = DeadDatabaseApp(name, int(published[0].rsplit(":", 1)[1]))
        deadline = time.monotonic() + START_LIMIT_SECONDS
        while True:
            try:
                assert app.ask("GET", "/healthz/")[0] == 503, "Given failed: the database answers"
                break
            except (OSError, http.client.HTTPException):
                assert time.monotonic() < deadline, f"no answer: {app.log()[-800:]}"
                time.sleep(0.5)
        yield app
    finally:
        run("docker", "rm", "-f", name)


def test_i183_ac1_an_old_address_with_a_query_string_redirects_and_keeps_it():
    """I183-AC1: the old address of a brand or a review answers `301` to the new one, with any query string kept.

    Planted fault: the redirect is looked up by the whole address, query string included, so it is not found.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    plant_redirects(("/brand/old-name/", "/brand/new-name/"), ("/review/old-review/", "/review/review-1/"))
    for old, new in (("/brand/old-name/", "/brand/new-name/"), ("/review/old-review/", "/review/review-1/")):
        for query in ("", "?utm_source=newsletter", "?page=1", "?a=1&a=2&to=%2F%2Fevil.example%2F&c=%C3%A9"):
            reply = request("GET", old + query)
            assert reply.status == 301, f"{old + query} answered {reply.status}"
            assert reply.headers["location"] == new + query, reply.headers["location"]
    assert request("GET", "/brand/new-name/?utm_source=newsletter").status == 200
    assert request("GET", "/brand/never-was/?utm_source=newsletter").status == 404


def test_i183_ac2_the_framework_s_own_redirect_rules_still_hold():
    """I183-AC2: a redirect recorded with a query string wins and is sent as stored, and an empty target is `410`.

    Planted fault: the query string is dropped before the lookup, or added to a target that was recorded for it.
    This holds on `main` too, apart from the `410` with a query string: it guards what the fix must not change.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    plant_redirects(
        ("/brand/old-name/", "/brand/new-name/"),
        ("/brand/old-name/?ref=1", "/brand/"),
        ("/brand/gone/", ""),
        ("/brand/joined/", "/brand/new-name/?page=1"),
    )
    assert request("GET", "/brand/old-name/?ref=1").headers.get("location") == "/brand/"
    assert request("GET", "/brand/joined/?ref=2").headers.get("location") == "/brand/new-name/?page=1&ref=2"
    assert request("GET", "/brand/gone/").status == 410
    assert request("GET", "/brand/gone/?ref=1").status == 410


def test_i183_ac3_a_redirect_never_leaves_the_site():
    """I183-AC3: a recorded target on another site is not followed, and no query string can make one.

    Planted fault: the stored target is sent whatever it is.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-av
    """
    targets = (
        "https://evil.example/",
        "//evil.example/",
        "///evil.example/",
        "/\\evil.example/",
        "\\\\evil.example/",
        "javascript:alert(1)",
    )
    pairs = [(f"/brand/off-{n}/", target) for n, target in enumerate(targets)]
    plant_redirects(("/brand/old-name/", "/brand/new-name/"), *pairs)
    for old, target in pairs:
        for query in ("", "?utm_source=newsletter"):
            reply = request("GET", old + query)
            assert "location" not in reply.headers, f"{target!r} was sent: {reply.headers['location']!r}"
            assert reply.status == 404, f"{old + query} answered {reply.status}"
    for query in ("//evil.example/", "@evil.example", "next=https://evil.example/", "/../../\\evil.example"):
        location = request("GET", f"/brand/old-name/?{query}").headers.get("location", "")
        parts = urlsplit(location)
        assert (parts.scheme, parts.netloc, parts.path) == ("", "", "/brand/new-name/"), location


def test_i183_ac4_the_api_answers_json_when_the_database_is_down(dead_database_app):
    """I183-AC4: with no database, `/api/brands/` answers `500` as JSON with one fixed text; a page stays HTML.

    Planted fault: no `handler500` is set, so the framework's HTML page answers the API too.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    status, kind, body = dead_database_app.ask("GET", LIST_PATH)
    assert status == 500, status
    assert kind.startswith("application/json"), f"{kind}: {body[:200]!r}"
    assert json.loads(body) == {"detail": "Server error."}, body
    status, kind, body = dead_database_app.ask("GET", "/")
    assert status == 500, status
    assert kind.startswith("text/html"), kind
    assert "Traceback" not in body and "OperationalError" not in body, body[:300]


def test_i183_ac5_the_api_answers_json_to_a_request_the_framework_refuses():
    """I183-AC5: a `400` raised before the view, here an unknown host, is JSON under `/api/` and HTML on a page.

    Planted fault: no `handler400` is set.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    reply = request("GET", LIST_PATH, headers={"Host": "evil.example"})
    assert reply.status == 400, reply.status
    assert reply.headers["content-type"].startswith("application/json"), reply.headers["content-type"]
    assert reply.json() == {"detail": "Bad request."}, reply.body
    page = request("GET", "/", headers={"Host": "evil.example"})
    assert page.status == 400, page.status
    assert page.headers["content-type"].startswith("text/html"), page.headers["content-type"]


def test_i183_ac6_a_500_is_logged_and_nothing_the_caller_sent_is(dead_database_app):
    """I183-AC6: each `500` logs its path, the error's class, and the code lines; never the token, body, or query.

    Planted fault: `django.request` keeps the framework's default, which with debug off only mails the admins.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    access, _ = tokens("editor")
    in_body, in_query = f"body-{secrets.token_hex(8)}", f"query-{secrets.token_hex(8)}"
    headers = {"Authorization": f"Bearer {access}", "Content-Type": "application/json"}
    payload = json.dumps({"short_description": in_body})
    path = "/api/brands/logged-brand/"
    assert dead_database_app.ask("PATCH", f"{path}?key={in_query}", body=payload, headers=headers)[0] == 500
    assert dead_database_app.ask("GET", "/brand/logged-page/")[0] == 500
    log = dead_database_app.log()
    for wanted in (path, "/brand/logged-page/", "OperationalError", "write_views.py", "page_views.py"):
        assert wanted in log, f"{wanted} is not in the log: {log[-600:]!r}"
    for secret in (access, access.rsplit(".", 1)[1], in_body, in_query):
        assert secret not in log, "the log holds something the caller sent"


# An error whose message repeats the request, as a database error repeats a refused row.
PROBE = """
import json, os, sys
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.conf import settings
from django.test import Client
from catalog.views import BrandListView
def broken(self):
    request = self.request
    try:
        raise ValueError("inner " + request.META["HTTP_AUTHORIZATION"])
    except ValueError as exc:
        raise RuntimeError("outer " + request.GET["q"] + settings.SECRET_KEY) from exc
BrandListView.get_queryset = broken
client = Client(raise_request_exception=False)
resp = client.get("/api/brands/", {"q": "query-marker"}, HTTP_HOST="localhost", HTTP_AUTHORIZATION="token-marker")
leaks = settings.SECRET_KEY in resp.content.decode()
print(json.dumps({"status": resp.status_code, "type": resp["Content-Type"], "body": resp.json(), "leaks": leaks}))
"""


def test_i183_ac7_the_message_of_an_error_is_left_out_of_the_log_and_the_answer():
    """I183-AC7: an error whose message repeats the request is logged by class and code lines, without the message.

    Planted fault: the log handler prints the traceback with the framework's default formatter.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    done = run("docker", "compose", "exec", "-T", "web", "python", "-c", PROBE)
    assert "RuntimeError" in done.stderr and "ValueError" in done.stderr, f"not logged: {done.stderr[-600:]!r}"
    assert "/api/brands/" in done.stderr and "in broken" in done.stderr, done.stderr[-600:]
    for marker in ("token-marker", "query-marker"):
        assert marker not in done.stderr, f"the log holds {marker!r}"
    assert done.returncode == 0, "the API's 500 is not JSON"
    answer = json.loads(done.stdout)
    assert answer["leaks"] is False
    assert (answer["status"], answer["body"]) == (500, {"detail": "Server error."}), answer


@pytest.mark.parametrize("value", ["xml", "api", "json", ""])
def test_i183_ac8_the_format_parameter_is_ignored(value):
    """I183-AC8: `?format=` with any value answers as if it were not there, as decision 200.10 says of unknown names.

    Planted fault: the framework's `format` override is left on, so `?format=xml` answers `404`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    plain = request("GET", LIST_PATH, params=[("page_size", "5")])
    reply = request("GET", LIST_PATH, params=[("page_size", "5"), ("format", value)])
    assert reply.status == plain.status == 200, (value, reply.status, reply.body[:200])
    assert reply.headers["content-type"] == plain.headers["content-type"]
    assert reply.json()["results"] == plain.json()["results"]


@pytest.mark.parametrize(
    ("opening", "closing"),
    [("[", "]"), ('{"a":', "}"), ("[", "")],
    ids=["arrays", "objects", "never-closed"],
)
def test_i183_ac9_a_body_nested_too_deeply_is_a_400(opening, closing):
    """I183-AC9: a `PATCH` body nested 100,000 deep answers `400` as JSON, and the brand is unchanged.

    The same body with no token stays `401`: the token is checked before the body is read.

    Planted fault: the framework's own JSON parser is used, which lets Python's `RecursionError` through as a `500`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    plant_brand()
    depth = 100_000
    nested = opening * depth + "1" + closing * depth
    access, _ = tokens("editor")
    headers = {"Content-Type": "application/json"}
    assert request("PATCH", WRITE_PATH, body=nested, headers=headers).status == 401
    headers["Authorization"] = f"Bearer {access}"
    for body in (nested, f'{{"short_description": {nested}}}'):
        reply = request("PATCH", WRITE_PATH, body=body, headers=headers)
        assert reply.status == 400, f"status {reply.status}, body {reply.body[:200]!r}"
        assert reply.json() == {"detail": "JSON parse error - nested too deeply"}, reply.body[:200]
    assert_unchanged()


def test_i183_ac10_the_old_address_of_a_renamed_non_latin_slug_redirects():
    """I183-AC10: an old address with non-Latin letters answers `301`, in lower or upper case hex, query string kept.

    WordPress stores such a slug in lower case hex (`%e6`), and the import records the old address as stored.
    A redirect recorded in upper case hex is still found.

    Planted fault: the recorded address is compared with the one Django writes back, which is in upper case hex.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    old, new = "%e6%97%a5%e6%9c%ac", "%e6%9d%b1%e4%ba%ac-2"
    plant_redirects(
        (f"/brand/{old}/", f"/brand/{new}/"),
        (f"/review/{old}-a/", f"/review/{new}/"),
        ("/brand/%C3%A9t%C3%A9/", "/brand/new-name/"),
    )
    for asked, target in (
        (f"/brand/{old}/", f"/brand/{new}/"),
        (f"/brand/{old.upper()}/", f"/brand/{new}/"),
        (f"/brand/{old}", f"/brand/{new}/"),
        (f"/review/{old}-a/", f"/review/{new}/"),
        ("/brand/%c3%a9t%c3%a9/", "/brand/new-name/"),
    ):
        for query in ("", "?utm_source=newsletter&to=%2F%2Fevil.example"):
            reply = request("GET", asked + query)
            assert reply.status == 301, f"{asked + query} answered {reply.status}"
            assert reply.headers["location"] == target + query, reply.headers["location"]
    assert request("GET", f"/brand/{new}-never/").status == 404
