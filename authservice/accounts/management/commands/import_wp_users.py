"""`manage.py import_wp_users`: make an account for every WordPress user; create, never update (module 320).

It reads both source tables first, inside one read-only snapshot, and only
then writes. An account whose WordPress id is already here is left exactly as
it is, whatever its WordPress role, so a second run cannot take back a password
an operator set or a role an operator granted. Every new account is made with no
usable password: no WordPress hash is carried over.

One run at a time: a second one started meanwhile is refused (decision 320.15).

Exit codes: `0` when no user was rejected, `1` when one was, `2` when the run
refused to start or could not read the source, and wrote nothing.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
"""

import sys
from contextlib import contextmanager

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, IntegrityError, connection, transaction
from service_auth.contract import ROLE_EDITOR, ROLE_READER

from accounts.models import Account, format_validation_error
from accounts.wp_roles import MalformedRoles, roles_set_true
from accounts.wp_source import SourceError, open_source

COUNTS = ("created", "existing", "rejected", "missing")
# The PostgreSQL advisory lock one import holds (decision 320.15). The content import's is 220_020.
IMPORT_LOCK = 320_015

# The five roles WordPress ships (decision 320.14). Any other role, or none, is rejected.
ROLE_MAP = {
    "administrator": ROLE_EDITOR,
    "editor": ROLE_EDITOR,
    "author": ROLE_READER,
    "contributor": ROLE_READER,
    "subscriber": ROLE_READER,
}


def mapped_role(values):
    """Return the auth role for a user's stored WordPress roles, or None with the reason it cannot be mapped.

    The value is read as what it is, PHP's serialized array of role names to
    true or false, and never searched for a name. Exactly one stored value, well
    formed, with exactly one role set to true, which is a role the map knows:
    anything else is refused, so nobody is given a role by a guess.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    if not values:
        return None, "no WordPress role"
    if len(values) > 1:
        return None, "more than one stored WordPress roles value"
    try:
        wp_roles = roles_set_true(values[0])
    except MalformedRoles:
        return None, "the stored WordPress roles value is not well formed"
    if not wp_roles:
        return None, "no WordPress role"
    if len(wp_roles) > 1:
        return None, "more than one WordPress role"
    if wp_roles[0] not in ROLE_MAP:
        return None, f"the WordPress role is not one of {', '.join(ROLE_MAP)}"
    return ROLE_MAP[wp_roles[0]], ""


@contextmanager
def one_import_at_a_time():
    """Hold the import's lock in the auth database while the block runs; refuse when another run holds it.

    The lock belongs to the connection, so closing the connection gives it
    back, and a run that dies cannot leave it behind (decision 320.15).

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(%s)", [IMPORT_LOCK])
            if not cursor.fetchone()[0]:
                raise CommandError("another import is running; nothing was written", returncode=2)
        yield
    finally:
        connection.close()


class Command(BaseCommand):
    """Create an account for each WordPress user not yet imported; print one line per rejected user and a summary.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#decisions
    """

    help = "Make an account for every WordPress user; create only, never update. Needs WP_IMPORT_ENABLED=1."

    def handle(self, *args, **options):
        """Check the switch, run the import with its lock held, then print the summary.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/logs/LOG__ca-wp-to-django--decisions.md#d11-one-cut-over-then-django-owns-every-row
        """
        if not settings.WP_IMPORT_ENABLED:
            raise CommandError("WP_IMPORT_ENABLED is not 1; the import is switched off", returncode=2)
        try:
            with one_import_at_a_time():
                tally = self.import_all()
        except DatabaseError as exc:
            raise CommandError(f"cannot write to the auth database ({exc.__class__.__name__})", returncode=2) from None

        self.stdout.write("accounts: " + ", ".join(f"{name} {tally[name]}" for name in COUNTS))
        if tally["rejected"]:
            sys.exit(1)

    def import_all(self):
        """Read the source, then create the accounts in one transaction; return the run's counts.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--320-account-import.md#rules
        """
        try:
            with open_source(settings.WP_SOURCE) as source:
                users = source.users()
                roles = source.roles()
        except SourceError as exc:
            raise CommandError(str(exc), returncode=2) from None
        tally = dict.fromkeys(COUNTS, 0)
        with transaction.atomic():
            self.create_accounts(users, roles, tally)
        return tally

    def create_accounts(self, users, roles, tally):
        """Make the accounts of one run, each in its own savepoint, and count the missing ones.

        An existing `wp_user_id` is checked first, so such an account is never
        written (decision 320.7). A taken `username` rejects the WordPress user
        and leaves the account that holds it untouched (decision 320.9). A login
        that normalizing would change, such as one in full-width letters, is
        rejected too: no login is stored other than WordPress wrote it (decision 320.5).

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
            login = user["user_login"] or ""
            username = Account.normalize_username(login)
            if username != login:
                self.reject(tally, wp_user_id, f"username: {login!r} would be stored changed, as {username!r}")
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
