// Non-production environment watermark on server-rendered pages (issue #116, criteria I116-AC3, I116-AC4, I116-AC5).
//
// Checks raw HTML, interaction, and responsive text-box geometry in Chromium for `EXPECTED_ENV`
// (`production`, `development`, or `preview`):
// - In `production`: no watermark element or text anywhere in the HTML, and records each page's h1 position.
// - In `development` / `preview`: real text `DEVELOPMENT` or `PREVIEW` inside `.env-watermark .env-watermark__label`
//   (with `.env-watermark__label--on-hero` on `.hero` pages) on /, /brand/, /brand/<slug>/, /review/<slug>/, and 404
//   without role="status" or role="banner"; pointer-events: none passthrough, Tab skips the watermark,
//   scrollWidth <= clientWidth at 320px, and h1 does not move relative to `production`.
// - In `development` (I116-AC5): across 320, 390, 768, 1024, 1280, and 1920px on /, /brand/, and /brand/<slug>/
//   (without the green banner), Range text boxes of the label touch no visible page text box, h1 stays where
//   `production` has it, wide widths align the label right edge to the container right edge at 0.8..1.2x h1 size
//   and 0.5 opacity, narrow widths place it above the heading and smaller than h1, and opacity is 0.7 when small
//   on the banner and 0.5 at every size on a page without the banner.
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
const AC5_WIDTHS = [320, 390, 768, 1024, 1280, 1920];
const PAGES = [
  { name: "home", path: "/", status: 200, onHero: true },
  { name: "brands", path: "/brand/", status: 200, onHero: true },
  { name: "brand", path: "/brand/acme-insurance/", status: 200, onHero: false },
  { name: "review", path: "/review/great-service/", status: 200, onHero: false },
  { name: "not-found", path: "/no-such-page/", status: 404, onHero: false },
];
const AC5_PAGES = PAGES.filter((p) => ["home", "brands", "brand"].includes(p.name));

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

// Planted fault: the label stays at the right at 390 pixels and covers the heading.
test(`I116-AC5 (${EXPECTED_ENV}): responsive placement, Range text-box non-overlap, size ratio, opacity, and heading stability on banner and non-banner pages`, async () => {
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

        const metrics = await page.evaluate(() => {
          const wm = document.querySelector(".env-watermark");
          const label = wm?.querySelector(".env-watermark__label");
          const h1El = document.querySelector("h1");
          const container =
            label?.closest(".container") || document.querySelector(".hero .container, .brand-hero .container");
          if (!wm || !label || !h1El || !container) return null;

          const rectObj = (r) => ({ left: r.left, right: r.right, top: r.top, bottom: r.bottom });
          const isHidden = (el) => {
            for (let cur = el; cur && cur.nodeType === 1; cur = cur.parentElement) {
              if (cur.classList.contains("visually-hidden")) return true;
              const s = getComputedStyle(cur);
              if (s.display === "none" || s.visibility === "hidden" || parseFloat(s.opacity) === 0) return true;
              if (s.overflow === "hidden") {
                const r = cur.getBoundingClientRect();
                if (r.width <= 1 && r.height <= 1) return true;
              }
            }
            return false;
          };

          const textRectsOf = (root, excludeSelector) => {
            const rects = [];
            const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
            let node;
            while ((node = walker.nextNode())) {
              if (!node.nodeValue || !node.nodeValue.trim()) continue;
              const parent = node.parentElement;
              if (!parent) continue;
              if (["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE"].includes(parent.tagName)) continue;
              if (excludeSelector && parent.closest(excludeSelector)) continue;
              if (isHidden(parent)) continue;
              const range = document.createRange();
              range.selectNodeContents(node);
              for (const r of range.getClientRects()) {
                if (r.width > 0 && r.height > 0) {
                  rects.push({
                    ...rectObj(r),
                    snippet: node.nodeValue.trim().slice(0, 40),
                    tag: parent.tagName.toLowerCase(),
                  });
                }
              }
            }
            return rects;
          };

          const unionBox = (rects) => ({
            left: Math.min(...rects.map((r) => r.left)),
            right: Math.max(...rects.map((r) => r.right)),
            top: Math.min(...rects.map((r) => r.top)),
            bottom: Math.max(...rects.map((r) => r.bottom)),
          });

          const parseAlpha = (color) => {
            const rgba = color.match(/rgba?\([^,]+,[^,]+,[^,]+(?:,\s*([0-9.]+))?\)/);
            if (rgba) return rgba[1] !== undefined ? parseFloat(rgba[1]) : 1;
            const slash = color.match(/\/\s*([0-9.]+)(%?)\s*\)/);
            if (slash) return slash[2] === "%" ? parseFloat(slash[1]) / 100 : parseFloat(slash[1]);
            return 1;
          };

          const labelRects = textRectsOf(label, null);
          const h1Rects = textRectsOf(h1El, null);
          const pageTextRects = textRectsOf(document.body, ".env-watermark");

          const overlaps = [];
          for (const lr of labelRects) {
            for (const pr of pageTextRects) {
              if (lr.left < pr.right && pr.left < lr.right && lr.top < pr.bottom && pr.top < lr.bottom) {
                overlaps.push({ label: lr, page: pr });
              }
            }
          }

          const wmStyle = getComputedStyle(wm);
          const labelStyle = getComputedStyle(label);
          const h1Style = getComputedStyle(h1El);
          const containerStyle = getComputedStyle(container);
          const containerRect = container.getBoundingClientRect();

          const effectiveOpacity =
            parseFloat(wmStyle.opacity) * parseFloat(labelStyle.opacity) * parseAlpha(labelStyle.color);

          return {
            labelBox: labelRects.length ? unionBox(labelRects) : null,
            h1Box: h1Rects.length ? unionBox(h1Rects) : null,
            containerContentRight: containerRect.right - parseFloat(containerStyle.paddingRight),
            labelFontSize: parseFloat(labelStyle.fontSize),
            h1FontSize: parseFloat(h1Style.fontSize),
            effectiveOpacity,
            overlaps,
          };
        });

        assert.ok(metrics && metrics.labelBox && metrics.h1Box, `${entry.path} (${width}px): missing watermark or h1`);
        assert.deepEqual(
          metrics.overlaps,
          [],
          `${entry.path} (${width}px): watermark label text box overlapped page text: ${JSON.stringify(metrics.overlaps.slice(0, 3))}`,
        );

        if (width === 1280 || width === 1920) {
          const rightDiff = Math.abs(metrics.labelBox.right - metrics.containerContentRight);
          assert.ok(
            rightDiff <= 8,
            `${entry.path} (${width}px): label right (${metrics.labelBox.right.toFixed(1)}) did not align with container right (${metrics.containerContentRight.toFixed(1)})`,
          );
          const ratio = metrics.labelFontSize / metrics.h1FontSize;
          assert.ok(
            ratio >= 0.8 && ratio <= 1.2,
            `${entry.path} (${width}px): label/h1 font-size ratio ${ratio.toFixed(3)} outside [0.8, 1.2]`,
          );
          assert.ok(
            Math.abs(metrics.effectiveOpacity - 0.5) <= 0.02,
            `${entry.path} (${width}px): expected opacity ~0.5 when big, got ${metrics.effectiveOpacity.toFixed(3)}`,
          );
        }

        if (width === 320 || width === 390) {
          assert.ok(
            metrics.labelBox.bottom <= metrics.h1Box.top + 1,
            `${entry.path} (${width}px): label bottom (${metrics.labelBox.bottom.toFixed(1)}) must end above h1 top (${metrics.h1Box.top.toFixed(1)})`,
          );
          assert.ok(
            metrics.labelFontSize < metrics.h1FontSize,
            `${entry.path} (${width}px): label font-size (${metrics.labelFontSize}) must be smaller than h1 (${metrics.h1FontSize})`,
          );
          const expectedSmallOpacity = entry.onHero ? 0.7 : 0.5;
          assert.ok(
            Math.abs(metrics.effectiveOpacity - expectedSmallOpacity) <= 0.02,
            `${entry.path} (${width}px): expected opacity ~${expectedSmallOpacity} when small, got ${metrics.effectiveOpacity.toFixed(3)}`,
          );
        }

        if (!entry.onHero) {
          assert.ok(
            Math.abs(metrics.effectiveOpacity - 0.5) <= 0.02,
            `${entry.path} (${width}px): expected opacity ~0.5 at every size off-banner, got ${metrics.effectiveOpacity.toFixed(3)}`,
          );
        }
      }
    });
  }

  if (EXPECTED_ENV === "production") {
    writeBaselineSection("ac5", headingPos);
  }
});
