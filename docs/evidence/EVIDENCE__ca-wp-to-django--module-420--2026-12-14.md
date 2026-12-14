# Evidence: Module 420 -- BrandList Component (Issue #29)

**Spec:** `docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md` (v3)
**Red Commit:** `7ceec85` (`26 failed, 0 passed`)
**Green Run:** `26 passed, 0 failed` in `26s` (`g1`: 4, `g2`: 16, `g3`: 5, `g4`: 1) inside `mcr.microsoft.com/playwright:v1.66.0-noble` (WebKit), plus `3 passed, 0 failed` unit tests (`node --test frontend/tests/unit/test-list-params.mjs`)
**Test Budget:** `29/39` tests, `26.00s/390.00s`
**Seal:** Intact (`git diff 7ceec85..HEAD -- frontend/tests/acceptance/test-i29-module-420.mjs` is empty)

## Criteria Coverage

| Criterion | Failed Before | Passes Now | Caught Fault | Notes |
|---|---|---|---|---|
| `I29-AC1` | Yes | Yes | Yes | Removed Brands nav link -> missing `/brand/` link caught (`rc=1`). |
| `I29-AC2` | Yes | Yes | Yes | Replaced brand link with `<span>` -> link assertion caught (`rc=1`). |
| `I29-AC3` | Yes | Yes | Yes | Printed `String(brand.average_rating)` -> `null` caught (`rc=1`). |
| `I29-AC4` | Yes | Yes | Yes | Read `top_review!.snippet` without null check -> crash caught (`rc=1`). |
| `I29-AC5` | Yes | Yes | Yes | Hardcoded `aria-busy="false"` -> loading state check caught (`rc=1`). |
| `I29-AC6` | Yes | Yes | Yes | Disabled empty state branch -> blank results caught (`rc=1`). |
| `I29-AC7` | Yes | Yes | Yes | Set `loading` instead of `error` on 500 -> error state caught (`rc=1`). |
| `I29-AC8` | Yes | Yes | Yes | Dropped `updateParams` on checkbox toggle -> URL check caught (`rc=1`). |
| `I29-AC9` | Yes | Yes | Yes | Dropped `updateParams` on sort change -> ordering check caught (`rc=1`). |
| `I29-AC10` | Yes | Yes | Yes | Kept `page` on filter toggle -> `page` cleared check caught (`rc=1`). |
| `I29-AC11` | Yes | Yes | Yes | Ignored `window.location.search` -> hydration check caught (`rc=1`). |
| `I29-AC12` | Yes | Yes | Yes | Used `replaceState` instead of `pushState` -> Back check caught (`rc=1`). |
| `I29-AC13` | Yes | Yes | Yes | Disabled `404` page-past-end fallback -> fallback check caught (`rc=1`). |
| `I29-AC14` | Yes | Yes | Yes | Disabled invalid `industry` stripping -> URL check caught (`rc=1`). |
| `I29-AC15` | Yes | Yes | Yes | Removed `AbortController` and sequence guard -> stale overwrite caught (`rc=1`). |
| `I29-AC16` | Yes | Yes | Yes | Removed `role="status"` -> status region check caught (`rc=1`). |
| `I29-AC17` | Yes | Yes | Yes | Replaced Next `<button>` with `<span>` -> keyboard/button check caught (`rc=1`). |
| `I29-AC18` | Yes | Yes | Yes | Removed `headingRef.current?.focus()` -> focus check caught (`rc=1`). |
| `I29-AC19` | Yes | Yes | Yes | Removed `Sort by` label text -> accessible name check caught (`rc=1`). |
| `I29-AC20` | Yes | Yes | Yes | Added fixed `width: 400px` on `.card` -> mobile overflow caught (`rc=1`). |
| `I29-AC21` | Yes | Yes | Yes | Added inline `style` on `.status-message` -> style check caught (`rc=1`). |
| `I29-AC22` | Yes | Yes | Yes | Pointed script tag to missing file -> 404 caught (`rc=1`). |
| `I29-AC23` | Yes | Yes | Yes | Removed null guard on `top_review` -> `tsc --noEmit` failed (`rc=1`). |
| `I29-AC24` | Yes | Yes | Yes | Added `axios` to `dependencies` -> dependency check caught (`rc=1`). |
| `I29-AC25` | Yes | Yes | Yes | Added `BrandList.tsx` in `src/components/` -> naming check caught (`rc=1`). |
| `I29-AC26` | Yes | Yes | Yes | Moved `<script>` into `base.html` -> homepage script check caught (`rc=1`). |

## Pinned Versions And Sources

- **`react`**: `19.3.1`, **`react-dom`**: `19.3.1` (`https://registry.npmjs.org/react/latest`, `https://registry.npmjs.org/react-dom/latest`).
- **`@types/react`**: `19.3.4`, **`@types/react-dom`**: `19.3.0` (`https://registry.npmjs.org/@types/react/latest`, `https://registry.npmjs.org/@types/react-dom/latest`).
- **`typescript`**: `7.0.2` (`https://registry.npmjs.org/typescript/latest`).
- **`vite`**: `8.4.3` (`https://registry.npmjs.org/vite/latest`, built without `@vitejs/plugin-react` using `jsx: "react-jsx"`).
- **`playwright`**: `1.66.0` (`https://registry.npmjs.org/playwright/latest`, container `mcr.microsoft.com/playwright:v1.66.0-noble`).
- **`postcss`**: `8.5.35`, **`sass`**: `1.109.0` (carried from module `400`).

## Option B

None taken. All Option A choices succeeded: Vite 8.4.3 built `dist/brand-list.js` hashed by WhiteNoise, Playwright `1.66.0` ran in `mcr.microsoft.com/playwright:v1.66.0-noble` (using WebKit to avoid Chromium/Firefox HTTPS auto-upgrade on `http://web:8000`), browser interception tested loading/error/stale-response states, Django serialized industries via `json_script`, and `backend/Dockerfile` built both CSS and JS in its Node build stage.

## Not Proven

- **`A`**: `A Screen Reader Itself` -- accessible names, roles, and live region are checked; no screen reader audio test ran.
- **`B`**: `Other Browsers` -- WebKit in `mcr.microsoft.com/playwright:v1.66.0-noble` ran the suite; Chromium and Firefox were not run against `http://web:8000` (both auto-upgrade single-label non-localhost HTTP origins to HTTPS).
- **`C`**: `Contrast And The Look` -- visual contrast and design aesthetics are not measured here.
- **`D`**: `Slow Networks` -- held-back and `500` responses are tested; packet loss and timeouts are not.
- **`E`**: `The Component On Its Own` -- built into `web` and served at `/brand/` only (decision `420.17`).
- **`F`**: `Many Brands` -- thirteen brands make two pages; hundreds of pages are not tried.
- **`G`**: `The Audit` -- no shipped component existed in the reference audit.
