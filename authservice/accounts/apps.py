"""The app config for `accounts`.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
"""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Register the `accounts` app, which owns the project's user model, `Account`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    name = "accounts"
    default_auto_field = "django.db.models.BigAutoField"
