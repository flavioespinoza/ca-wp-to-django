"""Acceptance test for module 320, a WordPress database that says nothing (issue #212).

The account import had a limit for connecting and none for reading or writing,
so it waited forever on a database that takes the connection and then stays
silent. It is hole 51, found by a blind tester on the fixed build, and the
same kind of hole as 12, which was fixed for the content import only.

The test checks one criterion, I212-AC1, the way hole 12 is tested. The
helpers are module 320's own, read from its sealed test file.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
"""

from test_i33_module_320 import accounts, explain, flush, lines_of, run

SILENT_PORT = 33212


def test_i212_ac1_a_source_that_never_answers_is_given_up_on():
    """I212-AC1 (hole 51): a source that takes the connection and never speaks ends the run within 60 seconds.

    The import exits `2`, its one line names the WordPress database, and no
    account is written. The limit of 60 seconds runs inside the container, so
    an import that hangs is stopped there too; its exit code is then `124`.

    Planted fault: the source connection has no read limit.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ba
    """
    flush()
    auth = ["docker", "compose", "exec"]
    listen = f"import socket, time; s = socket.create_server(('127.0.0.1', {SILENT_PORT})); time.sleep(90)"
    run([*auth, "-d", "auth", "python", "-c", listen])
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
    listening = run([*auth, "-T", "auth", "python", "-c", probe])
    assert listening.returncode == 0, f"Given failed: nothing listens: {explain(listening)}"
    settings = {"WP_IMPORT_ENABLED": "1", "WP_DB_HOST": "127.0.0.1", "WP_DB_PORT": str(SILENT_PORT)}
    flags = [word for name, value in settings.items() for word in ("-e", f"{name}={value}")]
    done = run([*auth, "-T", *flags, "auth", "timeout", "60", "python", "manage.py", "import_wp_users"])
    lines = lines_of(done.stdout + done.stderr)
    assert (done.returncode, len(lines)) == (2, 1), explain(done)
    assert "WordPress database" in lines[0] and "127.0.0.1" not in lines[0], lines[0]
    assert accounts() == {}
