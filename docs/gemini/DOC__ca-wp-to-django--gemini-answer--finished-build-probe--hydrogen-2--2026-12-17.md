# Gemini Answer: Probe Of The Finished Build, Hydrogen 2

**File:** `docs/gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--hydrogen-2--2026-12-17.md`

Saved copy of a Gemini answer, Dec 17 2026: a blind probe of the finished build (a history-free copy of `main` at `048d126`). The only edits are the copy's name, replaced where it appeared. Every finding is a lead until checked; what was checked and what came of it is in [the Gemini page](README.md).

---

Copied from Google Doc 1cne2tPmXDr_96emz1yXZH7ZWq4m4Ahkr-GrUr2xMCm4 (Hydrogen 2, the chat "Hydrogen - Probe 2", made 9:27 PM MST Dec 17 2026) through the Google Docs connector, read only, text only.

Gemini - Probe 3 - Finished Work
=== TAB: Tab 1
Gemini - Probe 3 - Finished Work
Repository Under Test: a history-free copy of main at 048d126 (run locally in VM sandbox without Docker Compose; no fixes applied to the repo)Evidence Directory: probe3_evidence/ (00_versions.txt through 08_authservice_and_downgrade.txt)Date: December 17, 2026
1. Environment & Exact Versions Run
The repository was run directly in the Linux VM sandbox against a live user-space PostgreSQL instance (127.0.0.1:55432) with separate databases (copy_web and copy_auth) and generated RS256 keypairs (authservice/manage.py + python -m accounts.keys ensure). Docker Compose was not available in the VM.

Python: 3.13.18 (virtual environment copy_venv)
PostgreSQL: 15.20 (user-space instance, trust auth, stopped cleanly after testing)
Django: 6.1.4
Django REST Framework: 3.18.3
djangorestframework-simplejwt: 5.5.1
django-filter: 26.2
Gunicorn: 27.0.1
nh3: 0.3.8
psycopg / psycopg-binary: 3.3.10
pyjwt: 2.15.1
cryptography: 51.0.1
pymysql: 1.2.4
whitenoise: 6.12.0
service-auth (shared package): 1.0.1 (editable install with [drf] extra)
pytest: 9.2.0
ruff: 0.17.8

Environment Limits: MariaDB was unpacked but not running, so copy_web was seeded from the parsed legacy dump (5 industries, 9 reviewers, 5 brands, 60 reviews) via Django ORM rather than executing import_wordpress against a live MariaDB server. STATIC_ROOT (/app/staticfiles/) does not exist outside Docker, so server-rendered homepage and brand-detail tests used Django override_settings with StaticFilesStorage in memory.
2. Executive Summary of Findings
| ID | Finding | Status | Severity | Bears On |
| F1 | Repeated ordering and page_size query params silently ignore invalid earlier values |  |  |  |
| F2 | PATCH /api/brands/<slug>/ coerces JSON numbers (123, 3.14) into strings and writes 200 |  |  |  |
| F3 | Unauthenticated GET, POST, PUT, DELETE, and OPTIONS on PATCH /api/brands/<slug>/ return 401 instead of 405 |  |  |  |
| F4 | Homepage Featured Brands sorts by rounded average_rating while API sorts by unrounded average_raw |  |  |  |
| F5 | No lowercase constraint on Brand.slug / Review.slug allows unreachable 301 -> 404 pages and 404 PATCH |  |  |  |
| F6 | Decimal("NaN"), Decimal("Infinity"), and Decimal("-Infinity") pass Decimal(raw) without raising InvalidOperation |  |  |  |
| F7 | Unexpired RS256 access token remains accepted (200) after DB role downgrade until exp (up to 300s) |  |  |  |
| F8 | 100x scale GET /api/brands/ runs only 2 SQL queries (15.4–34.5 ms), but COUNT(*) wraps the correlated JSONB_BUILD_OBJECT subquery |  |  |  |
| F9 | Missing public key file returns 503 on PATCH while public GET /api/brands/ remains 200 |  |  |  |
| F10 | manage.py check --deploy warning counts/IDs match README.md:256 (4 on backend, 3 on authservice) |  |  |  |
| F11 | clean_html strips <script>, <img onerror>, javascript: hrefs, and <svg onload> |  |  |  |
| F12 | PATCH rejects reader (403), refresh token (401), expired (401), wrong issuer/audience (401), unknown role (401), alg: "none" (401), blank/501-char/null-byte/extra-key/malformed JSON (400), unknown slug (404) |  |  |  |
| F13 | ruff check backend authservice shared and shared/tests/drf pass (6 passed); shared/tests/core passes 17/18 (test_i35_ac15_the_core_imports_without_django fails only because both extras share one test venv) |  |  |  |
3. Detailed Findings (Proven Holes)
F1: Repeated ordering and page_size Query Parameters Silently Drop Invalid Earlier Values (shown)
Severity: Breaks a requirement
Claim tested (README.md:448,450):
page_size: "a whole number from 1 to 100; default 12" -> "400, naming page_size"
ordering: "average_rating, -average_rating, review_count, -review_count; default -average_rating" -> "400, naming ordering"
Control case:
GET /api/brands/?ordering=bogus -> 400 ({"ordering":["Unknown ordering 'bogus'..."]})
GET /api/brands/?page_size=bogus -> 400 ({"page_size":["Must be a whole number from 1 to 100."]})
GET /api/brands/?industry=insurance&industry=nonexistent -> 400 (Select a valid choice. nonexistent is not one of the available choices.)
Test & raw result (probe3_evidence/05_backend_api_pages_probe.txt):
GET /api/brands/?ordering=bogus&ordering=review_count -> 200
GET /api/brands/?page_size=bogus&page_size=5 -> 200
GET /api/brands/?page_size=999&page_size=5 -> 200
Reversing order (?ordering=review_count&ordering=bogus and ?page_size=5&page_size=bogus) -> 400.
Root cause: StrictOrderingFilter.get_ordering (backend/catalog/filters.py:87) and BrandPagination.get_page_size (backend/catalog/pagination.py:31) call request.query_params.get(...), which inspects only the last occurrence in Django's QueryDict. In contrast, industry validates all repeated values.
Judged area: Brand list API (Goal 2), API contract decision (Decision 4).
F2: PATCH /api/brands/<slug>/ Coerces JSON Numbers Into Strings (shown)
Severity: Breaks a requirement
Claim tested (README.md:403): "What A Body May Hold -- exactly one key, short_description: text, not blank, at most 500 characters. Anything else is 400, and nothing is written."
Control case:
PATCH /api/brands/acme-insurance/ with {"short_description": "Updated probe description."} -> 200, DB updated.
{"short_description": true}, ["a"], {"a": 1}, null, "   ", "a"*501, "a\x00b", extra key name, {} and top-level ["not-a-dict"] -> all 400, nothing written.
Test & raw result (probe3_evidence/05_backend_api_pages_probe.txt):
PATCH /api/brands/acme-insurance/ with {"short_description": 123} -> 200, DB column overwritten with '123'.
PATCH /api/brands/acme-insurance/ with {"short_description": 3.14} -> 200, DB column overwritten with '3.14'.
Root cause: DRF's default serializers.CharField (backend/catalog/write_serializers.py:22) coerces int and float inputs to str unless restricted.
Judged area: Protected write endpoint (Goal 5), API contract decision (Decision 4).
F3: Unauthenticated Non-PATCH Requests Return 401 Instead of 405 (shown)
Severity: Breaks a requirement
Claim tested (README.md:402): "Any method but PATCH and OPTIONS is 405."
Control case:
Authenticated editor GET /api/brands/acme-insurance/ -> 405 ({"detail":"Method \"GET\" not allowed."}).
Test & raw result (probe3_evidence/05_backend_api_pages_probe.txt):
Unauthenticated GET, POST, PUT, DELETE, and OPTIONS to /api/brands/acme-insurance/ -> all 401 ({"detail":"Authentication credentials were not provided or are not valid."}).
Root cause: DRF runs authentication before method dispatch on this route, so unauthenticated requests never reach the 405 handler (and unauthenticated OPTIONS is also rejected with 401).
Judged area: Protected write endpoint (Goal 5), API contract decision (Decision 4).
F4: Homepage Featured Brands vs. API Sort Order Mismatch on Rounded Ties (shown)
Severity: Risk a reviewer will press
Mechanism: backend/catalog/page_views.py:48 orders homepage Featured Brands by F("average_rating").desc(nulls_last=True), "id" (rounded to 1 decimal), whereas backend/catalog/filters.py:18 orders GET /api/brands/ by average_raw (unrounded).
Test & raw result (probe3_evidence/05_backend_api_pages_probe.txt):
Created two brands both rounding to 3.9: probe-round-low (lower id, avg 3.85714 from six 4s and one 3) and probe-round-high (higher id, avg 3.94117 from sixteen 4s and one 3), plus probe-no-reviews (0 reviews, avg None).
GET /api/brands/?ordering=-average_rating&page_size=20 returned ['probe-round-high', 'probe-round-low'] (unrounded descending, probe-no-reviews last).
GET /api/brands/?ordering=average_rating&page_size=20 returned ['probe-round-low', 'probe-round-high'] (probe-no-reviews also last).
Homepage GET / rendered probe-round-low before probe-round-high (idx_low=2173 < idx_high=2838).
Judged area: Server-rendered pages vs. Brand list API (Goals 1 & 2), architectural judgment (Decision 1 / Decision 4).
F5: No Lowercase DB Constraint on Brand.slug / Review.slug Leads to 301 -> 404 (shown)
Severity: Risk a reviewer will press
Claim tested (README.md:325): "Every slug must be lower case, because /brand/<slug>/ and /review/<slug>/ match lower-case slugs and redirect upper-case paths to lower case".
Control case: PATCH /api/brands/ACME-INSURANCE/ (uppercase path matching lowercase stored slug acme-insurance) -> 200.
Test & raw result (probe3_evidence/05_backend_api_pages_probe.txt):
Brand.objects.create(slug="Upper-Probe", ...) succeeded with no database constraint error.
GET /brand/Upper-Probe/ -> 301 redirecting to /brand/upper-probe/ -> 404.
PATCH /api/brands/Upper-Probe/ (with valid editor token) -> 404.
Judged area: Schema modeling (Decision 1), URL slug contract (Goal 1).
F6: Non-Finite Decimal Inputs in Python (asserted only)
Severity: Small flaw
Test & raw result (probe3_evidence/05_backend_api_pages_probe.txt): Python's Decimal("NaN"), Decimal("Infinity"), and Decimal("-Infinity") parse without raising InvalidOperation (is_finite=False). Live import_wordpress execution against MariaDB was not run in this environment, so this is marked asserted only.
Judged area: Migration approach (Decision 3).
F7: Stale Role Persistence on Unexpired Access Tokens After DB Downgrade (shown)
Severity: Risk a reviewer will press (expected stateless JWT behavior; builders must explicitly defend the 300s window)
Test & raw result (probe3_evidence/08_authservice_and_downgrade.txt):
Issued real RS256 token pair via authservice POST /api/token/ (200, keys ['access', 'refresh']).
Verified refresh single-use: 1st POST /api/token/refresh/ -> 200; 2nd replay of original refresh token -> 401 ({"detail":"Token is blacklisted","code":"token_not_valid"}).
Downgraded probe_editor from editor to reader in copy_auth.
Refreshing the newer refresh token immediately issued a reader access token (200), which backend rejected with 403.
The original unexpired access token (ttl=298s, role editor) was still accepted by backend PATCH /api/brands/acme-insurance/ -> 200 (even with no live authservice HTTP server running).
Judged area: Service boundary (Decision 7), shared auth library (Goal 6 / Decision 8).
F8: 100x Scale Test (500 Brands, 6,000 Reviews) (shown small flaw; N+1 disproven)
Severity: Small flaw
Test & raw result (probe3_evidence/06_scale_and_missing_key.txt):
Default page=1&page_size=12: 2 SQL queries, 15.4 ms, 6,024 bytes.
Max page=1&page_size=100: 2 SQL queries, 20.9 ms, 38,536 bytes.
Last page=5&page_size=100: 2 SQL queries, 34.5 ms, 37,201 bytes.
ordering=-review_count&page_size=100: 2 SQL queries, 18.5 ms.
ordering=average_rating&page_size=100: 2 SQL queries, 18.1 ms.
Observation: There is no N+1 query problem. However, Q1 (COUNT(*)) wraps the entire annotated queryset including the correlated SELECT JSONB_BUILD_OBJECT(...) top_review subquery, and Q2 fetches unused full-text columns (body_html, body_text, seo_description).
Judged area: Brand list API (Goal 2), architectural judgment.
4. Disproven Hypotheses & Passing Checks
Deploy check mismatch (README.md:256) — disproven (probe3_evidence/07_deploy_checks.txt): With docker-compose.yml local defaults, backend/manage.py check --deploy exited 0 with exactly 4 warnings (security.W004, W008, W009, W016, 0 silenced). authservice/manage.py check --deploy exited 0 with exactly 3 warnings (W004, W008, W009, 1 silenced). Note that empty WEB_DB_PASSWORD/AUTH_DB_PASSWORD are explicitly rejected at startup by _required(...) (ImproperlyConfigured).
Missing public key fails open or breaks public pages — disproven (probe3_evidence/06_scale_and_missing_key.txt): With AUTH_PUBLIC_KEY_FILE="/nonexistent/public.pem", PATCH /api/brands/acme-insurance/ returned 503 {"detail":"Token checking is unavailable."} while GET /api/brands/ continued returning 200.
Null-rating sort placement — disproven (probe3_evidence/05_backend_api_pages_probe.txt): probe-no-reviews (average_rating: null) was placed last on both -average_rating and average_rating.
Unicode digit page_size bypass — disproven: ?page_size=%C2%B2 (²), 0, and 101 all returned 400.
XSS in clean_html — disproven: <script>alert(1)</script>, <img src=x onerror="alert(1)">, <a href="javascript:alert(1)">click</a>, and <svg onload="alert(1)"></svg> were all neutralized while safe <a href="https://example.com"> was kept with rel="noopener noreferrer".
Static checks & shared package tests (probe3_evidence/01–03):
ruff check backend authservice shared -> All checks passed!
pytest shared/tests/drf -v -> 6 passed
pytest shared/tests/core -k "not readme" -v -> 17 passed, 1 failed (test_i35_ac15_the_core_imports_without_django, caused by installing both core and drf extras in the single test venv).
5. What Was Not Checked
Docker Compose full-stack cold start: Docker is not installed in the sandbox VM.
Live MariaDB imports (import_wordpress and import_wp_users): MariaDB is unpacked but not running in the VM; idempotency, second-run diff behavior, concurrent double-import locking, and bad-row handling against real MySQL/MariaDB SQL were not tested live.
Frontend build, SCSS compilation, accessibility, and browser E2E (BrandList, keyboard navigation, narrow viewport, slow/error network states, URL-bar edits): Not executed on Node 24 / Chromium against the built copy React app in this pass.
Concurrent refresh-token race under Gunicorn multi-worker: Tested sequentially (1st 200, 2nd replay 401), not under simultaneous parallel threads/workers.
Key rotation (rotate_keys) live invalidation and backend + authservice HTTP Gunicorn end-to-end subprocess checks: Not executed in this pass.
External library documentation lookups via Context7: Blocked by monthly API quota limit during this session.

