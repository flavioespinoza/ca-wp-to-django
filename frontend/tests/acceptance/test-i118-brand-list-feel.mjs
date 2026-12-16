// Brand list feel: scroll restoration on Back, dimmed inert reload state, quoted review attribution,
// singular "1 brand" status count, and single-page pagination hiding (issue #118, criteria I118-AC1 to I118-AC5).
//
// Real Chromium, WebKit, and Firefox for I118-AC1 (Back scroll restoration) and I118-AC2 (dimmed inert cards
// and reload failure recovery); real keyboard presses (Tab, Space, Enter) and state-based waits (never fixed pauses).
//
// Run it with `frontend/tests/acceptance/run-i29-e2e.sh`, which plants fixture group g6 (2 industries: Insurance
// with 12 brands and Finance with 1 brand, 13 total, each with a top review by "Jane Doe") and runs it in the
// playwright container.
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#acceptance-criteria
import test from "node:test";
import assert from "node:assert/strict";
import { chromium, firefox, webkit } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

const BASE_URL = DJANGO;
const ENGINES = { chromium, webkit, firefox };
const ERROR_TEXT = "Could not load brands.";

let closeSites;
test.before(async () => {
  closeSites = await openSites();
});
test.after(() => {
  closeSites?.();
});

/** Press Tab until the focused element passes `check` inside the page; return press count. */
async function tabUntil(page, check, arg, max = 80) {
  for (let presses = 1; presses <= max; presses++) {
    await page.keyboard.press("Tab");
    if (await page.evaluate(check, arg)) return presses;
  }
  assert.fail(`Tab did not reach the expected control within ${max} presses`);
}

const isCheckbox = (label) => {
  const a = document.activeElement;
  return a?.tagName === "INPUT" && a.type === "checkbox" && a.labels?.[0]?.textContent.trim() === label;
};

/** Open a fresh browser context and page in `engineType` and unroute cleanly before closing. */
async function withEnginePage(engineType, viewport, fn) {
  const browser = await engineType.launch();
  try {
    const context = await browser.newContext({ viewport });
    const page = await context.newPage();
    page.setDefaultTimeout(10000);
    try {
      return await fn(page, context);
    } finally {
      await page.unrouteAll({ behavior: "ignoreErrors" }).catch(() => {});
      await context.close();
    }
  } finally {
    await browser.close();
  }
}

// Planted fault: /brand/ does not save or restore scroll position after the async brand fetch renders.
test("I118-AC1: Back from a brand page restores scroll near the clicked card at 390px in Chromium, WebKit, and Firefox", async () => {
  for (const [engine, engineType] of Object.entries(ENGINES)) {
    await withEnginePage(engineType, { width: 390, height: 844 }, async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "load" });
      await page.locator("article.card").nth(11).waitFor();

      // Disable bfcache across Chromium, Firefox, and WebKit without intercepting /brand/ via route.fetch(),
      // and tag the initial JS window so we can prove Back performs a fresh document load.
      await page.evaluate(() => {
        window.__firstVisit = true;
        window.addEventListener("unload", () => {});
        if (navigator.locks) {
          navigator.locks.request("disable-bfcache", () => new Promise(() => {}));
        }
      });

      const lastCard = page.locator("article.card").last();
      await lastCard.scrollIntoViewIfNeeded();
      await page.waitForFunction(() => window.scrollY > 300);
      const beforeY = await page.evaluate(() => window.scrollY);
      assert.ok(beforeY > 300, `${engine}: expected scrollY > 300 before navigation, got ${beforeY}`);

      await Promise.all([
        page.waitForURL(/\/brand\/[^/]+\/$/),
        lastCard.locator('a[href^="/brand/"]').first().click(),
      ]);
      await page.locator("h1").waitFor();

      // Gate the /api/brands/ fetch triggered by Back so we can prove:
      // 1) Back did NOT restore a frozen bfcache page (window.__firstVisit is gone and /api/brands/ fired), and
      // 2) Native browser scroll restoration could not reach beforeY while the async cards were not yet rendered.
      let releaseBackGate;
      let markBackFetchArrived;
      const backGate = new Promise((resolve) => {
        releaseBackGate = resolve;
      });
      const backFetchArrived = new Promise((resolve) => {
        markBackFetchArrived = resolve;
      });
      let backFetchCount = 0;

      await page.route("**/api/brands/**", async (route) => {
        backFetchCount += 1;
        if (backFetchCount === 1) {
          markBackFetchArrived();
          await backGate;
        }
        await route.continue();
      });

      try {
        await Promise.all([
          page.waitForURL(/\/brand\/$/),
          page.goBack({ waitUntil: "domcontentloaded" }),
        ]);
        await backFetchArrived;

        const beforeCards = await page.evaluate(() => ({
          firstVisitStillSet: Boolean(window.__firstVisit),
          cardCount: document.querySelectorAll("article.card").length,
          scrollY: window.scrollY,
        }));
        assert.equal(
          beforeCards.firstVisitStillSet,
          false,
          `${engine}: Back reused bfcache instead of reloading /brand/`,
        );
        assert.equal(
          beforeCards.cardCount,
          0,
          `${engine}: expected 0 cards before /api/brands/ resolved on Back`,
        );
        assert.ok(
          beforeCards.scrollY < beforeY - 250,
          `${engine}: scrollY was already ${beforeCards.scrollY} before cards rendered (expected < ${beforeY - 250})`,
        );
      } finally {
        releaseBackGate();
      }

      await page.locator("article.card").nth(11).waitFor();
      await page.waitForFunction((target) => Math.abs(window.scrollY - target) < 250, beforeY);

      const afterY = await page.evaluate(() => window.scrollY);
      assert.ok(
        Math.abs(afterY - beforeY) < 250,
        `${engine}: scrollY after Back was ${afterY}, expected near ${beforeY} (not top of page)`,
      );
    });
  }
});

// Planted fault: loading state unmounts the previous card list and replaces it with "Loading brands",
// or omits inert / .brand-list__grid--loading, or loses focus when a delayed reload fails.
test("I118-AC2: delayed filter reload dims stale cards with inert, keeps controls steady, and recovers cleanly on 500 in Chromium, WebKit, and Firefox", async () => {
  for (const [engine, engineType] of Object.entries(ENGINES)) {
    await withEnginePage(engineType, { width: 1280, height: 900 }, async (page) => {
      let seen = 0;
      let releaseGate;
      let markArrived;
      const gate = new Promise((resolve) => {
        releaseGate = resolve;
      });
      const arrived = new Promise((resolve) => {
        markArrived = resolve;
      });

      await page.route("**/api/brands/**", async (route) => {
        seen += 1;
        if (seen === 2) {
          markArrived();
          await gate;
          return route.fulfill({ status: 500, body: "error" });
        }
        return route.continue();
      });

      try {
        await page.goto(`${BASE_URL}/brand/`, { waitUntil: "load" });
        await page.locator("article.card").first().waitFor();
        const initialCount = await page.locator("article.card").count();
        assert.ok(initialCount > 0, `${engine}: expected initial cards`);

        const controlsTopBefore = await page
          .locator(".brand-list__controls")
          .evaluate((el) => Math.round(el.getBoundingClientRect().top));

        await tabUntil(page, isCheckbox, "Finance");
        await page.keyboard.press("Space");
        await arrived;

        await page.waitForFunction(
          () => document.querySelector(".brand-list__results")?.getAttribute("aria-busy") === "true",
        );
        // Wait for the opacity transition on .brand-list__grid--loading to drop below 1 (state-based, no fixed pause).
        await page.waitForFunction(() => {
          const grid = document.querySelector(".brand-list__grid--loading");
          return Boolean(grid) && parseFloat(getComputedStyle(grid).opacity) < 1;
        });

        const during = await page.evaluate(() => {
          const results = document.querySelector(".brand-list__results");
          const loadingGrid = document.querySelector(".brand-list__grid--loading");
          const cards = document.querySelectorAll("article.card");
          const inertHolder = loadingGrid?.hasAttribute("inert")
            ? loadingGrid
            : document.querySelector(".brand-list__results [inert]");
          const controlsTop = Math.round(document.querySelector(".brand-list__controls").getBoundingClientRect().top);
          return {
            cardCount: cards.length,
            hasLoadingClass: Boolean(loadingGrid),
            opacity: loadingGrid ? parseFloat(getComputedStyle(loadingGrid).opacity) : 1,
            hasInert: Boolean(inertHolder && inertHolder.querySelector("article.card")),
            hasInitialLoadingMsg: Boolean(document.querySelector(".status-message--loading")),
            controlsTop,
            ariaBusy: results?.getAttribute("aria-busy"),
          };
        });

        assert.equal(during.ariaBusy, "true", `${engine}: results region must have aria-busy="true"`);
        assert.equal(during.cardCount, initialCount, `${engine}: stale cards unmounted during reload`);
        assert.equal(during.hasInitialLoadingMsg, false, `${engine}: initial Loading brands panel replaced stale cards`);
        assert.equal(during.hasLoadingClass, true, `${engine}: missing .brand-list__grid--loading class`);
        assert.ok(during.opacity < 1, `${engine}: dimmed grid opacity should be < 1, got ${during.opacity}`);
        assert.equal(during.hasInert, true, `${engine}: stale card list must carry inert`);
        assert.equal(during.controlsTop, controlsTopBefore, `${engine}: filter controls shifted vertically while loading`);

        // Verify keyboard Tab cannot enter any stale card link while inert is active.
        let enteredStaleCard = false;
        for (let i = 0; i < 6; i++) {
          await page.keyboard.press("Tab");
          const inCard = await page.evaluate(() => Boolean(document.activeElement?.closest("article.card")));
          if (inCard) {
            enteredStaleCard = true;
            break;
          }
        }
        assert.equal(enteredStaleCard, false, `${engine}: Tab moved focus into an inert stale card`);

        // Move focus to the Sort by control to verify focus stays on a control when the reload fails.
        const sortSelect = page.getByLabel("Sort by");
        await tabUntil(page, () => document.activeElement === document.querySelector("select.sort-control"));
        assert.equal(await sortSelect.evaluate((el) => document.activeElement === el), true);
      } finally {
        releaseGate();
      }

      await page.locator(".status-message--error").waitFor();

      const afterError = await page.evaluate(() => ({
        cardCount: document.querySelectorAll("article.card").length,
        errorText: document.querySelector(".status-message--error")?.textContent?.trim() || "",
        statusText: document.querySelector('[role="status"]')?.textContent?.trim() || "",
        hasRetry: Boolean([...document.querySelectorAll("button")].find((b) => b.textContent.trim() === "Retry")),
        activeTag: document.activeElement?.tagName,
      }));

      assert.equal(afterError.cardCount, 0, `${engine}: stale cards must unmount on error`);
      assert.match(afterError.errorText, /Could not load brands\./, `${engine}: missing error message`);
      assert.equal(afterError.hasRetry, true, `${engine}: missing Retry button`);
      assert.equal(afterError.statusText, ERROR_TEXT, `${engine}: live region did not announce error`);
      assert.notEqual(afterError.activeTag, "BODY", `${engine}: focus fell to document.body after reload failure`);
    });
  }
});

// Planted fault: .card__snippet prints the snippet and reviewer name without quotation marks or "Review by".
test("I118-AC3: brand card wraps top review snippet in quotation marks and prefixes reviewer link with Review by", async () => {
  await withEnginePage(chromium, { width: 1280, height: 900 }, async (page) => {
    await page.goto(`${BASE_URL}/brand/`, { waitUntil: "load" });
    await page.locator("article.card").first().waitFor();

    const snippet = page.locator("article.card").first().locator(".card__snippet");
    assert.equal(await snippet.count(), 1, "expected .card__snippet on rated brand card");
    const info = await snippet.evaluate((el) => {
      const link = el.querySelector('a[href^="/review/"]');
      const fullText = el.textContent.trim();
      const linkText = link?.textContent?.trim() || "";
      const beforeLink = link ? fullText.slice(0, fullText.indexOf(linkText)) : "";
      return { fullText, href: link?.getAttribute("href") || "", linkText, beforeLink };
    });

    assert.match(info.href, /^\/review\/[^/]+\/$/, `expected link to /review/<slug>/, got ${info.href}`);
    assert.equal(info.linkText, "Jane Doe", `expected reviewer link text "Jane Doe", got ${JSON.stringify(info.linkText)}`);
    assert.match(info.fullText, /["\u201c].+["\u201d]/, `snippet text not wrapped in quotation marks: ${JSON.stringify(info.fullText)}`);
    assert.match(info.beforeLink, /Review by\s*$/, `expected "Review by" before reviewer link, got ${JSON.stringify(info.beforeLink)}`);
  });
});

// Planted fault: [role="status"] always formats "1 of 1 brands" when one brand matches.
test('I118-AC4: status live region announces "1 brand" for one match and "<shown> of <total> brands" for partial page', async () => {
  await withEnginePage(chromium, { width: 1280, height: 900 }, async (page) => {
    await page.goto(`${BASE_URL}/brand/`, { waitUntil: "load" });
    await page.locator("article.card").first().waitFor();

    // Unfiltered partial page: 12 shown of 13 total.
    await page.waitForFunction(
      () => document.querySelector('[role="status"]')?.textContent?.trim() === "12 of 13 brands",
    );
    assert.equal((await page.locator('[role="status"]').textContent()).trim(), "12 of 13 brands");

    // Filter to Finance (1 brand) via keyboard.
    await page.evaluate(() => {
      const status = document.querySelector('[role="status"]');
      window.__statusHistory = [status.textContent.trim()];
      new MutationObserver(() => {
        const now = status.textContent.trim();
        if (now !== window.__statusHistory.at(-1)) window.__statusHistory.push(now);
      }).observe(status, { childList: true, characterData: true, subtree: true });
    });

    await tabUntil(page, isCheckbox, "Finance");
    await page.keyboard.press("Space");
    await page.waitForFunction(() => document.querySelectorAll("article.card").length === 1);
    await page.waitForFunction(() => document.querySelector('[role="status"]')?.textContent?.trim() === "1 brand");

    const statusText = (await page.locator('[role="status"]').textContent()).trim();
    assert.equal(statusText, "1 brand");
    assert.notEqual(statusText, "1 of 1 brands");
    const announcements = await page.evaluate(() => window.__statusHistory.filter((t) => t === "1 brand"));
    assert.equal(announcements.length, 1, `expected "1 brand" announced once, got ${announcements.length}`);
  });
});

// Planted fault: ListPagination renders "Page 1 of 1" and disabled buttons when totalPages === 1.
test("I118-AC5: single-page results omit nav.pagination while multi-page results render pagination", async () => {
  await withEnginePage(chromium, { width: 1280, height: 900 }, async (page) => {
    await page.goto(`${BASE_URL}/brand/`, { waitUntil: "load" });
    await page.locator("article.card").first().waitFor();

    // 13 brands span 2 pages: pagination must render.
    assert.equal(await page.locator("nav.pagination").count(), 1, "expected nav.pagination for 13 brands");
    assert.match(await page.locator("nav.pagination").textContent(), /Page 1 of 2/);
    assert.equal(await page.getByRole("button", { name: "Previous" }).count(), 1);
    assert.equal(await page.getByRole("button", { name: "Next" }).count(), 1);

    // Filter to Finance (1 brand, fits on 1 page): pagination must be absent.
    await tabUntil(page, isCheckbox, "Finance");
    await page.keyboard.press("Space");
    await page.waitForFunction(() => document.querySelectorAll("article.card").length === 1);

    assert.equal(await page.locator("nav.pagination").count(), 0, "nav.pagination must not render on a single page");
    assert.equal(await page.getByRole("button", { name: "Previous" }).count(), 0);
    assert.equal(await page.getByRole("button", { name: "Next" }).count(), 0);
    assert.doesNotMatch(await page.locator("body").textContent(), /Page 1 of 1/);
  });
});
