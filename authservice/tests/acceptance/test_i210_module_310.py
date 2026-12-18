"""Acceptance test for module 310, an address the auth service does not have (issue #210).

The service answered an unknown address with the framework's HTML page, while
its `400` and its `500` were JSON. It is hole 49, found by a blind tester on
the fixed build. A caller who forgets the last slash of `/api/token/` meets
it first.

The test checks one criterion, I210-AC1, over HTTP. The helpers are those of
`test_i178_module_310.py`.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
"""

import pytest
from test_i178_module_310 import AUTH_URL, try_request


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("GET", "/api/nothing-here/", None),
        ("GET", "/", None),
        ("POST", "/api/token", {"username": "nobody", "password": "not-a-password"}),
        ("POST", "/api/token/refresh", {"refresh": "not-a-token"}),
    ],
)
def test_i210_ac1_an_unknown_address_is_a_json_404(method, path, payload):
    """I210-AC1 (hole 49): an unknown address, `/api/token` without its last slash among them, is a JSON `404`.

    The body is one fixed text and repeats nothing of the request.

    Planted fault: no `handler404` is set, so the framework's HTML page answers.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    reply = try_request(method, path, payload=payload)
    assert reply is not None, f"no HTTP answer from {AUTH_URL}{path}"
    kind = reply.headers.get("content-type", "")
    assert (reply.status, kind) == (404, "application/json"), (
        f"{method} {path}: {reply.status} {kind} {reply.body[:80]}"
    )
    assert reply.json() == {"detail": "Not found."}, reply.body
