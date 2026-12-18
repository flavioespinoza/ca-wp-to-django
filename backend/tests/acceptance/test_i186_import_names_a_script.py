"""Acceptance tests for issue #186, item H: the import names a script it finds in the company's text, and keeps it.

I186-H1 to I186-H4 run the import from outside the app. Every script is
planted in a scratch copy of the six tables the import reads, dropped after,
pass or fail; no test writes to `wp`.

Every test empties the catalog first: never run this suite against a database
whose rows matter.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
"""

import json
import re
import subprocess
from contextlib import contextmanager
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRATCH = "scratch_i186"
SOURCE_TABLES = ["wp_posts", "wp_postmeta", "wp_terms", "wp_term_taxonomy", "wp_term_relationships", "wp_users"]
TYPES = ["industries", "reviewers", "brands", "reviews"]
COUNTS = ["created", "updated", "unchanged", "rejected", "skipped", "missing", "pruned"]
SUMMARY_RE = re.compile(r"^(industries|reviewers|brands|reviews): " + ", ".join(rf"{c} (\d+)" for c in COUNTS) + "$")
MARK = "i186mark"
SCRIPT = f"Fine <script>{MARK}()</script> text"
TAG, HANDLER, ADDRESS = "a script tag", "an inline event handler", "a javascript: address"

PRELUDE = """
import json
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


def run_import(database=None):
    """Run the import; return its exit code and its output, both streams in one.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
    """
    words = ["exec", "-T", "-e", "WP_IMPORT_ENABLED=1"]
    if database:
        words += ["-e", f"WP_DB_NAME={database}"]
    done = docker(*words, "web", "python", "manage.py", "import_wordpress")
    return done.returncode, done.stdout + done.stderr


def notes(output):
    """Return the lines of an import's output that name a script, sorted.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
    """
    return sorted(line for line in output.splitlines() if line.startswith("noted "))


def note(kind, key, wp_id, place, what):
    """Return the line the import prints for one field.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
    """
    return f"noted {kind} {key}={wp_id}: {place} holds {what}; imported unchanged"


def text(value):
    """Return `value` as SQL, sent as UTF-8 bytes so no quote and no client setting can change it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return f"CONVERT(UNHEX('{value.encode().hex()}') USING utf8mb4)"


def set_post(post_id, column, value):
    """Return the SQL that sets one column of one post.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return f"UPDATE wp_posts SET {column} = {text(value)} WHERE ID = {post_id};"


def set_meta(post_id, key, value):
    """Return the SQL that gives one post one value of a postmeta key.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d28-import-tests-use-a-scratch-database-never-the-shipped-one
    """
    return (
        f"DELETE FROM wp_postmeta WHERE post_id = {post_id} AND meta_key = '{key}'; "
        f"INSERT INTO wp_postmeta (post_id, meta_key, meta_value) VALUES ({post_id}, '{key}', {text(value)});"
    )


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


def test_i186_h1_the_shipped_data_prints_nothing_new():
    """I186-H1: an import of the shipped data prints its four summary lines and nothing else.

    Planted fault: the import names every row that holds any HTML.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-i
    """
    flush()
    code, output = run_import()
    assert code == 0, f"exit code {code}: {output[-1200:]}"
    assert summary(output)["reviews"] == counts(created=60), output
    assert len(output.strip().splitlines()) == 4, output


def test_i186_h2_a_script_in_any_field_is_named_and_kept():
    """I186-H2: a script tag in each of the 13 texts the import stores is named by table, row, and field, and kept.

    The exit code and the counts are those of a clean run, the script itself is
    never printed, and a second run, which writes nothing, names them again.

    Planted fault: one field is left out of the search.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
    """
    flush()
    places = [
        ("industry", "wp_term_id", 2, "wp_terms.name"),
        ("industry", "wp_term_id", 2, "wp_terms.slug"),
        ("reviewer", "wp_user_id", 2, "wp_users.display_name"),
        ("brand", "wp_post_id", 7, "wp_posts.post_title"),
        ("brand", "wp_post_id", 7, "wp_posts.post_content"),
        ("brand", "wp_post_id", 7, "wp_postmeta.website_url"),
        ("brand", "wp_post_id", 7, "wp_postmeta.headquarters"),
        ("brand", "wp_post_id", 7, "wp_postmeta._yoast_wpseo_title"),
        ("brand", "wp_post_id", 7, "wp_postmeta._yoast_wpseo_metadesc"),
        ("review", "wp_post_id", 12, "wp_posts.post_title"),
        ("review", "wp_post_id", 12, "wp_posts.post_content"),
        ("review", "wp_post_id", 12, "wp_postmeta.reviewer_name"),
        ("review", "wp_post_id", 12, "wp_postmeta.reviewer_location"),
    ]
    changes = [
        f"UPDATE wp_terms SET name = {text(SCRIPT)}, slug = {text(SCRIPT)} WHERE term_id = 2;",
        f"UPDATE wp_users SET display_name = {text(SCRIPT)} WHERE ID = 2;",
    ]
    for kind, _, wp_id, place in places:
        table, field = place.split(".")
        if kind in ("brand", "review"):
            changes.append((set_post if table == "wp_posts" else set_meta)(wp_id, field, SCRIPT))
    with scratch(*changes) as database:
        code, output = run_import(database)
        again_code, again = run_import(database)
    expected = sorted(note(*place, TAG) for place in places)
    assert code == 0 and notes(output) == expected, f"exit code {code}: {output[-2400:]}"
    created = {"industries": 5, "reviewers": 8, "brands": 5, "reviews": 60}
    assert summary(output) == {kind: counts(created=number) for kind, number in created.items()}
    assert again_code == 0 and notes(again) == expected, f"exit code {again_code}: {again[-2400:]}"
    assert summary(again) == {kind: counts(unchanged=number) for kind, number in created.items()}
    assert MARK not in output + again, "the script itself was printed"
    stored = orm(
        """
brand, review = Brand.objects.get(wp_post_id=7), Review.objects.get(wp_post_id=12)
industry, reviewer = Industry.objects.get(wp_term_id=2), Reviewer.objects.get(wp_user_id=2)
out([industry.name, industry.slug, reviewer.display_name, brand.name, brand.body_html, brand.website_url,
     brand.headquarters, brand.seo_title, brand.seo_description, review.title, review.body_html,
     review.reviewer_name, review.reviewer_location])
"""
    )
    assert stored == [SCRIPT] * 13, stored


def test_i186_h3_handlers_and_javascript_addresses_are_named_however_they_are_written():
    """I186-H3: an inline event handler and a `javascript:` address are named in the forms a browser still runs.

    Capital letters, a tab or a character reference inside the word, no space
    or no closing bracket on the tag, a `>` inside a quoted value, and an
    address that is the whole field are all seen. Two kinds in one field share
    one line.

    Planted fault: only the lower-case word as typed is looked for.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
    """
    flush()
    bodies = {
        12: (f'<p onclick="{MARK}()">Hi</p>', HANDLER),
        13: (f'<IMG/SRC="x"/ONERROR={MARK}()>', HANDLER),
        14: (f'<img alt=">" onerror = {MARK}()>', HANDLER),
        15: (f"Text <img src=x onerror={MARK}()", HANDLER),
        16: (f'<a href="JavaScript:{MARK}()">one</a>', ADDRESS),
        17: (f'<a href=" java&#9;script&colon;{MARK}()">one</a>', ADDRESS),
        18: (f"<a href='javascript:{MARK}()' onfocus='{MARK}()'>one</a>", f"{HANDLER} and {ADDRESS}"),
        19: (f"Text <SCRIPT src=//x.example/{MARK}.js", TAG),
    }
    changes = [set_post(post_id, "post_content", body) for post_id, (body, _) in bodies.items()]
    changes.append(set_meta(7, "website_url", f"javascript: {MARK}()"))
    changes.append(set_meta(8, "headquarters", f"javascript:{MARK}()"))
    with scratch(*changes) as database:
        code, output = run_import(database)
    expected = [note("review", "wp_post_id", n, "wp_posts.post_content", what) for n, (_, what) in bodies.items()]
    expected.append(note("brand", "wp_post_id", 7, "wp_postmeta.website_url", ADDRESS))
    expected.append(note("brand", "wp_post_id", 8, "wp_postmeta.headquarters", ADDRESS))
    assert code == 0 and notes(output) == sorted(expected), f"exit code {code}: {output[-2400:]}"
    assert MARK not in output, "the script itself was printed"


def test_i186_h4_words_that_only_look_like_a_script_are_not_named():
    """I186-H4: text about scripts, plain HTML, and a row that is not imported print no such line.

    Planted fault: the words are looked for anywhere in the text.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#scripts-in-the-data
    """
    flush()
    harmless = [
        "JavaScript: The Good Parts, at http://example.com",
        "We set onclick=1 and 3 < 4, then onset = slow",
        "<p>Read the <scripture>text</scripture></p>",
        "Write &lt;script&gt; to show the word",
        '<a href="https://example.com/?q=javascript:1" title="on time=good">a link</a>',
    ]
    changes = [set_post(12 + n, "post_content", value) for n, value in enumerate(harmless)]
    changes.append(set_post(20, "post_title", harmless[0]))
    changes.append(set_post(21, "post_content", SCRIPT))
    changes.append("UPDATE wp_posts SET post_status = 'private' WHERE ID = 21;")
    with scratch(*changes) as database:
        code, output = run_import(database)
    assert code == 0 and notes(output) == [], f"exit code {code}: {output[-2400:]}"
    assert summary(output)["reviews"] == counts(created=59, skipped=1), output[-600:]
