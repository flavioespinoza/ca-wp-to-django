"""Issue #188 (hole 44): the core's tests now fail when a fault the first tests missed is planted.

Two planted faults got through the sealed tests of module 300: a role matched as part of a
longer word, and `HS256` allowed beside `RS256`. Each test below passes on the library as it
is and fails with its fault planted. The library's code and version are not changed.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
"""

import base64
import hashlib
import hmac
import json
import uuid

from core_support import PUBLIC, good_claims, load, refusal

SHARED_SECRET = "a-shared-secret-of-the-kind-an-hmac-token-is-signed-with"


def _b64(data):
    """Return `data` as unpadded base64url text, the way a JWT writes each of its parts.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def hs256_token(claims, secret):
    """Return a token signed with HMAC SHA-256 by hand, since PyJWT will not sign with a PEM key.

    The attack this stands for: an `HS256` token signed with the public key's text as the secret.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    signing_input = ".".join(
        _b64(json.dumps(part, separators=(",", ":")).encode()) for part in ({"alg": "HS256", "typ": "JWT"}, claims)
    )
    signature = hmac.new(secret.encode(), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{_b64(signature)}"


def claims_with_role(role):
    """Return `Claims` of the verifier's own class with any `role` text, as a verified token could not carry.

    The verifier lets only `reader` and `editor` through, so a longer word can reach `has_role` only this way.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    claims_class = load("service_auth.verify").Claims
    return claims_class(
        subject=str(uuid.uuid4()),
        role=role,
        token_type="access",
        version=1,
        issuer="https://auth.example.test",
        audience="brand-reviews",
        issued_at=1,
        expires_at=301,
        token_id=uuid.uuid4().hex,
    )


def test_i188_hs256_signed_with_the_public_key_is_wrong_algorithm():
    """An `HS256` token signed with the public key's text as the secret is refused as `wrong_algorithm`.

    Planted fault: `ALGORITHMS` lists `HS256` beside `RS256`. PyJWT alone then still refuses a PEM key as
    an HMAC secret, but with the reason `malformed`, so only the reason tells the fault from the real library.
    Source: a probe of the finished build (issue #174), survived the sealed tests.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    token = hs256_token(good_claims(), PUBLIC)
    assert refusal(token) == "wrong_algorithm"


def test_i188_hs256_signed_with_a_plain_secret_is_refused():
    """An `HS256` token is refused as `wrong_algorithm` when the key it is checked with is a plain secret.

    Planted fault: `ALGORITHMS` lists `HS256` beside `RS256`. A key that is not a PEM is a valid HMAC
    secret to PyJWT, so with the fault planted the token is accepted.
    Source: a probe of the finished build (issue #174), survived the sealed tests.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    token = hs256_token(good_claims(), SHARED_SECRET)
    assert refusal(token, public_key=SHARED_SECRET) == "wrong_algorithm"


def test_i188_has_role_matches_the_whole_word():
    """`has_role` is true only for the same word: no part of a longer role, and no longer word around a role.

    Planted fault: `has_role` answers `role in claims.role` (or the other way round), so `edit` matches `editor`.
    Source: a probe of the finished build (issue #174). It survived the sealed tests, whose `has_role` check
    only compared `editor` and `reader`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    has_role = load("service_auth.roles").has_role
    editor = claims_with_role("editor")
    assert has_role(editor, "editor") is True
    for part_of_the_word in ("edit", "ditor", "e", ""):
        assert has_role(editor, part_of_the_word) is False, part_of_the_word
    for longer_word in ("editors", "supereditor", "editor-admin", "editor reader"):
        assert has_role(editor, longer_word) is False, longer_word
    for another_case in ("Editor", "EDITOR"):
        assert has_role(editor, another_case) is False, another_case


def test_i188_has_role_does_not_match_a_longer_role_that_holds_the_asked_one():
    """A caller whose role is a longer word that holds `editor` is not an editor.

    Planted fault: `has_role` answers `role in claims.role`, so `supereditor` is let in as `editor`.
    Source: a probe of the finished build (issue #174), survived the sealed tests.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    has_role = load("service_auth.roles").has_role
    for longer_word in ("supereditor", "editors", "editor-admin"):
        assert has_role(claims_with_role(longer_word), "editor") is False, longer_word
