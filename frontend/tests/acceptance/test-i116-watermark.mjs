// Non-production environment watermark on server-rendered pages (issue #116, criteria I116-AC3, I116-AC4, I116-AC5).
//
// Checks raw HTML, interaction, and responsive text-box geometry in Chromium for `EXPECTED_ENV`
// (`production`, `development`, or `preview`):
// - In `production`: no watermark element or text anywhere in the HTML, and records each page's h1 position.
// - In `development` / `preview`: real text `DEVELOPMENT` or `PREVIEW` inside `.env-watermark .env-watermark__label`
//   (with `.env-watermark__label--on-hero` on `.hero` pages) on /, /brand/, /brand/<slug>/, /review/<slug>/, and 404
//   without role="status" or role="banner"; pointer-events: none passthrough, Tab skips the watermark,
//   scrollWidth <= clientWidth at 320px, and h1 does not move relative to `production`.
// - In `development` (I116-AC5): across 320, 390, 768, and 1280px on all five page kinds, the label is centered
//   within 2px of its band both ways, its font size is min(12.5vw, 190px), its effective opacity is 0.10 (white on
//   `.hero`, the body text color elsewhere), the band is as tall as with the label removed, the heading is drawn
//   above the label, h1 stays where `production` has it, and nothing scrolls sideways.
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
const AC5_WIDTHS = [320, 390, 768, 1280];
const PAGES = [
  { name: "home", path: "/", status: 200, onHero: true },
  { name: "brands", path: "/brand/", status: 200, onHero: true },
  { name: "brand", path: "/brand/acme-insurance/", status: 200, onHero: false },
  { name: "review", path: "/review/great-service/", status: 200, onHero: false },
  { name: "not-found", path: "/no-such-page/", status: 404, onHero: false },
];
const AC5_PAGES = PAGES;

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

function readBaseline() {
  if (!BASELINE_FILE || !fs.existsSync(BASELINE_FILE)) return {};
  return JSON.parse(fs.readFileSync(BASELINE_FILE, "utf8"));
}

function writeBaselineSection(key, section) {
  if (!BASELINE_FILE) return;
  const data = readBaseline();
  data[key] = section;
  fs.writeFileSync(BASELINE_FILE, JSON.stringify(data, null, 2));
}

// Planted fault: the watermark is hidden with CSS in production instead of omitted from HTML,
// or carries role="status" / role="banner" in non-production environments.
test(`I116-AC3 (${EXPECTED_ENV}): HTML presence, label classes, text, and ARIA roles across all five page types`, async () => {
  const headingPos = {};
  for (const width of WIDTHS) {
    headingPos[width] = {};
    await withPage(width, async (page) => {
      for (const entry of PAGES) {
        const resp = await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        assert.equal(resp.status(), entry.status, `${entry.path} status`);
        const rawHtml = await resp.text();

        if (EXPECTED_ENV === "production") {
          assert.doesNotMatch(rawHtml, /env-watermark/, `${entry.path}: watermark class leaked into production HTML`);
          assert.doesNotMatch(
            rawHtml,
            /\bDEVELOPMENT\b|\bPREVIEW\b/,
            `${entry.path}: watermark word leaked into production HTML`,
          );
          assert.equal(
            await page.locator(".env-watermark").count(),
            0,
            `${entry.path}: watermark element rendered in production`,
          );
        } else {
          const expectedWord = EXPECTED_ENV.toUpperCase();
          const watermark = page.locator(".env-watermark");
          assert.equal(await watermark.count(), 1, `${entry.path} (${width}px): expected one .env-watermark element`);
          const label = watermark.locator(".env-watermark__label");
          assert.equal(
            await label.count(),
            1,
            `${entry.path} (${width}px): expected one .env-watermark__label inside .env-watermark`,
          );

          const info = await watermark.evaluate((el) => {
            const lbl = el.querySelector(".env-watermark__label");
            return {
              text: lbl ? lbl.textContent.trim() : "",
              hasOnHero: Boolean(lbl?.classList.contains("env-watermark__label--on-hero")),
              role: el.getAttribute("role"),
              childRoles: [...el.querySelectorAll("[role]")].map((c) => c.getAttribute("role")),
            };
          });
          assert.equal(info.text, expectedWord, `${entry.path}: watermark text was ${JSON.stringify(info.text)}`);
          assert.equal(
            info.hasOnHero,
            entry.onHero,
            `${entry.path}: expected .env-watermark__label--on-hero to be ${entry.onHero}`,
          );
          assert.notEqual(info.role, "status", `${entry.path}: watermark must not carry role="status"`);
          assert.notEqual(info.role, "banner", `${entry.path}: watermark must not carry role="banner"`);
          for (const childRole of info.childRoles) {
            assert.notEqual(childRole, "status", `${entry.path}: watermark child must not carry role="status"`);
            assert.notEqual(childRole, "banner", `${entry.path}: watermark child must not carry role="banner"`);
          }
        }

        const h1 = page.locator("h1").first();
        if (await h1.count()) {
          headingPos[width][entry.name] = await h1.evaluate((el) => {
            const r = el.getBoundingClientRect();
            return { top: Math.round(r.top), left: Math.round(r.left) };
          });
        }
      }
    });
  }

  if (BASELINE_FILE) {
    if (EXPECTED_ENV === "production") {
      writeBaselineSection("ac3", headingPos);
    } else {
      const baseline = readBaseline().ac3 || {};
      for (const width of WIDTHS) {
        for (const [name, base] of Object.entries(baseline[width] || {})) {
          const actual = headingPos[width][name];
          assert.deepEqual(
            actual,
            base,
            `${EXPECTED_ENV} at ${width}px on ${name}: h1 moved from (${base.left},${base.top}) to (${actual?.left},${actual?.top})`,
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
        const lbl = wm?.querySelector(".env-watermark__label");
        return {
          wmPointerEvents: wm ? getComputedStyle(wm).pointerEvents : "",
          labelPointerEvents: lbl ? getComputedStyle(lbl).pointerEvents : "",
          scrollWidth: document.documentElement.scrollWidth,
          clientWidth: document.documentElement.clientWidth,
        };
      });

      assert.equal(layout.wmPointerEvents, "none", `${width}px: .env-watermark must have pointer-events: none`);
      assert.equal(
        layout.labelPointerEvents,
        "none",
        `${width}px: .env-watermark__label must have pointer-events: none`,
      );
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

// Planted fault: the label is centered left to right but sits at the top of the band, or is drawn above the heading.
test(`I116-AC5 (${EXPECTED_ENV}): label centered in its band, min(12.5vw, 190px), 10 percent, behind the text, band height and heading unchanged`, async () => {
  if (EXPECTED_ENV === "preview") return;

  const headingPos = {};
  const baseline = EXPECTED_ENV === "development" ? readBaseline().ac5 || {} : {};

  for (const width of AC5_WIDTHS) {
    headingPos[width] = {};
    await withPage(width, async (page) => {
      for (const entry of AC5_PAGES) {
        await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        const h1 = page.locator("h1").first();
        await h1.waitFor();

        const pos = await h1.evaluate((el) => {
          const r = el.getBoundingClientRect();
          return { top: Math.round(r.top), left: Math.round(r.left) };
        });
        headingPos[width][entry.name] = pos;

        if (EXPECTED_ENV === "production") continue;

        if (baseline[width]?.[entry.name]) {
          const base = baseline[width][entry.name];
          assert.deepEqual(
            pos,
            base,
            `${entry.path} (${width}px): h1 moved from (${base.left},${base.top}) to (${pos.left},${pos.top})`,
          );
        }

        const m = await page.evaluate(() => {
          const label = document.querySelector(".env-watermark .env-watermark__label");
          const h1El = document.querySelector("h1");
          if (!label || !h1El) return null;
          // The band: the named hero of the page, else (404) the block of `main` that holds the heading.
          const band =
            h1El.closest(".hero, .brand-hero, .review-hero") ||
            [...document.querySelectorAll("main > *")].find((el) => el.contains(h1El) && !el.classList.contains("env-watermark"));
          if (!band) return { noBand: true };

          const range = document.createRange();
          range.selectNodeContents(label);
          const lr = range.getBoundingClientRect();
          const br = band.getBoundingClientRect();

          const parseAlpha = (color) => {
            const rgba = color.match(/rgba?\([^,]+,[^,]+,[^,]+(?:,\s*([0-9.]+))?\)/);
            if (rgba) return rgba[1] !== undefined ? parseFloat(rgba[1]) : 1;
            const slash = color.match(/\/\s*([0-9.]+)(%?)\s*\)/);
            if (slash) return slash[2] === "%" ? parseFloat(slash[1]) / 100 : parseFloat(slash[1]);
            return 1;
          };
          const rgb = (c) => (c.match(/[0-9.]+/g) || []).slice(0, 3).map(Number).join(",");
          const wm = label.closest(".env-watermark");
          const ls = getComputedStyle(label);
          let opacity = parseAlpha(ls.color);
          for (let el = label; el; el = el.parentElement) opacity *= parseFloat(getComputedStyle(el).opacity);

          // Text above the mark: with clicks allowed on the label for a moment, the element at the heading's
          // center is the heading, not the label.
          const hr = h1El.getBoundingClientRect();
          const prevPe = label.style.pointerEvents;
          const prevWmPe = wm.style.pointerEvents;
          wm.style.pointerEvents = "auto";
          label.style.pointerEvents = "auto";
          const probe = document.elementFromPoint(hr.left + hr.width / 2, hr.top + hr.height / 2);
          label.style.pointerEvents = prevPe;
          wm.style.pointerEvents = prevWmPe;
          const headingOnTop = Boolean(probe && h1El.contains(probe) && !label.contains(probe));

          const heightWith = br.height;
          const prev = wm.style.display;
          wm.style.display = "none";
          const heightWithout = band.getBoundingClientRect().height;
          wm.style.display = prev;

          return {
            dx: lr.left + lr.width / 2 - (br.left + br.width / 2),
            dy: lr.top + lr.height / 2 - (br.top + br.height / 2),
            fontSize: parseFloat(ls.fontSize),
            lines: Math.round(lr.height / parseFloat(ls.lineHeight === "normal" ? ls.fontSize : ls.lineHeight)),
            opacity,
            color: rgb(ls.color),
            bodyColor: rgb(getComputedStyle(document.body).color),
            heightWith,
            heightWithout,
            headingOnTop,
            scrollWidth: document.documentElement.scrollWidth,
            clientWidth: document.documentElement.clientWidth,
          };
        });

        const where = `${entry.path} (${width}px)`;
        assert.ok(m && !m.noBand, `${where}: missing watermark, h1, or band`);
        assert.ok(Math.abs(m.dx) <= 2, `${where}: label center is ${m.dx.toFixed(1)}px off the band center left to right`);
        assert.ok(Math.abs(m.dy) <= 2, `${where}: label center is ${m.dy.toFixed(1)}px off the band center top to bottom`);
        const expectedSize = Math.min(0.125 * width, 190);
        assert.ok(
          Math.abs(m.fontSize - expectedSize) <= 1,
          `${where}: label font size ${m.fontSize}px, expected min(12.5vw, 190px) = ${expectedSize.toFixed(1)}px`,
        );
        assert.ok(Math.abs(m.opacity - 0.10) <= 0.01, `${where}: effective opacity ${m.opacity.toFixed(3)}, expected 0.10`);
        const expectedColor = entry.onHero ? "255,255,255" : m.bodyColor;
        assert.equal(m.color, expectedColor, `${where}: label color rgb(${m.color}), expected rgb(${expectedColor})`);
        assert.ok(
          Math.abs(m.heightWith - m.heightWithout) <= 0.5,
          `${where}: band is ${m.heightWith}px tall with the label and ${m.heightWithout}px without it`,
        );
        assert.ok(m.headingOnTop, `${where}: the element at the heading's center is not the heading`);
        assert.ok(m.scrollWidth <= m.clientWidth, `${where}: sideways scroll ${m.scrollWidth} > ${m.clientWidth}`);
      }
    });
  }

  if (EXPECTED_ENV === "production") {
    writeBaselineSection("ac5", headingPos);
  }
});
