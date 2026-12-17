# Evidence: Module 100 Main App Skeleton

**File:** `docs/evidence/EVIDENCE__ca-wp-to-django--module-100--2026-12-13.md`

v2 | Wed Dec 16 2026 - 05:18 PM (MST)

Issue #19, branch `issue-19-module-100-build`. Spec: `docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md`. Red commit (seal baseline) `02bbd7f`; green commit `8b9d080`.

## Commands

- **`A`**: `Red And Green` -- `cd backend && .venv/bin/pytest tests/acceptance -rA`. Red ran against the shipped stack (WordPress, MariaDB, phpMyAdmin up; no `web`): `8 failed in 241.90s`. Green: `8 passed in 14.43s`; rerun after all faults were removed: `8 passed in 14.65s`.
- **`B`**: `Each Fault` -- plant the fault, rebuild (`docker compose up -d --build web`, or `docker compose up -d` for a compose fault), run `.venv/bin/pytest tests/acceptance -k acN`, then `git checkout -- <file>`, confirm `git diff` is empty, rebuild, and confirm `/healthz/` answers `200`. Every restore printed `diff after restore: []`.
- **`C`**: `Seal` -- `git diff 02bbd7f -- backend/tests` printed nothing, and `git log 02bbd7f..HEAD -- backend/tests` lists no commit.
- **`D`**: `Static Checks` -- `ruff check .` printed `All checks passed!`; `ruff format --check .` printed `7 files already formatted`. The tests import only the standard library and `pytest`.
- **`E`**: `Shipped Files` -- `git diff --stat 531038e HEAD -- . ':!backend'` shows `README.md` (44 insertions) and `docker-compose.yml` (42 insertions) and nothing else; removed shipped lines: `0`.

## Table

| Criterion | Failed before | Passes now | Caught its fault | Test | Planted fault, as applied | Fault run output (one line) |
|-----------|---------------|------------|------------------|---|---------------------------|-----------------------------|
| [`I19-AC1`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#L89) | yes | yes | yes | [`test_i19_ac1_healthz_answers_ok_from_the_host_within_60_seconds`](../../backend/tests/acceptance/test_i19_module_100.py#L128) | `--bind 0.0.0.0:8000` removed from `backend/entrypoint.sh` | `AssertionError: no HTTP answer from http://localhost:8000/healthz/ within 60 seconds` |
| [`I19-AC2`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#L101) | yes | yes | yes | [`test_i19_ac2_unknown_host_header_gets_400`](../../backend/tests/acceptance/test_i19_module_100.py#L143) | `DJANGO_ALLOWED_HOSTS: "*"` in compose | `Failed: no HTTP answer from http://localhost:8000/healthz/` |
| [`I19-AC3`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#L102) | yes | yes | yes | [`test_i19_ac3_missing_page_is_404_without_the_debug_page`](../../backend/tests/acceptance/test_i19_module_100.py#L154) | settings default `os.environ.get("DJANGO_DEBUG", "1")` | `assert b'DEBUG = True' not in b'<!DOCTYPE html>...` |
| [`I19-AC4`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#L103) | yes | yes | yes | [`test_i19_ac4_database_down_gives_503_within_5_seconds`](../../backend/tests/acceptance/test_i19_module_100.py#L166) | the `connection.cursor()` query in `health.py` replaced by `pass` | `AssertionError: status 200, body b'{"status": "ok", "database": "ok"}'` |
| [`I19-AC5`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#L104) | yes | yes | yes | [`test_i19_ac5_no_trailing_slash_redirects_301`](../../backend/tests/acceptance/test_i19_module_100.py#L188) | `APPEND_SLASH = False` | `AssertionError: assert 404 == 301` |
| [`I19-AC6`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#L105) | yes | yes | yes | [`test_i19_ac6_post_to_healthz_gets_405`](../../backend/tests/acceptance/test_i19_module_100.py#L200) | `@require_safe` removed from the view | `assert 200 == 405` |
| [`I19-AC7`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#L106) | yes | yes | yes | [`test_i19_ac7_down_then_up_keeps_the_volume_and_answers_200`](../../backend/tests/acceptance/test_i19_module_100.py#L211) | `web_db_data:/var/lib/postgresql/data` | `AssertionError: docker compose up -d exited 1` |
| [`I19-AC8`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#L107) | yes | yes | yes | [`test_i19_ac8_wordpress_still_answers_on_8080`](../../backend/tests/acceptance/test_i19_module_100.py#L228) | `web` ports `"8080:8000"` | `AssertionError: Given failed: the stack is not up, /healthz/ gave no answer` |
| [`I116-AC1`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#L121) | not shown | yes | yes | [`test_i116_ac1_unset_environment_fails_with_improperly_configured`](../../backend/tests/acceptance/test_i116_environment_startup.py#L44), [`test_i116_ac1_invalid_environment_values_fail_with_improperly_configured`](../../backend/tests/acceptance/test_i116_environment_startup.py#L60) | Red commit: not shown. Green commit: `c6962a7` (code `c4c05d7..b657432`, 7 passed in 5.1s on Dec 16 2026). Planted fault: mounted `settings.py` defaulting `ENVIRONMENT` to `production` | `4 failed (Dec 16 2026)` |
| [`I116-AC2`](../specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#L122) | not shown | yes | yes | [`test_i116_ac2_production_does_not_override_django_debug`](../../backend/tests/acceptance/test_i116_environment_startup.py#L75), [`test_i116_ac2_non_production_does_not_enable_debug_when_unset`](../../backend/tests/acceptance/test_i116_environment_startup.py#L90) | Red commit: not shown. Green commit: `c6962a7` (7 passed in 5.1s on Dec 16 2026). Planted faults: mounted `settings.py` forcing `DEBUG` off in production and on in development (preview plant not tried) | `1 failed (production), 1 failed (development) (Dec 16 2026)` |

Red output for every criterion was a failed assertion, never a test error: `I19-AC1` `no HTTP answer ... within 60 seconds`; `I19-AC2`, `I19-AC3`, `I19-AC5`, `I19-AC6` `Failed: no HTTP answer from http://localhost:8000/...`; `I19-AC4`, `I19-AC7`, `I19-AC8` `Given failed: the stack is not up, /healthz/ gave no answer`.

## How Each Fault Was Caught

- **`F`**: `I19-AC1` -- gunicorn logged `Listening at: http://127.0.0.1:8000`; the host got no answer.
- **`G`**: `I19-AC2` -- caught by the settings start guard, not by a `200`: the app refused to start (`ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must not be *")`), so nothing answered.
- **`H`**: `I19-AC7` -- PostgreSQL logged `Error: in 18+, these Docker images are configured to store database data in a` ... `/var/lib/postgresql/data (unused mount/volume)`.
- **`I`**: `I19-AC8` -- compose refused `web`: `Bind for 0.0.0.0:8080 failed: port is already allocated`. WordPress kept port 8080, so the test failed on its Given (`/healthz/` on 8000), not on the 8080 check.
- **`J`**: `I19-AC6` -- Ruff also flagged the fault: `F401 require_safe imported but unused`.

## Observed, Not A Criterion

- **`K`**: `Not Root` -- `docker compose exec web id` printed `uid=999(app) gid=999(app) groups=999(app)`.
- **`L`**: `The Pins` -- `docker compose exec web pip freeze` printed `asgiref==3.13.0`, `Django==6.1.4`, `gunicorn==27.0.1`, `psycopg==3.3.10`, `psycopg-binary==3.3.10`, `sqlparse==0.6.1` (all six now pinned in `backend/requirements.txt`; the dev venv `pip freeze` adds `iniconfig==2.3.1`, `packaging==26.4`, `pluggy==1.7.0`, `Pygments==2.21.0`, `pytest==9.2.0`, `pytest-django==4.14.0`, `ruff==0.17.7`, all pinned in `backend/requirements-dev.txt`); `python --version` printed `Python 3.13.18`. After the pin commit the image was rebuilt and the suite printed `8 passed in 14.50s`.
- **`M`**: `Contract C And D` -- `curl -I` on `/healthz/` gave `HTTP/1.1 200 OK`; `PUT` gave `405`; the response carries `Cache-Control: no-store`.
- **`N`**: `Database Down By Hand` -- with `web-db` stopped, `curl` gave `{"status": "unavailable", "database": "unavailable"} 503 0.006754s`.
- **`U`**: `I19-AC2, A Second Fault The Spec Did Not Declare` -- `ALLOWED_HOSTS = ["*"]` added to `backend/config/settings.py` after the start guard, so the app starts. Rebuilt (`docker compose up -d --build web`), ran `backend/.venv/bin/pytest -q backend/tests/acceptance -k ac2`: `1 failed, 7 deselected`, failing line `assert 200 == 400` (`test_i19_ac2_unknown_host_header_gets_400`, reply body `{"status": "ok", "database": "ok"}`). Restored with `git checkout -- backend/config/settings.py`, `git diff` empty, rebuilt, AC2 `1 passed`. The declared run in the table above stays as recorded.
- **`V`**: `Tool Versions Confirmed` -- ruff 0.17.7, pytest 9.2.0, and pytest-django 4.14.0 were confirmed with Context7 at their tags: ruff `pyproject.toml` line 7 reads `version = "0.17.7"`; the pytest changelog lists `pytest 9.2.0 (2026-10-27)`; the pytest-django changelog lists `v4.14.0 (2026-08-10)`.

## Not Proven

- **`O`**: `A Fresh Clone` -- `I19-AC1` ran on this working copy, not on a new clone; the first `docker compose up -d --build` here answered `200` about 5 seconds after `web` started.
- **`P`**: `The 60 Seconds` -- the polls allow 60 seconds; the green runs answered within seconds, and no run measured a first image build on a cold machine.
- **`Q`**: `Contract E, Nothing Leaks` -- no criterion checks the body for a version, host name, or database error; the body is two fixed words by construction.
- **`R`**: `HEAD And Cache-Control` -- seen by hand (item `M`), not held by a criterion.
- **`S`**: `A Silent Database Host` -- a database host that does not answer at all was not tested; only a stopped database, which refuses at once, was (item `N`).
- **`T`**: `Concurrency, Static Files, The Import Path` -- one sync worker; no static files; `web` reaching MariaDB is not tested (spec Not Proven `D` and `F`).
- **`W`**: `I116-AC1` Red Run -- red commit and pre-fix failing run are not shown in the recorded logs.
- **`X`**: `I116-AC2` Red Run And Preview Plant -- red commit and pre-fix failing run are not shown in the recorded logs, and the `preview` planted fault was not run.
