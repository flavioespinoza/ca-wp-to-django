# ca-wp-to-django: A WordPress Site Rebuilt In Django

A small consumer-reviews directory (brands and their reviews) came as a WordPress site. This repository is the answer: the same site rebuilt in Django, running beside the original, with every decision logged and every requirement tested.

**The Django site is the answer. The WordPress site is what we were given.** Both start from one `docker-compose.yml`. The task is [CHALLENGE.md](CHALLENGE.md).

## Start The Django Site

You need Docker. Run these from the root folder of a clone of this repository:

```bash
cp .env.example .env
docker compose up -d --build --wait
curl -s --retry 30 --retry-delay 2 --retry-all-errors http://localhost:8000/healthz/
echo
curl -s --retry 30 --retry-delay 2 --retry-all-errors http://localhost:8001/healthz/
echo
curl -s --retry 30 --retry-delay 2 --retry-all-errors -o /dev/null -w '%{http_code}\n' http://localhost:8080/
```

It prints `{"status": "ok", "database": "ok"}` twice, then `200`. Open <http://localhost:8000> (the Django site), <http://localhost:8001/healthz/> (the auth service), and <http://localhost:8080> (WordPress, as shipped).

## Read These First

- [The canonical spec, sections 1 to 8](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling) -- the eight decisions that `CHALLENGE.md` asks about.
- [What We Caught In The Old Site](docs/DOC__ca-wp-to-django--what-we-caught-in-the-old-site.md) -- which numbers differ from WordPress on purpose.
- [How Each Criterion Is Proven](docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md) -- every requirement, its test, its proof.
- [Change Orders](docs/DOC__ca-wp-to-django--change-orders.md) -- what we changed in a spec after the build had begun, and why.
- [Delta Live-Fire: Finished Build](docs/reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md) -- we asked other AI models to break this build: what held, and what happened to every hole.

The rest of the Django part is [The Django Rebuild](#the-django-rebuild) below; the [code documentation](https://flavioespinoza.github.io/ca-wp-to-django/) is online. The WordPress site as it was received follows, from "Quick start".

# Brand Reviews WordPress (Interview Challenge Source)

Self-contained, reproducible WordPress site used as the source for a WP → Django migration challenge.

The site is a small consumer-reviews directory: **brands** with profile pages plus user-submitted **reviews** linked to each brand. Two custom post types, one taxonomy, ACF fields, Yoast SEO metadata.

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

# The Django Rebuild

Everything below this heading was added for the rebuild. No shipped line above it was changed.

## What This Is

The WordPress site above is rebuilt in Django. The rebuild runs beside it, in the same `docker-compose.yml`. The main app owns brands and reviews, and serves the pages and the brand list. The auth service owns accounts and is the only thing that issues a token. A shared Python library holds the token rules that both use.

| Service | What it is | Where it answers |
|---------|------------|------------------|
| `wordpress` | WordPress, as shipped | <http://localhost:8080> |
| `web` | the main app (Django) | <http://localhost:8000> |
| `auth` | the auth service (Django) | <http://localhost:8001> |
| `web-db` | the main app's PostgreSQL 18 database | no port on your machine |
| `auth-db` | the auth service's PostgreSQL 18 database | no port on your machine |

The two sites look the same, but some numbers differ on purpose: on four of five brands, the rating the old site shows is higher than its reviews say. [What we caught in the old site](docs/DOC__ca-wp-to-django--what-we-caught-in-the-old-site.md) lists this and the rest.

The specs are [the main app](docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md) and [the auth service](docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md).

## Run Everything

You need Docker. Run the commands below this point from the root folder of a clone of this repository, in the order they appear. Copy the example settings, then build and start every service:

```bash
cp .env.example .env
docker compose up -d --build --wait
curl -s --retry 30 --retry-delay 2 --retry-all-errors http://localhost:8000/healthz/
echo
curl -s --retry 30 --retry-delay 2 --retry-all-errors http://localhost:8001/healthz/
echo
curl -s --retry 30 --retry-delay 2 --retry-all-errors -o /dev/null -w '%{http_code}\n' http://localhost:8080/
```

It prints:

```text
{"status": "ok", "database": "ok"}
{"status": "ok", "database": "ok"}
200
```

The first answer is the main app, the second is the auth service, and the `200` is WordPress. Then open these three:

- <http://localhost:8080> -- WordPress
- <http://localhost:8000> -- the main app
- <http://localhost:8001/healthz/> -- the auth service, which has no page at `/`

Use `docker compose up -d`, not `make up`: the shipped `Makefile` starts only `db`, `wordpress`, and `phpmyadmin`. The brand list at <http://localhost:8000/brand/> is the React component. It is built into the `web` image, so it needs nothing more to start ([how it works](#the-pages-and-the-brand-list)). The path is `/healthz/`, not `/health/`. It answers `503` with `{"status": "unavailable", "database": "unavailable"}` when a service cannot reach its database.

### Settings

The defaults work on a laptop with no change.

| Variable | Local default | Meaning |
|----------|---------------|---------|
| `ENVIRONMENT` | `development` (in `docker-compose.yml`) | Required on `web`: `development`, `preview`, or `production` (shows watermark everywhere except `production`) |
| `DJANGO_SECRET_KEY`, `AUTH_SECRET_KEY` | placeholders in `docker-compose.yml` | Required: each service refuses to start without its key |
| `WEB_DB_PASSWORD`, `AUTH_DB_PASSWORD` | in `docker-compose.yml` | The passwords of the two databases |
| `DJANGO_DEBUG`, `AUTH_DEBUG` | unset (off) | Debug is on only when set to `1` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated; `*` is refused at start |
| `AUTH_ALLOWED_HOSTS` | `localhost,127.0.0.1,auth` | As above, for the auth service |
| `WEB_DB_HOST`, `WEB_DB_NAME`, `WEB_DB_USER` | `web-db`, `web`, `web` | The main app's database |
| `AUTH_DB_NAME`, `AUTH_DB_USER` | `auth`, `auth` | The auth service's database, `auth-db` |
| `AUTH_TOKEN_ISSUER`, `AUTH_TOKEN_AUDIENCE` | `auth-service`, `brands-api` | The issuer and audience named in every token |
| `WP_IMPORT_ENABLED` | unset (off) | The two imports run only when it is `1` |
| `DJANGO_SECURE_SSL_REDIRECT`, `AUTH_SECURE_SSL_REDIRECT` | unset (off) | Redirect HTTP to HTTPS when `1`; `/healthz/` is always exempt. Behind a TLS-terminating proxy, also set `*_SECURE_PROXY_SSL_HEADER` or every non-health page will loop `301` to itself while `/healthz/` still answers `200` (`check --deploy` does not warn about this) |
| `DJANGO_SECURE_HSTS_SECONDS`, `AUTH_SECURE_HSTS_SECONDS` | unset (`0`) | HSTS `max-age` in seconds; set in production behind TLS |
| `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS`, `AUTH_SECURE_HSTS_INCLUDE_SUBDOMAINS` | unset (off) | Add `includeSubDomains` to HSTS when `1` |
| `DJANGO_SECURE_HSTS_PRELOAD`, `AUTH_SECURE_HSTS_PRELOAD` | unset (off) | Add `preload` to HSTS when `1` (hard to undo; enable only after full HTTPS verification) |
| `DJANGO_SECURE_PROXY_SSL_HEADER`, `AUTH_SECURE_PROXY_SSL_HEADER` | unset | Proxy HTTPS header pair `HEADER,value` (for example `HTTP_X_FORWARDED_PROTO,https`). Set it only behind a proxy that always sets or removes that header itself; otherwise a visitor can send it and pass for HTTPS |
| `DJANGO_CSRF_COOKIE_SECURE` | unset (off) | Mark the main app's CSRF cookie `Secure` when `1` (not used by the cookie-less auth service) |

Anywhere but a laptop, set the secret keys and the database passwords to real values in `.env` or the environment. The versions are Django 6.1.4, Django REST Framework 3.18.3, Python 3.13, and PostgreSQL 18, and every Python package is pinned to one exact version ([D10](docs/logs/LOG__ca-wp-to-django--decisions.md#d10-the-versions-are-the-ones-delta-proved)).

For production behind a TLS-terminating reverse proxy that sets `X-Forwarded-Proto: https` (and strips any client-supplied value), set values like these in `.env` (each secret key must be at least 50 random characters so `security.W009` does not fire; ramp HSTS up gradually before setting `PRELOAD=1`):

```env
# The name of the place the app runs in. production shows no watermark.
ENVIRONMENT=production
DJANGO_DEBUG=0
# Fill in: at least 50 random characters. Left empty, the app refuses to start.
DJANGO_SECRET_KEY=
DJANGO_ALLOWED_HOSTS=example.com
DJANGO_SECURE_SSL_REDIRECT=1
DJANGO_SECURE_HSTS_SECONDS=31536000
DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=1
DJANGO_SECURE_HSTS_PRELOAD=1
DJANGO_SECURE_PROXY_SSL_HEADER=HTTP_X_FORWARDED_PROTO,https
DJANGO_CSRF_COOKIE_SECURE=1

AUTH_DEBUG=0
# Fill in: at least 50 random characters. Left empty, the service refuses to start.
AUTH_SECRET_KEY=
AUTH_ALLOWED_HOSTS=auth.example.com
AUTH_SECURE_SSL_REDIRECT=1
AUTH_SECURE_HSTS_SECONDS=31536000
AUTH_SECURE_HSTS_INCLUDE_SUBDOMAINS=1
AUTH_SECURE_HSTS_PRELOAD=1
AUTH_SECURE_PROXY_SSL_HEADER=HTTP_X_FORWARDED_PROTO,https
```

Run Django's deployment checks against both services: with the local defaults active right now, both exit `0`, while the main app prints 4 warnings (`security.W004`, `W008`, `W009`, `W016`) and the auth service prints 3 (`W004`, `W008`, `W009`) because HSTS, HTTPS redirect, production-length secret keys, and the secure CSRF cookie are off locally. Setting the production variables above is what clears those warnings:

```bash
docker compose exec -T web python manage.py check --deploy
docker compose exec -T auth python manage.py check --deploy
```

In production, put a proxy such as nginx in front of gunicorn: it reads a whole request before passing it on and drops a connection that stays silent, which is the usual protection against slow or silent connections. The time limit belongs to the proxy: gunicorn's threaded worker waits at most 5 seconds for the first byte, but sets no limit after it, so a connection that sends one byte and stops holds its thread until the client closes it. Both services run two workers of 16 threads, which hold 15 silent connections without a delay and promise no more ([D42](docs/logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down)).

## Run The Migration

Two commands copy WordPress into Django. `import_wordpress`, in the main app, reads the published industries, review authors, brands, and reviews. `import_wp_users`, in the auth service, makes one account for every WordPress user. Both read the WordPress database directly and only read it. Both refuse to run unless `WP_IMPORT_ENABLED` is `1`, so a stack that is simply started never imports.

```bash
docker compose exec -T -e WP_IMPORT_ENABLED=1 web python manage.py import_wordpress
docker compose exec -T -e WP_IMPORT_ENABLED=1 auth python manage.py import_wp_users
```

The first run prints:

```text
industries: created 5, updated 0, unchanged 0, rejected 0, skipped 0, missing 0, pruned 0
reviewers: created 8, updated 0, unchanged 0, rejected 0, skipped 0, missing 0, pruned 0
brands: created 5, updated 0, unchanged 0, rejected 0, skipped 0, missing 0, pruned 0
reviews: created 60, updated 0, unchanged 0, rejected 0, skipped 0, missing 0, pruned 0
accounts: created 9, existing 0, rejected 0, missing 0
```

Run both again. It is safe, and nothing changes:

```bash
docker compose exec -T -e WP_IMPORT_ENABLED=1 web python manage.py import_wordpress
docker compose exec -T -e WP_IMPORT_ENABLED=1 auth python manage.py import_wp_users
```

```text
industries: created 0, updated 0, unchanged 5, rejected 0, skipped 0, missing 0, pruned 0
reviewers: created 0, updated 0, unchanged 8, rejected 0, skipped 0, missing 0, pruned 0
brands: created 0, updated 0, unchanged 5, rejected 0, skipped 0, missing 0, pruned 0
reviews: created 0, updated 0, unchanged 60, rejected 0, skipped 0, missing 0, pruned 0
accounts: created 0, existing 9, rejected 0, missing 0
```

Each row stores a hash (a short fingerprint) of its source values, and a row whose hash has not changed is not saved.

A row that WordPress deleted or no longer publishes is kept in Django and counted `missing`, and so are the reviews of such a brand. Add `--prune` to delete them; every review it deletes is counted. It refuses, and deletes nothing, when the source returns no row at all of a type Django holds. Here WordPress has deleted nothing:

```bash
docker compose exec -T -e WP_IMPORT_ENABLED=1 web python manage.py import_wordpress --prune
```

```text
industries: created 0, updated 0, unchanged 5, rejected 0, skipped 0, missing 0, pruned 0
reviewers: created 0, updated 0, unchanged 8, rejected 0, skipped 0, missing 0, pruned 0
brands: created 0, updated 0, unchanged 5, rejected 0, skipped 0, missing 0, pruned 0
reviews: created 0, updated 0, unchanged 60, rejected 0, skipped 0, missing 0, pruned 0
```

- **One Cut-Over** -- after go-live, leave `WP_IMPORT_ENABLED` off. Django then owns every row ([D11](docs/logs/LOG__ca-wp-to-django--decisions.md#d11-one-cut-over-then-django-owns-every-row)).
- **A Bad Row Is One Bad Row** -- it is printed as `rejected <type> wp_post_id=<id>: <reason>` (`wp_term_id` for an industry) or `rejected account wp_user_id=<id>: <reason>`, it is not written, and the rest is imported. A value the import cannot take, such as an average of `NaN` or a slug no page could answer at and no filter could use, is named, never converted.
- **Protected Posts Stay Private** -- a brand or review that WordPress protects with a password is skipped and named ([decision `220.23`](docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions)).
- **A Slug That Changes Hands** -- a brand made again in WordPress on the same slug takes the old row's place, and brands that swap slugs are written together ([D45](docs/logs/LOG__ca-wp-to-django--decisions.md#d45-an-import-frees-a-slug-without-deleting-unless-prune-is-given)).
- **A Script Is Named, Not Cleaned** -- each field that holds a script is named on a `noted` line and imported unchanged, and the exit code stays `0` for it ([what is looked for](docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data)).
- **Django Keeps Its Edits** -- `short_description` is filled when a brand is created and is never written by the import again. So a brand imported before [issue #181](https://github.com/flavioespinoza/ca-wp-to-django/issues/181) can still hold script code in its short description; a fresh import does not. A renamed slug (the name in the address) leaves a `301` redirect from the old one, and the redirect keeps the link's query string.
- **Accounts Are Created, Never Updated** -- a second run cannot undo a password or a role set since. No WordPress password is carried over, so an operator sets one before an account can log in. `administrator` and `editor` become `editor`; `author`, `contributor`, and `subscriber` become `reader`; any other role, or a roles value that is not well formed, is rejected and named ([D47](docs/logs/LOG__ca-wp-to-django--decisions.md#d47-every-role-wordpress-ships-gets-an-account)).
- **Exit Codes** -- `0`: finished, nothing rejected. `1`: finished, something rejected. `2`: it did not run, and one line says why: switched off, another import already running, a database that is down, or a WordPress database silent for 30 seconds. Nothing was written, unless the catalog's own database was lost halfway: then the types already finished stay, and the next run does the rest ([decision `220.13`](docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions)).
- **At 100 Times The Data** -- measured: `500` brands and `6,000` reviews import in `3.46` seconds on an Apple M4 Pro and `11.63` on a 2019 iMac, and a request for the brand list still makes `2` queries ([the numbers](docs/reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md#at-100-times-the-data)). The batch path for more is written, not built: see [module spec 220](docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#the-plan-for-100-times-the-data).

The specs are [the content import](docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md) and [the account import](docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md).

### Add A Brand Without WordPress

After cut-over (or alongside WordPress), you can create industries, reviewers, brands, and reviews directly in Django with `wp_*_id` omitted (`None`). Saving a `Brand` or `Review` derives `body_text` from `body_html` automatically, and saving a `Brand` with an empty `short_description` fills it from the first 22 words (capped at 500 characters). Every `slug` must be lower case, because `/brand/<slug>/` and `/review/<slug>/` match lower-case slugs and redirect upper-case paths to lower case. While WordPress is still the source, run the import first, or use slugs WordPress does not hold: the import rejects a WordPress industry, brand, or review whose slug a row made here already has, and names it:

```bash
docker compose exec -T web python manage.py shell -c "
from django.utils import timezone
from catalog.models import Brand, Industry
ind, _ = Industry.objects.get_or_create(slug='insurance', defaults={'name': 'Insurance'})
Brand.objects.create(
    name='Northstar Mutual',
    slug='northstar-mutual',
    industry=ind,
    body_html='<p>Independent mutual insurer with nationwide coverage.</p>',
    published_at=timezone.now(),
)
"
```

See [module spec 230](docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md) for the full native-content and `--prune` rules.

## Get A Token And Call The Protected Endpoint

A token is a signed pass that says who you are and what your role is. The auth service issues it. `PATCH /api/brands/<slug>/` changes one brand's short description, and only an `editor` may call it. The main app checks the token itself with the auth service's public key, and never calls the auth service. It can, because it holds only the public key, so it can check a token and never make one, and checking needs no call and no database query ([spec 000, rows `7.2` and `7.5`](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#7-service-boundary)).

First set a password for two imported accounts: `admin`, an `editor`, and `sarah_k`, a `reader`. Each password is made inside the container and kept in a shell variable, so none is written down or typed on a command line:

```bash
ADMIN_PASSWORD=$(docker compose exec -T auth python -c "import secrets; print(secrets.token_urlsafe(18))")
printf '%s\n' "$ADMIN_PASSWORD" | docker compose exec -T auth python manage.py set_password admin
READER_PASSWORD=$(docker compose exec -T auth python -c "import secrets; print(secrets.token_urlsafe(18))")
printf '%s\n' "$READER_PASSWORD" | docker compose exec -T auth python manage.py set_password sarah_k
```

```text
password set for admin
password set for sarah_k
```

Log in as both and keep the tokens. A login answers an access token and a refresh token. The last command trades the refresh token for a new pair and prints the status:

```bash
LOGIN=$(curl -s -X POST localhost:8001/api/token/ -H 'Content-Type: application/json' \
  -d "{\"username\": \"admin\", \"password\": \"$ADMIN_PASSWORD\"}")
EDITOR_TOKEN=$(printf '%s' "$LOGIN" | sed -E 's/.*"access":"([^"]+)".*/\1/')
REFRESH_TOKEN=$(printf '%s' "$LOGIN" | sed -E 's/.*"refresh":"([^"]+)".*/\1/')
READER_TOKEN=$(curl -s -X POST localhost:8001/api/token/ -H 'Content-Type: application/json' \
  -d "{\"username\": \"sarah_k\", \"password\": \"$READER_PASSWORD\"}" | sed -E 's/.*"access":"([^"]+)".*/\1/')
curl -s -o /dev/null -w '%{http_code}\n' -X POST localhost:8001/api/token/refresh/ -H 'Content-Type: application/json' \
  -d "{\"refresh\": \"$REFRESH_TOKEN\"}"
```

```text
200
```

Call the protected endpoint three times: with no token, as the reader, and as the editor:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X PATCH localhost:8000/api/brands/acme-insurance/ \
  -H 'Content-Type: application/json' -d '{"short_description": "Edited from the README."}'
curl -s -o /dev/null -w '%{http_code}\n' -X PATCH localhost:8000/api/brands/acme-insurance/ \
  -H "Authorization: Bearer $READER_TOKEN" -H 'Content-Type: application/json' \
  -d '{"short_description": "Edited from the README."}'
curl -s -o /dev/null -w '%{http_code}\n' -X PATCH localhost:8000/api/brands/acme-insurance/ \
  -H "Authorization: Bearer $EDITOR_TOKEN" -H 'Content-Type: application/json' \
  -d '{"short_description": "Edited from the README."}'
```

They print `401` (no token), `403` (a `reader`), and `200` (an `editor`) ([D8](docs/logs/LOG__ca-wp-to-django--decisions.md#d8-no-token-is-401-the-wrong-role-is-403)):

```text
401
403
200
```

The endpoint ([module spec 330](docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md)):

- **The Answers** -- no token or a bad one, a refresh token included, is `401`. A `reader` is `403`. An `editor` is `200` with the brand's row. An unknown slug is `404`. For an editor, any method but `PATCH` and `OPTIONS` is `405`; the token is checked first, so anyone else gets `401` or `403`.
- **What A Body May Hold** -- exactly one key, `short_description`: a JSON string with something visible in it, at most 500 characters, holding no HTML tag or comment. Anything else is `400`, and nothing is written: a number such as `123`, `true`, a list, or a value with `<script>`, `<b>`, `</p>`, or `<!-- -->` in it. Text that only uses `&`, `<`, or `>`, such as `AT&T`, `rated <3 by users`, or `5 > 4`, is stored as sent ([issue #171](https://github.com/flavioespinoza/ca-wp-to-django/issues/171)).
- **The Address** -- the slug is matched in lower case, with or without the final slash, and a slug that is not in Latin letters is found at the address WordPress serves. A write is never redirected for a missing slash (when `DJANGO_SECURE_SSL_REDIRECT=1` is on, a `PATCH` over plain HTTP still answers `301` to HTTPS).
- **Public Stays Public** -- `GET /api/brands/` and the pages check no token.
- **If The Key File Is Missing** -- or empty, or not a public key, the endpoint answers `503`. The public addresses go on answering.
- **Errors Are JSON** -- under `/api/`, a `400` or a `500` is JSON and holds nothing about the error itself. An address there that does not exist still answers an HTML `404`. A `500` is in `docker compose logs web` with its path and its code lines, without the error's message, which could repeat what the caller sent.

The auth service ([module spec 310](docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md)):

- **The Keys** -- on its first start it makes an RSA key pair. The private key stays in a volume only `auth` mounts. The public key goes to a second volume that the main app mounts read-only. No key is in the repository or in an image.
- **The Tokens** -- an access token is signed RS256, names the account by its `uuid`, and lives `300` seconds. A refresh token lives one day and works once: of requests that send the same token at the same instant, one gets a new pair and the others get `401` ([issue #131](https://github.com/flavioespinoza/ca-wp-to-django/issues/131)).
- **A Change Takes Effect At The Next Refresh** -- a new role is in the next access token, and an inactive account gets `401`. A token already issued keeps its old role for at most five minutes. That is the price of checking tokens locally.
- **A New Password Ends Every Session** -- `set_password`, and `set_active USERNAME false`, end every earlier session at once, and setting the account active again brings none back. An access token already issued runs out within its `300` seconds.
- **When It Cannot Check** -- login answers `503` when its database or its keys cannot be used. The answer is the same for a right password and a wrong one.
- **Operator Commands** -- `create_account USERNAME --role reader|editor`, `set_password USERNAME`, `set_role USERNAME reader|editor`, `set_active USERNAME true|false`, and `rotate_keys`, each run with `docker compose exec -T auth python manage.py`. A password is read from standard input, never from the command line.
- **The Emergency Lever** -- `rotate_keys` makes a new key pair. Every token issued before it stops working at once, with no restart.
- **Not Built** -- no limit on login attempts, no registration, no password reset, and no admin site.

## The Pages And The Brand List

The main app renders the pages from its own data: the homepage, one brand, one review, and the brand list at `/brand/`. This asks for one of each:

```bash
for page in / /brand/ /brand/acme-insurance/ /review/return-policy-is-generous-with-caveats/; do
  curl -s -o /dev/null -w "GET $page %{http_code}\n" "http://localhost:8000$page"
done
```

```text
GET / 200
GET /brand/ 200
GET /brand/acme-insurance/ 200
GET /review/return-policy-is-generous-with-caveats/ 200
```

The brand list at <http://localhost:8000/brand/> is a React component. It is built into the `web` image and runs as part of the stack, so it has no development server of its own ([module spec 420, decision `420.17`](docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions); [evidence](docs/evidence/EVIDENCE__ca-wp-to-django--module-420--2026-12-14.md)). Its filter, sort, and page live in the address, so a reload, a shared link, and Back keep the view ([D19](docs/logs/LOG__ca-wp-to-django--decisions.md#d19-the-brand-list-keeps-its-state-in-the-url)).

The pages use the compiled stylesheet. Stored HTML is cleaned through an allow-list before it is shown, an address with capital letters redirects to the lower case one, and a WordPress address in any alphabet answers here too ([module spec 410](docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md); [evidence](docs/evidence/EVIDENCE__ca-wp-to-django--module-410--2026-12-14.md)).

The list's data comes from `GET /api/brands/`, 12 brands to a page, best rated first:

```bash
curl -s 'http://localhost:8000/api/brands/?industry=insurance&ordering=-review_count&page_size=5'
echo
```

| Parameter | Values | A value it cannot honor |
|-----------|--------|-------------------------|
| `page` | a page number, from `1` | `404` |
| `page_size` | a whole number from `1` to `100`; default `12` | `400`, naming `page_size`; also when it is given more than once |
| `industry` | an industry slug, repeatable; a brand matches any of them; a non-Latin slug as the word or as the API shows it | `400`, naming `industry` |
| `ordering` | `average_rating`, `-average_rating`, `review_count`, `-review_count`; default `-average_rating` | `400`, naming `ordering`; also when it is given more than once |

Each row holds `name`, `slug`, `industry`, `average_rating` (computed from the reviews, one decimal, `null` with no reviews), `review_count`, `headquarters` (an empty string when there is none), `short_description`, and `top_review`. Names and titles are plain text: what WordPress stores as `AT&amp;T` is `AT&T` here ([module spec 200](docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md)).

## Compile The SCSS

Django compiles the stylesheet. The command needs Docker and nothing else; Node.js and npm have no part in it:

```bash
docker compose --profile frontend run --rm --build frontend python manage.py compile_scss
```

```text
/frontend/scss/theme.scss -> /frontend/dist/theme.css
/frontend/scss/main.scss -> /frontend/dist/main.css
```

Both files land in `frontend/dist/` (built, not committed). An error in the SCSS makes the command fail and changes neither file. The `web` image runs the same command when it is built, so an error stops that build too.

The source tree in `frontend/scss/` has two layers, and one folder under both. `abstracts/` holds every color, length, and font, and the functions that read them. It prints no CSS, and each layer takes its values from it ([D41](docs/logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it)):

- **The Theme Layer** -- `base/`, `layout/`, `components/`, and `pages/`. It keeps the class names and the values of [`reference/theme.css`](reference/theme.css) and compiles alone, to `theme.css`. Put that file in place of the theme's stylesheet on the running WordPress site and no pixel moves: a test does this on nine pages at four widths.
- **The App Layer** -- `app/`, one partial for each block. Some are new: the filter, the sort control, the messages, and the outline that shows where the keyboard is. Others add to a block of the theme, such as a long word that wraps inside its card. A rule on one of the theme's own class names may not change what the theme sets there, and a test holds the list of them. The old templates also had inline styles, and each is now a class of its own, such as `.hero--compact`, with the same value the inline style had. `main.css` is the theme layer and then this one, and is what the site serves.

To add a component, add one partial to `app/` and one line to `app/_index.scss`. A color or a length comes from a function, and a name that does not exist stops the build. The steps are in [the tree's own README](frontend/scss/README.md), and the reasons are in [module spec 400](docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md).

## The Shared Auth Library

`shared/` holds `service-auth`, the Python package both Django services share: what a token holds, the code that checks an access token, the role check, and a thin adapter for Django REST Framework. Its tests run with Docker and nothing else, in two groups:

```bash
SHARED_AUTH_TARGET=core docker compose --profile shared-auth run --rm --build shared-auth-tests
SHARED_AUTH_TARGET=drf docker compose --profile shared-auth run --rm --build shared-auth-tests
```

```text
22 passed, 1 deselected
11 passed
```

The `core` group runs where Django is not installed. The `drf` group adds Django and Django REST Framework. Neither needs either Django project. The one test left out here runs these two commands itself, so it runs on your machine, under [Run The Checks](#run-the-checks).

### How A New Version Reaches Each Service

Four steps: raise the version in `shared/pyproject.toml`, change the exact `service-auth` pin in each service's requirements, rebuild both images, which install that version from the package's own build, and start both services again from the new images, because a running one keeps the old version. Here it is from `1.0.1` to `1.0.2`, ending with what each image now holds:

```bash
sed -i.bak 's/^version = "1.0.1"/version = "1.0.2"/' shared/pyproject.toml
sed -i.bak 's/^service-auth==1.0.1/service-auth==1.0.2/' authservice/requirements.txt
sed -i.bak 's/^service-auth\[drf\]==1.0.1/service-auth[drf]==1.0.2/' backend/requirements.txt
docker compose build web auth
docker compose up -d --wait web auth
docker compose run --rm -T --no-deps --entrypoint pip web show service-auth
docker compose run --rm -T --no-deps --entrypoint pip auth show service-auth
```

Both answers include this line:

```text
Version: 1.0.2
```

This was only an example, so put the version back before going on. The tests expect `1.0.1`:

```bash
mv shared/pyproject.toml.bak shared/pyproject.toml
mv authservice/requirements.txt.bak authservice/requirements.txt
mv backend/requirements.txt.bak backend/requirements.txt
docker compose build web auth
docker compose up -d --wait web auth
docker compose run --rm -T --no-deps --entrypoint pip web show service-auth
docker compose run --rm -T --no-deps --entrypoint pip auth show service-auth
```

Both answers include this line:

```text
Version: 1.0.1
```

- **Versions** -- semantic versioning, from `1.0.0` ([D29](docs/logs/LOG__ca-wp-to-django--decisions.md#d29-semantic-versioning-for-what-ships)). Every change to the package is a new version number: `pip` keeps old code under a number that did not move.
- **A Breaking Change Is Staged** -- one release reads both the old and the new token, the services move to it one at a time, and a later release drops the old one.
- **What Is Kept Out** -- signing and private keys, database models, settings, and anything only one service uses ([module spec 300](docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md)).

## Run The Checks

These need Python 3.13 and Node 24 on your machine, as well as Docker ([module spec 500, decision `500.13`](docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions)). The tests run on a stack of their own, started from `docker-compose.tests.yml` beside the working stack, the one Run Everything starts: its own project name, `ca-wp-to-django-tests`, so its own containers and volumes, and its own ports, `18000`, `18001`, `18080`, and `18081` ([issue #168](https://github.com/flavioespinoza/ca-wp-to-django/issues/168)). They empty that stack's catalog and accounts, never the working stack's. Leave `COMPOSE_PROJECT_NAME` unset in the shell that runs them: set, it would name the tests' stack too, and the two stacks would be one. The first run also downloads a large browser image, about `3.65 GB` ([what a first run downloads](docs/evidence/EVIDENCE__ca-wp-to-django--module-500--2026-12-14.md#what-a-first-run-downloads-and-how-long-it-takes)).

### Run The Proofs Yourself

This lints the code, starts the tests' stack, runs the tests of every module, `100` to `420`, against it, and stops it. The two `export` lines point `docker compose` and the tests at the tests' stack for the rest of the block, and the last line takes them back. The `docker pull` line fetches the browser image, and the `npm ci` line installs the Node packages inside it, because a fresh clone has neither:

```bash
python3.13 -m venv backend/.venv
backend/.venv/bin/pip install -q -r backend/requirements-dev.txt
python3.13 -m venv authservice/.venv
authservice/.venv/bin/pip install -q -r authservice/requirements-dev.txt
(cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .)
(cd authservice && .venv/bin/ruff check . && .venv/bin/ruff format --check .)
export COMPOSE_FILE=docker-compose.yml:docker-compose.tests.yml
export BASE_URL=http://localhost:18000 AUTH_URL=http://localhost:18001 WORDPRESS_URL=http://localhost:18080
docker compose up -d --build --wait
backend/.venv/bin/pytest backend/tests/acceptance --ignore=backend/tests/acceptance/test_i28_module_500.py
authservice/.venv/bin/pytest authservice/tests/acceptance
SHARED_AUTH_TARGET=core docker compose --profile shared-auth run --rm --build shared-auth-tests
SHARED_AUTH_TARGET=drf docker compose --profile shared-auth run --rm --build shared-auth-tests
backend/.venv/bin/pytest shared/tests/core/test_i35_module_300_readme.py
docker compose --profile frontend run --rm --build frontend python manage.py compile_scss
node --test frontend/tests/acceptance/test-i31-module-400-host.test.mjs
node --test frontend/tests/acceptance/test-i111-compile.test.mjs
FRONTEND_TARGET=test docker compose --profile frontend run --rm --build frontend
docker pull mcr.microsoft.com/playwright:v1.66.0-noble
docker compose --profile e2e run --rm -T --no-deps -e PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 playwright npm ci
node --test frontend/tests/unit/test-list-params.mjs
frontend/tests/acceptance/run-i29-e2e.sh
frontend/tests/acceptance/run-i116-e2e.sh
frontend/tests/acceptance/run-i111-e2e.sh
frontend/tests/acceptance/run-i186-e2e.sh
docker compose down
unset COMPOSE_FILE BASE_URL AUTH_URL WORDPRESS_URL
```

In order, the results include:

```text
All checks passed!
files already formatted
287 passed
64 passed
22 passed, 1 deselected
11 passed
1 passed
pass 2
pass 5
pass 16
pass 3
pass 4
pass 16
pass 6
pass 1
pass 8
pass 5
pass 10
pass 17
pass 1
pass 1
pass 3
pass 3
pass 3
pass 3
pass 2
pass 2
pass 2
pass 1
pass 21
```

`run-i116-e2e.sh` reads the watermark of [issue #116](https://github.com/flavioespinoza/ca-wp-to-django/issues/116) once for each of the three values of `ENVIRONMENT`. `run-i111-e2e.sh` compares our pages with the running WordPress site. Its five results are the layout fixes of [issue #106](https://github.com/flavioespinoza/ca-wp-to-django/issues/106), the stylesheet swap, our pages against WordPress, the filter and sort controls in three browser engines, and what a screen reader is offered for the stars. Every difference from WordPress that remains is listed [with its reason](docs/evidence/EVIDENCE__ca-wp-to-django--issue-111--2026-12-15.md#every-difference-that-remains). `run-i186-e2e.sh` plants a script in every text a page shows and checks in Chromium, Firefox, and WebKit that none of them runs ([issue #186](https://github.com/flavioespinoza/ca-wp-to-django/issues/186)).

The tests leave their own rows behind in the tests' stack only. The working stack, on ports `8000`, `8001`, and `8080`, is not touched: its catalog, accounts, and passwords are as they were, and nothing needs to be put back. The tests' stack keeps its volumes for the next run; `COMPOSE_FILE=docker-compose.yml:docker-compose.tests.yml docker compose down --volumes` removes them, and only them.

Each module was built tests first: its tests were committed while failing, before the code. For modules `100` to `420`, and for this module's own test, the evidence check confirms they were not changed after that commit, apart from nine recorded exceptions:

```bash
gate() {
  python3 scripts/trust-gates/check-evidence.py --repo . \
    --spec docs/specs/*module--$1-*.md --evidence docs/evidence/*module-$1--*.md \
    --red-commit "$2" --test-dir "$3" "${@:4}"
}
gate 100 02bbd7f backend/tests/acceptance/test_i19_module_100.py
gate 200 71525e4 backend/tests/acceptance/test_i26_module_200.py \
  --allow-seal-break "headquarters added to the brand row keys (issue #139)"
gate 210 f02a119 backend/tests/acceptance/test_i37_module_210.py \
  --allow-seal-break "headquarters added to the brand row keys (issue #139)"
gate 220 e490fc6 backend/tests/acceptance/test_i36_module_220.py
gate 300 8617cd0 shared/tests/core/test_i35_module_300_core.py \
  --allow-seal-break "the role check now runs through has_role; behavior unchanged; patch release per decision 300.12"
gate 300 8617cd0 shared/tests/core/test_i35_module_300_readme.py
gate 300 c01bbff shared/tests/core/test_i35_followup_claim_types.py
gate 300 c01bbff shared/tests/drf/test_i35_followup_claim_types_drf.py
gate 310 8de50ab authservice/tests/acceptance/test_i34_module_310.py
gate 320 3da7f10 authservice/tests/acceptance/test_i33_module_320.py \
  --allow-seal-break "the import maps five WordPress roles, author among them, so the test plants a role WordPress does not have (issue #180)"
gate 330 28956cd backend/tests/acceptance/test_i32_module_330.py \
  --allow-seal-break "the build around the test changed after it was sealed"
gate 400 363f35b frontend/tests/acceptance/test-i31-module-400-host.test.mjs
gate 400 363f35b frontend/tests/acceptance/test-i31-module-400-scss.test.mjs \
  --allow-seal-break "the theme's class names, its media query, and the Django compile (issue #111), then the watermark breakpoint (issue #116)"
gate 410 2352dfa backend/tests/acceptance/test_i30_module_410.py \
  --allow-seal-break "two lint and docstring lines, then the theme's class names (issue #111), then one more check (issue #129), then the watermark classes (issue #116), then the band and content classes (issue #161)"
gate 420 7ceec85 frontend/tests/acceptance/test-i29-module-420.mjs \
  --allow-seal-break "the theme's class names (issue #111), then four more checks (issue #129), then single-page pagination hiding (issue #118), then the watermark classes (issue #116), then the band and content classes (issue #161)"
gate 500 a331a7e backend/tests/acceptance/test_i28_module_500.py \
  --allow-seal-break "the upgrade example follows the library's patch release 1.0.1 (issue #162), then the test tells a block that runs it from a block that names it (issue #209)"
python3 scripts/trust-gates/check-docstrings.py
```

```text
evidence ok: 10/10 criteria verified
evidence ok: 24/24 criteria verified
evidence ok: 19/19 criteria verified
evidence ok: 25/25 criteria verified
evidence ok: 22/22 criteria verified
evidence ok: 22/22 criteria verified
evidence ok: 22/22 criteria verified
evidence ok: 22/22 criteria verified
evidence ok: 25/25 criteria verified
evidence ok: 19/19 criteria verified
evidence ok: 19/19 criteria verified
evidence ok: 16/16 criteria verified
evidence ok: 16/16 criteria verified
evidence ok: 34/34 criteria verified
evidence ok: 48/48 criteria verified
evidence ok: 17/17 criteria verified
docstrings ok: 183 files checked
```

The exceptions are modules 200, 210, 300, 320, 330, 400, 410, 420, and 500. Modules 200 and 210 added `headquarters` to the brand row keys for [issue #139](https://github.com/flavioespinoza/ca-wp-to-django/issues/139). Module 300's version test moved to `1.0.1` when the role check began to run through `has_role` ([issue #162](https://github.com/flavioespinoza/ca-wp-to-django/issues/162)), a patch release by decision `300.12`, and this module's upgrade example moved with it, from `1.0.1` to `1.0.2` ([evidence of module 300](docs/evidence/EVIDENCE__ca-wp-to-django--module-300--2026-12-14.md#the-seal-break)). This module's test also took the block above for the one that runs it, because the block names its file, and left it out; since [issue #209](https://github.com/flavioespinoza/ca-wp-to-django/issues/209) only a block that runs `pytest` on the file or its folder counts ([evidence of this module](docs/evidence/EVIDENCE__ca-wp-to-django--module-500--2026-12-14.md#which-block-runs-this-test)). Module 320's test of an unknown role planted `author`; the import gives an author an account since [issue #180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180), so the test plants `moderator`, a role WordPress does not have ([evidence of module 320](docs/evidence/EVIDENCE__ca-wp-to-django--module-320--2026-12-14.md#the-seal-break)). Module 330 had one change to a test after it was sealed. Modules 400, 410, and 420 read the stylesheet's class names, which [issue #111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111) changed, and later added the watermark breakpoint and classes for [issue #116](https://github.com/flavioespinoza/ca-wp-to-django/issues/116). Modules 410 and 420 gained assertions after #111 for [issue #129](https://github.com/flavioespinoza/ca-wp-to-django/issues/129), and module 420 moved its pagination check to the multi-page test when [issue #118](https://github.com/flavioespinoza/ca-wp-to-django/issues/118) hid single-page pagination. [Its evidence file](docs/evidence/EVIDENCE__ca-wp-to-django--issue-111--2026-12-15.md) lists every test that changed for #111 and #129, and why. This module's own tests and their red commit are in [its evidence file](docs/evidence/EVIDENCE__ca-wp-to-django--module-500--2026-12-14.md). What each command proves is in [How Each Criterion Is Proven](docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md#run-it-yourself).

### Code Documentation

Build a small reference site from the comments of the main files into `site/`, without modifying the app images. [`scripts/docs/shown-pages.json`](scripts/docs/shown-pages.json) lists the files that have a page:

```bash
docker compose run --rm docs
```

Published on GitHub Pages from `main` at <https://flavioespinoza.github.io/ca-wp-to-django/>.

### Test This Page

These sections have their own test. It stops your stack, makes a fresh clone, runs every command block above this one there, from The Django Rebuild down, removes only that clone's containers and volumes, and starts your stack again ([D33](docs/logs/LOG__ca-wp-to-django--decisions.md#d33-the-fresh-clone-test-removes-only-its-own-throwaway-project)):

```bash
backend/.venv/bin/pytest backend/tests/acceptance/test_i28_module_500.py
```

- **Other Addresses** -- `BASE_URL` (default `http://localhost:8000`), `AUTH_URL` (default `http://localhost:8001`), and `WORDPRESS_URL` (default `http://localhost:8080`) point the module tests elsewhere. The checks above set them, and `COMPOSE_FILE`, to the tests' stack; a test run without them uses the working stack, as before.
- **From A Git Worktree** -- the tests run `docker compose` from the repository root. The checks above need no project name, because `docker-compose.tests.yml` names the tests' stack. This page's own test stops the running stack: in a folder with another name and no `.env`, first set `COMPOSE_PROJECT_NAME` and `COMPOSE_ENV_FILES` to the running stack's for it alone.
- **Two Test Stacks At Once** -- `test_i126_architecture_010.py` publishes its own containers on ports `18135` and `18136`. Set `WEB_PORT` and `AUTH_PORT` for the second stack, or the two collide. `I115-AC6` saves while another process writes every few milliseconds, so a very busy machine can fail it: run it again alone.

## What Waits On The Company

Two things this build shows are for the company to decide. Neither reaches production until the company's leadership signs off:

- **The Rating Shown** -- each brand's rating is computed from its published reviews, not read from the stored WordPress `average_rating`. The two differ on four of five brands, so visitors would see different numbers ([D16](docs/logs/LOG__ca-wp-to-django--decisions.md#d16-the-derived-rating-is-built-and-waits-on-the-companys-sign-off); [spec 000, row `1.3`](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling)).
- **The Top Review** -- the review shown on each brand card is chosen by a proposed rule: the newest published review whose text has at least 200 characters, and, when none is that long, the same choice among all published reviews. Which review speaks for a brand is company policy, so the rule is a proposal ([D40](docs/logs/LOG__ca-wp-to-django--decisions.md#d40-the-top-review-rule-is-a-proposal-and-waits-on-the-companys-sign-off); [the audit, leadership policy ownership](docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-b); [spec 000, row `4.6`](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#4-api-contract)).

The data is the company's too. The import repairs nothing in it, so cleaning it is the company's call:

- **Odd Values** -- what the import cannot take is refused and named, and what it can take is stored as it came. One number is shortened: the old WordPress average, which no page shows, is kept with one decimal, so `4.25` loses a digit ([decision `220.11`](docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions)).
- **A Script In The Data** -- it is reported and stays as it came, and no page runs it ([D46](docs/logs/LOG__ca-wp-to-django--decisions.md#d46-a-script-in-the-companys-data-is-reported-not-changed-and-never-run); [what is looked for](docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data)).

## Decisions

### Modeling Decisions

- The rating is computed from reviews, never stored ([row `1.1`](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling)).
- Reviewers have no password or role ([row `1.4`](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling)).
- Kept WordPress fields are typed columns, not JSON ([row `2.2`](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#2-postmeta-strategy)).
- Source hashes make a re-run safe ([row `3.3`](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#3-migration-approach)).
- Accounts are created only, passwords reset ([rows `3.9` to `3.11`](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#3-migration-approach)).
- The main app checks RS256 tokens itself ([rows `7.2` and `7.5`](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#7-service-boundary)).

### With More Time

- Batch the import ([spec 220](docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#not-proven)).
- Limit logins; cap refresh chains; purge token rows ([spec 310](docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#not-proven)).
- Try another operating system ([spec 500](docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#not-proven)).
- Holes [6, 33, 47](docs/reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md#every-hole): stricter token types, faster deep pages, one unused subquery.

### Where I Went With The AI's Proposal

- **Ruff** -- in JavaScript I used ESLint, where you can always tell it to ignore a rule. In Python, on a contract, Ruff would not let us through, and I did not know Python well enough to see where the problem was. I spent a whole night on it, then said: Ruff is not going to let us through, so we follow its rules instead of working around them. That is why this repo runs Ruff and passes it ([D18](docs/logs/LOG__ca-wp-to-django--decisions.md#d18-ruff-is-the-gate-pytest-runs-the-tests)).
- **The token package** -- I would not hand-write auth. I would take a proven package and scrutinize it from the outside. I learned that the hard way: at WebShield I wrote an OpenID Connect authentication layer myself. I had never heard of OpenID Connect, read a lot of the spec, and was terrified. We were on Koa, not Express, so the common npm module did not fit, and the client wanted its own identity provider, so I had to roll my own. When a colleague finally moved us to Okta, its documentation made it easy. By then the hard way was done. So here the package does the token work, and our code is only what is ours: the keys, the claims, and the roles ([D30](docs/logs/LOG__ca-wp-to-django--decisions.md#d30-tokens-are-issued-with-the-ready-made-package-first)).
- **No stylesheet linter** -- we chose none for the SCSS ([D24](docs/logs/LOG__ca-wp-to-django--decisions.md#d24-front-end-checks-run-on-nodes-test-runner-and-postcss)). In JavaScript I love Prettier: one command and the file is formatted. In Python, Ruff's formatter (`ruff format`) does the same job here.

## How This Was Built

- The brief: [CHALLENGE.md](CHALLENGE.md), the only source of requirements ([D14](docs/logs/LOG__ca-wp-to-django--decisions.md#d14-challengemd-is-the-only-source-of-requirements)), and [the Architect's brief](docs/briefs/BRIEF__architect--ca-wp-to-django--2026-12-12.md).
- The audit: [Delta's Live-Fire Audit](docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md) of the WordPress site, before the build, and [Delta Live-Fire: Finished Build](docs/reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md), after it.
- The decisions: [the decision log](docs/logs/LOG__ca-wp-to-django--decisions.md), each entry with its proof.
- The changelog: [CHANGELOG.md](CHANGELOG.md), what was added, changed, fixed, and removed, and which commit still holds each removed file.
- The specs: [the canonical spec](docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md) and one spec per module in [`docs/specs/`](docs/specs/), built in the order of [the build timeline](docs/DOC__ca-wp-to-django--build-timeline.md).
- The proof: one evidence file for each of the first twelve modules in [`docs/evidence/`](docs/evidence/) (modules `230` and `510` have none yet), and [How Each Criterion Is Proven](docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md).
- The Gemini log: [how Gemini models were used on the project, what was checked, and where each answer went](docs/gemini/README.md).
- The method: [how it improved during the build](docs/DOC__ca-wp-to-django--how-the-method-improved.md).
