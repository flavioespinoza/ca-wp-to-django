"""The account: the project's user model, with its uuid, role, and WordPress id (decision 310.3).

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
"""

import uuid

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import models
from service_auth.contract import ROLE_EDITOR, ROLE_READER


class AccountManager(BaseUserManager):
    """Make accounts with a hashed password, as Django's own user manager does.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
    """

    use_in_migrations = True

    def create_user(self, username, password=None, **fields):
        """Make and save an account; a password of None leaves it unusable until one is set.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
        """
        if not username:
            raise ValueError("an account needs a username")
        fields.setdefault("email", "")
        if fields["email"]:
            fields["email"] = self.normalize_email(fields["email"])
        account = self.model(username=self.model.normalize_username(username), **fields)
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
    username = models.CharField(max_length=150, unique=True, validators=[UnicodeUsernameValidator()])
    email = models.EmailField(blank=True)
    display_name = models.CharField(max_length=255, blank=True)
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default=ROLE_READER)
    is_active = models.BooleanField(default=True)
    wp_user_id = models.PositiveBigIntegerField(unique=True, null=True, blank=True)

    objects = AccountManager()

    USERNAME_FIELD = "username"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        """Name the account by its username, never by a password or a token.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
        """
        return self.username
