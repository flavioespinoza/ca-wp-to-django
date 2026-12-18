# SPEC: Architecture -- 000 Canonical Architecture

**File:** `docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md`

v11 | Fri Dec 18 2026 - 03:25 AM (MST)

**Status:** Active
**Type:** Architecture Spec
**Created:** Dec 13 2026
**Governs:** every module spec in `docs/specs/`
**See-Also:** `SPEC__ca-wp-to-django--directive--spec-format.md`, `SPEC__ca-wp-to-django--architecture--001-cover-sheet.md`

---

## Summary

This spec holds every architecture decision `CHALLENGE.md` asks for: the eight decisions it says will be defended live (lines 104 to 111), and the choices that cut across them. Every module spec is governed by it. When a module spec disagrees with this one, this one wins and the module spec is fixed.

## Goals

- **`A`**: `One Answer Per Decision` -- each of the eight decisions in `CHALLENGE.md` has one locked value here, with the reason linked.
- **`B`**: `Reasons That Can Be Checked` -- every row points at a finding proven on the running system or at a decision log entry.
- **`C`**: `Small Enough To Build Module By Module` -- every decision is narrow enough that one module spec can turn it into criteria checked from outside.

## Non-Goals

- **`A`**: `Acceptance Criteria` -- they live in the module specs, one Given, When, Then line each.
- **`B`**: `Look And Feel` -- colors, spacing, and polish belong to the Designer, inside the boundaries in rows 5 and 6.
- **`C`**: `What CHALLENGE.md Leaves Out` -- the WordPress editor, registration, password reset, a login page, search, review submission, image uploads, and a pixel match of the theme (`CHALLENGE.md` lines 113 to 122).
- **`D`**: `WordPress Routes The Brief Does Not Name` -- `/industry/<slug>/`, `/author/<name>/`, and the archives are not carried over ([finding `AU`][f-au]).

## Decisions

Six rows rest on no audit finding: `0.7`, `5.1`, `5.2`, `5.4`, `5.5`, and `5.6`. The lead settled each one in review, and each links its decision log entry (D18 to D23).

### 0. Across The Whole Build

| Decision | Value |
|----------|-------|
| `0.1` Source of requirements | `CHALLENGE.md`, and nothing said anywhere else. Reason: [D14][d14]. |
| `0.2` Versions | Django 6.1.4, Django REST Framework 3.18.3, Python 3.13, PostgreSQL 18. Every other package is pinned to an exact version in its service's requirements file. Reason: [D10][d10], [Version Facts][version-facts]. |
| `0.3` Repository layout | `backend/` is the main Django project. `authservice/` is the auth Django project. `shared/` is the installable library. `frontend/` holds the React component and `frontend/scss/`. Each image is built with the repository root as its build context, and the library is installed while the image is built, never when the container starts. Reason: [finding `AQ`][f-aq], [finding `AR`][f-ar]. |
| `0.4` Compose | The new services are added to the shipped `docker-compose.yml` and the shipped services are left as they are: `web` on port 8000 with its database `web-db`, and `auth` on port 8001 with its database `auth-db`. The app server listens on all interfaces, allowed hosts are set explicitly, and the PostgreSQL 18 volume is mounted at `/var/lib/postgresql`. The importer reaches MariaDB over the compose network. Lines are added to the shipped file; none is changed or removed. Reason: [D9][d9], [D15][d15], [finding `BA`][f-ba], [finding `BB`][f-bb], [finding `BC`][f-bc]. |
| `0.5` Code conventions | A plain string method is used wherever it does the job of a regular expression. Front-end files are named in lowercase with dashes, and React hooks live in a `hooks/` folder. Reason: [D13][d13]. |
| `0.6` Reasons in code | Every module, class, and function carries a doc comment that says what it does and why, with a `See:` line holding the full URL of the finding or log entry behind it. Reason: [D5][d5]. |
| `0.7` Checks | Ruff lints and formats, as two commands that must both pass: `ruff check .` and `ruff format --check .`. pytest runs the tests, with pytest-django inside the two services. flake8 and black are not used; they come back only if Ruff misses something they would catch. Reason: [D18][d18]. |
| `0.8` Time | `USE_TZ` is on and the time zone is UTC. WordPress `post_date_gmt` is read as UTC. Reason: [finding `F`][f-f]. |
| `0.9` URLs | The site serves `/`, `/brand/`, `/brand/<slug>/`, `/review/<slug>/`, `/api/brands/`, and `/api/brands/<slug>/`. `/brand/` is the page that holds the brand list component. `APPEND_SLASH` is on. A slug taken from a URL is lowercased before the lookup. Reason: [finding `AV`][f-av], [finding `Q`][f-q], [D26][d26]. |

### 1. Schema Modeling

| Decision | Value |
|----------|-------|
| `1.1` Where the rating comes from | Derived. A brand's average and count are computed from its published reviews in the query, never stored. The WordPress `average_rating` is imported into a read-only column, `wp_average_rating`, kept only to compare the two at cut-over; it is never shown and never sorted on. Reason: [Decision 1 of the audit][d1-e1], [finding `A`][f-a], [finding `Z`][f-z]. |
| `1.2` Brands with no reviews | The average is null and the count is 0. A null average sorts last in both directions. The homepage hero takes the six best by derived average and does not drop an unrated brand. Reason: [finding `X`][f-x], [finding `AS`][f-as]. |
| `1.3` Who signs off the visible rating | Showing the derived rating changes what visitors see on four of five brands. That is the company's policy to set: this build proposes it and builds it, the README says it waits on the company's sign-off, and it does not reach production until the company's leadership signs off. The same holds for the top review rule. Reason: [D16][d16], [the audit, leadership policy ownership][top-b]. |
| `1.4` Reviewers | A `Reviewer` model in the main app, one row per WordPress author, keyed by `wp_user_id` (unique), with a display name. It holds no email, no password, and no role. A reviewer is content; an account lives in the auth service. Reason: [finding `AH`][f-ah], [finding `S`][f-s]. |
| `1.5` Byline and location | `reviewer_name` and `reviewer_location` are fields of the review. The WordPress theme prints the review's own `reviewer_name`, and the location changes from review to review for one author. Reason: [finding `C`][f-c]. |
| `1.6` The review key | `wp_post_id`, unique. There is no uniqueness on brand and reviewer together: half of those pairs carry two reviews. Reason: [finding `B`][f-b]. |
| `1.7` Slugs | Imported exactly as WordPress stored them, never rebuilt from titles. Maximum length 200, unique per model. Reason: [finding `D`][f-d], [finding `E`][f-e]. |
| `1.8` Industry | One industry per brand, as a foreign key that protects the industry from deletion. A brand with no term or more than one term is a rejected row. Reason: [finding `H`][f-h]. |
| `1.9` Bodies | The HTML body is stored as read from the database. A plain-text copy is stored beside it for snippets and length. Pages render the HTML through an allow-list sanitizer, and no template marks a raw body as safe. Reason: [finding `I`][f-i], [finding `BE`][f-be]. |
| `1.10` Which posts import | Only posts with status `publish`. A brand that is not published is skipped with its reviews, and the run reports it. Reason: [finding `O`][f-o]. |
| `1.11` Short description | A field Django owns. WordPress has no such field, so the first import fills it once with the first 22 words of the brand body, the same cut the old theme made, and no later import touches it. Reason: [finding `G`][f-g], [D11][d11]. |
| `1.12` Rating values | A whole number from 1 to 5, enforced by a database check. A source rating outside that range, or not a number, is a rejected row. Reason: [finding `N`][f-n]. |
| `1.13` Review count on a brand page | Comes from a count query, never from the length of a capped list. Reason: [finding `AT`][f-at]. |

### 2. Postmeta Strategy

| Decision | Value |
|----------|-------|
| `2.1` First-class fields | On a brand: `website_url`, `founded_year`, `headquarters`, `wp_average_rating`, `seo_title`, `seo_description`. On a review: `rating`, `reviewer_name`, `reviewer_location`, and the brand as a foreign key. Reason: [finding `AW`][f-aw], [finding `A`][f-a]. |
| `2.2` JSON | None. A brand has 10 postmeta rows, not about 30, and every kept key is known and typed, so a JSON column would only hide a small schema. Reason: [Disproven, item `A`][disproven]. |
| `2.3` Dropped | The underscore-prefixed keys that only point at ACF field definitions, and all Yoast data beyond the stored title and description, including `wp_yoast_indexable`. Reason: [finding `AW`][f-aw]. |

### 3. Migration Approach

| Decision | Value |
|----------|-------|
| `3.1` The source | The live MariaDB, read directly over the compose network through a second, read-only database connection. Not the REST API, which hides drafts and rewrites every review body. Not the dump, which is a point in time and needs its own parser. Reason: [finding `P`][f-p], [finding `I`][f-i], [finding `BA`][f-ba]. |
| `3.2` The commands | `manage.py import_wordpress` in the main app writes industries, reviewers, brands, then reviews, in that order. `manage.py import_wp_users` in the auth service writes accounts. Each service imports only what it owns. Reason: [finding `S`][f-s]. |
| `3.3` Safe to re-run | Every row is matched on its WordPress id (`wp_term_id`, `wp_user_id`, `wp_post_id`) under a unique constraint. Each row stores a hash of its source values, and an unchanged row is not written again, so a second run changes nothing and moves no timestamp. Reason: [finding `J`][f-j]. |
| `3.4` Who owns a row | One cut-over. The import runs only while `WP_IMPORT_ENABLED` is on, and it is switched off at go-live. At any time, an import never writes a field Django owns. Reason: [D11][d11], [finding `K`][f-k]. |
| `3.5` Bad rows | Each row is written inside its own savepoint. A rejected row is reported with its WordPress id and the reason, the run continues, and the command exits non-zero when any row was rejected. Reason: [finding `N`][f-n]. |
| `3.6` Deletes in the source | Not mirrored by default. `--prune` turns mirroring on, and it refuses to run when the source returns no rows of a type. Reason: [finding `L`][f-l]. |
| `3.7` Renamed slugs | When the slug of a known `wp_post_id` changes, the old path is recorded as a permanent redirect to the new one with `django.contrib.redirects`. Reason: [finding `M`][f-m]. |
| `3.8` One hundred times the data | The same command, switched to batches: read the source in key order by primary key, compare hashes a batch at a time, and write changed rows with one bulk upsert per batch. This path is designed here and not built for 65 rows. Reason: [finding `R`][f-r]. |
| `3.9` Importing accounts | Create only. A re-run never changes the password, the role, or the active flag of an account that already exists. Reason: [finding `AI`][f-ai]. |
| `3.10` Passwords | Reset. An imported account gets no usable password, and an operator sets one with a management command. No WordPress hash is carried over, so no custom hasher is written and the seeded `changeme` and `admin` passwords do not survive. Reason: [finding `AF`][f-af]. |
| `3.11` Roles | WordPress `administrator` and `editor` become `editor`; `author`, `contributor`, and `subscriber` become `reader`. Any other role is rejected. Reason: [D47](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d47-every-role-wordpress-ships-gets-an-account), [finding `AG`][f-ag]. |

### 4. API Contract

| Decision | Value |
|----------|-------|
| `4.1` Stack | Django REST Framework, with pagination, filtering, and ordering each set explicitly; nothing is left to a default. Reason: [finding `T`][f-t]. |
| `4.2` Pagination | Page numbers: `page` and `page_size` (default 12, at most 100). The response has `count`, `next`, `previous`, and `results`. A page past the end answers `404`. Reason: [D7][d7], [finding `U`][f-u]. |
| `4.3` Filter | `industry=<slug>`, repeatable; more than one means any of them. An unknown slug answers `400`. Reason: [finding `AA`][f-aa]. |
| `4.4` Sort | `ordering` takes `average_rating`, `-average_rating`, `review_count`, or `-review_count`; the default is `-average_rating`. Every ordering ends in the record id, and nulls sort last. Any other value answers `400`: the names a caller reads are the only names it can sort by. Reason: [finding `W`][f-w], [finding `X`][f-x], [finding `AB`][f-ab]. |
| `4.5` A row | `name`, `slug`, `industry` (`name`, `slug`), `average_rating` (a number with one decimal, or null), `review_count` (a whole number), `headquarters` (text, empty when the brand has none), `short_description`, and `top_review` (`title`, `snippet`, `rating`, `reviewer_name`, `published_at`, `slug`, or null). No other field changes. Numbers are JSON numbers, never strings. Reason: [finding `AC`][f-ac], [issue #139][i139]. |
| `4.6` The top review | The proposed rule in the audit: the newest published review whose plain-text body has at least 200 characters, falling back to all published reviews, with its fixed tie-breakers. It is computed in the list query, one review per brand. The snippet is plain text, the first 24 words, the cut the old theme made. Reason: [the definition][top-d], [finding `Y`][f-y]. |
| `4.7` The write endpoint | `PATCH /api/brands/<slug>/` changes `short_description` and nothing else. A blank value answers `400`. The update writes that one column, so two editors can never overwrite each other's other fields; on the same field the last write wins. Reason: [finding `AD`][f-ad], [finding `AE`][f-ae]. |
| `4.8` Status codes on the write | No token or a bad token: `401` with a `WWW-Authenticate: Bearer` header. A valid token without the editor role: `403`. An editor: `200`. Reason: [D8][d8], [finding `AM`][f-am]. |
| `4.9` If a mobile client becomes real | It gets a cursor on a unique key and a versioned path; the page-number contract stays as it is for the web. Reason: [D7][d7], [finding `V`][f-v]. |

### 5. Component And State

| Decision | Value |
|----------|-------|
| `5.1` Where state lives | In the URL query string: `industry`, `ordering`, and `page`, the same names the API takes. The URL is the single source; a filter or sort change writes the URL and resets `page`. The component keeps only the state of the request in memory. Reason: [D19][d19], [D12][d12]. |
| `5.2` Fetching | One hook, `hooks/use-brand-list.ts`, calls the endpoint, cancels a request that is no longer wanted, and reports one of four states: loading, empty, error, or ready. No state library and no data library for one endpoint. Reason: [D20][d20]. |
| `5.3` Edges the endpoint forces | A `404` for a page past the end sends the component back to page 1. A null rating shows as not yet rated. An empty headquarters shows no city line. A null top review shows no snippet. Reason: [finding `U`][f-u], [finding `X`][f-x], [issue #139][i139]. |
| `5.4` Language and mounting | TypeScript, for type checks against the API's data shape; it is this build's choice, and `CHALLENGE.md` names no language for the component. The component is built to a static bundle and mounted on a page Django renders. Reason: [D21][d21]. |
| `5.5` Styling | The component uses class names from the SCSS tree: the theme's own for what the theme had, and the app layer's for the rest. One styling system serves the server-rendered pages and the component. Reason: [D22][d22], [D41][d41]. |
| `5.6` Accessibility | The results are a list of articles. Every control has a visible label. The result count is announced through a polite live region. Loading sets `aria-busy`. An error shows a message and a retry button. Everything works from the keyboard. Reason: [D23][d23]. |

### 6. SCSS Architecture

| Decision | Value |
|----------|-------|
| `6.1` Partials | `frontend/scss/` holds two layers, which both take their values from `abstracts/` (tokens, functions, and mixins, no CSS output). The theme layer is `base/`, `layout/`, `components/`, and `pages/`, and compiles alone from `theme.scss`. The app layer is `app/`, one partial per block. `main.scss` loads both and is what the site serves. Django compiles them. A second engineer adds a component by adding one partial and one line. Reason: [D41][d41], [finding `AY`][f-ay]. |
| `6.2` Tokens | One source for color, spacing, type, and radius. The reference's custom properties keep their names; the unused duplicate `--color-accent` is left out; and no partial holds a hard-coded color or length. Reason: [D41][d41], [finding `AY`][f-ay]. |
| `6.3` Breakpoints | One breakpoint map and one mixin, which writes the reference's own query, `max-width: 640px`. Reason: [D41][d41], [finding `AX`][f-ax]. |
| `6.4` Naming | The theme layer keeps the reference's class names and nesting, so that it can take the place of the theme's stylesheet. The app layer uses block, element, modifier (`status-message__action`), one block per partial. It may add to a block of the theme, and it may not change what the theme sets; a test holds the written list of additions (`I31-AC14`). Reason: [D41][d41], [finding `AZ`][f-az]. |
| `6.5` What the SCSS covers | The theme's own classes. The classes WordPress generates and its inline style blocks are not carried. Reason: [finding `AZ`][f-az]. |
| `6.6` The look | The Designer sets the token values and the look inside rows `6.1` to `6.5`. Reason: [D12][d12]. |

### 7. Service Boundary

| Decision | Value |
|----------|-------|
| `7.1` Who owns what | The auth service owns accounts, password hashes, roles, token issuing, and the private signing key. The main app owns content and holds no account, password, or role. No table and no foreign key is shared; the two services share only ids. Reason: [D9][d9], [finding `S`][f-s]. |
| `7.2` The token | A JWT signed with an asymmetric key, RS256. The auth service holds the private key; the main app holds only the public key, so it can verify a token and can never mint one. Reason: [Decision 2 of the audit][d2-d2], [finding `AJ`][f-aj], [finding `BD`][f-bd]. |
| `7.3` Who a token names | The `sub` claim is the account's UUID. It is never the auth row's own integer key and never a WordPress id. Any id that crosses the two services is named for its number space: `wp_user_id` is always a WordPress id. Reason: [finding `AH`][f-ah]. |
| `7.4` Claims and checks | `sub`, `role`, `token_type`, `ver`, `iss`, `aud`, `iat`, `exp`, `jti`. The verifier accepts RS256 only, requires `exp`, requires `token_type` to be `access`, and checks `iss` and `aud`. Reason: [finding `AM`][f-am]. |
| `7.5` How the main app validates | Locally, with the public key. It makes no call to the auth service and no database query to check a token. Reason: [finding `AL`][f-al]. |
| `7.6` When the auth service is down | Nobody can log in or refresh. A held access token keeps working until it expires. The public pages and `GET /api/brands/` are not affected. Reason: [finding `AL`][f-al]. |
| `7.7` Revoking, and changing a role | An access token lives 5 minutes. A refresh token is rotated on use, with the blacklist installed. A refresh reads the role and the active flag from the database again, so a demoted or deactivated account loses its power within one access lifetime. The emergency lever is rotating the signing key, which ends every token at once. There is no per-request check-back. Reason: [finding `AK`][f-ak]. |
| `7.8` Login | `POST /api/token/` and `POST /api/token/refresh/` on the auth service. A token is obtained with `curl`. Reason: [finding `AJ`][f-aj]. |

### 8. Shared Library

| Decision | Value |
|----------|-------|
| `8.1` What is in it | The token contract (claim names, token type, version), the verifier, the role check, and their errors, in plain Python on PyJWT with no Django import. A thin Django REST Framework adapter (an authentication class and a permission class) sits behind an optional extra. The auth service mints tokens to the contract; the main app verifies them with it. Reason: [finding `AN`][f-an]. |
| `8.2` What is kept out | Models, settings, HTTP clients, account lookups, key generation, and anything only one service uses. Reason: [finding `AN`][f-an]. |
| `8.3` Its tests | pytest, run from the library's own folder, with neither Django project present. Reason: [finding `AN`][f-an]. |
| `8.4` Pinning | Each service pins the library to one exact version and installs it from `shared/` while its image is built. Reason: [finding `AQ`][f-aq], [finding `AR`][f-ar]. |
| `8.5` Upgrading | Any change to the library is a new version number, because pip keeps the old code when the number does not move. A service takes a new version by changing its pin and rebuilding. Reason: [finding `AO`][f-ao]. |
| `8.6` A breaking change | Tokens carry a `ver` claim from day one. A new library version reads both the old and the new format. The verifier (the main app) deploys first, then the issuer (the auth service) starts minting the new format, then a later version drops the old one. The two services never have to deploy at the same moment. Reason: [finding `AP`][f-ap]. |

## Design

### Layout

```txt
backend/        main Django project: config/, catalog/ (models, API, pages), backend/catalog/management/commands/import_wordpress.py (the import command)
authservice/    auth Django project: config/, accounts/ (users, roles, tokens, the account import)
shared/         the installable library: pyproject.toml, src/, tests/
frontend/       src/components/, src/hooks/, scss/
docs/           specs, logs, the audit
```

### One Write, End To End

```txt
editor --POST /api/token/--> auth service --signs with the private key--> access token (5 minutes)
editor --PATCH /api/brands/<slug>/ + token--> main app
main app: shared library verifies signature, exp, token_type, iss, aud with the public key
          no token or bad token -> 401    role is not editor -> 403    editor -> one column updated -> 200
```

### One Import Run

```txt
MariaDB (read-only connection) --> import_wordpress
  for industries, reviewers, brands, reviews, in that order:
    read published rows -> for each row: hash the source values
      same hash as stored -> skip, nothing written
      new or changed      -> write inside a savepoint (never a Django-owned field)
      rejected            -> report the WordPress id and the reason, carry on
  print created, updated, unchanged, rejected -> exit non-zero if any row was rejected
```

## Not Proven

- **`A`**: `Our Own Code` -- every destination finding was proven on code Delta wrote for its runs. None of it is in this repository. Each module's tests have to prove the same behavior again on this build.
- **`B`**: `Library Choices Checked Later` -- the HTML sanitizer, the MariaDB driver, the static file server, the filter package, and the JWT settings for RS256 are named in their module specs only after a check through Context7 at the pinned versions. When this was written, only Django 6.1.4 and Django REST Framework 3.18.3 were checked ([D10][d10]); the others are pinned in `backend/requirements.txt` and `authservice/requirements.txt` now.
- **`C`**: `The Batch Path` -- row `3.8` is a design. Nothing here shows it running at 100 times the data.
- **`D`**: `The Top Review Rule On Real Dates` -- all 60 seeded reviews were created within 99 seconds, so on the shipped data "newest" means "seeded last", and the 200-character filter and the tie-breakers never change the pick. Their criteria need planted rows.
- **`E`**: `Policy` -- rows `1.3` and `4.6` are proposals. No sign-off from the company exists.

## Alternatives Considered

- **`A`**: `Store The Rating` -- rejected: a stored value goes stale on every bulk write and already disagrees with the reviews on four of five brands ([finding `A`][f-a]).
- **`B`**: `Reviewers As Django Users In The Main App` -- rejected: the main app may hold no account (`CHALLENGE.md` line 83), and a reviewer never logs in within scope.
- **`C`**: `A Shared HMAC Key` -- rejected: every service that can verify could also mint an editor token ([finding `BD`][f-bd]).
- **`D`**: `Ask The Auth Service On Every Request` -- rejected: it makes every write depend on the auth service being up, to close a gap that a 5-minute lifetime already bounds ([finding `AL`][f-al]).
- **`E`**: `A Hasher For WordPress Passwords` -- rejected: more security code to defend, for the benefit of carrying known seeded passwords across ([finding `AF`][f-af]).
- **`F`**: `Import From REST Or The Dump` -- rejected under row `3.1`.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the eight decisions of `CHALLENGE.md` and the cross-cutting choices, each linked to its reason. |
| Dec 13 2026 | v2 | Two of the three unresolved questions are answered by the lead and recorded: additions to `docker-compose.yml` and `README.md` only (D15, row `0.4`), and the derived rating is built and waits on the company's sign-off (D16, row `1.3`). The third stays open: six rows still wait for their decision log entries, so the status stays Draft. |
| Dec 13 2026 | v3 | Row `0.7` is settled by the lead and links D18: two Ruff commands are the gate, and flake8 and black return only if Ruff misses something. Five rows still wait. |
| Dec 13 2026 | v4 | Row `5.1` is settled by the lead and links D19: the brand list keeps its state in the URL. Four rows still wait. |
| Dec 13 2026 | v5 | Rows `5.2`, `5.4`, `5.5`, and `5.6` are settled by the lead and link D20 to D23. Row `5.4` now says TypeScript is this build's choice, not a requirement. No unresolved question remains, so the status is Active. |
| Dec 13 2026 | v6 | Row `0.9` gains `/brand/`, the page that holds the brand list component, as the lead decided (D26); module spec 420 specifies it. |
| Dec 15 2026 | v7 | Rows `5.5` and `6.1` to `6.4` follow D41 ([issue #111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)): the stylesheet keeps the theme's own class names in a layer of its own, what the theme never had is in a second layer, and Django compiles both. |
| Dec 15 2026 | v8 | Row `6.4` says what the app layer may do to a block of the theme: add to it, and not change it. The first review of [pull request #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113) found that nothing held it to that. Row `6.1` says that both layers use `abstracts/`. |
| Dec 15 2026 | v9 | Row `4.5` adds `headquarters` (text, empty when the brand has none) to a brand row on `GET /api/brands/` with no other field changed, and row `5.3` notes that an empty headquarters shows no city line ([issue #139][i139]). |
| Dec 17 2026 | v10 | Replaced the non-existent `wpimport/` path in the repository layout with `backend/catalog/management/commands/import_wordpress.py` (issue #150). |
| Dec 18 2026 | v11 | Row `3.11` maps the five roles WordPress ships, not two ([issue #180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180), [D47](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d47-every-role-wordpress-ships-gets-an-account)). |

[d1-e1]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#d1-e1
[d2-d2]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#d2-d2
[top-b]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-b
[top-d]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d
[version-facts]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#version-facts
[disproven]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#disproven
[f-a]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-a
[f-b]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-b
[f-c]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-c
[f-d]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-d
[f-e]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-e
[f-f]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-f
[f-g]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-g
[f-h]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-h
[f-i]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-i
[f-j]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-j
[f-k]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-k
[f-l]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
[f-m]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-m
[f-n]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
[f-o]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-o
[f-p]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-p
[f-q]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-q
[f-r]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-r
[f-s]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-s
[f-t]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-t
[f-u]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u
[f-v]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-v
[f-w]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-w
[f-x]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-x
[f-y]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-y
[f-z]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-z
[f-aa]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aa
[f-ab]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ab
[f-ac]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ac
[f-ad]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ad
[f-ae]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ae
[f-af]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
[f-ag]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
[f-ah]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
[f-ai]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ai
[f-aj]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
[f-ak]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
[f-al]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-al
[f-am]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
[f-an]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-an
[f-ao]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
[f-ap]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ap
[f-aq]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aq
[f-ar]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ar
[f-as]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-as
[f-at]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-at
[f-au]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-au
[f-av]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-av
[f-aw]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aw
[f-ax]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ax
[f-ay]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ay
[f-az]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-az
[f-ba]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ba
[f-bb]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
[f-bc]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bc
[f-bd]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
[f-be]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-be
[d5]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d5-deltas-findings-reworked-for-people-and-the-reason-behind-every-line-of-code
[d7]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d7-page-numbers-for-the-brand-listing
[d8]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d8-no-token-is-401-the-wrong-role-is-403
[d9]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d9-the-auth-service-has-its-own-container-and-its-own-database
[d10]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d10-the-versions-are-the-ones-delta-proved
[d11]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d11-one-cut-over-then-django-owns-every-row
[d12]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d12-the-canonical-spec-sets-the-front-end-boundaries-the-designer-decides-the-look
[d13]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d13-two-code-conventions-for-this-repository
[d14]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d14-challengemd-is-the-only-source-of-requirements
[d15]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d15-additions-to-two-shipped-files-and-nothing-else
[d20]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d20-the-brand-list-fetches-through-one-hook
[d21]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d21-typescript-built-to-a-bundle-mounted-on-a-django-page
[d22]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d22-the-component-uses-the-scss-trees-class-names
[d26]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d26-the-brand-list-lives-at-brand
[d23]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d23-the-accessibility-floor-for-the-brand-list
[d19]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d19-the-brand-list-keeps-its-state-in-the-url
[d18]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d18-ruff-is-the-gate-pytest-runs-the-tests
[d16]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d16-the-derived-rating-is-built-and-waits-on-the-companys-sign-off
[d41]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it
[i139]: https://github.com/flavioespinoza/ca-wp-to-django/issues/139
