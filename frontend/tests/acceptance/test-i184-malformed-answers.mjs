// Answers and page data in the wrong shape, and a review with no reviewer name (issue #184, criteria I184-AC6 to I184-AC9).
//
// The API's answers are given by the test, so each one can be wrong in one way. The catalog's own rows, fixture group g6
// (13 brands), answer wherever the test steps aside.
//
// Run it with `frontend/tests/acceptance/run-i29-e2e.sh`, which plants group g6 and runs it in the playwright container.
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#acceptance-criteria
import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

const API = "**/api/brands/**";
const ERROR_TEXT = "Could not load brands.";

let browser;
let closeSites;
test.before(async () => {
  closeSites = await openSites();
  browser = await chromium.launch();
});
test.after(async () => {
  await browser?.close();
  closeSites?.();
});

/** Run `fn` with a new page. */
async function withPage(fn) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  page.setDefaultTimeout(5000);
  try {
    await fn(page);
  } finally {
    await page.close();
  }
}

const TOP_REVIEW = {
  title: "Title",
  snippet: "Helpful words",
  rating: 5,
  reviewer_name: "Jane Doe",
  published_at: "2026-01-01T00:00:00Z",
  slug: "a-review",
};

/** One row as the API sends it, with the given keys changed. */
const row = (name, changes = {}) => ({
  name,
  slug: name.toLowerCase().replaceAll(" ", "-"),
  industry: { name: "Insurance", slug: "insurance" },
  average_rating: 4.5,
  review_count: 2,
  headquarters: "Hartford, CT",
  short_description: "Summary",
  top_review: TOP_REVIEW,
  ...changes,
});

/** The same row with one key left out. */
const rowWithout = (key) => {
  const { [key]: _, ...rest } = row("Bad Brand");
  return rest;
};

/** Open the page with `answer` as the first answer of the API, and wait until the page is done with it. */
async function openWith(page, answer) {
  let seen = 0;
  await page.route(API, (route) => (++seen === 1 ? route.fulfill({ json: answer }) : route.continue()));
  const answered = page.waitForResponse(API);
  await page.goto(`${DJANGO}/brand/`);
  await answered;
  await page.waitForFunction(() => document.querySelector(".brand-list__results")?.ariaBusy !== "true");
}

/** What a visitor has: the filters, the cards by name, the error, and the two lines of text. */
const view = (page) =>
  page.evaluate(() => ({
    filters: document.querySelectorAll(".brand-list__controls input, .brand-list__controls select").length,
    cards: [...document.querySelectorAll("article.card h3")].map((heading) => heading.textContent),
    error: document.querySelector(".status-message--error p")?.textContent ?? "",
    empty: document.querySelector(".status-message--empty p")?.textContent ?? "",
    status: document.querySelector('[role="status"]')?.textContent ?? null,
  }));

const BAD_ROWS = {
  "null for a row": null,
  "text for a row": "Bad Brand",
  "an empty row": {},
  "no top_review": rowWithout("top_review"),
  "an empty top_review": row("Bad Brand", { top_review: {} }),
  "a review whose name is a list": row("Bad Brand", { top_review: { ...TOP_REVIEW, reviewer_name: [{}] } }),
  "a rating as text": row("Bad Brand", { average_rating: "4.5" }),
  "no rating": rowWithout("average_rating"),
  "a rating of five billion": row("Bad Brand", { average_rating: 5e9 }),
  "null for the industry": row("Bad Brand", { industry: null }),
  "an object for the name": row("Bad Brand", { name: { text: "Bad Brand" } }),
  "an object for the description": row("Bad Brand", { short_description: {} }),
  "an object for the count": row("Bad Brand", { review_count: {} }),
  "no slug": rowWithout("slug"),
};

// Planted fault: the rows are drawn as they arrive, so one that cannot be drawn takes the page with it.
for (const [name, bad] of Object.entries(BAD_ROWS)) {
  test(`I184-AC6: ${name} leaves the good brands and the filters on the page`, async () => {
    await withPage(async (page) => {
      await openWith(page, { count: 3, next: null, previous: null, results: [row("Good One"), bad, row("Good Two")] });
      const now = await view(page);
      assert.deepEqual(now.cards, ["Good One", "Good Two"]);
      assert.equal(now.filters, 3);
      assert.equal(now.status, "2 of 3 brands");
      assert.equal(now.error, "");
    });
  });
}

// Planted fault: an answer with no list in it is read as a list with nothing in it.
test("I184-AC7: an answer that is not a brand list is the error with Retry, and only an empty list is empty", async () => {
  const wrong = [
    {},
    [],
    null,
    "brands",
    { count: 0 },
    { results: [] },
    { count: 3, results: {} },
    { count: "3", results: [row("Good One")] },
    { count: 2, results: [null, {}] },
  ];
  for (const answer of wrong) {
    await withPage(async (page) => {
      const what = JSON.stringify(answer).slice(0, 60);
      await openWith(page, answer);
      const now = await view(page);
      assert.equal(now.error, ERROR_TEXT, `${what} shows ${JSON.stringify(now)}`);
      assert.equal(now.status, ERROR_TEXT, what);
      assert.equal(now.filters, 3, what);
      await page.getByRole("button", { name: "Retry" }).click();
      await page.locator("article.card").nth(11).waitFor();
    });
  }
  await withPage(async (page) => {
    await openWith(page, { count: 0, next: null, previous: null, results: [] });
    const now = await view(page);
    assert.equal(now.empty, "No brands match these filters.");
    assert.equal(now.error, "");
  });
});

// Planted fault: nothing stands between an error in the component and an empty page.
test("I184-AC8: when the component itself cannot be drawn, the page says so, and Retry opens it again", async () => {
  for (const industries of ["[null]", '[{"slug": "insurance", "name": {}}]']) {
    await withPage(async (page) => {
      let seen = 0;
      await page.route("**/brand/", async (route) => {
        if (++seen > 1) return route.continue();
        const response = await route.fetch();
        const body = (await response.text()).replace(/(<script id="brand-list-industries"[^>]*>)[^<]*/, `$1${industries}`);
        assert.ok(body.includes(industries), "the page's own industries were not replaced");
        return route.fulfill({ response, body });
      });
      await page.goto(`${DJANGO}/brand/`);
      await page
        .locator(".status-message--error", { hasText: ERROR_TEXT })
        .waitFor()
        .catch(async () => assert.fail(`${industries} leaves ${JSON.stringify(await page.locator("#brand-list-root").innerHTML())}`));
      await page.getByRole("button", { name: "Retry" }).click();
      await page.locator("article.card").nth(11).waitFor();
      assert.equal((await view(page)).filters, 3);
    });
  }
});

// Planted fault: the name is printed as it arrives, so the link to the review has no text.
test("I184-AC9: a review with no reviewer name is linked as Anonymous, and a name is shown as it is", async () => {
  await withPage(async (page) => {
    const by = (reviewer_name) => ({ top_review: { ...TOP_REVIEW, reviewer_name } });
    await openWith(page, {
      count: 3,
      next: null,
      previous: null,
      results: [row("No Name", by("")), row("Only Spaces", by(" \t ")), row("A Name", by("Jane Doe"))],
    });
    const links = page.locator(".card__snippet a");
    assert.deepEqual(await links.allTextContents(), ["Anonymous", "Anonymous", "Jane Doe"]);
    assert.equal(await page.getByRole("link", { name: "Anonymous" }).count(), 2);
    assert.equal(await links.first().getAttribute("href"), "/review/a-review/");
  });
});
