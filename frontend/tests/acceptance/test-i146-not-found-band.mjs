// Full-width top band on the not-found page and 10 percent watermark opacity (issue #146, criteria I146-AC1, I146-AC2, I146-AC3).
//
// Checks all five page kinds (/, /brand/, /brand/acme-insurance/, /review/great-service/, /no-such-page/)
// at widths 1728, 1280, 768, 390, and 320px in Chromium for `EXPECTED_ENV` (`production`, `development`, or `preview`):
// - I146-AC1 (Every Letter): in non-production, the watermark label's text bounding box is not wider than its band
//   and fits horizontally inside the band at every width, both with the page font stack and with an embedded
//   host-independent wide TrueType font (700/1000 em per uppercase glyph, 7.70em for DEVELOPMENT).
// - I146-AC2 (The Band): in production, development, and preview, the top band holding h1 starts at the window's
//   left edge and ends at its right edge on all five page kinds at every width.
// - I146-AC3 (The Number): in non-production, the watermark label's effective opacity is 0.10 (10 percent) on all
//   five page kinds at every width; in production, no .env-watermark element or DEVELOPMENT/PREVIEW word appears in HTML.
//
// Run it with `frontend/tests/acceptance/run-i146-e2e.sh`, which cycles `web` through `production`,
// `development`, and `preview`.
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright";
import { DJANGO, openSites } from "./i111-support.mjs";

const BASE_URL = DJANGO;
const EXPECTED_ENV = process.env.EXPECTED_ENV || "development";
const WIDTHS = [1728, 1280, 768, 390, 320];
const PAGES = [
  { name: "home", path: "/", status: 200 },
  { name: "brands", path: "/brand/", status: 200 },
  { name: "brand", path: "/brand/acme-insurance/", status: 200 },
  { name: "review", path: "/review/great-service/", status: 200 },
  { name: "not-found", path: "/no-such-page/", status: 404 },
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

async function withPage(width, fn) {
  const context = await browser.newContext({ viewport: { width, height: 900 } });
  const page = await context.newPage();
  page.setDefaultTimeout(8000);
  try {
    return await fn(page);
  } finally {
    await context.close();
  }
}

// Planted fault: the card comes back on the 404 page, or the word is one and a half times as big.
test(`I146-AC1 (${EXPECTED_ENV}): watermark label fits horizontally inside its band on all five page kinds at 1728..320px`, async () => {
  if (EXPECTED_ENV === "production") return;

  for (const width of WIDTHS) {
    await withPage(width, async (page) => {
      for (const entry of PAGES) {
        const resp = await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        assert.equal(resp.status(), entry.status, `${entry.path} (${width}px): status`);
        await page.locator("h1").first().waitFor();

        const m = await page.evaluate(() => {
          const label = document.querySelector(".env-watermark .env-watermark__label");
          const h1El = document.querySelector("h1");
          if (!label || !h1El) return null;
          const band =
            h1El.closest(".hero, .brand-hero, .review-hero") ||
            [...document.querySelectorAll("main > *")].find(
              (el) => el.contains(h1El) && !el.classList.contains("env-watermark"),
            );
          if (!band) return { noBand: true };

          const range = document.createRange();
          range.selectNodeContents(label);
          const lr = range.getBoundingClientRect();
          const br = band.getBoundingClientRect();
          return {
            labelWidth: lr.width,
            labelLeft: lr.left,
            labelRight: lr.right,
            bandWidth: br.width,
            bandLeft: br.left,
            bandRight: br.right,
          };
        });

        const where = `${entry.path} (${width}px)`;
        assert.ok(m && !m.noBand, `${where}: missing watermark label, h1, or top band`);
        assert.ok(
          m.labelWidth <= m.bandWidth + 0.5,
          `${where}: watermark text width ${m.labelWidth.toFixed(1)}px exceeds band width ${m.bandWidth.toFixed(1)}px`,
        );
        assert.ok(
          m.labelLeft >= m.bandLeft - 0.5 && m.labelRight <= m.bandRight + 0.5,
          `${where}: watermark text [${m.labelLeft.toFixed(1)}, ${m.labelRight.toFixed(1)}] extends outside band [${m.bandLeft.toFixed(1)}, ${m.bandRight.toFixed(1)}]`,
        );
      }
    });
  }
});

// Planted fault: the card comes back on the 404 page.
test(`I146-AC2 (${EXPECTED_ENV}): top band spans full window width on all five page kinds at 1728..320px`, async () => {
  for (const width of WIDTHS) {
    await withPage(width, async (page) => {
      for (const entry of PAGES) {
        const resp = await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        assert.equal(resp.status(), entry.status, `${entry.path} (${width}px): status`);
        await page.locator("h1").first().waitFor();

        const m = await page.evaluate(() => {
          const h1El = document.querySelector("h1");
          if (!h1El) return null;
          const band =
            h1El.closest(".hero, .brand-hero, .review-hero") ||
            [...document.querySelectorAll("main > *")].find(
              (el) => el.contains(h1El) && !el.classList.contains("env-watermark"),
            );
          if (!band) return { noBand: true };

          const br = band.getBoundingClientRect();
          return {
            bandLeft: br.left,
            bandRight: br.right,
            clientWidth: document.documentElement.clientWidth,
          };
        });

        const where = `${entry.path} (${width}px)`;
        assert.ok(m && !m.noBand, `${where}: missing h1 or top band`);
        assert.ok(
          Math.abs(m.bandLeft) <= 1,
          `${where}: top band left edge is ${m.bandLeft.toFixed(1)}px, expected 0px`,
        );
        assert.ok(
          Math.abs(m.bandRight - m.clientWidth) <= 1,
          `${where}: top band right edge is ${m.bandRight.toFixed(1)}px, expected window width ${m.clientWidth}px`,
        );
      }
    });
  }
});

// Planted fault: opacity is 0.22 again, or watermark leaks into production HTML.
test(`I146-AC3 (${EXPECTED_ENV}): watermark effective opacity is 0.10 in non-production and absent in production`, async () => {
  for (const width of WIDTHS) {
    await withPage(width, async (page) => {
      for (const entry of PAGES) {
        const resp = await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        assert.equal(resp.status(), entry.status, `${entry.path} (${width}px): status`);
        const where = `${entry.path} (${width}px)`;

        if (EXPECTED_ENV === "production") {
          const rawHtml = await resp.text();
          assert.doesNotMatch(rawHtml, /env-watermark/, `${where}: watermark class leaked into production HTML`);
          assert.doesNotMatch(
            rawHtml,
            /\bDEVELOPMENT\b|\bPREVIEW\b/,
            `${where}: watermark word leaked into production HTML`,
          );
          assert.equal(
            await page.locator(".env-watermark").count(),
            0,
            `${where}: watermark element rendered in production`,
          );
          continue;
        }

        const opacity = await page.evaluate(() => {
          const label = document.querySelector(".env-watermark .env-watermark__label");
          if (!label) return null;
          const parseAlpha = (color) => {
            const rgba = color.match(/rgba?\([^,]+,[^,]+,[^,]+(?:,\s*([0-9.]+))?\)/);
            if (rgba) return rgba[1] !== undefined ? parseFloat(rgba[1]) : 1;
            const slash = color.match(/\/\s*([0-9.]+)(%?)\s*\)/);
            if (slash) return slash[2] === "%" ? parseFloat(slash[1]) / 100 : parseFloat(slash[1]);
            return 1;
          };
          const ls = getComputedStyle(label);
          let effective = parseAlpha(ls.color);
          for (let el = label; el; el = el.parentElement) effective *= parseFloat(getComputedStyle(el).opacity);
          return effective;
        });

        assert.ok(opacity !== null, `${where}: missing .env-watermark .env-watermark__label`);
        assert.ok(
          Math.abs(opacity - 0.10) <= 0.01,
          `${where}: effective opacity ${opacity.toFixed(3)}, expected 0.10`,
        );
      }
    });
  }
});

// Build a minimal, OTS-valid TrueType font where A-Z and a-z have a fixed advance width
// (`advanceWidth` units per 1000 unitsPerEm; default 700 = 0.70em per glyph, 7.70em for "DEVELOPMENT").
function buildWideTrueTypeFont(advanceWidth = 700) {
  const unitsPerEm = 1000;
  const numGlyphs = 27; // 0: .notdef, 1..26: A..Z (and a..z)

  const u16 = (v) => [(v >>> 8) & 0xff, v & 0xff];
  const i16 = (v) => u16(v < 0 ? 0x10000 + v : v);
  const u32 = (v) => [(v >>> 24) & 0xff, (v >>> 16) & 0xff, (v >>> 8) & 0xff, v & 0xff];
  const ascii = (s) => [...s].map((ch) => ch.charCodeAt(0));
  const utf16be = (s) => [...s].flatMap((ch) => u16(ch.charCodeAt(0)));
  const bytes = (...parts) => Uint8Array.from(parts.flat(Infinity));

  // Single 4-point square contour (26 bytes, padded to 28 bytes so short loca offsets are even).
  const oneGlyph = bytes(
    i16(1), // numberOfContours
    i16(0), i16(0), i16(advanceWidth), i16(700), // xMin, yMin, xMax, yMax
    u16(3), // endPtsOfContours[0]
    u16(0), // instructionLength
    // flags: 4 on-curve points; dx/dy encoded as 1-byte unsigned (positive) or 0 (same)
    [0x01 | 0x10 | 0x20, 0x01 | 0x02 | 0x10 | 0x20, 0x01 | 0x10 | 0x04 | 0x20, 0x01 | 0x02 | 0x20],
    // xCoordinates: (0), (+250), (0), (-250) -> flags handle signs
    [250, 250],
    // yCoordinates: (0), (0), (+250), (0)
    [250],
    [0], // pad to 24 bytes (even for short loca)
  );
  const glyf = new Uint8Array(oneGlyph.length * numGlyphs);
  const locaParts = [];
  for (let i = 0; i < numGlyphs; i += 1) {
    glyf.set(oneGlyph, i * oneGlyph.length);
    locaParts.push(u16((i * oneGlyph.length) / 2));
  }
  locaParts.push(u16(glyf.length / 2));
  const loca = bytes(locaParts);

  const head = bytes(
    u32(0x00010000), // majorVersion=1, minorVersion=0
    u32(0x00010000), // fontRevision=1.0
    u32(0), // checkSumAdjustment (filled below)
    u32(0x5f0f3cf5), // magicNumber
    u16(0x000b), // flags
    u16(unitsPerEm),
    u32(0), u32(0), // created
    u32(0), u32(0), // modified
    i16(0), i16(0), i16(advanceWidth), i16(700), // xMin, yMin, xMax, yMax
    u16(0), // macStyle
    u16(8), // lowestRecPPEM
    i16(2), // fontDirectionHint
    i16(0), // indexToLocFormat (short)
    i16(0), // glyphDataFormat
  );

  const hhea = bytes(
    u32(0x00010000), // version 1.0
    i16(800), // ascent
    i16(-200), // descent
    i16(0), // lineGap
    u16(advanceWidth), // advanceWidthMax
    i16(0), // minLeftSideBearing
    i16(0), // minRightSideBearing
    i16(advanceWidth), // xMaxExtent
    i16(1), i16(0), i16(0), // caretSlopeRise, caretSlopeRun, caretOffset
    i16(0), i16(0), i16(0), i16(0), // reserved
    i16(0), // metricDataFormat
    u16(numGlyphs), // numberOfHMetrics
  );

  const hmtx = bytes(Array.from({ length: numGlyphs }, () => [...u16(advanceWidth), ...i16(0)]));

  const maxp = bytes(
    u32(0x00010000), // version 1.0
    u16(numGlyphs),
    u16(4), // maxPoints
    u16(1), // maxContours
    u16(0), u16(0), // maxCompositePoints, maxCompositeContours
    u16(2), // maxZones
    u16(0), u16(0), u16(0), u16(0), u16(0), u16(0), u16(0), u16(0),
  );

  // cmap format 4: segment 0 = A..Z -> 1..26, segment 1 = a..z -> 1..26, segment 2 = 0xFFFF sentinel
  const segCount = 3;
  const subtableLen = 14 + segCount * 8 + 2;
  const cmap = bytes(
    u16(0), u16(1), // version, numTables
    u16(3), u16(1), u32(12), // platformID=3 (Windows), encodingID=1 (Unicode BMP), offset=12
    u16(4), u16(subtableLen), u16(0), // format=4, length, language
    u16(segCount * 2), u16(4), u16(1), u16(segCount * 2 - 4), // segCountX2, searchRange, entrySelector, rangeShift
    u16(0x005a), u16(0x007a), u16(0xffff), // endCode
    u16(0), // reservedPad
    u16(0x0041), u16(0x0061), u16(0xffff), // startCode
    i16(1 - 0x0041), i16(1 - 0x0061), i16(1), // idDelta
    u16(0), u16(0), u16(0), // idRangeOffset
  );

  const os2 = bytes(
    u16(3), // version 3 (96 bytes)
    i16(advanceWidth), // xAvgCharWidth
    u16(400), // usWeightClass
    u16(5), // usWidthClass
    u16(0), // fsType
    i16(650), i16(600), i16(0), i16(75), // ySubscript
    i16(650), i16(600), i16(0), i16(350), // ySuperscript
    i16(50), i16(300), // yStrikeout
    i16(0), // sFamilyClass
    [0, 0, 0, 0, 0, 0, 0, 0, 0, 0], // panose
    u32(1), u32(0), u32(0), u32(0), // ulUnicodeRange1..4 (Basic Latin)
    ascii("TEST"), // achVendID
    u16(0x0040), // fsSelection (REGULAR)
    u16(0x0041), u16(0x007a), // usFirstCharIndex, usLastCharIndex
    i16(800), i16(-200), i16(0), // sTypoAscender, sTypoDescender, sTypoLineGap
    u16(800), u16(200), // usWinAscent, usWinDescent
    u32(1), u32(0), // ulCodePageRange1..2
    i16(500), i16(700), // sxHeight, sCapHeight
    u16(0), u16(0x0041), u16(1), // usDefaultChar, usBreakChar, usMaxContext
  );

  const nameEntries = [
    [1, "I146WideTest"],
    [2, "Regular"],
    [4, "I146WideTest Regular"],
    [6, "I146WideTest-Regular"],
  ];
  let strOffset = 0;
  const nameRecords = [];
  const nameStrings = [];
  for (const [nameId, str] of nameEntries) {
    const encoded = utf16be(str);
    nameRecords.push([...u16(3), ...u16(1), ...u16(0x0409), ...u16(nameId), ...u16(encoded.length), ...u16(strOffset)]);
    nameStrings.push(encoded);
    strOffset += encoded.length;
  }
  const name = bytes(u16(0), u16(nameEntries.length), u16(6 + nameEntries.length * 12), nameRecords, nameStrings);

  const post = bytes(
    u32(0x00030000), // format 3.0 (no glyph names)
    u32(0), i16(-100), i16(50),
    u32(0), u32(0), u32(0), u32(0), u32(0),
  );

  const tables = [
    ["OS/2", os2],
    ["cmap", cmap],
    ["glyf", glyf],
    ["head", head],
    ["hhea", hhea],
    ["hmtx", hmtx],
    ["loca", loca],
    ["maxp", maxp],
    ["name", name],
    ["post", post],
  ].sort(([a], [b]) => (a < b ? -1 : 1));

  const checksum = (buf) => {
    let sum = 0;
    for (let i = 0; i < buf.length; i += 4) {
      const word =
        ((buf[i] || 0) << 24) | ((buf[i + 1] || 0) << 16) | ((buf[i + 2] || 0) << 8) | (buf[i + 3] || 0);
      sum = (sum + (word >>> 0)) >>> 0;
    }
    return sum;
  };

  const numTables = tables.length;
  const entrySelector = Math.floor(Math.log2(numTables));
  const searchRange = (1 << entrySelector) * 16;
  const rangeShift = numTables * 16 - searchRange;
  let offset = 12 + numTables * 16;
  const dirParts = [u32(0x00010000), u16(numTables), u16(searchRange), u16(entrySelector), u16(rangeShift)];
  const bodyParts = [];
  let headOffset = 0;

  for (const [tag, data] of tables) {
    if (tag === "head") headOffset = offset;
    const padLen = (4 - (data.length % 4)) % 4;
    dirParts.push(ascii(tag), u32(checksum(data)), u32(offset), u32(data.length));
    bodyParts.push([...data], Array(padLen).fill(0));
    offset += data.length + padLen;
  }

  const font = bytes(dirParts, bodyParts);
  const adjustment = (0xb1b0afba - checksum(font)) >>> 0;
  font.set(u32(adjustment), headOffset + 8);
  return font;
}

const WIDE_TEST_FONT_BYTES = Array.from(buildWideTrueTypeFont(700));

// Planted fault: watermark font-size scaling stays at 13.2vw, overflowing wide fallback fonts (~7.61-7.70em).
test(`I146-AC1 wide font (${EXPECTED_ENV}): watermark label fits inside its band under a 0.70em/glyph test font at 1728..320px`, async () => {
  if (EXPECTED_ENV === "production") {
    await withPage(1280, async (page) => {
      for (const entry of PAGES) {
        const resp = await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        assert.equal(resp.status(), entry.status, `${entry.path} (1280px): status`);
        assert.equal(
          await page.locator(".env-watermark").count(),
          0,
          `${entry.path} (1280px): watermark element rendered in production`,
        );
      }
    });
    return;
  }

  for (const width of WIDTHS) {
    await withPage(width, async (page) => {
      for (const entry of PAGES) {
        const resp = await page.goto(`${BASE_URL}${entry.path}`, { waitUntil: "networkidle" });
        assert.equal(resp.status(), entry.status, `${entry.path} (${width}px): status`);
        await page.locator("h1").first().waitFor();

        const m = await page.evaluate(async (fontBytes) => {
          const face = new FontFace("I146WideTest", new Uint8Array(fontBytes));
          await face.load();
          document.fonts.add(face);
          const style = document.createElement("style");
          style.textContent = '.env-watermark__label { font-family: "I146WideTest" !important; }';
          document.head.appendChild(style);
          await document.fonts.ready;

          const label = document.querySelector(".env-watermark .env-watermark__label");
          const h1El = document.querySelector("h1");
          if (!label || !h1El) return { fontStatus: face.status, missing: true };
          const band =
            h1El.closest(".hero, .brand-hero, .review-hero") ||
            [...document.querySelectorAll("main > *")].find(
              (el) => el.contains(h1El) && !el.classList.contains("env-watermark"),
            );
          if (!band) return { fontStatus: face.status, noBand: true };

          const range = document.createRange();
          range.selectNodeContents(label);
          const lr = range.getBoundingClientRect();
          const br = band.getBoundingClientRect();
          return {
            fontStatus: face.status,
            labelWidth: lr.width,
            labelLeft: lr.left,
            labelRight: lr.right,
            bandWidth: br.width,
            bandLeft: br.left,
            bandRight: br.right,
          };
        }, WIDE_TEST_FONT_BYTES);

        const where = `${entry.path} (${width}px, I146WideTest 0.70em)`;
        assert.equal(m.fontStatus, "loaded", `${where}: custom wide test font failed to load (status=${m.fontStatus})`);
        assert.ok(!m.missing && !m.noBand, `${where}: missing watermark label, h1, or top band`);
        assert.ok(
          m.labelWidth <= m.bandWidth + 0.5,
          `${where}: watermark text width ${m.labelWidth.toFixed(1)}px exceeds band width ${m.bandWidth.toFixed(1)}px`,
        );
        assert.ok(
          m.labelLeft >= m.bandLeft - 0.5 && m.labelRight <= m.bandRight + 0.5,
          `${where}: watermark text [${m.labelLeft.toFixed(1)}, ${m.labelRight.toFixed(1)}] extends outside band [${m.bandLeft.toFixed(1)}, ${m.bandRight.toFixed(1)}]`,
        );
      }
    });
  }
});
