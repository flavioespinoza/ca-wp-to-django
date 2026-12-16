"""Acceptance tests for issue #139 on `GET /api/brands/`: `headquarters` field and query count (I139-AC1, I139-AC2).

Each test empties the catalog with `manage.py flush` and plants its rows with
`manage.py loaddata --format=json -` inside the `web` container (decision 200.14).
For I139-AC1 the endpoint is read over HTTP; for I139-AC2 query count is measured
inside the `web` container with `django.test.utils.CaptureQueriesContext` around
`django.test.Client().get("/api/brands/", HTTP_HOST="localhost")` so N+1 per-brand
queries are caught without importing app modules on the test runner side.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#acceptance-criteria
"""

import json
import subprocess
from pathlib import Path

from test_i26_module_200 import (
    ROW_KEYS,
    base_rows,
    brand,
    only_row,
    plant,
    rated,
    read_list,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


def _with_headquarters(row, city):
    """Return a copy of a brand fixture row with `headquarters` set.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
    """
    updated = dict(row)
    updated["fields"] = {**row["fields"], "headquarters": city}
    return updated


def _measure_list_queries():
    """Run `GET /api/brands/` inside `web` under `CaptureQueriesContext` and return `(query_count, payload)`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    probe = "\n".join(
        [
            "import json, os, django",
            'os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")',
            "django.setup()",
            "from django.db import connection",
            "from django.test import Client",
            "from django.test.utils import CaptureQueriesContext",
            "client = Client()",
            "with CaptureQueriesContext(connection) as ctx:",
            '    resp = client.get("/api/brands/", HTTP_HOST="localhost")',
            "assert resp.status_code == 200, resp.status_code",
            'print(json.dumps({"queries": len(ctx), "payload": resp.json()}))',
        ]
    )
    done = subprocess.run(
        ["docker", "compose", "exec", "-T", "web", "python", "-c", probe],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, f"query probe failed: {done.stderr[-800:]}"
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_i139_ac1_brand_list_carries_headquarters_and_empty_string():
    """I139-AC1: `GET /api/brands/` returns `headquarters` as stored text or `""` when empty, with no other key changed.

    Planted fault: `headquarters` is omitted from the brand serializer or returned as null instead of an empty string.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#acceptance-criteria
    """
    b1 = _with_headquarters(brand(1), "Hartford, CT")
    b2 = _with_headquarters(brand(2), "")
    plant(base_rows() + [b1, b2] + rated(1, [5], 1) + rated(2, [4], 2))

    body = read_list().json()
    assert body["count"] == 2, body
    by_slug = {row["slug"]: row for row in body["results"]}
    assert set(by_slug) == {"brand-01", "brand-02"}, by_slug

    row1 = by_slug["brand-01"]
    row2 = by_slug["brand-02"]
    assert row1["headquarters"] == "Hartford, CT", row1
    assert row2["headquarters"] == "", row2
    assert isinstance(row2["headquarters"], str), row2

    for row, pk, avg in ((row1, 1, 5.0), (row2, 2, 4.0)):
        keys = set(row)
        assert ROW_KEYS <= keys, f"missing keys: {sorted(ROW_KEYS - keys)}"
        assert keys - ROW_KEYS <= {"top_review"}, f"extra keys: {sorted(keys - ROW_KEYS - {'top_review'})}"
        assert row["name"] == f"Brand {pk:02d}", row
        assert row["industry"] == {"name": "Insurance", "slug": "insurance"}, row
        assert row["average_rating"] == avg, row
        assert row["review_count"] == 1, row
        assert row["short_description"] == f"Brand {pk:02d} short description.", row


def test_i139_ac2_headquarters_adds_no_per_brand_sql_query():
    """I139-AC2: reading `headquarters` on five brands with reviews executes no extra per-brand SQL query.

    Planted fault: the serializer issues an extra database query per brand to read `headquarters`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#acceptance-criteria
    """
    plant(base_rows() + [_with_headquarters(brand(1), "Hartford, CT")] + rated(1, [5], 1))
    one = _measure_list_queries()
    row_one = only_row(type("R", (), {"json": staticmethod(lambda: one["payload"])})())
    assert "headquarters" in row_one, f"headquarters missing from API row: {row_one}"

    five_brands = [_with_headquarters(brand(pk), f"City {pk}") for pk in range(1, 6)]
    five_reviews = [r for pk in range(1, 6) for r in rated(pk, [5], pk)]
    plant(base_rows() + five_brands + five_reviews)
    five = _measure_list_queries()

    assert len(five["payload"]["results"]) == 5, five["payload"]
    assert all("headquarters" in r for r in five["payload"]["results"]), five["payload"]["results"]
    assert five["queries"] == one["queries"], (
        f"query count grew with brand count (1 brand={one['queries']}, 5 brands={five['queries']})"
    )
    assert five["queries"] <= 3, f"expected <= 3 queries for brand list, got {five['queries']}"
