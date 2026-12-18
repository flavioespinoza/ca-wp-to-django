"""Core tests of module 300, the shared auth library: function calls only, where Django is not installed.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#acceptance-criteria
"""

import importlib
import importlib.metadata
import importlib.util
import time
import uuid

from core_support import (
    OTHER_PRIVATE,
    REMOVE,
    good_claims,
    load,
    refusal,
    sign,
    verify,
)

NINE_CLAIMS = {"sub", "role", "token_type", "ver", "iss", "aud", "iat", "exp", "jti"}


def test_i35_ac1_a_good_token_verifies():
    """I35-AC1: a good token verifies to its subject, the role `editor`, the type `access`, and version `1`.

    Planted fault: the verifier reads the subject from a claim named `user_id`.
    Source: ported from run 8 A01 (a token's claims read back by the verifier).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
    """
    subject = str(uuid.uuid4())
    claims = verify(sign(good_claims(subject=subject)))
    assert claims.subject == subject, claims.subject
    assert claims.role == "editor", claims.role
    assert claims.token_type == "access", claims.token_type
    assert claims.version == 1, claims.version


def test_i35_ac2_another_keys_signature_is_refused():
    """I35-AC2: a token signed with a second private key is refused as `bad_signature`.

    Planted fault: the signature is not checked.
    Source: ported from run 7 D31 (a token signed by another key against the first public key).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-bd
    """
    assert refusal(sign(good_claims(), key=OTHER_PRIVATE)) == "bad_signature"


def test_i35_ac3_an_expired_token_is_refused():
    """I35-AC3: a token whose `exp` is one second in the past is refused as `expired`.

    Planted fault: the expiry check is turned off.
    Source: ported from run 4 F66 (an expired token sent to the protected endpoint).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    now = int(time.time())
    assert refusal(sign(good_claims(iat=now - 60, exp=now - 1))) == "expired"


def test_i35_ac4_a_token_with_no_expiry_is_refused():
    """I35-AC4: a token with its `exp` claim removed is refused as `missing_claim`.

    Planted fault: `exp` is not required.
    Source: ported from run 8 A15 (a token with no `exp`, which the library accepts unless told).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    assert refusal(sign(good_claims(exp=REMOVE))) == "missing_claim"


def test_i35_ac5_a_refresh_token_is_refused():
    """I35-AC5: a token whose `token_type` is `refresh` is refused as `wrong_type`.

    Planted fault: the token type is not checked.
    Source: ported from run 4 F66 (a refresh token used as an access token).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    assert refusal(sign(good_claims(token_type="refresh"))) == "wrong_type"


def test_i35_ac6_another_issuer_is_refused():
    """I35-AC6: a good token verified with a different expected issuer is refused as `wrong_issuer`.

    Planted fault: the issuer is not checked.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    assert refusal(sign(good_claims()), issuer="https://someone-else.example.test") == "wrong_issuer"


def test_i35_ac7_another_audience_is_refused():
    """I35-AC7: a good token verified with a different expected audience is refused as `wrong_audience`.

    Planted fault: the audience is not checked.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    assert refusal(sign(good_claims()), audience="another-service") == "wrong_audience"


def test_i35_ac8_rs384_is_refused():
    """I35-AC8: the claims of a good token signed with the same key using RS384 are refused as `wrong_algorithm`.

    Planted fault: every RSA algorithm is allowed.
    Source: ported from run 8 A02 (a token signed with another algorithm than the one allowed).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#not-required
    """
    assert refusal(sign(good_claims(), algorithm="RS384")) == "wrong_algorithm"


def test_i35_ac9_an_unknown_version_is_refused():
    """I35-AC9: a token whose `ver` is `2` is refused as `unsupported_version`.

    Planted fault: the version is not checked.
    Source: ported from run 4 F73 (a token of a version the verifier does not read).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ap
    """
    assert refusal(sign(good_claims(ver=2))) == "unsupported_version"


def test_i35_ac10_a_subject_that_is_not_a_uuid_is_refused():
    """I35-AC10: a token whose `sub` is the text `3` is refused as `bad_subject`.

    Planted fault: any text is accepted as a subject.
    Source: ported from run 4 F67 (a row's integer key passed off as an identity).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """
    assert refusal(sign(good_claims(sub="3"))) == "bad_subject"


def test_i35_ac11_an_unknown_role_is_refused():
    """I35-AC11: a token whose `role` is `admin` is refused as `unknown_role`.

    Planted fault: any role is accepted.
    Source: ported from run 8 A14 (a role outside the two the services know).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
    """
    assert refusal(sign(good_claims(role="admin"))) == "unknown_role"


def test_i35_ac12_garbage_is_malformed_and_nothing_else_escapes():
    """I35-AC12: the text `not-a-token` is refused as `malformed`, with no other kind of error.

    Planted fault: the error of the library underneath is let through.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules
    """
    assert refusal("not-a-token") == "malformed"


def test_i35_ac13_has_role_is_an_exact_match():
    """I35-AC13: `has_role(claims, "editor")` is true for an editor token and false for a reader token.

    Planted fault: the check answers true for any role.
    Source: ported from run 4 F66 (a reader token against an editor-only endpoint).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    roles = load("service_auth.roles")
    editor = verify(sign(good_claims(role="editor")))
    reader = verify(sign(good_claims(role="reader")))
    assert roles.has_role(editor, "editor") is True
    assert roles.has_role(reader, "editor") is False


def test_i35_ac14_access_claims_are_the_nine():
    """I35-AC14: `access_claims` gives exactly nine claims, 300 seconds of life, `ver` 1, and a new `jti` each time.

    Planted fault: `jti` is left out.
    Source: ported from run 6 F32 (the claims an access token carries).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
    """
    contract = load("service_auth.contract")
    subject = str(uuid.uuid4())
    first = contract.access_claims(subject, "editor", issuer="https://i.example.test", audience="a")
    second = contract.access_claims(subject, "editor", issuer="https://i.example.test", audience="a")
    for claims in (first, second):
        assert set(claims) == NINE_CLAIMS, sorted(claims)
        assert claims["exp"] - claims["iat"] == 300, (claims["iat"], claims["exp"])
        assert claims["ver"] == 1, claims["ver"]
    assert first["jti"] != second["jti"], first["jti"]


def test_i35_ac15_the_core_imports_without_django():
    """I35-AC15: where `import django` fails, the core imports and `service_auth.drf` raises an import error.

    Planted fault: the package's `__init__` imports the adapter.
    Source: ported from run 5 F58 (the library's tests run with only the library and pytest installed).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-an
    """
    assert importlib.util.find_spec("django") is None, "Given failed: django is installed here"
    for name in ("service_auth", "service_auth.contract", "service_auth.verify", "service_auth.roles"):
        load(name)
    load("service_auth.errors")
    try:
        importlib.import_module("service_auth.drf")
    except ImportError:
        return
    raise AssertionError("service_auth.drf imported where Django is not installed")


def test_i35_ac20_the_version_is_one_and_the_same():
    """I35-AC20: `service_auth.__version__` and the installed distribution's version are both `1.0.1`.

    Planted fault: the package holds a version written by hand that differs from `pyproject.toml`.
    Source: ported from run 5 F56 (a package whose version did not move with its code).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ao
    """
    package = load("service_auth")
    assert package.__version__ == "1.0.1", package.__version__
    try:
        installed = importlib.metadata.version("service-auth")
    except importlib.metadata.PackageNotFoundError:
        raise AssertionError("the distribution service-auth is not installed") from None
    assert installed == "1.0.1", installed
