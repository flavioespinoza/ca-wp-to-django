# Evidence: Module 410 -- Server-Rendered Pages (Issue #30)

**Spec:** `docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md` (v3)
**Red Commit:** `2352dfa` (`26 failed in 24.06s`)
**Green Run:** `26 passed in 24.42s` (all 98 acceptance tests across modules 100, 200, 210, 220, and 410: `98 passed in 113.50s`)
**Test Budget:** `26/39` tests, `24.42s/210.00s`
**Seal Note:** Two lint/docstring lines were added to `backend/tests/acceptance/test_i30_module_410.py` after `2352dfa` (`TreeBuilder.__init__` docstring for `D107` and `strict=True` on `zip()` for `B905`); no assertion or test logic changed.

## Criteria Coverage

| Criterion | Failed Before | Passes Now | Caught Fault | Test | Notes |
|---|---|---|---|---|---|
| [`I30-AC1`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L136) | Yes | Yes | Yes | [`test_i30_ac1_homepage_has_one_h1`](../../backend/tests/acceptance/test_i30_module_410.py#L352) | Site header title changed to `<h1>` -> `len(h1s) == 1` failed (`rc=1`). |
| [`I30-AC2`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L137) | Yes | Yes | Yes | [`test_i30_ac2_featured_brands_sorted_by_computed_average`](../../backend/tests/acceptance/test_i30_module_410.py#L366) | Ordered by `wp_average_rating` -> `High Computed` no longer first (`rc=1`). |
| [`I30-AC3`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L138) | Yes | Yes | Yes | [`test_i30_ac3_featured_brands_includes_unrated_last`](../../backend/tests/acceptance/test_i30_module_410.py#L390) | Filtered `review_count__gt=0` -> `Unrated` dropped (`rc=1`). |
| [`I30-AC4`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L139) | Yes | Yes | Yes | [`test_i30_ac4_featured_brands_capped_at_six`](../../backend/tests/acceptance/test_i30_module_410.py#L416) | Removed `[:6]` slice -> 7 cards rendered (`rc=1`). |
| [`I30-AC5`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L140) | Yes | Yes | Yes | [`test_i30_ac5_recent_reviews_six_newest_with_links`](../../backend/tests/acceptance/test_i30_module_410.py#L431) | Ordered by `-id` -> wrong review order (`rc=1`). |
| [`I30-AC6`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L141) | Yes | Yes | Yes | [`test_i30_ac6_recent_review_excerpt_24_words_plain`](../../backend/tests/acceptance/test_i30_module_410.py#L463) | Cut from `body_html` -> `<` in excerpt (`rc=1`). |
| [`I30-AC7`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L142) | Yes | Yes | Yes | [`test_i30_ac7_brand_page_url_and_h1`](../../backend/tests/acceptance/test_i30_module_410.py#L482) | Route changed to `/brands/<slug>/` -> 404 (`rc=1`). |
| [`I30-AC8`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L143) | Yes | Yes | Yes | [`test_i30_ac8_brand_page_computed_rating_and_count`](../../backend/tests/acceptance/test_i30_module_410.py#L496) | Rendered `wp_average_rating` -> `4.2` instead of `3.9` (`rc=1`). |
| [`I30-AC9`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L144) | Yes | Yes | Yes | [`test_i30_ac9_brand_page_stars_floor_not_round`](../../backend/tests/acceptance/test_i30_module_410.py#L514) | Used `round(val)` -> 5 full stars instead of 4 (`rc=1`). |
| [`I30-AC10`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L145) | Yes | Yes | Yes | [`test_i30_ac10_unrated_brand_page`](../../backend/tests/acceptance/test_i30_module_410.py#L531) | Missing average rendered as `0.0` instead of `Not yet rated` (`rc=1`). |
| [`I30-AC11`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L146) | Yes | Yes | Yes | [`test_i30_ac11_brand_page_pagination_20_per_page`](../../backend/tests/acceptance/test_i30_module_410.py#L548) | Count used `page_obj.object_list | length` -> `(20 reviews)` (`rc=1`). |
| [`I30-AC12`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L147) | Yes | Yes | Yes | [`test_i30_ac12_brand_page_past_end_404`](../../backend/tests/acceptance/test_i30_module_410.py#L564) | Used `paginator.get_page()` -> `?page=3` returned 200 (`rc=1`). |
| [`I30-AC13`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L148) | Yes | Yes | Yes | [`test_i30_ac13_brand_page_reviews_newest_first`](../../backend/tests/acceptance/test_i30_module_410.py#L577) | Ordered brand reviews by `id` -> oldest first (`rc=1`). |
| [`I30-AC14`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L149) | Yes | Yes | Yes | [`test_i30_ac14_brand_body_sanitized`](../../backend/tests/acceptance/test_i30_module_410.py#L599) | Used ` | safe` on brand body -> `<script>` rendered (`rc=1`). |
| [`I30-AC15`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L150) | Yes | Yes | Yes | [`test_i30_ac15_review_body_on_brand_page_sanitized`](../../backend/tests/acceptance/test_i30_module_410.py#L614) | Used ` | safe` on brand-page review body -> `<script>` rendered (`rc=1`). |
| [`I30-AC16`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L151) | Yes | Yes | Yes | [`test_i30_ac16_review_body_on_review_page_sanitized`](../../backend/tests/acceptance/test_i30_module_410.py#L636) | Used ` | safe` on review-page body -> `<script>` rendered (`rc=1`). |
| [`I30-AC17`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L152) | Yes | Yes | Yes | [`test_i30_ac17_hostile_attributes_and_javascript_href_stripped`](../../backend/tests/acceptance/test_i30_module_410.py#L658) | Allowed `onclick` attribute -> `onclick` survived (`rc=1`). |
| [`I30-AC18`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L153) | Yes | Yes | Yes | [`test_i30_ac18_title_escaped_once`](../../backend/tests/acceptance/test_i30_module_410.py#L675) | Used ` | safe` on review title `h1` -> unescaped `<b>` (`rc=1`). |
| [`I30-AC19`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L154) | Yes | Yes | Yes | [`test_i30_ac19_website_link_scheme_and_rel`](../../backend/tests/acceptance/test_i30_module_410.py#L689) | Rendered `javascript:alert(1)` link -> hostile `href` found (`rc=1`). |
| [`I30-AC20`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L155) | Yes | Yes | Yes | [`test_i30_ac20_review_page_51_char_slug`](../../backend/tests/acceptance/test_i30_module_410.py#L715) | Route changed to `/reviews/<slug>/` -> 404 (`rc=1`). |
| [`I30-AC21`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L156) | Yes | Yes | Yes | [`test_i30_ac21_uppercase_slug_301_lowercase`](../../backend/tests/acceptance/test_i30_module_410.py#L731) | Disabled lowercase `301` redirect -> 404 (`rc=1`). |
| [`I30-AC22`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L157) | Yes | Yes | Yes | [`test_i30_ac22_missing_brand_404_with_header`](../../backend/tests/acceptance/test_i30_module_410.py#L742) | Unhandled `None` brand -> 500 (`rc=1`). |
| [`I30-AC23`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L158) | Yes | Yes | Yes | [`test_i30_ac23_seo_title_and_meta_description`](../../backend/tests/acceptance/test_i30_module_410.py#L755) | `<title>` always `brand.name` -> missed `seo_title` (`rc=1`). |
| [`I30-AC24`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L159) | Yes | Yes | Yes | [`test_i30_ac24_stylesheet_served_by_whitenoise`](../../backend/tests/acceptance/test_i30_module_410.py#L781) | Disabled `WhiteNoiseMiddleware` -> stylesheet 404 (`rc=1`). |
| [`I30-AC25`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L160) | Yes | Yes | Yes | [`test_i30_ac25_only_class_map_classes_and_no_style_attr`](../../backend/tests/acceptance/test_i30_module_410.py#L800) | Used old class `grid` -> unknown class flagged (`rc=1`). |
| [`I30-AC26`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L161) | Yes | Yes | Yes | [`test_i30_ac26_byline_without_location_has_no_comma`](../../backend/tests/acceptance/test_i30_module_410.py#L816) | Always printed `, ` after reviewer name -> comma present (`rc=1`). |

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
