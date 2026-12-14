"""Helpers for the core tests: a key pair made at start, and calls through the public interface only.

The tests make their own RSA keys when they start; no key is ever stored in
the repository (decision 300.16). A missing package fails the calling test on
an assertion, not on an import error when the tests are collected.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules-for-the-build
"""

import importlib
import uuid

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

ISSUER = "https://auth.example.test"
AUDIENCE = "brand-reviews"
REMOVE = object()


def _key_pair():
    """Return a new 2048-bit RSA key pair as PEM text: private, public.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private = key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ).decode()
    public = (
        key.public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode()
    )
    return private, public


PRIVATE, PUBLIC = _key_pair()
OTHER_PRIVATE, OTHER_PUBLIC = _key_pair()


def load(name):
    """Import a module of the package, failing the test on an assertion when it cannot be imported.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
    """
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise AssertionError(f"cannot import {name}: {exc}") from None


def good_claims(role="editor", subject=None, **changes):
    """Return the claims of a good token from `access_claims`, with any claim changed or set to `REMOVE`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#acceptance-criteria
    """
    contract = load("service_auth.contract")
    claims = dict(contract.access_claims(subject or str(uuid.uuid4()), role, issuer=ISSUER, audience=AUDIENCE))
    claims.update(changes)
    return {name: value for name, value in claims.items() if value is not REMOVE}


def sign(claims, key=PRIVATE, algorithm="RS256"):
    """Sign claims with PyJWT, as the tests may (build rule A).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules-for-the-build
    """
    return jwt.encode(claims, key, algorithm=algorithm)


def verify(token, *, public_key=PUBLIC, issuer=ISSUER, audience=AUDIENCE):
    """Call `verify_access_token` with the test's key, issuer, and audience unless told otherwise.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
    """
    return load("service_auth.verify").verify_access_token(
        token, public_key=public_key, issuer=issuer, audience=audience
    )


def refusal(token, **kwargs):
    """Verify a token that must be refused and return the reason of its `InvalidToken`.

    Fails the test on an assertion when the token is accepted or when any other
    kind of error escapes.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules
    """
    errors = load("service_auth.errors")
    try:
        verify(token, **kwargs)
    except errors.InvalidToken as exc:
        return exc.reason
    except Exception as exc:  # noqa: BLE001 - any other error is the failure this helper reports
        raise AssertionError(f"{type(exc).__name__} escaped instead of InvalidToken: {exc}") from None
    raise AssertionError("the token was accepted")
