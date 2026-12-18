"""Answers given outside the views: errors as JSON under `/api/`, and old addresses that keep their query string.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--100-main-app-skeleton.md#decisions
"""

import re
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.redirects.middleware import RedirectFallbackMiddleware
from django.contrib.redirects.models import Redirect
from django.contrib.sites.shortcuts import get_current_site
from django.http import JsonResponse
from django.utils.encoding import escape_uri_path, iri_to_uri
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import defaults

API_PREFIX = "/api/"
# One percent-encoded byte, such as `%E6`.
ENCODED_BYTE = re.compile("%[0-9A-F]{2}")


def server_error(request):
    """Answer an unhandled error `500`: one fixed JSON text under `/api/`, the framework's page elsewhere.

    The error itself goes to the log (decision 100.13), never to the caller.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    if request.path.startswith(API_PREFIX):
        return JsonResponse({"detail": "Server error."}, status=500)
    return defaults.server_error(request)


def bad_request(request, exception):
    """Answer a request the framework refuses `400`: one fixed JSON text under `/api/`, its page elsewhere.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--200-catalog-models-and-brand-list-endpoint.md#decisions
    """
    if request.path.startswith(API_PREFIX):
        return JsonResponse({"detail": "Bad request."}, status=400)
    return defaults.bad_request(request, exception)


class OldAddressMiddleware(RedirectFallbackMiddleware):
    """Answer an old address with `301` to the new one, keeping its query string and never leaving the site.

    The framework's middleware looks up the whole address, so an old link with
    a query string is not found (decision 220.19).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
    """

    def process_response(self, request, response):
        """Look a `404` up as the framework does, query string included, and then by its path alone.

        Both look-ups also try WordPress's lower case hex, the form the import
        records. A target found by the path alone gets the query string added.
        A target on another site, or with any scheme, is not followed: the
        `404` stands.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--220-wordpress-content-import.md#decisions
        """
        if response.status_code != 404:
            return response
        path = escape_uri_path(request.path)
        query = iri_to_uri(request.META.get("QUERY_STRING", ""))
        paths = [path]
        if settings.APPEND_SLASH and not path.endswith("/"):
            paths.append(f"{path}/")
        # Django writes an encoded letter in upper case hex; WordPress, and so the import, in lower case.
        paths += [ENCODED_BYTE.sub(lambda byte: byte[0].lower(), each) for each in paths]
        # Each address to look up, most exact first, with the query string its target still needs.
        wanted = {f"{each}?{query}": "" for each in paths} if query else {}
        wanted.update({each: query for each in paths})

        recorded = Redirect.objects.filter(site=get_current_site(request), old_path__in=wanted)
        targets = dict(recorded.values_list("old_path", "new_path"))
        old_path = next((address for address in wanted if address in targets), None)
        if old_path is None:
            return response
        target = targets[old_path]
        if target == "":
            return self.response_gone_class()
        if not url_has_allowed_host_and_scheme(target, allowed_hosts=None):
            return response
        if wanted[old_path]:
            parts = urlsplit(target)
            target = parts._replace(query="&".join(filter(None, (parts.query, query)))).geturl()
        return self.response_redirect_class(target)
