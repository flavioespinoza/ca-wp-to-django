# Evidence: Module 410 -- Server-Rendered Pages (Issue #30)

**Spec:** `docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md` (v3)
**Red Commit:** `2352dfa` (`26 failed in 24.06s`)
**Green Run:** `26 passed in 24.42s` (all 98 acceptance tests across modules 100, 200, 210, 220, and 410: `98 passed in 113.50s`)
**Test Budget:** `26/39` tests, `24.42s/210.00s`
**Seal Note:** Two lint/docstring lines were added to `backend/tests/acceptance/test_i30_module_410.py` after `2352dfa` (`TreeBuilder.__init__` docstring for `D107` and `strict=True` on `zip()` for `B905`); no assertion or test logic changed.

## Criteria Coverage

| Criterion | Failed Before | Passes Now | Caught Fault | Notes |
|---|---|---|---|---|
| `I30-AC1` | Yes | Yes | Yes | Site header title changed to `<h1>` -> `len(h1s) == 1` failed (`rc=1`). |
| `I30-AC2` | Yes | Yes | Yes | Ordered by `wp_average_rating` -> `High Computed` no longer first (`rc=1`). |
| `I30-AC3` | Yes | Yes | Yes | Filtered `review_count__gt=0` -> `Unrated` dropped (`rc=1`). |
| `I30-AC4` | Yes | Yes | Yes | Removed `[:6]` slice -> 7 cards rendered (`rc=1`). |
| `I30-AC5` | Yes | Yes | Yes | Ordered by `-id` -> wrong review order (`rc=1`). |
| `I30-AC6` | Yes | Yes | Yes | Cut from `body_html` -> `<` in excerpt (`rc=1`). |
| `I30-AC7` | Yes | Yes | Yes | Route changed to `/brands/<slug>/` -> 404 (`rc=1`). |
| `I30-AC8` | Yes | Yes | Yes | Rendered `wp_average_rating` -> `4.2` instead of `3.9` (`rc=1`). |
| `I30-AC9` | Yes | Yes | Yes | Used `round(val)` -> 5 full stars instead of 4 (`rc=1`). |
| `I30-AC10` | Yes | Yes | Yes | Missing average rendered as `0.0` instead of `Not yet rated` (`rc=1`). |
| `I30-AC11` | Yes | Yes | Yes | Count used `page_obj.object_list|length` -> `(20 reviews)` (`rc=1`). |
| `I30-AC12` | Yes | Yes | Yes | Used `paginator.get_page()` -> `?page=3` returned 200 (`rc=1`). |
| `I30-AC13` | Yes | Yes | Yes | Ordered brand reviews by `id` -> oldest first (`rc=1`). |
| `I30-AC14` | Yes | Yes | Yes | Used `|safe` on brand body -> `<script>` rendered (`rc=1`). |
| `I30-AC15` | Yes | Yes | Yes | Used `|safe` on brand-page review body -> `<script>` rendered (`rc=1`). |
| `I30-AC16` | Yes | Yes | Yes | Used `|safe` on review-page body -> `<script>` rendered (`rc=1`). |
| `I30-AC17` | Yes | Yes | Yes | Allowed `onclick` attribute -> `onclick` survived (`rc=1`). |
| `I30-AC18` | Yes | Yes | Yes | Used `|safe` on review title `h1` -> unescaped `<b>` (`rc=1`). |
| `I30-AC19` | Yes | Yes | Yes | Rendered `javascript:alert(1)` link -> hostile `href` found (`rc=1`). |
| `I30-AC20` | Yes | Yes | Yes | Route changed to `/reviews/<slug>/` -> 404 (`rc=1`). |
| `I30-AC21` | Yes | Yes | Yes | Disabled lowercase `301` redirect -> 404 (`rc=1`). |
| `I30-AC22` | Yes | Yes | Yes | Unhandled `None` brand -> 500 (`rc=1`). |
| `I30-AC23` | Yes | Yes | Yes | `<title>` always `brand.name` -> missed `seo_title` (`rc=1`). |
| `I30-AC24` | Yes | Yes | Yes | Disabled `WhiteNoiseMiddleware` -> stylesheet 404 (`rc=1`). |
| `I30-AC25` | Yes | Yes | Yes | Used old class `grid` -> unknown class flagged (`rc=1`). |
| `I30-AC26` | Yes | Yes | Yes | Always printed `, ` after reviewer name -> comma present (`rc=1`). |

## Rules And Probes

- **`A`**: `One Place Marks Text Safe (Rule B)` -- `rg -n "mark_safe|\|safe|autoescape" backend/catalog backend/config` returned only `backend/catalog/templatetags/catalog_pages.py`:
  - `14:from django.utils.safestring import mark_safe`
  - `28:    return mark_safe(clean_html(value))`
- **`B`**: `Option B` -- none taken; all four Option A choices (`nh3==0.3.8`, `whitenoise==6.12.0` with `CompressedManifestStaticFilesStorage`, SCSS build stage in `backend/Dockerfile`, and `301` lowercase redirect) succeeded.
- **`C`**: `SQL Queries Per Page (Spec Not Proven B)` -- measured via `CaptureQueriesContext` in `manage.py shell`:
  - `home /: status=200 queries=2`
  - `brand /brand/brand-01/: status=200 queries=3`
  - `review /review/review-1/: status=200 queries=1`

## Not Proven

- **`A`**: `How The Pages Look` -- criteria parse HTML markup; visual rendering is not checked.
- **`B`**: `Queries Per Page` -- measured via `CaptureQueriesContext` above (`home`: 2, `brand`: 3, `review`: 1), not held by an acceptance test.
- **`C`**: `The Allow-List Against Every Attack` -- two hostile payloads tested; protection rests on `nh3==0.3.8`.
- **`D`**: `Real Data` -- criteria run on planted rows; imported WordPress data rendering is verified after `import_wordpress` runs.
- **`E`**: `Caching` -- hashed stylesheet filename is served; cache headers are not asserted.
- **`F`**: `Accessibility Beyond Structure` -- `h1`, landmarks, and star `aria-label` are checked; contrast and keyboard order are not.
