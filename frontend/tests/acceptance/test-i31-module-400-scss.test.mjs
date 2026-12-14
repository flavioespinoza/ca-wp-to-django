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
const REF_CSS = path.join(REPO_ROOT, "reference", "theme.css");
const SASS_BIN = path.join(FRONTEND_DIR, "node_modules", ".bin", "sass");

const BARE_ELEMENT_ROWS = [
  { name: "bare *", selectors: ["*"] },
  { name: "bare html", selectors: ["html"] },
  { name: "bare body", selectors: ["body"] },
  { name: "bare a", selectors: ["a"] },
  { name: "bare a:hover", selectors: ["a:hover"] },
  { name: "bare img", selectors: ["img"] },
];

const CLASS_MAP = [
  { oldSelectors: [".container"], newSelectors: [".container"] },
  { oldSelectors: [".site-header"], newSelectors: [".site-header"] },
  { oldSelectors: [".container", ".site-header .container"], newSelectors: [".container", ".site-header__inner"] },
  { oldSelectors: [".site-title"], newSelectors: [".site-header__title"] },
  { oldSelectors: [".site-title a"], newSelectors: [".site-header__title-link"] },
  { oldSelectors: [".site-nav"], newSelectors: [".site-nav"] },
  { oldSelectors: [".site-nav a"], newSelectors: [".site-nav__link"] },
  { oldSelectors: [".site-nav a:hover"], newSelectors: [".site-nav__link:hover"] },
  { oldSelectors: [".hero"], newSelectors: [".hero"] },
  { oldSelectors: [".hero h1"], newSelectors: [".hero__title"] },
  { oldSelectors: [".hero p"], newSelectors: [".hero__lead"] },
  { oldSelectors: [".section"], newSelectors: [".section"] },
  { oldSelectors: [".section h2"], newSelectors: [".section__title"] },
  { oldSelectors: [".section-header"], newSelectors: [".section__header"] },
  { oldSelectors: [".section h2", ".section-header h2"], newSelectors: [".section__title", ".section__title--flush"] },
  { oldSelectors: [".section-header a"], newSelectors: [".section__more"] },
  { oldSelectors: [".grid"], newSelectors: [".card-grid"] },
  { oldSelectors: [".card"], newSelectors: [".card"] },
  { oldSelectors: [".card:hover"], newSelectors: [".card:hover"] },
  { oldSelectors: [".card h3"], newSelectors: [".card__title"] },
  { oldSelectors: [".card h3 a"], newSelectors: [".card__title-link"] },
  { oldSelectors: [".card .meta"], newSelectors: [".card__meta"] },
  { oldSelectors: [".card .excerpt"], newSelectors: [".card__excerpt"] },
  { oldSelectors: [".stars"], newSelectors: [".stars"] },
  { oldSelectors: [".stars .star-full"], newSelectors: [".stars__star--full"] },
  { oldSelectors: [".stars .star-empty"], newSelectors: [".stars__star--empty"] },
  { oldSelectors: [".stars .rating-value"], newSelectors: [".stars__value"] },
  { oldSelectors: [".badge"], newSelectors: [".badge"] },
  { oldSelectors: [".brand-hero"], newSelectors: [".brand-hero"] },
  { oldSelectors: [".brand-hero h1"], newSelectors: [".brand-hero__title"] },
  { oldSelectors: [".brand-hero .brand-meta"], newSelectors: [".brand-hero__meta"] },
  { oldSelectors: [".brand-hero .brand-meta strong"], newSelectors: [".brand-hero__meta-value"] },
  { oldSelectors: [".brand-body"], newSelectors: [".brand-body"] },
  { oldSelectors: [".brand-body .content"], newSelectors: [".brand-body__content"] },
  { oldSelectors: [".reviews-section"], newSelectors: [".reviews-section"] },
  { oldSelectors: [".reviews-section h2"], newSelectors: [".reviews-section__title"] },
  { oldSelectors: [".review-item"], newSelectors: [".review-item"] },
  { oldSelectors: [".review-item .review-head"], newSelectors: [".review-item__head"] },
  { oldSelectors: [".review-item h3"], newSelectors: [".review-item__title"] },
  { oldSelectors: [".review-item h3 a"], newSelectors: [".review-item__title-link"] },
  { oldSelectors: [".review-item .review-byline"], newSelectors: [".review-item__byline"] },
  { oldSelectors: [".review-item .review-body"], newSelectors: [".review-item__body"] },
  { oldSelectors: [".review-hero"], newSelectors: [".review-hero"] },
  { oldSelectors: [".review-hero .brand-link"], newSelectors: [".review-hero__brand-link"] },
  { oldSelectors: [".review-hero h1"], newSelectors: [".review-hero__title"] },
  { oldSelectors: [".site-footer"], newSelectors: [".site-footer"] },
  { oldSelectors: [".site-footer a"], newSelectors: [".site-footer__link"] },
  { oldSelectors: [".page-body"], newSelectors: [".page-body"] },
  { oldSelectors: [".page-body h1"], newSelectors: [".page-body__title"] },
  { oldSelectors: [".pagination"], newSelectors: [".pagination"] },
  { oldSelectors: [".pagination .page-numbers"], newSelectors: [".pagination__item"] },
  { oldSelectors: [".pagination .page-numbers", ".pagination .page-numbers.current"], newSelectors: [".pagination__item", ".pagination__item--current"] },
];

const REPLACED_OLD_CLASSES = [
  "site-title",
  "section-header",
  "grid",
  "meta",
  "excerpt",
  "star-full",
  "star-empty",
  "rating-value",
  "brand-meta",
  "content",
  "review-head",
  "review-byline",
  "review-body",
  "brand-link",
  "page-numbers",
  "current",
];

async function loadPostcss() {
  const mod = await import("postcss");
  return mod.default;
}

function assertDistExists() {
  assert.ok(fs.existsSync(DIST_CSS), `Compiled stylesheet missing at ${DIST_CSS}`);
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
      if (node.name.toLowerCase() === "media") {
        if (mediaMatchesWidth(node.params, width)) {
          for (const child of node.nodes) walkNode(child, true);
        }
      }
      return;
    }
    if (node.type === "rule") {
      const ruleSels = node.selectors.map(normalizeSelector);
      if (ruleSels.some((s) => targets.has(s))) {
        node.walkDecls((decl) => {
          decls[decl.prop.toLowerCase()] = resolveValue(decl.value, rootVars);
        });
      }
    }
  }

  walkNode(root, true);
  if (decls["flex-direction"] === "row") {
    delete decls["flex-direction"];
  }
  return decls;
}

function compareReferenceAndDistAtWidth(refRoot, distRoot, width) {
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
    const expected = collectDecls(refRoot, row.oldSelectors, width);
    const actual = collectDecls(distRoot, row.newSelectors, width);
    assert.ok(Object.keys(expected).length > 0, `No reference declarations found for ${row.oldSelectors.join(" + ")}`);
    assert.deepEqual(
      actual,
      expected,
      `Class Map row (${row.oldSelectors.join(" + ")} -> ${row.newSelectors.join(" + ")}) mismatch at ${width}px`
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

test("I31-AC2: compiled stylesheet matches reference declarations at 1280px", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const refRoot = postcss.parse(fs.readFileSync(REF_CSS, "utf8"));
  const distRoot = postcss.parse(fs.readFileSync(DIST_CSS, "utf8"));
  compareReferenceAndDistAtWidth(refRoot, distRoot, 1280);
});

test("I31-AC3: compiled stylesheet matches reference declarations at 320px, 640px, and 641px", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const refRoot = postcss.parse(fs.readFileSync(REF_CSS, "utf8"));
  const distRoot = postcss.parse(fs.readFileSync(DIST_CSS, "utf8"));
  for (const width of [320, 640, 641]) {
    compareReferenceAndDistAtWidth(refRoot, distRoot, width);
  }
});

test("I31-AC4: compiled stylesheet uses only (width > 640px) media queries", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const distRoot = postcss.parse(fs.readFileSync(DIST_CSS, "utf8"));
  const queries = [];
  distRoot.walkAtRules("media", (atRule) => {
    queries.push(normalizeWhitespace(atRule.params));
  });
  assert.ok(queries.length > 0, "Expected at least one @media query in compiled stylesheet");
  for (const q of queries) {
    assert.equal(q, "(width > 640px)", `Unexpected @media condition: ${q}`);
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

test("I31-AC7: every non-bare selector is a single BEM class with at most one state", async () => {
  assertDistExists();
  const postcss = await loadPostcss();
  const distRoot = postcss.parse(fs.readFileSync(DIST_CSS, "utf8"));
  const bareAllowed = new Set([":root", "*", "html", "body", "a", "a:hover", "img"]);
  const bemRe = /^\.[a-z][a-z0-9-]*(?:__[a-z][a-z0-9-]*)?(?:--[a-z][a-z0-9-]*)?(?::[a-z-]+)?$/;

  let nonBareCount = 0;
  distRoot.walkRules((rule) => {
    for (const rawSel of rule.selectors) {
      const sel = normalizeSelector(rawSel);
      if (bareAllowed.has(sel)) continue;
      nonBareCount += 1;
      assert.match(sel, bemRe, `Selector does not match single BEM class with optional state: '${sel}'`);
    }
  });
  assert.ok(nonBareCount > 0, "Expected non-bare class selectors in compiled CSS");
});

test("I31-AC8: every mapped new class is present and no replaced old class appears", async () => {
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

  const requiredNewClasses = new Set();
  for (const row of CLASS_MAP) {
    for (const sel of row.newSelectors) {
      for (const cls of extractClassNamesFromSelector(sel)) {
        requiredNewClasses.add(cls);
      }
    }
  }

  for (const cls of requiredNewClasses) {
    assert.ok(presentClasses.has(cls), `Mapped class .${cls} is missing from compiled stylesheet`);
  }
  for (const oldCls of REPLACED_OLD_CLASSES) {
    assert.ok(!presentClasses.has(oldCls), `Replaced old class .${oldCls} appears in compiled stylesheet`);
  }
});

test("I31-AC9: each partial in layout, components, and pages emits only classes for its block", async () => {
  assertScssExists();
  const folders = ["layout", "components", "pages"];
  const partials = [];
  for (const folder of folders) {
    const dir = path.join(SCSS_DIR, folder);
    assert.ok(fs.existsSync(dir), `Expected directory ${dir}`);
    for (const entry of fs.readdirSync(dir)) {
      if (entry.endsWith(".scss") && entry.startsWith("_")) {
        partials.push(path.join(dir, entry));
      }
    }
  }
  assert.ok(partials.length > 0, "Expected partials in layout/, components/, and pages/");

  const postcss = await loadPostcss();
  for (const partial of partials) {
    const block = path.basename(partial, ".scss").replace(/^_/, "");
    const res = spawnSync(SASS_BIN, ["--no-source-map", partial], { encoding: "utf8" });
    assert.equal(res.status, 0, `Compiling ${partial} failed: ${res.stderr}`);
    const parsed = postcss.parse(res.stdout);
    let ruleCount = 0;
    parsed.walkRules((rule) => {
      ruleCount += 1;
      for (const sel of rule.selectors) {
        const classes = extractClassNamesFromSelector(sel);
        assert.ok(classes.length > 0, `${partial} emitted non-class selector '${sel}'`);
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
  const res = spawnSync(SASS_BIN, ["--no-source-map", indexFile], { encoding: "utf8" });
  assert.equal(res.status, 0, `Compiling abstracts/_index.scss failed: ${res.stderr}`);
  const postcss = await loadPostcss();
  const parsed = postcss.parse(res.stdout);
  const nonCommentNodes = parsed.nodes.filter((n) => n.type !== "comment");
  assert.equal(
    nonCommentNodes.length,
    0,
    `abstracts/_index.scss emitted CSS output: ${res.stdout.trim()}`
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
      '@use "../abstracts" as *;\n.example {\n  color: color(primary);\n  @include from(wide) {\n    padding: space(22);\n  }\n}\n',
      "utf8"
    );
    const mainPath = path.join(tmpDir, "main.scss");
    fs.appendFileSync(mainPath, '\n@use "components/example";\n', "utf8");

    const res = spawnSync(SASS_BIN, ["--no-source-map", mainPath], { encoding: "utf8" });
    assert.equal(res.status, 0, `Temp copy compile failed: ${res.stderr}`);

    const postcss = await loadPostcss();
    const parsed = postcss.parse(res.stdout);
    let hasBaseColor = false;
    let hasWidePadding = false;
    parsed.walkRules((rule) => {
      if (!rule.selectors.map(normalizeSelector).includes(".example")) return;
      const inWide =
        rule.parent?.type === "atrule" &&
        rule.parent.name.toLowerCase() === "media" &&
        normalizeWhitespace(rule.parent.params) === "(width > 640px)";
      rule.walkDecls((decl) => {
        if (!inWide && decl.prop === "color" && decl.value.trim() === "var(--color-primary)") {
          hasBaseColor = true;
        }
        if (inWide && decl.prop === "padding" && decl.value.trim() === "22px") {
          hasWidePadding = true;
        }
      });
    });

    assert.ok(hasBaseColor, "Expected .example { color: var(--color-primary) } in compiled output");
    assert.ok(hasWidePadding, "Expected .example { padding: 22px } inside @media (width > 640px)");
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

  const res = spawnSync("npm", ["run", "--silent", "build:css"], {
    cwd: FRONTEND_DIR,
    encoding: "utf8",
    env: { ...process.env, npm_config_update_notifier: "false" },
  });
  assert.equal(res.status, 0, `npm run build:css exited ${res.status}: ${res.stderr}`);
  assert.equal(res.stderr.trim(), "", `Expected empty stderr from compile, got: ${res.stderr}`);
});
