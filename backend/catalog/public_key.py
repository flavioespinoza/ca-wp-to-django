"""The auth service's public key: read from its file when first needed, and again whenever the file changes.

The auth service writes a new key by moving a whole new file into place, so a
rotation changes the file's inode and change time. The key is kept with the
file's inode, change time, and size, and read again when any of them moves, so
a new key is in use by the next request (rule D) with no restart. A missing or
unreadable file answers 503 with a fixed body (rule E).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
"""

import os
import threading

from django.conf import settings
from rest_framework.exceptions import APIException

_lock = threading.Lock()
_cached = {"signature": None, "text": None}


class PublicKeyUnavailable(APIException):
    """No public key can be read, so no token can be judged: 503, with one fixed body.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules
    """

    status_code = 503
    default_detail = "Token checking is unavailable."
    default_code = "public_key_unavailable"


def current_public_key():
    """Return the public key as PEM text, reading the file again only when it has changed.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    path = settings.AUTH_PUBLIC_KEY_FILE
    try:
        info = os.stat(path)
    except OSError:
        raise PublicKeyUnavailable() from None
    signature = (info.st_ino, info.st_mtime_ns, info.st_size)
    with _lock:
        if _cached["signature"] != signature:
            try:
                with open(path, encoding="ascii") as handle:
                    text = handle.read()
            except (OSError, ValueError):
                raise PublicKeyUnavailable() from None
            _cached["signature"] = signature
            _cached["text"] = text
        return _cached["text"]
