"""The two token classes: the package's own, subclassed to the spec (decisions 310.5 to 310.9, Option A).

Three of the package's public methods are overridden, and nothing of its code
is changed or copied:

- `get_token_backend` -- the package builds one signing setup when it is first
  imported (`rest_framework_simplejwt/state.py` line 4, `tokens.py` lines 240
  to 252). Here a new one is built from the key files on every use, so
  `rotate_keys` takes effect at once in every worker (decision 310.9).
- `RefreshToken.for_user` -- the package writes `user_id`-style claims of its
  own (`tokens.py` lines 216 to 238). Here a refresh token's claims are the
  shared library's nine, from `access_claims`, with `token_type` set to
  `refresh` and a lifetime of one day, so the verifier refuses it as
  `wrong_type` (Contract D).
- `RefreshToken.access_token` -- the package copies the refresh token's claims,
  role included, into the new access token (`tokens.py` lines 393 to 413).
  Here the account is read again and the access token's payload is exactly the
  return value of `access_claims` (rule D, decision 310.7).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
"""

import logging

from django.conf import settings
from rest_framework.exceptions import APIException, AuthenticationFailed
from rest_framework_simplejwt.backends import TokenBackend
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from service_auth.contract import REFRESH, access_claims

from accounts import keys
from accounts.models import Account

logger = logging.getLogger(__name__)

ALGORITHM = "RS256"
REFRESH_LIFETIME_SECONDS = 86400


class SigningKeysUnavailable(APIException):
    """Returned as 503 when a signing or verifying key file cannot be read (decision 310.15).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    status_code = 503
    default_detail = "The auth service cannot issue or check tokens right now."
    default_code = "signing_keys_unavailable"


def current_backend():
    """Build the package's signing setup from the key files as they are now.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    try:
        signing_key = keys.load_private_key()
        verifying_key = keys.load_public_key()
    except keys.KeyFileError as exc:
        logger.error("auth signing key unavailable at %s: %s", exc.path, exc.original)
        raise SigningKeysUnavailable() from None
    return TokenBackend(
        ALGORITHM,
        signing_key=signing_key,
        verifying_key=verifying_key,
        audience=settings.AUTH_TOKEN_AUDIENCE,
        issuer=settings.AUTH_TOKEN_ISSUER,
        leeway=0,
    )


def claims_for(account, *, now, lifetime_seconds=None):
    """Return the shared library's nine claims for an account, its `uuid` as the subject.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
    """
    extra = {} if lifetime_seconds is None else {"lifetime_seconds": lifetime_seconds}
    return access_claims(
        account.uuid,
        account.role,
        issuer=settings.AUTH_TOKEN_ISSUER,
        audience=settings.AUTH_TOKEN_AUDIENCE,
        now=now,
        **extra,
    )


def end_sessions(account):
    """Blacklist every refresh token of `account` that still works, so each earlier session ends (decision 310.10).

    Call it in the transaction that saved the new password: that write holds
    the account's row, and login and refresh lock the same row before they
    issue a refresh token, so none can be issued unseen in between.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    live = OutstandingToken.objects.filter(user=account, blacklistedtoken__isnull=True)
    BlacklistedToken.objects.bulk_create([BlacklistedToken(token=token) for token in live])


class ServiceAccessToken(AccessToken):
    """An access token: the nine claims of `access_claims` and nothing else, signed RS256.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-aj
    """

    def get_token_backend(self):
        """Sign and check with the key files as they are now.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        return current_backend()

    @classmethod
    def for_account(cls, account):
        """Return a new access token for `account`, its payload the return value of `access_claims`.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
        """
        token = cls()
        token.payload = claims_for(account, now=token.current_time)
        return token


class ServiceRefreshToken(RefreshToken):
    """A refresh token: the nine claim names, `token_type` `refresh`, one day, single use.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-am
    """

    access_token_class = ServiceAccessToken

    def get_token_backend(self):
        """Sign and check with the key files as they are now.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        return current_backend()

    @classmethod
    def for_user(cls, user):
        """Return a new refresh token for an account and record it as outstanding, for the blacklist.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
        """
        token = cls()
        payload = claims_for(user, now=token.current_time, lifetime_seconds=REFRESH_LIFETIME_SECONDS)
        payload[api_settings.TOKEN_TYPE_CLAIM] = REFRESH
        token.payload = payload
        token.outstand()
        return token

    def active_account(self, *, lock=False):
        """Return the active `Account` for this refresh token, or raise 401 when gone or inactive.

        With `lock`, inside a transaction, the account's row stays locked until
        the transaction ends, so a password change waits for it or it waits for
        the change (decision 310.10).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
        """
        accounts = Account.objects.select_for_update() if lock else Account.objects
        account = accounts.filter(uuid=self.payload.get(api_settings.USER_ID_CLAIM)).first()
        if account is None or not account.is_active:
            raise AuthenticationFailed("No active account found for the given token.", "no_active_account")
        return account

    @property
    def access_token(self):
        """Return a new access token built from the account as it is in the database now.

        The role is the account's role at this moment, not the one this token
        carries; an account that is gone or not active gets 401.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
        """
        return self.access_token_class.for_account(self.active_account())
