"""App configuration for the catalog (decision 200.1).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
"""

from django.apps import AppConfig


class CatalogConfig(AppConfig):
    """The `catalog` app: one app for the models, the migration, and the list endpoint.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """

    name = "catalog"
    default_auto_field = "django.db.models.BigAutoField"
