"""Acceptance tests for module 330, a public key file that is not a key (issue #178, batch B2, hole 15).

When the auth service's public key file was empty or held anything but an RSA
public key, the write endpoint answered an editor's good token with `401`, as
if the token were bad. No token can be judged without a key, so rule E's `503`
is the answer, and the public addresses go on answering.

Like the module's other tests, these work from outside: the brand is planted
with `manage.py loaddata`, the token comes from a login, and the key file is
changed through `auth`, the only service that may write it.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules
"""

import http.client
import json
import os
import secrets
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
AUTH_URL = os.environ.get("AUTH_URL", "http://localhost:8001")
REPO_ROOT = Path(__file__).resolve().parents[3]
SLUG = "acme-insurance"
WRITE_PATH = f"/api/brands/{SLUG}/"
LIST_PATH = "/api/brands/"
ORIGINAL_NAME = "Acme Insurance"
ORIGINAL_SHORT = "Acme Insurance short description."
GOOD_BODY = {"short_description": "A good new short description."}
STAMP = "2026-01-01T00:00:00Z"
PUBLIC_KEY_FILE = "/keys/public/public.pem"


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


def editor_token():
    """Make an editor with `create_account`, log in, and return the access token.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#acceptance-criteria
    """
    username = f"i178-{secrets.token_hex(5)}"
    password = f"Pw-{secrets.token_urlsafe(18)}"
    made = compose(
        "exec",
        "-T",
        "auth",
        "python",
        "manage.py",
        "create_account",
        username,
        "--role",
        "editor",
        stdin=password + "\n",
    )
    assert made.returncode == 0, f"Given failed: create_account did not run: {explain(made)}"
    reply = request("POST", "/api/token/", base=AUTH_URL, payload={"username": username, "password": password})
    assert reply.status == 200, f"Given failed: login gave {reply.status}: {reply.body[:200]!r}"
    return reply.json()["access"]


EC_KEY_SCRIPT = """
from cryptography.hazmat.primitives import serialization as s
from cryptography.hazmat.primitives.asymmetric import ec
key = ec.generate_private_key(ec.SECP256R1()).public_key()
print(key.public_bytes(s.Encoding.PEM, s.PublicFormat.SubjectPublicKeyInfo).decode(), end="")
"""


def test_i178_hole15_a_public_key_file_that_is_not_an_rsa_key_is_503():
    """An empty file, text that is no key, and a key of another kind each give an editor `503`, not `401`.

    The body names no path and no content, the brand is unchanged, and the
    public list still answers `200`. With the file put back, the same token
    writes again, with no restart.

    Planted fault: the file's text is handed to the library unread, which refuses every token as malformed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules
    """
    plant_brand()
    token = editor_token()
    other_kind = compose("exec", "-T", "auth", "python", "-c", EC_KEY_SCRIPT)
    assert other_kind.returncode == 0, f"Given failed: no key of another kind: {explain(other_kind)}"

    answers = {}
    for label, content in (("empty", ""), ("garbage", "i178-not-a-key"), ("other kind", other_kind.stdout)):
        backup = f"/tmp/i178-bak-{secrets.token_hex(4)}"
        saved = compose("exec", "-T", "auth", "cp", "-p", PUBLIC_KEY_FILE, backup)
        assert saved.returncode == 0, f"could not save the key file: {explain(saved)}"
        try:
            planted = compose(
                "exec", "-T", "auth", "sh", "-c", 'printf "%s" "$1" > "$2"', "sh", content, PUBLIC_KEY_FILE
            )
            assert planted.returncode == 0, f"could not plant the {label} key file: {explain(planted)}"
            answers[label] = patch(token=token)
            assert_unchanged()
        finally:
            restored = compose("exec", "-T", "auth", "mv", backup, PUBLIC_KEY_FILE)
            assert restored.returncode == 0, f"failed to restore the key file: {explain(restored)}"

    statuses = {label: reply.status for label, reply in answers.items()}
    assert statuses == {"empty": 503, "garbage": 503, "other kind": 503}, statuses
    for label, reply in answers.items():
        assert reply.json() == {"detail": "Token checking is unavailable."}, (label, reply.body[:300])
    assert patch(token=token).status == 200, "the same token does not write once the key file is back"
