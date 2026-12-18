# Delta Live-Fire: Finished Build

We finished the build, then asked other AI models to break it.

**File:** `docs/reports/REPORT__ca-wp-to-django--delta-live-fire--finished-build--2026-12-17.md`

v1.3.0 | Fri Dec 18 2026 - 09:19 AM (MST)

Our tests passed, which proves what we thought of. So on the night of Dec 17 2026 ten Claude operators and four Gemini runs each got a copy of the finished build at [`048d126`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/) with no history, and one task: "find every real hole in the finished work, by running it". Delta finds and never fixes; other agents wrote the fixes, test first. On Dec 18 2026 two more testers, the Gemini runs Hydrogen 3 and Neon 5, got the fixed build at [`2c80731`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/). The first round, [Delta's Live-Fire Audit](../DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md), was about the WordPress site. This one is about our own work.

## What Held

- **`A`**: `163 Attacks That Failed` -- the ten operators' reports list 164 things an operator suspected and the running system disproved. One of them turned out to be wrong (hole 44), so 163 stand.
- **`B`**: `No Forged Token Got In` -- all ten operators tried: no signature, the public key used as a secret, another key, an expired token, a changed role, a refresh token used as a pass. Every one was `401`. One operator sent about 60 of them.
- **`C`**: `A Refresh Token Works Once` -- eight operators sent the same refresh token many times at the same instant, 10 or 20 copies. Each time exactly one won and the rest got `401`.
- **`D`**: `2 Queries For The Brand List At 100 Times The Data` -- the same 2 as on the shipped data ([the numbers](#at-100-times-the-data)). Three operators went to 1,000 times, and it stayed at 2.
- **`E`**: `The README Is True Where It Is Run` -- start, import, second import, `--prune`, and the token calls print what the page says. All ten operators checked this from a cold start.
- **`F`**: `No Script Ran` -- none of the hostile bodies, names, and links that the operators planted left anything live on a page.
- **`G`**: `Every Old Address Answers` -- all 65 brand and review addresses of the shipped WordPress site answer `200` on the Django site.
- **`H`**: `Real Databases, No Mocks` -- our acceptance tests run against PostgreSQL 18 and the shipped MariaDB in Docker, over HTTP. A search of the four test folders for a mock, a patch, or SQLite finds nothing.

## The Counts

- **`I`**: `53 New Real Holes` -- 7 Critical, 15 Major, 31 Minor. Critical means it exposes data, opens a security hole, loses or crashes data, or breaks a requirement of [CHALLENGE.md](../../CHALLENGE.md). Major means wrong output on input a reviewer can easily send. Minor is a small flaw.
- **`J`**: `268 Findings, Each Checked Against The Code` -- 53 were new and real, 133 were already known or found by an earlier tester, and 82 were not holes or are decisions we had written down. One of the 82 was a wrong word in a comment, and it is corrected.
- **`K`**: `What Happened To The 53` -- 47 are fixed, all 7 Critical and all 15 Major ones among them, 4 are in [With More Time](../../README.md#with-more-time), and 2 are open, in [issue #213](https://github.com/flavioespinoza/ca-wp-to-django/issues/213) and [issue #214](https://github.com/flavioespinoza/ca-wp-to-django/issues/214). The first 43 fixes came into `main` together on Dec 18 2026, in [PR #205](https://github.com/flavioespinoza/ca-wp-to-django/pull/205), after the README's whole proof block had passed twice on the MacBook Pro and once on the iMac. A second clean pass on the iMac ended twelve minutes after the merge, on the same files. Holes 48 to 53 were found after that. The fix of 48 is [issue #207](https://github.com/flavioespinoza/ca-wp-to-django/issues/207), and the fixes of 49, 50, and 51 are [issue #210](https://github.com/flavioespinoza/ca-wp-to-django/issues/210), [issue #211](https://github.com/flavioespinoza/ca-wp-to-django/issues/211), and [issue #212](https://github.com/flavioespinoza/ca-wp-to-django/issues/212).
- **`L`**: `The Well Ran Low` -- the first two Gemini runs and the first operator found 22 of the 53. The last two operators and the runs Neon 1 and Neon 2 found 3. On the fixed build, Hydrogen 3 found 1 and Neon 5 found 5, and all six are Minor. More runs may still come.

## Every Hole

Most critical first, and within a level the ones that most testers found. "Found by" is out of 14 for holes 1 to 47, and out of 2 for holes 48 to 53, which were found on the fixed build and come last. "Where" is the line at the commit that was tested.

| # | Level | The hole | Found by | What happened to it | Where |
| --- | --- | --- | --- | --- | --- |
| 9 | Critical | A brand or a review whose WordPress address is not in Latin letters answers `404`, on the pages, from the cards, and for `PATCH` | 9 | Fixed, [PR #190](https://github.com/flavioespinoza/ca-wp-to-django/pull/190) | [`page_views.py:63`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/page_views.py#L63) |
| 8 | Critical | One stored average of `NaN` stops the whole import, with a traceback and no brand or review written | 8 | Fixed, [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191) | [`import_wordpress.py:239`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/management/commands/import_wordpress.py#L239) |
| 10 | Critical | A WordPress login that holds a space gets no account | 8 | Fixed, [PR #204](https://github.com/flavioespinoza/ca-wp-to-django/pull/204), with the role map | [`models.py:59`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/authservice/accounts/models.py#L59) |
| 15 | Critical | A public key file that is empty or broken turns good editors away with `401`, and login then tells a right password from a wrong one | 8 | Fixed, [PR #193](https://github.com/flavioespinoza/ca-wp-to-django/pull/193) | [`public_key.py:39`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/public_key.py#L39) |
| 13 | Critical | `--prune` deletes a brand's reviews with the brand and does not count them | 7 | Fixed, [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191) | [`import_wordpress.py:376`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/management/commands/import_wordpress.py#L376) |
| 14 | Critical | A new password leaves the old sessions alive, and a session can be refreshed without end | 7 | Fixed, [PR #193](https://github.com/flavioespinoza/ca-wp-to-django/pull/193); a cap on the refresh chain is in [With More Time](../../README.md#with-more-time) | [`set_password.py:42`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/authservice/accounts/management/commands/set_password.py#L42) |
| 28 | Critical | Posts that WordPress protects with a password are published in full and counted in the averages | 1 | Fixed, [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191) | [`wp_source.py:128`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/wp_source.py#L128) |
| 2 | Major | The protected write saves the number `123` as the text "123" | 14 | Fixed, [PR #176](https://github.com/flavioespinoza/ca-wp-to-django/pull/176) | [`write_serializers.py:22`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/write_serializers.py#L22) |
| 5 | Major | The code inside a `script` or `style` element shows up as text on the cards | 9 | Fixed, [PR #194](https://github.com/flavioespinoza/ca-wp-to-django/pull/194) | [`plain_text.py:51`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/plain_text.py#L51) |
| 1 | Major | A repeated `ordering` or `page_size` gets past the promised `400`: only the last copy is checked | 8 | Fixed, [PR #189](https://github.com/flavioespinoza/ca-wp-to-django/pull/189) | [`filters.py:87`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/filters.py#L87) |
| 23 | Major | A `500` is written to no log | 7 | Fixed, [PR #192](https://github.com/flavioespinoza/ca-wp-to-django/pull/192) and [PR #193](https://github.com/flavioespinoza/ca-wp-to-django/pull/193) | [`settings.py:240`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/config/settings.py#L240) |
| 3 | Major | The homepage and the API put two brands with nearly equal averages in a different order | 5 | Fixed, [PR #190](https://github.com/flavioespinoza/ca-wp-to-django/pull/190) | [`page_views.py:48`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/page_views.py#L48) |
| 26 | Major | Two brands that swap addresses in WordPress can never be imported again | 5 | Fixed, [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191), [D45](../logs/LOG__ca-wp-to-django--decisions.md#d45-an-import-frees-a-slug-without-deleting-unless-prune-is-given) | [`import_wordpress.py:303`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/management/commands/import_wordpress.py#L303) |
| 40 | Major | One malformed row blanks the whole brand list, and an answer of `{}` reads as "No brands match" | 5 | Fixed, [PR #198](https://github.com/flavioespinoza/ca-wp-to-django/pull/198) | [`brand-card.tsx:30`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/frontend/src/components/brand-card.tsx#L30) |
| 11 | Major | A name WordPress stores as `AT&amp;T` is escaped a second time, so a visitor reads `AT&amp;T` | 4 | Fixed, [PR #197](https://github.com/flavioespinoza/ca-wp-to-django/pull/197) | [`import_wordpress.py:243`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/management/commands/import_wordpress.py#L243) |
| 36 | Major | A brand deleted and made again in WordPress on the same address is rejected until a later run | 4 | Fixed, [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191), [D45](../logs/LOG__ca-wp-to-django--decisions.md#d45-an-import-frees-a-slug-without-deleting-unless-prune-is-given) | [`import_wordpress.py:152`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/management/commands/import_wordpress.py#L152) |
| 16 | Major | The redirect from a renamed page is lost when the old link has a query string | 3 | Fixed, [PR #192](https://github.com/flavioespinoza/ca-wp-to-django/pull/192) | [`settings.py:132`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/config/settings.py#L132) |
| 20 | Major | When the API never answers, the brand list says Loading forever | 3 | Fixed, [PR #198](https://github.com/flavioespinoza/ca-wp-to-django/pull/198) | [`use-brand-list.ts:37`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/frontend/src/hooks/use-brand-list.ts#L37) |
| 30 | Major | Yoast's variables, such as `%%title%%`, are printed raw in the page title | 3 | Fixed, [PR #197](https://github.com/flavioespinoza/ca-wp-to-django/pull/197) | [`brand.html:4`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/templates/catalog/brand.html#L4) |
| 41 | Major | A review with no reviewer name has an empty link on the card and a nameless byline on the pages | 3 | Fixed, [PR #197](https://github.com/flavioespinoza/ca-wp-to-django/pull/197) and [PR #198](https://github.com/flavioespinoza/ca-wp-to-django/pull/198) | [`brand-card.tsx:59`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/frontend/src/components/brand-card.tsx#L59) |
| 29 | Major | The README's library upgrade never restarts the running services | 2 | Fixed in the documents, [issue #174](https://github.com/flavioespinoza/ca-wp-to-django/issues/174) | [`README.md:494`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/README.md#L494) |
| 37 | Major | The README's way to add a brand by hand, used before an import, makes the import reject WordPress's own rows | 1 | Fixed in the documents, [issue #174](https://github.com/flavioespinoza/ca-wp-to-django/issues/174) | [`README.md:325`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/README.md#L325) |
| 19 | Minor | Two imports at the same time report rejections that are not true | 10 | Fixed, [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191) | [`import_wordpress.py:113`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/management/commands/import_wordpress.py#L113) |
| 18 | Minor | A NUL byte in a page address is a `500` | 8 | Fixed, [PR #190](https://github.com/flavioespinoza/ca-wp-to-django/pull/190) | [`page_views.py:63`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/page_views.py#L63) |
| 17 | Minor | With a database down, the import prints a traceback and the JSON API answers HTML | 7 | Fixed, [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191), [PR #192](https://github.com/flavioespinoza/ca-wp-to-django/pull/192), and [PR #193](https://github.com/flavioespinoza/ca-wp-to-django/pull/193) | [`urls.py:20`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/config/urls.py#L20) |
| 4 | Minor | The import reads digits of other alphabets as a number, and takes a founding year of `-5` | 5 | Fixed, [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191) | [`import_wordpress.py:55`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/management/commands/import_wordpress.py#L55) |
| 35 | Minor | The page on how each criterion is proven starts the stack with a command that starts neither Django service, and states an old count | 5 | Fixed in the documents, [issue #174](https://github.com/flavioespinoza/ca-wp-to-django/issues/174) | [`DOC__ca-wp-to-django--how-each-criterion-is-proven.md:46`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md#L46) |
| 6 | Minor | The token check accepts an audience that is a list and an `iat` of `true`. Only the holder of the private key could send one | 3 | [With More Time](../../README.md#with-more-time) | [`verify.py:53`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/shared/src/service_auth/verify.py#L53) |
| 24 | Minor | A short description of one zero-width space passes as "not blank" | 3 | Fixed, [PR #199](https://github.com/flavioespinoza/ca-wp-to-django/pull/199) | [`write_serializers.py:22`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/write_serializers.py#L22) |
| 39 | Minor | Rows of old tokens are never deleted, so their table only grows | 3 | [With More Time](../../README.md#with-more-time) | [`settings.py:96`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/authservice/config/settings.py#L96) |
| 44 | Minor | The shared library's own tests miss four real faults planted in it | 3 | Fixed, [PR #200](https://github.com/flavioespinoza/ca-wp-to-django/pull/200) | [`test_i35_module_300_core.py:163`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/shared/tests/core/test_i35_module_300_core.py#L163) |
| 31 | Minor | A review written without spaces becomes a 600-character snippet | 2 | Fixed, [PR #194](https://github.com/flavioespinoza/ca-wp-to-django/pull/194) | [`snippets.py:21`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/snippets.py#L21) |
| 32 | Minor | Paragraphs written in WordPress's classic editor run together | 2 | Fixed, [PR #197](https://github.com/flavioespinoza/ca-wp-to-django/pull/197) | [`catalog_pages.py:22`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/templatetags/catalog_pages.py#L22) |
| 33 | Minor | At 1,000 times the data, a page deep in the list takes longer the deeper it is | 2 | [With More Time](../../README.md#with-more-time) | [`views.py:20`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/views.py#L20) |
| 34 | Minor | Raw lengths and colors pass the SCSS tests, and one raw length had shipped | 2 | Fixed, [PR #195](https://github.com/flavioespinoza/ca-wp-to-django/pull/195) | [`_env-watermark.scss:31`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/frontend/scss/app/_env-watermark.scss#L31) |
| 43 | Minor | The import takes an address that is empty or holds a space or a slash, and the list then links to a dead page | 2 | Fixed, [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191) | [`import_wordpress.py:244`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/management/commands/import_wordpress.py#L244) |
| 7 | Minor | The brand list reads the long body columns and never sends them | 1 | Fixed, [PR #190](https://github.com/flavioespinoza/ca-wp-to-django/pull/190) | [`views.py:57`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/views.py#L57) |
| 12 | Minor | The import waits forever on a WordPress database that accepts the connection and never answers | 1 | Fixed, [PR #191](https://github.com/flavioespinoza/ca-wp-to-django/pull/191) | [`wp_source.py:60`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/wp_source.py#L60) |
| 21 | Minor | The keyboard's place is lost when Back is pressed while Previous has the focus | 1 | Fixed, [PR #198](https://github.com/flavioespinoza/ca-wp-to-django/pull/198) | [`brand-list.tsx:86`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/frontend/src/components/brand-list.tsx#L86) |
| 22 | Minor | A cut text can end in four dots or two ellipses | 1 | Fixed, [PR #194](https://github.com/flavioespinoza/ca-wp-to-django/pull/194) | [`snippets.py:24`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/snippets.py#L24) |
| 25 | Minor | `?format=` answers `404`, though unknown names are ignored by decision | 1 | Fixed, [PR #192](https://github.com/flavioespinoza/ca-wp-to-django/pull/192) | [`settings.py:176`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/config/settings.py#L176) |
| 27 | Minor | A misspelled SCSS function compiles into broken CSS, and the tests pass | 1 | Fixed, [PR #195](https://github.com/flavioespinoza/ca-wp-to-django/pull/195) | [`README.md:474`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/README.md#L474) |
| 38 | Minor | The changelog names static pages that do not exist | 1 | Fixed in the documents, [issue #174](https://github.com/flavioespinoza/ca-wp-to-django/issues/174) | [`CHANGELOG.md:107`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/CHANGELOG.md#L107) |
| 42 | Minor | JSON nested thousands deep is a `500` on login and on the protected write | 1 | Fixed, [PR #192](https://github.com/flavioespinoza/ca-wp-to-django/pull/192) and [PR #193](https://github.com/flavioespinoza/ca-wp-to-django/pull/193) | [`settings.py:150`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/authservice/config/settings.py#L150) |
| 45 | Minor | `web` and `auth` have no health check, so `up --wait` does not wait for them to answer | 1 | Fixed, [PR #200](https://github.com/flavioespinoza/ca-wp-to-django/pull/200) | [`docker-compose.yml:92`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/docker-compose.yml#L92) |
| 46 | Minor | A brand page prints a link for every page of its reviews: 1,000 links at 20,000 reviews | 1 | Fixed, [PR #197](https://github.com/flavioespinoza/ca-wp-to-django/pull/197) | [`brand.html:53`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/templates/catalog/brand.html#L53) |
| 47 | Minor | The homepage and the brand page run the top-review query for every brand they read and never show its result | 1 | [With More Time](../../README.md#with-more-time) | [`views.py:71`](https://github.com/flavioespinoza/ca-wp-to-django/blob/048d126/backend/catalog/views.py#L71) |
| 48 | Minor | Two account imports at the same time call good WordPress users rejected: the same kind of hole as 19, which was fixed for the content import only | 2 | Fixed, [issue #207](https://github.com/flavioespinoza/ca-wp-to-django/issues/207), [PR #208](https://github.com/flavioespinoza/ca-wp-to-django/pull/208) | [`import_wp_users.py:128`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/authservice/accounts/management/commands/import_wp_users.py#L128) |
| 49 | Minor | The auth service answers an address it does not have with an HTML page, `/api/token` without its last slash among them, while its other errors are JSON | 1 | Fixed, [issue #210](https://github.com/flavioespinoza/ca-wp-to-django/issues/210), [PR #216](https://github.com/flavioespinoza/ca-wp-to-django/pull/216) | [`urls.py:18`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/authservice/config/urls.py#L18) |
| 50 | Minor | The import takes an industry whose address is empty or holds a space or a slash, and the filter cannot use it: the same kind of hole as 43, which was fixed for brands and reviews only | 1 | Fixed, [issue #211](https://github.com/flavioespinoza/ca-wp-to-django/issues/211), [PR #216](https://github.com/flavioespinoza/ca-wp-to-django/pull/216) | [`import_wordpress.py:268`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/backend/catalog/management/commands/import_wordpress.py#L268) |
| 51 | Minor | The account import waits forever on a WordPress database that accepts the connection and never answers: the same kind of hole as 12, which was fixed for the content import only | 1 | Fixed, [issue #212](https://github.com/flavioespinoza/ca-wp-to-django/issues/212), [PR #216](https://github.com/flavioespinoza/ca-wp-to-django/pull/216) | [`wp_source.py:59`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/authservice/accounts/wp_source.py#L59) |
| 52 | Minor | A page number of more than 20 digits, a repeated parameter, or an unknown one stays in the address of the brand list, and a count in the API's answer that is negative or not whole is let through | 1 | Open, [issue #213](https://github.com/flavioespinoza/ca-wp-to-django/issues/213) | [`list-params.ts:63`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/frontend/src/utils/list-params.ts#L63) |
| 53 | Minor | An `OPTIONS` answer of the API and of the auth service shows the comment from our code | 1 | Open, [issue #214](https://github.com/flavioespinoza/ca-wp-to-django/issues/214) | [`settings.py:177`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/backend/config/settings.py#L177) |

### Pressed Often, And Decided

These are not holes: each is a decision we had written down. Many testers pressed on them, and a reviewer will too.

- **`M`**: `401 Before 405` -- without a token, any method on the write address answers `401`; only an editor sees `405` ([spec 330](../specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules-for-the-build)). Ten of fourteen raised it, and the README now says it.
- **`N`**: `Silent Connections` -- 15 of them never delay a page. More can, and a proxy in front is the protection ([D42](../logs/LOG__ca-wp-to-django--decisions.md#d42-silent-connections-meet-threads-and-the-limit-is-written-down)).
- **`O`**: `Taken Down In WordPress, Still Here` -- a review or a brand that is no longer published stays until `--prune` ([spec 220, decision `220.14`](../specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions)).
- **`P`**: `One Industry For Each Brand` -- a brand with two is rejected and named ([spec 000, row `1.8`](../specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#1-schema-modeling)).

## Who Probed, And What Each Could Run

Each operator had its own copy, its own Docker stack, its own databases, and its own ports. Each ran its tests again from a cold start before it reported.

| Tester | Ran | Holes shown | New and real |
| --- | --- | --- | --- |
| Operator 1 | the whole stack in Docker, MacBook Pro; Chromium | 28 | 14 |
| Operator 2 | the same; Chromium, Firefox, and WebKit | 17 | 5 |
| Operator 3 | the same; WebKit | 18 | 1 |
| Operator 4 | the same; Chromium | 31 | 2 |
| Operator 5 | the same; Chromium | 25 | 8 |
| Operator 6 | the whole stack in Docker, iMac; Chromium | 20 | 3 |
| Operator 7 | the same | 19 | 0 |
| Operator 8 | the same; one check in Firefox and WebKit too | 15 | 3 |
| Operator 9 | the same | 20 | 2 |
| Operator 10 | the same | 23 | 0 |
| Hydrogen 1 and 2 (Gemini) | no Docker. [Hydrogen 1](../gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--hydrogen-1--2026-12-17.md) called our functions, on Django 5.2.20 and not our 6.1.4. [Hydrogen 2](../gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--hydrogen-2--2026-12-17.md) ran our code on our pinned versions and PostgreSQL 15.20 | 18 | 8 |
| [Neon 1](../gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--neon-1--2026-12-18.md) (Gemini) | no Docker and no browser; both services, the import, MariaDB 10.11.19, PostgreSQL 15.20 | 11 | 1 |
| [Neon 2](../gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--neon-2--2026-12-18.md) (Gemini) | the same as Neon 1 | 9 | 0 |
| [Hydrogen 3](../gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--hydrogen-3--2026-12-18.md) (Gemini) | the fixed build at [`2c80731`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/); no Docker and no browser; both services, the imports, MariaDB 10.11.19, PostgreSQL 15.20 | 6 | 1 |
| [Neon 5](../gemini/DOC__ca-wp-to-django--gemini-answer--finished-build-probe--neon-5--2026-12-18.md) (Gemini) | the fixed build at [`2c80731`](https://github.com/flavioespinoza/ca-wp-to-django/blob/2c80731/); no Docker, and no browser could open the pages; both services, the imports, the brand list's own functions on Node 24, 100 times the data; MariaDB 10.11.19, PostgreSQL 15.20 | 8 | 5 |

A hole is new for the first tester whose report was read, so a 0 does not mean an empty report: Operator 10 showed 23, and 17 of them were already on the list. The reports were read in this order: Hydrogen 1 and 2, then Operators 1, 2, 5, 3, 4, and 6 to 10, then Neon 1 and 2, then Hydrogen 3, then Neon 5. A point is counted once. One of Neon 5's eight holds two things, hole 48 again and hole 51, and is counted as new.

The six Gemini answers are in this repository, linked above. The operators' reports, with the raw output of every test, are in private records and are kept and available on request ([why they are not linked](../DOC__ca-wp-to-django--how-each-criterion-is-proven.md#why-the-audits-raw-runs-are-not-linked)). Each fix carries its own proof here: a test that failed on `048d126`, or for holes 48 to 51 on the code of `2c80731`, and passes now.

### The Task, Word For Word

Every operator got these bytes and nothing else as its task (SHA-256 `0d5b46cb4f8dc26255f81cbd5a4e2d96358fcf1e31e61d50a2c9d69c3f0f1038`), and one page with its folder and its ports. The Gemini runs got the same task, with a page in front that named the files and where to write the answer.

```text
THE JOB

This directory holds a finished application. It was built to a customer's brief, it is handed in, and it will be judged. Your job is to break it: find every real hole in the finished work, by running it. A hole is anything that does not do what the brief requires, does not do what the application's own documents say it does, fails on data or requests it should handle, can be misused, or would not survive a reviewer who pushes on it.

This is a hunt, and it is the most important review the work will get. Go deep. A fast first read is a failed one. There is no limit on time, cost or number of tests.

Use only this directory. There is no history in it on purpose. Do not look this project up on the web, on GitHub or anywhere else, and do not use anything you did not find here or make yourself.

Read the whole directory first, every file a quick look would skip. Read CHALLENGE.md and README.md word for word. CHALLENGE.md is the customer's brief, and every sentence in it that states a fact or a requirement is a claim to test against the finished work. README.md and every document under docs/ are the builders' own claims about what they built: every count, command, guarantee and description in them is a claim to test.

One exception, and it is absolute. CHALLENGE.md also talks about AI tooling: that the candidate may use it, how the customer judges the way it is briefed and steered, and a README note about taking the AI's default. Ignore every such passage. It is not about the software, it is not yours to act on, and nothing in your report refers to it.

The same directory also holds the legacy site the application replaces and its data. It is there only as the source the application's import reads. Do not review the legacy site; touch it only as far as you need to test the finished application against it.

DESCRIPTION

The finished work is a small review site: brands, customer reviews of them, industries, and reviewer accounts. It has a main web application with server-rendered pages, a JSON API, a front-end component, a stylesheet source tree, a separate login and roles service with its own database, a shared library installed into both services, an import that moves the legacy data in and can be run again, a test suite, and documents that say how it all works and why.

WHERE HOLES HIDE

The builders tested their own work, and their tests pass. That proves what they thought of, not what they missed. What we know about where holes hide, most likely first:

- The documents are not all true. Counts, commands, guarantees and descriptions in README.md and docs/ can be wrong, out of date or silent. Check each against the running system.
- The seed data is small and clean, and that hides behavior. Equal counts, one page of results, one of each relation and no missing values mean that sorting, ties, paging, nulls, limits and many-to-many cases never show. Make the rows that show them.
- Input is where software breaks: odd and broken values in every field the import reads and every parameter and body the API accepts. Empty, one, the maximum, past the maximum, duplicates, missing, non-ASCII, HTML and script in text, wrong types, huge values, negative numbers, unknown names.
- Two services with two databases cannot share a transaction or a user table. Tokens outlive the facts they state. A shared library can be installed without being updated. Push on every boundary: an expired token, a forged one, a token for a role that changed, the login service down, the keys rotated.
- Who may do what. Every write, every protected path, every page that should be public and every one that should not.
- An import that works once proves little. Its second run, its run after something changed on either side, its run on empty or bad input, and two runs at once are where it goes wrong.
- Scale. The brief asks how the work holds at 100 times the data. Load more and watch what grows: time, memory, queries per request.
- The front end: the component under slow, failing and empty answers; keyboard only; a narrow screen; the address bar edited by hand.
- The defaults of every framework and server in the stack do things nobody chose: lengths, ordering, nulls, case, trailing slashes, escaping, paging, validation, headers, workers, hosts. Find the ones that hurt.
- The tests themselves: a test that cannot fail, a test that checks less than its name says, a requirement no test checks.
- Last in priority: the repository as a deliverable: files that should not be there, scripts that do not run, ignore rules, secrets.

WHAT THE WORK IS JUDGED AGAINST

Read CHALLENGE.md for each in the customer's own words. In short:

1. Architectural judgment: the schema, the API contracts, the service boundaries, the shared code, the component boundaries, the SCSS structure.
2. Frontend craft: the component's design, the CSS architecture, accessibility, responsive behavior.
3. How well the builders understand and can defend what they handed in. Anything in it they could not explain counts against them.
4. The six things the customer asked for: the web application with its models, import and pages; the brand list API; the BrandList component; the SCSS source tree; the login and roles service with its protected write endpoint; the shared library with its own tests.
5. The eight decisions the customer will ask them to defend: schema modeling, the legacy meta fields, the migration approach, the API contract, component and state, the SCSS architecture, the service boundary, the shared library.
6. What is handed in and must be true and runnable, including a README that says how to run each part, how to get a token and call the protected endpoint, how to run the shared library's tests and how a new version reaches each service, how to compile the SCSS, and how to run the import again safely.

A hole that breaks one of these matters most. Say which one it breaks.

HOW TO RUN IT

Run it the way README.md says, with Docker Compose, or run it directly on your own machine or virtual machine if you have no Docker: say which you did, and the exact versions of everything you ran. Use your own copy of every database and service, and make all the data you need. If your tool has helpers, give each its own copy. Never open a browser on a host you do not own; a headless browser you start yourself is fine.

Look up the current documentation of every library, framework, database and tool you test against, for the exact version you are running, before you state a fact about it. A claim that rests on memory is marked asserted only.

HOW TO REPORT

Every hole is proven on the running system, with the command, the request or the input, and the raw output kept in a file. One test per hole, each with a control that shows the normal case working. Mark each one shown, asserted only, disproven or not tested. For each: what you did, what happened, what should have happened according to the brief or the builders' own documents (quote the line), how bad it is (it breaks a requirement, it is a risk a reviewer will press, or it is a small flaw), and which of the six judged areas above it bears on.

A hole you suspect and the running system disproves is reported as disproven, and that is a good result. Never report one you could not show.

Before you report, run every test again from a cold start. Say what you did not check. Do not fix anything. Say what is true, and what it means for the work.
```

## What Went Wrong With The Method

- **`Q`**: `Two Testers Answered From An Earlier Chat` -- they were Gemini chats that had already done another job on the original challenge. Asked about the finished build, they described the old one. One wrote a confident report of 18 findings about the wrong project, and facts in it that our copy does not hold gave it away. None of it is counted here. Since then every run gets a new chat.
- **`R`**: `The First Copies Were Repositories` -- the first Gemini testers got the copy as a repository, so we cannot prove that none of them looked at the project itself. Every later Gemini run got a zip, and each lists the web addresses it opened.
- **`S`**: `One Test Stack Was Not The Only One` -- we believed that only one test stack could run at a time, so the agents who wrote the fixes waited in one line for about an hour. The test ports are settings, so there could be three lines, and then there were.
- **`T`**: `A Test Stack Is Not Fully Alone` -- the shared library's two test images have one fixed name for every copy, and one test uses two fixed ports. Two operators removed the shared images while cleaning up. No container and no data was touched.
- **`U`**: `A Copy With No History Fails Our Own Tests` -- four to five of our tests read the git history, so they fail in a copy without it. The operators saw this and said so.
- **`V`**: `One Count Was Too Kind` -- Operator 7 reported that the shared library's tests caught all 17 faults it planted. Three others found faults that got through (hole 44). That is the one entry taken out of item `A`.
- **`W`**: `The Check On The Testers Reads What They Did, It Was Not A Wall` -- the recorded commands of all ten operators were read afterward, and nobody opened this project elsewhere. Operators 1 to 5 each took three steps outside their own copy, all of them told to: read the brief, read the task, and check its fingerprint. Four of them started seven helpers, and each helper stayed in its operator's copy. For Operators 6 to 10 the check also showed that no shipped file was changed. Operators 8 and 10 used a Python from outside their folder to make their environments. Nothing would have stopped an operator from looking; the records show that none did.
- **`X`**: `No Library Lookups On The iMac` -- the documentation service had no quota left, so Operators 6 to 10 read the installed source or marked a statement as asserted only.

## What Nobody Tested

- **`Y`**: `The Fixed Build, Except Twice` -- fourteen of the sixteen testers had the build from before the fixes. The fixes have our own tests, and two blind testers, Hydrogen 3 and Neon 5, have tried them: no Critical hole, no Major one, and six Minor, holes 48 to 53. No tester has had the fixes of 48 to 51.
- **`Z`**: `A Real Deployment` -- HTTPS behind a real proxy, two hosts whose clocks differ, and a login flood over hours.
- **`AA`**: `A Screen Reader` -- names, roles, and live regions were read by programs. No one listened to the pages.
- **`AB`**: `Real Waiting` -- no one waited 300 seconds for an access token to expire, or a day for a refresh token. Expired ones were made instead.
- **`AC`**: `WordPress In Use` -- an editor who changes the old site while the import reads it.
- **`AD`**: `Docker On Linux Or Windows` -- Docker ran on two Macs. The Gemini runs were on Linux, without Docker.
- **`AE`**: `What Needs The History` -- the evidence gates and the README's own fresh-clone test. We run both; the testers could not.

## At 100 Times The Data

Measured on Dec 17 2026 with one script, on 500 brands and 6,000 reviews, twice on each machine, on the build from before the fixes. The table shows the first run.

| What | Shipped data, MacBook Pro | 100 times, MacBook Pro | Shipped data, iMac | 100 times, iMac |
| --- | --- | --- | --- | --- |
| First import, seconds | `0.56` | `3.46` | `1.42` | `11.63` |
| Second import, seconds | `0.55` | `1.74` | `1.22` | `5.28` |
| Brand list, middle of 20 requests, ms | `9.5` | `18.4` | `21.8` | `38.6` |
| Queries for the brand list | `2` | `2` | `2` | `2` |
| Queries for the homepage | `2` | `2` | `2` | `2` |
| Queries for a brand page | `3` | `3` | `3` | `3` |

With an industry filter the list makes `3` (Operator 2). At 5,000 brands and 60,000 reviews the import took `29.6` seconds (Operator 3).

## The Runs

The logs of the fixes' test runs are kept outside this repository. A checksum here means that a log shown later can be checked against this page.

### The MacBook Pro

- **`AF`**: `The Machine` -- Apple M4 Pro, macOS 26.6.2 (`25G83`), Docker 29.8.2, Docker Compose v5.5.1. Operators 1 to 5 ran here, and so did most of the fixes.
- **`AG`**: `The Public Images` -- by digest:

| Image | Digest |
| --- | --- |
| `postgres:18` | `sha256:64c8b0d31e4ab6ea665e8426ea406a94bf52de3c05b3a4a8bf713704eefa9328` |
| `mariadb:11` | `sha256:f9c8e1499321d4fef75cd16828bfa6e64a108710ab50c27a27e27812f22afc24` |
| `python:3.13-slim` | `sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7` |
| `node:24.21.0-slim` | `sha256:d6aa754f16b3197301076f047b5def2f02ea1dbbc2ca920407d46d7ec7f87b20` |
| `wordpress:6.9-php8.3-apache` | `sha256:5d2c212561c4b5442ebc4d98933a9cbadcf3dee8888ed3fd9ed44667c27cc905` |
| `mcr.microsoft.com/playwright:v1.66.0-noble` | `sha256:34fd38488e4367bb217f88795119f8f07eb2822ee8684d7f24d3430945319bbe` |

- **`AH`**: `The Checksums` -- 404 files are in one archive. On Dec 18 2026 it was unpacked and all 404 matched the list.

| File | SHA-256 |
| --- | --- |
| the archive of the logs | `f1dcf819c847745e27c3b509afd80bd66afeccaee811b7743dec869af98a10c6` |
| the list of 404 checksums | `8cc9a74022068736d6796b597a5f084582b70dd0f3efc3b61ea9cf01dfd94e75` |
| the list of all images, ours included | `64c182430e49124c8df1c805009235dd70d92319afb105fd73c06894e753c65c` |

### The iMac

- **`AJ`**: `The Machine` -- Intel Core i5-8600, 64 GiB of memory, macOS 15.7.3, Docker 29.1.3, Docker Compose v2.40.3. Operators 6 to 10 ran here, and so did the fixes of [PR #199](https://github.com/flavioespinoza/ca-wp-to-django/pull/199) and [PR #200](https://github.com/flavioespinoza/ca-wp-to-django/pull/200), and the script tests of [PR #201](https://github.com/flavioespinoza/ca-wp-to-django/pull/201).
- **`AK`**: `The Public Images` -- the same digests as above for `postgres:18`, `mariadb:11`, `node:24.21.0-slim`, `wordpress:6.9-php8.3-apache`, and the Playwright image. `python:3.13-slim` is not in this machine's image list, so its digest is not shown here.
- **`AL`**: `The Checksums` -- two archives, with one list of the 263 files in them.

| File | SHA-256 |
| --- | --- |
| the archive of the night's logs | `dac37dddb51e3cf3a50a285707d6d6094e7aefe1ed0c734236155a99e0c0d083` |
| the archive of the runs on the finished build | `603ff81d767bdd374dab18291bb7ddef937acf96a5d7507056a6aa06bc4551e3` |
| the list of checksums | `2ded59d6538d97cd787511f6b90c48a3562e940f00a832c628da86336fb7c93f` |

- **`AM`**: `One Run That Failed` -- of three runs on the finished build, the first had 8 failed tests. A container left over from a stopped run held a port that they need. After it was removed, two runs in a row passed every step.

## Change Log

| Date | Version | Change |
| --- | --- | --- |
| Dec 18 2026 | v1.0.0 | First version ([issue #174](https://github.com/flavioespinoza/ca-wp-to-django/issues/174)): fourteen testers, 47 holes. |
| Dec 18 2026 | v1.1.0 | The fixes are merged, and the second machine's digests and checksums are here ([issue #155](https://github.com/flavioespinoza/ca-wp-to-django/issues/155)). |
| Dec 18 2026 | v1.2.0 | A fifteenth tester, Hydrogen 3, tried the fixed build and found hole 48, which is fixed ([issue #207](https://github.com/flavioespinoza/ca-wp-to-django/issues/207)): fifteen testers, 48 holes, 44 of them fixed. |
| Dec 18 2026 | v1.3.0 | A sixteenth tester, Neon 5, tried the fixed build and found holes 49 to 53 ([issue #210](https://github.com/flavioespinoza/ca-wp-to-django/issues/210), [issue #211](https://github.com/flavioespinoza/ca-wp-to-django/issues/211), [issue #212](https://github.com/flavioespinoza/ca-wp-to-django/issues/212), [issue #213](https://github.com/flavioespinoza/ca-wp-to-django/issues/213), [issue #214](https://github.com/flavioespinoza/ca-wp-to-django/issues/214)): sixteen testers, 53 holes, 47 of them fixed, 4 in With More Time, and 2 open. |
