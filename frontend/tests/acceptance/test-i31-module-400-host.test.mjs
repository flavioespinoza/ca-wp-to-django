import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const REPO_ROOT = path.resolve(import.meta.dirname, "../../..");
const README_PATH = path.join(REPO_ROOT, "README.md");
const DIST_CSS = path.join(REPO_ROOT, "frontend", "dist", "main.css");

function runShell(command, cwd = REPO_ROOT) {
  return spawnSync("sh", ["-c", command], {
    cwd,
    encoding: "utf8",
    env: process.env,
    timeout: 180_000,
  });
}

function runCompose(args) {
  return spawnSync("docker", ["compose", ...args], {
    cwd: REPO_ROOT,
    encoding: "utf8",
    env: process.env,
    timeout: 180_000,
  });
}

function extractCompileCommand(readmeText) {
  const headingMatch = readmeText.match(/^#{2,3}\s+Compile The SCSS\s*$/m);
  assert.ok(headingMatch, "README.md does not contain heading 'Compile The SCSS'");
  const afterHeading = readmeText.slice(headingMatch.index + headingMatch[0].length);
  const nextHeadingIdx = afterHeading.search(/^#{1,6}\s+/m);
  const section = nextHeadingIdx === -1 ? afterHeading : afterHeading.slice(0, nextHeadingIdx);
  const codeMatch = section.match(/```(?:bash|sh)\n([\s\S]*?)```/);
  assert.ok(codeMatch, "Compile The SCSS section in README.md has no bash/sh code block");
  const lines = codeMatch[1]
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line && !line.startsWith("#"));
  assert.ok(lines.length > 0, "Compile The SCSS code block contains no command");
  return lines.join(" && ");
}

test("I31-AC1: README Docker compile command exits 0 and writes frontend/dist/main.css", () => {
  const readmeText = fs.readFileSync(README_PATH, "utf8");
  const cmd = extractCompileCommand(readmeText);

  if (fs.existsSync(DIST_CSS)) {
    fs.rmSync(DIST_CSS);
  }

  const res = runShell(cmd);
  assert.equal(
    res.status,
    0,
    `README compile command exited ${res.status}: ${(res.stderr || res.stdout || "").trim()}`
  );
  assert.ok(fs.existsSync(DIST_CSS), `Compiled file missing at ${DIST_CSS}`);
  const css = fs.readFileSync(DIST_CSS, "utf8");
  assert.ok(css.trim().length > 0, "Compiled frontend/dist/main.css is empty");
});

test("I31-AC13: docker compose up -d creates no frontend container", () => {
  const servicesRes = runCompose(["--profile", "frontend", "config", "--services"]);
  assert.equal(
    servicesRes.status,
    0,
    `docker compose config failed: ${servicesRes.stderr.trim()}`
  );
  const declared = servicesRes.stdout
    .split(/\r?\n/)
    .map((s) => s.trim())
    .filter(Boolean);
  assert.ok(
    declared.includes("frontend"),
    `Expected 'frontend' service under profile 'frontend', got: ${declared.join(", ")}`
  );

  const downRes = runCompose(["down"]);
  assert.equal(downRes.status, 0, `docker compose down failed: ${downRes.stderr.trim()}`);

  const upRes = runCompose(["up", "-d"]);
  assert.equal(upRes.status, 0, `docker compose up -d failed: ${upRes.stderr.trim()}`);

  const psRes = runCompose(["ps", "--all", "--format", "{{.Service}}"]);
  assert.equal(psRes.status, 0, `docker compose ps --all failed: ${psRes.stderr.trim()}`);
  const runningServices = psRes.stdout
    .split(/\r?\n/)
    .map((s) => s.trim())
    .filter(Boolean);
  assert.ok(
    !runningServices.includes("frontend"),
    `Expected no frontend container after docker compose up -d, found services: ${runningServices.join(", ")}`
  );
});
