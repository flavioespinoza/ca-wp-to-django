# Evidence: Issue 111, The SCSS On The Theme's Own Class Names

**File:** `docs/evidence/EVIDENCE__ca-wp-to-django--issue-111--2026-12-15.md`

v1 | Tue Dec 15 2026 - 06:26 AM (MST)

Issue `#111`, branch `issue-111-scss-theme-names`, from `main` at `6b19ecf`. Decision [D41](../logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it). Specs: [400](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md) v6, [410](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md) v4, and [420](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md) v4. Red commit `af91221`. Code commits `5030c92` (theme layer), `d5ff84c` (Django compile), `90fce1e` (app layer), `c7efe46` (HTML), and `87837f7` (a card cannot outgrow its column).

## Commands

- **`A`**: `Where It Ran` -- a git worktree, with its own compose project and its own ports, on Docker. Both sites held the content of `db/dump.sql`, imported fresh.
- **`B`**: `Red` -- at `af91221`, with the code as `main` held it: the nine new tests `9 failed, 0 passed`. Of the changed sealed tests, module 400's `10 failed, 1 passed`, module 410's `10 failed, 16 passed`, and module 420's `2 failed, 24 passed`.
- **`C`**: `The Swap Test` -- `frontend/tests/acceptance/run-i111-e2e.sh`: `36 pairs of pictures compared, 0 differ`. Nine WordPress pages at 1280, 768, 640, and 390 pixels wide, two pixels to the point, and not one pixel changed. With one padding changed by 2 pixels, `1135120 pixels differ`.
- **`D`**: `Our Pages` -- the same script: `1098 WordPress elements read, 104 listed differences, 0 unlisted`. The list is below.
- **`E`**: `Issue #106` -- the same script: `2 passed`.
- **`F`**: `The Compile` -- `node --test frontend/tests/acceptance/test-i111-compile.test.mjs`: `4 passed`.
- **`G`**: `Everything Else` -- module 400: host `2 passed`, container `11 passed`. Backend, modules 100 to 410: `117 passed`. Auth: `33 passed`. Shared library: `18 passed, 1 deselected` and `6 passed`. Module 420: `26 passed` in the browser and `3 passed` unit tests. Ruff, the docstring gate, the spec gate, the evidence gate, and the proof links pass.

## Table

| Criterion | Failed before | Passes now | Caught its fault | Test | Planted fault, as applied | Fault run output (one line) |
|-----------|---------------|------------|------------------|------|---------------------------|-----------------------------|
| [`I111-AC1`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#how-equivalence-is-checked) | yes | yes | yes | [`test-i111-swap.mjs`](../../frontend/tests/acceptance/test-i111-swap.mjs#L85) | `.card` padding changed from `22px` to `24px` in the compiled file | `I111-AC2` plants it on every run: `1135120 pixels differ with the fault planted` |
| [`I111-AC2`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#how-equivalence-is-checked) | yes | yes | yes | [`test-i111-swap.mjs`](../../frontend/tests/acceptance/test-i111-swap.mjs#L101) | none to plant: this test is the fault for `I111-AC1` | red before the code: `The theme layer is not compiled` |
| [`I111-AC3`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#how-equivalence-is-checked) | yes | yes | yes | [`test-i111-pages-match.mjs`](../../frontend/tests/acceptance/test-i111-pages-match.mjs#L196) | the badge's wrapper removed from `home.html` | `home at 1280, .badge, width: 82.03 -> 291.33` |
| [`I111-AC4`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command) | yes | yes | yes | [`test-i111-compile.test.mjs`](../../frontend/tests/acceptance/test-i111-compile.test.mjs#L40) | `theme.scss` made to load the app layer | `The theme layer holds a rule of the app layer` |
| [`I111-AC5`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command) | yes | yes | yes | [`test-i111-compile.test.mjs`](../../frontend/tests/acceptance/test-i111-compile.test.mjs#L55) | the command made to ignore a failed compile | `The command exited 0 on an undefined variable` |
| [`I111-AC6`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command) | yes | yes | yes | [`test-i111-compile.test.mjs`](../../frontend/tests/acceptance/test-i111-compile.test.mjs#L71) | the same | `The image was built with an undefined variable in the SCSS` |
| [`I111-AC7`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#decisions) | yes | yes | yes | [`test-i111-compile.test.mjs`](../../frontend/tests/acceptance/test-i111-compile.test.mjs#L89) | the final image built from the compile stage | `The input did not match the regular expression /^None None$/m` |
| [`I106-AC1`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-app-layer) | yes | yes | yes | [`test-i106-card-overflow.mjs`](../../frontend/tests/acceptance/test-i106-card-overflow.mjs#L17) | the wrap rule removed from `app/_card.scss`; then the card also let grow | `card overflows horizontally: scrollWidth=1461 > clientWidth=335`; `card grew past its column: cardWidth=1557.0625 > gridColumn=337.328125` |
| [`I106-AC2`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-app-layer) | yes | yes | yes | [`test-i106-card-overflow.mjs`](../../frontend/tests/acceptance/test-i106-card-overflow.mjs#L55) | `list-style: disc` in `app/_grid.scss` | `expected ul list-style-type none, got disc` |

## Every Difference That Remains

Our home, brands, brand, and review pages against WordPress, at 1280 and 390 pixels wide. The test holds this list, and fails on a difference that is not in it and on an entry that no longer applies.

| Page | Difference | Reason |
|------|------------|--------|
| all | No Reviews and no About link in the menu | Those pages are not part of this issue. |
| home | No "All reviews" link | The same. |
| all | The site name is not a heading | A page has one `h1` (decision `410.11`). |
| home, brands, brand | The rating, its stars, and the order of the brand cards | Ours is computed from the reviews; WordPress shows a stored number ([D16](../logs/LOG__ca-wp-to-django--decisions.md#d16-the-derived-rating-is-built-and-waits-on-the-companys-sign-off)). |
| brand, review | Straight quotes in the body | WordPress turns them into curly ones when it prints. We print the stored text. |
| review | No "Posted by" | It repeated the reviewer's name (decision `410.7`). |
| brands | No headquarters on a card | The API does not return it, and the API does not change here. |
| brands | The filter, the sort, the Results heading, the count, the top review, and the paging buttons | What the brand list adds (module 420). |
| brands | The cards are a list, and the paging is a `nav` | For a screen reader. It looks the same. |
| all | A long word wraps inside its card | Issue `#106`. |

Once those are set aside, every other element the theme styles has the same text, width, height, and computed style on both sites.

## Every Sealed Test Changed, And Why

Three sealed files changed, only where they required the replaced class names, the replaced media query, or the npm compile. No assertion was dropped. Every changed check had its fault planted again and caught it.

| Test | What changed | Why |
|------|--------------|-----|
| Module 400, all | `sass` from npm is replaced by Django's `compile_scss` | npm compile |
| Module 400, `I31-AC2`, `I31-AC3` | They read `theme.css`, with one list of selectors to a row in place of old and new. The allowance for `flex-direction: row` is removed, because the media query no longer needs it, so the check is stricter | class names, media query |
| Module 400, `I31-AC4`, `I31-AC11` | The condition is `(max-width: 640px)`, and the mixin is `respond-below(narrow)` | media query |
| Module 400, `I31-AC7` | The theme layer's selectors must be exactly the reference's. The one-class rule now holds for the app layer, with `:focus-visible` allowed | class names |
| Module 400, `I31-AC8` | The lists trade places: the theme's names must be there, and the 34 names used before must not | class names |
| Module 400, `I31-AC9` | A theme partial may emit only the blocks the test lists for it. The one-block rule now holds for `app/`, where `_root` and `_focus` hold no class | class names |
| Module 400, `I31-AC10`, `I31-AC12` | They compile with Django's command. `I31-AC12` also asks Dart Sass itself for warnings, because the Python package keeps them to itself | npm compile |
| Module 410, `I30-AC2`, `AC3`, `AC5`, `AC6`, `AC8`, `AC9`, `AC10`, `AC13` to `AC16`, `AC20`, `AC26` | An element is found by the theme's class or tag: the `h3` of a card, `.excerpt`, `.rating-value`, `.star-full`, `.star-empty`, `.content`, `.review-body`, `.review-byline`, and the link inside `.brand-link` | class names |
| Module 410, `I30-AC25` | The allowed classes are the theme's, and three of the app layer's | class names |
| Module 420, `I29-AC2`, `I29-AC9` | `.rating-value`, `.excerpt`, and the card's `h3` | class names |
| Module 420, `I29-AC21` | The allowed classes are the theme's and the app layer's | class names |

`I31-AC5`, `I31-AC6`, the two host tests of module 400, and every other test of modules 410 and 420 are as they were sealed.

The new tests changed after their red commit too. `I111-AC3` was made to compare each element with its own counterpart; run against the old code in that form it still fails: `http://localhost:8000/ has no .grid`. `I106-AC1` gained a check, because a planted fault showed it could miss a card that grew with its text. `I111-AC5` and `I111-AC6` now build from the files as they stand.

## Not Proven

- **`A`**: `The README On A Fresh Clone` -- module 500's full test needs ports 8000, 8001, 8080, and 8081, which another stack held. Its seven tests that need no clone pass, and every README command this issue added was run by hand.
- **`B`**: `WordPress On Another Port` -- WordPress answers only at `localhost:8080`, so `I19-AC8` was read there and not on this run's own stack.
- **`C`**: `Other Browsers` -- the swap and the page comparison ran in Chromium, and the #106 and module 420 tests in WebKit. Firefox was not tried.
- **`D`**: `The Eye` -- a person still has to look at every page.
