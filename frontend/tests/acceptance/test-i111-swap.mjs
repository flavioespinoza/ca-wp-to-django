// The swap test (issue #111, item I): our compiled theme layer takes the place of the theme's own
// stylesheet on the running WordPress site, and no pixel of the page may change.
// See: https://github.com/flavioespinoza/ca-wp-to-django/issues/111
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { chromium } from "playwright";
import { THEME_CSS, WORDPRESS, openSites } from "./i111-support.mjs";

const THEME_STYLESHEET = /\/themes\/consumer-reviews\/style\.css/;
const WIDTHS = [1280, 768, 640, 390];
const PAGES = {
  home: "/",
  brands: "/brand/",
  brand: "/brand/acme-insurance/",
  "second brand": "/brand/urbanretail-co/",
  reviews: "/review/",
  "reviews, page 2": "/review/page/2/",
  review: "/review/return-policy-is-generous-with-caveats/",
  about: "/about/",
  "not found": "/no-such-page/",
};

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

/** Take a full-page picture of one WordPress page, with the theme's stylesheet replaced when `css` is given. */
async function picture(address, width, css) {
  const page = await browser.newPage({ viewport: { width, height: 900 }, deviceScaleFactor: 2 });
  try {
    let served = 0;
    await page.route(THEME_STYLESHEET, async (route) => {
      served += 1;
      if (css === undefined) await route.continue();
      else await route.fulfill({ status: 200, contentType: "text/css; charset=utf-8", body: css });
    });
    const reply = await page.goto(WORDPRESS + address, { waitUntil: "networkidle" });
    assert.ok([200, 404].includes(reply.status()), `${address} answered ${reply.status()}`);
    assert.equal(await page.locator("header.site-header").count(), 1, `${address} is not a page of the theme`);
    assert.equal(served, 1, `${address} asked for the theme's stylesheet ${served} times, expected once`);
    return await page.screenshot({ fullPage: true, animations: "disabled" });
  } finally {
    await page.close();
  }
}

/** Count the pixels that differ between two pictures, a difference in size included. */
async function differentPixels(before, after) {
  if (before.equals(after)) return 0;
  const page = await browser.newPage();
  try {
    return await page.evaluate(async (pictures) => {
      const images = await Promise.all(
        pictures.map(async (data) => createImageBitmap(await (await fetch(`data:image/png;base64,${data}`)).blob())),
      );
      const width = Math.max(...images.map((image) => image.width));
      const height = Math.max(...images.map((image) => image.height));
      const [a, b] = images.map((image) => {
        const context = new OffscreenCanvas(width, height).getContext("2d");
        context.drawImage(image, 0, 0);
        return new Uint32Array(context.getImageData(0, 0, width, height).data.buffer);
      });
      let count = 0;
      for (let i = 0; i < a.length; i += 1) if (a[i] !== b[i]) count += 1;
      return count;
    }, [before.toString("base64"), after.toString("base64")]);
  } finally {
    await page.close();
  }
}

function compiledTheme() {
  assert.ok(fs.existsSync(THEME_CSS), `The theme layer is not compiled: ${THEME_CSS} is missing`);
  return fs.readFileSync(THEME_CSS, "utf8");
}

test("I111-AC1: the compiled theme layer changes zero pixels on nine WordPress pages at four widths", async (t) => {
  const css = compiledTheme();
  const changed = [];
  let compared = 0;
  for (const [name, address] of Object.entries(PAGES)) {
    for (const width of WIDTHS) {
      const count = await differentPixels(await picture(address, width), await picture(address, width, css));
      compared += 1;
      if (count > 0) changed.push(`${name} at ${width}: ${count} pixels`);
    }
  }
  t.diagnostic(`${compared} pairs of pictures compared, ${changed.length} differ`);
  assert.equal(compared, 36);
  assert.deepEqual(changed, []);
});

test("I111-AC2: one padding changed by 2 pixels makes the swap test fail", async (t) => {
  const css = compiledTheme();
  const faulty = css.replace(/(\.card \{[^}]*?padding: )22px/, (_, rule) => `${rule}24px`);
  assert.notEqual(faulty, css, "The fault was not planted: no 22px padding found in the .card rule");
  const count = await differentPixels(await picture("/", 1280), await picture("/", 1280, faulty));
  t.diagnostic(`${count} pixels differ with the fault planted`);
  assert.ok(count > 0, "A padding changed by 2 pixels went unseen");
});
