// The two layout bugs of issue #106, in a real browser: written for pull request #109, carried to the theme's class names.
// See: https://github.com/flavioespinoza/ca-wp-to-django/issues/106
import test from "node:test";
import assert from "node:assert/strict";
import { webkit } from "playwright";

const BASE_URL = process.env.BASE_URL || "http://web:8000";

let browser;
test.before(async () => {
  browser = await webkit.launch();
});
test.after(async () => {
  if (browser) await browser.close();
});

test("I106-AC1: 200-character unbroken word stays inside card box", async () => {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();
  page.setDefaultTimeout(5000);
  try {
    await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
    await page.locator("article.card").first().waitFor();
    const metrics = await page.evaluate(() => {
      const card = document.querySelector("article.card");
      const snippet = card.querySelector(".card__snippet");
      const cardRect = card.getBoundingClientRect();
      const snippetRect = snippet.getBoundingClientRect();
      return {
        cardScrollWidth: card.scrollWidth,
        cardClientWidth: card.clientWidth,
        cardRight: cardRect.right,
        snippetRight: snippetRect.right,
        cardWidth: cardRect.width,
        gridColumn: parseFloat(getComputedStyle(card.closest(".grid")).gridTemplateColumns),
      };
    });
    assert.ok(
      metrics.cardScrollWidth <= metrics.cardClientWidth,
      `card overflows horizontally: scrollWidth=${metrics.cardScrollWidth} > clientWidth=${metrics.cardClientWidth}`,
    );
    assert.ok(
      metrics.snippetRight <= metrics.cardRight + 1,
      `snippet overflows card right edge: snippetRight=${metrics.snippetRight} > cardRight=${metrics.cardRight}`,
    );
    assert.ok(
      metrics.cardWidth <= metrics.gridColumn + 1,
      `card grew past its column: cardWidth=${metrics.cardWidth} > gridColumn=${metrics.gridColumn}`,
    );
  } finally {
    await context.close();
  }
});

test("I106-AC2: card list has no list markers", async () => {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();
  page.setDefaultTimeout(5000);
  try {
    await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
    await page.locator("ul.grid > li").first().waitFor();
    const markers = await page.evaluate(() => {
      const ul = document.querySelector("ul.grid");
      const li = ul.querySelector("li");
      return {
        ulListStyle: getComputedStyle(ul).listStyleType,
        liListStyle: getComputedStyle(li).listStyleType,
      };
    });
    assert.equal(markers.ulListStyle, "none", `expected ul list-style-type none, got ${markers.ulListStyle}`);
    assert.equal(markers.liListStyle, "none", `expected li list-style-type none, got ${markers.liListStyle}`);
  } finally {
    await context.close();
  }
});

test("I106-AC3: a long word in a name, a title, or a body never makes a page scroll sideways", async () => {
  const pages = {
    "/": "x".repeat(120),
    "/brand/": "x".repeat(120),
    "/brand/brand-01/": "x".repeat(200),
    "/brand/long-name/": "x".repeat(120),
    "/review/long-word/": "x".repeat(200),
    "/review/long-title/": "x".repeat(120),
  };
  const wide = [];
  for (const width of [320, 390, 768, 1280]) {
    const context = await browser.newContext({ viewport: { width, height: 800 } });
    const page = await context.newPage();
    try {
      for (const [address, word] of Object.entries(pages)) {
        const reply = await page.goto(`${BASE_URL}${address}`, { waitUntil: "networkidle" });
        assert.equal(reply.status(), 200, `${address} answered ${reply.status()}`);
        assert.ok((await page.locator("main").textContent()).includes(word), `${address} does not show the long word`);
        const scrolls = await page.evaluate(() => document.documentElement.scrollWidth);
        if (scrolls > width) wide.push(`${address} at ${width} scrolls to ${scrolls}`);
      }
    } finally {
      await context.close();
    }
  }
  assert.deepEqual(wide, []);
});
