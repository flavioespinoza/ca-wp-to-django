"""The adapter for Django REST Framework, behind the extra "drf" (decision 300.10).

It looks nothing up in a database and works where `django.contrib.auth` is not
installed. No token or a bad one answers `401` with `WWW-Authenticate: Bearer`;
a good token with the wrong role answers `403`. The public key is read from
`SERVICE_AUTH["PUBLIC_KEY"]` on every check, and when it is a function it is
called every time, so a host picks up a rotated key without a restart (rule F).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
"""

from django.conf import settings
from rest_framework import authentication, exceptions, permissions

from service_auth.errors import InvalidToken
from service_auth.roles import has_role
from service_auth.verify import verify_access_token


class TokenUser:
    """The caller a verified token stands for: `id` is the subject, `role` its role; no database row.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """

    is_authenticated = True
    is_anonymous = False

    def __init__(self, claims):
        """Take the caller from verified claims.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
        """
        self.claims = claims
        self.id = claims.subject
        self.role = claims.role


class AccessTokenAuthentication(authentication.BaseAuthentication):
    """Read `Authorization: Bearer <token>` and verify it with the settings in `SERVICE_AUTH`.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """

    keyword = "Bearer"

    def authenticate(self, request):
        """Return `(TokenUser, Claims)` for a valid token, `None` with no bearer token, or raise for a bad one.

        Every `InvalidToken` becomes `AuthenticationFailed`, so the framework
        answers `401`, never `403` or `500` (rule E).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#rules
        """
        parts = authentication.get_authorization_header(request).split()
        if not parts or parts[0].lower() != self.keyword.lower().encode():
            return None
        if len(parts) != 2:
            raise exceptions.AuthenticationFailed("malformed")
        try:
            token = parts[1].decode("ascii")
        except UnicodeDecodeError:
            raise exceptions.AuthenticationFailed("malformed") from None
        conf = settings.SERVICE_AUTH
        public_key = conf["PUBLIC_KEY"]
        if callable(public_key):
            public_key = public_key()
        try:
            claims = verify_access_token(token, public_key=public_key, issuer=conf["ISSUER"], audience=conf["AUDIENCE"])
        except InvalidToken as exc:
            raise exceptions.AuthenticationFailed(exc.reason) from None
        return TokenUser(claims), claims

    def authenticate_header(self, request):
        """Name the challenge, so a missing or bad token is `401` with `WWW-Authenticate: Bearer`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
        """
        return self.keyword


class HasRole(permissions.BasePermission):
    """A permission that lets in only a caller whose role is exactly `role`.

    `HasRole("editor")` goes straight into a view's `permission_classes`: the
    framework calls each entry to make it, and calling this one returns itself.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
    """

    def __init__(self, role):
        """Hold the role this permission requires.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#decisions
        """
        self.role = role

    def __call__(self):
        """Return this permission, as the framework expects of an entry in `permission_classes`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--300-shared-auth-library.md#the-public-interface
        """
        return self

    def has_permission(self, request, view):
        """Let in a `TokenUser` whose verified claims pass `has_role`, the core's one role check.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ag
        """
        user = request.user
        return isinstance(user, TokenUser) and has_role(user.claims, self.role)
