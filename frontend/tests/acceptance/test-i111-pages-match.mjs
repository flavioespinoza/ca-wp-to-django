// Our pages against the WordPress pages (issue #111, item J): every selector of the theme is read on both
// sites, and a difference in structure, text, size, or computed style must be listed below with its reason.
// See: https://github.com/flavioespinoza/ca-wp-to-django/issues/111
import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright";
import { DJANGO, WORDPRESS, openSites, themeSelectors } from "./i111-support.mjs";

const PAGES = {
  home: "/",
  brands: "/brand/",
  brand: "/brand/acme-insurance/",
  review: "/review/return-policy-is-generous-with-caveats/",
};
const WIDTHS = [1280, 390];

// The classes the old templates print with no rule of their own, or with an inline style.
const EXTRA_SELECTORS = [".meta", ".review-byline", "main > *"];

const STYLES = [
  "display", "color", "background-color", "background-image", "opacity",
  "font-family", "font-size", "font-weight", "line-height", "letter-spacing", "text-transform",
  "margin-top", "margin-right", "margin-bottom", "margin-left",
  "padding-top", "padding-right", "padding-bottom", "padding-left",
  "border-top-width", "border-bottom-width", "border-left-width", "border-top-style", "border-top-color",
  "border-bottom-color", "border-top-left-radius", "box-shadow", "max-width",
  "flex-direction", "flex-wrap", "align-items", "justify-content", "row-gap", "column-gap", "grid-template-columns",
  "overflow-wrap",
];

// Each entry: the pages, the selectors, and the kinds of difference it covers, and why the difference stays.
// An entry that covers nothing fails the test too, so the list cannot go stale.
const EXPECTED = [
  {
    pages: /./, selectors: /^\.site-nav( a)?$/, kinds: /^(count|text|width|height)$/,
    reason: "The Reviews and About pages are not part of this work, so their two menu links are left out.",
  },
  {
    pages: /./, selectors: /^\.site-title$/, kinds: /^tag$/,
    reason: "The site name is not a heading: a page has one h1 (decision 410.11, finding AU).",
  },
  {
    pages: /./, selectors: /^(\.card|\.review-item|main > \*)/, kinds: /^style:overflow-wrap$/,
    reason: "A long word wraps inside its card (issue #106).",
  },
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

/** Read every element each selector matches on one page: its tag, text, size, and computed styles. */
async function read(site, address, width, selectors) {
  const page = await browser.newPage({ viewport: { width, height: 900 } });
  try {
    const reply = await page.goto(site + address, { waitUntil: "networkidle" });
    assert.equal(reply.status(), 200, `${site}${address} answered ${reply.status()}`);
    if (site === DJANGO && address === "/brand/") await page.locator("article.card").first().waitFor();
    return await page.evaluate(
      ({ selectors, styles }) => {
        const found = {};
        for (const selector of selectors) {
          found[selector] = [...document.querySelectorAll(selector)].map((element) => {
            const box = element.getBoundingClientRect();
            const computed = getComputedStyle(element);
            return {
              tag: element.tagName,
              text: element.textContent.replace(/\s+/g, " ").trim(),
              width: Math.round(box.width * 100) / 100,
              height: Math.round(box.height * 100) / 100,
              styles: Object.fromEntries(styles.map((name) => [name, computed.getPropertyValue(name)])),
            };
          });
        }
        return found;
      },
      { selectors, styles: STYLES },
    );
  } finally {
    await page.close();
  }
}

/** List what differs for one selector, as `kind: theirs -> ours`, one line for each kind. */
function differences(theirs, ours) {
  const found = new Map();
  const note = (kind, a, b) => {
    if (a !== b && !found.has(kind)) found.set(kind, `${String(a).slice(0, 90)} -> ${String(b).slice(0, 90)}`);
  };
  note("count", theirs.length, ours.length);
  for (let i = 0; i < Math.min(theirs.length, ours.length); i += 1) {
    for (const kind of ["tag", "text", "width", "height"]) note(kind, theirs[i][kind], ours[i][kind]);
    for (const name of STYLES) note(`style:${name}`, theirs[i].styles[name], ours[i].styles[name]);
  }
  return found;
}

test("I111-AC3: our pages match WordPress, and every remaining difference is listed with its reason", async (t) => {
  const selectors = [...themeSelectors(), ...EXTRA_SELECTORS];
  const used = new Set();
  const unlisted = [];
  let listed = 0;
  let elements = 0;
  for (const [name, address] of Object.entries(PAGES)) {
    for (const width of WIDTHS) {
      const theirs = await read(WORDPRESS, address, width, selectors);
      const ours = await read(DJANGO, address, width, selectors);
      for (const selector of selectors) {
        elements += theirs[selector].length;
        for (const [kind, values] of differences(theirs[selector], ours[selector])) {
          const entry = EXPECTED.find(
            (one) => one.pages.test(name) && one.selectors.test(selector) && one.kinds.test(kind),
          );
          if (entry) {
            used.add(entry);
            listed += 1;
          } else {
            unlisted.push(`${name} at ${width}, ${selector}, ${kind}: ${values}`);
          }
        }
      }
    }
  }
  t.diagnostic(`${elements} WordPress elements read, ${listed} listed differences, ${unlisted.length} unlisted`);
  assert.ok(elements > 500, `Only ${elements} elements were read on the WordPress pages`);
  assert.equal(unlisted.length, 0, `Differences with no listed reason:\n${unlisted.join("\n")}`);
  const stale = EXPECTED.filter((entry) => !used.has(entry)).map((entry) => entry.reason);
  assert.deepEqual(stale, [], "These listed differences no longer exist");
});
