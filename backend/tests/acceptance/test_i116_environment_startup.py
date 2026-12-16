"""Acceptance tests for issue #116 startup validation: `ENVIRONMENT` setting (criteria I116-AC1 and I116-AC2).

Each test starts a throwaway `web` container via `docker compose run --rm -T --no-deps`
with controlled `ENVIRONMENT` and `DJANGO_DEBUG` values and loads `config.settings`
inside the container. Nothing here imports from `backend/config/`.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#acceptance-criteria
"""

import json
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
ALLOWED_VALUES = ("development", "preview", "production")


def run_settings_probe(*, env_overrides=None, unset_vars=()):
    """Run a throwaway `web` container that imports Django and prints key settings as JSON.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """
    # The entrypoint of the image is bypassed (it starts gunicorn whatever the command is), so the settings
    # module that manage.py sets is named here.
    cmd = ["docker", "compose", "run", "--rm", "-T", "--no-deps", "-e", "DJANGO_SETTINGS_MODULE=config.settings"]
    for key, value in (env_overrides or {}).items():
        cmd.extend(["-e", f"{key}={value}"])
    probe = (
        "import json, django; django.setup(); from django.conf import settings; "
        'print(json.dumps({"environment": getattr(settings, "ENVIRONMENT", None), "debug": settings.DEBUG}))'
    )
    if unset_vars:
        cmd.extend(["--entrypoint", "env", "web"])
        for key in unset_vars:
            cmd.extend(["-u", key])
        cmd.extend(["python", "-c", probe])
    else:
        cmd.extend(["--entrypoint", "python", "web", "-c", probe])
    return subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, timeout=120)


def test_i116_ac1_unset_environment_fails_with_improperly_configured():
    """I116-AC1: unset `ENVIRONMENT` fails startup with `ImproperlyConfigured` naming all three values.

    Planted fault: `ENVIRONMENT` defaults silently to `production` or `development` in `config.settings`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#acceptance-criteria
    """
    done = run_settings_probe(unset_vars=("ENVIRONMENT",))
    output = done.stdout + done.stderr
    assert done.returncode != 0, f"startup succeeded with ENVIRONMENT unset: {output}"
    assert "ImproperlyConfigured" in output, f"expected ImproperlyConfigured, got: {output[-600:]}"
    for name in ALLOWED_VALUES:
        assert name in output, f"error message did not name {name!r}: {output[-600:]}"


@pytest.mark.parametrize("bad_value", ["", "Production", "prod"])
def test_i116_ac1_invalid_environment_values_fail_with_improperly_configured(bad_value):
    """I116-AC1: empty, wrong-case, or unknown `ENVIRONMENT` fails startup naming all three allowed values.

    Planted fault: `ENVIRONMENT` accepts case-insensitive values or arbitrary strings without validation.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#acceptance-criteria
    """
    done = run_settings_probe(env_overrides={"ENVIRONMENT": bad_value})
    output = done.stdout + done.stderr
    assert done.returncode != 0, f"startup succeeded with ENVIRONMENT={bad_value!r}: {output}"
    assert "ImproperlyConfigured" in output, f"expected ImproperlyConfigured, got: {output[-600:]}"
    for name in ALLOWED_VALUES:
        assert name in output, f"error message did not name {name!r}: {output[-600:]}"


def test_i116_ac2_production_does_not_override_django_debug():
    """I116-AC2: `ENVIRONMENT=production` with `DJANGO_DEBUG=1` keeps `DEBUG = True`.

    Planted fault: `ENVIRONMENT=production` forces `DEBUG = False`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#acceptance-criteria
    """
    done = run_settings_probe(env_overrides={"ENVIRONMENT": "production", "DJANGO_DEBUG": "1"})
    assert done.returncode == 0, f"startup failed: {done.stderr[-600:]}"
    data = json.loads(done.stdout.strip().splitlines()[-1])
    assert data["environment"] == "production"
    assert data["debug"] is True


@pytest.mark.parametrize("env_name", ["development", "preview"])
def test_i116_ac2_non_production_does_not_enable_debug_when_unset(env_name):
    """I116-AC2: `ENVIRONMENT=development` or `preview` with `DJANGO_DEBUG` unset keeps `DEBUG = False`.

    Planted fault: `ENVIRONMENT=development` implicitly turns `DEBUG = True`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#acceptance-criteria
    """
    done = run_settings_probe(env_overrides={"ENVIRONMENT": env_name}, unset_vars=("DJANGO_DEBUG",))
    assert done.returncode == 0, f"startup failed: {done.stderr[-600:]}"
    data = json.loads(done.stdout.strip().splitlines()[-1])
    assert data["environment"] == env_name
    assert data["debug"] is False
