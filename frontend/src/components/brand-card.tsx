/** Brand card component rendering one brand row from `/api/brands/` (decision 420.11).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import type { BrandRow } from "../types/brand-types.ts";

export interface BrandCardProps {
  brand: BrandRow;
}

/** Render one `article.card` with rating stars, count, description, and optional top review snippet.
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */
export function BrandCard({ brand }: BrandCardProps) {
  const rated = brand.average_rating !== null;
  const fullCount = rated && brand.average_rating !== null ? Math.floor(brand.average_rating) : 0;
  const emptyCount = 5 - fullCount;
  const scoreText = rated && brand.average_rating !== null ? brand.average_rating.toFixed(1) : "Not yet rated";
  const ariaLabel = rated && brand.average_rating !== null
    ? `Rating: ${brand.average_rating.toFixed(1)} out of 5`
    : "Not yet rated";
  const reviewWord = brand.review_count === 1 ? "review" : "reviews";

  return (
    <li>
      <article className="card">
        <span className="badge">{brand.industry.name}</span>
        <h3 className="card__title">
          <a className="card__title-link" href={`/brand/${brand.slug}/`}>
            {brand.name}
          </a>
        </h3>
        <div className="stars" aria-label={ariaLabel}>
          {Array.from({ length: fullCount }, (_, idx) => (
            <span key={`f-${idx}`} className="stars__star--full" aria-hidden="true">
              &#9733;
            </span>
          ))}
          {Array.from({ length: emptyCount }, (_, idx) => (
            <span key={`e-${idx}`} className="stars__star--empty" aria-hidden="true">
              &#9734;
            </span>
          ))}
          <span className="stars__value">{scoreText}</span>
        </div>
        <div className="card__count">
          ({brand.review_count} {reviewWord})
        </div>
        <p className="card__excerpt">{brand.short_description}</p>
        {brand.top_review !== null && (
          <p className="card__snippet">
            {brand.top_review.snippet}{" "}
            <a className="card__snippet-source" href={`/review/${brand.top_review.slug}/`}>
              {brand.top_review.reviewer_name}
            </a>
          </p>
        )}
      </article>
    </li>
  );
}
