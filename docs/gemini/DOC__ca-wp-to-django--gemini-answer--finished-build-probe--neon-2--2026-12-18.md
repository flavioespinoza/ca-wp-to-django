# Gemini Answer: Probe Of The Finished Build, Neon 2

**File:** `docs/gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--neon-2--2026-12-18.md`

Saved copy of a Gemini answer, Dec 18 2026, 3:22 AM (MST): a blind probe of the finished build, a zip of `main` at `048d126` with no history. Each run was a new chat. The text is as Gemini wrote it; the status and severity menus of its tables did not survive the copy. Every finding is a lead until checked; what was checked and what came of it is in [the report](../reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md).

---

=== TAB: Tab 1
Gemini - Probe 3 - Finished Work
1. Executive Summary & Environment
This report documents an adversarial probe of the finished WordPress-to-Django migration application against the customer brief (CHALLENGE.md) and the builders' own specifications and documentation (README.md and docs/). Every finding marked shown was reproduced twice—including a full cold-start re-run from freshly dropped PostgreSQL schemas, freshly generated RSA keys, fresh imports from db/dump.sql, and restarted Gunicorn workers—without modifying a single source file in the submitted repository.

Overall, the application is unusually well-engineered in its core architecture: the two-service JWT boundary, concurrent refresh-token row locking, single-query brand aggregation, HTML sanitization on detail pages, and SCSS structure all survived aggressive testing. However, adversarial testing uncovered 9 concrete, reproducible holes (2 that break a requirement, 5 that are risks a reviewer will press, and 2 small flaws), plus 5 suspected holes that were tested and disproven.
How It Was Run (Native VM, No Docker)
Docker is not installed in the test environment, so every service, database, and build step was run natively on the VM using the exact pinned Python and Node package versions:

OS: Debian GNU/Linux 12 (bookworm), x86_64
Python: CPython 3.13.18 (4 isolated virtual environments matching shared/pyproject.toml, backend/requirements.txt + requirements-scss.txt, and authservice/requirements.txt)
Python Packages (exact pins): Django==6.1.4, djangorestframework==3.18.3, django-filter==26.2, djangorestframework-simplejwt==5.5.1, service-auth==1.0.1, PyJWT==2.15.1, cryptography==51.0.1, psycopg==3.3.10, PyMySQL==1.2.4, nh3==0.3.8, whitenoise==6.12.0, gunicorn==27.0.1, sass-embedded==0.1.5, pytest==9.2.0, ruff==0.17.7
Databases: PostgreSQL 15.20 (running on 127.0.0.1:5432 with separate web and auth databases; repo targets PostgreSQL 18) and MariaDB 10.11.19 (running on 127.0.0.1:3306 loaded from db/dump.sql; repo targets MariaDB 11)
Frontend: Node v24.21.0, npm 11.19.0, react@19.3.1, vite@8.4.3, typescript@7.0.2
Live Servers: authservice served via Gunicorn on 127.0.0.1:8001 (--workers 2 --threads 4 --timeout 30) and backend served via Gunicorn on 127.0.0.1:8000 (same worker flags, with a local non-modifying settings wrapper solely to redirect hardcoded /app/staticfiles and /app/static paths outside Docker).
2. Summary of Findings
| ID | Finding | Status | Severity | Judged Area(s) |
| F1 | import_wordpress crashes with uncaught ValidationError on average_rating="NaN", aborting the entire brands transaction and skipping all reviews | [dropdown] | [dropdown] | 1, 4, 5 |
| F2 | Corrupt or empty public.pem on web returns 401 (malformed) instead of 503 (Token checking is unavailable.) | [dropdown] | [dropdown] | 1, 4, 5 |
| F3 | plain_text.py leaks raw <script> and <style> contents into body_text, short_description, top_review.snippet, and the homepage / | [dropdown] | [dropdown] | 1, 2, 4 |
| F4 | import_wp_users.mapped_role substring matching can be tricked into granting editor on crafted/revoked serialized PHP strings | [dropdown] | [dropdown] | 1, 3, 4, 5 |
| F5 | GET /api/brands/ silently drops invalid ordering and page_size values when repeated (?ordering=bogus&ordering=-average_rating -> 200; ?page_size=bogus&page_size=2 -> 200 and echoes bogus in next) | [dropdown] | [dropdown] | 1, 4, 5 |
| F6 | import_wordpress accepts negative founded_year (e.g. -500) because Brand.founded_year is an unconstrained IntegerField | [dropdown] | [dropdown] | 1, 4, 5 |
| F7 | service_auth.verify_access_token accepts empty jti (""), list aud (breaking Claims.audience: str), float exp (breaking Claims.expires_at: int), and unnormalized uppercase UUID sub | [dropdown] | [dropdown] | 1, 3, 4, 5 |
| F8 | PATCH /api/brands/<slug>/ accepts JSON numbers (12345, 3.14) for short_description and silently coerces them to strings | [dropdown] | [dropdown] | 1, 4, 5 |
| F9 | authservice returns HTML 404 on unknown routes despite being a JSON-only API; backend/config/settings.py hardcodes /app/staticfiles & /app/static; repo ships committed shared/build/ and shared/src/service_auth.egg-info/ artifacts | [dropdown] | [dropdown] | 3, 6 |
3. Detailed Findings (Shown)
F1 — import_wordpress crashes on average_rating = "NaN" and rolls back the entire brands batch
Status: shown
Severity: breaks a requirement
Judged Areas: 1 (Architectural judgment), 4 (Six deliverables: import), 5 (Eight decisions: migration approach)
Brief / Docs Quote:
backend/catalog/management/commands/import_wordpress.py docstring: "It reads the whole source first, inside one read-only snapshot, makes every check that can refuse the run, and only then writes: industries, reviewers, brands, reviews, each type in its own transaction and each row in its own savepoint (decision 220.5)."
import_wordpress.py line 295: "A row that fails rolls back alone."
import_wordpress.py lines 113–114: "Exit code 0: no row rejected. 1: at least one rejected. 2: refused or the source unreadable, and nothing written (decision 220.13)."
Control: Running WP_IMPORT_ENABLED=1 python manage.py import_wordpress against the seeded wp database exits 0 and prints brands: created 5, updated 0, unchanged 0, rejected 0, skipped 0, missing 0, pruned 0 and reviews: created 60, ....
What We Did: Cloned db/dump.sql into a scratch MariaDB database (wp_probe), inserted a valid brand (ID=9001, probe-xss-brand), a brand with average_rating = 'NaN' (ID=9002, probe-nan-brand), and a valid review (ID=9101), then ran WP_IMPORT_ENABLED=1 WP_DB_NAME=wp_probe python manage.py import_wordpress (probe_artifacts/probe_track4_import.py, cold-start output in probe_artifacts/cold_track4_import_nan.txt).
What Happened: The command crashed with an unhandled traceback and printed zero summary lines:django.core.exceptions.ValidationError: ['"NaN" value must be a decimal number.']Because Decimal("NaN") does not raise InvalidOperation in brand_plan(), the Decimal('NaN') object reached row.save(). Django's DecimalField.to_python() raises django.core.exceptions.ValidationError (see Django 6.1 release notes and field validation https://docs.djangoproject.com/en/6.1/releases/6.1/), which is NOT caught by except (Rejected, DatabaseError) at lines 328–330. The uncaught exception escaped the per-row savepoint AND the outer with transaction.atomic(): block, rolling back the valid brand (probe-xss-brand) and aborting before any reviews were processed.
What Should Have Happened: brand_plan() should reject non-finite decimals (not stored_rating.is_finite(), covering NaN, Infinity, -Infinity), or write() should catch ValidationError inside the per-row savepoint so the single bad row is rejected with a named line and exit code 1 while valid brands and reviews still import.
F2 — Corrupt or empty public.pem on web returns 401 (malformed) instead of 503
Status: shown
Severity: breaks a requirement
Judged Areas: 1 (Architectural judgment), 4 (Six deliverables: protected write endpoint), 5 (Eight decisions: service boundary)
Brief / Docs Quote:
backend/catalog/public_key.py lines 6–7: "A missing or unreadable file answers 503 with a fixed body (rule E)."
backend/catalog/public_key.py lines 22–29: class PublicKeyUnavailable(APIException): status_code = 503; default_detail = "Token checking is unavailable."
Control:
With valid public.pem, PATCH http://127.0.0.1:8000/api/brands/acme-insurance/ with a valid editor Bearer token returns HTTP 200.
When public.pem is overwritten with empty bytes ("") or garbage ("NOT-A-PEM-KEY\n"), authservice (POST http://127.0.0.1:8001/api/token/) validates the PEM with cryptography.hazmat.primitives.serialization.load_pem_public_key and correctly returns HTTP 503 with {"detail":"The auth service cannot issue or check tokens right now."}.
What We Did: Overwrote public.pem with empty bytes and then "NOT-A-PEM-KEY\n", waited 50ms for mtime/size change, and sent a valid editor PATCH /api/brands/acme-insurance/ to web (probe_artifacts/probe_track3_auth.py, cold-start output in probe_artifacts/cold_track3_auth.txt).
What Happened:
[empty file] web PATCH -> HTTP 401 body={"detail":"Authentication credentials were not provided or are not valid."} WWW-Auth=Bearer
[garbage text] web PATCH -> HTTP 401 body={"detail":"Authentication credentials were not provided or are not valid."} WWW-Auth=BearerUnlike authservice/accounts/keys.py, backend/catalog/public_key.py reads the file as raw ASCII text without validating that it is a parseable PEM public key. PyJWT then raises InvalidKeyError/ValueError inside service_auth.verify._decode() (per PyJWT 2.15.1 API Reference https://pyjwt.readthedocs.io/en/stable/api.html, InvalidKeyError is a subclass of PyJWTError raised when the key is not in the proper format), which verify.py catches and converts to InvalidToken("malformed") -> AuthenticationFailed -> HTTP 401.
What Should Have Happened: current_public_key() should validate the PEM structure when loading the file (just as authservice/accounts/keys.py does) and raise PublicKeyUnavailable (HTTP 503) so a broken key deployment is never disguised as a client 401 credential error.
F3 — plain_text.py leaks <script> and <style> contents into body_text, short_description, top_review.snippet, and the homepage /
Status: shown
Severity: risk a reviewer will press
Judged Areas: 1 (Architectural judgment), 2 (Frontend craft), 4 (Six deliverables: import, API, pages)
Brief / Docs Quote:
backend/catalog/clean_html.py lines 3–4: "Uses nh3 so only safe structural tags and safe link schemes survive; script and style elements are removed with their contents."
backend/catalog/plain_text.py line 60: "Return the plain text of html: tags become spaces, references are decoded, white space is one space."
Control: On GET /brand/probe-xss-brand/, nh3 (clean_body) completely strips <script>alert("BRAND_XSS")</script><style>.evil{display:none}</style> and <script>alert("REV_XSS")</script><style>body{background:red}</style>: Brand page contains BRAND_XSS: False, Brand page contains REV_XSS: False, Brand page contains javascript:alert: False.
What We Did: Imported a brand (9001) and detailed review (9101) containing <script> and <style> tags into wp_probe, then inspected GET /api/brands/?page_size=20 and GET / (probe_artifacts/probe_track4b_import.py, cold-start output in probe_artifacts/cold_track4b_import.txt).
What Happened: Python's html.parser.HTMLParser.handle_data() explicitly passes the raw contents of <script> and <style> elements as data (per Python 3  https://docs.python.org/3/library/html.parser.htmlhtml.parser https://docs.python.org/3/library/html.parser.html documentation https://docs.python.org/3/library/html.parser.html: "The content of elements like script and style is returned as is, without further parsing"). Because _TextCollector in plain_text.py does not skip data inside script/style tags:
GET /api/brands/ returned "short_description": "alert(\"BRAND_XSS\") .evil{display:none} Real brand description for probe testing."
GET /api/brands/ returned "top_review.snippet": "alert(\"REV_XSS\") body{background:red} This is a detailed review..."
GET / (homepage) rendered BRAND_XSS, REV_XSS, and .evil{display:none} visibly on the page (Homepage contains BRAND_XSS: True, Homepage contains REV_XSS: True, Homepage contains .evil{display:none}: True). While HTML-escaped (not executable XSS), raw script/CSS text leaks into user-facing cards, API payloads, and inflates plain_length used to select top_review.
What Should Have Happened: _TextCollector should track depth inside script and style elements and discard their inner text, matching clean_html.py.
F4 — import_wp_users.mapped_role() substring matching grants editor on crafted/revoked serialized PHP strings
Status: shown
Severity: risk a reviewer will press
Judged Areas: 1 (Architectural judgment), 3 (Understanding/defensibility), 4 (Six deliverables: auth/account import), 5 (Eight decisions: migration approach)
Brief / Docs Quote:
authservice/accounts/management/commands/import_wp_users.py lines 35–38: "The value is PHP's serialized form, such as a:1:{s:10:\"subscriber\";b:1;}. It is read with a plain text check for the quoted role name, not a parser: exactly one stored value, holding exactly one role, which is a role the map knows."
Control: mapped_role(['a:1:{s:13:"administrator";b:1;}']) returns ('editor', ''); mapped_role(['a:1:{s:13:"administrator";b:0;}']) returns (None, 'the WordPress role is not administrator or subscriber').
What We Did: Called mapped_role directly on crafted PHP serialized strings (probe_artifacts/probe_track4c_more_edge.py, cold-start output in probe_artifacts/cold_track4c_more_edge.txt).
What Happened:
mapped_role(['a:1:{s:27:"fake_"administrator";b:1;x";b:0;}']) -> role='editor', reason='' (grants editor even though the role is revoked b:0 and is not administrator).
mapped_role(['a:1:{s:13:"administrator";b:1;s:5:"extra";b:1;}']) -> role='editor', reason='' (ignores extra trailing capability).Also note: standard WordPress roles editor and author are rejected outright (role=None), which works on the 9 seeded users (1 admin + 8 subscribers) but would reject real WordPress editorial staff.
What Should Have Happened: Match the exact PHP serialized grammar (^a:1:\{s:13:"administrator";b:1;\}$ or ^a:1:\{s:10:"subscriber";b:1;\}$) rather than startswith("a:1:{") + substring in.
F5 — GET /api/brands/ silently drops invalid ordering and page_size values when parameters are repeated
Status: shown
Severity: risk a reviewer will press
Judged Areas: 1 (Architectural judgment), 4 (Six deliverables: brand list API), 5 (Eight decisions: API contract)
Brief / Docs Quote:
backend/catalog/filters.py lines 3–4: "A known parameter with a value the API cannot honor answers 400; it is never quietly dropped (decisions 200.7 to 200.9)."
backend/catalog/pagination.py line 15: "Here page_size must be a whole number from 1 to 100."
Control: GET /api/brands/?ordering=bogus returns HTTP 400; GET /api/brands/?page_size=bogus returns HTTP 400.
What We Did: Sent repeated query parameters to GET http://127.0.0.1:8000/api/brands/ (probe_artifacts/probe_track2_api_fuzz.py, cold-start output in probe_artifacts/cold_track2_api_fuzz.txt).
What Happened:
GET /api/brands/?ordering=bogus&ordering=-average_rating -> HTTP 200 (quietly drops bogus).
GET /api/brands/?page_size=bogus&page_size=2 -> HTTP 200 and echoes "next":"http://127.0.0.1:8000/api/brands/?page=2&page_size=bogus&page_size=2".
GET /api/brands/?page=bogus&page=1 -> HTTP 200.
Additionally, whitespace handling is inconsistent: ?ordering=%20-average_rating%20 returns 200 (trimmed via .strip()), while ?page_size=%202%20 returns 400.Per Django 6.1 Request and response objects ( https://docs.djangoproject.com/en/6.1/ref/request-response/QueryDict.get https://docs.djangoproject.com/en/6.1/ref/request-response/) https://docs.djangoproject.com/en/6.1/ref/request-response/, QueryDict.get(key) returns only the last value for a repeated key, silently discarding earlier values.
What Should Have Happened: Use request.query_params.getlist(...) and reject repeated ordering / page_size parameters (or validate every supplied value) with HTTP 400.
F6 — import_wordpress accepts negative founded_year (e.g. -500)
Status: shown
Severity: risk a reviewer will press
Judged Areas: 1 (Architectural judgment), 4 (Six deliverables: models & import), 5 (Eight decisions: schema modeling)
Brief / Docs Quote:
backend/catalog/models.py: founded_year = models.IntegerField(null=True, blank=True)
backend/catalog/management/commands/import_wordpress.py line 55: if not text.lstrip("-").isdigit(): raise ValueError
Control: Seeded brands with positive years (e.g. 1985, 2004) import cleanly and render Founded: 1985.
What We Did: Inserted brand 9003 (probe-negyear-brand) with founded_year = '-500' into wp_probe and ran import_wordpress (probe_artifacts/probe_track4b_import.py, cold-start output in probe_artifacts/cold_track4b_import.txt).
What Happened: import_wordpress exited 0, created probe-negyear-brand with founded_year = -500, and served it on /api/brands/ and /brand/probe-negyear-brand/.
What Should Have Happened: Use a PositiveSmallIntegerField (or a CheckConstraint / import range check such as 1000 <= year <= current_year + 1) so negative or nonsensical years are rejected at both the import and database layers.
F7 — service_auth.verify_access_token accepts empty jti, list aud, float exp, and uppercase UUID sub
Status: shown
Severity: risk a reviewer will press
Judged Areas: 1 (Architectural judgment), 3 (Understanding/defensibility), 4 (Six deliverables: shared library), 5 (Eight decisions: shared library)
Brief / Docs Quote:
shared/src/service_auth/verify.py lines 30–38: Claims defines subject: str, audience: str, issued_at: int, expires_at: int, token_id: str.
Control: A standard token from access_claims() verifies cleanly; jti: None is rejected (missing_claim); jti: 12345 or jti: ["a"] is rejected (malformed).
What We Did: Signed RS256 tokens with the active private key and mutated jti, aud, exp, and sub before calling verify_access_token (probe_artifacts/probe_track3_auth.py, cold-start output in probe_artifacts/cold_track3_auth.txt).
What Happened:
jti: "" -> ACCEPTED (token_id='')
aud: ["ca-web", "other"] -> ACCEPTED, returning Claims.audience = ['ca-web', 'other'] (a list, violating audience: str and allowing multi-audience tokens to pass single-service verification)
exp: now + 300.5 -> ACCEPTED, returning Claims.expires_at = 1797585851.5 (a float, violating expires_at: int)
sub: str(uuid.uuid4()).upper() -> ACCEPTED verbatim in uppercase (subject='B9C8537E-...') without canonical lowercase normalization.
What Should Have Happened: Validate isinstance(payload["jti"], str) and bool(payload["jti"]), isinstance(payload["aud"], str) (exact single audience), type(payload["iat"]) is int and type(payload["exp"]) is int, and normalize sub to lowercase canonical UUID form.
F8 — PATCH /api/brands/<slug>/ coerces JSON numbers (12345, 3.14) into short_description strings
Status: shown
Severity: small flaw
Judged Areas: 1 (Architectural judgment), 4 (Six deliverables: protected write endpoint), 5 (Eight decisions: API contract)
Brief / Docs Quote:
backend/catalog/write_serializers.py line 14: "Accept short_description only: text, not blank once trimmed, at most 500 characters."
Control: {"short_description": true}, {"short_description": ["a", "b"]}, {"short_description": {"a": 1}}, and {"short_description": null} all return HTTP 400.
What We Did: Sent PATCH /api/brands/acme-insurance/ with {"short_description": 12345} and {"short_description": 3.14} using a valid editor token (probe_artifacts/probe_track2_api_fuzz.py, cold-start output in probe_artifacts/cold_track2_api_fuzz.txt).
What Happened: Both returned HTTP 200 and persisted "12345" / "3.14" as the brand's short_description. In Django REST Framework Serializer Fields ( https://www.django-rest-framework.org/api-guide/fields/CharField https://www.django-rest-framework.org/api-guide/fields/) https://www.django-rest-framework.org/api-guide/fields/, CharField.to_internal_value() rejects bool, list, and dict but coerces int and float via str(data).
What Should Have Happened: Enforce isinstance(data, str) in BrandWriteSerializer if only JSON strings ("text") are intended.
F9 — authservice HTML 404 on unknown routes, hardcoded /app/... static paths, and committed build artifacts
Status: shown
Severity: small flaw
Judged Areas: 3 (Understanding/defensibility), 6 (Runnable deliverable & README)
Brief / Docs Quote:
authservice/config/settings.py line 143: "JSON in and out only"
authservice/config/urls.py line 1: "URL routes for the auth service: login, refresh, and healthz/, and nothing else (Contract E)."
Control: POST http://127.0.0.1:8001/api/token/ with valid credentials returns JSON HTTP 200; GET /healthz/ returns JSON HTTP 200.
What We Did: Sent POST http://127.0.0.1:8001/api/token (missing trailing slash, APPEND_SLASH=False), inspected backend/config/settings.py lines 188–189, and scanned the extracted archive for build artifacts (probe_artifacts/cold_track1_hygiene.txt, probe_artifacts/cold_track3_auth.txt).
What Happened:
POST http://127.0.0.1:8001/api/token returned HTTP 404 with <!doctype html><html lang="en"><head><title>Not Found</title>... instead of JSON, because Django's default handler404 renders HTML before DRF runs.
backend/config/settings.py hardcodes STATIC_ROOT = "/app/staticfiles" and STATICFILES_DIRS = ["/app/static"], making non-Docker local execution require a settings override to run collectstatic or serve WhiteNoise assets.
The archive ships committed Python build artifacts inside shared/build/lib/service_auth/ and shared/src/service_auth.egg-info/, which even causes scripts/docs/check-doc-counts.py to double-count shared.build.lib.service_auth.* alongside shared.src.service_auth.*.
WordPress static pages (/about/, /contact/, /sample-page/) and /review/ archive return 404 on web (the builders intentionally scoped module 410 to /, /brand/, /brand/<slug>/, and /review/<slug>/, though reviewers may press on whether /about/ or /contact/ from db/dump.sql should have redirects or pages).
In frontend/src/utils/list-params.ts, parseListParams('?industry=insurance&industry=insurance', allowed) returns dirty: false (duplicate industry params are deduplicated in state without cleaning the address bar), and parseListParams('?page=999999999999999999999999999999', allowed) produces page: 1e+30 with dirty: false (triggering an extra 404 API round-trip before resetting to page 1).
4. Suspected Holes Tested & Disproven
The following suspected failure modes were tested against the running system and disproven (the application handled them properly):

Concurrent refresh-token replay race (disproven): Sending 10 parallel POST /api/token/refresh/ requests with the exact same refresh token produced strictly [200, 401, 401, 401, 401, 401, 401, 401, 401, 401] (1 winner, 9 rejections), confirmed by select_for_update() on OutstandingToken (probe_artifacts/cold_track3_auth.txt).
JWT algorithm/time/header attacks (disproven): alg=none, future iat (+3600s), future nbf (+3600s), bool exp, and null/int/list jti were all cleanly rejected by service_auth.verify_access_token (probe_artifacts/cold_track3_auth.txt).
NUL byte (\x00) 500 crashes (disproven): Sending \x00 in GET /api/brands/?industry=insur%00ance, ?ordering=average_rating%00, PATCH /api/brands/<slug>/ short_description, POST /api/token/ username/password, and POST /api/token/refresh/ refresh all returned clean HTTP 400 (Null characters are not allowed.), never 500 (probe_artifacts/cold_track2_api_fuzz.txt, probe_artifacts/cold_track3_auth.txt).
javascript: URL scheme injection in Brand.website_url (disproven): Importing website_url = 'javascript:alert(1)' produced zero javascript: links on /brand/probe-xss-brand/ because the website_host template filter enforces http/https (probe_artifacts/cold_track4b_import.txt).
100x scale N+1 queries or latency collapse (disproven): Loading +500 brands and +6,000 reviews (505 brands, 6,060 reviews total) kept GET /api/brands/?page_size=100 at 2 SQL queries (PostgreSQL EXPLAIN ANALYZE execution time 10.75 ms, end-to-end HTTP 31.5 ms), GET / at 2 SQL queries (23.7 ms), and GET /brand/scale-brand-000/ at 3 SQL queries (11.7 ms). Note for reviewer defense (area 3 & 5): EXPLAIN ANALYZE shows a full Seq Scan on catalog_review to compute live AVG(rating)/COUNT(*) before LIMIT, plus a correlated SubPlan 1 (loops=100) and full-width Brand row selection (width=3200, including unused body_html/body_text); this is fast at 100x (~6k reviews) but will require materialized/denormalized aggregates or .defer() at 10,000x (probe_artifacts/cold_track5_scale.txt).
Stateless JWT role-demotion window (shown as expected trade-off): Demoting admin from editor to reader via manage.py set_role admin reader still allows an already-issued access token to PATCH /api/brands/acme-insurance/ (HTTP 200) until its 300-second exp, while POST /api/token/refresh/ immediately re-reads the DB and issues a reader token. This is the standard stateless RS256 trade-off documented by the builders.
5. Cold-Start Verification Summary
Before writing this report, probe_artifacts/cold_start_rerun.sh executed a full cold-start verification:

Stopped both Gunicorn servers, ran DROP SCHEMA public CASCADE; CREATE SCHEMA public; on both web and auth PostgreSQL databases, and deleted private.pem and public.pem.
Re-ran accounts.keys ensure, migrate, import_wp_users (created 9), import_wordpress (industries 5, reviewers 8, brands 5, reviews 60), compile_scss, collectstatic, and restarted both Gunicorn services (both /healthz/ returned 200 OK).
Re-ran all 7 probe scripts (probe_track1_hygiene.py, probe_track2_api_fuzz.py, probe_track3_auth.py, probe_track4_import.py, probe_track4b_import.py, probe_track4c_more_edge.py, probe_track5_scale.py) and confirmed every finding above reproduced identically.
6. What Could Not Be Run or Was Not Checked
Docker Compose & Docker-dependent acceptance tests (not tested): Docker is not installed on this VM, so docker compose up --build, container network isolation, volume read-only mounts, Dockerfile multi-stage builds, and the backend/tests/acceptance/ and authservice/tests/acceptance/ suites (which shell out to docker compose) could not be executed. The shared/tests/core/ suite ran 18/19 passing (only test_i35_ac21_the_readme_commands_run_with_docker_only failed due to missing docker), and shared/tests/drf/ passed 6/6. ruff check passed with 0 errors and check-docstrings.py passed (151 files checked).
Live Headless Browser Rendering & Mobile/Keyboard E2E (not tested): Although Chromium (156.0.8078.114) and Playwright (1.66.0) were installed and brand-list.js compiled cleanly (226.51 kB, tsc --noEmit 0 errors, tests/unit/test-list-params.mjs 3/3 passing), launching Chromium against http://127.0.0.1:8000 and http://localhost:8000 failed with net::ERR_BLOCKED_BY_ADMINISTRATOR due to the VM's Chromium enterprise URL policy. Consequently, live DOM rendering, 320px/390px visual overflow, keyboard focus transitions, and AbortController race behavior in a real browser were not verified.
Documentation Site Build (not tested): Building the static docs site (Dockerfile.docs, MkDocs/TypeDoc) was not run, so scripts/docs/check-doc-counts.py failed on missing site/ output.
7. Web Addresses Opened
Every external web address consulted during this probe (official documentation only; zero project or GitHub URLs were searched or opened):

Django 6.1 release notes https://docs.djangoproject.com/en/6.1/releases/6.1/
Django 6.1 Request and response objects ( https://docs.djangoproject.com/en/6.1/ref/request-response/QueryDict.get https://docs.djangoproject.com/en/6.1/ref/request-response/) https://docs.djangoproject.com/en/6.1/ref/request-response/
Django REST Framework — Serializer fields ( https://www.django-rest-framework.org/api-guide/fields/CharField https://www.django-rest-framework.org/api-guide/fields/) https://www.django-rest-framework.org/api-guide/fields/
PyJWT 2.15.1 API Reference https://pyjwt.readthedocs.io/en/stable/api.html
Python 3  https://docs.python.org/3/library/html.parser.htmlhtml.parser https://docs.python.org/3/library/html.parser.html documentation https://docs.python.org/3/library/html.parser.html
Node.js v24.21.0 Linux x64 binary distribution https://nodejs.org/dist/v24.21.0/node-v24.21.0-linux-x64.tar.xz
