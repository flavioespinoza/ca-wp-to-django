"""Follow-up after review: a claim of the wrong JSON type is refused as `InvalidToken`, never a crash.

Written after the red commit of module 300, on review: a token whose `role` is
a list or an object made the verifier raise `TypeError`, which breaks decision
300.7 (no other error escapes). The tokens here are signed as raw JSON, so
PyJWT's own encoder does not stop a wrong type before the verifier sees it.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules
"""

import json

import jwt
from core_support import PRIVATE, good_claims, load, refusal

CLAIMS = ("sub", "role", "token_type", "ver", "iss", "aud", "iat", "exp", "jti")
WRONG_TYPES = (["editor"], {"a": 1})


def sign_raw(claims):
    """Sign claims as raw JSON with RS256, so any JSON type reaches the verifier.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules-for-the-build
    """
    return jwt.PyJWS().encode(json.dumps(claims).encode(), PRIVATE, algorithm="RS256")


def test_i35_followup_a_role_that_is_not_text_is_unknown_role():
    """A token whose `role` is a list or an object is refused as `unknown_role`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    for wrong in WRONG_TYPES:
        assert refusal(sign_raw(good_claims(role=wrong))) == "unknown_role", wrong


def test_i35_followup_no_claim_of_the_wrong_type_crashes_the_verifier():
    """Every one of the nine claims set to a list or an object is refused with a known reason code.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules
    """
    reasons = load("service_auth.errors").REASONS
    seen = {}
    for claim in CLAIMS:
        for wrong in WRONG_TYPES:
            reason = refusal(sign_raw(good_claims(**{claim: wrong})))
            assert reason in reasons, (claim, wrong, reason)
            seen[(claim, type(wrong).__name__)] = reason
    assert len(seen) == len(CLAIMS) * len(WRONG_TYPES), seen
