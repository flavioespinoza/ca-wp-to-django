"""Acceptance tests for module 310, the auth service (issue #34).

Each test checks one criterion, I34-AC1 to I34-AC18, from outside, using only
what rule A of the spec allows: the two endpoints over HTTP, the operator
commands through `docker compose exec`, the public key read from its volume,
and the shared library's `verify_access_token`. Where a criterion's When step
names something more (listing tables, starting the image with no volume,
searching the tracked files, listing packages, building the image), the test
does what that step names. Nothing here imports from `authservice/`.

The verifier runs inside module 300's own `core` image, where the shared
library and its pinned packages are installed from ready-built wheels, so the
token is checked by the library exactly as a service would install it.

The compose project name is never written here: export `COMPOSE_PROJECT_NAME`
in the shell that runs the tests when more than one stack shares the machine.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
"""

import base64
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

AUTH_URL = os.environ.get("AUTH_URL", "http://localhost:8001")
ISSUER = os.environ.get("AUTH_TOKEN_ISSUER", "auth-service")
AUDIENCE = os.environ.get("AUTH_TOKEN_AUDIENCE", "brands-api")
REPO_ROOT = Path(__file__).resolve().parents[3]
START_LIMIT_SECONDS = 60
PUBLIC_KEY_DIR = "/keys/public"
PRIVATE_KEY_DIR = "/keys/private"
NINE_CLAIMS = {"sub", "role", "token_type", "ver", "iss", "aud", "iat", "exp", "jti"}
PEM_BEGIN = "-----" + "BEGIN "
PUBLIC_PEM_HEADER = PEM_BEGIN + "PUBLIC KEY-----"
PRIVATE_WORDS = "PRIVATE" + " KEY"
UNMATCHED_PIN = "99.0.0"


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

    `http.client` follows no redirect and adds no package to the test
    requirements. A payload is sent as JSON, the only body the contract takes.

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


def wait_for_health(limit=START_LIMIT_SECONDS):
    """Poll `/healthz/` until it answers 200 or the limit passes; return the last reply.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    deadline = time.monotonic() + limit
    reply = None
    while time.monotonic() < deadline:
        reply = try_request("GET", "/healthz/", timeout=5.0)
        if reply is not None and reply.status == 200:
            return reply
        time.sleep(1)
    return reply


def run(args, *, stdin=None, cwd=REPO_ROOT, timeout=600):
    """Run a command and return the finished process; never raises on a non-zero exit.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules-for-the-build
    """
    try:
        return subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=timeout)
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


def make_account(role="editor"):
    """Make an account with `create_account`, the password on standard input; assert it worked.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
    """
    username = f"i34-{secrets.token_hex(5)}"
    password = f"Pw-{secrets.token_urlsafe(18)}"
    done = manage("create_account", username, "--role", role, stdin=password + "\n")
    assert done.returncode == 0, f"Given failed: create_account did not run: {explain(done)}"
    printed = uuid_in(done.stdout)
    assert printed is not None, f"Given failed: create_account printed no uuid: {done.stdout[-300:]!r}"
    return Account(username, password, printed)


def login(account, password=None):
    """Call `POST /api/token/` with the account's name and a password.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    return post("/api/token/", {"username": account.username, "password": password or account.password})


def login_tokens(account):
    """Log in and return the access and refresh tokens; assert the login gave both.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    reply = login(account)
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


COLUMNS_QUERY = "select table_name, column_name from information_schema.columns where table_schema = 'public';\n"


def tables_with_columns(rows):
    """Group `(table, column)` rows into a mapping of table name to its set of column names.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-s
    """
    tables = {}
    for table, column in rows:
        tables.setdefault(table, set()).add(column)
    return tables


def auth_image():
    """Build the `auth` image from the working tree and return its name, or None when it does not build.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
    """
    config = compose("config", "--format", "json")
    if config.returncode != 0:
        return None
    services = json.loads(config.stdout).get("services", {})
    if "auth" not in services:
        return None
    if compose("build", "-q", "auth").returncode != 0:
        return None
    return services["auth"].get("image") or f"{json.loads(config.stdout)['name']}-auth"


def test_i34_ac1_healthz_answers_ok_from_the_host_within_60_seconds():
    """I34-AC1: with the stack up, `GET /healthz/` on port 8001 answers 200 with ok and ok within 60 seconds.

    Planted fault: the app server is started with no bind address.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
    """
    reply = wait_for_health()
    assert reply is not None, f"no HTTP answer from {AUTH_URL}/healthz/ within {START_LIMIT_SECONDS} seconds"
    assert reply.status == 200, f"status {reply.status}"
    body = reply.json() or {}
    assert body.get("status") == "ok"
    assert body.get("database") == "ok"


def test_i34_ac2_accounts_live_in_auth_db_and_nowhere_in_web_db():
    """I34-AC2: the account table is in `auth-db`, and no table of `web-db` holds an account, a password, or a role.

    Planted fault: the auth service is pointed at `web-db`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-s
    """
    editor = make_account()
    auth_rows = psql("auth-db", COLUMNS_QUERY)
    assert auth_rows is not None, "the tables of auth-db could not be listed"
    auth_tables = tables_with_columns(auth_rows)
    account_tables = [t for t, cols in auth_tables.items() if {"username", "password", "role"} <= cols]
    assert len(account_tables) == 1, f"auth-db tables with username, password, and role: {account_tables}"
    found = psql("auth-db", f"select count(*) from {account_tables[0]} where username = '{editor.username}';\n")
    assert found == [["1"]], f"the editor's row in auth-db: {found}"

    web_rows = psql("web-db", COLUMNS_QUERY)
    assert web_rows is not None, "the tables of web-db could not be listed"
    web_tables = tables_with_columns(web_rows)
    assert web_tables, "web-db has no tables at all; the main app's database is not the one listed"
    for table, cols in web_tables.items():
        assert "account" not in table and "user" not in table, f"web-db holds the table {table}"
        assert not cols & {"username", "password", "role"}, f"web-db table {table} holds {sorted(cols)}"


def test_i34_ac3_login_gives_an_access_token_the_library_accepts_as_editor():
    """I34-AC3: the right name and password give 200, and `access` passes the verifier with the role editor.

    Planted fault: tokens are signed with HS256 and the project's secret key, the package's default.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
    """
    editor = make_account()
    access, _ = login_tokens(editor)
    verdicts = verify([access], public_key())
    assert verdicts is not None, "the verifier did not run"
    claims = verify_ok(verdicts[0])
    assert claims["role"] == "editor"


def test_i34_ac4_access_token_holds_exactly_the_nine_claims_for_300_seconds():
    """I34-AC4: an access token's payload holds exactly the nine claims, and `exp` minus `iat` is 300.

    Planted fault: the package's default claim `user_id` is left in.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
    """
    editor = make_account()
    access, _ = login_tokens(editor)
    payload = payload_of(access)
    assert payload is not None, "the access token is not a JWT"
    assert set(payload) == NINE_CLAIMS, f"claims {sorted(payload)}"
    assert payload["exp"] - payload["iat"] == 300


def test_i34_ac5_subject_is_the_uuid_create_account_printed():
    """I34-AC5: of two accounts made one after the other, the second's `sub` is the uuid `create_account` printed.

    Planted fault: the subject is the row's own id.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """
    make_account(role="reader")
    second = make_account(role="reader")
    access, _ = login_tokens(second)
    payload = payload_of(access) or {}
    assert payload.get("sub") == second.uuid, f"sub {payload.get('sub')!r}, printed uuid {second.uuid!r}"
    assert payload.get("sub") != "2"


def test_i34_ac6_wrong_password_and_unknown_name_get_the_same_401():
    """I34-AC6: a wrong password and a name no account has both answer 401 with the same body.

    Planted fault: an unknown name gets a message of its own.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
    """
    editor = make_account()
    wrong = login(editor, password=editor.password + "-wrong")
    unknown = post("/api/token/", {"username": f"nobody-{secrets.token_hex(6)}", "password": editor.password})
    assert wrong.status == 401, f"wrong password gave {wrong.status}"
    assert unknown.status == 401, f"unknown name gave {unknown.status}"
    assert wrong.body == unknown.body, f"{wrong.body!r} != {unknown.body!r}"


def test_i34_ac7_inactive_account_gets_the_same_401_at_login():
    """I34-AC7: an editor set inactive gets 401 with the right password, with the body of any failed login.

    Planted fault: the active flag is not checked at login.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
    """
    editor = make_account()
    done = manage("set_active", editor.username, "false")
    assert done.returncode == 0, f"Given failed: {explain(done)}"
    inactive = login(editor)
    failed = login(editor, password=editor.password + "-wrong")
    assert inactive.status == 401, f"inactive login gave {inactive.status}"
    assert inactive.body == failed.body, f"{inactive.body!r} != {failed.body!r}"


def test_i34_ac8_login_with_no_password_field_gets_400():
    """I34-AC8: a login with the `password` field left out answers 400.

    Planted fault: a missing field is not handled and the answer is 500.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    reply = post("/api/token/", {"username": f"nobody-{secrets.token_hex(6)}"})
    assert reply.status == 400, f"status {reply.status}: {reply.body[:200]!r}"


def test_i34_ac9_refresh_gives_a_new_access_and_a_new_refresh():
    """I34-AC9: a refresh answers 200, the new access passes the verifier, and the new refresh differs.

    Planted fault: rotation is off, the package's default, so no new refresh token is given.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
    """
    editor = make_account()
    _, old_refresh = login_tokens(editor)
    reply = refresh(old_refresh)
    assert reply.status == 200, f"refresh gave {reply.status}: {reply.body[:200]!r}"
    body = reply.json() or {}
    assert isinstance(body.get("refresh"), str), f"no new refresh token: {sorted(body)}"
    assert body["refresh"] != old_refresh
    verdicts = verify([body.get("access")], public_key())
    assert verdicts is not None, "the verifier did not run"
    verify_ok(verdicts[0])


def test_i34_ac10_a_used_refresh_token_is_refused():
    """I34-AC10: a refresh token used once answers 401 when used again.

    Planted fault: the blacklist is not installed, so a used token is accepted.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
    """
    editor = make_account()
    _, used = login_tokens(editor)
    first = refresh(used)
    assert first.status == 200, f"Given failed: the first refresh gave {first.status}"
    again = refresh(used)
    assert again.status == 401, f"the used token gave {again.status}"


def test_i34_ac11_refresh_reads_the_role_again():
    """I34-AC11: an editor given the role reader after login gets an access token with the role reader on refresh.

    Planted fault: the role is copied from the old token.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
    """
    editor = make_account()
    _, old_refresh = login_tokens(editor)
    done = manage("set_role", editor.username, "reader")
    assert done.returncode == 0, f"Given failed: {explain(done)}"
    reply = refresh(old_refresh)
    assert reply.status == 200, f"refresh gave {reply.status}"
    verdicts = verify([(reply.json() or {}).get("access")], public_key())
    assert verdicts is not None, "the verifier did not run"
    assert verify_ok(verdicts[0])["role"] == "reader"


def test_i34_ac12_refresh_refuses_an_account_set_inactive():
    """I34-AC12: an editor set inactive after login gets 401 on refresh.

    Planted fault: the account is not read again on refresh.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
    """
    editor = make_account()
    _, old_refresh = login_tokens(editor)
    done = manage("set_active", editor.username, "false")
    assert done.returncode == 0, f"Given failed: {explain(done)}"
    reply = refresh(old_refresh)
    assert reply.status == 401, f"refresh gave {reply.status}"


def test_i34_ac13_an_access_token_is_refused_as_a_refresh_token():
    """I34-AC13: an access token sent as `refresh` answers 401.

    Planted fault: the refresh endpoint does not check the token type.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    editor = make_account()
    access, _ = login_tokens(editor)
    reply = refresh(access)
    assert reply.status == 401, f"refresh with an access token gave {reply.status}"


def test_i34_ac14_a_refresh_token_is_refused_by_the_verifier_as_wrong_type():
    """I34-AC14: a refresh token given to `verify_access_token` is refused with the reason `wrong_type`.

    Planted fault: the refresh token is issued with the token type `access`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    editor = make_account()
    _, refresh_token = login_tokens(editor)
    verdicts = verify([refresh_token], public_key())
    assert verdicts is not None, "the verifier did not run"
    assert verdicts[0] == {"ok": False, "reason": "wrong_type"}, f"verdict {verdicts[0]}"


def test_i34_ac15_the_shared_key_volume_holds_one_public_key_and_nothing_private():
    """I34-AC15: the shared key volume holds one file, it begins with the public key header, and none says private key.

    Planted fault: the private key is written to the shared volume as well.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    names = key_files(PUBLIC_KEY_DIR)
    assert names is not None, f"{PUBLIC_KEY_DIR} could not be listed"
    texts = {name: read_key_file(PUBLIC_KEY_DIR, name) for name in names}
    for name, text in texts.items():
        assert PRIVATE_WORDS not in text, f"{name} in the shared key volume holds a private key"
    assert len(names) == 1, f"files in the shared key volume: {names}"
    assert texts[names[0]].startswith(PUBLIC_PEM_HEADER), f"{names[0]} begins {texts[names[0]][:40]!r}"


def test_i34_ac16_no_key_in_the_image_or_the_repository():
    """I34-AC16: the image started with no volume has empty key folders, and no tracked file is a key file.

    Planted fault: the key pair is made while the image is built.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    image = auth_image()
    assert image is not None, "the auth image did not build"
    listing = run(
        ["docker", "run", "--rm", "--entrypoint", "sh", image, "-c", f"ls -A {PRIVATE_KEY_DIR} {PUBLIC_KEY_DIR}"]
    )
    assert listing.returncode == 0, f"the key folders of the image could not be listed: {explain(listing)}"
    in_image = [line for line in listing.stdout.splitlines() if line and not line.endswith(":")]
    assert in_image == [], f"key files in the image: {in_image}"

    tracked = run(["git", "ls-files", "-z"])
    assert tracked.returncode == 0, explain(tracked)
    key_like = []
    for name in tracked.stdout.split("\0"):
        if not name:
            continue
        if name.endswith((".pem", ".key")):
            key_like.append(name)
            continue
        path = REPO_ROOT / name
        if not path.is_file():
            continue
        text = path.read_text(errors="replace")
        for line in text.splitlines():
            if line.startswith(PEM_BEGIN) and line.rstrip().endswith("KEY-----"):
                key_like.append(name)
                break
    assert key_like == [], f"tracked key files: {key_like}"


def test_i34_ac17_rotate_keys_kills_old_tokens_and_signs_with_the_new_key():
    """I34-AC17: after `rotate_keys`, the old token is refused with `bad_signature` and a new login's token passes.

    Planted fault: the service goes on signing with the key it loaded at start.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    editor = make_account()
    old_access, _ = login_tokens(editor)
    done = manage("rotate_keys")
    assert done.returncode == 0, f"rotate_keys did not run: {explain(done)}"
    new_access, _ = login_tokens(editor)
    verdicts = verify([old_access, new_access], public_key())
    assert verdicts is not None, "the verifier did not run"
    assert verdicts[0] == {"ok": False, "reason": "bad_signature"}, f"old token verdict {verdicts[0]}"
    assert verify_ok(verdicts[1])["role"] == "editor"


def test_i34_ac18_the_image_holds_the_pinned_library_and_a_wrong_pin_fails_the_build(tmp_path):
    """I34-AC18: the image has `service-auth` at the pinned version, and a pin the wheel is not fails the build.

    The second build runs on a copy of the build context in a temporary folder,
    so no tracked file is changed.

    Planted fault: the requirements file names the library with no version.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
    """
    requirements = REPO_ROOT / "authservice" / "requirements.txt"
    lines = requirements.read_text().splitlines() if requirements.is_file() else []
    pins = [line.strip() for line in lines if line.strip().lower().startswith("service-auth")]
    assert len(pins) == 1 and "==" in pins[0], f"service-auth lines in authservice/requirements.txt: {pins}"
    pinned = pins[0].split("==", 1)[1].strip()

    image = auth_image()
    assert image is not None, "the auth image did not build"
    listed = run(["docker", "run", "--rm", "--entrypoint", "pip", image, "list", "--format=freeze"])
    assert listed.returncode == 0, explain(listed)
    installed = [line for line in listed.stdout.splitlines() if line.lower().startswith("service-auth==")]
    assert installed == [f"service-auth=={pinned}"], f"installed: {installed}, pinned: {pinned}"

    tracked = run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "authservice", "shared"])
    assert tracked.returncode == 0, explain(tracked)
    for name in tracked.stdout.split("\0"):
        if not name or not (REPO_ROOT / name).is_file():
            continue
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / name, target)
    copied = tmp_path / "authservice" / "requirements.txt"
    copied.write_text(copied.read_text().replace(pins[0], f"service-auth=={UNMATCHED_PIN}"))
    build = run(["docker", "build", "--progress=plain", "-f", "authservice/Dockerfile", str(tmp_path)], cwd=tmp_path)
    assert build.returncode != 0, "the image built with a pin the wheel is not"
    said = build.stdout + build.stderr
    assert f"service-auth=={UNMATCHED_PIN}" in said, f"the build failed elsewhere: {explain(build)}"
