"""`rotate_keys`: the emergency lever. A new key pair; every token issued before it stops verifying.

See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
"""

from django.core.management.base import BaseCommand

from accounts import keys


class Command(BaseCommand):
    """Make a new key pair over the old one. The service signs with it from the next token on.

    See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
    """

    help = "Make a new key pair. Every token issued before it, access or refresh, stops verifying."

    def handle(self, *args, **options):
        """Make the new pair and say so, never printing a key.

        See: https://github.com/flavioespinoza/ca-wp-to-django/blob/main/docs/specs/SPEC__ca-wp-to-django--module--310-auth-service.md#decisions
        """
        keys.make_key_pair()
        self.stdout.write("new key pair made; every earlier token is refused")
