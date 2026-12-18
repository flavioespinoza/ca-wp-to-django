// An API that never answers, and focus after the browser's Back and Forward (issue #184, criteria I184-AC1 to I184-AC5).
//
// A request that never answers is one the test intercepts and leaves alone. Its waiting time passes on the page's own
// clock (`page.clock.runFor`), so no test sits through it. Every move is a real key press, and Back and Forward are the
// browser's own.
//
// Run it with `frontend/tests/acceptance/run-i29-e2e.sh`, which plants fixture group g6 (2 industries: Insurance with
// 12 brands and Finance with 1 brand, 13 in all) and runs it in the playwright container.
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#acceptance-criteria
import test from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import { chromium, firefox, webkit } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

const ENGINES = { chromium, webkit, firefox };
const API = "**/api/brands/**";
const ERROR_TEXT = "Could not load brands.";
const EMPTY = JSON.stringify({ count: 0, next: null, previous: null, results: [] });

let closeSites;
test.before(async () => {
  closeSites = await openSites();
});
test.after(() => {
  closeSites?.();
});

/** Run `fn` with a new page in one browser engine, then close the browser. */
async function withPage(engineType, fn) {
  const browser = await engineType.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    page.setDefaultTimeout(8000);
    await fn(page);
    await page.unrouteAll({ behavior: "ignoreErrors" });
  } finally {
    await browser.close();
  }
}

/** Answer each `/api/brands/` request from `plan`, in order: "pass", "never", or an answer to give. The rest pass.
 * `arrived(n)` resolves once the request numbered `n`, from 1, has reached the network. */
async function planRequests(page, plan) {
  let seen = 0;
  const waiting = [];
  await page.route(API, (route) => {
    const step = plan[seen++] ?? "pass";
    waiting.filter(({ n }) => n <= seen).forEach(({ resolve }) => resolve());
    if (step === "never") return undefined;
    return step === "pass" ? route.continue() : route.fulfill(step);
  });
  return {
    arrived: (n) => new Promise((resolve) => (seen >= n ? resolve() : waiting.push({ n, resolve }))),
  };
}

const openList = (page) => page.goto(`${DJANGO}/brand/`);
const cards = (page) => page.locator("article.card");
const errorPanel = (page) => page.locator(".status-message--error");

/** What the results region shows, and where the focus is. */
const view = (page) =>
  page.evaluate(() => {
    const active = document.activeElement;
    return {
      busy: document.querySelector(".brand-list__results").getAttribute("aria-busy"),
      error: document.querySelector(".status-message--error p")?.textContent ?? "",
      status: document.querySelector('[role="status"]').textContent.trim(),
      cards: document.querySelectorAll("article.card").length,
      focus: active.id || active.labels?.[0]?.textContent.trim() || active.textContent.trim().slice(0, 40) || active.tagName,
      onBody: active === document.body,
    };
  });

/** Wait for the error panel, and fail with what the page shows instead. */
async function expectError(page, engine) {
  await errorPanel(page)
    .waitFor()
    .catch(async () => assert.fail(`${engine}: no error after the wait, the page shows ${JSON.stringify(await view(page))}`));
  const now = await view(page);
  assert.equal(now.error, ERROR_TEXT, engine);
  assert.equal(now.status, ERROR_TEXT, `${engine}: the live region did not say the error`);
  assert.equal(now.busy, "false", engine);
  return now;
}

/** Press Tab until the focused element is `selector`, holding `text` when given. */
async function tabTo(page, selector, text = "", max = 80) {
  for (let presses = 0; presses < max; presses++) {
    await page.keyboard.press("Tab");
    const there = await page.evaluate(
      ([wanted, words]) => {
        const active = document.activeElement;
        const named = active.labels?.[0]?.textContent ?? active.textContent;
        return active.matches(wanted) && named.includes(words);
      },
      [selector, text],
    );
    if (there) return;
  }
  assert.fail(`Tab did not reach ${selector} ${text} in ${max} presses`);
}

const pageText = (page, text) => page.locator(".pagination__status", { hasText: text }).waitFor();

/** Go to page 2 with the keyboard. */
async function openPageTwo(page) {
  await openList(page);
  await cards(page).nth(11).waitFor();
  await tabTo(page, "button", "Next");
  await page.keyboard.press("Enter");
  await pageText(page, "Page 2 of 2");
}

// Planted fault: the request has no time limit.
test("I184-AC1: an API that never answers ends in the error with Retry, and Retry loads the list", async () => {
  for (const [engine, engineType] of Object.entries(ENGINES)) {
    await withPage(engineType, async (page) => {
      await page.clock.install();
      const { arrived } = await planRequests(page, ["never"]);
      await openList(page);
      await arrived(1);
      await page.locator(".status-message--loading").waitFor();
      await page.clock.runFor(60_000);
      await expectError(page, engine);
      await tabTo(page, "button", "Retry");
      await page.keyboard.press("Enter");
      await cards(page).nth(11).waitFor();
      const after = await view(page);
      assert.equal(after.focus, "brand-list-heading", engine);
      assert.equal(after.status, "12 of 13 brands", engine);
    });
  }
});

// Planted fault: the time limit stops when the first byte arrives, so half an answer loads forever.
test("I184-AC1: an answer that starts and never ends is the same error", async () => {
  const half = http.createServer((_, response) => {
    response.writeHead(200, { "Content-Type": "application/json" });
    response.write('{"count": 13, "results": [');
  });
  await new Promise((resolve) => half.listen(0, "127.0.0.1", resolve));
  try {
    await withPage(chromium, async (page) => {
      await page.clock.install();
      await page.route(API, (route) => route.continue({ url: `http://127.0.0.1:${half.address().port}/` }));
      // The browser reports this response under the address it was sent on to, so it is known by its kind.
      const started = page.waitForResponse((response) => response.request().resourceType() === "fetch");
      await openList(page);
      assert.equal((await started).status(), 200);
      assert.equal((await view(page)).busy, "true");
      await page.clock.runFor(60_000);
      await expectError(page, "chromium");
    });
  } finally {
    half.closeAllConnections();
    half.close();
  }
});

// Planted fault: the time limit of a request outlives it, or is too short for a slow answer.
test("I184-AC2: a slow answer still shows the list, and each request has a time limit of its own", async () => {
  await withPage(chromium, async (page) => {
    await page.clock.install();
    let letThrough;
    const held = new Promise((resolve) => (letThrough = resolve));
    let seen = 0;
    const second = new Promise((resolve) => {
      page.route(API, async (route) => {
        seen += 1;
        if (seen === 1) return;
        resolve();
        await held;
        await route.continue();
      });
    });
    await openList(page);
    await page.locator(".status-message--loading").waitFor();
    await page.clock.runFor(10_000);
    assert.equal((await view(page)).busy, "true", "10 seconds is still a slow answer, not a failure");

    await tabTo(page, "input", "Insurance");
    await page.keyboard.press("Space");
    await second;
    await page.clock.runFor(10_000);
    const waiting = await view(page);
    assert.equal(waiting.error, "", "the time limit of the first request ended the second");
    assert.equal(waiting.busy, "true");

    letThrough();
    await cards(page).nth(11).waitFor();
    await page.clock.runFor(60_000);
    const after = await view(page);
    assert.equal(after.error, "", "the time limit fired after the answer had come");
    assert.equal(after.cards, 12);
  });
});

// Planted fault: the old cards stay dimmed forever when a filter's request never answers.
test("I184-AC3: a filter whose request never answers ends in the error, and focus stays on the filter", async () => {
  await withPage(chromium, async (page) => {
    await page.clock.install();
    const { arrived } = await planRequests(page, ["pass", "never"]);
    await openList(page);
    await cards(page).nth(11).waitFor();
    await tabTo(page, "input", "Finance");
    await page.keyboard.press("Space");
    await arrived(2);
    await page.clock.runFor(60_000);
    const after = await expectError(page, "chromium");
    assert.equal(after.cards, 0);
    assert.equal(after.focus, "Finance");
  });
});

// Planted fault: Back redraws the list and nothing moves the focus off a control that goes away.
test("I184-AC4: Back with Previous focused, and Forward with Next focused, move focus to the results heading", async () => {
  for (const [engine, engineType] of Object.entries(ENGINES)) {
    await withPage(engineType, async (page) => {
      await openPageTwo(page);
      await tabTo(page, "button", "Previous");
      await page.goBack();
      await pageText(page, "Page 1 of 2");
      assert.equal((await view(page)).focus, "brand-list-heading", `${engine}: after Back`);

      await tabTo(page, "button", "Next");
      await page.goForward();
      await pageText(page, "Page 2 of 2");
      assert.equal((await view(page)).focus, "brand-list-heading", `${engine}: after Forward`);
    });
  }
});

// Planted fault: the new page number is drawn over the old rows first, and the loading state comes in a later draw. A
// control that takes the focus in between goes away with it.
test("I184-AC4: once the next page is asked for, no control of the old page can take the focus", async () => {
  await withPage(chromium, async (page) => {
    await openList(page);
    await cards(page).nth(11).waitFor();
    await page.evaluate(() => {
      window.__overOldRows = 0;
      new MutationObserver(() => {
        const paging = document.querySelector(".pagination__status")?.textContent ?? "";
        if (!paging.startsWith("Page 2") || document.querySelectorAll("article.card").length !== 12) return;
        window.__overOldRows += 1;
        document.querySelector(".pagination button").focus();
      }).observe(document.getElementById("brand-list-root"), { childList: true, subtree: true, characterData: true });
    });
    await tabTo(page, "button", "Next");
    await page.keyboard.press("Enter");
    await page.waitForFunction(() => document.querySelectorAll("article.card").length === 1);
    const { focus } = await view(page);
    assert.deepEqual({ overOldRows: await page.evaluate(() => window.__overOldRows), focus }, { overOldRows: 0, focus: "brand-list-heading" });
  });
});

// Planted fault: only the paging buttons are looked after.
for (const { name, plan, reach } of [
  {
    name: "a card's link",
    plan: [],
    reach: (page) => tabTo(page, "article.card a"),
  },
  {
    name: "Clear filters",
    plan: ["pass", { contentType: "application/json", body: EMPTY }],
    reach: (page) => tabTo(page, "button", "Clear filters"),
  },
  {
    name: "Retry",
    plan: ["pass", { status: 500, body: "error" }],
    reach: (page) => tabTo(page, "button", "Retry"),
  },
]) {
  test(`I184-AC4: Back with ${name} focused moves focus to the results heading`, async () => {
    await withPage(chromium, async (page) => {
      const { arrived } = await planRequests(page, plan);
      await openList(page);
      await cards(page).nth(11).waitFor();
      await tabTo(page, "input", "Finance");
      await page.keyboard.press("Space");
      await arrived(2);
      await page.waitForFunction(() => document.querySelector(".brand-list__results").ariaBusy === "false");
      await reach(page);
      await page.goBack();
      await cards(page).nth(11).waitFor();
      assert.equal((await view(page)).focus, "brand-list-heading");
    });
  });
}

// Planted fault: every Back moves the focus, even from a control that is still there.
test("I184-AC5: Back leaves focus on a filter, which is still there, and on nothing when nothing had it", async () => {
  await withPage(chromium, async (page) => {
    await openList(page);
    await cards(page).nth(11).waitFor();
    await tabTo(page, "input", "Finance");
    await page.keyboard.press("Space");
    await page.locator('[role="status"]', { hasText: "1 brand" }).waitFor();
    await page.goBack();
    await cards(page).nth(11).waitFor();
    assert.equal((await view(page)).focus, "Finance");

    await page.goForward();
    await page.locator('[role="status"]', { hasText: "1 brand" }).waitFor();
    await page.evaluate(() => document.activeElement.blur());
    await page.goBack();
    await cards(page).nth(11).waitFor();
    assert.equal((await view(page)).onBody, true);
  });
});
