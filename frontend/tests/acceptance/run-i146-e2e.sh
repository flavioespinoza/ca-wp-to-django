#!/usr/bin/env bash
# Host-side runner for issue #146 not-found band and watermark opacity acceptance tests (I146-AC1, I146-AC2, and I146-AC3).
# Cycles `web` through production, development, and preview so test-i146-not-found-band.mjs can verify
# the full-width top band in every environment, watermark fit, and 0.12 opacity in non-production.
# See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#acceptance-criteria
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../../.." && pwd)"
cd "$REPO_ROOT"

export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-localhost,127.0.0.1,web}"
RC=0

cleanup() {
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
  echo "=== Running issue #146 not-found band checks with ENVIRONMENT=$env_name ==="
  ENVIRONMENT="$env_name" docker compose --progress=plain up -d --force-recreate --wait web </dev/null >/dev/null
  if [ "$env_name" = "production" ]; then
    docker compose exec -T web python manage.py flush --noinput >/dev/null
    printf '%s' "$FIXTURE" | docker compose exec -T web python manage.py loaddata --format=json - >/dev/null
  fi
  docker compose --profile e2e run --rm -T --no-deps \
    -e EXPECTED_ENV="$env_name" \
    playwright node --test tests/acceptance/test-i146-not-found-band.mjs </dev/null || RC=1
done

exit "$RC"
