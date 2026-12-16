// What a screen reader is offered for a row of stars (issue #111): one named image, and nothing inside it.
// A number left inside can be read a second time, after the name that already holds it.
// See: https://github.com/flavioespinoza/ca-wp-to-django/issues/111
import test from "node:test";
import assert from "node:assert/strict";
import { chromium, firefox, webkit } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

const ENGINES = { chromium, firefox, webkit };
const PAGES = ["/", "/brand/", "/brand/acme-insurance/", "/review/return-policy-is-generous-with-caveats/"];

let closeSites;
test.before(async () => {
  closeSites = await openSites();
});
test.after(() => closeSites?.());

test("I111-AC12: each row of stars is one image named with its rating, and its number is not read again", async (t) => {
  const wrong = new Set();
  let rows = 0;
  let numbers = 0;
  for (const [engine, type] of Object.entries(ENGINES)) {
    const browser = await type.launch();
    try {
      for (const address of PAGES) {
        const page = await browser.newPage();
        await page.goto(`${DJANGO}${address}`, { waitUntil: "networkidle" });
        await page.locator(".stars").first().waitFor();
        for (const row of await page.locator(".stars").all()) {
          rows += 1;
          numbers += await row.locator(".rating-value").count();
          const label = await row.getAttribute("aria-label");
          assert.match(label, /^Rating: \d\.\d out of 5$/);
          const offered = (await row.ariaSnapshot()).replaceAll("'", "");
          if (offered !== `- img "${label}"`) wrong.add(`${engine}, ${address}: ${offered}`);
        }
        await page.close();
      }
    } finally {
      await browser.close();
    }
  }
  t.diagnostic(`${rows} rows of stars read, ${numbers} with a number beside them`);
  assert.ok(numbers > 0, "No row of stars shows a number, so this test proves nothing");
  assert.deepEqual([...wrong], []);
});
