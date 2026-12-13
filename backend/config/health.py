"""The health view: says whether the app can run a query on its database (decision 100.10).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#contract
"""

import logging

from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_safe

logger = logging.getLogger(__name__)


@csrf_exempt
@require_safe
def healthz(request):
    """Answer 200 when a query runs on the database, 503 when it cannot; GET and HEAD only.

    The body holds two fixed words and nothing else: no version, host, setting,
    or database error. The error goes to the log, not the client. The response
    is never cached. CSRF is exempt so a POST meets the 405 from
    `require_safe` rather than a 403 from the CSRF check.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#contract
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        logger.warning("healthz: database query failed", exc_info=True)
        response = JsonResponse({"status": "unavailable", "database": "unavailable"}, status=503)
    else:
        response = JsonResponse({"status": "ok", "database": "ok"})
    response["Cache-Control"] = "no-store"
    return response
