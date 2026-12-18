"""Issue #188 (hole 44): the adapter's header check and role check have tests that fail when they are faulty.

`AccessTokenAuthentication.authenticate` (`drf.py`, lines 56 to 59) had no test that sends a scheme other than
`Bearer`, or a header with a part too many. `HasRole` had no test that asks for a role that is part of the
caller's. Each test below passes on the library as it is and fails with its fault planted. The library's
code and version are not changed.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
"""

import base64
import hashlib
import hmac
import json
from types import SimpleNamespace

from django.test import override_settings
from drf_support import AUDIENCE, ISSUER, PUBLIC, load, token

SHARED_SECRET = "a-shared-secret-of-the-kind-an-hmac-token-is-signed-with"


def call_with_header(authorization):
    """Call the protected view with `authorization` as the whole `Authorization` header, whatever it says.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    load("service_auth.drf")
    from rest_framework.test import APIClient

    client = APIClient()
    client.raise_request_exception = False
    return client.get("/protected/", HTTP_AUTHORIZATION=authorization)


def assert_a_401_with_a_challenge(response):
    """Fail unless `response` is `401` with `WWW-Authenticate: Bearer`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    assert response.status_code == 401, response.status_code
    assert response.headers.get("WWW-Authenticate", "").startswith("Bearer"), dict(response.headers)


def test_i188_a_good_token_under_another_scheme_is_401():
    """A good editor token sent under `Basic`, `Token`, `Digest`, or `Bearerx` is `401`, never `200`.

    Planted fault: the scheme check is removed, so any scheme with a token is accepted.
    Source: a probe of the finished build (issue #174), survived the sealed tests.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    good, _subject = token("editor")
    for scheme in ("Basic", "Token", "Digest", "Bearerx", "JWT"):
        assert_a_401_with_a_challenge(call_with_header(f"{scheme} {good}"))


def test_i188_the_bearer_scheme_is_still_accepted_in_any_case():
    """The one scheme, `Bearer`, is accepted whatever its case, so the test above is not a blanket refusal.

    Source: new; the real library reads the scheme without regard to case.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    good, subject = token("editor")
    for scheme in ("Bearer", "bearer", "BEARER"):
        response = call_with_header(f"{scheme} {good}")
        assert response.status_code == 200, (scheme, response.status_code)
        assert response.json()["id"] == subject, response.json()


def test_i188_a_header_with_a_part_too_many_is_401():
    """A good token followed by one more word, or by itself again, is `401`; so is `Bearer` with no token.

    Planted fault: the two-part check is removed, so `Bearer <token> junk` is accepted (and a bare `Bearer`
    is a `500`).
    Source: a probe of the finished build (issue #174), survived the sealed tests.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    good, _subject = token("editor")
    for header in (f"Bearer {good} junk", f"Bearer {good} {good}", "Bearer", "Bearer  "):
        assert_a_401_with_a_challenge(call_with_header(header))


def test_i188_has_role_in_the_adapter_matches_the_whole_word():
    """`HasRole("edit")` lets an editor token in no more than `HasRole("editors")` does; `HasRole("editor")` does.

    Planted fault: the role check answers `role in claims.role`, so a part of the caller's role is let in.
    Source: a probe of the finished build (issue #174), survived the sealed tests.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    adapter = load("service_auth.drf")
    editor_token, _subject = token("editor")
    claims = load("service_auth.verify").verify_access_token(
        editor_token, public_key=PUBLIC, issuer=ISSUER, audience=AUDIENCE
    )
    request = SimpleNamespace(user=adapter.TokenUser(claims))
    assert adapter.HasRole("editor").has_permission(request, None) is True
    for asked in ("edit", "ditor", "", "editors", "Editor"):
        assert adapter.HasRole(asked).has_permission(request, None) is False, asked


def _b64(data):
    """Return `data` as unpadded base64url text.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def test_i188_an_hs256_token_is_401_even_when_the_configured_key_is_a_plain_secret():
    """An editor's claims signed `HS256` with the configured key are `401`.

    Planted fault: `ALGORITHMS` lists `HS256` beside `RS256`; a key that is not a PEM is then a valid HMAC
    secret, and the view answers `200`.
    Source: a probe of the finished build (issue #174), survived the sealed tests.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
    """
    contract = load("service_auth.contract")
    claims = contract.access_claims("2f4c1f7e-6c1a-4a53-9d3e-0a6f8d2b7c11", "editor", issuer=ISSUER, audience=AUDIENCE)
    signing_input = ".".join(
        _b64(json.dumps(part, separators=(",", ":")).encode()) for part in ({"alg": "HS256", "typ": "JWT"}, claims)
    )
    signature = hmac.new(SHARED_SECRET.encode(), signing_input.encode(), hashlib.sha256).digest()
    forged = f"{signing_input}.{_b64(signature)}"
    with override_settings(SERVICE_AUTH={"PUBLIC_KEY": SHARED_SECRET, "ISSUER": ISSUER, "AUDIENCE": AUDIENCE}):
        assert_a_401_with_a_challenge(call_with_header(f"Bearer {forged}"))
