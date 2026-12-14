"""`create_account USERNAME [--role reader|editor] [--email E] [--display-name N]`: make one account.

The password is read from standard input. The command prints the new
account's `uuid`, the only id that leaves the service.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
"""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from service_auth.contract import ROLE_READER, ROLES

from accounts.models import Account
from accounts.passwords import read_password


class Command(BaseCommand):
    """Make an account with a role and a password read from standard input; print its uuid.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    help = "Make an account. The password is read from standard input. Prints the account's uuid."

    def add_arguments(self, parser):
        """Take the username, the role, and the optional email and display name.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        parser.add_argument("username")
        parser.add_argument("--role", choices=sorted(ROLES), default=ROLE_READER)
        parser.add_argument("--email", default="")
        parser.add_argument("--display-name", default="")

    def handle(self, *args, **options):
        """Check the password with Django's validators, save the account, print its uuid.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#rules
        """
        username = options["username"]
        if Account.objects.filter(username=username).exists():
            raise CommandError(f"an account named {username!r} already exists")
        password = read_password(self.stdin if hasattr(self, "stdin") else None)
        candidate = Account(username=username, email=options["email"], display_name=options["display_name"])
        try:
            validate_password(password, user=candidate)
        except ValidationError as error:
            raise CommandError("; ".join(error.messages)) from None
        with transaction.atomic():
            account = Account.objects.create_user(
                username,
                password,
                email=options["email"],
                display_name=options["display_name"],
                role=options["role"],
            )
        self.stdout.write(str(account.uuid))
