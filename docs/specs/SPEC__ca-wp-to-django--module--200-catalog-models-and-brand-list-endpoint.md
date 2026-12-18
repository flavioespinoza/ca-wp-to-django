# SPEC: Module -- 200 Catalog Models And Brand List Endpoint

**File:** `docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md`

v10 | Fri Dec 18 2026 - 01:54 AM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--module--100-main-app-skeleton.md`

---

## Summary

The four models of the catalog (industry, reviewer, brand, review) and the one read endpoint that shows them: `GET /api/brands/`, with pages, an industry filter, and two sorts. The two ship together because a model has no surface a test can reach from outside; every rule about the data is proved here through the endpoint. This is where the first decision `CHALLENGE.md` asks about is answered in code: the rating a caller reads is computed from the reviews, never stored.

## Goals

- **`A`**: `A Clean Relational Model` -- four tables with real keys and constraints, in place of the WordPress post and postmeta shape ([spec 000, rows `1.4` to `1.12`][s000-1], [rows `2.1` to `2.3`][s000-2]).
- **`B`**: `The Brand List Contract` -- `GET /api/brands/` answers exactly as [spec 000, rows `4.1` to `4.5`][s000-4] say, with nothing left to a framework default.
- **`C`**: `A Derived Rating That Sorts Correctly` -- the average and the count come from the reviews in one query, and a brand with no reviews never sorts above a rated one.
- **`D`**: `Loud Mistakes` -- a known parameter with a value the API cannot honor answers `400`; it is never quietly dropped.

## Non-Goals

- **`A`**: `The Top Review` -- the `top_review` field of a row is added by module `210`. Until then a row does not have that key.
- **`B`**: `The Import` -- module `220`. Here the tests plant their own rows.
- **`C`**: `The Write Endpoint` -- module `330`. This module answers `405` to every write.
- **`D`**: `Pages` -- module `410`.
- **`E`**: `Unpublishing` -- there is no status column. Only published posts are imported ([spec 000, row `1.10`][s000-1]), so every row here is published. Hiding a row is a new column and a new decision.

## Decisions

| Decision | Value |
|----------|-------|
| `200.1` Where the code lives | One Django app, `backend/catalog/`: models, one committed migration, the serializer, the filter, the pagination class, the view, and its route. Reason: [spec 000, row `0.3`][s000-0]. |
| `200.2` New packages | Two direct packages are added to `backend/requirements.txt`: `djangorestframework==3.18.3` and `django-filter==26.2`. Every package they bring in is pinned in the same file. Reason: [D10][d10], [spec 000, rows `0.2` and `4.1`][s000-4], [finding `T`][f-t]. |
| `200.3` No accounts in the main app | `django.contrib.auth` is not installed, so the main database has no user table, no password, and no role. Django REST Framework is told so: no authentication classes and no unauthenticated user class. Reason: [spec 000, row `7.1`][s000-7], [finding `S`][f-s]. |
| `200.4` The models | Industry, Reviewer, Brand, and Review, with the fields and constraints in the Design section. Those names are a contract: the import and the tests write to them. Reason: [spec 000, rows `1.4` to `1.12`][s000-1], [findings `B`][f-b], [`C`][f-c], [`D`][f-d], [`H`][f-h], [`N`][f-n]. |
| `200.5` JSON only | The endpoint renders JSON and nothing else. The framework's browsable page is off: it needs static files this app does not serve. Reason: [finding `T`][f-t]. |
| `200.6` Pages | `page` and `page_size`. The default page size is 12. `page_size` must be a whole number from 1 to 100; anything else answers `400`. A `page` that does not exist answers `404`. Reason: [D7][d7], [finding `U`][f-u]. |
| `200.7` Filter | `industry=<slug>`, repeatable; a brand matches when its industry is any of them. An unknown slug answers `400`. An empty value is treated as no filter. Reason: [finding `AA`][f-aa]. |
| `200.8` Sort | `ordering` takes one of `average_rating`, `-average_rating`, `review_count`, `-review_count`. With no `ordering` the list is sorted as `-average_rating`. Every sort ends in the record id, ascending. A null average sorts last in both directions. Reason: [finding `W`][f-w], [finding `X`][f-x]. |
| `200.9` An unknown `ordering` answers `400` | The framework's default drops an unknown sort field and answers `200` in some other order, with no sign that the request was not honored. A caller that asked for one order and silently got another has a bug it cannot see. The page's own component sends only the four known values, so a `400` can only mean a mistake, and a mistake should be loud. Reason: [finding `U`][f-u], [finding `AB`][f-ab]. |
| `200.10` Unknown parameter names | Ignored. Proxies and browsers add parameters of their own, and refusing them would break callers that did nothing wrong. Only the known parameters are checked. The framework reads one more name on its own, `format`, and answers `404` for a value it does not know, so that override is turned off (`URL_FORMAT_OVERRIDE` is `None`). Reason: [finding `AA`][f-aa], [issue #183][i183]. |
| `200.11` A row | Seven keys: `name`, `slug`, `industry` (an object with `name` and `slug`), `average_rating`, `review_count`, `headquarters` (text, empty string when the brand has none, read from the brand row already fetched), `short_description`. Module `210` adds an eighth, `top_review`. A row holds no other key: no WordPress id, no stored rating, no timestamps, and no other field changes. Numbers are JSON numbers. Reason: [finding `AC`][f-ac], [finding `AB`][f-ab], [issue #139][i139]. |
| `200.10` Unknown parameter names | Ignored. Proxies and browsers add parameters of their own, and refusing them would break callers that did nothing wrong. Only the three known parameters are checked. Reason: [finding `AA`][f-aa]. |
| `200.11` A row | Seven keys: `name`, `slug`, `industry` (an object with `name` and `slug`), `average_rating`, `review_count`, `headquarters` (text, empty string when the brand has none, read from the brand row already fetched), `short_description`. Module `210` adds an eighth, `top_review`. A row holds no other key: no WordPress id, no stored rating, no timestamps, and no other field changes. Numbers are JSON numbers. `name`, `headquarters`, the industry's `name`, and the `title` and `reviewer_name` of `top_review` are plain text: an entity WordPress stored is decoded once, as on the pages ([module spec 410](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions), decision `410.9`). Reason: [finding `AC`][f-ac], [finding `AB`][f-ab], [issue #139][i139], [issue #182](https://github.com/flavioespinoza/ca-wp-to-django/issues/182). |
| `200.12` Rounding | `average_rating` is rounded to one decimal in the database, halves away from zero, so 3.25 reads `3.3`. Sorting uses the unrounded average. Reason: [finding `A`][f-a]. |
| `200.13` One query for the rows | The average and the count are computed in the same query that fetches the page, with one more query for the total. No query runs per brand. Reason: [finding `Z`][f-z], [Not Required, item `D`][not-required]. |
| `200.14` How tests plant rows | A test empties the catalog with `manage.py flush` and loads its rows with `manage.py loaddata --format=json -`, both run inside the `web` container, with the rows sent on standard input. Reason: [module spec 100, Rule B][s100-rules]. |
| `200.15` One value each | `ordering` or `page_size` given more than once answers `400` naming the parameter, even when every copy is valid. The framework reads the last copy only, so a bad first copy passed unseen and the list answered `200`. `industry` stays repeatable (decision `200.7`), and `page` is read as before. Reason: [finding `U`][f-u], [issue #172][i172]. |
| `200.16` A non-Latin industry | `industry` takes a non-Latin slug as the word itself, which is what an address holds once it is decoded, and as the slug a row shows, which WordPress stores percent-encoded. Both name the same stored industry; any other word answers `400`. Reason: [module spec 410, decision `410.19`](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions), [issue #177][i177]. |
| `200.17` The bodies are not read | The list leaves `body_html` and `body_text` of a brand out of its query: no row shows them, and they are the longest columns. Reason: [finding `Z`][f-z], [issue #177][i177]. |
| `200.18` Errors outside the view | A `500`, and a `400` the framework raises itself (an unknown host, a body over the size limit), are JSON for every address under `/api/`, with one fixed text each. The framework's own handlers answer HTML, which a JSON client cannot read. Pages keep the HTML. Reason: [issue #183][i183]. |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### The Models

Every model lives in the app `catalog`. Every text field that the table marks "may be empty" stores an empty string, never null.

| Model | Field | Rule |
|-------|-------|------|
| `Industry` | `wp_term_id` | whole number, unique, may be null (empty on rows made in Django; [module spec 230][s230]) |
| | `name` | text, at most 200 characters |
| | `slug` | slug, at most 200 characters, unique |
| `Reviewer` | `wp_user_id` | whole number, unique, may be null (empty on rows made in Django; [module spec 230][s230]) |
| | `display_name` | text, at most 200 characters |
| `Brand` | `wp_post_id` | whole number, unique, may be null (empty on rows made in Django; [module spec 230][s230]) |
| | `name` | text, at most 255 characters |
| | `slug` | slug, at most 200 characters, unique |
| | `industry` | foreign key to `Industry`, required; an industry in use cannot be deleted |
| | `body_html` | text; the body as WordPress stored it |
| | `body_text` | text; the same body with the tags removed |
| | `short_description` | text, at most 500 characters |
| | `website_url` | URL, at most 500 characters, may be empty |
| | `founded_year` | small whole number, may be null |
| | `headquarters` | text, at most 200 characters, may be empty |
| | `wp_average_rating` | decimal with one decimal place, may be null; never shown, never sorted on |
| | `seo_title` | text, at most 255 characters, may be empty |
| | `seo_description` | text, may be empty |
| | `published_at` | date and time, with time zone |
| | `created_at`, `updated_at` | date and time; set when the row is created, and on every save |
| `Review` | `wp_post_id` | whole number, unique, may be null (empty on rows made in Django; [module spec 230][s230]) |
| | `brand` | foreign key to `Brand`, required; deleting a brand deletes its reviews |
| | `reviewer` | foreign key to `Reviewer`, required; a reviewer with reviews cannot be deleted |
| | `title` | text, at most 255 characters |
| | `slug` | slug, at most 200 characters, unique |
| | `body_html`, `body_text` | as on `Brand` |
| | `rating` | whole number, with a database check that it is from 1 to 5 |
| | `reviewer_name` | text, at most 200 characters; the byline as WordPress stored it |
| | `reviewer_location` | text, at most 200 characters, may be empty |
| | `published_at` | date and time, with time zone |
| | `created_at`, `updated_at` | as on `Brand` |

- **`A`**: `No Pair Constraint` -- there MUST NOT be a uniqueness rule on a review's brand and reviewer together ([finding `B`][f-b]).
- **`B`**: `Slugs Are Stored, Not Built` -- no model MAY derive a slug from a name or title on save ([finding `E`][f-e]).
- **`C`**: `The Migration Is Committed` -- `backend/catalog/migrations/0001_initial.py` MUST be in the repository and in the image ([finding `BB`][f-bb]).

### Contract

- **`A`**: `The Envelope` -- `GET /api/brands/` MUST answer `200` with a JSON object holding `count` (all brands that match the filter), `next` and `previous` (a URL or null), and `results` (the rows of this page).
- **`B`**: `A Row` -- each row MUST hold the seven keys of decision `200.11`, MAY hold `top_review`, and MUST NOT hold any other key. `average_rating` MUST be a JSON number with at most one decimal, or null when the brand has no reviews. `review_count` MUST be a JSON whole number. `headquarters` MUST be a JSON string, empty (`""`) when the brand has none.
- **`C`**: `Sorting` -- the list MUST be sorted as decision `200.8` says. The sort MUST use the unrounded average.
- **`D`**: `Errors` -- a `400` MUST carry a JSON object with a key named for the parameter at fault (`ordering`, `industry`, or `page_size`). A `404` for a missing page MUST carry `{"detail": "Invalid page."}`. A `400` the framework raises before the view MUST carry `{"detail": "Bad request."}`, and a `500` MUST carry `{"detail": "Server error."}` and nothing about the error.
- **`E`**: `Methods` -- the endpoint MUST accept `GET`, `HEAD`, and `OPTIONS` only. Any other method MUST get `405`.
- **`F`**: `Open To All` -- the endpoint MUST answer without a token and MUST NOT set a cookie.

### One Row, As A Caller Sees It

```txt
{
  "name": "Acme Insurance Co.",
  "slug": "acme-insurance",
  "industry": {"name": "Insurance", "slug": "insurance"},
  "average_rating": 3.9,
  "review_count": 12,
  "headquarters": "Hartford, CT",
  "short_description": "Acme Insurance is a long-running general-lines insurer ..."
}
```

### Planting Rows In A Test

```txt
docker compose exec -T web python manage.py flush --noinput
docker compose exec -T web python manage.py loaddata --format=json -   < rows on standard input

[{"model": "catalog.industry", "pk": 1, "fields": {"wp_term_id": 2, "name": "Insurance", "slug": "insurance"}}, ...]
```

### Option B

Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is written in the evidence file with what failed ([D25](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d25-every-spec-names-an-option-b-starting-with-spec-400)). Django REST Framework 3.18.3 and django-filter 26.2 were read at their tags and have not yet run in this repository.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| The framework with no accounts (decision `200.3`) | Django REST Framework, told it has no authentication classes and no user class | the build stops and reports, as build rule `D` says. The fallback the lead then decides on is the same endpoint written as plain Django views that return JSON, with the same contract and the same criteria | the framework cannot serve the endpoint unless `django.contrib.auth` is installed, or does not run on Django 6.1.4 |
| The industry filter (decision `200.7`) | a filter class from django-filter | the filter written in the view: read every `industry` value, check each against the stored slugs, answer `400` for one that is unknown | django-filter does not install or load on Django 6.1.4, or cannot both take a repeated value and refuse an unknown one |
| Refusing an unknown `ordering` (decision `200.9`) | the framework's ordering filter, extended so it answers `400` where the stock one drops the value | the sort read and checked in the view, against the four allowed values | the stock filter cannot be made to refuse a value without copying its inner code |
| Refusing a bad `page_size` (decision `200.6`) | the framework's page-number pagination, extended so a size that is not a whole number from 1 to 100 answers `400` | the pages cut in the view with Django's own paginator, with the same envelope and the same `404` body | the stock class cannot be made to refuse a size without copying its inner code |
| Rounding in the database (decision `200.12`) | the ORM's rounding of the average, to one decimal | the average cast to a decimal in the query before it is rounded | `I26-AC6` reads `3.2`, or PostgreSQL refuses the call |
| Planting rows in a test (decision `200.14`) | `loaddata --format=json -`, with the rows on standard input through `docker compose exec -T` | the rows written to a file inside the `web` container and loaded by its path | the command does not read standard input through `docker compose exec -T` |

- **`A`**: `The First Row Is The Lead's To Take` -- module `330` and the shared library's adapter lean on the same framework, so leaving it is a change to spec 000 and not a choice for one build. `CHALLENGE.md` line 58 allows it: "Stack choice (DRF, Django Ninja, plain views returning JSON) is yours."
- **`B`**: `If The Filter Falls Back` -- django-filter is not added, and decision `200.2` is corrected in a new version of this spec after the build.
- **`C`**: `The Planted Faults Still Apply` -- where a fallback replaces a framework class, a fault worded as "the framework's default" is planted as the same behavior in the code that replaced it, and the evidence file says so.
- **`D`**: `Later Modules Plant Rows The Same Way` -- modules `210`, `330`, `410`, and `420` plant rows as this module does. If the last row falls back here, they follow it.

### Files

```txt
backend/
  requirements.txt         two direct packages added, with what they bring in
  config/settings.py       catalog, rest_framework, django_filters installed; the framework settings
  config/urls.py           one route added: api/brands/
  catalog/
    __init__.py
    apps.py
    models.py
    migrations/0001_initial.py
    serializers.py
    filters.py
    pagination.py
    views.py
    urls.py
  tests/acceptance/test_i26_module_200.py
  Dockerfile, Dockerfile.dockerignore   catalog/ let into the image
docs/evidence/             the evidence file for this module's build
```

### Rules For The Build

The eight rules of [module spec 100][s100-rules] hold here unchanged: tests first and sealed, tests from outside, test names carry the criterion, every fault planted, doc comments with a `See:` line, tags confirmed before pinning, shipped files, and no secret. These are added.

- **`A`**: `Prior Proofs First` -- before any test is written, the probes named in each criterion's Prior proof are asked for. Where a usable probe comes back, the test MUST be a port of it: same check, this spec's URL and field names. Where none comes back, the test is new. The evidence table MUST say which, in a Source column.
- **`B`**: `The Criterion Wins` -- when a ported probe and a criterion disagree, the probe is adapted. If the criterion itself looks wrong, the build stops and reports; it MUST NOT change a criterion.
- **`C`**: `Module 100 Stays Green` -- the eight sealed tests of module 100 MUST still pass, unchanged.
- **`D`**: `If The Framework Needs Accounts` -- if Django REST Framework 3.18.3 cannot serve this endpoint without `django.contrib.auth` installed, the build stops and reports. It MUST NOT install it to get past the problem.
- **`E`**: `Tests Empty The Catalog` -- every test starts by emptying the catalog, so the suite MUST NOT be run against a database whose rows matter. The README says so.

## Acceptance Criteria

Each Given starts from an empty catalog. "Rated N" means the brand's reviews average N.

- **`I26-AC1`**: Given an empty catalog, When `GET /api/brands/` is called, Then the status is `200` and the body is `{"count": 0, "next": null, "previous": null, "results": []}`. Planted fault: no pagination class is set, so the body is a bare list. Prior proof: finding `T` (run 4 F50; run 5 F40; run 9 B14, N01).
- **`I26-AC2`**: Given one brand whose `wp_average_rating` is 4.2 and whose twelve reviews add up to 47, When the list is read, Then its row has `average_rating` equal to `3.9` and `review_count` equal to `12`. Planted fault: the row returns the stored `wp_average_rating`. Prior proof: finding `A` (run 1 N01; run 4 F11; run 5 F19; run 6 F02; run 7 S01, S02).
- **`I26-AC3`**: Given one brand with one review, When the list is read, Then its row has the keys `name`, `slug`, `industry`, `average_rating`, `review_count`, `headquarters`, and `short_description`, has no other key except `top_review`, and `industry` is an object with exactly the keys `name` and `slug`. Planted fault: the serializer exposes every model field. Prior proof: finding `AB` (run 4 F52; run 9 B11).
- **`I26-AC4`**: Given one brand with one review rated 4, When the raw body is read, Then `average_rating` appears as the JSON number `4.0` and not as a quoted string. Planted fault: the average is rendered as a decimal string, the framework's default. Prior proof: finding `AC` (run 4 F57; run 5 F08; run 6 F30 in part; run 7 S28).
- **`I26-AC5`**: Given one brand with no reviews, When the list is read, Then its row has `average_rating` equal to null and `review_count` equal to `0`. Planted fault: a missing average is replaced with zero. Prior proof: finding `X` (run 4 F53; run 5 F41; run 6 F29; run 7 D24; run 9 B03).
- **`I26-AC6`**: Given one brand whose four reviews are rated 3, 3, 3, and 4, When the list is read, Then `average_rating` is `3.3`. Planted fault: the average is rounded in Python with `round()`, which gives `3.2`. Prior proof: none.
- **`I26-AC7`**: Given a brand with id 1 rated 3.0 and a brand with id 2 rated 4.0, When the list is read with no `ordering`, Then the brand rated 4.0 comes first. Planted fault: the view sets no default ordering. Prior proof: finding `T` (run 4 F50; run 5 F40; run 9 B14, N01).
- **`I26-AC8`**: Given brands rated 4.0 and 3.0 and one brand with no reviews, When the list is read with `ordering=-average_rating`, Then the order is the brand rated 4.0, the brand rated 3.0, then the unrated brand. Planted fault: the sort does not put nulls last, so the unrated brand comes first. Prior proof: finding `X` (run 4 F53; run 5 F41; run 6 F29; run 7 D24; run 9 B03).
- **`I26-AC9`**: Given a brand with id 1 that has one review rated 5 and a brand with id 2 that has three reviews rated 3, When the list is read with `ordering=-review_count`, Then the brand with three reviews comes first. Planted fault: the `ordering` parameter is not wired to the view, so the default order is returned. Prior proof: finding `T` (run 4 F50; run 5 F40; run 9 B14, N01).
- **`I26-AC10`**: Given twenty brands, each with one review rated 4, loaded from the highest id to the lowest, When the list is read twice with `ordering=-review_count&page_size=20`, Then both answers list the brands by id from lowest to highest. Planted fault: the id tie-breaker is removed. Prior proof: finding `W` (run 4 F54a; run 5 F42; run 6 F28 in part; run 9 B10 in part).
- **`I26-AC11`**: Given one brand, When the list is read with `ordering=name`, Then the status is `400` and the JSON body has the key `ordering`. Planted fault: the framework's default, which drops an unknown sort field and answers `200`. Prior proof: finding `U` (run 4 F51; run 5 F09; run 6 F26; run 7 S25, S26; run 9 B06, N02).
- **`I26-AC12`**: Given one brand in each of the industries `insurance`, `telecom`, and `finance`, When the list is read with `industry=insurance`, Then `count` is `1` and the one row's industry slug is `insurance`. Planted fault: no filter is wired to the view, so all three come back. Prior proof: finding `AA` (run 5 F10; run 6 F27; run 9 B13, N04 to N06).
- **`I26-AC13`**: Given the same three brands, When the list is read with `industry=insurance&industry=telecom`, Then `count` is `2` and no row's industry slug is `finance`. Planted fault: only the last repeated value is used. Prior proof: finding `AA` (run 5 F10; run 6 F27; run 9 B13, N04 to N06).
- **`I26-AC14`**: Given one brand in `insurance`, When the list is read with `industry=no-such-industry`, Then the status is `400` and the JSON body has the key `industry`. Planted fault: an unknown slug answers `200` with no rows. Prior proof: finding `AA` (run 5 F10; run 6 F27; run 9 B13, N04 to N06).
- **`I26-AC15`**: Given thirteen brands, When the list is read with no parameters, Then `count` is `13`, `results` holds 12 rows, `previous` is null, and `next` contains `page=2`. Planted fault: the page size is set to 20, so all thirteen come back. Prior proof: finding `U` (run 4 F51; run 5 F09; run 6 F26; run 7 S25, S26; run 9 B06, N02).
- **`I26-AC16`**: Given thirteen brands, When the list is read with `page=3`, Then the status is `404` and the body is `{"detail": "Invalid page."}`. Planted fault: limit and offset paging is used, which ignores `page` and answers `200`. Prior proof: finding `U` (run 4 F51; run 5 F09; run 6 F26; run 7 S25, S26; run 9 B06, N02).
- **`I26-AC17`**: Given thirteen brands, When the list is read with `page_size=5`, Then `results` holds 5 rows and `count` is `13`. Planted fault: `page_size` is not wired, so 12 rows come back. Prior proof: finding `U` (run 4 F51; run 5 F09; run 6 F26; run 7 S25, S26; run 9 B06, N02).
- **`I26-AC18`**: Given one brand, When the list is read with `page_size=abc`, Then the status is `400` and the JSON body has the key `page_size`. Planted fault: the framework's default, which falls back to the default size and answers `200`. Prior proof: finding `U` (run 4 F51; run 5 F09; run 6 F26; run 7 S25, S26; run 9 B06, N02).
- **`I26-AC19`**: Given one brand whose slug is 51 characters long, When the list is read, Then its row's `slug` is those same 51 characters. Planted fault: the slug field keeps the framework's default length of 50, so the brand cannot be loaded. Prior proof: finding `D` (run 1 N03; run 4 F20; run 5 F17; run 6 F10; run 7 D05).
- **`I26-AC20`**: Given one brand with no reviews, and one review rated 9 that a test tries to load for it, When the list is read, Then the brand's `review_count` is `0`. Planted fault: the check on `rating` is left out, so the review loads. Prior proof: finding `N` (run 1 N02 in part; run 4 F37; run 5 F38; run 6 F22, F23; run 7 S08, S09, D11, D12).
- **`I26-AC21`**: Given one brand and one reviewer, with two reviews by that reviewer for that brand, When the list is read, Then the brand's `review_count` is `2`. Planted fault: a uniqueness rule on brand and reviewer together, so the second review cannot be loaded. Prior proof: finding `B` (run 1 N06; run 4 F16; run 7 S06, D17).
- **`I26-AC22`**: Given one brand, When `POST /api/brands/` is called with a JSON body, Then the status is `405`. Planted fault: the view also allows creating a brand. Prior proof: none.
- **`I139-AC1`**: Given one brand with `headquarters` set to `"Hartford, CT"` and a second brand with `headquarters` empty, When `GET /api/brands/` is read, Then the first row carries `"headquarters": "Hartford, CT"`, the second row carries `"headquarters": ""`, and no other key in either row changes. Planted fault: `headquarters` is omitted from the brand serializer or returned as null instead of an empty string. Prior proof: none.
- **`I139-AC2`**: Given five brands with reviews in the catalog, When `GET /api/brands/` is read, Then the endpoint executes the same number of SQL queries as before `headquarters` was added (reading `headquarters` from the brand row already fetched, with no per-brand query). Planted fault: the serializer issues an extra database query per brand to read `headquarters`. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 36 |
| `runtime_seconds_max` | 180 |

- **`A`**: `Where The Numbers Come From` -- 24 criteria (22 from `I26` plus `I139-AC1` and `I139-AC2`), with half again as headroom, rounded up (`ceil(24 * 1.5)`), gives 36 tests. The run time is an estimate, not a measurement: 5 seconds a test, for tests that plant rows with two commands in the `web` container and read the answer over HTTP, is 180 seconds (already a multiple of 30). Only module 100 has been timed, at about 1.8 seconds a test. Both numbers are tuned in a new version of this spec after this module is built. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `One Query For The Rows` -- decision `200.13` cannot be seen from outside. The build shows it with the SQL the endpoint ran for one request, pasted into the evidence file.
- **`B`**: `No User Table` -- decision `200.3` is shown by the list of tables in `web-db`, pasted into the evidence file, not by a criterion.
- **`C`**: `The Tie-Breaker's Fault Is Caught By Circumstance` -- in `I26-AC10` the planted fault shows up because rows loaded from the highest id to the lowest sit on disk in that order. PostgreSQL promises no order without a tie-breaker, so a different version could by chance return them by id and hide the fault.
- **`D`**: `Fields No Row Shows` -- `reviewer_location`, `reviewer_name`, `body_html`, `body_text`, `website_url`, `founded_year`, the two SEO fields, and `published_at` exist in the models and are not in a row. Their rules are proved where they first appear: the import (`220`) and the pages (`410`).
- **`E`**: `A Second Join` -- an average and a count over one relation are right; a second to-many join would multiply them ([finding `Z`][f-z]). This module has one such join. Module `210` adds the top review and has to show the numbers still hold.
- **`F`**: `Ascending Order With Nulls` -- nulls last on `ordering=average_rating` is PostgreSQL's own default, so no honest fault breaks it and no criterion holds it.
- **`G`**: `Parameters That Are Ignored Or Empty` -- decision `200.10` and the empty `industry` value in decision `200.7` are stated, not held by a criterion.
- **`H`**: `Speed At Scale` -- nothing here measures the list with many brands. The 100 times plan belongs to module `220`.

## Alternatives Considered

- **`A`**: `Drop An Unknown Sort Quietly` -- the framework's default, and one fewer class to write. Rejected in decision `200.9`: it answers a request it did not honor as if it had.
- **`B`**: `Cap A Large Page Size Quietly` -- the framework can cut `page_size=500` down to 100 and answer `200`. Rejected for the same reason, so that one rule covers all three parameters: a value the API cannot honor exactly answers `400`.
- **`C`**: `A Status Column` -- rejected under Non-Goals, item `E`: it would be a column with one value and no test.
- **`D`**: `A Test-Only Endpoint For Planting Rows` -- rejected: it would ship a write path into the app to serve its tests. The two management commands already exist.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: four models, the brand list contract, fourteen decisions, twenty-two criteria with planted faults and prior proofs. |
| Dec 13 2026 | v2 | The one unresolved question is closed: the spec method page now names the Prior proof field (its v2). Status is Active. No decision and no criterion changed. |
| Dec 13 2026 | v3 | Decision `200.11`, Contract item `B`, and `I26-AC3` now let a row carry `top_review`, which module `210` adds. As first written, the test for the row's keys would have failed the day module 210 was built. Its planted fault and prior proof are unchanged. Nothing is built yet, so no sealed test is touched. |
| Dec 13 2026 | v4 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 33 tests, and at most 180 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 13 2026 | v5 | Added an Option B section, which this spec did not have because it was written before D25: six rows, for the framework with no accounts, the industry filter, the two refusals, the rounding, and how tests plant rows. No decision, no criterion, no build rule, and no budget number changed. |
| Dec 15 2026 | v6 | Updated for [issue #139][i139]: decision `200.11`, Contract item `B`, the example row, `I26-AC3`, and `Not Proven` item `D` now include `headquarters` (text, empty string when none, read from the already-fetched brand row with no other field changed); added `I139-AC1` and `I139-AC2` (24 criteria total) and updated Budget to 36 tests and 180 seconds (estimate). |
| Dec 17 2026 | v7 | Added decision `200.15` for [issue #172][i172]: `ordering` or `page_size` given more than once answers `400`. Its tests are in `backend/tests/acceptance/test_i172_repeated_parameters.py`. No criterion, no sealed test, and no budget number changed. |
| Dec 17 2026 | v8 | [Issue #177][i177]: added decisions `200.16` (a non-Latin industry slug) and `200.17` (the list does not read the brand bodies). The tests are in `backend/tests/acceptance/test_i177_page_and_write_routes.py`. No criterion, no sealed test, and no budget number changed. |
| Dec 17 2026 | v7 | For [issue #183][i183]: decision `200.10` now covers `format`, new decision `200.18` and Contract item `D` make the `400` and `500` raised outside the view JSON. Tests `I183-AC4`, `I183-AC5`, and `I183-AC8` in `backend/tests/acceptance/test_i183_server_plumbing.py`. No criterion and no budget number changed. |
| Dec 18 2026 | v7 | Decision `200.11`: a name or title WordPress stored entity-encoded is decoded in the answer, and the stored value is not changed ([issue #182](https://github.com/flavioespinoza/ca-wp-to-django/issues/182)). No key, no criterion, and no budget number changed. |

[i177]: https://github.com/flavioespinoza/ca-wp-to-django/issues/177
[s000-0]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#0-across-the-whole-build
[s000-1]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling
[s000-2]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#2-postmeta-strategy
[s000-4]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#4-api-contract
[s000-7]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#7-service-boundary
[s100-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
[not-required]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
[f-a]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-a
[f-b]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-b
[f-c]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-c
[f-d]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-d
[f-e]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-e
[f-h]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-h
[f-n]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
[f-s]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-s
[f-t]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-t
[f-u]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u
[f-w]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-w
[f-x]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-x
[f-z]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-z
[f-aa]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aa
[f-ab]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ab
[f-ac]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ac
[i139]: https://github.com/flavioespinoza/ca-wp-to-django/issues/139
[i172]: https://github.com/flavioespinoza/ca-wp-to-django/issues/172
[f-bb]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
[d7]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d7-page-numbers-for-the-brand-listing
[d10]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d10-the-versions-are-the-ones-delta-proved
[s230]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#decisions
[i183]: https://github.com/flavioespinoza/ca-wp-to-django/issues/183
