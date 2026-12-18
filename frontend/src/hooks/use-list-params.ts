/** URL state hook reading and updating `window.location.search` (decision 420.5, Rule A).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import { useCallback, useEffect, useState } from "react";
import type { ListParams } from "../types/brand-types.ts";
import { formatListQuery, parseListParams } from "../utils/list-params.ts";

/** Synchronize `ListParams` with the browser URL and `popstate` events.
 * `onHistoryMove` runs when Back or Forward leads to another list, before that list is drawn, so what is on
 * the page, and what holds the focus, can still be read.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function useListParams(
  allowedIndustries: ReadonlySet<string>,
  onHistoryMove: () => void,
): {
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

  const query = formatListQuery(params);
  useEffect(() => {
    const onPopState = () => {
      const next = parseListParams(window.location.search, allowedIndustries).params;
      if (formatListQuery(next) !== query) onHistoryMove();
      setTick((t) => t + 1);
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, [allowedIndustries, query, onHistoryMove]);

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
