"""Acceptance tests for issue #188 (hole 45): `web` and `auth` have a container health check of their own.

The compose file gave a health check to the three databases and none to `web` or `auth`, so
`docker compose up --wait` called them ready once their processes ran, before they answered.
These tests read the merged compose file, and start `web` and `auth` again and ask each one
at once when `up --wait` returns. They run `docker compose` in the shell's own compose project,
the tests' stack of the README, and nothing here imports from `backend/config/`.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
"""

import http.client
import json
import os
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import pytest

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
AUTH_URL = os.environ.get("AUTH_URL", "http://localhost:8001")
REPO_ROOT = Path(__file__).resolve().parents[3]
UP_LIMIT_SECONDS = 300
SERVICES = {"web": ("8000", BASE_URL), "auth": ("8001", AUTH_URL)}


def compose(*args, timeout=UP_LIMIT_SECONDS):
    """Run `docker compose` from the repository root and return the finished process.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    return subprocess.run(["docker", "compose", *args], cwd=REPO_ROOT, capture_output=True, text=True, timeout=timeout)


def ask_once(base):
    """Ask `GET /healthz/` of `base` one time, with no retry; return `(status, body)` or `(None, error)`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#contract
    """
    parts = urlsplit(base)
    connection = http.client.HTTPConnection(parts.hostname, parts.port, timeout=10)
    try:
        connection.request("GET", "/healthz/")
        reply = connection.getresponse()
        return reply.status, reply.read().decode(errors="replace")
    except (OSError, http.client.HTTPException) as exc:
        return None, f"{type(exc).__name__}: {exc}"
    finally:
        connection.close()


@pytest.mark.parametrize("service", sorted(SERVICES))
def test_i188_ac1_the_service_has_a_health_check_on_its_own_healthz(service):
    """I188-AC1: the merged compose file gives `web` and `auth` each a health check that asks its own `/healthz/`.

    Planted fault: the service has no health check, or asks the other service's port.
    Source: a probe of the finished build (issue #174).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    done = compose("config", "--format", "json", timeout=60)
    assert done.returncode == 0, done.stderr[-600:]
    health = json.loads(done.stdout)["services"][service].get("healthcheck")
    assert health, f"{service} has no health check"
    own_port = SERVICES[service][0]
    other_port = next(port for name, (port, _url) in SERVICES.items() if name != service)
    command = " ".join(health["test"])
    assert "/healthz/" in command, command
    assert f":{own_port}/" in command, command
    assert f":{other_port}/" not in command, command


def test_i188_ac2_up_wait_returns_only_once_web_and_auth_answer():
    """I188-AC2: after `up --wait` starts `web` and `auth` again, one request each to `/healthz/` is a `200` at once.

    Planted fault: no health check, so `--wait` returns when the processes run, and gunicorn is not yet listening.
    Source: a probe of the finished build (issue #174).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    done = compose("up", "-d", "--wait", "--force-recreate", "--no-deps", "web", "auth")
    assert done.returncode == 0, (done.stdout + done.stderr)[-800:]
    answers = {service: ask_once(url) for service, (_port, url) in SERVICES.items()}
    for service, (status, body) in answers.items():
        assert status == 200, f"{service} had not answered when `up --wait` returned: {status} {body[:200]}"
        assert json.loads(body) == {"status": "ok", "database": "ok"}, (service, body)


def test_i188_ac3_both_containers_report_healthy():
    """I188-AC3: once `up --wait` has returned, compose lists `web` and `auth` as healthy.

    Planted fault: no health check, so the state is running with no health.
    Source: a probe of the finished build (issue #174).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    done = compose("ps", "--format", "json", "web", "auth", timeout=60)
    assert done.returncode == 0, done.stderr[-600:]
    rows = [json.loads(line) for line in done.stdout.splitlines() if line.strip()]
    health = {row["Service"]: row.get("Health") for row in rows}
    assert health == {"web": "healthy", "auth": "healthy"}, health
