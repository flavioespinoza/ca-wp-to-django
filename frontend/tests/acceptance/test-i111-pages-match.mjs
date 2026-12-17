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
  "not found": "/no-such-page/",
};
const EVERY_PAGE = Object.keys(PAGES);
const WIDTHS = [1280, 390];
// The list item around each card of the brand list: ours only.
const ITEM = ".grid__item";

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
    site: WORDPRESS, pages: EVERY_PAGE,
    selector: '.site-nav a[href$="/review/"], .site-nav a[href$="/about/"]',
    reason: "The Reviews and About pages are not part of this work, so their two menu links are left out.",
  },
  {
    site: WORDPRESS, pages: ["home"], selector: '.section-header a[href$="/review/"]',
    reason: "The Reviews page is not part of this work, so the All reviews link is left out.",
  },
  {
    site: WORDPRESS, pages: ["review"], selector: ".review-byline", text: "\\s*\u00b7 Posted by .*$",
    reason: "The words Posted by repeated the reviewer's name and are dropped (decision 410.7).",
  },
  {
    site: WORDPRESS, pages: ["brands"], selector: ".pagination", holdsNoLink: true,
    reason: "With one page of brands WordPress prints an empty .pagination box (24 pixels of margin, no link) "
      + "and ours prints none (criterion I118-AC5). If the box holds a link, the pages differ in earnest and the test fails.",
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
    site: DJANGO, pages: ["brands"], selector: ".visually-hidden", takesNoRoom: true,
    reason: "The word reviews after the count is for a screen reader. Taking it off must move nothing.",
  },
];

// Brand cards are put in the same order on both sites, by name: ours are ordered by the computed rating,
// WordPress orders the home page by its stored rating and the brands page by date (decisions 410.5 and D16).
const CARDS_IN_OWN_ORDER = ["home", "brands"];

// Each entry: the pages, the selectors, and the kinds of difference it covers, and why the difference stays.
// `only` narrows it to some of the elements a selector matches, and to the values it may excuse.
// An entry that covers nothing fails the test too.
const EXPECTED = [
  {
    pages: /./, selectors: /^\.site-title$/, kinds: /^tag$/,
    reason: "The site name is not a heading: a page has one h1 (decision 410.11, finding AU).",
  },
  {
    pages: /^(home|brands|brand)$/, selectors: /^\.stars( \.star-full| \.star-empty| \.rating-value)?$/,
    kinds: /^(count|text|width)$/, only: ({ place }) => place === "brand rating",
    reason: "A brand's rating is computed from its reviews and differs from WordPress's stored number (D16). "
      + "What it must be is checked below, against the reviews WordPress shows.",
  },
  {
    pages: /^brands$/, selectors: /^\.grid$/, kinds: /^tag$/,
    reason: "The cards are a list, so a screen reader says how many there are (criterion I29-AC2).",
  },
  {
    pages: /./, selectors: /./, kinds: /^style:overflow-wrap$/,
    only: ({ wraps, ours }) => wraps && ours === "anywhere",
    reason: "A long word wraps inside its card, its review, or its page's own text (issue #106, issue #146).",
  },
  {
    pages: /^not found$/, selectors: /^(\.page-body( h1)?|\.brand-hero( h1)?)$/, kinds: /^count$/,
    reason: "The not-found page uses a full-width .brand-hero band instead of WordPress's narrow .page-body card (issue #146, decision 410.18).",
  },
  {
    pages: /^not found$/, selectors: /^main > \*$/,
    kinds: /^(tag|width|height|style:(background-color|margin-(left|right)|padding-(top|right|bottom|left)|border-bottom-(width|color)|max-width))$/,
    reason: "The top block of main on the not-found page is the full-width section.brand-hero band instead of div.container (issue #146, decision 410.18).",
  },
  {
    pages: /^not found$/, selectors: /^(html|body|\.container)$/, kinds: /^(height|text)$/,
    reason: "The full-width .brand-hero band changes the height of the not-found page and puts its paragraphs directly inside .container (issue #146, decision 410.18).",
  },
];

// What the mouse can rest on. The first of each that a WordPress page holds is hovered on both sites.
const HOVERED = [
  ".site-title a", ".site-nav a", ".section-header a", ".card", ".card h3 a", ".card .meta a", ".brand-meta a",
  ".review-item", ".review-item h3 a", ".brand-link a", ".page-body a, .brand-hero a",
];
const HOVER_STYLES = [...STYLES.filter((name) => name !== "overflow-wrap"), "transform", "text-decoration-line"];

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

/** Open one page of one site, and take off what only that site has. */
async function open(site, name, width) {
  const page = await browser.newPage({ viewport: { width, height: 900 } });
  const address = PAGES[name];
  const reply = await page.goto(site + address, { waitUntil: "networkidle" });
  assert.equal(reply.status(), name === "not found" ? 404 : 200, `${site}${address} answered ${reply.status()}`);
  if (site === DJANGO && name === "brands") await page.locator("article.card").first().waitFor();

  for (const step of ONLY_ON_ONE_SITE.filter((one) => one.site === site && one.pages.includes(name))) {
    const { taken, moved, links } = await page.evaluate(({ selector, text }) => {
      const boxes = () =>
        [...document.querySelectorAll("body *")]
          .filter((element) => !element.closest(selector))
          .map((element) => [element, JSON.stringify(element.getBoundingClientRect())]);
      const before = new Map(boxes());
      let taken = 0;
      const links = [...document.querySelectorAll(selector)].reduce((sum, element) => sum + element.querySelectorAll("a[href]").length, 0);
      for (const element of document.querySelectorAll(selector)) {
        const was = element.textContent;
        if (text) element.textContent = was.replace(new RegExp(text, "s"), "");
        else element.remove();
        if (!text || element.textContent !== was) taken += 1;
      }
      const moved = boxes().filter(([element, box]) => before.get(element) !== box);
      return { taken, links, moved: moved.map(([element]) => `${element.tagName}.${element.className}`) };
    }, { selector: step.selector, text: step.text });
    assert.ok(taken > 0, `${site}${address} no longer has ${step.selector}`);
    if (step.holdsNoLink) assert.equal(links, 0, `${step.selector} on ${site}${address} holds ${links} link(s); only an empty box is a known difference`);
    if (step.takesNoRoom) assert.deepEqual(moved, [], `${step.selector} takes room on ${address} at ${width}`);
  }
  if (CARDS_IN_OWN_ORDER.includes(name)) {
    assert.ok(await page.locator(".grid").count(), `${site}${address} has no .grid`);
    await page.evaluate(() => {
      const grid = document.querySelector(".grid");
      const title = (item) => item.querySelector("h3").textContent.trim();
      grid.append(...[...grid.children].sort((a, b) => title(a).localeCompare(title(b))));
    });
  }
  return page;
}

/** Read every element each selector matches: its tag, its own text, its size, and its styles; and every row of stars. */
async function read(site, name, width, selectors) {
  const page = await open(site, name, width);
  try {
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
          // WordPress prints a body with curly quotes and a line break between paragraphs; we print it as stored.
          const body = element.matches(".brand-body .content");
          const text = parts.join(body ? " " : "").replace(/\s+/g, " ").trim();
          return body ? text.replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"') : text;
        };
        // The brand a row of stars speaks for, or null when it is the rating of one review.
        const ratedBrand = (element) => {
          const hero = element.closest(".brand-hero");
          const card = element.closest(".card");
          if (hero) return hero.querySelector("h1").textContent.trim();
          return card?.querySelector(".badge") ? card.querySelector("h3").textContent.trim() : null;
        };
        const found = {};
        for (const selector of selectors) {
          found[selector] = [...document.querySelectorAll(selector)].map((element) => {
            const box = element.getBoundingClientRect();
            const computed = getComputedStyle(element);
            return {
              place: element.closest(".stars") && ratedBrand(element) ? "brand rating" : "",
              wraps: element.closest(".card, .review-item, .brand-hero, .brand-body, .review-hero") !== null,
              tag: element.tagName,
              // Where a link goes, on either site: its path and query, and not the address of the site (issue #129).
              href: element.hasAttribute("href")
                ? new URL(element.href).pathname + new URL(element.href).search + new URL(element.href).hash
                : "",
              text: ownText(element),
              width: Math.round(box.width * 100) / 100,
              height: Math.round(box.height * 100) / 100,
              ...Object.fromEntries(styles.map((name) => [`style:${name}`, computed.getPropertyValue(name)])),
            };
          });
        }
        const stars = [...document.querySelectorAll(".stars")].map((element) => ({
          brand: ratedBrand(element),
          full: element.querySelectorAll(".star-full").length,
          empty: element.querySelectorAll(".star-empty").length,
          value: element.querySelector(".rating-value")?.textContent.trim() ?? null,
          label: element.getAttribute("aria-label"),
          role: element.getAttribute("role"),
        }));
        return { found, stars };
      },
      { selectors, styles: STYLES },
    );
  } finally {
    await page.close();
  }
}

/** Compute each brand's rating from the review stars its WordPress page shows. */
async function ratingsFromReviews() {
  const page = await browser.newPage();
  try {
    await page.goto(`${WORDPRESS}/brand/`, { waitUntil: "networkidle" });
    const addresses = await page.locator(".card h3 a").evaluateAll((links) => links.map((link) => link.href));
    const ratings = new Map();
    for (const address of addresses) {
      await page.goto(address, { waitUntil: "networkidle" });
      const [name, given] = await page.evaluate(() => [
        document.querySelector(".brand-hero h1").textContent.trim(),
        [...document.querySelectorAll(".review-item .stars")].map((row) => row.querySelectorAll(".star-full").length),
      ]);
      const sum = given.reduce((total, one) => total + one, 0);
      ratings.set(name, Math.round((sum * 10) / given.length) / 10);
    }
    return ratings;
  } finally {
    await page.close();
  }
}

/** List every element that differs for one selector. A brand's own rating is paired apart from the reviews' stars. */
function differences(theirs, ours) {
  const found = [];
  for (const place of ["", "brand rating"]) {
    const [a, b] = [theirs, ours].map((list) => list.filter((one) => one.place === place));
    if (a.length !== b.length) found.push({ kind: "count", place, theirs: a.length, ours: b.length });
    for (let i = 0; i < Math.min(a.length, b.length); i += 1) {
      for (const kind of Object.keys(a[i])) {
        if (kind === "place" || kind === "wraps" || a[i][kind] === b[i][kind]) continue;
        found.push({ kind, place, wraps: b[i].wraps, theirs: a[i][kind], ours: b[i][kind] });
      }
    }
  }
  return found;
}

test("I111-AC3: our pages match WordPress, and every remaining difference is listed with its reason", async (t) => {
  const selectors = [...themeSelectors(), ...EXTRA_SELECTORS];
  const ratings = await ratingsFromReviews();
  assert.equal(ratings.size, 5, "Expected the five brands of the WordPress site");
  const used = new Set();
  const unlisted = new Set();
  let listed = 0;
  let elements = 0;
  for (const name of EVERY_PAGE) {
    for (const width of WIDTHS) {
      const theirs = await read(WORDPRESS, name, width, selectors);
      // WordPress has no list item around a card, so the one of ours is read apart, for what is left of it (issue #129).
      const ours = await read(DJANGO, name, width, [...selectors, ITEM]);
      const items = ours.found[ITEM];
      if (name === "brands") assert.ok(items.length > 0, `brands at ${width}: no ${ITEM} to read`);
      for (const item of items) {
        assert.equal(item["style:opacity"], "1", `${name} at ${width}: a card's ${ITEM} has opacity ${item["style:opacity"]}`);
      }
      for (const selector of selectors) {
        elements += theirs.found[selector].length;
        for (const one of differences(theirs.found[selector], ours.found[selector])) {
          const entry = EXPECTED.find(
            ({ pages, selectors, kinds, only }) =>
              pages.test(name) && selectors.test(selector) && kinds.test(one.kind) && (!only || only(one)),
          );
          if (entry) {
            used.add(entry);
            listed += 1;
          } else {
            const values = [one.theirs, one.ours].map((value) => String(value).slice(0, 90)).join(" -> ");
            unlisted.add(`${name} at ${width}, ${selector}, ${one.kind}: ${values}`);
          }
        }
      }

      const reviews = (stars) => stars.filter((one) => one.brand === null).map(({ role, ...one }) => one);
      assert.deepEqual(reviews(ours.stars), reviews(theirs.stars), `${name} at ${width}: a review's stars are not its own`);
      for (const { brand, full, empty, value, label, role } of ours.stars) {
        assert.equal(role, "img", `${name}: a row of stars has no role for its label`);
        assert.equal(full + empty, 5, `${name}: ${brand ?? "a review"} shows ${full} full and ${empty} empty stars`);
        if (brand === null) continue;
        const rating = ratings.get(brand);
        assert.equal(value, rating.toFixed(1), `${name}: the rating of ${brand}`);
        assert.equal(full, Math.floor(rating), `${name}: the full stars of ${brand}`);
        assert.equal(label, `Rating: ${rating.toFixed(1)} out of 5`, `${name}: the label of ${brand}`);
      }
    }
  }
  t.diagnostic(`${elements} WordPress elements read, ${listed} listed differences, ${unlisted.size} unlisted`);
  assert.ok(elements > 500, `Only ${elements} elements were read on the WordPress pages`);
  assert.equal(unlisted.size, 0, `Differences with no listed reason:\n${[...unlisted].join("\n")}`);
  const stale = EXPECTED.filter((entry) => !used.has(entry)).map((entry) => entry.reason);
  assert.deepEqual(stale, [], "These listed differences no longer exist");
});

test("I111-AC8: what the mouse rests on looks the same on both sites", async (t) => {
  const different = [];
  let hovered = 0;
  for (const name of EVERY_PAGE) {
    const theirs = await open(WORDPRESS, name, 1280);
    const ours = await open(DJANGO, name, 1280);
    try {
      let changed = 0;
      for (const selector of HOVERED) {
        if ((await theirs.locator(selector).count()) === 0) continue;
        const looks = [];
        for (const page of [theirs, ours]) {
          assert.ok(await page.locator(selector).count(), `${page.url()} has no ${selector}`);
          const look = () =>
            page.locator(selector).first().evaluate(async (element, names) => {
              await Promise.all(document.getAnimations().map((animation) => animation.finished));
              return [element, element.closest(".card")].filter(Boolean).map((one) => {
                const computed = getComputedStyle(one);
                return Object.fromEntries(names.map((style) => [style, computed.getPropertyValue(style)]));
              });
            }, HOVER_STYLES);
          await page.mouse.move(0, 0);
          const rest = JSON.stringify(await look());
          await page.locator(selector).first().hover();
          const under = await look();
          if (page === theirs && JSON.stringify(under) !== rest) changed += 1;
          looks.push(under);
        }
        hovered += 1;
        for (const [index, look] of looks[0].entries()) {
          for (const style of HOVER_STYLES) {
            if (look[style] !== looks[1][index]?.[style]) {
              different.push(`${name}, ${selector}:hover, ${style}: ${look[style]} -> ${looks[1][index]?.[style]}`);
            }
          }
        }
      }
      assert.ok(changed > 0, `Nothing on the WordPress ${name} page changed under the mouse`);
    } finally {
      await theirs.close();
      await ours.close();
    }
  }
  t.diagnostic(`${hovered} elements hovered on each site, ${different.length} differences`);
  assert.deepEqual(different, []);
});
