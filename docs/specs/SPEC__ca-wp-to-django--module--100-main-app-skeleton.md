# SPEC: Module -- 100 Main App Skeleton

**File:** `docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md`

v1 | Sun Dec 13 2026 - 08:16 AM (MST)

**Status:** Draft
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--architecture--001-cover-sheet.md`

---

## Summary

The main Django project, running in its own container with its own PostgreSQL database, added to `docker-compose.yml`, and answering one health endpoint on port 8000. It holds no models, no pages, and no API. It exists so every later module lands on something that already runs and is already checked, and so the build method (criteria checked from outside, one planted fault each, an evidence table) is proven once on something small.

## Goals

- **`A`**: `One Command` -- after `cp .env.example .env` and `docker compose up -d`, the main app answers on `http://localhost:8000`.
- **`B`**: `The Defaults That Bite Are Closed` -- each default in [finding `BB`][f-bb] that would break a fresh stack is closed by a criterion below.
- **`C`**: `Versions Pinned` -- the image is built from exact versions ([spec 000, row `0.2`][s000-0]).
- **`D`**: `The Old Stack Untouched` -- WordPress, its database, and phpMyAdmin behave exactly as before.

## Non-Goals

- **`A`**: `Models And The Import` -- the 200 series.
- **`B`**: `The API` -- the 300 series.
- **`C`**: `The Auth Service And The Shared Library` -- the 400 series; this module adds no `auth` service.
- **`D`**: `Pages And Static Files` -- the 500 series. This module serves no stylesheet and no template.
- **`E`**: `Production Hardening` -- TLS, secure cookies, and worker tuning are not set here.

## Decisions

| Decision | Value |
|----------|-------|
| `100.1` Where the project lives | `backend/`, with the settings package `backend/config/` and `backend/manage.py`. Reason: [spec 000, row `0.3`][s000-0], [finding `AQ`][f-aq]. |
| `100.2` Runtime packages | `Django==6.1.4`, `psycopg[binary]==3.3.10`, and `gunicorn==27.0.1` in `backend/requirements.txt`, and nothing else. Reason: [D10][d10], [Version Facts][version-facts]. |
| `100.3` Check packages | Ruff, pytest, and pytest-django in `backend/requirements-dev.txt`, each pinned to one exact version. Reason: [spec 000, row `0.7`][s000-0]. |
| `100.4` The image | `backend/Dockerfile`, from `python:3.13-slim`, built with the repository root as its context. Packages are installed while the image is built. The process runs as a user that is not root. Reason: [finding `AQ`][f-aq], [finding `AR`][f-ar]. |
| `100.5` The app server | gunicorn, told to listen on `0.0.0.0:8000`. Left alone it listens on `127.0.0.1:8000`, which nothing outside the container can reach. Reason: [finding `BB`][f-bb]. |
| `100.6` Compose | Two services are added to the shipped `docker-compose.yml`: `web` (port `8000:8000`, waits for `web-db` to be healthy) and `web-db` (`postgres:18`, a health check, the named volume `web_db_data` mounted at `/var/lib/postgresql`). No shipped service, volume, or port is changed. Both sit on the default compose network, where the importer will later reach MariaDB. Reason: [finding `BB`][f-bb], [finding `BA`][f-ba], [finding `BC`][f-bc]; the lead allowed additions to this shipped file (log entry pending). |
| `100.7` Settings from the environment | `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` (off unless set to `1`), `DJANGO_ALLOWED_HOSTS` (a comma-separated list), and the database host, name, user, and password. Compose gives each a default for local use, the way the shipped file does for MariaDB, so the stack starts from a fresh clone. Allowed hosts are never `*`. Reason: [finding `BB`][f-bb]. |
| `100.8` Time and URLs | `USE_TZ = True`, `TIME_ZONE = "UTC"`, and `APPEND_SLASH = True`, each written out in settings, not left to a default. Reason: [finding `F`][f-f], [finding `AV`][f-av]. |
| `100.9` Migrations | The container runs `manage.py migrate` before it starts gunicorn. Reason: [finding `BB`][f-bb]. |
| `100.10` The health endpoint | `GET /healthz/` answers with JSON and no login. It shows no version number and no setting. Reason: [finding `BB`][f-bb]. |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### Contract

- **`A`**: `Healthy` -- `GET /healthz/` MUST answer `200` with the JSON body `{"status": "ok", "database": "ok"}` when the app can run a query on its database.
- **`B`**: `Database Down` -- when the app cannot reach its database, `GET /healthz/` MUST answer `503` with `{"status": "unavailable", "database": "unavailable"}`, and MUST answer within 5 seconds. It MUST NOT answer `500` and MUST NOT hang.
- **`C`**: `Methods` -- the endpoint MUST accept `GET` and `HEAD` only. Any other method MUST get `405`.
- **`D`**: `No Caching` -- the response MUST carry `Cache-Control: no-store`.
- **`E`**: `Nothing Leaks` -- the body MUST NOT hold a version, a host name, a setting, or an error message from the database.

### Files

```txt
backend/
  Dockerfile
  entrypoint.sh            migrate, then start gunicorn on 0.0.0.0:8000
  manage.py
  requirements.txt
  requirements-dev.txt
  pyproject.toml           Ruff and pytest settings
  config/
    __init__.py
    settings.py            reads the environment; fails at start when the secret key is missing
    urls.py                one route: healthz/
    health.py              the health view
    wsgi.py
  tests/
    acceptance/            one test per criterion, plain HTTP against the running stack
docker-compose.yml         two services added: web, web-db
README.md                  one section added: how to run the main app and its checks
```

### Rules For The Build

- **`A`**: `Tests First` -- the acceptance tests MUST be written first, shown failing, and committed before any code under `backend/config/`. After that commit they MUST NOT be changed to fit the code.
- **`B`**: `Tests From Outside` -- each acceptance test MUST call the running stack over HTTP at `BASE_URL` (default `http://localhost:8000`) and MUST NOT import anything from `backend/config/`. A test that needs the stack stopped or restarted MAY run `docker compose` to do it.
- **`C`**: `Test Names` -- each test name MUST carry its criterion: `test_i19_ac1_...` for `I19-AC1`.
- **`D`**: `Every Fault Planted` -- for each criterion the build MUST apply the planted fault, show its test failing, and remove the fault. The evidence table in the build pull request records all three states: failed before, passes now, caught its fault.
- **`E`**: `Doc Comments` -- every module, class, and function MUST carry a doc comment saying what it does and why, with a `See:` line holding the full URL of the row or finding behind it ([spec 000, row `0.6`][s000-0]).
- **`F`**: `Tags Confirmed Before Pinning` -- the versions in row `100.2` are confirmed. Each version in row `100.3` MUST be confirmed to exist before it is pinned. A tag that cannot be confirmed is a stop: report it, do not guess.
- **`G`**: `Shipped Files` -- the build MAY add to `docker-compose.yml` and `README.md`. It MUST NOT change or remove a line that shipped in them, and MUST NOT touch any other shipped file, including `Makefile` and `.env.example`.
- **`H`**: `No Secret In The Repository` -- the local default for `DJANGO_SECRET_KEY` in compose MUST be an obvious placeholder that names itself as local only, and the README MUST say to replace it anywhere but a laptop.

## Acceptance Criteria

Each test starts from the stack as `docker compose up -d` leaves it, unless its Given says otherwise.

- **`I19-AC1`**: Given a fresh clone with `.env` copied from `.env.example` and `docker compose up -d` run, When `GET http://localhost:8000/healthz/` is called from the host within 60 seconds, Then the status is `200` and the JSON body has `status` equal to `ok` and `database` equal to `ok`. Planted fault: gunicorn is started with no bind address, so it listens on `127.0.0.1` inside the container.
- **`I19-AC2`**: Given the stack is up, When `GET /healthz/` is called with the header `Host: not-this-site.example`, Then the status is `400`. Planted fault: `DJANGO_ALLOWED_HOSTS` is set to `*`.
- **`I19-AC3`**: Given the stack is up with `DJANGO_DEBUG` unset, When `GET /no-such-page/` is called, Then the status is `404` and the body does not contain the text `DEBUG = True`. Planted fault: debug mode is on by default.
- **`I19-AC4`**: Given the stack is up and `web-db` is then stopped, When `GET /healthz/` is called, Then the status is `503`, the JSON body has `database` equal to `unavailable`, and the answer arrives within 5 seconds. Planted fault: the view answers `200` without running a query.
- **`I19-AC5`**: Given the stack is up, When `GET /healthz` is called with no trailing slash and redirects are not followed, Then the status is `301` and the `Location` header ends in `/healthz/`. Planted fault: `APPEND_SLASH` is set to `False`.
- **`I19-AC6`**: Given the stack is up, When `POST /healthz/` is called, Then the status is `405`. Planted fault: the view answers every method.
- **`I19-AC7`**: Given the stack was brought up, then taken down with `docker compose down` (volumes kept), then brought up again, When `GET /healthz/` is called within 60 seconds, Then the status is `200`. Planted fault: the `web-db` volume is mounted at `/var/lib/postgresql/data`, where PostgreSQL 18 cannot start.
- **`I19-AC8`**: Given the stack is up, When `GET http://localhost:8080/` is called, Then the status is `200`: the WordPress site still answers. Planted fault: the `web` service is published on host port `8080`.

## Not Proven

- **`A`**: `The Pins` -- no criterion reads a version, because the endpoint shows none on purpose. The pins are shown by the output of `pip freeze` inside the built image, pasted into the build pull request.
- **`B`**: `Not Root` -- that the process does not run as root is shown by the Dockerfile and by `docker compose exec web id` in the build pull request, not by a criterion.
- **`C`**: `The 60 Seconds` -- the time limit in `I19-AC1` and `I19-AC7` was not measured on this build. Delta's own destination answered about 2 seconds after start ([Not Required, item `N`][not-required]); 60 is headroom for a first image build, not a measured need.
- **`D`**: `More Than One Request At Once` -- gunicorn's default is one worker. How many workers and threads the app runs is decided with the write endpoint, where it changes behavior ([finding `AE`][f-ae]).
- **`E`**: `make up` -- the shipped `Makefile` starts three named services, so `make up` does not start `web`. The criteria use `docker compose up -d`, the command in `CHALLENGE.md` line 24.
- **`F`**: `The Import Path` -- that `web` can reach MariaDB over the compose network is not tested here. The import module tests it.

## Unresolved Questions

- **`A`**: `make up` -- issue #19 says the skeleton runs with `make up`. It cannot without a change to the shipped `Makefile`, which the lead has not allowed. My recommendation is to keep `docker compose up -d` as the command and correct the issue's wording, since `CHALLENGE.md` line 24 uses it.
- **`B`**: `The Log Entry For Shipped Files` -- row `100.6` leans on the lead's word that additions to `docker-compose.yml` and `README.md` are allowed. That word has no decision log entry yet. My recommendation is to add it before this spec becomes `Active`.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the main app skeleton, ten decisions, eight criteria with planted faults. |

[s000-0]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#0-across-the-whole-build
[version-facts]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#version-facts
[not-required]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
[f-f]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-f
[f-ae]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ae
[f-aq]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aq
[f-ar]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ar
[f-av]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-av
[f-ba]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ba
[f-bb]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
[f-bc]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bc
[d10]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d10-the-versions-are-the-ones-delta-proved
