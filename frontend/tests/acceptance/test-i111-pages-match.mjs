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

// What only one of the two sites has. It is taken off the page first, so that everything else is compared
// like with like. A step that finds nothing to take fails the test, so this list cannot go stale.
const ONLY_ON_ONE_SITE = [
  {
    site: WORDPRESS, pages: ["home", "brands", "brand", "review"],
    selector: '.site-nav a[href$="/review/"], .site-nav a[href$="/about/"]',
    reason: "The Reviews and About pages are not part of this work, so their two menu links are left out.",
  },
  {
    site: WORDPRESS, pages: ["home"], selector: '.section-header a[href$="/review/"]',
    reason: "The Reviews page is not part of this work, so the All reviews link is left out.",
  },
  {
    site: WORDPRESS, pages: ["brands"], selector: ".card p.meta",
    reason: "The brand list's API does not return the headquarters, and the API does not change here.",
  },
  {
    site: WORDPRESS, pages: ["review"], selector: ".review-byline", text: "\\s*\u00b7 Posted by .*$",
    reason: "The words Posted by repeated the reviewer's name and are dropped (decision 410.7).",
  },
  {
    site: DJANGO, pages: ["brands"], selector: ".brand-list__controls, .section-header",
    reason: "The filter, the sort control, the Results heading, and the count are the brand list's own (spec 420).",
  },
  {
    site: DJANGO, pages: ["brands"], selector: ".card__snippet",
    reason: "The card shows the brand's top review, which the old card did not (decision 420.11).",
  },
  {
    site: DJANGO, pages: ["brands"], selector: ".pagination > *",
    reason: "The brand list always shows its paging buttons; WordPress prints none for a single page (decision 420.12).",
  },
  {
    site: DJANGO, pages: ["brands"], selector: ".visually-hidden",
    reason: "The word reviews after the count is for a screen reader and takes no room.",
  },
];

// Brand cards are put in the same order on both sites, by name: ours are ordered by the computed rating,
// WordPress orders the home page by its stored rating and the brands page by date (decisions 410.5 and D16).
const CARDS_IN_OWN_ORDER = ["home", "brands"];

// Each entry: the pages, the selectors, and the kinds of difference it covers, and why the difference stays.
// An entry that covers nothing fails the test too.
const EXPECTED = [
  {
    pages: /./, selectors: /^\.site-title$/, kinds: /^tag$/,
    reason: "The site name is not a heading: a page has one h1 (decision 410.11, finding AU).",
  },
  {
    pages: /^(home|brands|brand)$/, selectors: /^\.stars( \.star-full| \.star-empty| \.rating-value)?$/,
    kinds: /^(count|text|width)$/,
    reason: "The rating is computed from the reviews and differs from WordPress's stored number (D16).",
  },
  {
    pages: /^(brand|review)$/, selectors: /^\.brand-body \.content$/, kinds: /^text$/,
    reason: "WordPress turns straight quotes and dashes into curly ones when it prints; we print the stored text.",
  },
  {
    pages: /^brands$/, selectors: /^\.grid$/, kinds: /^tag$/,
    reason: "The cards are a list, so a screen reader says how many there are (criterion I29-AC2).",
  },
  {
    pages: /^brands$/, selectors: /^\.pagination$/, kinds: /^tag$/,
    reason: "The paging buttons sit in a nav landmark.",
  },
  {
    pages: /./, selectors: /./, kinds: /^style:overflow-wrap$/,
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

/** Read every element each selector matches on one page: its tag, its own text, its size, and its styles. */
async function read(site, name, width, selectors) {
  const page = await browser.newPage({ viewport: { width, height: 900 } });
  try {
    const address = PAGES[name];
    const reply = await page.goto(site + address, { waitUntil: "networkidle" });
    assert.equal(reply.status(), 200, `${site}${address} answered ${reply.status()}`);
    if (site === DJANGO && name === "brands") await page.locator("article.card").first().waitFor();

    for (const { selector, text } of ONLY_ON_ONE_SITE.filter((one) => one.site === site && one.pages.includes(name))) {
      const taken = await page.evaluate(({ selector, text }) => {
        let count = 0;
        for (const element of document.querySelectorAll(selector)) {
          const before = element.textContent;
          if (text) element.textContent = before.replace(new RegExp(text, "s"), "");
          else element.remove();
          if (!text || element.textContent !== before) count += 1;
        }
        return count;
      }, { selector, text });
      assert.ok(taken > 0, `${site}${address} no longer has ${selector}`);
    }
    if (CARDS_IN_OWN_ORDER.includes(name)) {
      assert.ok(await page.locator(".grid").count(), `${site}${address} has no .grid`);
      await page.evaluate(() => {
        const grid = document.querySelector(".grid");
        const title = (item) => item.querySelector("h3").textContent.trim();
        grid.append(...[...grid.children].sort((a, b) => title(a).localeCompare(title(b))));
      });
    }
    return await page.evaluate(
      ({ selectors, styles }) => {
        // An element's own text: without the text of anything inside it that another selector reads.
        const read = selectors.filter((one) => !["html", "body", "main > *"].includes(one)).join(", ");
        const ownText = (element) => {
          const parts = [];
          const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
          while (walker.nextNode()) {
            const parent = walker.currentNode.parentElement;
            if (parent.closest("head, script, style, noscript")) continue;
            const owner = parent.closest(read);
            if (owner === element || (!owner && !element.matches(read))) parts.push(walker.currentNode.data);
          }
          return parts.join("").replace(/\s+/g, " ").trim();
        };
        const found = {};
        for (const selector of selectors) {
          found[selector] = [...document.querySelectorAll(selector)].map((element) => {
            const box = element.getBoundingClientRect();
            const computed = getComputedStyle(element);
            return {
              tag: element.tagName,
              text: ownText(element),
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
  for (const name of Object.keys(PAGES)) {
    for (const width of WIDTHS) {
      const theirs = await read(WORDPRESS, name, width, selectors);
      const ours = await read(DJANGO, name, width, selectors);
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
