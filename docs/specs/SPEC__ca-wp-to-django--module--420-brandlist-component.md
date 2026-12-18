# SPEC: Module -- 420 BrandList Component

**File:** `docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md`

v10 | Fri Dec 18 2026 - 12:15 AM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md`, `SPEC__ca-wp-to-django--module--210-top-review-snippet.md`, `SPEC__ca-wp-to-django--module--400-scss-source-tree.md`, `SPEC__ca-wp-to-django--module--410-server-rendered-pages.md`

---

## Summary

The React `<BrandList />` component and the page it lives on, `/brand/`. `CHALLENGE.md` lines 60 to 71 ask for one component built as if it would ship: it reads the brand list endpoint, filters by industry, sorts, handles loading, empty, and error, works from the keyboard, and fits a phone and a desktop. The fifth decision asks where its state lives. It lives in the address bar, so a reload, a shared link, and the Back button all keep the view. Every one of those claims is checked in a real browser against the running page.

## Goals

- **`A`**: `The Address Is The State` -- filter, sort, and page are in the URL, under the API's own names; nothing else remembers them ([D19][d19]).
- **`B`**: `Four States, All Handled` -- loading, empty, error, and ready each have something to show and a way forward ([D20][d20]).
- **`C`**: `Usable Without A Mouse, And By A Screen Reader` -- the floor the lead approved, item by item ([D23][d23]).
- **`D`**: `Nothing The Endpoint Does Can Surprise It` -- a null rating, a missing top review, a page past the end, and a hand-edited address are each handled ([spec 000, row `5.3`][s000-5]).

## Non-Goals

- **`A`**: `A New Look` -- the Designer decides the look inside this structure ([D12][d12]).
- **`B`**: `Search, Or Any Write` -- the component only reads.
- **`C`**: `Working Without JavaScript` -- with scripts off, the page says the list needs them and links to the homepage, which is rendered on the server.
- **`D`**: `A State Library Or A Data Library` -- none is used ([D20][d20]).
- **`E`**: `Other Pages` -- the component is mounted on `/brand/` only.

## Decisions

| Decision | Value |
|----------|-------|
| `420.1` The page | `/brand/`, rendered by Django with the site's header and footer, one `h1`, "Brands", and one element the component mounts on. Spec 000 row `0.9` gains this address, and the navigation on every page gains a Brands link. Reason: [D26][d26], [D21][d21]. |
| `420.2` Where the code lives | `frontend/src/`: components in `components/`, hooks in `hooks/`, types in `types/`, and one entry file. Every file name is lowercase with dashes. Reason: [D13][d13]. |
| `420.3` Language and build | TypeScript, with strict null checks. The source is built to one script with a hash in its file name, in a build stage of the `web` image, and served by the app as the stylesheet is. The type check is the code gate; no linter is added. Reason: [D21][d21], [D24][d24]. |
| `420.4` Dependencies | `react` and `react-dom` at run time, and nothing else. Build and check tools are development dependencies. Every version is pinned. Reason: [D20][d20], [spec 000, row `0.2`][s000-0]. |
| `420.5` State | `industry` (repeatable), `ordering`, and `page` live in the URL. A value at its default is left out of the URL. A change by the visitor adds a history entry, so Back undoes it. A filter or sort change removes `page`. Scroll position on `/brand/` is saved on `pagehide` in `sessionStorage` per URL and restored after the initial cards render on `back_forward` navigation. Reason: [D19][d19], [issue #118][i118]. |
| `420.6` A hand-edited address | A value the API would refuse (an unknown sort, an industry that does not exist, a page that is not a whole number above zero) is removed from the URL before any request, without adding a history entry. An industry may be typed as its plain non-Latin word: it is kept, and the API is asked for the stored, percent-encoded slug. A page past the end is replaced by page 1 the same way. The visitor sees the list, not an error. Reason: [spec 000, row `5.3`][s000-5], [finding `U`][f-u]. |
| `420.7` Fetching | One hook, `hooks/use-brand-list.ts`, makes the request, cancels the one before it when the URL changes, and never shows a late answer to an old question. A request whose whole answer has not come after 15 seconds is cancelled and counts as failed. Each request has its own 15 seconds. The list is loading in the same draw as the new address, so nothing of the old page can take the focus and go away with it. It reports `loading`, `empty`, `error`, or `ready`. Reason: [D20][d20], [issue #184][i184]. |
| `420.8` The four states | Loading: on initial load with no rows yet, the results region is marked busy and says "Loading brands"; on subsequent filter, sort, or page loads while previous cards exist, the old cards stay visible, dimmed (`.brand-list__grid--loading`), and `inert` until the new rows settle; if that request fails, the stale cards unmount, the error panel with Retry appears, `[role="status"]` announces the error, and focus remains on the triggering control (checkbox, sort select, or `#brand-list-heading` after a page change). Empty: "No brands match these filters." and a Clear filters button. Error: "Could not load brands." and a Retry button. Ready: the list. Pressing Clear filters or Retry moves focus to the results heading, as a page change does; the first load never moves focus. Reason: [D20][d20], [D23][d23], [issue #117][i117], [issue #118][i118]. |
| `420.9` The filter | A group of checkboxes, one for each industry, under the legend "Industry". More than one may be checked; a brand shows when its industry is any of them. The industries are written into the page by Django, so the component needs no second endpoint. Reason: [module spec 200, decisions][s200-decisions], [finding `AA`][f-aa]. |
| `420.10` The sort | One labelled select, "Sort by", with four choices: Best rated, Lowest rated, Most reviews, Fewest reviews. Choosing one asks the API again; rows are never re-sorted in the browser. Reason: [finding `AB`][f-ab]. |
| `420.11` A card | An `article` in a list item: the industry, the name linked to the brand's page, the stars and rating or "Not yet rated", the review count, the headquarters in a `.meta` paragraph (`<p class="meta">`) directly under the stars matching the homepage card (omitted with no empty line when the brand has none), the short description, and, when the brand has a top review, its snippet in quotation marks with a "Review by" label and the reviewer's name, or "Anonymous" when none is stored, linked to the review (with any trailing full stop stripped before `…`). Reason: [spec 000, row `5.3`][s000-5], [module spec 210, decision `210.4`][s210], [finding `X`][f-x], [issue #118][i118], [issue #139][i139]. |
| `420.12` Paging | Previous and Next buttons and the text "Page 2 of 5" when `totalPages > 1`, hidden when everything fits on one page. A button that leads nowhere is disabled. After a page change, focus moves to the results heading. Back and Forward move it there too when it was on something in the results or the paging, which they redraw; from a filter or the sort it does not move. Reason: [D23][d23], [issue #118][i118], [issue #184][i184]. |
| `420.13` Announcing | One polite live region announces the brand count once after each ready or empty load ("1 brand" when total is 1, "N of M brands" otherwise, and "0 brands" on empty), and announces the error message once inside `.visually-hidden` after each failed load so the visible error panel is not duplicated, clearing while loading so a second failure announces again. Reason: [D23][d23], [issue #117][i117], [issue #118][i118]. |
| `420.14` Class names | The theme's own class names and structure for what the theme had, from module spec 400's Class Map, and the app layer's classes listed in this spec for the rest. No inline style. Reason: [D41][d41], [D22][d22]. |
| `420.15` The checks | The criteria are run in a real headless browser against the running stack, from a container. Pure functions, such as reading and writing the URL's values, also have tests on Node's built-in runner. Reason: [D31][d31], [D24][d24]. |
| `420.16` Two earlier specs are amended | Spec 000 row `0.9` gains `/brand/`. Module spec 400's `I31-AC8` is reworded so that it holds when this module adds classes to the stylesheet. Reason: [D26][d26]. |
| `420.17` One way to run it | The component is built into the `web` image and runs as part of the stack, at `/brand/`. There is no development server of its own. Reason: [D32][d32]. |
| `420.18` An answer in the wrong shape | The API's answer is checked before it is drawn (`utils/brand-answer.ts`). An answer without a number in `count` and a list in `results` is the error state, not the empty one. A row without every value a card shows, each of its own type, is left out and named in the console; the others are drawn, and the count line says how many of how many. When no row is left, it is the error state. Should the component itself fail to draw, an error boundary shows the error and a Retry that loads the page again. Reason: [D20][d20], [issue #184][i184]. |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### The Page And Its Markup

```txt
main
  section.hero.hero--compact              h1 "Brands", and one sentence
  section.section
    div#brand-list-root                   the component mounts here
      form.brand-list__controls
        fieldset.filter-group             legend "Industry"; one labelled checkbox per industry
        label + select.sort-control       "Sort by"
      div.section-header
        h2.brand-list__heading            "Results", focusable by script
        p.brand-list__status              role="status", polite: "12 of 30 brands", or .visually-hidden error text
      section.brand-list__results         named by the heading; aria-busy while loading
        ul.grid.grid--list > li.grid__item > article.card
                                          or one .status-message (loading, empty, error)
      nav.pagination                      Previous, "Page 2 of 5", Next
    noscript                              the list needs JavaScript; a link to the homepage
```

A card is the theme's: the badge in its wrapper, the name in an `h3`, the stars with the count beside them, a `.meta` paragraph (`<p class="meta">`) with the headquarters when the brand has one (omitted when empty, matching the homepage card), and the `.excerpt`. The top review follows it.

### Classes This Module Adds

All are in the app layer of [module spec 400][s400-app].

| Class | Partial |
|-------|---------|
| `.brand-list__controls`, `.brand-list__status`, `.brand-list__results`, `.brand-list__heading`, `.brand-list__grid--loading` | `app/_brand-list` (the heading looks as the theme draws it, so it needs no rule) |
| `.filter-group`, `.filter-group__legend`, `.filter-group__option` | `app/_filter-group` |
| `.sort-control`, `.sort-control__label` | `app/_sort-control` |
| `.status-message`, `.status-message--loading`, `.status-message--empty`, `.status-message--error`, `.status-message__action` | `app/_status-message` |
| `.card__count`, `.card__snippet`, `.card__snippet-source` | `app/_card` |
| `.grid--list`, `.grid__item` | `app/_grid` |
| `.pagination__button`, `.pagination__status` | `app/_pagination` |
| `.hero--compact` | `app/_hero` |
| `.visually-hidden` | `app/_visually-hidden` |

### Rules

- **`A`**: `One Source` -- the component MUST read filter, sort, and page from the URL on every render and MUST NOT keep a second copy in memory.
- **`B`**: `The API's Names` -- the URL's parameter names and values MUST be exactly the API's.
- **`C`**: `Ask, Do Not Rearrange` -- a filter, sort, or page change MUST make a new request. Rows MUST NOT be filtered or sorted in the browser.
- **`D`**: `Nulls Are Typed` -- the row's type MUST mark `average_rating` and `top_review` as possibly null, and the type check MUST pass with strict null checks on.
- **`E`**: `Every Control Has A Name` -- each control MUST have a visible label a screen reader also reads.
- **`F`**: `Focus Is Never Lost` -- after any user-triggered update (including paging, Clear filters, Retry, and the browser's Back and Forward) the focused element MUST still exist, or focus MUST be moved to the results heading; the initial page load MUST NOT move focus, whether it succeeds or fails.
- **`G`**: `Real Controls` -- checkboxes, a select, and buttons MUST be the native elements, not styled generic ones.
- **`H`**: `The Script Stays On Its Page` -- the script element, and the data Django writes into the page for it, MUST be on `/brand/` only. The homepage, a brand page, and a review page MUST hold no `script` element: criteria `I30-AC14` to `I30-AC16` of [module spec 410][s410-ac] read those pages for one.
- **`J`**: `The Brands Link Brings No New Class` -- the Brands link MUST carry no class, as the Home link carries none: `.site-nav a` styles both. So the three pages of module `410` still hold no class outside the Class Map (`I30-AC25`).

### Option B

Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is written in the evidence file with what failed.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| The build tool (decision `420.3`) | Vite | the esbuild command line | the build cannot produce one hashed script the Django page can name |
| Running the criteria (decision `420.15`) | Playwright, headless, from its own pinned container | the component tested on Node's runner with a simulated page (jsdom and Testing Library) | the browser container cannot run on the machine or cannot reach the stack |
| Delaying or failing a response in a test | the browser intercepts the request | a small stand-in server the test points the page at | interception is not available in the chosen tool |
| The list of industries (decision `420.9`) | written into the page by Django | one more public endpoint, `GET /api/industries/`, with spec 000 row `0.9` amended | the page cannot hand the data to the script cleanly |
| Getting the script into the `web` image | built in a stage of the image build | copied in from `frontend/dist/`, built first with the front-end service | the build stage cannot reach `frontend/` from the repository-root context |

With Option B for running the criteria, there is no real browser: `I29-AC12`, `I29-AC17`, `I29-AC18`, and `I29-AC20` cannot be shown and move to Not Proven, and the evidence file says so.

### Files

```txt
frontend/
  package.json, package-lock.json     react, react-dom; the build and check tools as development dependencies
  tsconfig.json                       strict
  src/
    main.tsx                          mounts BrandList on #brand-list-root
    components/                       brand-list.tsx  brand-card.tsx  industry-filter.tsx  sort-control.tsx
                                      list-pagination.tsx  status-message.tsx  error-boundary.tsx
    hooks/                            use-brand-list.ts  use-list-params.ts
    types/                            brand-types.ts
    utils/                            list-params.ts  (read, clean, and write the URL's values)
                                      brand-answer.ts  (check the API's answer)
  scss/app/                           the new partials of the table above
  tests/                              unit tests for utils; the browser tests for the criteria
backend/
  catalog/page_views.py, urls.py      the /brand/ page
  catalog/templates/catalog/          brand_list.html; base.html gains the Brands link
  Dockerfile                          the build stage also builds the script
docker-compose.yml                    one service added under a profile, for the browser tests
README.md                             the pages section gains the brand list and how to build and run the component
docs/evidence/                        the evidence file for this module's build
```

### Rules For The Build

The eight rules of [module spec 100][s100-rules] hold here, read for a front-end module, with the rules module spec 200 adds for planting rows. These are added.

- **`A`**: `Tests Drive The Page` -- a criterion's test opens `/brand/` on the running stack and acts as a visitor does: it clicks, types, presses keys, and reads what the page shows. It MUST NOT import a component.
- **`B`**: `Versions Confirmed` -- no version of React, TypeScript, the build tool, or the browser tool has been read. Each MUST be confirmed before pinning; one that cannot be confirmed is a stop.
- **`C`**: `Prior Proofs First` -- the probes named in each criterion's Prior proof are asked for before a test is written, and ported where usable. The audit ran nothing on a component, so most say none.
- **`D`**: `Option B Is Reported` -- taking any Option B is written in the evidence file, with what failed.
- **`E`**: `Earlier Modules Stay Green` -- every sealed test of an earlier module MUST still pass, unchanged.

## Acceptance Criteria

Each Given starts from an empty catalog with rows planted as module spec 200 describes, and each When happens in the browser on `/brand/` unless it says otherwise.

- **`I29-AC1`**: Given one brand, When `/brand/` and `/` are opened, Then `/brand/` answers `200` with exactly one `h1`, "Brands", and the navigation of both pages holds a link named Brands that leads to `/brand/`. Planted fault: the navigation is left with Home only. Prior proof: finding `AU` (run 1 N27 to N32; run 7 S21).
- **`I29-AC2`**: Given three brands with reviews, When the page has loaded, Then the results are a list of three items, each an `article` showing the brand's name as a link to `/brand/<slug>/`, its industry, its rating with one decimal, its review count, and its short description. Planted fault: the name is plain text, not a link. Prior proof: none.
- **`I29-AC3`**: Given one brand with no reviews, When the page has loaded, Then its card says "Not yet rated" and the page shows neither the word `null` nor `0.0`. Planted fault: the rating is printed as it arrives. Prior proof: finding `X` (run 4 F53; run 5 F41; run 6 F29; run 7 D24; run 9 B03).
- **`I29-AC4`**: Given one brand with a review and one with none, When the page has loaded, Then the first card shows the top review's snippet and reviewer name, linked to `/review/<slug>/`, the second card shows no snippet, and the page is in the ready state. Planted fault: the snippet is read without checking for a missing top review, so the list fails to draw. Prior proof: finding `Y` (run 4 F56; run 5 F43; run 6 F14; run 9 B15, B17 in part).
- **`I29-AC5`**: Given the API's answer held back by the test, When the page is opened, Then the results region has `aria-busy` set to `true` and shows "Loading brands"; and when the answer is let through, `aria-busy` is `false` and the list is shown. Planted fault: the busy mark is never set. Prior proof: none.
- **`I29-AC6`**: Given brands in `insurance` only and an industry `telecom` with no brand, When Telecom is checked, Then the page shows "No brands match these filters." and a Clear filters button; and when that button is pressed, the box is unchecked, the URL has no `industry`, and the list is back. Planted fault: an empty answer leaves the results region blank. Prior proof: finding `T` (run 4 F50; run 5 F40; run 9 B14, N01).
- **`I29-AC7`**: Given the API answering `500` for the first request, When the page is opened, Then it shows "Could not load brands." and a Retry button; and when the API is restored and Retry is pressed, the list is shown. Planted fault: a failed request leaves the page loading for ever. Prior proof: none.
- **`I29-AC8`**: Given brands in `insurance`, `telecom`, and `finance`, When Insurance is checked and then Telecom, Then after the first the URL holds `industry=insurance` and only insurance brands show, and after the second the URL holds both and brands of both show. Planted fault: the filter is kept in the component and the URL does not change. Prior proof: finding `AA` (run 5 F10; run 6 F27; run 9 B13, N04 to N06).
- **`I29-AC9`**: Given thirteen brands, where the one with the most reviews is on the second page in the default order, When Most reviews is chosen, Then the URL holds `ordering=-review_count` and that brand is the first card. Planted fault: the rows already on the page are re-sorted in the browser. Prior proof: finding `AB` (run 4 F52; run 9 B11).
- **`I29-AC10`**: Given thirteen brands and the page showing page 2, When a filter is checked, Then the URL holds no `page` and the list shows the first page of the filtered brands. Planted fault: `page` is kept when a filter changes. Prior proof: finding `U` (run 4 F51; run 5 F09; run 6 F26; run 7 S25, S26; run 9 B06, N02).
- **`I29-AC11`**: Given thirteen `telecom` brands, When `/brand/?industry=telecom&ordering=-review_count&page=2` is opened directly, Then Telecom is checked, the select shows Most reviews, the page text says "Page 2 of 2", and the list is the second page in that order. Planted fault: the component starts from its defaults and ignores the URL. Prior proof: none.
- **`I29-AC12`**: Given brands in two industries, When Insurance is checked and the browser's Back is then pressed, Then the URL, the checkbox, and the list are all as they were before the check. Planted fault: a change replaces the history entry and does not add one. Prior proof: none.
- **`I29-AC13`**: Given three brands, When `/brand/?page=99` is opened, Then the list shows the three brands, the URL holds no `page`, and no error is shown. Planted fault: the API's `404` is shown as an error. Prior proof: finding `U` (run 4 F51; run 5 F09; run 6 F26; run 7 S25, S26; run 9 B06, N02).
- **`I29-AC14`**: Given three brands, When `/brand/?ordering=name&industry=no-such-industry` is opened, Then the list shows the three brands in the default order, the URL holds neither value, and no error is shown. Planted fault: the values are sent to the API and its `400` is shown as an error. Prior proof: finding `AB` (run 4 F52; run 9 B11).
- **`I29-AC15`**: Given the answer to a first filter held back by the test, When that filter is checked, then a second filter is checked, and the first answer is let through last, Then the list shows the brands of both filters, not of the first alone. Planted fault: requests are not cancelled and the last answer to arrive is shown. Prior proof: none.
- **`I29-AC16`**: Given three brands, When the page has loaded, Then an element with the role `status` holds the text "3 of 3 brands". Planted fault: the count is shown in an element no screen reader announces. Prior proof: none.
- **`I29-AC17`**: Given thirteen brands, When only the keyboard is used, Then the Tab key reaches each checkbox, the select, and the Next button; Space checks a box and the list changes; Enter on Next shows page 2; and the focused control shows a visible outline. Planted fault: Previous and Next are generic elements with click handlers, which the Tab key skips. Prior proof: none.
- **`I29-AC18`**: Given thirteen brands, When Next is pressed, Then focus is on the results heading. Planted fault: focus is left on the page body. Prior proof: none.
- **`I29-AC19`**: Given the page loaded, When each control's accessible name is read, Then the checkbox group is named "Industry", each checkbox is named for its industry, the select is named "Sort by", and the two paging buttons are named Previous and Next. Planted fault: the select has no label. Prior proof: none.
- **`I29-AC20`**: Given six brands, When the page is shown 375 pixels wide and then 1280 pixels wide, Then at 375 the page does not scroll sideways and the cards sit one to a row, and at 1280 at least two cards share a row. Planted fault: a card is given a fixed width of 400 pixels. Prior proof: finding `AX` (run 2 E5; run 3 C2).
- **`I29-AC21`**: Given the page in each of its four states, When every `class` and `style` attribute is collected, Then every class is in module spec 400's Class Map or in this spec's table of added classes, and no `style` attribute exists. Planted fault: the loading state sets an inline style. Prior proof: finding `AZ` (run 2 E7 in part; run 3 C6, C7, N1, N2, N3).
- **`I29-AC22`**: Given the page, When the address of its script is fetched, Then the status is `200`, the content is JavaScript, and the file name holds a hash. Planted fault: the script is not built into the image, so the address answers `404`. Prior proof: finding `BB` (run 5 F46 to F49; run 6 F25, F31; run 7 D01, D02).
- **`I29-AC23`**: Given the source, When the type check command is run, Then it exits `0`. Planted fault: a component reads the top review's snippet without checking that there is a top review. Prior proof: none.
- **`I29-AC24`**: Given `frontend/package.json`, When its run-time dependencies are read, Then they are `react` and `react-dom` and nothing else. Planted fault: a data-fetching library is added. Prior proof: none.
- **`I29-AC25`**: Given the files under `frontend/src/`, When their names are listed, Then each is lowercase with dashes, every file whose name starts with `use-` is in `hooks/`, and `hooks/` holds no other file. Planted fault: the component file is named `BrandList.tsx`. Prior proof: none.
- **`I29-AC26`**: Given one brand with one review, When `/`, the brand's page, the review's page, and `/brand/` are read, Then the first three hold no `script` element and `/brand/` holds one with a `src`. Planted fault: the script is loaded from the base template, so every page carries it. Prior proof: none.
- **`I117-AC1`**: Given brands in `insurance` only and an industry `telecom` with no brand, When Telecom is checked to reach the empty state and the visitor uses only the keyboard to Tab to Clear filters and press Enter at 320, 390, 768, and 1280 pixels wide, Then focus moves to `#brand-list-heading` (never `document.body`), the brand list returns, and the single `[role="status"]` live region announces the count once with no second live region and no `aria-describedby` linking the heading to the status line. Planted fault: the focus call is removed from Clear filters. Prior proof: none.
- **`I117-AC2`**: Given the API answering `500` on the first request and `200` with three brands on the next request, When `/brand/` loads into the error state and the visitor uses only the keyboard to Tab to Retry and press Enter at 320, 390, 768, and 1280 pixels wide, Then focus moves to `#brand-list-heading` (never `document.body`), the three brands load, and the single `[role="status"]` live region announces `"3 of 3 brands"` once. Planted fault: the focus call is removed from Retry. Prior proof: none.
- **`I117-AC3`**: Given the API answering `500`, When `/brand/` loads into the error state, Then the single `[role="status"]` element holds `"Could not load brands."` inside a `.visually-hidden` span so a screen reader hears it once while sighted visitors see `"Could not load brands."` only once inside `.status-message--error` and no `role="alert"` or second live region exists. Planted fault: the status line is left empty on error. Prior proof: none.
- **`I117-AC4`**: Given the API answering `500` on both the first request and the retry request, When `/brand/` loads into the error state and the visitor presses Retry with the keyboard, Then focus moves to `#brand-list-heading` and stays off `document.body`, and the `[role="status"]` live region clears to empty while loading and then re-populates with `"Could not load brands."` on the second failure. Planted fault: the status line is not cleared while loading before the second error settles. Prior proof: none.
- **`I117-AC5`**: Given `/brand/` opened fresh with the API answering `200` and again with the API answering `500`, When the initial load finishes without any user interaction, Then `document.activeElement` is not `#brand-list-heading` (focus does not move on initial load in either case). Planted fault: a `useEffect` focuses `#brand-list-heading` on initial load or on every status change. Prior proof: none.

- **`I118-AC1`**: Given thirteen brands in the catalog at 390 pixels wide, When the visitor scrolls to the last card, opens that brand's page, and presses the browser's Back button (including when bfcache does not restore the page), Then `/brand/` restores the scroll position near that card after the list loads rather than staying near the top. Planted fault: `/brand/` does not save or restore scroll position after the async brand fetch renders. Prior proof: none.
- **`I118-AC2`**: Given brands loaded on `/brand/` and a delayed filter or sort API response, When the visitor checks a filter or changes sort while the request is in flight, Then the previous cards remain visible and dimmed (`aria-busy="true"` and `.brand-list__grid--loading`), the stale card list carries `inert` so keyboard Tab and assistive technology cannot activate old cards, and the filter controls do not shift vertically; if that delayed request then fails, the stale cards unmount, `"Could not load brands."` with Retry appears, `[role="status"]` announces the error, and focus stays on the triggering control (never `document.body`). Planted fault: the loading state unmounts the previous card list and replaces it with `"Loading brands"`, or the dimming rule uses a non-BEM descendant selector. Prior proof: none.
- **`I118-AC3`**: Given a brand with a top review by "Jane Doe", When its card renders on `/brand/`, Then `.card__snippet` wraps the snippet text in quotation marks and includes `"Review by"` before the link to `/review/<slug>/`. Planted fault: `.card__snippet` prints the snippet and reviewer name without quotation marks or `"Review by"`. Prior proof: none.
- **`I118-AC4`**: Given one matching brand in a filtered industry and five total brands across two pages, When the filtered result is ready, Then `[role="status"]` announces `"1 brand"` once (never `"1 of 1 brands"`), and when showing a partial page it announces `"<shown> of <total> brands"`. Planted fault: `[role="status"]` always formats `"1 of 1 brands"` when one brand matches. Prior proof: none.
- **`I118-AC5`**: Given three brands that fit on a single page, When `/brand/` finishes loading, Then `nav.pagination`, Previous, `"Page 1 of 1"`, and Next are not rendered; and when thirteen brands span two pages, pagination renders as before. Planted fault: `ListPagination` renders `"Page 1 of 1"` and disabled buttons when `totalPages === 1`. Prior proof: none.
  WordPress prints an empty `<div class="pagination">` box (24 pixels of margin and no link) where the page links would be when there is only one page (`archive-brand.php`, lines 31 to 33); ours prints none (`I118-AC5`).
- **`I118-AC6`**: Given a review whose 24th word ends with a full stop (e.g., `"Great service."`) followed by a 25th word, When `cut_words` or `GET /api/brands/` returns its snippet, Then the snippet ends with `"Great service…"` (three dots, not `"Great service.…"`); likewise any trailing run of ASCII periods (e.g., `"wait..."` or `"e.g."`) is stripped so the truncated snippet ends in `"wait…"` or `"e.g…"` rather than four or more dots, while texts of 24 words or fewer keep their trailing punctuation unchanged. Planted fault: `cut_words` appends `…` without stripping a trailing full stop. Prior proof: none.
- **`I139-AC3`**: Given one brand with `headquarters` set to `"Hartford, CT"` and a second brand with `headquarters` empty, When `/brand/` renders both cards, Then the first card shows `<p class="meta">Hartford, CT</p>` directly under the stars matching the homepage card, and the second card renders no `.meta` element and no empty line where the city would sit. Planted fault: the card renders an empty `<p class="meta"></p>` paragraph when `headquarters` is empty. Prior proof: none.
- **`I184-AC1`**: Given the API never answering, or starting an answer and never ending it, When `/brand/` is opened and 60 seconds pass, Then the page shows "Could not load brands." and Retry, and `[role="status"]` says it; and when the API is back and Retry is pressed, the list is shown. Planted fault: the request has no time limit. Prior proof: none.
- **`I184-AC2`**: Given an answer that takes 10 seconds, and a filter checked while another request has waited 10 seconds, When the answer comes, Then the list is shown: neither request has failed, and no error appears later. Planted fault: the time limit of the first request ends the second. Prior proof: none.
- **`I184-AC3`**: Given the list on the page, When a filter is checked and its request never answers, Then after the time limit the old cards are gone, the error and Retry are shown, and focus is still on the filter. Planted fault: the old cards stay dimmed forever. Prior proof: none.
- **`I184-AC4`**: Given the focus on Previous, a card's link, Clear filters, or Retry when Back is pressed, or on Next when Forward is pressed, When the list is redrawn, Then focus is on `#brand-list-heading`, never on `document.body`; and once Next is pressed, the new page number is never drawn over the old rows, where a control could still take the focus. Planted fault: nothing moves the focus off a control that goes away. Prior proof: none.
- **`I184-AC5`**: Given the focus on a filter, or on nothing, When Back is pressed, Then focus stays where it was. Planted fault: every Back moves the focus to the heading. Prior proof: none.
- **`I184-AC6`**: Given an answer with three rows, the middle one in the wrong shape (`null`, text, `{}`, a missing key, or a value of another type), When `/brand/` is opened, Then the two good brands and the filters are on the page and the count line says "2 of 3 brands". Planted fault: the rows are drawn as they arrive, so one that cannot be drawn takes the page with it. Prior proof: none.
- **`I184-AC7`**: Given an answer that is not a brand list, such as `{}`, `[]`, or a `count` as text, or one whose every row is in the wrong shape, When `/brand/` is opened, Then the error and Retry are shown, with the filters, and Retry loads the list; and an answer with `count` 0 and no row is still the empty state. Planted fault: an answer with no list is read as a list with nothing in it. Prior proof: none.
- **`I184-AC8`**: Given industries in the page that the component cannot draw, When `/brand/` is opened, Then the page shows "Could not load brands." and Retry, and Retry loads the page again. Planted fault: nothing catches the error, and the page is left empty. Prior proof: none.
- **`I184-AC9`**: Given reviews whose reviewer name is empty, only white space, and "Jane Doe", When their cards are drawn, Then the links to the reviews read "Anonymous", "Anonymous", and "Jane Doe". Planted fault: the name is printed as it arrives, so the link is empty. Prior proof: none.
- **`I184-AC10`**: Given an industry whose stored slug is percent-encoded, When `/brand/?industry=` is opened with its plain word, its stored slug, or both, Then its box is checked, the API is asked for the stored slug once, and the address stays as typed; and a word that is no industry is removed as before. Planted fault: the word is looked up as it is typed, and dropped. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 72 |
| `runtime_seconds_max` | 150 |

- **`A`**: `Where The Numbers Come From` -- 48 criteria (26 from `I29`, 5 from `I117`, 6 from `I118`, `I139-AC3`, and 10 from `I184`), with half again as headroom, rounded up (`ceil(48 * 1.5)`), gives 72 tests. The prior measured baseline (`frontend/tests/acceptance/run-i29-e2e.sh`) ran 34 tests (26 in `test-i29-module-420.mjs`, 8 in `test-i117-focus-and-error.mjs`) in 104 seconds on the Docker stack (71.3 seconds in the five test files plus row planting and container startup), padded to the next 30 as 120 seconds. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `A Screen Reader Itself` -- names, roles, and the live region are checked. Nobody listens to the page with a screen reader.
- **`B`**: `Other Browsers` -- one headless browser is used. Others are not tried.
- **`C`**: `Contrast And The Look` -- the Designer's, and not measured here.
- **`D`**: `Slow Networks` -- a held-back answer, an answer that never comes, and one that never ends are tested. A connection that drops and returns is not.
- **`E`**: `The Component On Its Own` -- `CHALLENGE.md` asks how to run the component locally. By decision `420.17` it runs as part of the stack at `/brand/` and nowhere else, so nothing here shows it running alone, and there is no hot reload.
- **`F`**: `Many Brands` -- thirteen brands make two pages. Hundreds of pages are not tried.
- **`G`**: `The Audit` -- the challenge shipped no component, so the audit ran nothing against one ([Not Required][not-required], item `T`). Almost every Prior proof here is none.

## Alternatives Considered

- **`A`**: `State In The Component, Copied To The URL` -- rejected: two copies drift, and Back and reload then show different things ([D19][d19]).
- **`B`**: `A Data-Fetching Library` -- rejected: one endpoint and one consumer; it would be a dependency for problems this component does not have ([D20][d20]).
- **`C`**: `A Custom Dropdown For The Filter` -- rejected: native checkboxes are reachable, named, and operable with no code of ours ([D23][d23]).
- **`D`**: `Sort And Filter In The Browser` -- rejected: with more than one page the browser holds only some rows, so the answer would be wrong ([finding `AB`][f-ab]).
- **`E`**: `Show An Error For A Bad Address` -- rejected: a visitor who mistypes a link should see brands, not a fault of ours.
- **`F`**: `Test The Component Without A Browser Only` -- kept as Option B: it cannot show the Back button, real focus, or layout.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the page at `/brand/`, sixteen decisions, the added classes, an Option B table, twenty-five criteria run in a browser; spec 000 row `0.9` and module spec 400's `I31-AC8` amended. |
| Dec 13 2026 | v2 | The lead approved a headless browser for the checks, with a simulated page as Option B (D31, decision `420.15`), and running the component as part of the stack with no development server of its own (D32, new decision `420.17`). Module spec 210 is merged, so decision `420.11` links it. Checked against module 410's criteria: two rules are added, `H` (the script stays on `/brand/`) and `J` (the Brands link brings no new class), with one new criterion, `I29-AC26`, so `I30-AC14` to `I30-AC16` and `I30-AC25` still pass once this module is built. The three unresolved questions are closed and the section is removed. Status is Active. Twenty-six criteria. |
| Dec 13 2026 | v3 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 39 tests, and at most 390 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 15 2026 | v4 | The component prints the old theme's class names and structure ([issue #111][i111], D41), under the theme's own banner. Decision `420.14`, rule `J`, the markup, and the table of added classes follow. What the component does is unchanged: the request, the filter, the sort, the paging, the address, and the top review. The sealed test reads the new names. |
| Dec 15 2026 | v5 | Closed [issue #117][i117]: decisions `420.8` and `420.13`, rule `F`, and the markup now require Clear filters and Retry to move focus to `#brand-list-heading` (while initial load never moves focus) and require the single `[role="status"]` live region to announce failed loads once inside `.visually-hidden` (clearing while loading so a second failure re-announces) without duplicating visible error text. Added `I117-AC1` to `I117-AC5` (31 criteria total) and updated the Budget to 47 tests and 480 seconds (estimate). |
| Dec 15 2026 | v6 | The Budget is measured: 34 tests in 104 seconds for the whole module, set to 120 seconds. The tests of `I117` run with the rest, as fixture group `g5` of `run-i29-e2e.sh`. No decision or criterion changed. |
| Dec 15 2026 | v7 | Closed [issue #118][i118] items `A`–`F`: added `back_forward` scroll restoration (`420.5`, `I118-AC1`), stale-list dimming with `inert` during reloads (`420.8`, `I118-AC2`), quoted review attribution (`420.11`, `I118-AC3`), singular `"1 brand"` status count (`420.13`, `I118-AC4`), hiding single-page pagination (`420.12`, `I118-AC5`), and stripping trailing full stop before `…` in `cut_words` (`420.11`, `I118-AC6`). Updated Budget to 56 tests / 150s estimate. |
| Dec 15 2026 | v8 | Updated for [issue #139][i139]: decision `420.11` and the Design card description now show `headquarters` in `<p class="meta">` directly under the stars matching the homepage card (omitted with no empty line when empty); added `I139-AC3` (38 criteria total) and updated Budget to 57 tests / 150s estimate. |
| Dec 15 2026 | v9 | Added a note beside `I118-AC5` recording why WordPress prints an empty pagination box on a one-page Brands archive while ours prints none. No criterion and no budget number changed. |
| Dec 18 2026 | v10 | Closed [issue #184][i184]: a request has a time limit of 15 seconds and then shows the error with Retry (`420.7`); Back and Forward move the focus to the results heading when they take away what held it (`420.12`, rule `F`); an answer, or one row of it, in the wrong shape no longer empties the page (new `420.18`); a review with no reviewer name is linked as Anonymous (`420.11`); and an industry typed as its plain non-Latin word is kept (`420.6`). Added `I184-AC1` to `I184-AC10` (48 criteria total), and `test_count_max` is 72. |

[s000-0]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#0-across-the-whole-build
[s000-5]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#5-component-and-state
[s100-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
[s200-decisions]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
[s210]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md#decisions
[s410-ac]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
[not-required]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
[f-u]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-u
[f-x]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-x
[f-aa]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aa
[f-ab]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ab
[d12]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d12-the-canonical-spec-sets-the-front-end-boundaries-the-designer-decides-the-look
[d13]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d13-two-code-conventions-for-this-repository
[d19]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d19-the-brand-list-keeps-its-state-in-the-url
[d20]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d20-the-brand-list-fetches-through-one-hook
[d21]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d21-typescript-built-to-a-bundle-mounted-on-a-django-page
[d22]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d22-the-component-uses-the-scss-trees-class-names
[d23]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d23-the-accessibility-floor-for-the-brand-list
[d24]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d24-front-end-checks-run-on-nodes-test-runner-and-postcss
[d31]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d31-the-brand-list-is-checked-in-a-headless-browser
[d32]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d32-the-component-runs-as-part-of-the-stack
[d26]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d26-the-brand-list-lives-at-brand
[d41]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it
[i111]: https://github.com/flavioespinoza/ca-wp-to-django/issues/111
[i117]: https://github.com/flavioespinoza/ca-wp-to-django/issues/117
[i118]: https://github.com/flavioespinoza/ca-wp-to-django/issues/118
[i139]: https://github.com/flavioespinoza/ca-wp-to-django/issues/139
[i184]: https://github.com/flavioespinoza/ca-wp-to-django/issues/184
[s400-app]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-app-layer
