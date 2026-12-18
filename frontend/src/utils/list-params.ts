/** Pure URL parameter parsing, cleaning, and serialization helpers (decisions 420.5, 420.6).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import type { ListParams, OrderingValue } from "../types/brand-types.ts";

export const DEFAULT_ORDERING: OrderingValue = "-average_rating";
export const PAGE_SIZE = 12;

const ALLOWED_ORDERINGS = new Set<string>([
  "-average_rating",
  "average_rating",
  "-review_count",
  "review_count",
]);

/** Write a word as WordPress stores it in a slug: each non-Latin letter as its UTF-8 bytes, `%` and lower case hex. */
const wordPressSlug = (word: string) =>
  word.replace(/[^\x00-\x7f]+/g, (letters) => encodeURIComponent(letters).toLowerCase());

/** Parse and sanitize URL search params against known industry slugs.
 * Defaults are omitted on write; invalid values are dropped without error.
 * An industry may be given by its stored slug or by the plain non-Latin word the slug stands for.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function parseListParams(
  search: string,
  allowedIndustries: ReadonlySet<string>,
): { params: ListParams; dirty: boolean } {
  const raw = new URLSearchParams(search);
  let dirty = false;

  const industries: string[] = [];
  const seen = new Set<string>();
  for (const given of raw.getAll("industry")) {
    const val = allowedIndustries.has(given) ? given : wordPressSlug(given);
    if (!allowedIndustries.has(val)) {
      dirty = true;
      continue;
    }
    if (!seen.has(val)) {
      seen.add(val);
      industries.push(val);
    }
  }

  const rawOrdering = raw.get("ordering");
  let ordering: OrderingValue = DEFAULT_ORDERING;
  if (rawOrdering !== null) {
    if (ALLOWED_ORDERINGS.has(rawOrdering)) {
      ordering = rawOrdering as OrderingValue;
      if (ordering === DEFAULT_ORDERING) {
        dirty = true;
      }
    } else {
      dirty = true;
    }
  }

  const rawPage = raw.get("page");
  let page = 1;
  if (rawPage !== null) {
    if (/^[1-9]\d*$/.test(rawPage)) {
      page = Number(rawPage);
      if (page === 1) {
        dirty = true;
      }
    } else {
      dirty = true;
    }
  }

  return { params: { industries, ordering, page }, dirty };
}

/** Build a query string from `ListParams`, omitting default `ordering` and `page=1`.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function formatListQuery(params: ListParams, includeDefaultsForApi = false): string {
  const sp = new URLSearchParams();
  for (const ind of params.industries) {
    sp.append("industry", ind);
  }
  if (includeDefaultsForApi || params.ordering !== DEFAULT_ORDERING) {
    sp.set("ordering", params.ordering);
  }
  if (includeDefaultsForApi || params.page > 1) {
    sp.set("page", String(params.page));
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}
