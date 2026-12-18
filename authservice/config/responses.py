"""Answers given when a view cannot: every error of this service is JSON with one fixed text (decision 310.15).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
"""

import logging

from django.db import InterfaceError, OperationalError
from django.http import JsonResponse
from rest_framework import views
from rest_framework.exceptions import APIException

logger = logging.getLogger("django.request")


class DatabaseUnavailable(APIException):
    """Returned as 503 when the auth database cannot be reached, whatever the caller sent.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    status_code = 503
    default_detail = "The auth service cannot reach its database right now."
    default_code = "database_unavailable"


def exception_handler(exc, context):
    """Answer a database that cannot be reached 503 and log it; leave every other error to the framework's handler.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    if isinstance(exc, (OperationalError, InterfaceError)):
        logger.error("auth database unavailable: %s", context["request"].path, exc_info=exc)
        exc = DatabaseUnavailable()
    return views.exception_handler(exc, context)


def server_error(request):
    """Answer an unhandled error 500; the error itself goes to the log, never to the caller.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    return JsonResponse({"detail": "Server error."}, status=500)


def bad_request(request, exception):
    """Answer a request the framework refuses before any view, such as one for an unknown host, 400.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    return JsonResponse({"detail": "Bad request."}, status=400)


def not_found(request, exception):
    """Answer an address this service does not have, such as one without its last slash, 404.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    return JsonResponse({"detail": "Not found."}, status=404)
