"""The auth service's public key: read from its file when first needed, and again whenever the file changes.

The auth service writes a new key by moving a whole new file into place, so a
rotation changes the file's inode and modification time. The key is kept with the
file's inode, modification time, and size, and read again when any of them moves, so
a new key is in use by the next request (rule D) with no restart. A file that is
missing, unreadable, or not an RSA public key answers 503 with a fixed body (rule E).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
"""

import os
import threading

from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key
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


def _read_rsa_key(path):
    """Return the file's text when it is an RSA public key in PEM form; raise `PublicKeyUnavailable` when it is not.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#rules
    """
    try:
        with open(path, encoding="ascii") as handle:
            text = handle.read()
        key = load_pem_public_key(text.encode("ascii"))
    except (OSError, ValueError, UnsupportedAlgorithm):
        raise PublicKeyUnavailable() from None
    if not isinstance(key, RSAPublicKey):
        raise PublicKeyUnavailable()
    return text


def current_public_key():
    """Return the public key as PEM text, reading the file again only when it has changed.

    A file that holds no usable key is not remembered, so it is read again on the next call.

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
            _cached["text"] = _read_rsa_key(path)
            _cached["signature"] = signature
        return _cached["text"]
