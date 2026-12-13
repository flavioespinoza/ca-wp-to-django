# SPEC: Module -- 400 SCSS Source Tree

**File:** `docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md`

v5 | Sun Dec 13 2026 - 02:31 PM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--directive--spec-format.md`

---

## Summary

The SCSS source files that compile to CSS equivalent to `reference/theme.css`, the compiled stylesheet of the WordPress theme. `CHALLENGE.md` lines 73 to 79 ask for the source, and say the structure is what is graded: tokens, partials, naming, and how easily a second engineer can extend it. This spec fixes that structure and makes "equivalent" a thing a test can pass or fail. It also fixes the class names the pages (module `410`) and the component (module `420`) will use.

## Goals

- **`A`**: `Same Look, New Structure` -- every rule of the reference stylesheet has a counterpart with the same declarations at every viewport width, under a new name.
- **`B`**: `One Place For Every Value` -- every color and every length is a named token; no partial outside `abstracts/` holds a color or a length ([spec 000, row `6.2`][s000-6]).
- **`C`**: `Names That Scope Themselves` -- block, element, modifier, one block per partial, no selector tied to a heading or to nesting ([spec 000, row `6.4`][s000-6]).
- **`D`**: `Easy To Extend` -- a new component is one new partial and one new line.
- **`E`**: `Docker Only` -- the stylesheet compiles with one command and nothing installed on the host but Docker.

## Non-Goals

- **`A`**: `A New Look` -- the first build changes no color and no length. Changing token values is the Designer's work, in one file, after this module ([D12][d12]).
- **`B`**: `Serving The Stylesheet` -- how Django serves the compiled file belongs to module `410`.
- **`C`**: `Inline Styles In The Old Templates` -- the old templates carry a few inline styles. They are not in `reference/theme.css`; module `410` writes templates with none.
- **`D`**: `What WordPress Generates` -- the classes WordPress adds to its own markup, and its inline style blocks, are not carried ([spec 000, row `6.5`][s000-6], [finding `AZ`][f-az]).
- **`E`**: `Styles For The Component's New States` -- loading, empty, and error styles for `<BrandList />` are added by module `420`, each as a new partial.

## Decisions

| Decision | Value |
|----------|-------|
| `400.1` Where it lives | Source in `frontend/scss/`. The compiled file is `frontend/dist/main.css`; it is built, not committed. Reason: [spec 000, row `6.1`][s000-6]. |
| `400.2` The compiler | Dart Sass, the `sass` package, pinned to one exact version in `frontend/package.json` with a lock file. Files load each other with `@use` and `@forward` only; `@import` is not used anywhere. Reason: [spec 000, rows `0.2` and `6.1`][s000-6]. |
| `400.3` Docker only | One service, `frontend`, is added to `docker-compose.yml` under a profile, so `docker compose up -d` never starts it. Its image is built from a Node image pinned to one exact tag, with the packages installed while the image is built. One command compiles the stylesheet. The service mounts `./frontend/dist` from the host at the folder it writes to, so the compiled file lands on the host at `frontend/dist/main.css`. Module `410` does not read that file: the `web` image compiles its own copy in a build stage. Reason: [D15][d15], [finding `AR`][f-ar]. |
| `400.4` The folders | `abstracts/` holds tokens, functions, and mixins, and emits no CSS. `base/` holds the custom properties, the reset, and the bare element rules. `layout/` holds blocks that arrange other blocks. `components/` holds blocks used on more than one page. `pages/` holds blocks that exist on one kind of page. `main.scss` only loads the others. Reason: [spec 000, row `6.1`][s000-6], [finding `AY`][f-ay]. |
| `400.5` One block per partial | A partial in `layout/`, `components/`, or `pages/` is named for its block (`_card.scss` for `card`) and emits only classes that start with that name. Reason: [spec 000, row `6.4`][s000-6], [finding `AZ`][f-az]. |
| `400.6` Colors | Every color in the stylesheet is a named token, written out once as a CSS custom property in `:root`, and used through `color(name)`. The reference's nine hard-coded whites and its other hard-coded colors each get a name by role. `--color-accent`, which duplicated `--color-star` and was never used, is not carried. Reason: [finding `AY`][f-ay]. |
| `400.7` Lengths | Every length comes from a scale in `abstracts/`: spacing, font size, radius, border width, letter spacing, and fixed sizes. The scales hold exactly the values the reference uses, so the first build moves nothing by a pixel. Reason: [finding `AY`][f-ay], [D12][d12]. |
| `400.8` One breakpoint | One breakpoint, named `wide`, at 640 pixels, reached through one mixin. The source is mobile-first: base rules are the narrow layout, and the mixin adds the wide one with `@media (width > 640px)`, the exact opposite of the reference's `(max-width: 640px)`, so no width falls between the two. A fallback is named under Option B. Reason: [spec 000, row `6.3`][s000-6], [finding `AX`][f-ax], [D25][d25]. |
| `400.9` Naming | Block, element, modifier: `card`, `card__title`, `pagination__item--current`. Outside the bare element rules in `base/`, every selector in the compiled file is one class, with at most a state such as `:hover`. No selector names a heading or depends on nesting. Reason: [spec 000, row `6.4`][s000-6], [finding `AZ`][f-az]. |
| `400.10` The class names are a contract | The Class Map in the Design section gives every old selector its new class. Modules `410` and `420` use those names and no others. Reason: [D22][d22]. |
| `400.11` What equivalent means | For every row of the Class Map, at every viewport width, the new classes carry the same declarations with the same values as the old selectors did. Names, file layout, and the direction of the media query differ; what a browser is told to draw does not. Reason: [spec 000, row `6.1`][s000-6], [Not Required, item `K`][not-required]. |
| `400.12` The checks | The tests run on Node's built-in test runner and read CSS with `postcss`; both versions are pinned. No style linter is added: the criteria below check tokens, naming, and layout directly. A fallback for `postcss` is named under Option B. Reason: [D24][d24], [D25][d25]. |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### Files

```txt
frontend/
  package.json, package-lock.json   sass and the check packages, exact versions
  Dockerfile                        the frontend image: pinned Node, packages installed at build
  .gitignore                        node_modules/, dist/
  scss/
    main.scss                       @use lines only
    abstracts/
      _index.scss                   forwards tokens, functions, and mixins
      _tokens.scss                  the maps: colors, space, font sizes, radius, shadow, and the rest
      _functions.scss               color(), space(), font-size(), radius(), and the rest
      _mixins.scss                  from()
    base/
      _root.scss                    the custom properties
      _reset.scss
      _elements.scss                html, body, a, img
    layout/
      _container.scss  _section.scss  _card-grid.scss
    components/
      _site-header.scss  _site-nav.scss  _hero.scss  _card.scss  _stars.scss  _badge.scss
      _review-item.scss  _pagination.scss  _site-footer.scss
    pages/
      _brand-hero.scss  _brand-body.scss  _reviews-section.scss  _review-hero.scss  _page-body.scss
  tests/acceptance/                 one test per criterion
docker-compose.yml                  one service added under a profile: frontend
README.md                           one section added: Compile The SCSS
```

### The Token Interface

- **`A`**: `One Way In` -- a partial MUST reach tokens with the single line `@use "../abstracts" as *;` and MUST NOT load `_tokens.scss` directly.
- **`B`**: `Functions` -- `color($name)` returns `var(--color-$name)`. `space($pixels)` returns a length from the spacing scale, keyed by its pixel count: `space(22)` is `22px`. `font-size($step)` returns a size from the type scale, keyed by step number from the smallest, `1`, upward. `radius($name)`, `shadow($name)`, `border-width($name)`, `tracking($name)`, and `size($name)` return the named value.
- **`C`**: `An Unknown Name Stops The Build` -- every function MUST fail the compile, with the name it was given, when the name is not in its scale.
- **`D`**: `The Breakpoint Mixin` -- `@include from(wide) { ... }` MUST be the only way a media query is written.

### The Colors

| Token | Value | Used for |
|-------|-------|----------|
| `bg` | `#f7f7f5` | page background |
| `surface` | `#ffffff` | cards, headers, panels, page numbers |
| `on-primary` | `#ffffff` | text on the hero and on the current page number |
| `text` | `#1a1a1a` | body text |
| `text-strong` | `#1f2937` | review body |
| `text-soft` | `#374151` | card excerpt |
| `muted` | `#6b7280` | meta lines and bylines |
| `border` | `#e5e7eb` | every hairline border |
| `primary` | `#0f766e` | links, the hero's start, the current page number |
| `primary-dark` | `#115e59` | badge text |
| `primary-deep` | `#134e4a` | the hero's end |
| `star` | `#f59e0b` | full stars |
| `star-empty` | `#d1d5db` | empty stars |
| `badge-bg` | `#ecfdf5` | badge background |
| `badge-border` | `#d1fae5` | badge border |
| `footer-bg` | `#111827` | footer background |
| `footer-text` | `#d1d5db` | footer text |
| `footer-link` | `#9ca3af` | footer links |

### The Class Map

Bare element rules (`:root`, `*`, `html, body`, `a`, `a:hover`, `img`) keep their selectors. Where a row lists two old selectors, both applied to the same element, and the element now carries both new classes.

| Old selector | New class | Partial |
|--------------|-----------|---------|
| `.container` | `.container` | `layout/_container` |
| `.site-header` | `.site-header` | `components/_site-header` |
| `.container` and `.site-header .container` | `.container` and `.site-header__inner` | `components/_site-header` |
| `.site-title` | `.site-header__title` | `components/_site-header` |
| `.site-title a` | `.site-header__title-link` | `components/_site-header` |
| `.site-nav` | `.site-nav` | `components/_site-nav` |
| `.site-nav a` | `.site-nav__link` | `components/_site-nav` |
| `.site-nav a:hover` | `.site-nav__link:hover` | `components/_site-nav` |
| `.hero` | `.hero` | `components/_hero` |
| `.hero h1` | `.hero__title` | `components/_hero` |
| `.hero p` | `.hero__lead` | `components/_hero` |
| `.section` | `.section` | `layout/_section` |
| `.section h2` | `.section__title` | `layout/_section` |
| `.section-header` | `.section__header` | `layout/_section` |
| `.section h2` and `.section-header h2` | `.section__title` and `.section__title--flush` | `layout/_section` |
| `.section-header a` | `.section__more` | `layout/_section` |
| `.grid` | `.card-grid` | `layout/_card-grid` |
| `.card` | `.card` | `components/_card` |
| `.card:hover` | `.card:hover` | `components/_card` |
| `.card h3` | `.card__title` | `components/_card` |
| `.card h3 a` | `.card__title-link` | `components/_card` |
| `.card .meta` | `.card__meta` | `components/_card` |
| `.card .excerpt` | `.card__excerpt` | `components/_card` |
| `.stars` | `.stars` | `components/_stars` |
| `.stars .star-full` | `.stars__star--full` | `components/_stars` |
| `.stars .star-empty` | `.stars__star--empty` | `components/_stars` |
| `.stars .rating-value` | `.stars__value` | `components/_stars` |
| `.badge` | `.badge` | `components/_badge` |
| `.brand-hero` | `.brand-hero` | `pages/_brand-hero` |
| `.brand-hero h1` | `.brand-hero__title` | `pages/_brand-hero` |
| `.brand-hero .brand-meta` | `.brand-hero__meta` | `pages/_brand-hero` |
| `.brand-hero .brand-meta strong` | `.brand-hero__meta-value` | `pages/_brand-hero` |
| `.brand-body` | `.brand-body` | `pages/_brand-body` |
| `.brand-body .content` | `.brand-body__content` | `pages/_brand-body` |
| `.reviews-section` | `.reviews-section` | `pages/_reviews-section` |
| `.reviews-section h2` | `.reviews-section__title` | `pages/_reviews-section` |
| `.review-item` | `.review-item` | `components/_review-item` |
| `.review-item .review-head` | `.review-item__head` | `components/_review-item` |
| `.review-item h3` | `.review-item__title` | `components/_review-item` |
| `.review-item h3 a` | `.review-item__title-link` | `components/_review-item` |
| `.review-item .review-byline` | `.review-item__byline` | `components/_review-item` |
| `.review-item .review-body` | `.review-item__body` | `components/_review-item` |
| `.review-hero` | `.review-hero` | `pages/_review-hero` |
| `.review-hero .brand-link` | `.review-hero__brand-link` | `pages/_review-hero` |
| `.review-hero h1` | `.review-hero__title` | `pages/_review-hero` |
| `.site-footer` | `.site-footer` | `components/_site-footer` |
| `.site-footer a` | `.site-footer__link` | `components/_site-footer` |
| `.page-body` | `.page-body` | `pages/_page-body` |
| `.page-body h1` | `.page-body__title` | `pages/_page-body` |
| `.pagination` | `.pagination` | `components/_pagination` |
| `.pagination .page-numbers` | `.pagination__item` | `components/_pagination` |
| `.pagination .page-numbers` and `.pagination .page-numbers.current` | `.pagination__item` and `.pagination__item--current` | `components/_pagination` |

### How Equivalence Is Checked

- **`A`**: `Two Files` -- the check reads `reference/theme.css` and `frontend/dist/main.css`, and nothing else.
- **`B`**: `Row By Row` -- for each row of the Class Map and each bare element rule, it gathers the declarations the old selectors give an element and the declarations the new classes give it, later rules overriding earlier ones, with each media query applied or not for the width being checked.
- **`C`**: `Four Widths` -- 320, 640, 641, and 1280 pixels. 640 and 641 sit on either side of the one breakpoint.
- **`D`**: `Values Resolved` -- every `var(--name)` is replaced by the value `:root` gives it in that file, and values are compared after trimming spaces and lowering case. A row passes when the two sets of declarations are the same.

### Option B

Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is written in the evidence file with what failed.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| The breakpoint's media query (decision `400.8`) | `@media (width > 640px)` | `@media not all and (max-width: 640px)`, which says the same thing in the older syntax | the compiler, the CSS reader in the tests, or a browser we must support does not accept the range syntax |
| Reading CSS in the tests (decision `400.12`) | `postcss` | `css-tree` | `postcss` fails to parse the compiled file, or will not load as the tests import it |

With Option B for the media query, the condition `I31-AC4` and `I31-AC11` look for is the Option B text.

### Rules For The Build

The eight rules of module spec 100 hold here, read for a front-end module: tests first and sealed, tests from outside, test names carry the criterion, every fault planted, doc comments with a `See:` line, tags confirmed before pinning, shipped files, and no secret. These are added.

- **`A`**: `Test Names` -- each test title MUST start with its criterion's ID, as in `I31-AC2`.
- **`B`**: `Tests From Outside` -- a test MUST use only what an engineer can use: the compile command, the compiled file, the source files as text, and `reference/theme.css`. It MUST NOT call a private function of the build.
- **`C`**: `Pins Confirmed` -- the Node image tag, `sass`, and `postcss` MUST each be confirmed to exist before pinning. A tag that cannot be confirmed is a stop.
- **`D`**: `Prior Proofs First` -- the probes named in each criterion's Prior proof are asked for before a test is written, and ported where usable. The evidence table says ported or new for each.
- **`E`**: `Earlier Modules Stay Green` -- the sealed tests of module 100 MUST still pass, unchanged.
- **`F`**: `The Reference Is Read Only` -- `reference/theme.css` MUST NOT be changed.

## Acceptance Criteria

The compile command is the one printed in the README section Compile The SCSS. Each planted fault is applied, caught, and removed.

- **`I31-AC1`**: Given a fresh clone with only Docker installed, When the compile command from the README is run, Then it exits `0` and `frontend/dist/main.css` exists on the host, through the mount of decision `400.3`, and is not empty. Planted fault: the README names a script that `frontend/package.json` does not define. Prior proof: none.
- **`I31-AC2`**: Given the compiled stylesheet, When each row of the Class Map and each bare element rule is checked at 1280 pixels, Then every row carries the same declarations and values as the reference. Planted fault: the spacing scale's value for `22` is changed to `24px`. Prior proof: Not Required item `K` (run 2 E6; run 3 C1).
- **`I31-AC3`**: Given the compiled stylesheet, When the same check is made at 320, 640, and 641 pixels, Then every row matches the reference at each width. Planted fault: the breakpoint mixin writes `(min-width: 640px)`, so the wide layout also applies at exactly 640 pixels. Prior proof: finding `AX` (run 2 E5; run 3 C2).
- **`I31-AC4`**: Given the compiled stylesheet, When its media queries are listed, Then every one has the condition `(width > 640px)` and no other condition appears. Planted fault: one partial writes its own `@media (min-width: 768px)` in place of the mixin. Prior proof: finding `AX` (run 2 E5; run 3 C2).
- **`I31-AC5`**: Given the source files, When every file under `frontend/scss/` outside `abstracts/` is read as text with its comments removed, Then none holds a color written as a hex code or a color function, and none holds a number with the unit `px`, `rem`, or `em`. Planted fault: `components/_card.scss` sets `color: #374151` directly. Prior proof: finding `AY` (run 2 E1 to E4; run 3 C3 to C5).
- **`I31-AC6`**: Given the compiled stylesheet, When its custom properties are listed, Then each is defined exactly once, each is used at least once, every `var()` names one that is defined, and none is named `--color-accent`. Planted fault: `--color-accent` is left defined and unused. Prior proof: finding `AY` (run 2 E1 to E4; run 3 C3 to C5).
- **`I31-AC7`**: Given the compiled stylesheet, When every selector outside the bare element rules is read, Then each is a single class in block, element, modifier form, with at most one state such as `:hover`. Planted fault: the card title is written as `.card h3`. Prior proof: finding `AZ` (run 2 E7 in part; run 3 C6, C7, N1, N2, N3).
- **`I31-AC8`**: Given the compiled stylesheet, When its classes are listed, Then every class in the New class column of the Class Map appears in the stylesheet, and no class of the Old selector column that the map replaced, such as `page-numbers`, `grid`, or `star-full`, appears. Planted fault: a rule for the WordPress class `.page-numbers` is carried over. Prior proof: finding `AZ` (run 2 E7 in part; run 3 C6, C7, N1, N2, N3).
- **`I31-AC9`**: Given each partial in `layout/`, `components/`, and `pages/`, When it is compiled alone, Then every class it emits starts with the block its file is named for. Planted fault: the `.badge` rule is placed in `components/_card.scss`. Prior proof: finding `AZ` (run 2 E7 in part; run 3 C6, C7, N1, N2, N3).
- **`I31-AC10`**: Given `abstracts/_index.scss`, When it is compiled alone, Then the output holds no CSS rule. Planted fault: the `:root` block is written inside `abstracts/_tokens.scss`. Prior proof: none.
- **`I31-AC11`**: Given a temporary copy of `frontend/scss/`, and in that copy a new file `components/_example.scss` holding `@use "../abstracts" as *;` and one rule, `.example`, that uses `color(primary)`, `space(22)`, and `@include from(wide)`, and one line added to `main.scss`, When the copy is compiled, Then the compile exits `0`, its output holds `.example` with `22px` and inside a `(width > 640px)` query, no other file of the copy was changed, and the working tree is left as it was, pass or fail. Planted fault: `abstracts/_index.scss` does not forward the mixins. Prior proof: none.
- **`I31-AC12`**: Given the source files, When every file under `frontend/scss/` is read as text and the compile command is run, Then no file holds `@import` and the compile prints nothing to standard error. Planted fault: `main.scss` loads one partial with `@import`. Prior proof: none.
- **`I31-AC13`**: Given a stack that is down, When `docker compose up -d` is run, Then `docker compose ps --all` lists no `frontend` container. Planted fault: the `frontend` service is declared without a profile. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 20 |
| `runtime_seconds_max` | 120 |

- **`A`**: `Where The Numbers Come From` -- 13 criteria, with half again as headroom, rounded up, gives 20 tests. The run time is an estimate, not a measurement: 5 seconds a test, for tests that compile the stylesheet and read it, is 100 seconds, rounded up to the next 30. Only module 100 has been timed, at about 1.8 seconds a test. Both numbers are tuned in a new version of this spec after this module is built. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `What A Browser Draws` -- the check compares what the two stylesheets declare. It does not render a page and compare computed styles. The audit says its own browser probes of the stylesheet cannot be re-run ([Open Items][open-items], item `B`), so the Prior proofs named above may come back with no usable probe.
- **`B`**: `Markup` -- that an element carries the right classes is the business of the templates (module `410`) and the component (module `420`). A stylesheet that is equivalent rule by rule still draws a wrong page under wrong markup.
- **`C`**: `Specificity` -- the old selectors were stronger than a single class (`.card h3` against `.card__title`). On markup that follows the Class Map the result is the same; on markup that mixes old and new names it may not be.
- **`D`**: `Contrast` -- no color changes, so the old theme's contrast, good and bad, is carried as it was ([Not Required][not-required], item `L`).
- **`E`**: `Is It Easy To Extend` -- `I31-AC11` shows that one partial and one line are enough. Whether the structure reads well to a second engineer is a judgment for review, not a test.
- **`F`**: `The Scales As A Design System` -- the spacing scale holds every length the reference used, tidy or not. It is one place to tidy later, not yet a tidy scale.

## Alternatives Considered

- **`A`**: `Keep The Old Class Names` -- rejected: six selectors are tied to headings and most depend on nesting, so a second engineer cannot move markup without breaking styles ([finding `AZ`][f-az]).
- **`B`**: `A Tidy Spacing Scale Now` -- rejected for the first build: rounding 22 pixels to 24 changes the look and makes "equivalent" a matter of opinion. The scale exists so that change is one line later.
- **`C`**: `min-width: 641px` -- rejected: a zoomed browser can sit between 640 and 641 pixels, where neither layout would apply.
- **`D`**: `Compare In A Headless Browser` -- rejected for this module: it adds a browser to the check packages to compare 52 rules that can be compared as text. Module `420` may need a browser for the keyboard; this module does not.
- **`E`**: `A Style Linter` -- rejected under decision `400.12`: the criteria check the same rules directly, with nothing more to pin.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the folders, the token interface, eighteen colors, the Class Map of 52 rows, twelve decisions, thirteen criteria with planted faults and prior proofs. |
| Dec 13 2026 | v2 | Both unresolved questions are closed: the lead approved the front-end check tools (D24, decision `400.12`), and the spec method page now allows checks that are not HTTP (its v3, on main). Status is Active. No decision and no criterion changed. |
| Dec 13 2026 | v3 | From the lead's review of pull request #38 (D25). An Option B section names a fallback for the media query and for `postcss`. Decision `400.3` and `I31-AC1` say how the compiled file reaches the host. `I31-AC5` reads files with comments removed. `I31-AC11` runs on a temporary copy, so a failed run leaves nothing behind. No decision's Option A changed. |
| Dec 13 2026 | v4 | `I31-AC8` reworded. As first written it required the stylesheet to hold no class outside the Class Map, so its sealed test would have failed the day module 420 added its own classes. It now requires every mapped class to be present and every replaced old class to be absent. Its planted fault and prior proof are unchanged. Nothing is built yet, so no sealed test is touched. |
| Dec 13 2026 | v5 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 20 tests, and at most 120 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |

[s000-6]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#6-scss-architecture
[not-required]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
[open-items]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#open-items
[f-ar]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ar
[f-ax]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ax
[f-ay]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ay
[f-az]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-az
[d12]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d12-the-canonical-spec-sets-the-front-end-boundaries-the-designer-decides-the-look
[d15]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d15-additions-to-two-shipped-files-and-nothing-else
[d25]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d25-every-spec-names-an-option-b-starting-with-spec-400
[d24]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d24-front-end-checks-run-on-nodes-test-runner-and-postcss
[d22]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d22-the-component-uses-the-scss-trees-class-names
