#!/usr/bin/env bash
# Host-side runner for the browser tests of issue #186, item G: a script stored in a text field does not run on any page.
# Plants one industry, two brands, and one review whose text fields hold scripts (rows from i186-support.mjs), then runs
# test-i186-script-in-the-data.mjs in the pinned `playwright` container on the compose network. It empties the catalog
# first and leaves the planted rows behind, in the stack it runs against only.
# See: https://github.com/flavioespinoza/ca-wp-to-django/issues/186
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../../.." && pwd)"
cd "$REPO_ROOT"

export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-localhost,127.0.0.1,web}"
docker compose --progress=plain up -d --wait web </dev/null >/dev/null

FIXTURE=$(node frontend/tests/acceptance/i186-support.mjs)
docker compose exec -T web python manage.py flush --noinput </dev/null >/dev/null
printf '%s' "$FIXTURE" | docker compose exec -T web python manage.py loaddata --format=json - >/dev/null

echo "=== Running issue #186 script-in-the-data browser checks ==="
docker compose --profile e2e run --rm -T --no-deps playwright node --test tests/acceptance/test-i186-script-in-the-data.mjs </dev/null
