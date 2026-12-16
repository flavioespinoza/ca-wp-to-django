"""The key pair: make it at first start, load it on every use, and rotate it (decisions 310.8 and 310.9).

The private key is written only to its own folder, a volume only `auth`
mounts; the public key is written to a second folder other services may mount
read-only. Each file is written whole to a temporary name and moved into
place, so a reader never sees half a key. No key text is ever printed.
Run `python -m accounts.keys ensure` at start; it needs no Django.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
"""

import os
import sys
from pathlib import Path

from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

PRIVATE_KEY_FILE = Path(os.environ.get("AUTH_PRIVATE_KEY_FILE", "/keys/private/private.pem"))
PUBLIC_KEY_FILE = Path(os.environ.get("AUTH_PUBLIC_KEY_FILE", "/keys/public/public.pem"))
KEY_BITS = 2048


class KeyFileError(OSError):
    """Raised when a signing or verifying key file cannot be read or parsed (decision 310.15).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    def __init__(self, path, original):
        """Record the unusable key file path and the underlying error or reason.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        super().__init__(f"cannot read key file {path}: {original}")
        self.path = path
        self.original = original


def _write(path, data, mode):
    """Write `data` to `path` with `mode`, through a temporary file in the same folder.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
    """
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(data)
    os.replace(temporary, path)


def _public_pem(private_pem):
    """Return the public key, as PEM, of a private key given as PEM.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    private_key = serialization.load_pem_private_key(private_pem, password=None)
    return private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )


def make_key_pair():
    """Make a new 2048-bit RSA pair and write it over the old one, private key first.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=KEY_BITS)
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )
    _write(PRIVATE_KEY_FILE, private_pem, 0o600)
    _write(PUBLIC_KEY_FILE, _public_pem(private_pem), 0o644)


def ensure_key_pair():
    """Make the pair when there is no private key; rewrite a missing or stale public key; keep a good pair.

    Returns a short word for the log: `made`, `public rewritten`, or `kept`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    if not PRIVATE_KEY_FILE.exists():
        make_key_pair()
        return "made"
    expected = _public_pem(PRIVATE_KEY_FILE.read_bytes())
    if not PUBLIC_KEY_FILE.exists() or PUBLIC_KEY_FILE.read_bytes() != expected:
        _write(PUBLIC_KEY_FILE, expected, 0o644)
        return "public rewritten"
    return "kept"


def load_private_key():
    """Return the private key as PEM text, read and validated from its file now.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    try:
        raw = PRIVATE_KEY_FILE.read_bytes()
    except OSError as exc:
        raise KeyFileError(PRIVATE_KEY_FILE, exc) from exc
    try:
        pem = raw.decode("utf-8")
        serialization.load_pem_private_key(raw, password=None)
    except (ValueError, TypeError, UnicodeDecodeError, UnsupportedAlgorithm):
        raise KeyFileError(PRIVATE_KEY_FILE, "empty or invalid private key") from None
    return pem


def load_public_key():
    """Return the public key as PEM text, read and validated from its file now.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    try:
        raw = PUBLIC_KEY_FILE.read_bytes()
    except OSError as exc:
        raise KeyFileError(PUBLIC_KEY_FILE, exc) from exc
    try:
        pem = raw.decode("utf-8")
        serialization.load_pem_public_key(raw)
    except (ValueError, TypeError, UnicodeDecodeError, UnsupportedAlgorithm):
        raise KeyFileError(PUBLIC_KEY_FILE, "empty or invalid public key") from None
    return pem


def main(argv):
    """Run `ensure` from the entrypoint, printing what was done and never a key.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    if argv[1:] != ["ensure"]:
        print("usage: python -m accounts.keys ensure", file=sys.stderr)
        return 2
    print(f"auth keys: {ensure_key_pair()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
