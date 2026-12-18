"""How the main app writes an error to its log: where it happened, and nothing the caller sent.

Kept apart from `config.responses`: logging is set up before the models can be imported.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
"""

import logging
import traceback


class NoMessageFormatter(logging.Formatter):
    """Print an error as its class and its code lines, without its message.

    A message can repeat what the caller sent: PostgreSQL's, for one, quotes
    the row it refuses. The class and the code lines hold none of it, so no
    token, password, or request body reaches the log (decision 100.13).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
    """

    def formatException(self, exc_info):
        """Return the code lines and the class of the error and of each error behind it, oldest first.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
        """
        chain = []
        error = exc_info[1]
        while error is not None and error not in chain:
            chain.append(error)
            error = error.__cause__ or (None if error.__suppress_context__ else error.__context__)
        return "\n".join(
            "Traceback (most recent call last):\n"
            + "".join(traceback.format_tb(error.__traceback__))
            + f"{type(error).__module__}.{type(error).__qualname__} (message left out)"
            for error in reversed(chain)
        )
