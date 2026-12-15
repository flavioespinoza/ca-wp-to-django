#!/usr/bin/env bash
# Host-side runner for issue #116 environment watermark browser acceptance tests (I116-AC3, I116-AC4, and I116-AC5).
# Cycles `web` through production, development, and preview so test-i116-watermark.mjs can verify
# production leaves no trace in HTML and non-production watermarks do not move any page heading by 1px.
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../../.." && pwd)"
cd "$REPO_ROOT"

export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-localhost,127.0.0.1,web}"
BASELINE_HOST="$REPO_ROOT/frontend/tests/acceptance/.i116-heading-baseline.json"
BASELINE_CONTAINER="/repo/frontend/tests/acceptance/.i116-heading-baseline.json"
RC=0

cleanup() {
  rm -f "$BASELINE_HOST"
  ENVIRONMENT=development docker compose --progress=plain up -d --force-recreate --wait web </dev/null >/dev/null || true
}
trap cleanup EXIT

FIXTURE=$(python3 - <<'PY'
import json
STAMP = "2026-01-01T00:00:00Z"
rows = [
    {"model": "catalog.industry", "pk": 1, "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"}},
    {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Jane Doe"}},
    {"model": "catalog.brand", "pk": 1, "fields": {"wp_post_id": 3001, "name": "Acme Insurance", "slug": "acme-insurance", "industry": 1, "body_html": "<p>Body</p>", "body_text": "Body", "short_description": "Summary", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
    {"model": "catalog.review", "pk": 1, "fields": {"wp_post_id": 4001, "brand": 1, "reviewer": 1, "title": "Great Service", "slug": "great-service", "body_html": "<p>Good review</p>", "body_text": "Good review", "rating": 5, "reviewer_name": "Jane Doe", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
]
print(json.dumps(rows))
PY
)

for env_name in production development preview; do
  echo "=== Running issue #116 watermark checks with ENVIRONMENT=$env_name ==="
  ENVIRONMENT="$env_name" docker compose --progress=plain up -d --force-recreate --wait web </dev/null >/dev/null
  if [ "$env_name" = "production" ]; then
    docker compose exec -T web python manage.py flush --noinput >/dev/null
    printf '%s' "$FIXTURE" | docker compose exec -T web python manage.py loaddata --format=json - >/dev/null
  fi
  docker compose --profile e2e run --rm -T --no-deps \
    -e EXPECTED_ENV="$env_name" \
    -e BASELINE_FILE="$BASELINE_CONTAINER" \
    playwright node --test tests/acceptance/test-i116-watermark.mjs </dev/null || RC=1
done

exit "$RC"
