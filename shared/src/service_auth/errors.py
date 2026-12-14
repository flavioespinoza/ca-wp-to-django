"""The one error of the package: `InvalidToken`, with a short reason code (decision 300.7).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
"""

REASONS = frozenset(
    {
        "malformed",
        "bad_signature",
        "wrong_algorithm",
        "expired",
        "missing_claim",
        "wrong_type",
        "wrong_issuer",
        "wrong_audience",
        "unsupported_version",
        "bad_subject",
        "unknown_role",
    }
)


class InvalidToken(Exception):
    """A token was refused. `reason` is one code of `REASONS`; the token, a key, and the library's text never are.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules
    """

    def __init__(self, reason):
        """Hold the reason code, refusing a code that is not one of `REASONS`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
        """
        if reason not in REASONS:
            raise ValueError(f"unknown reason code {reason!r}")
        super().__init__(reason)
        self.reason = reason
