/** Entry point mounting `<BrandList />` onto `#brand-list-root` (decision 420.1, 420.9).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#the-page-and-its-markup
 */

import { createRoot } from "react-dom/client";
import { BrandList } from "./components/brand-list.tsx";
import { ErrorBoundary } from "./components/error-boundary.tsx";
import type { IndustryOption } from "./types/brand-types.ts";

const rootEl = document.getElementById("brand-list-root");
const dataEl = document.getElementById("brand-list-industries");

if (rootEl) {
  let industries: IndustryOption[] = [];
  if (dataEl?.textContent) {
    try {
      const parsed = JSON.parse(dataEl.textContent);
      if (Array.isArray(parsed)) {
        industries = parsed;
      }
    } catch {
      industries = [];
    }
  }
  createRoot(rootEl).render(
    <ErrorBoundary>
      <BrandList industries={industries} />
    </ErrorBoundary>,
  );
}
