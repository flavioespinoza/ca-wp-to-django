/** Sort select control for the BrandList component (decision 420.10).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import type { OrderingValue } from "../types/brand-types.ts";

export interface SortControlProps {
  value: OrderingValue;
  onChange: (next: OrderingValue) => void;
}

/** Render the labelled native select for API ordering.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function SortControl({ value, onChange }: SortControlProps) {
  return (
    <label className="sort-control__label">
      <span>Sort by</span>
      <select
        className="sort-control"
        value={value}
        onChange={(e) => onChange(e.target.value as OrderingValue)}
      >
        <option value="-average_rating">Best rated</option>
        <option value="average_rating">Lowest rated</option>
        <option value="-review_count">Most reviews</option>
        <option value="review_count">Fewest reviews</option>
      </select>
    </label>
  );
}
