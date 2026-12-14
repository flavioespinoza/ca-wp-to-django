"""Acceptance tests for module 220, the WordPress content import (issue #36).

Each test checks one criterion, I36-AC1 to I36-AC23, from outside the app.
It runs only what build rule A of the spec allows: inside `web`, the
`import_wordpress` command, `flush`, `dumpdata`, and one `shell -c` line that
sets one field; inside `db`, as root, `SELECT` and `CHECKSUM TABLE` on `wp`,
and creating, filling, changing, and dropping a scratch database. No test
writes to `wp`. A test that needs a changed source builds its own scratch
copy of the six tables the import reads and drops it, pass or fail.

Every test empties the catalog first: never run this suite against a database
whose rows matter.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#acceptance-criteria
"""

import binascii
import http.client
import json
import os
import re
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

import pytest

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRATCH = "scratch_i36"
SOURCE_TABLES = ["wp_posts", "wp_postmeta", "wp_terms", "wp_term_taxonomy", "wp_term_relationships", "wp_users"]
TYPES = ["industries", "reviewers", "brands", "reviews"]
COUNTS = ["created", "updated", "unchanged", "rejected", "skipped", "missing", "pruned"]
SUMMARY_RE = re.compile(r"^(industries|reviewers|brands|reviews): " + ", ".join(rf"{c} (\d+)" for c in COUNTS) + "$")


def docker(*args, stdin=None, timeout=300):
    """Run `docker compose` from the repository root and return the finished process.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#rules-for-the-build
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

    The root password is read inside the container from its own environment;
    the test never sees it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#rules-for-the-build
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

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#acceptance-criteria
    """
    done = docker("exec", "-T", "web", "python", "manage.py", "flush", "--noinput")
    assert done.returncode == 0, f"Given failed: flush exited {done.returncode}: {done.stderr[-600:]}"


def run_import(*flags, enabled=True, database=None, env=None):
    """Run `manage.py import_wordpress` in `web`; return its exit code and its output, both streams in one.

    `enabled` sets `WP_IMPORT_ENABLED=1`; `database` points the import at a
    scratch source with `WP_DB_NAME`; `env` adds other settings.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#settings
    """
    settings = dict(env or {})
    if enabled:
        settings["WP_IMPORT_ENABLED"] = "1"
    if database:
        settings["WP_DB_NAME"] = database
    args = ["exec", "-T"]
    for key, value in settings.items():
        args += ["-e", f"{key}={value}"]
    args += ["web", "python", "manage.py", "import_wordpress", *flags]
    done = subprocess.run(
        ["docker", "compose", *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    return done.returncode, done.stdout + done.stderr


def summary(output):
    """Return the four summary lines of an import's output as `{type: {count name: number}}`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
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

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
    """
    return {name: nonzero.get(name, 0) for name in COUNTS}


def imported(*flags, database=None):
    """Run the import and fail the test unless it exits `0`; return its output.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    code, output = run_import(*flags, database=database)
    assert code == 0, f"import exited {code}: {output[-800:]!r}"
    return output


def dump():
    """Return `manage.py dumpdata catalog` as its raw text and as parsed rows.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#rules-for-the-build
    """
    done = docker("exec", "-T", "web", "python", "manage.py", "dumpdata", "catalog")
    assert done.returncode == 0, f"dumpdata exited {done.returncode}: {done.stderr[-600:]}"
    return done.stdout, json.loads(done.stdout)


def rows_of(rows, model):
    """Return the dumped rows of one model, as their fields with the primary key under `pk`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
    """
    return [{"pk": row["pk"], **row["fields"]} for row in rows if row["model"] == f"catalog.{model}"]


def get(path):
    """Send one GET with no redirect following and return status, headers, and body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    parts = urlsplit(BASE_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=15.0)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        return resp.status, {k.lower(): v for k, v in resp.getheaders()}, resp.read()
    except (OSError, http.client.HTTPException) as exc:
        pytest.fail(f"no HTTP answer from {BASE_URL}{path}: {exc}")
    finally:
        conn.close()


def brand_list():
    """Read `GET /api/brands/?page_size=100` and return its JSON body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    status, _, body = get("/api/brands/?page_size=100")
    assert status == 200, f"status {status}, body {body[:300]!r}"
    return json.loads(body)


def by_slug():
    """Return the rows of the brand list keyed by slug.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    return {row["slug"]: row for row in brand_list()["results"]}


@contextmanager
def scratch(*changes):
    """Build a scratch source: a copy of the six tables the import reads, changed by `changes`, dropped after.

    The import's own account is granted read access to the copy, and the grant
    is taken back when the copy is dropped, pass or fail (build rule B).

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


def acme_review_count():
    """Return the `review_count` of `acme-insurance` from the brand list.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#acceptance-criteria
    """
    rows = by_slug()
    assert "acme-insurance" in rows, f"acme-insurance not in the list: {sorted(rows)}"
    return rows["acme-insurance"]["review_count"]


def test_i36_ac1_the_shipped_source_imports_whole():
    """I36-AC1: the shipped source imports 5, 8, 5, and 60 rows, and every brand reads 12 reviews.

    Planted fault: the import refuses a slug longer than 50 characters, so review 12 is rejected.
    Source: ported from run 1 N03 (review 12's 51-character slug, imported whole).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-d
    """
    flush()
    code, output = run_import()
    assert code == 0, f"import exited {code}: {output[-800:]!r}"
    assert summary(output) == {
        "industries": counts(created=5),
        "reviewers": counts(created=8),
        "brands": counts(created=5),
        "reviews": counts(created=60),
    }
    body = brand_list()
    assert body["count"] == 5, body["count"]
    assert [row["review_count"] for row in body["results"]] == [12] * 5, body["results"]


def test_i36_ac2_a_second_run_changes_nothing():
    """I36-AC2: a second run reads unchanged 5, 8, 5, and 60, and the catalog dumps the same, byte for byte.

    Planted fault: every matched row is saved again.
    Source: ported from run 4 F30 (two runs over an unchanged source, the rows compared between them).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-j
    """
    flush()
    imported()
    first, _ = dump()
    output = imported()
    assert summary(output) == {
        "industries": counts(unchanged=5),
        "reviewers": counts(unchanged=8),
        "brands": counts(unchanged=5),
        "reviews": counts(unchanged=60),
    }
    second, _ = dump()
    assert first == second, "the catalog changed on a run with nothing new in the source"


def test_i36_ac3_the_audits_probe_agrees_with_the_api():
    """I36-AC3: the audit's probe shows 4 of 5 stored averages wrong, and the API matches the probe's means.

    Planted fault: the import keeps only one review for each reviewer and brand.
    Source: ported from run 1 N01 (its probe SQL, run here unchanged on the source).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-a
    """
    flush()
    imported()
    probe = sql(
        "select p.ID, p.post_name, m.meta_value stored, count(*) n, sum(rt.meta_value) total, "
        "round(sum(rt.meta_value)/count(*),2) mean, (m.meta_value+0 = round(sum(rt.meta_value)/count(*),2)) "
        "stored_eq_mean from wp_posts p join wp_postmeta m on m.post_id=p.ID and m.meta_key='average_rating' "
        "join wp_postmeta r on r.meta_key='brand' and r.meta_value=p.ID join wp_postmeta rt on "
        "rt.post_id=r.post_id and rt.meta_key='rating' where p.post_type='brand' group by p.ID order by p.ID"
    )
    assert len(probe) == 5, probe
    assert sum(1 for row in probe if row[6] == "0") == 4, probe
    api = by_slug()
    means = []
    for _, slug, _, n, total, _, _ in probe:
        assert slug in api, f"{slug} not in the list: {sorted(api)}"
        mean = round(int(float(total)) / int(n), 1)
        means.append(mean)
        assert api[slug]["average_rating"] == mean, (slug, api[slug]["average_rating"], mean)
        assert api[slug]["review_count"] == int(n) == 12, (slug, api[slug]["review_count"], n)
    assert means == [3.9, 3.8, 3.1, 3.5, 3.7], means


def test_i36_ac4_the_slug_is_the_stored_one():
    """I36-AC4: the brand named "Acme Insurance Co." has the slug `acme-insurance`.

    Planted fault: the slug is built from the name.
    Source: ported from run 5 F13 (the stored slug against one built from the title).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-e
    """
    flush()
    imported()
    named = [row for row in brand_list()["results"] if row["name"] == "Acme Insurance Co."]
    assert len(named) == 1, named
    assert named[0]["slug"] == "acme-insurance", named[0]["slug"]


def test_i36_ac5_values_come_from_the_value_keys():
    """I36-AC5: brand 7 holds its value keys and its Yoast title, and its industry is `insurance`.

    Planted fault: the import reads the underscore-prefixed twin of each key.
    Source: ported from run 5 F27 and run 1 N22 (each value key against its underscore twin).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aw
    """
    flush()
    imported()
    _, rows = dump()
    brands = [row for row in rows_of(rows, "brand") if row["wp_post_id"] == 7]
    assert len(brands) == 1, brands
    acme = brands[0]
    assert acme["website_url"] == "https://acme-insurance.example.com", acme["website_url"]
    assert acme["founded_year"] == 1985, acme["founded_year"]
    assert acme["headquarters"] == "Hartford, CT", acme["headquarters"]
    assert acme["wp_average_rating"] == "4.2", acme["wp_average_rating"]
    assert acme["seo_title"] == "Acme Insurance Reviews - Auto, Home & Umbrella Coverage", acme["seo_title"]
    industries = {row["pk"]: row["slug"] for row in rows_of(rows, "industry")}
    assert industries.get(acme["industry"]) == "insurance", industries


def test_i36_ac6_dates_are_the_stored_utc_time():
    """I36-AC6: review 23 has `published_at` `2026-05-19T20:29:31Z`.

    Planted fault: the stored time is read as local time in `America/Denver`.
    Source: ported from run 1 N09 (`post_date_gmt` read as UTC).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-f
    """
    flush()
    imported()
    _, rows = dump()
    reviews = [row for row in rows_of(rows, "review") if row["wp_post_id"] == 23]
    assert len(reviews) == 1, reviews
    assert reviews[0]["published_at"] == "2026-05-19T20:29:31Z", reviews[0]["published_at"]


def test_i36_ac7_every_body_html_equals_the_stored_content():
    """I36-AC7: all 65 `body_html` values equal their `post_content` in the source.

    Planted fault: the body is HTML-escaped before it is stored.
    Source: ported from run 1 N14 (each body compared with `post_content`).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-i
    """
    flush()
    imported()
    source = {
        int(post_id): binascii.unhexlify(content).decode("utf-8")
        for post_id, content in sql(
            "SELECT ID, HEX(post_content) FROM wp_posts "
            "WHERE post_type IN ('brand', 'review') AND post_status = 'publish'"
        )
    }
    assert len(source) == 65, len(source)
    _, rows = dump()
    stored = {row["wp_post_id"]: row["body_html"] for row in rows_of(rows, "brand") + rows_of(rows, "review")}
    equal = [post_id for post_id, content in source.items() if stored.get(post_id) == content]
    assert len(equal) == 65, f"{65 - len(equal)} bodies differ, for example {sorted(set(source) - set(equal))[:5]}"


def test_i36_ac8_body_text_puts_a_space_where_a_tag_was():
    """I36-AC8: brand 7's `body_text` holds no `<` and reads "agents. Acme is best known" across a paragraph break.

    Planted fault: tags are removed with nothing put in their place, so two paragraphs run together.
    Source: ported from run 1 N14 (the plain text made from the stored HTML).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-i
    """
    flush()
    imported()
    _, rows = dump()
    brands = [row for row in rows_of(rows, "brand") if row["wp_post_id"] == 7]
    assert len(brands) == 1, brands
    text = brands[0]["body_text"]
    assert "<" not in text, text[:200]
    assert text.startswith("Acme Insurance is a long-running"), text[:80]
    assert "agents. Acme is best known" in text, text[:400]


def test_i36_ac9_the_short_description_is_22_words():
    """I36-AC9: `acme-insurance` gets its first 22 words, ending in `…`, as its short description.

    Planted fault: the short description is left empty.
    Source: ported from run 6 F04 (the card text cut to 22 words).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-g
    """
    flush()
    imported()
    rows = by_slug()
    assert "acme-insurance" in rows, sorted(rows)
    assert rows["acme-insurance"]["short_description"] == (
        "Acme Insurance is a long-running general-lines insurer offering auto, home, and umbrella "
        "coverage across 38 US states. The company was founded in…"
    ), rows["acme-insurance"]["short_description"]


def test_i36_ac10_locations_stay_on_each_review():
    """I36-AC10: eight reviewers, users 2 to 9, and user 2's reviews hold three different locations.

    Planted fault: one location is kept for each reviewer and copied to all of that reviewer's reviews.
    Source: ported from run 7 S03 (distinct locations per user over that user's reviews).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-c
    """
    flush()
    imported()
    _, rows = dump()
    reviewers = {row["pk"]: row["wp_user_id"] for row in rows_of(rows, "reviewer")}
    assert sorted(reviewers.values()) == list(range(2, 10)), sorted(reviewers.values())
    user_2 = [pk for pk, wp_user_id in reviewers.items() if wp_user_id == 2]
    locations = {row["reviewer_location"] for row in rows_of(rows, "review") if row["reviewer"] in user_2}
    assert len(locations) == 3, locations


def test_i36_ac11_the_source_is_only_read():
    """I36-AC11: `CHECKSUM TABLE` on the six source tables reads the same before and after an import.

    Planted fault: the import writes a marker row to the source.
    Source: ported from run 7 S34 (content checksums before and after).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
    """
    flush()
    statement = "CHECKSUM TABLE " + ", ".join(SOURCE_TABLES) + ";"
    before = sql(statement)
    assert len(before) == 6, before
    imported()
    after = sql(statement)
    assert after == before, (before, after)


def test_i36_ac12_the_switch_off_refuses():
    """I36-AC12: with `WP_IMPORT_ENABLED` unset the import exits `2`, names the switch, and writes nothing.

    Planted fault: the switch is not checked.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d11-one-cut-over-then-django-owns-every-row
    """
    flush()
    code, output = run_import(enabled=False)
    assert code == 2, f"import exited {code}: {output[-800:]!r}"
    assert "WP_IMPORT_ENABLED" in output, output[-800:]
    assert brand_list()["count"] == 0


def test_i36_ac13_django_keeps_its_short_description():
    """I36-AC13: after an edit in Django and a new title in the source, a run takes the title and keeps the edit.

    Planted fault: an update writes every field.
    Source: ported from run 4 F34 (an edit in Django, then a re-import).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-k
    """
    flush()
    with scratch() as database:
        imported(database=database)
        done = docker(
            "exec",
            "-T",
            "web",
            "python",
            "manage.py",
            "shell",
            "-c",
            "from catalog.models import Brand; "
            "Brand.objects.filter(wp_post_id=7).update(short_description='Edited in Django.')",
        )
        assert done.returncode == 0, done.stderr[-600:]
        change("UPDATE wp_posts SET post_title = 'Acme Insurance Group' WHERE ID = 7;")
        imported(database=database)
    rows = by_slug()
    assert "acme-insurance" in rows, sorted(rows)
    assert rows["acme-insurance"]["name"] == "Acme Insurance Group", rows["acme-insurance"]["name"]
    assert rows["acme-insurance"]["short_description"] == "Edited in Django.", rows["acme-insurance"]


def test_i36_ac14_an_update_refreshes_the_hash():
    """I36-AC14: after a new title, one run updates one brand, and the next updates none.

    Planted fault: the stored hash is not refreshed on update.
    Source: ported from run 5 F39 (a source edit, then two runs compared).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-j
    """
    flush()
    with scratch() as database:
        imported(database=database)
        change("UPDATE wp_posts SET post_title = 'Acme Insurance Group' WHERE ID = 7;")
        first = summary(imported(database=database))
        second = summary(imported(database=database))
    assert first["brands"] == counts(updated=1, unchanged=4), first["brands"]
    assert second["brands"] == counts(unchanged=5), second["brands"]


def test_i36_ac15_one_bad_rating_is_one_rejected_row():
    """I36-AC15: a rating of `abc` on review 12 rejects that row alone, exit `1`, and the rest is imported.

    Planted fault: the first bad row ends the run and nothing is written.
    Source: ported from run 6 F22 (`rating = 'abc'` on one review).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    flush()
    with scratch("UPDATE wp_postmeta SET meta_value = 'abc' WHERE post_id = 12 AND meta_key = 'rating';") as database:
        code, output = run_import(database=database)
    assert code == 1, f"import exited {code}: {output[-800:]!r}"
    reviews = summary(output)["reviews"]
    assert (reviews["created"], reviews["rejected"]) == (59, 1), reviews
    assert any(line.startswith("rejected review wp_post_id=12:") for line in output.splitlines()), output[-800:]
    assert acme_review_count() == 11


def test_i36_ac16_a_draft_brand_is_skipped_with_its_reviews():
    """I36-AC16: with brand 11 a draft, four brands and 48 reviews import, the rest are skipped, exit `0`.

    Planted fault: the status is not checked, so the draft is imported.
    Source: ported from run 7 S11 (a brand taken out of `publish`, its reviews followed).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-o
    """
    flush()
    with scratch("UPDATE wp_posts SET post_status = 'draft' WHERE ID = 11;") as database:
        code, output = run_import(database=database)
    assert code == 0, f"import exited {code}: {output[-800:]!r}"
    lines = summary(output)
    assert (lines["brands"]["created"], lines["brands"]["skipped"]) == (4, 1), lines["brands"]
    assert (lines["reviews"]["created"], lines["reviews"]["skipped"]) == (48, 12), lines["reviews"]
    assert brand_list()["count"] == 4


def test_i36_ac17_a_brand_with_two_industries_is_rejected():
    """I36-AC17: a second industry on brand 7 rejects it, skips its 12 reviews, and exits `1`.

    Planted fault: the first term is taken and the brand is imported.
    Source: ported from run 6 F05 (a brand given a second industry term).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-h
    """
    flush()
    second_term = (
        "INSERT INTO wp_term_relationships (object_id, term_taxonomy_id, term_order) "
        "SELECT 7, tt.term_taxonomy_id, 0 FROM wp_term_taxonomy tt JOIN wp_terms t ON t.term_id = tt.term_id "
        "WHERE tt.taxonomy = 'industry' AND t.slug = 'telecom';"
    )
    with scratch(second_term) as database:
        code, output = run_import(database=database)
    assert code == 1, f"import exited {code}: {output[-800:]!r}"
    lines = summary(output)
    assert (lines["brands"]["created"], lines["brands"]["rejected"]) == (4, 1), lines["brands"]
    assert lines["reviews"]["skipped"] == 12, lines["reviews"]
    assert brand_list()["count"] == 4


def test_i36_ac18_a_review_whose_author_is_gone_is_rejected():
    """I36-AC18: review 12 with author `999`, whom no user is, is rejected, and 59 reviews import.

    Planted fault: a reviewer with an empty name is made up for it.
    Source: ported from run 1 N13 (a review whose author has no user row).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
    """
    flush()
    with scratch("UPDATE wp_posts SET post_author = 999 WHERE ID = 12;") as database:
        code, output = run_import(database=database)
    assert code == 1, f"import exited {code}: {output[-800:]!r}"
    assert any(line.startswith("rejected review wp_post_id=12:") for line in output.splitlines()), output[-800:]
    assert summary(output)["reviews"]["created"] == 59


DELETE_REVIEW_12 = ("DELETE FROM wp_postmeta WHERE post_id = 12;", "DELETE FROM wp_posts WHERE ID = 12;")


def test_i36_ac19_a_deleted_row_is_kept_and_counted_missing():
    """I36-AC19: with review 12 gone from the source, a run counts it missing, prunes nothing, and keeps it.

    Planted fault: every import deletes what the source no longer holds.
    Source: ported from run 4 F33 (a delete in WordPress, then a re-import with the defaults).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
    """
    flush()
    with scratch() as database:
        imported(database=database)
        change(*DELETE_REVIEW_12)
        code, output = run_import(database=database)
    assert code == 0, f"import exited {code}: {output[-800:]!r}"
    reviews = summary(output)["reviews"]
    assert (reviews["missing"], reviews["pruned"]) == (1, 0), reviews
    assert acme_review_count() == 12


def test_i36_ac20_prune_deletes_the_missing_row():
    """I36-AC20: with review 12 gone from the source, a run with `--prune` prunes it.

    Planted fault: `--prune` is accepted and ignored.
    Source: ported from run 4 F33 (a re-import with pruning after a delete).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
    """
    flush()
    with scratch() as database:
        imported(database=database)
        change(*DELETE_REVIEW_12)
        output = imported("--prune", database=database)
    assert summary(output)["reviews"]["pruned"] == 1, summary(output)["reviews"]
    assert acme_review_count() == 11


def test_i36_ac21_prune_refuses_an_empty_source():
    """I36-AC21: with every review gone from the source, `--prune` exits `2` and the catalog keeps its reviews.

    Planted fault: an empty source empties the catalog and the command exits `0`.
    Source: ported from run 4 F36 (an import from an empty source with pruning on).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
    """
    flush()
    with scratch() as database:
        imported(database=database)
        change(
            "DELETE pm FROM wp_postmeta pm JOIN wp_posts p ON p.ID = pm.post_id WHERE p.post_type = 'review';",
            "DELETE FROM wp_posts WHERE post_type = 'review';",
        )
        code, output = run_import("--prune", database=database)
    assert code == 2, f"import exited {code}: {output[-800:]!r}"
    results = brand_list()["results"]
    assert [row["review_count"] for row in results] == [12] * 5, results


def test_i36_ac22_a_renamed_slug_leaves_a_redirect():
    """I36-AC22: a new slug for brand 7 shows in the list, and the old address answers `301` to the new one.

    Planted fault: the slug is updated and no redirect is recorded.
    Source: ported from run 4 F32 (a slug edited in WordPress, then a re-import).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-m
    """
    flush()
    with scratch() as database:
        imported(database=database)
        change("UPDATE wp_posts SET post_name = 'acme-insurance-group' WHERE ID = 7;")
        imported(database=database)
    assert "acme-insurance-group" in by_slug()
    status, headers, _ = get("/brand/acme-insurance/")
    assert status == 301, status
    assert headers.get("location", "").endswith("/brand/acme-insurance-group/"), headers.get("location")


def test_i36_ac23_an_unreachable_source_refuses_in_one_line():
    """I36-AC23: with a source host that does not exist, the import exits `2` within 30 seconds, in one line.

    Planted fault: the connection error is not caught.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
    """
    flush()
    started = time.monotonic()
    code, output = run_import(env={"WP_DB_HOST": "no-such-host.invalid"})
    elapsed = time.monotonic() - started
    assert code == 2, f"import exited {code}: {output[-800:]!r}"
    assert elapsed < 30, elapsed
    lines = output.strip().splitlines()
    assert len(lines) == 1, lines
    assert "Traceback" not in output, output[-800:]
    assert brand_list()["count"] == 0
