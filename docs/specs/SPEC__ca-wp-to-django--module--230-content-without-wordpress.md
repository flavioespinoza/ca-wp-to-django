# SPEC: Module -- 230 Content Without WordPress

**File:** `docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md`

v5 | Tue Dec 15 2026 - 12:35 PM (MST)

**Status:** Draft
**Type:** Module Spec
**Created:** Dec 15 2026
**Governs:** `backend/catalog/models.py`, `backend/catalog/migrations/0003_*.py`, `backend/catalog/management/commands/import_wordpress.py`
**See-Also:** `SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md`, `SPEC__ca-wp-to-django--module--210-top-review-snippet.md`, `SPEC__ca-wp-to-django--module--220-wordpress-content-import.md`

---

## Summary

Allow `Industry`, `Reviewer`, `Brand`, and `Review` rows to be created and edited directly in Django without a WordPress source, while keeping WordPress IDs unique when present, keeping repeated WordPress imports idempotent, and leaving `/api/brands/` responses unchanged. Plain text (`body_text`) and `short_description` are derived automatically on save rather than at read time so native reviews participate in the 200-character detailed-review rule.

## Motivation

At commit `6b19ecf`, all four catalog models require a non-null `wp_term_id`, `wp_user_id`, or `wp_post_id`, and `Brand.body_text`, `Brand.short_description`, and `Review.body_text` are only populated inside `manage.py import_wordpress`. Native Django rows cannot be created without inventing synthetic WordPress IDs, and leaving `Review.body_text` empty would prevent native reviews from ever qualifying as detailed under `Length(Trim("body_text")) >= 200`.

## Goals

- **`A`**: Allow creating multiple `Industry`, `Reviewer`, `Brand`, and `Review` rows in Django with `wp_*_id=None`, while enforcing uniqueness on every non-null WordPress ID.
- **`B`**: Always derive `body_text` from `body_html` on every save that writes `body_html` (with no extra database query), leave deferred fields untouched when `body_html` is not written, and derive `Brand.short_description` from `body_text` only when `short_description` is empty.
- **`C`**: Protect Django-native rows (`wp_*_id IS NULL`) from `import_wordpress` `missing` counts and `--prune` deletions, and reject incoming WordPress rows that collide on `slug` with a plain-language message while skipping their reviews.

## Non-Goals

- **`A`**: Adding a runtime serializer fallback in `TopReviewField` (`SPEC__ca-wp-to-django--module--210-top-review-snippet.md`).
- **`B`**: Adding new HTTP endpoints for creating brands or reviews (`SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md`).
- **`C`**: Reversing `source_hash` or `short_description` update-preservation rules for WordPress-sourced rows (`SPEC__ca-wp-to-django--module--220-wordpress-content-import.md`).

## Decisions

| Decision | Value |
|----------|-------|
| **230.1 -- Nullable Unique WordPress IDs** | `Industry.wp_term_id`, `Reviewer.wp_user_id`, `Brand.wp_post_id`, and `Review.wp_post_id` are `IntegerField(unique=True, null=True, blank=True)`. Multiple `NULL` rows are allowed; non-null IDs remain unique ([models spec](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models)). |
| **230.2 -- Always Derive `body_text` From `body_html` on Save** | One shared rule for `Brand` and `Review` computes `body_text = plain_text(body_html)` on every save that writes `body_html`, with no extra database query. `body_text` is never set by hand when `body_html` is written; if `update_fields` includes `body_html`, `body_text` is added automatically (and generator `update_fields` are materialized once before Django reads them). Saving a row loaded with `only("name")` without editing `body_html` does not read or alter deferred fields. `Brand.short_description` stays editor-owned: filled only when empty ([top review spec](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions)). |
| **230.3 -- Scope Missing and Prune** | `import_wordpress` excludes `wp_*_id IS NULL` rows before checking empty-source `--prune` refusal, counting `missing`, or deleting under `--prune`, and `--prune` refuses to delete a missing WordPress `Brand` that still holds any Django-native `Review` (`wp_post_id IS NULL`), leaving that brand counted as `missing` (not `pruned`) with one plain line naming it and stating why ([import spec](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#rules-of-the-import)). |
| **230.4 -- Native Slug Collision** | When an incoming WordPress row collides on `slug` with a Django-native row, the WordPress row is `rejected` with a plain message naming the slug and model (`an industry`, `a brand`, or `a review`), any WordPress brands belonging to a rejected WordPress industry are also `rejected` (and their reviews `skipped`), any WordPress reviews of a rejected WordPress brand are `skipped`, the native row and its content stay untouched, and the command exits `1` ([import spec](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints)). |

## Design

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in RFC 2119.

### Schema and Migration

1. `Industry.wp_term_id`, `Reviewer.wp_user_id`, `Brand.wp_post_id`, and `Review.wp_post_id` MUST accept `NULL` (`null=True, blank=True`) and MUST retain `unique=True`.
2. `Brand.body_text`, `Review.body_text`, and `Brand.short_description` MUST allow blank values with `default=""`.
3. Migration `0003` MUST apply cleanly over `0002_source_hash`.

### Derived Plain Text and Short Description

1. Whenever `Brand.save()` or `Review.save()` writes `body_html` (either a full save where `body_html` is not deferred, or `save(update_fields=...)` containing `"body_html"`), `body_text` MUST be set to `plain_text(body_html)` with no extra database query. If `update_fields` was passed, `"body_text"` MUST be included in `update_fields`, and any generator passed as `update_fields` MUST be materialized once before Django consumes it.
2. This rule MUST hold on new rows, copied rows (`pk = None`, `_state.adding = True`), deferred loads (`only("id", "name")`, `defer("body_text")`), `refresh_from_db()` (including `refresh_from_db(fields=["body_html"])`), partial `update_fields` saves, and concurrent copies.
3. Saving a row loaded with `only("name")` without editing `body_html` MUST NOT read or change deferred fields.
4. When a `Brand` is saved with an empty `short_description` and non-empty `body_text`, `short_description` MUST be populated from `body_text` (first 22 words via `cut_words`, capped to fit the 500-character column). When `short_description` is already non-empty (such as after an editor `PATCH` or on a copied row unless cleared by the caller), `save()` MUST NOT overwrite it.
5. `QuerySet.bulk_create()`, `QuerySet.bulk_update()`, and `QuerySet.update()` bypass `save()` and are outside the automatic derivation guarantee.

### WordPress Import Interaction

1. `import_wordpress` MUST filter out rows where `wp_*_id IS NULL` before checking empty-source `--prune` refusal, computing `missing` counts, or deleting rows under `--prune` (so `--prune` does not refuse when the source has no rows of a type and the catalog holds only Django-native rows of that type). When `--prune` encounters a missing WordPress `Brand` that still holds one or more `Review` rows with `wp_post_id IS NULL`, `import_wordpress` MUST NOT delete that brand (avoiding `on_delete=CASCADE` loss of native reviews); the brand MUST remain counted as `missing` (not `pruned`), and `import_wordpress` MUST print one line naming the brand and stating why (`kept brand wp_post_id=<id>: holds reviews made in this app`).
2. When an incoming WordPress `Industry`, `Brand`, or `Review` fails to save because its `slug` already belongs to a row with `wp_*_id IS NULL`, `import_wordpress` MUST reject that WordPress row with the plain message ``rejected {kind} {key}={wp_id}: the slug `{slug}` belongs to {a|an} {kind} made in this app`` (`an industry`, `a brand`, `a review`), leave the Django-native row untouched, and exit `1`. When a WordPress `Industry` is rejected for a slug collision, every WordPress `Brand` of that industry is also `rejected` (because its industry was not imported) and those brands' WordPress reviews are `skipped`.
3. When a WordPress brand is rejected for a slug collision, its WordPress reviews MUST be counted as `skipped` (`skipped review wp_post_id=...: its brand wp_post_id=... was not imported`), none of them may be imported, and any existing Django-native reviews on the native brand remain untouched.
4. Running `import_wordpress` twice against an unchanged WordPress source MUST still report `unchanged` on the second run and produce identical `/api/brands/` JSON.

### Option B

| Choice | First Choice | Fallback | What Sends Build to Fallback |
|--------|--------------|----------|------------------------------|
| Auto-derive `body_text` on `body_html` saves | Always compute `plain_text(body_html)` in `save()` whenever `body_html` is written (zero extra queries) | PostgreSQL `GeneratedField` for `body_text` | `GeneratedField` cannot run Python `HTMLParser` and is not needed when `save()` handles derivation in-process |
| Multiple `NULL` values under `unique=True` | Standard `IntegerField(unique=True, null=True)` | Partial unique index `UniqueConstraint(fields=[...], condition=Q(...__isnull=False))` | Target PostgreSQL configuration treats `NULL` as non-distinct (e.g., `NULLS NOT DISTINCT`) |

## Acceptance Criteria

- **`I125-AC1`**: Given two `Industry`, two `Reviewer`, one `Brand`, and one `Review` created in Django with no `wp_*_id` and only `body_html` provided, When `GET /api/brands/` is requested, Then all rows save with `wp_*_id` as `None`, `body_text` and 22-word `short_description` are populated, and the API returns `200` with `short_description` and `top_review.snippet`. Planted fault: `short_description` or `body_text` remains empty when omitted on creation. Prior proof: none

- **`I125-AC2`**: Given a saved `Brand` and `Review`, When `save()` writes `body_html` (including on a copied row with `pk=None`, after `only("id", "name")`, `defer("body_text")`, `refresh_from_db(fields=["body_html"])`, or `save(update_fields=(f for f in ["body_html"]))`), Then `body_text` is always derived from `body_html` with no extra query while `Brand.short_description` stays unchanged when non-empty, and saving an `only("name")` row without editing `body_html` does not read or alter deferred fields. Planted fault: `save()` skips deriving `body_text` on edit/copy or exhausts a generator passed to `update_fields`. Prior proof: none

- **`I125-AC3`**: Given Django-native `Industry`, `Reviewer`, `Brand`, and `Review` rows (`wp_*_id=None`) alongside WordPress-imported rows, When `manage.py import_wordpress --prune` runs, Then all Django-native rows remain in the database and are counted as `missing 0, pruned 0`. Planted fault: `missing_and_prune` matches `wp_*_id IS NULL` rows and prunes them. Prior proof: none

- **`I125-AC4`**: Given a WordPress source imported once, When `manage.py import_wordpress` runs a second time with no source changes, Then every type reports `created 0, updated 0` and `unchanged` equal to its imported count, and `/api/brands/` output is unchanged. Planted fault: `source_hash` mismatches on the second run and re-updates unchanged rows. Prior proof: none

- **`I125-AC5`**: Given a Django-native `Brand` with slug `alpha` and its own `Review`, When `manage.py import_wordpress` runs with a WordPress brand using slug `alpha` and a review for it, Then the command exits `1`, prints ``rejected brand wp_post_id=777: the slug `alpha` belongs to a brand made in this app``, marks the WordPress brand's reviews `skipped` without importing them, and leaves the Django-native brand and its review untouched. Planted fault: `import_wordpress` prints a raw database constraint error instead of the plain-language message. Prior proof: none

- **`I125-AC6`**: Given an `Industry` with `wp_term_id=501`, When a second `Industry` is created with `wp_term_id=501`, Then the database raises `IntegrityError`. Planted fault: uniqueness on non-null WordPress IDs is dropped. Prior proof: none

- **`I125-AC7`**: Given a WordPress-imported `Brand` that holds a Django-native `Review` (`wp_post_id=None`), When that brand disappears from WordPress and `manage.py import_wordpress --prune` runs, Then neither the brand nor its native review is deleted, the brand is counted as `missing 1, pruned 0`, and stdout prints a line naming the brand and stating that it holds reviews made in this app. Planted fault: `--prune` deletes the brand and `on_delete=CASCADE` silently deletes the native review. Prior proof: none

## Budget

| Metric | Value | Source |
|--------|-------|--------|
| `test_count_max` | 11 | 11 tests in `backend/tests/acceptance/test_i125_module_230.py`: 6 criteria, 3 of them with a second test for a case the criterion does not name (a prune that still removes WordPress rows, a slug changed to a native one, the industry and review kinds), plus the schema and migration test and one test for every way a row is loaded, edited, and saved. The earlier 9 was `ceil(6 * 1.5)`. |
| `runtime_seconds_max` | 30 | 27.2s measured for all 11 tests on PostgreSQL 18 through Docker Compose (`docker compose exec` per step; the six import tests take 2.5s to 3.7s each). The earlier 5 was a SQLite figure. |

## Not Proven

- Full Docker Compose acceptance test suite (`backend/tests/acceptance/`) against live PostgreSQL and WordPress containers: not run in the sandbox VM.
- PostgreSQL `UNIQUE` index behavior with multiple `NULL` rows in a live PostgreSQL container: not run in the sandbox VM (verified on SQLite).

## Drawbacks

- **Migration `0003` rollback:** Once rows with `wp_*_id IS NULL` exist, reversing `migrate catalog 0002` fails with `IntegrityError` (`NOT NULL constraint failed`) until `NULL` rows are deleted or backfilled.
- **`bulk_create()`, `bulk_update()`, and `QuerySet.update()`:** All three bypass `Model.save()`, so callers using bulk ORM methods must supply `body_text` and `short_description` explicitly.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 15 2026 | v1 | Initial draft folding Spec 240 into Spec 230 with nullable WordPress IDs and `save()` derivation. |
| Dec 15 2026 | v2 | Updated per `@Helper - MacBook Pro (adbf8def)` review: added `from_db()` edit detection, plain-language slug collision message, `skipped` reviews for rejected brands, `I125-AC*` criteria, `Budget` table, `Option B` table, and moved `0002` rollback to `Drawbacks`. |
| Dec 15 2026 | v3 | Replaced load-time `from_db()` caching with a single shared stored-row comparison in `save()` so deferred loads (`only`/`defer`), `refresh_from_db()`, and partial `update_fields` saves all refresh `body_text` while `only("name")` saves leave deferred fields untouched. |
| Dec 15 2026 | v4 | Budget now states the measured 11 tests and 27.2s on PostgreSQL through Docker, with its source. |
| Dec 15 2026 | v5 | Prevented `--prune` from deleting a WordPress brand that holds Django-native reviews (`230.3`, `I125-AC7`); simplified `230.2` so `body_text` is always derived from `body_html` on save without an extra query; capped derived `short_description` at 500 chars; scoped empty-source `--prune` refusal to WordPress rows; fixed `an industry` wording; documented industry-collision cascade and `bulk_update()`. |
