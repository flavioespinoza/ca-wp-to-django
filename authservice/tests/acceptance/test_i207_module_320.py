"""Acceptance tests for module 320, one account import at a time (issue #207).

Two account imports at once got in each other's way: the second exited `1` and
called good WordPress users rejected, because the first had just taken their
names. It is hole 48, found by a blind tester on the fixed build. The second
run is refused now, as the content import refuses one.

Each test checks one criterion, I207-AC1 to I207-AC3. To hold an import still,
a test puts a trigger in the auth service's own database, and drops it, pass or
fail. The other helpers are module 320's own, read from its sealed test file.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
"""

import subprocess
import time
from contextlib import contextmanager

from test_i33_module_320 import (
    REPO_ROOT,
    accounts,
    explain,
    flush,
    imported,
    lines_of,
    manage,
    run,
    run_import,
    summary,
)

REFUSED = "CommandError: another import is running; nothing was written"
ALL_CREATED = "accounts: created 9, existing 0, rejected 0, missing 0"
ALL_EXISTING = "accounts: created 0, existing 9, rejected 0, missing 0"
HOLDING = "SELECT count(*) FROM pg_stat_activity WHERE wait_event = 'PgSleep';"


def auth_sql(statements):
    """Run SQL in the auth service's own PostgreSQL database and return its lines.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    command = 'exec psql -v ON_ERROR_STOP=1 -q -A -t -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
    done = run(["docker", "compose", "exec", "-T", "auth-db", "sh", "-c", command], stdin=statements)
    assert done.returncode == 0, f"SQL on the auth database: {explain(done)}"
    return done.stdout.splitlines()


def wait_until(query, answer, why, process=None):
    """Ask the auth database until it gives `answer`; fail with `why` after 60 seconds, or when `process` ends.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    deadline = time.monotonic() + 60
    while auth_sql(query) != [answer]:
        assert time.monotonic() < deadline, why
        assert process is None or process.poll() is None, why
        time.sleep(0.2)


@contextmanager
def import_held_at_its_first_account():
    """Start an import, hold it for 10 seconds at its first insert, and yield its process and its id in `auth`.

    The run is still holding when the block starts. The trigger is dropped
    once the run has ended, however it ended.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    auth_sql(
        "CREATE FUNCTION i207_hold() RETURNS trigger LANGUAGE plpgsql AS "
        "$$ BEGIN PERFORM pg_sleep(10); RETURN NEW; END $$;"
        "CREATE TRIGGER i207_hold BEFORE INSERT ON accounts_account "
        "FOR EACH ROW WHEN (NEW.wp_user_id = 1) EXECUTE FUNCTION i207_hold();"
    )
    process = None
    try:
        # The shell prints its process id and then becomes the import, so the id is the import's own.
        command = ["docker", "compose", "exec", "-T", "-e", "WP_IMPORT_ENABLED=1", "auth", "sh", "-c"]
        process = subprocess.Popen(
            [*command, "echo $$; exec python manage.py import_wp_users"],
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        pid = process.stdout.readline().strip()
        assert pid.isdigit(), f"Given failed: the first run printed {pid!r}, not its process id"
        wait_until(HOLDING, "1", "Given failed: the first run never came to its first account", process)
        yield process, pid
    finally:
        if process:
            process.communicate(timeout=120)
        auth_sql("DROP TRIGGER i207_hold ON accounts_account; DROP FUNCTION i207_hold();")


def test_i207_ac1_a_second_import_at_once_is_refused_and_writes_nothing():
    """I207-AC1 (hole 48): while one import runs, a second exits `2` with one line and rejects nobody.

    The first run then finishes with all nine accounts, and a run after both
    works again and finds nothing to do.

    Planted fault: no lock is taken.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    flush()
    with import_held_at_its_first_account() as (first, _):
        code, output = run_import()
        first_still_ran = first.poll() is None
        written = auth_sql("SELECT count(*) FROM accounts_account;")
        first_output = first.communicate(timeout=120)[0]
    assert (code, lines_of(output)) == (2, [REFUSED]), (code, output[-1200:])
    assert (first_still_ran, written) == (True, ["0"]), "the second run did not answer while the first one held"
    assert (first.returncode, summary(first_output)[0]) == (0, ALL_CREATED), first_output[-1200:]
    before = accounts()
    assert summary(imported())[0] == ALL_EXISTING
    assert accounts() == before


def test_i207_ac2_a_killed_import_leaves_no_lock_behind():
    """I207-AC2: an import killed while it holds the lock leaves nothing behind, and the next one makes all nine.

    Planted fault: the lock is a row in a table, which a killed run leaves there.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    flush()
    with import_held_at_its_first_account() as (first, pid):
        code, output = run_import()
        assert (code, lines_of(output)) == (2, [REFUSED]), (code, output[-1200:])
        killed = run(["docker", "compose", "exec", "-T", "auth", "sh", "-c", f"kill -9 {pid}"])
        assert killed.returncode == 0, f"Given failed: {explain(killed)}"
        first.communicate(timeout=120)
    assert first.returncode == 137, f"Given failed: the first run exited {first.returncode}, so it was not killed"
    # PostgreSQL sees that the killed run is gone when its sleep ends.
    wait_until(HOLDING, "0", "the killed run's connection never ended")
    assert summary(imported())[0] == ALL_CREATED


def test_i207_ac3_an_auth_database_that_is_down_is_still_said_in_one_line():
    """I207-AC3: with the auth database unreachable, the import exits `2` with one plain line and no stack trace.

    This held before the lock too. The lock is now the first thing the import
    asks of that database, so it guards what the lock must not change.

    Planted fault: the lock is taken outside the block that catches a database error.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    done = manage("import_wp_users", env={"WP_IMPORT_ENABLED": "1", "AUTH_DB_PORT": "1"})
    lines = lines_of(done.stdout + done.stderr)
    assert (done.returncode, len(lines)) == (2, 1), explain(done)
    assert "auth database" in lines[0] and "auth-db" not in lines[0], lines[0]
