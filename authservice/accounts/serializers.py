"""Login and refresh: the package's two serializers, pointed at the service's token class (decision 310.14).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
"""

from django.db import transaction
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from accounts.models import Account
from accounts.tokens import ServiceRefreshToken


class LoginSerializer(TokenObtainPairSerializer):
    """Check a name and password with Django's own check and give a token pair.

    A wrong password, an unknown name, and an inactive account all fail the
    same check and get the same 401 (decision 310.4, rule C).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
    """

    token_class = ServiceRefreshToken


class RefreshSerializer(TokenRefreshSerializer):
    """Take a refresh token once and give a new pair; the used token is blacklisted (decision 310.6).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
    """

    token_class = ServiceRefreshToken

    def validate(self, attrs):
        """Serialize refresh rotation under a row lock so a refresh token can succeed at most once.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
        """
        try:
            with transaction.atomic():
                refresh = self.token_class(attrs["refresh"])
                jti = refresh.payload[api_settings.JTI_CLAIM]
                OutstandingToken.objects.select_for_update().filter(jti=jti).first()
                account = refresh.active_account()
                _, created = refresh.blacklist()
                if not created:
                    raise TokenError("Token is blacklisted")
                access = refresh.access_token_class.for_account(account)
                refresh.payload["role"] = account.role
                refresh.set_jti()
                refresh.set_exp()
                refresh.set_iat()
                refresh.outstand()
                return {"access": str(access), "refresh": str(refresh)}
        except Account.DoesNotExist:
            raise AuthenticationFailed(self.error_messages["no_active_account"], "no_active_account") from None
