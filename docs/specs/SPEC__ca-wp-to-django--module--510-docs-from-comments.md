# SPEC: Module -- 510 Docs From Comments

**File:** `docs/specs/SPEC__ca-wp-to-django--module--510-docs-from-comments.md`

v8 | Fri Dec 18 2026 - 03:48 AM (MST)

**Status:** Active
**Type:** Module Spec
**Created:** Dec 15 2026
**See-Also:** `SPEC__ca-wp-to-django--directive--spec-format.md`, `SPEC__ca-wp-to-django--module--500-readme-and-run-book.md`

---

## Summary

A single-command, Docker-isolated documentation build that generates a unified static HTML site directly from the existing Python docstrings, TypeScript JSDoc comments, and SCSS opening `//` comments of the main files, with clickable `See:` links, strict failure gates on missing comments or broken links, and automated GitHub Actions verification and GitHub Pages publishing.

## Goals

- **`A`**: `One Command From A Clean Clone` -- `docker compose run --rm docs` builds the entire site into a gitignored `site/` directory with nothing installed on the host except Docker.
- **`B`**: `Zero App Impact` -- `docker compose up` does not build or start the `docs` service, and the `web` and `auth` images do not gain any documentation dependencies.
- **`C`**: `All Three Languages In One Site` -- the comments of the main files in Python (`backend/`, `authservice/`, `shared/`), TypeScript (`frontend/src/`), and SCSS (`frontend/scss/`) render into one searchable ProperDocs site.
- **`D`**: `Clickable See Links Without Rewriting Comments` -- plain-text `See: https://...` lines in existing comments render as clickable `<a href="...">` links in the built HTML.
- **`E`**: `Strict Failure Gates` -- broken links, missing modules, TypeDoc warnings/errors, missing SCSS header comments, and unexplained entry-count differences each fail the build with a non-zero exit code.
- **`F`**: `Automated Verification And Safe Publishing` -- GitHub Actions runs docstring, spec, and site-build checks on every pull request without permission to publish, and deploys to GitHub Pages only on pushes to `main`.

## Non-Goals

- **`A`**: `OpenAPI / drf-spectacular Page` -- deferred to a separate issue because `drf-spectacular` `0.30.0` targets Django up to `6.0` while this repository runs Django `6.1`.
- **`B`**: `Rewriting Source Comments` -- existing Python docstrings, TypeScript JSDoc blocks, and SCSS `//` headers are read as-is; none are rewritten to add `@see` or Markdown link brackets.
- **`C`**: `Committing Generated Output` -- neither generated Markdown staging files nor the built HTML `site/` directory are committed to git.
- **`D`**: `Copying Existing docs/ Into site/` -- only the site's first page (`docs/DOC__ca-wp-to-django--docs-first-page.md`) and stories page (`docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md`) are copied into `site/`; all other `docs/` Markdown files live in git only.

## Decisions

| Decision | Value |
|----------|-------|
| `510.1` Profiled compose service | `docs` uses `profiles: ["docs"]` and its own `Dockerfile.docs`, so `docker compose up` skips it and `web`/`auth` images stay unchanged. Reason: [spec 500, decision 500.13][s500-d]. |
| `510.2` Full dependency locks | Every Python and Node package (including transitive dependencies) is locked in `docs/requirements.docs.txt` and `docs-node/package-lock.json`, and GitHub Actions steps are pinned to commit SHAs with version comments. Reason: [D10][d10]. |
| `510.3` Python via Griffe static AST | `mkdocstrings==1.0.8` + `mkdocstrings-python==2.0.11` with `allow_inspection: false`, `docstring_style: null`, and `filters: ["!^_"]` reads the listed `.py` files from repo root `.` without starting Django, and leaves out names that start with an underscore. Reason: [spec 300, Option B][s300-ob]. |
| `510.4` Namespace root and section order | `mkdocs.docs.yml` sets `paths: ["."]` and references modules as `backend.*`, `authservice.*`, and `shared.*` so `backend/config` and `authservice/config` do not collide. Reason: [spec 310, decisions][s310-d]. |
| `510.5` TypeScript via TypeDoc + TS 6 alias | `typedoc@0.28.20` + `typedoc-plugin-markdown@4.14.1` + `typescript@npm:@typescript/typescript6` (`6.0.2`) + `@types/react@19.3.4` + `@types/react-dom@19.3.0` runs in `Dockerfile.docs` while `frontend/package.json` stays on TypeScript `7.0.2`. Reason: [spec 420, decisions][s420-d]. |
| `510.6` SCSS via small extractor script | `scripts/docs/extract-scss-docs.py` checks every `frontend/scss/**/*.scss` file for an opening `//` comment and a `See:` link, exits non-zero if any file lacks them, and makes a page for each listed file. Reason: [spec 400, decisions][s400-d]. |
| `510.7` Site shell via ProperDocs | `properdocs==1.6.7` + `properdocs-theme-mkdocs==1.6.7` builds with `--strict`, failing on broken links and missing modules, with Zensical `0.1.6` as Option B. Reason: [D25][d25]. |
| `510.8` Clickable See links via magiclink | `pymdownx.magiclink` in `mkdocs.docs.yml` autolinks bare `https://...` URLs in all generated Python, TypeScript, and SCSS Markdown without altering source comments. Reason: [spec 500, rule B][s500-r]. |
| `510.9` Entry count gate | `scripts/docs/check-doc-counts.py` compares the built site with the code and with the list of `510.13`: it prints, per language, how many files have a page and how many are left out, with the reason, and exits `1` when a listed page or a public name is missing, or a page is there that is not listed. Reason: [spec 500, rule C][s500-r]. |
| `510.10` Separate PR build and main deploy | `.github/workflows/docs.yml` runs `check-docstrings.py`, `check-specs.py --all`, and the docs build on PRs (`contents: read` only), and restricts `actions/deploy-pages` to `push` on `main`. Reason: [issue #119][i119]. |
| `510.11` Existing docs stay in git only | The site's first page (`index.md`) and stories page (`why-we-did-it-this-way.md`) are copied from `docs/DOC__ca-wp-to-django--docs-first-page.md` and `docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md`; all other `docs/` files stay in git only and are reached by links on the first page. Reason: [issue #119][i119], [issue #153][i153]. |
| `510.12` Secret isolation and host ownership | `Dockerfile.docs` copies only named dependency/config files (never `COPY . .`), the repo is mounted `:ro` at runtime with staging in `/tmp/.docs-build`, and `build-docs.sh` starts as `root`, reads the owner `UID:GID` of `/repo`, gives `/site` to that owner, and drops to that `UID:GID` before building so `docker compose run --rm docs` needs no `mkdir` or env vars. Reason: [issue #119][i119]. |
| `510.13` A short list of pages | `scripts/docs/shown-pages.json` lists the files that have a page, each with a few words on what it is: 10 Python, 2 TypeScript, and 3 SCSS files. No test, migration, or `__init__.py` is listed. `CHALLENGE.md` asks for a `README.md` and not for a reference of every file, and a page per file hid the main ones. Every file keeps its comment, and `check-docstrings.py` still checks them all. Reason: [issue #202][i202]. |

## Design

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY in this document are to be interpreted as described in RFC 2119.

### One Command, Secret Isolation, And Container Ownership

- The repository MUST define a `docs` service in `docker-compose.yml` with `profiles: ["docs"]`, `build: { context: ., dockerfile: Dockerfile.docs }`, `environment: { HOME: /tmp }`, and volumes mounting `.:/repo:ro` and `./site:/site:rw` (no `user:` override, so `UID` is never assigned in `bash` where it is readonly).
- Plain `docker compose up` and `docker compose up -d` MUST NOT build or start `docs`.
- `Dockerfile.docs` MUST copy only its own named dependency files (`docs/requirements.docs.txt`, `docs-node/package.json`, `docs-node/package-lock.json`) and MUST NOT use `COPY . .` (preventing `.env` or host secrets from entering the image when no `.dockerignore` exists at repo root).
- `Dockerfile.docs` MUST install from the full lock files (`pip install --no-cache-dir -r docs/requirements.docs.txt` and `npm ci --prefix /opt/docs-node`) and set world-readable permissions so any host `UID:GID` can execute the tools.
- `docker compose run --rm docs` MUST build the image if missing and execute `scripts/docs/build-docs.sh`, which MUST start as `root`, read the owner `UID:GID` of `/repo`, `chown` `/site` and `/tmp/.docs-build` to that `UID:GID`, drop privileges to that `UID:GID`, stage intermediate Markdown in `/tmp/.docs-build`, and write static HTML to `/site` (`./site/` on the host, owned by the `/repo` owner).
- `backend/Dockerfile` and `authservice/Dockerfile` MUST NOT be modified.

### Piece 1 -- Python (mkdocstrings-python)

- `scripts/docs/gen-py-stubs.py` MUST emit one Markdown stub page for each Python file listed in `scripts/docs/shown-pages.json`, and exit non-zero for a listed file that does not exist. Each page contains `::: <dotted.module.path>` anchored at the repository root `.` (e.g., `backend.catalog.models`, `authservice.accounts.tokens`, `shared.src.service_auth.verify`).
- No test module MUST have a page; the tests are reached through `docs/DOC__ca-wp-to-django--how-each-criterion-is-proven.md`.
- `mkdocs.docs.yml` MUST configure `mkdocstrings` with `paths: ["."]`, `allow_inspection: false`, `docstring_style: null`, and `filters: ["!^_"]` so Griffe reads the listed files statically, public names only, without importing Django or requiring `DJANGO_SETTINGS_MODULE`.

### Piece 2 -- TypeScript (TypeDoc + TypeScript 6)

- TypeDoc MUST run using `typedoc.docs.json` (separate from `frontend/tsconfig.json`) pointing `tsconfig` at `frontend/tsconfig.json`, `entryPoints` at the TypeScript files listed in `scripts/docs/shown-pages.json`, `outputFileStrategy: "modules"` (one page per file), and `treatWarningsAsErrors: true`.
- `typedoc.docs.json` MUST configure `compilerOptions.typeRoots` and `compilerOptions.paths` to resolve `react`, `react/jsx-runtime`, and `react-dom/client` from `/opt/docs-node/node_modules/@types` without modifying `frontend/package.json` or `frontend/tsconfig.json`.
- `typedoc-plugin-markdown` MUST emit Markdown into `/tmp/.docs-build/typescript`.

### Piece 3 -- SCSS (Header Comment Extractor)

- `scripts/docs/extract-scss-docs.py` MUST scan `frontend/scss/**/*.scss` using the same comment-scanning logic as `check-docstrings.py` to extract each file's opening `//` (or `/*`) comment block and `See:` URL.
- The script MUST emit one Markdown page per listed `.scss` file into `/tmp/.docs-build/scss` and MUST exit non-zero if any `.scss` file lacks an opening comment or a `See:` URL.

### Piece 4 -- Unified Site (ProperDocs)

- `scripts/docs/build-docs.sh` MUST:
  1. Generate Python stubs, TypeDoc Markdown, and SCSS Markdown into `/tmp/.docs-build`, and copy `docs/DOC__ca-wp-to-django--docs-first-page.md` to `/tmp/.docs-build/index.md` and `docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md` to `/tmp/.docs-build/why-we-did-it-this-way.md` so both root pages appear before `python/`, `scss/`, and `typescript/` in the top-level menu.
  2. Clear any existing contents inside `/site` (preserving the `/site` mount point) and run `properdocs build -f mkdocs.docs.yml --strict -d /site` so pages removed from the codebase never linger in `site/` across builds.
  3. Run `scripts/docs/check-doc-counts.py`, which inspects the built HTML in `/site` (`site/python/`, `site/typescript/`, `site/scss/`) against the code and `scripts/docs/shown-pages.json`, prints per language the files shown and left out, and exits `1` if a listed page or a public name is missing or a page is not listed.
- `mkdocs.docs.yml` MUST enable `pymdownx.magiclink` so every bare `See: https://...` URL across Python, TypeScript, and SCSS renders as a clickable `<a>` tag without modifying any source comment.
- `.gitignore` MUST ignore `site/`.

### Piece 5 -- GitHub Actions Workflow And GitHub Pages

- `.github/workflows/docs.yml` MUST trigger on `pull_request` (targeting `main`), `push` (to `main`), and `workflow_dispatch`.
- Every action in `.github/workflows/docs.yml` MUST be pinned to a full commit SHA with its version tag in an inline comment.
- `.github/workflows/docs.yml` MUST assign `pull_request` runs to a PR-specific concurrency group and `push` on `main` to the `pages` group so a PR never cancels a queued `main` deploy.
- The `build` job MUST run `python3 scripts/trust-gates/check-docstrings.py`, `python3 scripts/trust-gates/check-specs.py --all`, and `docker compose run --rm docs`, uploading `./site` via `actions/upload-pages-artifact` only when `github.ref == 'refs/heads/main'` and `github.event_name != 'pull_request'`.
- The `deploy` job MUST specify `if: github.event_name == 'push' && github.ref == 'refs/heads/main'`, `needs: build`, `environment: { name: github-pages, url: ${{ steps.deployment.outputs.page_url }} }`, and `permissions: { pages: write, id-token: write, contents: read }`. Pull request runs MUST have `contents: read` only and MUST NOT be able to publish.
- **Effect on existing `docs/` pages:** Today GitHub Pages serves `main/docs/` (returning `404` at the root since there is no `docs/index.md`). Until `@flavioespinoza` switches **Settings -> Pages -> Source** to **GitHub Actions** after merge, nothing changes. Once switched to **GitHub Actions**, the published ProperDocs `site/` is served at `https://flavioespinoza.github.io/ca-wp-to-django/`, while all `docs/` files remain in git on GitHub.

### Build Order

1. Commit 1 (Python): `mkdocs.docs.yml`, `scripts/docs/gen-py-stubs.py`, and Python support in `scripts/docs/check-doc-counts.py`.
2. Commit 2 (TypeScript): `typedoc.docs.json` and TypeScript support in `scripts/docs/check-doc-counts.py`.
3. Commit 3 (SCSS): `scripts/docs/extract-scss-docs.py` and SCSS support in `scripts/docs/check-doc-counts.py`.
4. Commit 4 (Site + Compose): `docs/requirements.docs.txt`, `docs-node/package.json`, `docs-node/package-lock.json`, `Dockerfile.docs`, `docker-compose.yml` `docs` profile service, `.gitignore`, `scripts/docs/build-docs.sh`, and `README.md` additions.
5. Commit 5 (Workflow): `.github/workflows/docs.yml`.

### Option B

| Choice | Option A | Option B | What would send us to B |
|--------|----------|----------|-------------------------|
| Static site builder | `properdocs==1.6.7` with `--strict` | `zensical==0.1.6` | `properdocs` fails to catch a broken link or conflicts with `mkdocstrings-python` |
| TypeScript parser | `typedoc@0.28.20` + `@typescript/typescript6` | `typedoc` with native TypeScript 7.1 support | TypeDoc ships stable TS 7.1 support before build |
| CI execution | `docker compose run --rm docs` in GitHub Actions | Installing the same locked Python/Node packages directly on `ubuntu-latest` | Docker layer build in Actions exceeds runner time limits |

### Files

```txt
Dockerfile.docs                              Pinned python:3.13-slim + node:24.21.0-slim image copying only named lock files
docs/requirements.docs.txt                   Full pip lock for ProperDocs and mkdocstrings-python
docs-node/package.json                       Pinned TypeDoc, typedoc-plugin-markdown, TS 6, and React types
docs-node/package-lock.json                  Full npm lock for docs-node
docker-compose.yml                           Add profiled `docs` service with :ro repo mount
.gitignore                                   Ignore `site/`
mkdocs.docs.yml                              ProperDocs config with mkdocstrings-python and pymdownx.magiclink
typedoc.docs.json                            TypeDoc config with TS 6 React type paths and strict warnings
scripts/docs/build-docs.sh                   Unified build and count-gate entrypoint
docs/DOC__ca-wp-to-django--docs-first-page.md        Source Markdown copied to `index.md` for the site's first page
docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md Source Markdown copied to `why-we-did-it-this-way.md` for the five stories
scripts/docs/gen-py-stubs.py                 Copy first page and stories from `docs/` and generate a `::: <module>` stub for each listed file
scripts/docs/shown-pages.json                The files that have a page, each with a few words on what it is
scripts/docs/test-docs-first-page.py         Verify first page, stories page, menu layout, and missing-source exit code
scripts/docs/extract-scss-docs.py            Check every stylesheet's opening `//` comment and `See:` link, and make a page of each listed one
scripts/docs/check-doc-counts.py             Verify the built pages against the code and the list
.github/workflows/docs.yml                   PR verification + main-only GitHub Pages deploy (SHA-pinned)
README.md                                    Add `docs` command and GitHub Pages URL under "The Django Rebuild"
```

## Acceptance Criteria

- **`I119-AC1`**: Given a clean clone with Docker, When `docker compose up -d` is run without profiles, Then the `docs` service is neither built nor started. Planted fault: `docs` omits `profiles: ["docs"]`, so `docker compose up -d` starts it. Prior proof: none.
- **`I119-AC2`**: Given a clean clone with Docker, When `docker compose run --rm docs` is run with no preceding `mkdir` or `UID`/`GID` variables, Then it exits `0`, writes `site/index.html` on the host, and `site/` files are owned by the `/repo` owner's UID/GID rather than root. Planted fault: `build-docs.sh` skips `chown` and privilege drop to the `/repo` owner, leaving `site/` owned by `root`. Prior proof: none.
- **`I119-AC3`**: Given the Python source trees (`backend/`, `authservice/`, `shared/`), When the Python doc build runs without Django started, Then every listed Python module renders its public names, and a planted missing-module `::: nonexistent.module` directive exits non-zero. Planted fault: `mkdocs.docs.yml` omits `paths: ["."]`, causing `backend/config` and `authservice/config` to collide. Prior proof: none.
- **`I119-AC4`**: Given `frontend/src/` using TypeScript `7.0.2` in `frontend/package.json`, When TypeDoc runs with TypeScript 6 and `--treatWarningsAsErrors`, Then it exits `0`, emits Markdown for every listed file under `frontend/src/`, and a planted broken `@link` exits non-zero. Planted fault: `typedoc.docs.json` omits `treatWarningsAsErrors: true`, so a broken `@link` passes with exit `0`. Prior proof: none.
- **`I119-AC5`**: Given `frontend/scss/`, When `extract-scss-docs.py` runs, Then it emits one Markdown page per listed `.scss` file, and a planted `.scss` file missing an opening `//` comment exits non-zero. Planted fault: `extract-scss-docs.py` silently skips files without opening comments. Prior proof: none.
- **`I119-AC6`**: Given the unified ProperDocs build, When a Markdown page contains a broken relative link `[broken](missing.md)`, Then `properdocs build --strict` exits non-zero. Planted fault: `--strict` is omitted from `build-docs.sh`. Prior proof: none.
- **`I119-AC7`**: Given the built HTML under `site/`, When Python, TypeScript, and SCSS pages are inspected, Then every `See: https://...` line renders as a clickable `<a href="https://...">` element without modifying any source comment. Planted fault: `pymdownx.magiclink` is omitted from `mkdocs.docs.yml`, leaving `See:` URLs as plain text. Prior proof: none.
- **`I119-AC8`**: Given the built HTML in `site/` and `scripts/docs/check-doc-counts.py`, When the site is checked against the code and the list, Then it counts rendered pages in `site/` for all three languages, prints the files shown and left out, and exits `1` if any difference lacks a written reason. Planted fault: `check-doc-counts.py` ignores an unexplained missing entry in `site/` and exits `0`. Prior proof: none.
- **`I119-AC9`**: Given a completed `docker compose run --rm docs` run, When `git status --short` is run, Then `site/` does not appear as untracked or modified. Planted fault: `.gitignore` omits `site/`. Prior proof: none.
- **`I119-AC10`**: Given `backend/Dockerfile` and `authservice/Dockerfile`, When compared against the branch this feature starts from, Then neither file is modified and `web`/`auth` images gain no documentation packages. Planted fault: `mkdocstrings` is added to `backend/requirements.txt`. Prior proof: none.
- **`I119-AC11`**: Given `README.md`, When the documentation section is read, Then it contains `docker compose run --rm docs` and the GitHub Pages URL. Planted fault: `README.md` omits `docker compose run --rm docs`. Prior proof: none.
- **`I119-AC12`**: Given `.github/workflows/docs.yml`, When parsed as YAML, Then `pull_request` runs only the verification/build job with `contents: read`, `deploy` requires `github.event_name == 'push' && github.ref == 'refs/heads/main'` with `actions/deploy-pages`, and every `uses:` is pinned to a commit SHA. Planted fault: `deploy` lacks the `main` push condition, allowing PRs to publish. Prior proof: none.
- **`I119-AC13`**: Given `Dockerfile.docs` and `docker-compose.yml`, When `Dockerfile.docs` is built with a `.env` secret in the repository root and `docker compose run --rm docs` executes, Then the built image contains no `.env` file and the repository source mount is read-only. Planted fault: `Dockerfile.docs` uses `COPY . .`, baking `.env` into the image. Prior proof: none.
- **`I119-AC14`**: Given an existing `site/stale-page/index.html` from an earlier build, When `docker compose run --rm docs` runs again, Then `site/stale-page/index.html` is absent after the build completes. Planted fault: `build-docs.sh` skips clearing `/site` and passes `--dirty`, leaving `site/stale-page/index.html` behind. Prior proof: none.
- **`I153-AC1`**: Given `docs/DOC__ca-wp-to-django--docs-first-page.md`, When `scripts/docs/gen-py-stubs.py` runs, Then `index.md` is copied byte-for-byte from `docs/DOC__ca-wp-to-django--docs-first-page.md` with no editorial text hardcoded in `gen-py-stubs.py`, states what the project is in two sentences, provides three ways in (the five README "What To Read First" pages, Python/TypeScript/SCSS code references, and the stories page), and fits on one `1280x800` laptop screen. Planted fault: `gen-py-stubs.py` writes hardcoded landing-page prose instead of copying `docs/DOC__ca-wp-to-django--docs-first-page.md`. Prior proof: none.
- **`I153-AC2`**: Given `docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md`, When `scripts/docs/gen-py-stubs.py` runs, Then `why-we-did-it-this-way.md` is copied byte-for-byte from `docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md` and contains the five stories (watermark, redirects, calculated rating, two-layer SCSS, and intentional differences from WordPress), each 3 to 5 sentences linking to its decision, issue, or spec. Planted fault: `gen-py-stubs.py` skips copying `docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md`. Prior proof: none.
- **`I153-AC3`**: Given the staged docs directory and `mkdocs.docs.yml`, When the top-level menu is built, Then the first page (`index.md`) and the stories page (`why-we-did-it-this-way.md`) appear before the code sections (`python/`, `scss/`, `typescript/`), `mkdocs.docs.yml` keeps `theme: mkdocs`, and no new package is added. Planted fault: `mkdocs.docs.yml` changes `theme: mkdocs` or omits root-level `why-we-did-it-this-way.md`. Prior proof: none.
- **`I153-AC4`**: Given a repository directory missing either `docs/DOC__ca-wp-to-django--docs-first-page.md` or `docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md`, When `scripts/docs/gen-py-stubs.py` runs, Then it exits non-zero. Planted fault: `gen-py-stubs.py` ignores a missing source Markdown file and exits `0`. Prior proof: none.
- **`I202-AC1`**: Given `scripts/docs/shown-pages.json`, When the site's pages are generated, Then Python, TypeScript, and SCSS each have a page for every listed file and for no other, the list holds at most 20 files, and none of them is a test. Planted fault: the generator walks `backend/` again and makes a page for every file. Prior proof: none.
- **`I202-AC2`**: Given a listed file that does not exist, When the generators run, Then they exit non-zero and name it. Planted fault: the generator skips a file it cannot find. Prior proof: none.
- **`I202-AC3`**: Given a stylesheet that is not listed and has no opening comment, When `extract-scss-docs.py` runs, Then it exits non-zero and names it. Planted fault: the script checks the listed files only. Prior proof: none.
- **`I202-AC4`**: Given a built site, When `check-doc-counts.py` runs, Then it exits `1` for a listed page that is missing and for a page that is not listed, and prints how many files are left out. Planted fault: the check ignores a page that is not listed. Prior proof: none.

## Budget

| Budget | Value |
|--------|-------|
| `test_count_max` | 33 |
| `runtime_seconds_max` | 300 |

- **`A`**: `Where The Numbers Come From` -- 22 criteria with half again as headroom gives 33 tests. `runtime_seconds_max` is an estimate (300 seconds) covering one Docker docs image build and strict site generation; it will be tuned after the first green run. Reason: [D36][d36].

## Not Proven

- **`A`**: `Docker Build And Compose Run` -- `docker` and `docker compose` are not available in this sandbox, so `Dockerfile.docs`, `docker compose up`, `docker compose run --rm docs`, `:ro` mount, and host `UID:GID` ownership of `site/` could not be executed.
- **`B`**: `GitHub Actions Workflow And Pages Deploy` -- live PR triggers, `main` push triggers, `actions/upload-pages-artifact`, and `actions/deploy-pages` could not be executed in this sandbox.
- **`C`**: `App Image Size Delta` -- `web` and `auth` image builds could not be run in this sandbox to measure exact byte sizes.
- **`D`**: `No Test Names These Criteria` -- `I119-AC1` to `I119-AC14` have no test of their own and the module has no evidence file yet. What exercises some of them today: the strict build, `properdocs build --strict` (`I119-AC6`), the count check `check-doc-counts.py` (`I119-AC8`), the ignored `site/` folder (`I119-AC9`), and `scripts/docs/test-docs-first-page.py`, which covers the first page, the stories page, and the list of pages. `I119-AC1`, `I119-AC2`, and `I119-AC10` to `I119-AC14` have no run recorded in this repository. The evidence file for module 510 is the first piece of work after version 1.0.0.

## Alternatives Considered

- **`A`**: `Sphinx + autodoc` -- rejected: requires `DJANGO_SETTINGS_MODULE` and `django.setup()`, heavier `.rst` setup, and does not natively unify Markdown-first TypeScript/SCSS outputs as cleanly as ProperDocs.
- **`B`**: `pdoc` -- rejected: requires dynamic import (`django.setup()`) and lacks a confirmed native `--strict` broken-link failure gate.
- **`C`**: `SassDoc` -- rejected: unmaintained (last release ~2022) and ignores `//` comments, reading only `///`.
- **`D`**: `Docsify` -- rejected: client-side runtime renderer with no static build step and no build-time broken-link failure gate.
- **`E`**: `Zensical` -- kept as Option B if ProperDocs hits a strict-mode or plugin issue.

## Change Log

| Date | Version | Change |
|------|---------|--------|
| Dec 15 2026 | v1 | Initial draft spec for Issue #119 (module 510): Docker-isolated ProperDocs + mkdocstrings-python + TypeDoc (TS 6) + SCSS extractor + GitHub Actions Pages workflow. |
| Dec 15 2026 | v2 | Settled both open questions per `@Helper - MacBook Pro (adbf8def)`: existing `docs/` stay in git only with one link on the index page (`510.11`), Python uses `filters: []` with tests in their own section after app code (`510.3`, `510.4`), and `check_doc_counts.py` reports named differences and exits `1` on unexplained mismatches (`510.9`). Removed Unresolved Questions. |
| Dec 15 2026 | v3 | Applied `@Helper - MacBook Pro (adbf8def)` review (`A.852`): removed fixed repo counts and `5425f32` from criteria; added secret isolation (`Dockerfile.docs` named copies + `:ro` mount + `/tmp/.docs-build`), non-root `UID:GID` ownership (`510.12`, `I119-AC13`), full pip/npm lock files and SHA-pinned Actions (`510.2`); unified config name to `mkdocs.docs.yml`; removed Commit 0 from build order; narrowed each criterion to one planted fault; fixed decision reasons (`D10`, issue `#119`). |
| Dec 15 2026 | v4 | Applied `@Helper - MacBook Pro (adbf8def)` review: replaced `UID`/`GID` env var with container root-to-`/repo`-owner privilege drop (`510.12`, `I119-AC2`); updated `check_doc_counts.py` to count rendered HTML in `site/` for all three languages (`510.9`, `I119-AC8`); aligned TypeScript version to `6.0.2` (`510.5`) and base images to `node:24.21.0-slim` + `python:3.13-slim`; added PR-specific concurrency group; added `I119-AC14` for clearing stale `site/` pages. |
| Dec 17 2026 | v5 | Renamed `scripts/docs/check_doc_counts.py`, `extract_scss_docs.py`, and `gen_py_stubs.py` to `check-doc-counts.py`, `extract-scss-docs.py`, and `gen-py-stubs.py` to match the kebab-case script convention (issue #150). |
| Dec 17 2026 | v6 | Copy the site's first page (`docs/DOC__ca-wp-to-django--docs-first-page.md`) and stories page (`docs/DOC__ca-wp-to-django--why-we-did-it-this-way.md`) into the docs build, add `I153-AC1` to `I153-AC4`, and update `test_count_max` to `27` ([issue #153][i153]). |
| Dec 17 2026 | v7 | Brought in line with the build: Not Proven item `D` says that no test names `I119-AC1` to `I119-AC14`, which of them the strict build, the count check, and the first-page test exercise, and that the evidence file is next. No criterion and no decision changed. |
| Dec 18 2026 | v8 | The site shows a short list of files, not every file ([issue #202][i202]): decision `510.13`, criteria `I202-AC1` to `I202-AC4`, public names only, and no test pages. Goal `C`, decisions `510.3`, `510.4`, `510.6`, and `510.9`, and criteria `I119-AC3`, `AC4`, `AC5`, `AC8`, `I153-AC3`, and `AC4` say so. `test_count_max` is `33`. |

[s500-d]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#decisions
[s500-r]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--500-readme-and-run-book.md#rules
[s300-ob]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#option-b
[s310-d]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
[s400-d]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--400-scss-source-tree.md#decisions
[s420-d]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
[d10]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d10-the-versions-are-the-ones-delta-proved
[d25]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d25-every-spec-names-an-option-b-starting-with-spec-400
[d36]: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d36-every-module-spec-declares-a-test-budget
[i119]: https://github.com/flavioespinoza/ca-wp-to-django/issues/119
[i153]: https://github.com/flavioespinoza/ca-wp-to-django/issues/153
[i202]: https://github.com/flavioespinoza/ca-wp-to-django/issues/202
