// The SCSS guard (issue #185, criteria I185-AC1 and I185-AC2): what I31-AC5 and Sass itself let through.
//
// I31-AC5 refuses hex colors, color functions, and px, rem, and em. This file refuses a raw length in any other unit, a
// percentage that is a measure, and a color written by its name. And Sass prints a function it does not know as plain
// CSS, so a misspelled token function compiles: this file reads the compiled stylesheets for names that are not CSS's.
//
// It runs with the stylesheet's other tests, in the same build stage:
//   FRONTEND_TARGET=test docker compose --profile frontend run --rm --build frontend
//
// See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#acceptance-criteria
import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import postcss from "postcss";

const REPO_ROOT = path.resolve(import.meta.dirname, "../../..");
const SCSS_DIR = path.join(REPO_ROOT, "frontend", "scss");
const MANAGE_PY = process.env.MANAGE_PY || path.join(REPO_ROOT, "backend", "manage.py");

const words = (text) => new Set(text.trim().split(/\s+/));

// Units that measure no length. Every other unit is one, so a unit CSS gains later is refused too.
const OTHER_UNITS = words("fr deg grad rad turn s ms hz khz dpi dpcm dppx x");
// None, half, and all of the box: positions, not measures somebody chose.
const PLAIN_PERCENTAGES = words("0% 50% 100%");
// CSS Color 4, section 6.1. `transparent` and `currentcolor` name no color of their own and are allowed.
const NAMED_COLORS = words(`
  aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood
  cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray
  darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen
  darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue
  firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew
  hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan
  lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray
  lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue
  mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred
  midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid
  palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple
  rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue
  slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow
  yellowgreen
`);
// CSS's own functions. `color` is left out on purpose: here it is the token function, so in the compiled stylesheet
// it can only be one that Sass did not find.
const CSS_FUNCTIONS = words(`
  var env attr url image-set cross-fade element
  calc min max clamp round mod rem abs sign sin cos tan asin acos atan atan2 pow sqrt hypot log exp
  rgb rgba hsl hsla hwb lab lch oklab oklch color-mix light-dark
  linear-gradient radial-gradient conic-gradient
  repeating-linear-gradient repeating-radial-gradient repeating-conic-gradient
  minmax repeat fit-content counter counters
  matrix matrix3d perspective rotate rotate3d rotatex rotatey rotatez scale scale3d scalex scaley scalez
  skew skewx skewy translate translate3d translatex translatey translatez
  blur brightness contrast drop-shadow grayscale hue-rotate invert opacity saturate sepia
  inset circle ellipse polygon path rect xywh shape ray
  cubic-bezier steps linear
`);

/** List the SCSS files under `dir`. */
const scssFiles = (dir) =>
  fs
    .readdirSync(dir, { recursive: true })
    .filter((name) => name.endsWith(".scss"))
    .sort();

/** Every value written in a parsed sheet: each declaration's, and each at-rule's words. */
function valuesOf(root) {
  const found = [];
  const add = (node, text) => found.push({ line: node.source.start.line, text: text.replace(/"[^"]*"|'[^']*'/g, '""') });
  root.walkDecls((decl) => add(decl, decl.value));
  root.walkAtRules((rule) => add(rule, rule.params));
  return found;
}

/** Find the raw lengths and the named colors of one partial, as "line: what". */
function rawValues(scss) {
  // postcss reads CSS, which has no `//` comment and no `#{...}` around a name. Comments are blanked, braces of an
  // interpolation become parentheses, and every line stays where it was.
  const css = scss.replace(/(^|[^:])\/\/.*$/gm, "$1").replace(/#\{([^{}]*)\}/g, "($1)");
  const root = postcss.parse(css);
  const raw = [];
  for (const { line, text } of valuesOf(root)) {
    // A name handed to a token function is a token's, not a color: color(text).
    const own = text.replace(/\b(?:color|shadow|radius|size|font-family)\([a-z0-9-]*\)/gi, "");
    for (const [number, unit] of own.matchAll(/(?<![\w#$.-])[-+]?(?:\d+\.?\d*|\.\d+)(%|[a-z]+)/gi)) {
      const plain = unit === "%" ? PLAIN_PERCENTAGES.has(number) : OTHER_UNITS.has(unit.toLowerCase());
      if (!plain) raw.push(`${line}: ${number}`);
    }
    for (const [word] of own.matchAll(/(?<![\w$.#-])[a-z]+(?![\w(-])/gi)) {
      if (NAMED_COLORS.has(word.toLowerCase())) raw.push(`${line}: ${word}`);
    }
  }
  return raw;
}

/** Find the functions of a compiled stylesheet that are not CSS's own, as "name()". */
function unknownFunctions(css) {
  const names = valuesOf(postcss.parse(css)).flatMap(({ text }) => [...text.matchAll(/([a-z_-][\w-]*)\(/gi)]);
  return [...new Set(names.map(([, name]) => name.toLowerCase()).filter((name) => !CSS_FUNCTIONS.has(name)))]
    .map((name) => `${name}()`)
    .sort();
}

/** Compile both stylesheets of one source folder with Django's command. */
function compile(sourceDir) {
  const outputDir = fs.mkdtempSync(path.join(os.tmpdir(), "i185-css-"));
  try {
    const done = spawnSync("python", [MANAGE_PY, "compile_scss", "--source-dir", sourceDir, "--output-dir", outputDir], {
      encoding: "utf8",
    });
    assert.equal(done.status, 0, done.stderr);
    return ["theme.css", "main.css"].map((name) => fs.readFileSync(path.join(outputDir, name), "utf8")).join("\n");
  } finally {
    fs.rmSync(outputDir, { recursive: true, force: true });
  }
}

/** Compile a copy of the tree with one more app partial, added the way the tree's README says. */
function compileWith(partial) {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), "i185-scss-"));
  try {
    fs.cpSync(SCSS_DIR, folder, { recursive: true });
    fs.writeFileSync(path.join(folder, "app", "_planted.scss"), partial);
    fs.appendFileSync(path.join(folder, "app", "_index.scss"), '\n@forward "planted";\n');
    return compile(folder);
  } finally {
    fs.rmSync(folder, { recursive: true, force: true });
  }
}

test("I185-AC1: no partial outside abstracts holds a raw length or a color by its name", () => {
  const partials = scssFiles(SCSS_DIR).filter((name) => !name.startsWith(`abstracts${path.sep}`));
  assert.ok(partials.length > 0, "Expected SCSS files outside abstracts/");
  const raw = partials.flatMap((name) =>
    rawValues(fs.readFileSync(path.join(SCSS_DIR, name), "utf8")).map((found) => `${name}:${found}`),
  );
  assert.deepEqual(raw, [], "Each one belongs in abstracts/_tokens.scss, under a name");
});

test("I185-AC1: the guard finds each kind of raw value, and leaves the tokens and plain CSS alone", () => {
  const refused = {
    "width: 37vw": "37vw",
    "margin-left: 12%": "12%",
    "color: red": "red",
    "max-width: 60ch": "60ch",
    "height: calc(100dvh - space(16))": "100dvh",
    "margin: -2.5vmin auto": "-2.5vmin",
    "width: min(.5in, 100%)": ".5in",
    "border: border-width(thin) solid Tomato": "Tomato",
    "background: linear-gradient(white, color(card))": "white",
    "$gap: 3pt": "3pt",
    "@include full-row-below(40cqw)": "40cqw",
  };
  for (const [line, found] of Object.entries(refused)) {
    assert.deepEqual(rawValues(`// a comment\n.planted {\n  ${line};\n}\n`), [`3: ${found}`], line);
  }
  for (const line of [
    "color: color(text) // red, 12vw",
    "font-size: min(size(watermark-fluid), size(watermark-max))",
    "background: linear-gradient(135deg, color(primary) 0%, transparent 50%, currentColor 100%)",
    "grid-template-columns: repeat(auto-fill, minmax(0, 1fr))",
    "opacity: 0.45",
    "white-space: nowrap",
    'content: "red 12vw"',
    "transition: opacity 200ms ease",
  ]) {
    assert.deepEqual(rawValues(`.planted {\n  ${line.replace(/( \/\/.*)?$/, ";$1")}\n}\n`), [], line);
  }
});

test("I185-AC2: the compiled stylesheets call no function that CSS does not have", () => {
  assert.deepEqual(unknownFunctions(compile(SCSS_DIR)), [], "Sass did not find these and printed them as they were");
});

test("I185-AC2: a misspelled token function and a forgotten @use line compile, and are found", () => {
  const use = '@use "../abstracts" as *;\n';
  const found = (partial) => unknownFunctions(compileWith(partial));
  assert.deepEqual(found(`${use}.planted {\n  padding: space(16);\n  width: clamp(0px, 50%, size(card-min));\n}\n`), []);
  assert.deepEqual(found(`${use}.planted {\n  padding: spaces(16);\n  gap: font-sizes(16);\n}\n`), ["font-sizes()", "spaces()"]);
  assert.deepEqual(found(".planted {\n  padding: space(16);\n  margin: radius(sm);\n}\n"), ["radius()", "space()"]);
});
