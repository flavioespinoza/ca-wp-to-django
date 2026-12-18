"""Acceptance tests for module 320, the account import (issue #33).

Each test checks one criterion, I33-AC1 to I33-AC15, from outside, using only
what build rule A of the spec allows: the login endpoint over HTTP;
`import_wp_users`, `flush`, `dumpdata`, and the operator commands of module 310
through `docker compose exec` in the `auth` service; and, inside `db` as root,
`SELECT` and `CHECKSUM TABLE` on `wp` and a scratch database. No test writes to
`wp`. A test that needs a changed source builds its own scratch copy of the two
tables the import reads and drops it, pass or fail.

The role and the subject of an access token are read by decoding the payload
of the token the login returned; checking its signature is module 310's proof.

Every test empties the auth service's accounts first: never run this suite
against a database whose accounts matter. The compose project name is never
written here: export `COMPOSE_PROJECT_NAME` in the shell that runs the tests
when more than one stack shares the machine.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#acceptance-criteria
"""

import base64
import http.client
import json
import os
import secrets
import subprocess
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

AUTH_URL = os.environ.get("AUTH_URL", "http://localhost:8001")
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRATCH = "scratch_i33"
SOURCE_TABLES = ["wp_users", "wp_usermeta"]
SUMMARY_PREFIX = "accounts: "
REJECTED_USER_3 = "rejected account wp_user_id=3:"
HASH_PREFIXES = ("$wp$", "$P$")


def run(args, *, stdin=None, timeout=300):
    """Run a command from the repository root and return the finished process; never raises on a non-zero exit.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#rules-for-the-build
    """
    try:
        return subprocess.run(args, cwd=REPO_ROOT, input=stdin, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(args, 255, "", str(exc))


def explain(done):
    """Describe a finished command for an assertion message.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#rules-for-the-build
    """
    return f"{' '.join(str(a) for a in done.args)} exited {done.returncode}: {(done.stdout + done.stderr)[-800:]}"


def manage(*args, stdin=None, env=None):
    """Run one `manage.py` command in the `auth` container, with optional environment settings.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#rules-for-the-build
    """
    command = ["docker", "compose", "exec", "-T"]
    for key, value in (env or {}).items():
        command += ["-e", f"{key}={value}"]
    command += ["auth", "python", "manage.py", *args]
    return run(command, stdin=stdin)


def sql(statements, database="wp"):
    """Run SQL as root inside the `db` container and return its rows as lists of tab-separated cells.

    The root password is read inside the container from its own environment;
    the test never sees it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#rules-for-the-build
    """
    done = run(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "db",
            "sh",
            "-c",
            f'exec mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" -N -B {database}',
        ],
        stdin=statements,
    )
    assert done.returncode == 0, f"SQL on {database} exited {done.returncode}: {done.stderr[-600:]}"
    return [line.split("\t") for line in done.stdout.splitlines() if line]


@contextmanager
def scratch(*changes):
    """Build a scratch source: a copy of the two tables the import reads, changed by `changes`, dropped after.

    The `wp` account is granted `SELECT` on the copy, and the grant is taken
    back when the copy is dropped, pass or fail.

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


def flush():
    """Empty the auth service's database with `manage.py flush`, so each Given starts with no accounts.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#rules-for-the-build
    """
    done = manage("flush", "--noinput")
    assert done.returncode == 0, f"Given failed: flush did not run: {explain(done)}"


def run_import(enabled=True, database=None):
    """Run `manage.py import_wp_users` in `auth`; return its exit code and its output, both streams in one.

    `enabled` sets `WP_IMPORT_ENABLED=1`; `database` points the import at a
    scratch source with `WP_DB_NAME`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    env = {}
    if enabled:
        env["WP_IMPORT_ENABLED"] = "1"
    if database:
        env["WP_DB_NAME"] = database
    done = manage("import_wp_users", env=env)
    return done.returncode, done.stdout + done.stderr


def imported(database=None):
    """Run the import and fail the test unless it exits `0`; return its output.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    code, output = run_import(database=database)
    assert code == 0, f"import exited {code}: {output[-800:]!r}"
    return output


def lines_of(output):
    """Return the non-empty lines of an output, stripped.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    return [line.strip() for line in output.splitlines() if line.strip()]


def summary(output):
    """Return the import's last line and its four counts as a dict; the counts are empty when it is not the summary.

    The last line reads `accounts: created N, existing N, rejected N, missing N`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    lines = lines_of(output)
    last = lines[-1] if lines else ""
    counts = {}
    if last.startswith(SUMMARY_PREFIX):
        for part in last.removeprefix(SUMMARY_PREFIX).split(", "):
            name, _, number = part.partition(" ")
            if number.isdigit():
                counts[name] = int(number)
    return last, counts


def dump():
    """Return `manage.py dumpdata accounts` as its raw text and as parsed rows.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#rules-for-the-build
    """
    done = manage("dumpdata", "accounts")
    assert done.returncode == 0, f"dumpdata did not run: {explain(done)}"
    return done.stdout, json.loads(done.stdout)


def accounts():
    """Return the dumped accounts as `{username: fields}`, each with its `pk` added.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    _, rows = dump()
    found = {}
    for row in rows:
        if row.get("model") == "accounts.account":
            found[row["fields"]["username"]] = {**row["fields"], "pk": row["pk"]}
    return found


def new_password():
    """Return a fresh random password that Django's password validators accept.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
    """
    return f"Pw-{secrets.token_urlsafe(18)}"


def set_password(username):
    """Set a new password for an account with module 310's `set_password`, sent on standard input; return it.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    password = new_password()
    done = manage("set_password", username, stdin=password + "\n")
    assert done.returncode == 0, f"Given failed: set_password did not run: {explain(done)}"
    return password


def set_role(username, role):
    """Give an account a role with module 310's `set_role`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    done = manage("set_role", username, role)
    assert done.returncode == 0, f"Given failed: set_role did not run: {explain(done)}"


def create_account(username, role):
    """Make an account as an operator would, with module 310's `create_account`; return its password.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    password = new_password()
    done = manage("create_account", username, "--role", role, stdin=password + "\n")
    assert done.returncode == 0, f"Given failed: create_account did not run: {explain(done)}"
    return password


def login(username, password):
    """Call `POST /api/token/` with a name and a password; return the status and the decoded body.

    The status is 0 when nothing answers, so a test fails on its assertion.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """
    parts = urlsplit(AUTH_URL)
    conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=15)
    body = json.dumps({"username": username, "password": password}).encode()
    try:
        conn.request("POST", "/api/token/", body=body, headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        raw = resp.read()
        try:
            return resp.status, json.loads(raw)
        except ValueError:
            return resp.status, {}
    except (OSError, http.client.HTTPException):
        return 0, {}
    finally:
        conn.close()


def claims(body):
    """Decode the payload of the access token a login returned, without checking it; {} when there is none.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
    """
    token = body.get("access") if isinstance(body, dict) else None
    parts = token.split(".") if isinstance(token, str) else []
    if len(parts) != 3:
        return {}
    segment = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(segment))
    except ValueError:
        return {}


def source_roles():
    """Read every WordPress login and its stored roles value from `wp`, as run 1 N17 did.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
    """
    rows = sql(
        "SELECT u.user_login, m.meta_value FROM wp_users u "
        "LEFT JOIN wp_usermeta m ON m.user_id = u.ID AND m.meta_key = 'wp_capabilities' ORDER BY u.ID;"
    )
    return {row[0]: row[1] for row in rows}


def test_i33_ac1_every_user_is_imported():
    """I33-AC1: the shipped source imports with exit 0 and `accounts: created 9, existing 0, rejected 0, missing 0`.

    Planted fault: only the authors of published reviews are read, so `admin` is left out.
    Source: ported from run 1 N17 (every row of the users table, against the role query).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
    """
    flush()
    code, output = run_import()
    last, _ = summary(output)
    assert code == 0, f"import exited {code}: {output[-800:]!r}"
    assert last == "accounts: created 9, existing 0, rejected 0, missing 0", last
    assert sorted(accounts()) == sorted(source_roles()), sorted(accounts())


def test_i33_ac2_roles_are_mapped():
    """I33-AC2: `admin` is an `editor` and the other eight are `reader`.

    Planted fault: the WordPress role is not read and everyone is a reader.
    Source: ported from run 1 N17 (one administrator and eight subscribers in `wp_capabilities`).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
    """
    flush()
    imported()
    roles = {name: fields["role"] for name, fields in accounts().items()}
    source = source_roles()
    assert '"administrator"' in source.get("admin", ""), source
    expected = {name: ("editor" if name == "admin" else "reader") for name in source}
    assert len(expected) == 9, expected
    assert roles == expected, roles


def test_i33_ac3_the_fields_are_copied():
    """I33-AC3: `sarah_k` has `wp_user_id` 2, the display name "Sarah K.", her email, and is active.

    Planted fault: the display name is left empty.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    flush()
    imported()
    sarah = accounts().get("sarah_k")
    assert sarah is not None, "no account for sarah_k"
    assert sarah["wp_user_id"] == 2, sarah["wp_user_id"]
    assert sarah["display_name"] == "Sarah K.", sarah["display_name"]
    assert sarah["email"] == "sarah@example.com", sarah["email"]
    assert sarah["is_active"] is True, sarah["is_active"]


def test_i33_ac4_the_seeded_passwords_open_nothing():
    """I33-AC4: logging in as `admin` with `admin` and as `sarah_k` with `changeme` both answer 401.

    Planted fault: accounts are made with the seeded password.
    Source: ported from run 4 F60 (the seeded passwords tried at the auth service's login).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
    """
    flush()
    imported()
    assert set(accounts()) >= {"admin", "sarah_k"}, sorted(accounts())
    admin_status, _ = login("admin", "admin")
    sarah_status, _ = login("sarah_k", "changeme")
    assert (admin_status, sarah_status) == (401, 401), (admin_status, sarah_status)


def test_i33_ac5_no_wordpress_hash_is_carried():
    """I33-AC5: no value in the dump begins with `$wp$` or `$P$`.

    Planted fault: the WordPress hash is copied into the account.
    Source: ported from run 1 N18 (the stored hash format of every user).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
    """
    flush()
    imported()
    raw, rows = dump()
    assert len(rows) == 9, len(rows)
    carried = [
        (row["fields"].get("username"), key)
        for row in rows
        for key, value in row["fields"].items()
        if isinstance(value, str) and value.startswith(HASH_PREFIXES)
    ]
    assert carried == [], carried
    assert '"$wp$' not in raw and '"$P$' not in raw, "a WordPress hash is in the dump"


def test_i33_ac6_a_set_password_logs_in_with_the_mapped_role():
    """I33-AC6: after `set_password`, `admin` logs in with 200 and the access token's role is `editor`.

    Planted fault: imported accounts are made inactive.
    Source: ported from run 4 F60 (the control: a password set through Django's own hasher logs in).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
    """
    flush()
    imported()
    password = set_password("admin")
    status, body = login("admin", password)
    assert status == 200, (status, body)
    assert claims(body).get("role") == "editor", claims(body)


def test_i33_ac7_a_second_run_writes_nothing():
    """I33-AC7: a second run reads `created 0, existing 9`, and the dumps before and after it are the same bytes.

    Planted fault: every account is saved again with a new `uuid`.
    Source: ported from run 4 F68 (the user import run a second time).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ai
    """
    flush()
    imported()
    before, rows = dump()
    assert len(rows) == 9, len(rows)
    code, output = run_import()
    last, _ = summary(output)
    after, _ = dump()
    assert "created 0, existing 9" in last, (code, last)
    assert after == before, "the second run changed the accounts"


def test_i33_ac8_a_second_run_keeps_a_new_password_and_role():
    """I33-AC8: after a new password and the role `editor` for `sarah_k`, a second run leaves both: 200 and `editor`.

    Planted fault: a re-run sets the role from WordPress again and clears the password.
    Source: ported from run 4 F68 (a new password and a promotion, then the import again).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ai
    """
    flush()
    imported()
    password = set_password("sarah_k")
    set_role("sarah_k", "editor")
    run_import()
    status, body = login("sarah_k", password)
    assert status == 200, (status, body)
    assert claims(body).get("role") == "editor", claims(body)


def test_i33_ac9_the_subject_is_the_accounts_uuid():
    """I33-AC9: with an operator's account made first, `sarah_k`'s `sub` is her dumped `uuid`, not 2 or 3.

    Planted fault: the subject is the account's row id.
    Source: ported from run 4 F67 (one account before the import shifts the ids).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """
    flush()
    create_account(f"i33-{secrets.token_hex(5)}", "reader")
    imported()
    password = set_password("sarah_k")
    status, body = login("sarah_k", password)
    assert status == 200, (status, body)
    sarah = accounts().get("sarah_k")
    assert sarah is not None, "no account for sarah_k"
    subject = str(claims(body).get("sub"))
    assert subject == sarah["uuid"], (subject, sarah["uuid"])
    assert subject not in ("2", "3"), subject
    assert sarah["wp_user_id"] == 2, sarah["wp_user_id"]


def test_i33_ac10_the_switch_off_refuses():
    """I33-AC10: with `WP_IMPORT_ENABLED` unset the import exits 2, names the switch, and makes no account.

    Planted fault: the switch is not checked.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d11-one-cut-over-then-django-owns-every-row
    """
    flush()
    code, output = run_import(enabled=False)
    assert code == 2, (code, output[-800:])
    assert "WP_IMPORT_ENABLED" in output, output[-800:]
    _, rows = dump()
    assert rows == [], len(rows)


def test_i33_ac11_the_source_is_only_read():
    """I33-AC11: `CHECKSUM TABLE` on the users and usermeta tables reads the same before and after an import.

    Planted fault: the import writes a marker row to the source.
    Source: ported from run 7 S34 (content checksums before and after).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
    """
    flush()
    statement = "CHECKSUM TABLE " + ", ".join(SOURCE_TABLES) + ";"
    before = sql(statement)
    assert len(before) == 2, before
    imported()
    after = sql(statement)
    assert after == before, (before, after)


def test_i33_ac12_an_unknown_role_is_rejected():
    """I33-AC12: with user 3 a `moderator`, the import exits 1, names user 3, and reads created 8 and rejected 1.

    Planted fault: a role the map does not know becomes `editor`.
    Source: ported from run 1 N17 (the stored roles value, here changed on a scratch copy).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
    """
    moderator = (
        "UPDATE wp_usermeta SET meta_value = 'a:1:{s:9:\"moderator\";b:1;}' "
        "WHERE user_id = 3 AND meta_key = 'wp_capabilities';"
    )
    with scratch(moderator) as database:
        flush()
        code, output = run_import(database=database)
        _, counts = summary(output)
        assert code == 1, (code, output[-800:])
        assert any(line.startswith(REJECTED_USER_3) for line in lines_of(output)), output[-800:]
        assert (counts.get("created"), counts.get("rejected")) == (8, 1), counts


def test_i33_ac13_a_taken_name_is_not_taken_over():
    """I33-AC13: with an operator's `mike_t` as `editor`, the import rejects user 3 and leaves that account as it was.

    Planted fault: the import takes the existing account over and gives it the WordPress user's id and role.
    Source: ported from run 4 F67 (an account made before the import).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """
    flush()
    create_account("mike_t", "editor")
    _, output = run_import()
    assert any(line.startswith(REJECTED_USER_3) for line in lines_of(output)), output[-800:]
    mike = accounts().get("mike_t")
    assert mike is not None, "no account for mike_t"
    assert mike["role"] == "editor", mike["role"]
    assert mike["wp_user_id"] is None, mike["wp_user_id"]


def test_i33_ac14_an_account_whose_user_is_gone_is_kept():
    """I33-AC14: with user 9 deleted from the source, a second run reads missing 1, and `kenji_o` still logs in.

    Planted fault: the import deletes an account whose WordPress user is gone.
    Source: ported from run 6 F24 (a user deleted in WordPress, then the import again).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ai
    """
    with scratch() as database:
        flush()
        imported(database=database)
        password = set_password("kenji_o")
        change("DELETE FROM wp_usermeta WHERE user_id = 9;", "DELETE FROM wp_users WHERE ID = 9;")
        _, output = run_import(database=database)
        _, counts = summary(output)
        status, body = login("kenji_o", password)
        assert counts.get("missing") == 1, (counts, output[-800:])
        assert status == 200, (status, body)


def test_i33_ac15_a_new_user_is_added_on_a_second_run():
    """I33-AC15: with a tenth user added as a `subscriber`, a second run reads `created 1, existing 9`.

    Planted fault: the import refuses to run once any account exists.
    Source: ported from run 4 F68 (the user import run a second time).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ai
    """
    tenth_user = (
        "INSERT INTO wp_users (ID, user_login, user_nicename, user_email, user_registered, display_name) "
        "VALUES (10, 'lena_v', 'lena_v', 'lena@example.com', '2026-05-20 00:00:00', 'Lena V.');"
    )
    tenth_role = (
        "INSERT INTO wp_usermeta (user_id, meta_key, meta_value) "
        "VALUES (10, 'wp_capabilities', 'a:1:{s:10:\"subscriber\";b:1;}');"
    )
    with scratch() as database:
        flush()
        imported(database=database)
        change(tenth_user, tenth_role)
        code, output = run_import(database=database)
        last, _ = summary(output)
        assert "created 1, existing 9" in last, (code, last)
