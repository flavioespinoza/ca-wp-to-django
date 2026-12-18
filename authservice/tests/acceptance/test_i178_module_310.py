"""Acceptance tests for module 310, sessions and unusable keys (issue #178, batch B2, holes 14 and 15).

Hole 14: a password change left every refresh token alive, so a stolen session
outlived the new password. Hole 15: with a key file the service cannot use, a
right password got `503` and a wrong one `401`, so login told the two apart.

Like the module's other tests, these work from outside, with what build rule A
of module spec 310 allows: the two endpoints over HTTP, the operator commands
through `docker compose exec`, and the key volumes. Nothing here imports from
`authservice/`.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
"""

import http.client
import json
import os
import secrets
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

AUTH_URL = os.environ.get("AUTH_URL", "http://localhost:8001")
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


def key_files(folder):
    """List the files in one of the auth service's key folders, through the `auth` container.

    Returns None when the folder cannot be listed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    done = compose("exec", "-T", "auth", "ls", "-A", folder)
    if done.returncode != 0:
        return None
    return [name for name in done.stdout.split() if name]


def overwrite_key_file(key_path, text):
    """Replace the content of one key file in the `auth` container with `text` (empty means an empty file).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#acceptance-criteria
    """
    return compose("exec", "-T", "auth", "sh", "-c", 'printf "%s" "$1" > "$2"', "sh", text, key_path)


@dataclass
class Account:
    """An account a test made with `create_account`: its name and its password.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    username: str
    password: str


def new_password():
    """Return a fresh random password that Django's password validators accept.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    return f"Pw-{secrets.token_urlsafe(18)}"


def make_account():
    """Make an editor with `create_account`, the password on standard input; assert it worked.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    account = Account(f"i178-{secrets.token_hex(5)}", new_password())
    done = manage("create_account", account.username, "--role", "editor", stdin=account.password + "\n")
    assert done.returncode == 0, f"Given failed: create_account did not run: {explain(done)}"
    return account


def set_password(account):
    """Give the account a new password with `set_password`, and keep the new one in `account`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    password = new_password()
    done = manage("set_password", account.username, stdin=password + "\n")
    assert done.returncode == 0, f"set_password did not run: {explain(done)}"
    account.password = password


def login(username, password):
    """Call `POST /api/token/` and return the reply.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    return post("/api/token/", {"username": username, "password": password})


def session_of(account):
    """Log in and return the refresh token of the new session; assert the login worked.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    reply = login(account.username, account.password)
    assert reply.status == 200, f"login gave {reply.status}: {reply.body[:300]!r}"
    return reply.json()["refresh"]


def refresh(token):
    """Call `POST /api/token/refresh/` with a token as `refresh`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    return post("/api/token/refresh/", {"refresh": token})


def test_i178_hole14_a_password_change_ends_every_earlier_session():
    """Two sessions of one account, one of them already refreshed once, both get `401` after `set_password`.

    The new password opens a session that refreshes, and another account's
    session is left alone.

    Planted fault: `set_password` saves the new hash and leaves the outstanding refresh tokens as they are.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    account, bystander = make_account(), make_account()
    untouched = session_of(account)
    rotated = refresh(session_of(account)).json()["refresh"]
    others = session_of(bystander)

    set_password(account)

    statuses = {"untouched": refresh(untouched).status, "rotated": refresh(rotated).status}
    assert statuses == {"untouched": 401, "rotated": 401}, f"sessions older than the new password: {statuses}"
    assert refresh(session_of(account)).status == 200, "a session opened with the new password does not refresh"
    assert refresh(others).status == 200, "another account's session was ended too"


def test_i178_hole14_no_session_slips_through_while_the_password_changes():
    """Refreshes and logins that run while `set_password` runs leave no session that still refreshes after it.

    One thread trades a refresh token for the next without a pause, and four
    log in with the old password without a pause, from before the command
    starts until after it ends. Every refresh token they were given is then
    tried once.

    Planted fault: the sessions are ended with no lock on the account, so a login or a refresh that is
    under way at that moment writes its new refresh token after the old ones were ended.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    for _ in range(3):
        account = make_account()
        old_password = account.password
        stop = threading.Event()
        chain = [session_of(account)]
        logins = []

        def keep_refreshing(tokens=chain, stop=stop):
            while not stop.is_set():
                reply = try_request("POST", "/api/token/refresh/", payload={"refresh": tokens[-1]})
                if reply is None or reply.status != 200:
                    return
                tokens.append(reply.json()["refresh"])

        def keep_logging_in(name=account.username, password=old_password, tokens=logins, stop=stop):
            while not stop.is_set():
                reply = try_request("POST", "/api/token/", payload={"username": name, "password": password})
                if reply is None or reply.status != 200:
                    return
                tokens.append(reply.json()["refresh"])

        threads = [threading.Thread(target=keep_refreshing)]
        threads += [threading.Thread(target=keep_logging_in) for _ in range(4)]
        for thread in threads:
            thread.start()
        try:
            deadline = time.monotonic() + 30
            while (len(chain) < 3 or len(logins) < 4) and time.monotonic() < deadline:
                time.sleep(0.05)
            assert len(chain) >= 3 and len(logins) >= 4, f"Given failed: {len(chain)} and {len(logins)} sessions"
            set_password(account)
        finally:
            stop.set()
            for thread in threads:
                thread.join(timeout=60)

        assert login(account.username, old_password).status == 401, "the old password still logs in"
        alive = [
            name
            for name, tokens in (("refresh", chain[-1:]), ("login", logins))
            for token in tokens
            if refresh(token).status != 401
        ]
        assert alive == [], f"{len(alive)} sessions outlived the password change, from: {sorted(set(alive))}"


def test_i178_hole15_unusable_keys_do_not_tell_a_right_password_from_a_wrong_one():
    """With either key file missing, empty, or not a key, all three logins get the same status and body: `503`.

    The three are the right password, a wrong one, and a name no account has.
    Each key file is saved first and put back in `finally`.

    Planted fault: the keys are first read when the tokens are signed, after the password was checked.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    account = make_account()
    attempts = {
        "right password": (account.username, account.password),
        "wrong password": (account.username, new_password()),
        "unknown name": (f"i178-{secrets.token_hex(5)}", new_password()),
    }
    for folder in (PRIVATE_KEY_DIR, PUBLIC_KEY_DIR):
        names = key_files(folder) or []
        assert len(names) == 1, f"expected one key file in {folder}, got {names!r}"
        key_path = f"{folder}/{names[0]}"
        for label, content in (("missing", None), ("empty", ""), ("garbage", "i178-not-a-key")):
            backup_path = f"/tmp/i178-bak-{secrets.token_hex(4)}"
            saved = compose("exec", "-T", "auth", "cp", "-p", key_path, backup_path)
            assert saved.returncode == 0, f"could not save {key_path}: {explain(saved)}"
            try:
                if content is None:
                    planted = compose("exec", "-T", "auth", "rm", key_path)
                else:
                    planted = overwrite_key_file(key_path, content)
                assert planted.returncode == 0, f"could not plant {label} {key_path}: {explain(planted)}"
                replies = {name: login(*attempt) for name, attempt in attempts.items()}
                statuses = {name: reply.status for name, reply in replies.items()}
                assert set(statuses.values()) == {503}, f"{label} {key_path}: {statuses}"
                assert len({reply.body for reply in replies.values()}) == 1, f"{label} {key_path}: {replies}"
            finally:
                restored = compose("exec", "-T", "auth", "mv", backup_path, key_path)
                assert restored.returncode == 0, f"failed to restore {key_path}: {explain(restored)}"

    assert login(*attempts["right password"]).status == 200
    assert login(*attempts["wrong password"]).status == 401
