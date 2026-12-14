# Evidence: Module 400 SCSS Source Tree

**File:** `docs/evidence/EVIDENCE__ca-wp-to-django--module-400--2026-12-14.md`

v1 | Mon Dec 14 2026 - 03:49 AM (MST)

Issue `#31`, branch `issue-31-module-400-build`. Spec: `docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md` (v5). Red commit (seal baseline) `363f35b`; green commit `1846ead`.

## Commands

- **`A`**: `Where It Ran` -- a `git worktree` at `~/Portfolio/ca-wp-to-django-worktrees/issue-31-module-400-build`, from `main` at `f1f0c7c`. Every compose command and backend test run passed `COMPOSE_PROJECT_NAME=ca-wp-to-django` and `COMPOSE_ENV_FILES=/Users/flavio/Portfolio/ca-wp-to-django/.env` by path without reading `.env`.
- **`B`**: `Timeline Step A` -- N/A: module `400` adds no Django migration and touches no database schema.
- **`C`**: `Red And Green` --
  - Red baseline (`363f35b`, `frontend/` held only `frontend/tests/acceptance/`): `node --test frontend/tests/acceptance/test-i31-module-400-host.test.mjs frontend/tests/acceptance/test-i31-module-400-scss.test.mjs` -> `tests 13`, `pass 0`, `fail 13`, `duration_ms 159.358208`; every test failed on `AssertionError`.
  - Green (`1846ead`), host suite (`I31-AC1`, `I31-AC13`): `node --test frontend/tests/acceptance/test-i31-module-400-host.test.mjs` -> `tests 2`, `pass 2`, `fail 0`, `duration_ms 57270.916583` (cold image build; `8645.231709` cached).
  - Green (`1846ead`), containerized suite (`I31-AC2` to `I31-AC12`): `FRONTEND_TARGET=test docker compose --profile frontend run --rm --build frontend` -> `tests 11`, `pass 11`, `fail 0`, `duration_ms 2496.999835`.
  - Budget gate: `python3 scripts/trust-gates/test-budget.py --spec docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md --count 13 --run "..."` -> `budget ok: 13/20 tests, 12.04s/120.00s`.
- **`D`**: `Each Fault` -- each criterion's planted fault was applied, compiled into `frontend/dist/main.css` where read by the test, caught by `--test-name-pattern="^I31-AC<N>:"` with exit `1`, and reverted cleanly with `git checkout --`. After `I31-AC13`'s fault created a non-profiled `ca-wp-to-django-frontend-1` container, `docker rm -f ca-wp-to-django-frontend-1` removed that temporary fault container before re-running green.
- **`E`**: `Seal` -- `git diff 363f35b..HEAD -- frontend/tests/acceptance` prints nothing; no test file changed after the red commit.
- **`F`**: `Earlier Modules` -- `backend/.venv/bin/ruff check .` (`All checks passed!`), `backend/.venv/bin/ruff format --check .` (`20 files already formatted`), and `backend/.venv/bin/pytest tests/acceptance -q` (`49 passed in 53.96s`, covering modules `100`, `200`, and `210`). Module `220`'s migration is unapplied on the shared database (`issue-36-module-220-build` is not merged to `main`).
- **`G`**: `Docstrings And Reference` -- `python3 scripts/trust-gates/check-docstrings.py --root .` -> `docstrings ok: 45 files checked` (all Python + 22 `.scss` files); `git diff origin/main -- reference/theme.css` prints nothing.

## Version Pins And Official Sources

- **`A`**: `Node Image` -- `node:24.21.0-slim`, verified on Docker Hub (`https://hub.docker.com/v2/repositories/library/node/tags/24.21.0-slim`, digest `sha256:d6aa754f16b3197301076f047b5def2f02ea1dbbc2ca920407d46d7ec7f87b20`, updated `2026-10-06T05:40:35.176705Z`).
- **`B`**: `Dart Sass` -- `sass` `1.109.0`, verified from npm registry (`npm view sass version`), exact pin in `frontend/package.json` and `frontend/package-lock.json`.
- **`C`**: `PostCSS` -- `postcss` `8.5.35`, verified from npm registry (`npm view postcss version`), exact pin in `frontend/package.json` and `frontend/package-lock.json`.

## Decision 400.11 Readings

Three normalizations are applied in `I31-AC2` and `I31-AC3` (`resolveValue` and `collectDecls`) as settled readings of decision `400.11` (equivalence of computed declaration maps at every width):

- **`A`**: `flex-direction: row` Initial Value -- `reference/theme.css` omits `flex-direction` on desktop `.site-header .container` (relying on the CSS initial value `row`, confirmed in prior probe `C2`) and sets `flex-direction: column` inside `@media (max-width: 640px)`. Flipping to mobile-first (`@media (width > 640px)`) sets `flex-direction: column` at base and resets `flex-direction: row` above `640px`. Only `flex-direction: row` is normalized as equivalent to omitted `flex-direction`.
- **`B`**: `Comma And Parenthesis Spacing` -- Dart Sass formats `rgba(0,0,0,0.04)` as `rgba(0, 0, 0, 0.04)`. Whitespace inside parentheses and around commas is normalized after `var()` resolution and lowercasing.
- **`C`**: `Hex Shorthand` -- 3-digit hex values (`#rgb`) are expanded to 6-digit form (`#rrggbb`) after `var()` resolution and lowercasing.

## Table

| Criterion | Failed before | Passes now | Caught its fault | Test | Source | Planted fault, as applied | Fault run output (one line) |
|-----------|---------------|------------|------------------|------|--------|---------------------------|-----------------------------|
| [`I31-AC1`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L207) | yes | yes | yes | [`I31-AC1`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-host.test.mjs#L45) | new: no prior proof named | README compile command changed from `npm run build:css` to undefined `npm run build:missing` | `README compile command exited 1: Image ca-wp-to-django-frontend Building` |
| [`I31-AC2`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L208) | yes | yes | yes | [`I31-AC2`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L271) | new: C1 drove a headless browser and is not re-runnable (Not Required item `K`, run 2 `E6`, run 3 `C1`) | `$spaces` key `22` changed from `22px` to `24px` in `abstracts/_tokens.scss` and recompiled | `Class Map row (.site-nav -> .site-nav) mismatch at 1280px` |
| [`I31-AC3`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L209) | yes | yes | yes | [`I31-AC3`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L279) | ported: run 2 `E5`, run 3 `C2` ([finding `AX`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ax)) | `from()` mixin in `abstracts/_mixins.scss` changed from `(width > #{$bp})` to `(min-width: #{$bp})` and recompiled | `Class Map row (.container + .site-header .container -> .container + .site-header__inner) mismatch at 640px` |
| [`I31-AC4`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L210) | yes | yes | yes | [`I31-AC4`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L289) | ported: run 2 `E5`, run 3 `C2` ([finding `AX`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ax)) | `components/_hero.scss` replaced `@include from(wide)` with `@media (min-width: 768px)` and recompiled | `Unexpected @media condition: (min-width: 768px)` |
| [`I31-AC5`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L211) | yes | yes | yes | [`I31-AC5`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L303) | ported: run 2 `E2`, `E3`, run 3 `C4` ([finding `AY`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ay)) | `components/_card.scss` set `.card__excerpt { color: #374151; }` directly | `scss/components/_card.scss holds hard-coded hex color: #374151` |
| [`I31-AC6`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L212) | yes | yes | yes | [`I31-AC6`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L328) | ported: run 2 `E1`, run 3 `C3` ([finding `AY`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ay)) | `base/_root.scss` defined unused `--color-accent: #f59e0b;` in `:root` and recompiled | `Disallowed custom property --color-accent is present` |
| [`I31-AC7`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L213) | yes | yes | yes | [`I31-AC7`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L359) | ported: run 2 `E7`, run 3 `C6` ([finding `AZ`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-az); `C7` browser half not re-runnable) | `.card__title` changed to `.card h3` in `components/_card.scss` and recompiled | `Selector does not match single BEM class with optional state: '.card h3'` |
| [`I31-AC8`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L214) | yes | yes | yes | [`I31-AC8`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L378) | new: `C7` drove a headless browser and is not re-runnable ([finding `AZ`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-az), run 3 `C7`, `N3`) | `.page-numbers { color: color(text); }` added to `components/_pagination.scss` and recompiled | `Replaced old class .page-numbers appears in compiled stylesheet` |
| [`I31-AC9`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L215) | yes | yes | yes | [`I31-AC9`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L409) | new: `C7` drove a headless browser and is not re-runnable ([finding `AZ`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-az), run 2 `E7`, run 3 `C7`) | `.badge { color: color(primary); }` added to `components/_card.scss` | `/repo/frontend/scss/components/_card.scss emitted foreign class '.badge' (expected block 'card')` |
| [`I31-AC10`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L216) | yes | yes | yes | [`I31-AC10`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L446) | new: no prior proof named | `:root { --fault: 1; }` added inside `abstracts/_tokens.scss` | `abstracts/_index.scss emitted CSS output: :root {` |
| [`I31-AC11`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L217) | yes | yes | yes | [`I31-AC11`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L461) | new: no prior proof named | `@forward "mixins";` removed from `abstracts/_index.scss` | `Temp copy compile failed: Error: Undefined mixin.` |
| [`I31-AC12`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L218) | yes | yes | yes | [`I31-AC12`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-scss.test.mjs#L508) | new: no prior proof named | `@use "base/root";` replaced with `@import "base/root";` in `main.scss` | `scss/main.scss uses forbidden @import` |
| [`I31-AC13`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#L219) | yes | yes | yes | [`I31-AC13`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/frontend/tests/acceptance/test-i31-module-400-host.test.mjs#L64) | new: no prior proof named | `profiles: ["frontend"]` removed from `frontend` service in `docker-compose.yml` | `Expected no frontend container after docker compose up -d, found services: db, frontend, phpmyadmin, web, web-db, wordpress` |

## Self-Probes

- **`A`**: `Pinned Versions` -- `frontend/package.json` pins `postcss` at `8.5.35` and `sass` at `1.109.0` with no range operator (`^`, `~`, `*`); `frontend/Dockerfile` pins `node:24.21.0-slim`.
- **`B`**: `Unknown Token Errors` -- compiled temporary probes inside the container against `abstracts/_index.scss`: `color(does-not-exist)` exited `65` (`Error: "Unknown color token: does-not-exist"`), `space(999)` exited `65` (`Error: "Unknown space token: 999"`), and `from(unknown)` exited `65` (`Error: "Unknown breakpoint token: unknown"`).
- **`C`**: `Clean Compile Stderr` -- `I31-AC12` confirmed zero warnings/output to standard error.
- **`D`**: `Doc Comments On SCSS` -- `check-docstrings.py` verified all 22 `.scss` files start with a `//` doc comment containing a `See:` URL to an existing anchor in this repository.

## Option B

Not taken. Option A worked cleanly on all choices:

- **Breakpoint media query (`400.8`)**: Dart Sass `1.109.0` and PostCSS `8.5.35` both support `@media (width > 640px)`.
- **CSS parser (`400.12`)**: PostCSS `8.5.35` parsed `reference/theme.css`, `frontend/dist/main.css`, and all compiled partials cleanly.

## Not Proven

- Spec Not Proven `A` through `F` remain outside automated assertions here (rendered browser comparison, DOM class assignment in templates/React, specificity differences between descendant and single-class selectors, contrast, human readability, and future spacing scale tidying).
