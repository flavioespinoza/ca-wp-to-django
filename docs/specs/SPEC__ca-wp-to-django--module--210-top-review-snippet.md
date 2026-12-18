# SPEC: Module -- 210 Top Review Snippet

**File:** `docs/specs/SPEC__ca-wp-to-django--module--210-top-review-snippet.md`

v5 | Thu Dec 17 2026 - 11:12 PM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 13 2026
**See-Also:** `SPEC__ca-wp-to-django--architecture--000-canonical.md`, `SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md`

---

## Summary

Each row of `GET /api/brands/` gains `top_review`: the one review that stands for the brand on its card, with a short plain-text snippet. `CHALLENGE.md` line 56 says "you decide what 'top' means and document it". The rule is the one proposed in the audit: the newest detailed review, with a fixed chain of tie-breakers so the same review is picked every time. On the shipped data every review was created within 99 seconds and no two share a date, so the filter and the tie-breakers never show; this spec proves each one with planted rows.

## Goals

- **`A`**: `One Review Per Brand, Always The Same One` -- the pick is a total order: two reads, or a fresh import, give the same review ([finding `Y`][f-y]).
- **`B`**: `Every Step Of The Rule Proved` -- the 200-character filter, its fallback, and each of the five tie-breakers has its own criterion.
- **`C`**: `A Snippet A Card Can Print` -- plain text, at most 24 words and at most 240 characters, cut in one place for the API and the pages.
- **`D`**: `The Numbers Stay Right` -- adding the top review does not change a brand's average or count ([finding `Z`][f-z]).

## Non-Goals

- **`A`**: `Changing The Rule` -- what "top" means is the company's policy. This build proposes the rule and builds it; it does not reach production until the company's leadership signs off, and the README says so ([the audit, leadership policy ownership][top-b]).
- **`B`**: `Helpfulness Votes` -- the data has none; the rule uses only what a review holds.
- **`C`**: `Unpublished Reviews` -- every review in the database is published ([module spec 200, Non-Goals][s200-nongoals], item `E`), so the rule's "published only" holds without a check.
- **`D`**: `Showing The Snippet` -- the card that prints it is module `420`.

## Decisions

| Decision | Value |
|----------|-------|
| `210.1` The rule | Among a brand's reviews, take those that are detailed; if none is, take all of them. From that set, pick the first in the order of decision `210.3`. A brand with no reviews has no top review. Reason: [the definition][top-d], [spec 000, row `4.6`][s000-4]. |
| `210.2` Detailed | A review is detailed when its `body_text`, with spaces trimmed from both ends, is at least 200 characters long. Exactly 200 counts. The length is counted on the plain text, never on the HTML. Reason: [the definition, step one][top-d1]. |
| `210.3` The order | Publish date, newest first; then length of the trimmed plain text, longest first; then rating, highest first; then title, A to Z; then reviewer name, A to Z; then record id, lowest first. Reason: [the definition, step two][top-d2], [finding `W`][f-w]. |
| `210.4` The field | Each row gains `top_review`: null, or an object with exactly `title`, `snippet`, `rating`, `reviewer_name`, `published_at`, and `slug`. `rating` is a JSON whole number. `published_at` is an ISO 8601 time in UTC. Reason: [spec 000, row `4.5`][s000-4], [finding `AC`][f-ac]. |
| `210.5` The snippet | The first 24 words of `body_text`, joined by single spaces, and at most 240 characters, the `…` included: ten characters for each word, because a script that puts no spaces between words, such as Chinese or Japanese, makes a whole review one word. When the text is cut by either limit, every period, `…`, and space at the end of what is kept (`end. ...`, `e.g.`, `wait…`) is stripped before appending the single `…` character, so a cut snippet never ends in four dots or two ellipses; otherwise it is the whole text with its punctuation intact. One function does the cut, and every page that shows a review excerpt uses it. Reason: [the definition, snippet text][top-d4], [finding `AC`][f-ac], [D27][d27], [issue #181](https://github.com/flavioespinoza/ca-wp-to-django/issues/181). |
| `210.6` Computed with the page | The pick is made in the database, in the query that fetches the page or in one more query, never one query per brand. It is made without joining the reviews a second time, so the average and the count are untouched. Reason: [finding `Y`][f-y], [finding `Z`][f-z]. |
| `210.7` A to Z | Titles and names are ordered by the database's own collation. The order matters only when date, length, and rating are all equal, and the record id still settles what is left. Reason: [finding `W`][f-w]. |
| `210.8` Module spec 200 is amended | Its row rule now reads "these six keys, plus `top_review`, and no other", so its sealed test for the row's keys still passes when this module is built. Reason: [module spec 200, decisions][s200-decisions]. |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### Contract

- **`A`**: `Always There` -- every row of `GET /api/brands/` MUST hold the key `top_review`. It MUST be null when the brand has no reviews, and MUST NOT be an empty object.
- **`B`**: `Its Own Brand` -- a row's top review MUST be a review of that row's brand.
- **`C`**: `The Six Keys` -- a top review MUST hold exactly the keys of decision `210.4`. It MUST NOT hold the body, a WordPress id, or the location.
- **`D`**: `The Snippet` -- MUST hold no HTML tag, MUST be cut from `body_text`, and MUST follow decision `210.5`.
- **`E`**: `Nothing Else Moves` -- the envelope, the other seven keys of a row, the sorts, the filter, and the paging of module 200 MUST answer as before.

### One Row, With Its Top Review

```txt
{
  "name": "Acme Insurance Co.",
  "slug": "acme-insurance",
  "industry": {"name": "Insurance", "slug": "insurance"},
  "average_rating": 3.9,
  "review_count": 12,
  "short_description": "Acme Insurance is a long-running general-lines insurer ...",
  "top_review": {
    "title": "Fine but nothing special",
    "snippet": "I've had Acme for three years. Never filed a claim. Premium is on the higher side of fair. App works. Agent is responsive enough.…",
    "rating": 4,
    "reviewer_name": "David L.",
    "published_at": "2026-05-19T20:29:31Z",
    "slug": "fine-but-nothing-special"
  }
}
```

### Option B

Option A is what the decisions say. Option B is taken only if A fails in the build, and taking it is written in the evidence file with what failed.

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| Counting a review's length (decision `210.2`) | counted in the query, on the trimmed plain text | one stored column holding that length, filled whenever a review is saved or imported | the query cannot count the trimmed length, or the count makes the list slow |
| Picking the review (decision `210.6`) | inside the query that fetches the page | one more query for the brands of the page, never one per brand | the pick cannot sit in that query without changing the average or the count |
| A to Z (decision `210.7`) | the database's own collation | one collation named in the query | two machines order the same titles differently |

### Files

```txt
backend/
  catalog/
    snippets.py            the one function that cuts 24 words, 240 characters at most
    views.py               the pick added to the list query
    serializers.py         top_review added to the row
  tests/acceptance/test_i37_module_210.py
docs/evidence/             the evidence file for this module's build
```

### Rules For The Build

The rules of [module spec 200][s200-rules] hold here unchanged, with the eight of module spec 100 they carry. These are added.

- **`A`**: `Planted Rows Only` -- every test plants its own reviews. No test MAY lean on the shipped data, where no tie exists.
- **`B`**: `No New Package, No New Column` -- this module adds neither. If the build finds it needs one, it stops and reports.
- **`C`**: `Earlier Modules Stay Green` -- the sealed tests of modules 100 and 200 MUST still pass, unchanged.
- **`D`**: `Option B Is Reported` -- taking any Option B is written in the evidence file, with what failed.

## Acceptance Criteria

Each Given starts from an empty catalog and plants one brand unless it says otherwise. "Long" means a plain text of 250 characters; "short" means 150. Unless a Given says otherwise, reviews differ in date and are alike in everything the rule does not test.

- **`I37-AC1`**: Given a brand with no reviews, When the list is read, Then its row has the key `top_review` and the value is null. Planted fault: the key is left out when there is no review. Prior proof: finding `Y` (run 4 F56; run 5 F43; run 6 F14; run 9 B15, B17 in part).
- **`I37-AC2`**: Given a brand with one review, When the list is read, Then `top_review` has exactly the keys `title`, `snippet`, `rating`, `reviewer_name`, `published_at`, and `slug`; `rating` is a JSON whole number; and `published_at` ends in `Z`. Planted fault: the whole review is serialized, body and all. Prior proof: finding `AC` (run 4 F57; run 5 F08; run 6 F30 in part; run 7 S28).
- **`I37-AC3`**: Given a brand with one review, When the list is read, Then its row has exactly eight keys: the seven of module 200 and `top_review`. Planted fault: the row also carries the review's id. Prior proof: finding `AB` (run 4 F52; run 9 B11).
- **`I37-AC4`**: Given two long reviews, the older rated 5 and the newer rated 2, When the list is read, Then the top review is the newer one. Planted fault: the highest rating is picked first. Prior proof: finding `Y` (run 4 F56; run 5 F43; run 6 F14; run 9 B15, B17 in part).
- **`I37-AC5`**: Given an older long review and a newer short review, When the list is read, Then the top review is the older, long one. Planted fault: the 200-character filter is left out. Prior proof: none.
- **`I37-AC6`**: Given an older review of exactly 200 characters and a newer review of 199, When the list is read, Then the top review is the older one. Planted fault: the filter asks for more than 200 characters. Prior proof: none.
- **`I37-AC7`**: Given two short reviews, When the list is read, Then the top review is the newer one and is not null. Planted fault: with no detailed review the answer is null. Prior proof: none.
- **`I37-AC8`**: Given an older long review, and a newer review whose plain text is short but whose HTML is 400 characters long, When the list is read, Then the top review is the older one. Planted fault: the length is counted on `body_html`. Prior proof: none.
- **`I37-AC9`**: Given an older long review, and a newer review whose plain text is 180 characters followed by 30 spaces, When the list is read, Then the top review is the older one. Planted fault: the length is counted without trimming. Prior proof: none.
- **`I37-AC10`**: Given two reviews with the same date, one of 300 characters rated 2 and one of 250 characters rated 5, When the list is read, Then the top review is the one of 300 characters. Planted fault: a tie on date is broken by rating before length. Prior proof: none.
- **`I37-AC11`**: Given two long reviews with the same date and the same length, the one with the higher id rated 5 and the other rated 3, When the list is read, Then the top review is the one rated 5. Planted fault: the rating step is left out, so the lower id wins. Prior proof: none.
- **`I37-AC12`**: Given two long reviews alike in date, length, and rating, the one with the higher id titled "Apple" and the other titled "Banana", When the list is read, Then the top review is "Apple". Planted fault: the title step is left out. Prior proof: none.
- **`I37-AC13`**: Given two long reviews alike in date, length, rating, and title, the one with the higher id by "Anna R." and the other by "Mike T.", When the list is read, Then the top review is the one by "Anna R.". Planted fault: the reviewer name step is left out. Prior proof: none.
- **`I37-AC14`**: Given two long reviews alike in everything the rule reads, loaded with the higher id first, When the list is read twice, Then both answers pick the review with the lower id. Planted fault: the id step is left out. Prior proof: finding `W` (run 4 F54a; run 5 F42; run 6 F28 in part; run 9 B10 in part).
- **`I37-AC15`**: Given a review whose plain text is 30 words, When the list is read, Then the snippet is its first 24 words joined by single spaces and ends with `…`. Planted fault: the whole text is returned. Prior proof: finding `AC` (run 4 F57; run 5 F08; run 6 F30 in part; run 7 S28).
- **`I37-AC16`**: Given a review whose plain text is 10 words, When the list is read, Then the snippet is those 10 words and holds no `…`. Planted fault: the `…` is always added. Prior proof: none.
- **`I37-AC17`**: Given a review whose `body_html` wraps its words in `p` and `strong` tags, When the list is read, Then the snippet holds no `<` character. Planted fault: the snippet is cut from `body_html`. Prior proof: finding `AC` (run 4 F57; run 5 F08; run 6 F30 in part; run 7 S28).
- **`I37-AC18`**: Given three brands, each with two reviews of its own, When the list is read, Then each row's top review is one of that brand's own reviews. Planted fault: the pick is not tied to the row's brand, so every row gets the same review. Prior proof: finding `Y` (run 4 F56; run 5 F43; run 6 F14; run 9 B15, B17 in part).
- **`I37-AC19`**: Given a brand whose twelve reviews add up to 47, When the list is read, Then `review_count` is `12`, `average_rating` is `3.9`, and `top_review` is not null. Planted fault: the top review is fetched by joining the reviews a second time, which multiplies the count. Prior proof: finding `Z` (run 9 B01, B02, B05).

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 29 |
| `runtime_seconds_max` | 150 |

- **`A`**: `Where The Numbers Come From` -- 19 criteria, with half again as headroom, rounded up, gives 29 tests. The run time is an estimate, not a measurement: 5 seconds a test, for tests that plant rows with two commands in the `web` container and read the answer over HTTP, is 145 seconds, rounded up to the next 30. Only module 100 has been timed, at about 1.8 seconds a test. Both numbers are tuned in a new version of this spec after this module is built. Reason: [D36](https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget).

## Not Proven

- **`A`**: `Queries Per Request` -- decision `210.6` cannot be seen from outside. The build shows the SQL for one request with three brands and one with thirty, in the evidence file, to show the count of queries does not grow.
- **`B`**: `One Part Of A Prior Proof` -- the audit says the recorded SQL length of run 9 B15 cannot be reproduced and must not be cited ([Open Items][open-items], item `A`). If that probe comes back, that part is not ported.
- **`C`**: `A To Z In Every Language` -- `I37-AC12` and `I37-AC13` use plain English words. How the database's collation orders accents or capitals is not tested.
- **`D`**: `The Shipped Data` -- on the 60 seeded reviews the rule picks the review seeded last for each brand, and no criterion here reads that data. The import module shows the endpoint on real rows.
- **`E`**: `Is This The Right Rule` -- the criteria show the build follows the rule. Whether the newest detailed review is the right one to feature is the company's call.
- **`F`**: `Speed At Scale` -- nothing here measures the pick with many reviews per brand.

## Alternatives Considered

- **`A`**: `Highest Rated` -- rejected in the audit: it gives three to five tied reviews per brand at rating 5, and it always pins a five-star review on a low-rated brand ([finding `Y`][f-y]).
- **`B`**: `A Stored Length Column` -- rejected: the length can be counted in the query, and a stored copy is one more value that can go stale.
- **`C`**: `Cut The Snippet In The Template And In The Serializer` -- rejected: two cuts drift. Decision `210.5` keeps one.
- **`D`**: `A Whole-Body Snippet` -- rejected: the old site trimmed review cards to 24 words, and a card has room for no more.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 13 2026 | v1 | Initial draft: the rule restated as eight decisions, nineteen criteria with planted faults and prior proofs; module spec 200 amended so a row may carry `top_review`. |
| Dec 13 2026 | v2 | The one unresolved question is closed: the lead approved one snippet function for the API and the pages (D27, decision `210.5`). An Option B section names three fallbacks (D25). Status is Active. No criterion changed. |
| Dec 13 2026 | v3 | Added the Budget section the spec method page now requires (item `g1`, D36): at most 29 tests, and at most 150 seconds for one green run. The run time is an estimate until this module is built. No decision and no criterion changed. |
| Dec 16 2026 | v4 | A row now holds eight keys, not seven: the seven of module 200, which includes `headquarters` since issue #139, and `top_review` (`I37-AC3`). No other criterion and no budget number changed. |
| Dec 17 2026 | v5 | Decision `210.5`: a snippet is at most 240 characters as well as 24 words, and a cut text loses every period, `…`, and space at its end before the one `…` ([issue #181](https://github.com/flavioespinoza/ca-wp-to-django/issues/181)). No criterion and no budget number changed. |

[s000-4]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--architecture--000-canonical.md#4-api-contract
[s200-nongoals]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#non-goals
[s200-decisions]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
[s200-rules]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#rules-for-the-build
[open-items]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#open-items
[top-b]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-b
[top-d]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d
[top-d1]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d1
[top-d2]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d2
[top-d4]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d4
[f-w]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-w
[f-y]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-y
[f-z]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-z
[d27]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d27-one-function-cuts-text-to-words
[f-ac]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ac
