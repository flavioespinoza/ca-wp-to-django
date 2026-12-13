"""Acceptance tests for module 100, the main app skeleton (issue #19).

Each test checks one criterion, I19-AC1 to I19-AC8, from outside: it calls the
running stack over HTTP and, where its Given needs it, runs `docker compose`.
Nothing here imports from `backend/config/`, so a test cannot pass by reading
the code it is meant to check.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#acceptance-criteria
"""

import http.client
import json
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import pytest

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
WORDPRESS_URL = os.environ.get("WORDPRESS_URL", "http://localhost:8080")
REPO_ROOT = Path(__file__).resolve().parents[3]
START_LIMIT_SECONDS = 60
DOWN_LIMIT_SECONDS = 5


@dataclass
class Reply:
    """One HTTP answer: status, lower-cased headers, raw body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
    """

    status: int
    headers: dict
    body: bytes

    def json(self):
        """Decode the body as JSON, failing the test when it is not JSON.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#contract
        """
        try:
            return json.loads(self.body)
        except ValueError:
            pytest.fail(f"body is not JSON: {self.body[:200]!r}")


def try_request(method, path, *, base=BASE_URL, headers=None, timeout=10.0):
    """Send one request with no redirect following; return None when nothing answers.

    The standard library is used on purpose: `http.client` never follows a
    redirect and sends the Host header it is given, which I19-AC2 and I19-AC5
    need, and it adds no package to the check requirements.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
    """
    parts = urlsplit(base)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=timeout)
    try:
        conn.request(method, path, headers=headers or {})
        resp = conn.getresponse()
        return Reply(resp.status, {k.lower(): v for k, v in resp.getheaders()}, resp.read())
    except (OSError, http.client.HTTPException):
        return None
    finally:
        conn.close()


def request(method, path, **kwargs):
    """Send one request and fail the test when nothing answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
    """
    reply = try_request(method, path, **kwargs)
    if reply is None:
        base = kwargs.get("base", BASE_URL)
        pytest.fail(f"no HTTP answer from {base}{path}")
    return reply


def wait_for_status(path, status, *, base=BASE_URL, limit=START_LIMIT_SECONDS):
    """Poll a path until it answers the given status or the limit passes; return the last reply.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#acceptance-criteria
    """
    deadline = time.monotonic() + limit
    reply = None
    while time.monotonic() < deadline:
        reply = try_request("GET", path, base=base, timeout=5.0)
        if reply is not None and reply.status == status:
            return reply
        time.sleep(1)
    return reply


def require_stack_up():
    """Check the shared Given, "the stack is up": the main app answers `/healthz/` with 200.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#acceptance-criteria
    """
    reply = wait_for_status("/healthz/", 200)
    got = "no answer" if reply is None else reply.status
    assert reply is not None and reply.status == 200, f"Given failed: the stack is not up, /healthz/ gave {got}"


def compose(*args, check=True):
    """Run `docker compose` from the repository root and return the finished process.

    Rule B lets a test that needs the stack stopped or restarted run compose.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
    """
    done = subprocess.run(
        ["docker", "compose", *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if check:
        assert done.returncode == 0, f"docker compose {' '.join(args)} exited {done.returncode}: {done.stderr[-800:]}"
    return done


def test_i19_ac1_healthz_answers_ok_from_the_host_within_60_seconds():
    """I19-AC1: after `docker compose up -d`, the host gets 200 and ok, ok from `/healthz/` within 60 seconds.

    Planted fault: gunicorn started with no bind address listens on 127.0.0.1 inside the container.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    reply = wait_for_status("/healthz/", 200)
    assert reply is not None, f"no HTTP answer from {BASE_URL}/healthz/ within {START_LIMIT_SECONDS} seconds"
    assert reply.status == 200
    body = reply.json()
    assert body.get("status") == "ok"
    assert body.get("database") == "ok"


def test_i19_ac2_unknown_host_header_gets_400():
    """I19-AC2: a request naming a host that is not allowed gets 400.

    Planted fault: `DJANGO_ALLOWED_HOSTS` set to `*`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    reply = request("GET", "/healthz/", headers={"Host": "not-this-site.example"})
    assert reply.status == 400


def test_i19_ac3_missing_page_is_404_without_the_debug_page():
    """I19-AC3: with `DJANGO_DEBUG` unset, a missing page is a plain 404, not the debug page.

    Planted fault: debug mode on by default.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    reply = request("GET", "/no-such-page/")
    assert reply.status == 404
    assert b"DEBUG = True" not in reply.body


def test_i19_ac4_database_down_gives_503_within_5_seconds():
    """I19-AC4: with `web-db` stopped, `/healthz/` answers 503 and database unavailable within 5 seconds.

    Planted fault: the view answers 200 without running a query. The database
    is started again afterwards, so later tests begin from a running stack.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#contract
    """
    require_stack_up()
    compose("stop", "web-db")
    try:
        started = time.monotonic()
        reply = request("GET", "/healthz/", timeout=15.0)
        elapsed = time.monotonic() - started
        assert reply.status == 503, f"status {reply.status}, body {reply.body[:200]!r}"
        assert reply.json().get("database") == "unavailable"
        assert elapsed < DOWN_LIMIT_SECONDS, f"answered in {elapsed:.2f} seconds"
    finally:
        compose("start", "web-db")
        wait_for_status("/healthz/", 200)


def test_i19_ac5_no_trailing_slash_redirects_301():
    """I19-AC5: `/healthz` with no trailing slash is a 301 to `/healthz/`, redirects not followed.

    Planted fault: `APPEND_SLASH` set to `False`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-av
    """
    reply = request("GET", "/healthz")
    assert reply.status == 301
    assert reply.headers.get("location", "").endswith("/healthz/")


def test_i19_ac6_post_to_healthz_gets_405():
    """I19-AC6: `POST /healthz/` gets 405.

    Planted fault: the view answers every method.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#contract
    """
    reply = request("POST", "/healthz/")
    assert reply.status == 405


def test_i19_ac7_down_then_up_keeps_the_volume_and_answers_200():
    """I19-AC7: up, `docker compose down` with volumes kept, up again, then 200 within 60 seconds.

    Planted fault: the `web-db` volume mounted at `/var/lib/postgresql/data`,
    where PostgreSQL 18 cannot start.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    compose("up", "-d")
    require_stack_up()
    compose("down")
    compose("up", "-d")
    reply = wait_for_status("/healthz/", 200)
    got = "no answer" if reply is None else reply.status
    assert reply is not None and reply.status == 200, f"/healthz/ gave {got} after down and up"


def test_i19_ac8_wordpress_still_answers_on_8080():
    """I19-AC8: with the stack up, the WordPress site still answers 200 on port 8080.

    Planted fault: the `web` service published on host port 8080.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#goals
    """
    require_stack_up()
    reply = request("GET", "/", base=WORDPRESS_URL)
    assert reply.status == 200
