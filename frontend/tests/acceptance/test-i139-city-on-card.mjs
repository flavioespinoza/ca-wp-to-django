// Headquarters (city) rendered on brand cards on `/brand/` (issue #139, criterion I139-AC3).
//
// Real Chromium: reads `/brand/` with two brands in one list—Brand 01 with `headquarters: "Hartford, CT"` and
// Brand 02 with `headquarters: ""`—and checks that Brand 01 shows `<p class="meta">Hartford, CT</p>` directly
// under `.stars`, while Brand 02 renders no `.meta` element and no empty line where the city would sit.
//
// Run it with `frontend/tests/acceptance/run-i29-e2e.sh`, which plants group g7 and runs it in playwright.
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#acceptance-criteria
import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

const BASE_URL = DJANGO;
const WIDTHS = [390, 1280];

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

// Planted fault: the card omits `headquarters`, or renders an empty `<p class="meta"></p>` paragraph when `headquarters` is empty.
test("I139-AC3: brand card shows <p class=meta> with headquarters directly under .stars and omits .meta when empty", async () => {
  for (const width of WIDTHS) {
    const context = await browser.newContext({ viewport: { width, height: 900 } });
    const page = await context.newPage();
    page.setDefaultTimeout(8000);
    try {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").nth(1).waitFor();

      const cards = await page.locator("article.card").evaluateAll((els) =>
        els.map((card) => {
          const title = card.querySelector("h3")?.textContent?.trim() || "";
          const stars = card.querySelector(".stars");
          const metaEls = [...card.querySelectorAll(".meta")];
          const firstMeta = metaEls[0] || null;
          const excerpt = card.querySelector(".excerpt");
          return {
            title,
            metaCount: metaEls.length,
            metaTag: firstMeta?.tagName?.toLowerCase() || null,
            metaText: firstMeta?.textContent?.trim() ?? null,
            metaAfterStars: Boolean(firstMeta && stars && stars.nextElementSibling === firstMeta),
            starsBeforeExcerptWhenNoMeta: Boolean(!firstMeta && stars && excerpt && stars.nextElementSibling === excerpt),
            starsBottom: stars ? stars.getBoundingClientRect().bottom : null,
            metaTop: firstMeta ? firstMeta.getBoundingClientRect().top : null,
            metaBottom: firstMeta ? firstMeta.getBoundingClientRect().bottom : null,
            excerptTop: excerpt ? excerpt.getBoundingClientRect().top : null,
          };
        }),
      );

      assert.equal(cards.length, 2, `${width}px: expected 2 brand cards, got ${cards.length}`);
      const withCity = cards.find((c) => c.title.includes("Brand 01"));
      const withoutCity = cards.find((c) => c.title.includes("Brand 02"));
      assert.ok(withCity, `${width}px: Brand 01 card not found`);
      assert.ok(withoutCity, `${width}px: Brand 02 card not found`);

      assert.equal(withCity.metaCount, 1, `${width}px: Brand 01 expected 1 .meta element, got ${withCity.metaCount}`);
      assert.equal(withCity.metaTag, "p", `${width}px: Brand 01 .meta should be <p>, got <${withCity.metaTag}>`);
      assert.equal(withCity.metaText, "Hartford, CT", `${width}px: Brand 01 .meta text was ${JSON.stringify(withCity.metaText)}`);
      assert.equal(withCity.metaAfterStars, true, `${width}px: Brand 01 <p class="meta"> must sit directly under .stars`);
      assert.ok(withCity.starsBottom <= withCity.metaTop + 0.5, `${width}px: .meta overlaps .stars vertically`);
      assert.ok(withCity.metaBottom <= withCity.excerptTop + 0.5, `${width}px: .meta overlaps .excerpt vertically`);

      assert.equal(withoutCity.metaCount, 0, `${width}px: Brand 02 with empty headquarters must render no .meta element`);
      assert.equal(
        withoutCity.starsBeforeExcerptWhenNoMeta,
        true,
        `${width}px: Brand 02 must have no empty line/element between .stars and .excerpt`,
      );
    } finally {
      await context.close();
    }
  }
});
