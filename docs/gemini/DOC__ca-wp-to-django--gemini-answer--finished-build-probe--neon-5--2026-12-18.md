# Gemini Answer: Probe Of The Finished Build, Neon 5

**File:** `docs/gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--neon-5--2026-12-18.md`

Saved copy of a Gemini answer, Dec 18 2026, 8:09 AM (MST): a blind probe of the fixed build, a zip of [`2c80731`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/) with no history. The words are as Gemini wrote them; only the markup that broke in the copy was mended. One thing is cut, marked `[left out]`: the id of the folder the zip came from. Every finding is a lead until checked; what was checked and what came of it is in [the report](../reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md) and on [the Gemini page](README.md).

---

neon-5-probe-4 - Report

- **Started:** 2026-12-18 07:50:45 MST (-07:00)
- **Finished:** 2026-12-18 08:09:05 MST (-07:00)
- **Target:** Unpacked archive from Google Drive folder [left out] (2,818 files; kept strictly read-only — zero files modified).
- **Cold-Start Re-Verification:** Completed 2026-12-18 08:08:18 MST (-07:00) after stopping both Gunicorn servers, dropping and recreating both PostgreSQL databases (web, auth), wiping and regenerating the RSA keypair, restoring MariaDB wp from db/dump.sql, running all migrations and imports from scratch, and restarting both services (probe_runs/evidence/cold_start_verification.txt).

## 1. Execution Environment and Exact Versions

The application was run **directly on a Linux virtual machine without Docker** (Debian 12 bookworm, no Docker daemon available). All databases, keys, static assets, and services ran in isolated local directories outside the read-only unpacked repository.

- **Operating System:** Debian 12 (bookworm) Linux VM
- **PostgreSQL:** 15.20 (target in docker-compose.yml is PostgreSQL 18) on 127.0.0.1:5432, separate databases web and auth
- **MariaDB:** 10.11.19 (target in docker-compose.yml is MariaDB 11) on 127.0.0.1:3306, database wp loaded from db/dump.sql (5 brands, 60 reviews, 5 industries, 9 users)
- **Python:** 3.13.18 in three separate virtual environments (venv_shared_core, venv_backend, venv_auth)
- **Pinned Python Packages:** Django==6.1.4, djangorestframework==3.18.3, django-filter==26.2, djangorestframework-simplejwt==5.5.1, PyJWT==2.15.1, cryptography==51.0.1, PyMySQL==1.2.4, nh3==0.3.8, whitenoise==6.12.0, psycopg[binary]==3.3.10, gunicorn==27.0.1, sass-embedded==0.1.5, service-auth==1.0.1, pytest==9.2.0, ruff==0.17.7
- **Node.js & Frontend Tooling:** Node.js v24.21.0 (matching backend/Dockerfile:3), vite 8.4.3, typescript 7.0.2, postcss 8.5.35
- **Application Servers:** Both web (127.0.0.1:8000) and auth (127.0.0.1:8001) served via gunicorn config.wsgi:application --workers 2 --threads 16 --no-control-socket.
- **Non-Docker Static Wrapper:** Because backend/config/settings.py:191-192 hardcodes Docker-only /app/staticfiles and /app/static, the main app ran with a 4-line local settings wrapper importing config.settings and redirecting only STATIC_ROOT and STATICFILES_DIRS to local writable paths after compiling theme.css (6,187 B), main.css (10,828 B), and brand-list.js (227,941 B).

## 2. Executive Summary of Findings

Overall, the finished work is unusually well-engineered and survived almost every security, token-boundary, concurrency, XSS, redirect, and 100x-scale stress test thrown at it. However, adversarial testing from a cold start uncovered 8 real holes (shown): 2 that break an explicit requirement (breaks a requirement), 4 that are substantive risks a reviewer will press (risk a reviewer will press), and **2** smaller flaws (small flaw).

| **ID** | **Finding** | **Status** | **Severity** | **Judged Areas** |
| --- | --- | --- | --- | --- |
| **H1** | Auth service returns HTML 404 instead of JSON on unmatched paths / missing trailing slash | shown | breaks a requirement | 1, 4, 5 |
| **H2** | Main app returns HTML 404 under /api/ instead of JSON | shown | risk a reviewer will press | 1, 4, 5 |
| **H3** | import_wordpress does not validate industry slugs (accepts empty, spaces, slashes, uppercase) | shown | breaks a requirement | 1, 3, 4 |
| **H4** | Concurrent import_wp_users runs race with no advisory lock and falsely reject all 9 accounts; authservice WordPress reader omits socket read/write timeouts | shown | risk a reviewer will press | 1, 4, 5 |
| **H5** | OPTIONS leaks raw Python docstrings and internal GitHub spec URLs via DRF's default SimpleMetadata | shown | small flaw | 1, 3, 5 |
| **H6** | Frontend list-params.ts serializes huge page numbers as 1e+22 / Infinity and leaves duplicate/unknown params uncleaned; brand-answer.ts accepts NaN, negative, and non-integer counts | shown | risk a reviewer will press | 2, 4 |
| **H7** | Paginated GET /api/brands/ wraps COUNT(\*) around the full annotated/joined subquery; brand_detail executes unused top_review subquery (~57% of query time) | shown | risk a reviewer will press | 1, 4 |
| **H8** | Deliverable/runbook friction: .env.example omits all Django/auth variables, STATIC_ROOT/STATICFILES_DIRS hardcode /app/..., Makefile up starts only legacy WordPress, and shared/tests/core fails without .git | shown | small flaw | 6 |

## 3. Detailed Proven Holes (shown)

### H1 — Auth Service Returns HTML 404 Instead of JSON

- **Status:** shown (re-verified from cold start)
- **Severity:** breaks a requirement
- **Judged Areas:** (1) Architectural judgment, (4) The 6 customer pillars, (5) The 8 defended decisions
- **Evidence File:** probe_runs/evidence/cold_start_verification.txt (and probe_runs/evidence/probe_json_errors.txt)
- **What Should Have Happened (Quoted Claims):**
  - authservice/config/responses.py:1: "Answers given when a view cannot: every error of this service is JSON with one fixed text (decision 310.15)."
  - authservice/config/urls.py:17: "# JSON like every other answer of this service (decision 310.15)."
  - authservice/config/urls.py:18-19 defines handler400 and handler500 as JSON handlers, but omits handler404. Per the [Django 6.1 HTTP views documentation](https://docs.djangoproject.com/en/6.1/topics/http/views/), omitting handler404 causes Django to fall back to django.views.defaults.page_not_found, which renders an HTML document.
- **What Was Done:**
  - curl -sS -i -X POST http://127.0.0.1:8001/api/token -H "Content-Type: application/json" -d '{"username":"sarah_k","password":"x"}' (omitting trailing slash with APPEND_SLASH=False)
  - curl -sS -i http://127.0.0.1:8001/api/nonexistent/
- **What Happened (Cold-Start Raw Output):**
  - Both requests returned HTTP/1.1 404 Not Found with Content-Type: text/html; charset=utf-8 and body \<!doctype html>\<html lang="en">\<head>\<title>Not Found\</title>\</head>\<body>\<h1>Not Found\</h1>\<p>The requested resource was not found on this server.\</p>\</body>.
- **Control (Normal Case Working):**
  - curl -sS -i -H "Host: evil.example" http://127.0.0.1:8001/api/token/ returned HTTP/1.1 400 Bad Request, Content-Type: application/json, body {"detail": "Bad request."}.
- **Why It Matters:** Any JSON API client calling /api/token without a trailing slash (or hitting an unknown path on the auth service) receives HTML instead of JSON and fails JSON parsing, directly contradicting decision 310.15.

### H2 — Main App Returns HTML 404 Under /api/ Instead of JSON

- **Status:** shown (re-verified from cold start)
- **Severity:** risk a reviewer will press
- **Judged Areas:** (1) Architectural judgment, (4) The 6 customer pillars, (5) The 8 defended decisions
- **Evidence File:** probe_runs/evidence/cold_start_verification.txt (and probe_runs/evidence/probe_json_errors.txt)
- **What Should Have Happened (Quoted Claims):**
  - backend/config/responses.py:1: "Answers given outside the views: errors as JSON under /api/, and old addresses that keep their query string."
  - backend/config/urls.py:21: "# JSON under /api/, HTML elsewhere (decision 200.18)."
  - backend/config/urls.py:20 sets handler404 = "catalog.page_views.page_not_found", which unconditionally renders catalog/not_found.html without checking request.path.startswith("/api/") (unlike handler400 and handler500).
- **What Was Done:**
  - curl -sS -i http://127.0.0.1:8000/api/nonexistent/
- **What Happened (Cold-Start Raw Output):**
  - Returned HTTP/1.1 404 Not Found, Content-Type: text/html; charset=utf-8, Content-Length: 1180, rendering the full HTML template \<title>Page not found - Brand Reviews Challenge\</title>.
- **Control (Normal Case Working):**
  - curl -sS -i -H "Host: evil.example" http://127.0.0.1:8000/api/brands/ returned HTTP/1.1 400 Bad Request, Content-Type: application/json, body {"detail": "Bad request."}.
- **Why It Matters:** Breaks the uniform JSON error boundary under /api/ documented in backend/config/responses.py and decision 200.18.

### H3 — import_wordpress Does Not Validate Industry Slugs

- **Status:** shown (re-verified from cold start)
- **Severity:** breaks a requirement
- **Judged Areas:** (1) Architectural judgment, (3) Builders' understanding and defensibility, (4) The 6 customer pillars
- **Evidence File:** probe_runs/evidence/cold_start_verification.txt (and probe_runs/evidence/probe_importers.txt)
- **What Should Have Happened (Quoted Claims):**
  - backend/catalog/management/commands/import_wordpress.py:388 validates brand slugs via usable_slug(post["post_name"]) (and review slugs similarly), enforcing that imported slugs are valid URL slugs.
  - However, import_wordpress.py:267-269 builds industry_plans directly as Plan(row["term_id"], {"name": row["name"], "slug": row["slug"]}) without calling usable_slug(). Per the [Django 6.1 Model instance reference](https://docs.djangoproject.com/en/6.1/ref/models/instances/), full_clean() is not called automatically on Model.save(), so SlugField validators never run during import.
- **What Was Done:**
  - Inserted three invalid industry terms into MariaDB wp_terms / wp_term_taxonomy: (9001, 'Empty Slug Ind', ''), (9002, 'Slash & Space', 'bad slug/here'), (9003, 'Upper Ind', 'UPPER-CASE'), alongside a control brand wp_post_id=9901 with post_name='bad slug/here' attached to a valid industry term, then ran python manage.py import_wordpress.
- **What Happened (Cold-Start Raw Output):**
  - All 3 invalid industries were imported without error: industries: created 3, updated 0, unchanged 5, rejected 0.
  - PostgreSQL catalog_industry stored (9001, 'Empty Slug Ind', ''), (9002, 'Slash & Space', 'bad slug/here'), (9003, 'Upper Ind', 'UPPER-CASE').
  - Querying GET /api/brands/?industry= returned all 5 brands (count= 5), meaning an empty-slug industry is unfilterable via the API.
- **Control (Normal Case Working):**
  - In the exact same command run, control brand wp_post_id=9901 with post_name='bad slug/here' was cleanly rejected: rejected brand wp_post_id=9901: slug 'bad slug/here' is not one WordPress writes, so no page could answer at it (brands: rejected 1, exit code 1).
- **Why It Matters:** Asymmetric validation in the importer allows malformed or empty slugs into PostgreSQL catalog_industry, breaking API filtering and URL assumptions.

### H4 — Concurrent import_wp_users Runs Race Without an Advisory Lock (Plus Missing PyMySQL Socket Timeouts)

- **Status:** shown (re-verified from cold start)
- **Severity:** risk a reviewer will press
- **Judged Areas:** (1) Architectural judgment, (4) The 6 customer pillars, (5) The 8 defended decisions
- **Evidence File:** probe_runs/evidence/cold_start_verification.txt (and probe_runs/evidence/probe_importers.txt)
- **What Should Have Happened (Quoted Claims):**
  - import_wordpress protects against overlapping runs using PostgreSQL's session advisory lock pg_try_advisory_lock(220020) (decision 220.20) and sets 30-second socket timeouts (read_timeout=SILENCE_LIMIT, write_timeout=SILENCE_LIMIT in backend/catalog/wp_source.py:70-71).
  - By contrast, import_wp_users.py acquires no PostgreSQL advisory lock, snapshots already before writing, and checks Account.objects.filter(username=username).exists() inside a transaction. In addition, authservice/accounts/wp_source.py:52-62 omits read_timeout and write_timeout; per the [PyMySQL Connection Object documentation](https://pymysql.readthedocs.io/en/latest/modules/connections.html), both default to None (no timeout), risking an indefinite hang if the WordPress database stalls mid-read.
- **What Was Done:**
  - Launched two simultaneous python manage.py import_wp_users processes against a fresh, migrated auth database.
- **What Happened (Cold-Start Raw Output):**
  - Run 1 exited 0: accounts: created 9, existing 0, rejected 0, missing 0.
  - Run 2 exited 1 with 9 false rejections: rejected account wp_user_id=1: the auth database refused the row, followed by rejected account wp_user_id=2..9: the username '...' belongs to another account (accounts: created 0, existing 0, rejected 9, missing 0).
- **Control (Normal Case Working):**
  - Holding PostgreSQL advisory lock 220020 in a separate session and running python manage.py import_wordpress cleanly exited 2 with CommandError: another import is running; nothing was written.
- **Why It Matters:** Running two import_wp_users jobs concurrently (e.g., overlapping cron/deploy hooks) produces misleading conflict errors claiming every WordPress user belongs to another account instead of cleanly refusing the second run.

### H5 — OPTIONS Leaks Internal Python Docstrings and GitHub Spec URLs

- **Status:** shown (re-verified from cold start)
- **Severity:** small flaw
- **Judged Areas:** (1) Architectural judgment, (3) Builders' understanding and defensibility, (5) The 8 defended decisions
- **Evidence File:** probe_runs/evidence/cold_start_verification.txt (and probe_runs/evidence/probe_api_and_auth.txt)
- **What Should Have Happened (Quoted Claims):**
  - backend/config/settings.py:172: "# Django REST Framework, with nothing left to a default (decisions 200.3 and 200.5)"
  - authservice/config/settings.py:142: "# Django REST Framework, with nothing left to a default"
  - Neither REST_FRAMEWORK dictionary sets DEFAULT_METADATA_CLASS, leaving DRF's default rest_framework.metadata.SimpleMetadata active. Per the [Django REST Framework Metadata documentation](https://www.django-rest-framework.org/api-guide/metadata/), SimpleMetadata exposes the view's docstring in the description key of OPTIONS responses.
- **What Was Done:**
  - curl -sS -i -X OPTIONS http://127.0.0.1:8000/api/brands/
  - curl -sS -i -X OPTIONS http://127.0.0.1:8001/api/token/
- **What Happened (Cold-Start Raw Output):**
  - Both returned HTTP/1.1 200 OK JSON containing raw Python view docstrings and internal GitHub spec URLs ("See: https://github.com/...") in the "description" field.
- **Control (Normal Case Working):**
  - GET http://127.0.0.1:8000/api/brands/ returned only the 8 documented brand fields (name, slug, industry, average_rating, review_count, headquarters, short_description, top_review) with no internal metadata.
- **Why It Matters:** Directly contradicts the explicit claim "with nothing left to a default" in both services' settings and leaks internal repository/spec URLs over public endpoints.

### H6 — Frontend URL Hygiene and Payload Validation Gaps (list-params.ts and brand-answer.ts)

- **Status:** shown (re-verified from cold start)
- **Severity:** risk a reviewer will press
- **Judged Areas:** (2) Frontend craft, (4) The 6 customer pillars
- **Evidence File:** probe_runs/evidence/cold_start_verification.txt (and probe_runs/evidence/probe_frontend_js.txt)
- **What Should Have Happened (Quoted Claims):**
  - frontend/src/utils/list-params.ts:63-64 validates page only with /^[1-9]\d\*$/ and converts via Number(rawPage) without checking Number.isSafeInteger(page) or an upper bound; it also omits dirty = true when unknown query params, duplicate industry, duplicate page, or duplicate ordering params are present.
  - frontend/src/utils/brand-answer.ts:1: "Reads an answer of GET /api/brands/, and lets through only what the page can draw (decision 420.18)." Yet lines 17 and 28 check only typeof row.review_count === "number" and typeof answer.count === "number", omitting Number.isInteger(...) and >= 0 (and Number.isFinite).
- **What Was Done:**
  - Executed parseListParams, formatListQuery, and readBrandAnswer directly under Node.js v24.21.0 (probe_runs/probe_frontend_js.mjs) against edge inputs and normal controls.
- **What Happened (Cold-Start Raw Output):**
  - 22-digit page: parsed={"params":{"industries":[],"ordering":"-average_rating","page":1e+22},"dirty":false} -> url_query="?page=1e%2B22", api_query="?ordering=-average_rating&page=1e%2B22".
  - 315-digit page: page becomes Infinity, dirty: false, url_query="?page=Infinity".
  - Duplicate industry=insurance&industry=insurance, unknown ?foo=bar, duplicate page=2&page=3, and duplicate ordering=... all returned dirty=false, so useListParams does not replace/clean the address bar on load.
  - readBrandAnswer accepted negative review_count: -5, fractional review_count: 1.5, count: NaN, and count: -1 as valid (result={"count":-1,"len":1}).
- **Control (Normal Case Working):**
  - Valid query ?industry=insurance&ordering=review_count&page=2 parsed cleanly (dirty: false, url="?industry=insurance&ordering=review_count&page=2").
  - Invalid average_rating: 99 and top_review.reviewer_name: null were rejected by readBrandAnswer (A brand is left out: its row is not in the API's shape.).
- **Why It Matters:** Hand-editing the URL bar with huge page numbers, duplicate keys, or unknown parameters leaves dirty or scientific-notation/Infinity URLs in the browser and API requests; malformed numeric counts pass the client guard.

### H7 — Unnecessary Full Join/Group-By in Pagination COUNT(\*) and Unused top_review Subquery on brand_detail

- **Status:** shown (re-verified from cold start at 100x seed scale: 500 brands, 6,000 reviews)
- **Severity:** risk a reviewer will press
- **Judged Areas:** (1) Architectural judgment, (4) The 6 customer pillars
- **Evidence File:** probe_runs/evidence/cold_start_verification.txt (and probe_runs/evidence/probe_scale_and_sql.txt)
- **What Should Have Happened (Quoted Claims):**
  - CHALLENGE.md asks how the architecture holds at 100x data volume and avoids wasted queries/work.
  - backend/catalog/page_views.py:65 executes brand_obj = brand_list_queryset().filter(slug__in=slug_forms(slug)).first() even though brand.html never renders top_review (acknowledged briefly in README under "With More Time").
  - DRF's PageNumberPagination (see [Django REST Framework Pagination documentation](https://www.django-rest-framework.org/api-guide/pagination/)) calls queryset.count() on the annotated brand_list_queryset().
- **What Was Done:**
  - Seeded 500 brands and 6,000 reviews (100x seed scale), measured HTTP latency, RSS memory, SQL queries via CaptureQueriesContext, and EXPLAIN (ANALYZE, BUFFERS) on PostgreSQL 15.20.
- **What Happened (Cold-Start Raw Output):**
  - GET /api/brands/ executed 2 queries (19.2–40.9 ms median HTTP latency, 76.4 MB RSS), but q1 was SELECT COUNT(\*) FROM (SELECT (SELECT JSONB_BUILD_OBJECT(...)) ... GROUP BY ...) — wrapping the annotated/joined/grouped queryset instead of counting Brand rows directly.
  - On brand_detail, EXPLAIN (ANALYZE, BUFFERS) showed SubPlan 1 (top_review correlated subquery) took 0.060 ms out of 0.154 ms total execution time (~39% on cold-start run; 57% on prior warm run) and 8 of 21 shared buffer hits for data the template discards.
- **Control (Normal Case Working):**
  - Sorting (-average_rating, average_rating) kept NULLS LAST and deterministic slug tie-breaking across all 500 brands, with review_detail running in 1 query (0.000s) and brand_list API staying strictly at 2 queries for both page_size=12 and page_size=100 (no N+1).
- **Why It Matters:** While latency is very healthy at 100x (500 brands / 6,000 reviews), a reviewer pushing on scaling will immediately notice the wrapped COUNT(\*) over the joined/annotated subquery and the dead top_review subquery on every brand detail page view.

### H8 — Deliverable, .env.example, Non-Docker Static Paths, and Zip-Archive Test Friction

- **Status:** shown (re-verified from cold start)
- **Severity:** small flaw
- **Judged Areas:** (6) Handed-in deliverable, README accuracy, and runnability
- **Evidence File:** probe_runs/evidence/cold_start_verification.txt (and probe_runs/evidence/existing_shared_core.txt)
- **What Should Have Happened (Quoted Claims):**
  - .env.example:1: "# Copy to .env and adjust if needed. Defaults work for the challenge out of the box." Yet .env.example lists ONLY legacy WordPress variables (MYSQL_ROOT_PASSWORD, WORDPRESS_DB_\*, WP_ADMIN_\*) and omits all Django (DJANGO_SECRET_KEY, ENVIRONMENT, DJANGO_ALLOWED_HOSTS, WEB_DB_\*, DJANGO_SECURE_\*) and auth service (AUTH_SECRET_KEY, AUTH_ALLOWED_HOSTS, AUTH_DB_\*, AUTH_SECURE_\*) variables.
  - backend/config/settings.py:191-192 hardcodes STATIC_ROOT = "/app/staticfiles" and STATICFILES_DIRS = ["/app/static"] if os.path.isdir("/app/static") else [], preventing non-Docker collectstatic / WhiteNoise serving without overriding settings.
  - Makefile:18-19: up: runs docker compose up -d db wordpress phpmyadmin (legacy WordPress stack only, not web, web-db, auth, auth-db).
  - shared/tests/core/test_i35_module_300_readme.py:39 calls git ls-files unconditionally, causing pytest tests/core to fail (CalledProcessError exit 128) when run from a delivered zip archive without .git.
- **Control (Normal Case Working):**
  - All other 22 tests in shared/tests/core (22/23) and all 11/11 tests in shared/tests/drf passed cleanly in isolated virtual environments.
- **Why It Matters:** Minor operational papercuts for a reviewer unpacking and inspecting the submission outside Docker or running make up / reading .env.example.

## 4. Disproven Hypotheses (disproven)

Every suspected vulnerability below was tested on the running system and disproven (the implementation held up):

- **HTML Entity Decoding in Industry Filter Chips (disproven):** brand_list.html passes {{ industries|stored_names|json_script:"brand-list-industries" }}, properly decoding HTML entities before hydrating the React component.
- **Concurrent Refresh Token Replay (disproven):** 10 concurrent POST /api/token/refresh/ threads using the same refresh token yielded exactly 1 200 OK and 9 401 Unauthorized responses (select_for_update + blacklist check held).
- **JWT Forgery & Claim Confusion (disproven):** HS256 symmetric key confusion, alg: none, ver: true (boolean-as-integer), 1-second-expired tokens, refresh token presented as access token, and malformed Authorization headers were all rejected with uniform 401 responses.
- **Live RSA Key Rotation & Corrupt Public Key Handling (disproven):** Running rotate_keys without restarting web immediately rejected previously issued tokens (401) and accepted newly minted tokens (200). Corrupting the public key returned 503 on protected PATCH while public GET /api/brands/ stayed 200.
- **Service Independence (disproven):** Stopping auth completely left web serving GET /api/brands/ (200) and verifying valid JWTs on PATCH (200).
- **Account Deactivation (disproven):** python manage.py set_active sarah_k false immediately blacklisted outstanding refresh tokens (401) and blocked login (401).
- **Open Redirect via OldAddressMiddleware (disproven):** Protocol-relative //evil.example/phish and absolute https://evil.example/phish targets were rejected (404); valid internal redirects returned 301 while preserving ?utm_source=test.
- **Stored XSS in Brand/Review Content & website_url (disproven):** nh3 stripped \<script>, onerror, and javascript: payloads cleanly; rendered HTML contained none, and import_wordpress logged script-sign notices without echoing payloads.
- **100x Scale Sorting, NULLs, and N+1 Queries (disproven):** Both -average_rating and average_rating placed NULL ratings last (NULLS LAST) with deterministic slug tie-breaking, constant 2 queries per API list request, and 19–41 ms median HTTP latency at 500 brands / 6,000 reviews.

## 5. Existing Test Suites and Trust Gates Run

- shared/tests/core: **22 passed, 1 failed** (test_i35_ac21_the_readme_commands_run_with_docker_only failed solely due to missing .git in the unpacked zip — see H8) (probe_runs/evidence/existing_shared_core.txt)
- shared/tests/drf: **11 passed** (probe_runs/evidence/existing_shared_drf.txt)
- ruff check and ruff format --check: **0 issues** across 120 files (probe_runs/evidence/existing_ruff_check.txt, existing_ruff_format.txt)
- scripts/trust-gates/check-docstrings.py --root: **docstrings ok: 178 files checked** (probe_runs/evidence/existing_docstrings.txt)
- manage.py check --deploy: backend **0 issues (0 silenced)**; authservice **0 issues (1 silenced — security.W003)** (probe_runs/evidence/existing_backend_check_deploy.txt, existing_auth_check_deploy.txt)
- Frontend npm run typecheck (tsc --noEmit): **0 errors**
- Frontend unit tests (tests/unit/test-list-params.mjs): **3/3 passed** (probe_runs/evidence/existing_frontend_unit.txt)
- SCSS acceptance tests (test-i31-module-400-scss.test.mjs, test-i185-scss-guard.test.mjs): **16/16 passed** (probe_runs/evidence/existing_scss_acceptance_fixed.txt)

## 6. What Was Not Tested (not tested)

- **Docker Compose Lifecycle & Container Hardening (not tested):** No Docker daemon was available on the test VM. Container image builds, docker-compose.yml healthcheck timing, volume ownership/permissions, and non-root container user constraints were not executed.
- **Live Browser Rendering, Responsive Overflow, Keyboard Focus, and DOM E2E (not tested):** Both /usr/bin/chromium and /usr/bin/google-chrome on the VM are blocked from reaching http://127.0.0.1:8000 and http://localhost:8000 with net::ERR_BLOCKED_BY_ADMINISTRATOR due to the VM's managed policy (/etc/chromium/policies/managed/chrome_policy.json). Pure TypeScript/JavaScript state logic (list-params.ts, brand-answer.ts), SCSS compilation, and all 16 SCSS acceptance tests were tested directly under Node.js v24.21.0, but live browser layout, narrow-viewport overflow, keyboard-only navigation, and DOM focus restoration were not tested.
- **Exact PostgreSQL 18 and MariaDB 11 Engine Deltas (not tested):** Tests ran against PostgreSQL 15.20 and MariaDB 10.11.19 rather than the docker-compose.yml target images (PostgreSQL 18 and MariaDB 11).
- **MkDocs Documentation Site Build (not tested):** The static docs site build was not run.

## 7. Overall Assessment

This is a disciplined, well-structured submission whose core security boundaries (RS256 service separation, key rotation, refresh replay protection, HTML sanitization, open-redirect defense, and N+1 prevention) all held under live adversarial pressure. The two requirement-breaking defects (H1: auth service HTML 404 violating decision 310.15; **H3**: import_wordpress skipping usable_slug() on industries) and four reviewer-pressing risks (**H2**: main app HTML 404 under /api/; H4: concurrent import_wp_users race + missing PyMySQL timeouts; H6: frontend list-params.ts huge-page/dirty-flag and brand-answer.ts count validation gaps; H7: wrapped COUNT(\*) and unused top_review subquery on brand_detail) are all small, surgical fixes rather than architectural flaws, but each is directly reproducible from a cold start and should be addressed before final review
