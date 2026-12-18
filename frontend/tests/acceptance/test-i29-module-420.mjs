import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { webkit } from "playwright";

const BASE_URL = process.env.BASE_URL || "http://web:8000";
const GROUP = process.env.FIXTURE_GROUP || "all";
const FRONTEND_DIR = path.resolve(import.meta.dirname, "../..");
const SRC_DIR = path.join(FRONTEND_DIR, "src");

const ALLOWED_CLASSES = new Set([
  "container",
  "site-header",
  "site-title",
  "site-nav",
  "hero",
  "section",
  "section-header",
  "grid",
  "card",
  "meta",
  "excerpt",
  "stars",
  "star-full",
  "star-empty",
  "rating-value",
  "badge",
  "brand-hero",
  "brand-meta",
  "brand-body",
  "content",
  "reviews-section",
  "review-item",
  "review-head",
  "review-byline",
  "review-body",
  "review-hero",
  "brand-link",
  "site-footer",
  "page-body",
  "pagination",
  "page-numbers",
  "current",
  "hero--compact",
  "grid--list",
  "grid__item",
  "card__count",
  "card__snippet",
  "card__snippet-source",
  "pagination__button",
  "pagination__status",
  "visually-hidden",
  "brand-list__controls",
  "brand-list__status",
  "brand-list__results",
  "brand-list__heading",
  "filter-group",
  "filter-group__legend",
  "filter-group__option",
  "sort-control",
  "sort-control__label",
  "status-message",
  "status-message--loading",
  "status-message--empty",
  "status-message--error",
  "status-message__action",
  "brand-list__grid--loading",
  "env-watermark",
  "env-watermark__label",
  "env-watermark__label--on-hero",
  // The watermark's top band and its content, from module spec 400's app layer (issue #116).
  // See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#the-app-layer
  // See: https://github.com/flavioespinoza/ca-wp-to-django/issues/116
  "env-watermark__band",
  "env-watermark__content",
]);

function inGroup(g) {
  return GROUP === "all" || GROUP === g;
}

let browser;
test.before(async () => {
  browser = await webkit.launch();
});
test.after(async () => {
  if (browser) await browser.close();
});

async function withPage(fn) {
  const context = await browser.newContext();
  const page = await context.newPage();
  page.setDefaultTimeout(5000);
  try {
    return await fn(page);
  } finally {
    await context.close();
  }
}

if (inGroup("g1")) {
  test("I29-AC1: /brand/ answers 200 with h1 Brands and nav link Brands on / and /brand/", async () => {
    await withPage(async (page) => {
      const resp = await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      assert.equal(resp.status(), 200);
      const h1s = await page.locator("h1").allTextContents();
      assert.deepEqual(h1s.map((s) => s.trim()), ["Brands"]);
      const brandNav = page.locator('nav.site-nav a[href="/brand/"]');
      assert.equal(await brandNav.count(), 1);
      assert.equal((await brandNav.textContent()).trim(), "Brands");

      await page.goto(`${BASE_URL}/`, { waitUntil: "networkidle" });
      const homeNav = page.locator('nav.site-nav a[href="/brand/"]');
      assert.equal(await homeNav.count(), 1);
      assert.equal((await homeNav.textContent()).trim(), "Brands");
    });
  });

  test("I29-AC3: unrated brand card says Not yet rated with no null or 0.0", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      const unrated = page.locator("article.card", { hasText: "Brand 02" });
      assert.equal(await unrated.count(), 1);
      const text = await unrated.textContent();
      assert.match(text, /Not yet rated/);
      assert.doesNotMatch(text, /\bnull\b/i);
      assert.doesNotMatch(text, /\b0\.0\b/);
      // The text a screen reader reads is the label, which textContent does not hold (issue #129).
      assert.equal(await unrated.locator(".stars").getAttribute("aria-label"), "Not yet rated");
    });
  });

  test("I29-AC4: rated brand shows top review snippet and link; unrated shows no snippet", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      const rated = page.locator("article.card", { hasText: "Brand 01" });
      const snippet = rated.locator(".card__snippet");
      assert.equal(await snippet.count(), 1);
      const link = rated.locator('a[href="/review/review-01/"]');
      assert.equal(await link.count(), 1);
      const unrated = page.locator("article.card", { hasText: "Brand 02" });
      assert.equal(await unrated.locator(".card__snippet").count(), 0);
    });
  });

  test("I29-AC26: /, brand page, review page have no script; /brand/ has one script with src", async () => {
    await withPage(async (page) => {
      for (const p of ["/", "/brand/brand-01/", "/review/review-01/"]) {
        const r = await page.goto(`${BASE_URL}${p}`, { waitUntil: "networkidle" });
        assert.equal(r.status(), 200);
        assert.equal(await page.locator("script").count(), 0, `${p} must not contain script`);
      }
      const r = await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      assert.equal(r.status(), 200);
      assert.equal(await page.locator("script[src]").count(), 1);
    });
  });
}

if (inGroup("g2")) {
  test("I29-AC2: three rated brands render cards with link, industry, 1-decimal rating, count, description", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      const cards = page.locator("article.card");
      assert.equal(await cards.count(), 3);
      const first = cards.first();
      assert.equal(await first.locator('a[href^="/brand/"]').count(), 1);
      assert.equal(await first.locator(".badge").count(), 1);
      assert.match(await first.locator(".rating-value").textContent(), /^\d\.\d$/);
      assert.match(await first.locator(".card__count").textContent(), /\d+\s+review/);
      assert.ok((await first.locator(".excerpt").textContent()).trim().length > 0);
    });
  });

  test("I29-AC5: held-back API response shows aria-busy=true and Loading brands, then ready", async () => {
    await withPage(async (page) => {
      let release;
      const gate = new Promise((resolve) => {
        release = resolve;
      });
      await page.route("**/api/brands/**", async (route) => {
        await gate;
        await route.continue();
      });
      const navPromise = page.goto(`${BASE_URL}/brand/`);
      const region = page.locator(".brand-list__results");
      await page.locator(".status-message--loading").waitFor();
      assert.equal(await region.getAttribute("aria-busy"), "true");
      assert.match(await region.textContent(), /Loading brands/);
      release();
      await navPromise;
      await page.locator("article.card").first().waitFor();
      assert.equal(await region.getAttribute("aria-busy"), "false");
    });
  });

  test("I29-AC6: empty filter shows No brands match these filters and Clear filters restores list", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      await page.getByLabel("Telecom").check();
      await page.locator(".status-message--empty").waitFor();
      assert.match(await page.locator(".status-message--empty").textContent(), /No brands match these filters\./);
      await page.getByRole("button", { name: "Clear filters" }).click();
      await page.locator("article.card").first().waitFor();
      assert.equal(await page.getByLabel("Telecom").isChecked(), false);
      assert.equal(new URL(page.url()).searchParams.has("industry"), false);
      assert.equal(await page.locator("article.card").count(), 3);
    });
  });

  test("I29-AC7: 500 response shows Could not load brands and Retry restores list", async () => {
    await withPage(async (page) => {
      let failOnce = true;
      await page.route("**/api/brands/**", async (route) => {
        if (failOnce) {
          failOnce = false;
          await route.fulfill({ status: 500, body: "error" });
        } else {
          await route.continue();
        }
      });
      await page.goto(`${BASE_URL}/brand/`);
      await page.locator(".status-message--error").waitFor();
      assert.match(await page.locator(".status-message--error").textContent(), /Could not load brands\./);
      await page.getByRole("button", { name: "Retry" }).click();
      await page.locator("article.card").first().waitFor();
      assert.equal(await page.locator("article.card").count(), 3);
    });
  });

  test("I29-AC8: checking Insurance then Finance updates URL with both and filters brands", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      await page.getByLabel("Insurance").check();
      await page.waitForFunction(() => new URLSearchParams(location.search).getAll("industry").includes("insurance"));
      await page.waitForFunction(() => document.querySelectorAll("article.card").length === 2);
      await page.getByLabel("Finance").check();
      await page.waitForFunction(() => new URLSearchParams(location.search).getAll("industry").length === 2);
      await page.waitForFunction(() => document.querySelectorAll("article.card").length === 3);
    });
  });

  test("I29-AC12: browser Back restores previous URL, checkbox, and list", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      await page.getByLabel("Insurance").check();
      await page.waitForFunction(() => document.querySelectorAll("article.card").length === 2);
      await page.goBack();
      await page.waitForFunction(() => document.querySelectorAll("article.card").length === 3);
      assert.equal(await page.getByLabel("Insurance").isChecked(), false);
      assert.equal(new URL(page.url()).search, "");
    });
  });

  test("I29-AC13: /brand/?page=99 falls back to page 1 without error", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/?page=99`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      assert.equal(await page.locator("article.card").count(), 3);
      assert.equal(new URL(page.url()).searchParams.has("page"), false);
      assert.equal(await page.locator(".status-message--error").count(), 0);
    });
  });

  test("I29-AC14: /brand/?ordering=name&industry=no-such-industry strips invalid params without error", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/?ordering=name&industry=no-such-industry`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      assert.equal(await page.locator("article.card").count(), 3);
      const params = new URL(page.url()).searchParams;
      assert.equal(params.has("ordering"), false);
      assert.equal(params.has("industry"), false);
      assert.equal(await page.locator(".status-message--error").count(), 0);
    });
  });

  test("I29-AC15: stale response arriving after second filter does not overwrite newer results", async () => {
    await withPage(async (page) => {
      let releaseFirst;
      const firstGate = new Promise((resolve) => {
        releaseFirst = resolve;
      });
      await page.route("**/api/brands/**", async (route) => {
        const url = new URL(route.request().url());
        const industries = url.searchParams.getAll("industry");
        if (industries.length === 1 && industries[0] === "insurance") {
          await firstGate;
        }
        await route.continue();
      });
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      await page.getByLabel("Insurance").check();
      await page.getByLabel("Finance").check();
      await page.waitForFunction(() => document.querySelectorAll("article.card").length === 3);
      releaseFirst();
      await page.waitForTimeout(300);
      assert.equal(await page.locator("article.card").count(), 3);
    });
  });

  test("I29-AC16: role=status region announces 3 of 3 brands", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      assert.equal((await page.locator('[role="status"]').textContent()).trim(), "3 of 3 brands");
    });
  });

  test("I29-AC19: accessible names for Industry group, checkboxes, and Sort by select", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      assert.equal(await page.getByRole("group", { name: "Industry" }).count(), 1);
      for (const name of ["Insurance", "Telecom", "Finance"]) {
        assert.equal(await page.getByRole("checkbox", { name }).count(), 1);
      }
      assert.equal(await page.getByRole("combobox", { name: "Sort by" }).count(), 1);
    });
  });

  test("I29-AC21: all classes in loading, empty, error, ready states are allowed; zero style attributes", async () => {
    await withPage(async (page) => {
      const checkDom = async (label) => {
        const bad = await page.evaluate((allowed) => {
          const allow = new Set(allowed);
          const issues = [];
          for (const el of document.querySelectorAll("*")) {
            if (el.hasAttribute("style")) issues.push(`style on <${el.tagName.toLowerCase()}>`);
            for (const c of el.classList) {
              if (!allow.has(c)) issues.push(`unknown class .${c}`);
            }
          }
          return issues;
        }, [...ALLOWED_CLASSES]);
        assert.deepEqual(bad, [], `${label}: ${bad.join(", ")}`);
      };

      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      await checkDom("ready");

      await page.getByLabel("Telecom").check();
      await page.locator(".status-message--empty").waitFor();
      await checkDom("empty");
      await page.getByRole("button", { name: "Clear filters" }).click();
      await page.locator("article.card").first().waitFor();

      let failOnce = true;
      await page.route("**/api/brands/**", async (route) => {
        if (failOnce) {
          failOnce = false;
          await route.fulfill({ status: 500, body: "err" });
        } else {
          await route.continue();
        }
      });
      await page.goto(`${BASE_URL}/brand/`);
      await page.locator(".status-message--error").waitFor();
      await checkDom("error");
    });
  });

  test("I29-AC22: script src fetches 200 with JavaScript content-type and hashed filename", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      const src = await page.locator("script[src]").getAttribute("src");
      assert.ok(src, "missing script src");
      assert.match(src, /\.[0-9a-f]{6,}\.js$/i);
      const res = await page.request.get(`${BASE_URL}${src}`);
      assert.equal(res.status(), 200);
      assert.match(res.headers()["content-type"] || "", /javascript/i);
    });
  });

  test("I29-AC23: TypeScript strict type check (tsc --noEmit) exits 0", () => {
    const tscBin = path.join(FRONTEND_DIR, "node_modules", ".bin", "tsc");
    assert.ok(fs.existsSync(tscBin), "tsc binary missing");
    const r = spawnSync(tscBin, ["--noEmit"], { cwd: FRONTEND_DIR, encoding: "utf-8" });
    assert.equal(r.status, 0, r.stdout + r.stderr);
  });

  test("I29-AC24: frontend/package.json dependencies are react and react-dom only", () => {
    const pkg = JSON.parse(fs.readFileSync(path.join(FRONTEND_DIR, "package.json"), "utf-8"));
    assert.deepEqual(Object.keys(pkg.dependencies || {}).sort(), ["react", "react-dom"]);
  });

  test("I29-AC25: frontend/src files are lowercase-with-dashes and hooks/ matches use-*", () => {
    assert.ok(fs.existsSync(SRC_DIR), "frontend/src missing");
    const walk = (dir) => {
      const files = [];
      for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const full = path.join(dir, entry.name);
        if (entry.isDirectory()) files.push(...walk(full));
        else files.push(full);
      }
      return files;
    };
    const all = walk(SRC_DIR);
    assert.ok(all.length > 0);
    for (const f of all) {
      const base = path.basename(f);
      assert.match(base, /^[a-z0-9-]+(\.[a-z0-9]+)+$/, `bad filename ${base}`);
      const inHooks = path.basename(path.dirname(f)) === "hooks";
      if (base.startsWith("use-")) assert.ok(inHooks, `${base} must be in hooks/`);
      if (inHooks) assert.ok(base.startsWith("use-"), `non-hook ${base} in hooks/`);
    }
  });
}

if (inGroup("g3")) {
  test("I29-AC9: choosing Most reviews updates URL and fetches brand with most reviews to first card", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      await page.getByLabel("Sort by").selectOption("-review_count");
      await page.waitForFunction(() => new URLSearchParams(location.search).get("ordering") === "-review_count");
      await page.waitForFunction(() =>
        (document.querySelector("article.card h3")?.textContent || "").includes("Brand 13")
      );
      // The hidden word after the count follows the count: Brand 13 has 5 reviews, the next card has 1 (issue #129).
      const counts = await page.locator("article.card .card__count").allTextContents();
      assert.equal(counts[0].replace(/\s+/g, " ").trim(), "(5 reviews)");
      assert.equal(counts[1].replace(/\s+/g, " ").trim(), "(1 review)");
    });
  });

  test("I29-AC10: checking a filter on page 2 clears page param and loads page 1", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/?page=2`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      await page.getByLabel("Insurance").check();
      await page.waitForFunction(() => !new URLSearchParams(location.search).has("page"));
      await page.waitForFunction(() => (document.body.textContent || "").includes("Page 1 of 2"));
    });
  });

  test("I29-AC17: keyboard navigation reaches controls, Space filters, Enter pages, focus outline visible", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      const cb = page.getByRole("checkbox", { name: "Insurance" });
      await cb.focus();
      const outline = await cb.evaluate((el) => getComputedStyle(el).outlineStyle);
      assert.notEqual(outline, "none");
      // Our outline, not the browser's own: 2px solid in the primary colour (issue #129).
      const ours = await cb.evaluate((el) => {
        const { outlineStyle, outlineWidth, outlineColor } = getComputedStyle(el);
        return `${outlineWidth} ${outlineStyle} ${outlineColor}`;
      });
      assert.equal(ours, "2px solid rgb(15, 118, 110)", "The focus outline is not the one of the app layer");
      await page.keyboard.press("Space");
      await page.waitForFunction(() => new URLSearchParams(location.search).getAll("industry").includes("insurance"));
      const nextBtn = page.getByRole("button", { name: "Next" });
      await nextBtn.focus();
      await page.keyboard.press("Enter");
      await page.waitForFunction(() => new URLSearchParams(location.search).get("page") === "2");
    });
  });

  test("I29-AC18: pressing Next moves focus to results heading", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      await page.getByRole("button", { name: "Next" }).click();
      await page.waitForFunction(() => new URLSearchParams(location.search).get("page") === "2");
      const focusedClass = await page.evaluate(() => document.activeElement?.className || "");
      assert.match(focusedClass, /brand-list__heading/);
    });
  });

  test("I29-AC20: 375px stacks cards 1-per-row with no horizontal overflow; 1280px shares rows", async () => {
    await withPage(async (page) => {
      await page.setViewportSize({ width: 375, height: 800 });
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      const mobile = await page.evaluate(() => {
        const overflow = document.documentElement.scrollWidth > window.innerWidth;
        const tops = [...document.querySelectorAll("article.card")].map((el) => Math.round(el.getBoundingClientRect().top));
        return { overflow, uniqueTops: new Set(tops).size, count: tops.length };
      });
      assert.equal(mobile.overflow, false);
      assert.equal(mobile.uniqueTops, mobile.count);

      await page.setViewportSize({ width: 1280, height: 800 });
      const desktop = await page.evaluate(() => {
        const tops = [...document.querySelectorAll("article.card")].map((el) => Math.round(el.getBoundingClientRect().top));
        return { uniqueTops: new Set(tops).size, count: tops.length };
      });
      assert.ok(desktop.uniqueTops < desktop.count);
    });
  });

  test("I29-AC19 (multi-page): accessible names for Previous and Next pagination buttons", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      assert.equal(await page.getByRole("button", { name: "Previous" }).count(), 1);
      assert.equal(await page.getByRole("button", { name: "Next" }).count(), 1);
      // Both buttons carry the theme's page-numbers class, as the links of a brand's page do (issue #129).
      assert.equal(
        await page.locator("nav.pagination button.page-numbers").count(), 2, "Previous and Next have lost the class page-numbers",
      );
    });
  });
}

if (inGroup("g4")) {
  test("I29-AC11: direct URL with industry, ordering, and page hydrates controls and shows Page 2 of 2", async () => {
    await withPage(async (page) => {
      await page.goto(`${BASE_URL}/brand/?industry=telecom&ordering=-review_count&page=2`, { waitUntil: "networkidle" });
      await page.locator("article.card").first().waitFor();
      assert.equal(await page.getByLabel("Telecom").isChecked(), true);
      assert.equal(await page.getByLabel("Sort by").inputValue(), "-review_count");
      assert.match(await page.locator("nav.pagination").textContent(), /Page 2 of 2/);
      assert.equal(await page.locator("article.card").count(), 1);
    });
  });
}
