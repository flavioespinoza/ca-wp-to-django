// Full-width top band on the not-found page and 10 percent watermark opacity (issue #146, criteria I146-AC1, I146-AC2, I146-AC3).
//
// Checks all five page kinds (/, /brand/, /brand/acme-insurance/, /review/great-service/, /no-such-page/)
// at widths 1728, 1280, 768, 390, and 320px in Chromium for `EXPECTED_ENV` (`production`, `development`, or `preview`):
// - I146-AC1 (Every Letter): in non-production, the watermark label's text bounding box is not wider than its band
//   and fits horizontally inside the band at every width.
// - I146-AC2 (The Band): in production, development, and preview, the top band holding h1 starts at the window's
//   left edge and ends at its right edge on all five page kinds at every width.
// - I146-AC3 (The Number): in non-production, the watermark label's effective opacity is 0.10 (10 percent) on all
//   five page kinds at every width; in production, no .env-watermark element or DEVELOPMENT/PREVIEW word appears in HTML.
//
// Run it with `frontend/tests/acceptance/run-i146-e2e.sh`, which cycles `web` through `production`,
// `development`, and `preview`.
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

const BASE_URL = DJANGO;
const EXPECTED_ENV = process.env.EXPECTED_ENV || "development";
const WIDTHS = [1728, 1280, 768, 390, 320];
const PAGES = [
  { name: "home", path: "/", status: 200 },
  { name: "brands", path: "/brand/", status: 200 },
  { name: "brand", path: "/brand/acme-insurance/", status: 200 },
  { name: "review", path: "/review/great-service/", status: 200 },
  { name: "not-found", path: "/no-such-page/", status: 404 },
];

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

async function withPage(width, fn) {
  const context = await browser.newContext({ viewport: { width, height: 900 } });
  const page = await context.newPage();
  page.setDefaultTimeout(8000);
  try {
    return await fn(page);
  } finally {
    await context.close();
  }
}

// Planted fault: the card comes back on the 404 page, or the word is one and a half times as big.
test(`I146-AC1 (${EXPECTED_ENV}): watermark label fits horizontally inside its band on all five page kinds at 1728..320px`, async () => {
  if (EXPECTED_ENV === "production") return;

  for (const width of WIDTHS) {
    await withPage(width, async (page) => {
      for (const entry of PAGES) {
        const resp = await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        assert.equal(resp.status(), entry.status, `${entry.path} (${width}px): status`);
        await page.locator("h1").first().waitFor();

        const m = await page.evaluate(() => {
          const label = document.querySelector(".env-watermark .env-watermark__label");
          const h1El = document.querySelector("h1");
          if (!label || !h1El) return null;
          const band =
            h1El.closest(".hero, .brand-hero, .review-hero") ||
            [...document.querySelectorAll("main > *")].find(
              (el) => el.contains(h1El) && !el.classList.contains("env-watermark"),
            );
          if (!band) return { noBand: true };

          const range = document.createRange();
          range.selectNodeContents(label);
          const lr = range.getBoundingClientRect();
          const br = band.getBoundingClientRect();
          return {
            labelWidth: lr.width,
            labelLeft: lr.left,
            labelRight: lr.right,
            bandWidth: br.width,
            bandLeft: br.left,
            bandRight: br.right,
          };
        });

        const where = `${entry.path} (${width}px)`;
        assert.ok(m && !m.noBand, `${where}: missing watermark label, h1, or top band`);
        assert.ok(
          m.labelWidth <= m.bandWidth + 0.5,
          `${where}: watermark text width ${m.labelWidth.toFixed(1)}px exceeds band width ${m.bandWidth.toFixed(1)}px`,
        );
        assert.ok(
          m.labelLeft >= m.bandLeft - 0.5 && m.labelRight <= m.bandRight + 0.5,
          `${where}: watermark text [${m.labelLeft.toFixed(1)}, ${m.labelRight.toFixed(1)}] extends outside band [${m.bandLeft.toFixed(1)}, ${m.bandRight.toFixed(1)}]`,
        );
      }
    });
  }
});

// Planted fault: the card comes back on the 404 page.
test(`I146-AC2 (${EXPECTED_ENV}): top band spans full window width on all five page kinds at 1728..320px`, async () => {
  for (const width of WIDTHS) {
    await withPage(width, async (page) => {
      for (const entry of PAGES) {
        const resp = await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        assert.equal(resp.status(), entry.status, `${entry.path} (${width}px): status`);
        await page.locator("h1").first().waitFor();

        const m = await page.evaluate(() => {
          const h1El = document.querySelector("h1");
          if (!h1El) return null;
          const band =
            h1El.closest(".hero, .brand-hero, .review-hero") ||
            [...document.querySelectorAll("main > *")].find(
              (el) => el.contains(h1El) && !el.classList.contains("env-watermark"),
            );
          if (!band) return { noBand: true };

          const br = band.getBoundingClientRect();
          return {
            bandLeft: br.left,
            bandRight: br.right,
            clientWidth: document.documentElement.clientWidth,
          };
        });

        const where = `${entry.path} (${width}px)`;
        assert.ok(m && !m.noBand, `${where}: missing h1 or top band`);
        assert.ok(
          Math.abs(m.bandLeft) <= 1,
          `${where}: top band left edge is ${m.bandLeft.toFixed(1)}px, expected 0px`,
        );
        assert.ok(
          Math.abs(m.bandRight - m.clientWidth) <= 1,
          `${where}: top band right edge is ${m.bandRight.toFixed(1)}px, expected window width ${m.clientWidth}px`,
        );
      }
    });
  }
});

// Planted fault: opacity is 0.22 again, or watermark leaks into production HTML.
test(`I146-AC3 (${EXPECTED_ENV}): watermark effective opacity is 0.10 in non-production and absent in production`, async () => {
  for (const width of WIDTHS) {
    await withPage(width, async (page) => {
      for (const entry of PAGES) {
        const resp = await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        assert.equal(resp.status(), entry.status, `${entry.path} (${width}px): status`);
        const where = `${entry.path} (${width}px)`;

        if (EXPECTED_ENV === "production") {
          const rawHtml = await resp.text();
          assert.doesNotMatch(rawHtml, /env-watermark/, `${where}: watermark class leaked into production HTML`);
          assert.doesNotMatch(
            rawHtml,
            /\bDEVELOPMENT\b|\bPREVIEW\b/,
            `${where}: watermark word leaked into production HTML`,
          );
          assert.equal(
            await page.locator(".env-watermark").count(),
            0,
            `${where}: watermark element rendered in production`,
          );
          continue;
        }

        const opacity = await page.evaluate(() => {
          const label = document.querySelector(".env-watermark .env-watermark__label");
          if (!label) return null;
          const parseAlpha = (color) => {
            const rgba = color.match(/rgba?\([^,]+,[^,]+,[^,]+(?:,\s*([0-9.]+))?\)/);
            if (rgba) return rgba[1] !== undefined ? parseFloat(rgba[1]) : 1;
            const slash = color.match(/\/\s*([0-9.]+)(%?)\s*\)/);
            if (slash) return slash[2] === "%" ? parseFloat(slash[1]) / 100 : parseFloat(slash[1]);
            return 1;
          };
          const ls = getComputedStyle(label);
          let effective = parseAlpha(ls.color);
          for (let el = label; el; el = el.parentElement) effective *= parseFloat(getComputedStyle(el).opacity);
          return effective;
        });

        assert.ok(opacity !== null, `${where}: missing .env-watermark .env-watermark__label`);
        assert.ok(
          Math.abs(opacity - 0.10) <= 0.01,
          `${where}: effective opacity ${opacity.toFixed(3)}, expected 0.10`,
        );
      }
    });
  }
});
