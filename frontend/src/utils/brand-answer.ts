/** Reads an answer of `GET /api/brands/`, and lets through only what the page can draw (decision 420.18).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import type { BrandRow } from "../types/brand-types.ts";

const isObject = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null;

const hasTexts = (value: unknown, ...keys: string[]) =>
  isObject(value) && keys.every((key) => typeof value[key] === "string");

/** Whether one row has every value a card shows, each of its own type. */
const isBrandRow = (row: unknown): row is BrandRow =>
  isObject(row) &&
  hasTexts(row, "name", "slug", "headquarters", "short_description") &&
  hasTexts(row.industry, "name", "slug") &&
  typeof row.review_count === "number" &&
  (row.average_rating === null ||
    (typeof row.average_rating === "number" && row.average_rating >= 0 && row.average_rating <= 5)) &&
  (row.top_review === null || hasTexts(row.top_review, "snippet", "slug", "reviewer_name"));

/** Return the count and the rows that can be drawn, or null when the answer is not a brand list.
 * A row that cannot be drawn is left out and named in the console. When no row is left of a list that has some, the
 * answer is of no use, and that is null too.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function readBrandAnswer(answer: unknown): { count: number; results: BrandRow[] } | null {
  if (!isObject(answer) || typeof answer.count !== "number" || !Array.isArray(answer.results)) return null;
  const results = answer.results.filter((row: unknown): row is BrandRow => {
    const good = isBrandRow(row);
    if (!good) console.error("A brand is left out: its row is not in the API's shape.", row);
    return good;
  });
  return results.length === 0 && answer.count > 0 ? null : { count: answer.count, results };
}
