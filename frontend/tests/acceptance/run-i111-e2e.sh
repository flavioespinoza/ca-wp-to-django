#!/usr/bin/env bash
# Host-side runner for the browser tests of issues #106 and #111. Compiles the stylesheet, plants the one long word
# of #106, then imports the WordPress content, which both sites show for the swap test and the page comparison.
# It empties the catalog first and leaves the imported content behind.
# See: https://github.com/flavioespinoza/ca-wp-to-django/issues/111
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-localhost,127.0.0.1,web}"
# Comparison tests against WordPress run with ENVIRONMENT=production so the watermark is absent (decision 410.18).
restore_env() {
  ENVIRONMENT="${ORIG_ENVIRONMENT:-development}" docker compose --progress=plain up -d --wait web </dev/null >/dev/null 2>&1 || true
}
ORIG_ENVIRONMENT="${ENVIRONMENT:-development}"
trap restore_env EXIT
ENVIRONMENT=production docker compose --progress=plain up -d --wait web wordpress </dev/null >/dev/null
RC=0

browser_test() {
  docker compose --profile e2e run --rm -T --no-deps playwright node --test "tests/acceptance/$1" </dev/null || RC=1
}

LONG_WORD_ROWS=$(python3 - <<'PY'
import json

STAMP = "2026-01-01T00:00:00Z"
WORD = "x" * 200
dates = {"published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}
rows = [
    ("industry", 1, {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"}),
    ("reviewer", 1, {"wp_user_id": 2001, "display_name": "Reviewer 1"}),
]
LONG = "x" * 120
brands = [(1, "Brand 01", "brand-01"), (2, "Brand 02", "brand-02"), (3, f"Brand {LONG}", "long-name")]
for pk, name, slug in brands:
    rows.append(("brand", pk, {
        "wp_post_id": 3000 + pk, "name": name, "slug": slug, "industry": 1,
        "body_html": "<p>Body</p>", "body_text": "Body", "short_description": f"Summary {pk}", **dates,
    }))
reviews = [(1, 1, "Long Word", "long-word", 5, WORD), (2, 3, f"Title {LONG}", "long-title", 4, "Body")]
for pk, brand, title, slug, rating, body in reviews:
    rows.append(("review", pk, {
        "wp_post_id": 4000 + pk, "brand": brand, "reviewer": 1, "title": title, "slug": slug, "rating": rating,
        "body_html": f"<p>{body}</p>", "body_text": body, "reviewer_name": "Reviewer 1", **dates,
    }))
print(json.dumps([{"model": f"catalog.{model}", "pk": pk, "fields": fields} for model, pk, fields in rows]))
PY
)
docker compose exec -T web python manage.py flush --noinput </dev/null >/dev/null
printf '%s' "$LONG_WORD_ROWS" | docker compose exec -T web python manage.py loaddata --format=json - >/dev/null
browser_test test-i106-card-overflow.mjs

docker compose exec -T web python manage.py flush --noinput </dev/null >/dev/null
docker compose exec -T -e WP_IMPORT_ENABLED=1 web python manage.py import_wordpress </dev/null >/dev/null
docker compose --profile frontend run --rm -T --build frontend </dev/null >/dev/null
browser_test test-i111-swap.mjs
browser_test test-i111-pages-match.mjs
browser_test test-i111-controls.mjs
browser_test test-i111-stars.mjs
exit "$RC"
