# Evidence: Issue 111, The SCSS On The Theme's Own Class Names

**File:** `docs/evidence/EVIDENCE__ca-wp-to-django--issue-111--2026-12-15.md`

v3 | Tue Dec 15 2026 - 11:24 AM (MST)

Issue `#111`, branch `issue-111-scss-theme-names`, from `main` at `6b19ecf`. Decision [D41](../logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it). Specs: [400](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md) v7, [410](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md) v4, and [420](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md) v4. Red commit `af91221`. Code commits `5030c92` (theme layer), `d5ff84c` (Django compile), `90fce1e` (app layer), `c7efe46` (HTML), and `87837f7` (a card cannot outgrow its column). After the first review: red commit `0b62813`, code commit `40c8053`. After the visual check: red commit `72c302a`, code commit `23fe798`. For the number beside the stars: red commit `05ac684`, code commit `1c0db81`.

## Commands

- **`A`**: `Where It Ran` -- first a git worktree, then, for every result from item `C` on, a clone on a second Mac. Each had its own compose project and its own ports, on Docker. Both sites held the content of `db/dump.sql`, imported fresh.
- **`B`**: `Red` -- at `af91221`, with the code as `main` held it: the nine new tests `9 failed, 0 passed`. Of the changed sealed tests, module 400's `10 failed, 1 passed`, module 410's `10 failed, 16 passed`, and module 420's `2 failed, 24 passed`.
- **`C`**: `The Swap Test` -- `frontend/tests/acceptance/run-i111-e2e.sh`: `36 pairs of pictures compared, 0 differ`. Nine WordPress pages at 1280, 768, 640, and 390 pixels wide, two pixels to the point, and not one pixel changed. With one padding changed by 2 pixels, `1135120 pixels differ`.
- **`D`**: `Our Pages` -- the same script: `1138 WordPress elements read, 938 listed differences, 0 unlisted`, and `21 elements hovered on each site, 0 differences`. The list is below. Of the `938`, `894` are the one wrap style of issue `#106`, which every element inside a card, a review, or a page's own text inherits.
- **`E`**: `Issue #106` -- the same script: `3 passed`.
- **`F`**: `The Compile` -- `node --test frontend/tests/acceptance/test-i111-compile.test.mjs`: `5 passed`.
- **`G`**: `The Controls` -- the same script as `C`: `2 passed`, `33 pages looked at`. The sort box is `40.3` pixels tall in Chromium, Firefox, and WebKit.
- **`H`**: `The Stars` -- the same script: `1 passed`, `90 rows of stars read, 36 with a number beside them`, in the same three engines.
- **`I`**: `Everything Else` -- all on commit `1c0db81`. Module 400: host `2 passed`, container `12 passed`. Backend, modules 100 to 410: `116 passed, 1 failed`. The one is `I19-AC8`: that run had ports of its own, and WordPress answers only at `localhost:8080`. Run again with the README's ports, module 100 gives `8 passed`. Module 500, with its fresh clone: first `14 passed, 2 failed`. Both failures were the evidence gate, which did not find `I31-AC14`: the clone was made before the evidence files were committed. Run again from a fresh clone of `5425f32`: `14 passed, 2 failed`, and the evidence gate passes. Both failures were the first request to `/healthz/` right after the start, which was cut off on that machine and answered `200` within a second when sent again. That wait is [issue #110](https://github.com/flavioespinoza/ca-wp-to-django/issues/110). Auth: `33 passed`. Shared library: `18 passed, 1 deselected`, `6 passed`, and `1 passed`. Module 420: `26 passed` in the browser and `3 passed` unit tests. Ruff, the docstring gate, the spec gate, the evidence gate, the proof links, and the gates' own tests pass.

## Table

| Criterion | Failed before | Passes now | Caught its fault | Test | Planted fault, as applied | Fault run output (one line) |
|-----------|---------------|------------|------------------|------|---------------------------|-----------------------------|
| [`I111-AC1`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#how-equivalence-is-checked) | yes | yes | yes | [`test-i111-swap.mjs`](../../frontend/tests/acceptance/test-i111-swap.mjs#L85) | `.card` padding changed from `22px` to `24px` in the compiled file | `I111-AC2` plants it on every run: `1135120 pixels differ with the fault planted` |
| [`I111-AC2`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#how-equivalence-is-checked) | yes | yes | yes | [`test-i111-swap.mjs`](../../frontend/tests/acceptance/test-i111-swap.mjs#L101) | none to plant: this test is the fault for `I111-AC1` | red before the code: `The theme layer is not compiled` |
| [`I111-AC3`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#how-equivalence-is-checked) | yes | yes | yes | [`test-i111-pages-match.mjs`](../../frontend/tests/acceptance/test-i111-pages-match.mjs#L267) | the badge's wrapper removed from `home.html` | `home at 1280, .badge, width: 82.03 -> 291.33` |
| [`I111-AC4`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command) | yes | yes | yes | [`test-i111-compile.test.mjs`](../../frontend/tests/acceptance/test-i111-compile.test.mjs#L40) | `theme.scss` made to load the app layer | `The theme layer holds a rule of the app layer` |
| [`I111-AC5`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command) | yes | yes | yes | [`test-i111-compile.test.mjs`](../../frontend/tests/acceptance/test-i111-compile.test.mjs#L67) | the command made to ignore a failed compile | `The command exited 0 on an undefined variable` |
| [`I111-AC6`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command) | yes | yes | yes | [`test-i111-compile.test.mjs`](../../frontend/tests/acceptance/test-i111-compile.test.mjs#L97) | the same | `The image was built with an undefined variable in the SCSS` |
| [`I111-AC7`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#decisions) | yes | yes | yes | [`test-i111-compile.test.mjs`](../../frontend/tests/acceptance/test-i111-compile.test.mjs#L115) | the final image built from the compile stage | `The input did not match the regular expression /^None None$/m` |
| [`I111-AC8`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#how-equivalence-is-checked) | no, green from the start; its planted fault is the proof | yes | yes | [`test-i111-pages-match.mjs`](../../frontend/tests/acceptance/test-i111-pages-match.mjs#L322) | `.card:hover` with no transform and no shadow, in `app/_card.scss` | `home, .card:hover, box-shadow: rgba(0, 0, 0, 0.06) 0px 2px 8px 0px -> none` |
| [`I111-AC9`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-compile-command) | yes | yes | yes | [`test-i111-compile.test.mjs`](../../frontend/tests/acceptance/test-i111-compile.test.mjs#L127) | the warning print removed from `compile_scss` | `The input did not match the regular expression /planted warning/` |
| [`I111-AC10`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-app-layer) | yes | yes | yes | [`test-i111-controls.mjs`](../../frontend/tests/acceptance/test-i111-controls.mjs#L36) | the sort box drawn by the browser again; then with no arrow | `webkit: 44 pixels tall, Chromium 36`; `chromium: nothing shows that the sort box opens` |
| [`I111-AC11`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-app-layer) | yes | yes | yes | [`test-i111-controls.mjs`](../../frontend/tests/acceptance/test-i111-controls.mjs#L58) | the sort box keeps its own width when it wraps; then the industries in rows on a narrow screen | `chromium at 320: the sort box is under the filter and leaves 72 pixels empty`; `chromium at 320: options in rows of 2, 2, 1` |
| [`I111-AC12`](../specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions) | yes | yes | yes | [`test-i111-stars.mjs`](../../frontend/tests/acceptance/test-i111-stars.mjs#L18) | `aria-hidden` removed from the number in `_stars.html`; then in `brand-card.tsx` | `chromium, /: - img "Rating: 3.9 out of 5": "3.9"`; `chromium, /brand/: - img "Rating: 3.9 out of 5": "3.9"` |
| [`I106-AC1`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-app-layer) | yes | yes | yes | [`test-i106-card-overflow.mjs`](../../frontend/tests/acceptance/test-i106-card-overflow.mjs#L17) | the wrap rule removed from `app/_card.scss`; then the card also let grow | `card overflows horizontally: scrollWidth=1461 > clientWidth=335`; `card grew past its column: cardWidth=1557.0625 > gridColumn=337.328125` |
| [`I106-AC2`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-app-layer) | yes | yes | yes | [`test-i106-card-overflow.mjs`](../../frontend/tests/acceptance/test-i106-card-overflow.mjs#L55) | `list-style: disc` in `app/_grid.scss` | `expected ul list-style-type none, got disc` |
| [`I106-AC3`](../specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-app-layer) | yes | yes | yes | [`test-i106-card-overflow.mjs`](../../frontend/tests/acceptance/test-i106-card-overflow.mjs#L77) | the wrap turned off on `.brand-body`, then `.brand-hero`, then `.review-hero` | `/review/long-word/ at 320 scrolls to 1684`; `/brand/long-name/ at 320 scrolls to 2083`; `/review/long-title/ at 320 scrolls to 1859` |

## What The First Review Found

The first review of [pull request #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113) read commit `1ce51bd` and planted 11 faults. The tests caught 6 and missed 5. The gaps were closed tests first: at `0b62813` six tests fail, and at `40c8053` they pass.

### The Check That Was Lost

- **`J`**: `What Was Lost` -- the sealed `I31-AC2` and `I31-AC3` compared `main.css`, the stylesheet the site serves, with the original. The rebuild pointed them at `theme.css`, the theme layer alone. From then on nothing compared what visitors get. A rule in the app layer that turned off the hover of every card passed every test.
- **`K`**: `What This File Said` -- version 1 said that no assertion was dropped. In effect one was. The review caught it; the builder did not.
- **`L`**: `What Replaces It` -- `I31-AC2` and `I31-AC3` compare both files, `theme.css` and `main.css`. The new `I31-AC14` holds a written list of the five things the app layer may say about a class of the theme, and fails on anything else. `I111-AC8` rests the mouse on 21 elements of both sites.

### The Other Findings

| Finding | Fix | Held by |
|---------|-----|---------|
| "Our rating is computed" excused every row of stars, a customer's own included | Only a brand's own rating is excused, and it must equal the average of the reviews WordPress shows | `I111-AC3` |
| A long word still scrolled a review's own page. The test then found the same in a brand's name and a review's title | `overflow-wrap` on `.brand-body`, `.brand-hero`, and `.review-hero` | `I106-AC3` |
| The documents said the app layer cannot reach into the theme. It can | It may add, and it may not change. The specs, D41, and the READMEs say so | `I31-AC14` |
| The compile command hid the warnings of Sass | They are printed | `I111-AC9` |
| The stars' label sat on an element with no role, so a screen reader could skip it | `role="img"`, in the templates and in React | `I111-AC3` |
| Keyboard focus is lost after Clear filters and after Retry, as it was before this work | Not here: [issue #117](https://github.com/flavioespinoza/ca-wp-to-django/issues/117) | none yet |

### Every Fault, Planted Again

Each fault was planted on the finished code, the images were rebuilt, the named tests ran, and the fault was removed. With no fault planted, the same tests pass.

| Planted fault | Caught by | What the test said |
|---------------|-----------|--------------------|
| `.card:hover` with no transform and no shadow, in `app/_card.scss` | `I31-AC2`, `I31-AC3`, `I31-AC14`, `I111-AC8` | `Class Map row (.card:hover) mismatch at 1280px` |
| a new `app/_page-body.scss` that changes the padding of `.page-body` | `I31-AC2`, `I31-AC3`, `I31-AC14`, `I111-AC3` | `Class Map row (.page-body) mismatch at 1280px` |
| the same, below the breakpoint only | `I31-AC3`, `I31-AC14`, `I111-AC3` | `Class Map row (.page-body) mismatch at 320px` |
| `.excerpt` hidden, in a new `app/_excerpt.scss` | `I31-AC14`, `I111-AC3` | `brands at 1280, .card .excerpt, style:display: block -> none` |
| the wrap of `.card` marked `!important` | `I31-AC2`, `I31-AC3`, `I31-AC14` | `Class Map row (.card) mismatch at 1280px` |
| `.card` inside `@supports`, with another padding | `I31-AC2`, `I31-AC3`, `I31-AC14`, `I111-AC3`, `I111-AC8` | `Unexpected @supports in a stylesheet` |
| a rule for `.card:active` | `I31-AC14` | `What the app layer says about the theme's classes is not the written list` |
| each customer review shows the brand's average, in `brand.html` | `I111-AC3` | `brand at 1280: a review's stars are not its own` |
| no empty stars, in `brand-card.tsx` | `I111-AC3` | `brands: Acme Insurance Co. shows 3 full and 0 empty stars` |
| `.visually-hidden` takes room | `I111-AC3`, `I111-AC8` | `.visually-hidden takes room on /brand/ at 1280` |
| a brand's text cut at 20 words, in `brand.html` | `I111-AC3` | `brand at 1280, .brand-body .content, height: 300.22 -> 141.19` |
| other words on the not-found page | `I111-AC3` | `The page you're looking for doesn't exist. -> This page does not exist.` |
| a brand's rating off by 0.1, in the templates | `I111-AC3` | `home: the rating of Acme Insurance Co.`, `'4.0' !== '3.9'` |
| the same, in `brand-card.tsx` | `I111-AC3` | `brands: the rating of Acme Insurance Co.`, `'4.0' !== '3.9'` |
| `role="img"` removed from `_stars.html` | `I111-AC3` | `home: a row of stars has no role for its label` |
| `role="img"` removed from `brand-card.tsx` | `I111-AC3` | `brands: a row of stars has no role for its label` |
| the wrap of `.brand-body` turned off | `I106-AC3`, `I31-AC2`, `I31-AC3`, `I31-AC14` | `/review/long-word/ at 320 scrolls to 1684` |
| the wrap of `.brand-hero` turned off | `I106-AC3`, `I31-AC2`, `I31-AC3`, `I31-AC14` | `/brand/long-name/ at 320 scrolls to 2083` |
| the wrap of `.review-hero` turned off | `I106-AC3`, `I31-AC2`, `I31-AC3`, `I31-AC14` | `/review/long-title/ at 320 scrolls to 1859` |
| the warning print removed from `compile_scss` | `I111-AC9` | `The input did not match the regular expression /planted warning/` |
| the number shown to a screen reader again, in `_stars.html` | `I111-AC12` | `chromium, /: - img "Rating: 3.9 out of 5": "3.9"` |
| the same, in `brand-card.tsx` | `I111-AC12` | `chromium, /brand/: - img "Rating: 3.9 out of 5": "3.9"` |
| the sort box drawn by the browser again | `I111-AC10` | `webkit: 44 pixels tall, Chromium 36` |
| the sort box with no arrow | `I111-AC10` | `chromium: nothing shows that the sort box opens` |
| the sort box keeps its own width when it wraps | `I111-AC11` | `chromium at 320: the sort box is under the filter and leaves 72 pixels empty` |
| the industries in rows on a narrow screen | `I111-AC11` | `chromium at 320: options in rows of 2, 2, 1` |

### Ten Faults The Tests Missed, Planted And Caught (issue #129)

The second review of #113 planted 13 faults and the tests caught 3. For the other ten, each was planted on the finished code, the images were rebuilt, and the tests that should care ran: all of them passed. One assertion was then added to the test that already covers the page, and the same fault failed it. The code is right today and no app file changed. With no fault planted, the same tests pass: module 400 container `12 passed`, the module 420 runner `34 passed`, the issue 111 runner `10 passed`, and `node --test` of the compile file `5 passed`.

| Planted fault | Passed before | Caught now by | What the test said |
|---------------|---------------|---------------|--------------------|
| All brands on the home page points at `/` | `I111-AC3`, `I111-AC8`, module 410 `26 passed` | `I111-AC3` | `home at 1280, .section-header a, href: /brand/ -> /` |
| Back to home on the not-found page points at `/brand/` | the same | `I111-AC3` | `not found at 1280, a, href: / -> /brand/` |
| `compile_scss` copies each file as soon as it compiles | `I111-AC4` to `I111-AC9` `5 passed`, module 400 `12 passed` | `I111-AC5`, with the error in `app/_card.scss` | `A failed compile wrote theme.css before main.css failed` |
| `@forward "focus"` taken out of the app layer | module 420 `34 passed`, module 400 `12 passed` | `I29-AC17` | `'3px auto rgb(0, 0, 0)' !== '2px solid rgb(15, 118, 110)'`, `The focus outline is not the one of the app layer` |
| `.grid__item { opacity: 0 }` | the same | `I111-AC3` | `brands at 1280: a card's .grid__item has opacity 0` |
| `page-numbers` taken out of `list-pagination.tsx` | the same | `I29-AC19` | `Previous and Next have lost the class page-numbers`, `0 !== 2` |
| `page-numbers` taken out of a brand page's links | module 410 `26 passed` | `I30-AC11`, with 25 reviews | `a page link has lost the class page-numbers` |
| `aria-current` taken out of the same links | module 410 `26 passed` | `I30-AC11` | `page 1 is not the one page marked aria-current` |
| a brand with no rating labelled `Rating: 0.0 out of 5` in `brand-card.tsx` | module 420 `34 passed` | `I29-AC3` | `'Rating: 0.0 out of 5' !== 'Not yet rated'` |
| the hidden word after the count always `review` | the same | `I29-AC9` | `'(5 review)' !== '(5 reviews)'` |

The messages of the fourth and sixth faults were added to the assertions after their first run, and both were planted again and read. `I111-AC3` now compares where every link goes, and found no other difference, so no listed difference was added. The unrated brand page of `I30-AC10` does not read its label: it is outside these ten and is left for another issue.

## What The Visual Check Found

A separate check compared the pages by eye. Two of its findings are in the app layer's own styles and are fixed here, test first. A third was already fixed.

- **`M`**: `The Sort Box Was Squashed In WebKit` -- 22 pixels tall in WebKit on macOS, 36 in Chromium and Firefox. WebKit draws a select itself and ignores its padding. The box is now drawn by our own rules, its arrow too. Measured again in WebKit on macOS, by hand: `22` with the old rules, `40.3` with the new. The test (`I111-AC10`) runs in a Linux container, where the old box measured 44 in WebKit and 36 in the other two, so it was red there as well.
- **`N`**: `The Controls Wrapped Badly` -- at 768 pixels wide the two controls need 742 pixels and have 720, so the sort box dropped to the left of an empty row. At 320, Telecom stood alone on a third row. Now each control takes a full row when they do not fit side by side, and the industries are a list on a narrow screen. Before, `I111-AC11` failed in 14 of 33 cases: 641, 700, and 768 pixels for the sort box, and 320 and 480 for the industries.
- **`P`**: `The Star Ratings Were Silent` -- fixed by `40c8053`, which gives each row of stars `role="img"`. With it, all 11 ratings on the home page have a name in Chromium, Firefox, and WebKit; with it taken off, none does. Checking that showed one more thing: the number on screen was still offered inside the named image, so it could be read twice. The label already holds it, so it is now hidden from a screen reader, and `I111-AC12` holds both. The page comparison gives the same counts as before: `1138` read, `938` listed, `0` unlisted.

## Every Difference That Remains

Our home, brands, brand, review, and not-found pages against WordPress, at 1280 and 390 pixels wide. The test holds this list, apart from its last four rows, and fails on a difference that is not in it and on an entry that no longer applies.

| Page | Difference | Reason |
|------|------------|--------|
| all | No Reviews and no About link in the menu | Those pages are not part of this issue. |
| home | No "All reviews" link | The same. |
| all | The site name is not a heading | A page has one `h1` (decision `410.11`). |
| home, brands, brand | The rating, its stars, and the order of the brand cards | Ours is computed from the reviews; WordPress shows a stored number ([D16](../logs/LOG__ca-wp-to-django--decisions.md#d16-the-derived-rating-is-built-and-waits-on-the-companys-sign-off)). |
| brand, review | Straight quotes in the body | WordPress turns them into curly ones when it prints. We print the stored text. |
| review | No "Posted by" | It repeated the reviewer's name (decision `410.7`). |
| brands | The filter, the sort, the Results heading, the count, the top review, and the paging buttons | What the brand list adds (module 420). |
| brands | Empty pagination box when there is only one page | WordPress prints an empty box where the page links would be when there is only one page. Ours prints none (I118-AC5). |
| brands | The cards are a list, and the paging is a `nav` | For a screen reader. It looks the same. |
| home, brands, brand, review | A long word wraps inside its card, its review, or the page's own name, title, and text | Issue `#106`. |
| brands | The words "reviews" after the count, for a screen reader | They take no room, and the test holds them to it. |
| all | No `id="main"` on `main`, and no classes on `body` | WordPress writes the classes, and they are not carried ([spec 000, row `6.5`](../specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#6-scss-architecture)). No rule of the theme and no link uses either one. |
| brand | Page buttons under the reviews when a brand has more than 20 | Ours shows 20 to a page (decision `410.6`). WordPress prints up to 100 on one page. |
| brand | The month in a review's date is written in full | Ours writes every date one way (decision `410.15`). WordPress shortens it on this page only. |
| home, brands, review, not-found | The page title | WordPress adds the site's name, `Brand Reviews Challenge`, after each one, and calls the first two `Home` and `Brands Archive`. Ours are the site's name on the home page, `Brands`, the review's title, and `Page not found`. A brand page has the same title on both. |

The test cannot see the last four rows. It does not read ids, page titles, or the classes of `body`, no brand in the sample data has more than 12 reviews, and every review is from May, which is the same short and long. The first three were found by reading the two templates, and the titles by the second review.

Once those are set aside, every other element the theme styles has the same text, width, height, and computed style on both sites, for the styles the test reads.

## Every Sealed Test Changed, And Why

Three sealed files changed, only where they required the replaced class names, the replaced media query, or the npm compile. In effect one assertion was lost on the way, the comparison of the served stylesheet, and it has been put back: [The Check That Was Lost](#the-check-that-was-lost). Every changed check had its fault planted again and caught it.

| Test | What changed | Why |
|------|--------------|-----|
| Module 400, all | `sass` from npm is replaced by Django's `compile_scss` | npm compile |
| Module 400, `I31-AC2`, `I31-AC3` | They read `theme.css` and `main.css`, with one list of selectors to a row in place of old and new. The allowance for `flex-direction: row` is removed, because the media query no longer needs it, so that part is stricter. At first they read `theme.css` only, which was weaker. In `main.css` the listed additions of `I31-AC14` are allowed | class names, media query |
| Module 400, `I31-AC4`, `I31-AC11` | The condition is `(max-width: 640px)`, and the mixin is `respond-below(narrow)` | media query |
| Module 400, `I31-AC7` | The theme layer's selectors must be exactly the reference's. The one-class rule now holds for the app layer, with `:focus-visible` allowed | class names |
| Module 400, `I31-AC8` | The lists trade places: the theme's names must be there, and the 34 names used before must not | class names |
| Module 400, `I31-AC9` | A theme partial may emit only the blocks the test lists for it. The one-block rule now holds for `app/`, where `_root` and `_focus` hold no class | class names |
| Module 400, `I31-AC10`, `I31-AC12` | They compile with Django's command. `I31-AC12` also asks Dart Sass itself for warnings, because the Python package keeps them to itself | npm compile |
| Module 410, `I30-AC2`, `AC3`, `AC5`, `AC6`, `AC8`, `AC9`, `AC10`, `AC13` to `AC16`, `AC20`, `AC26` | An element is found by the theme's class or tag: the `h3` of a card, `.excerpt`, `.rating-value`, `.star-full`, `.star-empty`, `.content`, `.review-body`, `.review-byline`, and the link inside `.brand-link` | class names |
| Module 410, `I30-AC25` | The allowed classes are the theme's, and three of the app layer's | class names |
| Module 420, `I29-AC2`, `I29-AC9` | `.rating-value`, `.excerpt`, and the card's `h3` | class names |
| Module 420, `I29-AC21` | The allowed classes are the theme's and the app layer's | class names |
| Module 410, `I30-AC11` | It also reads the class `page-numbers` on the page links and `aria-current` on the current page (issue #129) | a fault the tests missed |
| Module 420, `I29-AC3`, `I29-AC9`, `I29-AC17`, `I29-AC19` | Each gains one assertion: the unrated card's label, the hidden word after the count, the focus outline, and `page-numbers` on Previous and Next (issue #129) | a fault the tests missed |

`I31-AC5`, `I31-AC6`, the two host tests of module 400, and every other test of modules 410 and 420 are as they were sealed.

The new tests changed after their red commit too. `I111-AC3` was made to compare each element with its own counterpart; run against the old code in that form it still fails: `http://localhost:8000/ has no .grid`. `I106-AC1` gained a check, because a planted fault showed it could miss a card that grew with its text. `I111-AC5` and `I111-AC6` now build from the files as they stand. After the first review `I111-AC3` became stricter and began to read the not-found page, and `I31-AC14`, `I106-AC3`, `I111-AC8`, and `I111-AC9` are new. `I111-AC10`, `I111-AC11`, and `I111-AC12` came later, and are as they were in their red commits. For issue #129, `I111-AC3` also reads each link's path and the opacity of each `.grid__item`, and `I111-AC5` also plants its error in the app layer.

## Not Proven

- **`A`**: `Other Browsers` -- the swap and the page comparison ran in Chromium, and the #106 and module 420 tests in WebKit. Only the tests of the controls and of the stars ran in Firefox too. The Safari app itself was not tried.
- **`B`**: `A Real Screen Reader` -- the ratings' role and name were read from the browsers, and not heard in a screen reader.
- **`C`**: `A Second Opinion` -- the builder and the first reviewer are the same model, Opus 5.5.
- **`D`**: `The Eye` -- a person still has to look at every page.
