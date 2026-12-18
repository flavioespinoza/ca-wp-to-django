# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html). Pre-release work uses `0.x`, one version per merged module or fix, and `1.0.0` is the version sent for review. The [decision log](docs/logs/LOG__ca-wp-to-django--decisions.md) records why each decision was made; this changelog records what changed and where removed files can still be found.

## [Unreleased]

## [1.0.0] - TBD

### Added

- App-layer SCSS partials under `frontend/scss/app/` and Django management command `compile_scss` using `sass-embedded` (issue [#111](https://github.com/flavioespinoza/ca-wp-to-django/issues/111), [PR #113](https://github.com/flavioespinoza/ca-wp-to-django/pull/113)).
- Focus restoration after "Clear filters" and "Retry", plus screen-reader error announcement on failed brand list loads (issue [#117](https://github.com/flavioespinoza/ca-wp-to-django/issues/117), [PR #132](https://github.com/flavioespinoza/ca-wp-to-django/pull/132)).
- The city of a brand's headquarters on the cards of the Brands page, and `headquarters` in each row of `GET /api/brands/` (issue [#139](https://github.com/flavioespinoza/ca-wp-to-django/issues/139), [PR #142](https://github.com/flavioespinoza/ca-wp-to-django/pull/142)).
- `ENVIRONMENT`, required on the main app: `development`, `preview`, or `production`. Every page that is not `production` shows it as a watermark (issue [#116](https://github.com/flavioespinoza/ca-wp-to-django/issues/116), [PR #141](https://github.com/flavioespinoza/ca-wp-to-django/pull/141)).
- Industries, reviewers, brands, and reviews can be made in Django without a WordPress id (migration `0003`). Saving a brand or a review makes its plain text from its HTML, and an empty short description is filled (issue [#125](https://github.com/flavioespinoza/ca-wp-to-django/issues/125), [PR #128](https://github.com/flavioespinoza/ca-wp-to-django/pull/128)).
- HTTPS settings for both services, off by default: the redirect, HSTS, the proxy header, and on the main app a secure CSRF cookie. A wrong value stops the start (issue [#126](https://github.com/flavioespinoza/ca-wp-to-django/issues/126), [PR #130](https://github.com/flavioespinoza/ca-wp-to-django/pull/130)).
- A documentation site built from the code comments with `docker compose run --rm docs`, and a workflow that publishes it from `main` (issue [#119](https://github.com/flavioespinoza/ca-wp-to-django/issues/119), [PR #136](https://github.com/flavioespinoza/ca-wp-to-django/pull/136)).
- This changelog, kept up to date with every merge (issue [#114](https://github.com/flavioespinoza/ca-wp-to-django/issues/114), [PR #137](https://github.com/flavioespinoza/ca-wp-to-django/pull/137); living issue [#159](https://github.com/flavioespinoza/ca-wp-to-django/issues/159)).
- The story of the stylesheet that passed every test, in [how the method improved](docs/DOC__ca-wp-to-django--how-the-method-improved.md), and What This Spec Missed in module spec 400 (issue [#112](https://github.com/flavioespinoza/ca-wp-to-django/issues/112), [PR #138](https://github.com/flavioespinoza/ca-wp-to-django/pull/138)).
- [What we caught in the old site](docs/DOC__ca-wp-to-django--what-we-caught-in-the-old-site.md): which numbers differ from WordPress on purpose, and why ([PR #140](https://github.com/flavioespinoza/ca-wp-to-django/pull/140)).
- Proof rows for the work on issues [#116](https://github.com/flavioespinoza/ca-wp-to-django/issues/116), [#118](https://github.com/flavioespinoza/ca-wp-to-django/issues/118), [#131](https://github.com/flavioespinoza/ca-wp-to-django/issues/131), and [#139](https://github.com/flavioespinoza/ca-wp-to-django/issues/139), each sealed-test exception reason naming its issue, and the README updated to count six recorded exceptions instead of four ([PR #143](https://github.com/flavioespinoza/ca-wp-to-django/pull/143)).
- [How Gemini was used](docs/gemini/README.md): a short story, one picture, what Gemini built and who tested it, and what it was asked (issues [#121](https://github.com/flavioespinoza/ca-wp-to-django/issues/121) and [#151](https://github.com/flavioespinoza/ca-wp-to-django/issues/151), [PR #145](https://github.com/flavioespinoza/ca-wp-to-django/pull/145)).
- The first page of the code documentation and the page [Why We Did It This Way](docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md) (issue [#153](https://github.com/flavioespinoza/ca-wp-to-django/issues/153), [PR #154](https://github.com/flavioespinoza/ca-wp-to-django/pull/154)).
- [Change orders](docs/DOC__ca-wp-to-django--change-orders.md): what we changed in a spec after the build had begun, and why (issue #TBD, PR #TBD).
- `import_wordpress` names each field that holds a script tag, an inline event handler, or a `javascript:` address, and imports it unchanged (issue [#186](https://github.com/flavioespinoza/ca-wp-to-django/issues/186), [D46](docs/logs/LOG__ca-wp-to-django--decisions.md#d46-a-script-in-the-companys-data-is-reported-not-changed-and-never-run)).
- A container health check on `web` and `auth`, so `docker compose up --wait` returns only once each answers its own `/healthz/`, and tests of the shared library that fail when any auth scheme is accepted, when extra parts follow the token in the header, when a role is matched inside a longer word, or when `HS256` is allowed (issue #188, living issue #159).
- Browser tests that plant a script in the brand name, review title, reviewer name and location, industry name, headquarters, short description, and the page title and description, and show in Chromium, Firefox, and WebKit that none runs on the Django pages or in the React brand list: `frontend/tests/acceptance/run-i186-e2e.sh` (issue [#186](https://github.com/flavioespinoza/ca-wp-to-django/issues/186), PR #TBD).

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
- The first screen of the README says what this is, how to start it, and what to read first; `17` sentences that were not true any more are corrected; specs `010` and `510` are brought in line with the build, version 7 each (issue #TBD, PR #TBD).
- The run section of the README names the brand list as the React component, and the token section gives the reason the main app checks tokens itself: it holds only the public key (issue [#155](https://github.com/flavioespinoza/ca-wp-to-django/issues/155), [PR #158](https://github.com/flavioespinoza/ca-wp-to-django/pull/158)).
- `.vscode/settings.json` was taken out in [PR #152](https://github.com/flavioespinoza/ca-wp-to-django/pull/152) and is back, with the editor colors of the light sage theme, and git now ignores `NOTES.md`: both in [`b412641`](https://github.com/flavioespinoza/ca-wp-to-django/commit/b412641), a commit of the lead pushed straight to `main`, so it has no pull request (living issue [#159](https://github.com/flavioespinoza/ca-wp-to-django/issues/159)).
- The shared library's role check runs through `has_role`, which the DRF adapter used to repeat, and the library is version `1.0.1`, pinned in both services (issue [#162](https://github.com/flavioespinoza/ca-wp-to-django/issues/162), [PR #164](https://github.com/flavioespinoza/ca-wp-to-django/pull/164)).
- The README's gate block runs module `500`'s gate with its recorded seal break, and the paragraph under it names all eight modules with an exception (issue [#166](https://github.com/flavioespinoza/ca-wp-to-django/issues/166); living issue [#159](https://github.com/flavioespinoza/ca-wp-to-django/issues/159)).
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
- Two tests that refuse unknown class names know the watermark's two new ones (issue [#161](https://github.com/flavioespinoza/ca-wp-to-django/issues/161)).
- The acceptance tests run against a stack of their own and no longer empty the working database (issue [#168](https://github.com/flavioespinoza/ca-wp-to-django/issues/168)).
- The protected write answers `400` for a short description that is not a JSON string, such as `123`, or that holds an HTML tag or comment, and writes nothing; text such as `AT&T` or `rated <3 by users` is stored as sent. Before, `123` was saved as the text "123" and a tag was saved as sent (issue [#171](https://github.com/flavioespinoza/ca-wp-to-django/issues/171)).
- `GET /api/brands/` answers `400` when `ordering` or `page_size` is given more than once; before, only the last copy was checked (issue [#172](https://github.com/flavioespinoza/ca-wp-to-django/issues/172)).
- Brands, reviews, and industries with a non-Latin WordPress permalink answer at that address, on the pages, in the industry filter, and for `PATCH`; they answered `404` before. The homepage orders brands by the unrounded average, as the API does, a NUL in a page address is `404` and not `500`, and the brand list no longer reads the brand bodies (issue [#177](https://github.com/flavioespinoza/ca-wp-to-django/issues/177)).
- `import_wordpress`: a stored average of `NaN` rejects one brand and no longer stops the run, `--prune` counts every review it deletes, a password-protected post is not published, only one import runs at a time, a database that is down or silent ends the run in one line, numbers are plain digits, a slug no page could answer at rejects its row, a rename whose address is too long for a redirect is applied and named, and a brand made again or two brands that swap slugs come over in one run (issue [#179](https://github.com/flavioespinoza/ca-wp-to-django/issues/179), [D45](docs/logs/LOG__ca-wp-to-django--decisions.md#d45-an-import-frees-a-slug-without-deleting-unless-prune-is-given)).
- The old address of a renamed brand or review redirects also when the link has a query string, and keeps it, and when the old name is not in Latin letters; a main-app `500` is written to the log, without the error's message; the API answers `400` and `500` as JSON; a request body nested too deeply to read is a `400`, not a `500`; and `?format=` is ignored (issue [#183](https://github.com/flavioespinoza/ca-wp-to-django/issues/183)).
- `set_password` and `set_active false` end every earlier session of the account; a key file that cannot be used answers `503` everywhere, so the write endpoint no longer says `401` to a good token and login no longer tells a right password from a wrong one; and the auth service answers its errors as JSON, writes each `500` and `503` to the log without the error's message, and answers `400` to JSON nested too deeply (issue [#178](https://github.com/flavioespinoza/ca-wp-to-django/issues/178)).
- The text made from a body leaves out the code of `script` and `style` elements, a cut text never ends in four dots or two ellipses, and a review written without spaces gives a snippet of at most 240 characters (issue [#181](https://github.com/flavioespinoza/ca-wp-to-django/issues/181)).
- The stylesheet's tests refuse a raw length in any unit, a color by its name, and a misspelled function, which Sass compiles without a word. The one raw length that had shipped, in the watermark, is a named size now (issue [#185](https://github.com/flavioespinoza/ca-wp-to-django/issues/185)).
- A name or title WordPress stored entity-encoded reads `AT&T`, not `AT&amp;T`, on the pages and in the API, Yoast's variables in a brand's title and description are filled, a body from the classic editor has its paragraphs, a review with no reviewer name is by `Anonymous`, and a brand page links a few pages of its reviews in place of every one (issue [#182](https://github.com/flavioespinoza/ca-wp-to-django/issues/182)).
- The brand list shows its error and Retry when the API has not answered after 15 seconds, and Back and Forward no longer lose the keyboard's place on the page. One brand in the wrong shape no longer empties the page, an answer that is not a list is an error and not "no matches", a review with no reviewer name is linked as Anonymous, and an industry in the address may be its plain non-Latin word (issue [#184](https://github.com/flavioespinoza/ca-wp-to-django/issues/184)).
- The protected write answers `400` for a short description with nothing visible in it, such as a zero-width space, and writes nothing; text with an invisible character among visible ones, such as a family emoji or a word with a zero-width joiner, is stored as sent. Before, a zero-width space was saved and left an empty line on the card (issue [#187](https://github.com/flavioespinoza/ca-wp-to-django/issues/187)).
- `import_wp_users` makes an account for every role WordPress ships: `editor` becomes `editor`, `author` and `contributor` become `reader`. It reads the stored roles strictly, so a malformed value is rejected and never makes an `editor`. It takes a login that holds spaces, such as `mike t`, and rejects and names one that would be stored other than WordPress wrote it. One sealed test changed with the roles, the ninth recorded exception (issue [#180](https://github.com/flavioespinoza/ca-wp-to-django/issues/180)).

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

- Module 410: Server-rendered Django pages for home, brands, brand detail, review detail, and static pages ([PR #97](https://github.com/flavioespinoza/ca-wp-to-django/pull/97)).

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
