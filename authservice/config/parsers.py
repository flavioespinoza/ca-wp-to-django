"""The JSON parser of the two endpoints: the framework's own, with a 400 for a body nested too deeply.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
"""

from rest_framework.exceptions import ParseError
from rest_framework.parsers import JSONParser


class DepthSafeJSONParser(JSONParser):
    """Read JSON as the framework does, and answer 400 where Python gives up on the depth of it.

    The framework turns a `ValueError` into a 400 and lets a `RecursionError`
    through, so such a body was a 500 for a caller with no account (Contract A).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """

    def parse(self, stream, media_type=None, parser_context=None):
        """Return the parsed body, or raise a `ParseError` that repeats nothing of it.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
        """
        try:
            return super().parse(stream, media_type=media_type, parser_context=parser_context)
        except RecursionError:
            raise ParseError("JSON parse error - nested too deeply") from None
