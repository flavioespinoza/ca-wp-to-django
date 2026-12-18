/** Fetch hook for `GET /api/brands/` with `AbortController` cancellation (decision 420.7).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import { useCallback, useEffect, useRef, useState } from "react";
import type { BrandRow, FetchStatus, ListParams } from "../types/brand-types.ts";
import { formatListQuery } from "../utils/list-params.ts";

/** How long one request may take, its whole answer included, before it counts as failed (decision 420.7). */
const REQUEST_TIMEOUT_MS = 15_000;

export interface BrandListState {
  status: FetchStatus;
  results: BrandRow[];
  count: number;
}

/** Fetch brands for the current URL state, cancelling superseded requests.
 * A request that has not answered in full after `REQUEST_TIMEOUT_MS` ends in the error state, with Retry.
 * Handles `404` on an out-of-range page by resetting `page` to 1 via `replaceState`.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function useBrandList(
  params: ListParams,
  onPagePastEnd: () => void,
): BrandListState & { retry: () => void } {
  const [state, setState] = useState<BrandListState>({
    status: "loading",
    results: [],
    count: 0,
  });
  const [attempt, setAttempt] = useState(0);
  const seqRef = useRef(0);
  const onPagePastEndRef = useRef(onPagePastEnd);
  onPagePastEndRef.current = onPagePastEnd;

  const query = formatListQuery(params, true);

  useEffect(() => {
    const seq = ++seqRef.current;
    const controller = new AbortController();
    setState((prev) => ({ ...prev, status: "loading" }));
    const timeLimit = setTimeout(() => {
      controller.abort();
      setState({ status: "error", results: [], count: 0 });
    }, REQUEST_TIMEOUT_MS);

    fetch(`/api/brands/${query}`, { signal: controller.signal })
      .then(async (resp) => {
        if (seq !== seqRef.current) return;
        if (resp.status === 404 && params.page > 1) {
          onPagePastEndRef.current();
          return;
        }
        if (!resp.ok) {
          setState({ status: "error", results: [], count: 0 });
          return;
        }
        const data = await resp.json();
        if (seq !== seqRef.current) return;
        const rows: BrandRow[] = Array.isArray(data.results) ? data.results : [];
        const total = typeof data.count === "number" ? data.count : rows.length;
        setState({
          status: rows.length === 0 ? "empty" : "ready",
          results: rows,
          count: total,
        });
      })
      .catch((err: unknown) => {
        if (seq !== seqRef.current) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setState({ status: "error", results: [], count: 0 });
      })
      .finally(() => clearTimeout(timeLimit));

    return () => {
      clearTimeout(timeLimit);
      controller.abort();
    };
  }, [query, params.page, attempt]);

  const retry = useCallback(() => setAttempt((a) => a + 1), []);
  return { ...state, retry };
}
