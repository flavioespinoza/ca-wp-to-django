#!/usr/bin/env bash
# Host-side runner for module 420 browser acceptance tests (issue #29, decision 420.15).
# Plants each fixture group via `docker compose exec -T web python manage.py` and runs
# `node --test` inside the pinned `playwright` container on the compose network.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../../.." && pwd)"
cd "$REPO_ROOT"

export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-localhost,127.0.0.1,web}"
docker compose --progress=plain up -d --wait web </dev/null >/dev/null
RC=0

plant() {
  local json="$1"
  docker compose exec -T web python manage.py flush --noinput >/dev/null
  printf '%s' "$json" | docker compose exec -T web python manage.py loaddata --format=json - >/dev/null
}

run_group() {
  local group="$1"
  echo "=== Running module 420 fixture group: $group ==="
  docker compose --profile e2e run --rm -T --no-deps -e FIXTURE_GROUP="$group" playwright \
    node --test tests/acceptance/test-i29-module-420.mjs </dev/null || RC=1
}

run_file() {
  local file="$1"
  echo "=== Running browser test file: $file ==="
  docker compose --profile e2e run --rm -T --no-deps playwright node --test "tests/acceptance/$file" </dev/null || RC=1
}

STAMP="2026-01-01T00:00:00Z"

# g1: 1 rated brand (with 30-word review) + 1 unrated brand
G1=$(python3 - <<'PY'
import json
STAMP = "2026-01-01T00:00:00Z"
words = " ".join(f"word{i}" for i in range(1, 31))
rows = [
    {"model": "catalog.industry", "pk": 1, "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"}},
    {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Reviewer 1"}},
    {"model": "catalog.brand", "pk": 1, "fields": {"wp_post_id": 3001, "name": "Brand 01", "slug": "brand-01", "industry": 1, "body_html": "<p>Body 1</p>", "body_text": "Body 1", "short_description": "Summary 1", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
    {"model": "catalog.brand", "pk": 2, "fields": {"wp_post_id": 3002, "name": "Brand 02", "slug": "brand-02", "industry": 1, "body_html": "<p>Body 2</p>", "body_text": "Body 2", "short_description": "Summary 2", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
    {"model": "catalog.review", "pk": 1, "fields": {"wp_post_id": 4001, "brand": 1, "reviewer": 1, "title": "Review 01", "slug": "review-01", "body_html": f"<p>{words}</p>", "body_text": words, "rating": 5, "reviewer_name": "Reviewer 1", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
]
print(json.dumps(rows))
PY
)
plant "$G1"
run_group g1

# g2: 3 industries (insurance, telecom, finance), 3 brands (2 insurance, 1 finance, 0 telecom)
G2=$(python3 - <<'PY'
import json
STAMP = "2026-01-01T00:00:00Z"
rows = [
    {"model": "catalog.industry", "pk": 1, "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"}},
    {"model": "catalog.industry", "pk": 2, "fields": {"wp_term_id": 1002, "name": "Telecom", "slug": "telecom"}},
    {"model": "catalog.industry", "pk": 3, "fields": {"wp_term_id": 1003, "name": "Finance", "slug": "finance"}},
    {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Reviewer 1"}},
]
for pk, ind in [(1, 1), (2, 1), (3, 3)]:
    rows.append({"model": "catalog.brand", "pk": pk, "fields": {"wp_post_id": 3000 + pk, "name": f"Brand {pk:02d}", "slug": f"brand-{pk:02d}", "industry": ind, "body_html": "<p>Body</p>", "body_text": "Body", "short_description": f"Summary {pk}", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}})
    rows.append({"model": "catalog.review", "pk": pk, "fields": {"wp_post_id": 4000 + pk, "brand": pk, "reviewer": 1, "title": f"Review {pk:02d}", "slug": f"review-{pk:02d}", "body_html": "<p>Good</p>", "body_text": "Good", "rating": 6 - pk, "reviewer_name": "Reviewer 1", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}})
print(json.dumps(rows))
PY
)
plant "$G2"
run_group g2

# g3: 13 brands; Brand 01-12 rated 5 (1 review), Brand 13 rated 1 (5 reviews)
G3=$(python3 - <<'PY'
import json
STAMP = "2026-01-01T00:00:00Z"
rows = [
    {"model": "catalog.industry", "pk": 1, "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"}},
    {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Reviewer 1"}},
]
rpk = 1
for pk in range(1, 14):
    rows.append({"model": "catalog.brand", "pk": pk, "fields": {"wp_post_id": 3000 + pk, "name": f"Brand {pk:02d}", "slug": f"brand-{pk:02d}", "industry": 1, "body_html": "<p>Body</p>", "body_text": "Body", "short_description": f"Summary {pk}", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}})
    cnt, rat = (5, 1) if pk == 13 else (1, 5)
    for _ in range(cnt):
        rows.append({"model": "catalog.review", "pk": rpk, "fields": {"wp_post_id": 4000 + rpk, "brand": pk, "reviewer": 1, "title": f"Review {rpk:02d}", "slug": f"review-{rpk:02d}", "body_html": "<p>Good</p>", "body_text": "Good", "rating": rat, "reviewer_name": "Reviewer 1", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}})
        rpk += 1
print(json.dumps(rows))
PY
)
plant "$G3"
run_group g3

# g4: 13 telecom brands
G4=$(python3 - <<'PY'
import json
STAMP = "2026-01-01T00:00:00Z"
rows = [
    {"model": "catalog.industry", "pk": 1, "fields": {"wp_term_id": 1001, "name": "Telecom", "slug": "telecom"}},
    {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Reviewer 1"}},
]
for pk in range(1, 14):
    rows.append({"model": "catalog.brand", "pk": pk, "fields": {"wp_post_id": 3000 + pk, "name": f"Telecom {pk:02d}", "slug": f"telecom-{pk:02d}", "industry": 1, "body_html": "<p>Body</p>", "body_text": "Body", "short_description": f"Summary {pk}", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}})
    rows.append({"model": "catalog.review", "pk": pk, "fields": {"wp_post_id": 4000 + pk, "brand": pk, "reviewer": 1, "title": f"Review {pk:02d}", "slug": f"review-{pk:02d}", "body_html": "<p>Good</p>", "body_text": "Good", "rating": 4, "reviewer_name": "Reviewer 1", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}})
print(json.dumps(rows))
PY
)
plant "$G4"
run_group g4

# g5 (issue #117, keyboard focus): industries Insurance and Telecom, three Insurance brands with one review each;
# Telecom has no brand, so checking it gives the empty state.
G5=$(python3 - <<'PY'
import json
STAMP = "2026-01-01T00:00:00Z"
rows = [
    {"model": "catalog.industry", "pk": 1, "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"}},
    {"model": "catalog.industry", "pk": 2, "fields": {"wp_term_id": 1002, "name": "Telecom", "slug": "telecom"}},
    {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Reviewer 1"}},
]
for pk in (1, 2, 3):
    rows.append({"model": "catalog.brand", "pk": pk, "fields": {"wp_post_id": 3000 + pk, "name": f"Brand {pk:02d}", "slug": f"brand-{pk:02d}", "industry": 1, "body_html": "<p>Body</p>", "body_text": "Body", "short_description": f"Summary {pk}", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}})
    rows.append({"model": "catalog.review", "pk": pk, "fields": {"wp_post_id": 4000 + pk, "brand": pk, "reviewer": 1, "title": f"Review {pk:02d}", "slug": f"review-{pk:02d}", "body_html": "<p>Good</p>", "body_text": "Good", "rating": 5, "reviewer_name": "Reviewer 1", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}})
print(json.dumps(rows))
PY
)
plant "$G5"
run_file test-i117-focus-and-error.mjs

# g6 (issue #118, brand list feel): 2 industries (Insurance with 12 brands, Finance with 1 brand = 13 total),
# each brand with a top review by "Jane Doe" so all 5 I118 browser criteria can run against one fixture.
G6=$(python3 - <<'PY'
import json
STAMP = "2026-01-01T00:00:00Z"
rows = [
    {"model": "catalog.industry", "pk": 1, "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"}},
    {"model": "catalog.industry", "pk": 2, "fields": {"wp_term_id": 1002, "name": "Finance", "slug": "finance"}},
    {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Jane Doe"}},
]
for pk in range(1, 14):
    ind = 1 if pk <= 12 else 2
    rows.append({
        "model": "catalog.brand",
        "pk": pk,
        "fields": {
            "wp_post_id": 3000 + pk,
            "name": f"Brand {pk:02d}",
            "slug": f"brand-{pk:02d}",
            "industry": ind,
            "body_html": f"<p>Body {pk:02d}</p>",
            "body_text": f"Body {pk:02d}",
            "short_description": f"Summary {pk:02d}",
            "published_at": STAMP,
            "created_at": STAMP,
            "updated_at": STAMP,
        },
    })
    rows.append({
        "model": "catalog.review",
        "pk": pk,
        "fields": {
            "wp_post_id": 4000 + pk,
            "brand": pk,
            "reviewer": 1,
            "title": f"Review {pk:02d}",
            "slug": f"review-{pk:02d}",
            "body_html": f"<p>Helpful review body for brand {pk:02d}.</p>",
            "body_text": f"Helpful review body for brand {pk:02d}.",
            "rating": 5,
            "reviewer_name": "Jane Doe",
            "published_at": STAMP,
            "created_at": STAMP,
            "updated_at": STAMP,
        },
    })
print(json.dumps(rows))
PY
)
plant "$G6"
run_file test-i118-brand-list-feel.mjs

# The same rows serve issue #184: a request that never answers, and focus after Back and Forward.
run_file test-i184-no-answer-and-back.mjs
run_file test-i184-malformed-answers.mjs
run_file test-i184-non-latin-industry.mjs

# g7 (issue #139, city on brand card): two brands in one list—Brand 01 with headquarters "Hartford, CT" and Brand 02 with "".
G7=$(python3 - <<'PY'
import json
STAMP = "2026-01-01T00:00:00Z"
rows = [
    {"model": "catalog.industry", "pk": 1, "fields": {"wp_term_id": 1001, "name": "Insurance", "slug": "insurance"}},
    {"model": "catalog.reviewer", "pk": 1, "fields": {"wp_user_id": 2001, "display_name": "Jane Doe"}},
    {"model": "catalog.brand", "pk": 1, "fields": {"wp_post_id": 3001, "name": "Brand 01", "slug": "brand-01", "industry": 1, "headquarters": "Hartford, CT", "body_html": "<p>Body 1</p>", "body_text": "Body 1", "short_description": "Summary 1", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
    {"model": "catalog.brand", "pk": 2, "fields": {"wp_post_id": 3002, "name": "Brand 02", "slug": "brand-02", "industry": 1, "headquarters": "", "body_html": "<p>Body 2</p>", "body_text": "Body 2", "short_description": "Summary 2", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
    {"model": "catalog.review", "pk": 1, "fields": {"wp_post_id": 4001, "brand": 1, "reviewer": 1, "title": "Review 01", "slug": "review-01", "body_html": "<p>Great</p>", "body_text": "Great", "rating": 5, "reviewer_name": "Jane Doe", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
    {"model": "catalog.review", "pk": 2, "fields": {"wp_post_id": 4002, "brand": 2, "reviewer": 1, "title": "Review 02", "slug": "review-02", "body_html": "<p>Good</p>", "body_text": "Good", "rating": 4, "reviewer_name": "Jane Doe", "published_at": STAMP, "created_at": STAMP, "updated_at": STAMP}},
]
print(json.dumps(rows))
PY
)
plant "$G7"
run_file test-i139-city-on-card.mjs
exit "$RC"
