"""What a write may hold: exactly one key, `short_description` (decision 330.8).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ad
"""

import re
import unicodedata

from rest_framework import serializers

from catalog.models import Brand

SHORT_DESCRIPTION_MAX = Brand._meta.get_field("short_description").max_length

# A `<` opens HTML only when a letter, `/`, `!`, or `?` follows it: a start tag, an end tag, a comment or
# declaration, or a processing instruction, the branches of Python's own `html.parser`. Any other `<`, and
# every `&` and `>`, is text (decision 330.16).
MARKUP = re.compile(r"<[A-Za-z/!?]")

# A character shows nothing when the Unicode category of its code point is one of these: Cc control, Cf format
# (zero-width space, joiners, byte order mark, soft hyphen, direction marks), Cs surrogate, Co private use,
# Cn unassigned, Zs space, Zl line separator, Zp paragraph separator, and Mn and Me, marks that need a base
# character to attach to. A value whose characters are all in these categories shows nothing (decision 330.19).
INVISIBLE_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Co", "Cn", "Zs", "Zl", "Zp", "Mn", "Me"})


def has_visible_character(text):
    """Return True when at least one character of `text` is outside the invisible Unicode categories.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """
    return any(unicodedata.category(char) not in INVISIBLE_CATEGORIES for char in text)


class PlainTextField(serializers.CharField):
    """A `CharField` that takes a JSON string only, holding no HTML tag or comment (issue #171).

    The framework's `CharField` turns a number into its text, so `123` was saved
    as "123"; a bool, a list, or an object it already refuses as not a string.
    This field refuses a number the same way, a value with no visible character
    (a zero-width space, say), and a value that opens a tag or a comment.
    `AT&T`, `rated <3 by users`, and `5 > 4` pass as sent.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """

    default_error_messages = {
        "markup": "HTML tags and comments are not allowed; send plain text.",
        "invisible": "Send at least one visible character.",
    }

    def to_internal_value(self, data):
        """Refuse anything but a string before the framework turns it into text, then refuse markup.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
        """
        if not isinstance(data, str):
            self.fail("invalid")
        value = super().to_internal_value(data)
        if not has_visible_character(value):
            self.fail("invisible")
        if MARKUP.search(value):
            self.fail("markup")
        return value


class BrandWriteSerializer(serializers.Serializer):
    """Accept `short_description` only: a string with a visible character, at most 500 characters, no HTML.

    A missing key, a blank value, one with no visible character, a longer
    value, a value that is not a string or holds an HTML tag or comment, or any
    other key answers 400, naming the key at fault. Nothing is saved here; the view writes one column.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """

    short_description = PlainTextField(max_length=SHORT_DESCRIPTION_MAX, allow_blank=False, trim_whitespace=True)

    def to_internal_value(self, data):
        """Refuse any key but `short_description` before the value itself is checked.

        A caller who sends `name` and gets 200 would believe the name changed
        (Alternatives Considered, item D).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#alternatives-considered
        """
        if isinstance(data, dict):
            others = sorted(key for key in data if key not in self.fields)
            if others:
                raise serializers.ValidationError({key: ["This field cannot be changed here."] for key in others})
        return super().to_internal_value(data)
