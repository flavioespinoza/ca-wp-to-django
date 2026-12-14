"""Read a password for an operator command from standard input, never from the command line (decision 310.10).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
"""

import getpass
import sys

from django.core.management.base import CommandError


def read_password(stdin=None):
    """Return one password: prompted without echo at a terminal, else the first line of standard input.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
    """
    stream = stdin or sys.stdin
    if stream.isatty():
        password = getpass.getpass("Password: ")
    else:
        password = stream.readline().rstrip("\r\n")
    if not password:
        raise CommandError("no password was given on standard input")
    return password
