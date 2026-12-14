/** Industry checkbox filter group (decision 420.9, Rule E, Rule G).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import type { IndustryOption } from "../types/brand-types.ts";

export interface IndustryFilterProps {
  industries: IndustryOption[];
  selected: string[];
  onToggle: (slug: string) => void;
}

/** Render a native fieldset of labelled checkboxes for industry filtering.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function IndustryFilter({ industries, selected, onToggle }: IndustryFilterProps) {
  return (
    <fieldset className="filter-group">
      <legend className="filter-group__legend">Industry</legend>
      {industries.map((ind) => (
        <label key={ind.slug} className="filter-group__option">
          <input
            type="checkbox"
            checked={selected.includes(ind.slug)}
            onChange={() => onToggle(ind.slug)}
          />
          <span>{ind.name}</span>
        </label>
      ))}
    </fieldset>
  );
}
