// Django compiles the stylesheet (issue #111, item M): the README's command, a planted fault, and the image build.
// Runs on the host and calls only Docker.
// See: https://github.com/flavioespinoza/ca-wp-to-django/issues/111
import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const REPO_ROOT = path.resolve(import.meta.dirname, "../../..");
const FRONTEND_DIR = path.join(REPO_ROOT, "frontend");
const SCSS_DIR = path.join(FRONTEND_DIR, "scss");
const DIST_DIR = path.join(FRONTEND_DIR, "dist");
const FAULT = "\n.card {\n  color: $no-such-variable;\n}\n";

function run(command, args, options = {}) {
  const done = spawnSync(command, args, { cwd: REPO_ROOT, encoding: "utf8", timeout: 600_000, ...options });
  return { status: done.status, output: `${done.stdout}${done.stderr}` };
}

function inTemporaryFolder(body) {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), "i111-"));
  try {
    return body(folder);
  } finally {
    fs.rmSync(folder, { recursive: true, force: true });
  }
}

function compileCommand() {
  const readme = fs.readFileSync(path.join(REPO_ROOT, "README.md"), "utf8");
  const section = readme.split(/^## Compile The SCSS$/m)[1]?.split(/^## /m)[0];
  assert.ok(section, "README.md has no section Compile The SCSS");
  const block = section.match(/```bash\n([\s\S]*?)```/);
  assert.ok(block, "The section Compile The SCSS has no bash block");
  return block[1].trim();
}

test("I111-AC4: the README's command is Django's, and writes the theme layer and the whole stylesheet", () => {
  const command = compileCommand();
  assert.match(command, /python manage\.py compile_scss/);
  assert.doesNotMatch(command, /\b(?:npm|npx|node)\b/);
  for (const name of ["theme.css", "main.css"]) fs.rmSync(path.join(DIST_DIR, name), { force: true });
  const done = run("sh", ["-c", command]);
  assert.equal(done.status, 0, done.output);
  const theme = fs.readFileSync(path.join(DIST_DIR, "theme.css"), "utf8");
  const main = fs.readFileSync(path.join(DIST_DIR, "main.css"), "utf8");
  assert.match(theme, /\.section-header/);
  assert.doesNotMatch(theme, /\.filter-group/, "The theme layer holds a rule of the app layer");
  assert.ok(main.includes(theme.trim()), "main.css does not open with the theme layer, unchanged");
  assert.match(main, /\.filter-group/);
});

/** Run the README's compile with a planted source folder, and return the two files as they stand afterwards. */
function failedCompile(folder) {
  const done = run("docker", [
    "compose", "--profile", "frontend", "run", "--rm", "-T", "--build", "-v", `${folder}:/frontend/scss:ro`,
    "frontend", "python", "manage.py", "compile_scss",
  ]);
  const files = Object.fromEntries(
    ["theme.css", "main.css"].map((name) => [name, fs.readFileSync(path.join(DIST_DIR, name), "utf8")]),
  );
  return { done, files };
}

test("I111-AC5: an undefined variable in one partial makes the command fail, and no file is written", () => {
  const before = Object.fromEntries(
    ["theme.css", "main.css"].map((name) => [name, fs.readFileSync(path.join(DIST_DIR, name), "utf8")]),
  );
  // The error is in the theme layer, where the first file to compile fails: neither file may change.
  inTemporaryFolder((folder) => {
    fs.cpSync(SCSS_DIR, folder, { recursive: true });
    fs.appendFileSync(path.join(folder, "components", "_card.scss"), FAULT);
    const { done, files } = failedCompile(folder);
    assert.notEqual(done.status, 0, "The command exited 0 on an undefined variable");
    assert.match(done.output, /Undefined variable/);
    assert.match(done.output, /_card\.scss/);
    assert.equal(files["main.css"], before["main.css"], "A failed compile changed main.css");
    assert.equal(files["theme.css"], before["theme.css"], "A failed compile changed theme.css");
  });
  // The error is in the app layer: theme.css compiles first and sound, with a new rule in it, and must still be left alone.
  inTemporaryFolder((folder) => {
    fs.cpSync(SCSS_DIR, folder, { recursive: true });
    fs.appendFileSync(path.join(folder, "components", "_card.scss"), "\n.planted-theme-rule {\n  order: 1;\n}\n");
    fs.appendFileSync(path.join(folder, "app", "_card.scss"), FAULT);
    const { done, files } = failedCompile(folder);
    assert.notEqual(done.status, 0, "The command exited 0 on an undefined variable in the app layer");
    assert.match(done.output, /Undefined variable/);
    assert.match(done.output, /app[\\/]_card\.scss/);
    assert.doesNotMatch(files["theme.css"], /planted-theme-rule/, "A failed compile wrote theme.css before main.css failed");
    assert.equal(files["theme.css"], before["theme.css"], "A failed compile changed theme.css");
    assert.equal(files["main.css"], before["main.css"], "A failed compile changed main.css");
  });
});

test("I111-AC6: the same fault stops the image build, at the compile step", () => {
  const listed = run("git", ["ls-files", "--cached", "--others", "--exclude-standard", "backend", "frontend", "shared", "reference/theme.css"]);
  assert.equal(listed.status, 0, listed.output);
  inTemporaryFolder((folder) => {
    for (const file of listed.output.split("\n").filter((name) => name && fs.existsSync(path.join(REPO_ROOT, name)))) {
      fs.cpSync(path.join(REPO_ROOT, file), path.join(folder, file));
    }
    const build = ["build", "--progress=plain", "--file", path.join(folder, "backend", "Dockerfile"), folder];
    const sound = run("docker", build);
    assert.equal(sound.status, 0, `The image does not build without the fault: ${sound.output.slice(-2000)}`);
    fs.appendFileSync(path.join(folder, "frontend", "scss", "components", "_card.scss"), FAULT);
    const faulty = run("docker", build);
    assert.notEqual(faulty.status, 0, "The image was built with an undefined variable in the SCSS");
    assert.match(faulty.output, /Undefined variable/);
    assert.match(faulty.output, /manage\.py compile_scss/);
  });
});

test("I111-AC7: Sass is in neither the running image nor the Node packages", () => {
  const probe = "import importlib.util, shutil; print(importlib.util.find_spec('sass_embedded'), shutil.which('node'))";
  const image = run("docker", ["compose", "run", "--rm", "-T", "--no-deps", "--entrypoint", "python", "web", "-c", probe]);
  assert.equal(image.status, 0, image.output);
  assert.match(image.output, /^None None$/m);
  const manifest = JSON.parse(fs.readFileSync(path.join(FRONTEND_DIR, "package.json"), "utf8"));
  assert.equal({ ...manifest.dependencies, ...manifest.devDependencies }.sass, undefined);
  assert.equal(manifest.scripts["build:css"], undefined);
  const pins = fs.readFileSync(path.join(REPO_ROOT, "backend", "requirements-scss.txt"), "utf8");
  assert.match(pins, /^sass-embedded==0\.1\.5$/m);
});

test("I111-AC9: a warning from Sass is printed, and the files are still written", () => {
  inTemporaryFolder((folder) => {
    fs.cpSync(SCSS_DIR, folder, { recursive: true });
    fs.appendFileSync(path.join(folder, "app", "_card.scss"), '\n@warn "planted warning";\n.card__planted {\n  order: (4 / 2);\n}\n');
    const done = run("docker", [
      "compose", "--profile", "frontend", "run", "--rm", "-T", "--build", "-v", `${folder}:/frontend/scss:ro`,
      "frontend", "python", "manage.py", "compile_scss", "--output-dir", "/tmp/css",
    ]);
    assert.equal(done.status, 0, done.output);
    assert.match(done.output, /planted warning/);
    assert.match(done.output, /Using \/ for division/);
    assert.match(done.output, /main\.scss -> \/tmp\/css\/main\.css/);
  });
});
