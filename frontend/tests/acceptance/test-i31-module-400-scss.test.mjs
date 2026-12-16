import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const REPO_ROOT = path.resolve(import.meta.dirname, "../../..");
const FRONTEND_DIR = path.join(REPO_ROOT, "frontend");
const SCSS_DIR = path.join(FRONTEND_DIR, "scss");
const DIST_CSS = path.join(FRONTEND_DIR, "dist", "main.css");
const THEME_CSS = path.join(FRONTEND_DIR, "dist", "theme.css");
const REF_CSS = path.join(REPO_ROOT, "reference", "theme.css");
const MANAGE_PY = process.env.MANAGE_PY || path.join(REPO_ROOT, "backend", "manage.py");

const BARE_ELEMENT_ROWS = [
  { name: "bare *", selectors: ["*"] },
  { name: "bare html", selectors: ["html"] },
  { name: "bare body", selectors: ["body"] },
  { name: "bare a", selectors: ["a"] },
  { name: "bare a:hover", selectors: ["a:hover"] },
  { name: "bare img", selectors: ["img"] },
];

// The theme layer keeps the reference's own selectors, so each row holds one list (issue #111).
const CLASS_MAP = [
  { selectors: [".container"] },
  { selectors: [".site-header"] },
  { selectors: [".container", ".site-header .container"] },
  { selectors: [".site-title"] },
  { selectors: [".site-title a"] },
  { selectors: [".site-nav"] },
  { selectors: [".site-nav a"] },
  { selectors: [".site-nav a:hover"] },
  { selectors: [".hero"] },
  { selectors: [".hero h1"] },
  { selectors: [".hero p"] },
  { selectors: [".section"] },
  { selectors: [".section h2"] },
  { selectors: [".section-header"] },
  { selectors: [".section h2", ".section-header h2"] },
  { selectors: [".section-header a"] },
  { selectors: [".grid"] },
  { selectors: [".card"] },
  { selectors: [".card:hover"] },
  { selectors: [".card h3"] },
  { selectors: [".card h3 a"] },
  { selectors: [".card .meta"] },
  { selectors: [".card .excerpt"] },
  { selectors: [".stars"] },
  { selectors: [".stars .star-full"] },
  { selectors: [".stars .star-empty"] },
  { selectors: [".stars .rating-value"] },
  { selectors: [".badge"] },
  { selectors: [".brand-hero"] },
  { selectors: [".brand-hero h1"] },
  { selectors: [".brand-hero .brand-meta"] },
  { selectors: [".brand-hero .brand-meta strong"] },
  { selectors: [".brand-body"] },
  { selectors: [".brand-body .content"] },
  { selectors: [".reviews-section"] },
  { selectors: [".reviews-section h2"] },
  { selectors: [".review-item"] },
  { selectors: [".review-item .review-head"] },
  { selectors: [".review-item h3"] },
  { selectors: [".review-item h3 a"] },
  { selectors: [".review-item .review-byline"] },
  { selectors: [".review-item .review-body"] },
  { selectors: [".review-hero"] },
  { selectors: [".review-hero .brand-link"] },
  { selectors: [".review-hero h1"] },
  { selectors: [".site-footer"] },
  { selectors: [".site-footer a"] },
  { selectors: [".page-body"] },
  { selectors: [".page-body h1"] },
  { selectors: [".pagination"] },
  { selectors: [".pagination .page-numbers"] },
  { selectors: [".pagination .page-numbers", ".pagination .page-numbers.current"] },
];

// The names this tree used before issue #111. None of them may come back.
const REPLACED_CLASSES = [
  "brand-body__content",
  "brand-hero__meta",
  "brand-hero__meta-value",
  "brand-hero__title",
  "card-grid",
  "card__excerpt",
  "card__meta",
  "card__title",
  "card__title-link",
  "hero__lead",
  "hero__title",
  "page-body__title",
  "pagination__item",
  "pagination__item--current",
  "review-hero__brand-link",
  "review-hero__title",
  "review-item__body",
  "review-item__byline",
  "review-item__head",
  "review-item__title",
  "review-item__title-link",
  "reviews-section__title",
  "section__header",
  "section__more",
  "section__title",
  "section__title--flush",
  "site-footer__link",
  "site-header__inner",
  "site-header__title",
  "site-header__title-link",
  "site-nav__link",
  "stars__star--empty",
  "stars__star--full",
  "stars__value",
];

// What the app layer may say about a class of the theme, and why. Everything else it says about one fails
// I31-AC2, I31-AC3, or I31-AC14: the site is served main.css, so main.css must still draw the theme.
// An entry that changes a property the theme sets on that selector would have to say so in its reason.
const ALLOWED_ADDITIONS = [
  { selector: ".card", property: "overflow-wrap", value: "anywhere", reason: "a long word wraps inside its card (issue #106)" },
  { selector: ".review-item", property: "overflow-wrap", value: "anywhere", reason: "a long word wraps inside its review (issue #106)" },
  { selector: ".brand-body", property: "overflow-wrap", value: "anywhere", reason: "a long word wraps in a brand's or a review's own text (issue #106)" },
  { selector: ".brand-hero", property: "overflow-wrap", value: "anywhere", reason: "a long word wraps in a brand's name (issue #106)" },
  { selector: ".review-hero", property: "overflow-wrap", value: "anywhere", reason: "a long word wraps in a review's title (issue #106)" },
];

async function loadPostcss() {
  const mod = await import("postcss");
  return mod.default;
}

function assertDistExists() {
  assert.ok(fs.existsSync(DIST_CSS), `Compiled stylesheet missing at ${DIST_CSS}`);
  assert.ok(fs.existsSync(THEME_CSS), `Compiled theme layer missing at ${THEME_CSS}`);
}

/** Compile files of one SCSS folder with Django's command, and return its result and the CSS of each. */
function compile(entries, sourceDir = SCSS_DIR) {
  const outputDir = fs.mkdtempSync(path.join(os.tmpdir(), "i31-css-"));
  try {
    const res = spawnSync(
      "python",
      [MANAGE_PY, "compile_scss", "--source-dir", sourceDir, "--output-dir", outputDir, ...entries],
      { encoding: "utf8" }
    );
    const css = {};
    for (const entry of entries) {
      const file = path.join(outputDir, entry.replace(/\.scss$/, ".css"));
      if (fs.existsSync(file)) css[entry] = fs.readFileSync(file, "utf8");
    }
    return { status: res.status, stderr: res.stderr, css };
  } finally {
    fs.rmSync(outputDir, { recursive: true, force: true });
  }
}

function assertScssExists() {
  assert.ok(fs.existsSync(SCSS_DIR), `SCSS source directory missing at ${SCSS_DIR}`);
}

function normalizeWhitespace(s) {
  return s.replace(/\s+/g, " ").trim();
}

function normalizeSelector(sel) {
  return normalizeWhitespace(sel);
}

function extractRootVars(root) {
  const vars = {};
  root.walkRules((rule) => {
    const sels = rule.selectors.map(normalizeSelector);
    if (sels.includes(":root")) {
      rule.walkDecls((decl) => {
        if (decl.prop.startsWith("--")) {
          vars[decl.prop] = decl.value.trim();
        }
      });
    }
  });
  return vars;
}

function mediaMatchesWidth(params, width) {
  const clean = normalizeWhitespace(params);
  let m = clean.match(/^\(\s*max-width\s*:\s*(\d+)px\s*\)$/i);
  if (m) return width <= Number(m[1]);
  m = clean.match(/^\(\s*min-width\s*:\s*(\d+)px\s*\)$/i);
  if (m) return width >= Number(m[1]);
  m = clean.match(/^\(\s*width\s*>\s*(\d+)px\s*\)$/i);
  if (m) return width > Number(m[1]);
  m = clean.match(/^\(\s*width\s*>=\s*(\d+)px\s*\)$/i);
  if (m) return width >= Number(m[1]);
  m = clean.match(/^\(\s*width\s*<\s*(\d+)px\s*\)$/i);
  if (m) return width < Number(m[1]);
  m = clean.match(/^\(\s*width\s*<=\s*(\d+)px\s*\)$/i);
  if (m) return width <= Number(m[1]);
  m = clean.match(/^not\s+all\s+and\s+\(\s*max-width\s*:\s*(\d+)px\s*\)$/i);
  if (m) return width > Number(m[1]);
  assert.fail(`Unsupported @media condition for width check: ${clean}`);
}

function resolveValue(raw, rootVars) {
  let val = raw;
  for (let i = 0; i < 5; i += 1) {
    const next = val.replace(/var\(\s*(--[a-z0-9-]+)\s*\)/gi, (_, name) => {
      assert.ok(name in rootVars, `Undefined CSS custom property in var(${name})`);
      return rootVars[name];
    });
    if (next === val) break;
    val = next;
  }
  val = val.trim().toLowerCase().replace(/\s+/g, " ");
  val = val.replace(/\s*,\s*/g, ", ");
  val = val.replace(/\(\s+/g, "(").replace(/\s+\)/g, ")");
  val = val.replace(/#([0-9a-f])([0-9a-f])([0-9a-f])(?![0-9a-f])/gi, "#$1$1$2$2$3$3");
  return val;
}

function collectDecls(root, targetSelectors, width) {
  const rootVars = extractRootVars(root);
  const targets = new Set(targetSelectors.map(normalizeSelector));
  const decls = {};

  function walkNode(node, active) {
    if (!active) return;
    if (node.type === "root") {
      for (const child of node.nodes) walkNode(child, true);
      return;
    }
    if (node.type === "atrule") {
      assert.equal(node.name.toLowerCase(), "media", `Unexpected @${node.name} in a stylesheet`);
      if (mediaMatchesWidth(node.params, width)) {
        for (const child of node.nodes) walkNode(child, true);
      }
      return;
    }
    if (node.type === "rule") {
      const ruleSels = node.selectors.map(normalizeSelector);
      if (ruleSels.some((s) => targets.has(s))) {
        node.walkDecls((decl) => {
          decls[decl.prop.toLowerCase()] = resolveValue(decl.value, rootVars) + (decl.important ? " !important" : "");
        });
      }
    }
  }

  walkNode(root, true);
  return decls;
}

/** Compare every selector of the reference, hover included. `additions` are the declarations allowed on top. */
function compareReferenceAndDistAtWidth(refRoot, distRoot, width, additions = []) {
  for (const bare of BARE_ELEMENT_ROWS) {
    const expected = collectDecls(refRoot, bare.selectors, width);
    const actual = collectDecls(distRoot, bare.selectors, width);
    assert.deepEqual(
      actual,
      expected,
      `${bare.name} mismatch at ${width}px: got ${JSON.stringify(actual)}, expected ${JSON.stringify(expected)}`
    );
  }
  for (const row of CLASS_MAP) {
    const expected = collectDecls(refRoot, row.selectors, width);
    const actual = collectDecls(distRoot, row.selectors, width);
    assert.ok(Object.keys(expected).length > 0, `No reference declarations found for ${row.selectors.join(" + ")}`);
    for (const { selector, property, value } of additions) {
      if (row.selectors.includes(selector)) expected[property] = value;
    }
    assert.deepEqual(
      actual,
      expected,
      `Class Map row (${row.selectors.join(" + ")}) mismatch at ${width}px`
    );
  }
}

function listScssFiles(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      out.push(...listScssFiles(full));
    } else if (entry.isFile() && entry.name.endsWith(".scss")) {
      out.push(full);
    }
  }
  return out.sort();
}

function stripScssComments(src) {
  return src.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/.*$/gm, "$1");
}

function extractClassNamesFromSelector(selector) {
  const matches = selector.match(/\.[a-z0-9_-]+/gi) || [];
  return matches.map((m) => m.slice(1));
}

function copyDirRecursive(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const s = path.join(src, entry.name);
    const d = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDirRecursive(s, d);
    } else if (entry.isFile()) {
      fs.copyFileSync(s, d);
    }
  }
}

function snapshotDir(dir) {
  const snap = {};
  for (const file of listScssFiles(dir)) {
    snap[path.relative(dir, file)] = fs.readFileSync(file, "utf8");
  }
  return snap;
}

test("I31-AC2: the theme layer and the served stylesheet both match the reference at 1280px", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const refRoot = postcss.parse(fs.readFileSync(REF_CSS, "utf8"));
  compareReferenceAndDistAtWidth(refRoot, postcss.parse(fs.readFileSync(THEME_CSS, "utf8")), 1280);
  compareReferenceAndDistAtWidth(refRoot, postcss.parse(fs.readFileSync(DIST_CSS, "utf8")), 1280, ALLOWED_ADDITIONS);
});

test("I31-AC3: the theme layer and the served stylesheet both match the reference at 320px, 640px, and 641px", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const refRoot = postcss.parse(fs.readFileSync(REF_CSS, "utf8"));
  const themeRoot = postcss.parse(fs.readFileSync(THEME_CSS, "utf8"));
  const distRoot = postcss.parse(fs.readFileSync(DIST_CSS, "utf8"));
  for (const width of [320, 640, 641]) {
    compareReferenceAndDistAtWidth(refRoot, themeRoot, width);
    compareReferenceAndDistAtWidth(refRoot, distRoot, width, ALLOWED_ADDITIONS);
  }
});

test("I31-AC4: theme layer uses only (max-width: 640px) and served stylesheet adds only the watermark breakpoint", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const themeRoot = postcss.parse(fs.readFileSync(THEME_CSS, "utf8"));
  const themeQueries = [];
  themeRoot.walkAtRules("media", (atRule) => {
    themeQueries.push(normalizeWhitespace(atRule.params));
  });
  assert.ok(themeQueries.length > 0, "Expected at least one @media query in theme stylesheet");
  for (const q of themeQueries) {
    assert.equal(q, "(max-width: 640px)", `Unexpected @media condition in theme.css: ${q}`);
  }

  const allowedDist = new Set(["(max-width: 640px)", "(max-width: 960px)"]);
  const distRoot = postcss.parse(fs.readFileSync(DIST_CSS, "utf8"));
  const distQueries = [];
  distRoot.walkAtRules("media", (atRule) => {
    distQueries.push(normalizeWhitespace(atRule.params));
  });
  assert.ok(distQueries.length > 0, "Expected at least one @media query in compiled stylesheet");
  for (const q of distQueries) {
    assert.ok(allowedDist.has(q), `Unexpected @media condition in main.css: ${q}`);
  }
});

test("I31-AC5: SCSS partials outside abstracts hold no hex color, CSS color function, or px/rem/em length", () => {
  assertScssExists();
  const files = listScssFiles(SCSS_DIR).filter((file) => {
    const rel = path.relative(SCSS_DIR, file).split(path.sep);
    return rel[0] !== "abstracts";
  });
  assert.ok(files.length > 0, "Expected SCSS files outside abstracts/");

  for (const file of files) {
    const rel = path.relative(FRONTEND_DIR, file);
    const cleaned = stripScssComments(fs.readFileSync(file, "utf8"));
    const hexMatch = cleaned.match(/#[0-9a-f]{3,8}\b/i);
    assert.equal(hexMatch, null, `${rel} holds hard-coded hex color: ${hexMatch?.[0]}`);

    const cssColorFn = cleaned.match(/\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\s*\(/i);
    assert.equal(cssColorFn, null, `${rel} holds CSS color function: ${cssColorFn?.[0]}`);

    const cssColor4 = cleaned.match(/\bcolor\s*\(\s*[a-z0-9_-]+\s+[^)]+\)/i);
    assert.equal(cssColor4, null, `${rel} holds multi-argument CSS color(): ${cssColor4?.[0]}`);

    const lengthMatch = cleaned.match(/(?<![a-z0-9_-])-?(?:\d+\.?\d*|\.\d+)(?:px|rem|em)\b/i);
    assert.equal(lengthMatch, null, `${rel} holds hard-coded length: ${lengthMatch?.[0]}`);
  }
});

test("I31-AC6: custom properties are defined once, used at least once, never undefined, and never --color-accent", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const distRoot = postcss.parse(fs.readFileSync(DIST_CSS, "utf8"));

  const definitions = new Map();
  const usages = new Map();

  distRoot.walkDecls((decl) => {
    if (decl.prop.startsWith("--")) {
      const parentSels = decl.parent?.selectors?.map(normalizeSelector) || [];
      assert.ok(parentSels.includes(":root"), `Custom property ${decl.prop} defined outside :root`);
      definitions.set(decl.prop, (definitions.get(decl.prop) || 0) + 1);
    }
    for (const m of decl.value.matchAll(/var\(\s*(--[a-z0-9-]+)\s*\)/gi)) {
      const name = m[1];
      usages.set(name, (usages.get(name) || 0) + 1);
    }
  });

  assert.ok(definitions.size > 0, "Expected custom properties in :root");
  assert.ok(!definitions.has("--color-accent"), "Disallowed custom property --color-accent is present");
  for (const [name, count] of definitions.entries()) {
    assert.equal(count, 1, `Custom property ${name} defined ${count} times, expected 1`);
    assert.ok((usages.get(name) || 0) >= 1, `Custom property ${name} is never used`);
  }
  for (const name of usages.keys()) {
    assert.ok(definitions.has(name), `Custom property ${name} is used via var() but not defined`);
  }
});

test("I31-AC7: the theme layer holds the reference's selectors and no others; every app selector is a single BEM class with at most one state", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const selectorsOf = (root) => {
    const found = new Set();
    root.walkRules((rule) => {
      const media = rule.parent?.type === "atrule" ? `@media ${normalizeWhitespace(rule.parent.params)} ` : "";
      for (const sel of rule.selectors) found.add(media + normalizeSelector(sel));
    });
    return found;
  };
  const theme = selectorsOf(postcss.parse(fs.readFileSync(THEME_CSS, "utf8")));
  const reference = selectorsOf(postcss.parse(fs.readFileSync(REF_CSS, "utf8")));
  assert.deepEqual([...theme].sort(), [...reference].sort(), "The theme layer's selectors are not the reference's");

  const distRoot = postcss.parse(fs.readFileSync(DIST_CSS, "utf8"));
  const bareAllowed = new Set([":root", ":focus-visible"]);
  const bemRe = /^\.[a-z][a-z0-9-]*(?:__[a-z][a-z0-9-]*)?(?:--[a-z][a-z0-9-]*)?(?::[a-z-]+)?$/;
  let appCount = 0;
  for (const withMedia of selectorsOf(distRoot)) {
    if (theme.has(withMedia)) continue;
    const sel = withMedia.replace(/^@media \([^)]*\) /, "");
    if (bareAllowed.has(sel)) continue;
    appCount += 1;
    assert.match(sel, bemRe, `Selector does not match single BEM class with optional state: '${sel}'`);
  }
  assert.ok(appCount > 0, "Expected class selectors of the app layer in compiled CSS");
});

test("I31-AC8: every class of the Class Map is present and no replaced class appears", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const distRoot = postcss.parse(fs.readFileSync(DIST_CSS, "utf8"));
  const presentClasses = new Set();

  distRoot.walkRules((rule) => {
    for (const rawSel of rule.selectors) {
      for (const cls of extractClassNamesFromSelector(rawSel)) {
        presentClasses.add(cls);
      }
    }
  });

  const requiredClasses = new Set();
  for (const row of CLASS_MAP) {
    for (const sel of row.selectors) {
      for (const cls of extractClassNamesFromSelector(sel)) {
        requiredClasses.add(cls);
      }
    }
  }

  for (const cls of requiredClasses) {
    assert.ok(presentClasses.has(cls), `Mapped class .${cls} is missing from compiled stylesheet`);
  }
  for (const cls of REPLACED_CLASSES) {
    assert.ok(!presentClasses.has(cls), `Replaced class .${cls} appears in compiled stylesheet`);
  }
});

// The blocks each theme partial owns: the first class of every selector it emits is one of them.
const THEME_BLOCKS = {
  "layout/_container.scss": ["container"],
  "layout/_footer.scss": ["site-footer"],
  "layout/_grid.scss": ["grid"],
  "layout/_header.scss": ["site-header", "site-title", "site-nav"],
  "layout/_section.scss": ["section", "section-header"],
  "components/_badge.scss": ["badge"],
  "components/_card.scss": ["card"],
  "components/_hero.scss": ["hero"],
  "components/_pagination.scss": ["pagination"],
  "components/_review-item.scss": ["review-item"],
  "components/_stars.scss": ["stars"],
  "pages/_brand.scss": ["brand-hero", "brand-body", "reviews-section"],
  "pages/_page.scss": ["page-body"],
  "pages/_review.scss": ["review-hero"],
};
// The two app partials that hold no block: the app layer's own tokens, and the focus outline.
const APP_BARE = { "app/_root.scss": ":root", "app/_focus.scss": ":focus-visible" };

test("I31-AC9: each partial in layout, components, pages, and app emits only classes for its blocks", async () => {
  assertScssExists();
  const partials = [];
  for (const folder of ["layout", "components", "pages", "app"]) {
    const dir = path.join(SCSS_DIR, folder);
    assert.ok(fs.existsSync(dir), `Expected directory ${dir}`);
    for (const entry of fs.readdirSync(dir)) {
      if (entry.endsWith(".scss") && entry.startsWith("_") && entry !== "_index.scss") partials.push(`${folder}/${entry}`);
    }
  }
  const themePartials = partials.filter((partial) => !partial.startsWith("app/"));
  assert.deepEqual(themePartials.sort(), Object.keys(THEME_BLOCKS).sort(), "The theme layer's partials are not the listed ones");
  assert.ok(partials.length > themePartials.length, "Expected partials in app/");

  const postcss = await loadPostcss();
  const res = compile(partials);
  assert.equal(res.status, 0, `Compiling the partials alone failed: ${res.stderr}`);
  for (const partial of partials) {
    const block = path.basename(partial, ".scss").replace(/^_/, "");
    const parsed = postcss.parse(res.css[partial]);
    let ruleCount = 0;
    parsed.walkRules((rule) => {
      ruleCount += 1;
      for (const sel of rule.selectors) {
        if (partial in APP_BARE) {
          assert.equal(normalizeSelector(sel), APP_BARE[partial], `${partial} emitted '${sel}'`);
          continue;
        }
        const classes = extractClassNamesFromSelector(sel);
        assert.ok(classes.length > 0, `${partial} emitted non-class selector '${sel}'`);
        if (partial in THEME_BLOCKS) {
          assert.ok(sel.startsWith("."), `${partial} emitted '${sel}', which does not open with its block`);
          assert.ok(THEME_BLOCKS[partial].includes(classes[0]), `${partial} emitted foreign block '.${classes[0]}'`);
          continue;
        }
        for (const cls of classes) {
          const valid = cls === block || cls.startsWith(`${block}__`) || cls.startsWith(`${block}--`);
          assert.ok(valid, `${partial} emitted foreign class '.${cls}' (expected block '${block}')`);
        }
      }
    });
    assert.ok(ruleCount > 0, `${partial} emitted zero CSS rules`);
  }
});

test("I31-AC10: abstracts/_index.scss compiles to no CSS rules", async () => {
  const indexFile = path.join(SCSS_DIR, "abstracts", "_index.scss");
  assert.ok(fs.existsSync(indexFile), `Missing ${indexFile}`);
  const res = compile(["abstracts/_index.scss"]);
  assert.equal(res.status, 0, `Compiling abstracts/_index.scss failed: ${res.stderr}`);
  const postcss = await loadPostcss();
  const parsed = postcss.parse(res.css["abstracts/_index.scss"]);
  const nonCommentNodes = parsed.nodes.filter((n) => n.type !== "comment");
  assert.equal(
    nonCommentNodes.length,
    0,
    `abstracts/_index.scss emitted CSS output: ${res.css["abstracts/_index.scss"].trim()}`
  );
});

test("I31-AC11: adding one partial and one @use line compiles cleanly on a temporary copy", async () => {
  assertScssExists();
  const beforeSnap = snapshotDir(SCSS_DIR);
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "i31-ac11-"));

  try {
    copyDirRecursive(SCSS_DIR, tmpDir);
    fs.writeFileSync(
      path.join(tmpDir, "components", "_example.scss"),
      '@use "../abstracts" as *;\n.example {\n  color: color(primary);\n  @include respond-below(narrow) {\n    padding: space(22);\n  }\n}\n',
      "utf8"
    );
    const mainPath = path.join(tmpDir, "main.scss");
    fs.appendFileSync(mainPath, '\n@use "components/example";\n', "utf8");

    const res = compile(["main.scss"], tmpDir);
    assert.equal(res.status, 0, `Temp copy compile failed: ${res.stderr}`);

    const postcss = await loadPostcss();
    const parsed = postcss.parse(res.css["main.scss"]);
    let hasBaseColor = false;
    let hasNarrowPadding = false;
    parsed.walkRules((rule) => {
      if (!rule.selectors.map(normalizeSelector).includes(".example")) return;
      const inNarrow =
        rule.parent?.type === "atrule" &&
        rule.parent.name.toLowerCase() === "media" &&
        normalizeWhitespace(rule.parent.params) === "(max-width: 640px)";
      rule.walkDecls((decl) => {
        if (!inNarrow && decl.prop === "color" && decl.value.trim() === "var(--color-primary)") {
          hasBaseColor = true;
        }
        if (inNarrow && decl.prop === "padding" && decl.value.trim() === "22px") {
          hasNarrowPadding = true;
        }
      });
    });

    assert.ok(hasBaseColor, "Expected .example { color: var(--color-primary) } in compiled output");
    assert.ok(hasNarrowPadding, "Expected .example { padding: 22px } inside @media (max-width: 640px)");
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
    const afterSnap = snapshotDir(SCSS_DIR);
    assert.deepEqual(afterSnap, beforeSnap, "Temporary copy compile modified source tree");
  }
});

test("I31-AC12: no SCSS file uses @import and compile writes nothing to stderr", () => {
  assertScssExists();
  const files = listScssFiles(SCSS_DIR);
  assert.ok(files.length > 0, "Expected SCSS files under frontend/scss/");

  for (const file of files) {
    const rel = path.relative(FRONTEND_DIR, file);
    const text = fs.readFileSync(file, "utf8");
    assert.ok(!/@import\b/i.test(text), `${rel} uses forbidden @import`);
  }

  const res = compile(["theme.scss", "main.scss"]);
  assert.equal(res.status, 0, `compile_scss exited ${res.status}: ${res.stderr}`);
  assert.equal(res.stderr.trim(), "", `Expected empty stderr from compile, got: ${res.stderr}`);

  // The Python package keeps a successful compile's warnings to itself, so its Dart Sass is asked directly.
  const found = spawnSync(
    "python",
    ["-c", "from sass_embedded.dart_sass import Release; e = Release.init().get_executable(); print(e.dart_vm_path); print(e.sass_snapshot_path)"],
    { encoding: "utf8" }
  );
  assert.equal(found.status, 0, found.stderr);
  const [vm, snapshot] = found.stdout.trim().split("\n");
  const direct = spawnSync(vm, [snapshot, "--no-source-map", path.join(SCSS_DIR, "main.scss")], { encoding: "utf8" });
  assert.equal(direct.status, 0, direct.stderr);
  assert.equal(direct.stderr.trim(), "", `Expected no warning from Sass, got: ${direct.stderr}`);
});

test("I31-AC14: the app layer says nothing about a class of the theme beyond the listed additions", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const themeClasses = new Set();
  postcss.parse(fs.readFileSync(REF_CSS, "utf8")).walkRules((rule) => {
    for (const cls of extractClassNamesFromSelector(rule.selector)) themeClasses.add(cls);
  });

  const { status, stderr, css } = compile(["app/_index.scss"]);
  assert.equal(status, 0, `Compiling the app layer alone failed: ${stderr}`);
  const said = [];
  postcss.parse(css["app/_index.scss"]).walkRules((rule) => {
    const media = rule.parent?.type === "atrule" ? `@${rule.parent.name} ${normalizeWhitespace(rule.parent.params)} ` : "";
    for (const rawSel of rule.selectors) {
      if (!extractClassNamesFromSelector(rawSel).some((cls) => themeClasses.has(cls))) continue;
      rule.walkDecls((decl) => {
        said.push(`${media}${normalizeSelector(rawSel)} { ${decl.prop}: ${decl.value}${decl.important ? " !important" : ""} }`);
      });
    }
  });
  const allowed = ALLOWED_ADDITIONS.map((one) => `${one.selector} { ${one.property}: ${one.value} }`);
  assert.deepEqual(said.sort(), allowed.sort(), "What the app layer says about the theme's classes is not the written list");
});
