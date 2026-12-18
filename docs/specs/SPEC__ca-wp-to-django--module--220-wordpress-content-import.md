# SPEC: Module -- 220 WordPress Content Import

**File:** `docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md`

v11 | Fri Dec 18 2026 - 09:19 AM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md`

---

## Summary

One command, `manage.py import_wordpress`, that reads the published brands, reviews, industries, and review authors straight from the WordPress database and writes them into the catalog. It answers the third decision `CHALLENGE.md` asks about: why this approach, how it is re-run safely, and how it would scale. A second run changes nothing. A bad row is reported and the run carries on. A field Django owns is never overwritten. The source is only ever read.

## Goals

- **`A`**: `Everything Published, Exactly As Stored` -- 5 industries, 8 reviewers, 5 brands, and 60 reviews, with their slugs, dates, and bodies as WordPress stored them ([findings `D`][f-d], [`E`][f-e], [`F`][f-f], [`I`][f-i]).
- **`B`**: `Safe To Run Again` -- a second run writes nothing and moves no timestamp ([finding `J`][f-j]).
- **`C`**: `One Bad Row Is One Bad Row` -- it is named, with its reason, and the rest is imported ([finding `N`][f-n]).
- **`D`**: `Django Keeps What Is Django's` -- an edit made in Django survives every later import ([finding `K`][f-k], [D11][d11]).
- **`E`**: `The First Proof Carried Over From The Audit` -- the audit's own probe of the stored rating against the reviews runs here, on the reader's machine, against the reader's data ([Open Items][open-items], item `G`).

## Non-Goals

- **`A`**: `Accounts` -- the `wp_users` accounts, their passwords, and their roles are imported by the auth service, in module `320`. This module reads `wp_users` only for the display names of review authors.
- **`B`**: `A Standing Sync` -- there is one cut-over. The import is switched off at go-live ([D11][d11]).
- **`C`**: `The Batch Path` -- the plan for 100 times the data is written in the Design section and not built ([spec 000, row `3.8`][s000-3]).
- **`D`**: `Pages, Posts, And The Rest Of WordPress` -- only brands, reviews, the industry taxonomy, and review authors are read.
- **`E`**: `Changing WordPress` -- the import never writes to the source, and neither do its tests.

## Decisions

| Decision | Value |
|----------|-------|
| `220.1` The command | `manage.py import_wordpress`, in the app `backend/catalog/`. It takes one option, `--prune`. Reason: [spec 000, row `3.2`][s000-3]. |
| `220.2` The source | The WordPress MariaDB, reached over the compose network with PyMySQL as a plain database connection. It is not a second Django database: the import needs a handful of `SELECT` statements and nothing of the ORM. The whole run reads inside one read-only transaction with one consistent snapshot, so it cannot write to the source even by mistake and sees one moment of it. Reason: [spec 000, row `3.1`][s000-3], [finding `P`][f-p], [finding `BA`][f-ba]. |
| `220.3` The switch | The command runs only when `WP_IMPORT_ENABLED` is `1`. Compose leaves it unset, so a stack that is simply brought up cannot import by accident, and switching the import off at go-live is the default state. Reason: [D11][d11], [spec 000, row `3.4`][s000-3]. |
| `220.4` What is read | Posts of type `brand` and `review` that WordPress shows to everyone (decision `220.23`); their postmeta, by the value keys only, plus the two Yoast keys for the title and the description; the terms of the `industry` taxonomy; and from `wp_users`, the id and display name of each author of a published review. The underscore-prefixed twin keys are never read. Reason: [finding `O`][f-o], [finding `AW`][f-aw], [spec 000, rows `2.1` to `2.3`][s000-2]. |
| `220.5` The order | Industries, reviewers, brands, reviews. Each type is written in its own transaction, and each row inside its own savepoint. Reason: [finding `S`][f-s], [finding `N`][f-n]. |
| `220.6` Matching and the hash | A row is matched on its WordPress id. Each imported row stores `source_hash`, a SHA-256 of its source values in a fixed order; one new migration adds that field to the four models. The field is text, and it is empty on a row that did not come from the import, so a row planted without it still loads, as the sealed tests of modules 200 and 210 plant theirs. A row whose hash has not changed is not written. Reason: [finding `J`][f-j], [spec 000, row `3.3`][s000-3]. |
| `220.7` Who owns a field | The import owns every field it reads from WordPress, and writes them on create and on change. Django owns `short_description`: the import fills it when it creates a brand and never writes it again. Reason: [D11][d11], [finding `G`][f-g], [finding `K`][f-k]. |
| `220.8` The short description | The first 22 words of the brand's plain text, ending in `…` when the text is longer. It is cut by the same function module `210` defines for snippets. Reason: [spec 000, row `1.11`][s000-1], [finding `G`][f-g]. |
| `220.9` The body, twice | `body_html` is `post_content` exactly as the database holds it. `body_text` is made from it at import and on every model save that writes `body_html` ([module spec 230][s230]): every tag is replaced by a space, a `script` or `style` element is dropped with its contents, as the page drops it ([module spec 410](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions), decision `410.8`), character references are decoded, every run of white space becomes one space, and the ends are trimmed. Reason: [spec 000, row `1.9`][s000-1], [finding `I`][f-i]. |
| `220.10` Dates | `published_at` is `post_date_gmt`, read as UTC. Reason: [finding `F`][f-f]. |
| `220.11` What rejects a row | A brand with no industry term or more than one; a review whose brand, author, or rating is missing; a rating that is not a whole number from 1 to 5; a founded year that is not a whole number from 1800 to 2100 or a stored average that is not a number from 0 to 5, the ranges of WordPress's own fields; a number not written in the digits `0` to `9`; an industry's, a brand's, or a review's slug that is empty or not in the form WordPress writes, which is lower case letters, digits, hyphens, underscores, and percent-encoded bytes, because no page could answer at it and no filter could name it; and any value that does not fit its field. The value is named, never converted. A rejected row is not written, and what the destination already holds for it is left as it is. A brand whose industry is rejected is rejected and named too. Reason: [finding `N`][f-n], [finding `H`][f-h], [spec 000, rows `1.8` and `1.12`][s000-1], [issue #211](https://github.com/flavioespinoza/ca-wp-to-django/issues/211). |
| `220.12` Skipped is not rejected | A review whose brand was not imported, because the brand is not published or was rejected, is skipped and named. Skipping is the rule working; rejecting is the data being wrong. Reason: [finding `O`][f-o], [spec 000, row `1.10`][s000-1]. |
| `220.13` Exit codes | `0`: the run finished and rejected no row. `1`: the run finished and rejected at least one row. `2`: the run refused to start, could not read the source, or could not use the catalog's database. The one line it prints says which. Only a catalog database lost halfway leaves something written: the types already finished, and the next run does the rest. Reason: [finding `N`][f-n]. |
| `220.14` Deletes | A row that is gone from the source, or no longer published, is left in the catalog and counted as missing, and so is a review whose brand is. `--prune` deletes such rows and counts each one; a review that only the delete of its brand reaches is named too. No run deletes a row without `--prune`. `--prune` refuses, with exit code `2` and nothing deleted, when the source returns no row at all of a type the catalog holds. Reason: [finding `L`][f-l], [spec 000, row `3.6`][s000-3]. |
| `220.15` Renamed slugs | When the slug of a known brand or review changes in the source, the import updates the slug and records a permanent redirect from the old address to the new one, with `django.contrib.redirects`. That app needs `django.contrib.sites`; both are installed, with one site. Reason: [finding `M`][f-m], [spec 000, row `3.7`][s000-3]. |
| `220.16` One new package | `PyMySQL==1.2.4` is added to `backend/requirements.txt`. It is pure Python, so the image needs no compiler. Reason: [spec 000, row `0.2`][s000-0]. |
| `220.17` Tests never write to the shipped data | A test that needs a changed source builds a scratch database inside the `db` container, as a copy of the six tables the import reads, changes the copy, points the import at it with `WP_DB_NAME`, and drops it afterwards. The shipped `wp` database is only read. Reason: [D28][d28], [finding `P`][f-p]. |
| `220.18` The ported proof | The audit's probe of the stored average against the reviews (run 1 N01), printed in the audit with its output, is run by a test against the source, and its numbers are compared with what the API returns after the import. Reason: [the audit, Decision 1, the probe][d1-d6], [Open Items][open-items]. |
| `220.19` An old link with a query string | The redirect of decision `220.15` also answers when the old address carries a query string, such as `?utm_source=newsletter`, and adds that query string to the new address. The framework's middleware compares the whole address, query string included, so it answered `404`. The address is also compared in lower case hex: WordPress stores a non-Latin letter as `%e6`, the import records it so, and Django writes it back as `%E6`. A target recorded on another site is not followed: the answer stays `404`. Reason: [issue #183][i183], [finding `M`][f-m]. |
| `220.20` One import at a time | Before it reads anything, the import takes an advisory lock in the catalog's PostgreSQL database. A second run started meanwhile exits `2` and writes nothing. The lock ends with the connection, so a run that dies cannot leave it behind. Reason: [finding `N`][f-n]. |
| `220.21` A silent source | 30 seconds without a byte from the source, on a read or a write, ends the run with exit code `2`. A long answer that keeps coming is not cut. Reason: [finding `BA`][f-ba]. |
| `220.22` A slug that changes hands | One run settles it. A row that gives up a slug is written before the row that takes it, and rows that pass their slugs round, such as two that swap, are written together or not at all. A new post on the slug of a row WordPress no longer publishes takes that row over. A known row that wants such a slug gets it when `--prune` runs, and is rejected with the reason when it does not. Reason: [D45][d45], [finding `M`][f-m], [finding `L`][f-l]. |
| `220.23` Protected posts | A post with a password has the status `publish`, and WordPress shows visitors a form in place of its text. The import treats it as not published: skipped and named, its password never printed. One that was imported before it was protected is missing, and stays until `--prune`. Reason: [finding `O`][f-o], [spec 000, row `1.10`][s000-1]. |
| `220.24` A script in the data | A stored text that could run as a script is imported exactly as it came, and the run names its table, its row, and its field. It is a note: no count and no exit code changes. [Scripts In The Data](#scripts-in-the-data) says what is looked for and what is not seen. Reason: [D46][d46], [finding `BE`][f-be], [finding `I`][f-i]. |
| `220.25` An address too long for a redirect | The framework's redirects table holds addresses of at most 200 characters, and a slug can be that long by itself: 22 Japanese letters are 198. When the old or the new address of a renamed row does not fit, the rename is applied, no redirect is kept, and one line names the row and the old address, which answers `404` from then on. The exit code does not change. Before, the database refused the redirect and the whole row with it. Reason: [finding `M`][f-m], [issue #179](https://github.com/flavioespinoza/ca-wp-to-django/issues/179). |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### Settings

| Setting | Local default in compose | Meaning |
|---------|--------------------------|---------|
| `WP_IMPORT_ENABLED` | unset | the import runs only when this is `1` |
| `WP_DB_HOST`, `WP_DB_PORT` | `db`, `3306` | the WordPress database server |
| `WP_DB_NAME`, `WP_DB_USER`, `WP_DB_PASSWORD` | the shipped `WORDPRESS_DB_*` values | the database and the account to read it with |
| `WP_TABLE_PREFIX` | `wp_` | the prefix of the WordPress tables |

### What The Command Prints

- **`A`**: `One Line Per Named Row` -- for every rejected or skipped row, one line: the word `rejected` or `skipped`, the type, the WordPress id as `wp_post_id=12`, a colon, and the reason in plain words. The line MUST NOT hold a password, a connection string, or a stack trace. Three more lines name what a run did to rows WordPress no longer publishes: `replaced`, `kept on brand`, and `pruned review` (decisions `220.14` and `220.22`). One more, `renamed`, names a row whose old address got no redirect (decision `220.25`); it is not printed when another published row holds that address.
- **`B`**: `Four Summary Lines` -- last, one line for each type, in the order of the import, in exactly this form:

```txt
industries: created 5, updated 0, unchanged 0, rejected 0, skipped 0, missing 0, pruned 0
reviewers: created 8, updated 0, unchanged 0, rejected 0, skipped 0, missing 0, pruned 0
brands: created 5, updated 0, unchanged 0, rejected 0, skipped 0, missing 0, pruned 0
reviews: created 60, updated 0, unchanged 0, rejected 0, skipped 0, missing 0, pruned 0
```

- **`C`**: `A Refusal Says Why` -- with exit code `2` the command MUST print one line naming what stopped it, such as `WP_IMPORT_ENABLED is not 1`, and MUST NOT print summary lines.

### Scripts In The Data

A script saved in the company's text is the company's to keep or to clean. The import stores it unchanged and says where it is, one line for each field, on every run:

```txt
noted brand wp_post_id=7: wp_posts.post_content holds a script tag and an inline event handler; imported unchanged
```

- **`A`**: `It Is A Report, Not A Filter` -- it stops nothing and cleans nothing, and a run with no such line is no proof that the data is clean. The pages are the wall: a body goes through an allow-list each time it is shown, and every other text is escaped ([module spec 410](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions), decisions `410.8` and `410.9`).
- **`B`**: `What It Looks For` -- a `script` tag; an attribute of any tag whose name is `on` and letters, such as `onclick`; and a `javascript:` address, in any attribute or as the whole field. Capital letters, character references, tabs and line breaks inside the word, and a tag that is never closed are all seen.
- **`C`**: `Where It Looks` -- every text the import stores as WordPress holds it: the title and body of a brand and of a review, a brand's website, headquarters, and two Yoast fields, a review's reviewer name and location, the name of an industry, and the display name of a reviewer. The slug of an industry, a brand, or a review cannot hold one: such a row is refused for the shape of its slug, not for the script (decision `220.11`), and that line prints the slug as it came.
- **`D`**: `What It Cannot See` -- a script that comes in another way: a `data:` address, the `srcdoc` of a frame, an embedded file, an animation that sets an address, a style sheet; HTML that a browser repairs differently from Python's parser; a tag written with character references, such as `&lt;script&gt;`, which is text; a row that is skipped or rejected; a WordPress field the import does not read; and what an editor writes in Django.
- **`E`**: `The Script Is Never Printed` -- the line holds the kind of thing found and nothing of the text.
- **`F`**: `How It Is Checked` -- `backend/tests/acceptance/test_i186_import_names_a_script.py` holds `I186-H1` to `I186-H4`, each with its planted fault.

### Rules Of The Import

- **`A`**: `Read Only` -- the command MUST open its source transaction as read-only before its first query and MUST NOT run a statement that writes to the source.
- **`B`**: `Unchanged Means Untouched` -- a row whose hash is unchanged MUST NOT be saved, so its `updated_at` does not move.
- **`C`**: `Never Django's Fields` -- an update MUST name the fields it writes, and `short_description` MUST NOT be among them. The one exception is a brand that takes over a stale row (decision `220.22`) whose `short_description` nobody edited: it gets the new brand's.
- **`D`**: `Stored Slugs` -- a slug MUST be `post_name` as stored. It MUST NOT be built from a title.
- **`E`**: `Reviewers` -- a reviewer row MUST be made for each author of at least one published review, with `wp_user_id` and the display name. The location and the byline stay on each review.
- **`F`**: `One Row Fails Alone` -- an error while writing one row MUST roll back that row's savepoint only. Rows that pass their slugs round share one savepoint (decision `220.22`).
- **`G`**: `A Refusal Writes Nothing` -- every check that can end in exit code `2` MUST happen before the first write.

### The Plan For 100 Times The Data

Not built. Written so the answer is ready and the row-by-row code is not mistaken for the plan. The code as it is was measured at that size on Dec 17 2026: `500` brands and `6,000` reviews import in `3.46` seconds on an Apple M4 Pro and `11.63` on a 2019 iMac, and a request for the brand list makes `2` queries, as it does on the shipped data ([the numbers](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md#at-100-times-the-data)).

- **`A`**: `Read In Key Order` -- each type is read in batches of a fixed size, ordered by the primary key and continued from the last key seen. A key that is unique, never null, and totally ordered is what makes a restart lose nothing.
- **`B`**: `Do Not Hold The Source In Memory` -- the source cursor is an unbuffered one, so rows stream; a buffered cursor on MariaDB loads the whole result into the process.
- **`C`**: `Compare Hashes A Batch At A Time` -- one query fetches the stored hashes for the batch's ids; only new and changed rows go on.
- **`D`**: `One Statement Per Batch` -- changed rows are written with one bulk upsert keyed on the WordPress id, naming the import's fields only. A bulk write skips `save()`, so `updated_at` is set by hand in that statement.
- **`E`**: `A Bad Batch Falls Back` -- when a batch fails, it is replayed row by row with savepoints, so one bad row still fails alone.
- **`F`**: `Where It Would Break First` -- the per-row path here runs several statements for each row. At 65 rows that is nothing; at 6,500 it is the first thing to change.

Reason for every item: [finding `R`][f-r], [finding `J`][f-j], [finding `N`][f-n].

### Option B

Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is written in the evidence file with what failed.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| The driver (decision `220.2`) | PyMySQL, pure Python | `mysqlclient`, with its build tools added to the image | PyMySQL cannot log in to the pinned MariaDB or cannot read a column correctly |
| One moment of the source (decision `220.2`) | a read-only transaction with a consistent snapshot | a read-only transaction without the snapshot, and the evidence file says the source could move during a run | the pinned MariaDB refuses the snapshot together with read-only |
| Making the plain text (decision `220.9`) | the standard library's HTML parser | `nh3` with every tag removed, then the standard library's decoder for character references | the parser mishandles a body the source holds |
| Old addresses (decision `220.15`) | `django.contrib.redirects`, with `django.contrib.sites` | one small table of old and new paths, and a few lines that answer `301` from it | the redirects app cannot run without `django.contrib.auth` installed |
| Where a changed source lives in tests (decision `220.17`) | a scratch database in the shipped `db` container | a second MariaDB container under a compose profile, for tests only | the shipped container's root account cannot create or grant on a new database |

### Files

```txt
backend/
  requirements.txt                       PyMySQL added
  config/settings.py                     the WP_ settings; sites and redirects installed; the redirect middleware
  catalog/
    models.py                            source_hash added to the four models; it may be empty
    migrations/0002_source_hash.py
    plain_text.py                        the one function that makes body_text
    wp_source.py                         the read-only connection and the SELECT statements
    script_signs.py                      what in a text could run as a script (decision `220.24`)
    management/commands/import_wordpress.py
  tests/acceptance/test_i36_module_220.py
  tests/acceptance/test_i179_importer.py  thirteen tests for the holes found in the finished build
  tests/acceptance/test_i186_import_names_a_script.py  four tests for decision `220.24`
  tests/acceptance/test_i211_module_220.py  two tests for the slug of an industry
docker-compose.yml                       the WP_ settings added to the web service
README.md                                one section added: Run The Migration, and run it again
docs/evidence/                           the evidence file for this module's build
```

### Rules For The Build

The rules of [module spec 200][s200-rules] hold here, with the eight of module spec 100 they carry. These are added.

- **`A`**: `What A Test May Run` -- inside `web`: `import_wordpress`, `flush`, `dumpdata`, and one `shell -c` line that sets one field. Inside `db`, as root: creating, filling, changing, and dropping the scratch database, and `SELECT` and `CHECKSUM TABLE` on `wp`. A test MUST NOT run a statement that writes to `wp`.
- **`B`**: `Clean Up` -- a test that makes a scratch database MUST drop it, pass or fail.
- **`C`**: `The Pin Confirmed` -- PyMySQL 1.2.4 was read on its main branch, where the package version is 1.2.4. The tag MUST be confirmed before pinning.
- **`D`**: `Option B Is Reported` -- taking any Option B is written in the evidence file, with what failed.
- **`E`**: `Earlier Modules Stay Green` -- the sealed tests of modules 100, 200, and 210 MUST still pass, unchanged.

## Acceptance Criteria

"The shipped source" is the `wp` database as `db/dump.sql` loads it. "A scratch source" is a copy of it that the test builds, changes as its Given says, and drops. Each Given starts from an empty catalog with `WP_IMPORT_ENABLED` set to `1`, unless it says otherwise.

### On The Shipped Source

- **`I36-AC1`**: Given the shipped source, When the import is run, Then the exit code is `0`, the four summary lines read created `5`, `8`, `5`, and `60` with every other count `0`, and `GET /api/brands/` shows `count` equal to `5` and a `review_count` of `12` for every brand. Planted fault: the import refuses a slug longer than 50 characters, so review 12 is rejected. Prior proof: finding `D` (run 1 N03; run 4 F20; run 5 F17; run 6 F10; run 7 D05).
- **`I36-AC2`**: Given the shipped source imported once, When the catalog is dumped, the import is run again, and the catalog is dumped again, Then the second run's summary reads unchanged `5`, `8`, `5`, and `60` with every other count `0`, and the two dumps are the same, byte for byte. Planted fault: every matched row is saved again. Prior proof: finding `J` (run 4 F30, F38; run 5 F32, F39; run 6 F16, F17; run 10 C11, C12).
- **`I36-AC3`**: Given the shipped source imported, When the audit's probe is run on the source and the list is read, Then the probe shows the stored average differing from the mean of the reviews on 4 of 5 brands, and each brand's `average_rating` from the API equals that probe's mean for the brand, rounded to one decimal: `3.9`, `3.8`, `3.1`, `3.5`, and `3.7`, and each `review_count` equals the probe's count, `12`. Planted fault: the import keeps only one review for each reviewer and brand. Prior proof: finding `A` (run 1 N01; run 4 F11; run 5 F19; run 6 F02; run 7 S01, S02).
- **`I36-AC4`**: Given the shipped source imported, When the list is read, Then the brand named "Acme Insurance Co." has the slug `acme-insurance`. Planted fault: the slug is built from the name. Prior proof: finding `E` (run 1 N04 in part; run 4 F21; run 5 F13, F18).
- **`I36-AC5`**: Given the shipped source imported, When the catalog is dumped, Then the brand with `wp_post_id` 7 has `website_url` `https://acme-insurance.example.com`, `founded_year` `1985`, `headquarters` `Hartford, CT`, `wp_average_rating` `4.2`, and `seo_title` `Acme Insurance Reviews - Auto, Home & Umbrella Coverage`, and its industry has the slug `insurance`. Planted fault: the import reads the underscore-prefixed twin of each key. Prior proof: finding `AW` (run 1 N22; run 4 F18; run 5 F27).
- **`I36-AC6`**: Given the shipped source imported, When the catalog is dumped, Then the review with `wp_post_id` 23 has `published_at` equal to `2026-05-19T20:29:31Z`. Planted fault: the stored time is read as local time in `America/Denver`. Prior proof: finding `F` (run 1 N09, N10; run 4 F31; run 5 F25; run 6 F09; run 10 C10, N05, N05b).
- **`I36-AC7`**: Given the shipped source imported, When each brand's and review's `body_html` in the dump is compared with its `post_content` in the source, Then all 65 are equal. Planted fault: the body is HTML-escaped before it is stored. Prior proof: finding `I` (run 1 N14; run 4 F39 to F41; run 5 F07; run 6 F08, F11; run 7 S12).
- **`I36-AC8`**: Given the shipped source imported, When the catalog is dumped, Then the `body_text` of the brand with `wp_post_id` 7 holds no `<`, starts with "Acme Insurance is a long-running", and holds "agents. Acme is best known" with one space between the two sentences. Planted fault: tags are removed with nothing put in their place, so two paragraphs run together. Prior proof: finding `I` (run 1 N14; run 4 F39 to F41; run 5 F07; run 6 F08, F11; run 7 S12).
- **`I36-AC9`**: Given the shipped source imported, When the list is read, Then the `short_description` of `acme-insurance` is "Acme Insurance is a long-running general-lines insurer offering auto, home, and umbrella coverage across 38 US states. The company was founded in…". Planted fault: the short description is left empty. Prior proof: finding `G` (run 1 N11, N12; run 6 F04; run 7 S05).
- **`I36-AC10`**: Given the shipped source imported, When the catalog is dumped, Then there are eight reviewers, with `wp_user_id` 2 to 9 and none for user 1, and the reviews of the reviewer with `wp_user_id` 2 hold three different locations. Planted fault: one location is kept for each reviewer and copied to all of that reviewer's reviews. Prior proof: finding `C` (run 1 N05; run 6 F03; run 7 S03).
- **`I36-AC11`**: Given the shipped source, When `CHECKSUM TABLE` is taken on the six tables the import reads, the import is run, and the checksums are taken again, Then all six are unchanged. Planted fault: the import writes a marker row to the source. Prior proof: Not Required item `B` (run 4 F01; run 5 F02 in part, F26; run 6 F15; run 7 S17, S34).
- **`I36-AC12`**: Given `WP_IMPORT_ENABLED` unset, When the import is run, Then the exit code is `2`, the output names `WP_IMPORT_ENABLED`, and `GET /api/brands/` still shows `count` equal to `0`. Planted fault: the switch is not checked. Prior proof: none.

### On A Scratch Source

- **`I36-AC13`**: Given the scratch source imported, the `short_description` of `acme-insurance` then set to "Edited in Django.", and the title of brand 7 then changed in the scratch source, When the import is run again, Then the brand's `name` is the new title and its `short_description` is still "Edited in Django.". Planted fault: an update writes every field. Prior proof: finding `K` (run 4 F34, F35; run 5 F35, F36; run 6 F20; run 7 D13; run 10 C08).
- **`I36-AC14`**: Given the scratch source imported and the title of brand 7 then changed in it, When the import is run twice more, Then the first run's brands line reads updated `1` and unchanged `4`, and the second reads updated `0` and unchanged `5`. Planted fault: the stored hash is not refreshed on update. Prior proof: finding `J` (run 4 F30, F38; run 5 F32, F39; run 6 F16, F17; run 10 C11, C12).
- **`I36-AC15`**: Given a scratch source in which the rating of review 12 is the text `abc`, When the import is run, Then the exit code is `1`, the reviews line reads created `59` and rejected `1`, the output holds a line starting `rejected review wp_post_id=12:`, and the `review_count` of `acme-insurance` is `11`. Planted fault: the first bad row ends the run and nothing is written. Prior proof: finding `N` (run 1 N02 in part; run 4 F37; run 5 F38; run 6 F22, F23; run 7 S08, S09, D11, D12).
- **`I36-AC16`**: Given a scratch source in which brand 11 has the status `draft`, When the import is run, Then the exit code is `0`, the brands line reads created `4` and skipped `1`, the reviews line reads created `48` and skipped `12`, and the list holds four brands. Planted fault: the status is not checked, so the draft is imported. Prior proof: finding `O` (run 5 F11, F12; run 7 S11).
- **`I36-AC17`**: Given a scratch source in which brand 7 has a second industry term, When the import is run, Then the exit code is `1`, the brands line reads created `4` and rejected `1`, the reviews line reads skipped `12`, and the list holds four brands. Planted fault: the first term is taken and the brand is imported. Prior proof: finding `H` (run 1 N23; run 4 F55; run 5 F23; run 6 F05; run 7 S10).
- **`I36-AC18`**: Given a scratch source in which review 12 has the author id `999`, which no user has, When the import is run, Then the exit code is `1`, the output holds a line starting `rejected review wp_post_id=12:`, and the reviews line reads created `59`. Planted fault: a reviewer with an empty name is made up for it. Prior proof: Not Required item `A` (run 1 N13).
- **`I36-AC19`**: Given the scratch source imported and review 12 then deleted from it, When the import is run again, Then the exit code is `0`, the reviews line reads missing `1` and pruned `0`, and the `review_count` of `acme-insurance` is still `12`. Planted fault: every import deletes what the source no longer holds. Prior proof: finding `L` (run 4 F33, F36; run 5 F34, F37; run 6 F19a, F19b, F21; run 7 D08, D09, D10).
- **`I36-AC20`**: Given the same state, When the import is run with `--prune`, Then the reviews line reads pruned `1` and the `review_count` of `acme-insurance` is `11`. Planted fault: `--prune` is accepted and ignored. Prior proof: finding `L` (run 4 F33, F36; run 5 F34, F37; run 6 F19a, F19b, F21; run 7 D08, D09, D10).
- **`I36-AC21`**: Given the scratch source imported and every review then deleted from it, When the import is run with `--prune`, Then the exit code is `2` and every brand's `review_count` is still `12`. Planted fault: an empty source empties the catalog and the command exits `0`. Prior proof: finding `L` (run 4 F33, F36; run 5 F34, F37; run 6 F19a, F19b, F21; run 7 D08, D09, D10).
- **`I36-AC22`**: Given the scratch source imported and the slug of brand 7 then changed in it to `acme-insurance-group`, When the import is run again and `/brand/acme-insurance/` is read without following redirects, Then the list shows the slug `acme-insurance-group`, and the old address answers `301` with a `Location` ending in `/brand/acme-insurance-group/`. Planted fault: the slug is updated and no redirect is recorded. Prior proof: finding `M` (run 4 F32; run 5 F15; run 6 F18).
- **`I36-AC23`**: Given `WP_DB_HOST` set to a host that does not exist, When the import is run, Then the exit code is `2` within 30 seconds, the output is one line with no stack trace, and the list still shows `count` equal to `0`. Planted fault: the connection error is not caught. Prior proof: none.
- **`I211-AC1`**: Given a scratch source in which four of the five industries have a slug that is empty, or holds a slash, a space, or a script tag, When the import is run, Then the exit code is `1`, a line starting `rejected industry wp_term_id=` names each with its slug, the one brand of each is rejected and named, nothing of them is stored, and the fifth industry, its brand, and its 12 reviews are created. Planted fault: the slug of an industry is stored without a look. Prior proof: none.
- **`I211-AC2`**: Given the shipped source imported with nothing rejected, and a scratch source in which the slug of one of its industries is empty, When the import is run with `--prune`, Then that industry is rejected, its row keeps the slug it had, and it is counted neither `missing` nor `pruned`. Planted fault: a rejected industry is taken for one that WordPress no longer holds. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 38 |
| `runtime_seconds_max` | 570 |

- **`A`**: `Where The Numbers Come From` -- 25 criteria (23 original, `I211-AC1`, and `I211-AC2`), with half again as headroom, rounded up, gives 38 tests. The run time is an estimate, not a measurement: 15 seconds a test, for tests that build and drop a scratch database and run the import, is 570 seconds (already a multiple of 30). Only module 100 has been timed, at about 1.8 seconds a test. Both numbers are tuned in a new version of this spec after this module is built. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `The Batch Path` -- the plan for 100 times the data is a design. Nothing here runs it.
- **`B`**: `A Crash In The Middle` -- each type commits on its own, so a run that dies after brands leaves brands written and reviews not. A second run finishes the job; no criterion kills a run halfway to show it.
- **`C`**: `A Snapshot Under Writes` -- that the import sees one moment of the source while WordPress is being edited is given by the transaction, not shown by a test.
- **`D`**: `Chains Of Renames` -- a slug renamed twice leaves two redirects in a row. Both work; nothing here shortens the chain.
- **`E`**: `Every Way A Row Can Be Wrong` -- three bad rows are planted: a rating that is not a number, a second industry term, and a missing author. The others in decision `220.11` rest on the same code path and are not each planted.
- **`F`**: `The Pages` -- that the 65 imported permalinks answer is shown by module `410` once it is built, not here; `I36-AC22` reads one address only to see the redirect.
- **`G`**: `Accents And Case In Slugs` -- the old site matched slugs loosely ([finding `Q`][f-q]). The import stores them as they are; how a request is matched is module `410`'s.

## Alternatives Considered

- **`A`**: `Read The REST API` -- rejected: it hides drafts and unlisted users, caps a page at 100, and hands over rewritten text; the two doors differ on 60 of 60 review bodies ([finding `I`][f-i]).
- **`B`**: `Parse db/dump.sql` -- rejected: it is one moment in time, and a simple parser gets 41 rows wrong, each with a backslash ([finding `P`][f-p]).
- **`C`**: `A Second Django Database For The Source` -- rejected: it brings the ORM's MySQL backend and its driver checks for a handful of read-only queries.
- **`D`**: `Update Or Create For Every Row` -- rejected: it rewrites every row on every run and moves every timestamp ([finding `J`][f-j]).
- **`E`**: `Mirror Deletes By Default` -- rejected: an empty or half-loaded source would empty the catalog ([finding `L`][f-l]).
- **`F`**: `Test Against The Shipped Database By Changing It And Changing It Back` -- rejected: a test that fails halfway would leave the shipped data changed, and every other proof reads that data.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the command, eighteen decisions, the plan for 100 times the data, twenty-three criteria with planted faults and prior proofs, the first proof ported from the audit. |
| Dec 13 2026 | v2 | The lead approved the scratch database for tests (D28, decision `220.17`). An Option B section names five fallbacks (D25); the build rule that stopped the build when MariaDB refused the snapshot is replaced by a fallback and the rule that taking one is reported. Status is Active; this spec merges after module spec 210, whose snippet function decision `220.8` uses. No criterion changed. |
| Dec 13 2026 | v3 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 35 tests, and at most 540 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 14 2026 | v4 | Decision `220.6` now says `source_hash` is empty on a row that did not come from the import. The sealed tests of modules 200 and 210 plant rows through fixtures that do not name the field, so a field that could not be absent would have failed both suites the day this module was built. The Files list gains `backend/catalog/models.py`, which the migration needs. Nothing is built yet for this module, so no sealed test of its own is touched. No criterion, no budget number, and no other decision changed. |
| Dec 17 2026 | v5 | Recorded the Dec 15 2026 (`bd5b07f`, issue #125) update to decision `220.9`: `body_text` is derived from `body_html` on every model save that writes `body_html` as well as at import ([module spec 230][s230]); added this Change Log row in issue #150. |
| Dec 17 2026 | v6 | Ten holes found by probing the finished build ([issue #179](https://github.com/flavioespinoza/ca-wp-to-django/issues/179)). Decisions `220.4`, `220.11`, `220.13`, and `220.14` say more, and `220.20` to `220.23` are new: one import at a time, a silent source, a slug that changes hands, and protected posts (`220.19` belongs to issue #183) ([D45][d45]). Rules `C` and `F` name the exception each has. `I179-AC1` to `I179-AC13` are in `backend/tests/acceptance/test_i179_importer.py`, each with its planted fault. Decision `220.25`, for an address too long for a redirect, came after a test of a real rename; `I179-AC14` to `I179-AC18` are in `backend/tests/acceptance/test_i179_long_renames.py`. No criterion of this spec and no sealed test changed. |
| Dec 17 2026 | v7 | Added decision `220.19` for [issue #183][i183]: a renamed slug's redirect keeps the query string, is found for a non-Latin slug, and never leaves the site (`backend/config/responses.py`). Tests `I183-AC1` to `I183-AC3` and `I183-AC10` in `backend/tests/acceptance/test_i183_server_plumbing.py`. No criterion and no budget number changed. |
| Dec 17 2026 | v8 | Decision `220.9`: the contents of a `script` or `style` element are code, not text, so they are not in `body_text` ([issue #181](https://github.com/flavioespinoza/ca-wp-to-django/issues/181)). `body_html` is stored as before. The next import updates a row whose text changes; a short description already filled stays as it is (decision `220.7`). No criterion and no budget number changed. |
| Dec 18 2026 | v9 | New decision `220.24` and the section Scripts In The Data ([issue #186](https://github.com/flavioespinoza/ca-wp-to-django/issues/186), item `H`, [D46][d46]): the import names each field that holds a script and keeps it unchanged. No count, no exit code, no criterion, and no sealed test changed. |
| Dec 18 2026 | v10 | The Plan For 100 Times The Data names the measured numbers of the import as it is ([issue #174](https://github.com/flavioespinoza/ca-wp-to-django/issues/174)). The plan itself is still not built. No decision, no criterion, and no budget number changed. |
| Dec 18 2026 | v11 | For [issue #211](https://github.com/flavioespinoza/ca-wp-to-django/issues/211): decision `220.11` checks the slug of an industry as it checks a brand's, with `I211-AC1` and `I211-AC2` in `backend/tests/acceptance/test_i211_module_220.py` (25 criteria in all). A slug cannot hold a script, for brands, reviews, and now industries, so decision `220.24` no longer searches an industry's: `I186-H2` plants one in 12 texts, not 13. The budget is 38 tests and 570 seconds, by the same rule as before. No other decision, no other criterion, and no sealed test changed. |

[d46]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d46-a-script-in-the-companys-data-is-reported-not-changed-and-never-run
[d45]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d45-an-import-frees-a-slug-without-deleting-unless-prune-is-given
[s000-0]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#0-across-the-whole-build
[s000-1]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling
[s000-2]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#2-postmeta-strategy
[s000-3]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#3-migration-approach
[s200-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#rules-for-the-build
[open-items]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#open-items
[d1-d6]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#d1-d6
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
[f-aw]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aw
[f-be]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-be
[f-ba]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ba
[d28]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
[d11]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d11-one-cut-over-then-django-owns-every-row
[s230]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#decisions
[i183]: https://github.com/flavioespinoza/ca-wp-to-django/issues/183
