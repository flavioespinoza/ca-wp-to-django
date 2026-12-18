"""How the main app reads a JSON request body.

Kept apart from `config.responses`: the framework loads its parsers with its views, before the models may be ready.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
"""

from rest_framework.exceptions import ParseError
from rest_framework.parsers import JSONParser


class DepthSafeJSONParser(JSONParser):
    """The framework's JSON parser, answering `400` to a body nested too deeply to read.

    Python gives up on such a body with a `RecursionError`, which the
    framework does not catch, so it was a `500` (decision 330.18).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """

    def parse(self, stream, media_type=None, parser_context=None):
        """Parse the body as the framework does, and refuse one Python cannot follow to the end.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
        """
        try:
            return super().parse(stream, media_type, parser_context)
        except RecursionError as exc:
            raise ParseError("JSON parse error - nested too deeply") from exc
