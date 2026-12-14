"""Adapter tests of module 300: a view protected by the adapter, in a Django with no accounts app.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#acceptance-criteria
"""

from django.conf import settings
from django.test import override_settings
from drf_support import OTHER_PRIVATE, OTHER_PUBLIC, PUBLIC, call, token


def test_i35_ac16_no_token_is_401_with_a_bearer_challenge():
    """I35-AC16: with no `Authorization` header the view answers `401` with `WWW-Authenticate: Bearer`.

    Planted fault: the authentication class names no challenge, so the answer is `403`.
    Source: ported from run 4 F66 (no token: `401 WWW-Authenticate: Bearer`).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    response = call()
    assert response.status_code == 401, response.status_code
    assert response.headers.get("WWW-Authenticate", "").startswith("Bearer"), dict(response.headers)


def test_i35_ac17_a_reader_is_403():
    """I35-AC17: a good `reader` token gets `403`.

    Planted fault: the permission only checks that a caller is present.
    Source: ported from run 4 F66 (reader token: `403`).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    bearer, _ = token(role="reader")
    response = call(bearer)
    assert response.status_code == 403, response.status_code


def test_i35_ac18_an_editor_is_200_and_seen_by_subject():
    """I35-AC18: a good `editor` token gets `200`, and the view saw a caller whose `id` is the subject.

    Planted fault: the adapter looks the caller up in Django's user table.
    Source: ported from run 4 F67 (the caller is the token's subject, not a row).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """
    bearer, subject = token(role="editor")
    response = call(bearer)
    assert response.status_code == 200, response.status_code
    assert response.json()["id"] == subject, response.json()


def test_i35_ac19_an_expired_token_is_401():
    """I35-AC19: an expired token gets `401`, never `403` or `500`.

    Planted fault: `InvalidToken` is not translated, so the answer is `500`.
    Source: ported from run 4 F66 (expired token: `401`).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """
    bearer, _ = token(expired=True)
    response = call(bearer)
    assert response.status_code == 401, response.status_code


def test_i35_ac22_a_key_function_is_asked_every_time():
    """I35-AC22: with `PUBLIC_KEY` a function switched from the first key to the second, the answers are 200, 401, 200.

    Planted fault: the adapter calls the function once and keeps the key.
    Source: new; the spec names no prior proof.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules
    """
    current = {"key": PUBLIC}
    conf = dict(settings.SERVICE_AUTH, PUBLIC_KEY=lambda: current["key"])
    first, _ = token(role="editor")
    second, _ = token(role="editor", key=OTHER_PRIVATE)
    with override_settings(SERVICE_AUTH=conf):
        before = call(first).status_code
        current["key"] = OTHER_PUBLIC
        after_old = call(first).status_code
        after_new = call(second).status_code
    assert (before, after_old, after_new) == (200, 401, 200), (before, after_old, after_new)
