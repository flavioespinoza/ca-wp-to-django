# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Pre-release work uses `0.x`, one version per merged module or fix, and `1.0.0` is the version sent for review. The [decision log](docs/logs/LOG__ca-wp-to-django--decisions.md) records why each decision was made; this changelog records what changed and where removed files can still be found.

## [Unreleased]

### Added

- App-layer SCSS partials under `frontend/scss/app/` and Django management command `compile_scss` using `sass-embedded` (issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111), [PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113)).
- Focus restoration after "Clear filters" and "Retry", plus screen-reader error announcement on failed brand list loads (issue [#117](https://github.com/flavioespinoza/ca-wp-to-django/issues/117), [PR #132](https://github.com/flavioespinoza/ca-wp-to-django/pull/132)).

### Changed

- Theme-layer SCSS partials rebuilt on the WordPress theme's own class names (issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111), [PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113)).

### Removed

- `frontend/Dockerfile` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`d5ff84c`](https://github.com/flavioespinoza/ca-wp-to-django/commit/d5ff84c) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/Dockerfile`.
- `frontend/Dockerfile.dockerignore` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`d5ff84c`](https://github.com/flavioespinoza/ca-wp-to-django/commit/d5ff84c) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/Dockerfile.dockerignore`.
- `frontend/scss/base/_elements.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/base/_elements.scss`.
- `frontend/scss/components/_brand-list.scss` -- created in [`e217a39`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e217a39), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show e217a39:frontend/scss/components/_brand-list.scss`.
- `frontend/scss/components/_filter-group.scss` -- created in [`e217a39`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e217a39), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show e217a39:frontend/scss/components/_filter-group.scss`.
- `frontend/scss/components/_site-nav.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/components/_site-nav.scss`.
- `frontend/scss/components/_sort-control.scss` -- created in [`e217a39`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e217a39), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show e217a39:frontend/scss/components/_sort-control.scss`.
- `frontend/scss/components/_status-message.scss` -- created in [`e217a39`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e217a39), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show e217a39:frontend/scss/components/_status-message.scss`.
- `frontend/scss/layout/_card-grid.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/layout/_card-grid.scss`.
- `frontend/scss/pages/_brand-body.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/pages/_brand-body.scss`.
- `frontend/scss/pages/_brand-hero.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/pages/_brand-hero.scss`.
- `frontend/scss/pages/_page-body.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/pages/_page-body.scss`.
- `frontend/scss/pages/_review-hero.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/pages/_review-hero.scss`.
- `frontend/scss/pages/_reviews-section.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/pages/_reviews-section.scss`.

## [0.14.0] - 2026-12-15

### Added

- Module 500: `README.md` run book, acceptance tests, and evidence ([PR #105](https://github.com/flavioespinoza/ca-wp-to-django/pull/105)).
- Screenshots for the brand card overflow bug ([PR #108](https://github.com/flavioespinoza/ca-wp-to-django/pull/108)).
- Audit-finding and evidence cross-links for modules 100, 410, and 420 ([PR #104](https://github.com/flavioespinoza/ca-wp-to-django/pull/104)).

## [0.13.0] - 2026-12-15

### Added

- Module 420: React `BrandList` component, filter/sort controls, and acceptance tests ([PR #102](https://github.com/flavioespinoza/ca-wp-to-django/pull/102)).

## [0.12.0] - 2026-12-14

### Added

- Module 330: Protected `PATCH /api/brands/<slug>/` endpoint verifying RS256 tokens in the main app ([PR #99](https://github.com/flavioespinoza/ca-wp-to-django/pull/99)).

## [0.11.0] - 2026-12-14

### Added

- Module 320: `import_wp_users` account import, create-only without carrying WordPress passwords ([PR #98](https://github.com/flavioespinoza/ca-wp-to-django/pull/98)).

## [0.10.0] - 2026-12-14

### Added

- Module 410: Server-rendered Django pages for home, brands, brand detail, review detail, and static pages ([PR #97](https://github.com/flavioespinoza/ca-wp-to-django/pull/97)).

## [0.9.0] - 2026-12-14

### Added

- Module 310: Standalone auth service, `auth-db`, and RS256 token issuance ([PR #95](https://github.com/flavioespinoza/ca-wp-to-django/pull/95)).

## [0.8.0] - 2026-12-14

### Added

- Module 220: `import_wordpress` content import with source hashes and `--prune` ([PR #83](https://github.com/flavioespinoza/ca-wp-to-django/pull/83)).

### Fixed

- Seed script activates the committed ACF and Yoast plugins instead of installing the newest versions ([PR #91](https://github.com/flavioespinoza/ca-wp-to-django/pull/91)).

## [0.7.0] - 2026-12-14

### Added

- Module 400: Initial SCSS source tree ([PR #86](https://github.com/flavioespinoza/ca-wp-to-django/pull/86)).

## [0.6.0] - 2026-12-14

### Added

- Module 300: Shared auth library `service-auth` `1.0.0` ([PR #87](https://github.com/flavioespinoza/ca-wp-to-django/pull/87)).

## [0.5.0] - 2026-12-14

### Added

- Module 210: Top review snippet on each brand list row ([PR #68](https://github.com/flavioespinoza/ca-wp-to-django/pull/68)).

## [0.4.0] - 2026-12-14

### Added

- Module 200: Catalog models and `/api/brands/` endpoint ([PR #67](https://github.com/flavioespinoza/ca-wp-to-django/pull/67)).

## [0.3.0] - 2026-12-13

### Added

- Trust gates: `check-docstrings.py`, `check-specs.py`, `blind-first-reader.py`, and mutation gate ([PR #54](https://github.com/flavioespinoza/ca-wp-to-django/pull/54), [PR #62](https://github.com/flavioespinoza/ca-wp-to-django/pull/62), [PR #82](https://github.com/flavioespinoza/ca-wp-to-django/pull/82), [PR #84](https://github.com/flavioespinoza/ca-wp-to-django/pull/84), [PR #94](https://github.com/flavioespinoza/ca-wp-to-django/pull/94)).

## [0.2.0] - 2026-12-13

### Added

- Module 100: Main app skeleton, `/healthz/`, and Docker Compose services ([PR #22](https://github.com/flavioespinoza/ca-wp-to-django/pull/22)).

## [0.1.0] - 2026-12-13

### Added

- Decision log, Delta Live-Fire Audit, canonical spec `000`, and module specs `100` to `500` ([PR #5](https://github.com/flavioespinoza/ca-wp-to-django/pull/5), [PR #16](https://github.com/flavioespinoza/ca-wp-to-django/pull/16), [PR #18](https://github.com/flavioespinoza/ca-wp-to-django/pull/18)).

### Removed

- `.claude/settings.local.json` -- committed in [`2fc08bf`](https://github.com/flavioespinoza/ca-wp-to-django/commit/2fc08bf) (initial challenge commit), removed in [`e149ffd`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e149ffd) ([PR #8](https://github.com/flavioespinoza/ca-wp-to-django/pull/8), issue [#7](https://github.com/flavioespinoza/ca-wp-to-django/issues/7)). View with `git show 2fc08bf:.claude/settings.local.json`.
