# Evidence: Module 210 Top Review Snippet

**File:** `docs/evidence/EVIDENCE__ca-wp-to-django--module-210--2026-12-13.md`

v1 | Sun Dec 13 2026 - 07:51 PM (MST)

Issue #37, branch `issue-37-module-210-build`. Spec: `docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md` (v3). Red commit (seal baseline) `f02a119`; green commit `fb80e72`.

## Commands

- **`A`**: `Where It Ran` -- a `git worktree` at `~/Portfolio/ca-wp-to-django-worktrees/issue-37-module-210-build`, from `main` at `e8c6f6f`. Every compose command and test run used `COMPOSE_PROJECT_NAME=ca-wp-to-django` and `COMPOSE_ENV_FILES` set to the main checkout's `.env`, passed by path and never read. The stack was rebuilt from this worktree with `docker compose up -d --build` before the red run.
- **`B`**: `Red And Green` -- `cd backend && .venv/bin/pytest tests/acceptance/test_i37_module_210.py -q`. Red, against module 200's code: `19 failed in 18.24s`, every one an `AssertionError` (no row had a `top_review` key). Green, after `docker compose up -d --build web`: `19 passed in 18.53s`.
- **`C`**: `Each Fault` -- apply the edit, `docker compose up -d --build web`, wait for `/healthz/` `200`, `pytest -k "test_i37_acN_"`, then `git checkout --` on the edited files, `git status --porcelain` empty, and rebuild. Every fault run printed `1 failed, 18 deselected`, each by an `AssertionError`; every restore left the tree clean.
- **`D`**: `Seal` -- `git diff f02a119 -- backend/tests` prints nothing.
- **`E`**: `Earlier Modules` -- `.venv/bin/pytest tests/acceptance -q`: `49 passed in 54.98s` at the green commit, and `49 passed in 54.67s` after all faults were removed (module 100's eight, module 200's twenty-two, module 210's nineteen). `git diff origin/main` on `test_i19_module_100.py` and `test_i26_module_200.py` prints nothing.

## Table

| Criterion | Failed before | Passes now | Caught its fault | Source | Planted fault, as applied | Fault run output (one line) |
|-----------|---------------|------------|------------------|--------|---------------------------|-----------------------------|
| `I37-AC1` | yes | yes | yes | ported: run 6 F14 | the row serializer drops `top_review` when it is null | `the row has no top_review key: ['average_rating', 'industry', ...]` |
| `I37-AC2` | yes | yes | yes | ported: run 6 F30 | `TopReviewField` returns the whole JSON object, body included | `keys: ['body_text', 'published_at', 'rating', 'reviewer_name', 'slug', 'title']` |
| `I37-AC3` | yes | yes | yes | new: the run 4 F52 and run 9 B11 records hold no command | the review's `id` added to the JSON and a `top_review_id` key added to the row | `missing [], extra ['top_review_id']` |
| `I37-AC4` | yes | yes | yes | ported: run 4 F56, run 5 F43 | `-rating` sorted before `-published_at` | `assert 'review-1' == 'review-2'` |
| `I37-AC5` | yes | yes | yes | new: no prior proof named | the `-detailed` sort key removed | `assert 'review-2' == 'review-1'` |
| `I37-AC6` | yes | yes | yes | new: no prior proof named | `plain_length__gt=200` in place of `__gte` | `assert 'review-2' == 'review-1'` |
| `I37-AC7` | yes | yes | yes | new: no prior proof named | `.filter(plain_length__gte=200)` on the reviews, so no detailed review means null | `top_review is None` |
| `I37-AC8` | yes | yes | yes | new: no prior proof named | `Length(Trim("body_html"))` | `assert 'review-2' == 'review-1'` |
| `I37-AC9` | yes | yes | yes | new: no prior proof named | `Length("body_text")`, untrimmed | `assert 'review-2' == 'review-1'` |
| `I37-AC10` | yes | yes | yes | new: no prior proof named | `-rating` sorted before `-plain_length` | `assert 'review-1' == 'review-2'` |
| `I37-AC11` | yes | yes | yes | new: no prior proof named | the `-rating` sort key removed | `assert 'review-1' == 'review-2'` |
| `I37-AC12` | yes | yes | yes | new: no prior proof named | the `title` sort key removed | `assert 'review-1' == 'review-2'` |
| `I37-AC13` | yes | yes | yes | new: no prior proof named | the `reviewer_name` sort key removed | `assert 'review-1' == 'review-2'` |
| `I37-AC14` | yes | yes | yes | ported: run 9 B17, B10 | the `id` sort key removed | `{'title': 'Same title', ...}` (the pick was `review-2`, loaded first) |
| `I37-AC15` | yes | yes | yes | ported: run 6 F30 | `cut_words` always returns the whole text | `word01 word02 ... word19 wor...` (all 30 words) |
| `I37-AC16` | yes | yes | yes | new: no prior proof named | `…` added to a text of 24 words or fewer | `word01 word02 ... word10…` |
| `I37-AC17` | yes | yes | yes | ported: run 6 F30 | the JSON's `body_text` filled from `body_html` | `<p><strong>Great</strong> service and ...` |
| `I37-AC18` | yes | yes | yes | ported: run 4 F56 | `Review.objects.all()` in place of `filter(brand=OuterRef("pk"))` | `brand-01 got review-6` |
| `I37-AC19` | yes | yes | yes | ported: run 9 B01, B02 | `.filter(reviews__rating__gte=1)` after the aggregates, a second join of the reviews | the `review_count == 12` assertion failed (the count was multiplied) |

Prior proofs are the audit probes named in each criterion's Prior proof field, which Helper - MacBook Pro extracted from the audit's run records (8 of 8 for findings `Y` and `Z`; findings `AB`, `AC`, and `W` as for module 200). A ported test keeps the probe's check with this spec's URL, field names, and planted rows.

## How Each Fault Was Caught

- **`F`**: `I37-AC14` -- with no id step, the two tied reviews were returned in load order, higher id first, so `review-2` was picked. The test reads the list twice and checks both.
- **`G`**: `I37-AC19` -- the fault is a second join of the reviews through a filter after the aggregates, which multiplies the count (run 9 B02 recorded 84 for 12 reviews). The test's first check, `review_count == 12`, failed; the row shown in the failure still read `average_rating` 3.9, as run 9 B01 found for an average under a second join.
- **`H`**: `I37-AC7` -- with the filter in place of the sort key, a brand whose reviews are all short got null.

## Observed, Not A Criterion

- **`I`**: `Queries Per Request` (spec Not Proven `A`) -- `manage.py shell` with `CaptureQueriesContext` and the test client, on `GET /api/brands/?page_size=100` with two long reviews per brand: `brands 3: status 200, rows 3, queries 2, rows with a top review 3` and `brands 30: status 200, rows 30, queries 2, rows with a top review 30`. The count of queries does not grow with the brands.
- **`J`**: `The Page Query` -- the pick is one correlated subquery in the select list of the page query: `(SELECT JSON_OBJECT(('title') VALUE "U0"."title", ... RETURNING JSONB) AS "top" FROM "catalog_review" "U0" WHERE "U0"."brand_id" = ("catalog_brand"."id") ORDER BY CASE WHEN (LENGTH(TRIM("U0"."body_text")) >= 200) THEN 1 ELSE 0 END DESC, "U0"."published_at" DESC, LENGTH(TRIM("U0"."body_text")) DESC, "U0"."rating" DESC, "U0"."title" ASC, "U0"."reviewer_name" ASC, "U0"."id" ASC LIMIT 1) AS "top_review"`. The query's only join of `catalog_review` is the one module 200 already had, for the average and the count.
- **`K`**: `The Count Query Carries The Subquery` -- Django keeps the `top_review` subquery inside the `SELECT COUNT(*) FROM (...)` query of the total, so the pick also runs for every brand that matches the filter when the total is counted. It is correct, and it is still two queries; it costs more as brands grow. Spec Not Proven `F` leaves speed at scale open, and module `220`'s scale plan is where it is measured.
- **`L`**: `Option B` -- not taken. Every Option A row held: the trimmed length is counted in the query (`LENGTH(TRIM(...))`); the pick sits in the page query without a second join of the reviews (item `J`, and `I37-AC19`); the database's own collation ordered `Apple` before `Banana` and `Anna R.` before `Mike T.`.
- **`M`**: `No Package, No Column` -- `backend/requirements.txt` and `backend/catalog/models.py` are unchanged from `main`; the build added `backend/catalog/snippets.py` and changed `views.py` and `serializers.py` only.
- **`N`**: `One Cut` -- `cut_words` in `backend/catalog/snippets.py` is the one function that cuts the snippet (decision `210.5`); the serializer calls it on `body_text`.

## Not Proven

- **`O`**: `Queries Per Request` -- spec Not Proven `A`; shown by item `I`, not by a test.
- **`P`**: `One Part Of A Prior Proof` -- spec Not Proven `B`; the recorded SQL length of run 9 B15 was not ported.
- **`Q`**: `A To Z In Every Language` -- spec Not Proven `C`; only plain English words were ordered.
- **`R`**: `The Shipped Data`, `Is This The Right Rule`, `Speed At Scale` -- spec Not Proven `D`, `E`, and `F`, unchanged; item `K` adds one cost to the last.
- **`S`**: `The Id Step's Fault Is Caught By Circumstance` -- in `I37-AC14` the fault shows because PostgreSQL returned the tied rows in load order; it promises no order without the id step, so another version could pick the lower id by chance.
- **`T`**: `A Fresh Clone` -- every run here was on this worktree and its running stack, not on a new clone with a cold image build.
