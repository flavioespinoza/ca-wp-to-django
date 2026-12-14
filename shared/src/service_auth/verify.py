"""The verifier: `verify_access_token` and the `Claims` it returns (decision 300.6).

It passes the one allowed algorithm itself and never takes it from the token,
requires all nine claims, `exp` included, allows no grace period after `exp`,
and turns every refusal into `InvalidToken` with a reason code; no error of the
library underneath escapes (rules A to D).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
"""

import uuid
from dataclasses import dataclass

import jwt

from service_auth.contract import ACCESS, CLAIMS, ROLES
from service_auth.errors import InvalidToken

ALGORITHMS = ["RS256"]
SUPPORTED_VERSIONS = frozenset({1})


@dataclass(frozen=True)
class Claims:
    """The claims of a verified access token, under the interface's names.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
    """

    subject: str
    role: str
    token_type: str
    version: int
    issuer: str
    audience: str
    issued_at: int
    expires_at: int
    token_id: str


def _decode(token, public_key, issuer, audience):
    """Check the signature, the algorithm, the issuer, the audience, and the times; return the payload.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules
    """
    try:
        header = jwt.get_unverified_header(token)
    except (jwt.PyJWTError, TypeError, ValueError):
        raise InvalidToken("malformed") from None
    if header.get("alg") not in ALGORITHMS:
        raise InvalidToken("wrong_algorithm")
    try:
        return jwt.decode(
            token,
            public_key,
            algorithms=ALGORITHMS,
            issuer=issuer,
            audience=audience,
            leeway=0,
            options={"require": list(CLAIMS)},
        )
    except jwt.ExpiredSignatureError:
        raise InvalidToken("expired") from None
    except jwt.MissingRequiredClaimError:
        raise InvalidToken("missing_claim") from None
    except jwt.InvalidIssuerError:
        raise InvalidToken("wrong_issuer") from None
    except jwt.InvalidAudienceError:
        raise InvalidToken("wrong_audience") from None
    except jwt.InvalidSignatureError:
        raise InvalidToken("bad_signature") from None
    except jwt.InvalidAlgorithmError:
        raise InvalidToken("wrong_algorithm") from None
    except (jwt.PyJWTError, TypeError, ValueError):
        raise InvalidToken("malformed") from None


def _is_uuid(text):
    """Return whether `text` is a UUID written as text, in its usual form.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """
    if not isinstance(text, str):
        return False
    try:
        return str(uuid.UUID(text)) == text.lower()
    except ValueError:
        return False


def verify_access_token(token, *, public_key, issuer, audience):
    """Return the `Claims` of a valid access token, or raise `InvalidToken` with the reason.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    payload = _decode(token, public_key, issuer, audience)
    if payload["token_type"] != ACCESS:
        raise InvalidToken("wrong_type")
    if type(payload["ver"]) is not int or payload["ver"] not in SUPPORTED_VERSIONS:
        raise InvalidToken("unsupported_version")
    if not _is_uuid(payload["sub"]):
        raise InvalidToken("bad_subject")
    # A role that is not text, such as a list, would crash the set lookup (review of #35).
    if not isinstance(payload["role"], str) or payload["role"] not in ROLES:
        raise InvalidToken("unknown_role")
    return Claims(
        subject=payload["sub"],
        role=payload["role"],
        token_type=payload["token_type"],
        version=payload["ver"],
        issuer=payload["iss"],
        audience=payload["aud"],
        issued_at=payload["iat"],
        expires_at=payload["exp"],
        token_id=payload["jti"],
    )
