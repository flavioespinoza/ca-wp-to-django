// Keyboard focus after Clear filters and Retry, and a failed load read out (issue #117, criteria I117-AC1 to I117-AC5).
//
// Real Chromium, the keyboard only: every move is a real Tab, Space, or Enter press, never element.focus().
// The API is made to answer 500 or to wait by intercepting `/api/brands/` in the browser, as test-i29-module-420.mjs does.
//
// Run it with `frontend/tests/acceptance/run-i29-e2e.sh`, which plants this file's rows (group g5: industries Insurance and
// Telecom, three Insurance brands; Telecom has none, so checking it gives the empty state) and runs it in the playwright container.
//
// PLANT=<name> adds a fault to the page from outside, to prove a test can catch it: focus-on-load (I117-AC5),
// second-live-region (the count in a second live region), error-text-twice (the error also read out, but shown twice).
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#acceptance-criteria
import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

// Chromium upgrades a plain http address that is not localhost to https, so the page is read at localhost:8000,
// passed straight through to the `web` service by `openSites`, as the browser tests of issue #111 do.
const BASE_URL = DJANGO;
const PLANT = process.env.PLANT || "";
const WIDTHS = [320, 390, 768, 1280];
const ERROR_TEXT = "Could not load brands.";
const COUNT_TEXT = "3 of 3 brands";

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

/** Open the brands page at one width. `plan` lists what each `/api/brands/` request meets, in order; the rest pass.
 * A step is "pass", "500", or { gate: true, then: "pass" | "500" }, which waits until `release()` is called. */
async function openPage(width, plan) {
  const context = await browser.newContext({ viewport: { width, height: 900 } });
  const page = await context.newPage();
  page.setDefaultTimeout(8000);
  const waiting = [];
  let seen = 0;
  let nextGate;
  const gates = [];
  await page.route("**/api/brands/**", async (route) => {
    const step = plan[seen++] ?? "pass";
    if (typeof step === "object") {
      let release;
      const open = new Promise((resolve) => (release = resolve));
      gates.push({ release });
      nextGate?.();
      await open;
      return step.then === "500" ? route.fulfill({ status: 500, body: "error" }) : route.continue();
    }
    return step === "500" ? route.fulfill({ status: 500, body: "error" }) : route.continue();
  });
  if (PLANT === "focus-on-load") {
    await page.addInitScript(() => {
      new MutationObserver(() => document.getElementById("brand-list-heading")?.focus()).observe(document, {
        childList: true,
        subtree: true,
      });
    });
  }
  if (PLANT === "second-live-region") {
    await page.addInitScript(() => {
      new MutationObserver(() => {
        const status = document.querySelector('[role="status"]');
        if (status && !document.getElementById("planted-live")) {
          const extra = document.createElement("p");
          extra.id = "planted-live";
          extra.setAttribute("aria-live", "polite");
          extra.textContent = "planted";
          status.after(extra);
        }
      }).observe(document, { childList: true, subtree: true });
    });
  }
  if (PLANT === "error-text-twice") {
    await page.addInitScript(() => {
      new MutationObserver(() => {
        const box = document.querySelector(".status-message--error");
        if (box && !document.getElementById("planted-error")) {
          const extra = document.createElement("span");
          extra.id = "planted-error";
          extra.textContent = "Could not load brands.";
          box.append(extra);
          const hidden = document.createElement("span");
          hidden.className = "visually-hidden";
          hidden.textContent = "Could not load brands.";
          document.querySelector('[role="status"]').append(hidden);
        }
      }).observe(document, { childList: true, subtree: true });
    });
  }
  /** Resolves once a gated request has arrived, so the page is known to be loading. */
  const gateArrived = () =>
    new Promise((resolve) => {
      if (gates.length) resolve();
      else nextGate = resolve;
    });
  await page.goto(`${BASE_URL}/brand/`);
  return {
    page,
    context,
    gateArrived,
    release: () => gates.at(-1).release(),
    close: () => context.close(),
    waiting,
  };
}

/** Press Tab until the focused element passes `test` (run in the page); return how many presses it took. */
async function tabUntil(page, test, arg, max = 80) {
  for (let presses = 1; presses <= max; presses++) {
    await page.keyboard.press("Tab");
    if (await page.evaluate(test, arg)) return presses;
  }
  assert.fail(`Tab did not reach the control within ${max} presses`);
}

/** Wait up to one second for the page to reach the state about to be asserted; React draws a state a moment after the request leaves. */
const until = (page, check, arg) => page.waitForFunction(check, arg, { timeout: 1000, polling: 25 });
const statusIs = (text) => document.querySelector('[role="status"]').textContent.trim() === text;
const resultsBusy = () => document.querySelector(".brand-list__results")?.getAttribute("aria-busy") === "true";

const isButton = (name) => (label) => {
  const a = document.activeElement;
  return a?.tagName === "BUTTON" && a.textContent.trim() === label;
};
const isCheckbox = (label) => {
  const a = document.activeElement;
  return a?.tagName === "INPUT" && a.type === "checkbox" && a.labels?.[0]?.textContent.trim() === label;
};

/** What has focus now: its id, its tag, and whether it is the results heading. */
const focused = (page) =>
  page.evaluate(() => ({
    id: document.activeElement?.id || "",
    tag: document.activeElement?.tagName,
    heading: document.activeElement === document.getElementById("brand-list-heading"),
  }));

/** Record every text the live region takes, in order, in `window.__texts`. */
const watchStatus = (page) =>
  page.evaluate(() => {
    const status = document.querySelector('[role="status"]');
    window.__texts = [status.textContent.trim()];
    new MutationObserver(() => {
      const now = status.textContent.trim();
      if (now !== window.__texts.at(-1)) window.__texts.push(now);
    }).observe(status, { childList: true, characterData: true, subtree: true });
  });
const texts = (page) => page.evaluate(() => window.__texts);

/** Reach the empty state with the keyboard (Tab to Telecom, Space), then Tab to Clear filters. Nothing is pressed after. */
async function toClearFilters(page) {
  await page.locator("article.card").first().waitFor();
  await tabUntil(page, isCheckbox, "Telecom");
  await page.keyboard.press("Space");
  await page.locator(".status-message--empty").waitFor();
  await tabUntil(page, isButton("Clear filters"), "Clear filters");
}

/** Reach the error state (the first request answers 500), then Tab to Retry. Nothing is pressed after. */
async function toRetry(page) {
  await page.locator(".status-message--error").waitFor();
  await tabUntil(page, isButton("Retry"), "Retry");
}

const CLEAR_PLAN = (second) => ["pass", "pass", second];
const RETRY_PLAN = (second) => ["500", second];

test("I117-AC1: Clear filters by keyboard moves focus to the results heading and the list returns, at four widths", async () => {
  for (const width of WIDTHS) {
    const { page, close } = await openPage(width, CLEAR_PLAN("pass"));
    try {
      await toClearFilters(page);
      await page.keyboard.press("Enter");
      await page.locator("article.card").first().waitFor();
      const now = await focused(page);
      assert.equal(now.heading, true, `${width}: focus is on <${now.tag}> #${now.id}, not on #brand-list-heading`);
      assert.equal(await page.locator("article.card").count(), 3, `${width}: the list did not return`);
      assert.equal(await page.getByLabel("Telecom").isChecked(), false);
    } finally {
      await close();
    }
  }
});

test("I117-AC2: Retry by keyboard moves focus to the results heading and three brands load, at four widths", async () => {
  for (const width of WIDTHS) {
    const { page, close } = await openPage(width, RETRY_PLAN("pass"));
    try {
      await toRetry(page);
      await watchStatus(page);
      await page.keyboard.press("Enter");
      await page.locator("article.card").first().waitFor();
      const now = await focused(page);
      assert.equal(now.heading, true, `${width}: focus is on <${now.tag}> #${now.id}, not on #brand-list-heading`);
      assert.equal(await page.locator("article.card").count(), 3, `${width}: three brands did not load`);
      assert.equal(await page.locator('[role="status"]').textContent(), COUNT_TEXT);
    } finally {
      await close();
    }
  }
});

test("I117-AC3: a failed load is in the one live region inside .visually-hidden, and visible once, at four widths", async () => {
  for (const width of WIDTHS) {
    const { page, close } = await openPage(width, ["500"]);
    try {
      await page.locator(".status-message--error").waitFor();
      const seen = await page.evaluate((text) => {
        const status = document.querySelector('[role="status"]');
        const holders = [...document.querySelectorAll("body *")].filter(
          (el) => el.children.length === 0 && el.textContent.trim() === text,
        );
        return {
          statusText: status.textContent.trim(),
          hiddenInStatus: [...status.querySelectorAll(".visually-hidden")].filter((el) => el.textContent.trim() === text).length,
          visible: holders.filter((el) => !el.closest(".visually-hidden")).length,
          visibleInError: holders.filter((el) => !el.closest(".visually-hidden") && el.closest(".status-message--error")).length,
          liveRegions: document.querySelectorAll('[role="status"], [aria-live], [role="alert"]').length,
          alerts: document.querySelectorAll('[role="alert"]').length,
          inlineStyle: status.querySelectorAll("[style]").length,
        };
      }, ERROR_TEXT);
      assert.equal(seen.statusText, ERROR_TEXT, `${width}: the status line holds ${JSON.stringify(seen.statusText)}`);
      assert.equal(seen.hiddenInStatus, 1, `${width}: the message is not inside one .visually-hidden span in the status line`);
      assert.equal(seen.visible, 1, `${width}: the visible error text appears ${seen.visible} times`);
      assert.equal(seen.visibleInError, 1);
      assert.equal(seen.alerts, 0, `${width}: a role="alert" exists`);
      assert.equal(seen.liveRegions, 1, `${width}: ${seen.liveRegions} live regions`);
      assert.equal(seen.inlineStyle, 0, `${width}: an inline style hides the text`);
    } finally {
      await close();
    }
  }
});

test("I117-AC4: a second failure on Retry keeps focus on the heading, clears the line while loading, then says it again, at four widths", async () => {
  for (const width of WIDTHS) {
    const { page, close, gateArrived, release } = await openPage(width, RETRY_PLAN({ gate: true, then: "500" }));
    try {
      await toRetry(page);
      assert.equal((await page.locator('[role="status"]').textContent()).trim(), ERROR_TEXT, `${width}: first failure not announced`);
      await watchStatus(page);
      const arrived = gateArrived();
      await page.keyboard.press("Enter");
      await arrived;
      await until(page, statusIs, "").catch(() => {});
      assert.equal((await page.locator('[role="status"]').textContent()).trim(), "", `${width}: the line was not cleared while loading`);
      assert.equal((await focused(page)).heading, true, `${width}: focus is not on the heading while the retry runs`);
      release();
      await page.locator(".status-message--error").waitFor();
      const now = await focused(page);
      assert.equal(now.heading, true, `${width}: focus is on <${now.tag}> after the second failure`);
      assert.deepEqual(await texts(page), [ERROR_TEXT, "", ERROR_TEXT], `${width}: the line did not clear and say it again`);
    } finally {
      await close();
    }
  }
});

test("I117-AC5: opening /brand/ fresh moves focus nowhere, whether the first load answers 200 or 500, at four widths", async () => {
  for (const width of WIDTHS) {
    for (const first of ["pass", "500"]) {
      const { page, close } = await openPage(width, [first]);
      try {
        await page.locator(first === "500" ? ".status-message--error" : "article.card").first().waitFor();
        await page.waitForTimeout(400);
        const now = await focused(page);
        assert.equal(now.heading, false, `${width}, first load ${first}: focus moved to #brand-list-heading by itself`);
        assert.equal(now.tag, "BODY", `${width}, first load ${first}: focus is on <${now.tag}> #${now.id}`);
      } finally {
        await close();
      }
    }
  }
});

test("I117 rule F: focus is on the heading while the new load is still running, after Clear filters and after Retry", async () => {
  for (const width of WIDTHS) {
    for (const path of ["clear", "retry"]) {
      const plan = path === "clear" ? CLEAR_PLAN({ gate: true, then: "pass" }) : RETRY_PLAN({ gate: true, then: "pass" });
      const { page, close, gateArrived, release } = await openPage(width, plan);
      try {
        await (path === "clear" ? toClearFilters(page) : toRetry(page));
        const arrived = gateArrived();
        await page.keyboard.press("Enter");
        await arrived;
        await until(page, resultsBusy).catch(() => {});
        assert.equal(await page.locator(".brand-list__results").getAttribute("aria-busy"), "true", `${width} ${path}: not loading`);
        const during = await focused(page);
        assert.equal(during.heading, true, `${width} ${path}: while loading, focus is on <${during.tag}> #${during.id}`);
        release();
        await page.locator("article.card").first().waitFor();
        assert.equal((await focused(page)).heading, true, `${width} ${path}: focus left the heading after the load`);
      } finally {
        await close();
      }
    }
  }
});

test("I117 rule F: the next Tab from the heading goes to the next control, not to the top of the page", async () => {
  for (const width of WIDTHS) {
    for (const path of ["clear", "retry"]) {
      const { page, close } = await openPage(width, path === "clear" ? CLEAR_PLAN("pass") : RETRY_PLAN("pass"));
      try {
        await (path === "clear" ? toClearFilters(page) : toRetry(page));
        await page.keyboard.press("Enter");
        await page.locator("article.card").first().waitFor();
        const from = await focused(page);
        assert.equal(from.heading, true, `${width} ${path}: Tab starts from <${from.tag}> #${from.id}, not from the heading`);
        await page.keyboard.press("Tab");
        const next = await page.evaluate(() => {
          const results = document.querySelector(".brand-list__results");
          const first = results.querySelector("a[href], button:not([disabled])");
          const a = document.activeElement;
          return { inResults: results.contains(a), isFirst: a === first, tag: a?.tagName, text: a?.textContent?.trim().slice(0, 30) };
        });
        assert.ok(next.inResults && next.isFirst, `${width} ${path}: Tab went to <${next.tag}> "${next.text}", not to the first control of the list`);
      } finally {
        await close();
      }
    }
  }
});

test("I117-AC1/AC2: the count is put into the one live region once, and the heading is not tied to it", async () => {
  for (const width of WIDTHS) {
    for (const path of ["clear", "retry"]) {
      const { page, close } = await openPage(width, path === "clear" ? CLEAR_PLAN("pass") : RETRY_PLAN("pass"));
      try {
        await (path === "clear" ? toClearFilters(page) : toRetry(page));
        await watchStatus(page);
        await page.keyboard.press("Enter");
        await page.locator("article.card").first().waitFor();
        await page.waitForTimeout(400);
        const said = (await texts(page)).filter((text) => text === COUNT_TEXT);
        assert.equal(said.length, 1, `${width} ${path}: "${COUNT_TEXT}" was put into the live region ${said.length} times: ${JSON.stringify(await texts(page))}`);
        const page_ = await page.evaluate(() => ({
          live: document.querySelectorAll('[role="status"], [aria-live]').length,
          alerts: document.querySelectorAll('[role="alert"]').length,
          described: document.getElementById("brand-list-heading").hasAttribute("aria-describedby"),
          pointingAtStatus: document.querySelectorAll('[aria-describedby]').length,
        }));
        assert.equal(page_.live, 1, `${width} ${path}: ${page_.live} live regions`);
        assert.equal(page_.alerts, 0);
        assert.equal(page_.described, false, `${width} ${path}: the heading has aria-describedby`);
        assert.equal(page_.pointingAtStatus, 0, `${width} ${path}: an aria-describedby link exists`);
      } finally {
        await close();
      }
    }
  }
});
