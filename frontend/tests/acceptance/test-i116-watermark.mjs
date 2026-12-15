// Non-production environment watermark on server-rendered pages (issue #116, criteria I116-AC3 and I116-AC4).
//
// Checks raw HTML and live layout in Chromium for `EXPECTED_ENV` (`production`, `development`, or `preview`):
// - In `production`: no watermark element or text anywhere in the HTML, and records each page's h1 top coordinate.
// - In `development` / `preview`: real text `DEVELOPMENT` or `PREVIEW` on /, /brand/, /brand/<slug>/,
//   /review/<slug>/, and 404 without role="status" or role="banner"; clicking a link beneath the watermark reaches
//   the link, Tab skips the watermark, scrollWidth <= clientWidth at 320px, and the h1 top coordinate does not move
//   by even 1 pixel relative to `production`.
//
// Run it with `frontend/tests/acceptance/run-i116-e2e.sh`, which cycles `web` through `production`,
// `development`, and `preview` and passes `BASELINE_FILE` to compare heading positions.
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { chromium } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

const BASE_URL = DJANGO;
const EXPECTED_ENV = process.env.EXPECTED_ENV || "development";
const BASELINE_FILE = process.env.BASELINE_FILE || "";
const WIDTHS = [320, 1280];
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

// Planted fault: the watermark is hidden with CSS in production instead of omitted from HTML,
// or carries role="status" / role="banner" in non-production environments.
test(`I116-AC3 (${EXPECTED_ENV}): HTML presence, text, and ARIA roles across all five page types`, async () => {
  const headingTops = {};
  for (const width of WIDTHS) {
    headingTops[width] = {};
    await withPage(width, async (page) => {
      for (const entry of PAGES) {
        const resp = await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        assert.equal(resp.status(), entry.status, `${entry.path} status`);
        const rawHtml = await resp.text();

        if (EXPECTED_ENV === "production") {
          assert.doesNotMatch(rawHtml, /env-watermark/, `${entry.path}: watermark class leaked into production HTML`);
          assert.doesNotMatch(rawHtml, /\bDEVELOPMENT\b|\bPREVIEW\b/, `${entry.path}: watermark word leaked into production HTML`);
          assert.equal(await page.locator(".env-watermark").count(), 0, `${entry.path}: watermark element rendered in production`);
        } else {
          const expectedWord = EXPECTED_ENV.toUpperCase();
          const watermark = page.locator(".env-watermark");
          assert.equal(await watermark.count(), 1, `${entry.path} (${width}px): expected one .env-watermark element`);
          const info = await watermark.evaluate((el) => ({
            text: el.textContent.trim(),
            role: el.getAttribute("role"),
            childRoles: [...el.querySelectorAll("[role]")].map((c) => c.getAttribute("role")),
            ariaLive: el.getAttribute("aria-live"),
          }));
          assert.equal(info.text, expectedWord, `${entry.path}: watermark text was ${JSON.stringify(info.text)}`);
          assert.notEqual(info.role, "status", `${entry.path}: watermark must not carry role="status"`);
          assert.notEqual(info.role, "banner", `${entry.path}: watermark must not carry role="banner"`);
          for (const childRole of info.childRoles) {
            assert.notEqual(childRole, "status", `${entry.path}: watermark child must not carry role="status"`);
            assert.notEqual(childRole, "banner", `${entry.path}: watermark child must not carry role="banner"`);
          }
        }

        const h1 = page.locator("h1").first();
        if (await h1.count()) {
          headingTops[width][entry.name] = await h1.evaluate((el) => Math.round(el.getBoundingClientRect().top));
        }
      }
    });
  }

  if (BASELINE_FILE) {
    if (EXPECTED_ENV === "production") {
      fs.writeFileSync(BASELINE_FILE, JSON.stringify(headingTops, null, 2));
    } else if (fs.existsSync(BASELINE_FILE)) {
      const baseline = JSON.parse(fs.readFileSync(BASELINE_FILE, "utf8"));
      for (const width of WIDTHS) {
        for (const [name, baseTop] of Object.entries(baseline[width] || {})) {
          const actualTop = headingTops[width][name];
          assert.equal(
            actualTop,
            baseTop,
            `${EXPECTED_ENV} at ${width}px on ${name}: h1 top moved from ${baseTop}px (production) to ${actualTop}px`,
          );
        }
      }
    }
  }
});

// Planted fault: the watermark lacks pointer-events: none and intercepts clicks, enters tab order, or overflows 320px.
test(`I116-AC4 (${EXPECTED_ENV}): pointer-events passthrough, keyboard skip, and zero horizontal overflow at 320px and 1280px`, async () => {
  if (EXPECTED_ENV === "production") return;

  for (const width of WIDTHS) {
    await withPage(width, async (page) => {
      await page.goto(`${BASE_URL}/review/great-service/`, { waitUntil: "networkidle" });

      const layout = await page.evaluate(() => {
        const wm = document.querySelector(".env-watermark");
        const style = wm ? getComputedStyle(wm) : null;
        return {
          pointerEvents: style?.pointerEvents || "",
          scrollWidth: document.documentElement.scrollWidth,
          clientWidth: document.documentElement.clientWidth,
        };
      });

      assert.equal(layout.pointerEvents, "none", `${width}px: .env-watermark must have pointer-events: none`);
      assert.ok(
        layout.scrollWidth <= layout.clientWidth,
        `${width}px: horizontal overflow scrollWidth=${layout.scrollWidth} > clientWidth=${layout.clientWidth}`,
      );

      // Click the brand link near the top of the review hero (adjacent/beneath the watermark area).
      const brandLink = page.locator('.review-hero a[href="/brand/acme-insurance/"]').first();
      await brandLink.waitFor();
      await Promise.all([page.waitForURL(/\/brand\/acme-insurance\/$/), brandLink.click()]);

      // Return to / and verify Tab never lands inside .env-watermark and 320px has no overflow.
      await page.goto(`${BASE_URL}/`, { waitUntil: "networkidle" });
      if (width === 320) {
        const homeOverflow = await page.evaluate(
          () => document.documentElement.scrollWidth <= document.documentElement.clientWidth,
        );
        assert.equal(homeOverflow, true, "320px: homepage overflowed horizontally with watermark");
      }

      for (let i = 0; i < 15; i++) {
        await page.keyboard.press("Tab");
        const inWatermark = await page.evaluate(() => Boolean(document.activeElement?.closest(".env-watermark")));
        assert.equal(inWatermark, false, `${width}px: keyboard Tab focused inside .env-watermark`);
      }
    });
  }
});
