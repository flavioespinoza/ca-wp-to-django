"""The two endpoints: `POST /api/token/` and `POST /api/token/refresh/` (Contract A and B).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
"""

from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.serializers import LoginSerializer, RefreshSerializer


class LoginView(TokenObtainPairView):
    """Exchange a name and password for an access token and a refresh token.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """

    serializer_class = LoginSerializer


class RefreshView(TokenRefreshView):
    """Exchange a refresh token, once, for a new access token and a new refresh token.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
    """

    serializer_class = RefreshSerializer
