# What We Caught In The Old Site

**File:** `docs/DOC__ca-wp-to-django--what-we-caught-in-the-old-site.md`

v1.0.0 | Tue Dec 15 2026 - 08:44 PM (MST)

The old site looks good, and the rebuild keeps its look. Some of what it shows is not right, though. This page lists what we found, so that a reader who puts the two sites side by side knows which differences are on purpose. Each item links to the finding that proves it.

## The Ratings Do Not Match The Reviews

On the old site, a brand's rating is a separate number, stored in the field `average_rating`. Nothing compares it with the reviews, and saving a review does not change it. On four of the five brands it is higher than the reviews say. The rebuild calculates the rating from the published reviews ([finding `A`](DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-a)).

| Brand | Old site shows | Mean of its 12 reviews | Rebuild shows |
|-------|----------------|------------------------|---------------|
| UrbanRetail Co. | 4.4 | 3.67 | 3.7 |
| Acme Insurance Co. | 4.2 | 3.92 | 3.9 |
| PrimePath Bank | 4.0 | 3.83 | 3.8 |
| HomeShield Pro | 3.9 | 3.08 | 3.1 |
| SwiftStream Internet | 3.5 | 3.50 | 3.5 |

This changes the ranking too. The old site puts UrbanRetail Co. first on the homepage. By its reviews it is third, and Acme Insurance Co. is first. HomeShield Pro goes from fourth to last.

Which number visitors see is for the company to decide. The rebuild shows the calculated one, and it waits on the company's sign-off ([D16](logs/LOG__ca-wp-to-django--decisions.md#d16-the-derived-rating-is-built-and-waits-on-the-companys-sign-off)).

## What Else We Caught

These do not show with the data as shipped. They appear when the data changes, and we made each one happen on the old site.

- **`A`**: `A Brand Without A Rating Disappears` -- the homepage of the old site leaves out a brand that has no stored rating. The rebuild lists it after the rated ones ([finding `AS`](DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-as); [spec 410, row `410.5`](specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions)).
- **`B`**: `The Review Count Stops At 100` -- a brand with more than 100 reviews shows a count of 100 and lists 100. The rebuild counts all of them and shows them 20 to a page ([finding `AT`](DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-at); [spec 410, row `410.6`](specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions)).
- **`C`**: `A Wrong Rating Is Accepted` -- the old site stores a rating of 9 and shows it as 5.0, and it shows a rating that is not a number as 0.0. The rebuild's database refuses a rating out of range ([finding `N`](DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n)).
- **`D`**: `A Script In A Text Can Reach The Page` -- a script written into a text is removed on one page of the old site and printed on another. The shipped data holds none. The rebuild cleans every text in the same way before it prints it ([finding `I`](DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-i)).
