// The filter and the sort control above the brand list (issue #111): they look alike in three browser engines,
// and they wrap in order at every width. Found by the visual check of pull request #113.
// See: https://github.com/flavioespinoza/ca-wp-to-django/issues/111
import test from "node:test";
import assert from "node:assert/strict";
import { chromium, firefox, webkit } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

const ENGINES = { chromium, firefox, webkit };
const WIDTHS = [320, 360, 390, 480, 640, 641, 700, 768, 900, 1024, 1280];

let closeSites;
test.before(async () => {
  closeSites = await openSites();
});
test.after(() => closeSites?.());

/** Open the brands page in each engine at each width, and hand the page to `look`. */
async function inEveryEngine(widths, look) {
  for (const [engine, type] of Object.entries(ENGINES)) {
    const browser = await type.launch();
    try {
      for (const width of widths) {
        const page = await browser.newPage({ viewport: { width, height: 900 } });
        await page.goto(`${DJANGO}/brand/`, { waitUntil: "networkidle" });
        await page.locator("article.card").first().waitFor();
        await look(page, engine, width);
        await page.close();
      }
    } finally {
      await browser.close();
    }
  }
}

test("I111-AC10: the sort box has the same height, room, and arrow in Chromium, Firefox, and WebKit", async (t) => {
  const boxes = {};
  await inEveryEngine([1280], async (page, engine) => {
    boxes[engine] = await page.locator("select.sort-control").evaluate((select) => {
      const style = getComputedStyle(select);
      return {
        height: select.getBoundingClientRect().height,
        // The height its own padding, border, and one line of text ask for.
        asked: ["paddingTop", "paddingBottom", "borderTopWidth", "borderBottomWidth", "fontSize"]
          .reduce((sum, name) => sum + parseFloat(style[name]), 0),
        arrow: style.appearance !== "none" || style.backgroundImage !== "none",
      };
    });
  });
  t.diagnostic(JSON.stringify(boxes));
  for (const [engine, { height, asked, arrow }] of Object.entries(boxes)) {
    assert.ok(height >= asked, `${engine}: the sort box is ${height} pixels tall, and its text and padding need ${asked}`);
    assert.ok(Math.abs(height - boxes.chromium.height) <= 2, `${engine}: ${height} pixels tall, Chromium ${boxes.chromium.height}`);
    assert.ok(arrow, `${engine}: nothing shows that the sort box opens`);
  }
});

test("I111-AC11: the controls wrap in order: no option alone on a row, and no empty room beside the sort box", async (t) => {
  const wrong = [];
  let looked = 0;
  await inEveryEngine(WIDTHS, async (page, engine, width) => {
    const { rows, filter, sort, controls, scrolls } = await page.evaluate(() => {
      const box = (selector) => {
        const { left, right, top, bottom } = document.querySelector(selector).getBoundingClientRect();
        return { left, right, top, bottom };
      };
      const rows = new Map();
      for (const option of document.querySelectorAll(".filter-group__option")) {
        const top = Math.round(option.getBoundingClientRect().top);
        rows.set(top, (rows.get(top) ?? 0) + 1);
      }
      return {
        rows: [...rows.values()],
        filter: box(".filter-group"),
        sort: box(".sort-control__label"),
        controls: box(".brand-list__controls"),
        scrolls: document.documentElement.scrollWidth,
      };
    });
    looked += 1;
    const at = `${engine} at ${width}`;
    if (rows.length > 1 && rows.at(-1) === 1 && Math.max(...rows) > 1) wrong.push(`${at}: options in rows of ${rows.join(", ")}`);
    const beside = sort.top < filter.bottom && sort.left >= filter.right;
    const fullRow = sort.right - sort.left >= controls.right - controls.left - 1;
    if (!beside && !fullRow) wrong.push(`${at}: the sort box is under the filter and leaves ${controls.right - sort.right} pixels empty`);
    if (scrolls > width) wrong.push(`${at}: the page scrolls to ${scrolls}`);
  });
  t.diagnostic(`${looked} pages looked at`);
  assert.equal(looked, WIDTHS.length * 3);
  assert.deepEqual(wrong, []);
});
