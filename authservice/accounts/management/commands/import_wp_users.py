"""`manage.py import_wp_users`: make an account for every WordPress user; create, never update (module 320).

It reads both source tables first, inside one read-only snapshot, and only
then writes. An account whose WordPress id is already here is left exactly as
it is, whatever its WordPress role, so a second run cannot take back a password
an operator set or a role an operator granted. Every new account is made with no
usable password: no WordPress hash is carried over.

Exit codes: `0` when no user was rejected, `1` when one was, `2` when the run
refused to start or could not read the source, and wrote nothing.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
"""

import sys

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, IntegrityError, transaction
from service_auth.contract import ROLE_EDITOR, ROLE_READER

from accounts.models import Account, format_validation_error
from accounts.wp_source import SourceError, open_source

COUNTS = ("created", "existing", "rejected", "missing")

# The two WordPress roles the map knows (decision 320.6). Any other role, or none, is rejected.
ROLE_MAP = {"administrator": ROLE_EDITOR, "subscriber": ROLE_READER}


def mapped_role(values):
    """Return the auth role for a user's stored WordPress roles, or None with the reason it cannot be mapped.

    The value is PHP's serialized form, such as `a:1:{s:10:"subscriber";b:1;}`.
    It is read with a plain text check for the quoted role name, not a parser:
    exactly one stored value, holding exactly one role, which is a role the map
    knows.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    if not values:
        return None, "no WordPress role"
    if len(values) > 1:
        return None, "more than one stored WordPress roles value"
    value = values[0]
    if not value.startswith("a:1:{"):
        return None, "not exactly one WordPress role"
    for wp_role, role in ROLE_MAP.items():
        if f'"{wp_role}";b:1;' in value:
            return role, ""
    return None, "the WordPress role is not administrator or subscriber"


class Command(BaseCommand):
    """Create an account for each WordPress user not yet imported; print one line per rejected user and a summary.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """

    help = "Make an account for every WordPress user; create only, never update. Needs WP_IMPORT_ENABLED=1."

    def handle(self, *args, **options):
        """Check the switch, read the source, then create the accounts and print the summary.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d11-one-cut-over-then-django-owns-every-row
        """
        if not settings.WP_IMPORT_ENABLED:
            raise CommandError("WP_IMPORT_ENABLED is not 1; the import is switched off", returncode=2)
        try:
            with open_source(settings.WP_SOURCE) as source:
                users = source.users()
                roles = source.roles()
        except SourceError as exc:
            raise CommandError(str(exc), returncode=2) from None

        tally = dict.fromkeys(COUNTS, 0)
        try:
            with transaction.atomic():
                self.create_accounts(users, roles, tally)
        except DatabaseError as exc:
            raise CommandError(f"cannot write to the auth database ({exc.__class__.__name__})", returncode=2) from None

        self.stdout.write("accounts: " + ", ".join(f"{name} {tally[name]}" for name in COUNTS))
        if tally["rejected"]:
            sys.exit(1)

    def create_accounts(self, users, roles, tally):
        """Make the accounts of one run, each in its own savepoint, and count the missing ones.

        An existing `wp_user_id` is checked first, so such an account is never
        written (decision 320.7). A taken `username` rejects the WordPress user
        and leaves the account that holds it untouched (decision 320.9). Normalizing
        a login can add a plain space, as it does for a no-break one; such a login
        is rejected, not changed (decision 320.5).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ai
        """
        already = set(Account.objects.exclude(wp_user_id=None).values_list("wp_user_id", flat=True))
        source_ids = set()
        for user in users:
            wp_user_id = int(user["ID"])
            source_ids.add(wp_user_id)
            if wp_user_id in already:
                tally["existing"] += 1
                continue
            role, reason = mapped_role(roles.get(wp_user_id, []))
            if role is None:
                self.reject(tally, wp_user_id, reason)
                continue
            username = Account.normalize_username(user["user_login"] or "")
            if username.count(" ") != (user["user_login"] or "").count(" "):
                self.reject(tally, wp_user_id, "username: normalizing the login would put a plain space in it")
                continue
            if Account.objects.filter(username=username).exists():
                self.reject(tally, wp_user_id, f"the username {username!r} belongs to another account")
                continue
            reason = self.create_one(user, wp_user_id, username, role)
            if reason:
                self.reject(tally, wp_user_id, reason)
            else:
                tally["created"] += 1
        tally["missing"] = Account.objects.exclude(wp_user_id=None).exclude(wp_user_id__in=source_ids).count()

    def create_one(self, user, wp_user_id, username, role):
        """Make one account in its own savepoint; return "" on success, or why it was not made.

        The account gets a new random `uuid` and its own internal id, never the
        WordPress id (rule F), and no usable password (decision 320.8).

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-ah
        """
        account = Account(
            username=username,
            email=Account.objects.normalize_email(user["user_email"] or ""),
            display_name=user["display_name"] or "",
            role=role,
            is_active=True,
            wp_user_id=wp_user_id,
        )
        account.set_unusable_password()
        try:
            with transaction.atomic():
                account.full_clean(exclude=["password", "last_login"])
                account.save()
        except ValidationError as error:
            return format_validation_error(error)
        except IntegrityError:
            return "the auth database refused the row"
        return ""

    def reject(self, tally, wp_user_id, reason):
        """Count one rejected user and print one line naming it and why.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/DOC__ca-wp-to-django--delta-live-fire-audit--2026-12-12.md#f-n
        """
        tally["rejected"] += 1
        self.stdout.write(f"rejected account wp_user_id={wp_user_id}: {reason}")
