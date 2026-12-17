# **css-architect - Review Of A Rebuilt Stylesheet**

0 blocking, 5 should fix, 6 small findings.

  

**Environment & Execution Disclosure:** Not run: no Sass compiler, Docker daemon, Django runtime, or headless browser is available in this review environment. No CSS was compiled or rendered in a browser; all findings are from static inspection of the 11 provided Drive documents. Any claim about runtime rendering or screen-reader behavior is suspected, not rendered.

# **Receipt Check**

All 11 referenced documents were received in full (each bundle ends with its ===== END OF marker):

  

1.  **01-original-theme-css** — First line: ===== FILE: reference/theme.css ===== (line 1: /\*); Last line: ===== END OF 01-original-theme-css: 1 files ===== (line 329: }).
2.  **02-original-wordpress-templates** — First line: ===== FILE: wp-content/themes/consumer-reviews/404.php ===== (line 1: \<?php get\_header(); ?\>); Last line: ===== END OF 02-original-wordpress-templates: 11 files ===== (line 32 of single-review.php: \<?php get\_footer(); ?\>).
3.  **03-new-scss-theme-layer** — First line: ===== FILE: frontend/scss/README.md ===== (line 1: \# The SCSS Source Tree); Last line: ===== END OF 03-new-scss-theme-layer: 28 files ===== (line 10 of theme.scss: @use "pages";).
4.  **04-new-scss-app-layer** — First line: ===== FILE: frontend/scss/app/\_brand-hero.scss ===== (line 1: // The review count beside the stars. It was an inline style in single-brand.php.); Last line: ===== END OF 04-new-scss-app-layer: 16 files ===== (line 17 of \_visually-hidden.scss: }).
5.  **05-django-templates** — First line: ===== FILE: backend/catalog/templates/catalog/\_stars.html ===== (line 1: {% comment %}Five stars for a rating, and its number when show\_value is set. \\stars\` comes from the star\_slots filter.{% endcomment %}); Last line: ===== END OF 05-django-templates: 7 files =====(line 24 ofreview.html: {% endblock %}\`).
6.  **06-react-brand-list** — First line: ===== FILE: frontend/src/components/brand-card.tsx ===== (line 1: /\*\* Brand card component rendering one brand row from \\/api/brands/\` (decision 420.11).); Last line: ===== END OF 06-react-brand-list: 11 files =====(line 86 oflist-params.ts: }\`).
7.  **07-compile-command-and-docker** — First line: ===== FILE: backend/Dockerfile ===== (line 1: \# The brand list's script (module 420, decision 420.3): TypeScript, so Vite builds it, on Node.); Last line: ===== END OF 07-compile-command-and-docker: 4 files ===== (line 16 of vite.config.ts: });).
8.  **08-evidence-and-differences** — First line: ===== FILE: docs/evidence/EVIDENCE\_\_ca-wp-to-django--issue-111--2026-12-15.md ===== (line 1: \# Evidence: Issue 111, The SCSS On The Theme's Own Class Names); Last line: ===== END OF 08-evidence-and-differences: 1 files ===== (line 79: - \*\*\\D\`\*\*: \`The Eye\` -- a person still has to look at every page.\`).
9.  **09-spec-400** — First line: ===== FILE: docs/specs/SPEC\_\_ca-wp-to-django--module--400-scss-source-tree.md ===== (line 1: \# SPEC: Module -- 400 SCSS Source Tree); Last line: ===== END OF 09-spec-400: 1 files ===== (line 258: \[i111\]: https://github.com/flavioespinoza/ca-wp-to-django/issues/111).
10. **10-readme** — First line: ===== FILE: README.md ===== (line 1: \# Brand Reviews WordPress (Interview Challenge Source)); Last line: ===== END OF 10-readme: 1 files ===== (line 595: - The method: \[how it improved during the build\](docs/DOC\_\_ca-wp-to-django--how-the-method-improved.md).).
11. **CHALLENGE.md** — First line: \# WordPress → Django Migration Challenge; Last line: Good luck. If you hit infrastructure problems, reach out — we want you spending your time on the interesting parts.

# **Findings (Most Serious First)**

## **1. \[should fix\] Error and empty states in** **\<BrandList /\>** **are not announced via a live region**

In frontend/src/components/status-message.tsx line 17 (\<div className={status-message status-message--${variant}}\>), the status panel has no role="alert" or role="status" attribute. Meanwhile, frontend/src/components/brand-list.tsx lines 55–60 set statusText to "" when status === "error" or status === "loading", so the live region on line 77 (\<p className="brand-list\_\_status" role="status" aria-live="polite"\>) goes empty on a fetch failure and the "Could not load brands." message is not announced to a screen reader (suspected, not rendered).

## **2. \[should fix\] Star rating** **aria-label** **on** **\<span\>** **alongside unhidden** **.rating-value** **risks inconsistent screen-reader output**

In frontend/src/components/brand-card.tsx line 35 (\<span className="stars" aria-label={ariaLabel}\>) and line 46 (\<span className="rating-value"\>{scoreText}\</span\>), and identically in backend/catalog/templates/catalog/\_stars.html line 2 (\<span class="stars" aria-label="{{ stars.label }}"\> ... {% if show\_value %}\<span class="rating-value"\>{{ stars.value }}\</span\>{% endif %}), aria-label is placed on a generic \<span\> without a role, while .rating-value lacks aria-hidden="true". Depending on the screen reader, the aria-label on a role-less \<span\> may be ignored or read alongside .rating-value, causing "4.5" to be read twice or without context (suspected, not rendered).

## **3. \[should fix\] Opaque** **font-size(1..14)** **scale and split** **$colors** **/** **$fixed-colors** **hurt second-engineer extensibility**

In frontend/scss/abstracts/\_tokens.scss lines 63–78 ($font-sizes: ( ... 1: 0.78rem, ... 14: 2.25rem,), 14 arbitrary numeric steps give no semantic cue for which step to choose without reading \_tokens.scss. Additionally, \_tokens.scss lines 7–31 split colors across $colors ("card": \#ffffff,) and $fixed-colors ("surface": \#ffffff,), and frontend/scss/abstracts/\_functions.scss lines 19–24 (@if map.has-key(tokens.$colors, $name) or map.has-key(tokens.$app-colors, $name) { @return var(--color-\#{$name}); }) returns var(--color-\*) for $colors but a raw hex for $fixed-colors. A second engineer calling color(surface) expecting runtime CSS custom-property theming will get a static hex instead.

## **4. \[should fix\] Docker build and** **compile\_scss** **management command have portability friction on other machines**

In backend/Dockerfile line 80 (RUN pip install --only-binary=:all: -r requirements-scss.txt && pip check), --only-binary=:all: will hard-fail the build on any architecture or Python patch lacking a prebuilt wheel for sass-embedded (anticipated as Option B in docs/specs/SPEC\_\_ca-wp-to-django--module--400-scss-source-tree.md line 177). Furthermore, backend/Dockerfile lines 70–77 (ENV DJANGO\_SECRET\_KEY=build-only-compile-scss ... AUTH\_TOKEN\_AUDIENCE=build-only) show that compile\_scss cannot run on a host without all 8 environment variables set, and backend/catalog/management/commands/compile\_scss.py lines 41–42 (default=settings.FRONTEND\_DIR / "scss") require settings.FRONTEND\_DIR to be a pathlib.Path.

## **5. \[should fix\] README.md misclassifies abstracts/ as part of the Theme Layer**

In README.md line 374 (- \*\*The Theme Layer\*\* -- abstracts/(every color, length, and font, and the functions that read them),base/, layout/, components/, and pages/.), abstracts/ is grouped under the Theme Layer. However, frontend/scss/abstracts/\_tokens.scss lines 33–38 (// Colors only the app layer uses. app/\_root.scss prints them. $app-colors: () explicitly hold app-layer tokens, and frontend/scss/README.md line 41 instructs app-layer partials to @use "../abstracts" as \*;.

## **6. \[small\] Intentional omission of** **--color-accent** **from** **:root**

reference/theme.css line 23 defines --color-accent: \#f59e0b;. It is omitted in frontend/scss/abstracts/\_tokens.scss lines 5–17 and frontend/scss/base/\_root.scss lines 8–17, which is explicitly documented in frontend/scss/README.md line 50 (- \*\*E\*\*: --color-accent-- the reference defines it, never uses it, and gives it the value of--color-star.). Every other selector, declaration, and media query in reference/theme.css is present in the theme layer (03-new-scss-theme-layer).

## **7. \[small\] Three minor HTML differences between WordPress PHP and Django/React are not listed in Document 08**

Comparing 02-original-wordpress-templates against 05-django-templates and 06-react-brand-list, these differences are absent from docs/evidence/EVIDENCE\_\_ca-wp-to-django--issue-111--2026-12-15.md lines 37–49:

  

  - wp-content/themes/consumer-reviews/header.php lines 8 and 20 (\<body \<?php body\_class(); ?\>\> and \<main id="main"\>) vs backend/catalog/templates/catalog/base.html lines 10 and 20 (\<body\> and \<main\>, no id="main").
  - wp-content/themes/consumer-reviews/single-brand.php lines 39–57 (unpaginated reviews loop) vs backend/catalog/templates/catalog/brand.html lines 51–61 (adds \<nav class="pagination" aria-label="Pagination"\>).
  - wp-content/themes/consumer-reviews/archive-brand.php line 25 ((\<?php echo (int) $review\_count; ?\>)) vs frontend/src/components/brand-card.tsx lines 48–51 (adds \<span className="visually-hidden"\> {reviewWord}\</span\>).

## **8. \[small\] Unused class** **brand-list\_\_heading** **in** **\<BrandList /\>**

frontend/src/components/brand-list.tsx line 74 (\<h2 ref={headingRef} id="brand-list-heading" tabIndex={-1} className="brand-list\_\_heading"\>) applies brand-list\_\_heading, which is not defined in frontend/scss/app/\_brand-list.scss lines 1–25 or anywhere else in frontend/scss/.

## **9. \[small\] Pagination focus moves to** **Results** **heading before async fetch completes**

In frontend/src/components/brand-list.tsx lines 49–52 (handlePageChange), headingRef.current?.focus(); runs immediately when the page button is clicked, while useBrandList transitions to status === "loading".

## **10. \[small\]** **css-test** **Docker stage copies** **node** **binary across base images**

In backend/Dockerfile lines 91–92 (COPY --from=js-build /usr/local/bin/node /usr/local/bin/node), copying the compiled node binary from node:24.21.0-slim into python:3.13-slim assumes glibc/shared-library compatibility between the two Debian slim images.

## **11. \[small\] Minor whitespace normalization in rgba() shadow tokens**

reference/theme.css lines 27–28 write rgba(0,0,0,0.04) and rgba(0,0,0,0.06), whereas frontend/scss/abstracts/\_tokens.scss lines 87–88 write rgba(0, 0, 0, 0.04) and rgba(0, 0, 0, 0.06). Functionally identical in CSS.

# **Topic-by-Topic Summary (Checks 1–8)**

  - **1. Theme Layer Equivalence:** Apart from the intentionally omitted --color-accent (reference/theme.css line 23) and rgba() spacing (lines 27–28), every selector, value, and @media (max-width: 640px) rule in reference/theme.css is present in 03-new-scss-theme-layer with nothing added.
  - **2. Structure & Extensibility:** Clean Dart Sass @use/@forward 7-1 architecture with \_index.scss barrels and compile-time error checks in \_functions.scss. A second engineer can add a component in app/ and one @forward line in app/\_index.scss without touching theme.scss. Weaknesses are the opaque 1..14 font-size map and $colors/$fixed-colors split (Finding 3).
  - **3. App Layer:** All visual changes to theme classes (.card, .review-item overflow-wrap: anywhere, .hero--compact, .section--surface, :focus-visible) are accounted for in 08-evidence-and-differences and 09-spec-400.
  - **4. HTML Differences:** Main structural differences (menu links, div.site-title, computed ratings, no HQ on cards, ul/li grid, \<nav\> pagination, no "Posted by") are documented in 08-evidence-and-differences lines 37–49; three minor items are unlisted (Finding 7).
  - **5. React** **\<BrandList /\>****:** Clean URL-synced state (useListParams), AbortController race protection (useBrandList), native \<fieldset\>/\<select\>/\<button\> semantics, and aria-busy. Gaps are the unannounced error panel and star aria-label on \<span\> (Findings 1–2).
  - **6. Compile Command & Docker:** Atomic temp-directory compilation in compile\_scss.py is solid; portability risks are --only-binary=:all: and the 8 required Django env vars (Finding 4).
  - **7. README Accuracy:** Clear and mostly accurate (10-readme lines 357–377, frontend/scss/README.md lines 1–51), except for grouping abstracts/ under the Theme Layer (Finding 5).
  - **8. Three Senior Engineer Questions & Weakest Points:**
      
    1.  *"Why keep legacy descendant selectors and* *:hover**-only rules in* *theme* *instead of refactoring to BEM?"* — Honest answer: to prove zero-pixel drift via the WP swap test (08-evidence-and-differences line 13). **Weakest point:** .card and .review-item are now split across both components/ and app/, and the repo mixes descendant selectors with BEM.
    2.  *"Why compile SCSS with* *sass-embedded* *in Django instead of Vite, which is already in* *frontend/package.json**?"* — Honest answer: server-rendered Django pages own the CSS and avoid Node coupling (09-spec-400 lines 24, 230). **Weakest point:** Node and Vite are still in Dockerfile (js-build and css-test), so CSS and JS are simply split across two compilers.
    3.  *"Why is* *font-size()* *keyed* *1..14* *and why do only some* *color()* *calls emit* *var(--color-\*)**?"* — Honest answer: exact 1:1 preservation of reference/theme.css without polluting :root (09-spec-400 lines 43–44, 224). **Weakest point:** 1..14 is a catalog of magic numbers rather than a semantic scale, and color(surface) vs color(card) behaves inconsistently at runtime.

# **What Was Not Checked**

  - **Compilation & CSS Output:** Could not run python manage.py compile\_scss or Dart Sass (sass-embedded version 0.1.5 and backend/requirements-scss.txt were not in the bundle).
  - **Docker & Compose Wiring:** docker-compose.yml was not included in the 11 documents, so volume mounts (./frontend/dist:/frontend/dist) and ${FRONTEND\_TARGET} profile behavior could not be verified.
  - **Visual Swap Test & Rendered Browser Checks:** Could not render pages in Chromium/WebKit/Firefox, verify pixel-for-pixel equivalence, or test screen-reader / keyboard focus behavior live.
