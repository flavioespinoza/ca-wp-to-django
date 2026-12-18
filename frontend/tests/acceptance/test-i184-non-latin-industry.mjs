// An industry named in the address by its plain non-Latin word (issue #184, criterion I184-AC10).
//
// WordPress stores such a slug percent-encoded, so the word in an address and the stored slug are two texts. The test puts
// the industry into the page and answers for the API, and reads what the API was asked.
//
// Run it with `frontend/tests/acceptance/run-i29-e2e.sh`, which runs it in the playwright container.
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#acceptance-criteria
import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

const WORD = "энергетика";
const STORED = "%d1%8d%d0%bd%d0%b5%d1%80%d0%b3%d0%b5%d1%82%d0%b8%d0%ba%d0%b0";
const INDUSTRIES = JSON.stringify([
  { slug: "insurance", name: "Insurance" },
  { slug: STORED, name: "Энергетика" },
]);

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

/** Open `/brand/` with a query and return the industries the API was asked for, the checked boxes, and the address. */
async function open(query) {
  const page = await browser.newPage();
  page.setDefaultTimeout(5000);
  try {
    let asked;
    await page.route("**/api/brands/**", (route) => {
      asked = new URL(route.request().url()).searchParams.getAll("industry");
      return route.fulfill({ json: { count: 0, next: null, previous: null, results: [] } });
    });
    await page.route("**/brand/?*", async (route) => {
      const response = await route.fetch();
      const body = (await response.text()).replace(/(<script id="brand-list-industries"[^>]*>)[^<]*/, (_, tag) => tag + INDUSTRIES);
      return route.fulfill({ response, body });
    });
    await page.goto(`${DJANGO}/brand/${query}`);
    await page.locator(".status-message--empty").waitFor();
    const checked = await page.locator(".filter-group__option", { has: page.locator(":checked") }).allTextContents();
    return { asked, checked, address: new URL(page.url()).searchParams.getAll("industry") };
  } finally {
    await page.close();
  }
}

// Planted fault: the word is looked up among the stored slugs as it is typed, and dropped.
test("I184-AC10: a non-Latin industry typed as its word filters the list, and the API is asked for the stored slug", async () => {
  assert.deepEqual(await open(`?industry=${WORD}`), { asked: [STORED], checked: ["Энергетика"], address: [WORD] });
  assert.deepEqual(await open(`?industry=${encodeURIComponent(STORED)}`), { asked: [STORED], checked: ["Энергетика"], address: [STORED] });
  assert.deepEqual(await open(`?industry=${WORD}&industry=insurance&industry=${encodeURIComponent(STORED)}`), {
    asked: [STORED, "insurance"],
    checked: ["Insurance", "Энергетика"],
    address: [WORD, "insurance", STORED],
  });
  assert.deepEqual(await open("?industry=нет"), { asked: [], checked: [], address: [] });
});
