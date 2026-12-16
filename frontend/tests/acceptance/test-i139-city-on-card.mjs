// Headquarters (city) rendered on brand cards on `/brand/` (issue #139, criterion I139-AC3).
//
// Real Chromium: reads `/brand/` with two brands in one list—Brand 01 with `headquarters: "Hartford, CT"` and
// Brand 02 with `headquarters: ""`—and checks that Brand 01 shows `<p class="meta">Hartford, CT</p>` directly
// under the stars/count row, while Brand 02 renders no `p.meta` element and no empty line where the city would sit,
// and both cards keep their `<span class="meta card__count">` count element.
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
test("I139-AC3: brand card shows <p class=meta> with headquarters directly under .stars and omits p.meta when empty", async () => {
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
          const ratingRow = stars?.parentElement || null;
          const countMetaEls = [...card.querySelectorAll("span.meta")];
          const cityMetaEls = [...card.querySelectorAll("p.meta")];
          const firstCity = cityMetaEls[0] || null;
          const excerpt = card.querySelector(".excerpt");
          return {
            title,
            countMetaCount: countMetaEls.length,
            metaCount: cityMetaEls.length,
            metaText: firstCity?.textContent?.trim() ?? null,
            metaAfterStars: Boolean(firstCity && ratingRow && ratingRow.nextElementSibling === firstCity),
            starsBeforeExcerptWhenNoMeta: Boolean(!firstCity && ratingRow && excerpt && ratingRow.nextElementSibling === excerpt),
            starsBottom: stars ? stars.getBoundingClientRect().bottom : null,
            metaTop: firstCity ? firstCity.getBoundingClientRect().top : null,
            metaBottom: firstCity ? firstCity.getBoundingClientRect().bottom : null,
            excerptTop: excerpt ? excerpt.getBoundingClientRect().top : null,
          };
        }),
      );

      assert.equal(cards.length, 2, `${width}px: expected 2 brand cards, got ${cards.length}`);
      const withCity = cards.find((c) => c.title.includes("Brand 01"));
      const withoutCity = cards.find((c) => c.title.includes("Brand 02"));
      assert.ok(withCity, `${width}px: Brand 01 card not found`);
      assert.ok(withoutCity, `${width}px: Brand 02 card not found`);

      assert.equal(withCity.countMetaCount, 1, `${width}px: Brand 01 expected 1 span.meta count element, got ${withCity.countMetaCount}`);
      assert.equal(withoutCity.countMetaCount, 1, `${width}px: Brand 02 expected 1 span.meta count element, got ${withoutCity.countMetaCount}`);

      assert.equal(withCity.metaCount, 1, `${width}px: Brand 01 expected 1 p.meta element, got ${withCity.metaCount}`);
      assert.equal(withCity.metaText, "Hartford, CT", `${width}px: Brand 01 p.meta text was ${JSON.stringify(withCity.metaText)}`);
      assert.equal(withCity.metaAfterStars, true, `${width}px: Brand 01 <p class="meta"> must sit directly under the stars/count row`);
      assert.ok(withCity.starsBottom <= withCity.metaTop + 0.5, `${width}px: p.meta overlaps .stars vertically`);
      assert.ok(withCity.metaBottom <= withCity.excerptTop + 0.5, `${width}px: p.meta overlaps .excerpt vertically`);

      assert.equal(withoutCity.metaCount, 0, `${width}px: Brand 02 with empty headquarters must render no p.meta element`);
      assert.equal(
        withoutCity.starsBeforeExcerptWhenNoMeta,
        true,
        `${width}px: Brand 02 must have no empty line/element between the stars/count row and .excerpt`,
      );
    } finally {
      await context.close();
    }
  }
});
