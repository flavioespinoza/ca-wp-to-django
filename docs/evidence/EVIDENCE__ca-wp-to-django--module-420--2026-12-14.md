# Evidence: Module 420 -- BrandList Component (Issue #29)

**Spec:** `docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md` (v3)
**Red Commit:** `7ceec85` (`26 failed, 0 passed`)
**Green Run:** `26 passed, 0 failed` in `26s` (`g1`: 4, `g2`: 16, `g3`: 5, `g4`: 1) inside `mcr.microsoft.com/playwright:v1.66.0-noble` (WebKit), plus `3 passed, 0 failed` unit tests (`node --test frontend/tests/unit/test-list-params.mjs`)
**Test Budget:** `29/39` tests, `26.00s/390.00s`
**Seal:** Disclosed seal break, approved by the lead for issue `#106`. The reason: the build around the sealed test changed after its red commit. Bug `#106` needed a class of its own on the results list, so the list's bullets and padding could be removed without touching module `400`'s comparison with `reference/theme.css`. The list became `<ul className="card-grid brand-list__grid">`, and `.brand-list__grid` in `frontend/scss/components/_brand-list.scss` owns `list-style: none`, `margin: 0`, and `padding: 0`. The one change to the sealed test is `"brand-list__grid"` added to `ALLOWED_CLASSES` in `frontend/tests/acceptance/test-i29-module-420.mjs` (`I29-AC21`); `git diff 7ceec85 -- frontend/tests/acceptance/test-i29-module-420.mjs` shows that one added line and nothing else.

## Criteria Coverage

| Criterion | Failed Before | Passes Now | Caught Fault | Test | Notes |
|---|---|---|---|---|---|
| [`I29-AC1`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L151) | Yes | Yes | Yes | [`I29-AC1 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L109) | Removed Brands nav link -> missing `/brand/` link caught (`rc=1`). |
| [`I29-AC2`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L152) | Yes | Yes | Yes | [`I29-AC2 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L168) | Replaced brand link with `<span>` -> link assertion caught (`rc=1`). |
| [`I29-AC3`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L153) | Yes | Yes | Yes | [`I29-AC3 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L126) | Printed `String(brand.average_rating)` -> `null` caught (`rc=1`). |
| [`I29-AC4`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L154) | Yes | Yes | Yes | [`I29-AC4 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L139) | Read `top_review!.snippet` without null check -> crash caught (`rc=1`). |
| [`I29-AC5`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L155) | Yes | Yes | Yes | [`I29-AC5 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L182) | Hardcoded `aria-busy="false"` -> loading state check caught (`rc=1`). |
| [`I29-AC6`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L156) | Yes | Yes | Yes | [`I29-AC6 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L204) | Disabled empty state branch -> blank results caught (`rc=1`). |
| [`I29-AC7`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L157) | Yes | Yes | Yes | [`I29-AC7 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L219) | Set `loading` instead of `error` on 500 -> error state caught (`rc=1`). |
| [`I29-AC8`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L158) | Yes | Yes | Yes | [`I29-AC8 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L239) | Dropped `updateParams` on checkbox toggle -> URL check caught (`rc=1`). |
| [`I29-AC9`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L159) | Yes | Yes | Yes | [`I29-AC9 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L424) | Dropped `updateParams` on sort change -> ordering check caught (`rc=1`). |
| [`I29-AC10`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L160) | Yes | Yes | Yes | [`I29-AC10 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L436) | Kept `page` on filter toggle -> `page` cleared check caught (`rc=1`). |
| [`I29-AC11`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L161) | Yes | Yes | Yes | [`I29-AC11 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L498) | Ignored `window.location.search` -> hydration check caught (`rc=1`). |
| [`I29-AC12`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L162) | Yes | Yes | Yes | [`I29-AC12 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L252) | Used `replaceState` instead of `pushState` -> Back check caught (`rc=1`). |
| [`I29-AC13`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L163) | Yes | Yes | Yes | [`I29-AC13 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L265) | Disabled `404` page-past-end fallback -> fallback check caught (`rc=1`). |
| [`I29-AC14`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L164) | Yes | Yes | Yes | [`I29-AC14 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L275) | Disabled invalid `industry` stripping -> URL check caught (`rc=1`). |
| [`I29-AC15`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L165) | Yes | Yes | Yes | [`I29-AC15 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L287) | Removed `AbortController` and sequence guard -> stale overwrite caught (`rc=1`). |
| [`I29-AC16`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L166) | Yes | Yes | Yes | [`I29-AC16 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L312) | Removed `role="status"` -> status region check caught (`rc=1`). |
| [`I29-AC17`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L167) | Yes | Yes | Yes | [`I29-AC17 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L446) | Replaced Next `<button>` with `<span>` -> keyboard/button check caught (`rc=1`). |
| [`I29-AC18`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L168) | Yes | Yes | Yes | [`I29-AC18 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L463) | Removed `headingRef.current?.focus()` -> focus check caught (`rc=1`). |
| [`I29-AC19`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L169) | Yes | Yes | Yes | [`I29-AC19 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L320) | Removed `Sort by` label text -> accessible name check caught (`rc=1`). |
| [`I29-AC20`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L170) | Yes | Yes | Yes | [`I29-AC20 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L474) | Added fixed `width: 400px` on `.card` -> mobile overflow caught (`rc=1`). |
| [`I29-AC21`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L171) | Yes | Yes | Yes | [`I29-AC21 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L334) | Added inline `style` on `.status-message` -> style check caught (`rc=1`). |
| [`I29-AC22`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L172) | Yes | Yes | Yes | [`I29-AC22 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L376) | Pointed script tag to missing file -> 404 caught (`rc=1`). |
| [`I29-AC23`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L173) | Yes | Yes | Yes | [`I29-AC23 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L388) | Removed null guard on `top_review` -> `tsc --noEmit` failed (`rc=1`). |
| [`I29-AC24`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L174) | Yes | Yes | Yes | [`I29-AC24 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L395) | Added `axios` to `dependencies` -> dependency check caught (`rc=1`). |
| [`I29-AC25`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L175) | Yes | Yes | Yes | [`I29-AC25 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L400) | Added `BrandList.tsx` in `src/components/` -> naming check caught (`rc=1`). |
| [`I29-AC26`](../specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#L176) | Yes | Yes | Yes | [`I29-AC26 test`](../../frontend/tests/acceptance/test-i29-module-420.mjs#L153) | Moved `<script>` into `base.html` -> homepage script check caught (`rc=1`). |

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
