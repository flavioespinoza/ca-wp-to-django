# Gemini Answer: Probe Of The Finished Build, Neon 1

**File:** `docs/gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--neon-1--2026-12-18.md`

Saved copy of a Gemini answer, Dec 18 2026, 2:24 AM (MST): a blind probe of the finished build, a zip of `main` at `048d126` with no history. Each run was a new chat. The text is as Gemini wrote it; the status and severity menus of its tables did not survive the copy. Every finding is a lead until checked; what was checked and what came of it is in [the report](../reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md).

---

=== TAB: Tab 1
Gemini - Probe 3 - Finished Work
Audit Date: December 18, 2026Target Archive: finished-work--prove.zip (unmodified; all tests ran outside the extracted tree in an isolated runtime directory)Bar: Judged against CHALLENGE.md, README.md, and docs/. Every proven finding was re-run and reproduced from a full cold start (fresh PostgreSQL databases, fresh RSA key pair, fresh WordPress imports, restarted Gunicorn servers).
1. How It Was Run and Exact Versions
Docker is not available on the test host, so every component of the Django rebuild (web, auth, shared library, PostgreSQL databases, MariaDB legacy source, SCSS compiler, and React/Vite frontend bundle) was built and run directly on the VM against the unmodified codebase:

OS: Debian GNU/Linux 12 (bookworm), x86_64
Python: 3.13.18 (4 isolated virtualenvs matching the repo's exact pinned requirements: web, auth, shared_core, shared_drf)
Node.js / npm: v24.21.0 / npm 11.19.0 (matching backend/Dockerfile Node 24.21.0; host system Node v18.20.4 failed Vite 8.4.3 / Rolldown startup because Vite 8 requires Node ^20.19.0 || >=22.12.0)|---|
PostgreSQL 15.20 (web-db on 127.0.0.1:54321, auth-db on 127.0.0.1:54322; docker-compose.yml uses postgres:18)
MariaDB 10.11.19 (wp on 127.0.0.1:33061, loaded from db/dump.sql; docker-compose.yml uses mariadb:11)
Pinned Python Packages Installed & Verified:
Django==6.1.4, djangorestframework==3.18.3, djangorestframework-simplejwt==5.5.1, django-filter==26.2, nh3==0.3.8, PyJWT==2.15.1, cryptography==51.0.1, psycopg==3.3.10, PyMySQL==1.2.4, gunicorn==27.0.1, whitenoise==6.12.0, sass-embedded==0.1.5, pytest==9.2.0, pytest-django==4.14.0, ruff==0.17.7, service-auth==1.0.1 (built from shared/)
Pinned Frontend Packages Built & Verified:
react@19.3.1, react-dom@19.3.1, vite@8.4.3, typescript@7.0.2, postcss@8.5.35 (npm ci, tsc --noEmit, vite build -> dist/brand-list.js 226.51 kB, node --test tests/unit/test-list-params.mjs -> 3/3 passed)
Services Run:
auth served via Gunicorn (--workers 2 --threads 4 --timeout 30) on 127.0.0.1:18001
web served via Gunicorn (--workers 2 --threads 4 --timeout 30) on 127.0.0.1:18000
Because backend/config/settings.py:188-189 hardcodes STATIC_ROOT = "/app/staticfiles" (see Finding F11), web was started with an external DJANGO_SETTINGS_MODULE wrapper (probe_web_settings.py) that imports config.settings verbatim and overrides only STATIC_ROOT and STATICFILES_DIRS to local writable paths after running manage.py compile_scss and vite build. No file inside the extracted project was modified.
Could Not Be Run: Docker / docker compose orchestration and container-only acceptance suites; live WordPress PHP server on port 8080; live headless Chromium/Chrome rendering against localhost (blocked by host browser policy net::ERR_BLOCKED_BY_ADMINISTRATOR). See Section 5 ("What Was Not Checked") for the full list.
2. Executive Summary of Findings
| ID | Finding | Status | Severity | Judged Area(s) | Cold Start |
| F1 | import_wordpress crashes with unhandled ValidationError on average_rating='NaN' or 'Infinity' |  |  | Data modeling & migrations; Reliability & edge cases |  |
| F2 | import_wp_users role parser accepts malformed multi-role wp_capabilities and grants editor role |  |  | Auth & two-service boundary; Data modeling & migrations |  |
| F3 | PATCH /api/brands/<slug>/ coerces JSON integers/floats (123, 3.14) to strings and returns HTTP 200 instead of 400 |  |  | API design & correctness; Auth & two-service boundary |  |
| F4 | Homepage (/) and API (/api/brands/) rank brands in different orders on rounded rating ties (4.94 vs 4.86) |  |  | API design & correctness; Frontend & pages |  |
| F5 | Direct Django Brand creation with an uppercase slug succeeds, then 301-redirects to a 404 (brand permanently unreachable) |  |  | Data modeling & migrations; Frontend & pages |  |
| F6 | Deactivated user's refresh token is not blacklisted on rejected refresh and succeeds (200) if the account is reactivated |  |  | Auth & two-service boundary |  |
| F7 | Repeated query parameters on GET /api/brands/ silently bypass strict validation (ordering, page_size, industry), and undocumented ?page=last returns 200 |  |  | API design & correctness |  |
| F8 | docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md tells reviewers to run make up before acceptance tests, contradicting README.md (make up does not start web or auth) |  |  | Documentation & repo hygiene |  |
| F9 | Homepage (/) and brand detail (/brand/<slug>/) run the unused correlated top_review_subquery(); API pagination COUNT(*) scans all catalog_review rows via Hash Right Join |  |  | Performance & query design |  |
| F10 | Direct Django Brand creation with whitespace-only short_description="   " bypasses derivation and persists blank spaces |  |  | Data modeling & migrations; API design & correctness |  |
| F11 | Non-Docker & archive portability flaws: hardcoded STATIC_ROOT="/app/staticfiles", HTML 404 on slashless auth POST, git-dependent shared test fails outside .git, negative wp_average_rating accepted |  |  | Documentation & repo hygiene; API design & correctness; Reliability & edge cases |  |
3. Detailed Findings (shown)
F1: import_wordpress crashes with an unhandled ValidationError on average_rating='NaN' or 'Infinity'
Status: shown (reproduced from cold start)
Severity: breaks a requirement
Judged Area(s): Data modeling & migrations; Reliability & edge cases
What was done: Cloned db/dump.sql into a scratch MariaDB database wp_probe, updated one brand's wp_postmeta average_rating to 'NaN' (and separately 'Infinity'), and ran python manage.py import_wordpress.
Control: Running import_wordpress on unmodified wp_probe exited 0 (brands: unchanged 5, rejected 0). Setting average_rating='10.0' (numeric overflow for DecimalField(max_digits=2, decimal_places=1)) exited 1 cleanly, printing rejected brand wp_post_id=7: does not fit the catalog: numeric field overflow and importing the other 4 brands and 48 reviews.
What happened: With average_rating='NaN' or 'Infinity', the command aborted with an unhandled Python traceback (exit=1), printed no summary, and wrote nothing:

File ".../backend/catalog/management/commands/import_wordpress.py", line 323, in write: row.save(update_fields=fields)
django.core.exceptions.ValidationError: ['"NaN" value must be a decimal number.']

What should have happened: README.md ("Importing from WordPress") and import_wordpress.py promise that a single bad source row is rejected with a plain one-line reason while all valid rows still import cleanly and a summary is printed.
Root cause: brand_plan() in backend/catalog/management/commands/import_wordpress.py converts the meta value with Decimal(rating) without checking Decimal.is_finite(), so 'NaN' and 'Infinity' pass planning. On row.save(), Django 6.1's DecimalField https://docs.djangoproject.com/en/6.1/ref/models/fields/ raises ValidationError inside to_python(), which is not caught by write() (line 323 only catches (IntegrityError, DataError)).
F2: import_wp_users role parser accepts malformed multi-role wp_capabilities and grants editor role
Status: shown (reproduced from cold start)
Severity: breaks a requirement
Judged Area(s): Auth & two-service boundary; Data modeling & migrations
What was done: Inserted a WordPress user (ID=999, user_login='spoof_role_user') into scratch MariaDB wp_probe with wp_capabilities = 'a:1:{s:10:"subscriber";b:0;s:13:"administrator";b:1;}' (malformed/multi-entry PHP serialized payload claiming a:1: while containing two roles) and ran python manage.py import_wp_users.
Control: Importing the 9 seeded WordPress users maps admin (a:1:{s:13:"administrator";b:1;}) to editor and the 8 subscribers (a:1:{s:10:"subscriber";b:1;}) to reader.
What happened: import_wp_users exited 0 (accounts: created 1, existing 9, rejected 0, missing 0) and created spoof_role_user in auth-db with role = 'editor' (SELECT username, role FROM accounts_account WHERE username='spoof_role_user' -> spoof_role_user|editor).
What should have happened: authservice/accounts/management/commands/import_wp_users.py docstring (lines 35–38) and Module 320 spec require: "exactly one stored value, holding exactly one role, which is a role the map knows... Any other role, or none, is rejected."
Root cause: mapped_role() (authservice/accounts/management/commands/import_wp_users.py:47-51) checks only value.startswith("a:1:{") followed by a substring check if f'"{wp_role}";b:1;' in value: (iterating "administrator" before "subscriber"). It never verifies the full serialized structure or closing brace, allowing extra entries or embedded strings to match administrator and escalate to editor.
F3: PATCH /api/brands/<slug>/ coerces JSON integers and floats to strings and returns HTTP 200
Status: shown (reproduced from cold start)
Severity: breaks a requirement
Judged Area(s): API design & correctness; Auth & two-service boundary
What was done: Sent authenticated editor PATCH http://127.0.0.1:18000/api/brands/acme-insurance/ with {"short_description": 123} and {"short_description": 3.14}.
Control: Sending {"short_description": "Control valid description."} returned HTTP 200; sending {"short_description": ["a"]}, {"short_description": true}, {"short_description": null}, and {"short_description": {}} all returned HTTP 400.
What happened:
{"short_description": 123} -> HTTP 200, persisting "short_description": "123"
{"short_description": 3.14} -> HTTP 200, persisting "short_description": "3.14"
What should have happened: README.md (line 403) states: "What A Body May Hold -- exactly one key, short_description: text, not blank, at most 500 characters. Anything else is 400, and nothing changes."
Root cause: BrandWriteSerializer (backend/catalog/write_serializers.py:22) uses DRF's CharField https://www.django-rest-framework.org/api-guide/fields/, whose to_internal_value() accepts Python int and float values and coerces them via str(data) rather than rejecting non-string JSON types.
F4: Homepage (/) and API (/api/brands/) rank brands differently on rounded rating ties
Status: shown (reproduced from cold start)
Severity: breaks a requirement
Judged Area(s): API design & correctness; Frontend & pages
What was done: Created two brands in web-db: tie-lower-id-386 (id=6, 6 five-star + 1 four-star review -> raw mean 4.8571..., rounds to 4.9) and tie-higher-id-394 (id=7, 15 five-star + 1 four-star review -> raw mean 4.9375, rounds to 4.9). Requested GET /api/brands/ and GET /.
Control: On the 5 seeded brands (where all rounded averages are distinct: 3.9, 3.8, 3.7, 3.5, 3.1), both / and /api/brands/ return identical ordering.
What happened:
GET /api/brands/ top 3: [('tie-higher-id-394', 4.9), ('tie-lower-id-386', 4.9), ('acme-insurance', 3.9)]
GET / top 3: ['tie-lower-id-386', 'tie-higher-id-394', 'acme-insurance']
What should have happened: Both the homepage Featured Brands section and the brand list API should agree on "best rated first" ordering without silently flipping order when two brands share the same 1-decimal rounded display rating.
Root cause: StrictOrderingFilter (backend/catalog/filters.py:18) sorts by unrounded average_raw (-average_raw, id), whereas home() (backend/catalog/page_views.py:48) sorts by the rounded 1-decimal annotation F("average_rating").desc(nulls_last=True), "id", breaking ties on id instead of raw average.
F5: Direct Django Brand creation with an uppercase slug makes the brand permanently unreachable (301 -> 404)
Status: shown (reproduced from cold start)
Severity: breaks a requirement
Judged Area(s): Data modeling & migrations; Frontend & pages
What was done: Created a native Django brand via ORM (as documented in README.md line 325, "Content without WordPress") with slug="UpperCase-Brand", then requested GET /brand/UpperCase-Brand/ and followed its redirect to GET /brand/uppercase-brand/.
Control: A lowercase native brand slug (acme-insurance) returns 200 on /brand/acme-insurance/, and /brand/ACME-INSURANCE/ redirects 301 -> /brand/acme-insurance/ (200).
What happened:
Brand.objects.create(slug="UpperCase-Brand", ...) succeeded without error (Saved b_up.slug='UpperCase-Brand').
GET /brand/UpperCase-Brand/ -> HTTP 301 Location='/brand/uppercase-brand/'
GET /brand/uppercase-brand/ -> HTTP 404
What should have happened: README.md (line 325) states that native Django rows work without WordPress and slugs must be lowercase so /brand/<slug>/ resolves cleanly; Brand should either normalize/enforce lowercase slugs in save()/full_clean() and a database CheckConstraint, or not create unreachable rows.
Root cause: backend/catalog/models.py enforces no lowercase validator or DB constraint on Brand.slug (or Review.slug), while brand_detail() (backend/catalog/page_views.py) unconditionally 301-redirects any slug containing uppercase characters to slug.lower().
F6: Deactivated user's refresh token is not blacklisted on rejected refresh and succeeds if reactivated
Status: shown (reproduced from cold start)
Severity: risk a reviewer will press
Judged Area(s): Auth & two-service boundary
What was done: Logged in as sarah_k to obtain refresh token R1. Ran manage.py set_active sarah_k false. Attempted POST /api/token/refresh/ with R1 (got 401). Then ran manage.py set_active sarah_k true and replayed the exact same R1 to POST /api/token/refresh/.
Control: On an active account, a normal refresh returns 200 and blacklists the token; replaying it returns HTTP 401 {"detail":"Token is blacklisted","code":"token_not_valid"}.
What happened:
While inactive: POST /api/token/refresh/ -> HTTP 401 {"detail":"No active account found for the given token."}
After reactivation: replaying the exact same R1 -> HTTP 200 with brand-new access and refresh tokens.
What should have happened: When a refresh token is presented for a deactivated account (or when an account is deactivated), outstanding refresh tokens should not survive a failed refresh attempt to be reused later if the account is re-enabled.
Root cause: In authservice/accounts/serializers.py, RefreshSerializer.validate() calls refresh.active_account() (raising AuthenticationFailed) before SimpleJWT's ROTATE_REFRESH_TOKENS / BLACKLIST_AFTER_ROTATION https://django-rest-framework-simplejwt.readthedocs.io/en/latest/settings.html blacklist step (refresh.blacklist() — see SimpleJWT Blacklist app https://django-rest-framework-simplejwt.readthedocs.io/en/latest/blacklist_app.html) runs, and set_active false does not blacklist existing OutstandingToken rows.
F7: Repeated query parameters on GET /api/brands/ silently bypass strict validation, and undocumented ?page=last returns 200
Status: shown (reproduced from cold start)
Severity: risk a reviewer will press
Judged Area(s): API design & correctness
What was done: Sent repeated and edge-case query parameters to GET http://127.0.0.1:18000/api/brands/.
Control: Single invalid parameters return 400: ?ordering=bogus -> HTTP 400, ?page_size=bogus -> HTTP 400, ?industry=Insurance -> HTTP 400.
What happened:
?ordering=bogus&ordering=-review_count -> HTTP 200 (silently drops ordering=bogus), while ?ordering=-review_count&ordering=bogus -> HTTP 400
?page_size=bogus&page_size=5 -> HTTP 200 (silently drops page_size=bogus)
?page_size=9999&page_size=5 -> HTTP 200 (silently drops page_size=9999)
?industry=insurance&industry= -> HTTP 200 (silently ignores empty industry=)
?page=last -> HTTP 200 (returns the last page; undocumented)
What should have happened: README.md (lines 447–450) specifies strict 400 errors for invalid ordering, page_size, and industry, and page as "a page number, from 1" (404 otherwise).
Root cause: StrictOrderingFilter.get_ordering() (backend/catalog/filters.py:87) and BrandPagination.get_page_size() (backend/catalog/pagination.py:31) call request.query_params.get(...), which in Django 6.1's QueryDict https://docs.djangoproject.com/en/6.1/ref/request-response/ returns only the last value for a repeated key rather than checking getlist(...). For ?page=last, DRF's PageNumberPagination https://www.django-rest-framework.org/api-guide/pagination/ defaults last_page_strings = ("last",) and BrandPagination does not override it.
F8: docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md instructs reviewers to run make up before acceptance tests, contradicting README.md
Status: shown
Severity: risk a reviewer will press
Judged Area(s): Documentation & repo hygiene
What was done: Compared docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md lines 45–58, Makefile lines 18–19, and README.md line 202.
Control: README.md line 202 explicitly warns: "Use docker compose up -d, not make up: the shipped Makefile starts only db, wordpress, and phpmyadmin."
What happened: how-each-criterion-is-proven.md ("Run It Yourself", lines 45–58) tells a reviewer:

cp .env.example .env
make up

and immediately instructs them to run .venv/bin/pytest tests/acceptance against the running stack. Meanwhile Makefile line 19 is $(COMPOSE) up -d db wordpress phpmyadmin — web, web-db, auth, and auth-db are never started.

What should have happened: Every runbook in docs/ should match README.md and start all services required by the acceptance suite (docker compose up -d).
F9: Unused correlated top_review_subquery() runs on / and /brand/<slug>/, and API pagination COUNT(*) scans all catalog_review rows
Status: shown (reproduced from cold start, including at 100x scale: 500 brands, 6,000 reviews)
Severity: risk a reviewer will press
Judged Area(s): Performance & query design
What was done: Captured exact SQL queries via Django's CaptureQueriesContext on /, /brand/acme-insurance/, /brand/, and /api/brands/, and ran PostgreSQL EXPLAIN ANALYZE on the /api/brands/ pagination COUNT(*) query at 100x scale (500 brands, 6,000 reviews).
Control: /brand/ runs 1 lightweight query (SELECT slug, name FROM catalog_industry ORDER BY 2 ASC, has_top_review_subquery=False).
What happened:
GET / (2 queries): Q1 executes brand_list_queryset(), including the correlated top_review_subquery() (JSONB_BUILD_OBJECT + CHAR_LENGTH(TRIM(body_text)) >= 200), even though home.html never displays top_review.
GET /brand/acme-insurance/ (3 queries): Q1 executes brand_list_queryset(), including the correlated top_review_subquery(), even though brand.html never displays top_review.
GET /api/brands/ (2 queries): Q1 (SELECT COUNT(*) FROM (...)) includes brand_list_queryset()'s LEFT OUTER JOIN catalog_review + GROUP BY. While PostgreSQL 15's planner pruned the unused JSONB_BUILD_OBJECT scalar subquery out of COUNT(*), EXPLAIN ANALYZE showed COUNT(*) still performed a full Seq Scan on catalog_review (rows=6000) + Hash Right Join + HashAggregate (4.53 ms at 6k rows) just to count 500 brand rows.
What should have happened: CHALLENGE.md explicitly emphasizes clean ORM query design and avoiding unnecessary work at scale. Server-rendered pages that do not render top_review should not annotate top_review_subquery(), and brand list pagination count should count filtered Brand rows without joining and grouping all catalog_review rows.
F10: Direct Django Brand creation with whitespace-only short_description="   " bypasses derivation
Status: shown (reproduced from cold start)
Severity: risk a reviewer will press
Judged Area(s): Data modeling & migrations; API design & correctness
What was done: Created a native brand via Brand.objects.create(slug="whitespace-desc-brand", short_description="   ", body_html="<p>Real body text that should become the short description.</p>", ...) and fetched it from GET /api/brands/.
Control: Creating a brand with short_description="" (empty string) derives short_description from body_html cleanly.
What happened: Saved b_ws.short_description='   ', and GET /api/brands/ returned "short_description": "   ".
What should have happened: Module 230 ("Content without WordPress") requires Brand.save() to fill short_description from body_text when blank, and README.md specifies short_description is never blank.
Root cause: _sync_derived_text() in backend/catalog/models.py checks if not self.short_description: instead of if not self.short_description.strip():, so whitespace-only strings evaluate as truthy and skip derivation.
F11: Non-Docker & archive portability flaws (hardcoded /app/staticfiles, HTML 404 on slashless auth POST, git-dependent shared test, negative wp_average_rating)
Status: shown (reproduced from cold start)
Severity: small flaw
Judged Area(s): Documentation & repo hygiene; API design & correctness; Reliability & edge cases
What was done & observed:
Hardcoded Docker STATIC_ROOT: Running unmodified backend/manage.py collectstatic --noinput outside Docker immediately crashed with PermissionError: [Errno 13] Permission denied: '/app/staticfiles' because backend/config/settings.py:188-189 hardcodes STATIC_ROOT = "/app/staticfiles" and STATICFILES_DIRS = ["/app/static"] with no environment variable override (unlike AUTH_PUBLIC_KEY_FILE or WEB_DB_HOST). With WhiteNoise CompressedManifestStaticFilesStorage https://whitenoise.readthedocs.io/en/stable/django.html and Django's staticfiles https://docs.djangoproject.com/en/6.1/ref/contrib/staticfiles/ manifest requirement, templates fail unless STATIC_ROOT is writable and collected.
HTML 404 on slashless auth POST: POST http://127.0.0.1:18001/api/token and POST http://127.0.0.1:18001/api/token/refresh (without trailing slash) returned HTTP 404 with an HTML document (<!doctype html>...<h1>Not Found</h1>), whereas backend explicitly accepts /api/brands/<slug> both with and without a trailing slash (backend/catalog/urls.py:16-17) and Django's APPEND_SLASH / CommonMiddleware https://docs.djangoproject.com/en/6.1/ref/middleware/ (see APPEND_SLASH setting https://docs.djangoproject.com/en/6.1/ref/settings/) does not redirect POST bodies safely.
Archive-unfriendly shared test: Running pytest shared/tests/core on the extracted archive failed 1 of 19 tests (test_i35_ac21_the_readme_commands_run_with_docker_only) with subprocess.CalledProcessError: Command '['git', 'ls-files', ...]' returned non-zero exit status 128 because the zip has no .git directory.
Negative wp_average_rating accepted: Setting WordPress average_rating='-1.0' exited 0 (brands: updated 1) because Brand.wp_average_rating has no non-negative validation.
4. Disproven Suspicions (disproven)
Every item below was actively attacked on the running system and held up cleanly:

NUL bytes (�) in API & Auth inputs (disproven): PATCH /api/brands/acme-insurance/ with {"short_description": "Hello\x00world"}, POST /api/token/ with NUL in username or password, POST /api/token/refresh/ with NUL in refresh, and GET /api/brands/?industry=insurance%00 all returned HTTP 400 ("Null characters are not allowed."), never 500.
Malformed JSON, non-dict payloads, wrong Content-Type (disproven): JSON arrays, strings, null, broken JSON, and empty bodies on PATCH /api/brands/<slug>/ and POST /api/token/ all returned 400; Content-Type: text/plain returned 415.
JWT algorithm confusion & header fuzzing (disproven): Forged alg=none token, HS256 token signed using public.pem bytes as HMAC secret, empty Bearer , two-token Bearer a b, Basic scheme, and refresh token sent as access token all returned HTTP 401 with WWW-Authenticate: Bearer. Reader token on PATCH returned HTTP 403.
Two-service independence & live key rotation (disproven): Stopping auth (18001) still allowed a held editor token to PATCH on web (HTTP 200). Running manage.py rotate_keys immediately rejected old tokens (401) and accepted new tokens (200) on web with no restart. Moving public.pem away returned HTTP 503 on PATCH ({"detail":"Token checking is unavailable."}) while public GET /api/brands/ stayed 200.
WordPress import bad dates, overflow, and empty-source --prune (disproven): Zero-date post_date_gmt = '0000-00-00 00:00:00', average_rating='10.0', and founded_year='--2005' were each rejected cleanly per-row without aborting the run. Running import_wordpress --prune when all 5 published brands had 0 industries rejected all 5 and pruned 0 existing rows.
100x scale latency & N+1 queries (disproven): With 500 brands and 6,000 reviews loaded, warm HTTP latency stayed low (GET /api/brands/ 20.1 ms, ?page=20 28.7 ms, ?page_size=100 24.2 ms, filtered & sorted 13.6 ms, / 18.3 ms, /brand/acme-insurance/ 11.5 ms) with constant 2–3 SQL queries per request (zero N+1 queries).
Static checks, linting, and unit suites (disproven): ruff check and ruff format --check passed across all 89 Python files (shared, authservice, backend); scripts/trust-gates/check-docstrings.py passed (docstrings ok: 145 files checked); shared DRF tests passed 6/6; shared core tests passed 18/18 outside the .git-dependent README test; frontend tsc --noEmit, vite build, and node --test tests/unit/test-list-params.mjs (3/3) passed on Node 24.21.0.
5. What Was Not Checked (not tested)
Docker / docker compose stack & container-only acceptance tests: Docker is not installed on the test VM, so docker compose up -d, backend/Dockerfile, authservice/Dockerfile, shared/Dockerfile, container volume permissions (ro mount on /keys/public), and the Docker-coupled acceptance suites (backend/tests/acceptance/, authservice/tests/acceptance/, test_i35_ac21_the_readme_commands_run_with_docker_only) were not executed.
Live headless browser rendering & visual layout: Launching /usr/bin/chromium and /usr/bin/google-chrome via Playwright against http://127.0.0.1:18000 and http://localhost:18000 was blocked by host browser enterprise policy (net::ERR_BLOCKED_BY_ADMINISTRATOR). Consequently, live DOM interaction, keyboard focus rings, scroll restoration on back/forward, and 375px mobile overflow were not verified in a live browser (frontend TypeScript compilation, Vite bundling, and list-params unit tests were verified).
Live WordPress PHP runtime (:8080) & make bootstrap / make dump: WordPress PHP/Apache was not run; legacy data was verified by loading db/dump.sql directly into MariaDB 10.11.19.
PostgreSQL 18 vs 15 and MariaDB 11 vs 10.11 version-specific differences: Tested on PostgreSQL 15.20 and MariaDB 10.11.19 rather than Docker's postgres:18 and mariadb:11.
Concurrency & slowloris saturation: Simultaneous import_wordpress processes racing on the same catalog and Gunicorn silent-connection saturation (test_i115_idle_connections.py) were not executed.
Documentation site build (mkdocs / typedoc): scripts/docs/build-docs.sh and scripts/docs/check-doc-counts.py against a built site/ directory were not run (running check-doc-counts.py without building site/ reported site_entries=0 as expected).
6. Web Addresses Opened
Every external web address consulted during this audit (official documentation only; no project or repository URLs were opened):

Django 6.1 — Model field reference ( https://docs.djangoproject.com/en/6.1/ref/models/fields/DecimalField https://docs.djangoproject.com/en/6.1/ref/models/fields/) https://docs.djangoproject.com/en/6.1/ref/models/fields/
Django 6.1 — Request and response objects ( https://docs.djangoproject.com/en/6.1/ref/request-response/QueryDict https://docs.djangoproject.com/en/6.1/ref/request-response/) https://docs.djangoproject.com/en/6.1/ref/request-response/
Django 6.1 — Middleware ( https://docs.djangoproject.com/en/6.1/ref/middleware/CommonMiddleware https://docs.djangoproject.com/en/6.1/ref/middleware/,  https://docs.djangoproject.com/en/6.1/ref/middleware/APPEND_SLASH https://docs.djangoproject.com/en/6.1/ref/middleware/) https://docs.djangoproject.com/en/6.1/ref/middleware/
Django 6.1 — Settings ( https://docs.djangoproject.com/en/6.1/ref/settings/APPEND_SLASH https://docs.djangoproject.com/en/6.1/ref/settings/) https://docs.djangoproject.com/en/6.1/ref/settings/
Django 6.1 — The staticfiles app ( https://docs.djangoproject.com/en/6.1/ref/contrib/staticfiles/STATIC_ROOT https://docs.djangoproject.com/en/6.1/ref/contrib/staticfiles/,  https://docs.djangoproject.com/en/6.1/ref/contrib/staticfiles/collectstatic https://docs.djangoproject.com/en/6.1/ref/contrib/staticfiles/,  https://docs.djangoproject.com/en/6.1/ref/contrib/staticfiles/ManifestStaticFilesStorage https://docs.djangoproject.com/en/6.1/ref/contrib/staticfiles/) https://docs.djangoproject.com/en/6.1/ref/contrib/staticfiles/
Django REST framework — Serializer fields ( https://www.django-rest-framework.org/api-guide/fields/CharField https://www.django-rest-framework.org/api-guide/fields/) https://www.django-rest-framework.org/api-guide/fields/
Django REST framework — Pagination ( https://www.django-rest-framework.org/api-guide/pagination/PageNumberPagination.last_page_strings https://www.django-rest-framework.org/api-guide/pagination/) https://www.django-rest-framework.org/api-guide/pagination/
Simple JWT — Settings ( https://django-rest-framework-simplejwt.readthedocs.io/en/latest/settings.htmlROTATE_REFRESH_TOKENS https://django-rest-framework-simplejwt.readthedocs.io/en/latest/settings.html,  https://django-rest-framework-simplejwt.readthedocs.io/en/latest/settings.htmlBLACKLIST_AFTER_ROTATION https://django-rest-framework-simplejwt.readthedocs.io/en/latest/settings.html) https://django-rest-framework-simplejwt.readthedocs.io/en/latest/settings.html
Simple JWT — Blacklist app https://django-rest-framework-simplejwt.readthedocs.io/en/latest/blacklist_app.html
WhiteNoise 6.12.0 — Using WhiteNoise with Django ( https://whitenoise.readthedocs.io/en/stable/django.htmlCompressedManifestStaticFilesStorage https://whitenoise.readthedocs.io/en/stable/django.html) https://whitenoise.readthedocs.io/en/stable/django.html
Node.js Official Distribution Index (to download Node v24.21.0 Linux x64 binary) https://nodejs.org/dist/v24.21.0/node-v24.21.0-linux-x64.tar.xz
