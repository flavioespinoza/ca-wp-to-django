"""The protected write endpoint: `PATCH /api/brands/<slug>/`, for editors only (decisions 330.2 to 330.15).

The token is checked here, with the shared library's adapter and the auth
service's public key, and nowhere else: no call to the auth service and no
account lookup (decision 330.4). Only this view checks a token (decision 330.5).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
"""

import logging

from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import APIView
from service_auth.contract import ROLE_EDITOR
from service_auth.drf import AccessTokenAuthentication, HasRole

from catalog.models import Brand
from catalog.serializers import BrandRowSerializer
from catalog.slugs import slug_forms
from catalog.views import brand_list_queryset
from catalog.write_serializers import BrandWriteSerializer

logger = logging.getLogger("catalog.write")

# One body for every 401: it never says which check failed (Contract D).
REFUSED = "Authentication credentials were not provided or are not valid."


class BrandWriteView(APIView):
    """Change one brand's short description: no token or a bad one is 401, a reader 403, an editor 200.

    The framework checks the token and the role before the handler runs, so a
    caller without rights learns nothing about which brands exist (rule A).
    Only `PATCH` and `OPTIONS` are served; every other method is 405.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#decisions
    """

    authentication_classes = [AccessTokenAuthentication]
    permission_classes = [HasRole(ROLE_EDITOR)]
    http_method_names = ["patch", "options"]

    def handle_exception(self, exc):
        """Give every 401 the same body and the `Bearer` challenge, whatever check failed.

        The adapter names the reason a token was refused; this view does not
        pass it on (Contract D).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--330-protected-write-endpoint.md#contract
        """
        if isinstance(exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
            exc = exceptions.AuthenticationFailed(REFUSED)
        return super().handle_exception(exc)

    def patch(self, request, slug):
        """Find the brand by its lowercased slug, check the body, write one column and the update time.

        Answers with the brand's row in the shape of a row of the list.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ae
        """
        brand = Brand.objects.filter(slug__in=slug_forms(slug.lower())).first()
        if brand is None:
            raise exceptions.NotFound()
        serializer = BrandWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        brand.short_description = serializer.validated_data["short_description"]
        brand.save(update_fields=["short_description", "updated_at"])
        logger.info("short_description of %s changed by %s", brand.slug, request.user.id)
        row = brand_list_queryset().get(pk=brand.pk)
        return Response(BrandRowSerializer(row).data)
