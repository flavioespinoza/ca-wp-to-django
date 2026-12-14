"""The token contract: claim names, token types, roles, the token version, and `access_claims` (decision 300.5).

The issuer builds an access token's claims with `access_claims`, so it never
spells a claim name itself, and the verifier reads the same names from here.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
"""

import time
import uuid
from datetime import datetime

TOKEN_VERSION = 1
ACCESS = "access"
REFRESH = "refresh"
ROLE_READER = "reader"
ROLE_EDITOR = "editor"
ROLES = frozenset({ROLE_READER, ROLE_EDITOR})
CLAIMS = ("sub", "role", "token_type", "ver", "iss", "aud", "iat", "exp", "jti")
ACCESS_LIFETIME_SECONDS = 300


def access_claims(subject, role, *, issuer, audience, now=None, lifetime_seconds=ACCESS_LIFETIME_SECONDS):
    """Return the nine claims of an access token for `subject` and `role`; it lives 300 seconds unless told.

    `now` may be a time in seconds or a `datetime`; by default it is the current
    time. Every call gives a new `jti`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    if now is None:
        issued = int(time.time())
    elif isinstance(now, datetime):
        issued = int(now.timestamp())
    else:
        issued = int(now)
    return {
        "sub": str(subject),
        "role": role,
        "token_type": ACCESS,
        "ver": TOKEN_VERSION,
        "iss": issuer,
        "aud": audience,
        "iat": issued,
        "exp": issued + int(lifetime_seconds),
        "jti": uuid.uuid4().hex,
    }
