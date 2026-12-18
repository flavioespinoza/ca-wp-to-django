# SPEC: Module -- 100 Main App Skeleton

**File:** `docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md`

v8 | Fri Dec 18 2026 - 03:24 AM (MST)

**Status:** Active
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
- **`E`**: `Production Hardening` -- TLS and secure cookies are not set here. How many workers and threads the app server runs is decision `100.11`.

## Decisions

| Decision | Value |
|----------|-------|
| `100.1` Where the project lives | `backend/`, with the settings package `backend/config/` and `backend/manage.py`. Reason: [spec 000, row `0.3`][s000-0], [finding `AQ`][f-aq]. |
| `100.2` Runtime packages | Three direct packages in `backend/requirements.txt`: `Django==6.1.4`, `psycopg[binary]==3.3.10`, and `gunicorn==27.0.1`. Every package they bring in is pinned in the same file to the exact version `pip freeze` shows in the built image: `asgiref==3.13.0`, `sqlparse==0.6.1`, and `psycopg-binary==3.3.10`. No other direct package is added. Reason: [D10][d10], [Version Facts][version-facts], [spec 000, row `0.2`][s000-0]. |
| `100.3` Check packages | Ruff, pytest, and pytest-django in `backend/requirements-dev.txt`, each pinned to one exact version, with every package they bring in pinned in the same file. Reason: [spec 000, rows `0.2` and `0.7`][s000-0]. |
| `100.4` The image | `backend/Dockerfile`, from `python:3.13-slim`, built with the repository root as its context. Packages are installed while the image is built. The process runs as a user that is not root. Reason: [finding `AQ`][f-aq], [finding `AR`][f-ar]. |
| `100.5` The app server | gunicorn, told to listen on `0.0.0.0:8000`. Left alone it listens on `127.0.0.1:8000`, which nothing outside the container can reach. It is started with `--no-control-socket`: gunicorn 27 opens a control socket under the user's home folder by default, the app user has no home, and nothing here uses a socket that can resize or stop the server. Reason: [finding `BB`][f-bb], [D17][d17]. |
| `100.6` Compose | Two services are added to the shipped `docker-compose.yml`: `web` (port `8000:8000`, waits for `web-db` to be healthy) and `web-db` (`postgres:18`, a health check, the named volume `web_db_data` mounted at `/var/lib/postgresql`). No shipped service, volume, or port is changed. Both sit on the default compose network, where the importer will later reach MariaDB. Reason: [finding `BB`][f-bb], [finding `BA`][f-ba], [finding `BC`][f-bc], [D15][d15]. |
| `100.7` Settings from the environment | `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` (off unless set to `1`), `DJANGO_ALLOWED_HOSTS` (a comma-separated list), and the database host, name, user, and password. Compose gives each a default for local use, the way the shipped file does for MariaDB, so the stack starts from a fresh clone. Allowed hosts are never `*`. Reason: [finding `BB`][f-bb]. |
| `100.8` Time and URLs | `USE_TZ = True`, `TIME_ZONE = "UTC"`, and `APPEND_SLASH = True`, each written out in settings, not left to a default. Reason: [finding `F`][f-f], [finding `AV`][f-av]. |
| `100.9` Migrations | The container runs `manage.py migrate` before it starts gunicorn. Reason: [finding `BB`][f-bb]. |
| `100.10` The health endpoint | `GET /healthz/` answers with JSON and no login. It shows no version number and no setting. Reason: [finding `BB`][f-bb]. |
| `100.11` Workers and threads | gunicorn is started with `--workers 2 --threads 16`: two worker processes, each with 16 threads, so 32 requests can be served at the same moment and a connection that sends nothing does not stop the others. Chosen by measurement, with the written limit of [Silent Connections](#silent-connections). Reason: [issue #115][i115], [D42][d42], [finding `AE`][f-ae]. |
| `100.12` The environment name | `ENVIRONMENT` MUST be set to one of `development`, `preview`, or `production` (case-sensitive). Missing, empty, or any other value raises `ImproperlyConfigured` at startup naming all three allowed values. It turns nothing else on or off (`DJANGO_DEBUG`, `ALLOWED_HOSTS`, and secrets keep their own variables). `docker-compose.yml` defaults `ENVIRONMENT` to `development`; `.env.example` is unchanged. Reason: [issue #116][i116]. |
| `100.13` Errors in the log | With debug off, every `500` and `503` the app answers is written to the container's log: the path without its query string and, for an unhandled error, its class and its code lines. The message of the error is left out, because it can repeat what the caller sent (PostgreSQL quotes the row it refuses), so no token, password, or request body is written. The framework's default only mails the admins, and this app has none. With `DJANGO_DEBUG=1` the framework's own console output is unchanged. Reason: [issue #183][i183]. |
| `100.14` A health check on `web` | `web` has a container health check that asks its own `/healthz/` on port `8000` from inside the container, with the Python the image already holds (it has no curl). It sends the first host of `DJANGO_ALLOWED_HOSTS` as the Host header, so a changed list cannot make it fail. Without it `docker compose up --wait` called `web` ready once its process ran, before gunicorn listened. Reason: [issue #188][i188], [finding `BB`][f-bb]. |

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
  .gitignore               keeps the local virtual environment and caches out of git
  Dockerfile
  Dockerfile.dockerignore  lets only the files the image copies into the build context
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
    responses.py           the JSON errors under /api/, and the redirect of old addresses (issue #183)
    logs.py                how an error is written to the log (issue #183)
    parsers.py             the JSON parser, with a 400 for a body nested too deeply (issue #183)
    wsgi.py
  tests/
    acceptance/            one test per criterion, plain HTTP against the running stack
docker-compose.yml         two services added: web, web-db
README.md                  one section added: how to run the main app and its checks
docs/evidence/             the evidence file for this module's build
```

### Silent Connections

- **`A`**: `What Went Wrong` -- the server started with one plain worker, which serves one connection at a time and waits for that connection to speak. A browser may open a connection ahead of need and send nothing. That one connection held the only worker until gunicorn's timeout of 30 seconds ended it, and every other visitor waited behind it. Measured on Dec 15 2026: `/brand/` took 31.0 seconds with one silent connection open, and under 0.1 seconds without it ([issue #115][i115]).
- **`B`**: `What Threads Change` -- with `--threads`, gunicorn uses its threaded worker. A worker hands each new connection to a thread, and the thread waits at most 5 seconds for the first byte (`DEFAULT_WORKER_DATA_TIMEOUT` in `gunicorn/workers/gthread.py` of the pinned `27.0.1`, read from the package). If none arrives, the thread is freed and the connection waits on the worker's poller for 2 seconds (`--keep-alive`) and is closed. So a connection that sends nothing holds one thread for 5 seconds, not the whole server for 30. That limit covers only the wait for the first byte: a connection that sends one byte and then stops holds its thread until the client closes it, because the threaded worker sets no time limit after the first byte.
- **`C`**: `The Written Limit` -- 15 silent connections never delay a page. A worker has 16 threads; 15 silent connections cannot hold more than 15 of them, even when one worker takes every one, so each worker keeps a thread free and the page is served at once. The tests hold both services to this number (`I115-AC4`).
- **`D`**: `Beyond The Limit` -- more than 15 depends on how the connections spread over the two workers. The measurement is in [D42][d42]: 20 silent connections did not delay a page when counted from inside the container, and did on the running stack from the host in 1 try of 3 (4.0 seconds); 40 did. Nothing here claims more than 15.
- **`E`**: `Why Not More Threads` -- every thread may hold a database connection while it serves a request. 2 workers of 16 threads is at most 32 connections to PostgreSQL, which allows 100 by default. A larger number lifts the limit and moves toward that ceiling, and a client that opens connections without end still gets past any number. So does a connection that sends its first byte and then stops: it keeps its thread until the client closes it, so 32 of them keep both workers busy for as long as the client likes (measured: 4 of 5 page requests got no answer in 20 seconds on each service, while 15 such connections did no harm).
- **`F`**: `The Real Protection` -- a proxy in front of gunicorn, such as nginx, reads a whole request before it passes it on and drops a connection that stays silent, whether it never sends a byte or stops after the first. That time limit is the proxy's work: gunicorn's threaded worker sets none after the first byte. The README says so in one line. Nothing here installs one.
- **`G`**: `The Auth Service` -- it starts the same way ([module spec 310][s310], decision `310.2`), and `I115-AC3` and `I115-AC4` hold it to the same limit.
- **`H`**: `How It Is Checked` -- `backend/tests/acceptance/test_i115_idle_connections.py` holds `I115-AC1` to `I115-AC6`, listed with their planted faults in [the evidence file][evidence-115]. They are written for [issue #115][i115] and are not criteria of this module's table.

### Rules For The Build

- **`A`**: `Tests First` -- the acceptance tests MUST be written first, shown failing, and committed before any code under `backend/config/`. After that commit they MUST NOT be changed to fit the code.
- **`B`**: `Tests From Outside` -- each acceptance test MUST call the running stack over HTTP at `BASE_URL` (default `http://localhost:8000`) and MUST NOT import anything from `backend/config/`. A test that needs the stack stopped or restarted MAY run `docker compose` to do it.
- **`C`**: `Test Names` -- each test name MUST carry its criterion: `test_i19_ac1_...` for `I19-AC1`.
- **`D`**: `Every Fault Planted` -- for each criterion the build MUST apply the planted fault, show its test failing, and remove the fault. The evidence table in the build pull request records all three states: failed before, passes now, caught its fault.
- **`E`**: `Doc Comments` -- every module, class, and function MUST carry a doc comment saying what it does and why, with a `See:` line holding the full URL of the row or finding behind it ([spec 000, row `0.6`][s000-0]).
- **`F`**: `Tags Confirmed Before Pinning` -- the versions in row `100.2` are confirmed. Each version in row `100.3` MUST be confirmed to exist before it is pinned. A tag that cannot be confirmed is a stop: report it, do not guess.
- **`G`**: `Shipped Files` -- the build MAY add to `docker-compose.yml` and `README.md`. It MUST NOT change or remove a line that shipped in them, and MUST NOT touch any other shipped file, including `Makefile`, `.env.example`, and the root `.gitignore` ([D15][d15]).
- **`H`**: `No Secret In The Repository` -- the local default for `DJANGO_SECRET_KEY` in compose MUST be an obvious placeholder that names itself as local only, and the README MUST say to replace it anywhere but a laptop.

## Acceptance Criteria

Each test starts from the stack as `docker compose up -d` leaves it, unless its Given says otherwise.

- **`I19-AC1`**: Given a fresh clone with `.env` copied from `.env.example` and `docker compose up -d` run, When `GET http://localhost:8000/healthz/` is called from the host within 60 seconds, Then the status is `200` and the JSON body has `status` equal to `ok` and `database` equal to `ok`. Planted fault: gunicorn is started with no bind address, so it listens on `127.0.0.1` inside the container. Prior proof: finding `BB` (run 5 F46 to F49; run 6 F25, F31; run 7 D01, D02).
- **`I19-AC2`**: Given the stack is up, When `GET /healthz/` is called with the header `Host: not-this-site.example`, Then the status is `400`. Planted fault: `DJANGO_ALLOWED_HOSTS` is set to `*`. Prior proof: finding `BB` (run 5 F46 to F49; run 6 F25, F31; run 7 D01, D02).
- **`I19-AC3`**: Given the stack is up with `DJANGO_DEBUG` unset, When `GET /no-such-page/` is called, Then the status is `404` and the body does not contain the text `DEBUG = True`. Planted fault: debug mode is on by default. Prior proof: none.
- **`I19-AC4`**: Given the stack is up and `web-db` is then stopped, When `GET /healthz/` is called, Then the status is `503`, the JSON body has `database` equal to `unavailable`, and the answer arrives within 5 seconds. Planted fault: the view answers `200` without running a query. Prior proof: none.
- **`I19-AC5`**: Given the stack is up, When `GET /healthz` is called with no trailing slash and redirects are not followed, Then the status is `301` and the `Location` header ends in `/healthz/`. Planted fault: `APPEND_SLASH` is set to `False`. Prior proof: finding `AV` (run 4 F22; run 5 F14, F44; run 6 F12, F31; run 7 S29).
- **`I19-AC6`**: Given the stack is up, When `POST /healthz/` is called, Then the status is `405`. Planted fault: the view answers every method. Prior proof: none.
- **`I19-AC7`**: Given the stack was brought up, then taken down with `docker compose down` (volumes kept), then brought up again, When `GET /healthz/` is called within 60 seconds, Then the status is `200`. Planted fault: the `web-db` volume is mounted at `/var/lib/postgresql/data`, where PostgreSQL 18 cannot start. Prior proof: finding `BB` (run 5 F46 to F49; run 6 F25, F31; run 7 D01, D02).
- **`I19-AC8`**: Given the stack is up, When `GET http://localhost:8080/` is called, Then the status is `200`: the WordPress site still answers. Planted fault: the `web` service is published on host port `8080`. Prior proof: Not Required item `M` (run 4 F04; run 5 F01, F05; run 6 F01; run 7 S13 to S15).
- **`I116-AC1`**: Given `ENVIRONMENT` unset, empty, `Production`, or `prod`, When Django loads `config.settings`, Then startup fails with `ImproperlyConfigured` naming `development`, `preview`, and `production`. Planted fault: `ENVIRONMENT` defaults silently to `production`. Prior proof: none.
- **`I116-AC2`**: Given `ENVIRONMENT=production` with `DJANGO_DEBUG=1` (and `ENVIRONMENT=development` with `DJANGO_DEBUG` unset), When `config.settings` loads, Then `DEBUG` follows `DJANGO_DEBUG` only and `ENVIRONMENT` changes no other setting. Planted fault: `ENVIRONMENT=production` forces `DEBUG = False`. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 15 |
| `runtime_seconds_max` | 60 |

- **`A`**: `Where The Numbers Come From` -- 10 criteria (8 from `I19`, plus `I116-AC1` and `I116-AC2`), with half again as headroom, gives 15 tests. The run time is measured: [the evidence file](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-100--2026-12-13.md#commands) records green runs of the 8 tests in 14.43, 14.65, and 14.50 seconds. 60 seconds is about four times the slowest, to leave room for a slower machine. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `The Pins` -- no criterion reads a version, because the endpoint shows none on purpose. The pins are shown by the output of `pip freeze` inside the built image, pasted into the build pull request.
- **`B`**: `Not Root` -- that the process does not run as root is shown by the Dockerfile and by `docker compose exec web id` in the build pull request, not by a criterion.
- **`C`**: `The 60 Seconds` -- the time limit in `I19-AC1` and `I19-AC7` was not measured on this build. Delta's own destination answered about 2 seconds after start ([Not Required, item `N`][not-required]); 60 is headroom for a first image build, not a measured need.
- **`D`**: `More Than One Request At Once` -- gunicorn's default is one worker. Decision `100.11` sets two workers of 16 threads, and [Silent Connections](#silent-connections) says what that holds and what it does not. Two editors saving at once is decision `330.9` of [module spec 330][s330].
- **`E`**: `make up` -- the shipped `Makefile` starts three named services, so `make up` does not start `web`. The criteria use `docker compose up -d`, the command in `CHALLENGE.md` line 24.
- **`F`**: `The Import Path` -- that `web` can reach MariaDB over the compose network is not tested here. The import module tests it.
- **`G`**: `The Declared Fault Of I19-AC2` -- with `DJANGO_ALLOWED_HOSTS` set to `*` the app refuses to start, as row `100.7` requires, so that fault never reaches a running app and the test fails with no answer, not with a `200`. The build added a second fault, set past the start check, to show the `400` assertion failing against a `200`; it is recorded in [the module 100 evidence][evidence-100].
- **`H`**: `A Database Host That Does Not Answer` -- `I19-AC4` was run with `web-db` stopped, which refuses a connection at once. A host that stays silent, where the connect timeout does the work, was not run.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the main app skeleton, ten decisions, eight criteria with planted faults. |
| Dec 13 2026 | v2 | Brought in line with the build (pull request #22). Row `100.2` said "and nothing else", which clashed with spec 000 row `0.2`; it now names the three direct packages and pins every package they bring in, and row `100.3` does the same for the check packages. Row `100.5` gains the control socket flag the build needed (D17). The file list gains `backend/.gitignore`, `backend/Dockerfile.dockerignore`, and `docs/evidence/`. Row `100.6` and Rule G link D15. Two Not Proven items come from the build's evidence. Both unresolved questions are closed: the README now tells readers to use `docker compose up -d`, and D15 records the lead's word on shipped files. Status is Active. No criterion and no planted fault changed. |
| Dec 13 2026 | v3 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 12 tests, and at most 60 seconds for one green run. The run time rests on three measured green runs. No decision and no criterion changed. |
| Dec 13 2026 | v4 | Each of the eight criteria gains its `Prior proof` field, which the spec method page has required since its second version: five name an audit finding with its run and claim ids, three say none. Nothing else in a criterion changed, word for word, so the sealed tests of this module are untouched. This module was built before the field existed, so its eight tests were written new and none was ported from the audit. |
| Dec 15 2026 | v5 | One silent connection froze the app for 30 seconds ([issue #115][i115]). New decision `100.11`: two workers of 16 threads. New design section Silent Connections, with the written limit of 15. Non-Goal `E` and Not Proven item `D`, which left the worker count open, now point to it. No criterion and no sealed test of this module changed. |
| Dec 15 2026 | v6 | Added `100.12` (version 5 and `100.11` on its own branch; [issue #115][i115] holds that number), `I116-AC1`, and `I116-AC2` for [issue #116][i116]: `ENVIRONMENT` validation (`development`, `preview`, `production`) and isolation from behavior flags; updated `test_count_max` to 15. |
| Dec 17 2026 | v7 | Added decision `100.13` for [issue #183][i183]: an unhandled error is logged with its path, its class, and its code lines, and without its message. Added `responses.py`, `logs.py`, and `parsers.py` to Files. Tests `I183-AC6` and `I183-AC7` in `backend/tests/acceptance/test_i183_server_plumbing.py`. No criterion and no budget number changed. |
| Dec 18 2026 | v7 | Added decision `100.14`, a container health check on `web`, and the acceptance tests of [issue #188][i188] in `backend/tests/acceptance/test_i188_health_checks.py`. No criterion of `I19` or `I116` changed. |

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
[d17]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d17-gunicorns-control-socket-is-off
[d15]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d15-additions-to-two-shipped-files-and-nothing-else
[evidence-100]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--module-100--2026-12-13.md
[i115]: https://github.com/flavioespinoza/ca-wp-to-django/issues/115
[d42]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down
[s310]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
[s330]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
[evidence-115]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/evidence/EVIDENCE__ca-wp-to-django--issue-115--2026-12-15.md
[i116]: https://github.com/flavioespinoza/ca-wp-to-django/issues/116
[i183]: https://github.com/flavioespinoza/ca-wp-to-django/issues/183
[i188]: https://github.com/flavioespinoza/ca-wp-to-django/issues/188
