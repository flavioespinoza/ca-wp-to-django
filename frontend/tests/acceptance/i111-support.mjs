// Shared helpers for the issue #111 browser tests: the two sites under test and the theme's selectors.
// See: https://github.com/flavioespinoza/ca-wp-to-django/issues/111
import fs from "node:fs";
import net from "node:net";
import path from "node:path";
import postcss from "postcss";

const REPO_ROOT = path.resolve(import.meta.dirname, "../../..");
export const THEME_CSS = path.join(REPO_ROOT, "frontend", "dist", "theme.css");
const REFERENCE_CSS = path.join(REPO_ROOT, "reference", "theme.css");

// WordPress answers only to its own address, http://localhost:8080, and redirects every other one.
// Inside the browser container that address is nobody's, so each site gets a local port that is
// passed straight through to its service.
export const WORDPRESS = "http://localhost:8080";
export const DJANGO = "http://localhost:8000";
const ROUTES = [
  { port: 8080, host: process.env.WORDPRESS_HOST || "wordpress", target: 80 },
  { port: 8000, host: process.env.DJANGO_HOST || "web", target: 8000 },
];

/** Open the two local ports and return a function that closes them. */
export async function openSites() {
  const servers = await Promise.all(
    ROUTES.map(
      ({ port, host, target }) =>
        new Promise((resolve, reject) => {
          const server = net.createServer((incoming) => {
            const outgoing = net.connect(target, host);
            incoming.pipe(outgoing).pipe(incoming);
            incoming.on("error", () => outgoing.destroy());
            outgoing.on("error", () => incoming.destroy());
          });
          server.on("error", reject);
          server.listen(port, "localhost", () => resolve(server));
        }),
    ),
  );
  return () => servers.forEach((server) => server.close());
}

/** List every selector of reference/theme.css that can match an element of a page at rest. */
export function themeSelectors() {
  const selectors = new Set();
  postcss.parse(fs.readFileSync(REFERENCE_CSS, "utf8")).walkRules((rule) => {
    for (const selector of rule.selectors) {
      if (selector !== ":root" && selector !== "*" && !selector.includes(":hover")) selectors.add(selector);
    }
  });
  return [...selectors];
}
