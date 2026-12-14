"""Helpers for the adapter tests: two key pairs made at start, tokens signed with them, and one call helper.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules-for-the-build
"""

import importlib
import time
import uuid

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

ISSUER = "https://auth.example.test"
AUDIENCE = "brand-reviews"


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


def token(role="editor", subject=None, key=PRIVATE, expired=False):
    """Return a good token signed with `key` (or an expired one), and its subject.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#acceptance-criteria
    """
    contract = load("service_auth.contract")
    subject = subject or str(uuid.uuid4())
    claims = dict(contract.access_claims(subject, role, issuer=ISSUER, audience=AUDIENCE))
    if expired:
        now = int(time.time())
        claims["iat"], claims["exp"] = now - 60, now - 1
    return jwt.encode(claims, key, algorithm="RS256"), subject


def call(bearer=None):
    """Call the protected view through the framework's test client; a server error comes back as a 500.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#files
    """
    load("service_auth.drf")
    from rest_framework.test import APIClient

    client = APIClient()
    client.raise_request_exception = False
    headers = {"HTTP_AUTHORIZATION": f"Bearer {bearer}"} if bearer else {}
    return client.get("/protected/", **headers)
