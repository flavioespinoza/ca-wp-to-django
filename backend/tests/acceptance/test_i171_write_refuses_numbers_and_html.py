"""Acceptance tests for issue #171: the protected write refuses a number and HTML as the short description.

Done When item E of the issue: `123`, `3.14`, `true`, `["x"]`,
`<script>alert(1)</script>`, and `<b>x</b>` each answer 400 naming
`short_description` and leave the row unchanged, as do `</p>` and `<!-- -->`
from What Changes item B; `AT&T`, `rated <3 by users`, and `5 > 4` answer 200
and are stored as sent. The brand is planted and the tokens are got as module
330's own tests do, with that file's helpers; that sealed file is not changed.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
"""

import pytest
from test_i32_module_330 import assert_unchanged, listed_brand, patch, plant_brand, tokens

REFUSED = [
    pytest.param(123, id="an-integer"),
    pytest.param(3.14, id="a-decimal"),
    pytest.param(True, id="true"),
    pytest.param(["x"], id="a-list"),
    pytest.param("<script>alert(1)</script>", id="a-script-tag"),
    pytest.param("<b>x</b>", id="a-bold-tag"),
    pytest.param("</p>", id="a-closing-tag"),
    pytest.param("<!-- -->", id="a-comment"),
]

ACCEPTED = [
    pytest.param("AT&T", id="an-ampersand"),
    pytest.param("rated <3 by users", id="a-less-than-before-a-digit"),
    pytest.param("5 > 4", id="a-greater-than"),
]


@pytest.mark.parametrize("value", REFUSED)
def test_i171_e_a_value_that_is_not_plain_text_is_400_and_nothing_changes(value):
    """Issue #171, item E: an editor sending a non-string or a value with a tag or comment gets 400 naming the key.

    Planted fault: the field is the framework's `CharField`, which saves `123`
    as the text "123", and nothing looks for a tag.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    plant_brand()
    access, _ = tokens("editor")
    reply = patch(token=access, payload={"short_description": value})
    assert reply.status == 400, f"status {reply.status}: {reply.body[:200]!r}"
    body = reply.json()
    assert isinstance(body, dict) and "short_description" in body, f"body {reply.body[:200]!r}"
    assert_unchanged()


@pytest.mark.parametrize("text", ACCEPTED)
def test_i171_e_plain_text_with_ampersand_or_angle_brackets_is_200_and_stored_as_sent(text):
    """Issue #171, item E: an editor sending text that uses `&`, `<`, or `>` but holds no tag gets 200, stored as sent.

    Planted fault: any `<`, `>`, or `&` is refused, or the text is escaped before it is saved.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    plant_brand()
    access, _ = tokens("editor")
    reply = patch(token=access, payload={"short_description": text})
    assert reply.status == 200, f"status {reply.status}: {reply.body[:200]!r}"
    row = reply.json() or {}
    assert row.get("short_description") == text, f"answer {row!r}"
    listed = listed_brand() or {}
    assert listed.get("short_description") == text, f"the list shows {listed.get('short_description')!r}"
