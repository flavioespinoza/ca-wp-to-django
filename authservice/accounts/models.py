"""The account: the project's user model, with its uuid, role, and WordPress id (decision 310.3).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
"""

import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.core.validators import RegexValidator
from django.db import models
from django.utils.deconstruct import deconstructible
from service_auth.contract import ROLE_EDITOR, ROLE_READER


@deconstructible
class UsernameValidator(RegexValidator):
    """Django's own username characters, and spaces between them, because a WordPress login may hold spaces.

    A space at either end is refused: the login endpoint trims what it is
    sent, so an account with such a name could never log in (decision 310.3).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    regex = r"^[\w.@+-]+(?: +[\w.@+-]+)*\Z"
    message = (
        "Enter a valid username. This value may contain only letters, numbers, "
        "and @/./+/-/_ characters, with spaces only between them."
    )
    flags = 0


def format_validation_error(error):
    """Turn a Django `ValidationError` into one plain line naming each failing field and reason.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """
    if hasattr(error, "message_dict"):
        return "; ".join(f"{name}: {' '.join(messages)}" for name, messages in error.message_dict.items())
    return "; ".join(error.messages)


class AccountManager(BaseUserManager):
    """Make accounts with a hashed password, as Django's own user manager does.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
    """

    use_in_migrations = True

    def create_user(self, username, password=None, **fields):
        """Normalize, validate, and save an account; a password of None leaves it unusable until one is set.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
        """
        if not username:
            raise ValueError("an account needs a username")
        fields.setdefault("email", "")
        account = self.model(username=username, **fields)
        account.full_clean(exclude=["password", "last_login"])
        account.set_password(password)
        account.save(using=self._db)
        return account


class Account(AbstractBaseUser):
    """One account: the only id that leaves the service is `uuid`; `role` is reader or editor.

    `password` and `last_login` come from Django's base user, so passwords are
    stored with Django's hashers (rule E).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
    """

    ROLE_CHOICES = [(ROLE_READER, "reader"), (ROLE_EDITOR, "editor")]

    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    username = models.CharField(max_length=150, unique=True, validators=[UsernameValidator()])
    email = models.EmailField(blank=True)
    display_name = models.CharField(max_length=255, blank=True)
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default=ROLE_READER)
    is_active = models.BooleanField(default=True)
    wp_user_id = models.PositiveBigIntegerField(unique=True, null=True, blank=True)

    objects = AccountManager()

    USERNAME_FIELD = "username"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = []

    def normalize_fields(self):
        """Normalize `username` (NFKC) and `email` in place so every caller checks the stored form.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        self.username = self.normalize_username(self.username or "")
        self.email = self.__class__.objects.normalize_email(self.email or "")

    def full_clean(self, exclude=None, validate_unique=True, validate_constraints=True):
        """Normalize `username` and `email` before running Django's field and uniqueness checks.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        self.normalize_fields()
        super().full_clean(
            exclude=exclude,
            validate_unique=validate_unique,
            validate_constraints=validate_constraints,
        )

    def __str__(self):
        """Name the account by its username, never by a password or a token.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
        """
        return self.username
