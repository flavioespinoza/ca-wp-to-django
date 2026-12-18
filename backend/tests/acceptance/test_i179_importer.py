"""Acceptance tests for issue #179: ten holes in the WordPress import, found by probing the finished build.

Each test checks one criterion, I179-AC1 to I179-AC13, from outside the app,
and names the hole it closes. A test that needs a changed source builds its
own scratch copy of the six tables the import reads and drops it, pass or
fail; no test writes to `wp`. Two tests put a trigger in the catalog's own
database, to hold an import still or to cut its connection, and drop it.

Every test empties the catalog first: never run this suite against a database
whose rows matter.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
"""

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
SCRATCH = "scratch_i179"
SOURCE_TABLES = ["wp_posts", "wp_postmeta", "wp_terms", "wp_term_taxonomy", "wp_term_relationships", "wp_users"]
TYPES = ["industries", "reviewers", "brands", "reviews"]
COUNTS = ["created", "updated", "unchanged", "rejected", "skipped", "missing", "pruned"]
SUMMARY_RE = re.compile(r"^(industries|reviewers|brands|reviews): " + ", ".join(rf"{c} (\d+)" for c in COUNTS) + "$")
SILENT_PORT = 33179
RAW_ERRORS = ("Traceback", "duplicate key", "unique constraint", "IntegrityError")

PRELUDE = """
import json
from django.contrib.redirects.models import Redirect
from django.utils import timezone
from catalog.models import Brand, Industry, Review, Reviewer


def out(value):
    print("RESULT " + json.dumps(value, default=str))


"""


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
    """Run SQL as root inside the `db` container and return its rows as lists of cells.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#rules-for-the-build
    """
    command = f'exec mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" -N -B {database}'
    done = docker("exec", "-T", "db", "sh", "-c", command, stdin=statements)
    assert done.returncode == 0, f"SQL on {database} exited {done.returncode}: {done.stderr[-600:]}"
    return [line.split("\t") for line in done.stdout.splitlines() if line]


def catalog_sql(statements):
    """Run SQL in the catalog's own PostgreSQL database and return its lines.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    command = 'exec psql -v ON_ERROR_STOP=1 -q -A -t -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
    done = docker("exec", "-T", "web-db", "sh", "-c", command, stdin=statements)
    assert done.returncode == 0, f"SQL on the catalog exited {done.returncode}: {done.stderr[-600:]}"
    return done.stdout.splitlines()


def flush():
    """Empty the catalog with `manage.py flush`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#acceptance-criteria
    """
    done = docker("exec", "-T", "web", "python", "manage.py", "flush", "--noinput")
    assert done.returncode == 0, f"Given failed: flush exited {done.returncode}: {done.stderr[-600:]}"


def orm(script):
    """Run a script through the Django ORM inside `web` and return the JSON it prints on its `RESULT` line.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#planting-rows-in-a-test
    """
    done = docker("exec", "-T", "web", "python", "manage.py", "shell", "-c", PRELUDE + script)
    assert done.returncode == 0, f"the ORM refused: {done.stderr[-600:]}"
    lines = [line for line in done.stdout.splitlines() if line.startswith("RESULT ")]
    assert lines, f"the script printed no RESULT line: {done.stdout[-400:]!r}"
    return json.loads(lines[-1][len("RESULT ") :])


def import_command(*flags, database=None, env=None, limit=240):
    """Return the `docker compose` words that run the import in `web`, ended after `limit` seconds.

    The limit runs inside the container, so an import that hangs is stopped there too; its exit code is then `124`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#settings
    """
    settings = {"WP_IMPORT_ENABLED": "1", **(env or {})}
    if database:
        settings["WP_DB_NAME"] = database
    words = ["exec", "-T"]
    for name, value in settings.items():
        words += ["-e", f"{name}={value}"]
    return [*words, "web", "timeout", str(limit), "python", "manage.py", "import_wordpress", *flags]


def run_import(*flags, **options):
    """Run the import; return its exit code and its output, both streams in one.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
    """
    done = docker(*import_command(*flags, **options))
    return done.returncode, done.stdout + done.stderr


def imported(*flags, **options):
    """Run the import and fail the test unless it exits `0`; return its output.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    code, output = run_import(*flags, **options)
    assert code == 0, f"import exited {code}: {output[-1200:]}"
    return output


def summary(output):
    """Return the four summary lines of an import's output as `{type: {count name: number}}`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
    """
    found = {}
    for line in output.splitlines():
        match = SUMMARY_RE.match(line.strip())
        if match:
            found[match.group(1)] = dict(zip(COUNTS, (int(n) for n in match.groups()[1:]), strict=True))
    assert list(found) == TYPES, f"summary lines not found in order: {output[-1200:]}"
    return found


def counts(**nonzero):
    """Return one type's counts: every count `0` except those given.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
    """
    return {name: nonzero.get(name, 0) for name in COUNTS}


def line_for(output, start):
    """Return the one output line that starts with `start`; fail the test when there is not exactly one.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
    """
    lines = [line for line in output.splitlines() if line.startswith(start)]
    assert len(lines) == 1, f"{len(lines)} lines start with {start!r}: {output[-1200:]}"
    return lines[0]


def refused_in_one_line(code, output):
    """Fail the test unless the import exited `2` with one line, no summary, and no stack trace; return the line.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
    """
    lines = [line for line in output.splitlines() if line.strip()]
    assert code == 2 and len(lines) == 1, f"exit code {code}, {len(lines)} lines: {output[-1200:]}"
    return lines[0]


def get(path):
    """Send one GET with no redirect following; return its status, its `Location`, and its body as text.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#contract
    """
    parts = urlsplit(BASE_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=15.0)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        return resp.status, resp.getheader("Location") or "", resp.read().decode("utf-8")
    except (OSError, http.client.HTTPException) as exc:
        pytest.fail(f"no HTTP answer from {BASE_URL}{path}: {exc}")
    finally:
        conn.close()


def brand_slugs():
    """Return `{WordPress id: slug}` for every imported brand in the catalog.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#the-models
    """
    pairs = orm("out(list(Brand.objects.filter(wp_post_id__isnull=False).values_list('wp_post_id', 'slug')))")
    return dict(pairs)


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


def set_meta(post_id, key, value):
    """Return the SQL that sets one postmeta value, sent as UTF-8 bytes so no client setting can change it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    text = f"CONVERT(UNHEX('{value.encode().hex()}') USING utf8mb4)"
    return f"UPDATE wp_postmeta SET meta_value = {text} WHERE post_id = {post_id} AND meta_key = '{key}';"


def set_slug(post_id, slug):
    """Return the SQL that sets one post's slug.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return f"UPDATE wp_posts SET post_name = '{slug}' WHERE ID = {post_id};"


def delete_post(post_id):
    """Return the SQL that deletes one post with its meta and its terms, as WordPress does.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return (
        f"DELETE FROM wp_posts WHERE ID = {post_id}; DELETE FROM wp_postmeta WHERE post_id = {post_id}; "
        f"DELETE FROM wp_term_relationships WHERE object_id = {post_id};"
    )


def copy_brand(old_id, new_id, title):
    """Return the SQL that makes brand `new_id` a copy of `old_id`, slug included, under a new title.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return (
        f"CREATE TEMPORARY TABLE tb AS SELECT * FROM wp_posts WHERE ID = {old_id}; "
        f"UPDATE tb SET ID = {new_id}, post_title = '{title}'; INSERT INTO wp_posts SELECT * FROM tb; "
        "INSERT INTO wp_postmeta (post_id, meta_key, meta_value) "
        f"SELECT {new_id}, meta_key, meta_value FROM wp_postmeta WHERE post_id = {old_id}; "
        "INSERT INTO wp_term_relationships (object_id, term_taxonomy_id, term_order) "
        f"SELECT {new_id}, term_taxonomy_id, term_order FROM wp_term_relationships WHERE object_id = {old_id};"
    )


@contextmanager
def on_insert(table, statement):
    """Run one PL/pgSQL statement before every insert into a catalog table, while the block runs.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """
    drop = "DROP FUNCTION IF EXISTS i179_on_insert() CASCADE;"
    try:
        catalog_sql(
            f"{drop}\nCREATE FUNCTION i179_on_insert() RETURNS trigger LANGUAGE plpgsql AS "
            f"$$ BEGIN {statement} RETURN NEW; END $$;\n"
            f"CREATE TRIGGER i179 BEFORE INSERT ON {table} FOR EACH ROW EXECUTE FUNCTION i179_on_insert();"
        )
        yield
    finally:
        catalog_sql(drop)


def test_i179_ac1_a_rating_that_is_no_number_rejects_its_brand_alone():
    """I179-AC1 (hole 8): stored averages `NaN`, `Infinity`, and `42.5` reject their own brands; the rest import.

    Planted fault: the finite check is removed, so one `NaN` ends the run with a stack trace.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    flush()
    bad = {7: "NaN", 8: "Infinity", 9: "42.5"}
    with scratch(*(set_meta(post_id, "average_rating", value) for post_id, value in bad.items())) as database:
        code, output = run_import(database=database)
    assert code == 1 and "Traceback" not in output, f"exit code {code}: {output[-1200:]}"
    for post_id, value in bad.items():
        line = line_for(output, f"rejected brand wp_post_id={post_id}:")
        assert "average_rating" in line and value in line, line
    out = summary(output)
    assert out["brands"] == counts(created=2, rejected=3), out["brands"]
    assert out["reviews"] == counts(created=24, skipped=36), out["reviews"]


def test_i179_ac2_every_review_a_prune_deletes_is_counted():
    """I179-AC2 (hole 13): a brand put back to draft takes its 12 reviews with it, and the summary counts all 12.

    A plain run warns first: the 12 read `missing` and stay. One of them is
    then made wrong in the source, so only the delete of its brand reaches it.

    Planted fault: the reviews deleted with their brand are not counted.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
    """
    flush()
    with scratch() as database:
        imported(database=database)
        change("UPDATE wp_posts SET post_status = 'draft' WHERE ID = 11;")
        plain = summary(imported(database=database))
        assert plain["brands"] == counts(unchanged=4, skipped=1, missing=1), plain["brands"]
        assert plain["reviews"] == counts(unchanged=48, skipped=12, missing=12), plain["reviews"]
        assert orm("out(Review.objects.count())") == 60
        change(set_meta(60, "rating", "abc"))
        code, output = run_import("--prune", database=database)
    assert code == 1, f"exit code {code}: {output[-1200:]}"
    out = summary(output)
    assert out["brands"] == counts(unchanged=4, skipped=1, missing=1, pruned=1), out["brands"]
    assert out["reviews"] == counts(unchanged=48, rejected=1, skipped=11, missing=12, pruned=12), out["reviews"]
    assert "wp_post_id=11" in line_for(output, "pruned review wp_post_id=60:")
    assert orm("out(Review.objects.count())") == 48


def test_i179_ac3_a_password_protected_post_is_not_published():
    """I179-AC3 (hole 28): a protected brand, its reviews, and a protected review are skipped, and shown nowhere.

    A review protected after it was imported stays until `--prune`, as any
    unpublished row does (decision 220.14). The password is never printed.

    Planted fault: `post_password` is not read.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-o
    """
    flush()
    protect = "UPDATE wp_posts SET post_password = 'hush-hush' WHERE ID IN ({});"
    with scratch(protect.format("11, 12")) as database:
        first = imported(database=database)
        out = summary(first)
        assert out["brands"] == counts(created=4, skipped=1), out["brands"]
        assert out["reviews"] == counts(created=47, skipped=13), out["reviews"]
        for kind, post_id in (("brand", 11), ("review", 12)):
            line = line_for(first, f"skipped {kind} wp_post_id={post_id}:")
            assert "password" in line, line
        assert get("/brand/urbanretail-co/")[0] == 404
        change(protect.format("13"))
        plain = imported(database=database)
        assert summary(plain)["reviews"] == counts(unchanged=46, skipped=14, missing=1), plain[-600:]
        pruned = imported("--prune", database=database)
        assert summary(pruned)["reviews"] == counts(unchanged=46, skipped=14, missing=1, pruned=1), pruned[-600:]
    assert "hush-hush" not in first + plain + pruned, "the output holds the post's password"
    assert orm("out(Review.objects.filter(wp_post_id__in=[12, 13]).count())") == 0


def test_i179_ac4_a_second_import_at_once_is_refused():
    """I179-AC4 (hole 19): while one import runs, a second exits `2` in one line and rejects nothing.

    A trigger makes each new industry wait, so the first run is still writing
    when the second starts. A run after both finds nothing to do.

    Planted fault: no lock is taken.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    flush()
    with on_insert("catalog_industry", "PERFORM pg_sleep(3);"):
        first = subprocess.Popen(
            ["docker", "compose", *import_command()],
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            deadline = time.monotonic() + 60
            while catalog_sql("SELECT count(*) FROM pg_stat_activity WHERE wait_event = 'PgSleep';") != ["1"]:
                assert time.monotonic() < deadline and first.poll() is None, "Given failed: the first run never wrote"
                time.sleep(0.2)
            code, output = run_import()
        finally:
            first_output = first.communicate(timeout=240)[0]
    assert first.returncode == 0, f"the first run exited {first.returncode}: {first_output[-1200:]}"
    assert summary(first_output)["reviews"] == counts(created=60), first_output[-600:]
    assert "another import" in refused_in_one_line(code, output)
    assert summary(imported())["reviews"] == counts(unchanged=60)


def test_i179_ac5_a_catalog_database_that_is_down_refuses_in_one_line():
    """I179-AC5 (hole 17): with the catalog's database unreachable, the import exits `2` with one plain line.

    Planted fault: the connection error is not caught.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    code, output = run_import(env={"WEB_DB_PORT": "1"})
    line = refused_in_one_line(code, output)
    assert "catalog database" in line and "nothing was written" in line, line
    assert "web-db" not in line, f"the line names the database host: {line}"


def test_i179_ac6_a_catalog_database_lost_halfway_is_said_in_one_line():
    """I179-AC6 (hole 17): an import whose database goes away at the brands exits `2` in one line; the next finishes.

    Planted fault: a lost connection is taken for a bad row.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    flush()
    with on_insert("catalog_brand", "PERFORM pg_terminate_backend(pg_backend_pid());"):
        code, output = run_import()
    line = refused_in_one_line(code, output)
    assert "catalog database" in line and "run the import again" in line, line
    out = summary(imported())
    assert out["industries"] == counts(unchanged=5), out["industries"]
    assert out["brands"] == counts(created=5) and out["reviews"] == counts(created=60), out


def test_i179_ac7_a_number_is_plain_digits_and_a_year_is_a_year():
    """I179-AC7 (hole 4): full-width digits, a negative year, and a year before 1800 are refused and named.

    WordPress's own field takes a founded year from 1800 to 2100. The value is
    never turned into another one: the row is rejected with what it holds.

    Planted fault: any digit Python knows is read as a number.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    flush()
    years = {7: "１９８５", 8: "-50", 9: "1799"}
    changes = [set_meta(post_id, "founded_year", value) for post_id, value in years.items()]
    changes += [set_meta(10, "average_rating", "４.２"), set_meta(11, "founded_year", "1800")]
    with scratch(*changes) as database:
        code, output = run_import(database=database)
    assert code == 1, f"exit code {code}: {output[-1200:]}"
    for post_id, value in years.items():
        line = line_for(output, f"rejected brand wp_post_id={post_id}:")
        assert "founded_year" in line and value in line, line
    line = line_for(output, "rejected brand wp_post_id=10:")
    assert "average_rating" in line and "４.２" in line, line
    assert orm("out(list(Brand.objects.values_list('wp_post_id', 'founded_year')))") == [[11, 1800]]


def test_i179_ac8_a_source_that_never_answers_is_given_up_on():
    """I179-AC8 (hole 12): a source that takes the connection and never speaks is refused within 60 seconds.

    Planted fault: the source connection has no read limit, so the import waits for ever.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ba
    """
    listen = f"import socket, time; s = socket.create_server(('127.0.0.1', {SILENT_PORT})); time.sleep(90)"
    docker("exec", "-d", "web", "python", "-c", listen)
    probe = (
        "import socket, time\n"
        "for _ in range(100):\n"
        "    try:\n"
        f"        socket.create_connection(('127.0.0.1', {SILENT_PORT}), 1).close()\n"
        "        break\n"
        "    except OSError:\n"
        "        time.sleep(0.1)\n"
        "else:\n"
        "    raise SystemExit(1)\n"
    )
    assert docker("exec", "-T", "web", "python", "-c", probe).returncode == 0, "Given failed: nothing listens"
    code, output = run_import(env={"WP_DB_HOST": "127.0.0.1", "WP_DB_PORT": str(SILENT_PORT)}, limit=60)
    assert "WordPress database" in refused_in_one_line(code, output)


def test_i179_ac9_a_brand_made_again_takes_its_place_in_one_run():
    """I179-AC9 (hole 36): brand 11 is deleted and made again as 900 on the same slug; one plain run brings 900 over.

    Half of the old reviews now name brand 900, five still name 11, and one is
    gone. The plain run deletes nothing: the six that are not 900's stay and
    read `missing`, and the text edited in Django survives. `--prune` deletes
    those six and only those.

    Planted fault: the new brand is written as a new row, and the stale row's slug refuses it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
    """
    flush()
    with scratch() as database:
        imported(database=database)
        orm("out(Brand.objects.filter(wp_post_id=11).update(short_description='Edited in Django.'))")
        change(
            copy_brand(11, 900, "UrbanRetail Again"),
            delete_post(11),
            "UPDATE wp_postmeta SET meta_value = '900' WHERE meta_key = 'brand' AND post_id BETWEEN 60 AND 65;",
            delete_post(71),
        )
        output = imported(database=database)
        out = summary(output)
        assert out["brands"] == counts(updated=1, unchanged=4), out["brands"]
        assert out["reviews"] == counts(updated=6, unchanged=48, skipped=5, missing=6), out["reviews"]
        assert "wp_post_id=900" in line_for(output, "replaced brand wp_post_id=11 "), output[-1200:]
        assert "6 reviews" in line_for(output, "kept on brand wp_post_id=900:"), output[-1200:]
        assert orm("out(Review.objects.count())") == 60, "a plain run deleted reviews"
        fields = "'wp_post_id', 'name', 'short_description'"
        brand = orm(f"out(list(Brand.objects.filter(slug='urbanretail-co').values_list({fields})))")
        assert brand == [[900, "UrbanRetail Again", "Edited in Django."]]
        out = summary(imported("--prune", database=database))
        assert out["brands"] == counts(unchanged=5), out["brands"]
        assert out["reviews"] == counts(unchanged=54, skipped=5, missing=6, pruned=6), out["reviews"]
    held = orm("out(sorted(Review.objects.filter(brand__wp_post_id=900).values_list('wp_post_id', flat=True)))")
    assert held == [60, 61, 62, 63, 64, 65]


def test_i179_ac10_a_known_brand_takes_a_stale_slug_only_when_prune_may_free_it():
    """I179-AC10 (hole 36): brand 10 is renamed to the slug of brand 11, which is gone with its reviews.

    Two catalog rows want one address, so one must go, and only `--prune`
    deletes. A plain run says so and deletes nothing. `--prune` keeps brand 11
    while it holds a review made in this app, then frees the slug in one run.

    Planted fault: the stale row is deleted only after the brands are written.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-l
    """
    flush()
    start = "rejected brand wp_post_id=10:"
    with scratch() as database:
        imported(database=database)
        change(*(delete_post(post_id) for post_id in (11, *range(60, 72))), set_slug(10, "urbanretail-co"))
        code, output = run_import(database=database)
        assert code == 1 and not any(raw in output for raw in RAW_ERRORS), f"exit code {code}: {output[-1200:]}"
        line = line_for(output, start)
        assert "wp_post_id=11" in line and "--prune" in line, line
        assert orm("out([Brand.objects.count(), Review.objects.count()])") == [5, 60], "a plain run deleted rows"
        orm(
            "Review.objects.create(brand=Brand.objects.get(wp_post_id=11), reviewer=Reviewer.objects.first(), "
            "title='Native', slug='native', body_html='<p>Kept</p>', rating=5, reviewer_name='N', "
            "published_at=timezone.now())\nout(1)"
        )
        code, output = run_import("--prune", database=database)
        assert code == 1, f"exit code {code}: {output[-1200:]}"
        assert "made in this app" in line_for(output, start)
        assert brand_slugs()[11] == "urbanretail-co"
        orm("Review.objects.filter(slug='native').delete()\nout(1)")
        out = summary(imported("--prune", database=database))
    assert out["brands"] == counts(updated=1, unchanged=3, missing=1, pruned=1), out["brands"]
    slugs = brand_slugs()
    assert slugs[10] == "urbanretail-co" and 11 not in slugs, slugs
    status, location, _ = get("/brand/swiftstream-internet/")
    assert status == 301 and location.endswith("/brand/urbanretail-co/"), (status, location)


def test_i179_ac11_slugs_that_change_hands_converge_in_one_run():
    """I179-AC11 (hole 26): two brands swap slugs, then three pass theirs round, then one takes a slug just given up.

    Each change needs one run, every address shows the brand WordPress shows
    there, and no redirect is left on an address that a brand holds.

    Planted fault: the rows are written one by one in id order.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-m
    """
    flush()
    shadowed = (
        "held = [f'/brand/{slug}/' for slug in Brand.objects.values_list('slug', flat=True)]\n"
        "out(Redirect.objects.filter(old_path__in=held).count())"
    )
    steps = [
        {8: "homeshield-pro", 9: "primepath-bank"},
        {8: "swiftstream-internet", 9: "homeshield-pro", 10: "primepath-bank"},
        {7: "primepath-bank", 10: "swiftstream-fiber"},
    ]
    with scratch() as database:
        imported(database=database)
        expected = brand_slugs()
        for step in steps:
            change(*(set_slug(post_id, slug) for post_id, slug in step.items()))
            out = summary(imported(database=database))
            assert out["brands"] == counts(updated=len(step), unchanged=5 - len(step)), (step, out["brands"])
            expected |= step
            assert brand_slugs() == expected, step
            assert orm(shadowed) == 0, f"a redirect sits on a held address after {step}"
        assert summary(imported(database=database))["brands"] == counts(unchanged=5)
    assert "Acme Insurance Co." in get("/brand/primepath-bank/")[2]
    status, location, _ = get("/brand/acme-insurance/")
    assert status == 301 and location.endswith("/brand/primepath-bank/"), (status, location)


def test_i179_ac12_a_swap_with_one_bad_row_changes_neither():
    """I179-AC12 (hole 26): when one of two swapping brands does not fit, both keep what they had, each with its reason.

    Planted fault: the good row is written, and the slug it left is lost.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    flush()
    with scratch() as database:
        imported(database=database)
        before = brand_slugs()
        change(
            set_slug(8, "homeshield-pro"),
            set_slug(9, "primepath-bank"),
            "UPDATE wp_posts SET post_title = REPEAT('x', 300) WHERE ID = 9;",
        )
        code, output = run_import(database=database)
        assert code == 1 and not any(raw in output for raw in RAW_ERRORS), f"exit code {code}: {output[-1200:]}"
        assert summary(output)["brands"] == counts(unchanged=3, rejected=2), output[-1200:]
        assert "does not fit the catalog" in line_for(output, "rejected brand wp_post_id=9:")
        assert "wp_post_id=9" in line_for(output, "rejected brand wp_post_id=8:").split(":", 1)[1]
        assert brand_slugs() == before, "a rejected row was written"
        change("UPDATE wp_posts SET post_title = 'HomeShield Pro' WHERE ID = 9;")
        out = summary(imported(database=database))
    assert out["brands"] == counts(updated=2, unchanged=3), out["brands"]
    assert brand_slugs() == {**before, 8: "homeshield-pro", 9: "primepath-bank"}


def test_i179_ac13_a_slug_that_is_no_address_rejects_its_row():
    """I179-AC13 (hole 43): an empty slug, and one with a space, a slash, or a capital letter, reject their own rows.

    No page answers at such a slug, so the list would link to a dead page. A
    slug WordPress wrote for a non-Latin title, percent-encoded, is imported
    exactly as it is stored.

    Planted fault: the slug is stored without a look.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-e
    """
    flush()
    brands = {7: "", 8: "two words", 9: "one/two"}
    reviews = {48: "", 60: "three/four", 61: "Capital-Letter"}
    encoded = "%e6%9d%b1%e4%ba%ac-bank"
    changes = [set_slug(post_id, slug) for post_id, slug in {**brands, **reviews, 10: encoded}.items()]
    with scratch(*changes) as database:
        code, output = run_import(database=database)
    assert code == 1, f"exit code {code}: {output[-1200:]}"
    for kind, bad in (("brand", brands), ("review", reviews)):
        for post_id, slug in bad.items():
            line = line_for(output, f"rejected {kind} wp_post_id={post_id}:")
            assert "slug" in line and repr(slug) in line, line
    out = summary(output)
    assert out["brands"] == counts(created=2, rejected=3), out["brands"]
    assert out["reviews"] == counts(created=21, rejected=3, skipped=36), out["reviews"]
    assert brand_slugs() == {10: encoded, 11: "urbanretail-co"}
