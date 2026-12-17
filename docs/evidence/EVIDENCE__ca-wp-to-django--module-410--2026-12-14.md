# Evidence: Module 410 -- Server-Rendered Pages (Issue #30)

**Spec:** `docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md` (v3)
**Red Commit:** `2352dfa` (`26 failed in 24.06s`)
**Green Run:** `26 passed in 24.42s` (all 98 acceptance tests across modules 100, 200, 210, 220, and 410: `98 passed in 113.50s`)
**Test Budget:** `26/39` tests, `24.42s/210.00s`
**Seal Note:** Two lint/docstring lines were added to `backend/tests/acceptance/test_i30_module_410.py` after `2352dfa` (`TreeBuilder.__init__` docstring for `D107` and `strict=True` on `zip()` for `B905`); no assertion or test logic changed.

**Changed on Dec 15 2026 for issue `#111`.** The pages print the old theme's class names, so the tests that read a class name read the new one. No assertion of this file was dropped: each changed line reads the same thing under its new name. That was not true of the whole issue. Module 400's check of the stylesheet these pages are served was lost for a time, the first review of pull request #113 caught it, and it has been put back: [The Check That Was Lost](EVIDENCE__ca-wp-to-django--issue-111--2026-12-15.md#the-check-that-was-lost). The faults of the changed tests were planted again and caught: [the evidence of issue #111](EVIDENCE__ca-wp-to-django--issue-111--2026-12-15.md#every-sealed-test-changed-and-why). The links below point at the lines as they are now.

**Changed on Dec 15 2026 for issue `#129`.** `I30-AC11` also reads the class `page-numbers` on each page link and `aria-current` on the current page, because both could be removed and every test stayed green. No other line changed. The planted faults and what caught them: [the evidence of issue #111](EVIDENCE__ca-wp-to-django--issue-111--2026-12-15.md#ten-faults-the-tests-missed-planted-and-caught-issue-129). Links below point at the lines as they are now.

## Criteria Coverage

| Criterion | Failed Before | Passes Now | Caught Fault | Test | Notes |
|---|---|---|---|---|---|
| [`I30-AC1`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L137) | Yes | Yes | Yes | [`test_i30_ac1_homepage_has_one_h1`](../../backend/tests/acceptance/test_i30_module_410.py#L340) | Site header title changed to `<h1>` -> `len(h1s) == 1` failed (`rc=1`). |
| [`I30-AC2`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L138) | Yes | Yes | Yes | [`test_i30_ac2_featured_brands_sorted_by_computed_average`](../../backend/tests/acceptance/test_i30_module_410.py#L354) | Ordered by `wp_average_rating` -> `High Computed` no longer first (`rc=1`). |
| [`I30-AC3`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L139) | Yes | Yes | Yes | [`test_i30_ac3_featured_brands_includes_unrated_last`](../../backend/tests/acceptance/test_i30_module_410.py#L378) | Filtered `review_count__gt=0` -> `Unrated` dropped (`rc=1`). |
| [`I30-AC4`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L140) | Yes | Yes | Yes | [`test_i30_ac4_featured_brands_capped_at_six`](../../backend/tests/acceptance/test_i30_module_410.py#L404) | Removed `[:6]` slice -> 7 cards rendered (`rc=1`). |
| [`I30-AC5`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L141) | Yes | Yes | Yes | [`test_i30_ac5_recent_reviews_six_newest_with_links`](../../backend/tests/acceptance/test_i30_module_410.py#L419) | Ordered by `-id` -> wrong review order (`rc=1`). |
| [`I30-AC6`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L142) | Yes | Yes | Yes | [`test_i30_ac6_recent_review_excerpt_24_words_plain`](../../backend/tests/acceptance/test_i30_module_410.py#L451) | Cut from `body_html` -> `<` in excerpt (`rc=1`). |
| [`I30-AC7`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L143) | Yes | Yes | Yes | [`test_i30_ac7_brand_page_url_and_h1`](../../backend/tests/acceptance/test_i30_module_410.py#L470) | Route changed to `/brands/<slug>/` -> 404 (`rc=1`). |
| [`I30-AC8`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L144) | Yes | Yes | Yes | [`test_i30_ac8_brand_page_computed_rating_and_count`](../../backend/tests/acceptance/test_i30_module_410.py#L484) | Rendered `wp_average_rating` -> `4.2` instead of `3.9` (`rc=1`). |
| [`I30-AC9`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L145) | Yes | Yes | Yes | [`test_i30_ac9_brand_page_stars_floor_not_round`](../../backend/tests/acceptance/test_i30_module_410.py#L502) | Used `round(val)` -> 5 full stars instead of 4 (`rc=1`). |
| [`I30-AC10`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L146) | Yes | Yes | Yes | [`test_i30_ac10_unrated_brand_page`](../../backend/tests/acceptance/test_i30_module_410.py#L519) | Missing average rendered as `0.0` instead of `Not yet rated` (`rc=1`). |
| [`I30-AC11`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L147) | Yes | Yes | Yes | [`test_i30_ac11_brand_page_pagination_20_per_page`](../../backend/tests/acceptance/test_i30_module_410.py#L536) | Count used `page_obj.object_list | length` -> `(20 reviews)` (`rc=1`). |
| [`I30-AC12`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L148) | Yes | Yes | Yes | [`test_i30_ac12_brand_page_past_end_404`](../../backend/tests/acceptance/test_i30_module_410.py#L559) | Used `paginator.get_page()` -> `?page=3` returned 200 (`rc=1`). |
| [`I30-AC13`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L149) | Yes | Yes | Yes | [`test_i30_ac13_brand_page_reviews_newest_first`](../../backend/tests/acceptance/test_i30_module_410.py#L572) | Ordered brand reviews by `id` -> oldest first (`rc=1`). |
| [`I30-AC14`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L150) | Yes | Yes | Yes | [`test_i30_ac14_brand_body_sanitized`](../../backend/tests/acceptance/test_i30_module_410.py#L594) | Used ` | safe` on brand body -> `<script>` rendered (`rc=1`). |
| [`I30-AC15`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L151) | Yes | Yes | Yes | [`test_i30_ac15_review_body_on_brand_page_sanitized`](../../backend/tests/acceptance/test_i30_module_410.py#L609) | Used ` | safe` on brand-page review body -> `<script>` rendered (`rc=1`). |
| [`I30-AC16`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L152) | Yes | Yes | Yes | [`test_i30_ac16_review_body_on_review_page_sanitized`](../../backend/tests/acceptance/test_i30_module_410.py#L631) | Used ` | safe` on review-page body -> `<script>` rendered (`rc=1`). |
| [`I30-AC17`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L153) | Yes | Yes | Yes | [`test_i30_ac17_hostile_attributes_and_javascript_href_stripped`](../../backend/tests/acceptance/test_i30_module_410.py#L653) | Allowed `onclick` attribute -> `onclick` survived (`rc=1`). |
| [`I30-AC18`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L154) | Yes | Yes | Yes | [`test_i30_ac18_title_escaped_once`](../../backend/tests/acceptance/test_i30_module_410.py#L670) | Used ` | safe` on review title `h1` -> unescaped `<b>` (`rc=1`). |
| [`I30-AC19`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L155) | Yes | Yes | Yes | [`test_i30_ac19_website_link_scheme_and_rel`](../../backend/tests/acceptance/test_i30_module_410.py#L684) | Rendered `javascript:alert(1)` link -> hostile `href` found (`rc=1`). |
| [`I30-AC20`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L156) | Yes | Yes | Yes | [`test_i30_ac20_review_page_51_char_slug`](../../backend/tests/acceptance/test_i30_module_410.py#L710) | Route changed to `/reviews/<slug>/` -> 404 (`rc=1`). |
| [`I30-AC21`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L157) | Yes | Yes | Yes | [`test_i30_ac21_uppercase_slug_301_lowercase`](../../backend/tests/acceptance/test_i30_module_410.py#L726) | Disabled lowercase `301` redirect -> 404 (`rc=1`). |
| [`I30-AC22`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L158) | Yes | Yes | Yes | [`test_i30_ac22_missing_brand_404_with_header`](../../backend/tests/acceptance/test_i30_module_410.py#L737) | Unhandled `None` brand -> 500 (`rc=1`). |
| [`I30-AC23`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L159) | Yes | Yes | Yes | [`test_i30_ac23_seo_title_and_meta_description`](../../backend/tests/acceptance/test_i30_module_410.py#L750) | `<title>` always `brand.name` -> missed `seo_title` (`rc=1`). |
| [`I30-AC24`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L160) | Yes | Yes | Yes | [`test_i30_ac24_stylesheet_served_by_whitenoise`](../../backend/tests/acceptance/test_i30_module_410.py#L776) | Disabled `WhiteNoiseMiddleware` -> stylesheet 404 (`rc=1`). |
| [`I30-AC25`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L161) | Yes | Yes | Yes | [`test_i30_ac25_only_class_map_classes_and_no_style_attr`](../../backend/tests/acceptance/test_i30_module_410.py#L795) | Used replaced class `card-grid` -> unknown class flagged (`rc=1`). |
| [`I30-AC26`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L162) | Yes | Yes | Yes | [`test_i30_ac26_byline_without_location_has_no_comma`](../../backend/tests/acceptance/test_i30_module_410.py#L811) | Always printed `, ` after reviewer name -> comma present (`rc=1`). |
| [`I116-AC3`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L163) | not shown | Yes | not shown | [`I116-AC3 test`](../../frontend/tests/acceptance/test-i116-watermark.mjs#L75) | Red commit: not shown. Green commit: `c4c05d7..b657432` and `c6962a7` (`run-i116-e2e`: 3/3 each in production, development, preview on Dec 15 and Dec 16 2026). Planted fault: not shown. |
| [`I116-AC4`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L164) | not shown | Yes | not shown | [`I116-AC4 test`](../../frontend/tests/acceptance/test-i116-watermark.mjs#L162) | Red commit: not shown. Green commit: `c4c05d7..b657432` and `c6962a7` (`run-i116-e2e`: 3/3 each in production, development, preview on Dec 15 and Dec 16 2026). Planted fault: not shown. |
| [`I116-AC5`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L165) | Yes | Yes | not shown | [`I116-AC5 test`](../../frontend/tests/acceptance/test-i116-watermark.mjs#L215) | Red commits: `80c0533` (centered watermark, #116), `fb2800f` (12 percent opacity, #146), `7d7d980` (0.10 opacity, #146), `2644550` (`min(12.5vw, 190px)`, #146). Green commits: `7f57835` (#116), `63372e9` (12 percent, #146), `1f83fe5` (0.10, #146), `571fcf5` (`min(12.5vw, 190px)`, #146). Planted fault: not shown. |
| [`I118-AC7`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L166) | not shown | Yes | not shown | [`test_i118_ac7_all_standard_pages_end_with_site_name_suffix`](../../backend/tests/acceptance/test_i118_titles_and_snippets.py#L330), [`test_i118_ac7_brand_seo_title_used_verbatim_without_suffix`](../../backend/tests/acceptance/test_i118_titles_and_snippets.py#L350) | Red commit: not shown. Green commit: not shown (passed in full backend run, 172 passed on Dec 16 2026). Planted fault: not shown. |
| [`I131-AC7`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L167) | not shown | Yes | not shown | [`test_i131_ac7_uppercase_brand_and_review_redirects_preserve_query_string`](../../backend/tests/acceptance/test_i131_module_410.py#L135), [`test_i131_ac7_crafted_uppercase_slug_cannot_redirect_off_site`](../../backend/tests/acceptance/test_i131_module_410.py#L156) | Red commit: not shown. Green commit: `5478df0` (passed in full backend run, 172 passed on Dec 16 2026). Planted fault: not shown. |
| [`I146-AC1`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L168) | Yes | Yes | not shown | [`I146-AC1 test`](../../frontend/tests/acceptance/test-i146-not-found-band.mjs#L56), [`I146-AC1 wide font test`](../../frontend/tests/acceptance/test-i146-not-found-band.mjs#L388) | Red commits: `fb2800f` (every letter fits inside band, #146) and `2644550` (font-independent `0.70em` wide-font fit, #146). Green commits: `63372e9` (full-width `brand-hero` on 404, #146) and `571fcf5` (`min(12.5vw, 190px)`, #146). Planted fault: not shown. |
| [`I146-AC2`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L169) | Yes | Yes | not shown | [`I146-AC2 test`](../../frontend/tests/acceptance/test-i146-not-found-band.mjs#L107) | Red commit: `fb2800f` (full-width top band on all five page kinds, #146). Green commit: `63372e9` (full-width `brand-hero` on 404, #146). Planted fault: not shown. |
| [`I146-AC3`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#L170) | Yes | Yes | not shown | [`I146-AC3 test`](../../frontend/tests/acceptance/test-i146-not-found-band.mjs#L149) | Red commits: `fb2800f` (12 percent opacity, #146) and `7d7d980` (0.10 opacity, #146). Green commits: `63372e9` (0.12 opacity, #146) and `1f83fe5` (0.10 opacity, #146). Planted fault: not shown. |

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
- **`G`**: `I116-AC3` Red Run And Planted Fault -- red commit and planted fault run are not shown in the recorded logs.
- **`H`**: `I116-AC4` Red Run And Planted Fault -- red commit and planted fault run are not shown in the recorded logs.
- **`I`**: `I116-AC5` Planted Fault -- separate planted-fault run is not shown in the recorded logs.
- **`J`**: `I118-AC7` Red Run, Green Commit, And Planted Fault -- red commit, green commit, and planted fault run are not shown in the recorded logs.
- **`K`**: `I131-AC7` Red Run And Planted Fault -- red commit and planted fault run are not shown in the recorded logs.
- **`L`**: `I146-AC1` Planted Fault -- separate planted-fault run is not shown in the recorded logs.
- **`M`**: `I146-AC2` Planted Fault -- separate planted-fault run is not shown in the recorded logs.
- **`N`**: `I146-AC3` Planted Fault -- separate planted-fault run is not shown in the recorded logs.
