"""Follow-up after review: through the adapter, a role of the wrong type answers `401`, never `500`.

Written after the red commit of module 300, on review (rule E: every
`InvalidToken` becomes a `401`).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules
"""

import json
import uuid

import jwt
from drf_support import AUDIENCE, ISSUER, PRIVATE, call, load


def test_i35_followup_a_list_role_is_401_not_500():
    """A good token whose `role` is a list gets `401` from the protected view.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules
    """
    contract = load("service_auth.contract")
    claims = dict(contract.access_claims(str(uuid.uuid4()), "editor", issuer=ISSUER, audience=AUDIENCE))
    claims["role"] = ["editor"]
    token = jwt.PyJWS().encode(json.dumps(claims).encode(), PRIVATE, algorithm="RS256")
    response = call(token)
    assert response.status_code == 401, response.status_code
