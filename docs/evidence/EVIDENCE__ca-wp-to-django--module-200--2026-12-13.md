# Evidence: Module 200 Catalog Models And Brand List Endpoint

**File:** `docs/evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md`

v1 | Sun Dec 13 2026 - 05:41 PM (MST)

Issue #26, branch `issue-26-module-200-build`. Spec: `docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md` (v5). Red commit (seal baseline) `71525e4`; green commit `63ce1e2`.

## Commands

- **`A`**: `Where It Ran` -- a `git worktree` at `~/Portfolio/ca-wp-to-django-worktrees/issue-26-module-200-build`. Its folder has another name than the main checkout and no `.env`, so every compose command and test run used `COMPOSE_PROJECT_NAME=ca-wp-to-django` and `COMPOSE_ENV_FILES` set to the main checkout's `.env`, passed by path and never read.
- **`B`**: `Red And Green` -- `cd backend && .venv/bin/pytest tests/acceptance/test_i26_module_200.py -rA -q`. Red, against the stack with no catalog code: `22 failed in 18.85s`, every one a failed assertion (`/api/brands/` answered `404`, or `Given failed: loaddata exited 1` because `catalog.industry` did not exist). Green, after `docker compose up -d --build web` (log: `Applying catalog.0001_initial... OK`): `22 passed in 21.12s`. After every fault was removed: `22 passed in 20.87s`.
- **`C`**: `Each Fault` -- apply the edit, `docker compose up -d --build web`, wait for `/healthz/` `200`; for the three model faults (`I26-AC19` to `I26-AC21`) also `manage.py migrate catalog zero` and `manage.py migrate catalog`, so the tables carry the fault. Then `pytest -k "test_i26_acN_"`, then `git checkout --` on the edited files, `git status --porcelain` empty, rebuild, and for a model fault migrate back the same way. Every fault run printed `1 failed, 21 deselected`; every restore left the tree clean.
- **`D`**: `Seal` -- `git diff 71525e4 -- backend/tests` prints nothing. `git diff` on `backend/tests/acceptance/test_i19_module_100.py` prints nothing.
- **`E`**: `Whole Suite` -- `.venv/bin/pytest tests/acceptance -q`: `30 passed in 35.29s` (module 100's eight and module 200's twenty-two).
- **`F`**: `Migrations` -- `manage.py migrate --check` exits `0`; `manage.py makemigrations --check --dry-run` prints `No changes detected`.

## Table

| Criterion | Failed before | Passes now | Caught its fault | Source | Planted fault, as applied | Fault run output (one line) |
|-----------|---------------|------------|------------------|--------|---------------------------|-----------------------------|
| `I26-AC1` | yes | yes | yes | ported: run 5 F40, run 9 B14 and N01 | `pagination_class = None` in `views.py` | `AssertionError: assert [] == {'count': 0, ...'results': []}` |
| `I26-AC2` | yes | yes | yes | ported: run 1 N01 | `average_rating` read from `source="wp_average_rating"` | `'average_rating': 4.2` in the row |
| `I26-AC3` | yes | yes | yes | new: the run 4 F52 and run 9 B11 records hold no command | serializer `fields = "__all__"` | `AssertionError: extra keys: ['body_html', 'body_text', 'created_at', ...` |
| `I26-AC4` | yes | yes | yes | ported: run 6 F30 | `average_rating` as `serializers.DecimalField(max_digits=2, decimal_places=1)` | `AssertionError: b'{"count":1,...` (the raw-body pattern for a bare `4.0` found no match; the full body was cut in the run's output) |
| `I26-AC5` | yes | yes | yes | ported: run 6 F29, run 9 B03 | `Avg("reviews__rating", default=0)` | `'average_rating': 0.0` in the row |
| `I26-AC6` | yes | yes | yes | new: no prior proof named | `SerializerMethodField` returning Python `round(obj.average_raw, 1)` | `'average_rating': 3.2` in the row |
| `I26-AC7` | yes | yes | yes | ported: run 5 F40 | `ordering = "-average_rating"` removed from the view | `assert ['brand-01', 'brand-02'] == ['brand-02', 'brand-01']` |
| `I26-AC8` | yes | yes | yes | ported: run 5 F41, run 7 D24 | `column.desc()` with no `nulls_last` | `assert ['brand-03', ...', 'brand-02'] == ['brand-01', ...', 'brand-03']` |
| `I26-AC9` | yes | yes | yes | ported: run 5 F40 | `ordering_param = "sort"` on the filter, so `ordering` is not read | `assert ['brand-01', 'brand-02'] == ['brand-02', 'brand-01']` |
| `I26-AC10` | yes | yes | yes | ported: run 9 B10, run 4 F54a | `order_by(*expressions)` with no `"id"` | `['brand-01', 'brand-07', 'brand-04', 'brand-19', 'brand-09', ...]` |
| `I26-AC11` | yes | yes | yes | ported: run 5 F40, run 6 F28 | the stock `OrderingFilter` in place of `StrictOrderingFilter` | `status 200, body b'{"count":1,...` |
| `I26-AC12` | yes | yes | yes | ported: run 6 F27 | `filter_backends = [StrictOrderingFilter]`, no filter backend | `{'count': 3, ...}` |
| `I26-AC13` | yes | yes | yes | ported: run 6 F27, run 9 N06 | the cleaned slug list cut to its last value, `[-1:]` | `{'count': 1, ... 'slug': 'brand-02' ...}` |
| `I26-AC14` | yes | yes | yes | ported: run 6 F27, run 5 F40 | `industry = df.CharFilter(field_name="industry__slug")` | `status 200, body b'{"count":0,"next":null,"previous":null,"results":[]}'` |
| `I26-AC15` | yes | yes | yes | ported: run 6 F26 | `page_size = 20` | `AssertionError: 13` (rows on page one) |
| `I26-AC16` | yes | yes | yes | ported: run 6 F26, run 9 N02 | `pagination_class = LimitOffsetPagination` | `status 200, body b'[{"name":"Brand 01",...` |
| `I26-AC17` | yes | yes | yes | ported: run 6 F26 | `page_size_query_param = None` | `AssertionError: 12` |
| `I26-AC18` | yes | yes | yes | ported: run 9 N02 | the `get_page_size` override deleted, so the stock method runs | `status 200, body b'{"count":1,...` |
| `I26-AC19` | yes | yes | yes | ported: run 1 N03 | Brand `slug = models.SlugField(unique=True)` in the model and the migration | `Given failed: loaddata exited 1` (`value too long for type character varying(50)`) |
| `I26-AC20` | yes | yes | yes | ported: run 7 S09, D12 | the rating `CheckConstraint` removed from the model and the migration | `'average_rating': 9.0` in the row; the review loaded |
| `I26-AC21` | yes | yes | yes | ported: run 1 N06, run 7 D17 | `UniqueConstraint(fields=["brand", "reviewer"])` in the model and the migration | `Given failed: loaddata exited 1` (`duplicate key value violates unique constraint "catalog_review_brand_reviewer"`) |
| `I26-AC22` | yes | yes | yes | new: no prior proof named | the view made a `ListCreateAPIView` | `status 400, body b'{"short_description":["This field is required."]}'` |

Prior proofs are the audit probes named in each criterion's Prior proof field, which Helper - MacBook Pro extracted from the audit's run records (56 of 56 probes found). A ported test keeps the probe's check with this spec's URL, field names, and rows; `I26-AC2` keeps the probe's own numbers (stored 4.2, twelve reviews adding up to 47), and `I26-AC19` uses the real 51-character slug from run 1 N03.

## How Each Fault Was Caught

- **`G`**: `I26-AC19` And `I26-AC21` -- both failed on the test's Given, the `loaddata` assertion in `plant()`, not on the final check. The database refused the row the fault forbids: `DataError: ... value too long for type character varying(50)` for the 51-character slug, and `IntegrityError: ... duplicate key value violates unique constraint "catalog_review_brand_reviewer"` for the second review. That refusal is the fault the criterion names.
- **`H`**: `I26-AC22` -- with create allowed, the POST reached the serializer and answered `400` for a missing field rather than `201`. Either way it is not `405`.
- **`I`**: `I26-AC20` -- with no check the review rated 9 loaded, and the row read `average_rating` `9.0` with a count of 1.

## Observed, Not A Criterion

- **`J`**: `The SQL Of One Request` (spec Not Proven `A`) -- `manage.py shell` with `CaptureQueriesContext` and the test client, on `GET /api/brands/?industry=insurance&ordering=-average_rating&page_size=5`: `status 200 queries 3`. The three, cut to their shape:
  - **`j1`**: `The Industry Check` -- `SELECT ... FROM "catalog_industry" WHERE "catalog_industry"."slug" IN ('insurance')`. The filter checks each slug against the stored ones; it runs once per request, not per brand.
  - **`j2`**: `The Total` -- `SELECT COUNT(*) FROM (SELECT "catalog_brand"."id" ... LEFT OUTER JOIN "catalog_review" ... GROUP BY 1) subquery`.
  - **`j3`**: `The Page` -- `SELECT "catalog_brand".*, AVG("catalog_review"."rating") AS "average_raw", COUNT("catalog_review"."id") AS "review_count", ROUND((AVG("catalog_review"."rating"))::numeric(1000, 15), 1) AS "average_rating", "catalog_industry".* FROM "catalog_brand" LEFT OUTER JOIN "catalog_review" ... INNER JOIN "catalog_industry" ... GROUP BY "catalog_brand"."id", "catalog_industry"."id" ORDER BY 18 DESC NULLS LAST, "catalog_brand"."id" ASC LIMIT 1`. Column 18 is `average_raw`, the unrounded average (decision `200.12`); the average, the count, and the industry come in this one query (decision `200.13`).
  - **`j4`**: `With No Parameters` -- `GET /api/brands/`: `status 200 queries 2`, the total and the page. Decision `200.13` names those two; the industry check of `j1` is added only when `industry` is sent.
- **`K`**: `No User Table` (spec Not Proven `B`) -- `psql -c "\dt"` in `web-db` lists `catalog_brand`, `catalog_industry`, `catalog_review`, `catalog_reviewer`, and `django_migrations`, and nothing else: no `auth_user`, no `auth_permission`, no session table.
- **`L`**: `Contract E And F` -- `curl -I` on `/api/brands/` gave `200`; `OPTIONS` gave `200`; the `GET` response headers hold `Content-Type: application/json` and no `Set-Cookie`.
- **`M`**: `An Empty Industry` (spec Not Proven `G`) -- `GET /api/brands/?industry=` answered `200` with the one planted brand: an empty value is no filter, as decision `200.7` says. The stock filter answers `400` there (run 9 N06), so the field drops empty values before it checks.
- **`N`**: `The Pins` -- `docker compose exec web pip freeze` printed `asgiref==3.13.0`, `Django==6.1.4`, `django-filter==26.2`, `djangorestframework==3.18.3`, `gunicorn==27.0.1`, `psycopg==3.3.10`, `psycopg-binary==3.3.10`, `sqlparse==0.6.1`. The two new packages bring in nothing else (each requires only `Django>=5.2`: `pyproject.toml` line 33 of `djangorestframework` 3.18.3 and line 31 of `django-filter` 26.2, read with Context7 at those tags).
- **`O`**: `Option B` -- not taken. Every Option A row held: the framework served the endpoint with `django.contrib.auth` not installed (`UNAUTHENTICATED_USER` `None`, `rest_framework/request.py` lines 413 to 416 at 3.18.3); django-filter took a repeated value and refused an unknown one; both refusals extend the stock classes without copying their inner code; PostgreSQL rounded `3.25` to `3.3` (the ORM casts the average to `numeric` before `ROUND`, `django/db/models/functions/mixins.py` lines 7 to 25 at 6.1.4); `loaddata --format=json -` read standard input through `docker compose exec -T`.
- **`P`**: `An Empty Ordering` -- not stated by the spec. `ordering=` with no value is read as no `ordering`, so the default sort applies; any other value outside the four answers `400`.
- **`Q`**: `The Page Selects Every Brand Column` -- the page query of `j3` reads `body_html`, `body_text`, and the other columns a row does not show. Nothing in the spec forbids it; trimming it with `.only()` is left for module `220`'s scale plan.

## Not Proven

- **`R`**: `One Query For The Rows` -- spec Not Proven `A`; shown by the SQL in item `J`, not by a test.
- **`S`**: `No User Table` -- spec Not Proven `B`; shown by the table list in item `K`.
- **`T`**: `The Tie-Breaker's Fault Is Caught By Circumstance` -- spec Not Proven `C`. Here the fault run returned `brand-01, brand-07, brand-04, brand-19, ...`, so PostgreSQL 18 did not return the rows in either load order; another version could still return them by id by chance.
- **`U`**: `Fields No Row Shows`, `A Second Join`, `Ascending Order With Nulls`, `Speed At Scale` -- spec Not Proven `D`, `E`, `F`, and `H`, unchanged.
- **`V`**: `Parameters That Are Ignored Or Empty` -- spec Not Proven `G`; the empty `industry` was seen by hand (item `M`), not held by a test.
- **`W`**: `A Fresh Clone` -- every run here was on this worktree and its running stack, not on a new clone with a cold image build.
