# SPEC: Module -- 300 Shared Auth Library

**File:** `docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md`

v5 | Fri Dec 18 2026 - 12:16 AM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--directive--spec-format.md`

---

## Summary

The installable Python package both Django services share: the token contract, the code that verifies an access token, the role check, and a thin adapter for Django REST Framework. `CHALLENGE.md` lines 91 to 98 ask for it: its own `pyproject.toml`, versioned, its own tests that run without either Django project, and small. It answers the eighth decision: what went in, what stayed out, how the services pin and upgrade it, and how a breaking change ships without deploying both at once. Its public interface is a set of functions, so its criteria are function calls and their results.

## Goals

- **`A`**: `One Definition Of A Valid Token` -- the service that issues tokens and the service that checks them read the same claim names from the same place ([spec 000, row `7.4`][s000-7]).
- **`B`**: `Every Refusal Has A Test` -- a bad signature, an expired token, a missing expiry, a refresh token, a wrong issuer or audience, a wrong algorithm, an unknown version, a subject that is not a UUID, and an unknown role are each refused, each by its own criterion ([finding `AM`][f-am]).
- **`C`**: `Usable Without Django` -- the core installs and passes its tests where Django is not installed ([finding `AN`][f-an]).
- **`D`**: `Small` -- five modules, each used by both services or by the contract between them.

## Non-Goals

- **`A`**: `Issuing Tokens` -- signing, the private key, login, and refresh belong to the auth service, module `310`. This package never holds a private key.
- **`B`**: `Accounts` -- no user model, no lookup, no password.
- **`C`**: `Wiring Into A Service` -- installing the package into the two images is done by modules `310` and `330`.
- **`D`**: `Key Rotation` -- one public key at a time. Accepting several keys by key id is a later version.
- **`E`**: `Revoking One Token` -- the package checks what a token says. It does not ask anyone whether the token was withdrawn ([spec 000, row `7.7`][s000-7]).

## Decisions

| Decision | Value |
|----------|-------|
| `300.1` Where it lives and its name | `shared/`, with its own `pyproject.toml`, a `src/` layout, and its own tests. The distribution is `service-auth`; the import name is `service_auth`. Reason: [spec 000, rows `0.3` and `8.1`][s000-8]. |
| `300.2` What is in it | `contract` (claim names, token types, roles, the token version, and the function that builds an access token's claims), `verify` (the verifier), `roles` (the role check), `errors` (one error type), and `drf` (the adapter). Reason: [spec 000, row `8.1`][s000-8], [finding `AN`][f-an]. |
| `300.3` What is kept out | Signing and keys, models, settings, HTTP clients, account lookups, and anything only one service uses. Reason: [spec 000, row `8.2`][s000-8]. |
| `300.4` The core needs no Django | `contract`, `verify`, `roles`, and `errors` import only the standard library and PyJWT. Importing the package does not import the adapter. Reason: [finding `AN`][f-an]. |
| `300.5` The claims | Nine, and no other: `sub`, `role`, `token_type`, `ver`, `iss`, `aud`, `iat`, `exp`, `jti`. One function builds them, so the issuer never spells a claim name itself. An access token lives 300 seconds unless the caller says otherwise. Reason: [spec 000, rows `7.4` and `7.7`][s000-7], [finding `AJ`][f-aj]. |
| `300.6` What the verifier checks | The signature, with the public key and RS256 only; that `exp` is present and not passed; that `token_type` is `access`; that `iss` and `aud` are the expected ones; that `ver` is a version this package reads; that `sub` is a UUID; that `role` is a known role; and that all nine claims are present. Reason: [spec 000, row `7.4`][s000-7], [finding `AM`][f-am], [finding `BD`][f-bd]. |
| `300.7` One error | Every refusal raises `InvalidToken`, with a short reason code such as `expired` or `bad_signature`. No error from PyJWT escapes, and no error message holds the token or a key. Reason: [finding `AM`][f-am]. |
| `300.8` The subject | `sub` is the account's UUID as text. A subject that is not a UUID is refused, so a row's integer key or a WordPress id can never pass as an identity. Reason: [spec 000, row `7.3`][s000-7], [finding `AH`][f-ah]. |
| `300.9` Roles | Two: `reader` and `editor`. The role check is an exact match. A token with any other role is refused. Reason: [spec 000, row `3.11`][s000-3], [finding `AG`][f-ag]. |
| `300.10` The adapter | Behind the optional extra `drf`: an authentication class that reads `Authorization: Bearer`, a permission that requires a role, and a small object standing for the caller. It looks nothing up in a database and works where `django.contrib.auth` is not installed. With no token or a bad one the answer is `401` with `WWW-Authenticate: Bearer`; with a good token and the wrong role it is `403`. The public key in its settings is either the key as text or a function that takes nothing and returns the key; a function is called each time a token is checked, so a host that reads a new key after a rotation needs no restart. Reason: [D8][d8], [finding `AM`][f-am], [spec 000, rows `7.1` and `7.7`][s000-7]. |
| `300.11` The token version | `ver` is `1`. The verifier holds the set of versions it reads, today only `1`. A breaking change to the token adds `2` to that set in one release and removes `1` in a later one. Reason: [spec 000, row `8.6`][s000-8], [finding `AP`][f-ap]. |
| `300.12` The package version | Semantic versioning, starting at `1.0.0`. A patch release fixes without changing behavior a caller sees; a minor release adds, such as reading a second token version; a major release removes or changes, such as dropping an old token version or a public name. Every change to the package is a new version number. Reason: [finding `AO`][f-ao], [D29][d29]. |
| `300.13` Dependency bounds | The package declares floors at the versions it was tested on and a ceiling at the next major version: `PyJWT[crypto]>=2.15,<3`, and for the extra, `Django>=5.2` and `djangorestframework>=3.18,<4`. Each service pins its own exact versions. Reason: [spec 000, row `8.4`][s000-8], [D10][d10]. |
| `300.14` How a version reaches a service | The package is built to a wheel. A service's requirements file names `service-auth` at one exact version, and its image build installs that version from the wheel and fails when the two differ. So an upgrade is three steps: raise the package's version, change the service's pin, rebuild the image. Reason: [spec 000, rows `8.4` and `8.5`][s000-8], [finding `AO`][f-ao], [finding `AR`][f-ar]. |
| `300.15` Its tests | pytest, in `shared/tests/`, in two groups: the core, run where Django is not installed, and the adapter, run with the extra installed and Django configured by the tests themselves. Neither group needs either Django project. Both run with Docker and nothing else. Reason: [spec 000, row `8.3`][s000-8], [finding `AN`][f-an]. |
| `300.16` No key in the repository | The tests make their own RSA key pair when they start. Reason: [finding `BD`][f-bd]. |
| `300.17` The faults its follow-up tests plant | Four faults that passed every earlier test now fail one: any auth scheme accepted, extra parts in the `Authorization` header accepted, a role matched as part of a longer word (`has_role` as a substring check), and `HS256` allowed beside `RS256`. The tests are new files, `shared/tests/core/test_i188_library_faults.py` and `shared/tests/drf/test_i188_adapter_faults.py`; each passes on the library and fails with its fault planted. The library's code and its version `1.0.1` do not change. Reason: [issue #188][i188]. |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### The Public Interface

```txt
service_auth.contract
  TOKEN_VERSION = 1          ACCESS = "access"      REFRESH = "refresh"
  ROLE_READER = "reader"     ROLE_EDITOR = "editor"
  access_claims(subject, role, *, issuer, audience, now=None, lifetime_seconds=300) -> dict

service_auth.verify
  verify_access_token(token, *, public_key, issuer, audience) -> Claims
  Claims: subject, role, token_type, version, issuer, audience, issued_at, expires_at, token_id

service_auth.roles
  has_role(claims, role) -> bool

service_auth.errors
  InvalidToken(reason)       reason is one of: malformed, bad_signature, wrong_algorithm, expired,
                             missing_claim, wrong_type, wrong_issuer, wrong_audience,
                             unsupported_version, bad_subject, unknown_role

service_auth.drf             (needs the extra "drf")
  AccessTokenAuthentication  reads SERVICE_AUTH = {"PUBLIC_KEY", "ISSUER", "AUDIENCE"} from Django settings;
                             PUBLIC_KEY is the key as text, or a function that returns it
  HasRole(role)              a permission
  TokenUser                  id is the subject; role; is_authenticated is True
```

- **`A`**: `The Names Are The Contract` -- these names and reason codes MUST NOT change inside one major version.
- **`B`**: `Nothing Else Is Public` -- any other name in the package is private and MAY change in any release.

### Rules

- **`A`**: `Only RS256` -- the verifier MUST pass the list of allowed algorithms itself and MUST NOT take the algorithm from the token.
- **`B`**: `Expiry Is Required` -- a token with no `exp` MUST be refused; the library underneath accepts one unless told to require it ([finding `AM`][f-am]).
- **`C`**: `No Leeway` -- the verifier allows no grace period after `exp`.
- **`D`**: `Errors Say Little` -- an `InvalidToken` MUST carry its reason code and MUST NOT carry the token, a key, or the text of the underlying error.
- **`E`**: `The Adapter Translates` -- every `InvalidToken` MUST become a `401` in the adapter. It MUST NOT become a `403` or a `500`.
- **`F`**: `A Key Function Is Called Every Time` -- when `PUBLIC_KEY` is a function, the adapter MUST call it for each token it checks and MUST NOT keep its answer. Keeping a key between requests is the host's choice, made inside its own function.

### Option B

A fallback is named for every choice here that rests on a tool or a boundary nobody has yet run in this repository. Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is reported, not done quietly.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| RS256 support | PyJWT with its `crypto` extra, which brings `cryptography` | pin the newest `cryptography` that ships a ready-built wheel for the pinned Python image | the image build tries to compile `cryptography` |
| Build backend | setuptools, named in `pyproject.toml` | hatchling | the `src/` layout or the version field does not build cleanly |
| Reading the version | `importlib.metadata` at import | one constant in the package, read by the build | the version is wrong or missing when the package is run from source |
| Running the tests with Docker only | one service under a compose profile, with a target for each group | two `docker build` and `docker run` lines in the README, no compose change | compose profiles get in the way of `docker compose up -d` |
| Configuring Django for the adapter tests | `settings.configure()` in the tests' own setup | a small settings module inside `shared/tests/` | the framework reads its settings before the setup runs |
| The adapter without `django.contrib.auth` | the framework told it has no user class | none: the build stops and reports | the framework cannot run that way |
| No grace period | zero seconds | a setting, zero by default | two containers on one host disagree about the time |

### Files

```txt
shared/
  pyproject.toml                 name, version 1.0.1, the bounds, the extra "drf"
  Dockerfile                     two targets: core (no Django) and drf
  src/service_auth/
    __init__.py                  the version; imports nothing from drf
    contract.py  verify.py  roles.py  errors.py  drf.py
  tests/
    core/                        function calls only
    drf/                         a view inside the tests, called through the framework's test client
docker-compose.yml               one service added under a profile, for the tests
README.md                        one section added: the shared library, its tests, and how a new version reaches each service
docs/evidence/                   the evidence file for this module's build
```

### Rules For The Build

The eight rules of [module spec 100][s100-rules] hold here, read for a library: tests first and sealed, tests from outside, test names carry the criterion, every fault planted, doc comments with a `See:` line, tags confirmed before pinning, shipped files, and no secret. These are added.

- **`A`**: `Tests Call The Public Interface` -- a test MUST use only the names in The Public Interface, as a caller would. It MAY build and sign tokens itself with PyJWT and its own key pair.
- **`B`**: `Two Environments` -- the core tests MUST run where `import django` fails. The evidence file shows the list of installed packages for each group.
- **`C`**: `Pins Confirmed` -- PyJWT 2.15.1 was read at its tag. `cryptography`, the build backend, and pytest MUST each be confirmed before pinning.
- **`D`**: `Prior Proofs First` -- the probes named in each criterion's Prior proof are asked for before a test is written, and ported where usable.
- **`E`**: `Option B Is Reported` -- taking any Option B MUST be written in the evidence file, with what failed.
- **`F`**: `Earlier Modules Stay Green` -- every sealed test of an earlier module MUST still pass, unchanged.

## Acceptance Criteria

Each Given starts with a key pair the test made, an issuer, and an audience. "A good token" is the output of `access_claims` for a UUID subject and the role `editor`, signed with the private key using RS256.

- **`I35-AC1`**: Given a good token, When `verify_access_token` is called with the public key, the issuer, and the audience, Then it returns claims whose subject is that UUID, whose role is `editor`, whose token type is `access`, and whose version is `1`. Planted fault: the verifier reads the subject from a claim named `user_id`. Prior proof: finding `AJ` (run 4 F62, F63; run 5 F50 to F52; run 6 F32, F33; run 8 A01, A14).
- **`I35-AC2`**: Given a token like a good one but signed with a second private key, When it is verified with the first public key, Then `InvalidToken` is raised with the reason `bad_signature`. Planted fault: the signature is not checked. Prior proof: finding `BD` (run 4 F63; run 6 F32; run 7 D31).
- **`I35-AC3`**: Given a good token whose `exp` is one second in the past, When it is verified, Then `InvalidToken` is raised with the reason `expired`. Planted fault: the expiry check is turned off. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I35-AC4`**: Given a token like a good one with the `exp` claim removed, When it is verified, Then `InvalidToken` is raised with the reason `missing_claim`. Planted fault: `exp` is not required. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I35-AC5`**: Given a token like a good one whose `token_type` is `refresh`, When it is verified, Then `InvalidToken` is raised with the reason `wrong_type`. Planted fault: the token type is not checked. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I35-AC6`**: Given a good token, When it is verified with a different expected issuer, Then `InvalidToken` is raised with the reason `wrong_issuer`. Planted fault: the issuer is not checked. Prior proof: none.
- **`I35-AC7`**: Given a good token, When it is verified with a different expected audience, Then `InvalidToken` is raised with the reason `wrong_audience`. Planted fault: the audience is not checked. Prior proof: none.
- **`I35-AC8`**: Given the claims of a good token signed with the same private key using RS384, When it is verified, Then `InvalidToken` is raised with the reason `wrong_algorithm`. Planted fault: every RSA algorithm is allowed. Prior proof: Not Required item `F` (run 6 F39; run 8 A02, A05).
- **`I35-AC9`**: Given a token like a good one whose `ver` is `2`, When it is verified, Then `InvalidToken` is raised with the reason `unsupported_version`. Planted fault: the version is not checked. Prior proof: finding `AP` (run 4 F73).
- **`I35-AC10`**: Given a token like a good one whose `sub` is the text `3`, When it is verified, Then `InvalidToken` is raised with the reason `bad_subject`. Planted fault: any text is accepted as a subject. Prior proof: finding `AH` (run 4 F67).
- **`I35-AC11`**: Given a token like a good one whose `role` is `admin`, When it is verified, Then `InvalidToken` is raised with the reason `unknown_role`. Planted fault: any role is accepted. Prior proof: finding `AJ` (run 4 F62, F63; run 5 F50 to F52; run 6 F32, F33; run 8 A01, A14).
- **`I35-AC12`**: Given the text `not-a-token`, When it is verified, Then `InvalidToken` is raised with the reason `malformed`, and no other kind of error. Planted fault: the error of the library underneath is let through. Prior proof: none.
- **`I35-AC13`**: Given the claims of a verified `editor` token and of a verified `reader` token, When `has_role` is called on each with `editor`, Then the first answer is true and the second is false. Planted fault: the check answers true for any role. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I35-AC14`**: Given a subject and a role, When `access_claims` is called twice, Then each result has exactly the nine claims of decision `300.5`, `exp` minus `iat` is `300`, `ver` is `1`, and the two `jti` values differ. Planted fault: `jti` is left out. Prior proof: finding `AJ` (run 4 F62, F63; run 5 F50 to F52; run 6 F32, F33; run 8 A01, A14).
- **`I35-AC15`**: Given an environment where `import django` fails, When `service_auth`, `service_auth.contract`, `service_auth.verify`, `service_auth.roles`, and `service_auth.errors` are imported, Then each import succeeds, and importing `service_auth.drf` raises an import error. Planted fault: the package's `__init__` imports the adapter. Prior proof: finding `AN` (run 4 F70, F71; run 5 F58; run 6 F40; run 7 D33; run 8 A18 in part, A19, N07).
- **`I35-AC16`**: Given a view protected by the adapter's authentication and `HasRole("editor")`, in a Django configured without `django.contrib.auth`, When it is called with no `Authorization` header, Then the status is `401` and the response carries `WWW-Authenticate: Bearer`. Planted fault: the authentication class names no challenge, so the answer is `403`. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I35-AC17`**: Given the same view, When it is called with a good `reader` token, Then the status is `403`. Planted fault: the permission only checks that a caller is present. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I35-AC18`**: Given the same view, When it is called with a good `editor` token, Then the status is `200` and the view saw a caller whose `id` is the token's subject. Planted fault: the adapter looks the caller up in Django's user table. Prior proof: finding `AH` (run 4 F67).
- **`I35-AC19`**: Given the same view, When it is called with an expired token, Then the status is `401`. Planted fault: `InvalidToken` is not translated, so the answer is `500`. Prior proof: finding `AM` (run 4 F66; run 6 F36, F37; run 8 A15).
- **`I35-AC22`**: Given the same view, in a Django whose `PUBLIC_KEY` setting is a function that returns the first public key until the test switches it to a second one, When the view is called with a good `editor` token signed with the first private key, the function is switched, and the view is called with that same token and then with a good `editor` token signed with the second private key, Then the three answers are `200`, `401`, and `200`. Planted fault: the adapter calls the function once and keeps the key. Prior proof: none.
- **`I35-AC20`**: Given the package installed from its wheel, When `service_auth.__version__` and the installed distribution's version are read, Then both are `1.0.1`. Planted fault: the package holds a version written by hand that differs from `pyproject.toml`. Prior proof: finding `AO` (run 4 F72; run 5 F56; run 8 A20 in part, A21 in part, N09).
- **`I35-AC21`**: Given a fresh clone with only Docker installed, When the commands in the README section on the shared library are run, Then each exits `0`, the core group reports its tests passed in an environment whose package list holds no Django, and the adapter group reports its tests passed. Planted fault: the README names a target the `Dockerfile` does not define. Prior proof: finding `AN` (run 4 F70, F71; run 5 F58; run 6 F40; run 7 D33; run 8 A18 in part, A19, N07).

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 51 |
| `runtime_seconds_max` | 330 |

- **`A`**: `Where The Numbers Come From` -- 22 criteria, with half again as headroom, rounded up, gave 33 tests; 3 follow-up tests from review and 9 from [issue #188][i188] bring the count to 34, so the limit is `ceil(34 * 1.5)`, 51 tests. The run time is an estimate, not a measurement: 10 seconds a test, for tests that run in two images of their own, is 330 seconds, rounded up to the next 30. Only module 100 has been timed, at about 1.8 seconds a test. Both numbers are tuned in a new version of this spec after this module is built. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `A Symmetric Token Passed Off As Asymmetric` -- the classic attack signs a token with the public key as a shared secret. The audit found the library underneath refuses it ([Disproven][disproven], item `F`), so no honest fault of ours can open that door and no criterion holds it. The follow-up tests of decision `300.17` hold the reason code: a token of that kind is refused as `wrong_algorithm`, and a fault that allowed `HS256` would change it.
- **`B`**: `Installing Into A Service` -- that a service's pin and the wheel's version must match, and that a mismatch fails the image build, is decided here and proved in modules `310` and `330`, where an image is built.
- **`C`**: `A Version Bump On Every Change` -- decision `300.12` is a rule for people. Nothing here fails a change that forgot to raise the version.
- **`D`**: `Older Hosts` -- the floors in decision `300.13` are the versions the tests ran on. That the package works on Django 5.2 is declared, not run.
- **`E`**: `The Second Token Version` -- the version set exists so a breaking change can be staged. No second version exists, so the staging itself is not run.
- **`F`**: `Clock Skew` -- the two services run on one host. No grace period is allowed and none is tested across machines.
- **`G`**: `Key Strength` -- the tests use a 2048-bit RSA key. What key the auth service generates is module `310`'s.

## Alternatives Considered

- **`A`**: `A Minting Function In The Package` -- rejected: only the auth service signs, and `CHALLENGE.md` line 98 keeps out what one service uses alone. The claims builder stays in, because it is the contract both sides read.
- **`B`**: `Copy The Verifier Into Both Services` -- what the challenge forbids, and how the two copies drift.
- **`C`**: `A Shared HMAC Secret` -- rejected in spec 000: every service that can verify could also mint ([finding `BD`][f-bd]).
- **`D`**: `Django's User Model In The Adapter` -- rejected: the main app has no user table, and a token's subject is not a row it can look up ([finding `AH`][f-ah]).
- **`E`**: `One Exception Per Reason` -- rejected: eleven classes to keep stable; one class with a reason code says the same with one name.
- **`F`**: `Exact Pins Inside The Library` -- rejected: a library that pins exactly forces its versions on every host; the services pin, the library bounds.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the public interface, sixteen decisions, an Option B table, twenty-one criteria checked through function calls, with planted faults and prior proofs. |
| Dec 13 2026 | v2 | The lead approved semantic versioning for what ships (D29, decision `300.12`). The adapter takes the public key as text or as a function that returns it, called for each token checked (decision `300.10`, new rule `F` under Rules, new criterion `I35-AC22`); module `330` needs it to pick up a rotated key without a restart. The Option B section stands as the spec method page now requires it (item `f1`, D25). Both unresolved questions are closed and the section is removed. Status is Active. Twenty-two criteria. |
| Dec 13 2026 | v3 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 33 tests, and at most 330 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 17 2026 | v4 | The adapter's `HasRole` now calls `has_role`, so the role check the main app runs is the one the core exports and its tests prove; the same roles pass and fail. That is a change to the package, so per decision `300.12` it ships as the patch release `1.0.1`: `I35-AC20` now expects `1.0.1`, and the Files list says `1.0.1`. The sealed test of `I35-AC20` moved with it, recorded as a seal break in the evidence file (item `AD`). Helper - MacBook Pro made the call, the lead having deferred to that judgment. |
| Dec 18 2026 | v5 | Added decision `300.17`: nine follow-up tests of [issue #188][i188] that fail when any of four faults is planted (any auth scheme, extra header parts, a role matched inside a longer word, `HS256` allowed). Not Proven item `A` says what holds the symmetric-token door now, and the Budget is 51 tests. No criterion, and no code or version of the library, changed. |

[s000-3]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#3-migration-approach
[s000-7]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#7-service-boundary
[s000-8]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#8-shared-library
[s100-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
[disproven]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#disproven
[f-ag]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
[f-ah]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
[f-aj]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
[f-am]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
[f-an]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-an
[f-ao]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
[f-ap]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ap
[f-ar]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ar
[f-bd]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
[d8]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d8-no-token-is-401-the-wrong-role-is-403
[d29]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d29-semantic-versioning-for-what-ships
[d10]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d10-the-versions-are-the-ones-delta-proved
[i188]: https://github.com/flavioespinoza/ca-wp-to-django/issues/188
