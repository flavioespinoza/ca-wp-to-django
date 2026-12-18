// Shared helpers for the issue #186 browser tests: the script planted in a stored field, the rows that hold it,
// and the check that shows whether it ran. Run as a program it prints the rows as JSON for `manage.py loaddata`.
// See: https://github.com/flavioespinoza/ca-wp-to-django/issues/186
import net from "node:net";

// Chromium will not open `http://web:8000` (it answers with an SSL protocol error), so, as in the issue #111 tests,
// the site gets a local port, `http://localhost:8000`, that is passed straight through to the `web` service.
export const DJANGO = "http://localhost:8000";

/** Open local port 8000, passed through to the Django service, and return a function that closes it. */
export async function openDjango() {
  const server = await new Promise((resolve, reject) => {
    const listener = net.createServer((incoming) => {
      const outgoing = net.connect(8000, process.env.DJANGO_HOST || "web");
      incoming.pipe(outgoing).pipe(incoming);
      incoming.on("error", () => outgoing.destroy());
      outgoing.on("error", () => incoming.destroy());
    });
    listener.on("error", reject);
    listener.listen(8000, "localhost", () => resolve(listener));
  });
  return () => server.close();
}

const STAMP = "2026-01-01T00:00:00Z";
const DATES = { published_at: STAMP, created_at: STAMP, updated_at: STAMP };

/** The stored text for one field: it closes a `title`, a `textarea`, and a quoted attribute, then tries three ways to run.
 * Every way pushes the field's label onto `window.__ran`, a list the browser tests create before any page script runs.
 * It has no tab and no line break and stays under 120 characters, so every field's length limit takes it whole.
 */
export function payload(label) {
  return `</title></textarea>"'><img src=x onerror="__ran.push('${label}')"><script>__ran.push('${label}')</script>`;
}

/** Every stored field that item G of issue #186 names, with the label its script pushes when it runs. */
export const LABELS = [
  "industry-name",
  "brand-name",
  "brand-name-no-seo",
  "brand-headquarters",
  "brand-short-description",
  "brand-seo-title",
  "brand-seo-description",
  "review-title",
  "reviewer-name",
  "reviewer-location",
  "review-body-text",
];

/** The two brands, the industry, and the review that hold the scripts, as `catalog.*` fixture rows. */
export function fixtureRows() {
  return [
    { model: "catalog.industry", pk: 1, fields: { wp_term_id: 1001, name: payload("industry-name"), slug: "insurance" } },
    { model: "catalog.reviewer", pk: 1, fields: { wp_user_id: 2001, display_name: "Reviewer 1" } },
    {
      model: "catalog.brand",
      pk: 1,
      fields: {
        wp_post_id: 3001,
        name: payload("brand-name"),
        slug: "hostile-brand",
        industry: 1,
        body_html: "<p>Body</p>",
        body_text: "Body",
        short_description: payload("brand-short-description"),
        headquarters: payload("brand-headquarters"),
        seo_title: payload("brand-seo-title"),
        seo_description: payload("brand-seo-description"),
        ...DATES,
      },
    },
    {
      model: "catalog.brand",
      pk: 2,
      fields: {
        wp_post_id: 3002,
        name: payload("brand-name-no-seo"),
        slug: "hostile-brand-no-seo",
        industry: 1,
        body_html: "<p>Body</p>",
        body_text: "Body",
        short_description: "Summary 2",
        ...DATES,
      },
    },
    {
      model: "catalog.review",
      pk: 1,
      fields: {
        wp_post_id: 4001,
        brand: 1,
        reviewer: 1,
        title: payload("review-title"),
        slug: "hostile-review",
        body_html: "<p>Body</p>",
        body_text: payload("review-body-text"),
        rating: 5,
        reviewer_name: payload("reviewer-name"),
        reviewer_location: payload("reviewer-location"),
        ...DATES,
      },
    },
  ];
}

/** Create the list a planted script pushes onto, in every frame, before any script of the page runs. */
export async function watchForScripts(context) {
  await context.addInitScript(() => {
    window.__ran = [];
  });
}

/** What ran in the page: the labels pushed, the dialogs opened, and the markup a script would leave behind.
 * A `script` of type `application/json` is data the browser never runs, so the cleaner's JSON of the industries is not counted.
 */
export async function whatRan(page, dialogs) {
  const seen = await page.evaluate(() => ({
    ran: [...(window.__ran || [])],
    scriptsWithPayload: [...document.scripts].filter((s) => s.type !== "application/json" && s.textContent.includes("__ran")).length,
    handlersWithPayload: [...document.querySelectorAll("[onerror]")].filter((e) => e.getAttribute("onerror").includes("__ran")).length,
  }));
  return { ...seen, dialogs };
}

/** Open a page in a fresh context that watches for scripts, and return the page with its dialog list. */
export async function openWatched(browser, url, { waitFor } = {}) {
  const context = await browser.newContext();
  await watchForScripts(context);
  const page = await context.newPage();
  page.setDefaultTimeout(10000);
  const dialogs = [];
  page.on("dialog", (dialog) => {
    dialogs.push(dialog.message());
    dialog.dismiss().catch(() => {});
  });
  const response = await page.goto(url, { waitUntil: "networkidle" });
  if (waitFor) await page.locator(waitFor).first().waitFor();
  return { context, page, dialogs, response };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  process.stdout.write(JSON.stringify(fixtureRows()));
}
