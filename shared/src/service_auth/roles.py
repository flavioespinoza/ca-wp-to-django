"""The role check: an exact match on the verified claims' role (decision 300.9).

The adapter's `HasRole` calls it, so the main app's protected endpoint runs this check.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
"""


def has_role(claims, role):
    """Return whether verified `claims` carry exactly `role`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
    """
    return claims.role == role
