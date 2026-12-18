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
from accounts.tokens import ServiceRefreshToken, current_backend


class LoginSerializer(TokenObtainPairSerializer):
    """Check a name and password with Django's own check and give a token pair.

    A wrong password, an unknown name, and an inactive account all fail the
    same check and get the same 401 (decision 310.4, rule C).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
    """

    token_class = ServiceRefreshToken

    def validate(self, attrs):
        """Load both keys before the password is checked, so unusable keys answer 503 whatever the password is.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        current_backend()
        return super().validate(attrs)

    @classmethod
    def get_token(cls, user):
        """Issue the refresh token under the account's row lock, unless the password was changed since it was checked.

        Without this a login that was under way when the password changed would
        open a session with the old password (decision 310.10).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        with transaction.atomic():
            current = Account.objects.select_for_update().filter(pk=user.pk).first()
            if current is None or current.password != user.password:
                raise AuthenticationFailed(cls.default_error_messages["no_active_account"], "no_active_account")
            return super().get_token(user)


class RefreshSerializer(TokenRefreshSerializer):
    """Take a refresh token once and give a new pair; the used token is blacklisted (decision 310.6).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
    """

    token_class = ServiceRefreshToken

    def validate(self, attrs):
        """Serialize refresh rotation under a row lock so a refresh token can succeed at most once.

        The account's row is locked first, as `set_password` locks it, so a
        password change and a refresh never overlap (decision 310.10).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#contract
        """
        try:
            with transaction.atomic():
                refresh = self.token_class(attrs["refresh"])
                account = refresh.active_account(lock=True)
                jti = refresh.payload[api_settings.JTI_CLAIM]
                OutstandingToken.objects.select_for_update().filter(jti=jti).first()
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
