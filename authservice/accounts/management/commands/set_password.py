"""`set_password USERNAME`: set an account's password, read from standard input, and end its earlier sessions.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
"""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Account
from accounts.passwords import read_password
from accounts.tokens import end_sessions


class Command(BaseCommand):
    """Set an account's password from standard input, checked with Django's validators; every earlier session ends.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    help = "Set an account's password, read from standard input. Every refresh token issued before stops working."

    def add_arguments(self, parser):
        """Take the username.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        parser.add_argument("username")

    def handle(self, *args, **options):
        """Find the account, read and check the password, then save its hash and end its sessions in one transaction.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
        """
        account = Account.objects.filter(username=options["username"]).first()
        if account is None:
            raise CommandError("no such account")
        password = read_password(self.stdin if hasattr(self, "stdin") else None)
        try:
            validate_password(password, user=account)
        except ValidationError as error:
            raise CommandError("; ".join(error.messages)) from None
        account.set_password(password)
        with transaction.atomic():
            account.save(update_fields=["password"])
            end_sessions(account)
        self.stdout.write(f"password set for {account.username}")
