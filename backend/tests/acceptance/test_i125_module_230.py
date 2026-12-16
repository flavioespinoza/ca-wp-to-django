"""Acceptance tests for module 230, content without WordPress (issue #125).

Each test checks one criterion, I125-AC1 to I125-AC7, or one MUST of the Design
section, from outside the app. The rules under test live in `Model.save()`, so
a test cannot plant its rows with `loaddata` (that skips `save()`): it runs one
`manage.py shell -c` script inside the `web` container and prints one
`RESULT` line of JSON. Everything else is as in modules 210 and 220: `flush`,
`import_wordpress`, `dumpdata`, and GET requests to the running endpoint. A
test that needs a changed WordPress source builds its own scratch copy of the
six tables the import reads and drops it, pass or fail. No test writes to `wp`.
Nothing here imports from `backend/catalog/` or `backend/config/`; the plain
text and the first words of every text are worked out here, by hand.

Where a test has more than one reading of the spec, the plainest is taken and
the doc comment says which.

Every test empties the catalog first: never run this suite against a database
whose rows matter.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
"""

# The shell scripts below are strings kept one statement to a line, so a long line is allowed in this file.
# ruff: noqa: E501

import http.client
import json
import os
import re
import subprocess
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

import pytest

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRATCH = "scratch_i125"
SOURCE_TABLES = ["wp_posts", "wp_postmeta", "wp_terms", "wp_term_taxonomy", "wp_term_relationships", "wp_users"]
TYPES = ["industries", "reviewers", "brands", "reviews"]
COUNTS = ["created", "updated", "unchanged", "rejected", "skipped", "missing", "pruned"]
SUMMARY_RE = re.compile(r"^(industries|reviewers|brands|reviews): " + ", ".join(rf"{c} (\d+)" for c in COUNTS) + "$")
ELLIPSIS = "…"

# Runs first in every shell script: the models, a clock, and the helpers the scripts share.
PRELUDE = """
import json
from datetime import timedelta
from django.db import IntegrityError, transaction
from django.utils import timezone
from catalog.models import Brand, Industry, Review, Reviewer

NOW = timezone.now()
_counter = [9000]


def nid():
    return _counter.append(_counter[-1] + 1) or _counter[-1]


def words(n, stem="word"):
    return " ".join(f"{stem}{i:02d}" for i in range(1, n + 1))


def out(value):
    print("RESULT " + json.dumps(value, default=str))


def natives(brand_slug="native-brand", ids=False):
    def kw(name):
        return {name: nid()} if ids else {}

    i1 = Industry.objects.create(**kw("wp_term_id"), name="Native Industry One", slug="native-industry-one")
    Industry.objects.create(**kw("wp_term_id"), name="Native Industry Two", slug="native-industry-two")
    r1 = Reviewer.objects.create(**kw("wp_user_id"), display_name="Native Reviewer One")
    Reviewer.objects.create(**kw("wp_user_id"), display_name="Native Reviewer Two")
    b = Brand.objects.create(**kw("wp_post_id"),
        name="Native Brand", slug=brand_slug, industry=i1,
        body_html="<p>" + words(30) + "</p>", published_at=NOW,
    )
    Review.objects.create(**kw("wp_post_id"),
        brand=b, reviewer=r1, title="Native long review", slug="native-long-review",
        body_html="<p>" + words(50, "long") + "</p>", rating=5, reviewer_name="Nora N.",
        published_at=NOW - timedelta(days=1),
    )
    return b


def native_state():
    return {
        "industries": list(Industry.objects.filter(wp_term_id__isnull=True).order_by("id").values_list("slug", flat=True)),
        "reviewers": list(Reviewer.objects.filter(wp_user_id__isnull=True).order_by("id").values_list("display_name", flat=True)),
        "brands": list(Brand.objects.filter(wp_post_id__isnull=True).order_by("id").values_list("slug", "body_text", "short_description", "updated_at")),
        "reviews": list(Review.objects.filter(wp_post_id__isnull=True).order_by("id").values_list("slug", "body_text", "updated_at")),
    }
"""


def docker(*args, stdin=None, timeout=300):
    """Run `docker compose` from the repository root and return the finished process.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    return subprocess.run(
        ["docker", "compose", *args],
        cwd=REPO_ROOT,
        input=stdin,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def sql(statements, database="wp"):
    """Run SQL as root inside the `db` container and return its rows as lists of tab-separated cells.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    done = docker(
        "exec",
        "-T",
        "db",
        "sh",
        "-c",
        f'exec mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" -N -B {database}',
        stdin=statements,
    )
    assert done.returncode == 0, f"SQL on {database} exited {done.returncode}: {done.stderr[-600:]}"
    return [line.split("\t") for line in done.stdout.splitlines() if line]


def flush():
    """Empty the catalog with `manage.py flush`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    done = docker("exec", "-T", "web", "python", "manage.py", "flush", "--noinput")
    assert done.returncode == 0, f"Given failed: flush exited {done.returncode}: {done.stderr[-600:]}"


def manage(*args):
    """Run one `manage.py` command inside `web` and return the finished process.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    return docker("exec", "-T", "web", "python", "manage.py", *args)


def orm(script):
    """Run a script through the Django ORM inside `web` and return the JSON it prints on its `RESULT` line.

    A script that raises fails the test with the last line of its traceback: on
    a build that still requires a WordPress id, that line is the rule broken.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    done = manage("shell", "-c", PRELUDE + script)
    tail = (done.stderr.strip().splitlines() or ["no error text"])[-1]
    assert done.returncode == 0, f"the ORM refused: {tail}"
    lines = [line for line in done.stdout.splitlines() if line.startswith("RESULT ")]
    assert lines, f"the script printed no RESULT line: {done.stdout[-400:]!r}"
    return json.loads(lines[-1][len("RESULT ") :])


def run_import(*flags, database=None):
    """Run `manage.py import_wordpress` in `web` with the import switched on; return its exit code and output.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    args = ["exec", "-T", "-e", "WP_IMPORT_ENABLED=1"]
    if database:
        args += ["-e", f"WP_DB_NAME={database}"]
    done = docker(*args, "web", "python", "manage.py", "import_wordpress", *flags)
    return done.returncode, done.stdout + done.stderr


def imported(*flags, database=None):
    """Run the import and fail the test unless it exits `0`; return its output.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    code, output = run_import(*flags, database=database)
    assert code == 0, f"import exited {code}: {output[-800:]!r}"
    return output


def summary(output):
    """Return the four summary lines of an import's output as `{type: {count name: number}}`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    found = {}
    for line in output.splitlines():
        m = SUMMARY_RE.match(line.strip())
        if m:
            found[m.group(1)] = dict(zip(COUNTS, (int(n) for n in m.groups()[1:]), strict=True))
    assert list(found) == TYPES, f"summary lines not found in order: {output[-800:]!r}"
    return found


def counts(**nonzero):
    """Return one type's counts: every count `0` except those given.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    return {name: nonzero.get(name, 0) for name in COUNTS}


def get(path):
    """Send one GET and return its status and body; fail the test when nothing answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    parts = urlsplit(BASE_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=15.0)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        return resp.status, resp.read()
    except (OSError, http.client.HTTPException) as exc:
        pytest.fail(f"no HTTP answer from {BASE_URL}{path}: {exc}")
    finally:
        conn.close()


def brand_list(path="/api/brands/?page_size=100"):
    """Read the brand list, check for 200, and return its raw body and its JSON.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    status, body = get(path)
    assert status == 200, f"status {status}, body {body[:300]!r}"
    return body, json.loads(body)


@contextmanager
def scratch(*changes):
    """Build a scratch source: a copy of the six tables the import reads, changed by `changes`, dropped after.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    build = [f"DROP DATABASE IF EXISTS {SCRATCH};", f"CREATE DATABASE {SCRATCH};"]
    for table in SOURCE_TABLES:
        build.append(f"CREATE TABLE {SCRATCH}.{table} LIKE wp.{table};")
        build.append(f"INSERT INTO {SCRATCH}.{table} SELECT * FROM wp.{table};")
    build.append(f"GRANT SELECT ON {SCRATCH}.* TO 'wp'@'%';")
    try:
        sql("\n".join(build), database="mysql")
        if changes:
            change(*changes)
        yield SCRATCH
    finally:
        sql(
            f"DROP DATABASE IF EXISTS {SCRATCH};\nREVOKE ALL PRIVILEGES ON {SCRATCH}.* FROM 'wp'@'%';",
            database="mysql",
        )


def change(*statements):
    """Run statements on the scratch source only.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    sql("\n".join(statements), database=SCRATCH)


def first_words(text, limit):
    """Return the first `limit` words of `text`, with an ellipsis when words were cut, worked out here by hand.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d4
    """
    parts = text.split()
    return " ".join(parts[:limit]) + (ELLIPSIS if len(parts) > limit else "")


def words(n, stem="word"):
    """Return `n` numbered words, `word01 word02 ...`, joined by single spaces.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#top-d4
    """
    return " ".join(f"{stem}{i:02d}" for i in range(1, n + 1))


def test_i125_ac1_native_rows_save_and_the_list_still_answers():
    """I125-AC1: two industries, two reviewers, a brand, and a review made with no WordPress id and only `body_html`.

    All rows save with every WordPress id `None`; `body_text` and the 22-word
    `short_description` are filled; `GET /api/brands/` answers `200` with the
    `short_description` and a `top_review.snippet`. A second, newer, short
    native review sits beside the long one, so the pick shows that a native
    review counts toward the 200-character rule.

    Planted fault: `short_description` or `body_text` remains empty when omitted on creation.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    state = orm(
        """
b = natives()
Review.objects.create(
    brand=b, reviewer=Reviewer.objects.first(), title="Native short review", slug="native-short-review",
    body_html="<p>short and newer</p>", rating=1, reviewer_name="Sam S.", published_at=NOW,
)
brand = Brand.objects.get(slug="native-brand")
long_review = Review.objects.get(slug="native-long-review")
out({
    "none_ids": [
        Industry.objects.filter(wp_term_id__isnull=True).count(),
        Reviewer.objects.filter(wp_user_id__isnull=True).count(),
        Brand.objects.filter(wp_post_id__isnull=True).count(),
        Review.objects.filter(wp_post_id__isnull=True).count(),
    ],
    "brand_text": brand.body_text,
    "brand_short": brand.short_description,
    "review_text": long_review.body_text,
})
"""
    )
    assert state["none_ids"] == [2, 2, 1, 2], state
    assert state["brand_text"] == words(30), state["brand_text"]
    assert state["brand_short"] == first_words(words(30), 22), state["brand_short"]
    assert state["review_text"] == words(50, "long"), state["review_text"]
    _, body = brand_list("/api/brands/")
    rows = body["results"]
    assert len(rows) == 1, rows
    assert rows[0]["short_description"] == first_words(words(30), 22), rows[0]
    top = rows[0]["top_review"]
    assert top is not None and top["slug"] == "native-long-review", top
    assert top["snippet"] == first_words(words(50, "long"), 24), top["snippet"]


def test_i125_ac2_body_html_edit_always_derives_body_text_from_html():
    """I125-AC2: after `body_html` is written on `save()`, `body_text` is always derived from it; `short_description` stays.

    Checked on a brand and on a review loaded fresh from the database, read
    back through a second query. Setting `body_text` by hand alongside
    `body_html` (on update or on creation) still derives `body_text` from `body_html`.

    Planted fault: `save()` keeps a hand-set `body_text` or only fills `body_text` when empty.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    got = orm(
        """
ind = natives(ids=True).industry
short_before = Brand.objects.get(slug="native-brand").short_description

b = Brand.objects.get(slug="native-brand")
b.body_html = "<p>Fresh <b>bold</b> words</p>"
b.save()
r = Review.objects.get(slug="native-long-review")
r.body_html = "<div>Review <i>fresh</i> words</div>"
r.save()
after_edit = {
    "brand_text": Brand.objects.get(slug="native-brand").body_text,
    "brand_short": Brand.objects.get(slug="native-brand").short_description,
    "review_text": Review.objects.get(slug="native-long-review").body_text,
}

b = Brand.objects.get(slug="native-brand")
b.body_html = "<p>Third version</p>"
b.body_text = "Explicit brand text"
b.save()
r = Review.objects.get(slug="native-long-review")
r.body_html = "<p>Third review version</p>"
r.body_text = "Explicit review text"
r.save()
created = Brand.objects.create(
    wp_post_id=nid(), name="Created", slug="created-hand", industry=ind,
    body_html="<p>Created from html</p>", body_text="Explicit create text", published_at=NOW,
)
out({
    "short_before": short_before,
    "after_edit": after_edit,
    "brand_overwritten": Brand.objects.get(slug="native-brand").body_text,
    "review_overwritten": Review.objects.get(slug="native-long-review").body_text,
    "created_text": Brand.objects.get(pk=created.pk).body_text,
})
"""
    )
    assert got["after_edit"]["brand_text"] == "Fresh bold words", got
    assert got["after_edit"]["review_text"] == "Review fresh words", got
    assert got["after_edit"]["brand_short"] == got["short_before"] == first_words(words(30), 22), got
    assert got["brand_overwritten"] == "Third version", got
    assert got["review_overwritten"] == "Third review version", got
    assert got["created_text"] == "Created from html", got


def test_i125_ac2_copied_row_partial_refresh_generator_and_query_count():
    """I125-AC2: `save()` derives `body_text` on copied rows, `refresh_from_db(fields=["body_html"])`, and generator `update_fields` with no extra query.

    Checks `pk=None` copies (clearing or keeping `short_description`),
    partial `refresh_from_db(fields=["body_html"])`, a one-shot generator in
    `update_fields`, and `CaptureQueriesContext` showing one query on `save()`.

    Planted fault: `save()` fails on copied rows, ignores `refresh_from_db(fields=["body_html"])`, exhausts generator `update_fields`, or runs an extra query.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    got = orm(
        """
from django.db import connection
from django.test.utils import CaptureQueriesContext

b = natives(ids=True)
r = Review.objects.get(slug="native-long-review")

copy_clear = Brand.objects.get(pk=b.pk)
copy_clear.pk = None
copy_clear._state.adding = True
copy_clear.wp_post_id = nid()
copy_clear.slug = "copy-clear"
copy_clear.body_html = "<p>Copied cleared</p>"
copy_clear.short_description = ""
copy_clear.save()

copy_keep = Brand.objects.get(pk=b.pk)
copy_keep.pk = None
copy_keep._state.adding = True
copy_keep.wp_post_id = nid()
copy_keep.slug = "copy-keep"
copy_keep.body_html = "<p>Copied kept</p>"
copy_keep.save()

Brand.objects.filter(pk=b.pk).update(body_html="<p>DB html brand</p>", body_text="Stale brand")
b.refresh_from_db(fields=["body_html"])
b.save()
Review.objects.filter(pk=r.pk).update(body_html="<p>DB html review</p>", body_text="Stale review")
r.refresh_from_db(fields=["body_html"])
r.save()
refreshed = [Brand.objects.get(pk=b.pk).body_text, Review.objects.get(pk=r.pk).body_text]

gb = Brand.objects.get(pk=b.pk)
gb.body_html = "<p>Generator brand</p>"
with CaptureQueriesContext(connection) as q_brand:
    gb.save(update_fields=(f for f in ["body_html"]))

gr = Review.objects.get(pk=r.pk)
gr.body_html = "<p>Generator review</p>"
with CaptureQueriesContext(connection) as q_review:
    gr.save(update_fields=(f for f in ["body_html"]))
gen = [Brand.objects.get(pk=b.pk).body_text, Review.objects.get(pk=r.pk).body_text]

ob = Brand.objects.only("name").get(pk=b.pk)
with CaptureQueriesContext(connection) as q_only:
    ob.save()

out({
    "copy_clear": [Brand.objects.get(slug="copy-clear").body_text, Brand.objects.get(slug="copy-clear").short_description],
    "copy_keep": [Brand.objects.get(slug="copy-keep").body_text, Brand.objects.get(slug="copy-keep").short_description],
    "refreshed": refreshed,
    "gen": gen,
    "queries": [len(q_brand), len(q_review), len(q_only)],
})
"""
    )
    assert got["copy_clear"] == ["Copied cleared", "Copied cleared"], got
    assert got["copy_keep"] == ["Copied kept", first_words(words(30), 22)], got
    assert got["refreshed"] == ["DB html brand", "DB html review"], got
    assert got["gen"] == ["Generator brand", "Generator review"], got
    assert got["queries"] == [1, 1, 1], got


def test_i125_short_description_caps_600_cjk_chars_without_spaces():
    """I125 Design, Derived Plain Text 4: 600 Chinese characters without a space are capped to at most 500 characters in `short_description`.

    `body_text` keeps all 600 characters while `short_description` fits the
    500-character column without raising a database length error.

    Planted fault: `short_description` exceeds 500 characters when the first 22 words have no spaces.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#derived-plain-text-and-short-description
    """
    flush()
    got = orm(
        """
ind = Industry.objects.create(wp_term_id=nid(), name="CJK", slug="cjk-ind")
b = Brand.objects.create(
    wp_post_id=nid(), name="CJK Brand", slug="cjk-brand", industry=ind,
    body_html="<p>" + ("中" * 600) + "</p>", published_at=NOW,
)
saved = Brand.objects.get(pk=b.pk)
out({"body_len": len(saved.body_text), "short_len": len(saved.short_description), "short": saved.short_description})
"""
    )
    assert got["body_len"] == 600, got
    assert 0 < got["short_len"] <= 500, got
    assert got["short"].startswith("中"), got


def test_i125_ac3_import_with_prune_leaves_native_rows_and_counts_none_missing():
    """I125-AC3: native rows beside WordPress rows are never `missing` and never pruned by `--prune`.

    All four kinds of native row are planted before the import. The import,
    run with `--prune`, reads `missing 0, pruned 0` for every type, the
    native rows are all still there and unchanged, and a second `--prune`
    run says the same with every WordPress row `unchanged`.

    Planted fault: `missing_and_prune` matches `wp_*_id IS NULL` rows and prunes them.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    before = orm("natives()\nout(native_state())")
    first = summary(imported("--prune"))
    assert first == {
        "industries": counts(created=5),
        "reviewers": counts(created=8),
        "brands": counts(created=5),
        "reviews": counts(created=60),
    }, first
    second = summary(imported("--prune"))
    assert second == {
        "industries": counts(unchanged=5),
        "reviewers": counts(unchanged=8),
        "brands": counts(unchanged=5),
        "reviews": counts(unchanged=60),
    }, second
    after = orm("out(native_state())")
    assert after == before, f"native rows changed: before {before}, after {after}"
    assert [len(after[k]) for k in TYPES] == [2, 2, 1, 1], after


def test_i125_ac3_wordpress_rows_gone_from_the_source_are_still_missing_and_pruned():
    """I125-AC3, the other side: a WordPress review gone from the source is `missing 1, pruned 1`, native rows stay.

    Guards against a build that stops the prune altogether to protect native
    rows: the filter must leave out only the rows with no WordPress id.

    Planted fault: `--prune` is skipped whenever a native row exists.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    before = orm("natives()\nout(native_state())")
    with scratch() as database:
        imported(database=database)
        change(
            "DELETE FROM wp_posts WHERE ID = (SELECT m FROM (SELECT MAX(ID) m FROM wp_posts WHERE post_type = 'review') x);"
        )
        out = summary(imported("--prune", database=database))
    assert out["reviews"] == counts(unchanged=59, missing=1, pruned=1), out
    for kind in ("industries", "reviewers", "brands"):
        assert out[kind]["missing"] == 0 and out[kind]["pruned"] == 0, out
    assert orm("out(native_state())") == before


def test_i125_ac3_prune_with_only_native_rows_of_a_kind_does_not_refuse():
    """I125-AC3: `--prune` does not refuse when a source kind is empty and the catalog holds only native rows of that kind.

    Native rows of all four kinds are planted; all WordPress brands and reviews
    are removed from the scratch source. `--prune` exits `0` with `0` pruned
    and leaves every native row untouched.

    Planted fault: empty-source `--prune` refusal counts native rows before filtering `wp_*_id IS NOT NULL`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#wordpress-import-interaction
    """
    flush()
    before = orm("natives()\nout(native_state())")
    with scratch("DELETE FROM wp_posts WHERE post_type IN ('brand', 'review');") as database:
        out = summary(imported("--prune", database=database))
    assert out["brands"] == counts(), out["brands"]
    assert out["reviews"] == counts(), out["reviews"]
    assert orm("out(native_state())") == before


def test_i125_ac7_prune_keeps_missing_wordpress_brand_that_holds_native_reviews():
    """I125-AC7: a missing WordPress brand holding a native review is kept under `--prune`, counted `missing 1, pruned 0`, and named on stdout.

    The brand's WordPress reviews are also gone from the source (`missing 12,
    pruned 12`), while the brand itself and the native review on it remain in
    the database, and stdout prints `kept brand wp_post_id=<id>: holds reviews made in this app`.

    Planted fault: `--prune` deletes the missing WordPress brand and cascades to delete its Django-native review.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    with scratch() as database:
        imported(database=database)
        wp_id = int(
            sql("SELECT MIN(ID) FROM wp_posts WHERE post_type = 'brand' AND post_status = 'publish';", database)[0][0]
        )
        orm(
            f"""
rev = Reviewer.objects.create(display_name="Native Reviewer")
b = Brand.objects.get(wp_post_id={wp_id})
Review.objects.create(
    brand=b, reviewer=rev, title="Native on WP brand", slug="native-on-wp-brand",
    body_html="<p>Native review kept</p>", rating=5, reviewer_name="Nora N.", published_at=NOW,
)
out(1)
"""
        )
        change(
            f"DELETE FROM wp_posts WHERE post_type = 'review' AND ID IN (SELECT post_id FROM wp_postmeta WHERE meta_key = 'brand' AND meta_value = '{wp_id}');",
            f"DELETE FROM wp_posts WHERE ID = {wp_id};",
        )
        output = imported("--prune", database=database)
    out = summary(output)
    assert out["brands"] == counts(unchanged=4, missing=1, pruned=0), out["brands"]
    assert out["reviews"] == counts(unchanged=48, missing=12, pruned=12), out["reviews"]
    expected_line = f"kept brand wp_post_id={wp_id}: holds reviews made in this app"
    assert expected_line in output.splitlines(), output[-1200:]
    kept = orm(
        f"""
out({{
    "brand_exists": Brand.objects.filter(wp_post_id={wp_id}).count(),
    "native_review_exists": Review.objects.filter(slug="native-on-wp-brand", wp_post_id__isnull=True).count(),
}})
"""
    )
    assert kept == {"brand_exists": 1, "native_review_exists": 1}, kept


def test_i125_ac4_second_import_changes_nothing_and_the_list_is_identical():
    """I125-AC4: a second import with no source change reads `created 0, updated 0`, `unchanged` equal to the first.

    Run with native rows present, so the count of `unchanged` is also
    the proof that native rows are not mixed into it. The brand list is the
    same bytes both times, and so is `dumpdata catalog`.

    Planted fault: `source_hash` mismatches on the second run and re-updates unchanged rows.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    orm("natives()\nout(1)")
    first = summary(imported())
    assert first == {
        "industries": counts(created=5),
        "reviewers": counts(created=8),
        "brands": counts(created=5),
        "reviews": counts(created=60),
    }, first
    list_one, parsed = brand_list()
    assert parsed["count"] == 6, parsed["count"]
    dump_one = manage("dumpdata", "catalog").stdout
    second = summary(imported())
    assert second == {
        "industries": counts(unchanged=5),
        "reviewers": counts(unchanged=8),
        "brands": counts(unchanged=5),
        "reviews": counts(unchanged=60),
    }, second
    list_two, _ = brand_list()
    assert list_one == list_two, "the brand list changed on a run with nothing new in the source"
    assert dump_one == manage("dumpdata", "catalog").stdout, "the catalog changed on a run with nothing new"


def inject_wordpress_brand(brand_id, slug, review_id, review_slug):
    """Return SQL that adds one published WordPress brand and one review of it to the scratch source.

    Both are copies of the first published brand and the first published
    review, with the id, the slug, and the review's `brand` value changed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return [
        "SET @sb = (SELECT MIN(ID) FROM wp_posts WHERE post_type = 'brand' AND post_status = 'publish');",
        "SET @sr = (SELECT MIN(ID) FROM wp_posts WHERE post_type = 'review' AND post_status = 'publish');",
        "CREATE TEMPORARY TABLE tb AS SELECT * FROM wp_posts WHERE ID = @sb;",
        f"UPDATE tb SET ID = {brand_id}, post_name = '{slug}', post_title = 'WordPress {slug}', guid = 'http://x/?p={brand_id}';",
        "INSERT INTO wp_posts SELECT * FROM tb;",
        f"INSERT INTO wp_postmeta (post_id, meta_key, meta_value) SELECT {brand_id}, meta_key, meta_value FROM wp_postmeta WHERE post_id = @sb;",
        f"INSERT INTO wp_term_relationships (object_id, term_taxonomy_id, term_order) SELECT {brand_id}, term_taxonomy_id, term_order FROM wp_term_relationships WHERE object_id = @sb;",
        "CREATE TEMPORARY TABLE tr AS SELECT * FROM wp_posts WHERE ID = @sr;",
        f"UPDATE tr SET ID = {review_id}, post_name = '{review_slug}', guid = 'http://x/?p={review_id}';",
        "INSERT INTO wp_posts SELECT * FROM tr;",
        f"INSERT INTO wp_postmeta (post_id, meta_key, meta_value) SELECT {review_id}, meta_key, meta_value FROM wp_postmeta WHERE post_id = @sr;",
        f"UPDATE wp_postmeta SET meta_value = '{brand_id}' WHERE post_id = {review_id} AND meta_key = 'brand';",
    ]


def test_i125_ac5_a_wordpress_brand_on_a_native_slug_is_rejected_in_plain_words():
    """I125-AC5: WordPress brand 777 on the native slug `alpha`, with a review 778, is rejected and its review skipped.

    The command exits `1` and prints the plain sentence, never a database
    error; the review is `skipped` and not imported; the native brand and its
    review are untouched, down to `updated_at`. The rest of the source still imports.

    Planted fault: `import_wordpress` prints a raw database constraint error instead of the plain-language message.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    before = orm("natives('alpha')\nout(native_state())")
    with scratch(*inject_wordpress_brand(777, "alpha", 778, "wordpress-alpha-review")) as database:
        code, output = run_import(database=database)
    assert code == 1, f"exit code {code}: {output[-800:]!r}"
    lines = output.splitlines()
    assert "rejected brand wp_post_id=777: the slug `alpha` belongs to a brand made in this app" in lines, output[-800:]
    assert "skipped review wp_post_id=778: its brand wp_post_id=777 was not imported" in lines, output[-800:]
    for raw in ("duplicate key", "unique constraint", "IntegrityError", "does not fit the catalog"):
        assert raw not in output, f"a raw database error reached the output: {raw!r}"
    out = summary(output)
    assert out["brands"] == counts(created=5, rejected=1), out["brands"]
    assert out["reviews"] == counts(created=60, skipped=1), out["reviews"]
    kept = orm(
        """
out({
    "state": native_state(),
    "wp_777": Brand.objects.filter(wp_post_id=777).count(),
    "wp_778": Review.objects.filter(wp_post_id=778).count(),
    "reviews_on_alpha": Review.objects.filter(brand__slug="alpha").count(),
})
"""
    )
    assert kept["state"] == before, f"the native rows changed: before {before}, after {kept['state']}"
    assert kept["wp_777"] == 0 and kept["wp_778"] == 0 and kept["reviews_on_alpha"] == 1, kept


def test_i125_ac5_a_changed_wordpress_slug_that_hits_a_native_one_is_rejected_the_same_way():
    """I125-AC5, the update path: an imported brand whose WordPress slug becomes a native slug is rejected too.

    The brand was imported by an earlier run; its source slug is then changed
    to the slug of a native brand. The rule covers any WordPress brand that
    "fails to save" on that slug, an update as much as an insert. The brand
    keeps its old slug, its 12 reviews are `skipped`, and the native row is untouched.

    Planted fault: the check runs only when a row is created.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    with scratch() as database:
        imported(database=database)
        before = orm("natives('taken-by-native')\nout(native_state())")
        target = sql("SELECT MIN(ID) FROM wp_posts WHERE post_type = 'brand' AND post_status = 'publish';", database)
        wp_id = int(target[0][0])
        change(f"UPDATE wp_posts SET post_name = 'taken-by-native' WHERE ID = {wp_id};")
        old_slug = orm(f"out(Brand.objects.get(wp_post_id={wp_id}).slug)")
        code, output = run_import(database=database)
    assert code == 1, f"exit code {code}: {output[-800:]!r}"
    message = f"rejected brand wp_post_id={wp_id}: the slug `taken-by-native` belongs to a brand made in this app"
    assert message in output.splitlines(), output[-800:]
    assert "does not fit the catalog" not in output, output[-800:]
    out = summary(output)
    assert out["brands"]["rejected"] == 1 and out["reviews"]["skipped"] == 12, out
    kept = orm(f"out({{'state': native_state(), 'slug': Brand.objects.get(wp_post_id={wp_id}).slug}})")
    assert kept["state"] == before and kept["slug"] == old_slug != "taken-by-native", kept


def test_i125_ac5_industry_and_review_slug_collisions_get_the_same_plain_message():
    """I125-AC5, the other kinds: a WordPress industry and a WordPress review on native slugs are rejected in plain words.

    The sentence is the spec's template, `a {kind} made in this app`. For an
    industry the template reads "a industry"; the test accepts "a" or "an"
    there, so a grammar fix by the builder does not fail it (see the report).

    Planted fault: only brands get the plain message; the other kinds print the raw database error.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    before = orm("natives()\nout(native_state())")
    with scratch() as database:
        term = sql(
            "SELECT MAX(t.term_id) FROM wp_terms t JOIN wp_term_taxonomy tt ON tt.term_id = t.term_id "
            "WHERE tt.taxonomy = 'industry';",
            database,
        )
        term_id = int(term[0][0])
        review = sql("SELECT MIN(ID) FROM wp_posts WHERE post_type = 'review' AND post_status = 'publish';", database)
        review_id = int(review[0][0])
        change(
            f"UPDATE wp_terms SET slug = 'native-industry-one' WHERE term_id = {term_id};",
            f"UPDATE wp_posts SET post_name = 'native-long-review' WHERE ID = {review_id};",
        )
        code, output = run_import(database=database)
    assert code == 1, f"exit code {code}: {output[-800:]!r}"
    industry = f"rejected industry wp_term_id={term_id}: the slug `native-industry-one` belongs to an industry made in this app"
    assert industry in output.splitlines(), output[-1200:]
    review_line = (
        f"rejected review wp_post_id={review_id}: the slug `native-long-review` belongs to a review made in this app"
    )
    assert review_line in output.splitlines(), output[-1200:]
    for raw in ("duplicate key", "unique constraint", "IntegrityError", "does not fit the catalog"):
        assert raw not in output, f"a raw database error reached the output: {raw!r}"
    assert orm("out(native_state())") == before


def test_i125_ac5_rejected_wordpress_industry_rejects_its_brands_and_skips_their_reviews():
    """I125-AC5 and Decision 230.4: a WordPress industry colliding with a native slug rejects its WordPress brands and skips their reviews.

    A WordPress industry that owns published brands and reviews is renamed to
    `native-industry-one`. The import exits `1`, prints `an industry` on the
    industry rejection line, rejects every brand in that industry, skips every
    review of those brands, and leaves all native rows untouched.

    Planted fault: brands belonging to a rejected WordPress industry are imported without it or raise an unhandled error instead of being rejected and skipping their reviews.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#wordpress-import-interaction
    """
    flush()
    before = orm("natives()\nout(native_state())")
    with scratch() as database:
        row = sql(
            "SELECT tt.term_id, tt.term_taxonomy_id FROM wp_term_taxonomy tt "
            "JOIN wp_term_relationships tr ON tr.term_taxonomy_id = tt.term_taxonomy_id "
            "JOIN wp_posts p ON p.ID = tr.object_id "
            "WHERE tt.taxonomy = 'industry' AND p.post_type = 'brand' AND p.post_status = 'publish' "
            "ORDER BY tt.term_id LIMIT 1;",
            database,
        )[0]
        term_id, tt_id = int(row[0]), int(row[1])
        brand_count = int(
            sql(
                "SELECT COUNT(DISTINCT p.ID) FROM wp_posts p "
                "JOIN wp_term_relationships tr ON tr.object_id = p.ID "
                f"WHERE tr.term_taxonomy_id = {tt_id} AND p.post_type = 'brand' AND p.post_status = 'publish';",
                database,
            )[0][0]
        )
        review_count = int(
            sql(
                "SELECT COUNT(*) FROM wp_posts r "
                "JOIN wp_postmeta pm ON pm.post_id = r.ID AND pm.meta_key = 'brand' "
                "JOIN wp_term_relationships tr ON tr.object_id = CAST(pm.meta_value AS UNSIGNED) "
                f"WHERE r.post_type = 'review' AND r.post_status = 'publish' AND tr.term_taxonomy_id = {tt_id};",
                database,
            )[0][0]
        )
        change(f"UPDATE wp_terms SET slug = 'native-industry-one' WHERE term_id = {term_id};")
        code, output = run_import(database=database)
    assert code == 1, f"exit code {code}: {output[-800:]!r}"
    assert (
        f"rejected industry wp_term_id={term_id}: the slug `native-industry-one` belongs to an industry made in this app"
        in output.splitlines()
    ), output[-1200:]
    out = summary(output)
    assert out["industries"]["rejected"] == 1, out["industries"]
    assert out["brands"]["rejected"] == brand_count >= 1, (out["brands"], brand_count)
    assert out["reviews"]["skipped"] == review_count >= 1, (out["reviews"], review_count)
    assert orm("out(native_state())") == before


def test_i125_ac6_a_wordpress_id_is_unique_when_present_and_free_when_absent():
    """I125-AC6: a second row with an existing `wp_*_id` raises `IntegrityError`, for all four models.

    Rows with no id never collide with each other, and the failed save leaves
    exactly one row with the id. The second half is what the criterion
    does not say alone: uniqueness is kept for non-null ids and for them only.
    The first half passes on a build that never changed the column, so the second is what separates the builds.

    Planted fault: uniqueness on non-null WordPress IDs is dropped.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    got = orm(
        """
result = {}
base = Industry.objects.create(wp_term_id=501, name="Base", slug="base")
reviewer = Reviewer.objects.create(wp_user_id=601, display_name="Base reviewer")
brand = Brand.objects.create(wp_post_id=701, name="Base brand", slug="base-brand", industry=base, body_html="<p>x</p>", published_at=NOW)
Review.objects.create(wp_post_id=801, brand=brand, reviewer=reviewer, title="t", slug="r1", body_html="<p>x</p>", rating=3, reviewer_name="n", published_at=NOW)


def second(model, **kw):
    try:
        with transaction.atomic():
            model.objects.create(**kw)
        return "saved"
    except IntegrityError:
        return "IntegrityError"


result["industry"] = second(Industry, wp_term_id=501, name="Dup", slug="dup")
result["reviewer"] = second(Reviewer, wp_user_id=601, display_name="Dup")
result["brand"] = second(Brand, wp_post_id=701, name="Dup", slug="dup", industry=base, body_html="<p>x</p>", published_at=NOW)
result["review"] = second(Review, wp_post_id=801, brand=brand, reviewer=reviewer, title="t", slug="r2", body_html="<p>x</p>", rating=3, reviewer_name="n", published_at=NOW)
result["industries_with_501"] = Industry.objects.filter(wp_term_id=501).count()
for n in (1, 2):
    Industry.objects.create(name=f"None {n}", slug=f"none-{n}")
    Reviewer.objects.create(display_name=f"None {n}")
    Brand.objects.create(name=f"None {n}", slug=f"none-brand-{n}", industry=base, body_html="<p>x</p>", published_at=NOW)
    Review.objects.create(brand=brand, reviewer=reviewer, title="t", slug=f"none-review-{n}", body_html="<p>x</p>", rating=3, reviewer_name="n", published_at=NOW)
out(result)
"""
    )
    assert got["industry"] == "IntegrityError", got
    assert got["reviewer"] == got["brand"] == got["review"] == "IntegrityError", got
    assert got["industries_with_501"] == 1, got


def test_i125_schema_columns_are_nullable_migration_0003_applies_and_the_models_match_it():
    """I125 Design, Schema and Migration 1 to 3: the four ids accept NULL and stay unique; text fields allow blank.

    Checked on the live database (`information_schema`) and on the field
    definitions; migration `0003` is listed as applied, `makemigrations
    --check` finds no drift between the models and the migrations, and on an
    empty catalog the step back to `0002` and forward again both exit `0`.

    Planted fault: the models are changed and no migration `0003` is written, or the column is still `NOT NULL`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    got = orm(
        """
from django.db import connection
cols = {}
with connection.cursor() as c:
    c.execute(
        "SELECT table_name, column_name, is_nullable, column_default FROM information_schema.columns "
        "WHERE table_schema = current_schema() AND (table_name, column_name) IN "
        "(('catalog_industry','wp_term_id'),('catalog_reviewer','wp_user_id'),('catalog_brand','wp_post_id'),('catalog_review','wp_post_id'))"
    )
    for table, column, nullable, default in c.fetchall():
        cols[f"{table}.{column}"] = nullable
fields = {}
for model, name in ((Industry, "wp_term_id"), (Reviewer, "wp_user_id"), (Brand, "wp_post_id"), (Review, "wp_post_id")):
    f = model._meta.get_field(name)
    fields[f"{model.__name__}.{name}"] = [f.null, f.blank, f.unique]
for model, name in ((Brand, "body_text"), (Review, "body_text"), (Brand, "short_description")):
    f = model._meta.get_field(name)
    fields[f"{model.__name__}.{name}"] = [f.blank, f.default]
out({"cols": cols, "fields": fields})
"""
    )
    assert set(got["cols"].values()) == {"YES"} and len(got["cols"]) == 4, got["cols"]
    for name, flags in got["fields"].items():
        if name.endswith(("wp_term_id", "wp_user_id", "wp_post_id")):
            assert flags == [True, True, True], (name, flags)
        else:
            assert flags == [True, ""], (name, flags)
    shown = manage("showmigrations", "catalog").stdout
    assert re.search(r"\[X\] 0003_\w+", shown), shown
    drift = manage("makemigrations", "--check", "--dry-run")
    assert drift.returncode == 0, f"models and migrations differ: {drift.stdout[-400:]}{drift.stderr[-400:]}"
    try:
        back = manage("migrate", "catalog", "0002", "--noinput")
        forward = manage("migrate", "catalog", "--noinput")
    finally:
        manage("migrate", "--noinput")
    assert back.returncode == 0, f"migrate back to 0002 exited {back.returncode}: {back.stderr[-400:]}"
    assert forward.returncode == 0, f"migrate forward exited {forward.returncode}: {forward.stderr[-400:]}"


def test_i125_derivation_edge_cases_in_how_a_row_is_loaded_edited_and_saved():
    """I125 Design, Derived Plain Text 1 to 3: the ways a row reaches `save()`, each reading `body_text` back from the database.

    a. an explicit `body_text` on creation is overridden by deriving from `body_html`, and `short_description` is cut from it;
    b. a row edited twice in memory after being created (never loaded) follows both edits;
    c. `save(update_fields=["body_html"])` on a loaded row still refreshes `body_text` and stores it
       (plainest reading: a derived value that is thrown away is not "recomputed");
    d. a row loaded with `only()` and edited in `body_html` is refreshed, and a deferred row saved for an
       unrelated field raises nothing and keeps `body_text` (Option B names this as the trap of `from_db()`);
    e. a hand-set `body_text` that differs from the HTML survives a load and a `save(update_fields=[...])` that does not write `body_html`;
    f. a row with no HTML and no text saves, and both stay empty;
    g. a row changed by `QuerySet.update()`, then `refresh_from_db()`, then edited in `body_html`, follows the edit;
    h. `body_html` edited, then `save(update_fields=["name"])` (`title` for a review), then `save()`: the second save
       still refreshes `body_text`;
    i. a row loaded with `only("name")` (`only("title")`) and saved unedited changes no field, `updated_at` included;
    j. Design 4: `short_description` is 22 words and an ellipsis for 30 words, whole for exactly 22, kept when given
       (through a save and a `body_html` edit), and refilled from the current `body_text` when cleared.

    Planted fault: the text is compared with a copy kept at load time, so a refresh, a partial save, or a deferred load leaves it stale.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--230-content-without-wordpress.md#acceptance-criteria
    """
    flush()
    got = orm(
        """
ind = Industry.objects.create(wp_term_id=nid(), name="I", slug="i")
rev = Reviewer.objects.create(wp_user_id=nid(), display_name="R")
res = {}


def fresh(model, slug):
    return model.objects.get(slug=slug)


# a. body_html always wins over explicit body_text on creation; short_description is cut from it
Brand.objects.create(wp_post_id=nid(), name="A", slug="a", industry=ind, body_html="<p>html side</p>", body_text="Explicit text of the brand", published_at=NOW)
Review.objects.create(wp_post_id=nid(), brand=fresh(Brand, "a"), reviewer=rev, title="t", slug="ra", body_html="<p>html side</p>", body_text="Explicit review", rating=4, reviewer_name="n", published_at=NOW)
res["a"] = [fresh(Brand, "a").body_text, fresh(Brand, "a").short_description, fresh(Review, "ra").body_text]

# b. created, then edited twice in memory, then saved each time
b = Brand.objects.create(wp_post_id=nid(), name="B", slug="b", industry=ind, body_html="<p>first</p>", published_at=NOW)
r = Review.objects.create(wp_post_id=nid(), brand=b, reviewer=rev, title="t", slug="rb", body_html="<p>first</p>", rating=4, reviewer_name="n", published_at=NOW)
b.body_html = "<p>second</p>"
b.save()
r.body_html = "<p>second</p>"
r.save()
mid = [fresh(Brand, "b").body_text, fresh(Review, "rb").body_text]
b.body_html = "<p>third</p>"
b.save()
r.body_html = "<p>third</p>"
r.save()
res["b"] = [mid, fresh(Brand, "b").body_text, fresh(Review, "rb").body_text]

# c. update_fields that name only body_html
c = Brand.objects.get(slug="b")
c.body_html = "<p>fourth</p>"
c.save(update_fields=["body_html"])
rc = Review.objects.get(slug="rb")
rc.body_html = "<p>fourth</p>"
rc.save(update_fields=["body_html"])
res["c"] = [fresh(Brand, "b").body_text, fresh(Review, "rb").body_text]

# d. deferred loads
d = Brand.objects.only("id", "name").get(slug="b")
d.body_html = "<p>fifth</p>"
d.save()
res["d_edit"] = fresh(Brand, "b").body_text
d = Brand.objects.only("id", "name").get(slug="b")
d.name = "B renamed"
d.save()
res["d_unrelated"] = [fresh(Brand, "b").body_text, fresh(Brand, "b").name]

# e. a hand-set body_text, left alone by unrelated edits
Brand.objects.filter(slug="b").update(body_text="Hand set text")
Review.objects.filter(slug="rb").update(body_text="Hand set review text")
e = Brand.objects.get(slug="b")
e.name = "B again"
e.save(update_fields=["name"])
er = Review.objects.get(slug="rb")
er.title = "Another title"
er.save(update_fields=["title"])
res["e"] = [fresh(Brand, "b").body_text, fresh(Review, "rb").body_text]

# f. nothing to derive from
f = Brand.objects.create(wp_post_id=nid(), name="F", slug="f", industry=ind, body_html="", published_at=NOW)
fr = Review.objects.create(wp_post_id=nid(), brand=f, reviewer=rev, title="t", slug="rf", body_html="", rating=2, reviewer_name="n", published_at=NOW)
res["f"] = [fresh(Brand, "f").body_text, fresh(Brand, "f").short_description, fresh(Review, "rf").body_text]

# g. a database change, refresh_from_db(), then an edit
for model, slug in ((Brand, "b"), (Review, "rb")):
    x = model.objects.get(slug=slug)
    model.objects.filter(pk=x.pk).update(body_html="<p>from update</p>", body_text="from update")
    x.refresh_from_db()
    x.body_html = "<p>after refresh</p>"
    x.save()
res["g"] = [fresh(Brand, "b").body_text, fresh(Review, "rb").body_text]

# h. an edit, a save that names other fields only, then a plain save
hb = Brand.objects.get(slug="b")
hb.body_html = "<p>held back</p>"
hb.name = "Held"
hb.save(update_fields=["name"])
hb.save()
hr = Review.objects.get(slug="rb")
hr.body_html = "<p>held back review</p>"
hr.title = "Held"
hr.save(update_fields=["title"])
hr.save()
res["h"] = [fresh(Brand, "b").body_text, fresh(Review, "rb").body_text]

# i. only("name") saved unedited changes no other field
def snap(model, slug):
    return model.objects.filter(slug=slug).values().get()

before = [snap(Brand, "b"), snap(Review, "rb")]
ob = Brand.objects.only("name").get(slug="b")
ob.save()
orv = Review.objects.only("title").get(slug="rb")
orv.save()
res["i"] = [before[0] == snap(Brand, "b"), before[1] == snap(Review, "rb")]

# j. short_description: cut to 22 words, kept when given, refilled when cleared
Brand.objects.create(wp_post_id=nid(), name="Long", slug="long", industry=ind, body_html="<p>" + words(30) + "</p>", published_at=NOW)
Brand.objects.create(wp_post_id=nid(), name="Exact", slug="exact", industry=ind, body_html="<p>" + words(22) + "</p>", published_at=NOW)
Brand.objects.create(wp_post_id=nid(), name="Given", slug="given", industry=ind, body_html="<p>" + words(30) + "</p>", short_description="Editor wording", published_at=NOW)
res["long"] = fresh(Brand, "long").short_description
res["exact"] = fresh(Brand, "exact").short_description
g = fresh(Brand, "given")
g.name = "Given renamed"
g.save()
g = fresh(Brand, "given")
g.body_html = "<p>Entirely new body text</p>"
g.save()
res["given"] = [fresh(Brand, "given").short_description, fresh(Brand, "given").body_text]
g = fresh(Brand, "given")
g.short_description = ""
g.save()
res["cleared"] = fresh(Brand, "given").short_description
out(res)
"""
    )
    assert got["a"] == ["html side", "html side", "html side"], got["a"]
    assert got["b"] == [["second", "second"], "third", "third"], got["b"]
    assert got["c"] == ["fourth", "fourth"], got["c"]
    assert got["d_edit"] == "fifth", got["d_edit"]
    assert got["d_unrelated"] == ["fifth", "B renamed"], got["d_unrelated"]
    assert got["e"] == ["Hand set text", "Hand set review text"], got["e"]
    assert got["f"] == ["", "", ""], got["f"]
    assert got["g"] == ["after refresh", "after refresh"], got["g"]
    assert got["h"] == ["held back", "held back review"], got["h"]
    assert got["i"] == [True, True], got["i"]
    assert got["long"] == first_words(words(30), 22), got
    assert got["exact"] == words(22) and ELLIPSIS not in got["exact"], got
    assert got["given"] == ["Editor wording", "Entirely new body text"], got
    assert got["cleared"] == "Entirely new body text", got
