# SPEC: Module -- 310 Auth Service

**File:** `docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md`

v11 | Fri Dec 18 2026 - 09:19 AM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--module--100-main-app-skeleton.md`, `SPEC__ca-wp-to-django--module--300-shared-auth-library.md`

---

## Summary

The second Django project: the auth service, in its own container with its own database. It owns accounts, passwords, roles, and the private key, and it is the only thing that can issue a token. `CHALLENGE.md` lines 81 to 89 ask for it, and the seventh decision asks what it owns, how a token is checked, and how a token is revoked or a role changed before the token expires. A caller logs in with `POST /api/token/` and renews with `POST /api/token/refresh/`. Every token it issues is built to the contract of the shared library and passes that library's verifier.

## Goals

- **`A`**: `Its Own Container And Database` -- nothing of an account lives in the main app's database ([D9][d9]).
- **`B`**: `Tokens Only It Can Make` -- signed with a private key that never leaves the service; everyone else holds only the public key ([spec 000, row `7.2`][s000-7]).
- **`C`**: `A Change Takes Effect Within One Token's Life` -- a demoted or deactivated account loses its power at the next refresh, and an access token lives five minutes ([spec 000, row `7.7`][s000-7], [finding `AK`][f-ak]).
- **`D`**: `Every Default That Bites Is Closed` -- each default of the token package that the audit found dangerous is the planted fault of a criterion ([finding `AJ`][f-aj], [finding `AK`][f-ak], [finding `AM`][f-am]).

## Non-Goals

- **`A`**: `Importing The WordPress Accounts` -- module `320`.
- **`B`**: `Protecting The Main App's Endpoint` -- module `330`. This module does not change the `web` service.
- **`C`**: `Registration, Password Reset, A Login Page, Social Login, MFA` -- out of scope in `CHALLENGE.md` lines 119 and 120. A token is obtained with `curl`.
- **`D`**: `Limiting Login Attempts` -- no throttle is built. It is named under Not Proven.
- **`E`**: `Withdrawing One Access Token` -- there is no per-request check-back. An access token is good until it expires ([spec 000, row `7.7`][s000-7]).
- **`F`**: `The Admin Site` -- not installed.

## Decisions

| Decision | Value |
|----------|-------|
| `310.1` Where it lives | `authservice/`, a Django project with the settings package `authservice/config/` and one app, `authservice/accounts/`. Reason: [spec 000, row `0.3`][s000-0]. |
| `310.2` Compose | Two services are added: `auth` on port `8001` and its database `auth-db` (`postgres:18`, its own named volume at `/var/lib/postgresql`, a health check). No existing service is changed. The app server listens on all interfaces and starts without a control socket, as the main app's does. It runs two workers of 16 threads, the same as the main app ([decision `100.11`][s100-d]), so a connection that sends nothing does not stop a login. Reason: [D9][d9], [D15][d15], [D17][d17], [finding `BB`][f-bb], [finding `S`][f-s]. |
| `310.3` The account | One model, `Account`, the project's user model: an internal id; `uuid`, unique, made when the row is made, and the only id that ever leaves the service; `username`, unique, at most 150 characters: letters, numbers, `@`, `.`, `+`, `-`, and `_`, with spaces allowed between them and never at either end, because a WordPress login may hold a space and the login endpoint trims the ends of what it is sent; `email`; `display_name`; `role`, `reader` or `editor`, `reader` unless set; `is_active`; `wp_user_id`, unique, empty for an account that did not come from WordPress; and the password hash Django keeps. Reason: [spec 000, rows `7.1` and `7.3`][s000-7], [finding `AH`][f-ah], [finding `AG`][f-ag], [issue #180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180). |
| `310.4` Login | `POST /api/token/` with `username` and `password` answers `200` with `access` and `refresh`. A wrong password, an unknown name, and an inactive account all answer `401` with the same body, so the answer never says which was wrong. Reason: [spec 000, row `7.8`][s000-7], [finding `AK`][f-ak]. |
| `310.5` The access token | A JWT signed RS256. Its claims are exactly the nine the shared library's `access_claims` function returns, taken from that function: the service spells no claim name itself. `sub` is the account's `uuid`. It lives 300 seconds. Reason: [spec 000, rows `7.2` to `7.4`][s000-7], [module spec 300, decision `300.5`][s300], [finding `AJ`][f-aj]. |
| `310.6` Refresh | `POST /api/token/refresh/` with `refresh` answers `200` with a new `access` and a new `refresh`. The refresh token just used is dead from that moment. A refresh token lives one day. Reason: [spec 000, row `7.7`][s000-7], [finding `AK`][f-ak]. |
| `310.7` A refresh reads the account again | Both the new access token and the rotated refresh token carry the account's role in the database at that moment, not the role the old token carried. An account that is no longer active gets `401`. Reason: [spec 000, row `7.7`][s000-7], [finding `AK`][f-ak]. |
| `310.8` The keys | One RSA key pair, 2048 bits, made by the service the first time it starts and found no key. The private key sits in a volume only `auth` mounts. The public key is also written to a second volume that other services may mount read-only. No key is in the repository or in the image. Reason: [spec 000, row `7.2`][s000-7], [finding `BD`][f-bd]. |
| `310.9` The emergency lever | `manage.py rotate_keys` makes a new pair. Every token issued before it stops verifying at once. Reason: [spec 000, row `7.7`][s000-7]. |
| `310.10` Operator commands | `create_account`, `set_password`, `set_role`, and `set_active`. A password is read from standard input, never from the command line, so it is not left in a shell history or a process list. `create_account` normalizes and validates the username, email, and uniqueness through the same `Account` rule `import_wp_users` uses, before reading the password, and prints one plain error line on refusal. `set_password` and `set_active false` end every earlier session of the account, so setting it active again brings none back: in the transaction that saves the change, every refresh token issued before is blacklisted, and login and refresh lock the account's row before they issue one, so none slips through. An access token already issued lives out its 300 seconds (Non-Goal `E`). Reason: [spec 000, row `3.10`][s000-3], [finding `AF`][f-af], [issue #178](https://github.com/flavioespinoza/ca-wp-to-django/issues/178). |
| `310.11` The shared library | `authservice/requirements.txt` pins `service-auth` to one exact version, and the image build installs that version from the wheel built out of `shared/`. A pin the wheel does not match fails the build. Reason: [spec 000, rows `8.4` and `8.5`][s000-8], [module spec 300, decision `300.14`][s300], [finding `AO`][f-ao], [finding `AR`][f-ar]. |
| `310.12` Settings from the environment | `AUTH_SECRET_KEY`, `AUTH_DEBUG` (off unless `1`), `AUTH_ALLOWED_HOSTS` (never `*`), the database settings, `AUTH_TOKEN_ISSUER`, and `AUTH_TOKEN_AUDIENCE`, each with a local default in compose. Reason: [finding `BB`][f-bb]. |
| `310.13` Health | `GET /healthz/` answers as the main app's does: `200` with `ok` and `ok`, or `503` when its database cannot be reached. Reason: [finding `BB`][f-bb]. |
| `310.14` How tokens are issued | With `djangorestframework-simplejwt` 5.5.1, the version the audit ran, set to this spec: RS256, rotation on, the used token blacklisted inside a locked transaction so concurrent refreshes allow at most one winner, the subject taken from `uuid`. A second way is named under Option B. Reason: [D30][d30], [finding `AJ`][f-aj], [Version Facts][version-facts]. |
| `310.15` Unusable signing keys, and other errors | When the private or public key file is missing, unreadable, empty, or not a valid key on login or refresh, the service answers `503` with a plain JSON error body and logs the unusable path (never the key content) rather than crashing `500`. Login loads both keys before it checks the password, so the answer is the same `503` for a right password, a wrong one, and an unknown name. A database that cannot be reached is a JSON `503` too, an unhandled error is a JSON `500`, a request refused before any view is a JSON `400`, and an address the service does not have, such as `/api/token` without its last slash, is a JSON `404`, each with one fixed `detail`. Every `503` and `500` is written to the log with its path, and an error with its class and its code lines and without its message, which can repeat what the caller sent. Reason: [spec 000, row `7.2`][s000-7], [issue #178](https://github.com/flavioespinoza/ca-wp-to-django/issues/178), [issue #210](https://github.com/flavioespinoza/ca-wp-to-django/issues/210). |
| `310.16` A health check on `auth` | `auth` has a container health check that asks its own `/healthz/` on port `8001` from inside the container, with the Python the image already holds, sending the first host of `AUTH_ALLOWED_HOSTS` as the Host header. `docker compose up --wait` then returns only once the service answers. Reason: [issue #188][i188], [finding `BB`][f-bb]. |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### Contract

- **`A`**: `Login` -- `POST /api/token/` takes JSON with `username` and `password`. `200`: `{"access": "...", "refresh": "..."}`. `401`: one fixed body for every failed login. `400`: a field is missing, or the body cannot be read as JSON, one nested too deeply included. `503`: a key file or the database cannot be used, whatever the name and password are.
- **`B`**: `Refresh` -- `POST /api/token/refresh/` takes JSON with `refresh`. `200`: a new `access` and a new `refresh`. `401`: the token is not a refresh token, was already used, has expired, was issued before the account's password was last set or the account was last set inactive, or belongs to an account that is not active. `400` and `503`: as for a login.
- **`C`**: `What An Access Token Holds` -- exactly `sub`, `role`, `token_type`, `ver`, `iss`, `aud`, `iat`, `exp`, and `jti`, and nothing else: no username, no email, no internal id.
- **`D`**: `What A Refresh Token Is For` -- it MUST be refused by anything that expects an access token, and an access token MUST be refused by the refresh endpoint.
- **`E`**: `Nothing Else Is Served` -- the service has these two endpoints and `/healthz/`. Any other path answers `404`, as JSON (decision `310.15`).

### Rules

- **`A`**: `The Private Key Stays Home` -- the private key MUST NOT be written anywhere but the volume only `auth` mounts, and MUST NOT appear in a log, a response, or an image layer.
- **`B`**: `Keys Are Made At First Start` -- never when the image is built.
- **`C`**: `One Answer For A Failed Login` -- the status, the body, and the headers MUST be the same whatever the reason.
- **`D`**: `The Claims Come From The Library` -- the payload of an access token MUST be the return value of `service_auth.contract.access_claims` ([module spec 300, The Public Interface][s300-interface]).
- **`E`**: `Passwords Are Django's` -- stored with Django's password hashers and checked with Django's own check. No password is logged or echoed.

### Option B

Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is written in the evidence file with what failed. The criteria are the same for both.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| Issuing tokens (decision `310.14`) | `djangorestframework-simplejwt` 5.5.1, configured | two small views of our own: the access token signed with PyJWT from `access_claims`, and the refresh token a random value stored hashed in a table, single use | the package cannot emit exactly the nine claims from `access_claims`, cannot re-read the role on refresh without patching its inner code, or does not run on Django 6.1.4 |
| Making the key pair (decision `310.8`) | the `cryptography` package, at first start | the `openssl` command, at first start | `cryptography` has no ready-built wheel for the pinned image |
| Handing out the public key (decision `310.8`) | a volume other services mount read-only | an environment variable the operator fills from the key file, with one step added to the README | compose will not share the volume read-only as needed |
| Installing the shared library (decision `310.11`) | a wheel built in a stage of the image build | the package folder copied in and installed from its path, at the pinned version | the wheel stage cannot reach `shared/` from the repository-root context |
| A second database server (decision `310.2`) | its own `postgres:18` container | none: [D9][d9] requires its own database, so the build stops and reports | the second container cannot start beside the first |

### Files

```txt
authservice/
  Dockerfile                    built from the repository root; installs the shared library's wheel
  entrypoint.sh                 make the key pair if none exists, migrate, start the app server
  manage.py  requirements.txt  requirements-dev.txt  pyproject.toml
  config/                       settings, urls, wsgi, health, the JSON parser, the error answers, the log format
  accounts/
    models.py  migrations/      Account
    views.py  serializers.py    login and refresh
    keys.py                     load, make, and rotate the key pair
    management/commands/        create_account, set_password, set_role, set_active, rotate_keys
  tests/acceptance/test_i34_module_310.py
  tests/acceptance/test_i210_module_310.py  one test for an address the service does not have
docker-compose.yml              two services added: auth, auth-db; two volumes for keys
README.md                       one section added: the auth service, and how to get a token
docs/evidence/                  the evidence file for this module's build
```

### Rules For The Build

The eight rules of [module spec 100][s100-rules] hold here, read for this service. These are added.

- **`A`**: `What A Test May Use` -- the two endpoints over HTTP; the operator commands, through `docker compose exec`; the public key, read from its volume; and the shared library's `verify_access_token`, installed for the tests, to check a token the way the main app will.
- **`B`**: `Volumes Are Not Wiped` -- a test MUST NOT remove a volume. A test that needs a fresh key uses `rotate_keys`.
- **`C`**: `Pins Confirmed` -- `djangorestframework-simplejwt` 5.5.1 was read at its tag. Every other new package MUST be confirmed before pinning.
- **`D`**: `Prior Proofs First` -- the probes named in each criterion's Prior proof are asked for before a test is written, and ported where usable.
- **`E`**: `Option B Is Reported` -- taking any Option B is written in the evidence file, with what failed.
- **`F`**: `Earlier Modules Stay Green` -- every sealed test of an earlier module MUST still pass, unchanged.

## Acceptance Criteria

"An editor" is an account made with `create_account` with the role `editor` and a password the test chose. Each Given starts with the stack up.

- **`I34-AC1`**: Given a fresh clone with `docker compose up -d` run, When `GET http://localhost:8001/healthz/` is called from the host within 60 seconds, Then the status is `200` and the body has `status` and `database` equal to `ok`. Planted fault: the app server is started with no bind address. Prior proof: finding `BB` (run 5 F46 to F49; run 6 F25, F31; run 7 D01, D02).
- **`I34-AC2`**: Given an editor, When the tables of `auth-db` and of `web-db` are listed, Then the account table is in `auth-db` and no table of `web-db` holds an account, a password, or a role. Planted fault: the auth service is pointed at `web-db`. Prior proof: finding `S` (run 10 C14, C16, C17, N04).
- **`I34-AC3`**: Given an editor, When `POST /api/token/` is called with the right name and password, Then the status is `200`, and the `access` value passes the shared library's `verify_access_token` with the public key, the issuer, and the audience, giving the role `editor`. Planted fault: tokens are signed with HS256 and the project's secret key, the package's default. Prior proof: finding `AJ` (run 4 F62, F63; run 5 F50 to F52; run 6 F32, F33; run 8 A01, A14).
- **`I34-AC4`**: Given an editor's access token, When its payload is decoded, Then it holds exactly the nine claims of decision `310.5`, and `exp` minus `iat` is `300`. Planted fault: the package's default claim `user_id` is left in. Prior proof: finding `AJ` (run 4 F62, F63; run 5 F50 to F52; run 6 F32, F33; run 8 A01, A14).
- **`I34-AC5`**: Given two accounts made one after the other, When the second logs in, Then the `sub` of its access token is that account's `uuid`, as `create_account` printed it, and is not the text `2`. Planted fault: the subject is the row's own id. Prior proof: finding `AH` (run 4 F67).
- **`I34-AC6`**: Given an editor, When login is tried with a wrong password and then with a name no account has, Then both answers are `401` with the same body. Planted fault: an unknown name gets a message of its own. Prior proof: none.
- **`I34-AC7`**: Given an editor who was then set inactive, When login is tried with the right password, Then the status is `401` with the same body as any failed login. Planted fault: the active flag is not checked at login. Prior proof: finding `AK` (run 4 F64; run 5 F54; run 6 F34; run 8 A09 to A12).
- **`I34-AC8`**: Given a login with the `password` field left out, When the answer is read, Then the status is `400`. Planted fault: a missing field is not handled and the answer is `500`. Prior proof: none.
- **`I34-AC9`**: Given an editor's refresh token, When `POST /api/token/refresh/` is called with it, Then the status is `200`, the new `access` passes the verifier, and the new `refresh` differs from the old one. Planted fault: rotation is off, the package's default, so no new refresh token is given. Prior proof: finding `AK` (run 4 F64; run 5 F54; run 6 F34; run 8 A09 to A12).
- **`I34-AC10`**: Given a refresh token that has been used once, When it is used again, Then the status is `401`. Planted fault: the blacklist is not installed, so a used token is accepted. Prior proof: finding `AK` (run 4 F64; run 5 F54; run 6 F34; run 8 A09 to A12).
- **`I34-AC11`**: Given an editor who logged in and was then given the role `reader`, When the refresh token is used, Then the new access token's role is `reader`. Planted fault: the role is copied from the old token. Prior proof: finding `AK` (run 4 F64; run 5 F54; run 6 F34; run 8 A09 to A12).
- **`I34-AC12`**: Given an editor who logged in and was then set inactive, When the refresh token is used, Then the status is `401`. Planted fault: the account is not read again on refresh. Prior proof: finding `AK` (run 4 F64; run 5 F54; run 6 F34; run 8 A09 to A12).
- **`I34-AC13`**: Given an editor's access token, When it is sent to `POST /api/token/refresh/` as `refresh`, Then the status is `401`. Planted fault: the refresh endpoint does not check the token type. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I34-AC14`**: Given an editor's refresh token, When it is given to the shared library's `verify_access_token`, Then it is refused with the reason `wrong_type`. Planted fault: the refresh token is issued with the token type `access`. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I34-AC15`**: Given the stack up, When the files of the shared key volume are listed, Then there is one file, it begins `-----BEGIN PUBLIC KEY-----`, and no file there holds the words `PRIVATE KEY`. Planted fault: the private key is written to the shared volume as well. Prior proof: finding `BD` (run 4 F63; run 6 F32; run 7 D31).
- **`I34-AC16`**: Given the built `auth` image and the repository, When the image is started with no volume and its key folders are listed, and the repository's tracked files are searched, Then no key file is in either. Planted fault: the key pair is made while the image is built. Prior proof: finding `BD` (run 4 F63; run 6 F32; run 7 D31).
- **`I34-AC17`**: Given an editor's access token, When `rotate_keys` is run and the editor logs in again, Then the old token is refused by the verifier with the new public key, reason `bad_signature`, and the new token passes. Planted fault: the service goes on signing with the key it loaded at start. Prior proof: none.
- **`I34-AC18`**: Given the built `auth` image, When its installed packages are listed, Then `service-auth` is there at the version `authservice/requirements.txt` pins; and Given that pin changed to a version the wheel is not, When the image is built, Then the build fails. Planted fault: the requirements file names the library with no version. Prior proof: finding `AO` (run 4 F72; run 5 F56; run 8 A20 in part, A21 in part, N09).
- **`I131-AC1`**: Given an empty account table, When `create_account` is run with an invalid username or an invalid email and no password on standard input, Then the command exits non-zero with one plain error line, writes no account, and does not read a password. Planted fault: `create_account` skips `Account.full_clean`, so invalid usernames and emails are saved. Prior proof: none.
- **`I131-AC2`**: Given an existing account named `alice`, When `create_account` is run with the fullwidth name `ａｌｉｃｅ` and no password on standard input, Then the command exits non-zero with one plain error line, no traceback, writes no second account, and does not read a password. Planted fault: `create_account` checks duplicates before Unicode NFKC normalization, so `create_user` crashes with a database integrity traceback. Prior proof: none.
- **`I131-AC3`**: Given the private or public key file is missing or unreadable, When `POST /api/token/` or `POST /api/token/refresh/` is called, Then the status is `503` with a plain JSON error body that does not leak the key path or a traceback, and the server log records the unreadable key path. Planted fault: `load_private_key` or `load_public_key` raises an unhandled `OSError` and the endpoint answers `500`. Prior proof: none.
- **`I131-AC4`**: Given an editor who logged in and was then given the role `reader`, When `POST /api/token/refresh/` is called with the refresh token, Then both the new access token and the new refresh token carry the role `reader`, and the new refresh token is still refused by `verify_access_token` with the reason `wrong_type`. Planted fault: rotation copies the old `role` claim onto the new refresh token. Prior proof: none.
- **`I131-AC5`**: Given an editor's refresh token, When eight concurrent `POST /api/token/refresh/` requests send that same token at once against PostgreSQL, Then exactly one answers `200` and the other seven answer `401`. Planted fault: refresh blacklisting runs without a transaction lock and ignores whether the blacklist row was newly created, allowing multiple concurrent refreshes to succeed. Prior proof: none.
- **`I131-AC6`**: Given an existing private or public key file that is empty or contains non-key text such as `garbage`, When `POST /api/token/` or `POST /api/token/refresh/` is called, Then the status is `503` with a plain JSON error body that does not leak the key path, key content, or a traceback, and the server log records the unusable key path without logging its contents. Planted fault: `load_private_key` or `load_public_key` only catches `OSError` and returns the empty or invalid text, so PyJWT raises `InvalidKeyError` and the endpoint answers `500`. Prior proof: none.
- **`I210-AC1`**: Given the stack up, When an address the service does not have is called, `/api/token` and `/api/token/refresh` without their last slash among them, Then the status is `404`, the content type is `application/json`, and the body is one fixed text. Planted fault: no `handler404` is set, so the framework's HTML page answers. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 38 |
| `runtime_seconds_max` | 390 |

- **`A`**: `Where The Numbers Come From` -- 25 criteria (18 original, `I131-AC1` to `I131-AC6`, and `I210-AC1`), with half again as headroom, rounded up (`ceil(25 * 1.5)`), gives 38 tests. The run time is an estimate, not a measurement on PostgreSQL: 10 seconds a test for 38 tests gives 380 seconds, rounded up to the next 30. Both numbers are tuned once the new criteria are timed on Docker and PostgreSQL. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `Guessing Passwords` -- nothing limits login attempts. It is out of this module's scope and would be the first thing to add before real use.
- **`B`**: `The Five Minutes` -- that an access token dies after 300 seconds is shown by its `exp`, and by the library's own criterion for an expired token. No test waits five minutes.
- **`C`**: `Other Services After A Key Rotation` -- that the main app picks up a new public key is module `330`'s to show.
- **`D`**: `The Key's Strength And Storage` -- a 2048-bit key in a volume is right for a laptop. A real deployment keeps the private key in a secrets store; nothing here shows that.
- **`E`**: `Secrets In Logs` -- Rule `A` and Rule `E` are shown by reading the code and one sample of the logs in the evidence file, not by a criterion.
- **`F`**: `The Package On This Django` -- `djangorestframework-simplejwt` 5.5.1 is dated before Django 6.1. The audit ran the two together, and this repository does now: the auth service pins both, and its gate passes.
- **`G`**: `The Length Of A Session` -- nothing caps it. A refresh token lives one day, but each refresh gives a new one, so a caller who refreshes every day stays logged in until the password is set again, the account is set inactive, or the keys are rotated.

## Alternatives Considered

- **`A`**: `Opaque Tokens And A Check-Back On Every Request` -- rejected in spec 000: every write would depend on this service being up ([finding `AL`][f-al]).
- **`B`**: `A Shared HMAC Secret` -- rejected in spec 000: the main app could then mint an editor token ([finding `BD`][f-bd]).
- **`C`**: `Roles As Django Groups And Permissions` -- rejected: two roles need one field, and a field is one value to put in a token.
- **`D`**: `The Account's Row Id As The Subject` -- rejected: it is the number space that named the wrong person in the audit ([finding `AH`][f-ah]).
- **`E`**: `A Key Pair Committed For Convenience` -- rejected: a private key in a public repository is no key.
- **`F`**: `A Password On The Command Line` -- rejected under decision `310.10`.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the account, login and refresh, the keys, fourteen decisions, an Option B table, eighteen criteria with planted faults and prior proofs. |
| Dec 13 2026 | v2 | The lead approved issuing tokens with the ready-made package first, with our own two views as Option B (D30, decision `310.14`). Module spec 300 is merged, so decisions `310.5` and `310.11` and rule `D` now link it. The Option B section stands with its five rows. Both unresolved questions are closed and the section is removed. Status is Active. No criterion changed. |
| Dec 13 2026 | v3 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 27 tests, and at most 270 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 15 2026 | v4 | Decision `310.2` says the service runs two workers of 16 threads, as the main app does, after [issue #115](https://github.com/flavioespinoza/ca-wp-to-django/issues/115) showed that a plain worker stops for one silent connection, and two plain workers for two. No criterion and no sealed test changed. |
| Dec 15 2026 | v5 | Added `I131-AC1` to `I131-AC5` for issue #131: shared `Account` validation and NFKC normalization in `create_account` before reading the password, `503` with logging when signing keys are unreadable, fresh `role` on rotated refresh tokens, and serialized single-winner refresh rotation under concurrency (removing `Two Requests At Once` from Not Proven). Added decision `310.15`, updated decisions `310.7`, `310.10`, and `310.14`, and raised the test budget estimate to 35 tests and 330 seconds. |
| Dec 15 2026 | v6 | Broadened decision `310.15` to cover empty or invalid key files (never logging key content) and added `I131-AC6` (24 criteria total); updated Budget to 36 tests and 360 seconds (estimate). |
| Dec 17 2026 | v7 | For [issue #178](https://github.com/flavioespinoza/ca-wp-to-django/issues/178): decision `310.10` says `set_password` ends every earlier session, decision `310.15` says login loads the keys before it checks the password, Contract `A` and `B` name both, and Not Proven gains item `G`. The tests are in `authservice/tests/acceptance/test_i178_module_310.py`. No criterion and no sealed test changed. |
| Dec 18 2026 | v8 | For [issue #178](https://github.com/flavioespinoza/ca-wp-to-django/issues/178), its auth half of four holes: decision `310.10` says `set_active false` ends every earlier session, decision `310.15` says how a database that is down and an unhandled error are answered and logged, and Contract `A` and `B` name a body nested too deeply. The tests are in `authservice/tests/acceptance/test_i178_errors_module_310.py`. No criterion and no sealed test changed. |
| Dec 18 2026 | v9 | Added decision `310.16`, a container health check on `auth`; its tests are in `backend/tests/acceptance/test_i188_health_checks.py` (spec 100, decision `100.14`). No criterion changed. |
| Dec 18 2026 | v10 | For [issue #180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180): decision `310.3` gives the account the service's own username rule, Django's characters with spaces between them, in migration `0002_username_with_spaces`. No stored row, no criterion, and no sealed test changed. |
| Dec 18 2026 | v11 | For [issue #210](https://github.com/flavioespinoza/ca-wp-to-django/issues/210): decision `310.15` and Contract `E` say that an address the service does not have is a JSON `404`, with `I210-AC1` in `authservice/tests/acceptance/test_i210_module_310.py` (25 criteria in all). The budget is 38 tests and 390 seconds, by the same rule as before. No other decision, no other criterion, and no sealed test changed. |

[s000-0]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#0-across-the-whole-build
[s000-3]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#3-migration-approach
[s000-7]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#7-service-boundary
[s000-8]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#8-shared-library
[s100-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
[version-facts]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#version-facts
[f-s]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-s
[f-af]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
[f-ag]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
[f-ah]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
[f-aj]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
[f-ak]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
[f-al]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-al
[f-am]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
[f-ao]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
[f-ar]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ar
[f-bb]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
[f-bd]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
[s300]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
[s300-interface]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
[d30]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d30-tokens-are-issued-with-the-ready-made-package-first
[d9]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d9-the-auth-service-has-its-own-container-and-its-own-database
[d15]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d15-additions-to-two-shipped-files-and-nothing-else
[d17]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d17-gunicorns-control-socket-is-off
[s100-d]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#silent-connections
[i188]: https://github.com/flavioespinoza/ca-wp-to-django/issues/188
