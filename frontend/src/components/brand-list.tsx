/** Root BrandList component coordinating URL state, fetching, controls, and focus (decisions 420.5-420.13).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#design
 */

import { useCallback, useEffect, useMemo, useRef } from "react";
import { useBrandList } from "../hooks/use-brand-list.ts";
import { useListParams } from "../hooks/use-list-params.ts";
import type { IndustryOption, OrderingValue } from "../types/brand-types.ts";
import { DEFAULT_ORDERING, PAGE_SIZE } from "../utils/list-params.ts";
import { BrandCard } from "./brand-card.tsx";
import { IndustryFilter } from "./industry-filter.tsx";
import { ListPagination } from "./list-pagination.tsx";
import { SortControl } from "./sort-control.tsx";
import { StatusMessage } from "./status-message.tsx";

const SCROLL_STORAGE_PREFIX = "brandListScroll:";

export interface BrandListProps {
  industries: IndustryOption[];
}

/** Render the BrandList filter/sort controls, live status region, results, and pagination.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#design
 */
export function BrandList({ industries }: BrandListProps) {
  const allowedIndustries = useMemo(() => new Set(industries.map((i) => i.slug)), [industries]);
  const headingRef = useRef<HTMLHeadingElement>(null);

  // Back and Forward redraw the results and the paging. A control in there that holds the focus goes away, or turns
  // inert, and would drop the focus on the page body (rule F).
  const handleHistoryMove = useCallback(() => {
    if (document.activeElement?.closest(".brand-list__results, .pagination")) headingRef.current?.focus();
  }, []);

  const { params, updateParams } = useListParams(allowedIndustries, handleHistoryMove);

  const handlePagePastEnd = useCallback(() => {
    updateParams({ ...params, page: 1 }, true);
  }, [params, updateParams]);

  const { status, results, count, retry } = useBrandList(params, handlePagePastEnd);
  const restoredScrollRef = useRef(false);

  useEffect(() => {
    const saveScroll = () => {
      try {
        const key = `${SCROLL_STORAGE_PREFIX}${window.location.href}`;
        if (window.scrollY > 0) {
          sessionStorage.setItem(key, String(window.scrollY));
        } else {
          sessionStorage.removeItem(key);
        }
      } catch {
        // Ignore storage errors in restricted contexts.
      }
    };
    window.addEventListener("pagehide", saveScroll);
    return () => window.removeEventListener("pagehide", saveScroll);
  }, []);

  useEffect(() => {
    if (restoredScrollRef.current || status !== "ready") return;
    restoredScrollRef.current = true;
    const navEntry = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming | undefined;
    if (navEntry?.type !== "back_forward") return;
    try {
      const key = `${SCROLL_STORAGE_PREFIX}${window.location.href}`;
      const saved = sessionStorage.getItem(key);
      if (saved === null) return;
      sessionStorage.removeItem(key);
      const y = Number(saved);
      if (Number.isFinite(y) && y > 0) {
        requestAnimationFrame(() => window.scrollTo(0, y));
      }
    } catch {
      // Ignore storage errors in restricted contexts.
    }
  }, [status]);

  const handleToggleIndustry = (slug: string) => {
    const nextIndustries = params.industries.includes(slug)
      ? params.industries.filter((s) => s !== slug)
      : [...params.industries, slug];
    updateParams({ ...params, industries: nextIndustries, page: 1 });
  };

  const handleSortChange = (ordering: OrderingValue) => {
    updateParams({ ...params, ordering, page: 1 });
  };

  const handleClearFilters = () => {
    updateParams({ industries: [], ordering: DEFAULT_ORDERING, page: 1 });
    headingRef.current?.focus();
  };

  const handleRetry = () => {
    retry();
    headingRef.current?.focus();
  };

  const handlePageChange = (nextPage: number) => {
    updateParams({ ...params, page: nextPage });
    headingRef.current?.focus();
  };

  const hasStaleResults = status === "loading" && results.length > 0;
  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE));
  const statusText =
    status === "ready"
      ? count === 1 && results.length === 1
        ? "1 brand"
        : `${results.length} of ${count} brands`
      : status === "empty"
        ? "0 brands"
        : "";

  return (
    <>
      <form className="brand-list__controls" onSubmit={(e) => e.preventDefault()}>
        <IndustryFilter
          industries={industries}
          selected={params.industries}
          onToggle={handleToggleIndustry}
        />
        <SortControl value={params.ordering} onChange={handleSortChange} />
      </form>

      <div className="section-header">
        <h2 ref={headingRef} id="brand-list-heading" tabIndex={-1} className="brand-list__heading">
          Results
        </h2>
        <p className="brand-list__status" role="status" aria-live="polite">
          {status === "error" ? (
            <span className="visually-hidden">Could not load brands.</span>
          ) : (
            statusText
          )}
        </p>
      </div>

      <section
        className="brand-list__results"
        aria-labelledby="brand-list-heading"
        aria-busy={status === "loading" ? "true" : "false"}
      >
        {status === "loading" && !hasStaleResults && (
          <StatusMessage variant="loading" message="Loading brands" />
        )}
        {status === "empty" && (
          <StatusMessage
            variant="empty"
            message="No brands match these filters."
            actionLabel="Clear filters"
            onAction={handleClearFilters}
          />
        )}
        {status === "error" && (
          <StatusMessage
            variant="error"
            message="Could not load brands."
            actionLabel="Retry"
            onAction={handleRetry}
          />
        )}
        {(status === "ready" || hasStaleResults) && (
          <ul className={hasStaleResults ? "grid grid--list brand-list__grid--loading" : "grid grid--list"} inert={hasStaleResults}>
            {results.map((brand) => (
              <BrandCard key={brand.slug} brand={brand} />
            ))}
          </ul>
        )}
      </section>

      {status === "ready" && (
        <ListPagination page={params.page} totalPages={totalPages} onPageChange={handlePageChange} />
      )}
    </>
  );
}
