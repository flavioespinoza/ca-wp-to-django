"""Django for the adapter tests, configured by the tests themselves, with no accounts app (decision 300.15).

The settings are made here, before any test runs, with `settings.configure()`.
`django.contrib.auth` is not installed, and the framework is told it has no
user class. The one view the tests call is built on each request, so the
package's absence fails a test on its status, not on collection.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
"""

import importlib

import django
from django.conf import settings
from django.urls import path
from drf_support import AUDIENCE, ISSUER, PUBLIC

settings.configure(
    DEBUG=False,
    ALLOWED_HOSTS=["testserver"],
    ROOT_URLCONF=__name__,
    INSTALLED_APPS=["rest_framework"],
    MIDDLEWARE=[],
    USE_TZ=True,
    REST_FRAMEWORK={
        "DEFAULT_AUTHENTICATION_CLASSES": [],
        "DEFAULT_PERMISSION_CLASSES": [],
        "UNAUTHENTICATED_USER": None,
        "UNAUTHENTICATED_TOKEN": None,
        "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    },
    SERVICE_AUTH={"PUBLIC_KEY": PUBLIC, "ISSUER": ISSUER, "AUDIENCE": AUDIENCE},
)
django.setup()


def protected(request, *args, **kwargs):
    """Answer one request with a view protected by the adapter and `HasRole("editor")`.

    The view says back the caller's `id` and `role` as the adapter gave them.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
    """
    from rest_framework.response import Response
    from rest_framework.views import APIView

    adapter = importlib.import_module("service_auth.drf")

    class Protected(APIView):
        """A view an editor may call.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#acceptance-criteria
        """

        authentication_classes = [adapter.AccessTokenAuthentication]
        permission_classes = [adapter.HasRole("editor")]

        def get(self, request):
            """Return the caller as the view saw it.

            See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#acceptance-criteria
            """
            return Response({"id": str(request.user.id), "role": request.user.role})

    return Protected.as_view()(request, *args, **kwargs)


urlpatterns = [path("protected/", protected)]
