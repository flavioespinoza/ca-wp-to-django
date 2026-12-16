/** Root BrandList component coordinating URL state, fetching, controls, and focus (decisions 420.5-420.13).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#design
 */

import { useCallback, useMemo, useRef } from "react";
import { useBrandList } from "../hooks/use-brand-list.ts";
import { useListParams } from "../hooks/use-list-params.ts";
import type { IndustryOption, OrderingValue } from "../types/brand-types.ts";
import { DEFAULT_ORDERING, PAGE_SIZE } from "../utils/list-params.ts";
import { BrandCard } from "./brand-card.tsx";
import { IndustryFilter } from "./industry-filter.tsx";
import { ListPagination } from "./list-pagination.tsx";
import { SortControl } from "./sort-control.tsx";
import { StatusMessage } from "./status-message.tsx";

export interface BrandListProps {
  industries: IndustryOption[];
}

/** Render the BrandList filter/sort controls, live status region, results, and pagination.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#design
 */
export function BrandList({ industries }: BrandListProps) {
  const allowedIndustries = useMemo(() => new Set(industries.map((i) => i.slug)), [industries]);
  const { params, updateParams } = useListParams(allowedIndustries);
  const headingRef = useRef<HTMLHeadingElement>(null);

  const handlePagePastEnd = useCallback(() => {
    updateParams({ ...params, page: 1 }, true);
  }, [params, updateParams]);

  const { status, results, count, retry } = useBrandList(params, handlePagePastEnd);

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

  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE));
  const statusText =
    status === "ready"
      ? `${results.length} of ${count} brands`
      : status === "empty"
        ? "0 of 0 brands"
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
        {status === "loading" && (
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
        {status === "ready" && (
          <ul className="grid grid--list">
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
