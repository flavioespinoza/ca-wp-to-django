// A script stored in a text field does not run on any page (issue #186, item G: the missing tests).
//
// Real Chromium, Firefox, and WebKit: each loads a page that prints a stored field planted with a script (see
// `payload` in i186-support.mjs: a `script` tag, an `img` with `onerror`, and a break out of `title`, `textarea`, and a
// quoted attribute), and shows that nothing ran: the list `window.__ran` stays empty, no dialog opened, and the
// page holds no `script` or `onerror` made of the planted text. Each test also shows the text was printed as text,
// so a field the page never printed cannot pass for a field that was kept safe.
//
// Fields and pages: industry name, brand name, headquarters, short description, page title and description of the
// brand page, review title, reviewer name and location, and the review's plain text, on the Django home page, brand
// page, and review page, and in the React brand list on `/brand/`. Tests I30-AC14 to I30-AC19 hold the bodies and the
// website address.
//
// The last test of each engine is the control: a page the test serves itself, where the same text is printed raw, and
// the check must name every field. A check that cannot see a script that runs is not a check.
//
// Run it with `frontend/tests/acceptance/run-i186-e2e.sh`, which plants the rows and runs it in playwright.
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/issues/186
import test from "node:test";
import assert from "node:assert/strict";
import { chromium, firefox, webkit } from "playwright";
import { DJANGO, LABELS, openDjango, openWatched, payload, watchForScripts, whatRan } from "./i186-support.mjs";

const BASE_URL = DJANGO;
const ENGINES = { chromium, firefox, webkit };

function assertNothingRan(seen, where) {
  assert.deepEqual(seen.ran, [], `${where}: a planted script ran, fields ${JSON.stringify(seen.ran)}`);
  assert.deepEqual(seen.dialogs, [], `${where}: a dialog opened: ${JSON.stringify(seen.dialogs)}`);
  assert.equal(seen.scriptsWithPayload, 0, `${where}: the page holds a script made of the planted text`);
  assert.equal(seen.handlersWithPayload, 0, `${where}: the page holds an onerror handler made of the planted text`);
}

/** The page's text, its title, and its meta description, which is where each planted field must show as text. */
async function printed(page) {
  return page.evaluate(() => ({
    text: document.body.textContent,
    title: document.title,
    description: document.querySelector('meta[name="description"]')?.getAttribute("content") ?? null,
  }));
}

function assertPrintedAsText(shown, labels, where) {
  for (const label of labels) {
    assert.ok(shown.text.includes(payload(label)), `${where}: the text of ${label} is not printed as text on the page`);
  }
}

// Pages that print the planted fields. `text` labels show in the body, `title` labels in the page title.
const PAGES = [
  {
    id: "I186-G1",
    name: "Django home page: brand names, industry, headquarters, short description, review title, reviewer name and location, plain-text excerpt",
    path: "/",
    text: [
      "industry-name",
      "brand-name",
      "brand-name-no-seo",
      "brand-headquarters",
      "brand-short-description",
      "review-title",
      "reviewer-name",
      "reviewer-location",
      "review-body-text",
    ],
  },
  {
    id: "I186-G2",
    name: "Django brand page: brand name, industry, headquarters, review title, reviewer name and location, page title and description",
    path: "/brand/hostile-brand/",
    text: ["industry-name", "brand-name", "brand-headquarters", "review-title", "reviewer-name", "reviewer-location"],
    title: ["brand-seo-title"],
    description: "brand-seo-description",
  },
  {
    id: "I186-G3",
    name: "Django brand page with no stored page title: the brand name in the page title and in the heading",
    path: "/brand/hostile-brand-no-seo/",
    text: ["industry-name", "brand-name-no-seo"],
    title: ["brand-name-no-seo"],
  },
  {
    id: "I186-G4",
    name: "Django review page: review title in heading and page title, reviewer name and location, brand name",
    path: "/review/hostile-review/",
    text: ["review-title", "reviewer-name", "reviewer-location", "brand-name"],
    title: ["review-title"],
  },
  {
    id: "I186-G5",
    name: "React brand list: industry name on badge and filter, brand name, headquarters, short description, reviewer name, snippet",
    path: "/brand/",
    waitFor: "article.card",
    text: [
      "industry-name",
      "brand-name",
      "brand-name-no-seo",
      "brand-headquarters",
      "brand-short-description",
      "reviewer-name",
      "review-body-text",
    ],
  },
];

for (const [engineName, engine] of Object.entries(ENGINES)) {
  test.describe(`${engineName}`, () => {
    let browser;
    let closeDjango;
    test.before(async () => {
      closeDjango = await openDjango();
      browser = await engine.launch();
    });
    test.after(async () => {
      await browser?.close();
      closeDjango?.();
    });

    for (const spec of PAGES) {
      test(`${spec.id} (${engineName}): ${spec.name}: no planted script runs`, async () => {
        const { context, page, dialogs } = await openWatched(browser, `${BASE_URL}${spec.path}`, { waitFor: spec.waitFor });
        try {
          const where = `${engineName} ${spec.path}`;
          assertNothingRan(await whatRan(page, dialogs), where);
          const shown = await printed(page);
          assertPrintedAsText(shown, spec.text, where);
          for (const label of spec.title ?? []) {
            assert.ok(shown.title.includes(payload(label)), `${where}: the title does not hold the text of ${label}`);
          }
          if (spec.description) {
            assert.equal(shown.description, payload(spec.description), `${where}: the meta description is not the planted text, kept whole`);
          }
        } finally {
          await context.close();
        }
      });
    }

    test(`I186-G6 (${engineName}): the brand list's own JSON address, opened in the browser, runs nothing and is not HTML`, async () => {
      const { context, page, dialogs, response } = await openWatched(browser, `${BASE_URL}/api/brands/`);
      try {
        assert.match(response.headers()["content-type"] || "", /^application\/json/, "the list is served as JSON, never as HTML");
        assertNothingRan(await whatRan(page, dialogs), `${engineName} /api/brands/`);
      } finally {
        await context.close();
      }
    });

    test(`I186-G7 (${engineName}): control: the same text printed raw makes the check name every field that ran`, async () => {
      // The page is ours: the planted text goes in as markup (body, heading, title, meta attribute) and through
      // `innerHTML`, the way a careless `dangerouslySetInnerHTML` would put it.
      const raw = LABELS.map((label) => `<p>${payload(label)}</p>`).join("\n");
      const html = `<!DOCTYPE html><html><head><title>${payload("brand-seo-title")}</title>
<meta name="description" content="${payload("brand-seo-description")}"></head>
<body><h1>${payload("brand-name")}</h1>${raw}<div id="slot"></div>
<script>document.getElementById("slot").innerHTML = ${JSON.stringify(payload("inner-html")).replaceAll("<", "\\u003c")};</script></body></html>`;
      const context = await browser.newContext();
      await watchForScripts(context);
      const page = await context.newPage();
      const dialogs = [];
      page.on("dialog", (dialog) => {
        dialogs.push(dialog.message());
        dialog.dismiss().catch(() => {});
      });
      await page.route(`${BASE_URL}/__control__`, (route) => route.fulfill({ contentType: "text/html", body: html }));
      try {
        await page.goto(`${BASE_URL}/__control__`, { waitUntil: "networkidle" });
        const seen = await whatRan(page, dialogs);
        const ran = new Set(seen.ran);
        for (const label of [...LABELS, "inner-html"]) {
          assert.ok(ran.has(label), `${engineName}: the check did not see the script of ${label} run; it saw ${JSON.stringify([...ran])}`);
        }
        assert.ok(seen.scriptsWithPayload > 0, `${engineName}: the check did not see the planted script element`);
        assert.ok(seen.handlersWithPayload > 0, `${engineName}: the check did not see the planted onerror handler`);
        assert.throws(() => assertNothingRan(seen, "control"), /a planted script ran/, "the control must fail the no-script check");
      } finally {
        await context.close();
      }
    });
  });
}
