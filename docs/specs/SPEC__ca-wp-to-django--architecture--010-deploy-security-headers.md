# SPEC: Architecture -- 010 Deploy Security Headers

**File:** `docs/specs/SPEC__ca-wp-to-django--architecture--010-deploy-security-headers.md`

v7 | Thu Dec 17 2026 - 02:36 PM (MST)

**Status:** Active
**Type:** Architecture Spec
**Created:** Dec 15 2026
**Governs:** `backend/config/settings.py`, `authservice/config/settings.py`, `docker-compose.yml`, `README.md`
**See-Also:** `SPEC__ca-wp-to-django--module--100-main-app-skeleton.md`, `SPEC__ca-wp-to-django--module--310-auth-service.md`

---

## Summary

Expose opt-in HTTPS redirect, HSTS, proxy SSL header, and (for the main app only) secure CSRF cookie settings via environment variables (`DJANGO_*` on `backend`, `AUTH_*` on `authservice`), defaulting to off so local `docker compose` runs on plain `http://localhost` with debug off continue working identically (apart from the new `X-Frame-Options: DENY` header on normal `authservice` responses). Exempt `/healthz/` from HTTPS redirects, validate all security envars at startup, resolve `authservice` `check --deploy` warnings (`W002` and `W003`), and leave `.env.example` untouched.

## Motivation

Running `manage.py check --deploy` with debug off currently emits `security.W004`, `security.W008`, and `security.W016` on `backend`, plus `security.W002` and `security.W003` on `authservice`. Production deployments behind TLS need opt-in controls to turn these settings on, while local `docker compose` reviewers on `http://localhost` must not be redirected to a non-existent HTTPS port or pinned to a 1-year HSTS policy.

## Goals

- **`A`**: Expose opt-in `DJANGO_SECURE_*` + `DJANGO_CSRF_COOKIE_SECURE` envars in `backend/config/settings.py` and `AUTH_SECURE_*` envars in `authservice/config/settings.py`, all defaulting to off when omitted.
- **`B`**: Exempt `/healthz/` from HTTPS redirects via `SECURE_REDIRECT_EXEMPT` so container health checks over plain HTTP keep returning `200`.
- **`C`**: Fail fast on startup with `ImproperlyConfigured` naming the variable whenever a security envar holds an invalid value.
- **`D`**: Resolve `security.W002` and `security.W003` on `authservice` cleanly so `manage.py check --deploy` can pass with zero warnings when production envars are set.
- **`E`**: Document all new envars in `README.md` and `docker-compose.yml` without modifying `.env.example`.

## Non-Goals

- **`A`**: Modifying `.env.example` (preserved as shipped with the challenge).
- **`B`**: Adding `django.contrib.sessions` or `$DJANGO_SESSION_COOKIE_SECURE` (neither service uses Django sessions).
- **`C`**: Terminating TLS inside Gunicorn or Django (`SPEC__ca-wp-to-django--module--100-main-app-skeleton.md`).

## Decisions

| Decision | Value |
|----------|-------|
| **010.1 -- Default to Off When Omitted** | All security envars default to `False` / `0` / `None` when omitted, including `$DJANGO_CSRF_COOKIE_SECURE` when `$DJANGO_DEBUG=0`, so local `http://localhost` runs behave identically to commit `6b19ecf` (apart from the new `X-Frame-Options: DENY` header on normal `authservice` responses) ([skeleton spec](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions)). |
| **010.2 -- Service Prefix and Cookie Split** | `backend` uses `DJANGO_*` and includes `DJANGO_CSRF_COOKIE_SECURE` (no session cookie setting). `authservice` uses `AUTH_*` (`AUTH_SECURE_SSL_REDIRECT`, `AUTH_SECURE_HSTS_SECONDS`, `AUTH_SECURE_HSTS_INCLUDE_SUBDOMAINS`, `AUTH_SECURE_HSTS_PRELOAD`, `AUTH_SECURE_PROXY_SSL_HEADER`) and configures no cookie settings because it sets no cookies, has no sessions or CSRF middleware, and accepts JSON + bearer tokens only ([auth spec](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions)). |
| **010.3 -- Health Check Redirect Exemption** | Both services set `SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]` so internal container health probes over plain HTTP still return `200` when `SECURE_SSL_REDIRECT` is enabled ([skeleton spec](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions)). |
| **010.4 -- Auth Service `W002` and `W003`** | Add `"django.middleware.clickjacking.XFrameOptionsMiddleware"` to `authservice/config/settings.py` `MIDDLEWARE` to clear `security.W002` (stateless header, breaks no JSON/bearer callers). Silence `security.W003` via `SILENCED_SYSTEM_CHECKS = ["security.W003"]` with an inline comment explaining that `authservice` sets no cookies, has no sessions or HTML forms, and uses bearer tokens only ([auth spec](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions)). |
| **010.5 -- Strict Startup Validation** | Boolean envars accept only unset, `""`, `"0"`, or `"1"`. `*_SECURE_HSTS_SECONDS` accepts only unset, `""`, or a non-negative integer in the digits `0` to `9`. `*_SECURE_PROXY_SSL_HEADER` accepts only unset, `""`, or `HEADER,value` where `HEADER` matches `^HTTP_[A-Z0-9_]+$` (ASCII uppercase letters, digits, and underscores only after `HTTP_`, rejecting WSGI-impossible names like `HTTP_X-FORWARDED-PROTO`) and `value` is non-empty. Any other value raises `ImproperlyConfigured` naming the variable ([audit finding BB](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb)). |
| **010.6 -- HSTS Subdomains and Preload Rollout** | Setting `*_SECURE_HSTS_SECONDS=31536000` without `*_SECURE_HSTS_INCLUDE_SUBDOMAINS=1` and `*_SECURE_HSTS_PRELOAD=1` clears `W004` while intentionally leaving `security.W005` and `security.W021`. Because HSTS preload is difficult to undo on a real domain (browser preload removal takes months and breaks any non-HTTPS subdomain), production operators SHOULD ramp `SECURE_HSTS_SECONDS` up gradually (e.g., `300` -> `31536000`), enable `INCLUDE_SUBDOMAINS=1` only after every subdomain serves HTTPS, and enable `PRELOAD=1` only as a final deliberate commitment. |
| **010.7 -- Preserve `.env.example`** | Document all security envars in `README.md` and `docker-compose.yml` only; `.env.example` MUST NOT be modified. |
| **010.8 -- An Empty Secret Key Reaches The Service And Stops It** | `docker-compose.yml` gives each service its secret key as `${DJANGO_SECRET_KEY-...}` and `${AUTH_SECRET_KEY-...}`, which uses the local placeholder only when the variable is not set at all. A variable that is set but empty (an operator who left the production block's key empty) reaches the service empty, and the service refuses to start and names the variable (`... must be set`). Reason: a forgotten key must never run on the public placeholder. Proven by two tests in `backend/tests/acceptance/test_i126_architecture_010.py` that no criterion names: the compose output for each case, and the refusal to start (issue #126, added Dec 16 2026 in `2710045`). |

## Design

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in RFC 2119.

### Settings Contract

1. `backend/config/settings.py` MUST read `DJANGO_SECURE_SSL_REDIRECT`, `DJANGO_SECURE_HSTS_SECONDS`, `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS`, `DJANGO_SECURE_HSTS_PRELOAD`, `DJANGO_SECURE_PROXY_SSL_HEADER`, and `DJANGO_CSRF_COOKIE_SECURE`, defaulting each to `False` / `0` / `None` when omitted, and MUST set `SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]`. It MUST NOT read or configure `DJANGO_SESSION_COOKIE_SECURE`.
2. `authservice/config/settings.py` MUST read `AUTH_SECURE_SSL_REDIRECT`, `AUTH_SECURE_HSTS_SECONDS`, `AUTH_SECURE_HSTS_INCLUDE_SUBDOMAINS`, `AUTH_SECURE_HSTS_PRELOAD`, and `AUTH_SECURE_PROXY_SSL_HEADER`, defaulting each to `False` / `0` / `None` when omitted, MUST set `SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]`, MUST include `"django.middleware.clickjacking.XFrameOptionsMiddleware"` in `MIDDLEWARE`, MUST set `SILENCED_SYSTEM_CHECKS = ["security.W003"]`, and MUST NOT configure cookie security settings.
3. Invalid values for any security envar MUST raise `ImproperlyConfigured` with an error message naming the variable.
4. `.env.example` MUST NOT be modified; `README.md` and `docker-compose.yml` MUST document the new envars.

### Option B

| Choice | First Choice | Fallback | What Sends Build to Fallback |
|--------|--------------|----------|------------------------------|
| Per-setting opt-in envars | Individual `DJANGO_SECURE_*` / `AUTH_SECURE_*` envars defaulting to off | Single `DJANGO_PRODUCTION=1` umbrella flag | Operators prefer one toggle; rejected because staging/VPN HTTP deployments and gradual HSTS/preload rollout need independent control |
| Health check redirect exemption | `SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]` | Separate health check port or proxy rewrite | Container orchestrator probes a path other than `/healthz/` |

## Acceptance Criteria

- **`I126-AC1`**: Given `$DJANGO_DEBUG=0`, `$AUTH_DEBUG=0`, and all security envars omitted, When `GET /api/brands/` and `GET /healthz/` are requested over plain HTTP, Then both return `200` with no `301` HTTPS redirect and no `Strict-Transport-Security` header. Planted fault: `SECURE_SSL_REDIRECT` or `SECURE_HSTS_SECONDS` defaults to enabled when debug is off. Prior proof: none

- **`I126-AC2`**: Given `$DJANGO_DEBUG=0`, `$DJANGO_SECURE_SSL_REDIRECT=1`, `$DJANGO_SECURE_HSTS_SECONDS=31536000`, `$DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=1`, `$DJANGO_SECURE_HSTS_PRELOAD=1`, and `$DJANGO_CSRF_COOKIE_SECURE=1`, When `manage.py check --deploy` runs on `backend`, Then it exits `0` with zero `security.W*` warnings (and with subdomains/preload omitted, `W004`, `W008`, and `W016` are cleared while `W005` and `W021` remain). Planted fault: `backend` ignores one of the security envars and still emits `W004`, `W008`, or `W016`. Prior proof: none

- **`I126-AC3`**: Given `$AUTH_DEBUG=0`, `$AUTH_SECURE_SSL_REDIRECT=1`, `$AUTH_SECURE_HSTS_SECONDS=31536000`, `$AUTH_SECURE_HSTS_INCLUDE_SUBDOMAINS=1`, and `$AUTH_SECURE_HSTS_PRELOAD=1`, When `manage.py check --deploy` runs on `authservice`, Then it exits `0` with zero warnings (`W002` resolved by `XFrameOptionsMiddleware`, `W003` silenced). Planted fault: `W002` or `W003` remains active on `authservice` or `authservice` reads `DJANGO_*` instead of `AUTH_*`. Prior proof: none

- **`I126-AC4`**: Given `DJANGO_SECURE_SSL_REDIRECT=1` and `AUTH_SECURE_SSL_REDIRECT=1`, When `GET /healthz/` is requested over plain HTTP on both services and `GET /api/brands/` is requested over plain HTTP on `backend`, Then `/healthz/` answers `200` on both services while `/api/brands/` answers `301` to `https://`. Planted fault: `SECURE_REDIRECT_EXEMPT` is missing, causing `/healthz/` to return `301`. Prior proof: none

- **`I126-AC5`**: Given an invalid security envar such as `DJANGO_SECURE_HSTS_SECONDS=abc`, `DJANGO_SECURE_SSL_REDIRECT=yes`, `DJANGO_SECURE_PROXY_SSL_HEADER=bad`, `DJANGO_SECURE_PROXY_SSL_HEADER=HTTP_X-FORWARDED-PROTO,https`, or `AUTH_SECURE_HSTS_SECONDS=-1`, When Django loads settings, Then startup fails with `ImproperlyConfigured` naming the offending variable. Planted fault: invalid security envars are silently coerced to `False` / `0` instead of raising `ImproperlyConfigured`. Prior proof: none

- **`I126-AC6`**: Given `DJANGO_SECURE_SSL_REDIRECT=1` and `DJANGO_SECURE_PROXY_SSL_HEADER=HTTP_X_FORWARDED_PROTO,https`, When `GET /api/brands/` is requested with the header `X-Forwarded-Proto: https`, Then the response is `200` with no redirect. Planted fault: `SECURE_PROXY_SSL_HEADER` is not parsed into a `(header, value)` tuple, causing a `301` redirect loop. Prior proof: none

- **`I126-AC7`**: Given the repository after the change, When `.env.example`, `README.md`, and `docker-compose.yml` are inspected, Then `.env.example` has zero changes while `README.md` and `docker-compose.yml` document the `DJANGO_SECURE_*`, `DJANGO_CSRF_COOKIE_SECURE`, and `AUTH_SECURE_*` variables (including a production `.env` example with 50+ character keys and `manage.py check --deploy` command in `README.md`) and omit `DJANGO_SESSION_COOKIE_SECURE`. Planted fault: `.env.example` is modified, `DJANGO_SESSION_COOKIE_SECURE` is documented, or the production example is missing. Prior proof: none

## Budget

| Metric | Value | Source |
|--------|-------|--------|
| `test_count_max` | 16 | 7 criteria, and 16 tests: a review asked for three more, on swapped flags, Unicode digits and hyphens, and what Compose passes on; two more on Dec 16 2026 for an empty secret key (`010.8`). |
| `runtime_seconds_max` | 90 | An estimate for 14 tests from `11 passed in 55.04s` on PostgreSQL through Docker, where each test starts containers of its own. The 14 passed in `484.60s` on a Mac busy with other work, so the time still has to be measured on a quiet one. |

## Not Proven

- End-to-end TLS termination behind an external reverse proxy (`nginx` / load balancer) in a live Docker Compose stack: not run in the sandbox VM.
- Existing Docker Compose acceptance suites against PostgreSQL containers: not run in the sandbox VM.

## Drawbacks

- Running `manage.py check --deploy` with `*_SECURE_HSTS_SECONDS=31536000` while intentionally keeping `INCLUDE_SUBDOMAINS=0` and `PRELOAD=0` still reports `security.W005` and `security.W021`; operators who want zero warnings without preloading must either accept those two warnings or silence them explicitly in their deployment.
- **The proxy header is trusted as it comes:** `*_SECURE_PROXY_SSL_HEADER` MUST be set only behind a proxy that always sets or removes that header. Without one, a visitor can send it and the app takes a plain request for HTTPS.
- **Redirect loop without the proxy header:** turning on `*_SECURE_SSL_REDIRECT=1` behind a proxy that terminates HTTPS without setting `*_SECURE_PROXY_SSL_HEADER` sends every page into an infinite `301` redirect loop while `/healthz/` still answers `200` (because `/healthz/` is exempt); `manage.py check --deploy` does not catch this.
- **Only `/healthz/` is exempt:** the address without the last slash is redirected like any other.
- **One header is new even when nothing is set:** the auth service now sends `X-Frame-Options: DENY` on normal responses (responses cut short before `XFrameOptionsMiddleware`, such as a `400` for a disallowed host or a `301` HTTPS redirect, do not carry it).
- **`DJANGO_CSRF_COOKIE_SECURE` protects nothing today:** the main app currently sets no CSRF cookie (it has no HTML forms or sessions), but keeping the setting clears `security.W016` cleanly without silencing `CsrfViewMiddleware` and protects any future form or admin view automatically.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 15 2026 | v1 | Initial draft for deploy security headers. |
| Dec 15 2026 | v2 | Defaulted all envars to off, dropped `DJANGO_SESSION_COOKIE_SECURE`, added `XFrameOptionsMiddleware` and `SILENCED_SYSTEM_CHECKS` for `authservice`, preserved `.env.example`. |
| Dec 15 2026 | v3 | Converted to repo Markdown spec format for Issue #126 (`I126-AC1`--`I126-AC7`), added `AUTH_*` prefix contract, `SECURE_REDIRECT_EXEMPT` for `/healthz/`, strict startup validation, and HSTS subdomains/preload guidance (`W005`/`W021`). |
| Dec 15 2026 | v4 | After the blind tests: the budget is the measured time, `I126-AC6` names the header as a client sends it, a number must be plain digits `0` to `9`, and three drawbacks are written down. |
| Dec 15 2026 | v5 | Documented the redirect-loop hazard when `*_SECURE_SSL_REDIRECT=1` is set behind a TLS proxy without `*_SECURE_PROXY_SSL_HEADER`, added a production `.env` example and `check --deploy` command to README, tightened proxy header name validation to `HTTP_[A-Z0-9_]+`, and corrected three inaccurate statements in Spec 010 and README. |
| Dec 15 2026 | v6 | Three more blind tests after the review; the budget is 14 tests, and its time is an estimate. |
| Dec 17 2026 | v7 | Brought in line with the build: decision `010.8` records that an empty secret key reaches the service and stops it, which two tests of Dec 16 2026 (`2710045`, pull request #130) already proved and no spec row said; the budget is 16 tests. No criterion was added and no test changed. |
