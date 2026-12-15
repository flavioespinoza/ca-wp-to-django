/** URL state hook reading and updating `window.location.search` (decision 420.5, Rule A).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import { useCallback, useEffect, useState } from "react";
import type { ListParams } from "../types/brand-types.ts";
import { formatListQuery, parseListParams } from "../utils/list-params.ts";

/** Synchronize `ListParams` with the browser URL and `popstate` events.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function useListParams(allowedIndustries: ReadonlySet<string>): {
  params: ListParams;
  updateParams: (next: ListParams, replace?: boolean) => void;
} {
  const [, setTick] = useState(0);

  const { params, dirty } = parseListParams(window.location.search, allowedIndustries);

  useEffect(() => {
    if (dirty) {
      const cleanUrl = `${window.location.pathname}${formatListQuery(params)}`;
      window.history.replaceState(null, "", cleanUrl);
    }
  }, [dirty, params]);

  useEffect(() => {
    const onPopState = () => setTick((t) => t + 1);
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  const updateParams = useCallback((next: ListParams, replace = false) => {
    const nextUrl = `${window.location.pathname}${formatListQuery(next)}`;
    if (replace) {
      window.history.replaceState(null, "", nextUrl);
    } else {
      window.history.pushState(null, "", nextUrl);
    }
    setTick((t) => t + 1);
  }, []);

  return { params, updateParams };
}
