# SPEC: Module -- 410 Server-Rendered Pages

**File:** `docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md`

v17 | Fri Dec 18 2026 - 01:54 AM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md`, `SPEC__ca-wp-to-django--module--400-scss-source-tree.md`

---

## Summary

The three pages `CHALLENGE.md` line 46 asks Django to render on the server: the homepage, a brand at `/brand/<slug>/`, and a review at `/review/<slug>/`, at the same addresses WordPress used. The pages show the rating computed from the reviews, print every stored body through an allow-list so a stored script can never run, and use the class names of the SCSS tree. Each rule is checked as an element on a page.

## Goals

- **`A`**: `The Same Addresses` -- every brand and review answers at its WordPress permalink ([finding `AV`][f-av]).
- **`B`**: `The Rating From The Reviews` -- a page shows the same average and count the API returns, from the same code ([spec 000, row `1.1`][s000-1]).
- **`C`**: `Nothing Stored Can Run` -- a body is HTML someone else wrote. It is cleaned every time it is printed, on all three places a body appears ([finding `BE`][f-be]).
- **`D`**: `One Stylesheet` -- the pages are styled only through the classes of [module spec 400][s400-map], with no inline style.

## Non-Goals

- **`A`**: `The Other WordPress Pages` -- the brand and review archives, the industry and author routes, and the About and Contact pages are not carried ([spec 000, Non-Goals, item `D`][s000-nongoals], [finding `AU`][f-au]).
- **`B`**: `The Brand List Component` -- module `420`. This module leaves no empty placeholder for it.
- **`C`**: `Redirects For Renamed Slugs` -- module `220` records them and serves them ([spec 000, row `3.7`][s000-3]).
- **`D`**: `Editing` -- these pages have no form and write nothing.
- **`E`**: `A New Look` -- the pages look as the reference stylesheet draws them. Changing that is the Designer's work.

## Decisions

| Decision | Value |
|----------|-------|
| `410.1` Where the code lives | In the app `backend/catalog/`: the page views, the templates, one template filter module, and one module that cleans HTML. Reason: [spec 000, row `0.3`][s000-0]. |
| `410.2` The addresses | `/`, `/brand/<slug>/`, and `/review/<slug>/`, and no other page. An unknown slug answers `404` on a page that still carries the site header. Reason: [spec 000, row `0.9`][s000-0], [finding `AV`][f-av]. |
| `410.3` One address per page | A slug is lowercase. A request whose slug has a capital letter is answered `301` to the lowercase same-site path with any query string after `?` preserved, and percent-encoded so crafted input can never redirect to another site. Reason: [finding `Q`][f-q], [finding `AV`][f-av]. |
| `410.4` The rating on a page | The average and the count come from the same query code the endpoint uses, rounded the same way. Full stars are the average rounded down, as the old theme drew them. A brand with no reviews shows five empty stars and the words "Not yet rated". Reason: [finding `A`][f-a], [finding `X`][f-x], [module spec 200, decisions][s200-decisions]. |
| `410.5` The homepage | The hero; then Featured Brands, the six best by unrounded average, as the API sorts (decision `200.12`), with unrated brands last and ties broken by id; then Recent Reviews, the six newest. A brand card shows its industry, name, stars, headquarters, and short description. A review card shows its brand, title, stars, the first 24 words of its plain text, and its byline. The 24 words are cut by the snippet function of module spec 210 (its decision `210.5`), so a cut text ends in `…` here exactly as it does in the API. Reason: [spec 000, row `1.2`][s000-1], [finding `AS`][f-as], [D27][d27]. |
| `410.6` The brand page | The industry, name, stars, and review count; headquarters, founding year, and website; the body; then the brand's reviews, newest first, 20 to a page, with `?page=`. The count comes from a count query, never from the length of the list on the page. A page past the end answers `404`. Reason: [spec 000, row `1.13`][s000-1], [finding `AT`][f-at]. |
| `410.7` The review page | A link back to the brand, the title, stars, the byline with the date, and the body. The old line "Posted by" is dropped: it printed the author's display name, which the byline already shows. Reason: [spec 000, row `1.5`][s000-1], [finding `C`][f-c]. |
| `410.8` Bodies are cleaned when printed | A body passes through the `nh3` library with an allow-list: the tags `p`, `br`, `strong`, `em`, `b`, `i`, `ul`, `ol`, `li`, `blockquote`, and `a`; on `a` only `href`, with the schemes `http`, `https`, and `mailto`. Everything else is removed, and a `script` or `style` element is removed with its contents. One template filter does this, and it is the only place in the templates where text is marked safe. Reason: [spec 000, row `1.9`][s000-1], [finding `I`][f-i], [finding `BE`][f-be]. |
| `410.9` Everything else is escaped once | Titles, names, locations, and descriptions are printed through the template engine's own escaping and are never marked safe. Reason: [finding `I`][f-i]. |
| `410.5` The homepage | The hero; then Featured Brands, the six best by average with unrated brands last and ties broken by id; then Recent Reviews, the six newest. A brand card shows its industry, name, stars, headquarters, and short description. A review card shows its brand, title, stars, the first 24 words of its plain text, and its byline. The 24 words are cut by the snippet function of module spec 210 (its decision `210.5`), so a cut text ends in `…` here exactly as it does in the API. Reason: [spec 000, row `1.2`][s000-1], [finding `AS`][f-as], [D27][d27]. |
| `410.6` The brand page | The industry, name, stars, and review count; headquarters, founding year, and website; the body; then the brand's reviews, newest first, 20 to a page, with `?page=`. The count comes from a count query, never from the length of the list on the page. A page past the end answers `404`. The page links are the first page, the last, and two on each side of the current one, with one `…` in each gap, as WordPress's own page links do ([issue #182](https://github.com/flavioespinoza/ca-wp-to-django/issues/182)). Reason: [spec 000, row `1.13`][s000-1], [finding `AT`][f-at]. |
| `410.7` The review page | A link back to the brand, the title, stars, the byline with the date, and the body. The old line "Posted by" is dropped: it printed the author's display name, which the byline already shows. A review whose reviewer name is empty says `Anonymous` in every byline; the stored name stays empty, and the account's name is not shown in its place ([issue #182](https://github.com/flavioespinoza/ca-wp-to-django/issues/182)). Reason: [spec 000, row `1.5`][s000-1], [finding `C`][f-c]. |
| `410.8` Bodies are cleaned when printed | A body passes through the `nh3` library with an allow-list: the tags `p`, `br`, `strong`, `em`, `b`, `i`, `ul`, `ol`, `li`, `blockquote`, and `a`; on `a` only `href`, with the schemes `http`, `https`, and `mailto`. Everything else is removed, and a `script` or `style` element is removed with its contents. One template filter does this, and it is the only place in the templates where text is marked safe. A body with no `p` tag that the block editor did not write comes from the classic editor, which stores blank lines: before it is cleaned, each part between blank lines gets a `p` and a single line break a `br`, and a list, a quote, or another block is left whole, as WordPress does when it prints one. The cleaner runs last, so what is marked safe is its own output. Reason: [spec 000, row `1.9`][s000-1], [finding `I`][f-i], [finding `BE`][f-be]. |
| `410.9` Everything else is escaped once | Titles, names, locations, and descriptions are printed through the template engine's own escaping and are never marked safe. WordPress stores some names and titles entity-encoded (`AT&amp;T`), so a stored name, title, or place is decoded once for display, in the pages and in the API, and then escaped once: an encoded `script` tag prints as text. Only a complete reference that HTML knows and that ends in `;` is decoded. The short description and the plain text are already decoded (decision `220.9`) and are printed as they are. The stored value is never changed. Reason: [finding `I`][f-i], [issue #182](https://github.com/flavioespinoza/ca-wp-to-django/issues/182). |
| `410.10` The website link | Shown only when the stored address starts with `http://` or `https://`. It shows the host name, opens in a new tab, and carries `rel="nofollow noopener noreferrer"`. Reason: [finding `BE`][f-be]. |
| `410.11` The head | One `h1` on every page; the site name in the header is not a heading. Every page `<title>` ends with ` - {{ site_name }}` (`{title} - Brand Reviews Challenge`), except on a brand page when `seo_title` is set, where Yoast's SEO title is complete as-is and is used without appending ` - {{ site_name }}`. On a brand page the title and the meta description come from the stored SEO fields when they are set. Yoast's variables in them are filled when the page is printed: `%%title%%` with the brand's name, `%%sitename%%` with the site's, and `%%sep%%` with `-`, the separator the old site is set to. Any other variable is dropped, and separators left side by side become one, as Yoast does. A title that is empty after that falls back to the brand's name and the site's. Reason: [finding `AU`][f-au], [finding `AW`][f-aw], [issue #118][i118], [issue #182](https://github.com/flavioespinoza/ca-wp-to-django/issues/182). |
| `410.12` Class names | The markup is the old theme's: its class names and its structure, from the Class Map of module spec 400, with a class of the app layer wherever an old template had an inline style. No element has a `style` attribute. In the WordPress page comparison (`frontend/tests/acceptance/test-i111-pages-match.mjs`), the earlier "No headquarters on a card" difference on `/brand/` is gone now that brand cards show `headquarters` in `.meta` just like the homepage cards. Reason: [D41][d41], [D22][d22], [issue #139][i139]. |
| `410.13` Serving the stylesheet | The `web` image compiles the SCSS in a build stage and collects it while the image is built. WhiteNoise serves it from the app, under a file name that carries a hash of its contents. Reason: [finding `BB`][f-bb], [finding `AR`][f-ar]. |
| `410.14` The navigation | One link, Home. The old Brands, Reviews, and About links pointed at pages that are not carried, and the "All brands" and "All reviews" links go with them. Module `420` adds a Brands link when it adds the page at `/brand/`, and the "All brands" link is back with it ([issue #111][i111]). Reviews, About, and "All reviews" stay out. Reason: [finding `AU`][f-au], [D26][d26]. |
| `410.15` Dates | Shown in UTC as `May 19, 2026`, inside a `time` element that also carries the full timestamp. Reason: [finding `F`][f-f]. |
| `410.16` New packages | `nh3` and `whitenoise==6.12.0` are added to `backend/requirements.txt`, with what they bring in. Reason: [spec 000, row `0.2`][s000-0]. |
| `410.17` The site name | One setting, read from `SITE_NAME`, with the default `Brand Reviews Challenge`, the old site's title. Reason: [finding `AU`][f-au]. |
| `410.18` The environment watermark | One context processor (`catalog.context_processors.environment`) passes `environment` to templates. When `environment` is `development` or `preview`, the page renders `.env-watermark` with one `.env-watermark__label` inside it. On the green banner (`.hero`) the label also has `.env-watermark__label--on-hero`. **One size, one place:** the label is very big and centered, left to right and top to bottom, in the top band of the page, behind the text of the band. The band is `.hero` on `/` and `/brand/`, `.brand-hero` on `/brand/<slug>/` and on the `404` page, and `.review-hero` on `/review/<slug>/`. The `404` page uses a full-width white top band (`.brand-hero`) rather than WordPress's narrow `.page-body` card -- an intentional difference from WordPress listed in `frontend/tests/acceptance/test-i111-pages-match.mjs`. Its font size is the smaller of `12.5vw` and `190px` (`min(12.5vw, 190px)` -- leaving room for a wider fallback font while keeping the `190px` cap), on one line, at every width, and every letter of the watermark fits inside its band at every width; there is no small version for narrow screens. On `.hero` the label is white at 10 percent opacity (`0.10`); on the other bands it is the normal text color at 10 percent (`0.10`). The heading and the text of the band are drawn above the label. Nothing else on the page moves: the band keeps the height it has in `production`, and there is no sideways scrolling at 320px. The label is real text with no `role`, has `pointer-events: none`, is skipped by the keyboard, and is hidden in print. In `production` (or when context is absent on a bare crash template), nothing is rendered. Comparison tests against WordPress run with `ENVIRONMENT=production`. Reason: [issue #116][i116], [issue #146][i146]. |
| `410.19` A non-Latin slug | WordPress stores a permalink's non-Latin letters percent-encoded, each byte as `%` and two lower case hex digits, and Django decodes an address before a view reads it. So a page writes the decoded slug back in WordPress's form and looks that up; the plain text is tried too, for a row made in Django. The stored slug is never changed. The hex digits may come in either case, and the `301` of decision `410.3` goes to the address as WordPress writes it. `backend/catalog/slugs.py` holds this once, for the pages, the write, and the industry filter. Reason: [finding `AV`][f-av], [issue #177][i177]. |
| `410.20` A NUL in an address | `404`, as any slug no row has. PostgreSQL refuses a query that holds a NUL, so it is not asked. Reason: [issue #177][i177]. |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### Every Page

- **`A`**: `The Frame` -- `html` with `lang="en"`, a viewport meta tag, one stylesheet link, then `header.site-header`, `main`, and `footer.site-footer`.
- **`B`**: `The Header` -- the site name as a link to `/` in `.site-title`, which MUST NOT be a heading, and `nav.site-nav` with the label Primary.
- **`C`**: `Stars` -- `.stars` with an `aria-label` of the form `Rating: 3.9 out of 5`, one `.star-full` for each whole point of the average, `.star-empty` for the rest up to five, and, where the page shows the number, `.rating-value` with one decimal. It sits in a `div` of its own, as the theme has it. For a brand with no reviews the label and the text are `Not yet rated` and all five stars are empty.
- **`D`**: `A Byline` -- the reviewer name, or `Anonymous` when none is stored, then a comma and the location only when a location is stored.

### The Homepage

- **`A`**: `Hero` -- `.hero` with the `h1` "Honest reviews of consumer brands" and one sentence, the old home page's.
- **`B`**: `Featured Brands` -- a `.section` whose `.section-header` holds the title "Featured Brands" and the link "All brands", and a `.grid` of at most six `article.card` elements. Each has a `.badge` with the industry name, in a wrapper so that it is no wider than its word; an `h3` linking to the brand page; `.stars` with the value; a `.meta` with the headquarters; and an `.excerpt` with the short description.
- **`C`**: `Recent Reviews` -- a `.section.section--surface`, the white band, titled "Recent Reviews", with a `.grid` of at most six `article.card` elements. Each has a `.meta` linking to the brand page, an `h3` linking to the review page, `.stars` without the value, an `.excerpt` with the first 24 words of the plain text, and a `.meta` byline.

### The Brand Page

- **`A`**: `Top` -- `.brand-hero` with the `.badge`, the name as the `h1`, `.stars` with the value, the count as `(12 reviews)` or `(1 review)`, and `.brand-meta` with headquarters, founding year, and website, each shown only when stored.
- **`B`**: `Body` -- `.brand-body .content` with the cleaned body.
- **`C`**: `Reviews` -- `.reviews-section` titled "Customer Reviews". Each review is an `article.review-item` with its title linking to the review page, `.stars` without the value, a `.review-byline` with the byline and the date, and `.review-body` with the cleaned body. With no reviews it shows the sentence "No reviews yet." With more than 20 it shows a `.pagination`.

### The Review Page

- **`A`**: `Top` -- `.review-hero` with a `.brand-link` back to the brand page, the title as the `h1`, `.stars` with the value, and the byline with the date.
- **`B`**: `Body` -- `.brand-body .content` with the cleaned body.

### Option B

Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is written in the evidence file with what failed.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| Cleaning a body (decision `410.8`) | `nh3` with the allow-list | print `body_text`, the plain text, with no HTML at all | `nh3` cannot be confirmed or has no ready-built wheel for the pinned image |
| Serving the stylesheet (decision `410.13`) | WhiteNoise, with a hash in the file name | WhiteNoise with the plain file name | collecting the files fails on the hashed names |
| Compiling the stylesheet for the `web` image (decision `410.13`) | a build stage inside the `web` image | the image copies `frontend/dist/main.css`, compiled first with module 400's command | the build stage cannot reach `frontend/` from the repository-root context |
| A slug with a capital letter (decision `410.3`) | a `301` to the lowercase address | answer `200` on the lowercase match, as WordPress did | the redirect collides with the redirects module `220` records |

With Option B for cleaning, `I30-AC14` to `I30-AC16` still hold: no `script` element can appear where no HTML is printed, and the text they look for is printed in a plain paragraph. `I30-AC17` holds in part: no hostile attribute or address can appear, and the link it expects to be kept is lost with every other link. The evidence file says so if Option B is taken.

### What Waits On Module 220

Nothing here is blocked by the import. The tests plant their own rows, as module 200's do. Three things on a page come from what module `220` writes, and its spec has to keep them true:

- **`A`**: `Plain Text` -- `body_text` is the body with the tags removed; the review card's 24 words are cut from it.
- **`B`**: `Short Description` -- filled once at first import; the brand card prints it as stored.
- **`C`**: `Old Addresses` -- a renamed slug is redirected by module `220`, not here.

### Files

```txt
backend/
  requirements.txt                 nh3 and whitenoise added, with what they bring in
  Dockerfile                       a build stage compiles frontend/scss; collectstatic runs at build
  Dockerfile.dockerignore          frontend/ and the new catalog files let into the build context
  config/settings.py               staticfiles, WhiteNoise, templates, SITE_NAME
  config/urls.py                   three routes added
  catalog/
    page_views.py
    clean_html.py                  the allow-list, in one place
    display_text.py                entities decoded and Yoast variables filled, for display only
    paragraphs.py                  paragraphs for a classic-editor body, before it is cleaned
    templatetags/catalog_pages.py  the one filter that marks a cleaned body safe; the stars
    templates/catalog/base.html  home.html  brand.html  review.html  not_found.html
  tests/acceptance/test_i30_module_410.py
README.md                          one section added: the pages
docs/evidence/                     the evidence file for this module's build
```

### Rules For The Build

The eight rules of [module spec 100][s100-rules] and the five added by [module spec 200][s200-rules] hold here. These are added.

- **`A`**: `Pages Are Read As Markup` -- a test fetches a page over HTTP and reads its HTML with the standard library's parser. It MUST NOT import a template or a view.
- **`B`**: `One Place Marks Text Safe` -- outside the one filter of decision `410.8`, no template and no view MAY mark text safe. The build shows this with a search of the source, pasted into the evidence file.
- **`C`**: `Versions Confirmed` -- `whitenoise` 6.12.0 was read at that version. The `nh3` version MUST be confirmed before it is pinned; a version that cannot be confirmed is a stop.
- **`D`**: `Earlier Modules Stay Green` -- the sealed tests of modules 100 and 200 MUST still pass, unchanged.

## Acceptance Criteria

Each Given starts from an empty catalog and plants its rows as module spec 200 describes. "Rated N" means the brand's reviews average N.

- **`I30-AC1`**: Given one brand with one review, When `/` is read, Then the status is `200` and the page has exactly one `h1`, with the text "Honest reviews of consumer brands". Planted fault: the site name in the header is also an `h1`. Prior proof: finding `AU` (run 1 N27 to N32; run 7 S21).
- **`I30-AC2`**: Given a brand whose stored `wp_average_rating` is 4.9 and which is rated 3.0, and a brand whose stored value is 3.1 and which is rated 4.0, When `/` is read, Then the brand rated 4.0 is the first card of Featured Brands. Planted fault: the cards are sorted by the stored `wp_average_rating`. Prior proof: finding `AS` (run 5 F21, F22; run 7 S22, S23).
- **`I30-AC3`**: Given brands rated 4.0 and 3.0 and one brand with no reviews, When `/` is read, Then Featured Brands holds three cards and the unrated brand is the last. Planted fault: only brands that have reviews are selected. Prior proof: finding `AS` (run 5 F21, F22; run 7 S22, S23).
- **`I30-AC4`**: Given seven brands, When `/` is read, Then Featured Brands holds six cards. Planted fault: the limit of six is left out. Prior proof: finding `AS` (run 5 F21, F22; run 7 S22, S23).
- **`I30-AC5`**: Given seven reviews with seven different dates, loaded from the newest to the oldest, When `/` is read, Then Recent Reviews holds the six newest, newest first, and each card links to its review page and to its brand page. Planted fault: the reviews are sorted by id. Prior proof: Not Required item `J` (run 4 F42; run 7 S04).
- **`I30-AC6`**: Given a review whose plain text is 30 words and whose HTML wraps them in `p` and `strong` tags, When `/` is read, Then its card excerpt holds the first 24 words and no `<` character. Planted fault: the excerpt is cut from `body_html`. Prior proof: finding `AC` (run 4 F57; run 5 F08; run 6 F30 in part; run 7 S28).
- **`I30-AC7`**: Given a brand named "Acme Insurance Co." with the slug `acme-insurance`, When `/brand/acme-insurance/` is read, Then the status is `200` and the `h1` is "Acme Insurance Co.". Planted fault: the route is `/brands/<slug>/`. Prior proof: finding `AV` (run 4 F22; run 5 F14, F44; run 6 F12, F31; run 7 S29).
- **`I30-AC8`**: Given a brand whose stored `wp_average_rating` is 4.2 and whose twelve reviews add up to 47, When its page is read, Then the stars value is `3.9`, the stars label is `Rating: 3.9 out of 5`, and the count reads `(12 reviews)`. Planted fault: the page shows the stored `wp_average_rating`. Prior proof: finding `A` (run 1 N01; run 4 F11; run 5 F19; run 6 F02; run 7 S01, S02).
- **`I30-AC9`**: Given a brand whose four reviews are rated 5, 5, 5, and 4, When its page is read, Then the stars value is `4.8` and there are four full stars and one empty star. Planted fault: the full stars are counted from the rounded value, which gives five. Prior proof: Not Required item `J` (run 4 F42; run 7 S04).
- **`I30-AC10`**: Given a brand with no reviews, When its page is read, Then the status is `200`, the stars show five empty stars and the text "Not yet rated", the count reads `(0 reviews)`, and the reviews section holds "No reviews yet." Planted fault: a missing average is shown as `0.0`. Prior proof: finding `X` (run 4 F53; run 5 F41; run 6 F29; run 7 D24; run 9 B03).
- **`I30-AC11`**: Given a brand with 25 reviews, When its page is read, Then the count reads `(25 reviews)`, the page holds 20 review items, and a pagination block is shown. Planted fault: the count is the length of the list on the page. Prior proof: finding `AT` (run 1 N25; run 4 F19; run 5 F20; run 7 S24, S31).
- **`I30-AC12`**: Given the same brand, When its page is read with `?page=3`, Then the status is `404`. Planted fault: a page past the end answers `200` with no reviews. Prior proof: finding `AT` (run 1 N25; run 4 F19; run 5 F20; run 7 S24, S31).
- **`I30-AC13`**: Given a brand with three reviews dated on three different days, loaded from the oldest to the newest, When its page is read, Then the review items appear newest first. Planted fault: the reviews are listed by id. Prior proof: none.
- **`I30-AC14`**: Given a brand whose body is `<p>Good</p><script>alert(1)</script>`, When its page is read, Then the brand body holds a `p` with "Good" and the page holds no `script` element and no text `alert(1)`. Planted fault: the brand body is printed with the template's `safe` filter. Prior proof: finding `BE` (run 1 N15; run 4 F41; run 7 S19, S20).
- **`I30-AC15`**: Given a review with that same body, When its brand's page is read, Then the review item's body holds the `p` and the page holds no `script` element. Planted fault: the review body in the brand page's list is printed with `safe`. Prior proof: finding `BE` (run 1 N15; run 4 F41; run 7 S19, S20).
- **`I30-AC16`**: Given the same review, When its own page is read, Then the body holds the `p` and the page holds no `script` element. Planted fault: the review page prints the body with `safe`, as the old site's review page did. Prior proof: finding `BE` (run 1 N15; run 4 F41; run 7 S19, S20).
- **`I30-AC17`**: Given a review whose body is `<p onclick="x()">Hi <a href="javascript:x()">one</a> <a href="https://example.com/">two</a></p>`, When its page is read, Then no element has an `onclick` attribute, no `href` starts with `javascript:`, and the link to `https://example.com/` is kept. Planted fault: the cleaner allows every attribute. Prior proof: finding `I` (run 1 N14; run 4 F39 to F41; run 5 F07; run 6 F08, F11; run 7 S12).
- **`I30-AC18`**: Given a review whose title is `Tom & "Jerry" <b>`, When its page is read as raw text, Then the `h1` holds `Tom &amp; &quot;Jerry&quot; &lt;b&gt;` and the page holds no `&amp;amp;` and no `b` element. Planted fault: the title is marked safe. Prior proof: finding `I` (run 1 N14; run 4 F39 to F41; run 5 F07; run 6 F08, F11; run 7 S12).
- **`I30-AC19`**: Given one brand whose website is `javascript:alert(1)` and one whose website is `https://acme.example.com/about`, When each page is read, Then the first shows no website link and the second shows a link whose text is `acme.example.com` and whose `rel` holds `noopener`. Planted fault: the link is printed for any stored address. Prior proof: none.
- **`I30-AC20`**: Given a review whose slug is 51 characters long, When `/review/<that slug>/` is read, Then the status is `200`, the `h1` is the review's title, and the brand link points to its brand's page. Planted fault: the route is `/reviews/<slug>/`. Prior proof: finding `D` (run 1 N03; run 4 F20; run 5 F17; run 6 F10; run 7 D05).
- **`I30-AC21`**: Given a brand with the slug `acme-insurance`, When `/brand/Acme-Insurance/` is read without following redirects, Then the status is `301` and `Location` ends in `/brand/acme-insurance/`. Planted fault: the slug is matched exactly, so the answer is `404`. Prior proof: finding `Q` (run 4 F22, F23; run 6 F10, F42).
- **`I30-AC22`**: Given an empty catalog, When `/brand/no-such-brand/` is read, Then the status is `404`, the page holds the site header, and the page does not hold the text `DEBUG = True`. Planted fault: a missing brand is not handled and the answer is `500`. Prior proof: none.
- **`I30-AC23`**: Given a brand named "Acme Insurance Co." whose `seo_title` is "Acme Insurance Reviews" and whose `seo_description` is "Read 12 reviews.", When its page is read, Then the `title` element holds "Acme Insurance Reviews" and the meta description holds "Read 12 reviews.". Planted fault: the title is always the brand's name. Prior proof: finding `AW` (run 1 N22; run 4 F18; run 5 F27).
- **`I30-AC24`**: Given the homepage, When the address in its stylesheet link is fetched, Then the status is `200`, the content type is `text/css`, and the body holds `.site-header`. Planted fault: WhiteNoise is left out, so the app serves no static file. Prior proof: finding `BB` (run 5 F46 to F49; run 6 F25, F31; run 7 D01, D02).
- **`I30-AC25`**: Given the homepage, one brand page, and one review page, When every `class` and `style` attribute is collected, Then every class is one of module spec 400's Class Map or its app layer, and no `style` attribute exists. Planted fault: the brand grid uses the replaced class `card-grid`. Prior proof: finding `AZ` (run 2 E7 in part; run 3 C6, C7, N1, N2, N3).
- **`I30-AC26`**: Given a review with the reviewer name "Sarah K." and no location, When its page is read, Then the byline holds "Sarah K." and no comma follows the name. Planted fault: the comma and the location are always printed. Prior proof: none.
- **`I116-AC3`**: Given `ENVIRONMENT=development` and then `ENVIRONMENT=preview`, When `/`, `/brand/`, `/brand/<slug>/`, `/review/<slug>/`, and a `404` page are read, Then each renders `DEVELOPMENT` or `PREVIEW` as real text without `role="status"` or `role="banner"`; and given `ENVIRONMENT=production`, Then no watermark element or text appears in the HTML. Planted fault: the watermark is hidden with CSS in `production` instead of omitted from HTML. Prior proof: none.
- **`I116-AC4`**: Given `ENVIRONMENT=development` at 320px and 1280px wide, When a link beneath the watermark area is clicked, Tab is pressed, and horizontal scroll width is measured, Then the click reaches the link, keyboard focus skips the watermark, and `scrollWidth <= clientWidth` at 320px. Planted fault: the watermark lacks `pointer-events: none` and intercepts clicks. Prior proof: none.
- **`I116-AC5`**: Given `ENVIRONMENT=development`, When `/`, `/brand/`, `/brand/<slug>/`, `/review/<slug>/`, and a `404` page are drawn at 320, 390, 768, and 1280 pixels wide, Then the center of the label is within 2 pixels of the center of its band, both left to right and top to bottom; its font size is the smaller of `12.5vw` and `190px` (leaving room for a wider fallback font); its effective opacity is 0.10 (10 percent), white on `.hero` and the text color of the band elsewhere; the band is as tall as it is with the label removed; the heading is the element at its own center point, not the label; and `scrollWidth <= clientWidth` at every width. Planted fault: the label is centered left to right but sits at the top of the band, or is drawn above the heading. Prior proof: none.
- **`I118-AC7`**: Given `/`, `/brand/`, `/brand/<slug>/` (with and without `seo_title`), `/review/<slug>/`, and a `404` page, When each page's `<title>` element is read, Then each ends with ` - Brand Reviews Challenge` except a brand page with `seo_title`, which uses `seo_title` verbatim without ` - Brand Reviews Challenge`. Planted fault: `brand.html` appends ` - {{ site_name }}` even when `brand.seo_title` is set, or other templates omit ` - {{ site_name }}`. Prior proof: none.
- **`I131-AC7`**: Given a brand with the slug `acme-insurance` and a review with the slug `great-service`, When `/brand/Acme-Insurance/?page=2&sort=newest` or `/review/Great-Service/?ref=home` is read without following redirects, Then the status is `301`, `Location` is the lowercase same-site path with the original query string intact, and a crafted uppercase slug never produces a `Location` with a host or scheme. Planted fault: `brand_detail` and `review_detail` redirect to `f"/brand/{lowered}/"` and `f"/review/{lowered}/"` without preserving the query string or percent-encoding the slug segment. Prior proof: none.
- **`I146-AC1`**: Given `ENVIRONMENT=development` and then `ENVIRONMENT=preview`, When `/`, `/brand/`, `/brand/<slug>/`, `/review/<slug>/`, and a `404` page are drawn at 1728, 1280, 768, 390, and 320 pixels wide, Then the watermark label is not wider than its band and every letter fits inside the band horizontally, including under an intentionally wide font (`0.70em` per uppercase glyph) that does not depend on the host computer's installed fonts (item `E`, Every Letter). Planted fault: the card comes back on the `404` page, or the word is one and a half times as big. Prior proof: none.
- **`I146-AC2`**: Given `ENVIRONMENT=production`, `ENVIRONMENT=development`, and `ENVIRONMENT=preview`, When `/`, `/brand/`, `/brand/<slug>/`, `/review/<slug>/`, and a `404` page are drawn at 1728, 1280, 768, 390, and 320 pixels wide, Then the top band holding the `h1` starts at the window's left edge and ends at its right edge (item `O`, The Band). Planted fault: the card comes back on the `404` page. Prior proof: none.
- **`I146-AC3`**: Given `ENVIRONMENT=development` and then `ENVIRONMENT=preview`, When `/`, `/brand/`, `/brand/<slug>/`, `/review/<slug>/`, and a `404` page are drawn at 1728, 1280, 768, 390, and 320 pixels wide, Then the watermark label's effective opacity is `0.10` (10 percent) on all five page kinds; and given `ENVIRONMENT=production`, no `.env-watermark` element or `DEVELOPMENT`/`PREVIEW` word appears in the HTML (item `P`, The Number). Planted fault: the opacity is `0.22` again. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 52 |
| `runtime_seconds_max` | 270 |

- **`A`**: `Where The Numbers Come From` -- 34 criteria (26 from `I30`, `I118-AC7`, `I116-AC3` to `I116-AC5`, `I131-AC7`, and `I146-AC1` to `I146-AC3`), with half again as headroom rounded up plus 1 for the dedicated wide-font check under `I146-AC1`, gives 52 tests. The run time is an estimate, not a measurement: 5 seconds a test, for tests that plant rows with two commands in the `web` container and read a page over HTTP, is 260 seconds, rounded up to the next 30. Only module 100 has been timed, at about 1.8 seconds a test. This module was built on Dec 14 (pull request [#97](https://github.com/flavioespinoza/ca-wp-to-django/pull/97)) and no measured time of it is recorded, so both numbers are still estimates. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `How The Pages Look` -- the criteria read markup. Nothing here renders a page and looks at it.
- **`B`**: `Queries Per Page` -- that the homepage does not run one query per card cannot be seen from outside. The build shows the SQL for one request of each page in the evidence file.
- **`C`**: `The Allow-List Against Every Attack` -- two hostile bodies are tested. The protection rests on `nh3` and its allow-list, not on these two cases.
- **`D`**: `Real Data` -- every criterion runs on planted rows. That the imported WordPress rows draw correctly is shown when module `220` has run, by reading the 65 permalinks the audit lists ([finding `AV`][f-av]).
- **`E`**: `Caching` -- the stylesheet's hashed file name is served; its cache headers are not held by a criterion.
- **`F`**: `Accessibility Beyond Structure` -- one `h1`, landmarks, and a star label are checked. Contrast and keyboard order are not.

## Alternatives Considered

- **`A`**: `Clean Bodies Once, At Import` -- rejected: a stored clean copy is only as good as the allow-list on the day it ran, and a row written by any other path would skip it. Cleaning at print time covers every row.
- **`B`**: `Answer A Capital-Letter Slug With 200` -- what WordPress did. Rejected: two addresses for one page; a redirect keeps old links working and leaves one address.
- **`C`**: `Show Every Review On The Brand Page` -- rejected: the old site capped the list at 100 and showed the cap as the count ([finding `AT`][f-at]). Twenty to a page with a true count has no cap to get wrong.
- **`D`**: `Keep "Posted by"` -- rejected under decision `410.7`.
- **`E`**: `Let The App Server Serve Files Itself, Or Add A Web Server` -- the first does not work ([finding `BB`][f-bb]); the second is one more container for one stylesheet.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: three pages, seventeen decisions, twenty-six criteria with planted faults and prior proofs. |
| Dec 13 2026 | v2 | Both unresolved questions are closed: the brand list component lives at `/brand/`, added by module `420` (D26, decision `410.14`), and module spec 400 is on main. The review cards use module 210's snippet function (D27, decision `410.5`). An Option B section names four fallbacks (D25). Status is Active. No criterion changed. |
| Dec 13 2026 | v3 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 39 tests, and at most 210 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 15 2026 | v4 | The markup is the old theme's own ([issue #111][i111], D41): decision `410.12`, the page descriptions, and `I30-AC25` name its classes. The "All brands" link, the home page's sentence, the white band, and the badge's wrapper are back. No other criterion changed; the sealed test reads the new names. |
| Dec 15 2026 | v5 | Closed [issue #118][i118] item `G`: updated `410.11` and added `I118-AC7` requiring `{title} - Brand Reviews Challenge` on all page titles; updated Budget to 41 tests. |
| Dec 15 2026 | v6 | Added `410.18`, `I116-AC3`, and `I116-AC4` for [issue #116][i116]: non-production environment watermark via context processor and `base.html`; updated `test_count_max` to 44. |
| Dec 15 2026 | v7 | The lead moved the watermark in [issue #116][i116]: big and at the right where there is room, small and above the heading where there is none, 70 percent white when it is small on the banner. `410.18` changed, and `I116-AC5` added; `test_count_max` is 45. |
| Dec 15 2026 | v8 | `I116-AC5` also reads a page without the green banner. Both pages in version 7 have one. |
| Dec 16 2026 | v9 | Merged the branches of [issue #116][i116] and [issue #139][i139]. This row was version 6 on the branch of #139: recorded under [issue #139][i139] in decision `410.12` that the "No headquarters on a card" WordPress comparison difference on `/brand/` is gone now that brand cards show `headquarters` in `.meta`. No criterion and no budget number changed. |
| Dec 15 2026 | v10 | Added `I131-AC6` for issue #131: uppercase slug `301` redirects on `/brand/<slug>/` and `/review/<slug>/` preserve any query string and always target a percent-encoded same-site path. Updated decision `410.3` and raised the test budget estimate to 47 tests and 240 seconds (version 4 and 41 tests on its own branch). |
| Dec 16 2026 | v11 | The lead changed the watermark of [issue #116][i116] after seeing both sites side by side: one very big mark, centered in the top band, behind the text, 22 percent opacity, at every width. `410.18` and `I116-AC5` rewritten; the small version for narrow screens and the right-edge placement are gone. `I116-AC3` and `I116-AC4` are unchanged. No budget number changed. |
| Dec 16 2026 | v12 | Closed [issue #146][i146]: the `404` page uses a full-width white top band (`.brand-hero`) instead of WordPress's narrow `.page-body` card so every letter of the watermark fits inside its band at every width, and watermark opacity is lowered from 22 percent to 12 percent (`0.12`) across all five page kinds. Updated `410.18` and `I116-AC5`, added `I146-AC1` to `I146-AC3`, and raised the test budget estimate to 51 tests and 270 seconds. |
| Dec 16 2026 | v13 | Lowered watermark opacity from 12 percent (`0.12`) to 10 percent (`0.10`) on both white and green bands ([issue #146][i146]). Updated `410.18`, `I116-AC5`, and `I146-AC3`. Nothing else changed. |
| Dec 16 2026 | v14 | Lowered watermark font-size scaling from `min(13.2vw, 190px)` to `min(12.5vw, 190px)` to leave room for wider fallback fonts, and added a font-independent wide-font fit check to `I146-AC1` ([issue #146][i146]). Updated `410.18`, `I116-AC5`, `I146-AC1`, and raised `test_count_max` to 52. |
| Dec 17 2026 | v15 | Merged `docs-proof-rows`. This row was version 11 on `docs-proof-rows`: renamed the uppercase slug redirect criterion from `I131-AC6` to `I131-AC7` to resolve the duplicate identifier with module spec 310's key-file validation criterion. No requirement or budget changed. |
| Dec 17 2026 | v16 | [Issue #177][i177]: added decisions `410.19` (a non-Latin permalink answers) and `410.20` (a NUL in an address is `404`), and decision `410.5` now says the homepage sorts on the unrounded average, as the API does. The tests are in `backend/tests/acceptance/test_i177_page_and_write_routes.py`. No criterion, no sealed test, and no budget number changed. |
| Dec 18 2026 | v16 | Closed five holes of [issue #182](https://github.com/flavioespinoza/ca-wp-to-django/issues/182): a brand page links a few pages of reviews, not every one (`410.6`), a byline with no name says `Anonymous` (`410.7`), a classic-editor body gets its paragraphs (`410.8`), a name or title stored entity-encoded is decoded once and escaped once (`410.9`), and Yoast's variables are filled (`410.11`). Nothing stored changes. No criterion and no budget number changed. |

[i177]: https://github.com/flavioespinoza/ca-wp-to-django/issues/177
[s000-0]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#0-across-the-whole-build
[s000-1]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling
[s000-3]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#3-migration-approach
[s000-nongoals]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#non-goals
[s100-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#rules-for-the-build
[s200-decisions]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
[s200-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#rules-for-the-build
[s400-map]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-class-map
[f-a]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-a
[f-c]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-c
[f-f]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-f
[f-i]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-i
[f-q]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-q
[f-x]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-x
[f-ar]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ar
[f-as]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-as
[f-at]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-at
[f-au]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-au
[f-av]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-av
[f-aw]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aw
[f-bb]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bb
[f-be]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-be
[d26]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d26-the-brand-list-lives-at-brand
[d27]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d27-one-function-cuts-text-to-words
[d22]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d22-the-component-uses-the-scss-trees-class-names
[d41]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d41-the-scss-keeps-the-themes-own-class-names-and-django-compiles-it
[i111]: https://github.com/flavioespinoza/ca-wp-to-django/issues/111
[i118]: https://github.com/flavioespinoza/ca-wp-to-django/issues/118
[i116]: https://github.com/flavioespinoza/ca-wp-to-django/issues/116
[i139]: https://github.com/flavioespinoza/ca-wp-to-django/issues/139
[i146]: https://github.com/flavioespinoza/ca-wp-to-django/issues/146
