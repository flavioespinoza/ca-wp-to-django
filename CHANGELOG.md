# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Pre-release work uses `0.x`, one version per merged module or fix, and `1.0.0` is the version sent for review. The [decision log](docs/logs/LOG__ca-wp-to-django--decisions.md) records why each decision was made; this changelog records what changed and where removed files can still be found.

## [Unreleased]

## [1.0.0] - 2026-12-18

### Added

- App-layer SCSS partials under `frontend/scss/app/` and Django management command `compile_scss` using `sass-embedded` (issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111), [PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113)).
- Focus restoration after "Clear filters" and "Retry", plus screen-reader error announcement on failed brand list loads (issue [#117](https://github.com/flavioespinoza/ca-wp-to-django/issues/117), [PR #132](https://github.com/flavioespinoza/ca-wp-to-django/pull/132)).
- The city of a brand's headquarters on the cards of the Brands page, and `headquarters` in each row of `GET /api/brands/` (issue [#139](https://github.com/flavioespinoza/ca-wp-to-django/issues/139), [PR #142](https://github.com/flavioespinoza/ca-wp-to-django/pull/142)).
- `ENVIRONMENT`, required on the main app: `development`, `preview`, or `production`. Every page that is not `production` shows it as a watermark (issue [#116](https://github.com/flavioespinoza/ca-wp-to-django/issues/116), [PR #141](https://github.com/flavioespinoza/ca-wp-to-django/pull/141)).
- Industries, reviewers, brands, and reviews can be made in Django without a WordPress id (migration `0003`). Saving a brand or a review makes its plain text from its HTML, and an empty short description is filled (issue [#125](https://github.com/flavioespinoza/ca-wp-to-django/issues/125), [PR #128](https://github.com/flavioespinoza/ca-wp-to-django/pull/128)).
- HTTPS settings for both services, off by default: the redirect, HSTS, the proxy header, and on the main app a secure CSRF cookie. A wrong value stops the start (issue [#126](https://github.com/flavioespinoza/ca-wp-to-django/issues/126), [PR #130](https://github.com/flavioespinoza/ca-wp-to-django/pull/130)).
- A documentation site built from the code comments with `docker compose run --rm docs`, and a workflow that publishes it from `main` (issue [#119](https://github.com/flavioespinoza/ca-wp-to-django/issues/119), [PR #136](https://github.com/flavioespinoza/ca-wp-to-django/pull/136)).
- Written before the first version and never listed here: the module specs, the canonical spec, the decision log, the method page and its story, the build timeline, the proof guide, and two small chores, in 34 pull requests merged on Dec 13 and 14 2026, from [PR #6](https://github.com/flavioespinoza/ca-wp-to-django/pull/6) to [PR #96](https://github.com/flavioespinoza/ca-wp-to-django/pull/96).
- This changelog, kept up to date with every merge (issue [#114](https://github.com/flavioespinoza/ca-wp-to-django/issues/114), [PR #137](https://github.com/flavioespinoza/ca-wp-to-django/pull/137); living issue [#159](https://github.com/flavioespinoza/ca-wp-to-django/issues/159)).
- The story of the stylesheet that passed every test, in [how the method improved](docs/DOC__ca-wp-to-django--how-the-method-improved.md), and What This Spec Missed in module spec 400 (issue [#112](https://github.com/flavioespinoza/ca-wp-to-django/issues/112), [PR #138](https://github.com/flavioespinoza/ca-wp-to-django/pull/138)).
- [What we caught in the old site](docs/DOC__ca-wp-to-django--what-we-caught-in-the-old-site.md): which numbers differ from WordPress on purpose, and why ([PR #140](https://github.com/flavioespinoza/ca-wp-to-django/pull/140)).
- Proof rows for the work on issues [#116](https://github.com/flavioespinoza/ca-wp-to-django/issues/116), [#118](https://github.com/flavioespinoza/ca-wp-to-django/issues/118), [#131](https://github.com/flavioespinoza/ca-wp-to-django/issues/131), and [#139](https://github.com/flavioespinoza/ca-wp-to-django/issues/139), each sealed-test exception reason naming its issue, and the README updated to count six recorded exceptions instead of four ([PR #143](https://github.com/flavioespinoza/ca-wp-to-django/pull/143)).
- [How Gemini was used](docs/gemini/README.md): a short story, one picture, what Gemini built and who tested it, and what it was asked (issues [#121](https://github.com/flavioespinoza/ca-wp-to-django/issues/121) and [#151](https://github.com/flavioespinoza/ca-wp-to-django/issues/151), [PR #145](https://github.com/flavioespinoza/ca-wp-to-django/pull/145)).
- The first page of the code documentation and the page [Why We Did It This Way](docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md) (issue [#153](https://github.com/flavioespinoza/ca-wp-to-django/issues/153), [PR #154](https://github.com/flavioespinoza/ca-wp-to-django/pull/154)).
- [Change orders](docs/DOC__ca-wp-to-django--change-orders.md): what we changed in a spec after the build had begun, and why (issue [#155](https://github.com/flavioespinoza/ca-wp-to-django/issues/155), [PR #160](https://github.com/flavioespinoza/ca-wp-to-django/pull/160)).
- [Delta Live-Fire: Finished Build](docs/reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md): what held when ten Claude operators and six Gemini runs tried to break the finished build, the `53` holes they found, and what happened to each (issue [#174](https://github.com/flavioespinoza/ca-wp-to-django/issues/174), [PR #205](https://github.com/flavioespinoza/ca-wp-to-django/pull/205); hole 48, issue [#207](https://github.com/flavioespinoza/ca-wp-to-django/issues/207); holes 49 to 51, issues [#210](https://github.com/flavioespinoza/ca-wp-to-django/issues/210), [#211](https://github.com/flavioespinoza/ca-wp-to-django/issues/211), and [#212](https://github.com/flavioespinoza/ca-wp-to-django/issues/212); holes 52 and 53 are open, issues [#213](https://github.com/flavioespinoza/ca-wp-to-django/issues/213) and [#214](https://github.com/flavioespinoza/ca-wp-to-django/issues/214)).

### Changed

- Renamed `scripts/docs/check_doc_counts.py`, `scripts/docs/extract_scss_docs.py`, and `scripts/docs/gen_py_stubs.py` to `scripts/docs/check-doc-counts.py`, `scripts/docs/extract-scss-docs.py`, and `scripts/docs/gen-py-stubs.py` (issue [#150](https://github.com/flavioespinoza/ca-wp-to-django/issues/150), [PR #152](https://github.com/flavioespinoza/ca-wp-to-django/pull/152)).
- Theme-layer SCSS partials rebuilt on the WordPress theme's own class names (issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111), [PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113)).
- Both services run two workers of 16 threads, so one silent connection no longer stops the app for 30 seconds (issue [#115](https://github.com/flavioespinoza/ca-wp-to-django/issues/115), [PR #124](https://github.com/flavioespinoza/ca-wp-to-django/pull/124)).
- The brand list: Back returns to the same card, the old cards stay dimmed while new ones load, the review quote has quotation marks and Review by, one brand is counted as `1 brand`, and the page buttons appear only when there is more than one page (issue [#118](https://github.com/flavioespinoza/ca-wp-to-django/issues/118), [PR #134](https://github.com/flavioespinoza/ca-wp-to-django/pull/134)).
- Every page title ends with the site's name, except a brand's own SEO title (issue [#118](https://github.com/flavioespinoza/ca-wp-to-django/issues/118), [PR #134](https://github.com/flavioespinoza/ca-wp-to-django/pull/134)).
- The auth service always sends `X-Frame-Options: DENY` (issue [#126](https://github.com/flavioespinoza/ca-wp-to-django/issues/126), [PR #130](https://github.com/flavioespinoza/ca-wp-to-django/pull/130)).
- The front-end tests catch ten faults that they missed before (issue [#129](https://github.com/flavioespinoza/ca-wp-to-django/issues/129), [PR #133](https://github.com/flavioespinoza/ca-wp-to-django/pull/133)).
- The environment watermark is large and centered behind the text of the top band on every page that is not `production`, at 10 percent opacity, and the not-found page has the same green band as the other pages (issues [#116](https://github.com/flavioespinoza/ca-wp-to-django/issues/116) and [#146](https://github.com/flavioespinoza/ca-wp-to-django/issues/146), [PR #144](https://github.com/flavioespinoza/ca-wp-to-django/pull/144)).
- Module spec 500 version 4: the build drafts the lead's part of the README, and the checks are set ([PR #103](https://github.com/flavioespinoza/ca-wp-to-django/pull/103), [D39](docs/logs/LOG__ca-wp-to-django--decisions.md#d39-agents-draft-the-leads-part-of-the-readme-and-he-approves-it)).
- The README names five pages to read first and links the evidence of modules `410` and `420`; eight page headers, a missing Change Log row in spec `220`, and a folder named in spec `000` that does not exist are corrected; and the README shows what the screen shows for `--prune`, `check --deploy`, and the version example (issue [#150](https://github.com/flavioespinoza/ca-wp-to-django/issues/150), [PR #152](https://github.com/flavioespinoza/ca-wp-to-django/pull/152)).
- The first screen of the README says what this is, how to start it, and what to read first; `17` sentences that were not true any more are corrected; specs `010` and `510` are brought in line with the build, version 7 each (issue [#155](https://github.com/flavioespinoza/ca-wp-to-django/issues/155), [PR #160](https://github.com/flavioespinoza/ca-wp-to-django/pull/160)).
- The run section of the README names the brand list as the React component, and the token section gives the reason the main app checks tokens itself: it holds only the public key (issue [#155](https://github.com/flavioespinoza/ca-wp-to-django/issues/155), [PR #158](https://github.com/flavioespinoza/ca-wp-to-django/pull/158)).
- `.vscode/settings.json` was taken out in [PR #152](https://github.com/flavioespinoza/ca-wp-to-django/pull/152) and is back, with the editor colors of the light sage theme, and git now ignores `NOTES.md`: both in [`b412641`](https://github.com/flavioespinoza/ca-wp-to-django/commit/b412641), a commit of the lead pushed straight to `main`, so it has no pull request (living issue [#159](https://github.com/flavioespinoza/ca-wp-to-django/issues/159)).
- The shared library's role check runs through `has_role`, which the DRF adapter used to repeat, and the library is version `1.0.1`, pinned in both services (issue [#162](https://github.com/flavioespinoza/ca-wp-to-django/issues/162), [PR #164](https://github.com/flavioespinoza/ca-wp-to-django/pull/164)).
- The README's gate block runs module `500`'s gate with its recorded seal break, and the paragraph under it names all eight modules with an exception (issue [#166](https://github.com/flavioespinoza/ca-wp-to-django/issues/166); living issue [#159](https://github.com/flavioespinoza/ca-wp-to-django/issues/159), [PR #167](https://github.com/flavioespinoza/ca-wp-to-django/pull/167)).
- [How Gemini was used](docs/gemini/README.md) has the short story and its one picture, with three facts corrected; rows for [PR #145](https://github.com/flavioespinoza/ca-wp-to-django/pull/145) and [PR #154](https://github.com/flavioespinoza/ca-wp-to-django/pull/154); five asks of Dec 17; and the Gemini credits that [PR #128](https://github.com/flavioespinoza/ca-wp-to-django/pull/128), [PR #130](https://github.com/flavioespinoza/ca-wp-to-django/pull/130), and [PR #141](https://github.com/flavioespinoza/ca-wp-to-django/pull/141) were missing (issue [#173](https://github.com/flavioespinoza/ca-wp-to-django/issues/173), [PR #175](https://github.com/flavioespinoza/ca-wp-to-django/pull/175)).

### Fixed

- A text that is cut ends in `…` with no dot and no space before it (issue [#118](https://github.com/flavioespinoza/ca-wp-to-django/issues/118), [PR #134](https://github.com/flavioespinoza/ca-wp-to-django/pull/134)).
- `import_wordpress --prune` no longer counts or deletes rows made in Django, and names a row whose slug one of them already holds (issue [#125](https://github.com/flavioespinoza/ca-wp-to-django/issues/125), [PR #128](https://github.com/flavioespinoza/ca-wp-to-django/pull/128)).
- An empty `DJANGO_SECRET_KEY` or `AUTH_SECRET_KEY` reaches the service, which then refuses to start. Before, `docker-compose.yml` put the public placeholder in its place (issue [#126](https://github.com/flavioespinoza/ca-wp-to-django/issues/126), [PR #130](https://github.com/flavioespinoza/ca-wp-to-django/pull/130)).
- `create_account` checks the name and the email before it asks for a password (issue [#131](https://github.com/flavioespinoza/ca-wp-to-django/issues/131), [PR #135](https://github.com/flavioespinoza/ca-wp-to-django/pull/135)).
- A refresh token works once, also when several requests send it at the same instant, and the new refresh token carries the account's role of that moment (issue [#131](https://github.com/flavioespinoza/ca-wp-to-django/issues/131), [PR #135](https://github.com/flavioespinoza/ca-wp-to-django/pull/135)).
- The auth service answers `503`, not `500`, when a key file is missing, empty, or not a key (issue [#131](https://github.com/flavioespinoza/ca-wp-to-django/issues/131), [PR #135](https://github.com/flavioespinoza/ca-wp-to-django/pull/135)).
- The redirect from an address with capital letters keeps the query string (issue [#131](https://github.com/flavioespinoza/ca-wp-to-django/issues/131), [PR #135](https://github.com/flavioespinoza/ca-wp-to-django/pull/135)).
- The doc comments of `Industry` and `Reviewer` link the findings spec 000 names for them, `H` and `AH` with `S` (issue [#163](https://github.com/flavioespinoza/ca-wp-to-django/issues/163), [PR #165](https://github.com/flavioespinoza/ca-wp-to-django/pull/165)).
- Two tests that refuse unknown class names know the watermark's two new ones (issue [#161](https://github.com/flavioespinoza/ca-wp-to-django/issues/161), [PR #169](https://github.com/flavioespinoza/ca-wp-to-django/pull/169)).
- The acceptance tests run against a stack of their own and no longer empty the working database (issue [#168](https://github.com/flavioespinoza/ca-wp-to-django/issues/168), [PR #170](https://github.com/flavioespinoza/ca-wp-to-django/pull/170)).
- Found by [Delta Live-Fire: Finished Build](docs/reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md), in which other AI models were asked to break the finished build, worst first:
  - **The import:** a stored average of `NaN` rejects one brand and the run goes on; `--prune` counts every review it deletes; a password-protected post is not published; a brand made again on its old slug, and brands that swap slugs, come over in one run; a slug no page could answer at, and a number not in the digits `0` to `9`, reject their row; a rename whose address is too long for a redirect is applied and named; one import runs at a time; and a database that is down or silent ends the run in one line (issue [#179](https://github.com/flavioespinoza/ca-wp-to-django/issues/179), [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191), [D45](docs/logs/LOG__ca-wp-to-django--decisions.md#d45-an-import-frees-a-slug-without-deleting-unless-prune-is-given)).
  - **Addresses in any alphabet:** a brand, a review, or an industry with a non-Latin WordPress address answers there, on the pages, in the filter, and for `PATCH`. The homepage sorts brands as the API does, a NUL in an address is `404`, and the list no longer reads the brand bodies (issue [#177](https://github.com/flavioespinoza/ca-wp-to-django/issues/177), [PR #190](https://github.com/flavioespinoza/ca-wp-to-django/pull/190)).
  - **Sessions and keys:** `set_password` and `set_active false` end every earlier session; a key file that cannot be used answers `503` everywhere, the same for a right password and a wrong one; and the auth service answers its errors as JSON and logs them without their message (issue [#178](https://github.com/flavioespinoza/ca-wp-to-django/issues/178), [PR #193](https://github.com/flavioespinoza/ca-wp-to-django/pull/193)).
  - **Accounts from WordPress:** `import_wp_users` makes an account for every role WordPress ships: `editor` becomes `editor`, `author` and `contributor` become `reader`. It reads the stored roles strictly, so a malformed value is rejected and never makes an `editor`. It takes a login that holds spaces, such as `mike t`, and rejects and names one that would be stored other than WordPress wrote it. One sealed test changed with the roles, the ninth recorded exception (issue [#180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180), [PR #204](https://github.com/flavioespinoza/ca-wp-to-django/pull/204), [D47](docs/logs/LOG__ca-wp-to-django--decisions.md#d47-every-role-wordpress-ships-gets-an-account)).
  - **The protected write:** a short description that is not a JSON string, or that holds an HTML tag or comment, is `400` and nothing is written; `AT&T` and `rated <3 by users` are stored as sent (issue [#171](https://github.com/flavioespinoza/ca-wp-to-django/issues/171), [PR #176](https://github.com/flavioespinoza/ca-wp-to-django/pull/176)). So is one with nothing visible in it, such as a zero-width space; a family emoji is stored as sent (issue [#187](https://github.com/flavioespinoza/ca-wp-to-django/issues/187), [PR #199](https://github.com/flavioespinoza/ca-wp-to-django/pull/199)).
  - **Errors and old links:** a main-app `500` is in the log, without the error's message; the API answers `400` and `500` as JSON; JSON nested too deeply is `400`; `?format=` is ignored; and the old address of a renamed page redirects in any alphabet and keeps its query string (issue [#183](https://github.com/flavioespinoza/ca-wp-to-django/issues/183), [PR #192](https://github.com/flavioespinoza/ca-wp-to-django/pull/192)).
  - **Repeated parameters:** `GET /api/brands/` answers `400` when `ordering` or `page_size` is given more than once (issue [#172](https://github.com/flavioespinoza/ca-wp-to-django/issues/172), [PR #189](https://github.com/flavioespinoza/ca-wp-to-django/pull/189)).
  - **Text from WordPress:** `AT&amp;T` reads `AT&T` on the pages and in the API; Yoast's variables are filled; a classic-editor body has its paragraphs; a review with no reviewer name is by `Anonymous`; and a brand page links a few pages of its reviews, not every one (issue [#182](https://github.com/flavioespinoza/ca-wp-to-django/issues/182), [PR #197](https://github.com/flavioespinoza/ca-wp-to-django/pull/197)).
  - **Snippets:** no `script` or `style` code in them, one `…` at the end of a cut, and at most `240` characters (issue [#181](https://github.com/flavioespinoza/ca-wp-to-django/issues/181), [PR #194](https://github.com/flavioespinoza/ca-wp-to-django/pull/194)).
  - **The brand list:** it shows its error and Retry after 15 seconds without an answer; one brand in the wrong shape no longer empties the page; an answer that is not a list is an error; and Back and Forward keep the keyboard's place (issue [#184](https://github.com/flavioespinoza/ca-wp-to-django/issues/184), [PR #198](https://github.com/flavioespinoza/ca-wp-to-django/pull/198)).
  - **Scripts in the data:** the import names each field that holds one and imports it unchanged ([PR #196](https://github.com/flavioespinoza/ca-wp-to-django/pull/196)), and `frontend/tests/acceptance/run-i186-e2e.sh` plants one in every text a page shows and finds that none runs in Chromium, Firefox, or WebKit ([PR #201](https://github.com/flavioespinoza/ca-wp-to-django/pull/201); issue [#186](https://github.com/flavioespinoza/ca-wp-to-django/issues/186), [D46](docs/logs/LOG__ca-wp-to-django--decisions.md#d46-a-script-in-the-companys-data-is-reported-not-changed-and-never-run)).
  - **Health checks and library tests:** `docker compose up --wait` returns only once `web` and `auth` answer, and nine new tests fail when the shared library accepts any auth scheme, extra header parts, a role inside a longer word, or `HS256` (issue [#188](https://github.com/flavioespinoza/ca-wp-to-django/issues/188), [PR #200](https://github.com/flavioespinoza/ca-wp-to-django/pull/200)).
  - **The stylesheet's tests:** they refuse a raw length, a color by its name, and a misspelled function; the one raw length that had shipped is a named size now (issue [#185](https://github.com/flavioespinoza/ca-wp-to-django/issues/185), [PR #195](https://github.com/flavioespinoza/ca-wp-to-django/pull/195)).
  - **Two account imports at once:** a second `import_wp_users` started while one runs writes nothing, says so in one line, and exits `2`, as `import_wordpress` does. Before, it called good WordPress users rejected. A run that is killed leaves no lock behind (issue [#207](https://github.com/flavioespinoza/ca-wp-to-django/issues/207), [PR #208](https://github.com/flavioespinoza/ca-wp-to-django/pull/208)).
  - **An unknown address of the auth service:** it answers a JSON `404`, `/api/token` without its last slash included. Before, it answered an HTML page, while the service's other errors were JSON (issue [#210](https://github.com/flavioespinoza/ca-wp-to-django/issues/210), [PR #216](https://github.com/flavioespinoza/ca-wp-to-django/pull/216)).
  - **The slug of an industry:** the content import checks it as it checks a brand's. An industry whose slug is empty, or holds a slash, a space, or anything else WordPress does not write, is rejected and named, and so is its brand, which needs its industry. Before, it was stored, and the filter could not use it (issue [#211](https://github.com/flavioespinoza/ca-wp-to-django/issues/211), [PR #216](https://github.com/flavioespinoza/ca-wp-to-django/pull/216)).
  - **A silent WordPress database:** `import_wp_users` gives up after 30 seconds without an answer, in one line and with exit code `2`, as `import_wordpress` does. Before, it waited forever (issue [#212](https://github.com/flavioespinoza/ca-wp-to-django/issues/212), [PR #216](https://github.com/flavioespinoza/ca-wp-to-django/pull/216)).
  - **The documents:** the README restarts the services after a library upgrade and says when to add a brand by hand, and [How Each Criterion Is Proven](docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md) starts the tests' own stack (issue [#174](https://github.com/flavioespinoza/ca-wp-to-django/issues/174)).
- The README's own test took the gate block for the block that runs it, so it did not run the gates and did not compare their lines. It now tells a block that runs it from one that only names it, a recorded change to a sealed test (issue [#209](https://github.com/flavioespinoza/ca-wp-to-django/issues/209), [PR #216](https://github.com/flavioespinoza/ca-wp-to-django/pull/216)).
- The documentation site shows 15 files, the main ones, in place of a page for each of 145; tests, migrations, and helpers whose names start with an underscore have none. No comment was removed (issue [#202](https://github.com/flavioespinoza/ca-wp-to-django/issues/202), [PR #203](https://github.com/flavioespinoza/ca-wp-to-django/pull/203)).

### Removed

- `docs/agents/` (`architect.md`, `blacksmith.md`, `designer.md`, `editor.md`, `sherlock.md`) -- last held in [`abbc93a`](https://github.com/flavioespinoza/ca-wp-to-django/commit/abbc93a) (issue [#150](https://github.com/flavioespinoza/ca-wp-to-django/issues/150), [PR #152](https://github.com/flavioespinoza/ca-wp-to-django/pull/152)). View with `git show abbc93a:docs/agents/`.
- `frontend/Dockerfile` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`d5ff84c`](https://github.com/flavioespinoza/ca-wp-to-django/commit/d5ff84c) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/Dockerfile`.
- `frontend/Dockerfile.dockerignore` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`d5ff84c`](https://github.com/flavioespinoza/ca-wp-to-django/commit/d5ff84c) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/Dockerfile.dockerignore`.
- `frontend/scss/base/_elements.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/base/_elements.scss`.
- `frontend/scss/components/_brand-list.scss` -- created in [`e217a39`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e217a39), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show e217a39:frontend/scss/components/_brand-list.scss`.
- `frontend/scss/components/_filter-group.scss` -- created in [`e217a39`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e217a39), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show e217a39:frontend/scss/components/_filter-group.scss`.
- `frontend/scss/components/_site-nav.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/components/_site-nav.scss`.
- `frontend/scss/components/_sort-control.scss` -- created in [`e217a39`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e217a39), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show e217a39:frontend/scss/components/_sort-control.scss`.
- `frontend/scss/components/_status-message.scss` -- created in [`e217a39`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e217a39), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show e217a39:frontend/scss/components/_status-message.scss`.
- `frontend/scss/layout/_card-grid.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/layout/_card-grid.scss`.
- `frontend/scss/pages/_brand-body.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/pages/_brand-body.scss`.
- `frontend/scss/pages/_brand-hero.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/pages/_brand-hero.scss`.
- `frontend/scss/pages/_page-body.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/pages/_page-body.scss`.
- `frontend/scss/pages/_review-hero.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/pages/_review-hero.scss`.
- `frontend/scss/pages/_reviews-section.scss` -- created in [`1846ead`](https://github.com/flavioespinoza/ca-wp-to-django/commit/1846ead), removed in [`5030c92`](https://github.com/flavioespinoza/ca-wp-to-django/commit/5030c92) ([PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113), issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111)). View with `git show 1846ead:frontend/scss/pages/_reviews-section.scss`.

## [0.14.0] - 2026-12-15

### Added

- Module 500: `README.md` run book, acceptance tests, and evidence ([PR #105](https://github.com/flavioespinoza/ca-wp-to-django/pull/105)).
- Screenshots for the brand card overflow bug ([PR #108](https://github.com/flavioespinoza/ca-wp-to-django/pull/108)).
- Audit-finding and evidence cross-links for modules 100, 410, and 420 ([PR #104](https://github.com/flavioespinoza/ca-wp-to-django/pull/104)).

## [0.13.0] - 2026-12-15

### Added

- Module 420: React `BrandList` component, filter/sort controls, and acceptance tests ([PR #102](https://github.com/flavioespinoza/ca-wp-to-django/pull/102)).

## [0.12.0] - 2026-12-14

### Added

- Module 330: Protected `PATCH /api/brands/<slug>/` endpoint verifying RS256 tokens in the main app ([PR #99](https://github.com/flavioespinoza/ca-wp-to-django/pull/99)).

## [0.11.0] - 2026-12-14

### Added

- Module 320: `import_wp_users` account import, create-only without carrying WordPress passwords ([PR #98](https://github.com/flavioespinoza/ca-wp-to-django/pull/98)).

## [0.10.0] - 2026-12-14

### Added

- Module 410: Server-rendered Django pages for home, brand detail, and review detail ([PR #97](https://github.com/flavioespinoza/ca-wp-to-django/pull/97)).

## [0.9.0] - 2026-12-14

### Added

- Module 310: Standalone auth service, `auth-db`, and RS256 token issuance ([PR #95](https://github.com/flavioespinoza/ca-wp-to-django/pull/95)).

## [0.8.0] - 2026-12-14

### Added

- Module 220: `import_wordpress` content import with source hashes and `--prune` ([PR #83](https://github.com/flavioespinoza/ca-wp-to-django/pull/83)).

### Fixed

- Seed script activates the committed ACF and Yoast plugins instead of installing the newest versions ([PR #91](https://github.com/flavioespinoza/ca-wp-to-django/pull/91)).

## [0.7.0] - 2026-12-14

### Added

- Module 400: Initial SCSS source tree ([PR #86](https://github.com/flavioespinoza/ca-wp-to-django/pull/86)).

## [0.6.0] - 2026-12-14

### Added

- Module 300: Shared auth library `service-auth` `1.0.0` ([PR #87](https://github.com/flavioespinoza/ca-wp-to-django/pull/87)).

## [0.5.0] - 2026-12-14

### Added

- Module 210: Top review snippet on each brand list row ([PR #68](https://github.com/flavioespinoza/ca-wp-to-django/pull/68)).

## [0.4.0] - 2026-12-14

### Added

- Module 200: Catalog models and `/api/brands/` endpoint ([PR #67](https://github.com/flavioespinoza/ca-wp-to-django/pull/67)).

## [0.3.0] - 2026-12-13

### Added

- Trust gates: `check-docstrings.py`, `check-specs.py`, `blind-first-reader.py`, and mutation gate ([PR #54](https://github.com/flavioespinoza/ca-wp-to-django/pull/54), [PR #62](https://github.com/flavioespinoza/ca-wp-to-django/pull/62), [PR #82](https://github.com/flavioespinoza/ca-wp-to-django/pull/82), [PR #84](https://github.com/flavioespinoza/ca-wp-to-django/pull/84), [PR #94](https://github.com/flavioespinoza/ca-wp-to-django/pull/94)).

## [0.2.0] - 2026-12-13

### Added

- Module 100: Main app skeleton, `/healthz/`, and Docker Compose services ([PR #22](https://github.com/flavioespinoza/ca-wp-to-django/pull/22)).

## [0.1.0] - 2026-12-13

### Added

- Decision log, Delta Live-Fire Audit, canonical spec `000`, and module specs `100` to `500` ([PR #5](https://github.com/flavioespinoza/ca-wp-to-django/pull/5), [PR #16](https://github.com/flavioespinoza/ca-wp-to-django/pull/16), [PR #18](https://github.com/flavioespinoza/ca-wp-to-django/pull/18)).

### Removed

- `.claude/settings.local.json` -- committed in [`2fc08bf`](https://github.com/flavioespinoza/ca-wp-to-django/commit/2fc08bf) (initial challenge commit), removed in [`e149ffd`](https://github.com/flavioespinoza/ca-wp-to-django/commit/e149ffd) ([PR #8](https://github.com/flavioespinoza/ca-wp-to-django/pull/8), issue [#7](https://github.com/flavioespinoza/ca-wp-to-django/issues/7)). View with `git show 2fc08bf:.claude/settings.local.json`.
