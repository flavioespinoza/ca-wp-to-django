"""`set_password USERNAME`: set an account's password, read from standard input.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
"""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from accounts.models import Account
from accounts.passwords import read_password


class Command(BaseCommand):
    """Set an account's password from standard input, checked with Django's validators.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    help = "Set an account's password. The password is read from standard input."

    def add_arguments(self, parser):
        """Take the username.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        parser.add_argument("username")

    def handle(self, *args, **options):
        """Find the account, read and check the password, and save its hash.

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
        account.save(update_fields=["password"])
        self.stdout.write(f"password set for {account.username}")
