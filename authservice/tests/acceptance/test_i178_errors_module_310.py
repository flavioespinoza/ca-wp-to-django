"""Acceptance tests for module 310, the auth half of four holes (issue #178, batch B2).

Hole 14: an account set inactive and then active again got its old sessions
back. Hole 17: with the auth database down, login answered an HTML `500`.
Hole 23: no `500` was written to the log. Hole 42: JSON nested thousands deep
was a `500` at both endpoints, for a caller with no account.

The answers with no database come from a throwaway `auth` container whose
database address refuses connections, so the stack's own database keeps
running. The helpers are those of `test_i178_module_310.py`.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
"""

import http.client
import json
import threading
import time
import uuid
from urllib.parse import urlsplit

import pytest
from test_i178_module_310 import (
    AUTH_URL,
    compose,
    explain,
    make_account,
    manage,
    new_password,
    refresh,
    run,
    session_of,
    try_request,
)

START_LIMIT_SECONDS = 60
LOGIN_PATH = "/api/token/"
REFRESH_PATH = "/api/token/refresh/"


class DeadDatabaseAuth:
    """A throwaway `auth` container with no database behind it: its address and its log.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    def __init__(self, name, port):
        """Keep the container's name and the host port it is published on.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        self.name = name
        self.port = port

    def ask(self, method, path, payload=None):
        """Send one request, its payload as JSON, and return status, content type, and body text.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
        """
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15.0)
        headers = {"Host": "localhost", "Content-Type": "application/json"}
        try:
            conn.request(method, path, body=None if payload is None else json.dumps(payload), headers=headers)
            resp = conn.getresponse()
            return resp.status, resp.getheader("Content-Type", ""), resp.read().decode()
        finally:
            conn.close()

    def log(self):
        """Return everything the container has written so far.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        done = run(["docker", "logs", self.name])
        return done.stdout + done.stderr


@pytest.fixture(scope="module")
def dead_database_auth():
    """Serve the auth service with a database address that refuses connections; remove the container after.

    The entrypoint is skipped because it migrates first, which needs a
    database. The keys are the stack's own, from the two key volumes.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    name = f"ca178-t-auth-{uuid.uuid4().hex[:8]}"
    command = ["run", "-d", "--no-deps", "--name", name, "-p", "127.0.0.1::8001", "-e", "AUTH_DB_HOST=127.0.0.1"]
    command += ["--entrypoint", "gunicorn", "auth", "config.wsgi:application"]
    started = compose(*command, "--bind", "0.0.0.0:8001", "--no-control-socket")
    try:
        assert started.returncode == 0, f"the container did not start: {explain(started)}"
        published = run(["docker", "port", name, "8001/tcp"]).stdout.split()
        assert published, "the container publishes no port"
        service = DeadDatabaseAuth(name, int(published[0].rsplit(":", 1)[1]))
        deadline = time.monotonic() + START_LIMIT_SECONDS
        while True:
            try:
                assert service.ask("GET", "/healthz/")[0] == 503, "Given failed: the database answers"
                break
            except (OSError, http.client.HTTPException):
                assert time.monotonic() < deadline, f"no answer: {service.log()[-800:]}"
                time.sleep(0.5)
        yield service
    finally:
        run(["docker", "rm", "-f", name])


def test_i178_hole14_an_account_made_active_again_does_not_get_its_old_sessions_back():
    """After `set_active false` and then `true`, every session from before is still `401`, and a new login works.

    Four threads log in without a pause while the account is set inactive, so
    a login that is under way at that moment is covered too.

    Planted fault: `set_active false` only sets the flag, so the refresh tokens work again with the account.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    account = make_account()
    sessions = [session_of(account)]
    stop = threading.Event()

    def keep_logging_in():
        """Log in again and again, keeping every refresh token, until a login fails or the test says stop.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
        """
        while not stop.is_set():
            payload = {"username": account.username, "password": account.password}
            reply = try_request("POST", LOGIN_PATH, payload=payload)
            if reply is None or reply.status != 200:
                return
            sessions.append(reply.json()["refresh"])

    threads = [threading.Thread(target=keep_logging_in) for _ in range(4)]
    for thread in threads:
        thread.start()
    try:
        deadline = time.monotonic() + 30
        while len(sessions) < 5 and time.monotonic() < deadline:
            time.sleep(0.05)
        done = manage("set_active", account.username, "false")
        assert done.returncode == 0, explain(done)
    finally:
        stop.set()
        for thread in threads:
            thread.join(timeout=60)
    assert len(sessions) >= 5, f"Given failed: {len(sessions)} sessions"

    done = manage("set_active", account.username, "true")
    assert done.returncode == 0, explain(done)
    alive = [token for token in sessions if refresh(token).status != 401]
    assert alive == [], f"{len(alive)} of {len(sessions)} sessions from before came back"
    assert refresh(session_of(account)).status == 200, "a session opened after that does not refresh"


def test_i178_hole17_and_hole23_a_database_that_is_down_is_a_json_503_and_is_logged(dead_database_auth):
    """With no database, login and refresh answer one JSON `503`, and the log says where, not what was sent.

    The right password, a wrong one, and a real refresh token all get the same
    body. The log has the path, the error's class, and the code lines, and no
    password, token, or username.

    Planted fault: the framework's HTML `500` answers, and `django.request` only mails the admins, so nothing is logged.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    account = make_account()
    token, wrong = session_of(account), new_password()
    answers = {
        "right password": (LOGIN_PATH, {"username": account.username, "password": account.password}),
        "wrong password": (LOGIN_PATH, {"username": account.username, "password": wrong}),
        "refresh": (REFRESH_PATH, {"refresh": token}),
    }
    for label, (path, payload) in answers.items():
        status, kind, body = dead_database_auth.ask("POST", path, payload)
        assert status == 503, f"{label}: {status} {body[:200]!r}"
        assert kind.startswith("application/json"), f"{label}: {kind}"
        assert json.loads(body) == {"detail": "The auth service cannot reach its database right now."}, body

    log = dead_database_auth.log()
    for wanted in (f"{LOGIN_PATH}\n", f"{REFRESH_PATH}\n", "OperationalError", "serializers.py"):
        assert wanted in log, f"{wanted!r} is not in the log: {log[-800:]!r}"
    for secret in (account.password, wrong, token, token.rsplit(".", 1)[1], account.username):
        assert secret not in log, "the log holds something the caller sent"


# An error whose message repeats the request, as a database error repeats a refused row.
PROBE = """
import json, os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.conf import settings
from django.test import Client
from accounts.serializers import LoginSerializer
def broken(self, attrs):
    try:
        raise ValueError("inner " + attrs["password"])
    except ValueError as exc:
        raise RuntimeError("outer " + attrs["username"] + settings.SECRET_KEY) from exc
LoginSerializer.validate = broken
body = json.dumps({"username": "name-marker", "password": "password-marker"})
client = Client(raise_request_exception=False)
resp = client.post("/api/token/", body, content_type="application/json", HTTP_HOST="localhost")
print(json.dumps({"status": resp.status_code, "type": resp["Content-Type"], "body": resp.content.decode()}))
"""


def test_i178_hole23_a_500_is_logged_without_its_message_and_answered_as_json():
    """An unhandled error at login is logged by class and code lines, without its message, and answered as JSON.

    Planted fault: nothing is logged, or the traceback is printed with the message, which here repeats the password.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    done = compose("exec", "-T", "auth", "python", "-c", PROBE)
    assert "RuntimeError" in done.stderr and "ValueError" in done.stderr, f"not logged: {done.stderr[-600:]!r}"
    assert "/api/token/" in done.stderr and "in broken" in done.stderr, done.stderr[-600:]
    for marker in ("name-marker", "password-marker"):
        assert marker not in done.stderr, f"the log holds {marker!r}"
    assert done.returncode == 0, explain(done)
    answer = json.loads(done.stdout)
    assert answer["type"].startswith("application/json"), answer
    assert (answer["status"], json.loads(answer["body"])) == (500, {"detail": "Server error."}), answer


def test_i178_hole17_a_request_the_framework_refuses_is_a_json_400():
    """A `400` raised before the view, here for an unknown host, is JSON with one fixed text.

    Planted fault: no `handler400` is set, so the framework's HTML page answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    script = (
        "import http.client; c = http.client.HTTPConnection('127.0.0.1', 8001, timeout=15); "
        "c.request('POST', '/api/token/', body='{}', headers={'Host': 'evil.example'}); r = c.getresponse(); "
        "print(r.status, r.getheader('Content-Type')); print(r.read().decode())"
    )
    done = compose("exec", "-T", "auth", "python", "-c", script)
    assert done.returncode == 0, explain(done)
    first, body = done.stdout.strip().split("\n", 1)
    assert first.startswith("400 application/json"), done.stdout[:300]
    assert json.loads(body) == {"detail": "Bad request."}, body


def post_text(path, text):
    """POST a body that is already JSON text, which Python's own writer could not nest this deep; return the reply.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    parts = urlsplit(AUTH_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=30.0)
    try:
        conn.request("POST", path, body=text, headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        return resp.status, resp.read()
    finally:
        conn.close()


@pytest.mark.parametrize("path", [LOGIN_PATH, REFRESH_PATH])
def test_i178_hole42_deeply_nested_json_is_a_400(path):
    """A body nested 100,000 deep, whole or in a field, answers `400` as JSON at both endpoints, as the main app does.

    Planted fault: the framework's own JSON parser is used, which lets Python's `RecursionError` through as a `500`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    depth = 100_000
    for opening, closing in (("[", "]"), ('{"a":', "}"), ("[", "")):
        nested = opening * depth + "1" + closing * depth
        for body in (nested, f'{{"username": {nested}, "password": "x", "refresh": {nested}}}'):
            status, answer = post_text(path, body)
            assert status == 400, f"{opening}...{closing} answered {status}: {answer[:200]!r}"
            assert json.loads(answer) == {"detail": "JSON parse error - nested too deeply"}, answer[:200]
