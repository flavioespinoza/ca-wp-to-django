"""What a write may hold: exactly one key, `short_description` (decision 330.8).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ad
"""

from rest_framework import serializers

from catalog.models import Brand

SHORT_DESCRIPTION_MAX = Brand._meta.get_field("short_description").max_length


class BrandWriteSerializer(serializers.Serializer):
    """Accept `short_description` only: text, not blank once trimmed, at most 500 characters.

    A missing key, a blank or longer value, or any other key answers 400,
    naming the key at fault. Nothing is saved here; the view writes one column.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """

    short_description = serializers.CharField(max_length=SHORT_DESCRIPTION_MAX, allow_blank=False, trim_whitespace=True)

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
