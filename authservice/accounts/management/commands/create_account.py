"""`create_account USERNAME [--role reader|editor] [--email E] [--display-name N]`: make one account.

The password is read from standard input. The command prints the new
account's `uuid`, the only id that leaves the service.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-af
"""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction
from service_auth.contract import ROLE_READER, ROLES

from accounts.models import Account, format_validation_error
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
        """Validate the account fields before reading the password, save the account, and print its uuid.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        candidate = Account(
            username=options["username"],
            email=options["email"],
            display_name=options["display_name"],
            role=options["role"],
        )
        try:
            candidate.full_clean(exclude=["password", "last_login"])
        except ValidationError as error:
            raise CommandError(format_validation_error(error)) from None

        password = read_password(self.stdin if hasattr(self, "stdin") else None)
        try:
            validate_password(password, user=candidate)
        except ValidationError as error:
            raise CommandError("; ".join(error.messages)) from None

        try:
            with transaction.atomic():
                account = Account.objects.create_user(
                    candidate.username,
                    password,
                    email=candidate.email,
                    display_name=candidate.display_name,
                    role=candidate.role,
                )
        except ValidationError as error:
            raise CommandError(format_validation_error(error)) from None
        except IntegrityError:
            raise CommandError(f"an account named {candidate.username!r} already exists") from None
        self.stdout.write(str(account.uuid))
