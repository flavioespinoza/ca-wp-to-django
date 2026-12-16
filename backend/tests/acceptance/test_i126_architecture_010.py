"""Acceptance tests for architecture spec 010, deploy security headers (issue #126).

Each test checks one criterion, I126-AC1 to I126-AC7, or one MUST of the spec,
for both services, from outside. A test starts a throwaway container of the
service with `docker compose run`, with the variables it needs, and asks it
over plain HTTP; or it runs `manage.py` (`check --deploy`, `check`, `shell`)
in a throwaway container with the variables set; or it reads the repository's
files. Nothing here imports from `backend/`, `authservice/`, or their settings.

The stack is never brought up as a whole. A container name starts with
`ca126-t-` and only such a container is ever removed, by its own name.
Run the tests with `COMPOSE_PROJECT_NAME` exported; the databases `web-db` and
`auth-db` are started by `docker compose run` as its dependencies. The two
published ports are `WEB_PORT` (default 18135) and `AUTH_PORT` (default 18136).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
"""

# ruff: noqa: E501
import http.client
import json
import os
import re
import subprocess
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
PORTS = {"web": int(os.environ.get("WEB_PORT", "18135")), "auth": int(os.environ.get("AUTH_PORT", "18136"))}
INNER = {"web": 8000, "auth": 8001}
PREFIX = {"web": "DJANGO_", "auth": "AUTH_"}
STRONG_KEY = "k7Qz-4mWv9Xe2Rt8Yp1Ls6Nd3Hf5Jc0Bg-aUo_iEyTxVwZrMnKqPlDsCbAhFgJ-2468"
PROXY = "HTTP_X_FORWARDED_PROTO,https"
BOOL_AND_NUMBER = (
    "SECURE_SSL_REDIRECT",
    "SECURE_HSTS_SECONDS",
    "SECURE_HSTS_INCLUDE_SUBDOMAINS",
    "SECURE_HSTS_PRELOAD",
)


def run(args, *, timeout=240):
    """Run a command from the repository root; never raises on a non-zero exit or a timeout.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    try:
        return subprocess.run(args, cwd=REPO_ROOT, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(args, 255, "", str(exc))


def env_args(env):
    """Return `-e NAME=value` arguments for a dict of variables.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#settings-contract
    """
    args = []
    for name, value in env.items():
        args += ["-e", f"{name}={value}"]
    return args


def base_env(service, **settings):
    """Return the variables of a production-like start: debug off, a strong key, and the given settings.

    `settings` names a setting without its prefix, such as `SECURE_SSL_REDIRECT="1"`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#settings-contract
    """
    prefix = PREFIX[service]
    env = {f"{prefix}DEBUG": "0", f"{prefix}SECRET_KEY": STRONG_KEY}
    for name, value in settings.items():
        env[f"{prefix}{name}"] = value
    return env


def full(service):
    """Return the production values of one service: redirect, a year of HSTS, subdomains, preload, and (main app) the CSRF cookie.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    values = {
        "SECURE_SSL_REDIRECT": "1",
        "SECURE_HSTS_SECONDS": "31536000",
        "SECURE_HSTS_INCLUDE_SUBDOMAINS": "1",
        "SECURE_HSTS_PRELOAD": "1",
    }
    if service == "web":
        values["CSRF_COOKIE_SECURE"] = "1"
    return base_env(service, **values)


def manage(service, *args, env=None):
    """Run `manage.py` in a throwaway container of `service` with `env`, skipping the entrypoint; return the process.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    return run(
        [
            "docker",
            "compose",
            "run",
            "--rm",
            "--no-deps",
            "-T",
            *env_args(env or {}),
            "--entrypoint",
            "python",
            service,
            "manage.py",
            *args,
        ]
    )


def warnings_of(done):
    """Return the sorted `security.W` codes a `check` run printed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    return sorted(set(re.findall(r"security\.W\d+", done.stdout + done.stderr)))


def explain(done):
    """Describe a finished process for an assertion message.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    return f"exit {done.returncode}: {(done.stdout + done.stderr)[-700:]}"


def ask(service, path, headers=None):
    """Send one plain HTTP GET with no redirect following; return status, lower-cased headers, and body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    conn = http.client.HTTPConnection("127.0.0.1", PORTS[service], timeout=15.0)
    try:
        conn.request("GET", path, headers={"Host": "localhost", **(headers or {})})
        resp = conn.getresponse()
        return resp.status, {k.lower(): v for k, v in resp.getheaders()}, resp.read()
    finally:
        conn.close()


@contextmanager
def serving(service, env):
    """Start a throwaway container of `service` with `env`, publish it on its port, wait for it to answer, remove it after.

    Fails the test when the container does not answer within 90 seconds.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    name = f"ca126-t-{service}-{uuid.uuid4().hex[:8]}"
    started = run(
        [
            "docker",
            "compose",
            "run",
            "-d",
            "--name",
            name,
            "-p",
            f"127.0.0.1:{PORTS[service]}:{INNER[service]}",
            *env_args(env),
            service,
        ]
    )
    try:
        assert started.returncode == 0, f"the container did not start: {explain(started)}"
        deadline = time.time() + 90
        while True:
            try:
                ask(service, "/healthz/")
                break
            except (OSError, http.client.HTTPException):
                if time.time() > deadline:
                    logs = run(["docker", "logs", "--tail", "15", name])
                    pytest.fail(f"{service} never answered on {PORTS[service]}: {(logs.stdout + logs.stderr)[-600:]}")
                time.sleep(1)
        yield
    finally:
        run(["docker", "rm", "-f", name])


def test_i126_ac1_with_nothing_set_nothing_redirects_and_no_hsts_header():
    """I126-AC1: debug off and no security variable set, `/healthz/` on both services and `/api/brands/` on the main app answer `200` with no `Strict-Transport-Security` header.

    Planted fault: `SECURE_SSL_REDIRECT` or `SECURE_HSTS_SECONDS` defaults to enabled when debug is off.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    for service, paths in (("web", ["/healthz/", "/api/brands/"]), ("auth", ["/healthz/"])):
        with serving(service, base_env(service)):
            for path in paths:
                status, headers, _ = ask(service, path)
                assert status == 200, f"{service} {path}: {status} {headers.get('location')}"
                assert "strict-transport-security" not in headers, f"{service} {path}: {headers}"


def test_i126_default_off_also_means_empty_and_zero_values():
    """I126 Decisions 010.1 and 010.5: every variable set to `""`, or to `"0"`, behaves as unset: plain HTTP answers `200`, no HSTS header.

    Includes `HSTS_SECONDS` of `0` and the proxy header set to `""`.

    Planted fault: an empty string or `"0"` is read as true, or refused at startup.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#decisions
    """
    for service in ("web", "auth"):
        for off in ("", "0"):
            settings = {name: off for name in BOOL_AND_NUMBER}
            settings["SECURE_PROXY_SSL_HEADER"] = ""
            if service == "web":
                settings["CSRF_COOKIE_SECURE"] = off
            with serving(service, base_env(service, **settings)):
                status, headers, _ = ask(service, "/healthz/")
                assert status == 200 and "strict-transport-security" not in headers, (service, off, status, headers)
                if service == "web":
                    status, headers, _ = ask(service, "/api/brands/")
                    assert status == 200 and "strict-transport-security" not in headers, (service, off, status, headers)


def test_i126_ac2_main_app_check_deploy_is_clean_and_each_variable_clears_its_own_warning():
    """I126-AC2: with the production values, `check --deploy` on the main app exits `0` with no `security.W`.

    With subdomains and preload left out, `W004`, `W008`, and `W016` are gone and `W005` and `W021` remain. Then each
    of the three variables alone clears exactly its own warning: `HSTS_SECONDS` clears `W004`, `SSL_REDIRECT`
    clears `W008`, `CSRF_COOKIE_SECURE` clears `W016`. With no variable set, all three show.

    Planted fault: `backend` ignores one of the security variables and still emits `W004`, `W008`, or `W016`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    done = manage("web", "check", "--deploy", "--fail-level", "WARNING", env=full("web"))
    assert done.returncode == 0 and warnings_of(done) == [], explain(done)
    base = manage("web", "check", "--deploy", env=base_env("web"))
    assert {"security.W004", "security.W008", "security.W016"} <= set(warnings_of(base)), explain(base)
    ramp = manage(
        "web",
        "check",
        "--deploy",
        env=base_env("web", SECURE_SSL_REDIRECT="1", SECURE_HSTS_SECONDS="31536000", CSRF_COOKIE_SECURE="1"),
    )
    assert warnings_of(ramp) == ["security.W005", "security.W021"], explain(ramp)
    for setting, cleared in (
        ("SECURE_HSTS_SECONDS", "security.W004"),
        ("SECURE_SSL_REDIRECT", "security.W008"),
        ("CSRF_COOKIE_SECURE", "security.W016"),
    ):
        value = "31536000" if setting == "SECURE_HSTS_SECONDS" else "1"
        one = manage("web", "check", "--deploy", env=base_env("web", **{setting: value}))
        left = set(warnings_of(base)) - {cleared}
        assert cleared not in warnings_of(one), f"{setting} did not clear {cleared}: {explain(one)}"
        assert left <= set(warnings_of(one)), f"{setting} cleared more than {cleared}: {warnings_of(one)}"


def test_i126_ac3_auth_service_check_deploy_is_clean_and_reads_its_own_prefix():
    """I126-AC3: with the `AUTH_` production values, `check --deploy` on the auth service exits `0` with no warning.

    With nothing set, `W004` and `W008` show but `W002` and `W003` do not (the middleware and the silenced check are
    always on). The same four values under the `DJANGO_` prefix change nothing on the auth service.

    Planted fault: `W002` or `W003` remains active on `authservice`, or it reads `DJANGO_*` instead of `AUTH_*`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    done = manage("auth", "check", "--deploy", "--fail-level", "WARNING", env=full("auth"))
    assert done.returncode == 0 and warnings_of(done) == [], explain(done)
    bare = manage("auth", "check", "--deploy", env=base_env("auth"))
    assert warnings_of(bare) == ["security.W004", "security.W008"], explain(bare)
    wrong = base_env("auth") | {
        "DJANGO_SECURE_SSL_REDIRECT": "1",
        "DJANGO_SECURE_HSTS_SECONDS": "31536000",
        "DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS": "1",
        "DJANGO_SECURE_HSTS_PRELOAD": "1",
    }
    other = manage("auth", "check", "--deploy", env=wrong)
    assert warnings_of(other) == ["security.W004", "security.W008"], explain(other)


def test_i126_ac4_the_redirect_is_on_but_the_health_check_is_exempt():
    """I126-AC4: with the redirect on, `/healthz/` answers `200` over plain HTTP on both services, and `/api/brands/` answers `301` to an `https://` address.

    The auth service redirects another path (`/login/`) the same way, so the exemption is not a switch left off. The
    exemption covers `/healthz/` and its query string only: `/healthz/extra/` is redirected.

    Planted fault: `SECURE_REDIRECT_EXEMPT` is missing (`/healthz/` returns `301`), or it is a loose pattern that frees more paths.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    with serving("web", base_env("web", SECURE_SSL_REDIRECT="1")):
        status, _, _ = ask("web", "/healthz/")
        assert status == 200, status
        status, _, _ = ask("web", "/healthz/?probe=1")
        assert status == 200, status
        status, headers, _ = ask("web", "/api/brands/")
        assert status == 301 and headers["location"].startswith("https://"), (status, headers.get("location"))
        status, headers, _ = ask("web", "/healthz/extra/")
        assert status == 301 and headers["location"].startswith("https://"), (status, headers.get("location"))
    with serving("auth", base_env("auth", SECURE_SSL_REDIRECT="1")):
        status, _, _ = ask("auth", "/healthz/")
        assert status == 200, status
        status, headers, _ = ask("auth", "/login/")
        assert status == 301 and headers["location"].startswith("https://"), (status, headers.get("location"))


def test_i126_hsts_header_is_sent_over_https_with_the_flags_that_are_on():
    """I126 Decision 010.6: a request that arrives as HTTPS (through the proxy header) gets `Strict-Transport-Security`.

    All three values on give `max-age=31536000; includeSubDomains; preload`; only the seconds give `max-age=31536000` with
    neither flag; a plain HTTP request gets no header. Checked on both services.

    Planted fault: the flags are read but never passed on, or the seconds are ignored.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#decisions
    """
    secure = {"X-Forwarded-Proto": "https"}
    for service in ("web", "auth"):
        every = {k.removeprefix(PREFIX[service]): v for k, v in full(service).items() if "SECURE_" in k}
        with serving(service, base_env(service, SECURE_PROXY_SSL_HEADER=PROXY, **every)):
            status, headers, _ = ask(service, "/healthz/", secure)
            assert status == 200, (service, status)
            assert headers.get("strict-transport-security") == "max-age=31536000; includeSubDomains; preload", (
                service,
                headers,
            )
            _, plain, _ = ask(service, "/healthz/")
            assert "strict-transport-security" not in plain, (service, plain)
        with serving(service, base_env(service, SECURE_PROXY_SSL_HEADER=PROXY, SECURE_HSTS_SECONDS="31536000")):
            _, headers, _ = ask(service, "/healthz/", secure)
            assert headers.get("strict-transport-security") == "max-age=31536000", (service, headers)


def test_i126_hsts_subdomains_and_preload_flags_are_not_swapped():
    """I126 Decision 010.6: turning on `INCLUDE_SUBDOMAINS` or `PRELOAD` alone emits only that directive in `Strict-Transport-Security`.

    Checked on both `web` and `auth` over HTTPS via the proxy header.

    Planted fault: `SECURE_HSTS_INCLUDE_SUBDOMAINS` and `SECURE_HSTS_PRELOAD` are swapped when wired to Django settings.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#decisions
    """
    secure = {"X-Forwarded-Proto": "https"}
    for service in ("web", "auth"):
        for flag, expected in (
            ("SECURE_HSTS_INCLUDE_SUBDOMAINS", "max-age=31536000; includeSubDomains"),
            ("SECURE_HSTS_PRELOAD", "max-age=31536000; preload"),
        ):
            env = base_env(service, SECURE_PROXY_SSL_HEADER=PROXY, SECURE_HSTS_SECONDS="31536000", **{flag: "1"})
            with serving(service, env):
                status, headers, _ = ask(service, "/healthz/", secure)
                assert status == 200, (service, flag, status)
                assert headers.get("strict-transport-security") == expected, (service, flag, headers)


def test_i126_ac6_the_proxy_header_stops_the_redirect_and_only_with_the_right_value():
    """I126-AC6: redirect on and the proxy header set, `GET /api/brands/` with `X-Forwarded-Proto: https` answers `200`, no redirect.

    The same request without the header, or with the value `http`, answers `301` to `https://`. The auth service does
    the same with its own `AUTH_` variable, on `/login/`: not redirected with the header, redirected without it.

    Planted fault: `SECURE_PROXY_SSL_HEADER` is not parsed into a `(header, value)` pair, so every request is redirected.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    with serving("web", base_env("web", SECURE_SSL_REDIRECT="1", SECURE_PROXY_SSL_HEADER=PROXY)):
        status, headers, _ = ask("web", "/api/brands/", {"X-Forwarded-Proto": "https"})
        assert status == 200 and "location" not in headers, (status, headers.get("location"))
        for sent in ({}, {"X-Forwarded-Proto": "http"}):
            status, headers, _ = ask("web", "/api/brands/", sent)
            assert status == 301 and headers["location"].startswith("https://"), (sent, status, headers.get("location"))
    with serving("auth", base_env("auth", SECURE_SSL_REDIRECT="1", SECURE_PROXY_SSL_HEADER=PROXY)):
        status, headers, _ = ask("auth", "/login/", {"X-Forwarded-Proto": "https"})
        assert status != 301, (status, headers.get("location"))
        status, headers, _ = ask("auth", "/login/")
        assert status == 301, status


def test_i126_ac5_a_container_with_a_bad_value_exits_and_names_the_variable():
    """I126-AC5: a container started with `DJANGO_SECURE_HSTS_SECONDS=abc` or `AUTH_SECURE_HSTS_SECONDS=-1` exits non-zero.

    Its output holds `ImproperlyConfigured` and the variable's name, and no server was started (no `Listening at`).

    Planted fault: an invalid value is silently coerced to `False` or `0` and the server starts.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    cases = (("web", "DJANGO_SECURE_HSTS_SECONDS", "abc"), ("auth", "AUTH_SECURE_HSTS_SECONDS", "-1"))
    for service, name, value in cases:
        box = f"ca126-t-{service}-{uuid.uuid4().hex[:8]}"
        try:
            started = run(["docker", "compose", "run", "-d", "--name", box, *env_args({name: value}), service])
            assert started.returncode == 0, explain(started)
            waited = run(["docker", "wait", box], timeout=20)
            text = "".join(run(["docker", "logs", box]).__dict__[k] for k in ("stdout", "stderr"))
            code = waited.stdout.strip()
            assert waited.returncode == 0 and code not in ("", "0"), (
                f"{name}={value} did not stop the start (still running, or exit 0): {code} {text[-300:]}"
            )
            assert "ImproperlyConfigured" in text and name in text, f"{name}: {text[-600:]}"
            assert "Listening at" not in text, f"{name}: a server started"
        finally:
            run(["docker", "rm", "-f", box])


BAD_VALUES = [
    ("web", "DJANGO_SECURE_SSL_REDIRECT", "yes"),
    ("web", "DJANGO_SECURE_SSL_REDIRECT", "true"),
    ("web", "DJANGO_SECURE_HSTS_SECONDS", "-1"),
    ("web", "DJANGO_SECURE_HSTS_SECONDS", "1.5"),
    ("web", "DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", "2"),
    ("web", "DJANGO_SECURE_HSTS_PRELOAD", "on"),
    ("web", "DJANGO_CSRF_COOKIE_SECURE", "True"),
    ("web", "DJANGO_SECURE_PROXY_SSL_HEADER", "bad"),
    ("web", "DJANGO_SECURE_PROXY_SSL_HEADER", "X_FORWARDED_PROTO,https"),
    ("web", "DJANGO_SECURE_PROXY_SSL_HEADER", "HTTP_X_FORWARDED_PROTO,"),
    ("auth", "AUTH_SECURE_SSL_REDIRECT", "yes"),
    ("auth", "AUTH_SECURE_HSTS_SECONDS", "abc"),
    ("auth", "AUTH_SECURE_HSTS_INCLUDE_SUBDOMAINS", "2"),
    ("auth", "AUTH_SECURE_HSTS_PRELOAD", "true"),
    ("auth", "AUTH_SECURE_PROXY_SSL_HEADER", "bad"),
]


def test_i126_ac5_every_kind_of_bad_value_is_refused_by_name():
    """I126-AC5 and Decision 010.5: each of the three kinds of value, refused when it is anything but its accepted forms.

    Booleans take only `""`, `0`, `1` (`yes`, `true`, `True`, `2`, `on` are refused); the HSTS time takes only a
    whole number from `0` (`-1`, `1.5`, `abc` are refused); the proxy header takes only `HTTP_NAME,value` with a
    value (`bad`, a name without `HTTP_`, and an empty value are refused). Each run exits non-zero and its text
    names the variable and `ImproperlyConfigured`. The accepted forms `0`, `300`, and `HTTP_X_FORWARDED_PROTO,https` pass.

    Planted fault: invalid security variables are silently coerced to `False` / `0` instead of raising `ImproperlyConfigured`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#decisions
    """
    failures = []
    for service, name, value in BAD_VALUES:
        done = manage(service, "check", env=base_env(service) | {name: value})
        text = done.stdout + done.stderr
        if done.returncode == 0 or "ImproperlyConfigured" not in text or name not in text:
            failures.append(f"{name}={value!r}: {explain(done)[:200]}")
    assert not failures, "\n".join(failures)
    for service in ("web", "auth"):
        env = base_env(service, SECURE_HSTS_SECONDS="300", SECURE_SSL_REDIRECT="0", SECURE_PROXY_SSL_HEADER=PROXY)
        done = manage(service, "check", env=env)
        assert done.returncode == 0, f"{service}: accepted values refused: {explain(done)}"


def test_i126_ac5_unicode_superscript_hsts_and_hyphen_proxy_header_fail_startup():
    """I126-AC5 and Decision 010.5: `"²"` in `*_SECURE_HSTS_SECONDS` and `"HTTP_X-FORWARDED-PROTO,https"` in `*_SECURE_PROXY_SSL_HEADER` fail startup.

    Both services exit non-zero with `ImproperlyConfigured` naming the exact
    variable, rejecting non-ASCII digits (`str.isdigit()` trap) and hyphens in
    the header name.

    Planted fault: `str.isdigit()` accepts `"²"` or the proxy header validator accepts hyphens instead of `^HTTP_[A-Z0-9_]+$`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#decisions
    """
    cases = (
        ("web", "DJANGO_SECURE_HSTS_SECONDS", "²"),
        ("auth", "AUTH_SECURE_HSTS_SECONDS", "²"),
        ("web", "DJANGO_SECURE_PROXY_SSL_HEADER", "HTTP_X-FORWARDED-PROTO,https"),
        ("auth", "AUTH_SECURE_PROXY_SSL_HEADER", "HTTP_X-FORWARDED-PROTO,https"),
    )
    for service, name, value in cases:
        done = manage(service, "check", env=base_env(service) | {name: value})
        text_out = done.stdout + done.stderr
        assert done.returncode != 0, f"{name}={value!r} unexpectedly passed: {explain(done)}"
        assert "ImproperlyConfigured" in text_out and name in text_out, f"{name}={value!r}: {explain(done)}"


def test_i126_ac7_the_example_file_is_untouched_and_the_variables_are_written_down():
    """I126-AC7: `.env.example` has no change from `main`; `README.md` and `docker-compose.yml` name every new variable; none names `DJANGO_SESSION_COOKIE_SECURE`.

    The variables are `DJANGO_SECURE_*` (five), `DJANGO_CSRF_COOKIE_SECURE`, and `AUTH_SECURE_*` (five).
    The settings files do not name the session cookie variable either.

    Planted fault: `.env.example` is modified or `DJANGO_SESSION_COOKIE_SECURE` is documented.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
    """
    base = run(["git", "merge-base", "HEAD", "origin/main"]).stdout.strip()
    assert base, "no merge base with origin/main"
    changed = run(["git", "diff", "--name-only", base, "--", ".env.example"])
    assert changed.returncode == 0 and changed.stdout.strip() == "", f".env.example changed: {changed.stdout}"
    required = [
        f"DJANGO_{n}"
        for n in (
            "SECURE_SSL_REDIRECT",
            "SECURE_HSTS_SECONDS",
            "SECURE_HSTS_INCLUDE_SUBDOMAINS",
            "SECURE_HSTS_PRELOAD",
            "SECURE_PROXY_SSL_HEADER",
            "CSRF_COOKIE_SECURE",
        )
    ]
    required += [
        f"AUTH_{n}"
        for n in (
            "SECURE_SSL_REDIRECT",
            "SECURE_HSTS_SECONDS",
            "SECURE_HSTS_INCLUDE_SUBDOMAINS",
            "SECURE_HSTS_PRELOAD",
            "SECURE_PROXY_SSL_HEADER",
        )
    ]
    for name in ("README.md", "docker-compose.yml"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        missing = [var for var in required if var not in text]
        assert not missing, f"{name} does not name: {missing}"
        assert "SESSION_COOKIE_SECURE" not in text, f"{name} names the session cookie variable"
    for name in ("backend/config/settings.py", "authservice/config/settings.py"):
        assert "DJANGO_SESSION_COOKIE_SECURE" not in (REPO_ROOT / name).read_text(encoding="utf-8"), name


def test_i126_the_auth_service_frames_nothing_sets_no_cookie_and_both_exempt_only_the_health_check():
    """I126 Decisions 010.2 to 010.4: on the auth service, answers carry `X-Frame-Options` and no `Set-Cookie`.

    Read from the running settings: both services have `SECURE_REDIRECT_EXEMPT` equal to `["^healthz/$"]`; the auth
    service silences exactly `security.W003`; and with every variable on, `CSRF_COOKIE_SECURE` is `False` on the auth
    service, `SESSION_COOKIE_SECURE` is `False` on both, even with `DJANGO_SESSION_COOKIE_SECURE=1` set on the main app.

    Planted fault: `XFrameOptionsMiddleware` is missing, or a cookie setting is configured on the auth service, or the exempt list is wider.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#settings-contract
    """
    with serving("auth", base_env("auth")):
        status, headers, _ = ask("auth", "/healthz/")
        assert status == 200 and headers.get("x-frame-options"), (status, headers)
        assert "set-cookie" not in headers, headers
    show = "from django.conf import settings as s; print('OUT', s.SECURE_REDIRECT_EXEMPT, s.SILENCED_SYSTEM_CHECKS, s.CSRF_COOKIE_SECURE, s.SESSION_COOKIE_SECURE)"
    got = {}
    for service in ("web", "auth"):
        env = full(service) | ({"DJANGO_SESSION_COOKIE_SECURE": "1"} if service == "web" else {})
        done = manage(service, "shell", "-c", show, env=env)
        line = next((ln for ln in done.stdout.splitlines() if ln.startswith("OUT ")), "")
        assert line, explain(done)
        got[service] = line
    assert got["web"] == "OUT ['^healthz/$'] [] True False", got["web"]
    assert got["auth"] == "OUT ['^healthz/$'] ['security.W003'] False False", got["auth"]


def test_i126_ac7_compose_config_forwards_each_security_variable_from_env_and_env_file(tmp_path):
    """I126-AC7: `docker compose config` passes all 11 security variables to `web` and `auth` from process env and from `--env-file`.

    Never reads or modifies any real `.env` file: uses a temporary `--env-file`
    under `tmp_path` and a separate process-env invocation, checking every
    variable in the rendered `web` and `auth` service environments.

    Planted fault: `docker-compose.yml` hardcodes `"0"` or `""` instead of interpolating `${VAR:-0}` or `${VAR:-}`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#settings-contract
    """
    web_vars = {
        "DJANGO_SECURE_SSL_REDIRECT": "1",
        "DJANGO_SECURE_HSTS_SECONDS": "31536000",
        "DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS": "1",
        "DJANGO_SECURE_HSTS_PRELOAD": "1",
        "DJANGO_SECURE_PROXY_SSL_HEADER": PROXY,
        "DJANGO_CSRF_COOKIE_SECURE": "1",
    }
    auth_vars = {
        "AUTH_SECURE_SSL_REDIRECT": "1",
        "AUTH_SECURE_HSTS_SECONDS": "31536000",
        "AUTH_SECURE_HSTS_INCLUDE_SUBDOMAINS": "1",
        "AUTH_SECURE_HSTS_PRELOAD": "1",
        "AUTH_SECURE_PROXY_SSL_HEADER": PROXY,
    }
    all_vars = web_vars | auth_vars
    tmp_env = tmp_path / "compose.env"
    tmp_env.write_text("\n".join(f"{k}={v}" for k, v in all_vars.items()) + "\n", encoding="utf-8")

    def parse_env(service_env):
        """Return a service's `environment` from `docker compose config` as a dict of strings, whether it is a mapping or a list of `K=V`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md#acceptance-criteria
        """
        if isinstance(service_env, dict):
            return {k: str(v) for k, v in service_env.items()}
        out = {}
        for item in service_env:
            if "=" in item:
                k, v = item.split("=", 1)
                out[k] = v
        return out

    base_proc_env = {k: v for k, v in os.environ.items() if k not in all_vars}
    runs = (
        ("env-file", ["docker", "compose", "--env-file", str(tmp_env), "config", "--format", "json"], base_proc_env),
        ("process-env", ["docker", "compose", "config", "--format", "json"], base_proc_env | all_vars),
    )
    for mode, cmd, proc_env in runs:
        done = subprocess.run(cmd, cwd=REPO_ROOT, env=proc_env, capture_output=True, text=True, timeout=60, check=False)
        assert done.returncode == 0, f"{mode}: {explain(done)}"
        cfg = json.loads(done.stdout)
        for service, expected in (("web", web_vars), ("auth", auth_vars)):
            actual = parse_env(cfg["services"][service]["environment"])
            for name, val in expected.items():
                assert actual.get(name) == val, f"{mode} {service} {name}: got {actual.get(name)!r}, expected {val!r}"


# Each service's secret key variable.
SECRET_KEYS = {"web": "DJANGO_SECRET_KEY", "auth": "AUTH_SECRET_KEY"}


def compose_with_keys(tmp_path, env_file_text, *args, process_env=None, timeout=240):
    """Run `docker compose` with a temporary `--env-file` and none of the two secret keys taken from the caller's environment.

    `--env-file` takes the place of a `.env` in the repository, so none is read.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    env_file = tmp_path / "keys.env"
    env_file.write_text(env_file_text, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in SECRET_KEYS.values()}
    return subprocess.run(
        ["docker", "compose", "--env-file", str(env_file), *args],
        cwd=REPO_ROOT,
        env=env | (process_env or {}),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def test_i126_compose_passes_an_empty_secret_key_on_and_keeps_the_placeholder_only_when_unset(tmp_path):
    """`docker compose config` gives each service an empty secret key when the variable is set but empty, and the local placeholder when it is not set.

    The README's production block leaves both keys empty for the operator to
    fill in. A key that was forgotten must reach the service as empty, never
    as the public placeholder. With nothing set, the first start on a laptop
    needs no `.env`.

    Planted fault: `docker-compose.yml` interpolates `${DJANGO_SECRET_KEY:-...}`, which also replaces an empty value.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
    """
    empty = {name: "" for name in SECRET_KEYS.values()}
    empty_file = "".join(f"{name}=\n" for name in SECRET_KEYS.values())
    runs = (
        ("not set", "", {}, False),
        ("empty in the env file", empty_file, {}, True),
        ("empty in the process environment", "", empty, True),
    )
    for mode, text, process_env, is_empty in runs:
        done = compose_with_keys(tmp_path, text, "config", "--format", "json", process_env=process_env, timeout=60)
        assert done.returncode == 0, f"{mode}: {explain(done)}"
        services = json.loads(done.stdout)["services"]
        for service, name in SECRET_KEYS.items():
            value = services[service]["environment"].get(name)
            if is_empty:
                assert value == "", f"{mode}: {service} gets {name}={value!r}, not an empty value"
            else:
                assert value and value.startswith("local-only-"), f"{mode}: {service} gets {name}={value!r}"


def test_i126_a_service_with_an_empty_secret_key_refuses_to_start(tmp_path):
    """Started by compose with its secret key set but empty, each service exits by itself and names the variable.

    The image's own entrypoint runs, as it does under `docker compose up`.

    Planted fault: `docker-compose.yml` gives the service the public placeholder in place of the empty key.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    empty_file = "".join(f"{name}=\n" for name in SECRET_KEYS.values())
    for service, name in SECRET_KEYS.items():
        container = f"ca126-k-{service}-{uuid.uuid4().hex[:8]}"
        try:
            done = compose_with_keys(
                tmp_path, empty_file, "run", "--rm", "--no-deps", "-T", "--name", container, service, timeout=90
            )
        except subprocess.TimeoutExpired:
            pytest.fail(f"{service} still runs after 90 seconds with an empty {name}")
        finally:
            run(["docker", "rm", "-f", container])
        assert done.returncode != 0, f"{service} with an empty {name}: {explain(done)}"
        assert f"{name} must be set" in done.stdout + done.stderr, f"{service}: {explain(done)}"
