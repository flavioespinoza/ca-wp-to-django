"""The WordPress source of the account import: one read-only connection and its two `SELECT` statements.

The auth service has its own small reader, written again here rather than
shared with the main app's (decision 320.2). The password column of the users
table is never named, so no WordPress hash is ever read (rule B).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
"""

import string
from contextlib import contextmanager

import pymysql
import pymysql.cursors

PREFIX_CHARACTERS = frozenset(string.ascii_letters + string.digits + "_")
# Seconds the source may stay silent, for each read and each write, before the run gives up (decision 320.16).
SILENCE_LIMIT = 30


class SourceError(Exception):
    """The source could not be reached or read; the import stops with exit code 2 and writes nothing.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#rules
    """


def _error_code(exc):
    """Return a short name for a driver error: its MySQL error number, never its message or a host.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
    """
    code = exc.args[0] if exc.args and isinstance(exc.args[0], int) else exc.__class__.__name__
    return f"MySQL error {code}"


@contextmanager
def open_source(settings):
    """Yield the source inside one read-only transaction with one consistent snapshot; roll back and close after.

    The transaction is opened read-only before the first query, so no statement
    can write to the source (rule A).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#rules
    """
    prefix = settings["TABLE_PREFIX"]
    if not set(prefix) <= PREFIX_CHARACTERS:
        raise SourceError("WP_TABLE_PREFIX may hold only letters, digits, and underscores")
    try:
        port = int(settings["PORT"])
    except (TypeError, ValueError):
        raise SourceError("WP_DB_PORT is not a number") from None
    try:
        connection = pymysql.connect(
            host=settings["HOST"],
            port=port,
            user=settings["USER"],
            password=settings["PASSWORD"],
            database=settings["NAME"],
            charset="utf8mb4",
            connect_timeout=10,
            read_timeout=SILENCE_LIMIT,
            write_timeout=SILENCE_LIMIT,
            autocommit=False,
            cursorclass=pymysql.cursors.DictCursor,
        )
    except pymysql.MySQLError as exc:
        raise SourceError(f"cannot connect to the WordPress database ({_error_code(exc)})") from None
    try:
        with connection.cursor() as cursor:
            cursor.execute("START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY")
        yield WordPressSource(connection, prefix)
    except pymysql.MySQLError as exc:
        raise SourceError(f"cannot read the WordPress database ({_error_code(exc)})") from None
    finally:
        try:
            connection.rollback()
        except pymysql.MySQLError:
            pass
        connection.close()


class WordPressSource:
    """The two `SELECT` statements of the account import, over one open read-only connection.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """

    def __init__(self, connection, prefix):
        """Keep the connection and the table prefix.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
        """
        self.connection = connection
        self.prefix = prefix

    def _rows(self, statement, params=()):
        """Run one `SELECT` and return its rows as dictionaries.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#rules
        """
        with self.connection.cursor() as cursor:
            cursor.execute(statement, params)
            return list(cursor.fetchall())

    def users(self):
        """Return every row of the users table: its id, login, email, and display name, and never its password.

        Every row is read, not only the users the WordPress API chooses to list.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
        """
        return self._rows(f"SELECT ID, user_login, user_email, display_name FROM {self.prefix}users ORDER BY ID")

    def roles(self):
        """Return `{user id: [stored roles values]}` from the usermeta rows that hold each user's WordPress roles.

        The meta key is the table prefix followed by `capabilities`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
        """
        rows = self._rows(
            f"SELECT user_id, meta_value FROM {self.prefix}usermeta WHERE meta_key = %s ORDER BY umeta_id",
            (f"{self.prefix}capabilities",),
        )
        found = {}
        for row in rows:
            found.setdefault(int(row["user_id"]), []).append(row["meta_value"] or "")
        return found
