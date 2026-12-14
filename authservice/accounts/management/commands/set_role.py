"""`set_role USERNAME reader|editor`: change an account's role; it takes effect at the next refresh.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
"""

from django.core.management.base import BaseCommand, CommandError
from service_auth.contract import ROLES

from accounts.models import Account


class Command(BaseCommand):
    """Set an account's role. Tokens already issued keep theirs until they expire (decision 310.7).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    help = "Set an account's role: reader or editor."

    def add_arguments(self, parser):
        """Take the username and the role.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        parser.add_argument("username")
        parser.add_argument("role", choices=sorted(ROLES))

    def handle(self, *args, **options):
        """Save the new role.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        updated = Account.objects.filter(username=options["username"]).update(role=options["role"])
        if not updated:
            raise CommandError("no such account")
        self.stdout.write(f"role of {options['username']} is now {options['role']}")
