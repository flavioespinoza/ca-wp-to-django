"""`set_active USERNAME true|false`: let an account log in and refresh, or stop it.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ak
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Account
from accounts.tokens import end_sessions

VALUES = {"true": True, "false": False}


class Command(BaseCommand):
    """Turn an account on or off. An account turned off gets 401 at login and at refresh, and its sessions end for good.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    help = "Set whether an account is active: true or false."

    def add_arguments(self, parser):
        """Take the username and true or false.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        parser.add_argument("username")
        parser.add_argument("active", choices=sorted(VALUES))

    def handle(self, *args, **options):
        """Save the active flag and, for false, end the account's sessions in the same transaction.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        account = Account.objects.filter(username=options["username"]).first()
        if account is None:
            raise CommandError("no such account")
        account.is_active = VALUES[options["active"]]
        with transaction.atomic():
            account.save(update_fields=["is_active"])
            if not account.is_active:
                end_sessions(account)
        self.stdout.write(f"{options['username']} active: {options['active']}")
