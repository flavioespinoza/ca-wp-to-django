"""Template context processors for the catalog app (decision 410.18).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
"""

from django.conf import settings


def environment(request):
    """Expose the configured `ENVIRONMENT` name to every template.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--410-server-rendered-pages.md#decisions
    """
    return {"environment": settings.ENVIRONMENT}
