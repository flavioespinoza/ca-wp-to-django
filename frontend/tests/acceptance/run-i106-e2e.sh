#!/usr/bin/env bash
# Host-side runner for issue #106 browser regression tests.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../../.." && pwd)"
cd "$REPO_ROOT"

export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-localhost,127.0.0.1,web}"
docker compose --progress=plain up -d --wait web </dev/null >/dev/null

PAYLOAD=$(python3 - <<'PY'
import json
STAMP = "2026-01-01T00:00:00Z"
long_word = "x" * 200
rows = [
    {"model": "catalog.industry", "pk": 1, "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"}},
    {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Reviewer 1"}},
    {"model": "catalog.brand", "pk": 1, "fields": {"wp_post_id": 3001, "name": "Brand 01", "slug": "brand-01", "industry": 1, "body_html": "<p>Body 1</p>", "body_text": "Body 1", "short_description": "Summary 1", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
    {"model": "catalog.brand", "pk": 2, "fields": {"wp_post_id": 3002, "name": "Brand 02", "slug": "brand-02", "industry": 1, "body_html": "<p>Body 2</p>", "body_text": "Body 2", "short_description": "Summary 2", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
    {"model": "catalog.review", "pk": 1, "fields": {"wp_post_id": 4001, "brand": 1, "reviewer": 1, "title": "Long Word", "slug": "long-word", "body_html": f"<p>{long_word}</p>", "body_text": long_word, "rating": 5, "reviewer_name": "Reviewer 1", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
]
print(json.dumps(rows))
PY
)

docker compose exec -T web python manage.py flush --noinput >/dev/null
printf '%s' "$PAYLOAD" | docker compose exec -T web python manage.py loaddata --format=json - >/dev/null

docker compose --profile e2e run --rm -T --no-deps playwright \
  node --test tests/acceptance/test-i106-card-overflow.mjs </dev/null
