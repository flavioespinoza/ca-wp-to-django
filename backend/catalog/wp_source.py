"""The WordPress source: one read-only connection and the `SELECT` statements the import runs.

Decisions 220.2 and 220.4.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
"""

import re
from contextlib import contextmanager

import pymysql
import pymysql.cursors

# Only these value keys are read; the underscore-prefixed ACF twins never are (decision 220.4).
BRAND_KEYS = (
    "website_url",
    "founded_year",
    "headquarters",
    "average_rating",
    "_yoast_wpseo_title",
    "_yoast_wpseo_metadesc",
)
REVIEW_KEYS = ("rating", "reviewer_name", "reviewer_location", "brand")
PREFIX_RE = re.compile(r"^[A-Za-z0-9_]*$")
# Seconds the source may stay silent, for each read and each write, before the run gives up (decision 220.21).
SILENCE_LIMIT = 30


class SourceError(Exception):
    """The source could not be reached or read; the import stops with exit code 2 and writes nothing.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """


def _error_code(exc):
    """Return a short name for a driver error: its MySQL error number, never its message or a host.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#what-the-command-prints
    """
    code = exc.args[0] if exc.args and isinstance(exc.args[0], int) else exc.__class__.__name__
    return f"MySQL error {code}"


@contextmanager
def open_source(settings):
    """Yield the source inside one read-only transaction with one consistent snapshot; roll back and close after.

    The transaction is opened read-only before the first query, so no statement
    can write to the source (rule A of the import).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ba
    """
    prefix = settings["TABLE_PREFIX"]
    if not PREFIX_RE.match(prefix):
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
    """The `SELECT` statements of the import, over one open read-only connection.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """

    def __init__(self, connection, prefix):
        """Keep the connection and the table prefix.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#settings
        """
        self.connection = connection
        self.prefix = prefix

    def _rows(self, statement, params=()):
        """Run one `SELECT` and return its rows as dictionaries.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#rules-of-the-import
        """
        with self.connection.cursor() as cursor:
            cursor.execute(statement, params)
            return list(cursor.fetchall())

    def industries(self):
        """Return the terms of the `industry` taxonomy.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        p = self.prefix
        return self._rows(
            f"SELECT t.term_id, t.name, t.slug FROM {p}terms t "
            f"JOIN {p}term_taxonomy tt ON tt.term_id = t.term_id "
            "WHERE tt.taxonomy = 'industry' ORDER BY t.term_id"
        )

    def posts(self, post_type):
        """Return the posts of one type in every status but `auto-draft`, so a skipped row can be named.

        `post_password` is read only to know that a post is protected.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-o
        """
        p = self.prefix
        return self._rows(
            "SELECT ID, post_author, post_title, post_name, post_status, post_password, post_content, post_date_gmt "
            f"FROM {p}posts WHERE post_type = %s AND post_status <> 'auto-draft' ORDER BY ID",
            (post_type,),
        )

    def meta(self, post_type, keys):
        """Return `{post id: {key: value}}` for the given value keys of one post type; the first value wins.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aw
        """
        p = self.prefix
        placeholders = ", ".join(["%s"] * len(keys))
        rows = self._rows(
            f"SELECT m.post_id, m.meta_key, m.meta_value FROM {p}postmeta m "
            f"JOIN {p}posts p ON p.ID = m.post_id "
            f"WHERE p.post_type = %s AND m.meta_key IN ({placeholders}) ORDER BY m.meta_id",
            (post_type, *keys),
        )
        meta = {}
        for row in rows:
            meta.setdefault(row["post_id"], {}).setdefault(row["meta_key"], row["meta_value"])
        return meta

    def industry_terms(self):
        """Return `{post id: [industry term ids]}` for every post linked to the taxonomy.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-h
        """
        p = self.prefix
        rows = self._rows(
            f"SELECT tr.object_id, tt.term_id FROM {p}term_relationships tr "
            f"JOIN {p}term_taxonomy tt ON tt.term_taxonomy_id = tr.term_taxonomy_id "
            "WHERE tt.taxonomy = 'industry' ORDER BY tr.object_id, tt.term_id"
        )
        terms = {}
        for row in rows:
            terms.setdefault(row["object_id"], []).append(row["term_id"])
        return terms

    def users(self, user_ids):
        """Return `{user id: display name}` for the given users that exist; nothing else of `wp_users` is read.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#non-goals
        """
        if not user_ids:
            return {}
        p = self.prefix
        placeholders = ", ".join(["%s"] * len(user_ids))
        rows = self._rows(f"SELECT ID, display_name FROM {p}users WHERE ID IN ({placeholders})", tuple(user_ids))
        return {row["ID"]: row["display_name"] for row in rows}
