"""What a write may hold: exactly one key, `short_description` (decision 330.8).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ad
"""

import re

from rest_framework import serializers

from catalog.models import Brand

SHORT_DESCRIPTION_MAX = Brand._meta.get_field("short_description").max_length

# A `<` opens HTML only when a letter, `/`, `!`, or `?` follows it: a start tag, an end tag, a comment or
# declaration, or a processing instruction, the branches of Python's own `html.parser`. Any other `<`, and
# every `&` and `>`, is text (decision 330.16).
MARKUP = re.compile(r"<[A-Za-z/!?]")


class PlainTextField(serializers.CharField):
    """A `CharField` that takes a JSON string only, holding no HTML tag or comment (issue #171).

    The framework's `CharField` turns a number into its text, so `123` was saved
    as "123"; a bool, a list, or an object it already refuses as not a string.
    This field refuses a number the same way, and refuses a value that opens a
    tag or a comment. `AT&T`, `rated <3 by users`, and `5 > 4` pass as sent.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """

    default_error_messages = {"markup": "HTML tags and comments are not allowed; send plain text."}

    def to_internal_value(self, data):
        """Refuse anything but a string before the framework turns it into text, then refuse markup.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
        """
        if not isinstance(data, str):
            self.fail("invalid")
        value = super().to_internal_value(data)
        if MARKUP.search(value):
            self.fail("markup")
        return value


class BrandWriteSerializer(serializers.Serializer):
    """Accept `short_description` only: a string, not blank once trimmed, at most 500 characters, no HTML.

    A missing key, a blank or longer value, a value that is not a string or
    holds an HTML tag or comment, or any other key answers 400, naming the key
    at fault. Nothing is saved here; the view writes one column.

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
