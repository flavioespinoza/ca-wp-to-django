"""Acceptance tests for issue #187: the protected write refuses a short description with nothing visible in it.

Done When item C of the issue: one zero-width space, several of them, and one
mixed with ordinary spaces answer 400 naming `short_description` and leave the
row unchanged; a family emoji (joined with zero-width joiners) and a word with a
zero-width joiner answer 200 and are stored as sent. Other values with no
visible character (a byte order mark, a soft hyphen, a direction mark, a line
separator, a no-break space, and a lone combining mark) are refused the same
way. The brand is planted and the tokens are got as module 330's own tests do,
with that file's helpers; that sealed file is not changed.

The characters are written as escapes so the file shows what it tests.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
"""

import pytest
from test_i32_module_330 import assert_unchanged, listed_brand, patch, plant_brand, tokens

ZWSP = "\u200b"

REFUSED = [
    pytest.param(ZWSP, id="one-zero-width-space"),
    pytest.param(ZWSP * 5, id="several-zero-width-spaces"),
    pytest.param(f"  {ZWSP}  {ZWSP} ", id="zero-width-spaces-mixed-with-spaces"),
    pytest.param("\ufeff", id="a-byte-order-mark"),
    pytest.param("\u00ad", id="a-soft-hyphen"),
    pytest.param("\u200e\u200f", id="direction-marks"),
    pytest.param("\u2028", id="a-line-separator"),
    pytest.param("\u00a0\u3000", id="no-break-and-ideographic-spaces"),
    pytest.param("\u0301", id="a-lone-combining-mark"),
]

ACCEPTED = [
    pytest.param("\U0001f468\u200d\U0001f469\u200d\U0001f467", id="a-family-emoji-joined-with-zwj"),
    pytest.param("\u0915\u094d\u200d\u0937", id="a-hindi-word-with-a-zero-width-joiner"),
    pytest.param("\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645", id="a-persian-word-with-a-zero-width-non-joiner"),
    pytest.param(f"{ZWSP}Acme{ZWSP} Insurance", id="visible-text-between-zero-width-spaces"),
]


@pytest.mark.parametrize("value", REFUSED)
def test_i187_c_a_value_with_nothing_visible_is_400_and_nothing_changes(value):
    """Issue #187, item C: an editor sending only invisible characters gets 400 naming the key, and nothing is written.

    Planted fault: the field trims only what `str.strip` calls white space, so
    a zero-width space is "not blank" and an empty line is saved.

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
def test_i187_c_text_with_a_joiner_among_visible_characters_is_200_and_stored_as_sent(text):
    """Issue #187, item C: an editor sending text with an invisible character among visible ones gets 200, as sent.

    Planted fault: every invisible character is stripped or refused, so a
    family emoji falls apart into three faces and a joined word breaks.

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
