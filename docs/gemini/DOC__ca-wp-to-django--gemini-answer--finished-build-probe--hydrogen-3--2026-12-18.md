# Gemini Answer: Probe Of The Finished Build, Hydrogen 3

**File:** `docs/gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--hydrogen-3--2026-12-18.md`

Saved copy of a Gemini answer, Dec 18 2026, 7:31 AM (MST): a blind probe of the fixed build, a zip of [`2c80731`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/) with no history. The words are as Gemini wrote them. Three things are cut, each marked `[left out]`: the id of the folder the zip came from, a note about the account's own email address, and the name of the sandbox folder. Every finding is a lead until checked; what was checked and what came of it is in [the report](../reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md) and on [the Gemini page](README.md).

---

hydrogen-3-probe-4 - Report

Started: 2026-12-18T04:28:11-07:00 (UTC-07:00 / MST)

Finished: 2026-12-18T07:31:19-07:00 (UTC-07:00 / MST)

## Environment and How the Application Was Run

The application was run directly on the Linux VM without Docker (Docker is not installed in this environment). Exact versions used:

- OS: Debian GNU/Linux 12 (bookworm), x86_64
- Python: CPython 3.13.18 (managed via uv 0.13.15) in isolated virtual environments for backend, authservice, shared (core), and shared (drf)
- Databases: PostgreSQL 15.20 (on 127.0.0.1:55432, separate web and auth databases with separate users) and MariaDB 10.11.19 (on 127.0.0.1:33306, loaded from db/dump.sql)
- Packages: Exact pinned versions from backend/requirements.txt, authservice/requirements.txt, backend/requirements-dev.txt, authservice/requirements-dev.txt, backend/requirements-scss.txt, and local shared/ (service-auth==1.0.1, Django 6.1.4, DRF 3.18.3, djangorestframework-simplejwt==5.5.1, PyJWT==2.15.1, cryptography==51.0.1, gunicorn==27.0.1, psycopg==3.3.10, PyMySQL==1.2.4, nh3==0.3.8, whitenoise==6.12.0, sass-embedded==0.1.5)
- Web/Auth Servers: Gunicorn 27.0.1 (--workers 2 --threads 16 --no-control-socket) bound to 127.0.0.1:18000 (web) and 127.0.0.1:18001 (auth) because ports 8000 and 8001 were already occupied on the VM.
- Node.js: v18.20.4 / npm 9.2.0 (note: frontend/package.json requires Node >=20 / README.md specifies Node 24)
- Context7: Not available in this tool environment. No external web searches or web lookups were performed; all framework/library behaviors reported below were verified directly against the running system and installed packages.

### What Could Not Be Run

- Docker Compose & Container-only checks: docker compose up, test_i28_module_500.py, test_i126_architecture_010.py, test_i35_ac21_the_readme_commands_run_with_docker_only (also requires .git metadata absent from the unpacked zip), and docker compose run --rm docs could not run without Docker.
- Frontend JS build & Node 24 tests: npm run build:js (Vite 8.4.3 / Rolldown 1.4.0) failed with SyntaxError: The requested module 'node:util' does not provide an export named 'styleText' on Node v18.20.4. node --test frontend/tests/unit/test-list-params.mjs failed with ERR_UNKNOWN_FILE_EXTENSION for .ts on Node v18.20.4. Playwright E2E scripts (run-i29-e2e.sh, run-i116-e2e.sh, run-i111-e2e.sh, run-i186-e2e.sh) were not run.
- Server-rendered HTML pages through Gunicorn: Because brand-list.js could not be built on Node 18 and collectstatic to /app/staticfiles was not run against the production container path, static-manifest-backed HTML pages were not tested end-to-end via browser.
- PostgreSQL 18: PostgreSQL 15.20 was used instead of PostgreSQL 18.
- Documentation site (site/): Not built (no Docker / MkDocs image), so scripts/docs/check-doc-counts.py reported missing site/ output.
- Cold-start re-run: All holes were verified with controlled setup and cleanup; full cold-start rebuild of Docker images was not possible without Docker.

## Summary of Findings

| ID | Status | Severity | Area | Finding |
| --- | --- | --- | --- | --- |
| H1 | Shown | Breaks a requirement / documented contract | 4 (Auth service / migration) & 6 (Runnable docs) | import_wp_users has no advisory lock: concurrent runs race, exit 1 instead of 2, and emit false rejection lines for valid WordPress users. |
| H2 | Shown | Small flaw (doc staleness) | 6 (Delivered docs accuracy) | README.md reports docstrings ok: 178 files checked, whereas scripts/trust-gates/check-docstrings.py currently checks 184 files. |
| H3 | Shown | Risk a reviewer will press | 1 (API contract / query performance) & 4 (Brand list API) | Filtered GET /api/brands/?industry=... executes 3 SQL queries (unfiltered runs 2), and COUNT(*) in Query 1 computes the entire correlated top_review subquery and LEFT OUTER JOIN + GROUP BY only to discard it (acknowledged as Hole 47 in README.md "With More Time"). |
| H4 | Shown | Small flaw | 1 (API contract) & 4 (Brand list API) | GET /api/brands/?page_size=01 is accepted as page_size=1 and echoes page_size=01 in next; ?page=1&page=2 is not rejected for duplicate page (unlike page_size and ordering). |
| H5 | Shown | Small flaw | 1 (Auth service / key rotation) & 3 (Defensibility) | make_key_pair() writes private.pem then public.pem via two separate os.replace() calls, leaving a brief window where auth could sign with a new private key before public.pem is replaced. (Not reproduced as a live failure; observed in authservice/accounts/keys.py:73-74.) |
| H6 | Shown | Small flaw (doc precision) | 3 (Defensibility) & 6 (Delivered docs) | backend/catalog/public_key.py:5 docstring states it tracks the file's "inode, change time, and size", while line 64 uses info.st_mtime_ns (modification time), not st_ctime_ns. |
| D1 | Disproven | — | 4 (Auth service / migration) | NULL meta_value for wp_capabilities in wp_usermeta does not crash import_wp_users; it rejects cleanly with exit 1. |
| D2 | Disproven | — | 4 (Protected write endpoint) | Null byte (�) in PATCH /api/brands/\<slug>/ short_description does not cause a 500; DRF returns 400 ("Null characters are not allowed."). |
| D3 | Disproven | — | 4 (Auth service & shared library) | alg: none, hand-signed HS256 public-key confusion, expired (-1s), wrong iss/aud, ver: 2, ver: true (bool), role: "admin", role: ["editor"], non-UUID sub, missing jti, and refresh-token-as-Bearer are all rejected with 401. |
| D4 | Disproven | — | 4 (Auth service concurrency & lifecycle) | 10 concurrent POST /api/token/refresh/ calls with the same refresh token yielded strictly {200: 1, 401: 9}. set_password, set_role, set_active false/true, rotate_keys, and missing public.pem (503 on PATCH, 200 on GET) all matched documented behavior. |
| D5 | Disproven | — | 4 (Content import) | import_wordpress with WP_IMPORT_ENABLED unset exits 2, holds PostgreSQL advisory lock 220020 (concurrent run exits 2), skips password-protected posts, rejects average_rating=NaN, and notes \<script> in post_content while importing unchanged. |

## Detailed Findings

### H1 — import_wp_users Lacks an Advisory Lock (Shown — Breaks Documented Contract)

- Judged areas: 4 (auth service / migration) and 6 (README accuracy).
- Documented claim (README.md line 322):"Exit Codes -- 0: finished, nothing rejected. 1: finished, something rejected. 2: it did not run, and one line says why: switched off, another import already running, a database that is down, or a WordPress database silent for 30 seconds."
- Control (import_wordpress): Holding PostgreSQL advisory lock 220020 on the web database and running WP_IMPORT_ENABLED=1 python manage.py import_wordpress returned:
  - import_wordpress (lock held) exit=2
  - stderr: CommandError: another import is running; nothing was written
- What we did: Inserted 60 temporary WordPress users (wp_users IDs 9100..9159 with subscriber role in wp_usermeta) into MariaDB, then launched two WP_IMPORT_ENABLED=1 python manage.py import_wp_users processes simultaneously.
- What happened:
  - Run A exited 0: accounts: created 60, existing 9, rejected 0, missing 0
  - Run B exited 1 (not 2) and emitted false rejections for valid WordPress rows:
    - rejected account wp_user_id=9100: the auth database refused the row
    - rejected account wp_user_id=9101: the username 'race_9101' belongs to another account
    - (continuing through 9159)
- What should have happened: import_wp_users should acquire a PostgreSQL advisory lock in the auth database (matching import_wordpress's one_import_at_a_time()), so the second concurrent run exits 2 with one message stating another import is running and writes nothing.
- Why it matters: A reviewer or operator overlapping two account imports sees valid accounts reported as rejected with exit 1, violating the documented exit-code contract.

### H2 — README.md Docstring File Count Is Out of Date (Shown — Small Flaw)

- Judged area: 6 (delivered docs accuracy).
- Documented claim (README.md line 671): docstrings ok: 178 files checked
- What we did: Ran python3 scripts/trust-gates/check-docstrings.py from the repository root.
- What happened: Output was docstrings ok: 184 files checked (exit 0).
- What should have happened: README.md sample output should match the current repository count (184).

### H3 — GET /api/brands/ Unused top_review Subquery in COUNT(*) and 3 Queries When Filtered (Shown — Risk a Reviewer Will Press)

- Judged areas: 1 (API contract / query performance) and 4 (brand list API).
- Documented claim (README.md line 323): "a request for the brand list still makes 2 queries" (note: README.md line 53 also acknowledges "one unused subquery" in "With More Time", referring to Hole 47).
- Control: Unfiltered GET /api/brands/ ran 2 SQL queries (5 brands and 500 brands / 6,000 reviews).
- What we did: Executed GET /api/brands/ and GET /api/brands/?industry=insurance&ordering=-review_count&page_size=5 under Django CaptureQueriesContext, and benchmarked 500 temporary brands / 6,000 temporary reviews on PostgreSQL 15.20.
- What happened:
  - Query 1 (COUNT(*)) executes the full correlated top_review JSONB_BUILD_OBJECT(...) subquery, LEFT OUTER JOIN catalog_review, and GROUP BY catalog_brand.id only to count rows.
  - Filtered GET /api/brands/?industry=... executes 3 SQL queries (the extra query validates industry__slug via ModelMultipleChoiceField).
  - At 500 brands / 6,000 reviews:
    - page1: 2 queries, 85.0 ms total (q1: 4.0 ms, q2: 6.0 ms)
    - page42_deep: 2 queries, 36.6 ms total (q1: 2.0 ms, q2: 29.0 ms — q2 is 4.8x slower than page 1 due to OFFSET + correlated subquery)
    - filtered_ins: 3 queries, 14.2 ms total (q1: 1.0 ms, q2: 3.0 ms, q3: 4.0 ms)

### H4 — page_size Leading Zeros & Duplicate page Parameter (Shown — Small Flaw)

- Judged areas: 1 (API contract) and 4 (brand list API).
- What we did: Sent GET /api/brands/?page_size=01 and GET /api/brands/?page=1&page=2.
- What happened:
  - ?page_size=01 returned HTTP 200 and echoed page_size=01 in next (http://127.0.0.1:18000/api/brands/?page=2&page_size=01).
  - ?page=1&page=2 returned HTTP 404 ({"detail":"Invalid page."}) because DRF PageNumberPagination read the last page value (2), which was out of range for 5 brands — unlike page_size and ordering, which explicitly reject duplicate query params with HTTP 400.
- What should have happened: Minor consistency point; rejecting duplicate page with 400 and/or normalizing page_size would match the strictness of page_size and ordering.

### H5 — Brief Two-File Race Window in make_key_pair() (Asserted from Code — Small Flaw)

- Judged areas: 1 (service boundary) and 3 (defensibility).
- Evidence: authservice/accounts/keys.py:73-74 replaces PRIVATE_KEY_FILE first, then PUBLIC_KEY_FILE via two separate os.replace() calls. Between those calls, an auth worker could sign a token with the new private key while web (or auth itself) reads the old public.pem.

### H6 — Docstring Says "change time" Where Code Uses st_mtime_ns (Shown — Small Flaw)

- Judged areas: 3 (defensibility) and 6 (delivered docs).
- Evidence: backend/catalog/public_key.py:5 says "The key is kept with the file's inode, change time, and size", while line 64 builds signature = (info.st_ino, info.st_mtime_ns, info.st_size) (st_mtime_ns is modification time; change time is st_ctime_ns). In practice os.replace updates both.

## Controls & Disproven Hypotheses

- API Input Validation (GET /api/brands/): page_size=0, -1, 101, abc, empty, duplicate, and fullwidth %EF%BC%91 all returned 400. ordering=name, multi-field, trailing comma, and duplicate all returned 400. Unknown/mixed/uppercase industry returned 400. Empty industry and ordering returned 200 (defaults). format=xml was ignored (200), matching URL_FORMAT_OVERRIDE = None.
- Write Endpoint Validation (PATCH /api/brands/\<slug>/):
  - No token: 401; reader: 403; editor: 200 (including no trailing slash and uppercase slug).
  - Unknown slug: 401 (anon), 403 (reader), 404 (editor).
  - Methods GET, PUT, POST, DELETE: 405 (editor), 403 (reader), 401 (anon).
  - Extra key (name), non-strings (123, true, [], null), empty/whitespace, ZWSP-only (​﻿), combining-mark-only (́), length 501, HTML (\<script>, \<b>, \<!-- -->, \<?xml?>, \<!doctype>), null byte (�), JSON array/null/malformed/2000-deep array all returned 400. application/x-www-form-urlencoded returned 415.
  - Plain text AT&T rated <3 by users, 5 > 4, exact length 500, and 500 padded with spaces returned 200.
  - Authorization: bearer \<token> (lowercase) and double-space bearer returned 200.
- Auth & Shared Library (POST /api/token/, /api/token/refresh/, service-auth==1.0.1):
  - Shared library tests: 22 passed (core, without Django) and 11 passed (drf).
  - access token sent to /api/token/refresh/: 401.
  - refresh token sent as Bearer to PATCH: 401.
  - alg: none, hand-signed HS256 public-key confusion, expired (-1s), wrong iss, wrong aud, ver: 2, ver: true, role: "admin", role: ["editor"], non-UUID sub, missing jti: all 401 with uniform body.
  - 10 concurrent refresh requests with the same refresh token: strictly {200: 1, 401: 9}.
  - set_password revoked existing refresh tokens (401); old access token stayed valid until expiry (200).
  - set_role admin reader: old access token stayed 200, refreshed access token got 403.
  - set_active admin false: login 401, refresh 401; after set_active admin true, old refresh token remained 401.
  - rotate_keys: old access and refresh tokens immediately returned 401 with no restart.
  - Missing public.pem: PATCH returned 503 ({"detail":"Token checking is unavailable."}) while GET /api/brands/ stayed 200.
  - Login for unknown username vs wrong password returned identical 401 body ({"detail":"No active account found with the given credentials"}).
- Deploy Checks & Linting:
  - backend manage.py check --deploy: 4 warnings (security.W004, W008, W009, W016) — matches README.md.
  - authservice manage.py check --deploy: 3 warnings (security.W004, W008, W009, 1 silenced) — matches README.md.
  - ruff check . & ruff format --check .: passed on backend (67 files) and authservice (37 files).
  - compile_scss: succeeded cleanly (theme.css 6187 bytes, main.css 10828 bytes).
- Imports (import_wordpress & import_wp_users):
  - First run counts matched README.md: industries 5, reviewers 8, brands 5, reviews 60, accounts 9.
  - Second run counts matched README.md: all unchanged / existing, 0 created/updated.
  - With WP_IMPORT_ENABLED unset: both exit 2 with CommandError: WP_IMPORT_ENABLED is not 1; the import is switched off.
  - import_wordpress with PostgreSQL advisory lock 220020 held: exits 2 (another import is running; nothing was written).
  - import_wordpress with bad rows: rejected average_rating='NaN', skipped password-protected brand, noted \<script> in post_content and imported unchanged (exit 1).
  - import_wp_users with NULL wp_capabilities: rejected cleanly (exit 1, the stored WordPress roles value is not well formed).

## Files and Web Addresses Opened Outside the Folder

- Web addresses opened: None (no external websites, GitHub links, or Context7 URLs were opened).
- Google Drive / Gmail items opened outside the folder: None. Only the three zip files inside folder [left out] were downloaded and unpacked, [left out].
- Local VM paths used outside the unpacked folder:
  - /usr/local/uv/python/cpython-3.13-linux-x86_64-gnu/bin/python3.13 (Python 3.13 runtime)
  - /usr/lib/postgresql/15/bin/* (PostgreSQL 15.20 binaries)
  - /usr/sbin/mariadbd, /usr/bin/mariadb, /usr/bin/mariadb-install-db (MariaDB 10.11.19 binaries)
  - Sandbox working files under /working_dir/[left out]/ (downloads/, unpacked/, venvs/, pgdata/, mariadata/, keys/, probe_out/, run_env.sh).
