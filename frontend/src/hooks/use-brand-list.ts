/** Fetch hook for `GET /api/brands/` with `AbortController` cancellation (decision 420.7).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import { useCallback, useEffect, useRef, useState } from "react";
import type { BrandRow, FetchStatus, ListParams } from "../types/brand-types.ts";
import { readBrandAnswer } from "../utils/brand-answer.ts";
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
  const [attempt, setAttempt] = useState(0);
  const seqRef = useRef(0);
  const onPagePastEndRef = useRef(onPagePastEnd);
  onPagePastEndRef.current = onPagePastEnd;

  const query = formatListQuery(params, true);
  // The state belongs to one request. Until the present one is settled, the list is loading in the same draw as its
  // address: drawn later, a control of the old page could take the focus and go away with it (rule F).
  const request = `${attempt} ${query}`;
  const [state, setState] = useState<BrandListState & { request: string }>({
    request: "",
    status: "loading",
    results: [],
    count: 0,
  });

  useEffect(() => {
    const seq = ++seqRef.current;
    const controller = new AbortController();
    const fail = () => setState({ request, status: "error", results: [], count: 0 });
    const timeLimit = setTimeout(() => {
      controller.abort();
      fail();
    }, REQUEST_TIMEOUT_MS);

    fetch(`/api/brands/${query}`, { signal: controller.signal })
      .then(async (resp) => {
        if (seq !== seqRef.current) return;
        if (resp.status === 404 && params.page > 1) {
          onPagePastEndRef.current();
          return;
        }
        if (!resp.ok) {
          fail();
          return;
        }
        const answer = readBrandAnswer(await resp.json());
        if (seq !== seqRef.current) return;
        if (answer === null) {
          fail();
          return;
        }
        setState({ request, status: answer.results.length === 0 ? "empty" : "ready", ...answer });
      })
      .catch((err: unknown) => {
        if (seq !== seqRef.current) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        fail();
      })
      .finally(() => clearTimeout(timeLimit));

    return () => {
      clearTimeout(timeLimit);
      controller.abort();
    };
  }, [request, query, params.page]);

  const retry = useCallback(() => setAttempt((a) => a + 1), []);
  const { results, count } = state;
  return { status: state.request === request ? state.status : "loading", results, count, retry };
}
