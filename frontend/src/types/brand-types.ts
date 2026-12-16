/** Type definitions for the BrandList component and `/api/brands/` responses.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#rules
 */

/** Industry option written into `/brand/` by Django. */
export interface IndustryOption {
  slug: string;
  name: string;
}

/** Top review snippet attached to a brand row, or null when unrated. */
export interface TopReview {
  title: string;
  snippet: string;
  rating: number;
  reviewer_name: string;
  published_at: string;
  slug: string;
}

/** One brand item returned by `GET /api/brands/`. */
export interface BrandRow {
  name: string;
  slug: string;
  industry: IndustryOption;
  average_rating: number | null;
  review_count: number;
  headquarters: string;
  short_description: string;
  top_review: TopReview | null;
}

/** Paginated envelope returned by `GET /api/brands/`. */
export interface BrandListResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: BrandRow[];
}

/** Allowed sort values matching the API's `ordering` parameter. */
export type OrderingValue = "-average_rating" | "average_rating" | "-review_count" | "review_count";

/** Normalized URL state for the BrandList component. */
export interface ListParams {
  industries: string[];
  ordering: OrderingValue;
  page: number;
}

/** Request lifecycle status for `useBrandList`. */
export type FetchStatus = "loading" | "empty" | "error" | "ready";
