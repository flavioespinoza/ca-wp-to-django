"""Acceptance tests for module 330, the protected write endpoint `PATCH /api/brands/<slug>/` (issue #32).

Each test checks one criterion, I32-AC1 to I32-AC19, from outside: it plants
the brand `acme-insurance` as module 200's tests do (`manage.py flush` and
`manage.py loaddata` in the `web` container), gets tokens from the auth
service over HTTP after making accounts with module 310's operator commands,
and calls the running stack. Where a criterion's Given or When names more
(reading the list, stopping `auth-db`, starting `web` alone, listing the key
folder inside `web`, listing the image's packages, building the image), the
test does what that step names. Nothing here imports from `backend/`.

A token the auth service never signed (I32-AC5) is made inside module 300's
own `core` image, with a key pair made there and never written anywhere.

The compose project name is never written here: export `COMPOSE_PROJECT_NAME`
in the shell that runs the tests when more than one stack shares the machine.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#acceptance-criteria
"""

import http.client
import json
import os
import secrets
import shutil
import subprocess
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
AUTH_URL = os.environ.get("AUTH_URL", "http://localhost:8001")
ISSUER = os.environ.get("AUTH_TOKEN_ISSUER", "auth-service")
AUDIENCE = os.environ.get("AUTH_TOKEN_AUDIENCE", "brands-api")
REPO_ROOT = Path(__file__).resolve().parents[3]
START_LIMIT_SECONDS = 60
SLUG = "acme-insurance"
WRITE_PATH = f"/api/brands/{SLUG}/"
LIST_PATH = "/api/brands/"
ORIGINAL_NAME = "Acme Insurance"
ORIGINAL_SHORT = "Acme Insurance short description."
GOOD_BODY = {"short_description": "A good new short description."}
STAMP = "2026-01-01T00:00:00Z"
WEB_KEY_DIR = "/keys/public"
PUBLIC_PEM_HEADER = "-----" + "BEGIN PUBLIC KEY-----"
PRIVATE_WORDS = "PRIVATE" + " KEY"
UNMATCHED_PIN = "99.0.0"


@dataclass
class Reply:
    """One HTTP answer: status, lower-cased headers, raw body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#contract
    """

    status: int
    headers: dict
    body: bytes

    def json(self):
        """Decode the body as JSON; return None when it is not JSON.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#contract
        """
        try:
            return json.loads(self.body)
        except ValueError:
            return None


def try_request(method, path, *, base=BASE_URL, token=None, payload=None, raw_auth=None, timeout=15.0):
    """Send one request with no redirect following; return None when nothing answers.

    `token` is sent as `Authorization: Bearer <token>`; `raw_auth` is sent as
    the whole `Authorization` header. A payload is sent as JSON.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-av
    """
    parts = urlsplit(base)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=timeout)
    headers = {}
    body = None
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    if raw_auth is not None:
        headers["Authorization"] = raw_auth
    if payload is not None:
        body = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    try:
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        return Reply(resp.status, {k.lower(): v for k, v in resp.getheaders()}, resp.read())
    except (OSError, http.client.HTTPException):
        return None
    finally:
        conn.close()


def request(method, path, **kwargs):
    """Send one request and fail the test on an assertion when nothing answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#contract
    """
    reply = try_request(method, path, **kwargs)
    assert reply is not None, f"no HTTP answer from {kwargs.get('base', BASE_URL)}{path}"
    return reply


def patch(path=WRITE_PATH, token=None, payload=None, raw_auth=None):
    """Call the write endpoint with `PATCH`; a good body unless one is given.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#contract
    """
    body = GOOD_BODY if payload is None else payload
    return request("PATCH", path, token=token, payload=body, raw_auth=raw_auth)


def wait_for_status(path, status, *, base=BASE_URL, limit=START_LIMIT_SECONDS):
    """Poll a path until it answers `status` or the limit passes; return the last reply.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-al
    """
    deadline = time.monotonic() + limit
    reply = None
    while time.monotonic() < deadline:
        reply = try_request("GET", path, base=base, timeout=5.0)
        if reply is not None and reply.status == status:
            return reply
        time.sleep(1)
    return reply


def run(args, *, stdin=None, cwd=REPO_ROOT, timeout=600):
    """Run a command and return the finished process; never raises on a non-zero exit.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules-for-the-build
    """
    try:
        return subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(args, 255, "", str(exc))


def compose(*args, stdin=None):
    """Run `docker compose` from the repository root.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules-for-the-build
    """
    return run(["docker", "compose", *args], stdin=stdin)


def explain(done):
    """Describe a finished command for an assertion message.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules-for-the-build
    """
    return f"{' '.join(str(a) for a in done.args)} exited {done.returncode}: {(done.stdout + done.stderr)[-800:]}"


def plant_brand():
    """Empty the catalog and plant one industry and the brand `acme-insurance`, as module 200's tests do.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    rows = [
        {
            "model": "catalog.industry",
            "pk": 1,
            "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"},
        },
        {
            "model": "catalog.brand",
            "pk": 1,
            "fields": {
                "wp_post_id": 3001,
                "name": ORIGINAL_NAME,
                "slug": SLUG,
                "industry": 1,
                "body_html": "<p>Acme body.</p>",
                "body_text": "Acme body.",
                "short_description": ORIGINAL_SHORT,
                "website_url": "",
                "founded_year": None,
                "headquarters": "",
                "wp_average_rating": None,
                "seo_title": "",
                "seo_description": "",
                "published_at": STAMP,
                "created_at": STAMP,
                "updated_at": STAMP,
            },
        },
    ]
    done = compose(
        "exec",
        "-T",
        "web",
        "sh",
        "-c",
        "python manage.py flush --noinput && python manage.py loaddata --format=json -",
        stdin=json.dumps(rows),
    )
    assert done.returncode == 0, f"Given failed: the brand could not be planted: {explain(done)}"


def listed_brand():
    """Return the row of `acme-insurance` from `GET /api/brands/`, or None when it is not listed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    reply = request("GET", LIST_PATH)
    assert reply.status == 200, f"the list answered {reply.status}"
    for row in (reply.json() or {}).get("results", []):
        if row.get("slug") == SLUG:
            return row
    return None


def assert_unchanged():
    """Assert the planted brand still has its planted name and short description.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#contract
    """
    row = listed_brand()
    assert row is not None, "the brand is no longer listed"
    assert row.get("name") == ORIGINAL_NAME, f"name is now {row.get('name')!r}"
    assert row.get("short_description") == ORIGINAL_SHORT, f"short description is now {row.get('short_description')!r}"


_ACCOUNTS = {}


def account(role):
    """Return `(username, password, uuid)` of an account with `role`, made once with module 310's `create_account`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    if role not in _ACCOUNTS:
        username = f"i32-{role}-{secrets.token_hex(5)}"
        password = f"Pw-{secrets.token_urlsafe(18)}"
        done = compose(
            "exec",
            "-T",
            "auth",
            "python",
            "manage.py",
            "create_account",
            username,
            "--role",
            role,
            stdin=password + "\n",
        )
        assert done.returncode == 0, f"Given failed: create_account did not run: {explain(done)}"
        printed = next((w for w in done.stdout.split() if _is_uuid(w)), None)
        assert printed is not None, f"Given failed: create_account printed no uuid: {done.stdout[-300:]!r}"
        _ACCOUNTS[role] = (username, password, printed)
    return _ACCOUNTS[role]


def _is_uuid(word):
    """Return whether `word` is a UUID in its usual form.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """
    try:
        return str(uuid.UUID(word)) == word.lower()
    except ValueError:
        return False


def tokens(role):
    """Log in to the auth service as an account with `role`; return `(access, refresh)`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    username, password, _ = account(role)
    reply = request("POST", "/api/token/", base=AUTH_URL, payload={"username": username, "password": password})
    assert reply.status == 200, f"Given failed: login as {role} gave {reply.status}: {reply.body[:200]!r}"
    body = reply.json() or {}
    assert isinstance(body.get("access"), str) and isinstance(body.get("refresh"), str), f"login body {body!r}"
    return body["access"], body["refresh"]


SIGN_SCRIPT = """
import json, sys
import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from service_auth.contract import access_claims
job = json.load(sys.stdin)
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
claims = access_claims(job["sub"], "editor", issuer=job["issuer"], audience=job["audience"])
print("TOKEN " + jwt.encode(claims, pem, algorithm="RS256"))
"""


def token_signed_by_the_test(subject):
    """Return an editor's access token signed with a key pair the test makes in module 300's `core` image.

    The claims are an editor's, from the shared library's `access_claims`; only
    the signature is not the auth service's. The key never leaves that container.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    job = json.dumps({"sub": subject, "issuer": ISSUER, "audience": AUDIENCE})
    done = compose(
        "--profile",
        "shared-auth",
        "run",
        "--rm",
        "-T",
        "shared-auth-tests",
        "python",
        "-I",
        "-c",
        SIGN_SCRIPT,
        stdin=job,
    )
    for line in done.stdout.splitlines():
        if line.startswith("TOKEN "):
            return line[len("TOKEN ") :]
    raise AssertionError(f"Given failed: the test's own token was not made: {explain(done)}")


def running_services():
    """Return the set of compose services that are running now.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-al
    """
    done = compose("ps", "--status", "running", "--services")
    return set(done.stdout.split()) if done.returncode == 0 else set()


def start_auth_again():
    """Start `auth-db` and `auth` again and wait for the auth service to answer, pass or fail.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules-for-the-build
    """
    compose("start", "auth-db")
    compose("start", "auth")
    wait_for_status("/healthz/", 200, base=AUTH_URL)


def web_started_at():
    """Return when the running `web` container started, to show it was not restarted.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    ids = compose("ps", "-q", "web").stdout.split()
    if len(ids) != 1:
        return None
    done = run(["docker", "inspect", "-f", "{{.State.StartedAt}}", ids[0]])
    return done.stdout.strip() if done.returncode == 0 else None


def image_of(service):
    """Build a service's image from the working tree and return its name, or None when it does not build.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
    """
    config = compose("config", "--format", "json")
    if config.returncode != 0:
        return None
    parsed = json.loads(config.stdout)
    if service not in parsed.get("services", {}):
        return None
    if compose("build", "-q", service).returncode != 0:
        return None
    return parsed["services"][service].get("image") or f"{parsed['name']}-{service}"


def test_i32_ac1_no_token_is_401_with_a_bearer_challenge():
    """I32-AC1: with no `Authorization` header, a good body gets 401 with `WWW-Authenticate: Bearer`; nothing changes.

    Planted fault: the view names no challenge, so the answer is 403.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    plant_brand()
    reply = patch()
    assert reply.status == 401, f"status {reply.status}: {reply.body[:200]!r}"
    assert reply.headers.get("www-authenticate", "").startswith("Bearer"), f"headers {reply.headers}"
    assert_unchanged()


def test_i32_ac2_a_token_that_cannot_be_read_is_401():
    """I32-AC2: `Authorization: Bearer not-a-token` gets 401.

    Planted fault: a token that cannot be read is not handled and the answer is 500.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    plant_brand()
    reply = patch(raw_auth="Bearer not-a-token")
    assert reply.status == 401, f"status {reply.status}: {reply.body[:200]!r}"


def test_i32_ac3_a_reader_is_403_and_nothing_changes():
    """I32-AC3: a reader token with a good body gets 403, and the brand is unchanged.

    Planted fault: any caller with a good token is let in.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    plant_brand()
    access, _ = tokens("reader")
    reply = patch(token=access)
    assert reply.status == 403, f"status {reply.status}: {reply.body[:200]!r}"
    assert_unchanged()


def test_i32_ac4_an_editor_changes_the_short_description():
    """I32-AC4: an editor's PATCH answers 200 with the new text in the row, and the list shows it too.

    Planted fault: the body is checked and never saved.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ad
    """
    plant_brand()
    access, _ = tokens("editor")
    text = "Edited by an editor."
    reply = patch(token=access, payload={"short_description": text})
    assert reply.status == 200, f"status {reply.status}: {reply.body[:200]!r}"
    row = reply.json() or {}
    assert row.get("slug") == SLUG and row.get("short_description") == text, f"answer {row!r}"
    listed = listed_brand() or {}
    assert listed.get("short_description") == text, f"the list shows {listed.get('short_description')!r}"


def test_i32_ac5_a_token_the_auth_service_never_signed_is_401():
    """I32-AC5: an editor's claims signed with the test's own key get 401, and the brand is unchanged.

    Planted fault: the signature is not checked.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    plant_brand()
    _, _, subject = account("editor")
    forged = token_signed_by_the_test(subject)
    reply = patch(token=forged)
    assert reply.status == 401, f"status {reply.status}: {reply.body[:200]!r}"
    assert_unchanged()


def test_i32_ac6_a_refresh_token_is_401():
    """I32-AC6: an editor's refresh token sent as the bearer token gets 401.

    Planted fault: the main app decodes the token itself and does not check its type.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    plant_brand()
    _, refresh_token = tokens("editor")
    reply = patch(token=refresh_token)
    assert reply.status == 401, f"status {reply.status}: {reply.body[:200]!r}"
    assert_unchanged()


def test_i32_ac7_a_blank_short_description_is_400():
    """I32-AC7: an editor sending only spaces gets 400 naming `short_description`, and the brand is unchanged.

    Planted fault: a blank value is saved.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ad
    """
    plant_brand()
    access, _ = tokens("editor")
    reply = patch(token=access, payload={"short_description": "   "})
    assert reply.status == 400, f"status {reply.status}: {reply.body[:200]!r}"
    body = reply.json()
    assert isinstance(body, dict) and "short_description" in body, f"body {reply.body[:200]!r}"
    assert_unchanged()


def test_i32_ac8_another_key_is_400_and_nothing_changes():
    """I32-AC8: an editor sending `name` as well gets 400 naming `name`, and neither field changes.

    Planted fault: every field of the model can be written.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ad
    """
    plant_brand()
    access, _ = tokens("editor")
    reply = patch(token=access, payload={"short_description": "New.", "name": "Renamed"})
    assert reply.status == 400, f"status {reply.status}: {reply.body[:200]!r}"
    body = reply.json()
    assert isinstance(body, dict) and "name" in body, f"body {reply.body[:200]!r}"
    assert_unchanged()


def test_i32_ac9_a_501_character_short_description_is_400():
    """I32-AC9: an editor sending 501 characters gets 400, and the brand is unchanged.

    Planted fault: the length is not checked, and the database's error becomes a 500.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    plant_brand()
    access, _ = tokens("editor")
    reply = patch(token=access, payload={"short_description": "a" * 501})
    assert reply.status == 400, f"status {reply.status}: {reply.body[:200]!r}"
    assert_unchanged()


def test_i32_ac10_an_unknown_slug_is_404_in_json():
    """I32-AC10: an editor's PATCH to `/api/brands/no-such-brand/` gets 404 with a JSON body.

    Planted fault: a missing brand is not handled and the answer is 500.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#contract
    """
    plant_brand()
    access, _ = tokens("editor")
    reply = patch("/api/brands/no-such-brand/", token=access)
    assert reply.status == 404, f"status {reply.status}: {reply.body[:200]!r}"
    assert reply.json() is not None, f"the body is not JSON: {reply.body[:200]!r}"


def test_i32_ac11_the_slug_is_matched_in_lower_case():
    """I32-AC11: an editor's PATCH to `/api/brands/Acme-Insurance/` gets 200 and changes `acme-insurance`.

    Planted fault: the slug is matched exactly, so the answer is 404.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-q
    """
    plant_brand()
    access, _ = tokens("editor")
    text = "Changed through a capitalised slug."
    reply = patch("/api/brands/Acme-Insurance/", token=access, payload={"short_description": text})
    assert reply.status == 200, f"status {reply.status}: {reply.body[:200]!r}"
    assert (listed_brand() or {}).get("short_description") == text


def test_i32_ac12_no_final_slash_writes_without_a_redirect():
    """I32-AC12: an editor's PATCH to `/api/brands/acme-insurance`, redirects not followed, gets 200 and changes it.

    Planted fault: the route needs the slash, so the write is answered with a redirect.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-av
    """
    plant_brand()
    access, _ = tokens("editor")
    text = "Changed without the final slash."
    reply = patch(f"/api/brands/{SLUG}", token=access, payload={"short_description": text})
    assert reply.status == 200, f"status {reply.status}, location {reply.headers.get('location')!r}"
    assert (listed_brand() or {}).get("short_description") == text


def test_i32_ac13_delete_is_405_and_the_brand_stays():
    """I32-AC13: an editor's DELETE gets 405, and the list still holds the brand.

    Planted fault: the view is a full model view, which deletes.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    plant_brand()
    access, _ = tokens("editor")
    reply = request("DELETE", WRITE_PATH, token=access)
    assert reply.status == 405, f"status {reply.status}: {reply.body[:200]!r}"
    assert listed_brand() is not None, "the brand is gone from the list"


def test_i32_ac14_a_broken_header_on_the_public_list_is_still_200():
    """I32-AC14: `GET /api/brands/` with `Authorization: Bearer not-a-token` answers 200.

    The Given is checked first: the header is one this API refuses where it
    checks tokens, so the write endpoint answers it with 401.

    Planted fault: token checking is set for the whole API, so a public request with a broken header is refused.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    plant_brand()
    refused = patch(raw_auth="Bearer not-a-token")
    assert refused.status == 401, f"Given failed: the write endpoint answered the broken header {refused.status}"
    reply = request("GET", LIST_PATH, raw_auth="Bearer not-a-token")
    assert reply.status == 200, f"status {reply.status}: {reply.body[:200]!r}"


def test_i32_ac15_with_auth_stopped_a_held_token_still_writes():
    """I32-AC15: with `auth` stopped, a held editor token still writes, the list answers, and login gets no answer.

    Planted fault: the main app asks the auth service about the token on each request.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-al
    """
    plant_brand()
    access, _ = tokens("editor")
    stopped = compose("stop", "auth")
    try:
        assert stopped.returncode == 0, f"Given failed: {explain(stopped)}"
        reply = patch(token=access, payload={"short_description": "Written while auth is down."})
        listed = request("GET", LIST_PATH)
        login = try_request("POST", "/api/token/", base=AUTH_URL, payload={"username": "x", "password": "y"}, timeout=5)
        assert reply.status == 200, f"the write answered {reply.status}: {reply.body[:200]!r}"
        assert listed.status == 200, f"the list answered {listed.status}"
        assert login is None, f"a login got an answer: {login.status}"
    finally:
        start_auth_again()


def test_i32_ac16_web_starts_and_answers_without_auth():
    """I32-AC16: with only `web` and `web-db` started and `auth` not running, `GET /api/brands/` answers 200.

    `auth` and `auth-db` are stopped and `web` is brought up on its own. The
    Given is checked: neither auth service is running afterwards, and the `web`
    that answers is this module's, which refuses a write with no token (401).
    Both are started again, pass or fail.

    Planted fault: `web` is declared to depend on `auth`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-al
    """
    stopped = compose("stop", "auth", "auth-db")
    try:
        assert stopped.returncode == 0, f"Given failed: {explain(stopped)}"
        up = compose("up", "-d", "web")
        assert up.returncode == 0, f"Given failed: {explain(up)}"
        running = running_services()
        assert "auth" not in running and "auth-db" not in running, f"Given failed: running now: {sorted(running)}"
        reply = wait_for_status(LIST_PATH, 200)
        assert reply is not None and reply.status == 200, f"the list answered {reply and reply.status}"
        refused = request("PATCH", WRITE_PATH, payload=GOOD_BODY)
        assert refused.status == 401, f"Given failed: the write endpoint answered {refused.status} with no token"
    finally:
        start_auth_again()


def test_i32_ac17_a_key_rotation_is_picked_up_without_restarting_web():
    """I32-AC17: after `rotate_keys`, the old editor token gets 401 and a new one 200, with `web` not restarted.

    Planted fault: the public key is read once when `web` starts.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    plant_brand()
    started = web_started_at()
    old_access, _ = tokens("editor")
    done = compose("exec", "-T", "auth", "python", "manage.py", "rotate_keys")
    assert done.returncode == 0, f"rotate_keys did not run: {explain(done)}"
    first = patch(token=old_access)
    new_access, _ = tokens("editor")
    second = patch(token=new_access)
    assert first.status == 401, f"the old token answered {first.status}"
    assert second.status == 200, f"the new token answered {second.status}: {second.body[:200]!r}"
    assert started is not None and web_started_at() == started, "web was restarted"


def test_i32_ac18_web_holds_one_public_key_read_only():
    """I32-AC18: the key folder inside `web` holds one public key and nothing private, and a write to it is refused.

    Planted fault: `web` mounts the auth service's private key volume.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    listing = compose("exec", "-T", "web", "ls", "-A", WEB_KEY_DIR)
    assert listing.returncode == 0, f"{WEB_KEY_DIR} could not be listed in web: {explain(listing)}"
    names = [name for name in listing.stdout.split() if name]
    texts = {name: compose("exec", "-T", "web", "cat", f"{WEB_KEY_DIR}/{name}").stdout for name in names}
    for name, text in texts.items():
        assert PRIVATE_WORDS not in text, f"{name} in web's key folder holds a private key"
    assert len(names) == 1, f"files in web's key folder: {names}"
    assert texts[names[0]].startswith(PUBLIC_PEM_HEADER), f"{names[0]} begins {texts[names[0]][:40]!r}"
    probe = f"{WEB_KEY_DIR}/i32-write-probe"
    write = compose("exec", "-T", "web", "sh", "-c", f": > {probe}")
    if write.returncode == 0:
        compose("exec", "-T", "web", "rm", "-f", probe)
    assert write.returncode != 0, "a file was written to web's key folder"


def test_i32_ac19_the_image_holds_the_pinned_library_and_a_wrong_pin_fails_the_build(tmp_path):
    """I32-AC19: the `web` image has `service-auth` at the pinned version, and a pin the wheel is not fails the build.

    The second build runs on a copy of the build context in a temporary folder,
    so no tracked file is changed.

    Planted fault: the requirements file names the library with no version.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
    """
    requirements = REPO_ROOT / "backend" / "requirements.txt"
    lines = requirements.read_text().splitlines() if requirements.is_file() else []
    pins = [line.strip() for line in lines if line.strip().lower().startswith("service-auth")]
    assert len(pins) == 1 and "==" in pins[0], f"service-auth lines in backend/requirements.txt: {pins}"
    pinned = pins[0].split("==", 1)[1].strip()

    image = image_of("web")
    assert image is not None, "the web image did not build"
    listed = run(["docker", "run", "--rm", "--entrypoint", "pip", image, "list", "--format=freeze"])
    assert listed.returncode == 0, explain(listed)
    installed = [line for line in listed.stdout.splitlines() if line.lower().startswith("service-auth==")]
    assert installed == [f"service-auth=={pinned}"], f"installed: {installed}, pinned: {pinned}"

    tracked = run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "backend", "shared", "frontend"]
    )
    assert tracked.returncode == 0, explain(tracked)
    for name in tracked.stdout.split("\0"):
        if not name or not (REPO_ROOT / name).is_file():
            continue
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / name, target)
    copied = tmp_path / "backend" / "requirements.txt"
    copied.write_text(copied.read_text().replace(pins[0], pins[0].replace(f"=={pinned}", f"=={UNMATCHED_PIN}")))
    build = run(["docker", "build", "--progress=plain", "-f", "backend/Dockerfile", str(tmp_path)], cwd=tmp_path)
    assert build.returncode != 0, "the image built with a pin the wheel is not"
    said = build.stdout + build.stderr
    assert f"=={UNMATCHED_PIN}" in said and "service-auth" in said, f"the build failed elsewhere: {explain(build)}"
