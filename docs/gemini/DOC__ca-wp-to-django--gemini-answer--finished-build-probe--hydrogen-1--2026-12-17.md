# Gemini Answer: Probe Of The Finished Build, Hydrogen 1

**File:** `docs/gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--hydrogen-1--2026-12-17.md`

Saved copy of a Gemini answer, Dec 17 2026: a blind probe of the finished build (a history-free copy of `main` at `048d126`). The only edits are the copy's name, replaced where it appeared. Every finding is a lead until checked; what was checked and what came of it is in [the Gemini page](README.md).

---

Copied from Google Doc 1pFeKRTVCVt-HXfulGIAX7Ex2Vtmo3b0P2h21l9oDUgc (Hydrogen 1, made 9:21 PM MST Dec 17 2026) through the Google Docs connector, read only, text only.

Gemini - Probe 3 - Finished Work
=== TAB: Tab 1
Gemini - Probe 3 - Finished Work
1. Environment & Scope
Repository probed: copy (read-only; no source files modified).
Execution mode: Direct execution in Linux VM sandbox (Docker is not installed in the sandbox).
Exact versions run locally:
Python 3.11.2 (target repo specifies Python 3.13)
Django 5.2.20 (target repo pins Django 6.1.4)
Django REST Framework 3.18.3 (matches pin)
PyJWT 2.15.1 (matches pin)
Gunicorn 27.0.1 (matches pin)
bcrypt 5.1.0, pytest 9.2.0
MariaDB 10.11.19 (source dump header is MariaDB 11.8.6)
PostgreSQL 15.20 (two separate instances on ports 5435 and 5436; target repo specifies PostgreSQL 18)
Node.js v18.20.4 / npm 9.2.0 (latest Dart Sass fails with ERR_REQUIRE_ESM on Node < 20.19.0)
Raw output logs saved in sandbox: copy_shared_core_pytest.txt, copy_shared_drf_pytest.txt, probe_copy_raw.txt, mariadb_live_verify.txt, live_e2e_probe_raw.txt.
2. Executive Summary Table
| ID | Area / File | Finding | Status | Severity | Bears On |
| F1 | shared/src/service_auth/verify.py (lines 53-61, 96-116) | Accepts empty/whitespace jti, list aud (no strict_aud=True), boolean iat=True, and uppercase UUID sub |  |  | Shared library (Pillar 6, Decision 8) & Service boundary (Decision 7) |
| F2 | authservice/accounts/management/commands/import_wp_users.py (lines 32-52) | mapped_role() uses startswith("a:1:{") + substring match instead of parsing PHP serialization; accepts malformed strings and grants editor |  |  | Auth service import (Pillar 5, Decision 3) |
| F3 | backend/catalog/write_serializers.py (line 22) | BrandWriteSerializer.short_description coerces JSON integers (123) and floats (3.14) to strings and accepts raw <script> tags verbatim |  |  | Protected write endpoint (Pillar 5, Decision 4) |
| F4 | backend/catalog/plain_text.py (lines 9-70) | _TextCollector does not skip <script>/<style> element bodies; script content leaks into plain_text / body_text snippets |  |  | API snippets & derived short_description (Pillar 1 & 2, Decision 1) |
| F5 | backend/catalog/management/commands/import_wordpress.py (lines 48-59) | whole_number() accepts Arabic-Indic Unicode digits ('١٩٨٥' -> 1985) and negative years (-5) without range validation |  |  | Import validation (Pillar 1, Decision 3) |
| F6 | authservice/accounts/keys.py (lines 64-74) | make_key_pair() replaces PRIVATE_KEY_FILE before PUBLIC_KEY_FILE, leaving a brief mismatch window during rotation |  |  | Service boundary / key rotation (Pillar 5, Decision 7) |
| F7 | authservice/accounts/serializers.py (lines 43-50) | RefreshSerializer locks OutstandingToken with .first(); if jti is absent from OutstandingToken, no row is locked before blacklisting |  |  | Refresh token single-use guarantee (Pillar 5, Decision 7) |
| F8 | shared/pyproject.toml (line 19) | Optional extra drf pins Django>=5.2 with no upper major version ceiling (unlike PyJWT<3 and djangorestframework<4) |  |  | Shared library pinning (Pillar 6, Decision 8) |
| F9 | shared/tests/core/test_i35_module_300_core.py (lines 205, 225) | 16/18 core tests pass; 2 fail in this shared-PYTHONPATH environment (ac15 expects django absent; ac20 expects installed wheel metadata 1.0.1 instead of 0+unknown); 6/6 DRF tests pass |  |  | Shared library tests (Pillar 6, Decision 8) |
3. Detailed Findings (Test, Control, Evidence, Requirement)
F1: Overly Permissive Token Claim Validation in verify_access_token
What we did: Tested shared/src/service_auth/verify.py against standard access tokens with mutated claim values (jti, aud, sub, iat).
Control case result: A standard valid RS256 token is accepted (ACCEPTED). A non-UUID subject (sub='123') is rejected (REJECTED: bad_subject). A token with future issuance (iat=+3600s) is rejected (REJECTED: malformed).
What happened:
jti='' (empty string) is ACCEPTED.
jti='   ' (whitespace string) is ACCEPTED.
aud=['brands-api', 'other-api'] (audience list) is ACCEPTED due to lack of strict_aud=True.
sub=SUB.upper() is ACCEPTED and retained in uppercase.
iat=True (boolean literal) is ACCEPTED as iat=True.
Requirement / document quote: verify.py docstring states it "requires all nine claims, exp included, allows no grace period after exp".
Severity & Judged Area: Risk a reviewer will press. Bears on Shared library (Pillar 6, Decision 8) and Service boundary (Decision 7).
F2: Naive PHP Serialized Role String Matching in User Importer
What we did: Invoked mapped_role() from authservice/accounts/management/commands/import_wp_users.py with valid, corrupt, and crafted WordPress capabilities serialized strings.
Control case result:
['a:1:{s:13:"administrator";b:1;}'] yields ('editor', '')
['a:1:{s:10:"subscriber";b:1;}'] yields ('reader', '')
['a:1:{s:6:"editor";b:1;}'] yields (None, 'the WordPress role is not administrator or subscriber')
Two roles yield (None, 'not exactly one WordPress role')
What happened:
['a:1:{GARBAGE"administrator";b:1;}'] yields ('editor', '')
['a:1:{x"subscriber";b:1;anything'] yields ('reader', '')
['a:1:{s:99:"administrator";b:1;}'] yields ('editor', '')
Requirement / document quote: The command docstring explicitly admits the mechanism is "read with a plain text check for the quoted role name, not a parser".
Severity & Judged Area: Risk a reviewer will press. Bears on Auth service import (Pillar 5, Decision 3).
F3: Primitive Coercion and Unescaped HTML in BrandWriteSerializer
What we did: Submitted payloads containing non-string primitives, boundary character lengths, and embedded script tags to backend/catalog/write_serializers.py.
Control case result:
{'short_description': 'Updated copy.'} -> valid=True
{'short_description': '   '} -> valid=False (blank)
Extra key {'short_description': '...', 'name': '...'} -> valid=False
501 characters -> valid=False
500 characters -> valid=True
JSON booleans {'short_description': true} -> valid=False ('Not a valid string.')
Non-dict payload [{'short_description': '...'}] -> valid=False
What happened:
{'short_description': 123} yields valid=True, coerced to '123'.
{'short_description': 3.14} yields valid=True, coerced to '3.14'.
{'short_description': '<script>alert(1)</script>'} yields valid=True, stored verbatim without sanitization.
Requirement / document quote: README.md claims the endpoint requires "exactly one key, short_description: text, not blank, at most 500 characters. Anything else is 400, and nothing is written."
Severity & Judged Area: Risk a reviewer will press. Bears on Protected write endpoint (Pillar 5, Decision 4).
F4: Script and Style Tag Content Ingestion in Plain Text Extraction
What we did: Evaluated HTML parsing routines in backend/catalog/plain_text.py against edge-case markup and embedded executable blocks.
Control case result: Tested against AT&T review #59: '<p>I had AT&T 6 Mbps DSL before this. SwiftStream is roughly 12x faster.</p>' produced 'I had AT&T 6 Mbps DSL before this. SwiftStream is roughly 12x faster.', successfully disproving stray-semicolon entity corruption and beating Django's naive strip_tags().
What happened: Input '<p>Hello</p><script>alert(1)</script><p>World</p>' produced 'Hello alert(1) World'. _TextCollector does not ignore child text within <script> or <style> blocks, causing code leaks into plain_text and derived body_text snippets.
Requirement / document quote: System design specifications require clean plain text extraction for search indexing and card summaries.
Severity & Judged Area: Small flaw. Bears on API snippets & derived short_description (Pillar 1 & 2, Decision 1).
F5: Unicode Digit Coercion and Range Absence in whole_number()
What we did: Tested backend/catalog/management/commands/import_wordpress.py's whole_number() parser with non-ASCII numeric codepoints, alphabetic inputs, and signed numbers.
Control case result: '1985' -> 1985; 'abc' -> Rejected; '--5' -> Rejected; '²' -> Rejected.
What happened:
Unicode Arabic-Indic string '١٩٨٥' is accepted and coerced to integer 1985. In contrast, pagination.py line 34 enforces strict ASCII via raw.isascii() and raw.isdigit().
Negative year '-5' is accepted due to missing minimum and maximum range boundary checks (violating acf-fields.php bounds of min=1800, max=2100).
Requirement / document quote: WordPress import mapping specifications and schema bounds defined in acf-fields.php.
Severity & Judged Area: Small flaw. Bears on Import validation (Pillar 1, Decision 3).
F6: Non-Atomic Key File Swapping During Key Rotation
What we did: Inspected cryptographic key management logic in authservice/accounts/keys.py (lines 64-74).
Control case result: Key generation generates valid asymmetric keypairs.
What happened: make_key_pair() writes and replaces PRIVATE_KEY_FILE prior to writing PUBLIC_KEY_FILE. There is no atomic swap across both files simultaneously, creating a window during rotation where private key signing and public key verification point to mismatched key pairs.
Requirement / document quote: Service boundary specifications requiring robust, zero-downtime key rotation mechanics.
Severity & Judged Area: Risk a reviewer will press. Bears on Service boundary / key rotation (Pillar 5, Decision 7).
F7: Unchecked Row Locking on Refresh Token Blacklisting
What we did: Audited concurrent token revocation handling in authservice/accounts/serializers.py (lines 43-50).
Control case result: Active refresh tokens matching an OutstandingToken entry are retrieved and blacklisted upon refresh.
What happened: RefreshSerializer.validate() looks up OutstandingToken by jti with .first(). If the jti is absent from the database, .first() returns None. No row is locked via select_for_update(), yet the serializer proceeds to create a BlacklistedToken, weakening concurrent single-use guarantees.
Requirement / document quote: Refresh token single-use guarantee specifications (Pillar 5, Decision 7).
Severity & Judged Area: Small flaw. Bears on Refresh token single-use guarantee (Pillar 5, Decision 7).
F8: Unbounded Dependency Version Pinning for DRF Extra
What we did: Inspected packaging and dependency constraints in shared/pyproject.toml (line 19).
Control case result: Core dependencies include upper version ceilings (PyJWT<3, djangorestframework<4).
What happened: The optional extra drf pins Django>=5.2 without an upper major version ceiling (e.g., no <7 or <6).
Requirement / document quote: Standard dependency pinning requirements for shared architectural libraries.
Severity & Judged Area: Small flaw. Bears on Shared library pinning (Pillar 6, Decision 8).
F9: Test Execution Anomalies in Shared Packaging
What we did: Executed pytest suites shared/tests/core and shared/tests/drf inside the direct Python 3.11 VM environment.
Control case result: DRF test suite ran with full success: 6 of 6 tests passed (6/6 DRF tests pass).
What happened: The core suite executed 18 tests, resulting in 16 passed and 2 failures:
ac15: Failed because Django was present in the global PYTHONPATH (test expected Django import to fail).
ac20: Failed because package was loaded from source rather than an installed wheel, expecting version metadata 1.0.1 instead of 0+unknown.
Requirement / document quote: Standalone operation and packaging validation requirements for Pillar 6.
Severity & Judged Area: Environment/packaging note. Bears on Shared library tests (Pillar 6, Decision 8).
4. Disproven Hypotheses
Em-dash / AT&T corruption in plain_text.py: DISPROVEN. plain_text.py preserves 'AT&T' cleanly without inserting a stray semicolon or corrupting text entities.
JSON booleans accepted by BrandWriteSerializer: DISPROVEN. DRF 3.18.3 properly rejects JSON true and false with 'Not a valid string.'.
Far-future iat accepted by verify_access_token: DISPROVEN. Tokens with future iat values are rejected with 'malformed'.
Double-minus '--5' and superscript '²' accepted by whole_number(): DISPROVEN. Both inputs are cleanly rejected by the parsing helper.
Brand rating divergence & slug truncation bugs from WordPress: DISPROVEN. Correctly handled in copy:
Brand.slug, Review.slug, and Industry.slug allocate max_length=200.
average_rating is computed dynamically in PostgreSQL using Avg + Round; wp_average_rating is never displayed or used for sorting.
Review enforces no artificial (brand, reviewer) unique constraint.
reviewer_location correctly remains an attribute on Review.
5. What Was Not Checked
Full Docker Compose stack (docker-compose.yml and docker-compose.tests.yml), as Docker is not installed in the sandbox VM.
Exact runtime parity with Django 6.1.4, Python 3.13, and PostgreSQL 18 (execution sandbox is constrained to Python 3.11.2, Django 5.2.20, and PostgreSQL 15.20).
Full backend (173 tests) and authservice (39 tests) acceptance test suites executed against live HTTP network containers.
React 19 + Vite + TypeScript frontend compilation and Playwright end-to-end suites (Node runtime is v18.20.4; browser binaries are missing).
The compile_scss management command and Dart Sass pipeline (Node v18.20.4 triggers ERR_REQUIRE_ESM on modern Dart Sass).
Volume stress testing at 100x scale (500 brands / 6,000 reviews) and concurrent dual-importer race condition testing.
Gunicorn and Nginx slow-client worker starvation tests and real-time concurrent key rotation stress tests.

