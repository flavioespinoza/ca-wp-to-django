/** Pagination controls with Previous/Next buttons and page indicator (decision 420.12).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

export interface ListPaginationProps {
  page: number;
  totalPages: number;
  onPageChange: (nextPage: number) => void;
}

/** Render Previous, "Page N of M", and Next controls.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function ListPagination({ page, totalPages, onPageChange }: ListPaginationProps) {
  const prevDisabled = page <= 1;
  const nextDisabled = page >= totalPages;

  return (
    <nav className="pagination" aria-label="Pagination">
      <button
        type="button"
        className={prevDisabled ? "pagination__item pagination__item--disabled" : "pagination__item"}
        disabled={prevDisabled}
        onClick={() => onPageChange(page - 1)}
      >
        Previous
      </button>
      <span className="pagination__status">
        Page {page} of {totalPages}
      </span>
      <button
        type="button"
        className={nextDisabled ? "pagination__item pagination__item--disabled" : "pagination__item"}
        disabled={nextDisabled}
        onClick={() => onPageChange(page + 1)}
      >
        Next
      </button>
    </nav>
  );
}
