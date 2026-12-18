/** Brand card component rendering one brand row from `/api/brands/` (decision 420.11).
 * See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--420-brandlist-component.md#decisions
 */

import type { BrandRow } from "../types/brand-types.ts";

export interface BrandCardProps {
  brand: BrandRow;
}

/** Render one `article.card` with the theme's markup, the review count, the headquarters when set, and the top review when there is one.
 * The badge sits in a wrapper because `.card` is a column: placed straight inside it, a badge is as wide as the card.
 * A review stored with no reviewer name is linked as Anonymous, because a link needs words.
 * The rating's label already holds its number, so the number on screen is hidden from a screen reader.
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
    <li className="grid__item">
      <article className="card">
        <div>
          <span className="badge">{brand.industry.name}</span>
        </div>
        <h3>
          <a href={`/brand/${brand.slug}/`}>{brand.name}</a>
        </h3>
        <div>
          <span className="stars" role="img" aria-label={ariaLabel}>
            {Array.from({ length: fullCount }, (_, idx) => (
              <span key={`f-${idx}`} className="star-full" aria-hidden="true">
                &#9733;
              </span>
            ))}
            {Array.from({ length: emptyCount }, (_, idx) => (
              <span key={`e-${idx}`} className="star-empty" aria-hidden="true">
                &#9734;
              </span>
            ))}
            <span className="rating-value" aria-hidden="true">{scoreText}</span>
          </span>{" "}
          <span className="meta card__count">
            ({brand.review_count}
            <span className="visually-hidden"> {reviewWord}</span>)
          </span>
        </div>
        {brand.headquarters && <p className="meta">{brand.headquarters}</p>}
        <p className="excerpt">{brand.short_description}</p>
        {brand.top_review !== null && (
          <p className="card__snippet">
            &ldquo;{brand.top_review.snippet}&rdquo; &mdash; Review by{" "}
            <a className="card__snippet-source" href={`/review/${brand.top_review.slug}/`}>
              {brand.top_review.reviewer_name.trim() || "Anonymous"}
            </a>
          </p>
        )}
      </article>
    </li>
  );
}
