# SPEC: Module -- 400 SCSS Source Tree

**File:** `docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md`

v11 | Thu Dec 17 2026 - 11:30 PM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--directive--spec-format.md`

---

## Summary

The SCSS source files that compile to CSS equivalent to `reference/theme.css`, the compiled stylesheet of the WordPress theme. `CHALLENGE.md` lines 73 to 79 ask for the source, and say the structure is what is graded: tokens, partials, naming, and how easily a second engineer can extend it. The tree has two layers. The theme layer keeps the theme's own class names and values, so "equivalent" is a swap anyone can make: our compiled file in place of the theme's, and no pixel of the page moves. The app layer is separate: it holds what the theme never had, and the few things added to the theme's own blocks. Django compiles both ([D41][d41]).

## Goals

- **`A`**: `Same Names, Same Values` -- the theme layer holds every selector of the reference with the same declarations, and no other selector ([D41][d41]).
- **`B`**: `One Place For Every Value` -- every color and every length is a named token; no partial outside `abstracts/` holds a color or a length ([spec 000, row `6.2`][s000-6]).
- **`C`**: `Two Layers, And One May Only Add` -- the theme layer compiles alone. The app layer names its classes by block, element, modifier, one class to a selector. It may add a property to a block of the theme, and it may not change one the theme sets. Nothing in SCSS stops it, so a test does: `I31-AC14` holds the written list of every addition ([spec 000, row `6.4`][s000-6]).
- **`D`**: `Easy To Extend` -- a new component is one new partial and one new line.
- **`E`**: `Docker Only, And Python Only` -- the stylesheet compiles with one Django command. Nothing is installed on the host but Docker, and Node.js has no part in it.

## Non-Goals

- **`A`**: `A New Look` -- the theme layer changes no color and no length. What Hydrogen's audit of the theme would change stays out of it ([the audit][gemini-audit]).
- **`B`**: `Serving The Stylesheet` -- how Django serves the compiled file belongs to module `410`.
- **`C`**: `Inline Styles In The Old Templates` -- the old templates carry a few inline styles. They are not in `reference/theme.css`; module `410` writes templates with none, and the app layer holds a class for each ([The App Layer](#the-app-layer)).
- **`D`**: `What WordPress Generates` -- the classes WordPress adds to its own markup, and its inline style blocks, are not carried ([spec 000, row `6.5`][s000-6], [finding `AZ`][f-az]).
- **`E`**: `Which Classes The Component Uses` -- module `420` lists them. Their partials live in the app layer.

## Decisions

| Decision | Value |
|----------|-------|
| `400.1` Where it lives | Source in `frontend/scss/`, beside the React source. The compiled files are `frontend/dist/theme.css` and `frontend/dist/main.css`; they are built, not committed. Reason: [spec 000, row `6.1`][s000-6] |
| `400.2` The compiler | Dart Sass, through the Python package `sass-embedded`, pinned to `0.1.5` with what it brings in, in `backend/requirements-scss.txt`. Django's command `python manage.py compile_scss` runs it ([The Compile Command](#the-compile-command)). Files load each other with `@use` and `@forward` only; `@import` is not used anywhere. Reason: [D41][d41], [spec 000, rows `0.2` and `6.1`][s000-6] |
| `400.3` Docker only | The command runs in a build stage of the main app's image, before `collectstatic`, and the package is installed in that stage only, so the running container does not hold it. The compose service `frontend`, under a profile so `docker compose up -d` never starts it, runs the same stage with `./frontend/dist` mounted from the host, so the README's command and the image build are one. An error in the SCSS fails both. Reason: [D41][d41], [D15][d15], [finding `AR`][f-ar] |
| `400.4` The folders | `abstracts/` holds tokens, functions, and mixins, and emits no CSS. `base/`, `layout/`, `components/`, and `pages/` are the theme layer, loaded by `theme.scss`. `app/` is the app layer. `main.scss` loads `theme.scss` and then `app/`, and is what the site serves. Each folder has an `_index.scss` that only forwards. Reason: [spec 000, row `6.1`][s000-6], [finding `AY`][f-ay] |
| `400.5` Who owns a class | A theme partial owns the blocks the Class Map gives it, and the first class of every selector it emits is one of them. An app partial is named for its block and emits only classes that start with that name; the two exceptions, `_root.scss` and `_focus.scss`, emit `:root` and `:focus-visible` and no class. Reason: [spec 000, row `6.4`][s000-6], [finding `AZ`][f-az] |
| `400.6` Colors | Every color is a named token, used through `color(name)`. The reference's custom properties keep their names in `:root`. Its nine hard-coded whites and its other hard-coded colors each get a token by role, and are not added to `:root`. `--color-accent`, which duplicated `--color-star` and was never used, is not carried. Reason: [D41][d41], [finding `AY`][f-ay] |
| `400.7` Lengths | Every length comes from a scale in `abstracts/`: spacing, font size, radius, border width, letter spacing, and fixed sizes. The scales hold the values the reference uses, so nothing moves by a pixel. A length is a length in any unit, `vw` and `ch` too, and a percentage other than 0, 50, or 100 counts as one. Reason: [finding `AY`][f-ay], [D12][d12], [issue #185][i185] |
| `400.8` One breakpoint | One breakpoint, named `narrow`, at 640 pixels, reached through one mixin, `respond-below(narrow)`, which writes the reference's own query, `@media (max-width: 640px)`. The narrow rules sit beside the rules they change. Reason: [D41][d41], [finding `AX`][f-ax] |
| `400.9` Naming | The theme layer keeps the reference's selectors, nesting included: `.card .excerpt`. In the app layer every selector is one class in block, element, modifier form, with at most one state: `.status-message__action:hover`. Reason: [D41][d41], [finding `AZ`][f-az] |
| `400.10` The class names are a contract | The Class Map lists the theme's classes and The App Layer lists ours. Modules `410` and `420` use those names and no others. Reason: [D41][d41], [D22][d22] |
| `400.11` What equivalent means | Two checks. Served in place of the theme's stylesheet on the running WordPress site, the compiled theme layer changes zero pixels. And its selectors are the reference's, each with the same declarations and values at every viewport width. Reason: [D41][d41], [spec 000, row `6.1`][s000-6], [Not Required, item `K`][not-required] |
| `400.12` The checks | The tests run on Node's built-in test runner, in Docker. They compile with Django's command and read CSS with `postcss`; both are pinned. The swap test runs in the browser container of module `420`. No style linter is added. Reason: [D24][d24], [D31][d31] |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### Files

```txt
backend/
  catalog/management/commands/compile_scss.py   the command
  requirements-scss.txt                         the compiler, pinned; installed in one build stage only
  Dockerfile                                    the stages css-build and css-test, and js-build for React
frontend/scss/
  README.md                       how to compile it and how to extend it
  theme.scss                      the theme layer alone
  main.scss                       theme.scss, then app/
  abstracts/
    _tokens.scss                  the maps: colors, space, font sizes, radius, shadow, and the rest
    _functions.scss               color(), space(), font-size(), radius(), and the rest
    _mixins.scss                  respond-below(), full-row-below(), and the two surfaces the theme repeats
  base/       _root  _reset  _typography
  layout/     _container  _grid  _section  _header  _footer
  components/ _hero  _card  _stars  _badge  _review-item  _pagination
  pages/      _brand  _review  _page
  app/        _root  _focus  _visually-hidden  _hero  _section  _grid  _card  _review-item  _brand-hero  _brand-body
              _review-hero  _pagination  _brand-list  _filter-group  _sort-control  _status-message  _env-watermark
frontend/tests/acceptance/        the tests
docker-compose.yml                one service under a profile: frontend
README.md                         one section: Compile The SCSS
```

Every folder under `frontend/scss/` also holds an `_index.scss`.

### The Compile Command

- **`A`**: `What It Writes` -- `python manage.py compile_scss` MUST write `theme.css` and `main.css` to `frontend/dist/`. Other files can be named, and `--source-dir` and `--output-dir` point it elsewhere.
- **`B`**: `An Error Is An Error` -- when any file does not compile, the command MUST exit with a status that is not `0`, print what Sass said, and leave every file in the output folder as it was.
- **`C`**: `Nothing Else Needed` -- it MUST run with no database.

### The Token Interface

- **`A`**: `One Way In` -- a partial MUST reach tokens with the single line `@use "../abstracts" as *;` and MUST NOT load `_tokens.scss` directly.
- **`B`**: `Functions` -- `color($name)` returns `var(--color-$name)` for a color the reference names in `:root` or the app layer adds there, and the value itself for any other. `space($pixels)` returns a length from the spacing scale, keyed by its pixel count: `space(22)` is `22px`. `font-size($step)` returns a size from the type scale, keyed by step number from the smallest, `1`, upward. `radius($name)`, `shadow($name)`, `border-width($name)`, `tracking($name)`, `size($name)`, `duration($name)`, and `font-family($name)` return the named value, or the reference's custom property where it has one, such as `var(--radius)`.
- **`C`**: `An Unknown Name Stops The Build` -- every function MUST fail the compile, with the name it was given, when the name is not in its scale. A misspelled function is another matter: Sass prints a function it does not know as plain CSS, and the compile passes. The tests catch that one (`I185-AC2`).
- **`D`**: `The Breakpoint Mixin` -- `@include respond-below(narrow) { ... }` MUST be the only way a media query is written.
- **`E`**: `The Full Row Mixin` -- `@include full-row-below($width)` gives an item of a wrapping row the whole row while the row is narrower than `$width`. It asks the row's width, not the screen's, so it needs no second breakpoint.

### The Colors

The first nine are the reference's own custom properties, under its own names.

| Token | Value | In `:root` | Used for |
|-------|-------|------------|----------|
| `bg` | `#f7f7f5` | yes | page background |
| `card` | `#ffffff` | yes | cards and the boxes with a hairline border |
| `text` | `#1a1a1a` | yes | body text |
| `muted` | `#6b7280` | yes | meta lines and bylines |
| `border` | `#e5e7eb` | yes | every hairline border |
| `primary` | `#0f766e` | yes | links, the hero's start, the current page number |
| `primary-dark` | `#115e59` | yes | badge text |
| `star` | `#f59e0b` | yes | full stars |
| `star-empty` | `#d1d5db` | yes | empty stars |
| `surface` | `#ffffff` | no | the header, the white bands, page numbers |
| `on-primary` | `#ffffff` | no | text on the hero and on the current page number |
| `text-strong` | `#1f2937` | no | review body |
| `text-soft` | `#374151` | no | card excerpt |
| `primary-deep` | `#134e4a` | no | the hero's end |
| `badge-bg` | `#ecfdf5` | no | badge background |
| `badge-border` | `#d1fae5` | no | badge border |
| `footer-bg` | `#111827` | no | footer background |
| `footer-text` | `#d1d5db` | no | footer text |
| `footer-link` | `#9ca3af` | no | footer links |
| `danger` | `#b91c1c` | app layer | error text |
| `danger-bg` | `#fef2f2` | app layer | error background |
| `danger-border` | `#fecaca` | app layer | error border |

### The Class Map

The theme layer keeps the reference's selectors. This is the partial each one lives in. Bare element rules (`:root`, `*`, `html, body`, `a`, `a:hover`, `img`) are in `base/`.

| Partial | Selectors |
|---------|-----------|
| `layout/_container` | `.container` |
| `layout/_header` | `.site-header`, `.site-header .container`, `.site-title`, `.site-title a`, `.site-nav`, `.site-nav a`, `.site-nav a:hover` |
| `components/_hero` | `.hero`, `.hero h1`, `.hero p` |
| `layout/_section` | `.section`, `.section h2`, `.section-header`, `.section-header h2`, `.section-header a` |
| `layout/_grid` | `.grid` |
| `components/_card` | `.card`, `.card:hover`, `.card h3`, `.card h3 a`, `.card .meta`, `.card .excerpt` |
| `components/_stars` | `.stars`, `.stars .star-full`, `.stars .star-empty`, `.stars .rating-value` |
| `components/_badge` | `.badge` |
| `pages/_brand` | `.brand-hero`, `.brand-hero h1`, `.brand-hero .brand-meta`, `.brand-hero .brand-meta strong`, `.brand-body`, `.brand-body .content`, `.reviews-section`, `.reviews-section h2` |
| `components/_review-item` | `.review-item`, `.review-item .review-head`, `.review-item h3`, `.review-item h3 a`, `.review-item .review-byline`, `.review-item .review-body` |
| `pages/_review` | `.review-hero`, `.review-hero .brand-link`, `.review-hero h1` |
| `layout/_footer` | `.site-footer`, `.site-footer a` |
| `pages/_page` | `.page-body`, `.page-body h1` |
| `components/_pagination` | `.pagination`, `.pagination .page-numbers`, `.pagination .page-numbers.current` |

### The App Layer

Blocks the theme never had, and additions to the theme's own blocks. It loads after the theme, so a rule here could change the theme's look. It MUST NOT: a rule on a class of the theme may only add a property the theme does not set there, and each one is on the list `ALLOWED_ADDITIONS` in the test of `I31-AC14`, with its reason. There are five, all `overflow-wrap: anywhere`: on `.card`, `.review-item`, `.brand-body`, `.brand-hero`, and `.review-hero`.

| Partial | Classes | Why |
|---------|---------|-----|
| `app/_hero` | `.hero--compact` | an inline style in `archive-brand.php` |
| `app/_section` | `.section--surface` | an inline style in `front-page.php` |
| `app/_card` | `.card`, `.card__count`, `.card__snippet`, `.card__snippet-source` | long words wrap ([issue #106][i106]); an inline style in `archive-brand.php`; the top review (module `420`) |
| `app/_review-item` | `.review-item` | long words wrap ([issue #106][i106]) |
| `app/_brand-hero` | `.brand-hero`, `.brand-hero__count` | a long name wraps ([issue #106][i106]); an inline style in `single-brand.php` |
| `app/_brand-body` | `.brand-body` | a long word wraps in a brand's own text, and in a review's on its own page ([issue #106][i106]) |
| `app/_review-hero` | `.review-hero`, `.review-hero__byline` | a long title wraps ([issue #106][i106]); an inline style in `single-review.php` |
| `app/_grid` | `.grid--list`, `.grid__item` | the cards are a list with no bullets ([issue #106][i106]) |
| `app/_pagination` | `.pagination__button`, `.pagination__status` | the brand list pages with buttons (module `420`) |
| `app/_brand-list`, `app/_status-message` | each block and its elements | the brand list (module `420`) |
| `app/_filter-group`, `app/_sort-control` | each block and its elements | the brand list (module `420`). They stand side by side, or each in a full row when there is no room, and the options are a list on a narrow screen. The sort box is drawn by our own rules, its arrow too, because WebKit ignores the padding of a box it draws itself |
| `app/_visually-hidden` | `.visually-hidden` | words for a screen reader |
| `app/_env-watermark` | `.env-watermark`, `.env-watermark__label`, `.env-watermark__label--on-hero`, `.env-watermark__band`, `.env-watermark__content` | the non-production environment watermark (`DEVELOPMENT`, `PREVIEW`), and the top band and its content that hold it, in [issue #116][i116] |
| `app/_focus` | none, `:focus-visible` | a visible outline for the keyboard, which the theme does not set |
| `app/_root` | none, `:root` | the three colors of an error |

### How Equivalence Is Checked

- **`A`**: `The Swap` -- the compiled `theme.css` is served in place of the theme's stylesheet on nine pages of the running WordPress site, at 1280, 768, 640, and 390 pixels wide. A picture of the whole page is taken with and without the swap, and the two MUST NOT differ by one pixel. The test is `frontend/tests/acceptance/test-i111-swap.mjs` ([issue #111][i111]).
- **`B`**: `Rule By Rule` -- for each selector of the Class Map and each bare element rule, the declarations in `theme.css` are compared with the reference's at 320, 640, 641, and 1280 pixels, with every `var(--name)` resolved and values compared after trimming spaces and lowering case. The same comparison is made on `main.css`, the file the site serves, where the only differences allowed are the listed additions of the app layer.
- **`C`**: `Our Own Pages` -- the home, brands, brand, review, and not-found pages are read on both sites, selector by selector: structure, text, size, and computed style. The mouse is then rested on the first element of each kind that changes under it. Every difference that remains is listed in the test with its reason: `frontend/tests/acceptance/test-i111-pages-match.mjs` ([issue #111][i111]).
- **`D`**: `What WordPress Does Not Have` -- the filter and the sort control have no counterpart to be compared with, so they are held to two rules of their own, in Chromium, Firefox, and WebKit: the sort box is equally tall in all three, and the controls wrap in order at eleven widths, from 320 to 1280 pixels: `frontend/tests/acceptance/test-i111-controls.mjs`.

### Option B

Version 1 to 5 of this spec named two fallbacks. The one for the media query is gone with the range syntax it covered. The one for `postcss` was never needed. For the compiler there is one:

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| The compiler (decision `400.2`) | `sass-embedded`, from Python | the standalone Dart Sass program, copied into the same build stage | the package has no ready-built wheel for the pinned image, or stops being kept up |

### Rules For The Build

The eight rules of module spec 100 hold here, read for a front-end module: tests first and sealed, tests from outside, test names carry the criterion, every fault planted, doc comments with a `See:` line, tags confirmed before pinning, shipped files, and no secret. These are added.

- **`A`**: `Test Names` -- each test title MUST start with its criterion's ID, as in `I31-AC2`.
- **`B`**: `Tests From Outside` -- a test MUST use only what an engineer can use: the compile command, the compiled file, the source files as text, and `reference/theme.css`. It MUST NOT call a private function of the build.
- **`C`**: `Pins Confirmed` -- the Node image tag, `sass-embedded`, and `postcss` MUST each be confirmed to exist before pinning. A tag that cannot be confirmed is a stop.
- **`D`**: `Prior Proofs First` -- the probes named in each criterion's Prior proof are asked for before a test is written, and ported where usable. The evidence table says ported or new for each.
- **`E`**: `Earlier Modules Stay Green` -- the sealed tests of module 100 MUST still pass, unchanged.
- **`F`**: `The Reference Is Read Only` -- `reference/theme.css` MUST NOT be changed.

## Acceptance Criteria

The compile command is the one printed in the README section Compile The SCSS. Each planted fault is applied, caught, and removed.

- **`I31-AC1`**: Given a fresh clone with only Docker installed, When the compile command from the README is run, Then it exits `0` and `frontend/dist/main.css` exists on the host, through the mount of decision `400.3`, and is not empty. Planted fault: the README names a command that Django does not have. Prior proof: none.
- **`I31-AC2`**: Given the compiled theme layer and the stylesheet the site serves, When each row of the Class Map and each bare element rule is checked in both at 1280 pixels, Then every selector carries the same declarations and values as the reference, and in the served stylesheet the only ones on top are the listed additions of the app layer. Planted fault: the spacing scale's value for `22` is changed to `24px`; and the app layer turns off the hover of every card, `.card:hover` with no transform and no shadow. Prior proof: Not Required item `K` (run 2 E6; run 3 C1).
- **`I31-AC3`**: Given the same two files, When the same check is made at 320, 640, and 641 pixels, Then every selector matches the reference at each width, with the same listed additions. Planted fault: the breakpoint mixin writes `(max-width: 639px)`, so the narrow layout is missing at exactly 640 pixels; and a new partial of the app layer, `app/_page-body.scss`, changes the padding of `.page-body` below the breakpoint. Prior proof: finding `AX` (run 2 E5; run 3 C2).
- **`I31-AC4`**: Given the compiled stylesheet, When its media queries are listed, Then every one has the condition `(max-width: 640px)` and no other condition appears. Planted fault: one partial writes its own `@media (max-width: 768px)` in place of the mixin. Prior proof: finding `AX` (run 2 E5; run 3 C2).
- **`I31-AC5`**: Given the source files, When every file under `frontend/scss/` outside `abstracts/` is read as text with its comments removed, Then none holds a color written as a hex code or a color function, and none holds a number with the unit `px`, `rem`, or `em`. Planted fault: `app/_card.scss` sets `color: #374151` directly. Prior proof: finding `AY` (run 2 E1 to E4; run 3 C3 to C5).
- **`I31-AC6`**: Given the compiled stylesheet, When its custom properties are listed, Then each is defined exactly once, each is used at least once, every `var()` names one that is defined, and none is named `--color-accent`. Planted fault: `--color-accent` is left defined and unused. Prior proof: finding `AY` (run 2 E1 to E4; run 3 C3 to C5).
- **`I31-AC7`**: Given the two compiled files, When their selectors are read, Then the theme layer's are the reference's and no others, media query by media query, and every other selector of `main.css`, apart from `:root` and `:focus-visible`, is a single class in block, element, modifier form, with at most one state such as `:hover`. Planted fault: the app layer styles `.card .card__count h4`. Prior proof: finding `AZ` (run 2 E7 in part; run 3 C6, C7, N1, N2, N3).
- **`I31-AC8`**: Given the compiled stylesheet, When its classes are listed, Then every class of the Class Map appears, and no class this tree used before [D41][d41], such as `card__title`, `card-grid`, or `pagination__item`, appears. Planted fault: a rule for `.card__title` is added to the app layer. Prior proof: finding `AZ` (run 2 E7 in part; run 3 C6, C7, N1, N2, N3).
- **`I31-AC9`**: Given each partial in `layout/`, `components/`, `pages/`, and `app/`, When it is compiled alone, Then the first class of every selector a theme partial emits is a block the Class Map gives it, and every class an app partial emits starts with the block its file is named for. Planted fault: a `.badge` rule is placed in `components/_card.scss`. Prior proof: finding `AZ` (run 2 E7 in part; run 3 C6, C7, N1, N2, N3).
- **`I31-AC10`**: Given `abstracts/_index.scss`, When it is compiled alone, Then the output holds no CSS rule. Planted fault: the `:root` block is written inside `abstracts/_tokens.scss`. Prior proof: none.
- **`I31-AC11`**: Given a temporary copy of `frontend/scss/`, and in that copy a new file `components/_example.scss` holding `@use "../abstracts" as *;` and one rule, `.example`, that uses `color(primary)`, `space(22)`, and `@include respond-below(narrow)`, and one line added to `main.scss`, When the copy is compiled, Then the compile exits `0`, its output holds `.example` with `22px` and inside a `(max-width: 640px)` query, no other file of the copy was changed, and the working tree is left as it was, pass or fail. Planted fault: `abstracts/_index.scss` does not forward the mixins. Prior proof: none.
- **`I31-AC12`**: Given the source files, When every file under `frontend/scss/` is read as text and the compile command is run, Then no file holds `@import`, the command prints nothing to standard error, and Dart Sass itself, asked directly, prints no warning. Planted fault: `main.scss` loads the app layer with `@import`. Prior proof: none.
- **`I31-AC13`**: Given a stack that is down, When `docker compose up -d` is run, Then `docker compose ps --all` lists no `frontend` container. Planted fault: the `frontend` service is declared without a profile. Prior proof: none.
- **`I31-AC14`**: Given the app layer compiled alone, When every declaration it makes on a selector that names a class of the reference is listed, Then the list is exactly the written one: the selector, the property, and the value of each addition, with no `!important`, no state, and no `@media` or `@supports` around it. The first review of [pull request #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113) found the gap. Planted fault: in `app/_card.scss`, a property of `.card` marked `!important`; `.card` inside `@supports`; and a rule for `.card:active`. Prior proof: none.
- **`I185-AC1`**: Given the source files, When every value in every file under `frontend/scss/` outside `abstracts/` is read, Then none holds a number with a unit of length, whatever the unit, none holds a percentage other than 0, 50, or 100, and none holds a color by its CSS name; `transparent` and `currentColor` are allowed. Planted fault: each of `37vw`, `12%`, `red`, and `60ch` is written in a partial. Prior proof: none.
- **`I185-AC2`**: Given the two compiled files, When every function in them is listed, Then each is one CSS has, and none is `color()`, which here is the token function. Planted fault: a new partial of the app layer calls `spaces(16)`, and another leaves out `@use "../abstracts" as *;`; both compile. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 20 |
| `runtime_seconds_max` | 120 |

- **`A`**: `Where The Numbers Come From` -- 13 criteria, with half again as headroom, rounded up, gives 20 tests. `I31-AC14`, `I185-AC1`, and `I185-AC2`, added later, fit inside them. The run time is an estimate, not a measurement: 5 seconds a test, for tests that compile the stylesheet and read it, is 100 seconds, rounded up to the next 30. Only module 100 has been timed, at about 1.8 seconds a test. Both numbers are tuned in a new version of this spec after this module is built. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `Other Browsers` -- the swap test runs in one headless browser, Chromium. Others are not tried.
- **`B`**: `Every Page At Every Width` -- nine pages at four widths. The text of the other brands and reviews is not pictured.
- **`C`**: `Every Hover` -- the pictures show pages at rest. The `:hover` rules are compared rule by rule, and the first element of each kind is hovered on both sites (`I111-AC8`), at 1280 pixels wide only.
- **`D`**: `Contrast` -- no color changes, so the old theme's contrast, good and bad, is carried as it was ([Not Required][not-required], item `L`).
- **`E`**: `Is It Easy To Extend` -- `I31-AC11` shows that one partial and one line are enough. Whether the structure reads well to a second engineer is a judgment for review, not a test.
- **`F`**: `The Scales As A Design System` -- the spacing scale holds every length the reference used, tidy or not. It is one place to tidy later, not yet a tidy scale.

## Alternatives Considered

- **`A`**: `New Class Names` -- built first, in versions 1 to 5 of this spec, and replaced. Single-class names are easier to move about ([finding `AZ`][f-az]), but nobody could lay the new stylesheet over the old page and see that the two are equal. The app layer's own blocks, which have nothing to be compared with, keep that naming ([D41][d41]).
- **`B`**: `A Tidy Spacing Scale Now` -- rejected: rounding 22 pixels to 24 changes the look and fails the swap. The scale exists so that change is one line later.
- **`C`**: `Keep Compiling With npm` -- rejected: the stylesheet belongs to pages Django serves, and the Python package brings the same compiler without Node.js ([D41][d41]).
- **`D`**: `A Style Linter` -- rejected under decision `400.12`: the criteria check the same rules directly, with nothing more to pin.

## What This Spec Missed

- **`A`**: `What Was Observed` -- on Dec 15 2026, after [pull request #86](https://github.com/flavioespinoza/ca-wp-to-django/pull/86) merged with all tests passing, the lead looked at the rendered pages and they did not look right. Placed on the original WordPress pages, the compiled stylesheet left much of them unstyled. On our own pages, badges were stretched and the brands page had no green banner.
- **`B`**: `What We Deduced` -- versions 1 to 5 of this spec gave every WordPress class a new name through a map we wrote ourselves ([D22][d22]). Its acceptance criteria checked values rule by rule through that map, and none compared a rendered page in a browser. Because the map held the values, the tests passed even though the stylesheet could not style the WordPress markup, and the faults on our own pages came from the HTML rather than the CSS.
- **`C`**: `How Each Step Was Proven` -- [pull request #38](https://github.com/flavioespinoza/ca-wp-to-django/pull/38) (`1d94b80`) and [D22][d22] approved the renamed class map. [Pull request #86](https://github.com/flavioespinoza/ca-wp-to-django/pull/86) (`edc5778`) merged the first build with its rule-by-rule tests passing. [Issue #111][i111] and [D41][d41] rebuilt the theme layer on the WordPress theme's own class names and proved equivalence with a browser swap across 9 WordPress pages at 4 widths, 36 screens (`frontend/tests/acceptance/test-i111-swap.mjs`), changing 0 pixels.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the folders, the token interface, eighteen colors, the Class Map of 52 rows, twelve decisions, thirteen criteria with planted faults and prior proofs. |
| Dec 13 2026 | v2 | Both unresolved questions are closed: the lead approved the front-end check tools (D24, decision `400.12`), and the spec method page now allows checks that are not HTTP (its v3, on main). Status is Active. No decision and no criterion changed. |
| Dec 13 2026 | v3 | From the lead's review of pull request #38 (D25). An Option B section names a fallback for the media query and for `postcss`. Decision `400.3` and `I31-AC1` say how the compiled file reaches the host. `I31-AC5` reads files with comments removed. `I31-AC11` runs on a temporary copy, so a failed run leaves nothing behind. No decision's Option A changed. |
| Dec 13 2026 | v4 | `I31-AC8` reworded. As first written it required the stylesheet to hold no class outside the Class Map, so its sealed test would have failed the day module 420 added its own classes. It now requires every mapped class to be present and every replaced old class to be absent. Its planted fault and prior proof are unchanged. Nothing is built yet, so no sealed test is touched. |
| Dec 13 2026 | v5 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 20 tests, and at most 120 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 15 2026 | v6 | Rebuilt for [issue #111][i111] (D41). The tree is now two layers: the theme layer keeps the reference's own class names, values, and media query, and the app layer holds what the theme never had. Django compiles it with `sass-embedded`; Node.js no longer takes part. Equivalence is proven by a swap on the running WordPress site. Decisions `400.1` to `400.6`, `400.8` to `400.12`, and criteria `I31-AC1` to `I31-AC5`, `I31-AC7` to `I31-AC9`, `I31-AC11`, and `I31-AC12` are reworded; none is dropped, and the sealed test is changed with them. |
| Dec 15 2026 | v7 | From the first review of [pull request #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113). Goal C and The App Layer said the app layer never reaches into the theme. It can. They now say what is true: it may add to a block of the theme, and it may not change what the theme sets. `I31-AC14` is new and holds the list of additions. `I31-AC2` and `I31-AC3` check the served stylesheet again, as they did before v6, beside the theme layer. The table gains `app/_brand-body` and the wraps on `.brand-hero` and `.review-hero`. From the visual check of the same pull request: the sort box and the wrapping of the controls, and the mixin `full-row-below`. |
| Dec 15 2026 | v8 | Added What This Spec Missed (issue [#112](https://github.com/flavioespinoza/ca-wp-to-django/issues/112), item M): what was observed after pull request #86, what was deduced about the class map and missing browser check, and how each step was proven. Nothing already written was removed. |
| Dec 15 2026 | v9 | Added `app/_env-watermark` (`.env-watermark`, `.env-watermark__label`, `.env-watermark__label--on-hero`) to the app layer for [issue #116][i116]. It was version 8 on its own branch. |
| Dec 17 2026 | v10 | The `app/_env-watermark` row also lists `.env-watermark__band` and `.env-watermark__content`. The partial has set them since commit `7f57835` for [issue #116][i116], and the table did not name them ([issue #161][i161]). No decision and no criterion changed. |
| Dec 17 2026 | v11 | Closed [issue #185][i185]: added `I185-AC1` and `I185-AC2`, which refuse a raw length in any unit, a color by its name, and a function CSS does not have (`400.7`, The Token Interface item `C`). The watermark's `12.5vw` moved to the size scale as `watermark-fluid`; the compiled stylesheet is the same to the byte. |

[s000-6]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#6-scss-architecture
[not-required]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
[f-ar]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ar
[f-ax]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ax
[f-ay]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ay
[f-az]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-az
[d12]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d12-the-canonical-spec-sets-the-front-end-boundaries-the-designer-decides-the-look
[d15]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d15-additions-to-two-shipped-files-and-nothing-else
[d24]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d24-front-end-checks-run-on-nodes-test-runner-and-postcss
[d22]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d22-the-component-uses-the-scss-trees-class-names
[d31]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d31-the-brand-list-is-checked-in-a-headless-browser
[d41]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it
[gemini-audit]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/gemini/DOC__ca-wp-to-django--gemini-bundle--hydrogen-theme-css-audit--2026-12-15.md
[i106]: https://github.com/flavioespinoza/ca-wp-to-django/issues/106
[i111]: https://github.com/flavioespinoza/ca-wp-to-django/issues/111

[i116]: https://github.com/flavioespinoza/ca-wp-to-django/issues/116
[i161]: https://github.com/flavioespinoza/ca-wp-to-django/issues/161
[i185]: https://github.com/flavioespinoza/ca-wp-to-django/issues/185
