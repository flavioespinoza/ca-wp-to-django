# Brand Reviews WordPress (Interview Challenge Source)

Self-contained, reproducible WordPress site used as the source for a WP → Django migration challenge.

The site is a small consumer-reviews directory: **brands** with profile pages plus user-submitted **reviews** linked to each brand. Two custom post types, one taxonomy, ACF fields, Yoast SEO metadata.

Every decision in the Django rebuild is logged, with its proof, in [docs/logs/LOG__ca-wp-to-django--decisions.md](docs/logs/LOG__ca-wp-to-django--decisions.md).

The rebuild starts from [Delta's Live-Fire Audit](docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md): every claim about the WordPress site, proven or disproven by running it. Every spec and every piece of code links to the reason it exists there or in the decision log. The pages of the recorded working session are published at the end of the build.

## Quick start

```bash
cp .env.example .env
make up
```

After ~20 seconds:

- Public site: <http://localhost:8080>
- WP admin:    <http://localhost:8080/wp-admin> (`admin` / `admin`)
- phpMyAdmin:  <http://localhost:8081>
- REST root:   <http://localhost:8080/wp-json/wp/v2/>

The DB is auto-imported from `db/dump.sql` on first boot. No manual setup required for candidates.

## Stack

| Service     | Image                            | Port  | Purpose                                |
|-------------|----------------------------------|-------|----------------------------------------|
| `db`        | `mariadb:11`                     | -     | Database; auto-imports `db/dump.sql`   |
| `wordpress` | `wordpress:6.9-php8.3-apache`    | 8080  | WP + Apache + PHP                      |
| `wpcli`     | `wordpress:cli-php8.3`           | -     | Helper for re-seeding / dumping        |
| `phpmyadmin`| `phpmyadmin:5`                   | 8081  | Optional DB browser                    |

## What's committed

```
docker-compose.yml          # the stack
.env.example                # config defaults
Makefile                    # make targets
db/dump.sql                 # seeded database snapshot
scripts/seed.sh             # bootstrap script (install + plugins + seed)
wp-content/plugins/         # WP default plugins + ACF + Yoast (committed for offline reproducibility)
wp-content/mu-plugins/
  cpt.php                   # registers `brand` and `review` CPTs and `industry` taxonomy
  acf-fields.php            # registers ACF field groups in code
wp-content/themes/
  consumer-reviews/         # custom theme used by the site
```

WP core files and the default themes (e.g. twentytwentyfour) live inside the `wp_files` named volume and are recreated from the image on first boot. Only the custom `consumer-reviews` theme is committed to the repo.

## Make targets

```
make up         # start db + wordpress + phpmyadmin
make down       # stop containers (keeps volumes)
make reset      # stop AND wipe volumes (next 'up' re-imports dump.sql)
make logs       # tail wordpress + db
make wp ARGS="plugin list"   # run wp-cli inside the stack
make bootstrap  # full re-seed: WP core install + plugin install + content seed
make dump       # export the current DB to db/dump.sql
make status     # show running services
```

## Rebuilding the dump from scratch

If you change the schema or seed data:

```bash
make reset
make up
make bootstrap
make dump
git add db/dump.sql wp-content/plugins
git commit -m "Refresh seed data"
```

`make bootstrap` is idempotent enough to re-run, but the cleanest path is reset → up → bootstrap → dump.

## Content model

**`brand` CPT** at `/brand/<slug>/`
- Standard fields: title, content (body), featured image (optional)
- ACF fields: `website_url`, `founded_year`, `headquarters`, `average_rating`
- Taxonomy: `industry`
- Yoast: `_yoast_wpseo_title`, `_yoast_wpseo_metadesc` in postmeta

**`review` CPT** at `/review/<slug>/`
- Standard fields: title, content (review body), post_author (mapped to a real WP user)
- ACF fields: `rating` (1-5), `reviewer_name`, `reviewer_location`, `brand` (post object → brand id)

Seeded volume: 5 brands (one per industry), 60 reviews (12 per brand) authored by 8 reviewer users, 3 static pages (Home/About/Contact), 1 admin user.

## Theme

The active theme is a custom one at `wp-content/themes/consumer-reviews/` (committed to the repo). It renders:

- Homepage with featured brands and recent reviews
- Brand archive (`/brand/`) — card grid
- Single brand page (`/brand/<slug>/`) — hero with industry badge, star rating, website / founded / HQ metadata, body content, and full list of customer reviews
- Review archive (`/review/`) — paginated list
- Single review (`/review/<slug>/`) — back-link to brand, star rating, reviewer name/location, body
- Page template for About / Contact / Home pages

The theme is intentionally small (~10 PHP files + one stylesheet) and is meant to show candidates what the data renders as. They are not expected to clone the theme — just to migrate the underlying data.

## Endpoints worth knowing

- `/wp-json/wp/v2/brands` — list brands (note: `rest_base` is `brands` even though post type is `brand`)
- `/wp-json/wp/v2/brands/<id>` — single brand with ACF fields under `acf`
- `/wp-json/wp/v2/reviews` — list reviews
- `/wp-json/wp/v2/industry` — taxonomy terms
- `/wp-json/wp/v2/users` — reviewer users
- `/wp-json/wp/v2/pages` — static pages

ACF fields are exposed natively via `show_in_rest: true` set in `wp-content/mu-plugins/acf-fields.php`.

## Notes for the maintainer

- The `wp-content/plugins/advanced-custom-fields/` and `wp-content/plugins/wordpress-seo/` plugin code is GPL and committed to the repo so candidates don't need internet on first boot.
- `wp-content/plugins/akismet/` and `hello.php` are WP defaults — left in place but inactive.
- The site URL is hardcoded as `http://localhost:8080` in the dump (in `wp_options.siteurl` and `home`). Changing the port requires a search/replace in `db/dump.sql` before commit, or just override via `WP_HOME` / `WP_SITEURL` constants.
- `_yoast_wpseo_*` postmeta is seeded for brand posts only.

## The Main App (Django)

The Django rebuild lives in `backend/` and runs beside WordPress in the same `docker-compose.yml`, as two added services: `web` (the app, port `8000`) and `web-db` (its own PostgreSQL 18 database). The shipped services are unchanged. The spec is `docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md`.

Versions are the ones Delta proved: Django 6.1.4, Python 3.13, PostgreSQL 18, with every package pinned to one exact version in `backend/requirements.txt` and `backend/requirements-dev.txt`. Every destination finding in the audit was proven on these versions, and a Django 5.x destination was never run ([decision D10](docs/logs/LOG__ca-wp-to-django--decisions.md#d10-the-versions-are-the-ones-delta-proved)).

### Run It

```bash
cp .env.example .env
docker compose up -d
curl -i http://localhost:8000/healthz/
```

`GET /healthz/` answers `200` with `{"status": "ok", "database": "ok"}`, or `503` with `{"status": "unavailable", "database": "unavailable"}` when the app cannot reach its database. The container runs `manage.py migrate` before it starts gunicorn.

Use `docker compose up -d`, not `make up`: the shipped `Makefile` starts only `db`, `wordpress`, and `phpmyadmin`.

### Settings

| Variable | Local default in compose | Meaning |
|----------|--------------------------|---------|
| `DJANGO_SECRET_KEY` | `local-only-insecure-placeholder-replace-me` | Required; the app refuses to start without it |
| `DJANGO_DEBUG` | unset (off) | Debug is on only when set to `1` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated; `*` is refused at start |
| `WEB_DB_HOST`, `WEB_DB_NAME`, `WEB_DB_USER`, `WEB_DB_PASSWORD` | `web-db`, `web`, `web`, `web` | The app's PostgreSQL database |

The secret key default is a placeholder for a laptop only. Anywhere but a laptop, set `DJANGO_SECRET_KEY` (and the database password) to real values in `.env` or the environment.

### Run The Checks

The acceptance tests call the running stack over HTTP and import nothing from the app. Some of them stop and restart services with `docker compose`, so run them while nothing else depends on the stack.

```bash
cd backend
python3.13 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest tests/acceptance
```

`BASE_URL` (default `http://localhost:8000`) and `WORDPRESS_URL` (default `http://localhost:8080`) point the tests at another address.

**The module 200 tests empty the catalog.** Every test in `backend/tests/acceptance/test_i26_module_200.py` starts with `manage.py flush` inside the `web` container and then loads its own rows. Never run the suite against a `web-db` whose rows matter.

The tests run `docker compose exec -T web` from the repository root. From a `git worktree` of this repository, whose folder has another name and no `.env`, point compose at the running stack first: `export COMPOSE_PROJECT_NAME=ca-wp-to-django COMPOSE_ENV_FILES=/path/to/the/main/checkout/.env`.

### The Brand List

`GET /api/brands/` lists brands, 12 to a page, best rated first. The spec is `docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md`.

```bash
curl -s 'http://localhost:8000/api/brands/?industry=insurance&ordering=-review_count&page_size=5'
```

| Parameter | Values | A value it cannot honor |
|-----------|--------|-------------------------|
| `page` | a page number, from `1` | `404` with `{"detail": "Invalid page."}` |
| `page_size` | a whole number from `1` to `100`; default `12` | `400` with the key `page_size` |
| `industry` | an industry slug, repeatable; a brand matches any of them; empty means no filter | `400` with the key `industry` |
| `ordering` | `average_rating`, `-average_rating`, `review_count`, `-review_count`; default `-average_rating` | `400` with the key `ordering` |

Each row holds `name`, `slug`, `industry` (`name` and `slug`), `average_rating`, `review_count`, and `short_description`. The average is computed from the reviews when the list is read, rounded to one decimal, and is `null` for a brand with no reviews, which sorts last. Ties sort by id. Other parameter names are ignored. The endpoint answers `GET`, `HEAD`, and `OPTIONS`; any other method gets `405`.

### Run The Migration, And Run It Again

`manage.py import_wordpress` reads the published brands, reviews, industries, and review authors straight from the WordPress database and writes them into the catalog. The spec is `docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md`.

```bash
docker compose up -d
docker compose exec -e WP_IMPORT_ENABLED=1 web python manage.py import_wordpress
docker compose exec -e WP_IMPORT_ENABLED=1 web python manage.py import_wordpress
```

The first run prints `created 5`, `8`, `5`, and `60` on its four summary lines (industries, reviewers, brands, reviews). The second prints `unchanged` for every row and writes nothing: each row stores a hash of its source values, and a row whose hash has not changed is not saved.

- **Switched Off By Default** -- the command runs only when `WP_IMPORT_ENABLED` is `1`. Compose leaves it unset, so a stack that is simply brought up never imports, and switching the import off at go-live is the default.
- **The Source Is Only Read** -- the whole run reads inside one read-only transaction, with one consistent snapshot of the WordPress database.
- **A Bad Row Is One Bad Row** -- it is printed as `rejected <type> wp_post_id=<id>: <reason>`, it is not written, and the rest is imported. A review of a brand that was not imported is printed as `skipped`.
- **Django Keeps Its Edits** -- the import owns the fields it reads from WordPress. `short_description` is filled when a brand is created and never written by the import again.
- **Deletes Are Not Mirrored** -- a row gone from the source is counted as `missing` and kept. `--prune` deletes such rows, and refuses, with nothing deleted, when the source returns no row at all of a type the catalog holds.
- **Renamed Slugs Keep Their Old Address** -- when a slug changes in the source, the old address answers `301` to the new one.
- **Exit Codes** -- `0`: finished, no row rejected. `1`: finished, at least one row rejected. `2`: refused or could not read the source, and wrote nothing.
- **At 100 Times The Data** -- the plan is written, not built: read in key order in batches, stream the rows, compare hashes a batch at a time, write one upsert per batch, and replay a failed batch row by row. See the spec's section "The Plan For 100 Times The Data".

The module 220 tests build a scratch copy of the WordPress tables in the `db` container for every test that changes the source, and drop it afterwards; the shipped `wp` database is only read.

Then the accounts. `manage.py import_wp_users`, in the auth service, makes one account for every WordPress user, reading the same WordPress database the same way. No WordPress password is carried over, so every imported account starts with no password, and an operator sets one before it can log in. The spec is `docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md`.

```bash
docker compose exec -e WP_IMPORT_ENABLED=1 auth python manage.py import_wp_users
docker compose exec auth python manage.py set_password admin
```

The first run prints `accounts: created 9, existing 0, rejected 0, missing 0`. `set_password` asks for the password without showing it, or reads it from standard input when piped, and `admin` can then log in at `POST localhost:8001/api/token/` as an `editor`.

- **Create, Never Update** -- an account whose WordPress user was imported before is left exactly as it is and counted `existing`, so a second run cannot take back a password an operator set or a role an operator granted. A user gone from WordPress is counted `missing`, and the account is kept.
- **Passwords Are Reset** -- the old site's passwords, such as `admin` and `changeme`, open nothing here.
- **Roles** -- WordPress `administrator` becomes `editor` and `subscriber` becomes `reader`. Any other role, or none, is rejected on its own line, `rejected account wp_user_id=<id>: <reason>`, and nobody is given a role by a guess. A WordPress login already used by another account is rejected the same way, and that account is not touched.
- **Exit Codes** -- `0`: no user rejected. `1`: at least one user rejected. `2`: switched off, or the source could not be read, and nothing was written.

The module 320 tests empty the auth service's accounts before each test, so never run them against an auth database whose accounts matter. They build a scratch copy of the two WordPress tables they read for every test that changes the source, and drop it afterwards:

```bash
authservice/.venv/bin/pytest authservice/tests/acceptance/test_i33_module_320.py
```

## The Shared Auth Library

`shared/` holds `service-auth`, the Python package both Django services share: the token contract, the code that verifies an access token, the role check, and a thin adapter for Django REST Framework. The spec is `docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md`. Its tests run with Docker and nothing else, in two groups:

```bash
SHARED_AUTH_TARGET=core docker compose --profile shared-auth run --rm --build shared-auth-tests
SHARED_AUTH_TARGET=drf docker compose --profile shared-auth run --rm --build shared-auth-tests
```

Each command builds the package to a wheel, installs it from that wheel, prints the installed packages, and runs one group. The `core` group runs where Django is not installed, and its package list shows it; the `drf` group adds Django and Django REST Framework and configures Django inside the tests, with no accounts app. Neither needs either Django project. The service sits under a profile, so `docker compose up -d` never starts it.

- **What Is In It** -- `service_auth.contract` (claim names, token types, roles, the token version, and `access_claims`, the one function that builds an access token's claims), `service_auth.verify` (`verify_access_token`), `service_auth.roles` (`has_role`), `service_auth.errors` (`InvalidToken`, with a reason code), and `service_auth.drf` (the adapter, behind the extra `drf`). Importing the package never imports the adapter.
- **What Is Kept Out** -- signing and private keys, models, settings, HTTP clients, account lookups, and anything only one service uses.
- **Versions** -- semantic versioning, from `1.0.0`. A patch fixes without changing what a caller sees, a minor adds, a major removes or changes. Every change to the package is a new version number: pip keeps old code under a version number that did not move.
- **How A New Version Reaches Each Service** -- raise the version in `shared/pyproject.toml`, change the exact `service-auth==` pin in the service's requirements, and rebuild that service's image, which installs that version from the wheel. A breaking change to the token is staged: one release reads both the old and the new token version, the services move to it one at a time, and a later release drops the old one.

## The Auth Service

`authservice/` is the second Django project: it owns accounts, passwords, roles, and the private key, and it is the only thing that issues a token. It runs in its own container, `auth` on port `8001`, with its own PostgreSQL, `auth-db`. The main app holds no account. The spec is `docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md`.

`docker compose up -d` starts it. On its first start it makes an RSA key pair: the private key stays in a volume only `auth` mounts, and the public key is written to a second volume, `auth_public_key`, that other services may mount read-only. No key is in the repository or in the image.

Make an account and get a token. `create_account` asks for the password without showing it, or reads it from standard input when piped; it never takes one on the command line, where it would sit in the shell history:

```bash
docker compose exec auth python manage.py create_account sam --role editor
curl -s -X POST localhost:8001/api/token/ -H 'Content-Type: application/json' \
  -d '{"username": "sam", "password": "choose-a-long-password"}'
curl -s -X POST localhost:8001/api/token/refresh/ -H 'Content-Type: application/json' \
  -d '{"refresh": "<the refresh token>"}'
```

`create_account` prints the account's `uuid`, the only id that leaves the service. Login answers `access` and `refresh`; a wrong password, an unknown name, and an inactive account all get the same `401`.

- **The Tokens** -- an access token is signed RS256 and holds exactly the nine claims of the shared library's `access_claims`, with the account's `uuid` as `sub`; it lives `300` seconds. A refresh token lives one day and works once: each refresh gives a new pair and the used token is refused from then on.
- **A Change Takes Effect At The Next Refresh** -- a refresh reads the account again, so a changed role is in the next access token, and an account set inactive gets `401`. An access token already issued keeps its role until it expires.
- **Operator Commands** -- `create_account`, `set_password`, `set_role USERNAME reader|editor`, `set_active USERNAME true|false`, and `rotate_keys`, each run with `docker compose exec -T auth python manage.py`.
- **The Emergency Lever** -- `rotate_keys` makes a new key pair; every token issued before it, access or refresh, stops verifying at once.
- **Settings** -- `AUTH_SECRET_KEY` (a local-only placeholder in compose: replace it anywhere but a laptop), `AUTH_DEBUG` (off unless `1`), `AUTH_ALLOWED_HOSTS` (never `*`), `AUTH_DB_NAME`, `AUTH_DB_USER`, `AUTH_DB_PASSWORD`, `AUTH_TOKEN_ISSUER` (default `auth-service`), and `AUTH_TOKEN_AUDIENCE` (default `brands-api`).
- **The Shared Library** -- `authservice/requirements.txt` pins `service-auth` to one exact version, and the image installs it from the wheel built out of `shared/`; a pin the wheel is not fails the build.
- **Not Built** -- no limit on login attempts, no registration, no password reset, and no admin site.

Its acceptance tests run from the host against the running stack, with the verifier inside the shared library's own image:

```bash
cd authservice
python3.13 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cd ..
authservice/.venv/bin/pytest authservice/tests/acceptance
```

## The Protected Write Endpoint

`PATCH /api/brands/<slug>/` changes one brand's short description, and only an editor may call it. The main app checks the token itself, with the shared library and the auth service's public key, which it reads from the `auth_public_key` volume, mounted read-only. It never calls the auth service, so an editor who holds a token can still write while the auth service is down, and the main app can never issue a token. The spec is `docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md`.

Get an editor's token from the auth service (see The Auth Service above for making the account), then call the endpoint:

```bash
ACCESS=$(curl -s -X POST localhost:8001/api/token/ -H 'Content-Type: application/json' \
  -d '{"username": "sam", "password": "choose-a-long-password"}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["access"])')
curl -s -X PATCH localhost:8000/api/brands/acme-insurance/ -H "Authorization: Bearer $ACCESS" \
  -H 'Content-Type: application/json' -d '{"short_description": "A new short description."}'
```

- **The Answers** -- no token or a bad one, a refresh token included, is `401` with `WWW-Authenticate: Bearer` and one fixed body; a reader is `403`; an editor is `200` with the brand's row, as the list shows it. An unknown slug is `404`. Any method but `PATCH` and `OPTIONS` is `405`.
- **What A Body May Hold** -- exactly one key, `short_description`: text, not blank once trimmed, at most 500 characters. Anything else is `400`, naming the key at fault, and nothing is written.
- **The Address** -- the slug is matched in lower case, and the address works with or without its final slash; a write is never redirected.
- **Public Stays Public** -- `GET /api/brands/` and the pages check no token, so a broken `Authorization` header on them changes nothing.
- **A Key Rotation** -- after `rotate_keys` in the auth service, the next request here uses the new public key, with no restart; earlier tokens are refused.
- **A Role Taken Away** -- a token issued before the change still says `editor` for the at most five minutes it has left. This is the price of checking locally.
- **If The Key File Is Missing** -- the endpoint answers `503`; the public endpoints go on answering.

## Run The Proofs Yourself

Every proof on this page can be re-run from a fresh clone with Docker and Python 3.13. The tests empty the catalog in `web-db`, so run them only on a stack whose rows do not matter.

Start the stack:

```bash
git clone https://github.com/flavioespinoza/ca-wp-to-django.git
cd ca-wp-to-django
cp .env.example .env
make up
docker compose up -d --wait web web-db
```

Run every acceptance test, one per criterion, against the running stack:

```bash
cd backend
python3.13 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest tests/acceptance
cd ..
```

Run the gates for one module, module 200 here (its red commit is `71525e4`):

```bash
python3 scripts/trust-gates/check-evidence.py \
  --spec docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md \
  --evidence docs/evidence/EVIDENCE__ca-wp-to-django--module-200--2026-12-13.md \
  --repo . --red-commit 71525e4 --test-dir backend/tests/acceptance/test_i26_module_200.py
python3 scripts/trust-gates/check-docstrings.py
git diff 71525e4 -- backend/tests/acceptance/test_i26_module_200.py
```

The first prints `evidence ok: 22/22 criteria verified`, the second `docstrings ok: ... files checked`, and the `git diff` prints nothing: the sealed test file is unchanged since its red commit.

What each command proves, and why the tests are the proof, is in [How Each Criterion Is Proven](docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md#run-it-yourself).

### Compile The SCSS

The SCSS source tree lives in `frontend/scss/` and compiles with Docker and nothing else:

```bash
docker compose --profile frontend run --rm --build frontend npm run build:css
```

The compiled stylesheet lands on the host at `frontend/dist/main.css` (built, not committed). Run the module `400` checks (host Compose tests and containerized SCSS tests):

```bash
node --test frontend/tests/acceptance/test-i31-module-400-host.test.mjs
FRONTEND_TARGET=test docker compose --profile frontend run --rm --build frontend
```

### Server-Rendered Pages

Django renders three server-rendered pages at `/`, `/brand/<slug>/`, and `/review/<slug>/` using the compiled stylesheet served by WhiteNoise (`backend/Dockerfile` compiles `frontend/scss/` in a build stage and runs `collectstatic` during the image build). Stored HTML bodies are cleaned through `nh3` (`backend/catalog/clean_html.py`) before display, and uppercase slugs redirect `301` to lowercase. Run the module `410` acceptance tests against the running stack:

```bash
backend/.venv/bin/pytest backend/tests/acceptance/test_i30_module_410.py
```

### BrandList Component

The React `<BrandList />` component (`frontend/src/`) is mounted on `/brand/` (`decision 420.1`). State (`industry`, `ordering`, `page`) lives in the URL, and the TypeScript bundle is built in `backend/Dockerfile` (`npm run build:js`) and served with a content hash by WhiteNoise. Run the URL-helper unit tests and the containerized Playwright acceptance tests:

```bash
node --test frontend/tests/unit/test-list-params.mjs
frontend/tests/acceptance/run-i29-e2e.sh
```
