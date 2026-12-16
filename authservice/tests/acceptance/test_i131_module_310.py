"""Acceptance tests for module 310 additions, accounts and login service (issue #131).

Each test checks one criterion, I131-AC1 to I131-AC6, from outside, using only
what rule A of module spec 310 allows: the HTTP endpoints, the operator
commands through `docker compose exec`, `psql` against `auth-db`, the key
volumes, and the shared library's `verify_access_token`. Nothing here imports
from `authservice/`.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
"""

import base64
import http.client
import json
import os
import secrets
import subprocess
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

AUTH_URL = os.environ.get("AUTH_URL", "http://localhost:8001")
ISSUER = os.environ.get("AUTH_TOKEN_ISSUER", "auth-service")
AUDIENCE = os.environ.get("AUTH_TOKEN_AUDIENCE", "brands-api")
REPO_ROOT = Path(__file__).resolve().parents[3]
PUBLIC_KEY_DIR = "/keys/public"
PRIVATE_KEY_DIR = "/keys/private"


@dataclass
class Reply:
    """One HTTP answer: status, lower-cased headers, raw body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """

    status: int
    headers: dict
    body: bytes

    def json(self):
        """Decode the body as JSON; return None when it is not JSON.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
        """
        try:
            return json.loads(self.body)
        except ValueError:
            return None


def try_request(method, path, *, payload=None, timeout=15.0):
    """Send one request to the auth service; return None when nothing answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    parts = urlsplit(AUTH_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=timeout)
    headers = {}
    body = None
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


def post(path, payload):
    """POST JSON and fail the test on an assertion when nothing answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    reply = try_request("POST", path, payload=payload)
    assert reply is not None, f"no HTTP answer from {AUTH_URL}{path}"
    return reply


def run(args, *, stdin=None, cwd=REPO_ROOT, timeout=600):
    """Run a command and return the finished process; never raises on a non-zero exit.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules-for-the-build
    """
    try:
        return subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(args, 255, "", str(exc))


def compose(*args, stdin=None):
    """Run `docker compose` from the repository root.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules-for-the-build
    """
    return run(["docker", "compose", *args], stdin=stdin)


def manage(*args, stdin=None):
    """Run one operator command in the `auth` container, as rule A allows.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    return compose("exec", "-T", "auth", "python", "manage.py", *args, stdin=stdin)


def explain(done):
    """Describe a finished command for an assertion message.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules-for-the-build
    """
    return f"{' '.join(str(a) for a in done.args)} exited {done.returncode}: {(done.stdout + done.stderr)[-800:]}"


def uuid_in(text):
    """Return the first word of `text` that is a UUID in its usual form, or None.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """
    for word in text.split():
        try:
            if str(uuid.UUID(word)) == word.lower():
                return word
        except ValueError:
            continue
    return None


@dataclass
class Account:
    """An account a test made with `create_account`: its name, password, and printed uuid.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """

    username: str
    password: str
    uuid: str


def make_account(role="editor", username=None):
    """Make an account with `create_account`, the password on standard input; assert it worked.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
    """
    name = username or f"i131-{secrets.token_hex(5)}"
    password = f"Pw-{secrets.token_urlsafe(18)}"
    done = manage("create_account", name, "--role", role, stdin=password + "\n")
    assert done.returncode == 0, f"Given failed: create_account did not run: {explain(done)}"
    printed = uuid_in(done.stdout)
    assert printed is not None, f"Given failed: create_account printed no uuid: {done.stdout[-300:]!r}"
    return Account(name, password, printed)


def login_tokens(account):
    """Log in and return the access and refresh tokens; assert the login gave both.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    reply = post("/api/token/", {"username": account.username, "password": account.password})
    assert reply.status == 200, f"login gave {reply.status}: {reply.body[:300]!r}"
    body = reply.json() or {}
    assert isinstance(body.get("access"), str) and isinstance(body.get("refresh"), str), f"login body {body!r}"
    return body["access"], body["refresh"]


def refresh(token):
    """Call `POST /api/token/refresh/` with a token as `refresh`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    return post("/api/token/refresh/", {"refresh": token})


def payload_of(token):
    """Decode a JWT's payload without checking it, to read its claims; None when it is not a JWT.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
    """
    parts = token.split(".") if isinstance(token, str) else []
    if len(parts) != 3:
        return None
    segment = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(segment))
    except ValueError:
        return None


def key_files(folder):
    """List the files in one of the auth service's key folders, through the `auth` container.

    Returns None when the folder cannot be listed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    done = compose("exec", "-T", "auth", "ls", "-A", folder)
    if done.returncode != 0:
        return None
    return [name for name in done.stdout.split() if name]


def read_key_file(folder, name):
    """Return the text of one file in a key folder, read through the `auth` container.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    done = compose("exec", "-T", "auth", "cat", f"{folder}/{name}")
    return done.stdout if done.returncode == 0 else ""


def public_key():
    """Read the public key from its volume: the one file in the shared key folder, or "".

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules-for-the-build
    """
    names = key_files(PUBLIC_KEY_DIR) or []
    if len(names) != 1:
        return ""
    return read_key_file(PUBLIC_KEY_DIR, names[0])


VERIFY_SCRIPT = """
import json, sys
from service_auth.errors import InvalidToken
from service_auth.verify import verify_access_token
job = json.load(sys.stdin)
out = []
for token in job["tokens"]:
    try:
        c = verify_access_token(token, public_key=job["key"], issuer=job["issuer"], audience=job["audience"])
        out.append({"ok": True, "role": c.role, "subject": c.subject})
    except InvalidToken as e:
        out.append({"ok": False, "reason": e.reason})
print("VERDICT " + json.dumps(out))
"""


def verify(tokens, key):
    """Check tokens with the shared library's `verify_access_token`, run in module 300's `core` image.

    Returns one verdict per token: `{"ok": True, "role": ..., "subject": ...}`
    or `{"ok": False, "reason": ...}`. Returns None when the verifier did not run.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
    """
    job = json.dumps({"tokens": list(tokens), "key": key, "issuer": ISSUER, "audience": AUDIENCE})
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
        VERIFY_SCRIPT,
        stdin=job,
    )
    for line in done.stdout.splitlines():
        if line.startswith("VERDICT "):
            return json.loads(line[len("VERDICT ") :])
    return None


def verify_ok(verdict):
    """Assert one verdict accepted its token and return it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
    """
    assert verdict is not None, "the verifier did not run"
    assert verdict.get("ok"), f"the verifier refused the token: {verdict.get('reason')}"
    return verdict


def psql(service, query):
    """Run one query in a PostgreSQL service with its own user and database; return rows of text.

    Returns None when the query cannot run.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-s
    """
    done = compose(
        "exec", "-T", service, "sh", "-c", 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At -F "|" -f -', stdin=query
    )
    if done.returncode != 0:
        return None
    return [line.split("|") for line in done.stdout.splitlines() if line]


def account_count():
    """Return the number of rows in `accounts_account` in `auth-db`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    rows = psql("auth-db", "SELECT COUNT(*) FROM accounts_account;")
    assert rows is not None and len(rows) == 1, f"auth-db query failed: {rows!r}"
    return int(rows[0][0])


def clear_accounts():
    """Empty `accounts_account` in `auth-db` for tests that require an empty table.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    done = compose(
        "exec",
        "-T",
        "auth-db",
        "sh",
        "-c",
        'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "TRUNCATE TABLE accounts_account RESTART IDENTITY CASCADE;"',
    )
    assert done.returncode == 0, f"Given failed: could not truncate accounts_account: {explain(done)}"


def test_i131_ac1_create_account_rejects_invalid_username_or_email_before_reading_password():
    """I131-AC1: `create_account` with invalid input and empty stdin exits non-zero with one error line.

    No password is read from standard input when validation fails. If
    `create_account --help` advertises `--email`, an invalid email is also
    checked in the same way.

    Planted fault: `create_account` skips `Account.full_clean`, so invalid usernames and emails are saved.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    clear_accounts()
    assert account_count() == 0
    cases = [("bad name!", [])]
    help_out = manage("create_account", "--help")
    if "--email" in (help_out.stdout + help_out.stderr):
        cases.append(("valid_i131_user", ["--email", "not-an-email"]))

    for username, extra in cases:
        done = manage("create_account", username, "--role", "reader", *extra, stdin="")
        combined = done.stdout + done.stderr
        lines = [ln for ln in combined.splitlines() if ln.strip()]
        assert done.returncode != 0, f"invalid input {username!r} {extra!r} unexpectedly succeeded: {explain(done)}"
        assert len(lines) == 1, f"expected one plain error line, got {len(lines)}: {combined!r}"
        assert "Traceback" not in combined, f"unexpected traceback: {combined!r}"
        assert "password" not in combined.lower(), f"command attempted to read a password: {combined!r}"
        assert account_count() == 0, "invalid account was written to auth-db"


def test_i131_ac2_create_account_rejects_fullwidth_duplicate_with_plain_error():
    """I131-AC2: `create_account` with fullwidth `ａｌｉｃｅ` when `alice` exists fails with one error line.

    Empty stdin confirms no password is read before rejecting the NFKC-normalized
    duplicate, and `accounts_account` keeps only the original row.

    Planted fault: duplicate check runs before NFKC normalization, crashing with an integrity traceback.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    clear_accounts()
    make_account(role="reader", username="alice")
    assert account_count() == 1

    done = manage("create_account", "ａｌｉｃｅ", "--role", "reader", stdin="")
    combined = done.stdout + done.stderr
    lines = [ln for ln in combined.splitlines() if ln.strip()]
    assert done.returncode != 0, f"fullwidth duplicate unexpectedly succeeded: {explain(done)}"
    assert len(lines) == 1, f"expected one plain error line, got {len(lines)}: {combined!r}"
    assert "Traceback" not in combined and "IntegrityError" not in combined, f"unhandled traceback: {combined!r}"
    assert "password" not in combined.lower(), f"command attempted to read a password: {combined!r}"
    assert account_count() == 1, "duplicate account row was created"


def test_i131_ac3_missing_private_or_public_key_returns_503_and_logs_path():
    """I131-AC3: missing key file returns `503` JSON on login and refresh, hides the path, and logs it.

    Moves each key file temporarily inside `try ... finally` and restores it
    unconditionally in `finally` so the service and its keys remain intact even
    if an assertion fails.

    Planted fault: `load_private_key` or `load_public_key` raises an unhandled `OSError` and the endpoint answers `500`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    account = make_account(role="editor")
    _, refresh_token = login_tokens(account)

    for folder in (PRIVATE_KEY_DIR, PUBLIC_KEY_DIR):
        names = key_files(folder) or []
        assert len(names) == 1, f"expected one key file in {folder}, got {names!r}"
        key_path = f"{folder}/{names[0]}"
        backup_path = f"/tmp/i131-bak-{secrets.token_hex(4)}-{names[0]}"
        moved = compose("exec", "-T", "auth", "mv", key_path, backup_path)
        assert moved.returncode == 0, f"could not temporarily move {key_path}: {explain(moved)}"
        try:
            for endpoint, payload in (
                ("/api/token/", {"username": account.username, "password": account.password}),
                ("/api/token/refresh/", {"refresh": refresh_token}),
            ):
                reply = post(endpoint, payload)
                assert reply.status == 503, (
                    f"{endpoint} with missing {key_path} returned {reply.status}: {reply.body!r}"
                )
                body = reply.json()
                assert isinstance(body, dict), f"{endpoint} did not return JSON: {reply.body!r}"
                raw_text = reply.body.decode("utf-8", errors="replace")
                assert key_path not in raw_text, f"{endpoint} leaked key path in body: {raw_text!r}"
                assert "Traceback" not in raw_text, f"{endpoint} leaked traceback: {raw_text!r}"
            logs = compose("logs", "--tail", "40", "auth")
            log_text = logs.stdout + logs.stderr
            assert key_path in log_text, f"server log did not record unreadable path {key_path}"
        finally:
            restored = compose("exec", "-T", "auth", "mv", backup_path, key_path)
            assert restored.returncode == 0, f"failed to restore {key_path}: {explain(restored)}"

    login_tokens(account)


def test_i131_ac4_refresh_updates_role_on_both_access_and_refresh_tokens():
    """I131-AC4: after `set_role` to `reader`, refresh puts `reader` on both the new access and refresh tokens.

    Also verifies the new access token with `verify_access_token` and confirms
    the new refresh token is still refused by `verify_access_token` with
    `wrong_type`.

    Planted fault: rotation copies the old `role` claim onto the new refresh token.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    account = make_account(role="editor")
    _, old_refresh = login_tokens(account)
    demote = manage("set_role", account.username, "reader")
    assert demote.returncode == 0, f"set_role failed: {explain(demote)}"

    reply = refresh(old_refresh)
    assert reply.status == 200, f"refresh returned {reply.status}: {reply.body[:300]!r}"
    body = reply.json() or {}
    new_access = body.get("access")
    new_refresh = body.get("refresh")
    assert isinstance(new_access, str) and isinstance(new_refresh, str), body

    access_claims = payload_of(new_access) or {}
    refresh_claims = payload_of(new_refresh) or {}
    assert access_claims.get("role") == "reader", access_claims
    assert refresh_claims.get("role") == "reader", refresh_claims

    key = public_key()
    assert key, "public key missing"
    verdicts = verify([new_access, new_refresh], key)
    assert verdicts is not None and len(verdicts) == 2, verdicts
    assert verify_ok(verdicts[0])["role"] == "reader", verdicts[0]
    assert not verdicts[1]["ok"] and verdicts[1].get("reason") == "wrong_type", verdicts[1]


def test_i131_ac5_concurrent_refresh_allows_single_winner():
    """I131-AC5: 8 concurrent refresh calls behind a `Barrier` allow one `200` and seven `401`s for 20 rounds.

    Each round feeds the single winning `refresh` token into the next round;
    after all 20 rounds, the final `access` token passes `verify_access_token`
    and the final `refresh` token succeeds on a follow-up refresh.

    Planted fault: refresh blacklisting has no transaction lock, letting multiple concurrent refreshes succeed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    account = make_account(role="editor")
    current_access, current_refresh = login_tokens(account)

    for round_idx in range(20):
        barrier = threading.Barrier(8)
        results = [None] * 8

        def worker(idx, token, b=barrier, out=results):
            b.wait(timeout=15)
            out[idx] = try_request("POST", "/api/token/refresh/", payload={"refresh": token})

        threads = [threading.Thread(target=worker, args=(i, current_refresh)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)

        assert all(r is not None for r in results), f"round {round_idx}: some request got no HTTP answer: {results!r}"
        statuses = [r.status for r in results]
        winners = [r for r in results if r.status == 200]
        losers = [r for r in results if r.status == 401]
        assert len(winners) == 1 and len(losers) == 7, (
            f"round {round_idx}: expected one 200 and seven 401s, got {statuses}"
        )
        body = winners[0].json() or {}
        next_access = body.get("access")
        next_refresh = body.get("refresh")
        assert isinstance(next_access, str) and isinstance(next_refresh, str), f"round {round_idx}: {body!r}"
        assert next_refresh != current_refresh, f"round {round_idx}: refresh token did not rotate"
        current_access, current_refresh = next_access, next_refresh

    key = public_key()
    assert key, "public key missing"
    verdict = verify([current_access], key)
    assert verdict is not None and len(verdict) == 1, verdict
    assert verify_ok(verdict[0])["role"] == "editor", verdict[0]
    follow_up = refresh(current_refresh)
    assert follow_up.status == 200, f"final rotated refresh token failed: {follow_up.status} {follow_up.body[:200]!r}"


def overwrite_key_file(key_path, text):
    """Replace the content of one key file in the `auth` container with `text` (empty means an empty file).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    return compose("exec", "-T", "auth", "sh", "-c", 'printf "%s" "$1" > "$2"', "sh", text, key_path)


def auth_log_text():
    """Return everything the `auth` service has logged so far, as one string.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    logs = compose("logs", "--no-log-prefix", "auth")
    return logs.stdout + logs.stderr


def test_i131_ac6_empty_or_garbage_key_file_returns_503_and_logs_path_not_content():
    """I131-AC6: an empty or non-key private or public key file gives `503` JSON on login and refresh.

    The body shows no key path, no key content, and no traceback. The server
    log gains a line with the key path and never holds the content. Each key
    file is saved first and put back unconditionally in `finally`, so the keys
    stay intact even if an assertion fails.

    Planted fault: `load_private_key` or `load_public_key` only catches `OSError` and returns the empty or invalid text,
    so PyJWT raises `InvalidKeyError` and the endpoint answers `500`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    account = make_account(role="editor")
    _, refresh_token = login_tokens(account)
    marker = f"i131-not-a-key-{secrets.token_hex(8)}"

    for folder in (PRIVATE_KEY_DIR, PUBLIC_KEY_DIR):
        names = key_files(folder) or []
        assert len(names) == 1, f"expected one key file in {folder}, got {names!r}"
        key_path = f"{folder}/{names[0]}"
        for label, content in (("empty", ""), ("garbage", marker)):
            backup_path = f"/tmp/i131-ac6-bak-{secrets.token_hex(4)}"
            saved = compose("exec", "-T", "auth", "cp", "-p", key_path, backup_path)
            assert saved.returncode == 0, f"could not save {key_path}: {explain(saved)}"
            try:
                written = overwrite_key_file(key_path, content)
                assert written.returncode == 0, f"could not overwrite {key_path}: {explain(written)}"
                seen = compose("exec", "-T", "auth", "cat", key_path)
                assert seen.stdout == content, f"{key_path} does not hold the planted {label} content"
                before = auth_log_text().count(key_path)
                for endpoint, payload in (
                    ("/api/token/", {"username": account.username, "password": account.password}),
                    ("/api/token/refresh/", {"refresh": refresh_token}),
                ):
                    reply = post(endpoint, payload)
                    assert reply.status == 503, (
                        f"{endpoint} with {label} {key_path} returned {reply.status}: {reply.body!r}"
                    )
                    assert isinstance(reply.json(), dict), f"{endpoint} did not return JSON: {reply.body!r}"
                    raw_text = reply.body.decode("utf-8", errors="replace")
                    assert key_path not in raw_text, f"{endpoint} leaked key path in body: {raw_text!r}"
                    assert names[0] not in raw_text, f"{endpoint} leaked key file name in body: {raw_text!r}"
                    assert marker not in raw_text, f"{endpoint} leaked key content in body: {raw_text!r}"
                    assert "Traceback" not in raw_text, f"{endpoint} leaked traceback: {raw_text!r}"
                after_text = auth_log_text()
                assert after_text.count(key_path) > before, f"server log did not record the {label} key path {key_path}"
                assert marker not in after_text, f"server log holds the key content of {key_path}"
            finally:
                restored = compose("exec", "-T", "auth", "mv", backup_path, key_path)
                assert restored.returncode == 0, f"failed to restore {key_path}: {explain(restored)}"

    login_tokens(account)
